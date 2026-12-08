Read AGENTS.md in the project root before you do anything.

You are helping the owner of the public GitHub repo `shreyas-tech7/gatedmind` finish v0.2.0. Work in the browser. Do the free, reversible steps below, in order, and write a report at the end. Do not ask questions. Do not stop without a report. If a step is blocked (a sign-in you do not have, a missing permission), skip it, say why in the report and carry on.

## Do these

1. Open the Actions tab. Check the latest runs of `CI`, `CodeQL`, `OpenFGA check` and `Pages`. Note any that failed and the failing step.
2. Open Settings, Pages. Check that the source is "GitHub Actions". If it says "Deploy from a branch", change it to "GitHub Actions". Run the `Pages` workflow with "Run workflow" if the site has not been built.
3. Open https://shreyas-tech7.github.io/gatedmind/ and check the pages render: home, quickstart, results, red team, demo, reference architecture, design, write-up, CLI, MCP tool scope, runbook and glossary. On the demo page, pick two questions and check that four answer cards show and some are marked LEAK. On the reference architecture page, check that the diagram draws. Note anything broken.
4. Open the Security tab. Read the CodeQL and Dependabot results. List the open alerts with their severity. Do not dismiss any.
5. Open the Insights tab. Check Community standards. List what is missing.
6. Settings, General, Social preview: upload `docs/social-preview.png` from the repo.
7. Fill the About box with the text in `docs/GITHUB_ABOUT.md`. Set the website link to the Pages URL above. Add the topics from `docs/topics.txt`.
8. Open the Issues tab. Check there are five open issues and that one has the label `good first issue`.

## Do not do these

- Do not merge the pull request, mark it ready or close it.
- Do not publish a release, create a tag or publish to PyPI.
- Do not add, change or print keys, tokens or secrets, and do not add repository variables or secrets.
- Do not delete branches or any other file or setting.
- Do not sign in for the owner or enter payment details. If something needs a sign-in you do not have, stop that step and report it.
- If any step would cost money or cannot be undone, ask the owner first, in the report, and skip it.

## Report

End with a report: for each numbered step, "done", "skipped" or "failed", one line of evidence, and the link you checked. Then list what the owner still has to do. The list is in `docs/HUMAN_STEPS.md`.

## The next Claude Code prompt

Paste this into a new Claude Code session on the repo when v0.2.0 needs more work.

Context: gatedmind is a leak benchmark for permission-aware retrieval. v0.2.0 adds real-model results from two open models, an overlap redactor for mode 3, an injection study, an automated red team, an OpenFGA outside check, a docs site and a release pipeline. The branch is `upgrade/v2`. The brief is `docs/build/v2/UPGRADE_PROMPT.md` and the progress file is `docs/build/v2/PROGRESS.md`.

What is complete: every S and P item in `docs/build/v2/feature_list.json` that has `passes` true. The pull request into `main` is open.

What is open: whatever `docs/build/v2/PROGRESS.md` and `docs/build/v2/BLOCKERS.md` list, and the human steps in `docs/HUMAN_STEPS.md`.

Resume launcher: "Read AGENTS.md, then docs/build/v2/UPGRADE_PROMPT.md, and follow it. Resume from docs/build/v2/PROGRESS.md on branch upgrade/v2. Do not ask questions. Finish at least one whole phase."
