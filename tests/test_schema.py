from catalog_pipeline.schema import (
    first_number,
    number_range,
    parse_dimensions,
    yes_no,
    CANONICAL_BY_NAME,
    canonical_value,
)


def test_first_number_handles_thousands_and_units():
    assert first_number("1,705 TOPS") == 1705
    assert first_number("204.8") == 204.8
    assert first_number("32 GB") == 32
    assert first_number("not stated") is None


def test_number_range_splits_en_dash_and_single_value():
    assert number_range("15–40 W") == (15, 40)
    assert number_range("40-130 W") == (40, 130)
    assert number_range("-25 °C") == (-25, -25)
    assert number_range(None) is None


def test_parse_dimensions():
    assert parse_dimensions("128 × 96.75 × 27.44 mm") == (128, 96.75, 27.44)
    assert parse_dimensions("115 x 41 x 227.2 mm") == (115, 41, 227.2)
    assert parse_dimensions("not stated") == (None, None, None)


def test_yes_no_normalisation():
    assert yes_no("yes") == "Yes"
    assert yes_no("No") == "No"
    assert yes_no("Fan/Fanless") == "Fan/Fanless"
    assert yes_no(None) is None


def test_canonical_parsers_via_record_map():
    records = {
        ("Memory", "Memory"): "64 GB",
        ("Power", "Power Envelope"): "15–60 W",
        ("Compatibility", "Compute Module Families"): "Jetson AGX Orin",
    }
    assert canonical_value(records, CANONICAL_BY_NAME["memory_gb"]) == 64
    assert canonical_value(records, CANONICAL_BY_NAME["power_envelope_min_w"]) == 15
    assert canonical_value(records, CANONICAL_BY_NAME["power_envelope_max_w"]) == 60
    assert canonical_value(records, CANONICAL_BY_NAME["compute_module_family"]) == "Jetson AGX Orin"
    assert canonical_value(records, CANONICAL_BY_NAME["cpu_cores"]) is None
