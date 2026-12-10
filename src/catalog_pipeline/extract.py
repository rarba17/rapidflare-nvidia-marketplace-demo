"""PDF -> structured spec records.

The sample datasheets are generated with a stable three-column table
(Spec type | Attribute | Value) and a short product header on page 1.
This module turns each PDF into:

  * a ``Datasheet`` object (product name, description, source file)
  * a list of ``SpecRecord`` objects, each carrying the page it came from

No LLM or network call happens here. Extraction is deterministic: PyPDF
layout-mode text plus column slicing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re

from pypdf import PdfReader


HEADER_RE = re.compile(r"Spec\s+type\s+Attribute\s+Value")
PAGE_FOOTER_RE = re.compile(r"^\s*Page\s+\d+\s*$", re.IGNORECASE)


@dataclass
class SpecRecord:
    spec_type: str
    attribute: str
    value: str
    page: int


@dataclass
class Datasheet:
    source_file: str
    product_name: str
    description: str
    records: list[SpecRecord] = field(default_factory=list)


def _column_starts(header_line: str) -> tuple[int, int, int]:
    """Return character offsets for the three table columns."""
    type_start = header_line.find("Spec")
    attr_start = header_line.find("Attribute")
    value_start = header_line.find("Value")
    if min(type_start, attr_start, value_start) < 0:
        raise ValueError(f"Unrecognised table header: {header_line!r}")
    return type_start, attr_start, value_start


def _slice(line: str, start: int, end: int | None) -> str:
    return line[start:end].strip() if end is not None else line[start:].strip()


def _parse_table_page(text: str, page_number: int) -> tuple[list[SpecRecord], int | None]:
    """Parse one page and return its records plus the header line index."""
    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if HEADER_RE.search(line):
            header_idx = i
            break
    if header_idx is None:
        return [], None

    type_start, attr_start, value_start = _column_starts(lines[header_idx])
    records: list[SpecRecord] = []
    current: SpecRecord | None = None

    for raw in lines[header_idx + 1 :]:
        if not raw.strip() or PAGE_FOOTER_RE.match(raw):
            continue
        spec_type = _slice(raw, type_start, attr_start)
        attribute = _slice(raw, attr_start, value_start)
        value = _slice(raw, value_start, None)

        if spec_type and attribute:
            current = SpecRecord(spec_type, attribute, value, page_number)
            records.append(current)
        elif current is not None:
            # Continuation of a wrapped attribute and/or wrapped value.
            if attribute:
                current.attribute = f"{current.attribute} {attribute}".strip()
            if value:
                current.value = f"{current.value} {value}".strip()

    return records, header_idx


def _parse_header(text: str, header_idx: int | None) -> tuple[str, str]:
    """Extract product name and description from page 1 before the table."""
    lines = text.splitlines()
    stop = header_idx if header_idx is not None else len(lines)
    preamble = []
    for line in lines[:stop]:
        stripped = line.strip()
        if not stripped or PAGE_FOOTER_RE.match(line) or stripped.lower() == "specifications":
            continue
        preamble.append(stripped)
    if not preamble:
        return "", ""
    title = preamble[0]
    description = " ".join(preamble[1:])
    return title, description


def parse_datasheet(path: Path) -> Datasheet:
    reader = PdfReader(str(path))
    all_records: list[SpecRecord] = []
    title = ""
    description = ""

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text(extraction_mode="layout") or ""
        records, header_idx = _parse_table_page(text, page_number)
        all_records.extend(records)
        if page_number == 1:
            title, description = _parse_header(text, header_idx)

    product_name = title or path.stem
    return Datasheet(
        source_file=path.name,
        product_name=product_name,
        description=description,
        records=all_records,
    )


def load_datasheets(input_dir: Path) -> list[Datasheet]:
    pdfs = sorted(Path(input_dir).glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDF datasheets found in {input_dir}")
    return [parse_datasheet(p) for p in pdfs]
