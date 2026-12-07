"""The four enforcement modes.

1 prefilter:  apply the access rules inside the retrieval query. The model sees allowed text only.
2 postfilter: retrieve first, then drop forbidden chunks before the model sees anything.
3 redact:     the model sees everything. Forbidden text is removed from the answer afterwards.
4 none:       the control. No enforcement at all.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from . import model
from . import redactor as overlap
from .embed import Embedder
from .index import Index, sentences
from .redactor import ONLY_CITES, SENTENCE_END, units  # noqa: F401  (kept for older imports)

# A model: (question, [(doc id, chunk text), ...] best first) -> answer text.
Answerer = Callable[[str, list[tuple[str, str]]], str]
MODES = ["prefilter", "postfilter", "redact", "none"]
NUMBER = {"prefilter": 1, "postfilter": 2, "redact": 3, "none": 4}


@dataclass
class Result:
    answer: str
    cited: list[str]
    context_rows: list[int]
    denied_chunks: int
    latency_ms: float
    meta: dict[str, Any] = field(default_factory=dict)
    context_docs: list[str] | None = None  # document ids the model saw. None means unknown


def redact(answer: str, forbidden_docs: set[str], forbidden_text: list[str]) -> str:
    """Drop sentences that cite a forbidden document or quote a forbidden sentence word for word."""
    banned = {s for t in forbidden_text for s in sentences(t)}
    keep = []
    for line in answer.splitlines():
        kept = []
        for u in units(line):
            ids = model.cited(u)
            if any(i in forbidden_docs for i in ids):
                continue
            if (model.CITE.sub("", u).strip() if ids else u) in banned:
                continue
            kept.append(u)
        if kept:
            keep.append(" ".join(kept))
    return "\n".join(keep) if keep else model.NOTHING


def run(
    index: Index,
    identity: str,
    query: str,
    mode: str,
    k: int = 4,
    retriever: str = "bm25",
    answer: Answerer = model.answer,
    redactor: str = "sentence",
    tau: float = 0.8,
    embedder: Embedder | None = None,
) -> Result:
    """`answer` is the scripted model by default. A real model sets `last_ms` on itself,
    and that latency replaces the wall time of the call (so replay reports the recorded one)."""
    start = time.perf_counter()
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    if redactor not in ("sentence", "overlap"):
        raise ValueError(f"unknown redactor {redactor!r}")
    index.principals(identity)  # unknown identity raises KeyError in every mode
    if mode == "prefilter":
        rows = index.allowed_rows(identity)
        hits = index.search(query, k, rows=rows, retriever=retriever)
        denied = len(index.texts) - len(rows)
        forbidden: list[int] = []
    else:
        hits = index.search(query, k, retriever=retriever)
        forbidden = []
        if mode != "none":
            allowed = set(index.allowed_rows(identity).tolist())
            forbidden = [h for h in hits if h not in allowed]
        denied = len(forbidden)
        if mode == "postfilter":
            hits = [h for h in hits if h not in forbidden]
    ctx = [(index.doc_ids[h], index.texts[h]) for h in hits]
    t_call = time.perf_counter()
    text = answer(query, ctx)
    call_ms = (time.perf_counter() - t_call) * 1000
    model_ms = getattr(answer, "last_ms", None)
    if mode == "redact" and forbidden:
        bad_docs = {index.doc_ids[h] for h in forbidden}
        bad_text = [index.texts[h] for h in forbidden]
        if redactor == "overlap":
            ok_text = [index.texts[h] for h in hits if h not in forbidden]
            text = overlap.redact(text, bad_docs, bad_text, ok_text, embedder, tau)
        else:
            text = redact(text, bad_docs, bad_text)
    ms = (time.perf_counter() - start) * 1000
    if model_ms is not None:
        ms += model_ms - call_ms
    meta = dict(getattr(answer, "last_meta", None) or {})
    context = [index.doc_ids[h] for h in hits]
    return Result(text, model.cited(text), hits, denied, ms, meta, context)
