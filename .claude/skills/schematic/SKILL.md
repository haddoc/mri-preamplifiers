---
name: schematic
description: Draw a circuit schematic figure (SVG + PNG) from a text description. Use when the user asks to draw, redraw or update a schematic or application circuit, when an ASCII-art or prose circuit in the docs is hard to read, or when a <design>/figures/*.sch file has changed.
---

# Schematic: text → figure

Each circuit figure has a text source, `<design>/figures/<name>.sch`, which is a list of hand-placed drawing commands. `render.py` turns it into `<name>.svg` and `<name>.png` next to it:

```bash
python3 .claude/skills/schematic/render.py tl5500_13c_3t/figures/<name>.sch
```

There is no auto-layout or netlist. You place every part and wire, which is what keeps the result readable. These are explanatory figures for the docs, not a KiCad schematic.

Example: `tl5500_13c_3t/figures/tl5500_preamp.sch` (an RF chain with L networks, clamps and an IC box).

## Workflow

1. **Collect the circuit from the text.** The source is a prose or ASCII description, usually a section of the design's `README.md` with its values table. List every part (ref, value), every net and what connects to it, the IC pin numbers (from the datasheet), and the node voltages or equations worth annotating. If the text is ambiguous about a connection, ask; don't guess.
2. **Plan the layout on a grid** before writing coordinates:
   - Signal flows left to right: sources and terminals at x ≈ 180, op-amps in the middle, the load and connector on the right.
   - One op-amp per row, rows about 300 px apart. Feedback parts go above the op-amp (or below when the top is taken).
   - Supply decoupling, logic gating and other side circuits go in a separate row at the bottom, joined to the main circuit by named terminals (`+5 V TX`, `SHDN`) rather than long wires.
   - Leave about 70 px between parallel vertical parts and 50 px between parallel horizontal ones, so their labels fit.
3. **Write `<design>/figures/<name>.sch`** with the commands below, then render it.
4. **Look at the PNG** with the Read tool. Check for labels on top of wires or parts, wires crossing a part, missing junction dots, text overflowing the canvas, and empty bands (shift the drawing or shrink `size`). Fix and re-render until it is clean.
5. **Check the figure against the text**, net by net: each part connects to the nets the description says, values and pin numbers match, and every junction of three or more wires has a `dot`.
6. Embed it in the doc with `![…](<name>.svg)` and keep the values table next to it. Stop at edited files; the user commits.

## Command reference

One command per line. `#` starts a comment. Points are `x,y` with no space. Quote any argument that contains spaces. Options are `key=value` with no spaces; a quoted label of the form `word=value` with no spaces would be read as an option, so add a space to it.

| Command | Draws |
|---|---|
| `size W H` | Canvas size in px. The drawing is shifted down 70 px for the title, so the lowest part should end about 130 px above `H` |
| `title "…"`, `subtitle "…"` | Heading lines at the top |
| `note "…"` | A footer line; repeat for more lines |
| `wire x,y x,y …` | Polyline. Use only horizontal and vertical segments |
| `dot x,y …` | Junction dot(s) |
| `gnd x,y …` | Ground symbol(s), hanging below the point |
| `term x,y "Label" "sub" side=left` | Open-circle terminal with a bold label and a grey second line. `side` is `left` (default), `right`, `above` or `below`. The circle's radius is 5, so end wires 5 px short of it |
| `res x,y x,y REF "value"` | Resistor, centred on the segment between the two points; the rest of the segment is drawn as wire. `side=left/right` (vertical) or `side=below` (horizontal) moves the label. `fill=grey` for a ferrite |
| `cap x,y x,y REF "value"` | Capacitor, same rules as `res`. `var=1` draws a trimmer arrow through it |
| `ind x,y REF "value" n=4 dir=down` | Inductor: `n` bumps of 32 px from the point, going down (bumps to the right) or with `dir=right` going right (bumps upward). Wire to both ends: `y + 32·n` or `x + 32·n`. REF and value are optional; `side=left` moves the label of a vertical one |
| `diode x,y x,y REF "value"` | Diode in the middle 48 px of the segment, conducting from the first point to the second. `anti=1` draws an anti-parallel pair (clamp or ESD). Labels as for `res` |
| `ic x,y w,h "name" "sub"` | IC box, top-left at `x,y`, name and grey sub-line at its centre. Write pin names inside it with `text … color=pin`, about 6 px in from the edge |
| `opamp x,y "name" inv=2 non=3 out=1` | Op-amp triangle: left edge at `x`, centre `y`. Inputs at `(x, y−25)` and `(x, y+25)`, output at `(x+100, y)`. IN− is the top input unless `plus=top`. `inv`/`non`/`out` are pin numbers. `shdn=5` adds a shutdown stub on the lower edge, labelled SHDN; `en=5` does the same labelled EN |
| `buffer x,y "name"` | Logic buffer triangle: left edge at `x`, output at `(x+56, y)` |
| `region x,y w,h "label"` | Dashed box around a group, label inside its bottom edge |
| `text x,y "…"` | Free text. `anchor=start/middle/end`, `color=black/grey/pin/blue/green/red`, `size=11.5`, `weight=bold` |

Conventions: blue text for node names, voltages and equations; green for the coil or load; red for shutdown; grey pin numbers come from `opamp`. Horizontal part labels sit 17 px above the part and vertical ones 20 px to the side, so keep that space clear.

If a circuit needs a symbol that isn't here (MOSFET, transformer), add a method to `Drawing` in `render.py` and a branch in `parse`, then document it in the table above.

## Tooling

Inkscape at `/Applications/Inkscape.app` exports the PNG at 144 dpi. If it is missing, the script still writes the SVG and exits non-zero.
