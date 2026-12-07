"""Write results/quality.json: tests, coverage, type check and mutation score of this checkout.

The v0.1 column is the baseline measured at the start of v2 (docs/build/v2/BASELINE.md). The v0.2
column is measured here. Mutation numbers come from an earlier `mutmut run` (the `mutants/`
folder), scored on the named targets only: the access resolver, the mode 3 overlap redactor and
the sentence redactor `modes.redact`. Run it after `mutmut run`, then `gatedmind readme`. The README check test needs an existing
quality.json, so the first run needs a provisional one.
"""

import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "quality.json"
V01 = {
    "tests": 74,
    "coverage_percent": 88,
    "mypy_errors": 77,
    "mutation": None,
    "source": "docs/build/v2/BASELINE.md",
}
TARGETS = ("gatedmind.access.", "gatedmind.redactor.", "gatedmind.modes.x_redact__")


def sh(*cmd: str) -> str:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)  # noqa: S603
    return r.stdout + r.stderr


def mutation() -> dict[str, object] | None:
    metas = sorted((ROOT / "mutants" / "src" / "gatedmind").glob("*.meta"))
    if not metas:
        return None
    killed = survived = 0
    for m in metas:
        for key, code in json.loads(m.read_text())["exit_code_by_key"].items():
            if not key.startswith(TARGETS):
                continue
            if code is None:
                continue
            survived += code == 0
            killed += code != 0
    total = killed + survived
    return {
        "killed": killed,
        "survived": survived,
        "score_percent": round(100 * killed / total, 1) if total else None,
        "scope": "access.py, redactor.py and modes.redact",
        "tool": "mutmut 3",
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        cov = Path(tmp) / "cov.json"
        out = sh(
            sys.executable,
            "-m",
            "pytest",
            "--cov",
            f"--cov-report=json:{cov}",
            "--cov-fail-under=0",
        )
        m = re.search(r"(\d+) passed", out)
        if not m or re.search(r"\d+ failed", out):
            raise SystemExit("tests did not pass:\n" + out[-2000:])
        tests = int(m.group(1))
        coverage = round(json.loads(cov.read_text())["totals"]["percent_covered"])
    mypy = sh(sys.executable, "-m", "mypy")
    e = re.search(r"Found (\d+) errors?", mypy)
    result = {
        "measured": date.today().isoformat(),
        "v0.1": V01,
        "v0.2": {
            "tests": tests,
            "coverage_percent": coverage,
            "mypy_errors": int(e.group(1)) if e else 0,
            "mutation": mutation(),
        },
    }
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print("wrote", OUT.relative_to(ROOT), json.dumps(result["v0.2"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
