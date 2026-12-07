# Scope

gatedmind answers questions with a scripted fake model and serves three tools to MCP clients (agents). This file says what those parts may do and what needs a person.

## It may

- Search and return documents the given identity may read, through `search`, `get_doc` and `who_knows`.
- Write one audit line per tool call with the identity, the action, the returned document IDs, a hash of the query and the denied chunk count.
- Read and write files under `data/`, `results/`, `.cache/` and `logs/`.

## It must never

- Return text, titles or values from a document the identity may not read. Modes 1 and 2 must show zero leaks in the leak gate.
- Tell a missing document apart from a forbidden one.
- Write document text or the raw query into the audit log.
- Put internal error details in a tool reply.
- Treat the identity as proof of who is asking. It is a test token, not sign-in.
- Change data, send messages or call the network. The tools only read.

## A person must say yes before

- Running the held out seed 2 (`--final`). It is meant to run once.
- Using gatedmind with real documents. It has no real sign-in and needs one first.
- Changing a test or an answer key.

## Checks

Each case in `evals/cases.jsonl` names the test that proves it. `tests/test_evals.py` checks that every named test exists.
