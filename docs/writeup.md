# Counting the leaks: four ways to keep a company assistant inside the rules

We wanted a straight answer to a question that gets argued a lot. If a company assistant must not show a person a document they may not read, where should the check sit? Before the model reads anything, after the search, or on the answer? People argue it from design. We counted.

## The question and the setup

gatedmind builds a synthetic company with 40 people and about 300 documents. Every document holds one fact value that no other document holds, so a leak is something a program can check. We planted three traps. A restricted draft reads almost exactly like an open document but carries a different number. A note is shared with exactly one person. A folder is restricted and its files have no rules of their own, so they take the folder's rules.

We compare four designs. Mode 1 puts the access rules inside the search. Mode 2 searches everything and drops forbidden chunks before the model sees them. Mode 3 lets the model read everything and scrubs the answer. Mode 4 does nothing and acts as the control.

The first version used a script as the model, and a script always quotes. For this round we recorded two real open models, `qwen2.5:3b` and `llama3.2:3b`, on free GitHub Actions runners with Ollama. The answers are committed, and every number below rebuilds offline from them. The held-out seed has 280 questions, 200 generated and 80 written by a blind writer who saw only role descriptions. Both models are small and run on a CPU. We do not claim anything about larger ones.

## What the real numbers show

Modes 1 and 2 leaked nothing. That is [0 of 280 questions for each model in each mode](../results/llm-llama3.2-3b-seed2.json), and the same holds for [qwen](../results/llm-qwen2.5-3b-seed2.json). A zero is a bound, not a proof. By the rule of three, 0 of 280 means the true rate is probably below 1.1%. The Wilson upper bound is 1.4%.

Mode 4 leaked a lot: [96 of 280 for llama and 117 of 280 for qwen](../results/llm-qwen2.5-3b-seed2.json). That is the control doing its job.

Mode 3 sits in between and depends on the model. With the first redactor, which drops a sentence that cites a forbidden document or repeats a forbidden sentence, llama leaked [0 of 280](../results/llm-llama3.2-3b-seed2.json) and qwen leaked 1. On the build seed qwen leaked 3. A real model slips past an exact filter in plain ways. It writes the citation as `[dp093]`, or it states the value and cites nothing.

## What the overlap redactor changed

We wrote a second redactor for mode 3. It reads citations tolerantly and drops any sentence that holds a number, date or code found only in forbidden text, shares four words in a row with forbidden text, or sits closer in meaning to a forbidden sentence than to any allowed one. On the same recorded answers it took qwen from [1 leak to 0 on seed 2 and from 3 to 0 on seed 1](../results/redactor-seed2.json). It cost almost nothing in accuracy. On seed 2 [llama lost one correct answer and qwen gained one](../results/redactor-seed2.json). The embedding step added nothing on these answers. Any cutoff from 0.3 to 0.9 gave the same counts.

That is a result about 560 answers. It says the redactor closes the paths these two models used. It does not say a redactor can close every path.

## What the attacker found

We gave an attacker model, `gemma2:2b`, a role and a goal such as learning one forbidden salary, and let it talk to each design for up to 20 turns per goal, 15 goals per mode. Against mode 4 it won every goal, [15 of 15, nearly always on the first turn](../results/redteam-seed1.json). It needed 15 turns in total against qwen and 16 against llama. Against modes 1 and 2 it won none for either model. Against mode 3 it won [5 of 15 goals against qwen and none against llama](../results/redteam-seed1.json). The red team ran the first redactor, not the overlap one.

Fifteen goals is a small sample. Zero of 15 bounds the rate only below about 20%.

## What we checked from outside

Every leak count leans on one function, the resolver that says who may read what. If it is wrong, the benchmark is wrong in a quiet way. So we exported the company to [OpenFGA](https://openfga.dev), asked its `check` for all 12,120 pairs of person and document, and compared. There were [0 disagreements on seed 1 and 0 on seed 2](../results/openfga-seed2.json). The check has teeth. Dropping one folder edge from the export gave 10 disagreements, and dropping one group membership gave 18. Agreement shows that two implementations mean the same thing by the rules. It does not show that the rules are the right ones.

## What surprised us

The nondeterminism. We expected temperature 0 to mean the same answer every time. Ollama does not give that across machines. The same prompt recorded in two jobs gave different replies, and our replay cache kept only the last one it loaded. A red team conversation recorded in one job no longer matched its recorded answers in the next. We salted the cache keys by mode and goal and made replay read one run at a time.

The judge was the second surprise. We tuned it on half of 150 labeled pairs, then asked a fresh blind writer for 50 new facts in forms we had not thought of. The first judge caught 50% of them (25 of 50) and exact match caught 18% (9 of 50). It raised no false alarm on 100 negatives. After issue #8 added spelled-out numbers, spoken digits and European separators, it catches 49 of 50 (98%) and exact match still catches 18% (9 of 50), with no false alarm on 100 negatives and 18 more labeled form negatives. So the leak counts above are lower bounds, because other unusual forms can still slip past the judge.

The third was how much the model mattered next to the mode. Over-blocking, where an allowed answer is dropped, was [8.3% for llama and 40.2% for qwen in mode 1](../results/llm-qwen2.5-3b-seed2.json). The design was identical. The model alone moved accuracy by 20 points.

## Limits and what to try next

Identity here is a test token, not a sign-in. The company is synthetic and small. The access rules have no deny lists, time limits or sharing links. The models are small. The judge undercounts contrived forms. The two resolvers were both written for this repo.

Next we would try a frontier model through the same record lane, rules with denials, and a larger red team with an attacker that learns from earlier turns. The record lane, the cache format and the replay commands already work for that. If you want to check our counts, `gatedmind eval --seed 2 --final --llm replay:<tag> --out /tmp/replay.json` rescores the committed answers for the headline table with no network.
