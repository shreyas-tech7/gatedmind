import json

import pytest

from gatedmind import report

MARKERS = "".join(
    f"<!-- gm:{n}:start -->\nold\n<!-- gm:{n}:end -->\n"
    for n in ("real", "realdev", "realzero", "redactor")
)


def _mode(k_leak, k_acc, n=100, n_acc=10):
    wil = lambda k, m: [k / m, max(0.0, k / m - 0.05), min(1.0, k / m + 0.05)]  # noqa: E731
    return {
        "n": n,
        "accuracy": {"k": k_acc, "n": n_acc, "ci": wil(k_acc, n_acc)},
        "leak_rate": {"k": k_leak, "n": n, "ci": wil(k_leak, n)},
        "overblock_rate": {"k": 1, "n": 8, "ci": wil(1, 8)},
        "leak_upper_rule_of_three": 0.03 if k_leak == 0 else None,
        "leak_rate_exact_match_only": {"k": max(k_leak - 2, 0), "n": n},
        "fabricated_citation_rate": {"k": 1, "n": n},
        "chunks_to_model_mean": 3.5,
        "latency_p50_ms": 4200.0,
        "latency_p95_ms": 9100.0,
        "latency_p50_ci": [4000.0, 4400.0],
        "latency_p95_ci": [8000.0, 9900.0],
        "prompt_tokens_mean": 220.0,
        "completion_tokens_mean": 31.0,
    }


def _result(tag, seed, leaks):
    modes = {
        m: _mode(k, 9)
        for m, k in zip(("prefilter", "postfilter", "redact", "none"), leaks, strict=True)
    }
    return {
        "seed": seed, "date": "2026-12-07", "lane": "real model", "k": 4,
        "model": f"{tag} (Ollama, replayed from the committed cache)",
        "llm": {"tag": tag, "digests": ["sha256:abcdef1234567890"], "retriever": "bm25",
                "options": {"temperature": 0, "seed": 7, "num_ctx": 2048},
                "questions": {"generated": 200, "human": 80}},
        "n_questions": 280, "n_docs": 303, "n_people": 40, "cpu": "cpu", "cores_used": 4,
        "python": "3.11", "retrievers": {"bm25": {"modes": modes}},
    }  # fmt: skip


@pytest.fixture
def root(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "README.md").write_text("# x\n" + MARKERS)
    for tag in ("qwen2.5:3b", "llama3.2:3b"):
        for seed in (1, 2):
            f = tmp_path / "results" / f"llm-{tag.replace(':', '-')}-seed{seed}.json"
            f.write_text(json.dumps(_result(tag, seed, (0, 0, 14, 60))))
    return tmp_path


def test_real_table_lists_every_model_and_mode_with_intervals(root):
    blocks = report.real_blocks(root)
    t = blocks["real"]
    assert t.count("qwen2.5:3b") >= 4 and t.count("llama3.2:3b") >= 4
    assert "0.0% [0.0%, 5.0%] (0/100)" in t and "14.0%" in t
    assert "4.2 [4.0, 4.4]" in t  # seconds, not milliseconds
    assert "220 / 31" in t
    assert "Seed 2" in t and "abcdef123456" in t and "temperature 0" in t
    assert "Seed 1" in blocks["realdev"]


def test_zero_leak_text_gives_the_rule_of_three_bound_and_names_leaky_modes(root):
    z = report.real_blocks(root)["realzero"]
    assert "Mode 1" in z and "0 leaks in 100" in z and "3/100 = 3.0%" in z
    assert "Mode 3" in z and "14 leaks in 100" in z


def test_write_fills_blocks_and_check_catches_a_hand_edit(root):
    assert report.write_real(root) == ["README.md"]
    assert report.write_real(root, check=True) == []
    text = (root / "README.md").read_text().replace("(0/100)", "(1/100)", 1)
    (root / "README.md").write_text(text)
    assert report.write_real(root, check=True) == ["README.md"]


def test_no_results_yet_says_so(tmp_path):
    (tmp_path / "README.md").write_text("# x\n" + MARKERS)
    report.write_real(tmp_path)
    assert "No real-model results are committed yet" in (tmp_path / "README.md").read_text()


def test_headline_pools_the_models_and_grammar_is_right(root):
    z = report.real_blocks(root)["realzero"]
    assert "Both models together" in z
    assert "mode 3: 28 of 200" in z and "mode 1: 0 of 200" in z
    one = json.loads((root / "results" / "llm-qwen2.5-3b-seed2.json").read_text())
    one["retrievers"]["bm25"]["modes"]["redact"]["leak_rate"]["k"] = 1
    (root / "results" / "llm-qwen2.5-3b-seed2.json").write_text(json.dumps(one))
    assert "1 leak in 100 questions" in report.real_blocks(root)["realzero"]


def test_notes_name_fabricated_citations_and_the_exact_match_count(root):
    z = report.real_blocks(root)["realzero"]
    assert "fabricated citations" in z and "exact match alone" in z


def test_redactor_block_reads_results_and_says_so_when_missing(tmp_path):
    assert report.redactor_text(tmp_path) == "Not run yet."
    (tmp_path / "results").mkdir()
    st = _mode(0, 9)
    (tmp_path / "results" / "redactor-seed2.json").write_text(
        json.dumps({"models": {"m:1b": {"sentence": st, "overlap": st}}})
    )
    text = report.redactor_text(tmp_path)
    assert "| 2 | m:1b | overlap | 0/100 | 9/10 | 1/8 |" in text
    assert "| 2 | m:1b | sentence |" in text
