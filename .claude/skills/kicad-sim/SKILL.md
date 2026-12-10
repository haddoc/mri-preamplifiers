---
name: kicad-sim
description: Edit and run the KiCad/ngspice circuit simulations in <design>/sim/ from the command line. Use when the user asks to simulate a circuit, change a simulation schematic (.kicad_sch), swap an op-amp or its SPICE model, sweep a component value, or check a design question (frequency response, stability, current, ring-down) in SPICE.
---

# KiCad simulation: edit, run, report

Each simulation is a standalone KiCad 10 project in `<design>/sim/<name>/`: a `.kicad_sch` with the SPICE directives as text on the sheet, the vendor's model file next to it, and a `README.md` with the circuit, how to run it and a results table. The user opens these in KiCad (**Inspect → Simulator**); you edit and run them from the command line with the scripts here. None exist yet: the first planned is the TL5500 matching network (`tl5500_13c_3t/README.md`, *Matching*). Note that ngspice does small-signal and noise analysis on lumped models; an S-parameter (Touchstone) block needs a model fitted to it or another tool, and the README must say which.

This is not the `schematic` skill (explanatory figures, `<design>/figures/*.sch` → SVG/PNG). When a circuit changes, both usually need updating, with the same reference designators and values.

A settled change goes onto the design's schematic too (`kicad-board` skill); `schedit.py` is also the tool for editing a design's sheet in place.

## Scripts

| Script | Does |
|---|---|
| `schedit.py dump <sch>` | Lists every symbol with the sheet position of each pin, plus wires, junctions, labels and texts. Read it before planning any edit |
| `schedit.py` as a library | `Sch(path)`: `find`, `set_prop`, `move_prop`, `clone`, `add`, `remove`, `remove_wires`, `remove_at`, `set_text`, `add_lib_symbol`, `save`; and `wire`, `label`, `junction`. Keeps KiCad's formatting, so an unedited file round-trips byte for byte. Works on the board's sheets as well: there `clone` takes `refs=[…]` on a sheet used several times, and `add_lib_symbol` takes a full path and `nick=` for `lib/mri_preamp.kicad_sym` |
| `simulate.py <sch> [--control FILE] [--set NAME=VALUE] [--sub 'OLD=>NEW']` | Exports the netlist with `kicad-cli` and runs it in KiCad's bundled `libngspice`. `--netlist` prints the netlist only |
| `render_sheet.py <sch> <out.png> [--crop X,Y,W,H]` | Renders the sheet to a PNG so you can look at it with the Read tool. One sheet only; for the board's pages use `kicad-board/render_pages.py` |

Write one-off edit scripts, control files and PNGs to the scratchpad, not into the repo.

## Workflow

1. **Explore before changing the design.** Answer the design question with throwaway netlists first: `simulate.py <sch> --netlist > x.cir`, edit the copy, run it with `--control`. Only edit the schematic once the circuit and values are settled.
2. **Check that KiCad does not have the schematic open** (`~*.lck` files in the project folder, or ask). KiCad does not reload a file changed on disk and will overwrite your edit on its next save. Tell the user to close it or use File → Revert afterwards.
3. **Dump, plan, edit.** Run `schedit.py dump`, then write a one-off script that makes the edit from the original file (keep a copy in the scratchpad and regenerate from it, so the script can be re-run after each fix).
4. **Verify, in this order:**
   - `simulate.py <sch> --netlist`: compare with the circuit you intended, line by line.
   - `kicad-cli sch erc -o <scratch>/erc.rpt <sch>`: must report 0 violations.
   - `render_sheet.py`: look for overlapping texts, symbols on top of each other, labels on wires.
   - `simulate.py <sch> --control …`: the numbers.
5. **Update the project's `README.md`** (circuit table, how to run, results, limits) and anything that quotes the old results: the design's `README.md`, the schematic and its notes, `BOM.csv`. Then compare the values once more across the simulation, the README and the schematic: a `--set` or `--sub` used while exploring changes none of them.

`kicad-cli` is at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.

## Editing rules

