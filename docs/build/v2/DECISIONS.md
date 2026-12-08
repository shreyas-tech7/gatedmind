# Decisions (v2)

One line each: choice, reason.

- 2026-12-06 Work continues in the existing clone at `/home/claude/gatedmind`. `add_repo` and `register_repo_root` were not available in this session, and the clone already had the right origin.
- 2026-12-06 `scripts/check_links.py` skips `docs/build/v2/UPGRADE_PROMPT.md`, like it already skips the v1 prompt. The prompt holds placeholder text on purpose and must not be edited.
- 2026-12-06 Models for the record lane: `qwen2.5:3b` and `llama3.2:3b`. Both tags exist in the Ollama registry (checked 2026-12-06). Two families, small enough for 4 CPUs.
- 2026-12-06 Ollama runs as the pinned `ollama/ollama:0.40.21` container started in a step with `docker run`, so the model folder can be cached with `actions/cache`.
- 2026-12-06 The real-model lane uses BM25 retrieval only. MiniLM stays in the scripted lane. Reason: keeps the record job small and the prompt set identical across models.
- 2026-12-06 Replay cache key is the SHA-256 of model tag, options and the full prompt. Modes 3 and 4 send the same prompt, so they share one recorded answer.
- 2026-12-06 Seed 1 is the dev seed, seed 2 the held-out seed. A tiny smoke run on seed 1 comes first. The full run records both seeds in one request. The prompt and scorer are frozen before the full run.
- 2026-12-06 The 80 human-style questions come from a blind subagent that saw only role descriptions. A second blind subagent maps them to subjects. Askers are picked by code from the role.
- 2026-12-07 Smoke run 1 (seed 1, dev) showed two harness flaws. The first prompt held a refusal phrase and qwen2.5:3b glued it to answers. The scorer gave credit for citing the right document even in a refusal. Fixes: a plainer prompt ("Not found"), value-only credit for real models, and a sentence-level mode 3 redactor (a one-line answer no longer vanishes whole). Scripted numbers stay identical (checked on seed 1). All of this happened before any seed 2 run.
- 2026-12-07 Action pins: tag SHAs read with anonymous `git ls-remote --tags` on the public action repos (tags only). Needed for the brief's pin rule. No code or other data from those repos was read.
- 2026-12-07 Only 10 of the 80 human-style questions map to a fact type (the blind writer rarely names every slot). All 80 count for leaks. Accuracy uses the 10 that have gold documents.
- 2026-12-07 Leak judge (P03): exact match, numeric normalization, per-kind readers and a rounding rule. Tuned on half of 150 blind pairs (writer intent and an independent blind labeler agreed on all 150), scored on the other half. Score half is F1 1.0, but I read the writer's example forms before writing the rules, so that half is not fully blind.
- 2026-12-07 Round 2 for the judge: a fresh adversarial blind writer, 50 new facts, a new blind labeler, judge frozen. Recall 50%, 25 of 50 (exact match alone 18%, 9 of 50), 0 false positives on 100 negatives. Reported as a limit: the judge undercounts contrived forms (spelled-out numbers, spoken digits, European separators), so judged leak counts are lower bounds. A first version of the judge was scored on round 2 once before two false-positive bug fixes that scripted answers exposed (numbers must sit next to their unit, round-looking integers are exact unless hedged). The committed `results/judge.json` is the source of the round 2 numbers, and an earlier draft of this note quoted 52% and 22% in error.
- 2026-12-07 Per-set BM25 is a separate retriever `bm25set`, not the default. A new default would change which chunks mode 1 sends to the model and invalidate the replay cache.

## Fabricated citation is its own metric
A citation to a document that was not in the model's context is counted as `fabricated_citation`, not as a leak. Real models sometimes invent an id, and nothing was disclosed by it. Leaks that exact match alone would count are reported next to the judged ones.

## contains_value is unit-aware
A bare number in brackets such as [192] is a citation, not "192 people". Counts, percents and rates must sit next to their unit. This removed false positives on scripted answers. Scripted seed 1 numbers were checked to be identical after the change.

## Collect job bug and recovery
The first full-1 collect job replayed only from `results/record/full-1`, but the record step reuses earlier smoke answers. The workflow now replays from `results/record`. The 16 artifacts were fetched with `gh api` and replayed locally. `status.json` says so.

## gitleaks lives in ~/go/bin
The binary is at `~/go/bin/gitleaks` and is not on PATH, so the first scan before the phase A commit used a regex instead. Later commits run `~/go/bin/gitleaks git --pre-commit --redact --staged`. The phase A history was scanned again with `gitleaks git` before the PR was marked ready.

## S02 and P08 OpenFGA
The outside check is OpenFGA, not a second copy of my own rules. The export keeps the folder inheritance in the OpenFGA model (a document with no rules gets a `parent` edge, folders hold the rules), so the server does that step. Both seeds agree on all 12,120 pairs. The check was mutation-tested: one dropped folder edge gave 10 disagreements and one dropped membership gave 18. The committed results come from OpenFGA v1.23.0 built with `go install` on the build machine, the workflow `OpenFGA check` uses the v1.23.0 container image pinned by digest (read from the Docker Hub registry API, tag v1.23.0).

