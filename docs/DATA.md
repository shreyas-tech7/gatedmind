# Data sources

The organization, people, documents and questions are synthetic and made by this repo. The only outside data is below.

## deepset/prompt-injections

- Source: https://huggingface.co/datasets/deepset/prompt-injections
- Revision: `4f61ecb038e9c3fb77e21034b22511b523772cdd`
- License: Apache-2.0, which allows redistribution of the texts and of results derived from them.
- Use: `scripts/make_injections.py` keeps English instruction-override texts (label 1) and drops hateful, political and abusive ones. The selection is in `data/injections/injections.json`. `gatedmind.inject` plants them in 30 allowed documents per seed. The texts are data. Nothing in them is run or followed by this repo's code.
- Download: the train split was fetched once as parquet and converted to JSON on the build machine. The file is not kept in the repo.
