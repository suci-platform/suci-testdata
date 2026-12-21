---
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
product: Sūci Test Data
summary: Test data for the Sūci platform. A test ontology with an ERM module, Bank of Example (fictional, versioned bank documents), golden scenarios, a manifest of public sources and a scale generator.
status: 0.1.0.dev0
licence: proprietary (LICENSE); public sources keep their own licences and are never committed
---

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="brand/suci_testdata-logo.svg"><img src="brand/suci_testdata-logo-light.svg" alt="Sūci Test Data" width="380"></picture></p>

# Sūci Test Data

The data every Sūci test and demo runs on. The [test strategy](https://github.com/suci-platform/suci-docs/blob/main/product/Suci_Test_Strategy.md)
explains how it is used.

| Folder | Content |
|---|---|
| `ontology/` | `suci-test.yaml`: policies, limits, controls, obligations, models, legal entities (LinkML; FIBO mappings). `suci-test-erm.yaml`: **enterprise risk management**: risk taxonomy, risks, risk appetite and KRIs, RCSA, lines of defence, issues, policy exceptions, loss events (mapped to DPV RISK, ODRL, SKOS) |
| `bank-of-example/` | **Bank of Example**: fictional, versioned documents (`<volume>/@N.md`, frontmatter with the Call Number and Edition) built to carry the Sūci user journeys |
| `bank-of-example/scenarios.yaml` | **Golden scenarios**: questions with known answers, as-of dates, readers and sources |
| `pdf/` | **PDF corpus**: small files that each make one thing hard for a text reader, and `golden.json`, what Sūci Server's reader must answer. Copied to the server's tests; a new PDFBox version or reader needs new golden texts |
| `tools/generate_pdfs.py` | Writes the PDF corpus, the same bytes on every run, from nothing but itself |
| `sources/manifest.yaml` | Public ontologies, regulations, entity data and benchmarks: **downloaded, never committed**, pinned by SHA-256 |
| `tools/fetch_sources.py` | Downloads the public sources into `downloads/` and pins their hashes |
| `tools/generate_graph.py` | A deterministic, FIBO-shaped bank graph at any size, as N-Quads in named graphs |

Every document in Bank of Example is **fictional** and says so in its frontmatter. No real bank, person or policy is used.

## Use

```bash
uv run --extra test pytest                                   # the data checks itself
python3 tools/fetch_sources.py --list                        # public sources and their licence status
python3 tools/fetch_sources.py fibo firo                     # download some
python3 tools/generate_graph.py --vertices 10000000 --out graph-10m.nq.gz   # Release 1 scale
```

## Licence

Our own content (ontology, Bank of Example, scenarios, tools) is proprietary: see [LICENSE](LICENSE). Public sources keep their own
licences. Those marked `verified: false` in the manifest must be checked before any use beyond internal testing.
