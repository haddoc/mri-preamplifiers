---
name: kicad-board
description: Work on a design's KiCad schematic and on the shared symbol library from the command line. Use when the user asks to draw, change or check a design's schematic, add a part or symbol to lib/mri_preamp.kicad_sym, regenerate or update a design's BOM.csv, or look at a schematic page, or lay out, check or render a board; and after any edit to a .kicad_sch or .kicad_pcb, whoever made it.
---

# Design schematic: draw, check, BOM

Each design is `<repo>/<design>/` with its KiCad project in `kicad/` (see the repo `README.md`). Every script takes `--design <dir>`, for example `--design tl5500_13c_3t`. Without it, the script uses the design containing the current directory. The user also edits in KiCad, so the files on disk are the truth, not any script.

## Scripts

| Script | Does |
|---|---|
| `check_design.py --design D [--sch copy.kicad_sch]` | ERC (errors and warnings both fail); `<D>/expected_pins.py` (`PINS` pin → net, `SAME` pin groups, `DNP` set); the sourcing fields and footprint of every part. Reports `UNVERIFIED` non-magnetic parts. Exit 0 only if everything passes |
| `bom.py --design D [--check]`, `bom.py --design D price <MPN> <price> <stock> "<lead>"` | Regenerates `<D>/BOM.csv` from the netlist and keeps the prices, statuses and notes already in the file |
| `render_pages.py <outdir> --design D [--area x0,y0,x1,y1 --dpi N] [--sch copy]` | Each page as a PNG, to look at with Read |
| `netlist.py --design D [ref …]` | Prints every net. As a library: `board_netlist(sch)` |
| `schgen.py` (library) | Writes a new sheet from a Python description. Example: `tl5500_13c_3t/kicad/gen_schematic.py` |
| `symlib.py check / list [nick]`, and as a library | Adds parts to `lib/<nick>.kicad_sym` with the sourcing fields, including `Non-magnetic` |
| `pcbgen.py` (library) | Writes a 4-layer board from a Python description: placement, tracks, planes, stitching. Run with KiCad's own Python (path in the file). Examples: `<design>/kicad/gen_layout.py` |
| `check_board.py --design D [--pcb copy]` | DRC (errors and warnings both fail), unconnected items, board against schematic |
| `render_board.py <outdir> --design D [--pcb copy] [--figures]` | Every copper layer, the assembly drawing and the 3D view as PNGs; `--figures` updates the two in the README |
| `design.py` | Locates a design's paths; `kicad-cli` and Inkscape paths |

One-off scripts, copies of projects and PNGs go in the scratchpad.

## After any change

```bash
python3 .claude/skills/kicad-board/check_design.py --design D
python3 .claude/skills/kicad-board/bom.py --design D --check
python3 .claude/skills/kicad-board/render_pages.py <scratch>/pages --design D
```

- Look at the render for text on wires, overlapping parts or labels, content under the title block, and wires running through pins.
- **A failure from a deliberate change:** update `expected_pins.py` in the same edit and tell the user. Never loosen a check just to make it pass.
- Update the design's README (circuit table, derivations, sourcing) and the notes on the sheet.

## Changing a schematic

1. **KiCad must not have the project open.** Check for `~*.lck` files.
2. **Work on a copy, and mirror the repo layout.** The project's `sym-lib-table` points at `${KIPRJMOD}/../../lib`, so copy `<D>/` and `lib/` side by side into the scratchpad. Run `check_design.py --sch <copy>` and `render_pages.py --sch <copy>`, then copy the result back.
3. **An existing sheet:** edit it in place with `kicad-sim/schedit.py` (`dump`, `set_prop`, `clone`, `add`, `wire`, `label`, `remove_wires`). A generator script such as `gen_schematic.py` may be re-run only while nobody has edited the sheet in KiCad.
4. **A new sheet:** use `schgen.py`. Call `set_project(project, root_uuid)` first. Coordinates are on the 1.27 mm grid. `rh` places a horizontal part (pin 1 on the left), `rv` a vertical part (pin 1 on top). `S.pwr(pt, "GND")` adds a stub and a power symbol.
5. **Parts** come from `mri_preamp:` only; only `power:` symbols and `PWR_FLAG` come from KiCad's libraries. Add a missing part first (below).
6. **Supplies fed through an inductor or a connector** (VDD through L3, for example) need a `PWR_FLAG`, or ERC reports `power_pin_not_driven`.

## Rules that cost time

- Wires connect only at coincident endpoints or junctions. Collinear wires that overlap do merge, so keep unrelated rows on different y.
- Use one name per net. End each wire at its label.
- Run ERC on the root sheet.
- **A library edit does not reach a schematic.** Each sheet embeds its own copy of the symbol and of every field. Regenerate the sheet (if no one has edited it in KiCad) or use Update Symbols from Library in KiCad.
- Text on rotated two-pin parts: `schgen` handles it. Check anything else in the render, and hide long values (`show_value=False`) with a note on the sheet instead.
- `schedit.py` cannot move a label: edit its `(at x y angle)` as text.

## Boards

- `gen_layout.py` overwrites the board: re-run it only while nobody has edited the board in KiCad.
- After any change, run `check_board.py` and look at every copper layer. DRC does not see a plane cut in two, a capacitor without its own ground via, or a ground pour that shorts a controlled source lead.
- Decoupling vias pierce the planes on In2: check that a row of them does not cut VIN or VDD.

## Adding a part to the library

1. Source it with the `part-lookup` skill: an orderable non-magnetic MPN, the supplier PN, the qty‑1 price, stock and lead time, and the non-magnetic basis.
2. Read the pinout from the datasheet of that exact package.
3. Add it with `symlib.py` from a scratchpad script. Use `finish(stock("Device", "C"), name, {...}, sourcing(..., nonmag="..."))`, or `ic(...)` for a part with no stock symbol. Then `install("mri_preamp", [...])`.
4. **Footprint:** take it from KiCad's stock libraries and check it against the package drawing. If KiCad has none, draw it from the datasheet's land pattern into `lib/mri_preamp.pretty` (see the two there), never from memory. Check it with `kicad-cli fp export svg`.
5. Run `symlib.py check mri_preamp`, then look at the symbol (`kicad-cli sym export svg`).
6. After the part is on a schematic, run `bom.py --design D`, then `bom.py … price …`, and fill in Group, Function, Status and Notes.
