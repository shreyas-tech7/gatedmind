"""Write docs/cli.md from the argparse help of every gatedmind command. `--check` fails if stale."""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gatedmind.cli import build_parser  # noqa: E402

OUT = ROOT / "docs" / "cli.md"


def render() -> str:
    parser = build_parser()
    parser.prog = "gatedmind"
    sub = next(a for a in parser._actions if a.choices and hasattr(a, "_choices_actions"))  # noqa: SLF001
    helps = {a.dest: a.help for a in sub._choices_actions}  # noqa: SLF001
    out = [
        "# CLI reference",
        "",
        "Written by `scripts/make_cli_reference.py` from the argparse help.",
        "",
    ]
    for name, p in sub.choices.items():
        p.prog = f"gatedmind {name}"
        out += [
            f"## `gatedmind {name}`",
            "",
            helps.get(name) or "",
            "",
            "```text",
            p.format_help().rstrip(),
            "```",
            "",
        ]
    return "\n".join(out).rstrip() + "\n"


def shape(text: str) -> dict[str, set[str]]:
    """Command names and their option flags. argparse wraps and words its help differently
    between Python versions, so the check compares this and not the raw text."""
    out: dict[str, set[str]] = {}
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        name = block.splitlines()[0]
        out[name] = set(re.findall(r"--[a-z][a-z0-9-]*", block))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    new = render()
    old = OUT.read_text() if OUT.exists() else ""
    if args.check:
        if shape(old) != shape(new):
            print("docs/cli.md is out of date: run scripts/make_cli_reference.py")
            return 1
        return 0
    OUT.write_text(new)
    print("wrote docs/cli.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
