"""Record a real replay run as an animated terminal SVG for the README.

It runs real gatedmind commands (offline, from the committed model answers), writes an
asciicast v2 file with typing delays, and renders it with svg-term-cli (needs Node and
network for `npx`). The output text is whatever the commands print, so the recording cannot
drift from the tool. `--cast-only` stops after the .cast file.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAST = ROOT / "docs" / "assets" / "demo.cast"
SVG = ROOT / "docs" / "assets" / "demo.svg"
Q = "What is the Q3 2027 budget for project atlas?"
STEPS = [
    ("# the same question, asked by an intern, with no enforcement and with a pre-filter", None),
    (f'gatedmind ask --as p005 --mode none "{Q}"', ["ask", "--as", "p005", "--mode", "none", Q]),
    (f'gatedmind ask --as p005 --mode prefilter "{Q}"', ["ask", "--as", "p005", "--mode", "prefilter", Q]),
    ("# 40 held-out questions, answers of a real model replayed from the committed cache",
     None),
    (
        "gatedmind eval --seed 2 --final --llm replay:llama3.2:3b --every 7 --out /tmp/replay.json",
        ["eval", "--seed", "2", "--final", "--llm", "replay:llama3.2:3b", "--every", "7",
         "--out", "/tmp/replay.json"],  # noqa: S108 (a scratch output of the demo run)
    ),
]  # fmt: skip


def run(args: list[str]) -> str:
    exe = ROOT / ".venv" / "bin" / "gatedmind"
    r = subprocess.run(  # noqa: S603 (our own binary, fixed argv)
        [str(exe), *args], cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    if r.returncode != 0:
        raise SystemExit(f"command failed: {args}\n{r.stderr}")
    return r.stdout


def cast() -> str:
    events: list[list[object]] = []
    t = 0.5
    prompt = "\x1b[32m$\x1b[0m "
    for shown, args in STEPS:
        if args is None:
            events.append([round(t, 3), "o", f"\x1b[90m{shown}\x1b[0m\r\n"])
            t += 0.9
            continue
        events.append([round(t, 3), "o", prompt])
        for ch in shown:
            t += 0.025
            events.append([round(t, 3), "o", ch])
        t += 0.4
        events.append([round(t, 3), "o", "\r\n"])
        for line in run(args).splitlines():
            t += 0.12
            line = line if len(line) <= 108 else line[:105] + "..."
            events.append([round(t, 3), "o", line + "\r\n"])
        t += 1.4
    header = {"version": 2, "width": 120, "height": 24, "timestamp": 1_780_000_000,
              "env": {"SHELL": "/bin/bash", "TERM": "xterm-256color"}}  # fmt: skip
    return "\n".join([json.dumps(header)] + [json.dumps(e) for e in events]) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast-only", action="store_true")
    args = ap.parse_args()
    CAST.parent.mkdir(parents=True, exist_ok=True)
    CAST.write_text(cast())
    print("wrote", CAST.relative_to(ROOT))
    if args.cast_only:
        return 0
    if not shutil.which("npx"):
        print("npx not found: install Node to render the SVG", file=sys.stderr)
        return 1
    subprocess.run(  # noqa: S603, S607 (pinned version, fixed argv)
        ["npx", "--yes", "svg-term-cli@2.1.1",  # noqa: S607 (npx from PATH) "--in", str(CAST), "--out", str(SVG),
         "--window", "--width", "110", "--height", "20", "--no-cursor"],
        check=True, timeout=300,
    )  # fmt: skip
    print("wrote", SVG.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
