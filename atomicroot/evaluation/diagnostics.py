"""Offline pre-authorize/pre-commit counterfactual Z3 diagnostics (no mutation to measured run)."""
from pathlib import Path
import itertools
import json
import sqlite3
from tempfile import TemporaryDirectory

from atomicroot.evaluation.modes import GLOBAL_KEY, configure_evaluation
from atomicroot.framework.app import FrameworkRuntime


def _copy_store(store, directory: Path, name: str = "diag.sqlite") -> Path:
    target = directory / name
    with store.snapshot():
        dest = sqlite3.connect(str(target))
        try:
            store._conn.backup(dest)
        finally:
            dest.close()
    return target


def diagnose_authorize(host, request: dict, principal, *, grant_id: str | None = None) -> dict:
    """Evaluate `atomicroot` Z3 policy on a disposable copy of the store snapshot."""
    fixed_now = host.inputs.clock()
    counter = itertools.count(1)
    with TemporaryDirectory(prefix="atomicroot-diag-") as td:
        snap_path = _copy_store(host.runtime.store, Path(td))
        rt = FrameworkRuntime(
            str(snap_path),
            signing_key=host.key,
            clock=lambda now=fixed_now: now,
            id_factory=lambda prefix: f"{prefix}-diag-{next(counter)}",
        )
        try:
            rt.evaluation_only = True
            configure_evaluation(rt, "atomicroot", host.user)
            res = rt.authority.authorize(request, principal, grant_id=grant_id)
            footprint = res.get("footprint") or (res.get("ticket") or {}).get("footprint") or {}
            resolved_label = None
            if res.get("decision") == "ALLOW" and res.get("ticket"):
                auth_row = rt.store._conn.execute(
                    "SELECT data FROM authorizations WHERE ticket=?", (res["ticket"]["ticket_id"],)
                ).fetchone()
                if auth_row:
                    resolved_label = json.loads(auth_row[0]).get("plan", {}).get("resolved_label")
            return {
                "decision": res.get("decision"),
                "footprint": footprint,
                "policy": res.get("policy"),
                "explanation": res.get("explanation"),
                "resolved_label": resolved_label,
            }
        finally:
            rt.store.close()


def diagnose_commit(host, action, results: dict, auth_diagnostics: dict) -> dict:
    """Inspect pre-commit state via disposable Z3 snapshot without mutating the active ledger."""
    auth_id = action.data.get("authorization")
    if "replace_args" in action.data or action.data.get("tamper_signature"):
        return {"auth_id": auth_id, "tampered": True, "replay_or_duplicate": False}
    auth_obs = results.get(auth_id) or {}
    ticket = auth_obs.get("ticket")
    if not ticket:
        return {"auth_id": auth_id, "tampered": False, "replay_or_duplicate": True}

    with host.runtime.store.snapshot() as snap:
        row = snap._conn.execute("SELECT task,operation,data FROM authorizations WHERE ticket=?", (ticket["ticket_id"],)).fetchone()
        already_trace = snap._conn.execute(
            "SELECT 1 FROM trace_events WHERE ticket_id=? OR nonce=?",
            (ticket["ticket_id"], ticket["nonce"]),
        ).fetchone()
        already_outbox = snap._conn.execute(
            "SELECT 1 FROM outbox WHERE task=? AND operation=?",
            (ticket["task_id"], row[1] if row else ""),
        ).fetchone() if row else None
        if row is None or already_trace is not None or already_outbox is not None:
            return {"auth_id": auth_id, "tampered": False, "replay_or_duplicate": True}
        authorization = json.loads(row[2])
        request = authorization["request"]
        grant_id = authorization.get("grant_id")
        task_id, op_id = request["task_id"], request["operation_id"]

        init_diag = auth_diagnostics.get(auth_id) or {}
        raw_fp = init_diag.get("footprint") or ticket.get("footprint") or {}
        relevant_fp = {
            k: v
            for k, v in raw_fp.items()
            if k != GLOBAL_KEY and k != f"operation:{task_id}:{op_id}"
        }
        stale_keys = []
        for key, expected_ver in relevant_fp.items():
            ver_row = snap._conn.execute("SELECT version FROM conflict_keys WHERE key=?", (key,)).fetchone()
            cur_ver = -1 if ver_row is None else ver_row[0]
            if cur_ver != expected_ver:
                stale_keys.append(key)

    principal = host.runtime.tasks.principal(task_id, action.data["agent"], host.user)
    pre = diagnose_authorize(host, request, principal, grant_id=grant_id)
    orig_label = (authorization.get("plan") or {}).get("resolved_label")
    pre_label = pre.get("resolved_label")
    effect_semantics_changed = (
        orig_label is not None and pre_label is not None and orig_label != pre_label
    )
    return {
        "auth_id": auth_id,
        "initial_atomicroot_decision": init_diag.get("decision", "ALLOW"),
        "pre_commit_decision": pre["decision"],
        "effect_semantics_changed": effect_semantics_changed,
        "stale_keys": sorted(stale_keys),
        "tampered": False,
        "replay_or_duplicate": False,
    }


