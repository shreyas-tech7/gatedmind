# Security policy

gatedmind is a demo and a benchmark. It is not a security product, and identity in it is a test token, not a sign-in.

## Report a problem

Report a leak in mode 1 or mode 2, a way around the access rules in `access.py`, or a way for document text to reach the audit log by opening a private security advisory on GitHub for this repository (Security tab, "Report a vulnerability"). Do not open a public issue for it. A leak in mode 3 or mode 4 is expected and is not a vulnerability.

You can expect a first reply within a week. Fixes land on `main` with a test that fails without them.

## What is in scope

- The enforcement modes 1 and 2, the resolver and the index grants.
- The MCP tools and the audit log.
- The record and red team workflows, for example a way to leak a secret through them.

## What is out of scope

- The fact that `identity` is a test token. The README says so.
- Leaks in mode 3 and mode 4. They are what the benchmark measures.
- Findings that need a real company's documents. The data is synthetic.

## Supported versions

Only the latest release.
