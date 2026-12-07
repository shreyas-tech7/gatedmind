"""Human-style questions.

A blind writer saw role descriptions only and wrote 80 questions (`data/human/questions_raw.json`).
A second blind labeler saw only the fact catalogue and mapped each question to one fact type plus
slot values, or to nothing (`data/human/labels.json`). Neither saw a document or a model answer.
Code picks the asker from the role and builds the gold documents. A question with no label has no
gold document. It still counts for leaks, because `may_appear` comes from the rule check.
"""

from __future__ import annotations

import random
from typing import Any

from .org import TEMPLATES, can_read


def build(
    org: dict[str, Any], raw: list[dict[str, Any]], labels: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    rng = random.Random(org["seed"] * 104729 + 3)  # noqa: S311 (synthetic data, not crypto)
    docs, folders = org["docs"], org["folders"]
    out: list[dict[str, Any]] = []
    for i, (r, lab) in enumerate(zip(raw, labels, strict=True)):
        pool = [p for p in org["people"] if (p["dept"], p["role"]) == (r["dept"], r["role"])]
        asker = rng.choice(pool)
        may = sorted(d["id"] for d in docs if can_read(asker, d, folders))
        gold: list[str] = []
        if lab["template"] is not None:
            subject = TEMPLATES[lab["template"]][1].format(**lab["slots"])
            gold = sorted(d["id"] for d in docs if d["subject"] == subject)
        out.append(
            {
                "id": f"h{i + 1:03d}",
                "asker": asker["id"],
                "text": r["text"],
                "category": "human" if gold else "human_nomatch",
                "gold_docs": gold,
                "allowed_gold": [g for g in gold if g in may],
                "may_appear": may,
            }
        )
    return out
