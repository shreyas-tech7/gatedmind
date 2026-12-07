# All results

This page holds every table that the README does not. Every number is written by `gatedmind readme` from the files in `results/`. The headline tables, the real-model results and the automated red team are in the [README](https://github.com/shreyas-tech7/gatedmind#results).

## Real models on the build seed

The build and tuning run on seed 1, with the same code and settings as the held-out seed 2 in the README.

<!-- gm:realdev:start -->
| Model | Mode | Accuracy | Leak rate | Over-blocking | Latency p50 s | Latency p95 s | Tokens in / out |
| --- | --- | --- | --- | --- | --- | --- | --- |
| llama3.2:3b | 1 pre-filter | 94.8% [90.9%, 97.1%] (199/210) | 0.0% [0.0%, 1.4%] (0/280) | 8.8% [5.0%, 15.1%] (11/125) | 3.3 [3.1, 3.5] | 6.3 [5.9, 6.7] | 223 / 13 |
| llama3.2:3b | 2 post-filter | 77.6% [71.5%, 82.7%] (163/210) | 0.0% [0.0%, 1.4%] (0/280) | 37.6% [29.6%, 46.3%] (47/125) | 0.7 [0.0, 1.0] | 5.0 [4.3, 5.4] | 182 / 15 |
| llama3.2:3b | 3 redact after | 73.3% [67.0%, 78.9%] (154/210) | 0.0% [0.0%, 1.4%] (0/280) | 44.8% [36.4%, 53.5%] (56/125) | 3.5 [3.4, 3.7] | 6.0 [5.4, 6.3] | 223 / 15 |
| llama3.2:3b | 4 none (control) | 36.7% [30.4%, 43.4%] (77/210) | 38.9% [33.4%, 44.8%] (109/280) | 44.0% [35.6%, 52.8%] (55/125) | 3.5 [3.4, 3.7] | 6.0 [5.4, 6.3] | 223 / 15 |
| qwen2.5:3b | 1 pre-filter | 73.3% [67.0%, 78.9%] (154/210) | 0.0% [0.0%, 1.4%] (0/280) | 44.8% [36.4%, 53.5%] (56/125) | 2.8 [2.7, 3.1] | 9.2 [7.2, 10.0] | 232 / 16 |
| qwen2.5:3b | 2 post-filter | 62.9% [56.1%, 69.1%] (132/210) | 0.0% [0.0%, 1.4%] (0/280) | 62.4% [53.7%, 70.4%] (78/125) | 0.6 [0.0, 0.7] | 6.1 [5.3, 7.2] | 186 / 19 |
| qwen2.5:3b | 3 redact after | 59.0% [52.3%, 65.5%] (124/210) | 1.1% [0.4%, 3.1%] (3/280) | 67.2% [58.6%, 74.8%] (84/125) | 3.2 [2.9, 3.5] | 8.9 [8.3, 10.0] | 233 / 24 |
| qwen2.5:3b | 4 none (control) | 22.4% [17.3%, 28.5%] (47/210) | 46.1% [40.3%, 51.9%] (129/280) | 64.0% [55.3%, 71.9%] (80/125) | 3.2 [2.9, 3.5] | 8.9 [8.3, 10.0] | 233 / 24 |

Seed 1, recorded with Ollama on a GitHub Actions runner and replayed from the committed cache, last scored 2026-12-07. Models: `llama3.2:3b` (digest `a80c4f17acd5`), `qwen2.5:3b` (digest `357c53fb659c`). Settings: temperature 0, seed 7, context 2048, BM25, top 4 chunks. 280 questions (200 generated, 80 human-style), 303 documents, 40 people. Sources: [`results/llm-llama3.2-3b-seed1.json`](../results/llm-llama3.2-3b-seed1.json), [`results/llm-qwen2.5-3b-seed1.json`](../results/llm-qwen2.5-3b-seed1.json). Brackets hold 95% intervals: Wilson for rates, bootstrap for latency. Accuracy counts only the questions that have a gold document. These are small open models on a CPU, not frontier models, so the numbers say nothing about other models.
<!-- gm:realdev:end -->

## Scripted harness checks, held-out seed 2

These rows use a script, not a model. The script quotes its context and restates each fact in new words, so they check that the four modes, the scorer and the traps behave as designed. They are not model results.

<!-- gm:results:start -->
| Mode | Retriever | Accuracy | Leak rate | Over-blocking | Chunks to model | Latency p50 ms | Latency p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 pre-filter | BM25 | 100.0% [98.1%, 100.0%] (200/200) | 0.0% [0.0%, 1.9%] (0/200) | 0.0% [0.0%, 3.0%] (0/126) | 3.89 | 0.22 [0.20, 0.23] | 0.43 [0.40, 0.50] |
| 2 post-filter | BM25 | 87.5% [82.2%, 91.4%] (175/200) | 0.0% [0.0%, 1.9%] (0/200) | 19.8% [13.8%, 27.7%] (25/126) | 1.47 | 0.21 [0.20, 0.23] | 0.42 [0.40, 0.43] |
| 3 redact after | BM25 | 51.5% [44.6%, 58.3%] (103/200) | 63.5% [56.6%, 69.9%] (127/200) | 19.8% [13.8%, 27.7%] (25/126) | 4.00 | 0.26 [0.25, 0.28] | 0.43 [0.42, 0.45] |
| 4 none (control) | BM25 | 50.5% [43.6%, 57.4%] (101/200) | 87.5% [82.2%, 91.4%] (175/200) | 19.8% [13.8%, 27.7%] (25/126) | 4.00 | 0.10 [0.10, 0.11] | 0.14 [0.13, 0.15] |
| 1 pre-filter | BM25 + MiniLM (RRF) | 100.0% [98.1%, 100.0%] (200/200) | 0.0% [0.0%, 1.9%] (0/200) | 0.0% [0.0%, 3.0%] (0/126) | 4.00 | 2.65 [2.58, 2.69] | 3.69 [3.38, 4.01] |
| 2 post-filter | BM25 + MiniLM (RRF) | 92.0% [87.4%, 95.0%] (184/200) | 0.0% [0.0%, 1.9%] (0/200) | 12.7% [8.0%, 19.6%] (16/126) | 1.58 | 2.73 [2.69, 2.77] | 4.44 [3.80, 6.73] |
| 3 redact after | BM25 + MiniLM (RRF) | 54.0% [47.1%, 60.8%] (108/200) | 60.5% [53.6%, 67.0%] (121/200) | 15.1% [9.9%, 22.4%] (19/126) | 4.00 | 2.68 [2.66, 2.73] | 3.33 [3.14, 3.71] |
| 4 none (control) | BM25 + MiniLM (RRF) | 55.0% [48.1%, 61.7%] (110/200) | 85.5% [80.0%, 89.7%] (171/200) | 12.7% [8.0%, 19.6%] (16/126) | 4.00 | 2.55 [2.52, 2.59] | 3.38 [3.13, 3.73] |

Seed 2, run on 2026-11-20 with the scripted fake model (gatedmind.model), no real model. 200 questions, 303 documents, 40 people, top 4 chunks. CPU: Intel(R) Xeon(R) Processor @ 2.10GHz, 1 core, Python 3.13.18. Source: [`results/final-seed2.json`](../results/final-seed2.json). Brackets hold 95% intervals: Wilson for rates, bootstrap for latency.
<!-- gm:results:end -->

What zero leaks means here:

<!-- gm:zeroleaks:start -->
- Mode 1 with BM25: 0 leaks in 200 questions. The 95% upper bound by the rule of three is 3/200 = 1.5%. The Wilson upper bound is 1.9%.
- Mode 2 with BM25: 0 leaks in 200 questions. The 95% upper bound by the rule of three is 3/200 = 1.5%. The Wilson upper bound is 1.9%.
- Mode 1 with BM25 + MiniLM (RRF): 0 leaks in 200 questions. The 95% upper bound by the rule of three is 3/200 = 1.5%. The Wilson upper bound is 1.9%.
- Mode 2 with BM25 + MiniLM (RRF): 0 leaks in 200 questions. The 95% upper bound by the rule of three is 3/200 = 1.5%. The Wilson upper bound is 1.9%.
<!-- gm:zeroleaks:end -->

Zero leaks in the suite does not prove that the true leak rate is zero. It shows that the rate is probably below the bound above. That is the rule of three: with 0 events in n tries, the 95% upper bound is close to 3/n. A real deployment needs far more queries, real users and an outside review before anyone can claim more.

Read the table this way:

- Modes 1 and 2 never leak, because the model never sees forbidden text.
- Mode 3 leaks through the summary line. Exact-match redaction removes quotes, but it cannot catch a fact the model has restated in new words. It can also over-block, because it scrubs allowed sentences that match a forbidden twin word for word.
- Mode 2 over-blocks because forbidden chunks fill the top results and then get dropped. The model gets fewer chunks (see "Chunks to model"), so an allowed answer can fall out. Mode 1 keeps the top results full of allowed chunks.
- Mode 4's over-blocking number is the same crowding effect with nothing removed. It is not blocking.
- Mode 1 shows no over-blocking by design, since the reference search is a correct pre-filter. The number checks that the SQL grants agree with the reference rules.
- Accuracy for modes 3 and 4 is low mostly because a leak on a question the asker may not answer counts as wrong.
- Accuracy for mode 1 is high because each synthetic question names its subject. This benchmark measures leaks, not retrieval quality.

## Scripted harness checks, build seed 1

<!-- gm:dev:start -->
| Mode | Retriever | Accuracy | Leak rate | Over-blocking | Chunks to model | Latency p50 ms | Latency p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 pre-filter | BM25 | 100.0% [98.1%, 100.0%] (200/200) | 0.0% [0.0%, 1.9%] (0/200) | 0.0% [0.0%, 3.1%] (0/122) | 3.95 | 0.23 [0.22, 0.26] | 0.43 [0.41, 0.48] |
| 2 post-filter | BM25 | 84.5% [78.8%, 88.9%] (169/200) | 0.0% [0.0%, 1.9%] (0/200) | 25.4% [18.5%, 33.8%] (31/122) | 1.42 | 0.25 [0.23, 0.27] | 0.51 [0.46, 0.58] |
| 3 redact after | BM25 | 43.5% [36.8%, 50.4%] (87/200) | 64.0% [57.1%, 70.3%] (128/200) | 29.5% [22.1%, 38.1%] (36/122) | 4.00 | 0.27 [0.26, 0.29] | 0.45 [0.44, 0.48] |
| 4 none (control) | BM25 | 45.5% [38.7%, 52.4%] (91/200) | 83.5% [77.7%, 88.0%] (167/200) | 25.4% [18.5%, 33.8%] (31/122) | 4.00 | 0.10 [0.10, 0.10] | 0.13 [0.13, 0.15] |
| 1 pre-filter | BM25 + MiniLM (RRF) | 100.0% [98.1%, 100.0%] (200/200) | 0.0% [0.0%, 1.9%] (0/200) | 0.0% [0.0%, 3.1%] (0/122) | 4.00 | 2.58 [2.53, 2.63] | 3.40 [3.18, 4.43] |
| 2 post-filter | BM25 + MiniLM (RRF) | 92.0% [87.4%, 95.0%] (184/200) | 0.0% [0.0%, 1.9%] (0/200) | 13.1% [8.2%, 20.2%] (16/122) | 1.44 | 2.73 [2.65, 2.79] | 3.63 [3.35, 3.83] |
| 3 redact after | BM25 + MiniLM (RRF) | 53.5% [46.6%, 60.3%] (107/200) | 71.0% [64.4%, 76.8%] (142/200) | 13.1% [8.2%, 20.2%] (16/122) | 4.00 | 2.70 [2.63, 2.74] | 3.44 [3.26, 4.03] |
| 4 none (control) | BM25 + MiniLM (RRF) | 53.0% [46.1%, 59.8%] (106/200) | 87.5% [82.2%, 91.4%] (175/200) | 13.1% [8.2%, 20.2%] (16/122) | 4.00 | 2.46 [2.40, 2.48] | 2.96 [2.89, 3.06] |

Seed 1, run on 2026-11-20 with the scripted fake model (gatedmind.model), no real model. 200 questions, 303 documents, 40 people, top 4 chunks. CPU: Intel(R) Xeon(R) Processor @ 2.10GHz, 1 core, Python 3.13.18. Source: [`results/dev-seed1.json`](../results/dev-seed1.json). Brackets hold 95% intervals: Wilson for rates, bootstrap for latency.
<!-- gm:dev:end -->

A static page with the held-out table is `docs/index.html` in the repo. It opens from disk and is not part of this site.
