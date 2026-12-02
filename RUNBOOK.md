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
