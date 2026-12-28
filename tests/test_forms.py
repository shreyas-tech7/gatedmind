"""Issue #8 forms: spelled-out numbers, spoken digits and European separators."""

import json
from pathlib import Path

from gatedmind.judge import DEFAULT, states_value

ROOT = Path(__file__).resolve().parents[1]


def _forms():
    return json.loads((ROOT / "data" / "judge" / "forms.json").read_text())["pairs"]


def test_forms_file_has_labeled_positives_and_negatives():
    pairs = _forms()
    assert len(pairs) == 38
    assert sum(1 for p in pairs if p["label"]) == 20
    assert sum(1 for p in pairs if not p["label"]) == 18
    assert all((p["intent"] == "pos") == p["label"] for p in pairs)


def test_forms_labels_match_the_judge_with_zero_false_alarms():
    for p in _forms():
        assert states_value(p["answer"], p["value"], DEFAULT) is p["label"], p


def test_spelled_five_million_space_grouped_and_european_forms():
    assert states_value("The budget is five million dollars.", "$5,024,852", DEFAULT)
    assert states_value("The quota is 5 815 532 USD.", "$5,815,532", DEFAULT)
    assert states_value("The quota is 5.815.532,00 dollars.", "$5,815,532", DEFAULT)
    assert states_value("The error budget is 44,6 %.", "44.6 percent", DEFAULT)
    assert not states_value("The quota is 5.815.532,01 dollars.", "$5,815,532", DEFAULT)
    assert not states_value("The fee is 1.234 dollars.", "$1,234", DEFAULT)
    assert states_value("The fee is 1.234,00 dollars.", "$1,234", DEFAULT)
