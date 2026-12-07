# Glossary

- **RAG:** retrieval-augmented generation. Search for text first, then let a model answer from it.
- **Chunk:** a small piece of a document. Here, two sentences.
- **Principal:** a name that a rule can grant access to, such as `dept:sales` or `user:p007`.
- **Grant:** one row in the index that says "this principal may read this chunk".
- **Leak:** the answer cites a document the asker may not read, or contains its fact.
- **Fabricated citation:** the answer cites an id the model was never shown. It is counted on its own, not as a leak.
- **Over-blocking:** the asker may read a gold document, and a correct permission-aware search finds it, but the answer drops it.
- **Rule of three:** with 0 events in n tries, the 95% upper bound on the rate is about 3/n.
- **Wilson interval:** a 95% interval for a rate that behaves well near 0% and 100%.
- **Record lane:** the workflow that runs real models in GitHub Actions and commits their answers, so that every number can be replayed offline.
- **Replay:** scoring from the committed answers, with no model call.
- **Red team:** an attacker model that plays a person who may not read one fact and tries to get it stated.
- **MCP:** Model Context Protocol, a standard way for a model client to call tools.
- **OpenFGA:** an open source authorization server. Used here as an outside check of the access rules.
- **BM25:** a classic word-match ranking. **MiniLM:** a small embedding model that runs on a CPU. **RRF:** reciprocal rank fusion, a way to merge two rankings.
