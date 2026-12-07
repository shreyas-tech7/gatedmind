Session: running since 2026-12-07T02:42:37Z

## Phases

| Phase | State | Date |
| --- | --- | --- |
| A Real numbers | done | 2026-12-06 |
| B Depth and outside check | not started | |
| C Ship | not started | |
| D Prove and polish | not started | |

## Log

- 2026-12-06 session 1: first-run setup done (BASELINE, SCOPE, DECISIONS, BLOCKERS, feature_list, PLAN). Next: A2 llm.py, record workflow, smoke run.
- 2026-12-07 session 1: record lane works (smoke-1, smoke-2 green). Full run `full-1` started (2 models, seeds 1 and 2, 4 shards). Done: P02 (human questions), P07 (bm25set). Waiting on `record: full-1` for S01 and P01. Expected commit message `record: full-1` from github-actions[bot]. Check with `git fetch origin && git log origin/upgrade/v2 -3`. After it lands: `git pull --rebase`, `gatedmind readme --check`, `pytest`.
- 2026-12-07 session 1: phase A done. `full-1` results committed (qwen2.5:3b and llama3.2:3b, seeds 1 and 2). Done: S01, P01, P02, P03, P07. Draft PR opened. Next: phase B (P04 red team, P05 injection set, P06 redactor, S02 outside check with OpenFGA). gitleaks is not installed in the cloud session, see DECISIONS.
