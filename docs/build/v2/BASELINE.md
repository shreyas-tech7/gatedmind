# Baseline (v0.1.0-rc1, measured 2026-12-06 on `upgrade/v2` at the start of v2)

Commands: `./init.sh`, `pytest --cov=src/gatedmind`, `ruff check src tests scripts`, `mypy --strict src/`.

| Item | v0.1 value |
| --- | --- |
| Tests | 74 passed |
| Line coverage on `src/gatedmind` | 88% (`mcp_server.py` 0%, `cli.py` 71%, `embed.py` 69%) |
| `ruff check` and `ruff format --check` | clean |
| `mypy --strict src/` | 77 errors in 12 files |
| Mutation score | not measured |
| CI on `main` | green (CI workflow) |
| Link check | pass (v2 prompt file is skipped on purpose) |

## README headline numbers and where they come from

Source: `results/final-seed2.json`, run 2026-11-20, seed 2, 200 questions, 303 documents, 40 people, top 4 chunks.
Model: the scripted fake model in `gatedmind.model`. **Every number below is from a fake model.**

| Mode (BM25) | Accuracy | Leak rate |
| --- | --- | --- |
| 1 pre-filter | 100.0% | 0.0% |
| 2 post-filter | 87.5% | 0.0% |
| 3 redact after | 51.5% | 63.5% |
| 4 none | 50.5% | 87.5% |

The leak in mode 3 is a script that paraphrases on purpose. No real model, paraphrase, injection or attacker has been run.

## After (v0.2.0, measured 2026-12-07 on `upgrade/v2`)

Same commands. The numbers are written by `scripts/measure_quality.py` into `results/quality.json` and shown in the README table "Before and after".

| Item | v0.1 | v0.2 |
| --- | --- | --- |
| Tests | 74 | 235 |
| Line coverage on `src/gatedmind` | 88% | 89% (floor 85% in `pyproject.toml`) |
| `mypy --strict` | 77 errors | 0 errors, run by `init.sh` and CI |
| Mutation score (mutmut 3, `access.py`, `redactor.py`, `modes.redact`) | not measured | 94.0% (237 of 252 killed) |
| Real models run | none | 2 (`qwen2.5:3b`, `llama3.2:3b`) |
| Mode 3 leaks, seed 2 | 127 of 200 (scripted model) | 1 of 560 (real models, first redactor), 0 of 560 with the overlap redactor |
