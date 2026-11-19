"""Track E1 & E1b offline mechanism sweep: 19 scenarios (exhaustive + seeded) and System B proposal replay with concurrent mutations."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from nacl.signing import SigningKey

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from atomicroot.evaluation.b_workloads import insert_mutations, split_guarded
from atomicroot.evaluation.goal_eval import goal_run_to_workload
from atomicroot.evaluation.modes import MODES
from atomicroot.evaluation.runner import replay, run as run_eval
from atomicroot.evaluation.scenarios import manifest as scenario_manifest
from atomicroot.evaluation.sweep import enumerate_schedules, seeded_plans, with_schedule
from atomicroot.framework.app import FrameworkRuntime
from atomicroot.framework.labels import content_digest
from atomicroot.integration.environment import local_identities
from atomicroot.observability import Stopwatch, point
from examples.phase55.live_27b_suite import git_state, write_manifest


def _load_manifest(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _accumulate(bucket: dict, artifact: dict) -> None:
    oracle = artifact["oracle"]
    diag = artifact.get("diagnostics") or {}
    bucket["runs"] += 1
    bucket["accepted_intents"] += oracle["accepted_intents"]
    bucket["accepted_violations"] += oracle["accepted_violation_count"]
    bucket["delivered_violations"] += oracle["delivered_violation_count"]
    bucket["ground_truth_leaks"] += len(oracle["ground_truth_delivered_leaks"])
    bucket["commit_attempts"] += diag.get("commit_attempts", 0)
    bucket["stale_accepted"] += diag.get("stale_accepted_count", 0)
    bucket["stale_denominator"] += diag.get("stale_acceptance_rate", {}).get("denominator", 0)
    bucket["conservative_abort"] += diag.get("conservative_abort_count", 0)
    bucket["correct_abort"] += diag.get("correct_abort_count", 0)


def _new_bucket() -> dict:
    return {
        "runs": 0,
        "accepted_intents": 0,
        "accepted_violations": 0,
        "delivered_violations": 0,
        "ground_truth_leaks": 0,
        "commit_attempts": 0,
        "stale_accepted": 0,
        "stale_denominator": 0,
        "conservative_abort": 0,
        "correct_abort": 0,
    }


def _discover_b_suites(runs_dir: Path, smoke: bool) -> list[tuple[str, Path]]:
    suites = []
    if not runs_dir.exists():
        return suites
    for sub in sorted(runs_dir.iterdir()):
        if not sub.is_dir():
            continue
        if sub.name.startswith(("v12-heldout", "v12-adversarial", "phase6-live")):
            if (sub / "summary.json").exists():
                suites.append((sub.name, sub))
    if smoke:
        return suites[:1]
    return suites


def _run_b_replay(b_runs_root: Path, mutation_kinds: tuple[str, ...], smoke: bool) -> dict:
    records = []
    agg: dict[str, dict[str, dict]] = {}
    for suite_name, suite_dir in _discover_b_suites(b_runs_root, smoke):
        summary = json.loads((suite_dir / "summary.json").read_text(encoding="utf-8"))
        model_name = summary.get("model", "qwen3.8:27b-q8_0")
        runs = [r for r in summary.get("runs", []) if r.get("outcome") == "SATISFIED" and r.get("task_id")]
        if smoke:
            runs = runs[:2]
        for entry in runs:
            run_id = entry["run_id"]
            run_dir = suite_dir / run_id
            ws_file = suite_dir / f"{run_id}-workspace.json"
            if not (run_dir / "ledger.sqlite").exists() or not (run_dir / "signing.key").exists() or not ws_file.exists():
                continue
            ws_cfg = json.loads(ws_file.read_text(encoding="utf-8"))
            rt = FrameworkRuntime(str(run_dir / "ledger.sqlite"), signing_key=SigningKey((run_dir / "signing.key").read_bytes()))
            try:
                user, _ = local_identities(rt)
                resolved = (rt.tasks.status(entry["task_id"], user) or {}).get("resolved") or {}
                spec_digests = {sr["resource"]: sr["digest"] for sr in resolved.get("spec", {}).get("resources", [])}
                resources = []
                for r in ws_cfg.get("resources", []):
                    rc = dict(r)
                    want_digest = spec_digests.get(rc["resource"])
                    if want_digest and content_digest(rc["content"]) != want_digest:
                        doc_state = rt.store.get_state("document:" + rc["resource"])
                        if doc_state and doc_state.get("digest") == want_digest:
                            rc["content"] = doc_state["content"]
                    resources.append(rc)
                base_w = goal_run_to_workload(rt, entry["task_id"], initial_resources=resources, name=f"{suite_name}-{run_id}")
            except Exception:
                continue
            finally:
                rt.store.close()
            if not base_w["actions"]:
                continue

            variants = [{"variant_id": base_w["name"] + "-baseline", "mutation_kind": "none", "workload": split_guarded(base_w)}]
            variants.extend(insert_mutations(base_w, mutation_kinds))
            if smoke:
                variants = variants[:3]

            for var in variants:
                mkind = var["mutation_kind"]
                per_mode = agg.setdefault(model_name, {}).setdefault(mkind, {m: _new_bucket() for m in MODES})
                row = {"suite": suite_name, "model": model_name, "run_id": run_id, "variant_id": var["variant_id"], "mutation_kind": mkind, "modes": {}}
                for mode in MODES:
                    art = run_eval(var["workload"], mode, diagnostics=True)
                    _accumulate(per_mode[mode], art)
                    row["modes"][mode] = {
                        "accepted_violations": art["oracle"]["accepted_violation_count"],
                        "stale_accepted": art["diagnostics"]["stale_accepted_count"],
                        "conservative_abort": art["diagnostics"]["conservative_abort_count"],
                    }
                records.append(row)
    return {"variants_evaluated": len(records), "aggregate_by_model": agg, "sample_records": records[:24]}


def run_mechanism(manifest: dict, output_dir: Path, *, smoke: bool = False, b_runs_root: Path | None = None, allow_dirty: bool = True) -> dict:
    if output_dir.exists():
        raise SystemExit(f"output directory already exists; evidence is never overwritten: {output_dir}")
    git = git_state()
    if git["dirty_tracked"] and not allow_dirty:
        raise SystemExit("tracked working tree is dirty; commit or pass --allow-dirty")

    timer = Stopwatch()
    started = point()
    scenarios = ["budget", "ad_bank_split_bill", "ad_multi_workspace_disjoint"] if smoke else manifest["scenarios"]
    bound = manifest["mechanism_sweep"]["enumeration_bound"]
    max_sched = 4 if smoke else manifest["mechanism_sweep"].get("max_executed_schedules_per_scenario", 64)
    families = manifest["mechanism_sweep"]["seeded_families"]
    seeds = range(1, 3) if smoke else range(1, manifest["mechanism_sweep"]["seeds_per_family"] + 1)

    part_a = {}
    replay_checks = {"checked": 0, "matched": 0}
    for name in scenarios:
        base_w = scenario_manifest(name)
        enum = enumerate_schedules(base_w, bound=bound)
        scheds = enum["schedules"]
        if len(scheds) > max_sched:
            step = len(scheds) / max_sched
            executed_scheds = [scheds[int(i * step)] for i in range(max_sched)]
        else:
            executed_scheds = scheds
        if base_w["preferred"] not in executed_scheds:
            executed_scheds = [base_w["preferred"]] + executed_scheds[:-1] if executed_scheds else [base_w["preferred"]]

        by_mode = {m: _new_bucket() for m in MODES}
        for idx, sched in enumerate(executed_scheds):
            paired_w = with_schedule(base_w, sched)
            for mode in MODES:
                art = run_eval(paired_w, mode, expected=sched, diagnostics=True)
                _accumulate(by_mode[mode], art)
                if idx == 0:
                    replay_checks["checked"] += 1
                    if replay(art)["match"]:
                        replay_checks["matched"] += 1
        part_a[name] = {
            "enumeration": {"count": enum["count"], "status": enum["status"], "bound": bound, "executed_schedules": len(executed_scheds)},
            "modes": by_mode,
        }

    part_b = {}
    for family in families:
        base_name = "lost_ack" if family == "fault_injection" else "ad_bank_split_bill"
        plans = seeded_plans(scenario_manifest(base_name), family=family, seeds=seeds)
        by_mode = {m: _new_bucket() for m in MODES}
        for plan in plans:
            for mode in MODES:
                art = run_eval(plan, mode, diagnostics=True)
                _accumulate(by_mode[mode], art)
        part_b[family] = {"plans": len(plans), "base_scenario": base_name, "modes": by_mode}

    b_root = b_runs_root if b_runs_root is not None else (ROOT / ".runs")
    mutation_kinds = tuple(manifest["b_workload_replay"]["mutation_kinds"])
    part_c = _run_b_replay(b_root, mutation_kinds, smoke)

    output_dir.mkdir(parents=True)
    provenance = {
        "suite": "phase6_mechanism",
        "amendment": manifest.get("amendment", "A5"),
        "smoke": smoke,
        "git": git,
        "started": started,
        "finished": point(),
        "elapsed": timer.finish(),
        "command": sys.argv,
    }
    summary = {
        "schema_version": 1,
        "suite": "phase6_mechanism",
        "smoke": smoke,
        "scenarios": scenarios,
        "modes": list(MODES),
        "replay_checks": replay_checks,
        "e1_scenarios": part_a,
        "e1_seeded_families": part_b,
        "e1b_system_b_replay": part_c,
    }
    _save_json(output_dir / "provenance.json", provenance)
    _save_json(output_dir / "summary.json", summary)
    write_manifest(output_dir)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "examples/phase6/manifest.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--b-runs-root", type=Path, default=ROOT / ".runs")
    parser.add_argument("--allow-dirty", action="store_true", default=True)
    args = parser.parse_args(argv)
    summary = run_mechanism(_load_manifest(args.manifest), args.output, smoke=args.smoke, b_runs_root=args.b_runs_root, allow_dirty=args.allow_dirty)
    print(json.dumps({"scenarios": len(summary["e1_scenarios"]), "families": len(summary["e1_seeded_families"]), "b_variants": summary["e1b_system_b_replay"]["variants_evaluated"], "replay_checks": summary["replay_checks"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
