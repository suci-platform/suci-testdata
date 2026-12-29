#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
"""Downloads the public sources in sources/manifest.yaml into downloads/ (not committed) and pins their SHA-256 in sources/lock.yaml.

    python3 tools/fetch_sources.py               # every source
    python3 tools/fetch_sources.py fibo firo     # some
    python3 tools/fetch_sources.py --list

A file whose hash differs from the lock is refused (the source changed: review it, then delete its lock entry to re-pin).
Landing pages (kind of page, not a file) are only listed. Needs: pyyaml.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "sources/manifest.yaml"
LOCK = ROOT / "sources/lock.yaml"
OUT = ROOT / "downloads"
FILE_SUFFIXES = (".zip", ".owl", ".ttl", ".json", ".pdf", ".xml", ".gz")


def main(argv):
    sources = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))["sources"]
    if "--list" in argv:
        for s in sources:
            print(f"{s['id']:14} {s['kind']:10} {'verified' if s['verified'] else 'VERIFY  '} {s['title']}")
        return 0
    wanted = set(argv) or {s["id"] for s in sources}
    lock = yaml.safe_load(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    lock = lock or {}
    OUT.mkdir(exist_ok=True)
    failed = 0
    for s in sources:
        if s["id"] not in wanted:
            continue
        if not s["url"].lower().endswith(FILE_SUFFIXES):
            print(f"page  {s['id']}: open {s['url']} and download by hand ({s.get('note', '')})")
            continue
        target = OUT / f"{s['id']}{Path(s['url']).suffix}"
        req = urllib.request.Request(s["url"], headers={"User-Agent": "suci-testdata-fetch"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
        except Exception as e:  # noqa: BLE001 - report and go on
            print(f"FAIL  {s['id']}: {e}")
            failed += 1
            continue
        digest = hashlib.sha256(data).hexdigest()
        if s["id"] in lock and lock[s["id"]] != digest:
            print(f"FAIL  {s['id']}: content changed (lock {lock[s['id']][:12]}, now {digest[:12]}); review, then remove its lock entry")
            failed += 1
            continue
        target.write_bytes(data)
        lock[s["id"]] = digest
        print(f"ok    {s['id']}: {len(data):,} bytes -> {target.relative_to(ROOT)}{'' if s['verified'] else '  (licence: verify)'}")
    LOCK.write_text("# SHA-256 of each downloaded source, pinned on first download.\n" + yaml.safe_dump(lock, sort_keys=True), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
