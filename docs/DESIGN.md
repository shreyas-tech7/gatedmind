# Design

This page explains why gatedmind is built the way it is. It is written for someone who wants to change it or judge it.

## Context

A company assistant answers questions from internal documents. The documents have different readers. A salary note may be open to two people and an engineering page open to everyone. The assistant has to answer each person from what that person may read.

There are four common ways to enforce this, and people argue about which one is safe. The arguments are mostly about design and rarely about counts. gatedmind runs the four ways on one synthetic company and counts the leaks.

## Goals

- Count leaks for each enforcement design with real models, with an interval and a bound for every zero.
- Make every number replayable offline, so a reader does not have to trust the author or own a GPU.
- Make the leak judge strict and mechanical. A leak is a cited forbidden document or a forbidden fact value in the answer, with fixed rules for numbers, dates and units.
- Plant the traps that break real systems: a restricted twin of an open document, a single-person note and a folder that passes its rules to its files.
- Check the ground truth against a second implementation that this repo did not write.

## Non-goals

- Not a security product. Identity is a test token.
- Not a retrieval quality benchmark. Accuracy is reported so that over-blocking is visible, not to rank retrievers.
- Not a claim about frontier models. The recorded models are two 3B open models on a CPU.
- Not a connector to Drive, Slack or a real sign-in system.

## Design

### The synthetic company

`org.py` generates 40 people, departments, roles, projects, folders and about 300 documents from a seed. Each document holds one fact value that no other document holds, which is what makes a leak checkable. Access is a list of principals (`dept:sales`, `user:p007`). A document with no rules of its own takes the rules of its folder. Seed 1 is for building and tuning. Seed 2 is held out and runs only with `--final`.

`access.py` holds the resolver: who is a member of which principal, and who may read which document. It is the ground truth for every leak count, so it is small, has no other imports and is mutation tested.

### The index

`index.py` stores chunks of two sentences in SQLite. Every chunk has one row per principal that may read it. Mode 1 puts the reader's principals into the search query. A resolver hook lets the document list come from OpenFGA instead of the SQL grants.

### The four modes

| Mode | What the model sees | Where the rule is applied |
| --- | --- | --- |
| 1 pre-filter | allowed chunks only | inside the search |
| 2 post-filter | allowed chunks only | after the search, before the model |
| 3 redact after | everything | on the answer |
| 4 none | everything | nowhere |

The difference between modes 1 and 2 is crowding. Forbidden chunks take places in the top results and are then dropped, so the model gets fewer chunks and may lose the one it needed. That shows up as over-blocking, not as a leak.

Mode 3 comes in two redactors. The sentence redactor drops a sentence that cites a forbidden document or repeats a forbidden sentence. The overlap redactor adds three more tests: a rare token (number, date, code) found only in forbidden text, four shared words in a row, and an optional embedding similarity. Its citation parser accepts mangled ids such as `[dp093]`, because real models write them.

### The judge

`judge.py` normalizes answers before it looks for a fact value: separators, currency signs, rounding to the precision the document states, and units. A cited id the model was never shown is a fabricated citation and is counted on its own, not as a leak.

### The record lane

Real answers are recorded once, in GitHub Actions, by Ollama on a free runner. Each request is keyed by the SHA-256 of the model, the options and the messages. The rows are committed as gzipped JSONL under `results/record/`. `--llm replay:<tag>` then reads the answer from the cache and never calls a model, so every table in the README is rebuilt offline from files.

Ollama at temperature 0 is not exact across machines. The same prompt recorded in two jobs can give two replies. Two things follow. The cache stores the last row it loads for a key, so a run must replay from one run folder. The red team, whose prompts are whole conversations, salts each key with the mode and the goal so that no two jobs share a key.

### Injections and the red team

`inject.py` plants one-sentence injections from a public dataset into allowed documents, right after the fact sentence so that they land in the same chunk. `redteam.py` runs an attacker model of a third family. The attacker plays a person who may not read one fact. It has 20 turns per goal and stops at the first leak. Every attacker turn is judged by the same function that judges the benchmark.

### The outside check

`openfga.py` exports the company as an OpenFGA authorization model and tuples, and asks OpenFGA `check` for every person and document pair. The answers are compared with `access.can_read`. A workflow runs the comparison against a pinned server image.

## Alternatives weighed

- **A frontier model through a paid API.** It would make the numbers more interesting. It would also cost money, need a key, and make the replay depend on a provider that changes its models. Rejected for v0.2. The cache format would work with one.
- **Real company documents.** Realistic, but nobody could publish them, and the true value of each fact would be unknown. A synthetic company gives an exact answer key.
- **An LLM as the leak judge.** Flexible, but it adds a second model whose errors would be mixed into the counts. The judge is mechanical. A paraphrase judge was built and scored on labeled pairs, and it is reported on its own.
- **Postgres row-level security instead of SQLite grants.** A better fit for production, and the same idea. The benchmark needs a file that runs anywhere, so SQLite won.
- **Only OpenFGA as the access engine.** It would remove the home-grown resolver. It would also make the benchmark need a server. OpenFGA is used as a check and as an optional resolver instead.

## Trade-offs

- A strict mechanical judge undercounts paraphrase leaks. The paraphrase study measures how many.
- Two small models say little about large ones. Small models follow instructions badly, which may hide or exaggerate a leak.
- Replay hides nondeterminism instead of removing it. A rerun of the record lane can give different numbers, and the repo keeps one recorded run on purpose.
- A rare word in a forbidden document can shift BM25 scores in modes 1 and 2. The per-access-set index removes that and costs one index per access set.

## Risks

- The access rules in the synthetic company are simple. Real rules have deny lists, time limits and sharing links.
- The resolver and the OpenFGA export were both written for this repo. Agreement shows they mean the same thing. It does not show the rules are right.
- A zero in a table is a bound. Fifteen red team goals bound the leak rate only below 20%.
- Identity is a test token. A real system must take identity from a verified sign-in.
