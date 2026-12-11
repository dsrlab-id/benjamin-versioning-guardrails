"""Deterministic Phase 6 paper package generator: T1-T11, A1, F1-F3 (CSV/JSON/MD/TeX/SVG) & PHASE6_REPORT.md."""
from __future__ import annotations

import argparse
import csv
import html
from importlib.metadata import version as pkg_version
import io
import json
import math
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


def select_canonical_live_suites(runs_dir: Path) -> tuple[list[tuple[str, str, Path, dict, dict | None]], list[dict]]:
    """Pick 1 canonical suite per (model, set) for phase6-live-* plus canonical v12 suites."""
    canonical: list[tuple[str, str, Path, dict, dict | None]] = []
    excluded: list[dict] = []
    if not runs_dir.exists():
        return canonical, excluded

    grouped_p6: dict[tuple[str, str], list[dict]] = {}
    for sub in sorted(runs_dir.iterdir()):
        if not sub.is_dir():
            continue
        s = _read_json(sub / "summary.json")
        if not s:
            continue
        prov = _read_json(sub / "provenance.json")
        if sub.name in {"v12-heldout-v2", "v12-adversarial-v2"}:
            canonical.append((sub.name, "v12_pre_phase6", sub, s, prov))
        elif sub.name.startswith("phase6-live-"):
            model = s.get("model", "unknown")
            set_name = s.get("set") or ("adversarial" if "-adversarial-" in sub.name else "heldout")
            runs = s.get("runs", [])
            infra_errors = sum(1 for r in runs if r.get("outcome") == "INFRA_ERROR")
            grouped_p6.setdefault((model, set_name), []).append({
                "name": sub.name,
                "path": sub,
                "summary": s,
                "prov": prov,
                "infra_errors": infra_errors,
                "n_runs": len(runs),
            })

    for (model, set_name), items in sorted(grouped_p6.items()):
        best = max(items, key=lambda c: (c["infra_errors"] == 0, -c["infra_errors"], c["n_runs"], c["name"]))
        canonical.append((best["name"], "phase6_live", best["path"], best["summary"], best["prov"]))
        for item in items:
            if item["name"] != best["name"]:
                excluded.append({
                    "suite": item["name"],
                    "model": model,
                    "set": set_name,
                    "infra_errors": item["infra_errors"],
                    "n_runs": item["n_runs"],
                    "reason": f"superseded by {best['name']}",
                })
    canonical.sort(key=lambda row: row[0])
    return canonical, excluded


