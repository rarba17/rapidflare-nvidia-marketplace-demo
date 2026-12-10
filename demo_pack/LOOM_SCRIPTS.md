# Loom scripts

Two recordings, about 5 minutes each. Keep the screen on the artifact you are
describing, and let the catalog / agent do the talking.

---

## Loom 1 - Walkthrough for Rapidflare (~5 min)

**Goal:** show judgement, not just code. Cover approach, what did not work, and
what you would automate.

| Time | On screen | Say |
|---|---|---|
| 0:00-0:25 | Repo README / file tree | "This is the NVIDIA Marketplace demo. Twenty datasheets in, one Excel catalog out, and a product agent on top. I'll cover the approach, where it broke, and what I'd automate." |
| 0:25-1:15 | One PDF next to `Spec_Values` | "I read the PDFs first, not the code. They are three-column spec tables with a product header. The agent needs identity, compute, memory, power, thermal, I/O, connectivity, compliance and lifecycle - because those are the questions engineers and distributors actually ask: fit, compare, where is the value. I kept every raw attribute too, so nothing is lost." |
| 1:15-2:10 | `Catalog` sheet | "The catalog is deliberately two-layered. `Catalog` is one wide row per product, with normalized numeric columns such as `memory_gb`, `max_ai_tops`, `power_envelope_max_w` and `operating_temp_min_c`, so filtering is exact. `Spec_Values` is the audit trail: one row per value with source PDF and page. The wide sheet is for the agent; the long sheet is for trust." |
| 2:10-2:55 | `Spec_Dictionary` / blank cells | "The hard part is uneven data. Some specs only apply to partner systems - GMSL cameras, IP rating, drive bays. I union the columns, leave blanks where the datasheet says nothing, and never treat blank as zero. Ranges split into min/max. Module power and system power stay separate, because they mean different things." |
| 2:55-3:40 | `demo/agent_prompt.md` + transcript | "The agent is a prompt plus the catalog, not fine-tuning. It must answer only from the catalog, cite the page, distinguish modules from kits from systems, explain TOPS basis and Super mode, lead with EOL risk, and escalate price or lead time instead of guessing. The five queries cover lookup, compare, filter, recommend and out-of-scope." |
| 3:40-4:25 | Code: `extract.py`, `schema.py` | "What did not work: PDF text wraps attributes and values across lines, so naive line splitting breaks. I solved it with column-position slicing and continuation handling. Partner datasheets are much sparser than NVIDIA ones, so the agent must say 'not stated'. Manufacturer and device type needed deterministic inference for reference products and partner systems, and I flagged those as inferred. Units and benchmark bases are the other trap: TOPS is not comparable across INT8, FP4, sparse and dense without the basis." |
| 4:25-5:00 | README automation section | "At scale I would not hand-write 20 parsers. I'd build a parser library per datasheet family, confidence-score every extracted value, put low-confidence values in a human review queue, re-ingest only changed PDFs, connect a pricing/availability feed, and keep a growing evaluation set of real customer questions. That is the difference between a demo and a product." |

**Recording tips**

- Keep the cursor moving to the exact sheet/column you mention.
- Do not read code line by line; point at the two or three functions that carry
  the idea.
- Say "blank means not stated" out loud; it is the most important data-quality
  decision in the build.

---

## Loom 2 - Simulated live demo for the prospect (~5 min)

**Goal:** make it feel like their tool, on their products, solving their day.

| Time | On screen | Say |
|---|---|---|
| 0:00-0:30 | Agent chat + catalog | "Thanks for the time. I'm going to show the product copilot on your own 20 NVIDIA Jetson and partner datasheets. Three things: what it answers, how it proves it, and where it stops." |
| 0:30-1:10 | Catalog `README` / `Catalog` | "Your Applications Engineers answer three questions all day: does this part fit, how does it compare, and where is that value in the datasheet. Your customers hit the same wall on the website and email instead. We turned the datasheets into a catalog the agent can filter and cite." |
| 1:10-1:55 | Q1 in agent | "Let me start with a lookup. 'What is the memory bandwidth and max AI performance of the AGX Orin 64GB, and where is it in the datasheet?' It answers 204.8 GB/s and 275 TOPS, and cites page 1 of the 64GB datasheet. That citation is the difference between a chatbot and a tool your team can forward to a distributor." |
| 1:55-2:40 | Q2 in agent | "Now a comparison a customer would actually ask: 32GB versus 64GB for multi-camera vision. It shows memory, bandwidth, CPU, CUDA cores, TOPS, FP32 and power. It also catches the trap: bandwidth is identical at 204.8 GB/s, so 64GB is a capacity and compute upgrade, not a bandwidth upgrade." |
| 2:40-3:30 | Q3 in agent | "Now hard requirements: fanless, two or more Ethernet, CAN, PoE, -20 C or lower. It returns the Vecow EAC-2100 and the Seeed reComputer - and it flags the reComputer as EOL. That is internal Sales value: the rep sees lifecycle risk before quoting." |
| 3:30-4:15 | Q4 in agent | "Here is the design-in question. Railway box, four GMSL2 cameras, four Ethernet, CAN, 9-50 volts, -20 C, fanless. It recommends the Vecow EAC-2100 and shows the evidence: EN50155, EN50121-3-2, railway domain, 4 GMSL2, 4 Ethernet, 2 PoE+. It also gives the caveat: Xavier NX, 21 TOPS, 8 GB. No overselling." |
| 4:15-4:40 | Q5 in agent | "And the test every generic vendor fails. 'What is the price and lead time?' It says: not in the datasheet, I won't guess, route to Marketplace or the distributor. That is what makes it safe to put in front of your customers." |
| 4:40-5:00 | Close on catalog scope | "This is 20 datasheets. Your real catalog is thousands. The pipeline is the product: point it at your data, and every customer, distributor and rep gets the same cited answer. That is why this scales beyond a demo." |

**Objection handling (keep in your back pocket)**

- **"How do we know it is right?"** Open `Spec_Values`, show the value, the PDF
  and the page. Invite them to pick a spec and check it live.
- **"What about price and stock?"** It deliberately refuses; connect a
  commercial feed as phase two.
- **"Our datasheets are messier."** That is the point of the confidence-scored
  parser library and human review queue; the demo layout is the easy case, the
  pipeline is designed for the hard case.
- **"Why not a generic chatbot?"** Generic models cannot cite your page, cannot
  distinguish a module from a box, and will invent a lead time. This one is
  grounded in your catalog.

**Recording tips**

- Speak to the prospect, not the camera. Use "your datasheets", "your
  Applications Engineers", "your customers".
- Pause for one second after each answer so the result is readable.
- End on the scaling line, not on a feature list.
