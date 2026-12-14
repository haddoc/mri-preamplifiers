# MRI preamplifiers

This repo collects low-noise preamplifier designs for MRI receive coils. Each design has its own directory, holding the KiCad project, simulations, bench data and notes.

| Design | Nucleus, field | Device | Status |
|---|---|---|---|
| [tl5500_13c_3t](tl5500_13c_3t/README.md) | ¹³C, 3 T (30–33 MHz) | TI TL5500 | Schematic, sourcing and layout done; matching values not yet simulated; the TL5500 itself is not stocked |
| [tav541_30mhz](tav541_30mhz/README.md) | 30 MHz, input impedance below 1 Ω | 2 × Mini-Circuits TAV1-541NM+ | Schematic, sourcing, simulation and layout done; small quantities of the transistor need a quote |

## Layout of a design

```
<design>/
  README.md            target, circuit, derivations, sourcing status, open items
  BOM.csv              generated from the schematic (bom.py); prices are qty-1, dated
  expected_pins.py     pin -> net table checked by check_design.py (from the datasheets)
  kicad/               <design>.kicad_pro / .kicad_sch (/ .kicad_pcb), sym-lib-table, fp-lib-table
  sim/                 KiCad/ngspice or RF simulations, one folder each with a README of results
  characterization/    bench data (VNA, noise figure, magnet tests), one dated folder per session
  figures/             explanatory schematic figures: .sch source + rendered .svg/.png (schematic skill)
lib/
  mri_preamp.kicad_sym shared symbols: one symbol = one orderable part, with sourcing fields
  mri_preamp.pretty/   footprints drawn from datasheet land patterns (when KiCad has none)
```

## Rules

- **Non-magnetic parts only.** No nickel-barrier terminations, no ENIG finish, no ferrite cores. Every symbol carries a `Non-magnetic` field that says why the part counts as non-magnetic, or says `UNVERIFIED` when the maker doesn't state it. `check_design.py` lists the unverified ones.
- Prices are distributor qty-1 cut tape, never reel or 1k prices.
- Datasheets are not committed. Each design's README names the revision it used.

## Tools

The scripts are in `.claude/skills/`: `part-lookup`, `kicad-board`, `kicad-sim` and `schematic`. They need KiCad 10 in `/Applications/KiCad` and Inkscape for rendering.

```bash
python3 .claude/skills/kicad-board/check_design.py --design <design>
python3 .claude/skills/kicad-board/bom.py --design <design> [--check]
python3 .claude/skills/kicad-board/render_pages.py <outdir> --design <design>
python3 .claude/skills/kicad-board/check_board.py --design <design>
python3 .claude/skills/kicad-board/render_board.py <outdir> --design <design>
python3 .claude/skills/kicad-board/symlib.py check mri_preamp
```
