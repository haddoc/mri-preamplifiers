#!/usr/bin/env python3
"""Read and edit a KiCad 10 schematic (.kicad_sch) as text, keeping KiCad's own formatting.

    python3 .claude/skills/kicad-sim/schedit.py dump <file.kicad_sch>

`dump` lists every symbol with the sheet position of each pin, every wire, junction, label and
text. Read it before planning an edit: wires connect only where endpoints coincide exactly.

As a library (import it from a one-off script in the scratchpad):

    import sys; sys.path.insert(0, ".claude/skills/kicad-sim")
    from schedit import Sch, wire, label, junction
    s = Sch("<design>/sim/<name>/<name>.kicad_sch")
    s.set_prop(s.find("R2"), "Value", "100k")
    s.remove(s.find("RS2")); s.remove_wires([(193.04, 114.3, 179.07, 114.3)])
    s.add(s.clone(s.find("C1"), "CB1", at=(185.42, 63.5), Value="1u"))
    s.add(wire(179.07, 63.5, 181.61, 63.5), label("EN", 121.92, 73.66))
    s.add_lib_symbol("Amplifier_Operational.kicad_sym", "OPA355NA")
    s.save()

Coordinates are mm on the 1.27 mm grid. The sheet's y axis points down and a library symbol's
points up, so an unrotated symbol at (X, Y) has a library pin (px, py) at (X + px, Y - py).
"""
import os, re, sys, uuid

SYMBOLS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"


def _blocks(lines, tab):
    out, cur = [], None
    for l in lines:
        if cur is None:
            if l.startswith(tab + "(") and not l.startswith(tab + "\t") and l.count("(") != l.count(")"):
                cur = [l]
            else:
                out.append([l])
        else:
            cur.append(l)
            if l == tab + ")":
                out.append(cur); cur = None
    assert cur is None, "unbalanced block"
    return out


