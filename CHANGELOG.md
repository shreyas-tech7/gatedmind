# Changelog

## v0.2.0 (2026-12)

Real models, an outside check and a release pipeline.

- Real-model results: two open models (`qwen2.5:3b`, `llama3.2:3b`) recorded in GitHub Actions with Ollama and replayed offline. The README headline uses these numbers, with Wilson intervals and the rule of three. The scripted numbers moved to their own table.
- 80 human-style questions written by a blind writer from role descriptions only.
- A stricter leak judge (numeric normalization, per-kind readers, a rounding rule, unit-aware matching), a fabricated-citation count and a labeled paraphrase study.
- An overlap redactor for mode 3: tolerant citation ids, rare tokens, shared word runs and optional embedding similarity. It closed the leaks the first redactor left on both seeds.
- Planted prompt injections (30 per seed) and the leaks they cause, per mode.
- An automated red team: an attacker model of a third family, 20 turns per goal, 15 goals per mode.
- A per-access-set BM25 index (`--retrievers bm25set`) with a test that a rare word in a forbidden document no longer moves scores.
- An outside check against OpenFGA: 0 disagreements over every person and document pair on both seeds, and an optional OpenFGA resolver (`ask --resolver openfga`).
- Engineering: `mypy --strict`, a coverage floor of 85%, Hypothesis property tests, mutation testing of the resolver and the mode 3 redactor, CodeQL, OpenSSF Scorecard, Dependabot and every action pinned by SHA.
- A docs site (mkdocs-material, built by a workflow) with results, red team, demo, reference architecture, design and runbook pages.
- Release pipeline: `release.yml` builds the wheel and sdist on a release or a `v*` tag and publishes to PyPI by trusted publishing only when the repo variable `PUBLISH_PYPI` is `true`.
- Cleanup: v1 build files moved to `docs/build/v1/`, a shorter README, `SECURITY.md`, `CITATION.cff` and a pull request template.

## v0.1.0-rc1 (release candidate, 2026-11-20)

Release commit: `7cdf4ce32fc6bd2c445e98b3bc519f7c857ae7c1`


- Synthetic org generator with three traps: a restricted twin, a single-person note and a folder that passes its rules to its files.
- SQLite index with access rules on every chunk, BM25, MiniLM through FastEmbed and a hash embedder for tests.
- Four enforcement modes: pre-filter, post-filter, redact after and none.
- Scripted fake model that quotes its context and paraphrases facts in a summary line.
- Eval suite of 200 questions per seed with accuracy, leak rate, over-blocking and latency.
- Leak gate test that fails the build on any leak in modes 1 or 2.
- Audit log with IDs and counts only, and a test that no document text reaches it.
- MCP server with `search`, `get_doc` and `who_knows`, and a stdio smoke test with the official client.
- Final numbers from held-out seed 2 in `results/final-seed2.json`, with seed 1 numbers in `results/dev-seed1.json`. The README tables come from these files by script.
- Security fixes from the release audit: tool errors fail closed without internal details, the audit log file is owner-only, and the index path is escaped as a file URI.
- Study-later kit and hand-off: walkthrough, interview questions, security checks, human steps and a Cowork prompt.
