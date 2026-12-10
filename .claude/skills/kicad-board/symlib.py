#!/usr/bin/env python3
"""Add parts to the repo's symbol libraries (lib/<nick>.kicad_sym; the designs use lib/mri_preamp.kicad_sym).

    python3 .claude/skills/kicad-board/symlib.py check [nick]   # symbols with a missing sourcing field or footprint
    python3 .claude/skills/kicad-board/symlib.py list [nick]    # name, value, MPN, supplier PN, footprint, non-magnetic

Every part is one symbol that carries Manufacturer, Manufacturer Part Number, Supplier, Supplier
Part Number, Package and Non-magnetic (the basis for calling it non-magnetic: "Cu-barrier
termination (Syfer)", "air core (Coilcraft FAQ)", "UNVERIFIED: ..."), filled in from the
distributor page and datasheet (part-lookup skill). Passives have one symbol per orderable part:
R_22R_0603, C_100p_C0G_0603, L_680n_1008.

As a library, from a one-off script in the scratchpad:

    import sys; sys.path.insert(0, ".claude/skills/kicad-board")
    from symlib import *
    src = sourcing("Knowles Syfer", "060321000101JQTLSM", "1608-...-1-ND", "0603", nonmag="Cu-barrier termination, C0G PME")

    # 1. a part KiCad already has a symbol for: copy the stock symbol and add the fields
    s = finish(stock("Device", "C"), "C_100p_C0G_0603", {"Value": "100p",
               "Footprint": "Capacitor_SMD:C_0603_1608Metric", "Description": "..."}, src)

    # 2. another value of a passive: copy a sibling from the same library
    s = finish(own("mri_preamp", "C_100p_C0G_0603"), "C_39p_C0G_0603", {"Value": "39p"}, src2)

    # 3. a part with no stock symbol: a rectangle with the pins from the datasheet's pin table
    s = finish(ic("TL5500", "TL5500", "Package_DFN_QFN:...", "https://...", "MRI LNA",
                  left=[("3", "LNA_IN", "input")], right=[("13", "LNA_OUT", "output")],
                  top=[("6", "VDD", "power_in")], bottom=[("2", "GND", "power_in")]), "TL5500RGPT-NM", {}, src)

    install("mri_preamp", [s])          # replaces a symbol of the same name, keeps the others

Pin types: input, output, bidirectional, tri_state, passive, power_in, power_out, open_collector,
no_connect. Take pin numbers from the datasheet of the exact package, and look at the result:
`kicad-cli sym export svg -o <dir> lib/mri_preamp.kicad_sym`.

A library change does not reach a schematic that already uses the symbol: the sheet holds its own
copy of the symbol and of every field. Regenerate the sheet (schgen) or use KiCad's Update Symbols.
"""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schgen import REPO_LIB, STOCK, T, blocks, lib_symbol, lib_table

FIELDS = ["Manufacturer", "Manufacturer Part Number", "Supplier", "Supplier Part Number", "Package", "Non-magnetic"]


def sourcing(manufacturer, mpn, supplier_pn, package, supplier="DigiKey", nonmag=""):
    return {"Manufacturer": manufacturer, "Manufacturer Part Number": mpn, "Supplier": supplier, "Supplier Part Number": supplier_pn,
            "Package": package, "Non-magnetic": nonmag}


def own(nick, name):
    """Symbol `name` of the user's library `nick` (nickname in the global symbol library table), as a copy."""
    return list(lib_symbol(lib_table()[nick], name))


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def prop(name, value, x=0.0, y=0.0, hide=True, justify=None, rot=0):
    f = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")
    out = [f'{T*2}(property "{esc(name)}" "{esc(value)}"', f"{T*3}(at {f(x)} {f(y)} {rot})",
           f"{T*3}(show_name no)", f"{T*3}(do_not_autoplace no)"]
    if hide:
        out.append(f"{T*3}(hide yes)")
    out += [f"{T*3}(effects", f"{T*4}(font", f"{T*5}(size 1.27 1.27)", f"{T*4})"]
    if justify:
        out.append(f"{T*4}(justify {justify})")
    out += [f"{T*3})", f"{T*2})"]
    return out


