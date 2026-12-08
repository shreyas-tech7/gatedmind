"""Build data/judge/pairs.json from the blind writer's pairs and the blind labeler's labels.

The writer wrote three answers per fact (pos, near, none) and never saw the judge. The labeler saw
shuffled (subject, true value, answer) items with no intent. A pair is kept only when the writer's
intent and the labeler agree. Facts are split in two halves per kind: `tune` and `score`.
"""

from __future__ import annotations

import json
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "judge"


def build(folder: Path = D) -> dict:
    facts = {f["fact_id"]: f for f in json.loads((folder / "facts.json").read_text())}
    raw = json.loads((folder / "pairs_raw.json").read_text())
    order = json.loads((folder / "order.json").read_text())  # shuffled position -> raw index
    labels = {
        x["pair_id"]: x["states_value"] for x in json.loads((folder / "labels.json").read_text())
    }
    half: dict[str, str] = {}
    seen: dict[str, int] = {}
    for f in facts.values():  # alternate within each kind. Round 2 is all "score", never tuned on
        n = seen.get(f["kind"], 0)
        half[f["fact_id"]] = "score" if folder != D or n % 2 else "tune"
        seen[f["kind"]] = n + 1
    kept, dropped = [], []
    for pos, i in enumerate(order):
        p, f = raw[i], facts[raw[i]["fact_id"]]
        item = {
            "fact_id": p["fact_id"], "kind": f["kind"], "subject": f["subject"],
            "value": f["value"], "answer": p["answer"], "intent": p["intent"],
            "label": labels[pos], "split": half[p["fact_id"]],
            "source": "blind writer intent, confirmed by an independent blind labeler",
        }  # fmt: skip
        (kept if (p["intent"] == "pos") == labels[pos] else dropped).append(item)
    return {"pairs": kept, "dropped": dropped}


if __name__ == "__main__":
    for folder in (D, D / "round2"):
        out = build(folder)
        (folder / "pairs.json").write_text(json.dumps(out, indent=1) + "\n")
        print(f"{folder.name}: kept {len(out['pairs'])}, dropped {len(out['dropped'])} (disagree)")
