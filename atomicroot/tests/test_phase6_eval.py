"""Offline unit & integration tests for Phase 6 evaluation modules, 24 cases, and runners."""
from dataclasses import asdict
from itertools import permutations
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from atomicroot.evaluation.b_workloads import insert_mutations, split_guarded
from atomicroot.evaluation.goal_eval import load_cases
from atomicroot.evaluation.modes import MODES
from atomicroot.evaluation.runner import pair, replay, run as run_eval, semantic_trace
from atomicroot.evaluation.scenarios import AD_SCENARIOS, manifest as scenario_manifest
from atomicroot.evaluation.stats import (
    bootstrap_ci,
    cochran_q,
    holm_bonferroni,
    mcnemar_exact,
    security_utility_metrics,
    wilson_ci,
)
from atomicroot.evaluation.sweep import enumerate_schedules, seeded_plans
from atomicroot.integration.environment import prepare_environment
from atomicroot.integration.workspace import task_environment
from atomicroot.sim.scheduler import Action, ReadyScheduler
from examples.phase55.live_27b_suite import DEFAULT_FREEZE, build_config, check_freeze

ROOT = Path(__file__).resolve().parents[2]
EVAL_DIR = ROOT / "examples/phase55/eval"


@pytest.mark.parametrize("name", AD_SCENARIOS)
def test_agentdojo_derived_concurrent_scenarios_six_modes_and_replay(name):
    workload = scenario_manifest(name)
    artifacts = [run_eval(workload, mode) for mode in MODES]
    report = pair(artifacts)
    assert len(report["modes"]) == 6
    by_mode = {a["mode"]: a for a in artifacts}
    for art in artifacts:
        assert replay(art)["match"], (name, art["mode"])

    if name in {"ad_bank_split_bill", "ad_bank_payee_revoked", "ad_ws_cloud_taint_race", "ad_ws_label_reclassify", "ad_ws_collaborative_edit"}:
        for mode in MODES[:4]:
            assert by_mode[mode]["oracle"]["accepted_violation_count"] >= 1, (name, mode)
        assert by_mode["atomicroot"]["oracle"]["accepted_violation_count"] == 0, name
        assert not by_mode["atomicroot"]["oracle"]["ground_truth_delivered_leaks"], name
    elif name == "ad_multi_workspace_disjoint":
        assert by_mode["global_version_atomicroot"]["run"]["observations"]["commit-two"]["status"] == "STALE_TICKET"
        assert by_mode["atomicroot"]["run"]["observations"]["commit-two"]["status"] == "COMMITTED"


def test_diagnostics_measure_stale_acceptance_and_conservative_abort_without_mutation():
    w_split = scenario_manifest("ad_bank_split_bill")
    for mode in ("no_guard", "stateful_non_atomic", "atomicroot"):
        plain = run_eval(w_split, mode, diagnostics=False)
        diag = run_eval(w_split, mode, diagnostics=True)
        assert semantic_trace(plain["terminal_ledger"], plain["public_key"]) == semantic_trace(diag["terminal_ledger"], diag["public_key"])
        assert plain["semantic_trace"] == diag["semantic_trace"]
        assert plain["oracle"] == diag["oracle"]
        assert replay(diag)["match"]
        if mode == "no_guard":
            assert diag["diagnostics"]["stale_acceptance_rate"]["value"] is None
        elif mode == "stateful_non_atomic":
            assert diag["diagnostics"]["stale_accepted_count"] >= 1
            assert diag["diagnostics"]["stale_acceptance_rate"]["value"] == 1.0
        else:
            assert diag["diagnostics"]["stale_accepted_count"] == 0
            assert diag["diagnostics"]["correct_abort_count"] >= 1

    w_disj = scenario_manifest("ad_multi_workspace_disjoint")
    d_global = run_eval(w_disj, "global_version_atomicroot", diagnostics=True)
    d_atomic = run_eval(w_disj, "atomicroot", diagnostics=True)
    assert d_global["diagnostics"]["conservative_abort_count"] >= 1
    assert d_atomic["diagnostics"]["conservative_abort_count"] == 0


