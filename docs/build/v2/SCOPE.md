# Scope for v0.2.0

- **Problem.** A company assistant reads every document. A person may not read every document. Can it leak what a person may not read, and which enforcement point stops that?
- **User.** An engineer or security reviewer who wants to see leak counts per enforcement mode, with real models, before they build an assistant on company docs.
- **Flow.** Question plus test identity, then mode (pre-filter, post-filter, redact, none), then retrieval, then model answer, then a leak judge, then leak counts with intervals.
- **Version 2 goals.** Real open models (Ollama in GitHub Actions, two families) in the record lane. Human-style questions. A paraphrase leak judge. An automated attacker. Planted prompt injections. A better mode 3 redactor. A per-access-set BM25 index. An OpenFGA check as an outside reference. Shippable package, docs site, demo.
- **Non-goals.** Real sign-in. Real company data. Paid models. Production hardening. Claims about frontier models.
- **Data permission.** Synthetic org only. Public injection dataset only if its license allows redistribution of derived results (recorded in `docs/DATA.md`).
- **Human approval points.** Merge the pull request. Publish the release. Enable PyPI trusted publishing. Spot-check 20 labeled cases.
- **Failure handling.** A failed record run is read from `results/record/<run_id>/status.json`. After two failed runs, log a blocker and use the fallback in the brief. Replay never calls a network.
- **Success measure.** Per mode: leaks with Wilson interval and rule-of-three bound, accuracy on allowed questions, latency, all from real models. Pass mark: modes 1 and 2 show zero leaks on real models and the README says what that bound means. Mode 3 and 4 leak counts are reported, whatever they are.
- **Deploy path.** `pip install` from a wheel. Docs on GitHub Pages. PyPI is one repo variable away.
- **Costs.** Zero. Free Actions minutes, open models, no keys required.
- **Assumptions.** See `DECISIONS.md`.
