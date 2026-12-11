"""Draw docs/assets/quickstart.gif from the real output of the quickstart commands.

Run from the repo root after ./init.sh:

    uv run --no-project --with pillow python scripts/make_demo_gif.py

The commands run when you run this script. A command that fails stops it.
"""

from __future__ import annotations

import shlex
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
QUESTION = '"What is the Q3 2027 budget for project atlas?"'
OUT = ROOT / "docs/assets/quickstart.gif"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
COLS, ROWS, LINE, PAD = 88, 22, 20, 14
BG, TEXT, PROMPT = (13, 17, 23), (201, 209, 217), (88, 166, 255)


def main() -> None:
    font = ImageFont.truetype(FONT, 14) if Path(FONT).exists() else ImageFont.load_default(14)
    screen: list[tuple[str, tuple[int, int, int]]] = []
    frames, millis = [], []

    def add(text: str, colour: tuple[int, int, int]) -> None:
        for line in text.splitlines() or [""]:
            wrapped = textwrap.wrap(line, COLS, subsequent_indent="  ", drop_whitespace=False)
            screen.extend((part, colour) for part in wrapped or [""])

    def snap(ms: int) -> None:
        img = Image.new("RGB", (770, ROWS * LINE + 2 * PAD), BG)
        draw = ImageDraw.Draw(img)
        for i, (line, colour) in enumerate(screen[-ROWS:]):
            draw.text((PAD, PAD + i * LINE), line, font=font, fill=colour)
        frames.append(img)
        millis.append(ms)

    with tempfile.TemporaryDirectory() as tmp:
        commands = [
            f"ask --as p005 --mode none {QUESTION}",
            f"ask --as p005 --mode prefilter {QUESTION}",
            f"eval --seed 1 --out {tmp}/seed1.json",
        ]
        for command in commands:
            run = subprocess.run(
                [str(ROOT / ".venv/bin/gatedmind"), *shlex.split(command)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=300,
                check=True,
            )
            add(f"$ gatedmind {command}".replace(tmp, "/tmp"), PROMPT)
            snap(1200)
            add(run.stdout.rstrip().replace(tmp, "/tmp"), TEXT)
            add("", TEXT)
            snap(4500)

    frames[0].save(
        OUT, save_all=True, append_images=frames[1:], duration=millis, loop=0, optimize=True
    )
    print(f"wrote {OUT.relative_to(ROOT)}, {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
