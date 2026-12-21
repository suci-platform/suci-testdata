#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci Test Data. Proprietary: see LICENSE.
"""Writes the PDF corpus in pdf/: small files that each make one thing hard for a text reader. The same bytes on every run.

    python3 tools/generate_pdfs.py [--out pdf]

Every byte is written here, with no library: no font, picture or text comes from anywhere else. No font is embedded, so a reader that asks
the machine for fonts gives different text on different machines (unembedded.pdf has not even the widths of its letters).

pdf/golden.json is not written by this tool: it holds what Sūci Server's reader must answer (see README.md).
"""
import argparse
import hashlib
from pathlib import Path

HELVETICA = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
PAD = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")


def rc4(key, data):
    s, j, out = list(range(256)), 0, bytearray()
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    i = j = 0
    for b in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(b ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


class Pdf:
    """Objects by number; 1 is the catalog and 2 the page tree."""

    def __init__(self, key=None):
        self.objects = {}
        self.key = key
        self.kids = []
        self.catalog = b""

    def add(self, body):
        n = len(self.objects) + 3
        self.objects[n] = body
        return n

    def stream(self, data, extra=b""):
        n = len(self.objects) + 3
        if self.key:
            data = rc4(hashlib.md5(self.key + n.to_bytes(3, "little") + b"\0\0").digest()[:len(self.key) + 5], data)
        return self.add(b"<< /Length %d %s >>\nstream\n%s\nendstream" % (len(data), extra, data))

    def page(self, content, fonts=None, xobjects=b""):
        c = self.stream(content)
        f = b" ".join(b"/%s %d 0 R" % (k.encode(), v) for k, v in (fonts or {}).items())
        self.kids.append(self.add(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R /Resources << /Font << %s >> /XObject << %s >> >> >>"
                                  % (c, f, xobjects)))

    def write(self, path, trailer=b""):
        objects = {1: b"<< /Type /Catalog /Pages 2 0 R %s >>" % self.catalog,
                   2: b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(self.kids), b" ".join(b"%d 0 R" % k for k in self.kids)), **self.objects}
        out, places = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n"), []
        for n in sorted(objects):
            places.append(len(out))
            out += b"%d 0 obj\n%s\nendobj\n" % (n, objects[n])
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(places) + 1)
        out += b"".join(b"%010d 00000 n \n" % p for p in places)
        out += b"trailer\n<< /Size %d /Root 1 0 R %s >>\nstartxref\n%d\n%%%%EOF\n" % (len(places) + 1, trailer, xref)
        path.write_bytes(bytes(out))


def text(lines, font="F1", size=11):
    """(x, y, words) as a content stream."""
    esc = lambda s: s.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"\n".join(b"BT /%s %d Tf %d %d Td (%s) Tj ET" % (font.encode(), size, x, y, esc(s)) for x, y, s in lines)


def policy(out):
    p = Pdf()
    f = {"F1": p.add(HELVETICA)}
    p.page(text([(72, 770, "Counterparty Credit Policy"), (72, 740, "The CET1 ratio must be at least 4.5%. Large exposures must not exceed"),
                 (72, 726, "EUR 250 million to one counterparty (CTRL-0042).")]), f)
    p.page(text([(72, 770, "Escalation"), (72, 740, "A breach is reported to the Risk Committee within 2 days.")]), f)
    p.write(out / "policy.pdf")


def columns(out):
    p = Pdf()
    f = {"F1": p.add(HELVETICA)}
    left = ["Market risk is measured", "each day at the close", "of business."]
    right = ["Credit risk is measured", "at the end of each month", "by the credit desk."]
    p.page(text([(320, 700 - 14 * i, s) for i, s in enumerate(right)] + [(72, 700 - 14 * i, s) for i, s in enumerate(left)]), f)
    p.write(out / "columns.pdf")


def table(out):
    p = Pdf()
    f = {"F1": p.add(HELVETICA)}
    rows = [("Desk", "Limit EUR m", "Usage %"), ("Rates", "120", "64.5"), ("FX", "80", "12"), ("Credit", "200", "71")]
    p.page(text([(x, 700 - 18 * i, c) for i, r in enumerate(rows) for x, c in zip((72, 220, 340), r)]), f)
    p.write(out / "table.pdf")


