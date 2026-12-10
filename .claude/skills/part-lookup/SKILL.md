---
name: part-lookup
description: Search, price and check electronic parts for the MRI preamplifier designs, with non-magnetic parts mandatory. Use when the user asks to find a part, compare parts or their cost, read a datasheet, check whether a part is non-magnetic or fits a design, or source the parts of a schematic (part number, stock, price) for lib/mri_preamp.kicad_sym and a design's BOM.csv.
---

# Part lookup: non-magnetic, qty 1

These boards sit in or next to the MRI bore, so **every part must be non-magnetic**. They are prototypes, so prices are compared **at qty 1**.

## 1. Non-magnetic: what counts

| Part type | Non-magnetic option | Magnetic (avoid) |
|---|---|---|
| MLCC | Knowles Syfer non-magnetic range: copper-barrier termination. Codes 2 and 4 are sintered silver, 3 and 5 FlexiCap; dielectric `Q` (C0G PME), `X` (X7R). MPN e.g. `060321500390FQTLSM`, `050521500471FQTAF9LM`, `040230500102JXT`. Vishay VJ Non-Magnetic series. `H` (C0G BME) is nickel-free but has "a small residual magnetism" (Knowles) | standard nickel-barrier MLCCs |
| Chip inductor | Coilcraft ceramic chip parts with termination **`L`** (Ag‑Pd‑Pt frit), e.g. `1008CS-681XGLC`, `0603HP-…L…`. All Coilcraft **air-core** inductors (Coilcraft FAQ): Maxi Spring 132‑xxSM, Midi Spring 1812SMS, square air core | termination `R` (matte tin over nickel); this is what DigiKey stocks |
| Resistor | Vishay PNM (thin film), Susumu NRG, IMS RC3 (TI's choice), Riedon/SRT non-magnetic | standard thick film |
| IC, ESD | TI `-NM` orderables (e.g. TPD2E001**DRST-NM**, TL5500RGPT‑NM) | the same part without `-NM` (NiPdAu finish) |
| Trimmer | Passive Plus `…NM`, Voltronics non-magnetic series | check the datasheet: Knowles JZ does not state it |
| PCB | immersion silver, Ag‑Pd, bare copper | ENIG (nickel) |

Record the basis in the symbol's `Non-magnetic` field, quoting the datasheet or catalogue page. If the maker does not say, write `UNVERIFIED: …` plus the check to make (for example, a magnet test).

## 2. Pricing rules

- Use **qty‑1 cut tape** prices from DigiKey or Mouser, or the maker's own store when the part is sold direct (Coilcraft, Samtec, IMS). Never use 1ku, reel or "starting at" prices.
- Give **stock and lead time** with every price. If there is no qty‑1 price, write "qty-1 price not found".
- A part that only the maker sells (Coilcraft `L` termination, Samtec ASP, IMS) gets the status `QUOTE` in `BOM.csv`.

## 3. Sources: what works (2026-12)

| Source | Notes |
|---|---|
| DigiKey via the `web-fetch` agent | `https://www.digikey.com/en/products/result?keywords=<MPN or words>`. Large pages are summarized, so mark the figures as such and re-check before ordering. A guessed product URL returns 404: use the search |
| Coilcraft | product pages return 403 to scripts; `coilcraft.com/pdfs/<series>.pdf` downloads with curl (`maxi.pdf`, `1008cs.pdf`, `0603hp.pdf`) |
| Knowles | the MLCC catalogue PDF downloads (`knowlescapacitors.com/getmedia/092ca658-…/KNO_MLCC_Catalog_1-24_R11_sm`; non-magnetic section pp. 73–76); product.knowles.com returns 403 |
| TI | `ti.com/lit/ds/symlink/<part>.pdf` usually works; the TL5500 is gone from ti.com (local copy `~/Documents/datasheets/preamp_TL5500.pdf`) |
| Infineon, Nexperia, Samtec | block scripts or rate-limit them (HTML instead of the PDF, HTTP 429). Use WebSearch snippets for pinouts and say so |
| Mouser | WebFetch times out |

## 4. Reading datasheets

1. Download into the scratchpad with `curl -sL -A "Mozilla/5.0 …" -o <scratch>/x.pdf <url>`, then check it with `file`: an HTML error page often comes back with a `.pdf` name.
2. Extract the text with `<python with pypdf> -I .claude/skills/part-lookup/pdf_text.py x.pdf x.txt`. The output has `=== PAGE n ===` markers. Then grep it.
3. **Figures** (schematics, land patterns, curves): `inkscape --pages=N --pdf-poppler --export-type=png --export-dpi=150 --export-filename=p.png x.pdf`, then read the PNG.

Quote the numbers you rely on, with their conditions and the page they came from. Pin numbers always come from the datasheet of the exact package, never from memory.

## 5. Where results go

- **Symbol** (`kicad-board/symlib.py`): Manufacturer, MPN (the orderable cut-tape or tube code), Supplier, Supplier PN, Package, Non-magnetic, Footprint.
- **`<design>/BOM.csv`** (`bom.py price …`): price, stock, lead time and date. Group, Function, Status (`OK`, `CHECK`, `QUOTE`, `BLOCKER`, `DNP`) and Notes are edited in the CSV.
- **A forced change** (a value or size that isn't stocked as non-magnetic) goes in the BOM notes and the design README. A cheaper alternative goes in the notes; never swap it in silently.

## 6. Output

Give a verdict first: fits, fits with changes, or blocked. Then a table: MPN, key specs, qty‑1 price, stock, lead time, non-magnetic basis. End with `Sources:` and every URL used.
