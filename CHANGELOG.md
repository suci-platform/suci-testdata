<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE. -->
# Changelog

## Sprint 18: test ontology 0.2.0

- `Document` gains the slots `call_number`, `edition` (an integer), `note` and `change_note`, so the closed shapes accept the front matter of the test documents. Both modules are now 0.2.0; `RiskAppetiteStatement` is declared by the ERM module, so bind it too where that document lives.
- *FX Desk Limits* states `scope: DESK` in its front matter as well as in its table: the gate reads front matter only, and it is the one document that must be held.

## Sprint 11

- PDF corpus (`pdf/`, written by `tools/generate_pdfs.py`): two pages of a policy, two columns, a table, six scripts, a font without widths, a scan, a scan between text pages, scripts and an attachment, an encrypted file. `golden.json` has the SHA-256 of the text Sūci Server's reader must give for each, its page ends, or the reason it is skipped.

## 0.1.0.dev0 (2026-12-18)

- Test ontology (LinkML) and its ERM module.
- Bank of Example: 16 fictional Editions across credit, market, model and enterprise risk, treasury, compliance and the board.
- 12 golden scenarios, including focus groups across ontologies and a document under two ontologies.
- Manifest and fetch script for public sources (not committed, pinned by hash); deterministic scale generator.
- 9 tests: documents well formed, Editions in order, scenarios match their sources, the secret stays restricted, the desk limits break
  the ontology, the ontology modules are consistent, the generator is deterministic, exact in size and writes valid graph IRIs.
