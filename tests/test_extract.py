from catalog_pipeline.extract import _parse_header, _parse_table_page


# Column positions match the real layout extraction: 19 chars for Spec type,
# 29 chars for Attribute, then Value.
def _header() -> str:
    return f"{'Spec type':<19}{'Attribute':<29}Value"


def _row(spec_type: str, attribute: str, value: str) -> str:
    return f"{spec_type:<19}{attribute:<29}{value}"


def test_parse_table_page_handles_wrapped_attribute_and_value():
    lines = [
        " Product Name",
        " A short description.",
        "",
        " Specifications",
        _header(),
        _row("Memory", "Memory", "32 GB"),
        _row("Performance", "Max AI Performance, Super", "117 TOPS"),
        f"{'':<19}{'(TOPS)':<29}",
        _row("Mechanical", "Vibration Rating", "1 Grms, 5 ~ 500 Hz, 1"),
        f"{'':<19}{'':<29}hr/axis",
        "",
        "Page 1",
    ]
    records, header_idx = _parse_table_page("\n".join(lines), page_number=1)

    assert header_idx == 4
    assert [(r.spec_type, r.attribute, r.value, r.page) for r in records] == [
        ("Memory", "Memory", "32 GB", 1),
        ("Performance", "Max AI Performance, Super (TOPS)", "117 TOPS", 1),
        ("Mechanical", "Vibration Rating", "1 Grms, 5 ~ 500 Hz, 1 hr/axis", 1),
    ]


def test_parse_header_extracts_title_and_description():
    lines = [
        " Jetson AGX Orin 64GB",
        " Flagship Ampere SoM; up to 275 INT8 TOPS, 64GB LPDDR5.",
        "",
        " Specifications",
        _header(),
    ]
    title, description = _parse_header("\n".join(lines), header_idx=4)
    assert title == "Jetson AGX Orin 64GB"
    assert description == "Flagship Ampere SoM; up to 275 INT8 TOPS, 64GB LPDDR5."
