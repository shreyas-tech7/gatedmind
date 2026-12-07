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
