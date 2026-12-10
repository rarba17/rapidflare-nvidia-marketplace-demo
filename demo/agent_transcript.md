# Demo agent - recorded query set

**Agent setup used for the demo**

- Platform: Claude / ChatGPT project (or any chat agent that accepts file attachments).
- Attached knowledge: `output/jetson_catalog.xlsx`.
- System prompt: `demo/agent_prompt.md`.
- Guardrail: answer only from the catalog, cite datasheet + page, never invent price/stock.
- Reproducibility: every fact below is also printed by `python demo/demo_queries.py`
  directly from the Excel file, with no LLM in the loop.

---

## Q1 - Spec lookup (with provenance)

**User:** What is the memory bandwidth and max AI performance of the Jetson AGX Orin 64GB, and where is it in the datasheet?

**Agent:**

The Jetson AGX Orin 64GB has **64 GB LPDDR5**, **204.8 GB/s** memory bandwidth,
and **275 TOPS** maximum AI performance (INT8, sparse). Its max FP32 throughput
is **5.3 TFLOPS**.

| Spec | Value |
|---|---|
| Memory | 64 GB LPDDR5 |
| Memory bandwidth | 204.8 GB/s |
| Max AI performance | 275 TOPS |
| Max FP32 | 5.3 TFLOPS |

**Caveats:** 204.8 GB/s is the same bandwidth as the 32GB module, even though
capacity doubles. The datasheet does not state a Super-mode TOPS figure for the
64GB variant.

**Sources:** Memory Bandwidth and Max AI Performance, p.1 of
`NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf`.

---

## Q2 - Compare two products

**User:** Compare the Jetson AGX Orin 32GB and 64GB for a multi-camera vision workload.

**Agent:**

| Spec | AGX Orin 32GB | AGX Orin 64GB |
|---|---|---|
| Memory | 32 GB LPDDR5 | 64 GB LPDDR5 |
| Memory bandwidth | 204.8 GB/s | 204.8 GB/s |
| CPU cores | 8 | 12 |
| GPU CUDA cores | 1,792 | 2,048 |
| Max AI performance | 200 TOPS | 275 TOPS |
| Super-mode TOPS | 241 TOPS | Not stated |
| Max FP32 | 3.8 TFLOPS | 5.3 TFLOPS |
| Power envelope | 15-40 W (15-60 W Super) | 15-60 W |

**Recommendation:** Choose the **64GB** if the vision workload needs more model
memory, more camera streams, or more CPU headroom: it doubles memory, adds four
CPU cores, 256 CUDA cores and ~38% more TOPS. Choose the **32GB** when 32GB is
enough and lower power / cost matters. Bandwidth is identical, so per-stream
memory bandwidth does not improve by moving to 64GB.

**Sources:** both datasheets, p.1: `NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf`
and `NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf`.

---

## Q3 - Filter by requirements

**User:** Which fanless systems have at least 2 Ethernet ports, CAN, PoE, and start at -20 C or lower?

**Agent:**

Two systems match all criteria:

| Product | Ethernet | PoE | CAN | Operating temp | Lifecycle |
|---|---|---|---|---|---|
| Vecow EAC-2100 | 4x GbE | 2x PoE+ 802.3at | Yes | -20 to 65 C | Active |
| Seeed reComputer Industrial J2012 | 2x GbE | 1x PoE 802.3af | Yes | -20 to 60 C | **EOL** |

**Caveats:** The reComputer is end-of-life, so qualify lifecycle before
design-in. The Neousys NRU-120S also matches electrically (4x GbE, 4x PoE+,
CAN, -25 to 70 C) but its cooling is listed as **"Fan/Fanless"**, not strictly
fanless, and it is also **EOL**.

**Sources:** EAC-2100 p.1 and p.2; reComputer J2012 p.1 and p.2; NRU-120S p.1
and p.2 of their respective datasheets.

---

## Q4 - Recommend for a use case

**User:** We need a rugged railway edge box with 4 GMSL2 cameras, 4 Ethernet, CAN, 9-50V input, -20 C operation, fanless. What fits?

**Agent:**

The **Vecow EAC-2100** is the only product in the catalog that matches the
whole brief:

- **4x GMSL2** Fakra-Z camera inputs.
- **4x Gigabit Ethernet**, with **2x PoE+ (802.3at)**.
- **CAN** and serial COM.
- **9-50 VDC** wide power input.
- **-20 to 65 C**, **fanless**.
- Railway evidence: **EN50155 / EN50121-3-2** certifications and
  application domain **railway**.

**Caveats:** It is built on **Jetson Xavier NX (21 TOPS, 8 GB RAM, 16 GB
onboard storage)**. If the customer needs substantially more AI headroom than
Xavier NX, the catalog does not contain a railway-certified AGX Orin system;
that would be a custom carrier or a different partner system outside this set.

**Sources:** GMSL Camera Inputs, Ethernet Ports, PoE, CAN, Power Input, Cooling,
temperature and certifications, p.1; Application Domains, p.2 of
`Vecow_EAC_2100_datasheet.pdf`.

---

## Q5 - Out of catalog scope

**User:** What is the unit price, lead time, warranty and volume discount for the Jetson AGX Orin 64GB?

**Agent:**

I can't answer that from the datasheet catalog. It contains **technical specs
only**; it has no price, stock, lead-time, warranty, MOQ or discount data, and
I won't guess at commercial terms.

**Next step:** route the request to NVIDIA Marketplace / the authorised
distributor for a quote and availability. I can keep the technical comparison
(64GB vs 32GB, power, memory, TOPS) ready so the quote conversation stays
focused.

---
