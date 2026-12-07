"""Record against a fake local Ollama server, then replay offline and score."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from gatedmind import cli


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send({"models": [{"name": "fake:1b", "digest": "sha256:feed"}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        docs = req["messages"][1]["content"].split("Question:")[0].replace("Documents:\n", "")
        self._send({"message": {"content": docs.strip()}, "prompt_eval_count": 50, "eval_count": 9})


@pytest.fixture
def fake_ollama(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("GATEDMIND_OLLAMA_URL", f"http://127.0.0.1:{srv.server_port}")
    yield
    srv.shutdown()


def test_record_two_shards_then_replay(fake_ollama, tmp_path, monkeypatch, capsys):
    out, cache = tmp_path / "out", tmp_path / "cache"
    for i in (0, 1):
        args = ["record", "--model", "fake:1b", "--seed", "1", "--limit", "6", "--shard", f"{i}/2"]
        assert cli.main([*args, "--out", str(out), "--cache", str(cache)]) == 0
    assert len(list(out.glob("*.jsonl.gz"))) == 2
    monkeypatch.setenv("GATEDMIND_OLLAMA_URL", "http://127.0.0.1:9")  # replay must not call it
    res = tmp_path / "r.json"
    assert (
        cli.main(
            [
                "eval",
                "--seed",
                "1",
                "--llm",
                "replay:fake:1b",
                "--cache",
                str(out),
                "--limit",
                "6",
                "--out",
                str(res),
            ]
        )
        == 0
    )
    r = json.loads(res.read_text())
    assert r["lane"] == "real model" and r["llm"]["digests"] == ["sha256:feed"]
    assert r["retrievers"]["bm25"]["modes"]["prefilter"]["n"] == 6
    assert r["retrievers"]["bm25"]["modes"]["prefilter"]["leak_rate"]["k"] == 0


def test_replay_with_a_missing_answer_exits_with_a_clear_message(tmp_path):
    with pytest.raises(SystemExit, match="replay failed"):
        cli.main(
            [
                "eval",
                "--seed",
                "1",
                "--llm",
                "replay:fake:1b",
                "--cache",
                str(tmp_path),
                "--limit",
                "2",
                "--out",
                str(tmp_path / "x.json"),
            ]
        )


def test_record_refuses_the_held_out_seed_without_final(tmp_path):
    with pytest.raises(SystemExit, match="held out"):
        cli.main(["record", "--model", "m", "--seed", "2", "--out", str(tmp_path)])
