from pathlib import Path

import pytest
from openpyxl import load_workbook

CATALOG = Path(__file__).resolve().parents[1] / "output" / "jetson_catalog.xlsx"


@pytest.fixture(scope="module")
def workbook():
    if not CATALOG.exists():
        pytest.skip("Committed catalog not found; run the pipeline first.")
    return load_workbook(CATALOG, data_only=True)


def _rows(ws):
    headers = [cell.value for cell in ws[1]]
    return [dict(zip(headers, values)) for values in ws.iter_rows(min_row=2, values_only=True)]


def test_workbook_sheets_and_product_count(workbook):
    assert workbook.sheetnames == ["README", "Catalog", "Spec_Values", "Spec_Dictionary"]
    catalog = _rows(workbook["Catalog"])
    assert len(catalog) == 20
    assert len({row["product_name"] for row in catalog}) == 20


def test_every_value_has_provenance(workbook):
    values = _rows(workbook["Spec_Values"])
    assert len(values) == 466
    for row in values:
        assert row["product_name"]
        assert row["attribute"]
        assert row["value"] not in (None, "")
        assert row["source_file"].endswith(".pdf")
        assert isinstance(row["page"], int) and row["page"] >= 1


def test_key_normalised_values(workbook):
    catalog = {row["product_name"]: row for row in _rows(workbook["Catalog"])}

    orin64 = catalog["Jetson AGX Orin 64GB"]
    assert orin64["memory_gb"] == 64
    assert orin64["memory_bandwidth_gbs"] == 204.8
    assert orin64["max_ai_tops"] == 275
    assert orin64["power_envelope_min_w"] == 15
    assert orin64["power_envelope_max_w"] == 60

    vecow = catalog["EAC-2100"]
    assert vecow["gmsl_camera_inputs"] == 4
    assert vecow["ethernet_ports"] == 4
    assert vecow["operating_temp_min_c"] == -20
    assert vecow["application_domains"] == "railway"

    assert catalog["reComputer Industrial J2012"]["lifecycle_status"] == "EOL"
    assert catalog["NRU-120S"]["lifecycle_status"] == "EOL"


def test_inference_flags(workbook):
    catalog = {row["product_name"]: row for row in _rows(workbook["Catalog"])}
    assert catalog["Jetson AGX Orin 64GB"]["manufacturer"] == "NVIDIA"
    assert catalog["Jetson AGX Orin 64GB"]["manufacturer_inferred"] == "Yes"
    assert catalog["EAC-2100"]["device_type_inferred"] == "Yes"
    assert catalog["EAC-2100"]["device_type"] == "Edge AI System"
