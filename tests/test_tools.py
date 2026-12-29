# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
import hashlib
import importlib.util
import io
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_generator_is_deterministic_and_sized():
    gen = load("generate_graph")
    a, b = io.StringIO(), io.StringIO()
    va, qa = gen.generate(20_000, 7, a.write)
    vb, qb = gen.generate(20_000, 7, b.write)
    assert (va, qa) == (vb, qb)
    assert hashlib.sha256(a.getvalue().encode()).digest() == hashlib.sha256(b.getvalue().encode()).digest()
    assert 19_000 <= va <= 21_000
    c = io.StringIO()
    gen.generate(20_000, 8, c.write)
    assert c.getvalue() != a.getvalue()


def test_every_generated_line_is_a_quad_in_a_named_graph():
    gen = load("generate_graph")
    out = io.StringIO()
    gen.generate(2_000, 1, out.write)
    for line in out.getvalue().splitlines():
        assert line.endswith(" ."), line
        graph = line[:-2].rsplit(" ", 1)[1]
        assert graph.startswith("<urn:dn:") or graph.startswith("<urn:kg:"), line
        assert " " not in graph and "<" not in graph[1:-1], f"not a valid IRI: {graph}"


def test_the_manifest_is_complete():
    sources = yaml.safe_load((ROOT / "sources/manifest.yaml").read_text(encoding="utf-8"))["sources"]
    ids = [s["id"] for s in sources]
    assert len(ids) == len(set(ids))
    for s in sources:
        assert {"id", "kind", "title", "url", "licence", "verified"} <= set(s), s
        assert s["url"].startswith("https://"), s["id"]


def test_the_pdf_corpus_is_what_its_tool_writes(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["generate_pdfs.py", "--out", str(tmp_path)])
    load("generate_pdfs").main()
    made = {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    assert made == {f.name: f.read_bytes() for f in (ROOT / "pdf").glob("*.pdf")}
    golden = json.loads((ROOT / "pdf/golden.json").read_text(encoding="utf-8"))["files"]
    assert set(golden) == set(made)
    assert all(("skipped" in g) != ("sha256" in g) for g in golden.values())
