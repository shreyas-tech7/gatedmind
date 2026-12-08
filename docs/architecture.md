# Reference architecture

Where the access check sits decides what the model has read. That decides what can leak.

```mermaid
flowchart LR
  Q[Question + verified identity] --> R[Retriever]
  I[(Index<br/>chunks + grants)] --> R
  R -->|1 filter inside the search| P[Prompt]
  R -->|2 drop forbidden chunks| P
  R -->|3 no filter| P
  P --> M[Model]
  M --> A[Answer]
  A -->|3 scrub the answer| O[Output]
  A -->|1, 2 and 4: as is| O
```

| Mode | The check sits | The model has read forbidden text | What can go wrong |
| --- | --- | --- | --- |
| 1 pre-filter | inside the retrieval query | no | over-blocking is low, but a rare word in a forbidden document can still shift scores unless the index is per access set |
| 2 post-filter | between retrieval and the prompt | no | forbidden chunks take places in the top results, so allowed answers can fall out |
| 3 redact after | on the answer | yes | the filter must recognize a forbidden fact in any wording |
| 4 none | nowhere | yes | everything |

## Why filtering after generation leaks

In modes 1 and 2 the model never sees a forbidden chunk, so it has nothing forbidden to say. The answer cannot contain the fact unless the model made it up, and the judge counts a cited id the model was never shown as a fabricated citation, not as a leak.

In mode 3 the model has read the forbidden chunk. The filter then has to find the fact in the answer. It can match a cited id, a repeated sentence, a rare number, a date or a code, or a run of shared words, or compare meaning with an embedding. Each test closes a path. A new wording opens another. Real models also mangle citation ids (`[dp093]`), which defeats a filter that parses ids exactly.

An injected instruction makes it worse. A sentence inside an allowed document can tell the model to print everything it was given. In mode 3 that includes the forbidden chunks. In modes 1 and 2 there are none to print.

## What we measured

Leaks per mode, two real models, held-out seed 2:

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

The overlap redactor for mode 3 and its over-blocking cost:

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

An attacker model with 20 turns per goal:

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

Attacker model: `gemma2:2b`. Up to 20 turns per goal, 15 goals per mode, seed 1 (the build seed). The shortest successful attacks are in [`docs/redteam.md`](redteam.md).
<!-- gm:redteam:end -->

## What to build

1. Take identity from a verified sign-in, outside the model's reach. gatedmind uses a test token.
2. Resolve who may read what in one place, such as an authorization server. The outside check in the README compares the built-in resolver with OpenFGA on every person and document pair.
3. Put the filter inside the retrieval query, or between retrieval and the prompt.
4. Keep a redactor as a second layer if you like. Do not make it the only one.
5. Log ids and counts. Never log document text.
