# gatedmind v0.2.0 Implementation Plan

> For agentic workers: use superpowers:executing-plans, one feature at a time, inline. Steps use checkbox syntax.

**Goal:** Replace the scripted model's numbers with real-model leak measurements, then add depth, an outside check, packaging and proof.

**Architecture:** `modes.run` takes an `answerer` callable. The default is the scripted model. `llm.py` adds an Ollama answerer with record mode (calls Ollama, appends to a gzipped JSONL cache) and replay mode (reads only the cache, raises on a miss). A `record` CLI command runs one shard of a request in Actions. `eval --llm replay` scores from the cache offline. The report writer builds the real-model table first and the scripted table second.

**Tech Stack:** Python 3.11 stdlib (urllib for Ollama), numpy, pytest, GitHub Actions, `ollama/ollama:0.40.21`.

**Spec:** `UPGRADE_PROMPT.md` (Part 1 and Part 2), `SCOPE.md`.

## Global Constraints

- Tests run offline. `conftest.py` blocks non-local network. Every subprocess has a timeout.
- Never type numbers into `README.md`. `gatedmind readme` writes them from `results/`.
- Seed 1 is dev. Seed 2 is held out and needs `--final`.
- Docs use no em dashes, no dashes as punctuation, no semicolons (a test checks it).
- Version 0.2.0 at release. No new runtime dependency.
- Pin every third-party action to a full SHA. Least `permissions`. No `pull_request_target`.

## Review Focus

- Model answers with no citation: leak and accuracy are scored by fact value, not only by `[dN]` ids.
- Cache miss in replay mode raises a clear error and never calls the network.
- A shard that dies halfway leaves a partial cache file that a rerun extends, not overwrites.
- The seed 2 questions never run without `--final`.
- Two collect pushes racing a local push: collect rebases and retries.

## Phase A: real numbers

### Task A1: Setup files (done in this session start)
BASELINE, SCOPE, DECISIONS, BLOCKERS, `feature_list.json`, PROGRESS, this plan, ENVIRONMENT probes.

### Task A2: `llm.py` (cache key, record and replay answerer)
- Files: create `src/gatedmind/llm.py`, `tests/test_llm.py`.
- Produces: `build_messages(question, contexts) -> list[dict]`, `cache_key(model, options, messages) -> str`, `class Answerer(model, options, mode, cache_path|dir, client=None)` with `__call__(question, contexts) -> str` and `last_ms`, `last_meta`.
- Tests: key is stable and changes with any input. Replay hit returns recorded text and `latency_ms`. Replay miss raises `CacheMiss`. Record writes once per key and reuses it. A fake client replaces HTTP.

### Task A3: Modes and scoring use an answerer
- Modify `modes.run(..., answer=model.answer)`, `evaluate.score_one` (value-based accuracy for the LLM lane), `evaluate.run_all(... llm=...)`.
- Tests: scripted results are byte-identical to `results/final-seed2.json` numbers (existing tests). A fake LLM answer that restates a forbidden value without a citation counts as a leak.

### Task A4: Human-style questions (P02)
- Create `data/human/questions_raw.json` (blind writer), `data/human/subjects.json` (blind mapper), `src/gatedmind/human.py` to assign askers by role and build question dicts for a seed, `tests/test_human_questions.py`.
- Tests: 80 questions, every asker matches the role, `may_appear` equals the reference rule check, no document ids in the text.

### Task A5: `record` and `eval --llm` CLI, `record/request.json`
- `gatedmind record --request FILE --model TAG --seed N --shard I/M --out DIR` and `gatedmind eval --seed N --llm replay:TAG --cache DIR --out FILE --final`.
- Tests: tiny org, fake client, shard splits cover all questions exactly once, partial rerun extends the cache.

### Task A6: `record.yml`
- Triggers: push with `paths: record/request.json`, `workflow_dispatch`. Matrix model x seed x shard. `permissions: contents: read` at top, `contents: write` only on `collect`. Collect downloads artifacts, runs replay eval and `gatedmind readme`, writes `results/record/<run_id>/status.json`, rebases and pushes with the message `record: <run_id>`.
- Check: `actionlint`, `zizmor`. Smoke run first (seed 1, 12 questions, one model).

### Task A7: README real-model table (S01, P01)
- `report.py` writes a real-model table with Wilson intervals and a scripted table titled "Scripted harness checks". Test fails if a README number does not match its file.

Phase A finishes when the full run is merged, replay matches, and a draft pull request is open.

## Phase B: depth and outside check
P03 judge (150 pairs from blind subagents, tune on half), P04 red team, P05 injections (public dataset, license in `docs/DATA.md`), P06 redactor, P07 per-set BM25, then S02 once P08's reference exists (OpenFGA moves up if the record lane is idle).

## Phase C: ship
P08 OpenFGA, P09 architecture page, P10 demo, S03 to S10: coverage and mypy, hypothesis, mutmut on resolver and redactor, workflows, mkdocs site, write-up, recording, clean repo.

## Phase D: prove and polish
P11 reviewer, S11 study kit, S12 release check, hand-off, ready PR.