def scripts(out):
    """Letters of six scripts through a font that is not embedded; only its ToUnicode table says what they are."""
    p = Pdf()
    lines = ["Πολιτική πιστωτικού κινδύνου", "Политика кредитного риска", "信用风险政策", "信用リスク方針", "سياسة المخاطر", "מדיניות סיכונים"]
    letters = sorted(set("".join(lines)))
    code = {c: i + 1 for i, c in enumerate(letters)}
    cmap = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Suci def /CMapType 2 def\n"
            "1 begincodespacerange <0000> <FFFF> endcodespacerange\n")
    for i in range(0, len(letters), 100):
        part = letters[i:i + 100]
        cmap += "%d beginbfchar\n%s\nendbfchar\n" % (len(part), "\n".join("<%04X> <%04X>" % (code[c], ord(c)) for c in part))
    cmap += "endcmap end end"
    d = p.add(b"<< /Type /FontDescriptor /FontName /SuciTest /Flags 4 /FontBBox [0 -200 1000 900] /ItalicAngle 0 /Ascent 900 /Descent -200 /CapHeight 700 /StemV 80 >>")
    cid = p.add(b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /SuciTest /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor %d 0 R /DW 600 >>" % d)
    u = p.stream(cmap.encode())
    f = p.add(b"<< /Type /Font /Subtype /Type0 /BaseFont /SuciTest /Encoding /Identity-H /DescendantFonts [%d 0 R] /ToUnicode %d 0 R >>" % (cid, u))
    content = b"\n".join(b"BT /F1 12 Tf 72 %d Td <%s> Tj ET" % (760 - 24 * i, "".join(
        "%04X" % code[c] for c in (s[::-1] if s[0] in "سמ" else s)).encode()) for i, s in enumerate(lines))   # right to left: drawn last letter first
    p.page(content, {"F1": f})
    p.write(out / "scripts.pdf")


def unembedded(out):
    """A font nobody has, with no widths: a reader takes them from a font it puts in its place, and finds the spaces between words by them."""
    p = Pdf()
    f = p.add(b"<< /Type /Font /Subtype /TrueType /BaseFont /BankOfExampleSans /Encoding /WinAnsiEncoding >>")
    words = b"BT /F1 11 Tf 72 740 Td [(Limit) -%d (must) -%d (will) -%d (WMWM) -%d (illi) -%d (remain)] TJ ET"
    p.page(b"\n".join(words.replace(b"740", b"%d" % (740 - 20 * i)) % ((gap,) * 5) for i, gap in enumerate((100, 140, 180, 220, 260, 300))), {"F1": f})
    p.write(out / "unembedded.pdf")


def picture(p):
    """A page as a scanner gives it: grey stripes and no text."""
    rows = b"".join(bytes([40 if y % 8 < 3 and x > 4 else 240 for x in range(40)]) for y in range(56))
    x = p.stream(rows, b"/Type /XObject /Subtype /Image /Width 40 /Height 56 /ColorSpace /DeviceGray /BitsPerComponent 8")
    p.page(b"q 595 0 0 842 0 0 cm /Im1 Do Q", xobjects=b"/Im1 %d 0 R" % x)


def scan(out):
    p = Pdf()
    picture(p)
    p.write(out / "scan.pdf")


def mixed(out):
    p = Pdf()
    f = {"F1": p.add(HELVETICA)}
    p.page(text([(72, 770, "Page one has a text layer.")]), f)
    picture(p)
    p.page(text([(72, 770, "So has page three.")]), f)
    p.write(out / "mixed.pdf")


def active(out):
    """JavaScript, a web link and an attached file: none may run, be fetched or be read as the document's text."""
    p = Pdf()
    f = {"F1": p.add(HELVETICA)}
    p.page(text([(72, 770, "Only this line is the text of the page.")]), f)
    e = p.stream(b"ATTACHED-CANARY", b"/Type /EmbeddedFile")
    s = p.add(b"<< /Type /Filespec /F (notes.txt) /EF << /F %d 0 R >> >>" % e)
    p.catalog = (b"/OpenAction << /S /JavaScript /JS (app.alert\\('SCRIPT-CANARY'\\); this.submitForm\\('http://localhost:9/'\\)) >> "
                 b"/Names << /EmbeddedFiles << /Names [(notes.txt) %d 0 R] >> >>" % s)
    p.write(out / "active.pdf")


def encrypted(out):
    """RC4, 40 bits, an owner password and an empty user password: any viewer opens it without asking."""
    ident = bytes(range(16))
    owner = rc4(hashlib.md5((b"owner" + PAD)[:32]).digest()[:5], PAD)
    allowed = (-44).to_bytes(4, "little", signed=True)
    key = hashlib.md5(PAD + owner + allowed + ident).digest()[:5]
    p = Pdf(key)
    f = {"F1": p.add(HELVETICA)}
    p.page(text([(72, 770, "ENCRYPTED-CANARY")]), f)
    e = p.add(b"<< /Filter /Standard /V 1 /R 2 /O <%s> /U <%s> /P -44 >>" % (owner.hex().encode(), rc4(key, PAD).hex().encode()))
    p.write(out / "encrypted.pdf", b"/Encrypt %d 0 R /ID [<%s> <%s>]" % (e, ident.hex().encode(), ident.hex().encode()))


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "pdf")
    out = a.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    for make in (policy, columns, table, scripts, unembedded, scan, mixed, active, encrypted):
        make(out)


if __name__ == "__main__":
    main()
