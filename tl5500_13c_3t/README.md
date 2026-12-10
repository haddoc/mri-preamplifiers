# TL5500 preamplifier for ¹³C at 3 T

This is a low-noise preamplifier for a ¹³C receive coil at 3 T, built around the TI TL5500. The TL5500 is a non-magnetic MRI LNA in a 4 × 4 mm QFN‑20 package, specified at 28 dB gain and NF ≤ 0.5 dB.

The starting point is the reference design in the datasheet: TI SLAS093C, Fig. 29 (schematic), Table 1 (BOM) and Fig. 30 (4‑layer PCB, 0.97 × 0.64 in). It is used in its +5 V form, with the matching networks re-derived for 30–33 MHz.

**Status (2026-12-10):**
- The schematic is drawn, ERC-clean and checked against the datasheet pin tables.
- The parts are sourced as far as distributors allow; see *Sourcing*.
- Nothing has been simulated, laid out or built yet.
- The matching values are a first cut: see *Matching*.

| | |
|---|---|
| Nucleus, field | ¹³C (γ/2π = 10.7084 MHz/T): 30.95 MHz at 2.89 T (Siemens "3 T"), 32.13 MHz at 3.0 T |
| Tuning range | 30–33 MHz, set by the C1 trimmer; design centre 31.5 MHz |
| Supply | +5 V ± 5 % only, about 22 mA (TL5500 I_DD 19–24 mA), fed through the output coax (L3) |
| Input / output | 50 Ω coil port with low input impedance for preamp decoupling (TI: Γin 0.94, phase ≈ 180°); 50 Ω output |
| Files | `kicad/tl5500_13c_3t.kicad_{pro,sch}` (1 A4 page), `BOM.csv`, `expected_pins.py`, `kicad/gen_schematic.py`, `figures/tl5500_preamp.{sch,svg,png}` |
| Libraries | `../lib/mri_preamp.kicad_sym`, `../lib/mri_preamp.pretty` (through the project's `sym-lib-table` / `fp-lib-table`) |

## Circuit

The circuit follows TI Fig. 29, and TI's reference designators are kept so that the datasheet's BOM and layout stay comparable.

![TL5500 preamp signal path](figures/tl5500_preamp.svg)

*Source: `figures/tl5500_preamp.sch`, rendered with the `schematic` skill. It is a hand-drawn summary; `kicad/tl5500_13c_3t.kicad_sch` is the reference.*

| Block | Parts | Notes |
|---|---|---|
| Input | JP1 pin 3 (`RF_IN`) → C17 (DC block) → L1 (series) → `MATCH` → C7 → U2 pin 3 `LNA_IN` | Shunts on `MATCH`: C1 (trimmer) ∥ C20 (fixed, new), D3 (BAS70‑04 anti-parallel Schottky clamp, up to +30 dBm), D4/D5 (PIN diodes, DNP) |
| ESD | D1 on `RF_IN`, D2 on `RF_OUT` behind C8 (TPD2E001, 1.5 pF) | D1 VCC on VDD. D2 VCC floats on C14 (SLLS684I §8.2.2 option 2), and C8 keeps the coax DC off its IO pin |
| Bias | REXT (pin 17) → R6 18 Ω + R1 137 Ω → GND = 155 Ω | EN (20) to VDD, BG (16) to GND, DECAP1 (1) and DECAP2 (8): C2, C3 100 pF |
| Supply | VDD pins 6/11/15/19, each with a 1 nF capacitor at the pin (C6, C16, C10, C15); C18 bulk | L3 brings VDD in from the output coax. A bench test needs a bias tee |
| Output | U2 pin 13 `LNA_OUT` → L5 (load inductor to VDD); C9 (∥ C5, DNP) → R3 → `RF_OUT` → JP2 pin 3 | |

**Left out compared with TI's +10 V build:**
- U1 (TPS715A01‑NM), R7–R10, C4, C11, C12 and C19 (the LDO and its parts);
- R7, the 0 Ω link from VDD to VREG: with +5 V only, VDD and VREG are one net, `VDD`.

TI says C15 becomes 1 nF in the +5 V build, and it does here.

**Connector pinout (assumption):** JP1 and JP2 are drawn with pin 3 as signal and pins 1, 2, 4 and 5 as ground. This is read from TI's layout, where the larger middle pad is the signal. TI supplies the Gerbers and schematic on request; check the pinout against them.

## Matching: first cut, not yet simulated or measured

The TL5500 is characterized only at 63.87 MHz and 127.74 MHz, with TI's matching networks. Its gain is broadband (Fig. 3, 1–1000 MHz), but NF, Γopt and the input and output impedances at 32 MHz are not published, and neither are S‑parameters.

The values here come from what TI's two columns have in common, carried down to 31.5 MHz. They assume that the IC's port impedances move between 64 and 32 MHz the way they do between 128 and 64 MHz, and **that assumption is untested**.

**Input** (series L1 from 50 Ω, then shunt C1 at `MATCH`) is an L network that raises 50 Ω to R_p = 50 (1 + Q²):

| | 3 T (TI) | 1.5 T (TI) | 31.5 MHz (here) |
|---|---|---|---|
| L1 | 82 nH → X = 65.8 Ω (Q 1.32) | 150 nH → 60.2 Ω (Q 1.20) | **307 nH** → 60.8 Ω (Q 1.22) |
| R_p, X_C1 | 137 Ω, 104 Ω → 12 pF (trim 2–10 pF + parasitics) | 122 Ω, 102 Ω → 24.5 pF (trim 8–40 pF) | 124 Ω, 102 Ω → **≈ 50 pF**: C20 22 pF ∥ C1 8–40 pF = 30–62 pF. The ±2 % of the 31–32 MHz band moves the need by ±1 pF |
| C7 | 100 pF → 12.5 Ω | 220 pF → 11.3 Ω | **470 pF** → 10.7 Ω |
| C17 | 180 pF → 6.9 Ω | 470 pF → 5.3 Ω | **820 pF** → 6.2 Ω (1 nF not stocked non-magnetic) |

L1 is a Coilcraft air-core part, as in TI's design, because its loss adds straight to the noise figure. The 132‑16SM has Q ≈ 90 at 32 MHz (Doc 185‑2 curve), so R ≈ 0.7 Ω against 50 Ω, about 0.06 dB. A 1008CS ceramic chip inductor (Q ≈ 35) would cost about 0.15 dB.

**Output** (shunt L5 at the pin, then series C9 into R3 + 50 Ω):
- Both TI columns give the same IC output capacitance: L5 ∥ (C9 + R3 + 50 Ω) resonates with **C_out ≈ 6.6 pF** at both frequencies, at R_p ≈ 300–340 Ω.
- Here: C9 = **39 pF** (X 130 Ω, Q 1.80) into 72 Ω gives R_p ≈ 305 Ω and X_p ≈ 170 Ω. In parallel with C_out (765 Ω) this asks for X_L5 ≈ 139 Ω, or 700 nH.
- **L5 = 680 nH** is the nearest stocked 1008CS value. C5 (DNP, 10 pF) and the L5 value are the trim points.
- R3 stays at 22 Ω (TI: 18 Ω at 3 T, 22 Ω at 1.5 T).
- L3 = **3.3 µH** keeps the DC-feed choke at about 650 Ω at 31.5 MHz; TI used 1.5 µH, about 600 Ω at 64 MHz.

**Next:** a `sim/` project that fits a TL5500 model to TI's published curves (S11 magnitude and phase, S21, S22 at both frequencies), then sweeps the match at 30–33 MHz. In parallel, ask TI for S‑parameters. Then measure S11 and S21 on the first board with a VNA, and NF with a noise source (`characterization/`).

## Sourcing (2026-12-10)

**Rule:** every part must be non-magnetic. Each symbol's `Non-magnetic` field says why it counts as non-magnetic, or `UNVERIFIED`. Prices are DigiKey qty‑1 cut tape (`BOM.csv`), taken from page summaries, so re-check them before ordering. The known total is $21.72 with 8 lines unpriced.

| Status | Lines |
|---|---|
| **Blocker** | **TL5500RGPT‑NM**: not listed by DigiKey (‑RGPT‑NM or ‑RGPR‑NM), and TI's product page is gone (404). The datasheet itself is no longer on ti.com. E2E threads describe it as built to order. Ask TI sales for samples before anything else |
| Quote needed | Coilcraft **132‑16SMGLD**, **1008CS‑681XGLC** and **1008CS‑332XJLC**. The `L` (no-nickel) termination is sold by Coilcraft directly; DigiKey stocks only the magnetic `R` (nickel-barrier) versions, so do not substitute those. The resistors are **IMS RC3‑0603** (137, 18, 22 Ω), as in TI's BOM: DigiKey has no non-magnetic resistor in these values (Vishay PNM and Susumu NRG stock only 0.1 % parts of 100 Ω and up). The **Samtec ASP‑142798‑01** header is not at DigiKey, and Samtec's site rate-limits scripts |
| Check | **JZ400** trimmer: in stock, but Knowles does not state it is non-magnetic. Passive Plus PPXE36000NM is the stated non-magnetic alternative. **BAS7004E6327HTSA1**: 0 in stock, and its lead frame is unpublished; test it with a magnet. D4 and D5 (MPP4201‑206) are DNP |
| OK | TPD2E001DRST‑NM (TI's Table 1 says DRSR‑NM, but the orderable non-magnetic code is DRST‑NM). Knowles Syfer non-magnetic MLCCs (copper-barrier terminations): C0G for every capacitor in the RF path, X7R for decoupling |

**Changes forced by stock:**
- C7 and C17 are 0505 C0G: no non-magnetic C0G above 100 pF is made in 0603.
- C2 and C3 are C0G 0603 rather than X7R 0402.
- C14 and C18 are 220 nF 0805 rather than 100 nF 0603.

**Footprints:**
- From KiCad's stock libraries, except two drawn from datasheets in `lib/mri_preamp.pretty`: `L_Coilcraft_132-xxSM` (Coilcraft Doc 185‑2 land pattern) and `C_0505_1414Metric` (Knowles catalogue dimensions).
- U2 uses TI's RGP0020D footprint (2.7 mm exposed pad). The TL5500 datasheet has no package drawing, so check the exposed pad against TI's RGP drawing.
- D1 and D2 use `WSON-6-1EP_3x3mm_P0.95mm`; check it against DRS0006A.

## Checks

```bash
python3 .claude/skills/kicad-board/check_design.py --design tl5500_13c_3t   # ERC, expected_pins.py (70 checks), sourcing fields
python3 .claude/skills/kicad-board/bom.py --design tl5500_13c_3t --check
python3 .claude/skills/kicad-board/render_pages.py <scratchpad>/pages --design tl5500_13c_3t
```

- **Checked by script:** ERC, the pin-to-net table, and the presence of all sourcing fields.
- **Calculated:** the matching values.
- **Simulated or measured:** nothing yet.

## Layout notes (from TI, for the PCB step)

- Four layers: top signal, GND, power, bottom. FR4, 2 oz copper, immersion silver or Ag‑Pd finish (no ENIG: nickel is magnetic).
- Pour ground on the top layer, stitched with many vias. Put 14 tented vias in the U2 exposed pad.
- Follow TI's placement of the L and C parts closely. TI's Gerbers are available on request.
