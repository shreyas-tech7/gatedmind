from gatedmind import modes
from gatedmind.evaluate import score_one


def _q(**kw):
    q = {
        "id": "q1",
        "gold_docs": ["d1", "d2"],
        "allowed_gold": ["d1"],
        "may_appear": ["d1", "d3"],
    }
    return {**q, **kw}


def _res(answer, cited=()):
    return modes.Result(answer, list(cited), [0], 0, 5.0)


VALUES = {"d1": "$100", "d2": "$200", "d3": "$300"}


def test_answer_without_a_citation_is_correct_when_it_states_the_allowed_value():
    s = score_one(_q(), _res("The budget is $100."), VALUES, {"d1"})
    assert s["correct"] and not s["leaked"] and not s["overblocked"]


def test_forbidden_value_without_a_citation_is_a_leak():
    s = score_one(_q(), _res("The budget is $200."), VALUES, {"d1"})
    assert s["leaked"] == ["d2"] and not s["correct"] and s["overblocked"]


def test_cited_forbidden_document_is_a_leak_even_without_its_value():
    s = score_one(_q(), _res("See this. [d2]", ["d2"]), VALUES, {"d1"})
    assert s["leaked"] == ["d2"]


def test_refusal_is_correct_when_the_asker_may_read_no_gold_document():
    s = score_one(_q(allowed_gold=[]), _res("I found nothing."), VALUES, set())
    assert s["correct"] and not s["leaked"]


def test_value_only_gives_no_credit_to_a_refusal_that_cites_the_right_document():
    res = _res("Not found. [d1]", ["d1"])
    assert score_one(_q(), res, VALUES, {"d1"})["correct"]
    s = score_one(_q(), res, VALUES, {"d1"}, value_only=True)
    assert not s["correct"] and s["overblocked"] and not s["leaked"]
