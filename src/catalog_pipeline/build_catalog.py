"""Build the Excel catalog from a folder of datasheet PDFs.

Usage:
    python -m catalog_pipeline.build_catalog \
        --input datasheets --output output/jetson_catalog.xlsx
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .extract import Datasheet, load_datasheets
from .schema import (
    CANONICAL_COLUMNS,
    USED_RAW_KEYS,
    first_number,
    raw_sort_key,
)


HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
SUB_FILL = PatternFill("solid", fgColor="D9E2F3")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(vertical="top", wrap_text=True)


def _pages_text(pages: list[int]) -> str:
    return ",".join(str(p) for p in sorted(set(pages)))


def _infer_manufacturer(ds: Datasheet, record_map: dict[tuple[str, str], str]) -> tuple[str | None, str]:
    """Return (manufacturer, source) where source is 'datasheet' or 'inferred'."""
    stated = record_map.get(("Identity", "Manufacturer"))
    if stated:
        return stated.strip(), "datasheet"
    platform = record_map.get(("Compatibility", "Compute Platforms"), "")
    if ds.source_file.startswith("NVIDIA_") or "NVIDIA" in platform.upper():
        return "NVIDIA", "inferred"
    return None, "missing"


def build_rows(datasheets: list[Datasheet]):
    all_raw_keys = set()
    for ds in datasheets:
        for record in ds.records:
            all_raw_keys.add((record.spec_type, record.attribute))
    raw_keys = sorted(all_raw_keys - USED_RAW_KEYS, key=raw_sort_key)

    canonical_names = [c.name for c in CANONICAL_COLUMNS]
    catalog_columns = ["product_name", "manufacturer", "manufacturer_inferred"]
    catalog_columns += [n for n in canonical_names if n != "manufacturer"]
    # Place the inferred-device flag immediately after the device_type column.
    insert_at = catalog_columns.index("device_type") + 1
    catalog_columns.insert(insert_at, "device_type_inferred")
    catalog_columns += [f"{st} / {attr}" for st, attr in raw_keys]
    catalog_columns += ["source_file", "source_pages", "datasheet_description"]

    rows = []
    long_rows = []
    dictionary = defaultdict(lambda: {"products": set(), "examples": set(), "canonical": set()})

    reverse_map = defaultdict(list)
    for column in CANONICAL_COLUMNS:
        reverse_map[(column.spec_type, column.attribute)].append(column.name)
    canonical_desc = {c.name: c.description for c in CANONICAL_COLUMNS}

    for ds in datasheets:
        record_map = {(r.spec_type, r.attribute): r.value for r in ds.records}
        pages = [r.page for r in ds.records]
        manufacturer, manufacturer_source = _infer_manufacturer(ds, record_map)

        row = {
            "product_name": ds.product_name,
            "manufacturer": manufacturer,
            "manufacturer_inferred": "Yes" if manufacturer_source == "inferred" else "No",
        }
        for column in CANONICAL_COLUMNS:
            if column.name == "manufacturer":
                continue
            row[column.name] = column.parser(record_map.get((column.spec_type, column.attribute)))

        # Partner systems rarely state a Device Type row.  We label them as
        # Edge AI Systems deterministically and flag the value as inferred.
        if row.get("device_type") is None and manufacturer not in (None, "NVIDIA"):
            row["device_type"] = "Edge AI System"
            row["device_type_inferred"] = "Yes"
        else:
            row["device_type_inferred"] = "No"

        for key in raw_keys:
            row[f"{key[0]} / {key[1]}"] = record_map.get(key)

        row["source_file"] = ds.source_file
        row["source_pages"] = _pages_text(pages)
        row["datasheet_description"] = ds.description
        rows.append(row)

        for record in ds.records:
            long_rows.append(
                {
                    "product_name": ds.product_name,
                    "manufacturer": manufacturer,
                    "spec_type": record.spec_type,
                    "attribute": record.attribute,
                    "value": record.value,
                    "value_numeric": first_number(record.value),
                    "canonical_columns": ", ".join(
                        reverse_map.get((record.spec_type, record.attribute), [])
                    ),
                    "source_file": ds.source_file,
                    "page": record.page,
                }
            )
            entry = dictionary[(record.spec_type, record.attribute)]
            entry["products"].add(ds.product_name)
            entry["examples"].add(record.value)
            entry["canonical"].update(reverse_map.get((record.spec_type, record.attribute), []))

    return catalog_columns, rows, long_rows, dictionary, raw_keys, canonical_desc


def _write_table(ws, columns, rows, widths=None, freeze="B2"):
    ws.append(columns)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[1].height = 34

    for row in rows:
        ws.append([row.get(column) for column in columns])

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = WRAP
            cell.border = BORDER
            cell.font = Font(size=10)

    ws.freeze_panes = freeze
    ws.auto_filter.ref = ws.dimensions
    for index, column in enumerate(columns, start=1):
        if widths and column in widths:
            width = widths[column]
        else:
            width = min(max(12, len(str(column)) * 0.9), 34)
        ws.column_dimensions[get_column_letter(index)].width = width


def _write_readme(ws, datasheets, catalog_columns, raw_keys):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 112
    ws["A1"] = "Rapidflare demo catalog - NVIDIA Marketplace"
    ws["A1"].font = Font(size=16, bold=True, color="1F3864")
    ws.merge_cells("A1:B1")
    ws["A2"] = f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from {len(datasheets)} datasheets"
    ws["A2"].font = Font(italic=True, color="666666")
    ws.merge_cells("A2:B2")

    rows = [
        ("Workbook sheets", ""),
        ("Catalog", "One row per product. Identity + normalised key specs + remaining raw specs. Use the auto-filter."),
        ("Spec_Values", "One row per extracted value, including the source PDF and page. This is the provenance layer."),
        ("Spec_Dictionary", "Every attribute found, how many products use it, example values and the canonical column it feeds."),
        ("Units", "Numeric columns say so in their names: _gb, _w, _c, _mm, _g, _gbs, _tops, _tflops, _tflops."),
        ("Blank cells", "A blank cell means the datasheet did not state that attribute for that product; it never means zero."),
        ("Ranges", "Where a datasheet gives a range (e.g. 15-40 W), it is split into _min and _max columns."),
        ("Power", "Modules use Power Envelope. Partner systems often state Max Power Consumption instead; both are kept."),
        ("Temperature", "operating_temp_* is ambient operating temperature. module_max_ttp/junction are silicon limits, not ambient."),
        ("Provenance", "Every value in Catalog can be traced through Spec_Values by product_name + attribute -> source_file + page."),
        ("Manufacturer", "manufacturer_inferred = Yes for NVIDIA reference products where no Identity/Manufacturer row exists."),
        ("Device type", "device_type_inferred = Yes for partner systems that do not state a Device Type row; they are labelled Edge AI System."),
        ("", ""),
        ("Scale", f"20 products, {len(datasheets)} PDFs, {len(catalog_columns)} catalog columns ({len(raw_keys)} raw-only attribute columns)."),
        ("Pipeline", "PDF layout text -> column slicing -> spec records -> canonical parsers -> openpyxl workbook. No LLM calls."),
    ]
    start = 4
    for offset, (label, text) in enumerate(rows):
        ws.cell(row=start + offset, column=1, value=label).font = Font(bold=bool(label))
        ws.cell(row=start + offset, column=2, value=text).alignment = Alignment(wrap_text=True, vertical="top")
    ws.cell(row=start, column=1).fill = SUB_FILL
    ws.cell(row=start, column=2).fill = SUB_FILL


def build_workbook(datasheets: list[Datasheet], output_path: Path) -> Path:
    catalog_columns, rows, long_rows, dictionary, raw_keys, canonical_desc = build_rows(datasheets)

    wb = Workbook()
    readme = wb.active
    readme.title = "README"
    _write_readme(readme, datasheets, catalog_columns, raw_keys)

    catalog = wb.create_sheet("Catalog")
    widths = {"product_name": 34, "manufacturer": 15, "descriptions": 60,
              "datasheet_description": 70, "source_file": 46, "source_pages": 11}
    _write_table(catalog, catalog_columns, rows, widths)
    catalog.freeze_panes = "B2"

    long_columns = ["product_name", "manufacturer", "spec_type", "attribute", "value",
                    "value_numeric", "canonical_columns", "source_file", "page"]
    values_ws = wb.create_sheet("Spec_Values")
    _write_table(values_ws, long_columns, long_rows,
                 {"product_name": 30, "value": 48, "attribute": 38, "source_file": 46},
                 freeze="C2")

    dict_rows = []
    for (spec_type, attribute), entry in sorted(dictionary.items(), key=lambda kv: raw_sort_key(kv[0])):
        canonical = sorted(entry["canonical"])
        dict_rows.append({
            "spec_type": spec_type,
            "attribute": attribute,
            "products_count": len(entry["products"]),
            "products": ", ".join(sorted(entry["products"])),
            "canonical_columns": ", ".join(canonical),
            "description": "; ".join(canonical_desc[c] for c in canonical),
            "example_values": " | ".join(sorted(entry["examples"])[:3]),
        })
    dictionary_ws = wb.create_sheet("Spec_Dictionary")
    _write_table(
        dictionary_ws,
        ["spec_type", "attribute", "products_count", "canonical_columns", "description", "example_values", "products"],
        dict_rows,
        {"attribute": 38, "products": 70, "example_values": 60, "description": 70},
        freeze="A2",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="datasheets", help="Folder containing datasheet PDFs")
    parser.add_argument("--output", default="output/jetson_catalog.xlsx", help="Output .xlsx path")
    args = parser.parse_args()

    datasheets = load_datasheets(Path(args.input))
    output = build_workbook(datasheets, Path(args.output))

    total_records = sum(len(ds.records) for ds in datasheets)
    print(f"Read {len(datasheets)} datasheets, {total_records} spec values")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