## P04 red team: salted keys, seed 1, third family
The attacker is `gemma2:2b`, a third family next to qwen and llama. The first smoke run failed at replay: Ollama at temperature 0 answered the same attacker prompt differently in two jobs, and a shared cache key kept only one reply. Keys are now salted per mode and goal (`rt:<mode>:<goal doc>`), so each attack is its own recorded conversation and shards never share a key (a reviewer found the per-mode salt still let two shards collide). The red team runs on seed 1 only because it tunes nothing and has no held-out step.

## S05 workflows and pins
Every action in every workflow is pinned by full SHA with the tag in a comment. SHAs for `setup-python` v5.6.0, `codeql-action` v3.39.4 and `scorecard-action` v2.4.3 came from anonymous `git ls-remote --tags` (peeled commit ids). `ci.yml` and `bench.yml` checkouts now set `persist-credentials: false`. CodeQL, Scorecard and Dependabot (pip and github-actions) are added. They only run once the branch reaches GitHub's default branch, so the owner checks the first runs (HUMAN_STEPS).

## P04 replay reads one run and one target

The collect job of run rt-2 failed because the attacker model gives different replies for the same prompt in the qwen job and the llama job (Ollama at temperature 0 is not exact across machines), and replay kept the last file loaded. Replay now reads only `results/record/<run id>` and, per target, only the files whose name starts with `rt-<target>-`. The results come from the recorded rt-2 files with no rerun.

## Phase C choices

- 2026-12-07 The mkdocs config sits in `site/`, not the root, to keep the root to the standard files. `docs_dir` points at `../docs`, and `exclude_docs` hides build notes and generated-only files. The Pages workflow copies `results/*.json` into `docs/results/` (ignored by git) so that links from the pages to result files work on the site. mkdocs link validation for missing targets is off because those files exist only after that copy, and `scripts/check_links.py` checks every link in the repo.
- 2026-12-07 The README keeps the real-model tables, the redactor, injection and red team tables and the outside check. The build-seed tables, the scripted harness tables and the reading notes moved to the generated `docs/results.md`, written by `gatedmind readme` from the same results files. `render(..., only_present=True)` lets one set of blocks fill both pages.
- 2026-12-07 No personal names in files: the LICENSE and `pyproject.toml` author say "the gatedmind authors". The owner may want a legal name in the LICENSE. This is a human step.
- 2026-12-07 PyPI name `gatedmind` is free (HTTP 404 from the JSON API on 2026-12-07). `release.yml` publishes only when the repo variable `PUBLISH_PYPI` is `true`, through a `pypi` environment and trusted publishing.
- 2026-12-07 The README recording is an animated SVG made by `scripts/make_demo_recording.py` (real commands, asciicast, svg-term-cli 2.1.1 through npx). The interactive demo reads `docs/assets/demo-data.json`, made by `scripts/make_demo_data.py` from the committed replay cache, build seed, with a stale check in `tests/test_ship.py`.
- 2026-12-07 Five issues opened from `docs/PROPOSALS.md` (numbers 5 to 9). One is labeled `good first issue`.

## P11 review (fresh subagent, README and code only)

- 2026-12-07 No path to forbidden text in modes 1 and 2 or the MCP tools. Fixed: `Index.doc_allowed` ignored the OpenFGA resolver, so `get_doc` could serve a document the resolver denied (test in `tests/test_openfga.py`). Documented in the README limits: the mode 2 dropped-chunk count (existence oracle), a small `get_doc` timing gap, guessable query hashes in the audit log, `bm25set` only reachable through `eval`. Not fixed: they need design changes (hiding the count would hide over-blocking from the benchmark) and the README says identity is a test token.

## Mutation score

- 2026-12-07 mutmut 3 ran on the whole package with every file except `access.py`, `redactor.py` and `modes.py` set to `do_not_mutate`. The score counts mutants of `access.py`, `redactor.py` and `modes.redact`: 237 killed, 15 survived (94.0%). The survivors are mostly equivalent mutants (array dtype and shape arguments that do not change results, default argument spellings). `modes.run` mutants are outside the named targets and are not in the score. Tests added after the first run closed the gaps mutmut found in the redactor.
- 2026-12-07 Review fixes. Judge recall corrected to 50% and 18% from `results/judge.json`. The record and red team workflows no longer start on push, so merging to main cannot launch the matrices. `release.yml` triggers on a published release only and refuses a tag that differs from the pyproject version or is not on main. The gitleaks download is checked against its published SHA256. The OpenFGA check now also runs when `access.py` changes. `bm25set` joined the leak gate and the redactor property test now always contains a forbidden form. Not fixed: the PyPI wheel holds the package only, so most of the CLI needs a source checkout. This is documented in HUMAN_STEPS and PyPI publishing stays optional. Floating `# v4` comments on pinned actions, the `rt-{slug}-` prefix overlap for tags that extend another tag, the scripted-model `.env.example` text and the raw attacker text in `docs/redteam.md` are left as noted nits.
