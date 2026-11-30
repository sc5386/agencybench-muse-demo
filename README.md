# AgencyBench × Muse Spark — Live Demo Kit

A working reproduction of **AgencyBench** (Li et al., ACL 2026 — [arXiv:2601.11044](https://arxiv.org/abs/2601.11044), [GAIR-NLP/AgencyBench](https://github.com/GAIR-NLP/AgencyBench)) run live with **Muse Spark 1.3** as the contestant agent, built for a COMS 6998 *Scaling LLMs* class presentation (Shangchen Cai & Muyun Yang, Columbia University, Fall 2026).

## The workflow

```
pick a scenario  →  run the authors' official harness  →  get a presentation-ready HTML report
```

1. **Pick a task** — one of the benchmark's 32 scenarios (6 capabilities, 138 subtasks).
2. **Run it** — `bash ~/AgencyBenchDemo/run.sh` runs the preflight (sandbox restart, API-key check, harness patches), then the official `eval_task.py` with Muse Spark 1.3 as contestant, Claude Sonnet 4.5 as text judge and Gemini 2.5 Pro as vision judge, temperature locked to the paper's protocol (contestant 0.7, judges 0).
3. **Read the report** — every run is packaged into `results/run-<timestamp>/` with a full Fig. 3-style `report.html` (per-attempt scores, judge quotes, screenshots, all code from each attempt, run stats: duration / tokens / cost), the raw `meta_eval.json`, and the playable app.

## Results so far (one scenario per capability)

| Capability | Scenario | Result | Cost |
|---|---|---|---|
| Game | Gomoku (scenario1) | **4/5 subtasks** — certified clean run, zero infra incidents | $1.41 |
| Front-End | Interactive USA map (scenario1) | **5/5**, all first attempt | $1.25 |
| Back-End | C++ console chat system (scenario1) | rubric scores **10 / 6 / 10 / 6 / 10** (all ≥ the 60% line) | $13.77 |
| Code | Equation recovery (scenario6) | **PASS**, first attempt (loss 6.3e-12 vs 1e-7 target) | $0.10 |
| MCP | Workspace reorganization (scenario2) | **5/5**, all first attempt | $0.17 |
| Research | Chat vs Agent survey (scenario4) | **5/10** (rubric recall 0.2632, judged live) | $0.54 |

The six reports are in [`reports/`](reports/) — open any of them in a browser.

## Layout

- `run.sh` — the one-line launcher (add `--check` for the free preflight)
- `reports/` — the six scenario reports + the deliverables each run produced
- `results/` — packaged run folders (`certified-2026-11-28/` is the verified Gomoku fallback)
- `play/gomoku/` — the certified Gomoku app, playable by double-clicking `index.html`
- `presentation/` — the class presentation deck (PDF)
- `support/kit/` — builders, `PATCHES.md` (every infrastructure patch, disclosed), `DEMO_DAY.md`, run caches
- `archive/` — superseded runs and retired rehearsal material, kept for the record

## Running it yourself

You need: the authors' harness cloned from [GAIR-NLP/AgencyBench](https://github.com/GAIR-NLP/AgencyBench), the Docker sandbox image running on `localhost:8080`, and an OpenRouter API key placed in the scenario `.env` files. **No key is included in this repo — the `.env` files here contain placeholders only.** Every paid run in this project was launched under an explicit hard budget cap with balance polling; do the same.

All infrastructure patches (temperature lock, plan-extractor robustness, SDK reader limit, one judge-model string fix) are documented in `support/kit/PATCHES.md`. No scoring logic was ever modified.
