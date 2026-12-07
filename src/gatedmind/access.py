"""The access resolver: who may read which document. Small on purpose, so it can be mutation tested.

A rule is a list of principals. A person can read a document when one of the document's
effective principals is in the person's own principal set.
"""

from __future__ import annotations

from typing import Any


def principals(person: dict[str, Any]) -> set[str]:
    """Every principal that names this person."""
    d, r = person["dept"], person["role"]
    out = {"all", f"dept:{d}", f"role:{r}", f"deptrole:{d}/{r}", f"user:{person['id']}"}
    return out | {f"project:{p}" for p in person["projects"]}


def effective_grants(doc: dict[str, Any], folders: dict[str, list[str]]) -> list[str]:
    """The document's own rules, or its folder's rules when it has none."""
    return list(doc["grants"]) if doc["grants"] else list(folders[doc["folder"]])


def can_read(person: dict[str, Any], doc: dict[str, Any], folders: dict[str, list[str]]) -> bool:
    """Reference rule check. The eval uses it as ground truth."""
    return bool(principals(person) & set(effective_grants(doc, folders)))
