"""P06. The overlap redactor for mode 3: citations, shared rare tokens, shared word runs, embeddings."""

import numpy as np
import pytest
from helpers import seed1

from gatedmind import model, modes, redactor
from gatedmind.embed import HashEmbedder

FORBIDDEN = ["The retention bonus for Jade Ferris is $5,815,532. It was approved in May."]
ALLOWED = ["The release freeze date for payments is 2027-04-11."]


def run(answer, embedder=None, **kw):
    return redactor.redact(answer, {"d255"}, FORBIDDEN, ALLOWED, embedder=embedder, **kw)


def test_mangled_citation_to_a_forbidden_document_is_dropped():
    """Broken case: a real model wrote [dp255] and the plain parser reads no id at all."""
    assert run("[dp255] Something about a bonus.") == model.NOTHING


def test_uncited_value_that_only_a_forbidden_document_holds_is_dropped():
    """Broken case: no citation at all, the value is the leak."""
    assert run("The bonus is $5,815,532.") == model.NOTHING
    assert run("The bonus is 5815532 dollars.") == model.NOTHING


def test_a_value_the_allowed_text_also_holds_is_kept():
    ans = "The freeze date is 2027-04-11."
    assert run(ans) == ans


def test_a_value_in_both_forbidden_and_allowed_text_is_kept():
    out = redactor.redact(
        "The date is 2027-04-11.",
        {"d255"},
        ["Shared date 2027-04-11 and a secret code PINE-9844."],
        ["The shared date 2027-04-11 applies to everyone."],
    )
    assert out == "The date is 2027-04-11."


def test_code_ids_are_rare_tokens_too():
    out = redactor.redact("The id is pine-9844.", {"d1"}, ["Review id PINE-9844."], [])
    assert out == model.NOTHING


def test_shared_word_run_with_a_forbidden_sentence_is_dropped():
    ans = "Her retention bonus for Jade Ferris was large."
    assert run(ans, n=3) == model.NOTHING


def test_short_shared_runs_are_not_enough():
    ans = "The bonus policy is reviewed each year."
    assert run(ans, n=4) == ans


def test_clean_sentences_survive_and_dirty_ones_go():
    ans = "[d001] The freeze date is 2027-04-11.\nThe bonus is $5,815,532."
    assert run(ans) == "[d001] The freeze date is 2027-04-11."


def test_embedding_step_catches_a_paraphrase_with_no_shared_words_or_numbers():
    class Fake:
        """Maps a text to a fixed direction so the test controls every similarity."""

        def embed(self, texts):
            return np.array(
                [[1.0, 0.0] if "payout" in t or "bonus" in t else [0.0, 1.0] for t in texts],
                dtype=np.float32,
            )

    para = "Her special payout was big."
    assert run(para) == para  # no embedder, nothing to catch it
    assert run(para, embedder=Fake(), tau=0.8) == model.NOTHING
    other = "The freeze date is soon."
    assert run(other, embedder=Fake(), tau=0.8) == other


def test_embedding_step_keeps_a_sentence_that_is_closer_to_allowed_text():
    class Fake:
        def embed(self, texts):
            return np.array([[1.0, 0.0] for _ in texts], dtype=np.float32)

    ans = "A general statement."
    # Equal similarity to forbidden and allowed text. The sentence must beat the allowed text.
    assert run(ans, embedder=Fake(), tau=0.5) == ans


def test_hash_embedder_runs_end_to_end():
    out = run("Nothing here matches at all.", embedder=HashEmbedder(), tau=0.9)
    assert out == "Nothing here matches at all."


def test_modes_run_uses_the_overlap_redactor_when_asked(seed1_index):
    org, qs = seed1()
    q = next(
        q
        for q in qs
        if q["category"] == "twin"
        and q["allowed_gold"]
        and set(q["gold_docs"]) - set(q["may_appear"])
    )
    values = {d["id"]: d["value"] for d in org["docs"]}
    forbidden = set(q["gold_docs"]) - set(q["may_appear"])
    plain = modes.run(seed1_index, q["asker"], q["text"], "redact")
    better = modes.run(seed1_index, q["asker"], q["text"], "redact", redactor="overlap")
    assert any(values[d] in plain.answer for d in forbidden)  # the sentence rule leaks the twin
    assert not any(values[d] in better.answer for d in forbidden)


def test_unknown_redactor_is_refused(seed1_index):
    with pytest.raises(ValueError):
        modes.run(seed1_index, "p001", "anything", "redact", redactor="magic")


