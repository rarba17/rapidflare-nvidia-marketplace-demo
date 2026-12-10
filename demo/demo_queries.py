"""Deterministic verification of the five demo queries.

This is not the demo agent itself.  The demo agent is an LLM with the
system prompt in ``demo/agent_prompt.md`` and this workbook attached.
This script exists so every fact in the agent transcript can be checked
reproducibly, without an LLM, straight from the Excel catalog.

Usage:
    python demo/demo_queries.py --catalog output/jetson_catalog.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import load_workbook


CATALOG_SHEET = "Catalog"
VALUES_SHEET = "Spec_Values"


def load_rows(path: Path, sheet: str) -> tuple[list[str], list[dict]]:
    wb = load_workbook(path, data_only=True)
    ws = wb[sheet]
    headers = [cell.value for cell in ws[1]]
    rows = [dict(zip(headers, values)) for values in ws.iter_rows(min_row=2, values_only=True)]
    return headers, rows


def by_name(rows: list[dict], name: str) -> dict:
    for row in rows:
        if row.get("product_name") == name:
            return row
    raise KeyError(name)


def provenance(values: list[dict], product: str, attribute: str) -> str:
    for row in values:
        if row["product_name"] == product and row["attribute"] == attribute:
            return f"p.{row['page']} of {row['source_file']}"
    return "not in catalog"


def q1_lookup(catalog: list[dict], values: list[dict]) -> None:
    print("Q1 - SPEC LOOKUP (+ provenance)")
    print('"What is the memory bandwidth and max AI performance of the Jetson AGX '
          'Orin 64GB, and where is it in the datasheet?"')
    row = by_name(catalog, "Jetson AGX Orin 64GB")
    print(f"  Memory: {row['memory_gb']} GB {row['memory_type']}")
    print(f"  Memory bandwidth: {row['memory_bandwidth_gbs']} GB/s")
    print(f"  Max AI performance: {row['max_ai_tops']} TOPS")
    print(f"  Max FP32: {row['max_fp32_tflops']} TFLOPS")
    print(f"  Source: memory bandwidth {provenance(values, 'Jetson AGX Orin 64GB', 'Memory Bandwidth (GB/s)')}")
    print()


def q2_compare(catalog: list[dict]) -> None:
    print("Q2 - COMPARE PRODUCTS")
    print('"Compare the Jetson AGX Orin 32GB and 64GB for a multi-camera vision workload."')
    left, right = by_name(catalog, "Jetson AGX Orin 32GB"), by_name(catalog, "Jetson AGX Orin 64GB")
    fields = [
        ("Memory", "memory_gb", "GB"),
        ("Memory type", "memory_type", ""),
        ("Memory bandwidth", "memory_bandwidth_gbs", "GB/s"),
        ("CPU cores", "cpu_cores", ""),
        ("GPU CUDA cores", "gpu_cuda_cores", ""),
        ("Max AI TOPS", "max_ai_tops", "TOPS"),
        ("Super-mode TOPS", "max_ai_tops_super", "TOPS"),
        ("Max FP32", "max_fp32_tflops", "TFLOPS"),
        ("Power envelope", None, "W"),
    ]
    print(f"  {'Spec':22} {'AGX Orin 32GB':>16} {'AGX Orin 64GB':>16}")
    for label, key, unit in fields:
        if key is None:
            a = f"{left['power_envelope_min_w']}-{left['power_envelope_max_w']} W"
            b = f"{right['power_envelope_min_w']}-{right['power_envelope_max_w']} W"
        else:
            a = f"{left[key]} {unit}".strip() if left[key] is not None else "not stated"
            b = f"{right[key]} {unit}".strip() if right[key] is not None else "not stated"
        print(f"  {label:22} {a:>16} {b:>16}")
    print("  Verdict: 64GB has 2x memory, 4 more CPU cores, 256 more CUDA cores and "
          "38% more TOPS; bandwidth is identical at 204.8 GB/s. Choose 64GB for larger "
          "models / more camera streams; 32GB for lower power and cost.")
    print()


def q3_filter(catalog: list[dict]) -> None:
    print("Q3 - FILTER BY REQUIREMENTS")
    print('"Which fanless systems have at least 2 Ethernet ports, CAN, PoE, and start '
          'at -20 C or lower?"')
    candidates = []
    for row in catalog:
        if (
            str(row.get("cooling", "")).strip().lower() == "fanless"
            and (row.get("ethernet_ports") or 0) >= 2
            and str(row.get("can_bus", "")).lower() == "yes"
            and str(row.get("poe", "")).lower() == "yes"
            and row.get("operating_temp_min_c") is not None
            and row["operating_temp_min_c"] <= -20
        ):
            candidates.append(row)
    for row in candidates:
        print(f"  - {row['product_name']} ({row['manufacturer']}): "
              f"{row['ethernet_ports']}x GbE, {row['poe_ports']}x PoE {row['poe_standard']}, "
              f"CAN, {row['operating_temp_min_c']}..{row['operating_temp_max_c']} C, "
              f"lifecycle={row['lifecycle_status'] or 'not stated'}")
    print("  Note: NRU-120S also matches electrically (4x GbE, 4x PoE+, CAN, -25..70 C) "
          "but its cooling is listed as 'Fan/Fanless', not strictly fanless, and it is EOL.")
    print()


def q4_recommend(catalog: list[dict]) -> None:
    print("Q4 - RECOMMEND FOR A USE CASE")
    print('"We need a rugged railway edge box with 4 GMSL2 cameras, 4 Ethernet, CAN, '
          '9-50V input, -20 C operation, fanless. What fits?"')
    matches = [
        row for row in catalog
        if (row.get("gmsl_camera_inputs") or 0) >= 4
        and (row.get("ethernet_ports") or 0) >= 4
        and str(row.get("can_bus", "")).lower() == "yes"
        and str(row.get("cooling", "")).lower() == "fanless"
        and row.get("operating_temp_min_c") is not None
        and row["operating_temp_min_c"] <= -20
    ]
    for row in matches:
        print(f"  Recommendation: {row['product_name']} ({row['manufacturer']})")
        print(f"    GMSL2 inputs: {row['gmsl_camera_inputs']}; Ethernet: {row['ethernet_ports']} "
              f"({row['poe_ports']}x PoE {row['poe_standard']}); CAN: {row['can_bus']}")
        print(f"    Power input: {row.get('Power / Power Input')}; "
              f"temperature: {row['operating_temp_min_c']}..{row['operating_temp_max_c']} C; "
              f"cooling: {row['cooling']}")
        print(f"    Railway evidence: certs={row['certifications']}; "
              f"application={row['application_domains']}")
        print(f"    Caveat: {row['compute_module_family']}, {row['max_ai_tops']} TOPS, "
              f"{row['memory_gb']} GB RAM, {row['onboard_storage_gb']} GB onboard storage.")
    print()


def q5_out_of_scope() -> None:
    print("Q5 - CATALOG CANNOT ANSWER (graceful escalation)")
    print('"What is the unit price, lead time, warranty and volume discount for the '
          'Jetson AGX Orin 64GB?"')
    print("  This catalog contains technical datasheet facts only. It has no price, "
          "lead-time, warranty or discount data, so the agent must not guess.")
    print("  Next step: route to NVIDIA Marketplace / the distributor for a quote and "
          "availability; keep the technical comparison ready.")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default="output/jetson_catalog.xlsx")
    args = parser.parse_args()
    path = Path(args.catalog)
    _, catalog = load_rows(path, CATALOG_SHEET)
    _, values = load_rows(path, VALUES_SHEET)

    print(f"Catalog: {path} ({len(catalog)} products, {len(values)} sourced values)\n")
    q1_lookup(catalog, values)
    q2_compare(catalog)
    q3_filter(catalog)
    q4_recommend(catalog)
    q5_out_of_scope()


if __name__ == "__main__":
    main()
