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
