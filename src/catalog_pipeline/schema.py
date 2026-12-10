"""Catalog schema: canonical columns, normalisation and provenance mapping.

The raw datasheets are intentionally long and uneven: some attributes are
common to every product (memory, CPU cores), others belong to one product
line only (GMSL cameras, IP rating, 2.5" drive bays).  The Excel catalog is
therefore built in two complementary shapes:

  * Catalog  - one wide row per product.  Key specs are normalised into
    numeric columns so an agent can filter and compare without parsing
    strings; the remaining raw specs are kept as-is.
  * Spec_Values - one tidy row per extracted value WITH the source PDF and
    page.  This is the provenance backbone for every catalog cell.

All parsing below is regex / string work.  No LLM is used anywhere in the
pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Any
import re


# ---------------------------------------------------------------------------
# Normalisation primitives
# ---------------------------------------------------------------------------

NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
RANGE_RE = re.compile(
    r"(-?\d[\d,]*(?:\.\d+)?)\s*(?:-|–|—|to)\s*(-?\d[\d,]*(?:\.\d+)?)"
)
DIMENSIONS_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*[×xX]\s*(\d[\d,]*(?:\.\d+)?)\s*[×xX]\s*(\d[\d,]*(?:\.\d+)?)"
)


def _num(token: str) -> int | float:
    value = float(token.replace(",", ""))
    return int(value) if value.is_integer() else value


def first_number(value: str | None) -> int | float | None:
    if not value:
        return None
    match = NUMBER_RE.search(value)
    return _num(match.group(0)) if match else None


def number_range(value: str | None) -> tuple[int | float, int | float] | None:
    if not value:
        return None
    match = RANGE_RE.search(value)
    if not match:
        single = first_number(value)
        return (single, single) if single is not None else None
    low, high = _num(match.group(1)), _num(match.group(2))
    return (min(low, high), max(low, high))


def parse_dimensions(value: str | None) -> tuple[Any, Any, Any]:
    if not value:
        return (None, None, None)
    match = DIMENSIONS_RE.search(value)
    if not match:
        return (None, None, None)
    return tuple(_num(g) for g in match.groups())


def yes_no(value: str | None) -> str | None:
    if value is None:
        return None
    lowered = value.strip().lower()
    if lowered in {"yes", "true"}:
        return "Yes"
    if lowered in {"no", "false"}:
        return "No"
    return value.strip()


def identity(value: str | None) -> str | None:
    return value.strip() if value else None


# ---------------------------------------------------------------------------
# Canonical column definitions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CanonicalColumn:
    name: str
    spec_type: str | None
    attribute: str | None
    parser: Callable[[str | None], Any]
    description: str


def _c(name, st, attr, parser, desc):
    return CanonicalColumn(name, st, attr, parser, desc)


CANONICAL_COLUMNS: list[CanonicalColumn] = [
    # Identity
    _c("manufacturer", "Identity", "Manufacturer", identity,
       "Board/system vendor. For NVIDIA reference products this is inferred from the source brand (see manufacturer_inferred)."),
    _c("product_line", "Identity", "Product Line", identity, "Vendor product family."),
    _c("device_type", "Identity", "Device Type", identity,
       "SoM, Board Kit, Developer Kit, or partner Edge AI System."),
    _c("lifecycle_status", "Identity", "Lifecycle Status", identity,
       "Active / EOL as stated in the datasheet."),
    _c("compute_platform", "Compatibility", "Compute Platforms", identity,
       "NVIDIA platform family (Jetson or IGX)."),
    _c("compute_module_family", "Compatibility", "Compute Module Families", identity,
       "Module family inside the platform, e.g. Jetson Orin NX."),
    _c("compute_modules_supported", "Compatibility", "Compute Modules", identity,
       "Exact module(s) a partner system is built on."),
    # Mechanical
    _c("form_factor", "Mechanical", "Form Factor", identity,
       "Module connector / physical form factor."),
    _c("dimensions_mm", "Mechanical", "Dimensions", identity, "Raw L x W x H string."),
    _c("length_mm", "Mechanical", "Dimensions", lambda v: parse_dimensions(v)[0], "Parsed length (mm)."),
    _c("width_mm", "Mechanical", "Dimensions", lambda v: parse_dimensions(v)[1], "Parsed width (mm)."),
    _c("height_mm", "Mechanical", "Dimensions", lambda v: parse_dimensions(v)[2], "Parsed height (mm)."),
    _c("weight_g", "Mechanical", "Weight", first_number, "Weight in grams."),
    _c("ip_rating", "Mechanical", "IP Rating", identity, "Ingress protection rating."),
    _c("mounting_type", "Mechanical", "Mounting Type", identity, "Supported mounting options."),
    # Memory / compute
    _c("memory_gb", "Memory", "Memory", first_number, "On-module memory in GB."),
    _c("memory_type", "Memory", "Memory Type", identity, "LPDDR generation."),
    _c("memory_bandwidth_gbs", "Memory", "Memory Bandwidth (GB/s)", first_number, "Memory bandwidth in GB/s."),
    _c("cpu_cores", "Compute", "CPU Cores", first_number, "CPU core count."),
    _c("gpu_cuda_cores", "Compute", "GPU CUDA Cores", first_number, "CUDA core count."),
    _c("gpu_architecture", "Compute", "GPU Architecture", identity, "GPU generation."),
    _c("tensor_cores", "Compute", "Tensor Cores", first_number, "Tensor core count."),
    _c("nvdla_engines", "Compute", "NVDLA Engines", first_number, "Deep-learning accelerator engines."),
    # Performance
    _c("max_ai_tops", "Performance", "Max AI Performance (TOPS)", first_number, "Peak AI throughput in TOPS (basis in ai_performance_basis)."),
    _c("ai_performance_basis", "Performance", "AI Performance Basis", identity,
       "Precision / density basis for the TOPS figure."),
    _c("max_ai_tops_super", "Performance", "Max AI Performance, Super mode (TOPS)", first_number,
       "Peak TOPS in Super mode."),
    _c("max_fp4_tflops", "Performance", "Max FP4 AI Performance (TFLOPS)", first_number, "Peak FP4 throughput."),
    _c("max_fp32_tflops", "Performance", "Max FP32 TFLOPS", first_number, "Peak FP32 throughput."),
    # Power
    _c("power_envelope_min_w", "Power", "Power Envelope", lambda v: (number_range(v) or (None, None))[0],
       "Minimum configurable module power (W)."),
    _c("power_envelope_max_w", "Power", "Power Envelope", lambda v: (number_range(v) or (None, None))[1],
       "Maximum configurable module power (W)."),
    _c("power_envelope_super_max_w", "Power", "Power Envelope, Super mode",
       lambda v: (number_range(v) or (None, None))[1], "Maximum power in Super mode (W)."),
    _c("max_power_consumption_w", "Power", "Max Power Consumption", first_number,
       "System-level maximum power draw (partner systems)."),
    _c("poe_standard", "Power", "PoE Standard", identity, "PoE standard supported (802.3af / at)."),
    _c("poe_power_budget_w", "Power", "PoE Total Power Budget (W)", first_number,
       "Total PoE power budget (W)."),
    # Thermal
    _c("operating_temp_min_c", "Thermal", "Min Operating Temp (device)", first_number,
       "Minimum operating ambient temperature (C)."),
    _c("operating_temp_max_c", "Thermal", "Max Operating Temp (device)", first_number,
       "Maximum operating ambient temperature (C)."),
    _c("module_max_ttp_c", "Thermal", "Module Max TTP Temperature", first_number,
       "Module maximum TTP temperature (C)."),
    _c("module_max_junction_c", "Thermal", "Module Max Junction Temperature", first_number,
       "Module maximum junction temperature (C)."),
    _c("cooling", "Thermal", "Cooling", identity, "Cooling method (fanless / fan)."),
    _c("operating_temp_condition", "Thermal", "Operating Temp Condition", identity,
       "Caveat on the operating temperature range."),
    _c("humidity_rating", "Environmental", "Humidity Rating", identity, "Humidity tolerance."),
    _c("shock_rating", "Mechanical", "Shock Rating", identity, "Shock test standard/rating."),
    _c("vibration_rating", "Mechanical", "Vibration Rating", identity, "Vibration test standard/rating."),
    # I/O
    _c("ethernet_ports", "I/O", "Ethernet Ports", first_number, "Number of Ethernet ports."),
    _c("max_ethernet_speed", "I/O", "Max Ethernet Speed", identity, "Fastest Ethernet link."),
    _c("poe", "I/O", "PoE", yes_no, "Whether the system provides PoE."),
    _c("poe_ports", "I/O", "PoE Port Count", first_number, "Number of PoE-capable ports."),
    _c("usb_ports", "I/O", "USB Ports", first_number, "USB port count."),
    _c("mipi_camera_inputs", "I/O", "MIPI Camera Inputs", first_number, "MIPI CSI-2 camera inputs."),
    _c("gmsl_camera_inputs", "I/O", "GMSL Camera Inputs", first_number, "GMSL2 camera inputs."),
    _c("can_bus", "I/O", "CAN Bus", yes_no, "Whether CAN/CAN FD is available."),
    _c("serial_com", "I/O", "Serial COM", yes_no, "Whether RS-232/422/485 is available."),
    # Connectivity / storage / software
    _c("wifi_bluetooth", "Connectivity", "WiFi/Bluetooth", yes_no, "Integrated Wi-Fi/Bluetooth."),
    _c("cellular", "Connectivity", "Cellular", identity, "Cellular modem generation."),
    _c("onboard_storage_gb", "Storage", "Onboard Storage", first_number, "Onboard eMMC/NVMe capacity (GB)."),
    _c("drive_bays_25", "Storage", '2.5" Drive Bays', first_number, 'Number of 2.5" drive bays.'),
    _c("sdk_support", "Software", "SDK Support", identity, "JetPack / SDK version."),
    _c("application_domains", "Application", "Application Domains", identity, "Target application domains."),
    _c("certifications", "Compliance", "Certifications", identity, "Declared certifications."),
    _c("marketplace_listings", "Ecosystem", "Marketplace Listings", identity, "NVIDIA marketplace listing."),
    _c("partner_programs", "Ecosystem", "Partner Programs", identity, "Partner programme membership."),
]

CANONICAL_BY_NAME = {c.name: c for c in CANONICAL_COLUMNS}
USED_RAW_KEYS = {(c.spec_type, c.attribute) for c in CANONICAL_COLUMNS}


def canonical_value(record_map: dict[tuple[str, str], str], column: CanonicalColumn):
    if column.spec_type is None or column.attribute is None:
        return None
    return column.parser(record_map.get((column.spec_type, column.attribute)))


# Order used for the "remaining raw specs" block of the wide catalog.
SPEC_TYPE_ORDER = [
    "Identity", "Compatibility", "Mechanical", "Memory", "Compute",
    "Performance", "Power", "Thermal", "Environmental", "I/O",
    "Connectivity", "Storage", "Software", "Application", "Compliance",
    "Ecosystem",
]


def raw_sort_key(item: tuple[str, str]) -> tuple[int, str, str]:
    spec_type, attribute = item
    try:
        order = SPEC_TYPE_ORDER.index(spec_type)
    except ValueError:
        order = len(SPEC_TYPE_ORDER)
    return (order, spec_type, attribute)
