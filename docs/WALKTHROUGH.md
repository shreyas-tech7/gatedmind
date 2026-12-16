# Walkthrough

A tour of every file. Short sentences, one idea each.

## The big picture

The repo makes a fake company. The company has people and documents. Each document has rules about who may read it. Someone asks a question as one of the people. The system searches the documents. One of four modes decides what the search may return. A fake model writes an answer from what it got. A scorer checks the answer for leaks.

## Source code (`src/gatedmind/`)

- `org.py` makes the fake company. It has 4 departments and 40 people. Each person has a department, a role and some projects. It writes about 300 short documents. Each document holds one fact, like a budget or a date. Each fact value is unique, so a value in an answer points to one document.
- `org.py` also holds the access rules (the resolver itself now lives in `access.py` and `org.py` re-exports it). A rule is a list of names, called principals. `principals()` lists every name that fits a person. `can_read()` says yes when a document's list and the person's list share a name. This is the reference check. The scorer trusts it.
- `org.py` plants three traps. The twin is a restricted draft that copies an open document with a new number. The single-person note has exactly one reader. The folder trap is a file with no rules of its own, so it takes its folder's rules.
- `questions.py` writes the 200 questions. Each one asks for one fact. Each one names an asker. Each one lists the documents that the asker may see (`may_appear`). Some questions swap a word for a synonym.
- `bm25.py` is a classic word-match search. It is written with numpy, no search engine needed.
- `embed.py` turns text into vectors. The hash embedder is a fake for tests. The MiniLM embedder is a small real model that runs on a CPU through FastEmbed.
- `index.py` cuts each document into chunks of two sentences. It saves every chunk in SQLite. It also saves one grant row per chunk and principal. That is the access metadata. `allowed_rows()` asks SQL which chunks an identity may read. `search()` ranks chunks, and can limit the ranking to given rows.
- `model.py` is the fake model. It quotes the best sentence of each chunk with the document ID in brackets. Then it writes a summary line. The summary restates each fact in new words. That is how a real model leaks after redaction.
- `modes.py` holds the four modes. Pre-filter limits the search to allowed rows. Post-filter searches everything, then drops forbidden chunks. Redact lets the model see everything, then removes bad lines from the answer. None does nothing.
- `metrics.py` has the math. Wilson intervals for rates. The rule of three. Percentiles and a bootstrap for latency.
- `evaluate.py` runs every question through every mode. It scores leaks, accuracy, over-blocking and latency. It uses `org.can_read`, not the SQL grants, so an index bug shows up as a leak.
- `audit.py` writes one JSON line per tool call. It keeps the identity, the action, the returned document IDs and the denied chunk count. It keeps a hash of the query, never the text.
- `tools.py` holds the three tools: `search`, `get_doc` and `who_knows`. They always use pre-filter. `get_doc` gives the same error for a missing document and a forbidden one.
- `mcp_server.py` serves those tools over stdio with the official MCP SDK.
- `report.py` writes the README result blocks and `docs/index.html` from the results files.
- `access.py` holds the resolver: `principals`, `effective_grants` and `can_read`. It is the ground truth for every leak count and is mutation tested.
- `redactor.py` is the overlap redactor for mode 3: tolerant citation ids, rare tokens, shared word runs and optional embedding similarity.
- `judge.py` decides whether an answer states a fact: numeric normalization, per-kind readers and a rounding rule.
- `llm.py` records and replays real model answers (`Answerer`, `Chatter`) with a cache keyed by a SHA-256 of the model, the options and the messages.
- `inject.py` plants one-sentence prompt injections into allowed documents.
- `redteam.py` runs an attacker model against a mode, 20 turns per goal, and stops at the first leak.
- `openfga.py` exports the company to an OpenFGA model, compares every person and document pair and can serve as the resolver.
- `human.py` builds the 80 human-style questions from a blind writer's questions and labels.
- `cli.py` is the `gatedmind` command. It refuses any seed but 1 unless you pass `--final`.

