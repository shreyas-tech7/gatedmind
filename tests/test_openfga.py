"""P08 and S02. Export the access rules to OpenFGA and compare its answers with the built-in resolver."""

import json

from helpers import seed1

from gatedmind import openfga
from gatedmind.org import can_read, principals


def test_model_is_a_valid_schema_1_1_document():
    m = openfga.MODEL
    assert m["schema_version"] == "1.1"
    types = {t["type"]: t for t in m["type_definitions"]}
    assert set(types) == {"user", "principal", "folder", "document"}
    assert "can_view" in types["document"]["relations"]
    json.dumps(m)  # serializable


def test_ids_are_safe_and_do_not_collide():
    org, _ = seed1()
    ps = {g for d in org["docs"] for g in d["grants"]} | {
        g for f in org["folders"].values() for g in f
    }
    ids = {openfga.oid(p) for p in ps}
    assert len(ids) == len(ps)
    assert all(i.replace("_", "").replace("-", "").isalnum() for i in ids)


def test_export_gives_each_person_their_principals_and_each_document_its_rules():
    org, _ = seed1()
    tuples = openfga.export(org)["tuples"]
    person = org["people"][0]
    members = {t["object"] for t in tuples if t["user"] == f"user:{person['id']}"}
    assert members == {f"principal:{openfga.oid(p)}" for p in principals(person)}
    own = next(d for d in org["docs"] if d["grants"])
    rules = {
        t["user"]
        for t in tuples
        if t["object"] == f"document:{own['id']}" and t["relation"] == "viewer"
    }
    assert rules == {f"principal:{openfga.oid(g)}#member" for g in own["grants"]}
    assert not any(
        t["object"] == f"document:{own['id']}" and t["relation"] == "parent" for t in tuples
    )


def test_a_document_without_rules_points_at_its_folder_instead():
    """Broken case: copying the folder rules onto the document would hide a broken parent edge."""
    org, _ = seed1()
    d = next(d for d in org["docs"] if not d["grants"])
    tuples = openfga.export(org)["tuples"]
    mine = [t for t in tuples if t["object"] == f"document:{d['id']}"]
    assert mine == [
        {
            "user": f"folder:{openfga.oid(d['folder'])}",
            "relation": "parent",
            "object": f"document:{d['id']}",
        }
    ]
    assert any(
        t["object"] == f"folder:{openfga.oid(d['folder'])}" and t["relation"] == "viewer"
        for t in tuples
    )


class Agreeing:
    def __init__(self, org, flip=None):
        self.people = {p["id"]: p for p in org["people"]}
        self.docs = {d["id"]: d for d in org["docs"]}
        self.folders, self.flip = org["folders"], flip

    def check(self, user, relation, obj):
        p, d = self.people[user.split(":")[1]], self.docs[obj.split(":")[1]]
        ans = can_read(p, d, self.folders)
        return (not ans) if (user, obj) == self.flip else ans


def test_compare_counts_every_pair_and_names_each_disagreement():
    org, _ = seed1()
    ok = openfga.compare(org, Agreeing(org))
    assert ok["pairs"] == len(org["people"]) * len(org["docs"]) and ok["disagreements"] == []
    flip = ("user:p001", "document:d001")
    bad = openfga.compare(org, Agreeing(org, flip))
    [one] = bad["disagreements"]
    assert (one["person"], one["doc"]) == ("p001", "d001") and one["openfga"] != one["builtin"]
