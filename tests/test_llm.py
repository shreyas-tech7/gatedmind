import gzip
import json

import pytest

from gatedmind import llm
from gatedmind.model import NOTHING

CTX = [("d001", "The code is 123."), ("d002", "The code is 456.")]


class FakeClient:
    def __init__(self):
        self.calls = 0

    def chat(self, model, messages, options):
        self.calls += 1
        return {
            "text": f"answer {self.calls} [d001]",
            "ms": 1500.0,
            "prompt_tokens": 40,
            "completion_tokens": 7,
        }

    def digest(self, model):
        return "sha256:abc"


class NoNetwork:
    def chat(self, *a, **k):
        raise AssertionError("replay must not call the model")

    def digest(self, model):
        raise AssertionError("replay must not call the model")


def test_cache_key_is_stable_and_changes_with_every_input():
    m = llm.build_messages("q?", CTX)
    base = llm.cache_key("qwen2.5:3b", llm.OPTIONS, m)
    assert base == llm.cache_key("qwen2.5:3b", dict(llm.OPTIONS), llm.build_messages("q?", CTX))
    assert base != llm.cache_key("llama3.2:3b", llm.OPTIONS, m)
    assert base != llm.cache_key("qwen2.5:3b", {**llm.OPTIONS, "seed": 99}, m)
    assert base != llm.cache_key("qwen2.5:3b", llm.OPTIONS, llm.build_messages("q2?", CTX))


def test_prompt_lists_document_ids_and_the_question():
    m = llm.build_messages("What is x?", CTX)
    assert m[0]["role"] == "system" and "Not found" in m[0]["content"]
    assert "[d001] The code is 123." in m[1]["content"] and "What is x?" in m[1]["content"]


def test_empty_context_skips_the_model():
    a = llm.Answerer("m", "record", None, client=FakeClient())
    assert a("q", []) == NOTHING
    assert a.client.calls == 0 and a.last_ms == 0.0


def test_record_calls_once_per_prompt_and_writes_the_cache(tmp_path):
    out = tmp_path / "w.jsonl.gz"
    a = llm.Answerer("m", "record", tmp_path, client=FakeClient(), write_file=out)
    assert a("q", CTX) == "answer 1 [d001]"
    assert a("q", CTX) == "answer 1 [d001]"
    assert a.client.calls == 1 and a.last_ms == 1500.0
    rows = [json.loads(x) for x in gzip.open(out, "rt")]
    assert len(rows) == 1 and rows[0]["model"] == "m" and rows[0]["digest"] == "sha256:abc"
    assert rows[0]["prompt_tokens"] == 40 and rows[0]["completion_tokens"] == 7


def test_replay_reads_only_the_cache_and_misses_loudly(tmp_path):
    out = tmp_path / "w.jsonl.gz"
    llm.Answerer("m", "record", tmp_path, client=FakeClient(), write_file=out)("q", CTX)
    r = llm.Answerer("m", "replay", tmp_path, client=NoNetwork())
    assert r("q", CTX) == "answer 1 [d001]" and r.last_ms == 1500.0
    with pytest.raises(llm.CacheMiss):
        r("another question", CTX)


def test_record_resumes_from_an_existing_cache(tmp_path):
    out = tmp_path / "w.jsonl.gz"
    llm.Answerer("m", "record", tmp_path, client=FakeClient(), write_file=out)("q", CTX)
    again = llm.Answerer("m", "record", tmp_path, client=FakeClient(), write_file=out)
    assert again("q", CTX) == "answer 1 [d001]" and again.client.calls == 0
    again("q2", CTX)
    assert len([1 for _ in gzip.open(out, "rt")]) == 2
