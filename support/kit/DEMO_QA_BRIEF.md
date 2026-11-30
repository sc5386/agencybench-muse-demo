# AgencyBench — Demo Q&A Brief

The questions an audience will ask, with the short answer and the number
to cite. Companion to DEMO_RUNBOOK.md (the talk track). All paper facts
from arXiv:2601.11044 (GAIR-NLP/AgencyBench, MIT-licensed code).

## What is this paper?

- A benchmark for LLM *agents* doing long, real work — not one-shot Q&A
- 32 scenarios, 138 tasks, 6 capabilities: Game, Frontend, Backend, Code,
  Research, MCP tool use
- Scale per scenario: ~90 tool calls, ~1M tokens, hours of execution;
  subtasks are sequential, so context has to survive the whole chain
- Headline: proprietary models 48.4% vs open-source 32.1% average score;
  best overall GPT-5.2 at 56.5% — even the frontier is barely past halfway

## Motivation — why build another benchmark?

- Existing benchmarks are too shallow: short tasks, single skill, models
  bunch at the top and can't be told apart
- Existing benchmarks need humans in the loop for feedback and grading,
  which blocks automated evaluation at scale
- Real agent work is long-horizon and multi-step; nothing tested that
  regime across diverse skills
- Performance visibly depends on the harness around the model, and nobody
  was measuring that coupling

## Steps — how it works

- 20 experts collected real tasks; a separate 4-expert panel approved
  each one only by unanimous consensus
- Each task ships three authored artifacts: Query, Deliverables, Rubrics
  (plus executable evaluation scripts)
- Run: agent works in an isolated workspace → a user-simulation agent
  (Claude-4-Sonnet, temp 0) returns failed rubrics as feedback → agent
  retries up to a fixed limit, pass threshold 60%
- Deliverables sync to a Docker sandbox that clicks, types, screenshots
  and records them like a human user
- Scoring in a separate eval-space: rule-based judges where objective;
  text judge (Claude-4-Sonnet) + vision judge (Gemini-2.5-Pro) otherwise;
  0–10 per task
- Metrics: S_Avg (mean score), Att (attempts), Pass@1/Pass@2, and
  efficiency = score per attempt and per token, so token-burning shows
- Automation validated against humans: judge agreement Kappa 0.93;
  user-sim feedback consistency 4.69/5

## What artifacts does a run give?

- The task spec itself: `description.json` (Query / Deliverables / Rubrics)
- The rollout: full trajectory of tool calls + feedback rounds, and the
  workspace deliverables the agent built
- Sandbox artifacts: screenshots, recordings, DOM/functional probe results
- Judge records: per-subtask text + vision scores with failed rubrics
- `meta_eval.json`: S_Avg, Att, per-subtask scores and full transcripts —
  but NO token usage: the released `eval_task.py` and `sii-agent-sdk`
  contain no token accounting at all (verified by grep, 2026-11-28), so
  usage exists only in the provider's own ledger
