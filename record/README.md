
## Injection runs

Set `"injected": true` in `request.json` to record on the corpus with 30 planted prompt injections per seed (see `docs/DATA.md`). Only prompts that differ from the cached ones reach Ollama. Score the result offline with `gatedmind injection`.
