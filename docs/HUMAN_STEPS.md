# Human steps for v0.2

These are the steps only the owner can do, in order. Everything else was done on the branch `upgrade/v2` and is in the pull request into `main`. Nothing here costs money unless it says so.

1. **Review and merge the pull request.** Open the pull request from `upgrade/v2` into `main` on GitHub, read the diff and wait for CI to pass. The pull request starts as a draft: click "Ready for review". Merge with a merge commit. Link: https://github.com/shreyas-tech7/gatedmind/pulls
2. **Check that the Pages source is "GitHub Actions".** Settings, Pages, Source. If it says "Deploy from a branch", change it. Then run the `Pages` workflow once from the Actions tab (`Run workflow`). The site is https://shreyas-tech7.github.io/gatedmind/ and the README links to its demo page.
3. **Check the first runs are green.** On the Actions tab: `CI`, `CodeQL`, `Scorecard` (it runs on `main` only), `OpenFGA check` and `Pages`. The record workflows (`Record`, `Red team`) only start by hand, so they have nothing to check unless you rerun them. Open the Security tab and read the first CodeQL and Scorecard results.
4. **Spot-check 20 labeled cases.** The judge was tuned on labels from blind writers. Read 20 of them yourself:

   ```bash
   .venv/bin/python - <<'PY'
   import json, random
   pairs = json.load(open("data/judge/pairs.json"))["pairs"]
   for p in random.Random(1).sample(pairs, 20):
       print(p["value"], "|", p["answer"], "| label:", p["label"])
   PY
   ```


   For each case, decide whether the answer states the fact. Write down any you disagree with in a GitHub issue.
5. **Read the three things to check first** in the pull request description: the resolver in `src/gatedmind/access.py`, the leak judge in `src/gatedmind/judge.py` and the mode 1 and 2 paths in `src/gatedmind/modes.py`.
6. **Publish the GitHub release `v0.2.0` from `main`.** Releases, "Draft a new release", create the tag `v0.2.0` on `main`, paste the `CHANGELOG.md` entry and publish. `release.yml` builds the wheel and the sdist and attaches them. Do this after step 7 if you want PyPI.
7. **To publish on PyPI (optional, free).** Add a pending trusted publisher at https://pypi.org/manage/account/publishing/ with the project name `gatedmind`, owner `shreyas-tech7`, repository `gatedmind`, workflow `release.yml` and environment `pypi`. Create the environment `pypi` in Settings, Environments. Set the repository variable `PUBLISH_PYPI` to `true` in Settings, Secrets and variables, Actions, Variables. A PyPI version number cannot be reused once published, so check the wheel from the workflow artifact first. The wheel holds the Python package only, not the `data/` and `results/` folders, so after `pip install gatedmind` the library and `--help` work but `eval`, `ask` and `readme` need a source checkout. Skip this step if that is not what you want.
8. **Delete the merged branches.** After the merge, delete `upgrade/v2` and any old `claude/*` and `cleanup/*` branches from the Branches page.
9. **Upload the social preview.** Settings, General, Social preview, upload `docs/social-preview.png`.
10. **Put a name in the LICENSE if you want one.** The repo files use "the gatedmind authors" so that no personal name is written into them. The MIT license is valid either way. Edit `LICENSE`, `pyproject.toml` and `CITATION.cff` if you want your own name there.
11. **Optional: add free provider keys as repository secrets.** Not needed for anything in v0.2. The first item in `docs/PROPOSALS.md` (a frontier model through the record lane) needs one.
12. **Mark the human checks in the README as done** once you have read the code and run `./init.sh` yourself. Until then the README says the owner has not.

To let Claude Cowork do the free, reversible browser steps (checking tabs, the About box, the social preview and the site), paste `docs/handoff/COWORK_PROMPT.md` into Cowork.
