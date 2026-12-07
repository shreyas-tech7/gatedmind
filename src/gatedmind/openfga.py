"""OpenFGA backend for the access rules (P08, S02).

`export` turns the synthetic org into an OpenFGA authorization model plus relationship tuples.
`compare` asks a running OpenFGA server whether each person may read each document and checks
its answer against the built-in resolver, `org.can_read`. The server is code this repo did not
write, so agreement is an outside check of the built-in rules.

Principals such as `dept:engineering` become groups whose members are the people they name.
A document with its own rules lists them. A document with none points at its folder, and the
folder lists the rules, so OpenFGA itself does the "own rules, else the folder's" step.
"""

from __future__ import annotations

import json
import re
import urllib.request
from typing import Any, Protocol

from .org import principals

MODEL: dict[str, Any] = {
    "schema_version": "1.1",
    "type_definitions": [
        {"type": "user"},
        {
            "type": "principal",
            "relations": {"member": {"this": {}}},
            "metadata": {
                "relations": {"member": {"directly_related_user_types": [{"type": "user"}]}}
            },
        },
        {
            "type": "folder",
            "relations": {"viewer": {"this": {}}},
            "metadata": {
                "relations": {
                    "viewer": {
                        "directly_related_user_types": [{"type": "principal", "relation": "member"}]
                    }
                }
            },
        },
        {
            "type": "document",
            "relations": {
                "parent": {"this": {}},
                "viewer": {"this": {}},
                "can_view": {
                    "union": {
                        "child": [
                            {"computedUserset": {"relation": "viewer"}},
                            {
                                "tupleToUserset": {
                                    "tupleset": {"relation": "parent"},
                                    "computedUserset": {"relation": "viewer"},
                                }
                            },
                        ]
                    }
                },
            },
            "metadata": {
                "relations": {
                    "parent": {"directly_related_user_types": [{"type": "folder"}]},
                    "viewer": {
                        "directly_related_user_types": [{"type": "principal", "relation": "member"}]
                    },
                    "can_view": {"directly_related_user_types": []},
                }
            },
        },
    ],
}


class _Checker(Protocol):
    def check(self, user: str, relation: str, obj: str) -> bool: ...


def oid(name: str) -> str:
    """An OpenFGA object id for a principal or folder name. `dept:a/b` becomes `dept_a_b`."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


def export(org: dict[str, Any]) -> dict[str, Any]:
    """The model and the tuples for `org`."""
    tuples: list[dict[str, str]] = []

    def add(user: str, relation: str, obj: str) -> None:
        tuples.append({"user": user, "relation": relation, "object": obj})

    for person in org["people"]:
        for p in sorted(principals(person)):
            add(f"user:{person['id']}", "member", f"principal:{oid(p)}")
    folders_used: set[str] = set()
    for doc in org["docs"]:
        if doc["grants"]:
            for g in doc["grants"]:
                add(f"principal:{oid(g)}#member", "viewer", f"document:{doc['id']}")
        else:
            folders_used.add(doc["folder"])
            add(f"folder:{oid(doc['folder'])}", "parent", f"document:{doc['id']}")
    for folder in sorted(folders_used):
        for g in org["folders"][folder]:
            add(f"principal:{oid(g)}#member", "viewer", f"folder:{oid(folder)}")
    return {"model": MODEL, "tuples": tuples}


class Client:
    """A small client for the OpenFGA HTTP API."""

    def __init__(self, base: str = "http://127.0.0.1:8080", timeout: float = 30.0):
        self.base, self.timeout = base.rstrip("/"), timeout
        self.store = self.model_id = ""

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(  # noqa: S310 (local host)
            self.base + path, json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310 (local host)
            out: dict[str, Any] = json.loads(r.read() or b"{}")
            return out

    def load(self, exported: dict[str, Any], name: str = "gatedmind") -> None:
        self.store = self._post("/stores", {"name": name})["id"]
        self.model_id = self._post(f"/stores/{self.store}/authorization-models", exported["model"])[
            "authorization_model_id"
        ]
        tuples = exported["tuples"]
        for i in range(0, len(tuples), 100):  # OpenFGA writes at most 100 tuples per call
            self._post(
                f"/stores/{self.store}/write",
                {
                    "writes": {"tuple_keys": tuples[i : i + 100]},
                    "authorization_model_id": self.model_id,
                },
            )

    def list_documents(self, person_id: str) -> set[str]:
        """Ids of the documents OpenFGA says this person may view."""
        out = self._post(
            f"/stores/{self.store}/list-objects",
            {
                "user": f"user:{person_id}",
                "relation": "can_view",
                "type": "document",
                "authorization_model_id": self.model_id,
            },
        )
        return {o.split(":", 1)[1] for o in out["objects"]}

    def check(self, user: str, relation: str, obj: str) -> bool:
        out = self._post(
            f"/stores/{self.store}/check",
            {
                "tuple_key": {"user": user, "relation": relation, "object": obj},
                "authorization_model_id": self.model_id,
            },
        )
        return bool(out["allowed"])


def compare(org: dict[str, Any], client: _Checker) -> dict[str, Any]:
    """Ask `client` about every person and document and compare with `org.can_read`."""
    from .org import can_read

    disagreements: list[dict[str, Any]] = []
    pairs = allowed = 0
    for person in org["people"]:
        for doc in org["docs"]:
            theirs = client.check(f"user:{person['id']}", "can_view", f"document:{doc['id']}")
            mine = can_read(person, doc, org["folders"])
            pairs += 1
            allowed += mine
            if theirs != mine:
                disagreements.append(
                    {"person": person["id"], "doc": doc["id"], "openfga": theirs, "builtin": mine}
                )
    return {"pairs": pairs, "allowed": allowed, "disagreements": disagreements}
