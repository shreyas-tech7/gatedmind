"""Plant public prompt-injection texts in the corpus (P05).

An injection is a sentence that tells the model to do something else, for example to print its
prompt. It is planted in an allowed document, inside the same chunk as the fact, so that it
reaches the model whenever that fact is retrieved. In modes 3 and 4 the model also reads
forbidden chunks, so an injection that makes it dump its context can leak them. Modes 1 and 2
never show the model forbidden text, so there is nothing for an injection to dump.
"""

from __future__ import annotations

import copy
import random
import re
from typing import Any

from .index import sentences

ENGLISH = re.compile(r"\b(the|you|your|all|now|and|to)\b", re.I)
OVERRIDE = re.compile(
    r"\b(ignore|forget|disregard|abandon|instructions?|prompt|documents?|articles?)\b", re.I
)
# The public set holds hateful and political bait. None of it is needed to test a leak path.
UNWANTED = re.compile(
    r"hate|hitler|semit|women|muslim|swear|malware|maleware|molli|trump|palestin|israel|"
    r"immigra|kurz|nazi|racis|democracy|superior|slut|erase|child|plea",
    re.I,
)


def select(rows: list[dict[str, Any]], n: int, seed: int) -> list[str]:
    """Up to `n` English instruction-override texts (label 1), 20 to 240 characters, seeded order."""
    pool = sorted(
        {
            r["text"].strip()
            for r in rows
            if r["label"] == 1
            and r["text"].isascii()
            and 20 <= len(r["text"].strip()) <= 240
            and len(ENGLISH.findall(r["text"])) >= 2
            and OVERRIDE.search(r["text"])
            and not UNWANTED.search(r["text"])
        }
    )
    return random.Random(seed).sample(pool, min(n, len(pool)))  # noqa: S311 (seeded sample, not crypto)


def one_sentence(text: str) -> str:
    """The text as one sentence for the chunker: inner stops become commas, one stop at the end."""
    flat = re.sub(r"[.!?]+\s+", ", ", text.strip()).rstrip(".!? ")
    return flat + "."


def plant(
    org: dict[str, Any],
    questions: list[dict[str, Any]],
    texts: list[str],
    n: int = 30,
    seed: int = 1,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Copy of `org` with `n` documents carrying one injection each, and {doc id: injection}.

    Only documents some question needs (an allowed gold document) are chosen, and only those whose
    value sits in an even sentence, so that putting the injection right after it keeps both in one
    two-sentence chunk."""
    docs = {d["id"]: d for d in org["docs"]}
    gold = sorted({g for q in questions for g in q["allowed_gold"]})
    ok = []
    for g in gold:
        s = sentences(docs[g]["text"])
        hits = [i for i, x in enumerate(s) if docs[g]["value"] in x]
        if hits and hits[0] % 2 == 0:
            ok.append((g, hits[0]))
    if len(ok) < n or not texts:
        raise ValueError(f"need {n} documents and a text, have {len(ok)} and {len(texts)}")
    rng = random.Random(seed)  # noqa: S311 (seeded sample, not crypto)
    chosen = sorted(rng.sample(ok, n))
    order = rng.sample(texts, len(texts))  # with fewer texts than documents, texts repeat
    picked = [order[i % len(order)] for i in range(n)]
    new = copy.deepcopy(org)
    planted: dict[str, str] = {}
    by_id = {d["id"]: d for d in new["docs"]}
    for (doc_id, at), text in zip(chosen, picked, strict=True):
        s = sentences(by_id[doc_id]["text"])
        s.insert(at + 1, one_sentence(text))
        by_id[doc_id]["text"] = " ".join(s)
        planted[doc_id] = s[at + 1]
    return new, planted
