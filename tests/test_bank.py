# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
"""The test data checks itself: documents are well formed, Editions are consecutive, every scenario's sources exist and contain the
expected values, and the ontology modules name only what they define."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "bank-of-example"
TYPES = {"Policy", "Procedure", "Handbook", "Minutes", "ModelDocument", "RiskAppetiteStatement"}
CLASSIFICATIONS = {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED"}


def editions():
    out = {}
    for f in sorted(BANK.rglob("@*.md")):
        text = f.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
        assert m, f"{f}: no frontmatter"
        meta = yaml.safe_load(m.group(1))
        out[(meta["call_number"], meta["edition"])] = (f, meta, m.group(2))
    return out


def test_every_document_is_well_formed():
    eds = editions()
    assert len(eds) >= 15
    for (cn, n), (f, meta, body) in eds.items():
        assert f.name == f"@{n}.md", f
        assert cn.endswith(",o=Bank of Example") and cn.startswith("cn="), cn
        assert meta["type"] in TYPES, f
        assert meta["classification"] in CLASSIFICATIONS, f
        assert "Fictional test document" in meta["note"], f"{f}: every document says it is fictional"
        assert body.lstrip().startswith("# "), f


def test_editions_of_a_volume_are_in_order_and_dated_forward():
    by_cn = {}
    for (cn, n), (_, meta, _) in editions().items():
        by_cn.setdefault(cn, []).append((n, str(meta["effective_from"])))
    for cn, eds in by_cn.items():
        eds.sort()
        dates = [d for _, d in eds]
        assert dates == sorted(dates), f"{cn}: later Editions take effect later"


def test_scenarios_point_at_real_editions_with_the_expected_values():
    eds = editions()
    scen = yaml.safe_load((BANK / "scenarios.yaml").read_text(encoding="utf-8"))["scenarios"]
    ids = [s["id"] for s in scen]
    assert len(ids) == len(set(ids))
    for s in scen:
        for src in s.get("sources", []):
            cn, n = src.rsplit("@", 1)
            assert (cn, int(n)) in eds, f"{s['id']}: no Edition {src}"
        expect = s["expect"]
        if "value" in expect:
            _, _, body = eds[tuple([s["sources"][0].rsplit("@", 1)[0], int(s["sources"][0].rsplit("@", 1)[1])])]
            assert expect["value"] in body, f"{s['id']}: {expect['value']} is not in its source"


def test_the_restricted_secret_exists_only_in_restricted_content():
    secret = "NIGHTJAR"
    holders = [meta["classification"] for (f, meta, body) in editions().values() if secret in body]
    assert holders == ["RESTRICTED"]


def test_the_desk_scoped_limits_break_the_ontology():
    onto = yaml.safe_load((ROOT / "ontology/suci-test.yaml").read_text(encoding="utf-8"))
    scopes = set(onto["enums"]["LimitScope"]["permissible_values"])
    eds = editions()
    _, _, body = eds[("cn=FX Desk Limits,ou=Market Risk,ou=Risk,o=Bank of Example", 1)]
    assert "| DESK |" in body and "DESK" not in scopes


def test_only_the_desk_limits_have_front_matter_the_ontology_does_not_declare():
    """The gate reads front matter only, and its shapes are closed: every key but `type` must be a slot of the document's class."""
    mods = [yaml.safe_load((ROOT / f"ontology/{n}.yaml").read_text(encoding="utf-8")) for n in ("suci-test", "suci-test-erm")]
    classes = {k: v for m in mods for k, v in m["classes"].items()}

    def slots(name):
        spec = classes[name]
        return set(spec.get("slots", [])) | (slots(spec["is_a"]) if "is_a" in spec else set())

    extra = {(cn.split(",")[0], k) for (cn, _), (_, meta, _) in editions().items() for k in set(meta) - {"type"} - slots(meta["type"])}
    assert extra == {("cn=FX Desk Limits", "scope")}


def test_ontology_modules_name_only_what_they_define():
    base = yaml.safe_load((ROOT / "ontology/suci-test.yaml").read_text(encoding="utf-8"))
    erm = yaml.safe_load((ROOT / "ontology/suci-test-erm.yaml").read_text(encoding="utf-8"))
    known = set(base["classes"]) | set(base["enums"]) | set(erm["classes"]) | set(erm["enums"]) | {"string", "decimal", "date", "integer"}
    for mod in (base, erm):
        for cls, spec in mod["classes"].items():
            for slot in spec.get("slots", []):
                assert slot in base["slots"] or slot in erm["slots"], f"{cls}.{slot} is not a slot"
            if "is_a" in spec:
                assert spec["is_a"] in known, f"{cls} is_a {spec['is_a']}"
        for name, slot in mod["slots"].items():
            rng = (slot or {}).get("range")
            assert rng is None or rng in known, f"slot {name} range {rng}"