def set_prop_value(block, value):
    block[0] = re.sub(r'^(\t+\(property (?:private )?"[^"]+" )"(?:[^"\\]|\\.)*"', lambda m: m.group(1) + '"' + esc(value) + '"', block[0])


def prop_name(block):
    m = re.match(r'\t+\(property (?:private )?"([^"]+)"', block[0])
    return m.group(1) if m else None


def finish(sym, name, values, fields):
    """sym: lines of a library symbol. Rename it to `name`, set the properties in `values` (Value, Footprint,
    Datasheet, Description, ki_keywords, ki_fp_filters) and replace the sourcing fields with `fields`."""
    old = re.match(r'\t\(symbol "([^"]+)"', sym[0]).group(1)
    body = blocks(sym[1:-1], T * 2)
    out, props_done, last_prop = [], set(), -1
    for b in body:
        pn = prop_name(b)
        if pn is not None:
            if pn in FIELDS:
                continue                       # dropped, re-added below
            if pn in values:
                set_prop_value(b, values[pn]); props_done.add(pn)
            out.append(b); last_prop = len(out) - 1
        elif b[0].startswith(f'{T*2}(symbol "{old}_'):
            b = [l.replace(f'(symbol "{old}_', f'(symbol "{name}_', 1) if i == 0 else l for i, l in enumerate(b)]
            out.append(b)
        elif b[0].strip().startswith("(extends"):
            raise ValueError("unflattened extends in " + old)
        else:
            out.append(b)
    for k, v in values.items():
        if k not in props_done:
            out.insert(last_prop + 1, prop(k, v)); last_prop += 1
    y = -10.16
    for k in FIELDS:
        out.insert(last_prop + 1, prop(k, fields.get(k, ""), 0, y)); last_prop += 1; y -= 2.54
    return [f'{T}(symbol "{name}"'] + [l for b in out for l in b] + [f"{T})"]


def stock(lib, name):
    """Symbol `name` of KiCad's own library `lib`, flattened if it is derived from another one (`extends`)."""
    s = lib_symbol(STOCK + lib + ".kicad_sym", name)
    ext = [l for l in s if l.strip().startswith("(extends")]
    if ext:
        parent = re.search(r'"([^"]+)"', ext[0]).group(1)
        p = stock(lib, parent)
        # parent's graphics, child's name
        p[0] = f'{T}(symbol "{name}"'
        p = [l.replace(f'(symbol "{parent}_', f'(symbol "{name}_') for l in p]
        return p
    return list(s)


# ---------------------------------------------------------------- generated graphics
def pin(etype, x, y, ang, length, name, number, hide=False, name_size=1.27):
    f = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")
    out = [f"{T*3}(pin {etype} line", f"{T*4}(at {f(x)} {f(y)} {ang})", f"{T*4}(length {f(length)})"]
    if hide:
        out.append(f"{T*4}(hide yes)")
    out += [f'{T*4}(name "{esc(name)}"', f"{T*5}(effects", f"{T*6}(font", f"{T*7}(size {name_size} {name_size})", f"{T*6})", f"{T*5})", f"{T*4})",
            f'{T*4}(number "{number}"', f"{T*5}(effects", f"{T*6}(font", f"{T*7}(size 1.27 1.27)", f"{T*6})", f"{T*5})", f"{T*4})",
            f"{T*3})"]
    return out


def rect(x1, y1, x2, y2, fill="background"):
    return [f"{T*3}(rectangle", f"{T*4}(start {x1} {y1})", f"{T*4}(end {x2} {y2})", f"{T*4}(stroke", f"{T*5}(width 0.254)",
            f"{T*5}(type default)", f"{T*4})", f"{T*4}(fill", f"{T*5}(type {fill})", f"{T*4})", f"{T*3})"]


def polyline(pts, width=0.254):
    return [f"{T*3}(polyline", f"{T*4}(pts", f"{T*5}" + " ".join(f"(xy {x} {y})" for x, y in pts), f"{T*4})", f"{T*4}(stroke",
            f"{T*5}(width {width})", f"{T*5}(type default)", f"{T*4})", f"{T*4}(fill", f"{T*5}(type none)", f"{T*4})", f"{T*3})"]


