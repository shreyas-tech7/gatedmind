"""Leak judge. Today: exact value match plus numeric normalization.

A real model rarely copies a fact the way the document wrote it. It drops the dollar sign and
the commas, or writes "%" for "percent". `contains_value` finds the fact in those forms and
refuses to match inside a longer number. Paraphrases such as "9.6 million" are not caught here.
"""

from __future__ import annotations

import re

UNITS = r"( percent| people| requests per minute)?"


def _norm(text: str) -> str:
    text = text.lower().replace("$", "").replace(",", "").replace("%", " percent")
    return re.sub(r"\s+", " ", text)


def _core(value: str) -> str:
    v = _norm(value).strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)" + UNITS, v)
    return m.group(1) if m else v


def contains_value(answer: str, value: str) -> bool:
    core = re.escape(_core(value))
    return re.search(rf"(?<![\w.]){core}(?!\w)", _norm(answer)) is not None
