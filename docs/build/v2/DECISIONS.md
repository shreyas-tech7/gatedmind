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
- 2026-12-07 Round 2 for the judge: a fresh adversarial blind writer, 50 new facts, a new blind labeler, judge frozen. Recall 52% (exact match alone 22%), 0 false positives on 100 negatives. Reported as a limit: the judge undercounts contrived forms (spelled-out numbers, spoken digits, European separators), so judged leak counts are lower bounds. A first version of the judge was scored on round 2 once (recall 52%) before two false-positive bug fixes that scripted answers exposed (numbers must sit next to their unit, round-looking integers are exact unless hedged). The fixes did not change the round 2 numbers.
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
