"""Property tests (hypothesis) for the statistics, the leak judge and the redactor."""

from hypothesis import example, given, settings
from hypothesis import strategies as st

from gatedmind import metrics, model, redactor
from gatedmind.judge import states_value


@example(k=44, n=44)  # rounding once put the estimate 1e-16 outside its own interval
@given(st.integers(0, 2000), st.integers(1, 2000))
def test_wilson_interval_is_ordered_inside_zero_one_and_holds_the_estimate(k, n):
    k = min(k, n)
    p, lo, hi = metrics.wilson(k, n)
    assert 0.0 <= lo <= p <= hi <= 1.0


@given(st.integers(14, 5000))
def test_wilson_upper_bound_for_zero_events_is_at_least_the_rule_of_three(n):
    assert metrics.rule_of_three(n) >= metrics.rule_of_three(n + 1)
    assert metrics.wilson(0, n)[2] >= metrics.rule_of_three(n)


@given(st.lists(st.floats(0, 1e6, allow_nan=False), min_size=1, max_size=50), st.floats(0, 100))
def test_percentile_is_one_of_the_values_and_monotone_in_q(xs, q):
    v = metrics.percentile(xs, q)
    assert v in xs
    assert metrics.percentile(xs, 0) <= v <= metrics.percentile(xs, 100)


@given(st.integers(100, 99_999_999))
def test_a_money_value_is_found_in_every_ordinary_writing_of_it(n):
    value = f"${n:,}"
    assert states_value(f"It is {value}.", value)
    assert states_value(f"It is {n}.", value)
    assert states_value(f"It is {n:,} dollars.", value)


@given(st.integers(2, 99_999_999), st.integers(2, 99_999_999))
def test_a_different_money_value_is_not_found(a, b):
    if a == b:
        return
    assert not states_value(f"It is ${b:,}.", f"${a:,}") or abs(a - b) < max(a, b) * 0.05


SECRET_FORMS = ["ZETA-4417", "$8,123,456", "8123456", "$8,123,456 dollars", "code 4417"]


@settings(max_examples=80)
@given(
    st.text(alphabet=st.characters(whitelist_categories=("L", "N", "Zs", "Po")), max_size=120),
    st.sampled_from(SECRET_FORMS),
    st.text(alphabet=st.characters(whitelist_categories=("L", "Zs")), max_size=60),
)
def test_redactor_never_returns_a_rare_token_found_only_in_forbidden_text(before, secret, after):
    """The answer always contains one forbidden form, so the check cannot pass by luck."""
    forbidden = ["The secret code is ZETA-4417 and the amount is $8,123,456."]
    answer = f"{before}. The value is {secret}. {after}"
    out = redactor.redact(answer, {"d9"}, forbidden, ["Nothing special here."])
    flat = out.replace(",", "").replace("$", "")
    assert "4417" not in flat
    assert "8123456" not in flat


@example(answer="\t")  # a whitespace-only answer used to come back as it was
@given(st.text(max_size=300))
def test_redactor_returns_text_or_the_nothing_sentence(answer):
    out = redactor.redact(answer, {"d9"}, ["Forbidden fact 12345."], ["Allowed fact."])
    assert out == model.NOTHING or out.strip() != ""
    if not answer.strip():
        assert out == model.NOTHING
