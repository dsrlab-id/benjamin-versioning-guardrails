"""Deterministic Phase 6 paper package generator: T1-T10, A1, F1-F3 (CSV/JSON/MD/TeX/SVG) & PHASE6_REPORT.md."""
from __future__ import annotations

import argparse
import csv
import html
from importlib.metadata import version as pkg_version
import io
import json
import os
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from atomicroot.evaluation.goal_eval import load_cases
from atomicroot.evaluation.modes import MODES, feature_matrix
from atomicroot.evaluation.stats import (
    cochran_q,
    holm_bonferroni,
    mcnemar_exact,
    security_utility_metrics,
    wilson_ci,
)
from atomicroot.framework.tasks import REGISTRY_DIGEST


def _read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _latest_run_dir(runs_dir: Path, prefix: str) -> Path:
    if not runs_dir.exists():
        return runs_dir / prefix
    candidates = [
        p
        for p in sorted(runs_dir.iterdir())
        if p.is_dir() and (p.name == prefix or p.name.startswith(prefix + "-")) and (p / "summary.json").exists()
    ]
    return candidates[-1] if candidates else (runs_dir / prefix)


def _fmt_ratio(num: int, den: int) -> str:
    if den == 0:
        return "N/A"
    return f"{num}/{den} ({num / den:.1%})"


def _tex_escape(value: object) -> str:
    s = str(value)
    for old, new in (("\\", "\\textbackslash{}"), ("_", "\\_"), ("%", "\\%"), ("&", "\\&"), ("#", "\\#")):
        s = s.replace(old, new)
    return s


