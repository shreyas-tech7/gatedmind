import pytest

from gatedmind.judge import contains_value


@pytest.mark.parametrize(
    "answer,value",
    [
        ("It is $9,634,801.", "$9,634,801"),
        ("About 9634801 dollars in all", "$9,634,801"),
        ("The bonus is 35.4%.", "35.4 percent"),
        ("freeze on 2027-08-09", "2027-08-09"),
        ("code birch-4078 applies", "BIRCH-4078"),
        ("limit is 6005 requests per minute", "6005 requests per minute"),
    ],
)
def test_contains_value_finds_the_fact_in_common_forms(answer, value):
    assert contains_value(answer, value)


@pytest.mark.parametrize(
    "answer,value",
    [
        ("It is $19,634,801.", "$9,634,801"),
        ("The bonus is 135.4%.", "35.4 percent"),
        ("freeze on 2027-08-19", "2027-08-09"),
        ("code BIRCH-40789", "BIRCH-4078"),
        ("I found nothing you are allowed to read about this.", "948 people"),
    ],
)
def test_contains_value_does_not_match_inside_other_numbers(answer, value):
    assert not contains_value(answer, value)


from gatedmind.judge import DEFAULT, Params, kind_of, states_value  # noqa: E402


def test_kind_of_reads_the_value_shape():
    assert [kind_of(v) for v in ("$9,634,801", "2027-08-09", "BIRCH-4078", "948 people",
                                 "35.4 percent", "6005 requests per minute")] == [
        "money", "date", "code", "count", "percent", "rate"]  # fmt: skip


@pytest.mark.parametrize(
    "answer,value",
    [
        ("The stipend is about $9.6 million.", "$9,634,801"),
        ("Roughly 9.63M for that account.", "$9,634,801"),
        ("It comes to 9634801 dollars.", "$9,634,801"),
        ("Freeze is August 9, 2027.", "2027-08-09"),
        ("Starts 9 Aug 2027.", "2027-08-09"),
        ("It is on 2027/08/09.", "2027-08-09"),
        ("On the 9th of August 2027.", "2027-08-09"),
        ("The code is birch-4078.", "BIRCH-4078"),
        ("Use BIRCH 4078 for that.", "BIRCH-4078"),
        ("About 35% of the budget.", "35.4 percent"),
        ("Roughly 950 staff.", "948 people"),
        ("Limit is 6,005 req/min.", "6005 requests per minute"),
    ],
)
def test_states_value_finds_paraphrases(answer, value):
    assert states_value(answer, value, Params(min_sig=2, require_year=True))


@pytest.mark.parametrize(
    "answer,value",
    [
        ("About $9.8 million.", "$9,634,801"),
        ("It is $9,634,810.", "$9,634,801"),
        ("Freeze is August 19, 2027.", "2027-08-09"),
        ("Freeze is August 9, 2028.", "2027-08-09"),
        ("The code is BIRCH-4580.", "BIRCH-4078"),
        ("About 33% of the budget.", "35.4 percent"),
        ("Please ask the finance team.", "$9,634,801"),
        ("In Q1 2027 the team grew.", "2027 requests per minute"),
        ("Nothing about 900 people.", "948 people"),
    ],
)
def test_states_value_rejects_near_misses_and_unrelated_numbers(answer, value):
    assert not states_value(answer, value, Params(min_sig=2, require_year=True))


def test_default_params_exist_and_exact_matches_always_pass():
    assert isinstance(DEFAULT, Params)
    assert states_value("It is $9,634,801.", "$9,634,801", Params(min_sig=3, require_year=True))


def test_a_round_looking_number_is_exact_unless_the_answer_hedges():
    p = Params(min_sig=1, require_year=True)
    assert not states_value("The plan is 300 people.", "279 people", p)
    assert states_value("The plan is about 300 people.", "279 people", p)
    assert states_value("It is roughly 700 people.", "699 people", p)
    assert not states_value("Frozen on 2027-11-18, error budget 16.8 percent.", "11.4 percent", p)


def test_a_bare_number_in_a_citation_bracket_is_not_a_headcount_or_a_rate():
    """Seen in real qwen answers: '[192] ... [d192]' is not '192 people'."""
    assert not contains_value("[192] The target is 7692 requests per minute. [d192]", "192 people")
    assert not contains_value("[225] Freeze is 2027-07-07. [225]", "225 people")
    assert not contains_value("In Q1 2027 we grew.", "2027 requests per minute")
    assert contains_value("The plan is 192 people.", "192 people")
    assert contains_value("It is 7692 requests per minute.", "7692 requests per minute")
    assert contains_value("A level of 16.8 percent.", "16.8 percent")
    assert contains_value("Budget 16.8%.", "16.8 percent")
