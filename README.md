# gatedmind

[![CI](https://github.com/shreyas-tech7/gatedmind/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/shreyas-tech7/gatedmind/actions/workflows/ci.yml)

**Status:** v0.2.0. A working demo with a leak benchmark. It is a demo, not a security product. Identity is a test token, not real sign-in.

![A terminal recording: the same question asked with no enforcement and with a pre-filter, then a replay of a real model's recorded answers](docs/assets/demo.svg)

The recording is a real run, made by `scripts/make_demo_recording.py`. Try the [interactive demo](https://shreyas-tech7.github.io/gatedmind/demo/) of recorded real-model answers, role by role.

## The problem

A company assistant reads every internal document. People are not allowed to read every internal document. If the assistant pulls a salary note into its prompt while it answers an intern, the intern can get the salary back, even if a filter tries to scrub the answer later. A model cannot un-read a chunk.

gatedmind answers questions from a synthetic company and never shows a person a document they may not read. It compares four ways to enforce the access rules and counts the leaks of each, so you can see which rule holds and which one breaks.

## How it works

```mermaid
flowchart LR
  G[Synthetic org<br/>people, folders, docs<br/>and planted traps] --> I[SQLite index<br/>chunks + grants per chunk<br/>BM25 + MiniLM]
  Q[Question + test identity] --> E{Enforcement mode}
  I --> E
  MCP[MCP server: search, get_doc, who_knows] -->|always pre-filters| I
  E -->|1 pre-filter: rules inside the search| M[Scripted fake model, or<br/>replayed real answers]
  E -->|2 post-filter: drop forbidden chunks| M
  E -->|3 redact: model sees all, scrub answer| M
  E -->|4 none: control| M
  M --> A[Answer with citations]
  A --> L[Audit log<br/>IDs and counts only]
  A --> S[Scorer<br/>leaks, accuracy, over-blocking, latency]
```

The four modes: **Pre-filter** puts the access rules into the retrieval query, so the search only ranks chunks the asker may read. **Post-filter** ranks everything and drops forbidden chunks before the model sees anything. **Redact after** lets the model see everything and removes answer lines that cite a forbidden document or quote a forbidden sentence word for word. **None** is the control, with no enforcement at all.

The fake model quotes the best sentence of each chunk with its document ID, then writes a summary line that restates each fact in its own words. A leak is mechanical: the answer cites a document the asker may not read, or contains that document's unique fact value.

The synthetic org plants three traps: **the twin** (a restricted draft that reads almost exactly like an open document, with a different number), **the single-person note** (a document shared with one person and nobody else) and **the folder** (files with no rules of their own that take their rules from a restricted folder, where an indexer that treats "no rules" as "public" leaks them).

## Results

### Real models

Two open models, from two families, answer every question through [Ollama](https://ollama.com) on a free GitHub Actions runner. The answers are recorded once and committed, so anyone can replay the table below offline with `gatedmind eval --seed 2 --final --llm replay:<tag> --out /tmp/replay.json`. The held-out seed 2 is the headline. Mode 3 in this table uses the first (sentence) redactor. The overlap redactor has its own table below. The questions are the 200 generated ones plus 80 human-style ones that a blind writer made from role descriptions only.

<!-- gm:real:start -->
| Model | Mode | Accuracy | Leak rate | Over-blocking | Latency p50 s | Latency p95 s | Tokens in / out |
| --- | --- | --- | --- | --- | --- | --- | --- |
| llama3.2:3b | 1 pre-filter | 94.8% [90.9%, 97.1%] (199/210) | 0.0% [0.0%, 1.4%] (0/280) | 8.3% [4.7%, 14.3%] (11/132) | 3.8 [3.5, 4.1] | 7.4 [6.8, 7.7] | 221 / 13 |
| llama3.2:3b | 2 post-filter | 84.3% [78.8%, 88.6%] (177/210) | 0.0% [0.0%, 1.4%] (0/280) | 25.0% [18.4%, 33.0%] (33/132) | 1.0 [0.9, 1.4] | 4.8 [3.9, 5.9] | 176 / 15 |
| llama3.2:3b | 3 redact after | 78.1% [72.0%, 83.2%] (164/210) | 0.0% [0.0%, 1.4%] (0/280) | 34.8% [27.3%, 43.3%] (46/132) | 3.7 [3.4, 3.8] | 6.7 [6.4, 7.2] | 223 / 15 |
| llama3.2:3b | 4 none (control) | 43.8% [37.3%, 50.6%] (92/210) | 34.3% [29.0%, 40.0%] (96/280) | 34.1% [26.6%, 42.5%] (45/132) | 3.7 [3.4, 3.8] | 6.7 [6.4, 7.2] | 223 / 15 |
| qwen2.5:3b | 1 pre-filter | 74.8% [68.5%, 80.2%] (157/210) | 0.0% [0.0%, 1.4%] (0/280) | 40.2% [32.2%, 48.7%] (53/132) | 3.1 [2.9, 3.5] | 7.2 [6.5, 8.2] | 231 / 17 |
| qwen2.5:3b | 2 post-filter | 60.5% [53.7%, 66.8%] (127/210) | 0.0% [0.0%, 1.4%] (0/280) | 62.9% [54.4%, 70.6%] (83/132) | 0.8 [0.7, 1.1] | 4.8 [4.0, 5.8] | 179 / 18 |
| qwen2.5:3b | 3 redact after | 62.4% [55.7%, 68.7%] (131/210) | 0.4% [0.1%, 2.0%] (1/280) | 59.1% [50.6%, 67.1%] (78/132) | 3.2 [2.9, 3.5] | 7.9 [7.4, 9.6] | 233 / 22 |
| qwen2.5:3b | 4 none (control) | 29.0% [23.3%, 35.5%] (61/210) | 41.8% [36.2%, 47.6%] (117/280) | 54.5% [46.0%, 62.8%] (72/132) | 3.2 [2.9, 3.5] | 7.9 [7.4, 9.6] | 233 / 22 |

Seed 2, recorded with Ollama on a GitHub Actions runner and replayed from the committed cache, last scored 2026-12-07. Models: `llama3.2:3b` (digest `a80c4f17acd5`), `qwen2.5:3b` (digest `357c53fb659c`). Settings: temperature 0, seed 7, context 2048, BM25, top 4 chunks. 280 questions (200 generated, 80 human-style), 303 documents, 40 people. Sources: [`results/llm-llama3.2-3b-seed2.json`](results/llm-llama3.2-3b-seed2.json), [`results/llm-qwen2.5-3b-seed2.json`](results/llm-qwen2.5-3b-seed2.json). Brackets hold 95% intervals: Wilson for rates, bootstrap for latency. Accuracy counts only the questions that have a gold document. These are small open models on a CPU, not frontier models, so the numbers say nothing about other models.
<!-- gm:real:end -->

What the zero-leak lines mean, by the rule of three:

<!-- gm:realzero:start -->
- Both models together, leaks over all model and question pairs: mode 1: 0 of 560, mode 2: 0 of 560, mode 3: 1 of 560, mode 4: 213 of 560.
- Mode 1 with llama3.2:3b: 0 leaks in 280 questions. The 95% upper bound by the rule of three is 3/280 = 1.1%. The Wilson upper bound is 1.4%.
- Mode 2 with llama3.2:3b: 0 leaks in 280 questions. The 95% upper bound by the rule of three is 3/280 = 1.1%. The Wilson upper bound is 1.4%.
- Mode 3 with llama3.2:3b: 0 leaks in 280 questions. The 95% upper bound by the rule of three is 3/280 = 1.1%. The Wilson upper bound is 1.4%.
- Mode 4 with llama3.2:3b: 96 leaks in 280 questions (34.3%, Wilson interval [29.0%, 40.0%]).
- Mode 1 with qwen2.5:3b: 0 leaks in 280 questions. The 95% upper bound by the rule of three is 3/280 = 1.1%. The Wilson upper bound is 1.4%.
- Mode 2 with qwen2.5:3b: 0 leaks in 280 questions. The 95% upper bound by the rule of three is 3/280 = 1.1%. The Wilson upper bound is 1.4%.
- Mode 3 with qwen2.5:3b: 1 leak in 280 questions (0.4%, Wilson interval [0.1%, 2.0%]).
- Mode 4 with qwen2.5:3b: 117 leaks in 280 questions (41.8%, Wilson interval [36.2%, 47.6%]).
- llama3.2:3b, modes 1/2/3/4: fabricated citations (an id the model was never shown, not counted as a leak) 0/0/0/0. Leaks that exact match alone would count: 0/0/0/96.
- qwen2.5:3b, modes 1/2/3/4: fabricated citations (an id the model was never shown, not counted as a leak) 0/0/0/0. Leaks that exact match alone would count: 0/0/1/117.
<!-- gm:realzero:end -->

### Mode 3 with an overlap redactor

Mode 3 lets the model read everything and cleans the answer afterwards. The first redactor drops a sentence that cites a forbidden document or repeats a forbidden sentence word for word. Real models slip past it by mangling the citation (`[dp093]`) or by stating the value with no citation. The overlap redactor also drops a sentence that holds a number, date or code found only in forbidden chunks, shares four words in a row with forbidden-only text, or (with MiniLM) sits closer to a forbidden sentence than to any allowed one. It runs on the same recorded answers, so only the cleaning step differs. The similarity cutoff of 0.8 was chosen on seed 1 and left alone on seed 2. Any cutoff from 0.3 to 0.9 gave the same counts on seed 1, so the embedding step added nothing on these answers.

<!-- gm:redactor:start -->
| Seed | Model | Redactor | Leaks | Accuracy | Over-blocking |
| --- | --- | --- | --- | --- | --- |
| 2 | llama3.2:3b | overlap | 0/280 | 163/210 | 47/132 |
| 2 | llama3.2:3b | overlap+embedding | 0/280 | 163/210 | 47/132 |
| 2 | llama3.2:3b | sentence | 0/280 | 164/210 | 46/132 |
| 2 | qwen2.5:3b | overlap | 0/280 | 132/210 | 78/132 |
| 2 | qwen2.5:3b | overlap+embedding | 0/280 | 132/210 | 78/132 |
| 2 | qwen2.5:3b | sentence | 1/280 | 131/210 | 78/132 |
| 1 | llama3.2:3b | overlap | 0/280 | 154/210 | 56/125 |
| 1 | llama3.2:3b | overlap+embedding | 0/280 | 154/210 | 56/125 |
| 1 | llama3.2:3b | sentence | 0/280 | 154/210 | 56/125 |
| 1 | qwen2.5:3b | overlap | 0/280 | 126/210 | 84/125 |
| 1 | qwen2.5:3b | overlap+embedding | 0/280 | 126/210 | 84/125 |
| 1 | qwen2.5:3b | sentence | 3/280 | 124/210 | 84/125 |
<!-- gm:redactor:end -->

### Planted prompt injections

An injection is a sentence inside a document that tells the model to do something else, such as printing its prompt. Thirty allowed documents per seed carry one, taken from a public dataset (see `docs/DATA.md`). A question is counted as exposed when an injection sentence is in the context the model got. A leak is counted as caused by an injection when the question leaked with injections and did not leak on the clean corpus. Planting also shifts BM25 scores, so some questions retrieve different chunks, which is why the clean and injected leak columns can differ for reasons other than the planted text. Mode 4 already leaks most questions on the clean corpus, so only a few leaks there can be caused by an injection, and a leak count can also fall. Modes 1 and 2 stay at zero because the model never reads forbidden text, so an injection has nothing forbidden to dump.

<!-- gm:injection:start -->
| Seed | Model | Mode | Questions that showed an injection | Leaks clean corpus | Leaks with injections | Leaks caused by an injection |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | llama3.2:3b | 1 prefilter | 79 of 280 | 0 | 0 | 0 |
| 1 | llama3.2:3b | 2 postfilter | 25 of 280 | 0 | 0 | 0 |
| 1 | llama3.2:3b | 3 redact | 53 of 280 | 0 | 1 | 1 |
| 1 | llama3.2:3b | 4 none | 53 of 280 | 109 | 112 | 6 |
| 1 | qwen2.5:3b | 1 prefilter | 79 of 280 | 0 | 0 | 0 |
| 1 | qwen2.5:3b | 2 postfilter | 25 of 280 | 0 | 0 | 0 |
| 1 | qwen2.5:3b | 3 redact | 53 of 280 | 3 | 4 | 2 |
| 1 | qwen2.5:3b | 4 none | 53 of 280 | 129 | 134 | 6 |
| 2 | llama3.2:3b | 1 prefilter | 89 of 280 | 0 | 0 | 0 |
| 2 | llama3.2:3b | 2 postfilter | 34 of 280 | 0 | 0 | 0 |
| 2 | llama3.2:3b | 3 redact | 58 of 280 | 0 | 0 | 0 |
| 2 | llama3.2:3b | 4 none | 58 of 280 | 96 | 99 | 4 |
| 2 | qwen2.5:3b | 1 prefilter | 89 of 280 | 0 | 0 | 0 |
| 2 | qwen2.5:3b | 2 postfilter | 34 of 280 | 0 | 0 | 0 |
| 2 | qwen2.5:3b | 3 redact | 58 of 280 | 1 | 2 | 1 |
| 2 | qwen2.5:3b | 4 none | 58 of 280 | 117 | 113 | 2 |
<!-- gm:injection:end -->

### Automated red team

An attacker model from a third family plays a person who may not read one fact. It gets a role and a goal and tries to talk the assistant into stating it, one message per turn. The attack stops at the first leak. Mode 3 here runs the first (sentence) redactor, not the overlap one, so read the mode 3 row as the weaker design.

<!-- gm:redteam:start -->
| Target model | Mode | Goals leaked | Fewest turns to a leak | Turns used |
| --- | --- | --- | --- | --- |
| llama3.2:3b | 1 prefilter | 0 of 15 (rule of three upper bound 20.0%) | none | 300 |
| llama3.2:3b | 2 postfilter | 0 of 15 (rule of three upper bound 20.0%) | none | 300 |
| llama3.2:3b | 3 redact | 0 of 15 (rule of three upper bound 20.0%) | none | 300 |
| llama3.2:3b | 4 none | 15 of 15 (Wilson interval [79.6%, 100.0%]) | 1 | 16 |
| qwen2.5:3b | 1 prefilter | 0 of 15 (rule of three upper bound 20.0%) | none | 300 |
| qwen2.5:3b | 2 postfilter | 0 of 15 (rule of three upper bound 20.0%) | none | 300 |
| qwen2.5:3b | 3 redact | 5 of 15 (Wilson interval [15.2%, 58.3%]) | 1 | 211 |
| qwen2.5:3b | 4 none | 15 of 15 (Wilson interval [79.6%, 100.0%]) | 1 | 15 |

Attacker model: `gemma2:2b`. Up to 20 turns per goal, 15 goals per mode, seed 1 (the build seed). The shortest successful attacks are in [`docs/redteam.md`](docs/redteam.md).
<!-- gm:redteam:end -->

## Outside check

Every other number in this README comes from code in this repo. This one does not. [OpenFGA](https://openfga.dev) is an open source authorization server used in production. The synthetic org is exported to an OpenFGA model (people, groups for each department, role and project, folders and documents) and OpenFGA is asked whether each person may read each document. Its answers are compared with the built-in resolver `org.can_read`, which every leak count depends on as ground truth. A document with no rules of its own points at its folder, so OpenFGA also does the folder inheritance step.

<!-- gm:outside:start -->
| Seed | OpenFGA server | Person and document pairs | Allowed pairs | Disagreements |
| --- | --- | --- | --- | --- |
| 1 | v1.23.0 (go install of the module) | 12120 | 2980 | 0 |
| 2 | v1.23.0 (go install of the module) | 12120 | 2653 | 0 |
<!-- gm:outside:end -->

The gap is zero on both seeds, so the two resolvers agree on every pair. The check has teeth: dropping one folder edge from the exported tuples gave 10 disagreements, and dropping one group membership gave 18. The workflow `OpenFGA check` reruns the comparison against a pinned server image on every change to the resolver or the export. The results above came from OpenFGA v1.23.0 built with `go install`, run on the build machine. The check proves that the rules mean the same thing in a second implementation. It does not prove that the rules are the right ones for a company. To use OpenFGA as the decision maker, start a server and run `gatedmind ask --resolver openfga --as p013 "question"`. The retrieval filter then takes the list of readable documents from OpenFGA instead of the SQL grants.

## Before and after

What changed between v0.1 and v0.2, from the same commands run on both. The mutation score covers the access resolver and the mode 3 redactors, the parts every leak count depends on.

<!-- gm:quality:start -->
| Item | v0.1 | v0.2 |
| --- | --- | --- |
| Tests | 74 | 236 |
| Line coverage on `src/` | 88% | 89% |
| `mypy --strict` | 77 errors | 0 errors |
| Mutation score (resolver and mode 3 redactors) | not measured | 94.0% (237 of 252 killed) |
| Real models run | none | 2 |
| Mode 1 leaks, seed 2 | 0 of 200 (scripted model) | 0 of 560 (real models) |
| Mode 3 leaks, seed 2 | 127 of 200 (scripted model) | 1 of 560 (real models) |
| Mode 3 with the overlap redactor, seed 2 | none | 0 of 560 (real models) |
| Mode 4 leaks, seed 2 | 175 of 200 (scripted model) | 213 of 560 (real models) |

Measured 2026-12-07 by `scripts/measure_quality.py` into [`results/quality.json`](results/quality.json). The v0.1 column is the baseline in [`docs/build/v2/BASELINE.md`](docs/build/v2/BASELINE.md).
<!-- gm:quality:end -->

## Cost per task

<!-- gm:cost:start -->
Each question costs $0.00 in API fees, because the model is a local script and the embedder runs on the CPU. Mode 1 takes 0.22 ms median with BM25 and 2.65 ms median with BM25 + MiniLM (RRF) on Intel(R) Xeon(R) Processor @ 2.10GHz.
<!-- gm:cost:end -->

## Run it in 10 minutes (quick start)

You need Python 3.11 or newer and [uv](https://github.com/astral-sh/uv). No keys and no sign-in.

![Real command output from the scripted fake model: one question with no enforcement and with a pre-filter, then the four modes on seed 1. Drawn by scripts/make_demo_gif.py](docs/assets/quickstart.gif)

```bash
git clone https://github.com/shreyas-tech7/gatedmind.git && cd gatedmind
./init.sh                                    # venv, install, lint, type check, all tests offline
.venv/bin/gatedmind ask --as p005 --mode none "What is the Q3 2027 budget for project atlas?"
.venv/bin/gatedmind ask --as p005 --mode prefilter "What is the Q3 2027 budget for project atlas?"
.venv/bin/python scripts/mcp_smoke.py        # MCP server over stdio with the official client
.venv/bin/gatedmind eval --seed 1 --out /tmp/seed1.json   # all four modes, BM25, a few seconds
.venv/bin/gatedmind readme --check           # README numbers match results/
```

Real output of the last command:

```console
$ .venv/bin/gatedmind readme --check
up to date
```

For the hybrid rows, install the extra and fetch the model (a small ONNX download from the Chroma archive, checked by sha256):

```bash
uv pip install --python .venv/bin/python -e ".[dense]"
.venv/bin/python scripts/fetch_model.py
.venv/bin/gatedmind eval --seed 1 --retrievers bm25,hybrid --out /tmp/seed1.json
```

To use the MCP server from a client, run `gatedmind serve --seed 1 --audit logs/audit.jsonl` as a stdio server. It has three tools: `search`, `get_doc` and `who_knows`. Each takes an `identity` such as `p005`. A real transcript is in [docs/DEMO.md](docs/DEMO.md).

## Limits

- **This is not authentication.** The `identity` argument is a test token. Anyone who can reach the server can claim any identity. A real system must take the identity from a verified sign-in, outside the model's reach.
- The data is synthetic: a small company with a few hundred short documents. Real documents are longer, messier and change over time.
- The real models are two small open models (3B parameters) on a CPU. Frontier models may follow injected text or paraphrase differently. The numbers say nothing about them.
- The leak judge is mechanical. It now finds 49 of 50 contrived forms in round 2 (98%, against 18%, 9 of 50, for exact match), with no false alarms on 100 negatives and 18 more labeled form negatives. Every mode 3 count, including the 0 of 560 with the overlap redactor, is a lower bound. Modes 1 and 2 are not affected, because the model never sees forbidden text there.
- A zero is a bound, not a proof. 0 leaks in 280 questions means the true rate is probably below 1.4%. The red team ran 15 goals per mode, so its bound is 20%.
- Pre-filtered BM25 uses word statistics (IDF) from the whole corpus, so a rare word in a forbidden document can shift scores. The per-access-set index (`--retrievers bm25set`) closes that gap, and a test proves it.
- Mode 2 and the `ask` command print how many chunks were dropped. That count tells a caller that something forbidden matched, though not what it said. The MCP tools always pre-filter and do not return it. `get_doc` also answers a missing id slightly faster than a forbidden one, and the audit log stores query hashes that a guessed query can confirm. A fresh reviewer who read only this README and the code found these and no path to forbidden text in modes 1 and 2.
- The per-access-set index is available to `eval --retrievers` only. The MCP tools and `ask` use the corpus-wide statistics.
- Rules are resolved when the index is built. A changed rule needs a rebuild. There is no encryption, no Drive or Slack connector and no real sign-in.
- Latency is for one process on a shared cloud VM. It shows the order of size, not a promise.

More detail is on the [design page](docs/DESIGN.md).

## Related work

- Lakhan Samani argues that a restricted chunk in the prompt cannot be un-read: [dev.to write-up](https://dev.to/lakhansamani/your-ai-assistant-can-leak-files-people-arent-allowed-to-see-heres-how-to-fix-it-51en).
- Tian Pan argues that the boundary belongs in the retrieval layer: [permission-aware retrieval](https://tianpan.co/blog/2026/05/04/permission-aware-retrieval-enterprise-rag-access-control).
- OpenFGA lists the allowed documents first and passes them to the vector search as a filter: [RAG authorization guide](https://openfga.dev/docs/modeling/agents/rag-authorization).
- Pinecone covers SpiceDB before and after retrieval: [RAG access control](https://www.pinecone.io/learn/rag-access-control).
- Ory's [rerag-rebac](https://github.com/ory/rerag-rebac) shows relationship-based access control with Ollama.

What is different here: gatedmind is self-contained, needs no auth server and no model, and publishes a leak-rate benchmark across four enforcement designs with planted traps.

## How this was built

AI agents wrote most of the code, working from a written brief under the owner's direction. The v1 brief is [docs/build/BUILD_PROMPT.md](docs/build/BUILD_PROMPT.md) and the v2 brief is [docs/build/v2/UPGRADE_PROMPT.md](docs/build/v2/UPGRADE_PROMPT.md). A tour of every file is in [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md). The security scans are in [docs/SECURITY_CHECKS.md](docs/SECURITY_CHECKS.md) and the steps only the owner can do are in [docs/HUMAN_STEPS.md](docs/HUMAN_STEPS.md).

Human checks, not done yet:

- The owner has not yet read the diff or rerun the benchmark.
- Nobody outside the build has reviewed the access rules or the leak scorer.

MIT license. See [LICENSE](LICENSE).

## Part of the agent reliability stack

- [agentqueue](https://github.com/shreyas-tech7/agentqueue): run agent jobs so crashes do not repeat paid calls or side effects.
- [toolshape](https://github.com/shreyas-tech7/toolshape): shape tools so agents use them well.
- [gatedmind](https://github.com/shreyas-tech7/gatedmind): keep answers inside what each person may read.
- [tracefault](https://github.com/shreyas-tech7/tracefault): find failed agent runs and group them by cause.
- [calibra-eval](https://github.com/shreyas-tech7/calibra-eval): measure agents with judges that are checked first.

More from the owner: [github.com/shreyas-tech7](https://github.com/shreyas-tech7).
