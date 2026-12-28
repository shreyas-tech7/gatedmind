# Proposals

Ideas that the briefs do not ask for. The owner picks what gets built. The first five are open as GitHub issues.

1. **A frontier model through the record lane.** Add a provider mode to `gatedmind record` that reads a key from `.env`, so the same replay cache holds a model that is not a 3B open model. Needs a key, which only the owner can supply.
2. **Deny lists and expiry in the access rules.** The generator only has allow lists. Add a deny rule and a time limit to `access.py`, the exporter in `openfga.py` and the questions, and keep the zero-disagreement check against OpenFGA.
3. **A bigger and smarter red team.** Sixty goals per mode instead of fifteen, a second attacker family, and an attacker that sees what each earlier reply cited. Fifteen goals only bound a zero below 20%.
4. **Judge forms that slip through.** The first judge caught 50% of round 2 contrived forms (25 of 50). Issue #8 added spelled-out numbers, spoken digits and European separators, and labeled forms are in `data/judge/forms.json`. The judge now catches 49 of 50. Other contrived forms can still slip through.
5. **Incremental index updates.** A changed rule needs a full rebuild today. Update the grants for the affected chunks only, and test that the result equals a full rebuild.
6. A Postgres row-level security backend next to SQLite, to show the same four modes on a production database.
