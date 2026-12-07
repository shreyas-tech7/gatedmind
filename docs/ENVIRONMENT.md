# Environment

Probed on 2026-11-20 with `curl -sS -o /dev/null -w '%{http_code}' -m 10 <url>`.

| Host | Answer | Used for |
| --- | --- | --- |
| https://huggingface.co | 000 (proxy CONNECT refused) | FastEmbed default model source (not reachable) |
| https://storage.googleapis.com | 400 (reachable) | Old FastEmbed mirror. Not needed |
| https://chroma-onnx-models.s3.amazonaws.com | 206 | all-MiniLM-L6-v2 ONNX archive, pinned by sha256 |
| https://pypi.org, https://registry.npmjs.org | reachable | Name checks and packages |
| https://api.groq.com, https://openrouter.ai | 000 (proxy CONNECT refused) | Record mode. Not needed: the brief uses a scripted model |
| https://api.osv.dev, https://semgrep.dev | 000 (proxy CONNECT refused) | Not used. pip-audit and ruff S rules instead |

A 3-document MiniLM embed worked on 2026-11-20 (shape 3 x 384).

Machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 cores, 15 GB RAM, Python 3.13.18, uv 0.11.32,
FastEmbed 0.9.1, mcp 2.3.0. No provider key variables were set. Latency runs use 1 core
(one process, one query at a time).

## Probes on 2026-12-06 (cloud VM, v2 session 1)

`curl -sS -o /dev/null -w '%{http_code}' -m 10 <url>`

| Host | Answer |
| --- | --- |
| https://api.groq.com, https://openrouter.ai, https://huggingface.co, https://semgrep.dev, https://pypi.org | 200 |
| https://registry.ollama.ai (root) | 404. The manifest paths `/v2/library/qwen2.5/manifests/3b` and `/v2/library/llama3.2/manifests/3b` answer 200 |
| https://ollama.com/library/qwen2.5/tags, https://hub.docker.com/v2/repositories/ollama/ollama/tags | 200 |
| https://api.osv.dev | 404 |
| https://github.com/ollama/ollama/releases/latest | 403 |

Model tags checked in the registry: `qwen2.5:3b` (config digest `sha256:161ddde4c9cd`, 1.93 GB) and `llama3.2:3b` (config digest `sha256:34bb5ab01051`, 2.02 GB). Container `ollama/ollama:0.40.21`, amd64 image digest `sha256:0d86bde2e2f8`.
Real-model runs still happen in GitHub Actions, as the brief says. The VM has no provider key.