def arc(start, mid, end):
    return [f"{T*3}(arc", f"{T*4}(start {start[0]} {start[1]})", f"{T*4}(mid {mid[0]} {mid[1]})", f"{T*4}(end {end[0]} {end[1]})",
            f"{T*4}(stroke", f"{T*5}(width 0.254)", f"{T*5}(type default)", f"{T*4})", f"{T*4}(fill", f"{T*5}(type none)", f"{T*4})", f"{T*3})"]


def circle(x, y, r):
    return [f"{T*3}(circle", f"{T*4}(center {x} {y})", f"{T*4}(radius {r})", f"{T*4}(stroke", f"{T*5}(width 0)", f"{T*5}(type default)",
            f"{T*4})", f"{T*4}(fill", f"{T*5}(type outline)", f"{T*4})", f"{T*3})"]


def header(name, ref, value, footprint, datasheet, desc, keywords="", fp_filter="", ref_at=(0, 0), val_at=(0, 0), offset=1.016, hide_numbers=False, hide_names=False):
    out = [f'{T}(symbol "{name}"']
    if hide_numbers:
        out += [f"{T*2}(pin_numbers", f"{T*3}(hide yes)", f"{T*2})"]
    out += [f"{T*2}(pin_names", f"{T*3}(offset {offset})"] + ([f"{T*3}(hide yes)"] if hide_names else []) + [f"{T*2})", f"{T*2}(exclude_from_sim no)", f"{T*2}(in_bom yes)", f"{T*2}(on_board yes)",
            f"{T*2}(in_pos_files yes)", f"{T*2}(duplicate_pin_numbers_are_jumpers no)"]
    out += prop("Reference", ref, ref_at[0], ref_at[1], hide=False, justify="left")
    out += prop("Value", value, val_at[0], val_at[1], hide=False, justify="left")
    out += prop("Footprint", footprint)
    out += prop("Datasheet", datasheet)
    out += prop("Description", desc)
    if keywords:
        out += prop("ki_keywords", keywords)
    if fp_filter:
        out += prop("ki_fp_filters", fp_filter)
    return out


def ic(name, value, footprint, datasheet, desc, left, right, top=(), bottom=(), width=None, keywords="", fp_filter=""):
    """Rectangular IC. left/right: list of (number, name, etype) or None for a gap; top/bottom likewise.
    Pins on the 2.54 mm grid; origin in the middle."""
    import math
    tpad = math.ceil(max(len(p[1]) for p in top if p) * 1.1 / 2.54) if top else 0
    bpad = math.ceil(max(len(p[1]) for p in bottom if p) * 1.1 / 2.54) if bottom else 0
    left = [None] * tpad + list(left) + [None] * (max(len(left), len(right)) - len(left)) + [None] * bpad
    right = [None] * tpad + list(right) + [None] * (len(left) - bpad - tpad - len(right)) + [None] * bpad
    rows = max(len(left), len(right))
    h = (rows + 1) * 2.54
    hh = round((h / 2) / 2.54 + 0.499) * 2.54                     # half height on grid
    if width is None:
        nl = max([len(p[1]) for p in left if p] + [0]); nr = max([len(p[1]) for p in right if p] + [0])
        width = max(nl + nr, 3 * max(len(top), len(bottom)) + 2) * 1.2 + 6
    hw = max(round((width / 2) / 2.54 + 0.499), 2) * 2.54
    L = 2.54
    g = [f'{T*2}(symbol "{name}_0_1"'] + rect(-hw, hh, hw, -hh) + [f"{T*2})"]
    p = [f'{T*2}(symbol "{name}_1_1"']
    for side, lst in (("L", left), ("R", right)):
        y = hh - 2.54
        for item in lst:
            if item:
                num, nm, et = item
                p += pin(et, -hw - L if side == "L" else hw + L, y, 0 if side == "L" else 180, L, nm, num)
            y -= 2.54
    for side, lst in (("T", top), ("B", bottom)):
        x = -(len(lst) - 1) * 2.54 / 2
        x = round(x / 2.54) * 2.54
        for item in lst:
            if item:
                num, nm, et = item
                p += pin(et, x, hh + L if side == "T" else -hh - L, 270 if side == "T" else 90, L, nm, num)
            x += 2.54
    p.append(f"{T*2})")
    if not top:
        # reference above value, both left-aligned at the body's left edge
        out = header(name, "U", value, footprint, datasheet, desc, keywords, fp_filter, ref_at=(-hw, hh + 3.81), val_at=(-hw, hh + 1.27))
    else:
        out = header(name, "U", value, footprint, datasheet, desc, keywords, fp_filter, ref_at=(-hw, hh + 1.27), val_at=(max(len(top) * 1.27 + 1.27, 2.54), hh + 1.27))
    return out + g + p + [f"{T*2}(embedded_fonts no)", f"{T})"]


