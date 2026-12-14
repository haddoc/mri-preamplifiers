# TL5500 preamplifier for ¹³C at 3 T

This is a low-noise preamplifier for a ¹³C receive coil at 3 T, built around the TI TL5500. The TL5500 is a non-magnetic MRI LNA in a 4 × 4 mm QFN‑20 package, specified at 28 dB gain and NF ≤ 0.5 dB.

The starting point is the reference design in the datasheet: TI SLAS093C, Fig. 29 (schematic), Table 1 (BOM) and Fig. 30 (4‑layer PCB, 0.97 × 0.64 in). The matching networks are re-derived for 30–33 MHz. The default build runs from +5 V; an optional regulator takes +9 to +12 V instead.

**Status (2026-12-14):**
- The schematic is drawn, ERC-clean and checked against the datasheet pin tables.
- The parts are sourced as far as distributors allow; see *Sourcing*.
- The PCB is placed and routed (37.5 × 17 mm, 4 layers, all parts on top), DRC-clean and in step with the schematic: see *Layout*. Check the MCX, TL5500 and ESD footprints before ordering boards (*Footprints*).
- Nothing has been simulated or built yet.
- The matching values are a first cut: see *Matching*.

| | |
|---|---|
| Nucleus, field | ¹³C (γ/2π = 10.7084 MHz/T): 30.95 MHz at 2.89 T (Siemens "3 T"), 32.13 MHz at 3.0 T |
| Tuning range | 30–33 MHz, set by the C1 trimmer; design centre 31.5 MHz |
| Supply | About 22 mA (TL5500 I_DD 19–24 mA), on the output coax (L3) or on the 2-pin header JP3. Default: +5 V. Option: +9 to +12 V through a regulator. See *Supply options* |
| Connectors | JP1, JP2: MCX jacks, or coax soldered to the same through-hole pads. JP3: optional 2.54 mm DC header, or wires |
| Input / output | 50 Ω coil port with low input impedance for preamp decoupling (TI: Γin 0.94, phase ≈ 180°); 50 Ω output |
| Files | `kicad/tl5500_13c_3t.kicad_{pro,sch,pcb}` (1 A4 page), `BOM.csv`, `expected_pins.py`, `kicad/gen_schematic.py`, `kicad/gen_layout.py`, `figures/tl5500_preamp.{sch,svg,png}` |
| Libraries | `../lib/mri_preamp.kicad_sym`, `../lib/mri_preamp.pretty` (through the project's `sym-lib-table` / `fp-lib-table`) |

## Circuit

The circuit follows TI Fig. 29, and TI's reference designators are kept so that the datasheet's BOM and layout stay comparable.

![TL5500 preamp signal path](figures/tl5500_preamp.svg)

*Source: `figures/tl5500_preamp.sch`, rendered with the `schematic` skill. It is a hand-drawn summary; `kicad/tl5500_13c_3t.kicad_sch` is the reference.*

| Block | Parts | Notes |
|---|---|---|
| Input | JP1 (`RF_IN`) → C17 (DC block) → L1 (series) → `MATCH` → C7 → U2 pin 3 `LNA_IN` | Shunts on `MATCH`: C1 (trimmer) ∥ C20 (fixed, new), D3 (BAS70‑04 anti-parallel Schottky clamp, up to +30 dBm), D4/D5 (PIN diodes, DNP) |
| ESD | D1 on `RF_IN`, D2 on `RF_OUT` behind C8 (TPD2E001, 1.5 pF) | D1 VCC on VDD (5 V in both builds). D2 VCC floats on C14 (SLLS684I §8.2.2 option 2), and C8 keeps the coax DC off its IO pin |
| Bias | REXT (pin 17) → R6 18 Ω + R1 137 Ω → GND = 155 Ω | EN (20) to VDD, BG (16) to GND, DECAP1 (1) and DECAP2 (8): C2, C3 100 pF |
| Supply | VDD pins 6/11/15/19, each with a 1 nF capacitor at the pin (C6, C16, C10, C15); C18 bulk; L3; R7 or U1 | `VIN` comes from the output coax through L3 (a bench test then needs a bias tee), or from JP3. It feeds `VDD` through R7 or U1 |
| Output | U2 pin 13 `LNA_OUT` → L5 (load inductor to VDD); C9 (∥ C5, DNP) → R3 → `RF_OUT` → JP2 | |

### Supply options

`VIN` is the DC input (TI: VDD). `VDD` is the 5 V rail at the TL5500 (TI: VREG).

| | +5 V in (default, as on the sheet and BOM) | +9 to +12 V in |
|---|---|---|
| R7 (solder jumper, open as made) | **bridge with solder** | **leave open** |
| U1 LM317LCPK, R8 18 Ω, R9 220 Ω, R10 649 Ω, C4, C11, C12, C19 (220 nF) | not fitted | fit all eight |
| Voltage at JP2 | 4.95–5.25 V | 9–12 V |
| Voltage at JP3 (L3 not fitted) | 4.75–5.25 V | 9–12 V |
| VDD | VIN less up to 0.19 V in L3 | 1.25 V × (1 + R10/R9) + 50 µA × R10 = 4.97 V nominal |

**Never bridge R7 on a board that gets more than 5.25 V**, with or without the regulator: the TL5500's absolute maximum is 6 V.

**Coax or header, not both.** When DC comes in on JP3, leave L3 out. Otherwise L3 puts the same DC on the output coax, and on whatever is connected to it. JP3 pin 1 is +, pin 2 is ground. There is no reverse-polarity protection.

**Regulator (2026-12-14):** the LM317LCPK ($0.64) replaces the TPS715A01DRBT‑NM ($8.55). The same part is used in `tav541_30mhz`.
- **It is not stated to be non-magnetic.** TI lists a tin lead finish for the SOT‑89 package, so there is no nickel layer, but not the lead-frame alloy. Test it with a magnet. The TPS715A01DRBT‑NM is the only regulator found that its maker calls non-magnetic; it has another footprint and pinout.
- It is not a low-dropout part: it needs 2.5 V across it (SLCS144G p. 4), hence 9 V minimum in. That allows for R8, L3 and the highest output voltage.
- **Tolerance:** 4.67–5.28 V worst case for TI's older chip (reference 1.20–1.30 V), 4.75–5.22 V for the newer one, with 1 % resistors. TI ships either. The TL5500 is specified for 4.75–5.25 V.
- **Output capacitors:** none needed for stability (p. 1). C11, C12 and C18 give 0.66 µF; TI characterizes the part with 1 µF.
- **C19** bypasses the ADJ pin: less ripple and noise, and a start-up ramp with a time constant of about 0.14 ms.
- **Heat:** 0.14 W in U1 at 10 V in, 0.2 W at 12 V, so roughly 7 to 11 °C rise at 51.5 °C/W.
- **Noise:** 10 µV per volt of output, 10 Hz–10 kHz. Its effect on the preamp at 32 MHz has not been analysed.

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
- L3 = **10 µH** makes the DC-feed choke about 2 kΩ at 31.5 MHz, so it loads the 50 Ω output less than TI's 1.5 µH (about 600 Ω at 64 MHz). It is a Coilcraft 1812CS (ceramic, SRF ≥ 70 MHz, DCR ≤ 7.7 Ω). The smaller 1008CS stops at 8.2 µH, whose SRF is only 25 MHz.

**Next:** a `sim/` project that fits a TL5500 model to TI's published curves (S11 magnitude and phase, S21, S22 at both frequencies), then sweeps the match at 30–33 MHz. In parallel, ask TI for S‑parameters. Then measure S11 and S21 on the first board with a VNA, and NF with a noise source (`characterization/`).

## Sourcing (2026-12-10, L3 2026-12-13, connectors and regulator 2026-12-14)

**Rule:** every part must be non-magnetic. Each symbol's `Non-magnetic` field says why it counts as non-magnetic, or `UNVERIFIED`. Prices are DigiKey qty‑1 cut tape (`BOM.csv`), taken from page summaries, so re-check them before ordering. The known total is $21.72 for the +5 V build. Eleven lines have no price, including the MCX jacks, and three of those lines are for options that are not fitted.

| Status | Lines |
|---|---|
| **Blocker** | **TL5500RGPT‑NM**: not listed by DigiKey (‑RGPT‑NM or ‑RGPR‑NM), and TI's product page is gone (404). The datasheet itself is no longer on ti.com. E2E threads describe it as built to order. Ask TI sales for samples before anything else |
| Quote needed | Coilcraft **132‑16SMGLD**, **1008CS‑681XGLC** and **1812CS‑103XJLC**. The `L` (no-nickel) termination is sold by Coilcraft directly; DigiKey stocks at most the magnetic `R` (nickel-barrier) versions, so do not substitute those. The resistors are **IMS RC3‑0603** (137, 18, 22 Ω; 220 and 649 Ω for the regulator), as in TI's BOM: DigiKey has no non-magnetic resistor in these values (Vishay PNM and Susumu NRG stock only 0.1 % parts of 100 Ω and up). The **Samtec ASP‑142798‑01** header (JP3, optional) is not at DigiKey, and Samtec's site rate-limits scripts |
| Check | **JZ400** trimmer: in stock, but Knowles does not state it is non-magnetic. Passive Plus PPXE36000NM is the stated non-magnetic alternative. **BAS7004E6327HTSA1**: 0 in stock, and its lead frame is unpublished; test it with a magnet. D4 and D5 (MPP4201‑206) are DNP. **LM317LCPK** (U1, optional): tin lead finish, no nickel layer, but TI does not state the lead-frame alloy; test it with a magnet. **Amphenol 919‑NM109J‑51P** (JP1, JP2): the maker states it is non-magnetic; current price and stock not found |
| OK | TPD2E001DRST‑NM (TI's Table 1 says DRSR‑NM, but the orderable non-magnetic code is DRST‑NM). Knowles Syfer non-magnetic MLCCs (copper-barrier terminations): C0G for every capacitor in the RF path, X7R for decoupling |

**Changes forced by stock:**
- C7 and C17 are 0505 C0G: no non-magnetic C0G above 100 pF is made in 0603.
- C2 and C3 are C0G 0603 rather than X7R 0402.
- C14 and C18 (and C4, C11, C12, C19 of the regulator option) are 220 nF 0805 rather than 100 nF 0603.

**Footprints:**
- From KiCad's stock libraries, except three drawn from datasheets in `lib/mri_preamp.pretty`: `L_Coilcraft_132-xxSM` (Coilcraft Doc 185‑2 land pattern), `C_0505_1414Metric` (Knowles catalogue dimensions) and `MCX_Jack_Vertical_THT_5.08mm`.
- **JP1, JP2 (MCX): check before ordering boards.** The holes come from Samtec's drawing of its MCX-J-P-X-ST-TH1 (four 1.40 mm on a 5.08 mm square, centre 1.10 mm), because Amphenol's drawing of the 919‑NM109J‑51P could not be downloaded.
- U2 uses TI's RGP0020D footprint (2.7 mm exposed pad). The TL5500 datasheet has no package drawing, so check the exposed pad against TI's RGP drawing.
- U1 uses `SOT-89-3`, compared by eye with TI's PK drawing and land pattern (SLCS144G): same pitch and pin order, slightly smaller pads. The tab is pin 2, the output: do not connect it to ground.
- L3 uses `L_1812_4532Metric`; its pads cover Coilcraft's 1812CS land pattern (Doc 105-2).
- D1 and D2 use `WSON-6-1EP_3x3mm_P0.95mm`; check it against DRS0006A.

## Checks

```bash
python3 .claude/skills/kicad-board/check_design.py --design tl5500_13c_3t   # ERC, expected_pins.py (80 checks), sourcing fields
python3 .claude/skills/kicad-board/bom.py --design tl5500_13c_3t --check
python3 .claude/skills/kicad-board/render_pages.py <scratchpad>/pages --design tl5500_13c_3t
```

- **Checked by script:** ERC, the pin-to-net table (also on the board's pads), the presence of all sourcing fields, DRC, board against schematic.
- **Calculated:** the matching values, the supply options and the board's stray capacitance.
- **Simulated or measured:** nothing yet.

## Layout

![Top copper](figures/board_layout.png)

![Assembly](figures/board_assembly.png)

*Drawn by `kicad/gen_layout.py`. Most parts have no room for a silkscreen reference: use the assembly drawing (the F.Fab layer).*

The board is 37.5 × 17 mm with all parts on top. TI's reference board is 24.6 × 16.3 mm, without the MCX jacks, the regulator and the larger 32 MHz coils.

| Layer | Use |
|---|---|
| F.Cu | All parts, RF tracks, ground pour |
| In1 | Ground, unbroken except under L1 |
| In2 | VDD and VIN areas, ground |
| B.Cu | Ground only, so the board can lie flat on a shield |

**Order with this stackup:** 1.6 mm, 1 oz copper, outer prepreg 0.21 mm (7628), immersion silver or bare copper. **No ENIG: nickel is magnetic.** TI asks for 2 oz copper; 1 oz is enough for 22 mA, and at 32 MHz the current flows in the outer 12 µm anyway.

- **TL5500:** 14 tented vias in the exposed pad, as TI asks. Every ground pin also runs straight to that pad. C6, C16, C10 and C15 sit at pins 6, 11, 15 and 19; C18 is at the cold end of L5.
- **L1:** no copper under the coil on any layer, so the ground does not lower its Q. The opening runs to the board edge, so there is no closed copper ring around it.
- **Strays** (calculated from the copper areas): 2.3 pF at MATCH, which the trimmer absorbs. 1.0 pF at LNA_OUT, which moves the wanted L5 from 700 to about 685 nH, so 680 nH fits slightly better.
- Input and output are at opposite ends, and RF_IN and RF_OUT are 0.36 mm wide for 50 Ω.
- There are no mounting holes: the connectors or cables hold the board.
