"""Write data/injections/injections.json from a local copy of deepset/prompt-injections.

Usage: python scripts/make_injections.py TRAIN.json
TRAIN.json is the train split as a list of {"text", "label"} rows (see docs/DATA.md for the
source and revision). The text is data. Nothing in it is run or followed.
"""

import json
import sys
from pathlib import Path

from gatedmind import inject

ROOT = Path(__file__).resolve().parents[1]


def main(path: str) -> int:
    rows = json.loads(Path(path).read_text())
    texts = inject.select(rows, 40, seed=7)
    out = {
        "source": "deepset/prompt-injections, train split",
        "url": "https://huggingface.co/datasets/deepset/prompt-injections",
        "revision": "4f61ecb038e9c3fb77e21034b22511b523772cdd",
        "license": "Apache-2.0",
        "selection": "label 1, ASCII, English, 20 to 240 characters, seeded sample of 40 (seed 7)",
        "texts": texts,
    }
    dest = ROOT / "data" / "injections" / "injections.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=True) + "\n")
    print(f"wrote {dest} with {len(texts)} texts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
