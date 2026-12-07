import json

import pytest
from helpers import seed1

from gatedmind import cli, evaluate, llm


class Echo:
    """A stand-in model that copies its context, so mode 4 leaks and mode 1 does not."""

    last_ms = 10.0
    last_meta = {"prompt_tokens": 100, "completion_tokens": 20}

    def __call__(self, question, contexts):
        return (
            "\n".join(f"[{d}] {t}" for d, t in contexts)
            or "I found nothing you are allowed to read about this."
        )


def test_shards_cover_every_question_exactly_once():
    items = list(range(23))
    parts = [cli.shard(items, f"{i}/5") for i in range(5)]
    assert sorted(x for p in parts for x in p) == items


def test_bad_shard_spec_is_rejected():
    with pytest.raises(SystemExit):
        cli.shard([1, 2], "5/5")


def test_run_with_another_answerer_scores_and_counts_tokens(seed1_index):
    org, qs = seed1()
    out = evaluate.run(org, qs[:8], seed1_index, "bm25", answer=Echo())
    assert out["modes"]["prefilter"]["leak_rate"]["k"] == 0
    assert out["modes"]["none"]["n"] == 8
    assert out["modes"]["prefilter"]["completion_tokens_mean"] == 20


def test_record_then_replay_gives_identical_numbers(seed1_index, tmp_path):
    org, qs = seed1()
    qs = qs[:6]

    class Client:
        def chat(self, model, messages, options):
            text = messages[1]["content"].split("Question:")[0]
            return {"text": text, "ms": 50.0, "prompt_tokens": 9, "completion_tokens": 3}

        def digest(self, model):
            return "sha256:test"

    rec = llm.Answerer("m", "record", None, client=Client(), write_file=tmp_path / "a.jsonl.gz")
    first = evaluate.run(org, qs, seed1_index, "bm25", answer=rec)
    rep = llm.Answerer("m", "replay", tmp_path)
    second = evaluate.run(org, qs, seed1_index, "bm25", answer=rep)
    for m in first["modes"]:
        a, b = first["modes"][m], second["modes"][m]
        assert a["leak_rate"] == b["leak_rate"] and a["accuracy"] == b["accuracy"]
        assert b["latency_p50_ms"] >= 0
    json.dumps(second)


def test_pick_takes_every_nth_then_limits():
    items = list(range(20))
    assert cli.pick(items, None, None) == items
    assert cli.pick(items, None, 5) == [0, 5, 10, 15]
    assert cli.pick(items, 2, 5) == [0, 5]
