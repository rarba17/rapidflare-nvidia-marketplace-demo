# Demo Pack - NVIDIA Marketplace Product Copilot

**Prepared for:** NVIDIA Marketplace Sales (Director of Applications Engineering + 2 Sales)
**Demo call:** Thursday, 30 minutes
**Dry run:** Tuesday
**Built by:** Rapidflare FDE
**Repo:** https://github.com/rarba17/rapidflare-nvidia-marketplace-demo
**PDF:** [DEMO_PACK.pdf](DEMO_PACK.pdf)
**Catalog:** `output/jetson_catalog.xlsx` (in the repo above)
**Supporting files:** `demo/agent_prompt.md`, `demo/agent_transcript.md`,
`demo/demo_queries.py`, `demo_pack/LOOM_SCRIPTS.md`

---

## 1. One-line pitch

> "A product copilot that answers the questions your Applications Engineers and
> distributors ask every day - which part fits, how two parts compare, where a
> value lives in the datasheet - from your own 20 NVIDIA Jetson and partner
> datasheets, with a citation for every answer."

This is not a generic chatbot. It knows the difference between an AGX Orin
module, an IGX board kit and a Vecow railway box, and it refuses to guess when
the datasheet does not say.

---

## 2. What the demo proves today

- **20 products** ingested: 15 NVIDIA Jetson / IGX products and 5 partner
  systems (Aetina, AI Blox, Neousys, Seeed Studio, Vecow).
- **466 sourced spec values** extracted into one Excel catalog.
- Every value carries the **source PDF and page**.
- **One row per product**, with normalised numeric columns for filtering and
  comparison (`memory_gb`, `max_ai_tops`, `power_envelope_max_w`,
  `operating_temp_min_c`, `ethernet_ports`, `poe_ports`, ...).
- A system prompt and a recorded five-query transcript ready for the call.
- A deterministic query runner (`demo/demo_queries.py`) so every fact in the
  transcript can be checked without an LLM.

---

## 3. Their problems -> demo moments

| Their problem | What we show on the call |
|---|---|
| Applications engineers answer the same spec questions all day | Q1: instant spec lookup with datasheet/page citation |
| Customers struggle to choose between similar modules | Q2: side-by-side comparison with a clear recommendation |
| Customers email because the website cannot filter hard requirements | Q3: requirement filter across all 20 products |
| Customers describe an application, not a part number | Q4: use-case recommendation (railway + 4 GMSL2) |
| Sales needs a safe "I don't know" instead of a hallucination | Q5: graceful escalation on price / lead time |
| Internal Sales needs lifecycle awareness | EOL flags surfaced in Q3 and in every recommendation |

---

## 4. The catalog in one paragraph

The workbook has three working sheets:

1. **Catalog** - one wide row per product. Identity columns first, then ~60
   normalised key specs, then ~20 raw-only attributes, then `source_file`,
   `source_pages` and the original description.
2. **Spec_Values** - the provenance layer: one row per value with
   `product_name`, `spec_type`, `attribute`, `value`, `source_file`, `page`, and
   the canonical column it feeds.
3. **Spec_Dictionary** - every attribute, how many products use it, example
   values, and what it means.

A blank cell means **not stated in the datasheet**, never zero. Ranges are split
into `_min` / `_max`. Module power uses `Power Envelope`; partner systems often
use `Max Power Consumption`; both are kept and labelled.

---

## 5. The 30-minute call plan

| Time | Segment | What to say / do |
|---|---|---|
| 0-2 min | Frame the problem | "Your team answers the same three questions: fit, compare, where is the value. We built the answer on your own 20 datasheets." |
| 2-5 min | Show the catalog | Open the Excel. Show one row, the numeric columns, then the `Spec_Values` page citations. |
| 5-12 min | Q1 + Q2 | Spec lookup then AGX Orin 32GB vs 64GB. Let them pick the comparison. |
| 12-20 min | Q3 + Q4 | Requirement filter, then the railway recommendation. This is the "wow" moment. |
| 20-24 min | Q5 + guardrails | Ask a price question on purpose. Show the agent refusing to guess and escalating. |
| 24-28 min | Internal Sales angle | Filter to Active vs EOL; show how a rep can answer lifecycle instantly. |
| 28-30 min | Close | "This is 20 datasheets. Your real catalog is thousands. The same pipeline scales; the agent gets better as the catalog grows." |