def power_symbol(base, name, desc):
    """A power symbol for the net `name`, drawn like KiCad's power:`base` (e.g. "+5V", "GND", "GNDPWR")."""
    s = stock("power", base)
    s = finish_power(s, name, desc)
    return s


def finish_power(sym, name, desc):
    old = re.match(r'\t\(symbol "([^"]+)"', sym[0]).group(1)
    out = []
    for l in sym:
        l = l.replace(f'(symbol "{old}_', f'(symbol "{name}_')
        out.append(l)
    out[0] = f'{T}(symbol "{name}"'
    body = blocks(out[1:-1], T * 2)
    for b in body:
        pn = prop_name(b)
        if pn == "Value":
            set_prop_value(b, name)
        elif pn == "Description":
            set_prop_value(b, desc)
        elif pn == "ki_keywords":
            set_prop_value(b, "global power")
    return [out[0]] + [l for b in body for l in b] + [out[-1]]


# ---------------------------------------------------------------- library files
def symbols(path):
    """[(name, lines)] of a .kicad_sym file."""
    out = []
    for b in blocks(open(path).read().split("\n")[1:], T):
        m = re.match(r'\t\(symbol "([^"]+)"', b[0])
        if m:
            out.append((m.group(1), b))
    return out


def install(nick, syms):
    """Write the symbols into lib/<nick>.kicad_sym: same-named symbols are replaced, the others kept.
    Each design's kicad/sym-lib-table must list the library (${KIPRJMOD}/../../lib/<nick>.kicad_sym)."""
    os.makedirs(REPO_LIB, exist_ok=True)
    path = os.path.join(REPO_LIB, nick + ".kicad_sym")
    names = {re.match(r'\t\(symbol "([^"]+)"', s[0]).group(1) for s in syms}
    keep = [b for n, b in symbols(path) if n not in names] if os.path.exists(path) else []
    head = ["(kicad_symbol_lib", f"{T}(version 20251024)", f'{T}(generator "kicad_symbol_editor")', f'{T}(generator_version "10.0")']
    allsyms = sorted(keep + list(syms), key=lambda s: re.match(r'\t\(symbol "([^"]+)"', s[0]).group(1))
    open(path, "w").write("\n".join(head + [l for s in allsyms for l in s] + [")", ""]))
    lib_table()[nick] = path
    print(f"{path}: {len(keep)} kept, {len(syms)} written")


def props(sym):
    return dict(re.findall(r'\n\t\t\(property (?:private )?"([^"]+)" "((?:[^"\\]|\\.)*)"', "\n".join(sym)))


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("check", "list"):
        sys.exit(__doc__)
    bad = 0
    repo_libs = {n: p for n, p in lib_table().items() if p.startswith(REPO_LIB)}
    for nick, path in sorted(repo_libs.items()):
        if len(a) > 1 and nick != a[1]:
            continue
        for name, sym in symbols(path):
            p = props(sym)
            flags = "\n".join(sym).split("(property")[0]
            if a[0] == "list":
                print(f"{nick}:{name:<26} {p.get('Value', ''):<10} {p.get('Manufacturer Part Number', ''):<26} {p.get('Supplier Part Number', ''):<26} {p.get('Footprint', ''):<50} {p.get('Non-magnetic', '')}")
            elif "(power" not in flags:
                missing = [k for k in FIELDS + ["Footprint"] if p.get(k, "") in ("", "N/A")]
                if missing:
                    bad += 1
                    print(f"{nick}:{name}: no {', '.join(missing)}")
    if a[0] == "check":
        print(f"{bad} symbols with missing fields")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
