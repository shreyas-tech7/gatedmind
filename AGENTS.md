# AGENTS.md

Every agent (Claude Code, Cowork, Codex, Hermes) reads this file before it does anything.
Confirm with this first line in your reply: "Read AGENTS.md (version <date>)."

AGENT-RULES START (version 2026-11-30)
These are stand-in rules. The agents-kit installer replaces everything between the
START and END lines with the current shared rules. Do not edit this block by hand.

1. Do not ask questions. If something is not clear, write your assumption and continue.
2. Do not stop until you have a deliverable result.
3. Use free tools and free tiers only. Do not spend money.
4. Skip any step that needs a key, a sign-in or a payment. List it under "Manual steps".
5. Never commit secrets. Keys go in .env (git ignored). List every key in .env.example.
6. Ask before you delete files, rewrite history or change anything you cannot undo.
7. Write the least code that works. Test each step before the next step.
8. Record each real choice (stack, service, data model) in DECISIONS.md.
9. Keep README.md and PROJECT_CONTEXT.md true when setup or commands change.
10. End with a plain recap: what works, what is left, Manual steps.
AGENT-RULES END

## Project notes

Put rules that are only for this project below this line. The installer keeps them.

- Read docs/build/v1/PROJECT_CONTEXT.md next, then docs/build/v2/PROGRESS.md, docs/build/v2/feature_list.json and docs/build/v2/DECISIONS.md. Decisions go in `docs/build/v2/DECISIONS.md`. The v1 build files are in `docs/build/v1/`.
- Run `./init.sh` before and after any change. It makes `.venv`, installs the package with its dev tools, runs ruff (lint and format check), checks links and runs every test offline.
- Never type numbers into README.md or `docs/index.html`. Run `.venv/bin/gatedmind readme` to rewrite them from `results/`.
- Seed 1 is for building. Seed 2 is held out and runs only with `--final`.
- Never change tests or answer keys to make code pass. A leak in mode 1 or 2 fails the build. Fix the enforcement code.
- Tests run offline. No keys and no real model.
- Docs use no em dashes, no dashes as punctuation and no semicolons. A test checks it.

### Commands

| Task | Command |
| --- | --- |
| Install, lint and test | `./init.sh` |
| Lint only | `.venv/bin/ruff check src tests scripts` and `.venv/bin/ruff format --check src tests scripts` |
| Test only | `.venv/bin/python -m pytest` |
| Build | No separate build. `uv pip install -e ".[dev]"` inside `init.sh` installs the `gatedmind` command. |
| Ask one question | `.venv/bin/gatedmind ask --as p005 --mode prefilter "question"` |
| Run the eval suite | `.venv/bin/gatedmind eval --seed 1 --out /tmp/seed1.json` |
| Serve the MCP tools | `.venv/bin/gatedmind serve --seed 1 --audit logs/audit.jsonl` |
| MCP smoke test | `.venv/bin/python scripts/mcp_smoke.py` |
| Rewrite README blocks | `.venv/bin/gatedmind readme` (CI runs `readme --check`) |
| Regenerate the CLI page and the demo data | `.venv/bin/python scripts/make_cli_reference.py` and `.venv/bin/python scripts/make_demo_data.py` |
| Build the docs site | `pip install -r site/requirements.txt`, then `mkdocs build -f site/mkdocs.yml --strict` |

Needs Python 3.11 or newer and uv. The dense retriever needs the `dense` extra and `scripts/fetch_model.py`.

### Folder map

- `src/gatedmind/`: the package. `modes.py` holds the four enforcement modes, `tools.py` and `mcp_server.py` the MCP tools.
- `tests/`: pytest suite, offline. `test_leaks.py` is the leak gate.
- `data/seed1/`, `data/seed2/`: the synthetic company and questions.
- `results/`: eval results. The README reads numbers only from here.
- `scripts/`: model fetch, MCP smoke test, link checker, social preview.
- `docs/`: the docs site pages (built with mkdocs from `site/mkdocs.yml`), walkthrough, security checks, release check and build briefs. `docs/results.md`, `docs/redteam.md`, `docs/cli.md` and `docs/assets/demo-data.json` are generated.
- `site/`: the mkdocs-material config and its pinned requirements. `.github/workflows/pages.yml` builds it.
- `evals/cases.jsonl`: behaviour cases for the MCP tools and the enforcement modes, each tied to a test.