def fmt(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def _uid():
    return str(uuid.uuid4())


def wire(x1, y1, x2, y2):
    return ["\t(wire", "\t\t(pts", f"\t\t\t(xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})", "\t\t)",
            "\t\t(stroke", "\t\t\t(width 0)", "\t\t\t(type default)", "\t\t)", f'\t\t(uuid "{_uid()}")', "\t)"]


def label(name, x, y, rot=0):
    return [f'\t(label "{name}"', f"\t\t(at {fmt(x)} {fmt(y)} {rot})", "\t\t(effects", "\t\t\t(font",
            "\t\t\t\t(size 1.27 1.27)", "\t\t\t)", f"\t\t\t(justify {'right' if rot in (180, 270) else 'left'} bottom)", "\t\t)",
            f'\t\t(uuid "{_uid()}")', "\t)"]


def junction(x, y):
    return ["\t(junction", f"\t\t(at {fmt(x)} {fmt(y)})", "\t\t(diameter 0)", "\t\t(color 0 0 0 0)",
            f'\t\t(uuid "{_uid()}")', "\t)"]


def kind(b):
    return b[0].strip().split()[0].lstrip("(") if b[0].startswith("\t(") else None


def prop(b, name):
    m = re.search(rf'\(property "{re.escape(name)}" "((?:[^"\\]|\\.)*)"', "\n".join(b))
    return m.group(1) if m else None


def at(b):
    m = re.search(r"^\t\t\(at ([-\d.]+) ([-\d.]+)(?: (\d+))?\)", "\n".join(b), re.M)
    return float(m.group(1)), float(m.group(2)), int(m.group(3) or 0)


def unit(b):
    return int(re.search(r"^\t\t\(unit (\d+)\)", "\n".join(b), re.M).group(1))


def wire_pts(b):
    return tuple(float(v) for v in re.search(
        r"\(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)", "\n".join(b)).groups())


class Sch:
    def __init__(self, path):
        self.path = path
        self.top = _blocks(open(path).read().split("\n"), "\t")

    # ---- lookup
    def symbols(self):
        return [b for b in self.top if kind(b) == "symbol"]

    def find(self, ref, unit_no=None):
        r = [b for b in self.symbols() if prop(b, "Reference") == ref and (unit_no is None or unit(b) == unit_no)]
        if len(r) != 1:
            raise KeyError(f"{ref}: {len(r)} matches (multi-unit parts need unit_no)")
        return r[0]

    def _index(self, b):
        return next(i for i, x in enumerate(self.top) if x is b)

    # ---- edit
    def set_prop(self, b, name, value):
        t, n = re.subn(rf'(\(property "{re.escape(name)}" )"(?:[^"\\]|\\.)*"',
                       lambda m: m.group(1) + '"' + value + '"', "\n".join(b), count=1)
        if n != 1:
            raise KeyError(name)
        b[:] = t.split("\n")

    def move_prop(self, b, name, x, y):
        """Move a property's text (e.g. Reference or Value) without moving the part."""
        t, n = re.subn(rf'(\(property "{re.escape(name)}" "(?:[^"\\]|\\.)*"\n\t\t\t\(at )[-\d.]+ [-\d.]+ ',
                       lambda m: m.group(1) + f"{fmt(x)} {fmt(y)} ", "\n".join(b), count=1)
        if n != 1:
            raise KeyError(name)
        b[:] = t.split("\n")

    def remove(self, *blocks):
        for b in blocks:
            del self.top[self._index(b)]

    def remove_wires(self, pts):
        """pts: (x1, y1, x2, y2) tuples exactly as `dump` prints them. All must exist."""
        want = {tuple(map(float, p)) for p in pts}
        hit = [b for b in self.top if kind(b) == "wire" and wire_pts(b) in want]
        missing = want - {wire_pts(b) for b in hit}
        if missing:
            raise KeyError(f"no such wire(s): {sorted(missing)}")
        self.remove(*hit)

    def remove_at(self, what, points):
        """Remove junctions or labels by position. what = 'junction' or 'label'."""
        want = {tuple(map(float, p)) for p in points}
        hit = [b for b in self.top if kind(b) == what and at(b)[:2] in want]
        missing = want - {at(b)[:2] for b in hit}
        if missing:
            raise KeyError(f"no {what} at {sorted(missing)}")
        self.remove(*hit)

    def remove_text(self, startswith):
        hit = [b for b in self.top if kind(b) == "text" and b[0].startswith(f'\t(text "{startswith}')]
        if len(hit) != 1:
            raise KeyError(f"text {startswith!r}: {len(hit)} matches")
        self.remove(hit[0])

    def set_text(self, startswith, new):
        hit = [b for b in self.top if kind(b) == "text" and b[0].startswith(f'\t(text "{startswith}')]
        if len(hit) != 1:
            raise KeyError(f"text {startswith!r}: {len(hit)} matches")
        hit[0][0] = '\t(text "' + new.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'

    def clone(self, b, ref, at=None, refs=None, **props):
        """Copy a placed symbol under a new reference, optionally moved; props are set by name.
        On a sheet that is used several times (the board's shim_channel, rx_channel) the symbol has
        one reference per use: pass them all as refs=[...] in the order `instances` lists them."""
        t = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{_uid()}")', "\n".join(b))
        if at is not None:
            x0, y0, _ = globals()["at"](b)
            dx, dy = at[0] - x0, at[1] - y0
            t = re.sub(r"\(at ([-\d.]+) ([-\d.]+) (\d+)\)",
                       lambda m: f"(at {fmt(float(m.group(1)) + dx)} {fmt(float(m.group(2)) + dy)} {m.group(3)})", t)
        n = len(re.findall(r'\(reference "[^"]*"\)', t))
        refs = refs or [ref]
        if len(refs) != n:
            raise ValueError(f"{prop(b, 'Reference')} is used on {n} sheet instances: pass refs=[...] with {n} references")
        it = iter(refs)
        t = re.sub(r'\(reference "[^"]*"\)', lambda m: f'(reference "{next(it)}")', t)
        nb = t.split("\n")
        self.set_prop(nb, "Reference", ref)
        for k, v in props.items():
            self.set_prop(nb, k.replace("_", "."), v)
        return nb

    def add(self, *blocks):
        # before sheet_instances (root sheets) or embedded_fonts (sub-sheets of a hierarchy have no sheet_instances)
        # or, in a sheet KiCad has not saved yet (written by schgen.py), before the file's closing parenthesis
        k = next((i for i, x in enumerate(self.top) if kind(x) == "sheet_instances" or x[0].startswith("\t(embedded_fonts")),
                 max(i for i, x in enumerate(self.top) if x == [")"]))
        self.top[k:k] = [list(b) for b in blocks]

    def add_lib_symbol(self, libfile, name, replace=None, nick=None):
        """Copy a symbol definition from KiCad's library into lib_symbols (it must not `extends`
        another symbol). replace='Lib:Old' drops that definition first. For a library outside
        KiCad's own, give its full path and its nickname in the symbol library table:
        add_lib_symbol("lib/mri_preamp.kicad_sym", "R_22R_0603", nick="mri_preamp")."""
        lib = nick or os.path.basename(libfile).rsplit(".", 1)[0]
        src = [b for b in _blocks(open(os.path.join(SYMBOLS, libfile)).read().split("\n"), "\t") if b[0] == f'\t(symbol "{name}"']
        if not src:
            raise KeyError(name)
        if any("(extends" in l for l in src[0]):
            raise ValueError(f"{name} extends another symbol; copy the parent and merge by hand")
        new = ["\t" + l for l in src[0]]
        new[0] = f'\t\t(symbol "{lib}:{name}"'
        k = next(i for i, x in enumerate(self.top) if kind(x) == "lib_symbols")
        ls = self.top[k]
        inner = [x for x in _blocks(ls[1:-1], "\t\t")
                 if x[0] not in (f'\t\t(symbol "{replace}"', new[0])]
        self.top[k] = [ls[0]] + [l for x in inner + [new] for l in x] + [ls[-1]]

    def text(self):
        return "\n".join(l for b in self.top for l in b)

    def save(self, path=None):
        open(path or self.path, "w").write(self.text())

    # ---- inspection
    def lib_pins(self):
        """{lib_id: {unit: [(number, name, x, y)]}} from the embedded lib_symbols."""
        k = next(x for x in self.top if kind(x) == "lib_symbols")
        out = {}
        for sym in _blocks(k[1:-1], "\t\t"):
            m = re.match(r'\t\t\(symbol "([^"]+)"', sym[0])
            if not m:
                continue
            units = out.setdefault(m.group(1), {})
            t = "\n".join(sym)
            for sm in re.finditer(r'\n\t\t\t\(symbol "[^"]*_(\d+)_\d+"\n(.*?)\n\t\t\t\)', t, re.S):
                for pm in re.finditer(r'\(pin [^\n]*\n\s*\(at ([-\d.]+) ([-\d.]+)[^\n]*\n.*?\(name "([^"]*)".*?\(number "([^"]*)"',
                                      sm.group(2), re.S):
                    units.setdefault(int(sm.group(1)), []).append(
                        (pm.group(4), pm.group(3), float(pm.group(1)), float(pm.group(2))))
        return out

    def dump(self):
        pins = self.lib_pins()
        print("== symbols (pin positions are sheet coordinates; valid for rotation 0 and 90 only)")
        for b in self.symbols():
            x, y, rot = at(b)
            lib = re.search(r'\(lib_id "([^"]+)"', "\n".join(b)).group(1)
            u = unit(b)
            pl = pins.get(lib, {}).get(u, []) + pins.get(lib, {}).get(0, [])
            def pos(px, py):
                if rot == 0: return x + px, y - py
                if rot == 90: return x - py, y - px
                return float("nan"), float("nan")
            ps = "  ".join(f"{n}{'/' + nm if nm and nm != '~' else ''}@({fmt(pos(px, py)[0])},{fmt(pos(px, py)[1])})"
                           for n, nm, px, py in pl)
            sim = prop(b, "Sim.Name") or prop(b, "Sim.Params") or ""
            print(f"{prop(b, 'Reference'):8s} {prop(b, 'Value')[:26]:26s} {lib:34s} u{u} at ({fmt(x)},{fmt(y)}) rot {rot}  {ps}  {sim}")
        print("== wires")
        for b in self.top:
            if kind(b) == "wire":
                print("  (%s, %s, %s, %s)" % tuple(fmt(v) for v in wire_pts(b)))
        print("== junctions:", " ".join(f"({fmt(at(b)[0])},{fmt(at(b)[1])})" for b in self.top if kind(b) == "junction"))
        print("== labels")
        for b in self.top:
            if kind(b) == "label":
                print(f"  {re.match(chr(9) + r'[(]label \"([^\"]+)\"', b[0]).group(1):10s} ({fmt(at(b)[0])},{fmt(at(b)[1])}) rot {at(b)[2]}")
        print("== text")
        for b in self.top:
            if kind(b) == "text":
                print(f"  ({fmt(at(b)[0])},{fmt(at(b)[1])}) {b[0][7:90]}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "dump":
        Sch(sys.argv[2]).dump()
    else:
        sys.exit(__doc__)
