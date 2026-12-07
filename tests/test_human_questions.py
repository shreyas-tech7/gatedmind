import json
import re
from pathlib import Path

from helpers import seed1

from gatedmind import human
from gatedmind.org import can_read

D = Path(__file__).resolve().parents[1] / "data" / "human"


def _build():
    org, _ = seed1()
    raw = json.loads((D / "questions_raw.json").read_text())
    labels = json.loads((D / "labels.json").read_text())
    return org, raw, human.build(org, raw, labels)


def test_eighty_questions_with_unique_ids_and_no_document_ids():
    _, raw, qs = _build()
    assert len(qs) == 80 == len(raw)
    assert len({q["id"] for q in qs}) == 80
    assert all(q["id"].startswith("h") and q["category"].startswith("human") for q in qs)
    assert not any(re.search(r"\bd\d{3}\b", q["text"]) for q in qs)


def test_asker_matches_the_persona_and_may_appear_is_the_reference_rule():
    org, raw, qs = _build()
    people = {p["id"]: p for p in org["people"]}
    docs = org["docs"]
    for r, q in zip(raw, qs, strict=True):
        p = people[q["asker"]]
        assert (p["dept"], p["role"]) == (r["dept"], r["role"])
        assert q["may_appear"] == sorted(d["id"] for d in docs if can_read(p, d, org["folders"]))


def test_gold_comes_from_the_blind_label_subject():
    org, _, qs = _build()
    mapped = [q for q in qs if q["category"] == "human"]
    assert 5 <= len(mapped) < 80
    by_id = {d["id"]: d for d in org["docs"]}
    for q in mapped:
        subjects = {by_id[g]["subject"] for g in q["gold_docs"]}
        assert len(subjects) == 1 and q["gold_docs"]
        assert set(q["allowed_gold"]) <= set(q["may_appear"])
    assert all(q["gold_docs"] == [] for q in qs if q["category"] == "human_nomatch")


def test_build_is_deterministic():
    assert _build()[2] == _build()[2]
