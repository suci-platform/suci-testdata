#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
"""Generates a synthetic, FIBO-shaped bank graph as N-Quads, at any size, deterministically (same seed, same bytes).

    python3 tools/generate_graph.py --vertices 10000000 --seed 7 --out graph-10m.nq.gz

Vertices: legal entities (counterparties with LEI-like ids, in ownership trees), limits, exposures, policies (Editions) and controls.
Edges: ownership (parent), exposure to a counterparty, limit on a sector, policy states a limit, control evidences a policy.
Every statement is in a named graph: one Edition graph per policy Edition (urn:dn:...), and domain graphs (urn:kg:...) for entities and
exposures, so scope (ACL and as-of) tests have many graphs to choose from. Uses the test ontology's namespace.
"""
import argparse
import gzip
import random
import sys
from urllib.parse import quote

NS = "https://ns.suci.example/test#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
XSD = "http://www.w3.org/2001/XMLSchema#"
SECTORS = ["BANK", "NON_BANK_FINANCIAL", "CORPORATE", "SOVEREIGN"]
COUNTRIES = ["DE", "FR", "NL", "IE", "US", "CA", "GB", "CH", "JP", "SG"]


def iri(s):
    return f"<{s}>"


def lit(v, dt):
    return f'"{v}"^^<{XSD}{dt}>'


def edition_graph(call_number, edition):
    """The Edition graph IRI: urn:dn: + the Call Number percent-encoded (a space is %20; RFC 3987 forbids it raw) + @N."""
    return iri("urn:dn:" + quote(call_number, safe="=,") + f"@{edition}")


def lei(rng):
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "".join(rng.choice(alphabet) for _ in range(18)) + f"{rng.randrange(100):02d}"


def generate(vertices, seed, write):
    """Writes quads through write(line); returns (vertex count, quad count)."""
    rng = random.Random(seed)
    n_policies = max(10, vertices // 10_000)
    n_limits = max(40, vertices // 2_000)
    n_controls = max(20, vertices // 20_000)
    n_exposures = int(vertices * 0.3)
    n_entities = max(20, vertices - n_exposures - n_policies - n_limits - n_controls)   # the rest: the total is exact
    quads = 0

    def q(s, p, o, g):
        nonlocal quads
        write(f"{s} {p} {o} {g} .\n")
        quads += 1

    kg_entities = iri("urn:kg:counterparties")
    kg_exposures = iri("urn:kg:exposures")
    t = iri(RDF_TYPE)
    for i in range(n_entities):
        e = iri(f"{NS}entity/{i}")
        q(e, t, iri(NS + ("Counterparty" if i % 5 else "LegalEntity")), kg_entities)
        q(e, iri(NS + "lei"), lit(lei(rng), "string"), kg_entities)
        q(e, iri(NS + "country"), lit(rng.choice(COUNTRIES), "string"), kg_entities)
        q(e, iri(NS + "sector"), iri(NS + rng.choice(SECTORS)), kg_entities)
        if i > 10 and rng.random() < 0.7:                       # ownership trees: a parent among earlier entities
            q(e, iri(NS + "parent"), iri(f"{NS}entity/{rng.randrange(i)}"), kg_entities)
    for i in range(n_limits):
        g = edition_graph(f"cn=Limits Policy {i % n_policies},ou=Risk,o=Bank of Example", 1)
        lim = iri(f"{NS}limit/{i}")
        q(lim, t, iri(NS + "Limit"), g)
        q(lim, iri(NS + "amount"), lit(rng.randrange(1, 500) * 1_000_000, "decimal"), g)
        q(lim, iri(NS + "currency"), lit("EUR", "string"), g)
        q(lim, iri(NS + "applies_to_sector"), iri(NS + rng.choice(SECTORS)), g)
    for i in range(n_policies):
        g = edition_graph(f"cn=Limits Policy {i},ou=Risk,o=Bank of Example", 1)
        p = iri(f"{NS}policy/{i}")
        q(p, t, iri(NS + "Policy"), g)
        for k in range(i, n_limits, n_policies):
            q(p, iri(NS + "limits"), iri(f"{NS}limit/{k}"), g)
    for i in range(n_controls):
        c = iri(f"{NS}control/{i}")
        q(c, t, iri(NS + "Control"), kg_entities)
        q(c, iri(NS + "evidences"), iri(f"{NS}policy/{rng.randrange(n_policies)}"), kg_entities)
    for i in range(n_exposures):
        x = iri(f"{NS}exposure/{i}")
        q(x, t, iri(NS + "Exposure"), kg_exposures)
        q(x, iri(NS + "counterparty"), iri(f"{NS}entity/{rng.randrange(n_entities)}"), kg_exposures)
        q(x, iri(NS + "amount"), lit(rng.randrange(1, 100_000) * 1_000, "decimal"), kg_exposures)
    return n_entities + n_exposures + n_policies + n_limits + n_controls, quads


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--vertices", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="-", help="a .nq or .nq.gz file, or - for stdout")
    a = ap.parse_args(argv)
    if a.out == "-":
        v, n = generate(a.vertices, a.seed, sys.stdout.write)
    else:
        opener = gzip.open if a.out.endswith(".gz") else open
        with opener(a.out, "wt", encoding="utf-8") as f:
            v, n = generate(a.vertices, a.seed, f.write)
    print(f"{v:,} vertices, {n:,} quads", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
