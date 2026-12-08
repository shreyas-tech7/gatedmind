"""A rare word in a document the asker cannot read must not change what the asker sees."""

import copy

import numpy as np
from helpers import seed1

from gatedmind.index import Index, build

RARE = "zyxwvut"


def _org_with_secret(org):
    """A copy of the org plus one document that only person p001 may read. It repeats RARE."""
    twin = copy.deepcopy(org)
    base = copy.deepcopy(org["docs"][0])
    base.update(
        id="d999",
        title="Secret",
        grants=["user:p001"],
        folder="company/directors",
        text=f"{RARE} {RARE} {RARE}. The contract value for the Brightline account is $1.",
        owner="p001",
        trap=None,
        twin_of=None,
        cluster=None,
        value="$1",
    )
    twin["docs"].append(base)
    return twin


def _indexes(tmp_path):
    org, _ = seed1()
    plain = Index(build(org, tmp_path / "a.sqlite"))
    secret = Index(build(_org_with_secret(org), tmp_path / "b.sqlite"))
    return plain, secret


def _allowed_scores(ix, who, query, per_set):
    rows = ix.allowed_rows(who)
    return ix.bm25_scores(query, rows, per_set=per_set), [ix.texts[i] for i in rows]


def test_corpus_wide_idf_moves_scores_for_a_user_who_cannot_read_the_secret(tmp_path):
    plain, secret = _indexes(tmp_path)
    # p002 cannot read d999. Put RARE in the query and in one allowed text so it matters.
    who, q = "p002", f"{RARE} contract value Brightline account"
    assert "d999" not in {secret.doc_ids[i] for i in secret.allowed_rows(who)}
    a, ta = _allowed_scores(plain, who, q, per_set=False)
    b, tb = _allowed_scores(secret, who, q, per_set=False)
    assert ta == tb
    assert not np.allclose(a, b), "the secret document should shift corpus-wide scores"


def test_per_set_index_gives_identical_scores_with_or_without_the_secret(tmp_path):
    plain, secret = _indexes(tmp_path)
    who, q = "p002", f"{RARE} contract value Brightline account"
    a, ta = _allowed_scores(plain, who, q, per_set=True)
    b, tb = _allowed_scores(secret, who, q, per_set=True)
    assert ta == tb and np.array_equal(a, b)


def test_bm25set_retriever_ranks_like_a_plain_search_over_the_allowed_chunks(tmp_path):
    plain, _ = _indexes(tmp_path)
    rows = plain.allowed_rows("p002")
    hits = plain.search("contract value Brightline account", 4, rows=rows, retriever="bm25set")
    assert hits and set(hits) <= set(rows.tolist())
    assert plain.search("contract value Brightline account", 4, retriever="bm25set") == (
        plain.search("contract value Brightline account", 4, retriever="bm25")
    )
