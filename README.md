# Rapidflare demo - NVIDIA Marketplace product catalog

A deterministic ingestion pipeline that turns 20 NVIDIA Jetson / IGX and partner
datasheet PDFs into one Excel catalog, plus a demo agent setup, five demo
queries and the Sales Demo Pack for the live call.

**Repo:** https://github.com/rarba17/rapidflare-nvidia-marketplace-demo

The pipeline contains **no LLM calls**. PDFs in, Excel out.

---

## Repository contents

```
.
├── src/catalog_pipeline/
│   ├── extract.py          # PDF layout text -> structured spec records
│   ├── schema.py           # canonical columns, numeric normalisation
│   └── build_catalog.py    # workbook builder / CLI entry point
├── output/
│   └── jetson_catalog.xlsx # committed catalog produced by the pipeline
├── demo/
│   ├── agent_prompt.md     # system prompt for the demo agent
│   ├── agent_transcript.md # recorded five-query demo answers
│   └── demo_queries.py     # deterministic verification of those answers
├── demo_pack/
│   ├── DEMO_PACK.md        # Sales-ready pre-call pack
│   ├── DEMO_PACK.pdf       # rendered version for the Sales rep
│   ├── DEMO_PACK.html      # styled web version
│   ├── build_docs.py       # optional markdown -> HTML/PDF renderer
│   └── LOOM_SCRIPTS.md     # scripts for the two 5-minute Looms
├── tests/
├── requirements.txt
└── pyproject.toml
```

The PDFs are **not committed** (the brief does not require them). To re-run the
pipeline, drop the 20 files into `datasheets/`.

---

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. Build the catalog from the PDFs
python -m catalog_pipeline.build_catalog \
  --input datasheets \
  --output output/jetson_catalog.xlsx

# Or, after `pip install -e .`:
# build-catalog --input datasheets --output output/jetson_catalog.xlsx

# 2. Verify the five demo answers against the Excel catalog (no LLM)
python demo/demo_queries.py --catalog output/jetson_catalog.xlsx

