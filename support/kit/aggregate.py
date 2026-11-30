#!/usr/bin/env python3
"""
aggregate.py — turn results/**/meta_eval.json into the paper-style
augmented Table 1 row for Muse Wonder, plus a comparison against the
paper's published baselines.

Usage: python3 aggregate.py results  ->  writes AUGMENTED_TABLE.md
"""
import json
import sys
from pathlib import Path

CAPS = ["Game", "Frontend", "Backend", "Code", "Research", "MCP"]
PAPER = {  # Table 1 of arXiv:2601.11044 (S_Avg %, lower Att is better)
    "GPT-5.2":            {"Game": 52.2, "Frontend": 74.7, "Backend": 61.0, "Code": 50.7, "Research": 64.4, "MCP": 52.1, "S_Avg": 56.5, "Att": 1.46},
    "Claude-4.5-Opus":    {"Game": 52.1, "Frontend": 49.3, "Backend": 49.6, "Code": 24.0, "Research": 68.8, "MCP": 64.4, "S_Avg": 47.7, "Att": 1.54},
    "Gemini-3-Pro":       {"Game": 60.7, "Frontend": 81.0, "Backend": 31.3, "Code": 23.5, "Research": 40.0, "MCP": 61.8, "S_Avg": 46.9, "Att": 1.46},
    "Claude-4.5-Sonnet":  {"Game": 56.5, "Frontend": 51.6, "Backend": 35.3, "Code": 17.3, "Research": 71.4, "MCP": 62.3, "S_Avg": 46.4, "Att": 1.49},
    "GLM-4.6 (best open)": {"Game": 59.2, "Frontend": 64.3, "Backend": 20.0, "Code": 11.9, "Research": 32.0, "MCP": 49.8, "S_Avg": 38.6, "Att": 1.54},
}

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
    metas = [json.loads(p.read_text()) for p in sorted(root.glob("*/*/meta_eval.json"))]
    if not metas:
        sys.exit(f"no meta_eval.json under {root}")
    by_cap = {c: [] for c in CAPS}
    for m in metas:
        cap = m["scenario"].split("/")[0].capitalize()
        cap = {"Frontend": "Frontend"}.get(cap, cap)
        if cap in by_cap:
            by_cap[cap].append(m)
    row = {}
    for cap, ms in by_cap.items():
        subs = [s for m in ms for s in m["subtasks"]]
        row[cap] = round(100 * sum(s["score"] for s in subs) / (10 * len(subs)), 1) if subs else None
    all_subs = [s for m in metas for s in m["subtasks"]]
    s_avg = round(100 * sum(s["score"] for s in all_subs) / (10 * len(all_subs)), 1) if all_subs else 0.0
    att = round(sum(s["attempts"] for s in all_subs) / len(all_subs), 2) if all_subs else 0
    done = {c: len(v) for c, v in by_cap.items()}

    lines = ["# AgencyBench — Augmented Table 1 (Muse Wonder added)",
             "",
             "Protocol note: Muse Wonder row produced with this project's full_bench.py — "
             "same scenarios, subtasks, rubrics and pass threshold (6/10) as arXiv:2601.11044; "
             "scoring by LLM text judge (the paper additionally uses a Docker-sandbox vision "
             "judge for Game/Frontend, so those two columns are text-judged approximations).",
             "",
             f"Coverage: {len(metas)}/32 scenarios, {len(all_subs)}/138 subtasks "
             f"({', '.join(f'{c} {done[c]}' for c in CAPS)}).",
             "",
             "| Model | Game | Frontend | Backend | Code | Research | MCP | S_Avg | Att |",
             "|---|---|---|---|---|---|---|---|---|"]
    def fmt(v): return "—" if v is None else f"{v:.1f}"
    lines.append("| **Muse Wonder (this run)** | " + " | ".join(fmt(row[c]) for c in CAPS) +
                 f" | **{s_avg:.1f}** | {att} |")
    for name, r in PAPER.items():
        lines.append(f"| {name} (paper) | " + " | ".join(fmt(r[c]) for c in CAPS) +
                     f" | {r['S_Avg']:.1f} | {r['Att']} |")
    lines += ["", f"Per-scenario detail: {len(metas)} meta_eval.json files under `{root}/`."]
    out = Path("AUGMENTED_TABLE.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nwrote {out}")

if __name__ == "__main__":
    main()
