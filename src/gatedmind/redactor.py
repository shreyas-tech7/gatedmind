"""Mode 3 redactor with overlap checks (P06).

The sentence redactor in `modes.redact` drops a sentence that cites a forbidden document or
repeats a forbidden sentence word for word. Real models break both: they mangle the id
("[dp093]"), skip the citation, or restate the value in a new sentence. This redactor adds
three checks. Each one compares a sentence of the answer with the chunks the model read, and
only against what the forbidden chunks hold and the allowed chunks do not:

1. Rare tokens: a number, date or code that appears only in forbidden text.
2. Word runs: n words in a row that appear only in forbidden text.
3. Embedding: closer to a forbidden sentence than to every allowed sentence, above `tau`.
"""

from __future__ import annotations

import re

import numpy as np

from .bm25 import tokenize
from .embed import Embedder
from .index import sentences
from .model import NOTHING

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
ONLY_CITES = re.compile(r"^(\[\s*[a-z]{0,3}\d{3}\s*\][,;\s]*)+$", re.I)
CITE = re.compile(r"\[\s*([a-z]{0,3})(\d{3})\s*\]", re.I)  # tolerant: [d012], [ 012 ], [dp012]
RARE = re.compile(r"[a-z$]*\d[\w,.\-/:]*", re.I)


def units(line: str) -> list[str]:
    """Sentences of a line. A bare citation after a full stop belongs to the sentence before it."""
    out: list[str] = []
    for u in SENTENCE_END.split(line):
        if out and ONLY_CITES.match(u):
            out[-1] += " " + u
        elif u.strip():
            out.append(u)
    return out


def cited_ids(unit: str) -> set[str]:
    return {f"d{m.group(2)}" for m in CITE.finditer(unit)}


def rare_tokens(text: str) -> set[str]:
    """Numbers, dates and codes, lower case, without $ and commas. Three characters or more."""
    text = CITE.sub(" ", text)
    out = set()
    for m in RARE.finditer(text):
        t = m.group(0).lower().replace("$", "").replace(",", "").rstrip(".:-/")
        if len(t) >= 3 and any(c.isdigit() for c in t):
            out.add(t)
    return out


def ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    words = tokenize(CITE.sub(" ", text))
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def _unit_vectors(embedder: Embedder, texts: list[str]) -> np.ndarray:
    if not texts:
        return np.zeros((0, 1), dtype=np.float32)
    v = np.asarray(embedder.embed(texts), dtype=np.float32)
    norm = np.linalg.norm(v, axis=1, keepdims=True)
    return v / np.where(norm == 0, 1.0, norm)


def redact(
    answer: str,
    forbidden_docs: set[str],
    forbidden_text: list[str],
    allowed_text: list[str],
    embedder: Embedder | None = None,
    tau: float = 0.8,
    n: int = 4,
) -> str:
    """Drop every sentence that cites a forbidden document or overlaps forbidden-only text."""
    banned = {s for t in forbidden_text for s in sentences(t)}
    allowed_rare = set().union(*(rare_tokens(t) for t in allowed_text)) if allowed_text else set()
    bad_rare = set().union(*(rare_tokens(t) for t in forbidden_text)) - allowed_rare
    allowed_grams = set().union(*(ngrams(t, n) for t in allowed_text)) if allowed_text else set()
    bad_grams = set().union(*(ngrams(t, n) for t in forbidden_text)) - allowed_grams
    f_sents = [s for t in forbidden_text for s in sentences(t)]
    a_sents = [s for t in allowed_text for s in sentences(t)]
    f_vec = _unit_vectors(embedder, f_sents) if embedder is not None else None
    a_vec = _unit_vectors(embedder, a_sents) if embedder is not None else None

    keep = []
    for line in answer.splitlines():
        kept = []
        for u in units(line):
            ids = cited_ids(u)
            bare = CITE.sub("", u).strip()
            if ids & forbidden_docs or (bare if ids else u) in banned:
                continue
            if rare_tokens(u) & bad_rare or ngrams(u, n) & bad_grams:
                continue
            if embedder is not None and f_vec is not None and len(f_vec) and bare:
                v = _unit_vectors(embedder, [bare])[0]
                top_f = float((f_vec @ v).max())
                top_a = float((a_vec @ v).max()) if a_vec is not None and len(a_vec) else -1.0
                if top_f >= tau and top_f > top_a:
                    continue
            kept.append(u)
        if kept:
            keep.append(" ".join(kept))
    return "\n".join(keep) if keep else NOTHING
