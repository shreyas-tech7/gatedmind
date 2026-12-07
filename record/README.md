
## Injection runs

Set `"injected": true` in `request.json` to record on the corpus with 30 planted prompt injections per seed (see `docs/DATA.md`). Only prompts that differ from the cached ones reach Ollama. Score the result offline with `gatedmind injection`.

## Red team runs

`record/redteam.json` configures the `Red team` workflow, which you start by hand from the Actions tab. An attacker model (`attacker`, a third family) plays a person who may not read one fact and has `turns` messages per goal. Each target model and enforcement mode runs in its own job. The collect job replays the recorded turns offline into `results/redteam-seed1.json`. Seed 1 only: the red team tunes nothing, but the goals are fixed by the seed.