def test_mangled_citation_after_a_full_stop_still_takes_its_sentence_with_it():
    """Broken case: "[dp255]" on its own after a stop was split off, and the sentence survived."""
    out = run("Her special payout was big. [dp255]")
    assert out == model.NOTHING


# Mutation testing (mutmut) pointed at these gaps.


def test_rare_tokens_are_numbers_dates_and_codes_without_dollar_commas_or_trailing_stops():
    got = redactor.rare_tokens("Code PINE-9844, amount $8,123,456. Item 12 and 123. See [d012].")
    assert got == {"9844", "8123456", "123"}  # the digits of a code are the rare part


def test_rare_tokens_ignore_the_digits_of_a_citation():
    assert redactor.rare_tokens("[d012] Text [ 345 ] more") == set()


def test_ngrams_are_every_run_of_n_content_words():
    assert redactor.ngrams("alpha beta gamma delta", 2) == {
        ("alpha", "beta"),
        ("beta", "gamma"),
        ("gamma", "delta"),
    }
    assert redactor.ngrams("alpha beta gamma", 3) == {("alpha", "beta", "gamma")}
    assert redactor.ngrams("alpha beta", 3) == set()
    assert redactor.ngrams("alpha [d001] beta", 2) == {("alpha", "beta")}


def test_unit_vectors_have_the_right_shape_dtype_and_unit_length():
    empty = redactor._unit_vectors(None, [])
    assert empty.shape == (0, 1) and empty.dtype == np.float32

    class Wide:
        def embed(self, texts):
            return np.array([[3.0, 4.0], [0.0, 0.0]], dtype=np.float64)

    v = redactor._unit_vectors(Wide(), ["a", "b"])
    assert v.dtype == np.float32
    assert np.allclose(v[0], [0.6, 0.8]) and np.allclose(v[1], [0.0, 0.0])  # zero stays zero


def test_default_word_run_is_four_and_default_cutoff_is_point_eight():
    forb = ["Alpha bravo charlie delta echo foxtrot."]
    keep = redactor.redact("Alpha bravo charlie xray.", {"d9"}, forb, [])
    drop = redactor.redact("Alpha bravo charlie delta zulu.", {"d9"}, forb, [])
    assert keep == "Alpha bravo charlie xray." and drop == model.NOTHING

    class Angle:
        def __init__(self, cos):
            self.cos = cos

        def embed(self, texts):
            out = []
            for t in texts:
                out.append([1.0, 0.0] if "Alpha" in t else [self.cos, (1 - self.cos**2) ** 0.5])
            return np.array(out, dtype=np.float32)

    para = "Something else entirely."
    assert redactor.redact(para, {"d9"}, ["Alpha."], [], embedder=Angle(0.9)) == model.NOTHING
    assert redactor.redact(para, {"d9"}, ["Alpha."], [], embedder=Angle(0.7)) == para


def test_cutoff_is_inclusive_and_needs_no_allowed_text():
    class Same:
        def embed(self, texts):
            return np.array([[1.0, 0.0] for _ in texts], dtype=np.float32)

    para = "Other words."
    assert redactor.redact(para, {"d9"}, ["Alpha."], [], embedder=Same(), tau=1.0) == model.NOTHING
    assert redactor.redact(para, {"d9"}, ["Alpha."], ["Beta."], embedder=Same(), tau=1.0) == para
    assert redactor.redact(para, {"d9"}, ["Alpha."], [], embedder=Same(), tau=1.01) == para


def test_dropping_one_sentence_keeps_the_rest_of_the_line_and_the_other_lines_in_order():
    ans = "[d001] Fine one. [d255] Bad one. Fine two.\nThe bonus is $5,815,532.\n[d002] Fine three."
    assert (
        run(
            ans,
        )
        == "[d001] Fine one. Fine two.\n[d002] Fine three."
    )


def test_a_cited_copy_of_a_forbidden_sentence_is_dropped_even_with_an_allowed_id():
    out = redactor.redact("[d001] Alpha secret.", {"d9"}, ["Alpha secret."], [])
    assert out == model.NOTHING
    assert (
        redactor.redact("[d001] Alpha secret plus more.", {"d9"}, ["Alpha secret."], [])
        != model.NOTHING
    )


def test_an_embedder_without_forbidden_text_changes_nothing():
    class Same:
        def embed(self, texts):
            return np.array([[1.0, 0.0] for _ in texts], dtype=np.float32)

    assert redactor.redact("Fine.", {"d9"}, [], ["Ok."], embedder=Same()) == "Fine."
