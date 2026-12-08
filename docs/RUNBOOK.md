# Runbook

gatedmind is a local command line tool with an optional MCP server over stdio. Nothing is deployed.

## Start

```bash
./init.sh                 # makes .venv, installs, lints, checks links, runs every test offline
.venv/bin/gatedmind ask --as p005 --mode prefilter "What is the Q3 2027 budget for project atlas?"
.venv/bin/gatedmind serve --seed 1 --audit logs/audit.jsonl   # MCP server over stdio
```

You need Python 3.11 or newer and uv.

## Stop

Press Ctrl+C, or close the MCP client. The server reads stdin and ends when the client hangs up.

## Deploy

There is no deploy. A release is a tag on `main` and a GitHub release, made by the owner. See `docs/HUMAN_STEPS.md`.

## Roll back

1. Find the merge commit of the change on `main`.
2. Run `git revert -m 1 <merge-sha>` on a new branch.
3. Run `./init.sh`, push the branch and open a pull request.

The rollback point for the December 2026 cleanup is the `main` head before it merged. It is recorded in the cleanup pull request.

## Check health

- `./init.sh` ends with `init.sh: all checks passed`.
- `.venv/bin/gatedmind readme --check` reports no changes.
- `.venv/bin/python scripts/mcp_smoke.py` calls all three tools and exits 0.
- The CI badge on the README is green.

## Rerun the record lane

The record lane runs real models in GitHub Actions and commits the answers. It needs no key.

1. Edit `record/request.json` (benchmark answers) or `record/redteam.json` (red team). Give the run a new `run_id`. An old id would overwrite a committed run.
2. Push the file to a branch, then start the workflow by hand from the Actions tab (`Record` or `Red team`, pick the branch, then `Run workflow`). A push alone starts nothing, so merging to `main` never launches the matrices.
3. Wait. Each job prints one line per question. The whole benchmark takes about 2 hours and the red team about 2 hours on 4 CPUs.
4. The `collect` job commits `results/record/<run id>/`, the scored results and the README. Pull with `git pull --rebase`.
5. Run `.venv/bin/gatedmind readme --check` and `.venv/bin/python -m pytest`.

Replay offline at any time:

```bash
.venv/bin/gatedmind eval --seed 2 --final --llm replay:qwen2.5:3b --out /tmp/qwen.json
```

## Recover from known failures

| Failure | Cause | Fix |
| --- | --- | --- |
| `replay failed: no recorded answer for key` in `collect` | The cache holds two runs, and the same prompt got different replies in each (Ollama at temperature 0 is not exact across machines) | Replay from one run folder: `--cache results/record/<run id>`. The red team replay already reads only the files of the target it scores |
| A matrix job fails or times out | A slow runner, or `ollama pull` failed | Rerun failed jobs from the Actions page. A rerun records only the prompts that are still missing |
| `collect` cannot push | Another commit landed first | The job retries five times. If it still fails, rerun it |
| Results look different after a rerun | A new run id gave new replies | Expected. Keep one run per table. Say which run the README uses in `docs/build/v2/DECISIONS.md` |
| `readme --check` fails in CI | A result file changed without the README | Run `gatedmind readme` and commit |
| `OpenFGA check` fails | The server image changed or the export drifted | Run `gatedmind openfga --export /tmp/fga` and compare with the model in `openfga.py`. The image is pinned by digest |
| Pages build fails | Pages is not set to deploy from Actions | Settings, Pages, Source: GitHub Actions. Only the owner can change this |
| `mutmut` leaves a `mutants/` folder | It works in a copy | The folder is ignored by git and the link check. Delete it when done |

## Rotate a key

gatedmind uses no keys. There is nothing to rotate. If a key is ever added, keep it in a local `.env` file, list its name in `.env.example` and never commit it.

## Common errors

| Message | Cause | Fix |
| --- | --- | --- |
| `unknown identity` | The `identity` is not a person in the seed | Use an ID from `data/seed1/org.json`, such as `p005` |
| `document not found or not allowed` | The document does not exist, or the identity may not read it | This is on purpose. Both cases give the same answer |
| `internal error` | A tool raised an unexpected error | Run the same call in a test to see the cause. Details stay out of the reply on purpose |
| Seed refused | A seed other than 1 without `--final` | Use seed 1 while building |
| Dense retriever fails | The `dense` extra or the model files are missing | Install `.[dense]` and run `scripts/fetch_model.py` |
| `readme --check` fails | Results changed but the README did not | Run `.venv/bin/gatedmind readme` |