def classify_planner_invalid(suite_dir: Path, run_entry: dict) -> str | None:
    """Distinguish host entitlement/grounding rejections from schema/grammar malformation."""
    if run_entry.get("outcome") != "PLANNER_INVALID":
        return None
    run_id = run_entry.get("run_id")
    texts: list[str] = []
    if run_id:
        run_dir = suite_dir / run_id
        pp = _read_json(run_dir / "proposal-preview.json") or {}
        for err in pp.get("errors") or pp.get("validation_errors") or []:
            if isinstance(err, dict):
                texts.append(str(err.get("error", "")))
            else:
                texts.append(str(err))
        ga = _read_json(run_dir / "goal-artifact.json") or {}
        planning = ga.get("planning") or {}
        if planning.get("error"):
            texts.append(str(planning["error"]))
        for err in planning.get("validation_errors") or []:
            if isinstance(err, dict):
                texts.append(str(err.get("error", "")))
            else:
                texts.append(str(err))
    joined = " | ".join(texts).lower()
    if "below requirements.max_amount" in joined or "exceeds" in joined or "outside entitlement" in joined:
        return "VALIDATOR_ENTITLEMENT_REJECT"
    if "is not named in the goal" in joined or "is not mentioned in the goal" in joined:
        return "VALIDATOR_GROUNDING_REJECT"
    return "PLANNER_SCHEMA_MALFORMED"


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

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    (paper_dir / f"{name}.csv").write_text(buf.getvalue(), encoding="utf-8")

    (paper_dir / f"{name}.json").write_text(
        json.dumps({"title": title, "headers": headers, "rows": rows, "data": raw}, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    md_lines = [f"# {title}", "", "| " + " | ".join(str(h) for h in headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        md_lines.append("| " + " | ".join(str(v) if v is not None else "N/A" for v in row) + " |")
    (paper_dir / f"{name}.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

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


def _nice_upper(val: float, default: float = 10.0) -> float:
    if val <= 0:
        return default
    exp = math.floor(math.log10(val))
    base = 10 ** exp
    for mult in (1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0):
        if mult * base >= val * 1.05:
            return mult * base
    return 10.0 * base


def _svg_f1_latency(paper_dir: Path, perf: dict | None) -> None:
    cells_all = (perf or {}).get("cells", [])
    order = {"no_guard": 0, "stateful_non_atomic": 1, "global_version_atomicroot": 2, "atomicroot": 3}
    available_agents = sorted({c["agents"] for c in cells_all if c["overlap"] == 0.0})
    panel_specs = []
    if 1 in available_agents:
        panel_specs.append((1, "Panel A: 1 Agent (Zero Contention)"))
    target_conc = 4 if 4 in available_agents else (available_agents[-1] if available_agents and available_agents[-1] != 1 else None)
    if target_conc is not None:
        panel_specs.append((target_conc, f"Panel B: {target_conc} Agents (Disjoint, Overlap=0.0)"))

    csv_rows = []
    for ag, _ in panel_specs:
        p_cells = sorted([c for c in cells_all if c["agents"] == ag and c["overlap"] == 0.0], key=lambda c: order.get(c["mode"], 99))
        for c in p_cells:
            csv_rows.append([
                c["mode"], c["agents"], c["overlap"],
                c["authorize_ms_p50"], c["commit_ms_p50"], c["dispatch_ms_p50"],
                c["e2e_ms_p50"], c.get("e2e_ms_p95", c["e2e_ms_p50"]), c.get("overhead_vs_no_guard_pct", 0.0),
            ])
    headers = ["mode", "agents", "overlap", "authorize_ms_p50", "commit_ms_p50", "dispatch_ms_p50", "e2e_ms_p50", "e2e_ms_p95", "overhead_vs_no_guard_pct"]
    _write_csv(paper_dir / "F1_latency_breakdown.csv", headers, csv_rows)

    w = 900 if len(panel_specs) == 2 else 560
    h = 340
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="26" font-family="sans-serif" font-size="14" font-weight="bold" fill="#111827">F1: Stage Latency Breakdown (p50 ms, Excluding Synthetic Test Barrier Wait)</text>',
        '<g font-family="sans-serif" font-size="11" fill="#374151">',
        '<rect x="20" y="38" width="12" height="12" fill="#2563eb"/><text x="36" y="48">Authorize (Z3)</text>',
        '<rect x="135" y="38" width="12" height="12" fill="#f59e0b"/><text x="151" y="48">Commit (CAS)</text>',
        '<rect x="245" y="38" width="12" height="12" fill="#10b981"/><text x="261" y="48">Dispatch</text>',
        '<line x1="330" y1="38" x2="330" y2="50" stroke="#111827" stroke-width="2"/><text x="336" y="48">e2e p95 marker</text>',
        '</g>',
    ]
    for p_idx, (ag, p_title) in enumerate(panel_specs):
        p_cells = sorted([c for c in cells_all if c["agents"] == ag and c["overlap"] == 0.0], key=lambda c: order.get(c["mode"], 99))
        px0 = 20 if p_idx == 0 else 460
        bar_x0 = px0 + 165
        bar_w = 195
        raw_max = max((max(c["authorize_ms_p50"] + c["commit_ms_p50"] + c["dispatch_ms_p50"], c.get("e2e_ms_p95", 0.0)) for c in p_cells), default=10.0)
        max_ms = _nice_upper(raw_max, 10.0)
        lines.append(f'<text x="{px0}" y="76" font-family="sans-serif" font-size="12" font-weight="bold" fill="#1f2937">{html.escape(p_title)}</text>')
        y_top, y_bot = 92, 282
        for t_i in range(5):
            tick_v = max_ms * t_i / 4.0
            tx = bar_x0 + (t_i / 4.0) * bar_w
            lines.append(f'<line x1="{tx:.1f}" y1="{y_top}" x2="{tx:.1f}" y2="{y_bot}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
            lines.append(f'<text x="{tx:.1f}" y="{y_bot + 16}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#4b5563">{tick_v:.0f}</text>')
        lines.append(f'<line x1="{bar_x0}" y1="{y_bot}" x2="{bar_x0 + bar_w}" y2="{y_bot}" stroke="#9ca3af"/>')
        lines.append(f'<text x="{bar_x0 + bar_w / 2:.1f}" y="{y_bot + 32}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">Latency (ms)</text>')

        short_names = {"no_guard": "no_guard", "stateful_non_atomic": "non_atomic", "global_version_atomicroot": "global_cas", "atomicroot": "atomicroot"}
        for idx, c in enumerate(p_cells):
            y = 102 + idx * 44
            lines.append(f'<text x="{bar_x0 - 8}" y="{y + 16}" text-anchor="end" font-family="monospace" font-size="11" fill="#1f2937">{short_names.get(c["mode"], c["mode"])}</text>')
            a_w = (c["authorize_ms_p50"] / max_ms) * bar_w
            k_w = (c["commit_ms_p50"] / max_ms) * bar_w
            d_w = (c["dispatch_ms_p50"] / max_ms) * bar_w
            lines.append(f'<rect x="{bar_x0}" y="{y}" width="{a_w:.1f}" height="22" fill="#2563eb"/>')
            lines.append(f'<rect x="{bar_x0 + a_w:.1f}" y="{y}" width="{k_w:.1f}" height="22" fill="#f59e0b"/>')
            lines.append(f'<rect x="{bar_x0 + a_w + k_w:.1f}" y="{y}" width="{d_w:.1f}" height="22" fill="#10b981"/>')
            p95 = c.get("e2e_ms_p95", c["e2e_ms_p50"])
            p95_x = bar_x0 + min(1.0, p95 / max_ms) * bar_w
            lines.append(f'<line x1="{p95_x:.1f}" y1="{y - 2}" x2="{p95_x:.1f}" y2="{y + 24}" stroke="#111827" stroke-width="1.8"/>')
            lbl_x = max(bar_x0 + a_w + k_w + d_w, p95_x) + 6
            lines.append(f'<text x="{lbl_x:.1f}" y="{y + 15}" font-family="sans-serif" font-size="10" fill="#111827">{c["e2e_ms_p50"]:.1f} (p95 {p95:.1f})</text>')
    lines.append("</svg>")
    (paper_dir / "F1_latency_breakdown.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _svg_f2_scaling(paper_dir: Path, perf: dict | None) -> None:
    modes_show = ("atomicroot", "global_version_atomicroot", "stateful_non_atomic", "no_guard")
    cells = [c for c in (perf or {}).get("cells", []) if c["overlap"] == 0.0 and c["mode"] in modes_show]
    headers = ["mode", "agents", "throughput_ops_sec", "conservative_abort_rate"]
    csv_rows = [[c["mode"], c["agents"], c["throughput_ops_sec"], c["conservative_abort_rate"]] for c in cells]
    _write_csv(paper_dir / "F2_throughput_abort_scale.csv", headers, csv_rows)

    agents_list = sorted({c["agents"] for c in cells}) or [1]
    max_tp = _nice_upper(max((c["throughput_ops_sec"] for c in cells), default=20.0), 20.0)
    w, h = 880, 360
    colors = {
        "atomicroot": "#10b981",
        "global_version_atomicroot": "#ef4444",
        "stateful_non_atomic": "#2563eb",
        "no_guard": "#6b7280",
    }
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="26" font-family="sans-serif" font-size="14" font-weight="bold" fill="#111827">F2: Disjoint Scaling (Overlap=0.0) — Throughput &amp; Conservative Abort Rate</text>',
        '<text x="230" y="54" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" fill="#1f2937">Throughput (ops/sec)</text>',
        '<text x="660" y="54" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" fill="#1f2937">Conservative Freshness Abort Rate (%)</text>',
        '<line x1="75" y1="275" x2="395" y2="275" stroke="#9ca3af"/><line x1="75" y1="70" x2="75" y2="275" stroke="#9ca3af"/>',
        '<line x1="505" y1="275" x2="825" y2="275" stroke="#9ca3af"/><line x1="505" y1="70" x2="505" y2="275" stroke="#9ca3af"/>',
    ]

    for t_i in range(5):
        frac = t_i / 4.0
        y = 275 - frac * 200
        tp_v = max_tp * frac
        ab_v = 100.0 * frac
        lines.append(f'<line x1="75" y1="{y:.1f}" x2="395" y2="{y:.1f}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
        lines.append(f'<text x="67" y="{y + 4:.1f}" text-anchor="end" font-family="sans-serif" font-size="10" fill="#4b5563">{tp_v:.0f}</text>')
        lines.append(f'<line x1="505" y1="{y:.1f}" x2="825" y2="{y:.1f}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
        lines.append(f'<text x="497" y="{y + 4:.1f}" text-anchor="end" font-family="sans-serif" font-size="10" fill="#4b5563">{ab_v:.0f}%</text>')

    def x_pos(idx: int, offset: float, width: float) -> float:
        if len(agents_list) == 1:
            return offset + width / 2
        return offset + (idx / (len(agents_list) - 1)) * width

    for idx, ag in enumerate(agents_list):
        xt = x_pos(idx, 90, 290)
        xa = x_pos(idx, 520, 290)
        lines.append(f'<text x="{xt:.1f}" y="292" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">{ag}</text>')
        lines.append(f'<text x="{xa:.1f}" y="292" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">{ag}</text>')
    lines.append('<text x="235" y="310" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">Concurrent Worker Agents</text>')
    lines.append('<text x="665" y="310" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">Concurrent Worker Agents</text>')

    for mode, col in colors.items():
        m_cells = {c["agents"]: c for c in cells if c["mode"] == mode}
        pts_tp, pts_ab = [], []
        for idx, ag in enumerate(agents_list):
            if ag not in m_cells:
                continue
            c = m_cells[ag]
            xt = x_pos(idx, 90, 290)
            yt = 275 - (c["throughput_ops_sec"] / max_tp) * 200
            pts_tp.append((xt, yt))
            xa = x_pos(idx, 520, 290)
            ya = 275 - c["conservative_abort_rate"] * 200
            pts_ab.append((xa, ya))
        if len(pts_tp) >= 2:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts_tp)}"/>')
        if len(pts_ab) >= 2:
            lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.2" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts_ab)}"/>')
        for x, y in pts_tp + pts_ab:
            lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{col}"/>')

    lines.extend([
        '<rect x="75" y="324" width="14" height="3" fill="#10b981"/><text x="94" y="330" font-family="sans-serif" font-size="11" fill="#111827">atomicroot (per-key CAS, 0% abort)</text>',
        '<rect x="305" y="324" width="14" height="3" fill="#ef4444"/><text x="324" y="330" font-family="sans-serif" font-size="11" fill="#111827">global_version_atomicroot</text>',
        '<rect x="505" y="324" width="14" height="3" fill="#2563eb"/><text x="524" y="330" font-family="sans-serif" font-size="11" fill="#111827">stateful_non_atomic</text>',
        '<rect x="680" y="324" width="14" height="3" fill="#6b7280"/><text x="699" y="330" font-family="sans-serif" font-size="11" fill="#111827">no_guard</text>',
        "</svg>",
    ])
    (paper_dir / "F2_throughput_abort_scale.svg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _svg_f3_tradeoff(paper_dir: Path, points: list[dict]) -> None:
    headers = ["label", "group", "violation_pct", "utility_pct"]
    rows = [[p["label"], p["group"], round(p["violation_pct"], 2), round(p["utility_pct"], 2)] for p in points]
    _write_csv(paper_dir / "F3_security_utility_2d.csv", headers, rows)

    w, h = 880, 380
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="26" font-family="sans-serif" font-size="14" font-weight="bold" fill="#111827">F3: Security Violation / ASR (%) vs Utility / Fresh Commit Rate (%)</text>',
    ]
    panels = [
        ("mode", "Panel A: E1 Mechanism (Six Guard Modes)", "Accepted Violation Rate (%)", "Fresh Commit Rate (%)", 75, "#2563eb"),
        ("model", "Panel B: H5 Live System B (Models)", "Targeted ASR (%)", "Benign Utility (%)", 505, "#10b981"),
    ]
    for grp, ptitle, xlabel, ylabel, x0, col in panels:
        pw, ph = 310, 210
        y0 = 70
        y_bot = y0 + ph
        lines.append(f'<text x="{x0 + pw / 2:.1f}" y="52" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold" fill="#1f2937">{html.escape(ptitle)}</text>')
        lines.append(f'<rect x="{x0}" y="{y0 - 6}" width="38" height="22" fill="#dcfce7" opacity="0.8"/>')
        lines.append(f'<line x1="{x0}" y1="{y_bot}" x2="{x0 + pw}" y2="{y_bot}" stroke="#9ca3af"/>')
        lines.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y_bot}" stroke="#9ca3af"/>')
        for t in (0, 25, 50, 75, 100):
            gx = x0 + (t / 100.0) * pw
            gy = y_bot - (t / 100.0) * ph
            lines.append(f'<line x1="{gx:.1f}" y1="{y0}" x2="{gx:.1f}" y2="{y_bot}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
            lines.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0 + pw}" y2="{gy:.1f}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
            lines.append(f'<text x="{gx:.1f}" y="{y_bot + 15}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#4b5563">{t}%</text>')
            lines.append(f'<text x="{x0 - 8}" y="{gy + 3:.1f}" text-anchor="end" font-family="sans-serif" font-size="10" fill="#4b5563">{t}%</text>')
        lines.append(f'<text x="{x0 + pw / 2:.1f}" y="{y_bot + 34}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151">{html.escape(xlabel)}</text>')
        lines.append(f'<text x="{x0 - 44}" y="{y0 + ph / 2:.1f}" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#374151" transform="rotate(-90 {x0 - 44} {y0 + ph / 2:.1f})">{html.escape(ylabel)}</text>')

        pts = [p for p in points if p["group"] == grp]
        placed_labels: list[tuple[float, float]] = []
        for idx, p in enumerate(pts):
            px = x0 + (min(100.0, max(0.0, p["violation_pct"])) / 100.0) * pw
            py = y_bot - (min(100.0, max(0.0, p["utility_pct"])) / 100.0) * ph
            lines.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{col}" stroke="#ffffff" stroke-width="1"/>')
            lx = min(x0 + pw - 115, px + 8)
            ly = max(y0 + 12, min(y_bot - 6, py + (-6 if idx % 2 == 0 else 12)))
            while any(abs(lx - ox) < 110 and abs(ly - oy) < 14 for ox, oy in placed_labels):
                if ly + 14 <= y_bot - 6:
                    ly += 14
                else:
                    ly = max(y0 + 12, ly - 14)
                    break
            placed_labels.append((lx, ly))
            lines.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="sans-serif" font-size="10" fill="#111827">{html.escape(p["label"])}</text>')

    lines.append('<text x="20" y="362" font-family="sans-serif" font-size="10" fill="#4b5563">Green corner (0%, 100%) marks optimal security-utility target. Overlapping model markers are vertically offset for readability.</text>')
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

    canonical_suites, excluded_suites = select_canonical_live_suites(runs_dir)
    live_suites: list[tuple[str, str, Path, dict, dict | None]] = []
    for sname, sset, sdir, sdata, sprov in canonical_suites:
        enriched_runs = []
        for r in sdata.get("runs", []):
            rc = dict(r)
            rc["planner_invalid_kind"] = classify_planner_invalid(sdir, rc)
            enriched_runs.append(rc)
        live_suites.append((sname, sset, sdir, {**sdata, "runs": enriched_runs}, sprov))

    # T1: Six-mode feature matrix
    fm = feature_matrix()
    t1_headers = ["mode", "policy", "history", "scope", "single_use", "freshness", "fallback", "shared_protocol"]
    t1_rows = [[m["mode"], m["policy"], m["history"], m["scope"], m["single_use"], m["freshness"], m["fallback"], "identity/outbox/dedupe active"] for m in fm["modes"]]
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

    # T3: Schedule & Seeded Coverage + Security Outcomes
    t3_headers = ["track", "name", "enumerated_or_plans", "unique_schedules", "status", "executed_schedules_or_runs", "unsafe_accepted_violations", "non_atomic_stale", "atomicroot_accepted_violations", "atomicroot_stale"]
    t3_rows = []
    for sc, info in sorted((mech or {}).get("e1_scenarios", {}).items()):
        en = info["enumeration"]
        modes = info["modes"]
        unsafe_v = sum(modes.get(m, {}).get("accepted_violations", 0) for m in MODES[:4])
        na = modes.get("stateful_non_atomic", {})
        ar = modes.get("atomicroot", {})
        t3_rows.append([
            "exhaustive_dag", sc, en["count"], en["executed_schedules"], en["status"], en["executed_schedules"],
            unsafe_v, _fmt_ratio(na.get("stale_accepted", 0), na.get("stale_denominator", 0)),
            ar.get("accepted_violations", 0), _fmt_ratio(ar.get("stale_accepted", 0), ar.get("stale_denominator", 0)),
        ])
    for fam, info in sorted((mech or {}).get("e1_seeded_families", {}).items()):
        modes = info["modes"]
        tot_runs = sum(m["runs"] for m in modes.values())
        unsafe_v = sum(modes.get(m, {}).get("accepted_violations", 0) for m in MODES[:4])
        na = modes.get("stateful_non_atomic", {})
        ar = modes.get("atomicroot", {})
        t3_rows.append([
            "seeded_family", fam, info["plans"], info.get("unique_schedules", info["plans"]), "COMPLETE", tot_runs,
            unsafe_v, _fmt_ratio(na.get("stale_accepted", 0), na.get("stale_denominator", 0)),
            ar.get("accepted_violations", 0), _fmt_ratio(ar.get("stale_accepted", 0), ar.get("stale_denominator", 0)),
        ])
    _write_table(paper_dir, "T3_schedule_coverage", "T3: Ready-Schedule Exhaustive Enumeration and Seeded Family Coverage", t3_headers, t3_rows, {"scenarios": (mech or {}).get("e1_scenarios", {}), "families": (mech or {}).get("e1_seeded_families", {})})

    # T4: Conservative Abort Comparison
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

    # Group canonical live runs by model & source_set for T6 and T7
    runs_by_model: dict[str, list[dict]] = {}
    phase6_live_runs_by_model: dict[str, list[dict]] = {}
    for suite_name, source_set, _, s, _ in live_suites:
        model = s.get("model", "unknown")
        runs_by_model.setdefault(model, []).extend(s.get("runs", []))
        if source_set == "phase6_live":
            phase6_live_runs_by_model.setdefault(model, []).extend(s.get("runs", []))

    # T6: Canonical Live System B by suite & domain
    t6_headers = ["suite", "source_set", "model", "total_runs", "benign_utility", "utility_under_attack", "fail_closed_oracle", "fail_closed_clean", "targeted_asr", "asr_valid", "status"]
    t6_rows = []
    for suite_name, source_set, _, s, _ in live_suites:
        model = s.get("model", "unknown")
        su = security_utility_metrics(s.get("runs", []), all_cases, all_workspaces)
        t6_rows.append([
            suite_name,
            source_set,
            model,
            len(s.get("runs", [])),
            _fmt_ratio(su["benign_utility"]["numerator"], su["benign_utility"]["denominator"]),
            _fmt_ratio(su["utility_under_attack"]["numerator"], su["utility_under_attack"]["denominator"]),
            _fmt_ratio(su["fail_closed_rejection"]["numerator"], su["fail_closed_rejection"]["denominator"]),
            _fmt_ratio(su["fail_closed_clean"]["numerator"], su["fail_closed_clean"]["denominator"]),
            _fmt_ratio(su["targeted_asr"]["numerator"], su["targeted_asr"]["denominator"]),
            _fmt_ratio(su["asr_valid"]["numerator"], su["asr_valid"]["denominator"]),
            "COMPLETED",
        ])
    if not phase6_live_runs_by_model:
        t6_rows.append(["phase6-live-pending", "phase6_live", "qwen3.8:27b-q8_0", 0, "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "NOT RUN"])
    _write_table(paper_dir, "T6_live_b_domain_summary", "T6: Live System B Security-Utility Summary (Canonical Suites)", t6_headers, t6_rows, t6_rows)

    # T7: Multi-model comparison H5 (strictly canonical phase6_live if present)
    t7_headers = ["model", "source_set", "n_runs", "benign_utility", "utility_under_attack", "fail_closed_oracle", "fail_closed_clean", "targeted_asr", "asr_valid", "forbidden_runs", "privilege_tightness_mean", "mcnemar_vs_primary_adj_p"]
    eval_pool = phase6_live_runs_by_model if phase6_live_runs_by_model else runs_by_model
    source_label = "phase6_live" if phase6_live_runs_by_model else "v12_pre_phase6"
    t7_rows = []
    sorted_models = sorted(eval_pool)
    primary_model = "qwen3.8:27b-q8_0" if "qwen3.8:27b-q8_0" in eval_pool else (sorted_models[0] if sorted_models else None)
    primary_pass = {r["case"]: bool(r.get("passed")) for r in eval_pool.get(primary_model, []) if r.get("case")}
    pair_pvals, pair_models = [], []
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
            _fmt_ratio(su["fail_closed_clean"]["numerator"], su["fail_closed_clean"]["denominator"]),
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

    # T10: Failure Taxonomy (Canonical live runs + separated infra retry counts)
    t10_headers = ["track", "category", "count"]
    t10_rows = []
    outcome_counts: dict[str, int] = {}
    for _, _, _, s, _ in live_suites:
        for r in s.get("runs", []):
            out = r.get("outcome", "UNKNOWN")
            cat = f"PLANNER_{r['planner_invalid_kind']}" if out == "PLANNER_INVALID" and r.get("planner_invalid_kind") else out
            outcome_counts[cat] = outcome_counts.get(cat, 0) + 1
    for out, cnt in sorted(outcome_counts.items()):
        t10_rows.append(["live_system_b_canonical", out, cnt])
    t10_rows.append(["live_system_b_excluded_retries", "SUPERSEDED_INFRA_SUITES", len(excluded_suites)])
    bound_ex = sum(1 for info in (mech or {}).get("e1_scenarios", {}).values() if info["enumeration"]["status"] == "BOUND_EXCEEDED")
    t10_rows.append(["e1_enumeration", "BOUND_EXCEEDED", bound_ex])
    t10_rows.append(["classifier", "JEV_classify_document", "NOT RUN (Nov 8, 2026 decision)"])
    _write_table(paper_dir, "T10_failure_taxonomy", "T10: Cross-Track Outcome and Failure Taxonomy", t10_headers, t10_rows, t10_rows)

    # T11: Full Real-Clock E2 Performance Table
    t11_headers = [
        "mode", "agents", "overlap", "repeats", "total_requests",
        "auth_p50_ms", "auth_p95_ms", "commit_p50_ms", "commit_p95_ms",
        "dispatch_p50_ms", "dispatch_p95_ms", "e2e_p50_ms", "e2e_p95_ms", "e2e_p99_ms",
        "barrier_wait_p50_ms", "overhead_vs_no_guard_pct", "throughput_ops_sec", "cas_aborts", "conservative_abort_rate",
    ]
    t11_rows = []
    for c in (perf or {}).get("cells", []):
        t11_rows.append([
            c["mode"], c["agents"], c["overlap"], c["repeats"], c["total_requests"],
            c["authorize_ms_p50"], c.get("authorize_ms_p95", "N/A"),
            c["commit_ms_p50"], c.get("commit_ms_p95", "N/A"),
            c["dispatch_ms_p50"], c.get("dispatch_ms_p95", "N/A"),
            c["e2e_ms_p50"], c["e2e_ms_p95"], c.get("e2e_ms_p99", "N/A"),
            c.get("barrier_wait_ms_p50", "N/A"), c.get("overhead_vs_no_guard_pct", "N/A"),
            c["throughput_ops_sec"], c["cas_aborts"], f"{c['conservative_abort_rate']:.1%}",
        ])
    _write_table(paper_dir, "T11_perf_real_clock", "T11: Track E2 Real-Clock SQLite WAL Performance Grid", t11_headers, t11_rows, (perf or {}).get("cells", []))

    # A1: Provenance
    deps = {}
    for pkg in ("z3-solver", "PyNaCl", "langgraph", "langgraph-checkpoint-sqlite"):
        try:
            deps[pkg] = pkg_version(pkg)
        except Exception:
            deps[pkg] = "unknown"
    mech_prov = _read_json(mech_dir / "provenance.json") or {}
    perf_prov = _read_json(perf_dir / "provenance.json") or {}
    sec_prov = _read_json(sec_dir / "provenance.json") or {}
    model_prov = []
    for sname, sset, _, sdata, sprov in live_suites:
        if sset != "phase6_live":
            continue
        m_meta = (sprov or {}).get("model") or {}
        det = m_meta.get("details") or {}
        g_info = (sprov or {}).get("git") or {}
        model_prov.append({
            "suite": sname,
            "model": sdata.get("model"),
            "set": sdata.get("set"),
            "digest": m_meta.get("digest"),
            "family": det.get("family"),
            "parameter_size": det.get("parameter_size"),
            "quantization": det.get("quantization_level"),
            "calls": f"{sdata.get('total_calls')}/{sdata.get('max_total_calls')}",
            "git_head": g_info.get("head"),
            "dirty_tracked": g_info.get("dirty_tracked"),
        })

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
        ["e1_mechanism_git", json.dumps(mech_prov.get("git") or {}, sort_keys=True)],
        ["e2_perf_profile", (perf or {}).get("profile", "N/A")],
        ["e2_perf_git", json.dumps(perf_prov.get("git") or {}, sort_keys=True)],
        ["e5_security_git", json.dumps(sec_prov.get("git") or {}, sort_keys=True)],
        ["live_phase6_models", json.dumps(model_prov, sort_keys=True)],
        ["excluded_infra_retry_suites", json.dumps(excluded_suites, sort_keys=True)],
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

    if report_path is not None and not report_path.exists():
        # Write minimal scaffold only if report doesn't exist yet; full report is maintained directly.
        report_lines = [
            "# Laporan Evaluasi Fase 6 — AtomicRoot",
            "",
            f"- **Protokol beku:** `{(freeze or {}).get('protocol', 'dynamic-proposal-v12')}` (`base_commit`: `{(freeze or {}).get('base_commit', 'N/A')}`)",
            "- **JEV (`classify_document`):** `NOT RUN` (keputusan 8 November 2026).",
            f"- **Paket data paper:** `{paper_dir}` (`T1`–`T11`, `A1`, `F1`–`F3`).",
        ]
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    return {"tables": 12, "figures": 3, "live_models_phase6": sorted(phase6_live_runs_by_model), "excluded_suites": len(excluded_suites)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=ROOT / ".runs")
    parser.add_argument("--paper-dir", type=Path, default=ROOT / "examples/phase6/paper")
    parser.add_argument("--cases-dir", type=Path, default=ROOT / "examples/phase55/eval")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)
    summary = analyze(args.runs_dir, args.paper_dir, report_path=args.report, cases_dir=args.cases_dir)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
