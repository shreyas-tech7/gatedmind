from gatedmind import model


def test_quotes_with_citations_and_paraphrases_facts():
    ctx = [
        ("d001", "The atlas budget is $5. Owner is Ava."),
        ("d002", "Please keep this up to date."),
    ]
    out = model.answer("what is the atlas budget", ctx)
    lines = out.splitlines()
    assert lines[0] == "[d001] The atlas budget is $5."
    assert lines[-1] == "Summary: atlas budget: $5"
    assert model.cited(out) == ["d001", "d002"]


def test_nothing_without_context():
    assert model.answer("anything", []) == model.NOTHING
    assert model.cited(model.NOTHING) == []


def test_cited_reads_the_forms_real_models_write():
    from gatedmind.model import cited

    assert cited("a [d012], b [ d034 ] and [056]. Also [d012]") == ["d012", "d034", "d056"]
    assert cited("a number [12] or [dx] is not a citation") == []
