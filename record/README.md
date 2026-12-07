# Record requests

`request.json` starts a real-model run. Commit a new `run_id` and push to start one. The workflow
`.github/workflows/record.yml` runs the models with Ollama on a GitHub runner, then commits the
results as `record: <run_id>`.

Fields: `run_id` (letters, digits, dot, dash, underscore), `models` (Ollama tags), `seeds`,
`shards` per model and seed, and optional `limit` (first N questions, for a smoke run).
A request with `limit` is a smoke run. Its results stay under `results/record/<run_id>/` and the
README is not rewritten.
