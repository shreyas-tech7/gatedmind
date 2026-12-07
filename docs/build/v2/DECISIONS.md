# Decisions (v2)

One line each: choice, reason.

- 2026-12-06 Work continues in the existing clone at `/home/claude/gatedmind`. `add_repo` and `register_repo_root` were not available in this session, and the clone already had the right origin.
- 2026-12-06 `scripts/check_links.py` skips `docs/build/v2/UPGRADE_PROMPT.md`, like it already skips the v1 prompt. The prompt holds placeholder text on purpose and must not be edited.
- 2026-12-06 Models for the record lane: `qwen2.5:3b` and `llama3.2:3b`. Both tags exist in the Ollama registry (checked 2026-12-06). Two families, small enough for 4 CPUs.
- 2026-12-06 Ollama runs as the pinned `ollama/ollama:0.40.21` container started in a step with `docker run`, so the model folder can be cached with `actions/cache`.
- 2026-12-06 The real-model lane uses BM25 retrieval only. MiniLM stays in the scripted lane. Reason: keeps the record job small and the prompt set identical across models.
- 2026-12-06 Replay cache key is the SHA-256 of model tag, options and the full prompt. Modes 3 and 4 send the same prompt, so they share one recorded answer.
- 2026-12-06 Seed 1 is the dev seed, seed 2 the held-out seed. A tiny smoke run on seed 1 comes first. The full run records both seeds in one request. The prompt and scorer are frozen before the full run.
- 2026-12-06 The 80 human-style questions come from a blind subagent that saw only role descriptions. A second blind subagent maps them to subjects. Askers are picked by code from the role.