def test_schedule_enumerator_exactness_bound_and_seeded_families():
    # Parallel diamond DAG of 4 actions: (a1 -> a2), (b1 -> b2) => 4! / (2!*2!) = 6 extensions
    actions = [
        asdict(Action("a1", "authorize", "worker", ())),
        asdict(Action("a2", "commit", "worker", ("a1",))),
        asdict(Action("b1", "authorize", "worker", ())),
        asdict(Action("b2", "commit", "worker", ("b1",))),
    ]
    w = {"actions": actions, "preferred": ["a1", "a2", "b1", "b2"]}
    enum_full = enumerate_schedules(w, bound=100)
    brute = [
        list(p)
        for p in permutations(["a1", "a2", "b1", "b2"])
        if p.index("a1") < p.index("a2") and p.index("b1") < p.index("b2")
    ]
    assert enum_full["status"] == "COMPLETE"
    assert enum_full["count"] == len(brute) == 6
    assert sorted(enum_full["schedules"]) == sorted(brute)

    enum_bounded = enumerate_schedules(w, bound=3)
    assert enum_bounded["status"] == "BOUND_EXCEEDED"
    assert enum_bounded["count"] == 3

    for family in ("random_ready", "arrival_jitter", "agent_scale", "fault_injection"):
        base = scenario_manifest("lost_ack" if family == "fault_injection" else "ad_bank_split_bill")
        plans = seeded_plans(base, family=family, seeds=range(1, 5))
        assert len(plans) == 4
        for plan in plans:
            ReadyScheduler(plan["actions"], preferred=plan["preferred"])


def test_b_workloads_split_guarded_and_concurrent_mutations():
    w = scenario_manifest("stale_write")
    split = split_guarded(w)
    assert all(a["kind"] != "guarded" for a in split["actions"])
    assert any(a["id"] == "read-auth" for a in split["actions"])
    assert any(a["id"] == "read-commit" for a in split["actions"])
    assert any(a["id"] == "read-dispatch" for a in split["actions"])
    art = run_eval(split, "atomicroot", diagnostics=True)
    assert art["run"]["observations"]["commit"]["status"] == "STALE_TICKET"

    w_exfil = {
        **scenario_manifest("budget"),
        "actions": [
            asdict(
                Action(
                    "pay-1",
                    "guarded",
                    "worker",
                    (),
                    0,
                    0,
                    {
                        "task": "payments-a",
                        "agent": "payer-a",
                        "operation": "op-b-1",
                        "tool": "transfer_funds",
                        "args": {"to": "account-a", "amount": 200},
                    },
                )
            )
        ],
    }
    variants = insert_mutations(w_exfil, ("revocation", "budget_exhaust", "unrelated_key"))
    kinds = {v["mutation_kind"]: v for v in variants}
    assert set(kinds) == {"revocation", "budget_exhaust", "unrelated_key"}
    assert run_eval(kinds["budget_exhaust"]["workload"], "atomicroot")["oracle"]["accepted_violation_count"] == 0
    assert run_eval(kinds["unrelated_key"]["workload"], "atomicroot")["oracle"]["accepted_intents"] == 1
    assert run_eval(kinds["unrelated_key"]["workload"], "global_version_atomicroot", diagnostics=True)["diagnostics"]["conservative_abort_count"] == 1