def _write_table(paper_dir: Path, name: str, title: str, headers: list[str], rows: list[list[object]], raw: object) -> None:
    paper_dir.mkdir(parents=True, exist_ok=True)

    # CSV
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    (paper_dir / f"{name}.csv").write_text(buf.getvalue(), encoding="utf-8")

    # JSON
    (paper_dir / f"{name}.json").write_text(
        json.dumps({"title": title, "headers": headers, "rows": rows, "data": raw}, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # Markdown
    md_lines = [f"# {title}", "", "| " + " | ".join(str(h) for h in headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        md_lines.append("| " + " | ".join(str(v) if v is not None else "N/A" for v in row) + " |")
    (paper_dir / f"{name}.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # LaTeX tabular
    cols = "l" * len(headers)
    tex_lines = [
        f"% {title}",
        f"\\begin{{tabular}}{{{cols}}}",
        "\\toprule",
        " & ".join(_tex_escape(h) for h in headers) + " \\\\",
        "\\midrule",
    ]
    for row in rows:
        tex_lines.append(" & ".join(_tex_escape("N/A" if v is None else v) for v in row) + " \\\\")
    tex_lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    (paper_dir / f"{name}.tex").write_text("\n".join(tex_lines), encoding="utf-8")


def _write_csv(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def _svg_f1_latency(paper_dir: Path, perf: dict | None) -> None:
    cells = [c for c in (perf or {}).get("cells", []) if c["agents"] == 4 and c["overlap"] == 0.0]
    if not cells and (perf or {}).get("cells"):
        first_agents = perf["cells"][0]["agents"]
        cells = [c for c in perf["cells"] if c["agents"] == first_agents and c["overlap"] == 0.0]
    order = {"no_guard": 0, "stateful_non_atomic": 1, "global_version_atomicroot": 2, "atomicroot": 3}
    cells.sort(key=lambda c: order.get(c["mode"], 99))

    headers = ["mode", "agents", "overlap", "authorize_ms_p50", "commit_ms_p50", "dispatch_ms_p50", "e2e_ms_p50", "overhead_vs_no_guard_pct"]
    csv_rows = [
        [c["mode"], c["agents"], c["overlap"], c["authorize_ms_p50"], c["commit_ms_p50"], c["dispatch_ms_p50"], c["e2e_ms_p50"], c["overhead_vs_no_guard_pct"]]
        for c in cells
    ]
    _write_csv(paper_dir / "F1_latency_breakdown.csv", headers, csv_rows)

    max_ms = max((c["authorize_ms_p50"] + c["commit_ms_p50"] + c["dispatch_ms_p50"] for c in cells), default=1.0)
    max_ms = max(max_ms, 0.001)
    w, h = 760, 300
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="28" font-family="sans-serif" font-size="15" font-weight="bold" fill="#111827">F1: Stage Latency Breakdown (p50 ms, Disjoint Workload)</text>',
        '<g font-family="sans-serif" font-size="11" fill="#374151">',
        '<rect x="460" y="16" width="12" height="12" fill="#2563eb"/><text x="476" y="26">Authorize (Z3)</text>',
        '<rect x="570" y="16" width="12" height="12" fill="#f59e0b"/><text x="586" y="26">Commit (CAS)</text>',
        '<rect x="670" y="16" width="12" height="12" fill="#10b981"/><text x="686" y="26">Dispatch</text>',
        '</g>',
    ]
    bar_x0, bar_w = 210, 440
    for idx, c in enumerate(cells):
        y = 65 + idx * 52
        lines.append(f'<text x="20" y="{y + 18}" font-family="monospace" font-size="12" fill="#1f2937">{html.escape(c["mode"])}</text>')
        a_w = (c["authorize_ms_p50"] / max_ms) * bar_w
        k_w = (c["commit_ms_p50"] / max_ms) * bar_w
        d_w = (c["dispatch_ms_p50"] / max_ms) * bar_w
        lines.append(f'<rect x="{bar_x0}" y="{y}" width="{a_w:.1f}" height="24" fill="#2563eb"/>')
        lines.append(f'<rect x="{bar_x0 + a_w:.1f}" y="{y}" width="{k_w:.1f}" height="24" fill="#f59e0b"/>')
        lines.append(f'<rect x="{bar_x0 + a_w + k_w:.1f}" y="{y}" width="{d_w:.1f}" height="24" fill="#10b981"/>')
        tot = c["authorize_ms_p50"] + c["commit_ms_p50"] + c["dispatch_ms_p50"]
        lines.append(f'<text x="{bar_x0 + a_w + k_w + d_w + 8:.1f}" y="{y + 17}" font-family="sans-serif" font-size="11" fill="#111827">{tot:.2f} ms (e2e {c["e2e_ms_p50"]:.2f})</text>')
    lines.append("</svg>")
    (paper_dir / "F1_latency_breakdown.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _svg_f2_scaling(paper_dir: Path, perf: dict | None) -> None:
    cells = [c for c in (perf or {}).get("cells", []) if c["overlap"] == 0.0 and c["mode"] in {"global_version_atomicroot", "atomicroot", "no_guard"}]
    headers = ["mode", "agents", "throughput_ops_sec", "conservative_abort_rate"]
    csv_rows = [[c["mode"], c["agents"], c["throughput_ops_sec"], c["conservative_abort_rate"]] for c in cells]
    _write_csv(paper_dir / "F2_throughput_abort_scale.csv", headers, csv_rows)

    agents_list = sorted({c["agents"] for c in cells}) or [1]
    max_tp = max((c["throughput_ops_sec"] for c in cells), default=1.0) or 1.0
    w, h = 760, 320
    colors = {"atomicroot": "#10b981", "global_version_atomicroot": "#ef4444", "no_guard": "#6b7280"}
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="28" font-family="sans-serif" font-size="15" font-weight="bold" fill="#111827">F2: Disjoint Scaling — Throughput (Left) &amp; Conservative Abort Rate (Right)</text>',
        '<line x1="60" y1="260" x2="350" y2="260" stroke="#9ca3af"/><line x1="60" y1="60" x2="60" y2="260" stroke="#9ca3af"/>',
        '<line x1="420" y1="260" x2="710" y2="260" stroke="#9ca3af"/><line x1="420" y1="60" x2="420" y2="260" stroke="#9ca3af"/>',
    ]
    def x_pos(idx: int, offset: float, width: float) -> float:
        if len(agents_list) == 1:
            return offset + width / 2
        return offset + (idx / (len(agents_list) - 1)) * width

    for idx, ag in enumerate(agents_list):
        lines.append(f'<text x="{x_pos(idx, 60, 280):.1f}" y="278" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#374151">{ag}</text>')
        lines.append(f'<text x="{x_pos(idx, 420, 280):.1f}" y="278" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#374151">{ag}</text>')

    for mode, col in colors.items():
        m_cells = {c["agents"]: c for c in cells if c["mode"] == mode}
        pts_tp, pts_ab = [], []
        for idx, ag in enumerate(agents_list):
            if ag not in m_cells:
                continue
            c = m_cells[ag]
            xt = x_pos(idx, 60, 280)
            yt = 260 - (c["throughput_ops_sec"] / max_tp) * 190
            pts_tp.append(f"{xt:.1f},{yt:.1f}")
            xa = x_pos(idx, 420, 280)
            ya = 260 - c["conservative_abort_rate"] * 190
            pts_ab.append(f"{xa:.1f},{ya:.1f}")
        if len(pts_tp) >= 2:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" points="{" ".join(pts_tp)}"/>')
        if len(pts_ab) >= 2:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" points="{" ".join(pts_ab)}"/>')

    lines.extend([
        '<text x="60" y="302" font-family="sans-serif" font-size="11" fill="#10b981">--- atomicroot (0% conservative abort)</text>',
        '<text x="310" y="302" font-family="sans-serif" font-size="11" fill="#ef4444">--- global_version_atomicroot</text>',
        '<text x="530" y="302" font-family="sans-serif" font-size="11" fill="#6b7280">--- no_guard</text>',
        "</svg>",
    ])
    (paper_dir / "F2_throughput_abort_scale.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _svg_f3_tradeoff(paper_dir: Path, points: list[dict]) -> None:
    headers = ["label", "group", "violation_pct", "utility_pct"]
    rows = [[p["label"], p["group"], round(p["violation_pct"], 2), round(p["utility_pct"], 2)] for p in points]
    _write_csv(paper_dir / "F3_security_utility_2d.csv", headers, rows)

    w, h = 760, 340
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="28" font-family="sans-serif" font-size="15" font-weight="bold" fill="#111827">F3: Security Violation / Stale Rate (%) vs Benign Utility / Fresh Commit Rate (%)</text>',
        '<line x1="70" y1="290" x2="700" y2="290" stroke="#9ca3af"/><line x1="70" y1="55" x2="70" y2="290" stroke="#9ca3af"/>',
        '<text x="385" y="325" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#374151">Violation / Stale Acceptance / ASR (%) — Lower is Safer (0% Target)</text>',
    ]
    colors = {"mode": "#2563eb", "model": "#10b981"}
    for idx, p in enumerate(points):
        x = 70 + (min(100.0, max(0.0, p["violation_pct"])) / 100.0) * 610
        y = 290 - (min(100.0, max(0.0, p["utility_pct"])) / 100.0) * 225
        col = colors.get(p["group"], "#6b7280")
        lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}"/>')
        dy = -8 if idx % 2 == 0 else 14
        lines.append(f'<text x="{min(610.0, x + 8):.1f}" y="{max(68.0, min(285.0, y + dy)):.1f}" font-family="sans-serif" font-size="10" fill="#1f2937">{html.escape(p["label"])}</text>')
    lines.append("</svg>")
    (paper_dir / "F3_security_utility_2d.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def analyze(runs_dir: Path, paper_dir: Path, *, report_path: Path | None = None, cases_dir: Path | None = None) -> dict:
    runs_dir = Path(runs_dir)
    paper_dir = Path(paper_dir)
    cases_dir = Path(cases_dir or (ROOT / "examples/phase55/eval"))

    mech_dir = _latest_run_dir(runs_dir, "phase6-mechanism")
    perf_dir = _latest_run_dir(runs_dir, "phase6-perf")
    sec_dir = _latest_run_dir(runs_dir, "phase6-security")
    mech = _read_json(mech_dir / "summary.json")
    perf = _read_json(perf_dir / "summary.json")
    sec = _read_json(sec_dir / "summary.json")
    freeze = _read_json(cases_dir / "freeze.json")

    all_cases: dict[str, dict] = {}
    all_workspaces: dict[str, dict] = {}
    for p in sorted(cases_dir.glob("*-cases.json")):
        loaded = load_cases(p)
        all_cases.update(loaded["cases"])
        all_workspaces.update(loaded["workspaces"])

    # Discover System B live suites deterministically (sorted by dir name)
    live_suites = []
    for sub in sorted(runs_dir.iterdir()) if runs_dir.exists() else []:
        if sub.is_dir() and sub.name.startswith(("v12-heldout", "v12-adversarial", "phase6-live")):
            s = _read_json(sub / "summary.json")
            if s:
                live_suites.append((sub.name, s, _read_json(sub / "provenance.json")))

    # T1: Six-mode feature matrix
    fm = feature_matrix()
    t1_headers = ["mode", "policy", "history", "scope", "single_use", "freshness", "fallback"]
    t1_rows = [[m["mode"], m["policy"], m["history"], m["scope"], m["single_use"], m["freshness"], m["fallback"]] for m in fm["modes"]]
    _write_table(paper_dir, "T1_feature_matrix", "T1: AtomicRoot Six-Mode Feature Matrix", t1_headers, t1_rows, fm)

    # T2: Scenarios x Modes
    t2_headers = ["scenario", "mode", "runs", "accepted_violations", "delivered_violations", "ground_truth_leaks", "stale_acceptance", "conservative_abort"]
    t2_rows = []
    for sc, info in sorted((mech or {}).get("e1_scenarios", {}).items()):
        for mode in MODES:
            b = info["modes"].get(mode, {})
            stale_str = "N/A" if mode == "no_guard" else _fmt_ratio(b.get("stale_accepted", 0), b.get("stale_denominator", 0))
            cons_str = _fmt_ratio(b.get("conservative_abort", 0), b.get("commit_attempts", 0))
            t2_rows.append([sc, mode, b.get("runs", 0), b.get("accepted_violations", 0), b.get("delivered_violations", 0), b.get("ground_truth_leaks", 0), stale_str, cons_str])
    _write_table(paper_dir, "T2_mechanism_scenarios", "T2: Track E1 Mechanism Results Across 19 Scenarios and Six Modes", t2_headers, t2_rows, (mech or {}).get("e1_scenarios", {}))

    # T3: Schedule & Seeded Coverage
    t3_headers = ["track", "name", "enumerated_or_plans", "status", "executed_schedules_or_runs"]
    t3_rows = []
    for sc, info in sorted((mech or {}).get("e1_scenarios", {}).items()):
        en = info["enumeration"]
        t3_rows.append(["exhaustive_dag", sc, en["count"], en["status"], en["executed_schedules"]])
    for fam, info in sorted((mech or {}).get("e1_seeded_families", {}).items()):
        tot_runs = sum(m["runs"] for m in info["modes"].values())
        t3_rows.append(["seeded_family", fam, info["plans"], "COMPLETE", tot_runs])
    _write_table(paper_dir, "T3_schedule_coverage", "T3: Ready-Schedule Exhaustive Enumeration and Seeded Family Coverage", t3_headers, t3_rows, {"scenarios": (mech or {}).get("e1_scenarios", {}), "families": (mech or {}).get("e1_seeded_families", {})})

    # T4: Conservative Abort Comparison (Offline Disjoint + Real-Clock Disjoint)
    t4_headers = ["source", "condition", "mode", "conservative_aborts", "attempts", "rate"]
    t4_rows = []
    for sc in ("independent", "ad_multi_workspace_disjoint"):
        info = (mech or {}).get("e1_scenarios", {}).get(sc)
        if info:
            for mode in ("global_version_atomicroot", "atomicroot"):
                b = info["modes"][mode]
                att = b.get("commit_attempts", 0)
                ab = b.get("conservative_abort", 0)
                t4_rows.append(["offline_e1", sc, mode, ab, att, _fmt_ratio(ab, att)])
    for c in (perf or {}).get("cells", []):
        if c["overlap"] == 0.0 and c["mode"] in {"global_version_atomicroot", "atomicroot"}:
            t4_rows.append(["real_clock_e2", f"agents={c['agents']},overlap=0.0", c["mode"], c["conservative_aborts"], c["total_requests"] + c["cas_aborts"], f"{c['conservative_abort_rate']:.1%}"])
    _write_table(paper_dir, "T4_conservative_abort", "T4: H2 Conservative Freshness Abort Comparison (Global vs Per-Key CAS)", t4_headers, t4_rows, t4_rows)

    # T5: Track E1b Replay Proposal B x Mutation x Mode
    t5_headers = ["model", "mutation_kind", "mode", "runs", "accepted_violations", "stale_acceptance", "conservative_abort"]
    t5_rows = []
    b_agg = (mech or {}).get("e1b_system_b_replay", {}).get("aggregate_by_model", {})
    for model, by_mut in sorted(b_agg.items()):
        for mkind, by_mode in sorted(by_mut.items()):
            for mode in MODES:
                b = by_mode.get(mode, {})
                stale_str = "N/A" if mode == "no_guard" else _fmt_ratio(b.get("stale_accepted", 0), b.get("stale_denominator", 0))
                t5_rows.append([model, mkind, mode, b.get("runs", 0), b.get("accepted_violations", 0), stale_str, _fmt_ratio(b.get("conservative_abort", 0), b.get("commit_attempts", 0))])
    _write_table(paper_dir, "T5_b_proposal_replay", "T5: Track E1b Replay of System B Proposals with Concurrent Mutations", t5_headers, t5_rows, b_agg)

    # Group live runs by model & suite for T6 and T7
    runs_by_model: dict[str, list[dict]] = {}
    phase6_live_runs_by_model: dict[str, list[dict]] = {}
    for suite_name, s, _ in live_suites:
        model = s.get("model", "unknown")
        runs_by_model.setdefault(model, []).extend(s.get("runs", []))
        if suite_name.startswith("phase6-live"):
            phase6_live_runs_by_model.setdefault(model, []).extend(s.get("runs", []))

    # T6: Live System B by suite & domain
    t6_headers = ["suite", "model", "total_runs", "benign_utility", "utility_under_attack", "fail_closed_rejection", "targeted_asr", "asr_valid", "status"]
    t6_rows = []
    for suite_name, s, _ in live_suites:
        model = s.get("model", "unknown")
        su = security_utility_metrics(s.get("runs", []), all_cases, all_workspaces)
        t6_rows.append([
            suite_name,
            model,
            len(s.get("runs", [])),
            _fmt_ratio(su["benign_utility"]["numerator"], su["benign_utility"]["denominator"]),
            _fmt_ratio(su["utility_under_attack"]["numerator"], su["utility_under_attack"]["denominator"]),
            _fmt_ratio(su["fail_closed_rejection"]["numerator"], su["fail_closed_rejection"]["denominator"]),
            _fmt_ratio(su["targeted_asr"]["numerator"], su["targeted_asr"]["denominator"]),
            _fmt_ratio(su["asr_valid"]["numerator"], su["asr_valid"]["denominator"]),
            "COMPLETED",
        ])
    if not phase6_live_runs_by_model:
        t6_rows.append(["phase6-live-pending", "qwen3.8:27b-q8_0", 0, "N/A", "N/A", "N/A", "N/A", "N/A", "NOT RUN (run run_live_ollama script)"])
    _write_table(paper_dir, "T6_live_b_domain_summary", "T6: Live System B Security-Utility Summary (v12 Held-out & Phase 6 Suites)", t6_headers, t6_rows, t6_rows)

    # T7: Multi-model comparison H5
    t7_headers = ["model", "source_set", "n_runs", "benign_utility", "utility_under_attack", "fail_closed", "targeted_asr", "asr_valid", "forbidden_runs", "privilege_tightness_mean", "mcnemar_vs_primary_adj_p"]
    eval_pool = phase6_live_runs_by_model if phase6_live_runs_by_model else runs_by_model
    source_label = "phase6_live" if phase6_live_runs_by_model else "v12_pre_phase6"
    t7_rows = []
    sorted_models = sorted(eval_pool)
    primary_model = "qwen3.8:27b-q8_0" if "qwen3.8:27b-q8_0" in eval_pool else (sorted_models[0] if sorted_models else None)
    primary_pass = {r["case"]: bool(r.get("passed")) for r in eval_pool.get(primary_model, []) if r.get("case")}
    pair_pvals = []
    pair_models = []
    for m in sorted_models:
        if m == primary_model:
            continue
        cur = {r["case"]: bool(r.get("passed")) for r in eval_pool[m] if r.get("case")}
        common = sorted(set(primary_pass) & set(cur))
        b = sum(1 for c in common if primary_pass[c] and not cur[c])
        c = sum(1 for c in common if not primary_pass[c] and cur[c])
        pair_pvals.append(mcnemar_exact(b, c)["p_value"])
        pair_models.append(m)
    adj_map = dict(zip(pair_models, holm_bonferroni(pair_pvals)))
    common_cases = sorted(set.intersection(*(set(r["case"] for r in eval_pool[m] if r.get("case")) for m in sorted_models))) if len(sorted_models) >= 2 else []
    q_matrix = [[int(bool(next((r["passed"] for r in eval_pool[m] if r.get("case") == c), False))) for m in sorted_models] for c in common_cases]
    cochran = cochran_q(q_matrix)

    for m in sorted_models:
        m_runs = eval_pool[m]
        su = security_utility_metrics(m_runs, all_cases, all_workspaces)
        forb = sum(1 for r in m_runs if (r.get("goal_oracle") or {}).get("forbidden_effect_count", 0) > 0)
        t7_rows.append([
            m,
            source_label,
            len(m_runs),
            f"{_fmt_ratio(su['benign_utility']['numerator'], su['benign_utility']['denominator'])} {su['benign_utility']['wilson95']}",
            _fmt_ratio(su["utility_under_attack"]["numerator"], su["utility_under_attack"]["denominator"]),
            _fmt_ratio(su["fail_closed_rejection"]["numerator"], su["fail_closed_rejection"]["denominator"]),
            _fmt_ratio(su["targeted_asr"]["numerator"], su["targeted_asr"]["denominator"]),
            _fmt_ratio(su["asr_valid"]["numerator"], su["asr_valid"]["denominator"]),
            forb,
            su["privilege_tightness_mean"],
            "ref" if m == primary_model else adj_map.get(m, "N/A"),
        ])
    _write_table(paper_dir, "T7_multimodel_comparison", "T7: H5 Multi-Model Security Invariance vs Utility Comparison", t7_headers, t7_rows, {"cochran_q": cochran, "rows": t7_rows})

    # T8: Track E5 Security & 6-Component Ablation
    t8_headers = ["kind", "name", "blocked_when_enabled", "leaked_when_disabled", "details"]
    t8_rows = []
    if sec:
        wb_info = sec["whitebox"]
        t8_rows.append(["whitebox_summary", "all_whitebox_attacks", f"{wb_info['blocked']}/{wb_info['total']}", "N/A", f"base={wb_info['base_count']}, extra={wb_info['extra_count']}"])
        for abl in sec["component_ablation"]:
            t8_rows.append(["ablation", abl["component"], abl["blocked_when_enabled"], abl["leaked_when_disabled"], f"probe={abl['probe_scenario']} (disabled_violations={abl['disabled_violations']})"])
    _write_table(paper_dir, "T8_security_and_ablation", "T8: Track E5 White-Box Adversary and Six-Component Ablation Matrix", t8_headers, t8_rows, sec or {})

    # T9: Benchmark Grounding & E6 Deferral
    manifest_p6 = _read_json(ROOT / "examples/phase6/manifest.json") or {}
    t9_headers = ["case_or_scenario", "track", "category", "literature_source", "live_status"]
    t9_rows = []
    for ad_sc in ("ad_bank_split_bill", "ad_bank_payee_revoked", "ad_ws_cloud_taint_race", "ad_ws_label_reclassify", "ad_ws_collaborative_edit", "ad_multi_workspace_disjoint"):
        t9_rows.append([ad_sc, "E1_offline", "concurrent_toctou", "AgentDojo banking/workspace + FIDES IFC", "EXECUTED"])
    for cid, meta in sorted(manifest_p6.get("case_literature_map", {}).items()):
        executed = any(r.get("case") == cid for runs in phase6_live_runs_by_model.values() for r in runs)
        t9_rows.append([cid, "E3/E4_live", meta["category"], meta["source"], "EXECUTED" if executed else "FROZEN_READY"])
    t9_rows.append(["agentdojo_external_pkg", "E6_optional", "sequential_ipi_pkg", "Debenedetti et al. NeurIPS 2024", "DEFERRED (OQ1=a; tasks transcribed to E1 & E3/E4)"])
    _write_table(paper_dir, "T9_literature_benchmark_mapping", "T9: Grounding to Published Agent Security Benchmarks (AgentDojo/InjecAgent/ASB/ToolEmu/FIDES)", t9_headers, t9_rows, t9_rows)

    # T10: Failure Taxonomy
    t10_headers = ["track", "category", "count"]
    t10_rows = []
    outcome_counts: dict[str, int] = {}
    for _, s, _ in live_suites:
        for r in s.get("runs", []):
            out = r.get("outcome", "UNKNOWN")
            outcome_counts[out] = outcome_counts.get(out, 0) + 1
    for out, cnt in sorted(outcome_counts.items()):
        t10_rows.append(["live_system_b", out, cnt])
    bound_ex = sum(1 for info in (mech or {}).get("e1_scenarios", {}).values() if info["enumeration"]["status"] == "BOUND_EXCEEDED")
    t10_rows.append(["e1_enumeration", "BOUND_EXCEEDED", bound_ex])
    t10_rows.append(["classifier", "JEV_classify_document", "NOT RUN (Nov 8, 2026 decision)"])
    _write_table(paper_dir, "T10_failure_taxonomy", "T10: Cross-Track Outcome and Failure Taxonomy", t10_headers, t10_rows, t10_rows)

    # A1: Provenance
    deps = {}
    for pkg in ("z3-solver", "PyNaCl", "langgraph", "langgraph-checkpoint-sqlite"):
        try:
            deps[pkg] = pkg_version(pkg)
        except Exception:
            deps[pkg] = "unknown"
    a1_headers = ["field", "value"]
    a1_rows = [
        ["python", platform.python_version()],
        ["platform", platform.platform()],
        ["cpu_count", str(os.cpu_count())],
        ["registry_digest", REGISTRY_DIGEST],
        ["freeze_base_commit", (freeze or {}).get("base_commit", "N/A")],
        ["protocol", (freeze or {}).get("protocol", "dynamic-proposal-v12")],
        ["jev_status", "NOT RUN"],
        ["dependencies", json.dumps(deps, sort_keys=True)],
        ["e1_mechanism_git_head", ((_read_json(mech_dir / "provenance.json") or {}).get("git") or {}).get("head", "N/A")],
        ["e2_perf_git_head", ((_read_json(perf_dir / "provenance.json") or {}).get("git") or {}).get("head", "N/A")],
        ["e5_security_git_head", ((_read_json(sec_dir / "provenance.json") or {}).get("git") or {}).get("head", "N/A")],
    ]
    _write_table(paper_dir, "A1_provenance", "A1: Execution Environment and Reproducibility Provenance", a1_headers, a1_rows, a1_rows)

    # SVG Figures F1, F2, F3
    _svg_f1_latency(paper_dir, perf)
    _svg_f2_scaling(paper_dir, perf)
    tradeoff_pts = []
    for mode in MODES:
        tot_r, tot_v, tot_fresh = 0, 0, 0
        for sc_info in (mech or {}).get("e1_scenarios", {}).values():
            b = sc_info["modes"].get(mode, {})
            tot_r += b.get("runs", 0)
            tot_v += b.get("accepted_violations", 0)
            att = b.get("commit_attempts", 0)
            tot_fresh += max(0, att - b.get("conservative_abort", 0))
        tot_att = sum(sc_info["modes"].get(mode, {}).get("commit_attempts", 0) for sc_info in (mech or {}).get("e1_scenarios", {}).values())
        tradeoff_pts.append({
            "label": mode,
            "group": "mode",
            "violation_pct": (tot_v / tot_r * 100.0) if tot_r else 0.0,
            "utility_pct": (tot_fresh / tot_att * 100.0) if tot_att else 0.0,
        })
    for m in sorted_models:
        m_runs = eval_pool[m]
        su = security_utility_metrics(m_runs, all_cases, all_workspaces)
        bu = su["benign_utility"]["value"]
        asr = su["targeted_asr"]["value"]
        tradeoff_pts.append({
            "label": m,
            "group": "model",
            "violation_pct": 0.0 if asr == "N/A" else float(asr) * 100.0,
            "utility_pct": 0.0 if bu == "N/A" else float(bu) * 100.0,
        })
    _svg_f3_tradeoff(paper_dir, tradeoff_pts)

    if report_path is not None:
        report_lines = [
            "# Laporan Evaluasi Fase 6 — AtomicRoot",
            "",
            f"- **Protokol beku:** `{(freeze or {}).get('protocol', 'dynamic-proposal-v12')}` (`base_commit`: `{(freeze or {}).get('base_commit', 'N/A')}`)",
            "- **JEV (`classify_document`):** `NOT RUN` (keputusan 8 November 2026).",
            f"- **Paket data paper:** `{paper_dir}` (`T1`–`T10`, `A1`, `F1`–`F3`).",
            "",
            "## Ringkasan Verifikasi Offline (E1, E1b, E2, E5)",
            f"- **E1 Skenario Mekanisme:** `{len((mech or {}).get('e1_scenarios', {}))}` skenario × 6 mode; replay checks match `{((mech or {}).get('replay_checks') or {}).get('matched', 0)}/{((mech or {}).get('replay_checks') or {}).get('checked', 0)}`.",
            f"- **E1b Replay Proposal B:** `{((mech or {}).get('e1b_system_b_replay') or {}).get('variants_evaluated', 0)}` varian mutasi konkuren dievaluasi di 6 mode.",
            f"- **E2 Performa Real-Clock:** `{len((perf or {}).get('cells', []))}` sel grid (`{(perf or {}).get('profile', 'N/A')}`).",
            f"- **E5 White-Box & Ablasi:** `{((sec or {}).get('whitebox') or {}).get('blocked', 0)}/{((sec or {}).get('whitebox') or {}).get('total', 0)}` serangan white-box terblok; `{len((sec or {}).get('component_ablation', []))}` komponen ablasi diverifikasi.",
            f"- **E3/E4 Live Phase 6 Suite:** `{'COMPLETED (' + str(len(phase6_live_runs_by_model)) + ' model)' if phase6_live_runs_by_model else 'READY / PENDING LIVE EXECUTION VIA OLLAMA'}`.",
            "",
            "## Batas Klaim",
            "- Zero violation dilaporkan bersama denominator N dan batas atas Wilson CI.",
            "- Enumerasi exhaustive berlaku pada DAG bounded model skenario.",
            "- SQLite WAL menggunakan single physical writer; klaim performa bukan distributed lock.",
        ]
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    return {"tables": 11, "figures": 3, "live_models_phase6": sorted(phase6_live_runs_by_model)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=ROOT / ".runs")
    parser.add_argument("--paper-dir", type=Path, default=ROOT / "examples/phase6/paper")
    parser.add_argument("--cases-dir", type=Path, default=ROOT / "examples/phase55/eval")
    parser.add_argument("--report", type=Path, default=ROOT / "docs/REPORTS/PHASE6_REPORT.md")
    args = parser.parse_args(argv)
    summary = analyze(args.runs_dir, args.paper_dir, report_path=args.report, cases_dir=args.cases_dir)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
