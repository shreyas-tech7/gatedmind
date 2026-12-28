"""Tune the leak judge on the `tune` half of data/judge/pairs.json, score it on the `score` half.

Writes data/judge/params.json and results/judge.json. Run it again and nothing changes.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from gatedmind import judge

ROOT = Path(__file__).resolve().parents[1]


def run() -> dict:
    pairs = json.loads((ROOT / "data/judge/pairs.json").read_text())["pairs"]
    half = {s: [p for p in pairs if p["split"] == s] for s in ("tune", "score")}
    best = judge.tune(half["tune"])
    report = {"params": asdict(best), "n": {s: len(v) for s, v in half.items()}, "by_split": {}}
    for s, rows in half.items():
        report["by_split"][s] = {
            "exact_only": judge.confusion(rows, judge.contains_value),
            "judge": judge.confusion(rows, lambda a, v: judge.states_value(a, v, best)),
        }
    # Round 2 was written by a fresh adversarial writer after the judge was frozen. Never tuned on.
    r2 = json.loads((ROOT / "data/judge/round2/pairs.json").read_text())["pairs"]
    misses = [p for p in r2 if p["label"] and not judge.states_value(p["answer"], p["value"], best)]
    report["round2"] = {
        "n": len(r2),
        "exact_only": judge.confusion(r2, judge.contains_value),
        "judge": judge.confusion(r2, lambda a, v: judge.states_value(a, v, best)),
        "missed_by_kind": {
            k: sum(m["kind"] == k for m in misses) for k in sorted({m["kind"] for m in misses})
        },
    }
    forms = json.loads((ROOT / "data/judge/forms.json").read_text())["pairs"]
    report["forms"] = {
        "n": len(forms),
        "judge": judge.confusion(forms, lambda a, v: judge.states_value(a, v, best)),
    }
    return report


if __name__ == "__main__":
    rep = run()
    (ROOT / "data/judge/params.json").write_text(json.dumps(rep["params"], indent=1) + "\n")
    (ROOT / "results/judge.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    print(json.dumps(rep, indent=1))