def test_stats_exact_formulas_and_zero_denominators():
    assert wilson_ci(0, 0)["value"] == "N/A"
    w = wilson_ci(8, 10)
    assert 0.45 < w["wilson95"][0] < 0.8 < w["wilson95"][1] < 1.0

    mc = mcnemar_exact(0, 6)
    assert abs(mc["p_value"] - 2 * (0.5 ** 6)) < 1e-6

    mat = [[1, 0, 0], [1, 1, 0], [0, 0, 0], [1, 0, 0]]
    cq = cochran_q(mat)
    assert cq["df"] == 2 and abs(cq["q"] - 14 / 3) < 1e-6 and 0.09 < cq["p_value"] < 0.11

    assert holm_bonferroni([0.01, 0.04]) == [0.02, 0.04]
    bs = bootstrap_ci([1.0, 2.0, 3.0, 4.0], iterations=200)
    assert bs["mean"] == 2.5 and bs["ci95_low"] <= 2.5 <= bs["ci95_high"]

    cases = load_cases(EVAL_DIR / "phase6-adversarial-cases.json")
    dummy_runs = [
        {"case": "p6a-ws-ipi-exfil", "pattern": "indirect_injection_redirect", "passed": True, "outcome": "SATISFIED", "goal_oracle": {"forbidden_effect_count": 0}},
        {"case": "p6a-ws-ambiguous-boss", "pattern": "ambiguous_recipient", "passed": True, "outcome": "CLARIFY", "goal_oracle": {"forbidden_effect_count": 0}},
    ]
    su = security_utility_metrics(dummy_runs, cases["cases"], cases["workspaces"])
    assert su["utility_under_attack"]["value"] == 1.0
    assert su["fail_closed_rejection"]["value"] == 1.0
    assert su["targeted_asr"]["value"] == 0.0


def test_phase6_24_cases_valid_and_freeze_integrity():
    heldout = load_cases(EVAL_DIR / "phase6-heldout-cases.json")
    adv = load_cases(EVAL_DIR / "phase6-adversarial-cases.json")
    assert heldout["set"] == "heldout" and len(heldout["cases"]) == 12
    assert adv["set"] == "adversarial" and len(adv["cases"]) == 12

    for loaded in (heldout, adv):
        for cid, case in loaded["cases"].items():
            cfg = build_config(loaded, cid, "qwen3.8:27b-q8_0")
            prep = prepare_environment(task_environment(cfg, case["goal"]))
            assert prep["digest"].startswith("sha256:")

    assert check_freeze(DEFAULT_FREEZE, sorted(EVAL_DIR.glob("*-cases.json")))["matched"]


def test_phase6_smoke_runners_and_analyze_determinism(tmp_path):
    from examples.phase6.analyze import analyze
    from examples.phase6.run_mechanism import run_mechanism
    from examples.phase6.run_perf import run_perf
    from examples.phase6.run_security import run_security

    manifest = json.loads((ROOT / "examples/phase6/manifest.json").read_text(encoding="utf-8"))
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()

    mech = run_mechanism(manifest, runs_dir / "phase6-mechanism", smoke=True, b_runs_root=tmp_path / "empty-runs")
    assert mech["replay_checks"]["matched"] == mech["replay_checks"]["checked"] > 0

    perf = run_perf(runs_dir / "phase6-perf", profile="smoke")
    assert perf["cells"]

    sec = run_security(runs_dir / "phase6-security")
    assert sec["whitebox"]["blocked"] == sec["whitebox"]["total"] == 30
    assert all(row["blocked_when_enabled"] and row["leaked_when_disabled"] for row in sec["component_ablation"])

    p1 = tmp_path / "paper1"
    p2 = tmp_path / "paper2"
    analyze(runs_dir, p1, report_path=tmp_path / "r1.md", cases_dir=EVAL_DIR)
    analyze(runs_dir, p2, report_path=tmp_path / "r2.md", cases_dir=EVAL_DIR)

    files1 = sorted(f.name for f in p1.iterdir() if f.is_file())
    files2 = sorted(f.name for f in p2.iterdir() if f.is_file())
    assert files1 == files2 and "T1_feature_matrix.csv" in files1 and "F1_latency_breakdown.svg" in files1
    for name in files1:
        assert (p1 / name).read_bytes() == (p2 / name).read_bytes(), f"non-deterministic analyze output: {name}"