## Data and results

- `data/seed1/` holds the build seed: `org.json` and `questions.json`.
- `data/seed2/` holds the held-out seed. It was made once, for the final run.
- `results/dev-seed1.json` is the build run. `results/final-seed2.json` is the final run. Both use the scripted model.
- `results/llm-<model>-seed<N>.json` are the real-model results, scored offline from the committed answers in `results/record/`. `redactor-`, `injection-`, `redteam-` and `openfga-` files hold the other studies. `quality.json` holds the test, coverage, type and mutation numbers.
- `data/judge/`, `data/human/` and `data/injections/` hold the labeled pairs, the human-style questions and the injection texts. `record/` holds the requests that start the record workflows.

## Tests (`tests/`)

- `conftest.py` blocks every network call that is not local. `test_network_guard.py` proves it.
- `test_org.py` and `test_questions.py` check the company, the traps and the questions.
- `test_index.py` checks that the SQL grants match `can_read` for every person and chunk.
- `test_model.py` and `test_modes.py` check the fake model and the four modes.
- `test_leaks.py` is the leak gate. Modes 1 and 2 must show zero leaks. Modes 3 and 4 must show some. A broken pre-filter must get caught.
- `test_audit_and_tools.py` checks the tools and that no document text reaches the audit log.
- `test_mcp_smoke.py` starts the real MCP server and calls each tool.
- `test_redactor.py`, `test_inject.py`, `test_redteam.py`, `test_openfga.py` and `test_properties.py` cover the v0.2 modules. `test_properties.py` holds the Hypothesis tests. `test_ship.py` checks the version, the SHA pins, the root folder and the docs site pages.
- `test_cli.py` checks the seed guard. `test_repo.py` checks the README and the docs.
- `test_evals.py` checks that every case in `evals/cases.jsonl` names a test that exists.

## Scripts (`scripts/`)

- `fetch_model.py` downloads MiniLM and checks two hashes.
- `mcp_smoke.py` is the MCP smoke test with the official client.
- `check_links.py` checks every link in the docs.
- `make_demo_data.py`, `make_cli_reference.py` and `make_demo_recording.py` write the demo data, the CLI page and the README recording. `make_injections.py` builds the injection set. `measure_quality.py` writes `results/quality.json`.
- `make_demo_gif.py` writes `docs/assets/quickstart.gif`, the quickstart recording in the README. It needs Pillow, which `uv run --no-project --with pillow` provides.
- `make_social_preview.py` draws `docs/social-preview.png` with no image library.

## Project files

- `init.sh` installs, lints, checks links and runs every test.
- `docs/build/v1/` holds the v1 build's memory (`PROGRESS.md`, `HANDOVER.md`, `BLOCKERS.md`, `DECISIONS.md`, `feature_list.json`). `docs/build/v2/` holds the same for the v0.2 upgrade, plus `BASELINE.md`.
- `site/mkdocs.yml` and `.github/workflows/pages.yml` build the docs site. `release.yml` builds the wheel and publishes only when `PUBLISH_PYPI` is `true`. `record.yml`, `redteam.yml` and `openfga.yml` run the real-model, attacker and OpenFGA jobs. `codeql.yml` and `scorecard.yml` are the scans.
- `.github/workflows/ci.yml` runs `init.sh`, the README check and the MCP smoke test. Its hygiene job checks the required files, refuses tracked env files and runs gitleaks.
- `AGENTS.md` holds the shared agent rules and this repo's commands. `CLAUDE.md` loads it.
- `docs/RUNBOOK.md` says how to start, stop, roll back and check the tool.
- `docs/SCOPE.md` says what the MCP tools may do. `docs/DESIGN.md` is the design doc and `docs/writeup.md` the write-up. `evals/cases.jsonl` lists behaviour cases, each tied to a test.
- `.gitattributes` sets LF line endings and marks images as binary.
