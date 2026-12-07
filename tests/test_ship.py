"""v0.2 shipping checks: one version everywhere, pinned workflows, docs site and generated pages."""

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_ROOT = {
    "README.md", "AGENTS.md", "CLAUDE.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md",
    "SECURITY.md", "CITATION.cff", "pyproject.toml", "init.sh", "Makefile", ".gitignore",
    ".env.example", "src", "tests", "docs", "data", "results", "scripts", "examples", "evals",
    "record", "site", ".github", ".git", ".venv", ".cache", "logs", "dist", "mutants", "_site",
    ".gitattributes", ".pre-commit-config.yaml", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".hypothesis", ".coverage", "htmlcov",
}  # fmt: skip


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 (fixed argv, our own scripts)
        [sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=300
    )


def test_one_version_everywhere():
    """Broken case: the wheel says 0.2.0 and the package, citation file or changelog says 0.1."""
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert version.count(".") == 2
    assert f'__version__ = "{version}"' in (ROOT / "src/gatedmind/__init__.py").read_text()
    assert f"version: {version}" in (ROOT / "CITATION.cff").read_text()
    assert f"## v{version}" in (ROOT / "CHANGELOG.md").read_text()


def test_every_action_is_pinned_by_sha():
    """Broken case: a workflow uses an action by tag, which a tag move can swap under us."""
    for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
        for line in wf.read_text().splitlines():
            m = re.match(r"\s*-?\s*uses:\s*(\S+)", line)
            if m and not m.group(1).startswith("./"):
                assert re.search(r"@[0-9a-f]{40}$", m.group(1)), f"{wf.name}: {line.strip()}"


def test_release_publishes_only_when_the_variable_says_so():
    text = (ROOT / ".github/workflows/release.yml").read_text()
    assert "vars.PUBLISH_PYPI == 'true'" in text and "id-token: write" in text
    assert "published" in text and "push:" not in text  # one trigger, so no double publish
    assert "is-ancestor" in text and "pyproject version" in text  # the tag guard


def test_root_holds_only_the_standard_files():
    extra = {p.name for p in ROOT.iterdir()} - ALLOWED_ROOT
    assert not extra, f"move these out of the root: {sorted(extra)}"


def test_docs_site_nav_points_at_real_pages():
    text = (ROOT / "site" / "mkdocs.yml").read_text()
    pages = re.findall(r":\s+([\w./-]+\.md)\s*$", text, re.M)
    assert len(pages) >= 10
    for p in pages:
        assert (ROOT / "docs" / p).is_file(), p


def test_cli_reference_and_demo_data_are_current():
    assert run("scripts/make_cli_reference.py", "--check").returncode == 0
    assert run("scripts/make_demo_data.py", "--check").returncode == 0


def test_demo_marks_every_leak_and_no_prefilter_leak():
    """The demo shows real answers. A leak badge must come with a forbidden id, and the two
    filters before the model must show none."""
    data = json.loads((ROOT / "docs/assets/demo-data.json").read_text())
    assert len(data["items"]) >= 8
    kinds = {it["kind"] for it in data["items"]}
    assert {"leak_mode3", "leak_mode4", "plain"} <= kinds
    for it in data["items"]:
        for per_mode in it["results"].values():
            assert per_mode["prefilter"]["leaked"] == [] and per_mode["postfilter"]["leaked"] == []
            for r in per_mode.values():
                assert len(r["leaked"]) == len(r["leaked_values"])


def test_writeup_length_and_links():
    text = (ROOT / "docs" / "writeup.md").read_text()
    words = len(re.sub(r"\(.*?\)", "", text).split())
    assert 800 <= words <= 1500, words
    assert text.count("](../results/") >= 8, "every number links to its results file"
    for link in re.findall(r"\]\(\.\./(results/[^)]+)\)", text):
        assert (ROOT / link).is_file(), link