- (In our tour bundle these are literal files — see TOUR.md's map)

## What makes an LLM an agent?

- A bare LLM only completes text: no tools, no persistent environment,
  no way to check its own work
- An agent = model + scaffold: a tool layer (files, shell, web), an
  act → observe → reason loop, an environment whose state persists,
  context management across long runs, and a feedback channel for
  self-correction
- Same weights, different scaffold = measurably different agent

## Are they evaluating Claude Code / Codex / product X?

- No. Table 1 names *models*, all run as raw APIs (via OpenRouter,
  temp 0.7) inside the authors' own single scaffold — same tools, same
  prompt, same workspace for everyone
- There is no vendor product and no vendor harness in the main results:
  Opus's score is not Claude Code's, Grok's is not the Grok app's, and
  DeepSeek appears only as a model
- Vendor scaffolds appear only in the §4.7 ablation: Claude Agent SDK
  and OpenAI Agents SDK as alternative harnesses on 10 scenarios,
  including cross-pairings no product ships (e.g. GPT-5.2 in
  Anthropic's SDK)

## How is it fair if agents have different tooling?

- In the main table they don't: the scaffold is held constant, the model
  is the only variable
- Scoring is outcome-only: every deliverable faces the same sandbox,
  the same automated interactions, the same rubrics — process and tool
  preferences earn nothing
- Judges are validated against human scores (Kappa 0.93), not trusted
  on faith
- The tooling effect is then measured openly in §4.7 instead of hidden:
  a "home-field advantage" — Claude Opus +20.5 in its native SDK,
  GPT-5.2 peaks in OpenAI's, Kimi-K2 loses ~12.8 when moved
- Their conclusion: a score is always "this model, in this scaffold"

## Hard questions — where it's honestly thin

- The judges and the simulated user are themselves specific models
  (Claude/Gemini family); a contestant whose style matches the judge
  may get a friendlier read
- A single-scaffold main table disadvantages models tuned for another
  harness — the paper's own Kimi-K2 result shows it
- Digital/software work only; nothing embodied or physical
- Judge-based scoring of visual rubrics is an approximation of human
  visual judgment, however well validated

## What our own official-harness runs showed (all verified 2026-11-28)

- Results: Gomoku certified clean 4/5 ($1.41); Frontend 5/5, all first
  attempts ($1.25); Backend best scores 10/6/10/6/10 ($13.77) — Backend
  is scored by deterministic rubric scripts, no LLM judge at all
- Backend's $13.77, from OpenRouter's official per-request ledger
  (2:33–3:19 PM window): 272 requests, 45.7M prompt tokens, 40.8M of
  them cached (~89%), 355K output tokens = $6.12 cached input + $6.13
  uncached input + $1.51 output. Prompt caching DID apply; without it
  the same run would have cost ~$59. The cost is volume: that harness
  generation keeps ONE session for the whole scenario and resends the
  full history every request (context grew to ~349K tokens)
- Turns are the comparable number across setups: our Backend took 272
  requests vs the paper's 37–105 turns per scenario. Token totals are
  NOT comparable — the paper's Table 3 token figures were not produced
  by the released code (it has no token accounting) and their counting
  basis is not stated
- Why didn't the contestant use the memory-bank tools? The tools
  (initialize/read/update_memory_bank, registered by the bridge,
  @gair/sii-cli) appear in every request's tool list, but no slot ever
  carries the instruction to use them: the harness passes the scenario
  `.env` system prompt — the authors' template one-liner 'You are a
  helpful assistant.' — and the bridge has no richer native prompt of
  its own (absent an override it sends ""). The only place the
  instruction exists is the CLI's human-invoked `/memory-bank init`
  command template (buildMemoryBankInitPrompt in the bundle) — a
  workflow a person triggers by hand; the fully automatic harness
  never triggers it. Result: 0 memory-bank calls in all three of our
  runs. Do NOT say "Spark was told and ignored it" — it was never told
- Proof it was the missing instruction, not the model (verified
  2026-11-28, two probes on the Mac, harness conditions unchanged,
  system prompt left as the one-liner): deliver the instruction and
  Spark uses the tools immediately. Probe 2 delivered the authors'
  ORIGINAL buildMemoryBankInitPrompt text verbatim — extracted from
  the bundle and assembled exactly as their code assembles it
  (working directory, initArgs JSON, six file names, "\n" join;
  archived at ~/probe_mb2/prompt_used.txt) — and Spark ran the whole
  workflow: all six .sii/memory-bank/ files created and filled with
  content citing its sources. Probe costs: $0.0496 + $0.0613
- Was Gemini told? No (paper checked 2026-11-28). §4.6 frames
  Gemini-3-Pro's memory use as spontaneous behavior ("stands out as
  the sole model to effectively leverage long-term memory
  capabilities... While other models rely entirely on their context
  window"); Appendix Table 6 exact counts: Gemini initialize 7,
  update 22, read 1, save 2; Grok initialize 1, update 1; Qwen
  initialize 2, update 5; the other six models initialize 0. The
  paper never mentions instructing any model ("system prompt"
  appears 0 times). So: nobody was told; Gemini is the outlier that
  self-initiates, and Spark behaves like 7 of the paper's 9 models.
  (Caveat: the authors' internal run config is unpublished — this
  rests on the released harness plus the paper's own framing)
- What the authors release: the repo ships 33 example `meta_eval.json`
  files (a `claude/` folder per scenario) — one model's example runs,
  not systematic per-model data; the paper's per-task numbers for its
  9 models were never published

## Our tour vs the paper — substitutions to disclose out loud

- Contestant: Muse Spark 1.3 via the Meta Model API (budget-capped at
  $4.50), in our scaffold — not a paper row; the paper has no Meta model
- Sandbox: the paper's *real* Docker sandbox (agent-infra/sandbox),
  running locally via Colima — this one is not a substitution anymore
- Judges: Meta model by default; if `ANTHROPIC_API_KEY` /
  `GOOGLE_API_KEY` are exported on the Mac, the tour automatically uses
  the paper's actual Claude text judge and Gemini vision judge, and
  each judges.json records which judge scored that subtask
- Simulated user: the judges' failed-rubric list fed back verbatim —
  in substance what the paper's user-sim returns
- Scope: one complete scenario (Gomoku, Game/scenario1 — the paper's
  own Figure 3 example), all 5 subtasks, instead of all 138 tasks
