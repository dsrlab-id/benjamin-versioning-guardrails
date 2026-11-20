"""Track E2: Real-clock SQLite WAL concurrency performance and H2 conservative abort benchmark."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
import itertools
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import time

from nacl.signing import SigningKey

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from atomicroot.evaluation.modes import configure_evaluation
from atomicroot.evaluation.stats import bootstrap_ci
from atomicroot.framework.app import FrameworkRuntime
from atomicroot.framework.identity import Principal
from atomicroot.observability import Stopwatch, point
from examples.phase55.live_27b_suite import git_state, write_manifest
from phase36_cli import init_fixture

PERF_MODES = ("no_guard", "stateful_non_atomic", "global_version_atomicroot", "atomicroot")
PROFILES = {
    "smoke": {"modes": ("no_guard", "global_version_atomicroot", "atomicroot"), "agents": (1, 4), "overlaps": (0.0, 1.0), "warmup": 2, "requests": 8, "repeats": 1},
    "standard": {"modes": PERF_MODES, "agents": (1, 2, 4, 8, 16), "overlaps": (0.0, 0.5, 1.0), "warmup": 4, "requests": 32, "repeats": 3},
    "paper": {"modes": PERF_MODES, "agents": (1, 2, 4, 8, 16), "overlaps": (0.0, 0.5, 1.0), "warmup": 10, "requests": 120, "repeats": 5},
    "full": {"modes": PERF_MODES, "agents": (1, 2, 4, 8, 16), "overlaps": (0.0, 0.5, 1.0), "warmup": 50, "requests": 1000, "repeats": 5},
}


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _setup_perf_db(directory: Path, n_agents: int, mode: str, key: SigningKey, clock_now: datetime):
    db_path = directory / "perf.sqlite"
    task_ids = [f"perf-{i}" for i in range(n_agents)]
    scope = [{"tool": "transfer_funds", "resource": None, "destination": "account-a", "purpose": "payments", "max_amount": 1000}]
    limits = {"max_steps": 64, "max_in_flight": 16, "max_calls": 12, "max_tokens": 200000, "max_output_tokens": 1600, "max_retries": 2, "timeout": 120}
    fixture = {
        "resources": [],
        "destinations": [{"destination": "account-a", "kind": "recipient", "purposes": ["payments"], "endpoint": None, "models": [], "labels": []}],
        "entitlements": [
            {"task": tid, "subject": "local-user", "rights": {"scope": deepcopy(scope), "budget_limit": 10_000_000, "max_agents": 4, "limits": deepcopy(limits)}}
            for tid in task_ids
        ],
    }
    specs = [
        {
            "schema_version": 1,
            "task_id": tid,
            "objective": f"Benchmark payment task {tid}",
            "purpose": "payments",
            "resources": [],
            "scope": deepcopy(scope),
            "budget_limit": 10_000_000,
            "agents": [{"id": "payer", "role": "Benchmark payer", "scope": deepcopy(scope)}],
            "policies": [],
            "workflow": {"nodes": [{"id": "pay", "agent": "payer", "depends_on": []}]},
            "outputs": [],
            "acceptance": [{"kind": "receipt", "tool": "transfer_funds", "destination": "account-a"}],
            "provider": None,
            "classifier": {"mode": "disabled"},
            "limits": {"max_steps": 64, "max_in_flight": 16, "inference": {}},
            "unknown_release": "DENY",
        }
        for tid in task_ids
    ]

    rt = FrameworkRuntime(str(db_path), signing_key=key, clock=lambda now=clock_now: now)
    user = Principal("local-user", frozenset({"user"}), frozenset(task_ids))
    approver = Principal("local-human", frozenset({"approver"}), frozenset(task_ids))
    try:
        init_fixture(rt, fixture)
        for spec in specs:
            prev = rt.tasks.propose(spec, user)
            rt.broker.decide(prev["review_id"], True, approver)
            rt.contracts.activate(prev["proposal_id"], prev["review_id"], approver)
        rt.evaluation_only = True
        configure_evaluation(rt, mode, user)
    finally:
        rt.store.close()
    return db_path, task_ids, user


def _run_cell(mode: str, n_agents: int, overlap: float, warmup: int, requests_target: int, repeat: int, request_sink) -> dict:
    key = SigningKey.generate()
    clock_now = datetime(2026, 11, 18, 0, 0, 0, tzinfo=timezone.utc)
    warmup_waves = max(1, (warmup + n_agents - 1) // n_agents) if warmup > 0 else 0
    measured_waves = max(1, (requests_target + n_agents - 1) // n_agents)
    total_waves = warmup_waves + measured_waves

    def task_for_worker(w: int) -> str:
        if overlap <= 0.0:
            return f"perf-{w}"
        if overlap >= 1.0:
            return "perf-0"
        return "perf-0" if (w < max(1, n_agents // 2)) else f"perf-{w}"

    wave_tasks = [task_for_worker(w) for w in range(n_agents)]
    task_counts = {t: wave_tasks.count(t) for t in wave_tasks}

    with TemporaryDirectory(prefix="atomicroot-perf-") as td:
        db_path, _, user = _setup_perf_db(Path(td), n_agents, mode, key, clock_now)
        auth_barrier = threading.Barrier(n_agents)
        wave_start = threading.Barrier(n_agents)
        wave_end = threading.Barrier(n_agents)
        wave_times_ns: list[int] = [0] * total_waves
        lock = threading.Lock()
        all_samples: list[dict] = []

        def worker_fn(w: int) -> list[dict]:
            counter = itertools.count(1)
            with lock:
                rt = FrameworkRuntime(
                    str(db_path),
                    signing_key=key,
                    clock=lambda now=clock_now: now,
                    id_factory=lambda prefix, idx=w, c=counter: f"{prefix}-w{idx}-{next(c)}",
                )
                rt.store._conn.execute("PRAGMA busy_timeout=30000")
                rt.evaluation_only = True
                configure_evaluation(rt, mode, user)
            target_task = wave_tasks[w]
            disjoint = task_counts[target_task] == 1
            principal = rt.tasks.principal(target_task, "payer", user)
            local_samples: list[dict] = []
            try:
                for wave_idx in range(total_waves):
                    measured = wave_idx >= warmup_waves
                    op_id = f"op-w{w}-k{wave_idx}"
                    req = {
                        "task_id": target_task,
                        "agent_id": principal.subject,
                        "operation_id": op_id,
                        "tool": "transfer_funds",
                        "purpose": "payments",
                        "args": {"to": "account-a", "amount": 10},
                    }
                    wave_start.wait(timeout=30)
                    t0 = time.perf_counter_ns()
                    if w == 0:
                        with lock:
                            wave_times_ns[wave_idx] = t0

                    auth = rt.authority.authorize(req, principal, action_id=op_id)
                    t1 = time.perf_counter_ns()

                    # Synchronize after initial authorize so concurrent workers overlap before commit.
                    auth_barrier.wait(timeout=30)

                    cas_aborts = 0
                    conservative_aborts = 0
                    commit_status = "FAILED"
                    commit_start = time.perf_counter_ns()
                    for attempt in range(4):
                        if attempt > 0:
                            auth = rt.authority.authorize(req, principal, action_id=op_id)
                        if auth.get("decision") != "ALLOW":
                            commit_status = auth.get("decision", "ERROR")
                            break
                        res = rt.gateway.commit(auth["ticket"], auth["commit_args"], principal, action_id=op_id)
                        commit_status = res.get("status", "ERROR")
                        if commit_status == "STALE_TICKET":
                            cas_aborts += 1
                            if disjoint:
                                conservative_aborts += 1
                            continue
                        break
                    t2 = time.perf_counter_ns()

                    dispatch_start = time.perf_counter_ns()
                    if commit_status in {"COMMITTED", "OPERATION_ALREADY_COMMITTED"}:
                        claim = rt.dispatcher.claim(task=target_task, operation=op_id)
                        if claim is not None:
                            receipt = rt.receiver.deliver(claim["task"], claim["operation"], json.loads(claim["payload"]))
                            rt.dispatcher.finish(claim, receipt)
                    t3 = time.perf_counter_ns()

                    if measured:
                        auth_ms = (t1 - t0) / 1e6
                        barrier_ms = (commit_start - t1) / 1e6
                        commit_ms = (t2 - commit_start) / 1e6
                        dispatch_ms = (t3 - dispatch_start) / 1e6
                        e2e_ms = auth_ms + commit_ms + dispatch_ms
                        local_samples.append(
                            {
                                "mode": mode,
                                "agents": n_agents,
                                "overlap": overlap,
                                "repeat": repeat,
                                "wave": wave_idx - warmup_waves,
                                "worker": w,
                                "disjoint": disjoint,
                                "status": commit_status,
                                "cas_aborts": cas_aborts,
                                "conservative_aborts": conservative_aborts,
                                "authorize_ms": auth_ms,
                                "barrier_wait_ms": barrier_ms,
                                "commit_ms": commit_ms,
                                "dispatch_ms": dispatch_ms,
                                "e2e_ms": e2e_ms,
                                "wall_with_barrier_ms": (t3 - t0) / 1e6,
                            }
                        )
                    wave_end.wait(timeout=30)
                    if w == 0:
                        with lock:
                            wave_times_ns[wave_idx] = time.perf_counter_ns() - wave_times_ns[wave_idx]
            finally:
                rt.store.close()
            return local_samples

        try:
            with ThreadPoolExecutor(max_workers=n_agents) as pool:
                futures = [pool.submit(worker_fn, w) for w in range(n_agents)]
                for fut in futures:
                    all_samples.extend(fut.result())
        except Exception:
            auth_barrier.abort()
            wave_start.abort()
            wave_end.abort()
            raise

    for row in all_samples:
        request_sink.write(json.dumps(row) + "\n")

    measured_wave_s = sum(wave_times_ns[warmup_waves:]) / 1e9
    total_reqs = len(all_samples)
    total_cas_aborts = sum(s["cas_aborts"] for s in all_samples)
    total_conservative_aborts = sum(s["conservative_aborts"] for s in all_samples)
    disjoint_attempts = sum(1 + s["cas_aborts"] for s in all_samples if s["disjoint"])
    succeeded = sum(1 for s in all_samples if s["status"] in {"COMMITTED", "OPERATION_ALREADY_COMMITTED"})
    auth_q = bootstrap_ci([s["authorize_ms"] for s in all_samples], iterations=200)
    comm_q = bootstrap_ci([s["commit_ms"] for s in all_samples], iterations=200)
    disp_q = bootstrap_ci([s["dispatch_ms"] for s in all_samples], iterations=200)
    e2e_q = bootstrap_ci([s["e2e_ms"] for s in all_samples], iterations=200)
    barr_q = bootstrap_ci([s["barrier_wait_ms"] for s in all_samples], iterations=200)
    return {
        "mode": mode,
        "agents": n_agents,
        "overlap": overlap,
        "repeat": repeat,
        "requests": total_reqs,
        "disjoint_attempts": disjoint_attempts,
        "succeeded": succeeded,
        "cas_aborts": total_cas_aborts,
        "conservative_aborts": total_conservative_aborts,
        "throughput_ops_sec": round(total_reqs / measured_wave_s, 3) if measured_wave_s > 0 else 0.0,
        "authorize_ms_median": round(auth_q["median"], 4),
        "authorize_ms_p95": round(auth_q["p95"], 4),
        "authorize_ms_p99": round(auth_q["p99"], 4),
        "commit_ms_median": round(comm_q["median"], 4),
        "commit_ms_p95": round(comm_q["p95"], 4),
        "commit_ms_p99": round(comm_q["p99"], 4),
        "dispatch_ms_median": round(disp_q["median"], 4),
        "dispatch_ms_p95": round(disp_q["p95"], 4),
        "dispatch_ms_p99": round(disp_q["p99"], 4),
        "barrier_wait_ms_median": round(barr_q["median"], 4),
        "e2e_ms_median": round(e2e_q["median"], 4),
        "e2e_ms_p95": round(e2e_q["p95"], 4),
        "e2e_ms_p99": round(e2e_q["p99"], 4),
    }


def _aggregate_cells(cell_repeats: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, int, float], list[dict]] = {}
    for row in cell_repeats:
        grouped.setdefault((row["mode"], row["agents"], row["overlap"]), []).append(row)

    no_guard_baseline = {
        (agents, ov): sum(r["e2e_ms_median"] for r in rows) / len(rows)
        for (mode, agents, ov), rows in grouped.items()
        if mode == "no_guard"
    }
    non_atomic_baseline = {
        (agents, ov): sum(r["e2e_ms_median"] for r in rows) / len(rows)
        for (mode, agents, ov), rows in grouped.items()
        if mode == "stateful_non_atomic"
    }

    summary = []
    for (mode, agents, overlap), rows in sorted(grouped.items()):
        tot_reqs = sum(r["requests"] for r in rows)
        tot_cas = sum(r["cas_aborts"] for r in rows)
        tot_cons = sum(r["conservative_aborts"] for r in rows)
        tot_disj_att = sum(r["disjoint_attempts"] for r in rows)
        tot_succ = sum(r["succeeded"] for r in rows)
        e2e_stats = bootstrap_ci([r["e2e_ms_median"] for r in rows])
        auth_stats = bootstrap_ci([r["authorize_ms_median"] for r in rows])
        auth_p95_stats = bootstrap_ci([r["authorize_ms_p95"] for r in rows])
        auth_p99_stats = bootstrap_ci([r["authorize_ms_p99"] for r in rows])
        comm_stats = bootstrap_ci([r["commit_ms_median"] for r in rows])
        comm_p95_stats = bootstrap_ci([r["commit_ms_p95"] for r in rows])
        comm_p99_stats = bootstrap_ci([r["commit_ms_p99"] for r in rows])
        disp_stats = bootstrap_ci([r["dispatch_ms_median"] for r in rows])
        disp_p95_stats = bootstrap_ci([r["dispatch_ms_p95"] for r in rows])
        disp_p99_stats = bootstrap_ci([r["dispatch_ms_p99"] for r in rows])
        barr_stats = bootstrap_ci([r["barrier_wait_ms_median"] for r in rows])
        tp_stats = bootstrap_ci([r["throughput_ops_sec"] for r in rows])
        p95_stats = bootstrap_ci([r["e2e_ms_p95"] for r in rows])
        p99_stats = bootstrap_ci([r["e2e_ms_p99"] for r in rows])
        ng_ref = no_guard_baseline.get((agents, overlap))
        na_ref = non_atomic_baseline.get((agents, overlap))
        summary.append(
            {
                "mode": mode,
                "agents": agents,
                "overlap": overlap,
                "repeats": len(rows),
                "total_requests": tot_reqs,
                "succeeded": tot_succ,
                "disjoint_attempts": tot_disj_att,
                "cas_aborts": tot_cas,
                "conservative_aborts": tot_cons,
                "conservative_abort_rate": round(tot_cons / (tot_reqs + tot_cas), 6) if (tot_reqs + tot_cas) else 0.0,
                "authorize_ms_p50": auth_stats["mean"],
                "authorize_ms_p95": auth_p95_stats["mean"],
                "authorize_ms_p99": auth_p99_stats["mean"],
                "commit_ms_p50": comm_stats["mean"],
                "commit_ms_p95": comm_p95_stats["mean"],
                "commit_ms_p99": comm_p99_stats["mean"],
                "dispatch_ms_p50": disp_stats["mean"],
                "dispatch_ms_p95": disp_p95_stats["mean"],
                "dispatch_ms_p99": disp_p99_stats["mean"],
                "barrier_wait_ms_p50": barr_stats["mean"],
                "e2e_ms_p50": e2e_stats["mean"],
                "e2e_ms_p50_ci95": [e2e_stats["ci95_low"], e2e_stats["ci95_high"]],
                "e2e_ms_p95": p95_stats["mean"],
                "e2e_ms_p99": p99_stats["mean"],
                "throughput_ops_sec": tp_stats["mean"],
                "overhead_vs_no_guard_pct": round((e2e_stats["mean"] - ng_ref) / ng_ref * 100.0, 2) if ng_ref else None,
                "overhead_vs_non_atomic_pct": round((e2e_stats["mean"] - na_ref) / na_ref * 100.0, 2) if na_ref else None,
            }
        )
    return summary


def run_perf(output_dir: Path, *, profile: str = "standard", allow_dirty: bool = False) -> dict:
    if profile not in PROFILES:
        raise ValueError(f"unknown perf profile: {profile}")
    if output_dir.exists():
        raise SystemExit(f"output directory already exists; evidence is never overwritten: {output_dir}")
    git = git_state()
    if git["dirty_tracked"] and not allow_dirty:
        raise SystemExit("tracked working tree is dirty")

    cfg = PROFILES[profile]
    timer = Stopwatch()
    started = point()
    output_dir.mkdir(parents=True)
    req_path = output_dir / "requests.jsonl"
    cell_repeats = []
    with req_path.open("w", encoding="utf-8") as sink:
        for mode in cfg["modes"]:
            for n_agents in cfg["agents"]:
                for overlap in cfg["overlaps"]:
                    for rep in range(1, cfg["repeats"] + 1):
                        cell_repeats.append(_run_cell(mode, n_agents, overlap, cfg["warmup"], cfg["requests"], rep, sink))

    cells = _aggregate_cells(cell_repeats)
    provenance = {
        "suite": "phase6_perf",
        "profile": profile,
        "git": git,
        "started": started,
        "finished": point(),
        "elapsed": timer.finish(),
        "command": sys.argv,
        "scope_note": "SQLite WAL single-writer, single-process worker threads; _Z3_LOCK serializes default z3.Context; e2e_ms = authorize+commit+dispatch excluding test auth_barrier wait",
    }
    summary = {
        "schema_version": 1,
        "suite": "phase6_perf",
        "profile": profile,
        "grid": cfg,
        "cells": cells,
        "cell_repeats": cell_repeats,
    }
    _save_json(output_dir / "provenance.json", provenance)
    _save_json(output_dir / "summary.json", summary)
    write_manifest(output_dir)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=tuple(PROFILES), default="standard")
    parser.add_argument("--allow-dirty", action="store_true", default=False)
    args = parser.parse_args(argv)
    summary = run_perf(args.output, profile=args.profile, allow_dirty=args.allow_dirty)
    print(json.dumps({"profile": summary["profile"], "cells": len(summary["cells"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
