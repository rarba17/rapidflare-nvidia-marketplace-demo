"""Render the Sales Demo Pack markdown to a styled HTML and PDF.

Optional tooling, not part of the ingestion pipeline.

    pip install markdown xhtml2pdf
    python demo_pack/build_docs.py
"""

from __future__ import annotations

from pathlib import Path

import markdown
from xhtml2pdf import pisa

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "DEMO_PACK.md"
HTML_OUT = HERE / "DEMO_PACK.html"
PDF_OUT = HERE / "DEMO_PACK.pdf"

UNICODE_FIXES = {
    "\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u00d7": "x", "\u00b0": " deg",
    "\u2192": "->", "\u2026": "...",
}

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9.3pt;
       line-height: 1.38; color: #222; }
h1 { color: #1F3864; font-size: 20pt; margin: 0 0 4pt 0; }
h2 { color: #1F3864; font-size: 13pt; margin: 16pt 0 5pt 0;
     border-bottom: 1px solid #B4C6E7; padding-bottom: 2pt; }
h3 { color: #2E5496; font-size: 11pt; margin: 11pt 0 3pt 0; }
p { margin: 4pt 0; }
ul, ol { margin: 4pt 0 6pt 16pt; padding: 0; }
li { margin: 2pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 9pt 0;
        font-size: 8.4pt; }
th { background: #1F3864; color: #fff; text-align: left;
     padding: 3pt 4pt; border: 1px solid #8EA9DB; }
td { padding: 3pt 4pt; border: 1px solid #B4C6E7; vertical-align: top; }
tr:nth-child(even) td { background: #F2F5FB; }
blockquote { margin: 6pt 0; padding: 5pt 8pt; background: #EEF3FA;
             border-left: 3pt solid #2E5496; }
code { font-family: Courier, monospace; font-size: 8.4pt; color: #7A3E00; }
strong { color: #111; }
hr { border: 0; border-top: 1px solid #B4C6E7; margin: 10pt 0; }
a { color: #1F3864; text-decoration: none; }
"""


def sanitize(text: str) -> str:
    for source, target in UNICODE_FIXES.items():
        text = text.replace(source, target)
    return text


def main() -> None:
    text = sanitize(SOURCE.read_text(encoding="utf-8"))
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists"],
    )
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body>{body}</body></html>"""
    HTML_OUT.write_text(html, encoding="utf-8")

    with PDF_OUT.open("wb") as handle:
        status = pisa.CreatePDF(html, dest=handle, encoding="utf-8")
    if status.err:
        raise SystemExit(f"PDF rendering failed with {status.err} errors")
    print(f"Wrote {HTML_OUT}")
    print(f"Wrote {PDF_OUT}")


if __name__ == "__main__":
    main()