# 3. Run the tests
pytest -q
```

Optional: re-render the Demo Pack PDF/HTML (needs `markdown` and `xhtml2pdf`):

```bash
pip install markdown xhtml2pdf
python demo_pack/build_docs.py
```

Python 3.10+ is required. Runtime dependencies: `pypdf` (text extraction) and
`openpyxl` (Excel output). `pytest` is only for development.

---

## End-to-end workflow

```mermaid
flowchart LR
    A[datasheets/*.pdf] --> B[extract.py<br/>pypdf layout text]
    B --> C[column slicing<br/>Spec type | Attribute | Value]
    C --> D[continuation handling<br/>wrapped rows and values]
    D --> E[schema.py<br/>canonical mapping + numeric parsers]
    E --> F[wide Catalog<br/>one row per product]
    E --> G[long Spec_Values<br/>value + source file + page]
    E --> H[Spec_Dictionary<br/>attribute catalogue]
    F --> I[(jetson_catalog.xlsx)]
    G --> I
    H --> I
    I --> J[demo agent<br/>prompt + catalog]
    J --> K[five demo queries<br/>lookup / compare / filter / recommend / out-of-scope]
```

Plain text version:

```
PDFs
  -> PyPDF layout extraction
  -> three-column table detection (Spec type / Attribute / Value)
  -> wrapped-line continuation handling
  -> spec records (product, attribute, value, page)
  -> canonical schema + numeric normalisation
  -> Excel workbook:
       Catalog        (wide, one row per product)
       Spec_Values    (long, one row per value + provenance)
       Spec_Dictionary(attribute metadata)
       README         (format notes)
  -> demo agent (prompt + attached workbook)
```

---

## What I extracted, and why

The test for every field was: **would an Applications Engineer, distributor or
customer use this to make a product decision?** That produced these groups:

| Group | Examples | Why it matters |
|---|---|---|
| Identity | manufacturer, product line, device type, lifecycle | Prevents comparing a module to a box; exposes EOL risk early. |
| Compatibility | compute platform, module family, supported modules | The first design-in question is "what is it built on / what does it work with?" |
| Compute | CPU cores, CUDA cores, GPU architecture, tensor/NVDLA | Explains AI capability and generational differences (Maxwell -> Ampere -> Blackwell). |
| Memory | capacity, type, bandwidth | The most common bottleneck question for vision/LLM workloads; bandwidth does not always scale with capacity. |
| Performance | TOPS, FP4/FP32 TFLOPS, basis, Super mode | Needed for "which is faster?", but only meaningful with the precision/sparsity basis. |
| Power | envelope, Super mode, max consumption, PoE budget | Thermal and power budgeting decide whether a part fits an enclosure. |
| Thermal | ambient range, module TTP/junction, cooling, condition | Industrial/railway/outdoor customers filter on temperature and fanless operation. |
| I/O | Ethernet, PoE, USB, MIPI, GMSL, CAN, serial, M.2 | This is the fit question: cameras, networks, sensors, storage. |
| Connectivity / storage | Wi-Fi/BT, cellular, onboard storage, drive bays | Complete-system selection, especially partner boxes. |
| Compliance / ecosystem | certifications, marketplace listing, partner programme | Procurement and market eligibility (CE, FCC, EN50155, UKCA, etc.). |

I also kept every raw attribute not promoted to a canonical column, so the
catalog is complete for the demo and can be extended without re-reading PDFs.

---

## Catalog format and why

`output/jetson_catalog.xlsx` has four sheets:

### 1. `Catalog` - one row per product

- **Identity / key normalised specs (~60 columns):** `product_name`,
  `manufacturer`, `device_type`, `compute_module_family`, `memory_gb`,
  `memory_type`, `memory_bandwidth_gbs`, `cpu_cores`, `gpu_cuda_cores`,
  `gpu_architecture`, `max_ai_tops`, `max_ai_tops_super`, `max_fp4_tflops`,
  `max_fp32_tflops`, `power_envelope_min_w`, `power_envelope_max_w`,
  `operating_temp_min_c`, `operating_temp_max_c`, `cooling`, `ethernet_ports`,
  `poe`, `poe_ports`, `usb_ports`, `mipi_camera_inputs`, `gmsl_camera_inputs`,
  `can_bus`, `serial_com`, `onboard_storage_gb`, `lifecycle_status`,
  `certifications`, and more.
- **Raw-only attributes (~20 columns):** anything not promoted to a canonical
  column, e.g. `I/O / M.2 Slots (Key / Size)`, `I/O / PCIe Max Generation`,
  `I/O / Digital IO`, `Power / Power Input`.
- **Provenance:** `source_file` and `source_pages` for each product.
- **Context:** `datasheet_description`, plus `manufacturer_inferred` and
  `device_type_inferred` flags.

Why this shape:

- **Exact filtering and comparison.** The agent should not have to parse
  "1,705 TOPS" or "15–40 W" at answer time. Normalised numeric columns make
  `WHERE memory_gb >= 32 AND operating_temp_min_c <= -20` trivial.
- **One row per product** matches how Sales users think and how a table is
  meant to be filtered.
- **Don't lose information.** Attributes that only apply to some products
  (GMSL cameras, IP rating, drive bays) still get columns; blanks mean "not
  stated", never zero.
- **Auditable.** Every catalog value is traceable through `Spec_Values`.

### 2. `Spec_Values` - provenance layer

One row per extracted value:

`product_name | manufacturer | spec_type | attribute | value | value_numeric |
canonical_columns | source_file | page`

This is the audit trail. If a customer challenges a number, open this sheet and
show the exact datasheet and page. `canonical_columns` shows which catalog
column the value feeds, so the wide and long views stay linked.

### 3. `Spec_Dictionary` - attribute metadata

Every attribute found, how many products use it, example values, which
canonical column(s) it feeds, and a short description. This is how a new FDE
understands the schema without reading code.

### 4. `README` - in-workbook format notes

Units, blank-cell semantics, range splitting, power/temperature caveats,
provenance and inference flags.

**Normalisation rules**

- Ranges like `15–40 W` split into `power_envelope_min_w` and
  `power_envelope_max_w`.
- Dimensions `128 × 96.75 × 27.44 mm` split into `length_mm`, `width_mm`,
  `height_mm`, with the raw string kept.
- `Yes`/`No` normalised to `Yes`/`No`; numeric attributes parsed with commas.
- Module `Power Envelope` and system `Max Power Consumption` are kept separate.
- `operating_temp_*` is ambient; `module_max_ttp_c` / `module_max_junction_c`
  are silicon limits and stay in their own columns.

---

## Extraction: where it fell short

This dataset is the friendly case: every PDF has a consistent three-column
table with a text layer. The pipeline is honest about that.

### What is fragile

1. **Layout dependence.** Parsing relies on the column header positions
   (`Spec type`, `Attribute`, `Value`) and fixed character offsets. A marketing
   datasheet with a two-column brochure layout, merged cells, rotated pages or
   callout boxes would break or silently mis-associate values.
2. **Wrapped lines.** Attributes and values wrap across lines. The extractor
   handles continuation lines, but a layout where a wrapped value visually
   starts in a different column could attach the wrong fragment.
3. **Scanned / image PDFs.** `pypdf` needs a text layer. Image-only PDFs would
   produce nothing without OCR.
4. **Sparse partner datasheets.** Aetina, AI Blox, Neousys, Seeed and Vecow
   omit fields that NVIDIA reference datasheets include (memory type,
   bandwidth, CPU/GPU cores, device type). The catalog leaves those blank
   rather than inferring them from the module family. That is correct for
   trust, but it makes completeness uneven.
5. **Inference flags.** NVIDIA reference products have no
   `Identity/Manufacturer` row, so `manufacturer = NVIDIA` is inferred from the
   source brand. Partner systems have no `Device Type` row, so they are labelled
   `Edge AI System`. Both are flagged; neither is read from a page.
6. **Units and benchmark basis.** Numeric parsing handles the common patterns,
   but it does not convert units or normalise TOPS across INT8 / FP4 / sparse /
   dense. The catalog preserves the basis in `ai_performance_basis` and keeps
   FP4 and TOPS in separate columns.
7. **Conditional values.** Notes such as "depends on power mode" or "requires
   airflow" are preserved text, not modelled as constraints. An agent can quote
   them, but cannot reason about them numerically.

### What would break with a different layout

- A different table header (`Parameter`, `Specification`, `Value`) would not be
  detected by the current header regex.
- A two-column marketing sheet would interleave unrelated values.
- Footnotes inline with values would pollute the numeric parse.
- Multi-language or imperial-unit datasheets would need unit conversion and
  locale-aware number parsing.
- A PDF with a different number of columns, or no table at all, needs a
  different extractor.

### Where an LLM would have helped (but not inside the pipeline)

The brief forbids an LLM between PDFs and Excel, and that is the right call for
auditability. Offline, an LLM would have helped with:

- **Schema discovery:** reading unfamiliar datasheets and proposing the
  attribute union and synonyms (e.g. "Memory" vs "DRAM" vs "RAM").
- **Parser generation:** drafting a new per-vendor parser from a few sample
  pages, which an engineer then reviews and commits as deterministic code.
- **QA / review:** comparing extracted values against the PDF text and flagging
  suspicious rows for human review.
- **Synonym mapping:** mapping messy attribute names to canonical columns in a
  suggested mapping file, again reviewed before it becomes a rule.

In production I would keep the runtime deterministic and use an LLM only to
assist the humans who maintain the parser library and review queue.

---

## What I noticed reviewing my own catalog

- **NVIDIA reference products lack `Manufacturer`.** All 15 needed an inferred
  brand, flagged in `manufacturer_inferred`.
- **Partner systems lack `Device Type`.** All 5 were labelled `Edge AI System`,
  flagged in `device_type_inferred`.
- **Partner systems are much sparser.** Several have no memory type, bandwidth,
  CPU/GPU core count, or power envelope. The agent must say "not stated"; it
  must not backfill from the compute module.
- **Power means different things.** Modules state `Power Envelope` (15–40 W);
  partner systems often state `Max Power Consumption` (e.g. 30 W or 78 W) and
  `Power Input` voltage (9–50 V). Forcing these into one `power_w` column would
  be misleading, so they are separate.
- **Two products are EOL** (Seeed reComputer J2012, Neousys NRU-120S) and two
  are Active with lifecycle stated; the NVIDIA reference datasheets often do
  not state lifecycle at all. The agent treats "not stated" as unknown, not
  Active.
- **TOPS is not one number.** AGX Orin 32GB has 200 TOPS base and 241 Super;
  IGX Thor/T4000 lead with FP4 TFLOPS; Jetson Nano has no TOPS row at all. The
  basis matters, so it is a column.
- **Bandwidth does not scale with capacity.** AGX Orin 32GB and 64GB both have
  204.8 GB/s. That is a useful sales insight and a good demo moment.
- **Some "missing" fields are expected by category.** A module has no Ethernet
  ports or IP rating; a box has no `Form Factor`. A flat completeness score
  would be misleading unless it is category-aware.
- **One commercial artefact slipped into free text.** The Orin Nano Super
  Developer Kit description mentions "$249". It is preserved in
  `datasheet_description` for fidelity, but it is not a structured price field
  and the agent is instructed not to treat it as a quote.

**What I would change next**

1. Add a **category-aware completeness score** and a `missing_key_specs` column
   so Sales can see at a glance which rows are thin.
2. Add a **unified `power_ceiling_w`** convenience column (`Power Envelope`
   max, else `Max Power Consumption`) while keeping the raw columns.
3. Add **unit-normalised numeric columns** for dimensions/weight and a
   `min_operating_temp_c` alias, to make natural-language filters easier.
4. Move from regex column slicing to a **table extractor with confidence
   scores** (e.g. pdfplumber/Camelot) and a per-vendor template registry.
5. Add **aliases** in `Spec_Dictionary` (DRAM -> Memory, LAN -> Ethernet) so the
   agent can map customer language to the catalog without guessing.
6. Keep an **eval set** of real customer questions with expected values and
   citations, run on every re-ingest.

---

## Demo agent and queries

- Prompt: `demo/agent_prompt.md`
- Recorded answers: `demo/agent_transcript.md`
- Deterministic verifier: `demo/demo_queries.py`

**To recreate the agent in two minutes:** open a Claude or ChatGPT project,
attach `output/jetson_catalog.xlsx`, paste the contents of
`demo/agent_prompt.md` as the system/instructions prompt, and ask the five
queries from `demo/agent_transcript.md`. The agent is intentionally a thin
prompt over the catalog, not a fine-tuned model, so the demo is reproducible.

The five query types are:

1. **Spec lookup with provenance** - AGX Orin 64GB memory bandwidth / TOPS.
2. **Comparison** - AGX Orin 32GB vs 64GB.
3. **Requirement filter** - fanless, 2+ Ethernet, CAN, PoE, -20 C.
4. **Use-case recommendation** - railway box with 4x GMSL2, 4x Ethernet, CAN, 9–50 V.
5. **Out of catalog** - price, lead time, warranty, discount.

The agent is instructed to answer only from the catalog, cite the PDF/page,
respect product category, explain benchmark caveats, lead with EOL risk, and
escalate commercial questions instead of hallucinating.

---

## Scaling to thousands of datasheets

1. **Per-family parsers** with a template registry, instead of one regex for
   everything.
2. **Confidence scoring** per extracted value; low-confidence values go to a
   human review queue before they reach the agent.
3. **Incremental ingestion** - hash PDFs, re-ingest only changed files, keep a
   versioned catalog.
4. **Commercial data connectors** - PIM/ERP/price feed for price, stock, lead
   time and MOQ, which datasheets do not contain.
5. **Evaluation harness** - real customer questions with expected values and
   citations, run on every catalog refresh.
6. **Agent telemetry** - log unanswered or low-confidence questions and feed
   them back to Applications Engineering as content gaps.

That is the difference between a one-off demo and a product: the catalog is
the asset, the pipeline keeps it current, and the agent is a thin, auditable
interface on top.
