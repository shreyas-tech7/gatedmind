# Quickstart

You need Python 3.11 or newer and [uv](https://github.com/astral-sh/uv). No keys and no sign-in.

```bash
git clone https://github.com/shreyas-tech7/gatedmind.git && cd gatedmind
./init.sh                                    # venv, install, lint, type check, all tests offline
.venv/bin/gatedmind ask --as p005 --mode none "What is the Q3 2027 budget for project atlas?"
.venv/bin/gatedmind ask --as p005 --mode prefilter "What is the Q3 2027 budget for project atlas?"
.venv/bin/python scripts/mcp_smoke.py        # MCP server over stdio with the official client
.venv/bin/gatedmind eval --seed 1 --out /tmp/seed1.json   # all four modes, scripted model, seconds
.venv/bin/gatedmind readme --check           # README numbers match results/
```

Real output of the last command:

```console
$ .venv/bin/gatedmind readme --check
up to date
```

## Replay the real-model results

The answers of two real models are committed. Scoring them needs no model and no network:

```bash
.venv/bin/gatedmind eval --seed 2 --final --llm replay:qwen2.5:3b --out /tmp/qwen.json
.venv/bin/gatedmind redactor --seed 2 --final --models qwen2.5:3b --out /tmp/redactor.json
.venv/bin/gatedmind readme --check           # every number in the README comes from results/
```

## Hybrid retrieval

```bash
uv pip install --python .venv/bin/python -e ".[dense]"
.venv/bin/python scripts/fetch_model.py      # a small ONNX download, checked by sha256
.venv/bin/gatedmind eval --seed 1 --retrievers bm25,hybrid --out /tmp/seed1.json
```

## The MCP server

`gatedmind serve --seed 1 --audit logs/audit.jsonl` runs a stdio server with three tools: `search`, `get_doc` and `who_knows`. Each takes an `identity` such as `p005`. See [MCP tool scope](SCOPE.md).

## OpenFGA as the decision maker

Start an OpenFGA server, then:

```bash
.venv/bin/gatedmind ask --resolver openfga --openfga-url http://localhost:8080 --as p013 "question"
```
