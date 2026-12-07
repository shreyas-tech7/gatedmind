"""The judge is tuned on one half of the labeled pairs and scored on the other."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import tune_judge  # noqa: E402

from gatedmind import judge  # noqa: E402


def _pairs(path):
    return json.loads((ROOT / path).read_text())["pairs"]


def test_every_pair_was_confirmed_by_two_blind_sources():
    for path in ("data/judge/pairs.json", "data/judge/round2/pairs.json"):
        pairs = _pairs(path)
        assert len(pairs) == 150
        assert all((p["intent"] == "pos") == p["label"] for p in pairs)
        assert sum(p["label"] for p in pairs) == 50


def test_halves_split_by_fact_and_tuning_only_sees_the_tune_half():
    pairs = _pairs("data/judge/pairs.json")
    tune_facts = {p["fact_id"] for p in pairs if p["split"] == "tune"}
    score_facts = {p["fact_id"] for p in pairs if p["split"] == "score"}
    assert tune_facts and score_facts and not tune_facts & score_facts
    assert all(p["split"] == "score" for p in _pairs("data/judge/round2/pairs.json"))


def test_committed_params_and_results_are_reproducible():
    rep = tune_judge.run()
    assert rep == json.loads((ROOT / "results/judge.json").read_text())
    assert rep["params"] == json.loads((ROOT / "data/judge/params.json").read_text())


def test_judge_never_raises_a_false_alarm_and_beats_exact_match():
    rep = tune_judge.run()
    for name in ("score",):
        s = rep["by_split"][name]
        assert s["judge"]["fp"] == 0 and s["judge"]["f1"] > s["exact_only"]["f1"]
    r2 = rep["round2"]
    assert r2["judge"]["fp"] == 0
    assert r2["judge"]["recall"] > r2["exact_only"]["recall"]
    assert judge.DEFAULT.min_sig >= 1