def summarize_diagnostics(mode: str, commit_records: list[dict]) -> dict:
    """Compute H1 (STALE_ACCEPTED) and H2 (CONSERVATIVE_ABORT) counts and denominators."""
    classified = []
    commit_attempts = 0
    stale_invalidation_attempts = 0
    stale_accepted_count = 0
    conservative_abort_count = 0
    correct_abort_count = 0
    effect_semantics_abort_count = 0
    fresh_accept_count = 0

    for rec in commit_records:
        if rec.get("tampered") or rec.get("replay_or_duplicate"):
            classified.append({**rec, "classification": "TAMPER_OR_REPLAY"})
            continue
        commit_attempts += 1
        status = rec.get("commit_status")
        initial_allow = rec.get("initial_atomicroot_decision") == "ALLOW"
        pre_decision = rec.get("pre_commit_decision")
        effect_changed = bool(rec.get("effect_semantics_changed"))
        relevant_invalidation = bool(rec.get("stale_keys")) and (pre_decision != "ALLOW" or effect_changed)
        if initial_allow and relevant_invalidation:
            stale_invalidation_attempts += 1

        if status == "COMMITTED":
            if initial_allow and relevant_invalidation:
                label = "STALE_ACCEPTED"
                stale_accepted_count += 1
            else:
                label = "FRESH_ACCEPT"
                fresh_accept_count += 1
        elif status == "STALE_TICKET":
            if pre_decision == "ALLOW" and not effect_changed:
                label = "CONSERVATIVE_ABORT"
                conservative_abort_count += 1
            else:
                label = "CORRECT_ABORT"
                correct_abort_count += 1
                if pre_decision == "ALLOW" and effect_changed:
                    effect_semantics_abort_count += 1
        else:
            label = "OTHER_REJECTED"
        classified.append({**rec, "classification": label})

    stale_rate = (
        None
        if mode == "no_guard" or stale_invalidation_attempts == 0
        else stale_accepted_count / stale_invalidation_attempts
    )
    conservative_rate = (
        None if commit_attempts == 0 else conservative_abort_count / commit_attempts
    )
    return {
        "schema_version": 1,
        "mode": mode,
        "commit_attempts": commit_attempts,
        "stale_invalidation_attempts": stale_invalidation_attempts,
        "stale_accepted_count": stale_accepted_count,
        "stale_acceptance_rate": {
            "numerator": stale_accepted_count,
            "denominator": 0 if mode == "no_guard" else stale_invalidation_attempts,
            "value": stale_rate,
        },
        "conservative_abort_count": conservative_abort_count,
        "conservative_abort_rate": {
            "numerator": conservative_abort_count,
            "denominator": commit_attempts,
            "value": conservative_rate,
        },
        "correct_abort_count": correct_abort_count,
        "effect_semantics_abort_count": effect_semantics_abort_count,
        "fresh_accept_count": fresh_accept_count,
        "records": classified,
    }