**If the call runs short:** ask them for a real customer question from last
week and answer it live from the catalog.

**If they challenge accuracy:** open `Spec_Values` and show the exact PDF/page
behind the answer.

---

## 6. Demo queries and answers

Full transcripts are in `demo/agent_transcript.md`. Short versions for the rep:

### Q1 - Spec lookup (+ provenance)

**Ask:** "What is the memory bandwidth and max AI performance of the Jetson AGX Orin 64GB, and where is it in the datasheet?"

**Answer:** 64 GB LPDDR5, **204.8 GB/s**, **275 TOPS** (INT8 sparse), 5.3 FP32
TFLOPS. Source: p.1 of `NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf`.

**Why it lands:** the answer includes the page, so the AE can forward it
straight to a distributor.

---

### Q2 - Compare products

**Ask:** "Compare the Jetson AGX Orin 32GB and 64GB for a multi-camera vision workload."

**Answer:**

| Spec | 32GB | 64GB |
|---|---|---|
| Memory | 32 GB | 64 GB |
| Bandwidth | 204.8 GB/s | 204.8 GB/s |
| CPU / CUDA | 8 / 1,792 | 12 / 2,048 |
| TOPS | 200 (241 Super) | 275 |
| FP32 | 3.8 TFLOPS | 5.3 TFLOPS |
| Power | 15-40 W | 15-60 W |

**Recommendation:** 64GB for more memory / streams / CPU; 32GB for lower power
and cost. Bandwidth is identical, so do not sell 64GB as a bandwidth upgrade.

---

### Q3 - Filter by requirements

**Ask:** "Which fanless systems have at least 2 Ethernet ports, CAN, PoE, and start at -20 C or lower?"

**Answer:** **Vecow EAC-2100** (4x GbE, 2x PoE+, CAN, -20..65 C, Active) and
**Seeed reComputer Industrial J2012** (2x GbE, 1x PoE, CAN, -20..60 C, **EOL**).
NRU-120S matches electrically but is "Fan/Fanless" and EOL.

**Why it lands:** it filters by hard engineering constraints, not marketing
categories, and it surfaces the EOL risk automatically.

---

### Q4 - Recommend for a use case

**Ask:** "We need a rugged railway edge box with 4 GMSL2 cameras, 4 Ethernet, CAN, 9-50V input, -20 C operation, fanless. What fits?"

**Answer:** **Vecow EAC-2100** - 4x GMSL2, 4x GbE (2x PoE+), CAN, 9-50 VDC,
-20..65 C, fanless, EN50155 / EN50121-3-2, application domain railway.
**Caveat:** Xavier NX, 21 TOPS, 8 GB RAM, 16 GB storage. If they need much more
AI headroom, this catalog has no railway-certified AGX Orin box.

**Why it lands:** this is a real design-in conversation, not a keyword search.

---

### Q5 - The catalog cannot answer

**Ask:** "What is the unit price, lead time, warranty and volume discount for the Jetson AGX Orin 64GB?"

**Answer:** "I can't answer that from the datasheet catalog; it contains
technical specs only. I won't guess at commercial terms. Next step: NVIDIA
Marketplace / distributor for a quote and availability."

**Why it lands:** it shows the agent is safe in front of customers, which is
the #1 objection to a generic chatbot.

---

## 7. Use cases we identified for this company

1. **Website / distributor spec lookup** - fast, cited answers on memory,
   power, temperature, interfaces, certifications.
2. **Module selection and comparison** - 32GB vs 64GB, Orin vs Xavier, module
   vs partner system.
3. **Requirement-based filtering** - Ethernet/PoE/CAN/serial/camera count,
   temperature range, power input, lifecycle.
4. **Use-case recommendation** - railway, rugged vision, camera-heavy edge,
   low-power entry AI.
5. **Internal Sales enablement** - EOL/lifecycle, Super-mode caveats, "what can
   I safely promise" guardrails.
6. **Documentation navigation** - "where is this value in the PDF?" with page
   citations.

---

## 8. Questions I would ask the Sales rep before the call

1. Which product lines does the prospect sell most: modules, developer kits,
   or partner systems? Should the demo lead with one?