- **Coordinates** are mm on the 1.27 mm grid. The sheet's y axis points down and a library symbol's points up: an unrotated symbol at (X, Y) has a library pin (px, py) at (X + px, Y − py). `dump` does this for you.
- **Connections exist only where endpoints coincide exactly.** A wire that passes over a pin or another wire's end connects only with a `junction` there. Three or more ends at one point also get a junction.
- **End a wire at its label.** A stub that continues past the label is an ERC warning ("unconnected wire endpoint").
- **Net names come from labels** and export as `/NAME`. Unlabelled nets get names like `Net-_CB1-Pad1_`.
- **New parts:** `clone` an existing symbol of the same kind (it copies the properties and makes new UUIDs). For a symbol the sheet does not have yet, `add_lib_symbol` copies its definition from KiCad's library into the sheet first.
- **Ground** is the `Simulation_SPICE:0` symbol; clone an existing `#GND…`.
- **Multi-unit symbols** (a dual op-amp) are separate blocks per unit, including a power unit: `find("U1", unit_no=2)`. Removing an amplifier means removing all its units.
- **Vendor IC symbol:** use a KiCad symbol with the real part's pinout and map it to the model with `Sim.Library`, `Sim.Name`, `Sim.Device` = `SUBCKT` and `Sim.Pins` = `symbolpin=modelpin …`.
- **Directives** (`.tran`, `.param`, `.include`) are plain text items on the sheet; change them with `set_text`.
- **Text positions:** after moving or adding parts, a Reference or Value text may sit on a wire; fix it with `move_prop`.

## Sources

- The built-in sine source takes `Sim.Params` such as `dc=1.65 ampl=1.65 f=100k ac=1`. Keep `ac=1` on the input so AC runs give a transfer function.
- **The built-in pulse source cannot carry a DC value.** KiCad then exports the parameters as raw text that ngspice does not read. For a gated enable that must be on during AC runs, use a raw SPICE source: `Sim.Device` = `SPICE`, `Sim.Params` = `type="V" model="${VALUE}" lib=""`, no `Sim.Type`, and Value = `DC 3.3 PULSE(0 3.3 20u 10n 10n 300u 1)`. The DC value sets the operating point for `.ac`; a transient starts from the pulse's time-zero value. ngspice prints "dc value used for op" either way, so confirm the starting state with `meas tran … find v(/en) at=0`.

## Vendor models

- TI lists its models on the product page under design tools; the PSpice model is a zip at `https://www.ti.com/lit/zip/<literature number>`. WebFetch saves the zip; extract the `.LIB` with Python's `zipfile` and store it unmodified next to the schematic, with the literature number and model version in the README.
- Read the model header for its pin order and for what it models (shutdown pin, output impedance, slew). If the order equals the package pin numbers, `Sim.Pins` is one to one; otherwise write a small wrapper `.SUBCKT` in package pin order.
- **Operating point.** ngspice sometimes cannot find the operating point of a vendor macromodel by itself, and AC runs then start from a wrong state. Seed it with a `.nodeset` include taken from a transient run, and always check the operating point before trusting an AC result.
- A macromodel is typical-only, and its output impedance and loaded loop gain are the vendor's guess. Say so when a conclusion rests on them.

## Running

- `simulate.py` loads the XSPICE code models and sets `ngbehavior=ltpsa` (PSpice + LTspice compatibility, the same as the projects' `model_mode`); without the code models TI's files fail with "unable to find definition of model". There is no `ngspice` executable on this machine, only the library inside KiCad.
- One analysis script per process. For a sweep, loop over `simulate.py … --set Lcoil=12u` from a scratchpad script and parse the `name = value` lines.
- A control file is ngspice control language, for example:
  ```
  ac lin 301 28Meg 36Meg
  meas ac g315 find vdb(/rf_out) at=31.5Meg
  meas ac gmax max vdb(/rf_out)
  noise v(/rf_out) V1 dec 50 20Meg 50Meg
  ```
- Node names are lower-case in ngspice. In a `let` expression quote any name containing `-`: `v("net-_cb1-pad1_")`.
- Currents: `i(L1)`, `i(V1)` in transient; `vm(L1#branch)`, `vp(…)` in AC. Resistor and capacitor currents are not saved; use the supply current, a voltage difference over a resistor, or a 0 V source in series.
- Distortion: run a continuous transient, then `linearize` and `fourier <f0> <vector>`.
- Measure after the circuit has settled, and say which window you used.

## What to measure and report

- **Measure more than the headline number.** For every candidate also record the amplifier's output or supply current, its output swing, the response either side of the target frequency, and the effect of a ±20 % change in the least certain component. A variant that hits the target can still be wrong: a small coupling capacitor once tuned the TX coil nicely but put a third of the coil current through the amplifier.
- Check stability separately: gain peaking in an AC sweep to 100 MHz and overshoot in the transient.
- Compare variants in one table, give a recommendation, and state what was calculated rather than simulated.
- In the README, say that the numbers come from `kicad-cli` + `libngspice` and not from the KiCad simulator window, list what is not simulated, and state that nothing has run on hardware.
- If a result contradicts the design README, say so in both places.
