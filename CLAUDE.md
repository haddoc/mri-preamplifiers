# CLAUDE.md

This is a collection of MRI receive preamplifier designs, one directory per design. `README.md` has the layout of a design directory and the rules. Each design's `README.md` is the source of truth for its circuit, matching derivation, sourcing status and open items: read it before changing that design.

## Rules that matter

- **Every part must be non-magnetic.** That rules out nickel-barrier terminations (Coilcraft termination `R`, standard MLCCs), ENIG, and ferrite. The non-magnetic options are:
  - Coilcraft termination `L`, and all Coilcraft air-core inductors;
  - Knowles Syfer copper-barrier MLCCs;
  - TI `-NM` packages;
  - Vishay PNM and Susumu NRG resistors.

  Each symbol in `lib/mri_preamp.kicad_sym` carries a `Non-magnetic` field: the reason it counts as non-magnetic, or `UNVERIFIED: …`. Never swap in a part with a nickel-barrier termination because it is in stock.
- **Parts come from `lib/mri_preamp.kicad_sym`** (one symbol per orderable part, with sourcing fields), added with `.claude/skills/kicad-board/symlib.py`. Only `power:` symbols and `PWR_FLAG` come from KiCad's own libraries.
- **Prices are distributor qty-1 cut tape** (`part-lookup` skill). Price, stock and lead time live in `<design>/BOM.csv`, never in the symbol.
- **After any schematic change**, run `check_design.py --design <d>`, `bom.py --design <d> --check` and `render_pages.py`, and look at the render. Keep `expected_pins.py` in step: its pin numbers come from datasheets.
- Never regenerate a sheet that has been edited in KiCad. Edit it in place with `kicad-sim/schedit.py`. KiCad must not have the project open: look for `~*.lck` files.
- Say plainly what was checked by script, what was calculated, what was simulated and what was measured.

## Tools

- `kicad-cli`: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` (not on PATH).
- Inkscape: `/Applications/Inkscape.app/Contents/MacOS/inkscape`. It renders SVG, and PDF pages with `--pages=N --pdf-poppler`; pdftoppm is not installed.
- `pypdf` is not in the system Python. Run `part-lookup/pdf_text.py` with a Python that has it, for example the `../spinprobe/.venv` interpreter, with `-I`.
