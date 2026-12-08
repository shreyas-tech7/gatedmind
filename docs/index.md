# gatedmind

A company assistant reads every internal document, and people are not allowed to read every internal document. gatedmind answers questions from a synthetic company and counts the leaks of four ways to enforce the access rules. The answers of two real open models are recorded and committed, so every number can be replayed offline.

The short answer: filter before the model reads anything. A model cannot un-read a chunk, and a filter on the answer has to recognize a fact in any wording.

## What the real models leaked

Two models (`qwen2.5:3b` and `llama3.2:3b`), 280 questions, held-out seed 2:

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

A zero is a bound, not a proof. The rule of three turns it into an upper limit. The [results page](results.md) has the full tables and the [red team page](redteam.md) shows what an attacker model found.

## Where to go next

- [Quickstart](quickstart.md): run it in ten minutes, and replay the real results offline.
- [Demo](demo.md): pick a role and a question and see the recorded answer in each mode, with leaks marked.
- [Reference architecture](architecture.md): where the access check sits and why it matters.
- [Design](DESIGN.md): goals, non-goals, alternatives and risks.
- [Write-up](writeup.md): what we found and what surprised us.
- [Runbook](RUNBOOK.md): how to rerun the record lane and recover from failures.

This is a demo and a benchmark, not a security product. Identity is a test token.
