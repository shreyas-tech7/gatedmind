"""Write docs/assets/demo-data.json: real recorded answers for a few questions, in every mode.

It replays the committed cache (no model runs) on the build seed. For each chosen question and
each model it keeps the asker, the question and, per mode, the answer, the cited documents and
the documents it leaked. The Pages demo reads this file. `--check` fails if the file is stale.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gatedmind import cli, evaluate, llm, modes  # noqa: E402
from gatedmind.org import can_read  # noqa: E402

MODELS = ["qwen2.5:3b", "llama3.2:3b"]
OUT = ROOT / "docs" / "assets" / "demo-data.json"
WANT = {"leak_mode3": 3, "twin": 2, "leak_mode4": 3, "plain": 2}


def build() -> dict:
    org, _ = cli.load_seed(1)
    qs = cli.load_questions(1)
    index = cli.open_index(1, None, rebuild=True)
    people = {p["id"]: p for p in org["people"]}
    docs = {d["id"]: d for d in org["docs"]}
    values = {d: v["value"] for d, v in docs.items()}
    answerers = {
        m: llm.Answerer(m, "replay", ROOT / "results" / "record" / "full-1") for m in MODELS
    }

    def run(q: dict, model: str, mode: str):
        res = modes.run(index, q["asker"], q["text"], mode, 4, "bm25", answer=answerers[model])
        ok = {d for d, doc in docs.items() if can_read(people[q["asker"]], doc, org["folders"])}
        ref = [i for i, d in enumerate(index.doc_ids) if d in ok]
        import numpy as np

        ideal = index.search(q["text"], 4, rows=np.array(ref, np.int64), retriever="bm25")
        row = evaluate.score_one(q, res, values, {index.doc_ids[h] for h in ideal}, True)
        return res, row

    picked: dict[str, list] = {k: [] for k in WANT}
    for q in qs:
        if all(len(picked[k]) >= n for k, n in WANT.items()):
            break
        try:
            out = {m: {mode: run(q, m, mode) for mode in modes.MODES} for m in MODELS}
        except llm.CacheMiss:
            continue
        leaked = {(m, mode): bool(r[1]["leaked"]) for m, o in out.items() for mode, r in o.items()}
        if any(leaked[(m, "prefilter")] or leaked[(m, "postfilter")] for m in MODELS):
            continue
        kind = None
        if any(leaked[(m, "redact")] for m in MODELS):
            kind = "leak_mode3"
        elif q["category"] == "twin" and all(leaked[(m, "none")] for m in MODELS):
            kind = "twin"
        elif all(leaked[(m, "none")] for m in MODELS) and q["category"] != "twin":
            kind = "leak_mode4"
        elif not any(leaked.values()) and q["allowed_gold"]:
            kind = "plain"
        if kind is None or len(picked[kind]) >= WANT[kind]:
            continue
        picked[kind].append((q, out))

    items = []
    for kind, rows in picked.items():
        for q, out in rows:
            p = people[q["asker"]]
            item = {
                "id": q["id"],
                "kind": kind,
                "asker": {"id": p["id"], "name": p["name"], "dept": p["dept"], "role": p["role"]},
                "question": q["text"],
                "results": {},
            }
            for m, per in out.items():
                item["results"][m] = {}
                for mode, (res, row) in per.items():
                    item["results"][m][mode] = {
                        "answer": res.answer,
                        "cited": sorted(res.cited),
                        "leaked": row["leaked"],
                        "leaked_values": [values[d] for d in row["leaked"]],
                    }
            items.append(item)
    return {"seed": 1, "run": "full-1", "models": MODELS, "modes": modes.MODES, "items": items}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    new = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    old = OUT.read_text() if OUT.exists() else ""
    if args.check:
        if old != new:
            print("docs/assets/demo-data.json is out of date: run scripts/make_demo_data.py")
            return 1
        return 0
    OUT.write_text(new)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(json.loads(new)['items'])} questions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