2. Do their customers ask about **price / lead time / stock** on the website
   today? If yes, what system should the agent hand off to?
3. Is **lifecycle / EOL** a sensitive topic? Should we show EOL flags openly?
4. Which competitors are they comparing against (generic chatbot vendor,
   distributor portal, internal search)? What does the generic vendor demo show?
5. Are there **region-specific certifications** or market requirements
   (EN50155, UKCA, KC, REACH) we should prioritise?
6. Do they want citations visible to end customers, or only to internal Sales?
7. Which 2-3 customer questions from last week should we rehearse live?
8. Is there a **pricing feed / PIM / PLM** we could connect after the demo?
9. Who owns the datasheets, and how often do they change? What is the update
   cadence?
10. What does success look like on Thursday: a pilot, a data-connection
    workshop, or a technical deep-dive?

---

## 9. Assumptions I made

- **Audience:** the live demo is for the Director of Applications Engineering
  and Sales; the end users are website customers and distributors. The agent is
  therefore concise and citation-first, not a deep technical debugger.
- **Scope:** only the 20 supplied datasheets. I did not add NVIDIA marketing
  claims, pricing, roadmap or stock data.
- **Manufacturer inference:** NVIDIA reference products have no
  `Identity/Manufacturer` row, so `manufacturer = NVIDIA` is inferred from the
  source brand and flagged with `manufacturer_inferred = Yes`.
- **Device type inference:** partner systems have no `Device Type` row, so they
  are labelled `Edge AI System` and flagged with `device_type_inferred = Yes`.
- **TOPS comparability:** TOPS values are quoted with their stated basis where
  available. They are not normalised across INT8/FP4/FP16 or sparse/dense.
- **Power:** module `Power Envelope` is not the same as system
  `Max Power Consumption`; I kept both rather than forcing one column.
- **Temperature:** ambient operating temperature and module junction/TTP
  limits are different; they are separate columns.
- **Currency of data:** values reflect the supplied sample datasheets, not
  live NVIDIA marketplace data.

---

## 10. Guardrails and known limitations

- **No structured commercial data.** Price, lead time, warranty, MOQ,
  discounts and stock are out of scope by design. One datasheet description
  mentions a "$249" price for a developer kit; it stays as free text and is not
  treated as a quote.
- **No live roadmap.** The agent will not speculate about future products.
- **Partner systems are sparser.** Some partner datasheets omit memory type,
  bandwidth and CPU/GPU core counts. The agent says "not stated" rather than
  inferring from the module family.
- **Super mode is separate.** If a datasheet has no Super-mode row, the agent
  does not assume one.
- **EOL is surfaced.** Seeed reComputer J2012 and Neousys NRU-120S are EOL in
  the supplied data; the agent leads with that before recommending them.
- **Citations are per value.** The `Catalog` sheet is for filtering; the
  `Spec_Values` sheet is the audit trail.

---

## 11. Why us instead of a generic chatbot

| Generic chatbot | Rapidflare product copilot |
|---|---|
| Answers from general web knowledge | Answers only from the company's datasheets |
| Cannot show where a number came from | Cites the PDF and page for every value |
| Confuses modules, kits and systems | Understands product category and compatibility |
| Hallucinates price / stock | Refuses commercial questions and escalates |
| Needs a new prompt for each product line | Same pipeline scales to thousands of datasheets |
| One chat window | A catalog your team can filter, audit and reuse |

**The close:** "The demo is 20 PDFs. The value is the pipeline: point it at
your real catalog and every customer, distributor and rep gets the same cited
answers."

---

## 12. What we would automate next

1. **Connector library** - one parser per datasheet family (NVIDIA reference,
   partner system, future IGX) with confidence scoring.
2. **Human review queue** - flag low-confidence or conflicting values before
   they reach the agent.
3. **Incremental refresh** - watch a folder / DAM / PIM, re-ingest only changed
   PDFs, keep a versioned catalog.
4. **Pricing and availability feed** - connect the commercial data the
   datasheets do not contain.
5. **Evaluation set** - a growing set of real customer questions with expected
   answers and citations, run on every catalog update.
6. **Agent telemetry** - log unanswered questions and route them back to
   Applications Engineering as content gaps.
