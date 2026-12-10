#!/usr/bin/env python3
"""Write a new KiCad 10 schematic sheet (.kicad_sch) from a Python description.

Use it to draw a sheet that does not exist yet. To change a sheet that exists (and may have been
edited in KiCad since), edit it in place with .claude/skills/kicad-sim/schedit.py instead: this
module writes whole files and would discard what was drawn in KiCad since.

    import sys; sys.path.insert(0, ".claude/skills/kicad-board")
    from schgen import *
    from design import Design
    d = Design("tl5500_13c_3t")
    set_project(d.project, ROOT_UUID)                    # once, before placing anything
    S = Sheet(d.project + ".kicad_sch", ROOT_UUID, ["/" + ROOT_UUID], title="...", root=True)
    r = rh(S, R("22R_0603"), "R3", 66.04, 58.42)         # horizontal part: pin 1 left, 2 right
    u = S.place("mri_preamp:TL5500RGPT-NM", "U2", 101.6, 60.96)
    S.hv(r["2"], u["LNA_OUT"])                           # pins by number or name -> sheet (x, y); hv = L-shaped wire
    S.net(r["1"], "LNA_IN", "l")                         # stub ending in a local label (hier="input" for a hierarchical one)
    S.pwr(u["VDD"], "VDD"); S.pwr(u["GND"], "GND")       # stub ending in a power symbol
    S.nc(u["BG"])                                        # no-connect flag
    S.save(outdir)                                       # prints dangling wire ends and loose labels

example_sheet.py is a complete small sheet. Write to a scratchpad copy of the project first, run
check_design.py and render_pages.py on the copy, then copy the file in.

Coordinates are mm on the 1.27 mm grid, sheet y pointing down. A symbol placed at (X, Y) with
rotation r has its library pin (px, py) at:
    r=0: (X+px, Y-py)   r=90: (X-py, Y-px)   r=180: (X-px, Y+py)   r=270: (X+py, Y+px)
and with mirror='y' (rotation 0 only): (X-px, Y-py). Part[...] does this for you.

Symbols are looked up by library nickname: first the repo's own libraries (lib/<nick>.kicad_sym,
nickname = file name), then the user's global sym-lib-table, then KiCad's stock libraries, so
"mri_preamp:TL5500RGPT-NM", "power:GND" and "Device:R" all work. A copy of each is embedded in the
sheet as KiCad does. UUIDs are derived from the sheet name and the reference, so the same script
gives the same file every time.
"""
import os, re, sys, uuid as _uuid

T = "\t"
PROJECT = None          # set_project(): KiCad project name, written into every instance block
ROOT = None             # set_project(): uuid of the root sheet
COMPANY = ""            # title block
NS = _uuid.UUID("6f1d3c52-8a7e-4f0b-9a55-5b1c2d3e4f60")
STOCK = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"
SYM_LIB_TABLE = os.path.expanduser("~/Library/Preferences/kicad/10.0/sym-lib-table")
GND_SYMS = ("GND",)
REPO_LIB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))


def set_project(name, root_uuid, company=""):
    """Project name and root-sheet uuid used in the instance paths of everything placed afterwards."""
    global PROJECT, ROOT, COMPANY
    PROJECT, ROOT, COMPANY = name, root_uuid, company


_table = None


def lib_table():
    """{nickname: path}: the repo's lib/*.kicad_sym first, then the user's global table (stock ones resolve by name)."""
    global _table
    if _table is None:
        t = open(SYM_LIB_TABLE).read() if os.path.exists(SYM_LIB_TABLE) else ""
        _table = {n: u for n, u in re.findall(r'\(lib \(name "([^"]+)"\) \(type "KiCad"\) \(uri "([^"]+)"\)', t)}
        if os.path.isdir(REPO_LIB):
            for fn in sorted(os.listdir(REPO_LIB)):
                if fn.endswith(".kicad_sym"):
                    _table[fn[:-len(".kicad_sym")]] = os.path.join(REPO_LIB, fn)
    return _table


def lib_file(nick):
    return lib_table().get(nick) or STOCK + nick + ".kicad_sym"


def power_lib(name):
    """Library id of the power symbol `name`: the repo's mri_preamp library if it has one, else KiCad's power library."""
    try:
        lib_symbol(lib_file("mri_preamp"), name)
        return "mri_preamp:" + name
    except (KeyError, OSError):
        return "power:" + name


def blocks(lines, tab):
    """Split lines into top-level blocks at indent 'tab' (multi-line s-expressions stay together)."""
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
    assert cur is None
    return out


def lib_symbol(path, name):
    """Return the lines of symbol `name` from a .kicad_sym file (tab-indented by one)."""
    for b in blocks(open(path).read().split("\n"), "\t"):
        if b[0] == f'\t(symbol "{name}"':
            return b
    raise KeyError(f"{name} is not in {path}")


def pins(sym_lines):
    """[(unit, number, name, x, y, angle, etype)]"""
    t = "\n".join(sym_lines)
    out = []
    for sm in re.finditer(r'\n(\t+)\(symbol "[^"]*_(\d+)_(\d+)"\n(.*?)\n\1\)', t, re.S):
        for pm in re.finditer(r'\(pin (\w+) (\w+)\s*\n\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\n\s*\(length ([\d.]+)\)(.*?)\(name "([^"]*)".*?\(number "([^"]*)"', sm.group(4), re.S):
            out.append((int(sm.group(2)), pm.group(9), pm.group(8), float(pm.group(3)), float(pm.group(4)), int(pm.group(5)), pm.group(1)))
    return out


def uid(*key):
    """Deterministic UUID, so that re-running the generator gives the same file."""
    return str(_uuid.uuid5(NS, "/".join(str(k) for k in key)))


def f(v):
    return ("%.4f" % v).rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def g(v):
    """Snap to the 1.27 mm grid (guards against float noise)."""
    return round(round(v / 1.27) * 1.27, 4)


class Lib:
    _cache = {}

    @classmethod
    def sym(cls, lib_id):
        if lib_id not in cls._cache:
            nick, name = lib_id.split(":", 1)
            s = lib_symbol(lib_file(nick), name)
            t = "\n".join(s)
            if "(extends " in t:
                raise ValueError(f"{lib_id} is derived from another symbol; make a flattened copy in lib/ with symlib.stock()")
            props = {}
            for m in re.finditer(r'\n\t\t\(property (?:private )?"([^"]+)" "((?:[^"\\]|\\.)*)"\n\t\t\t\(at ([-\d.]+) ([-\d.]+) (\d+)\)(.*?)\n\t\t\)', t, re.S):
                just = re.search(r"\(justify ([a-z ]+)\)", m.group(6))
                props[m.group(1)] = dict(value=m.group(2), x=float(m.group(3)), y=float(m.group(4)), rot=int(m.group(5)),
                                         hide="(hide yes)" in m.group(6), justify=just.group(1) if just else None,
                                         private="(property private" in m.group(0))
            cls._cache[lib_id] = dict(lines=s, pins=pins(s), props=props,
                                      power="(power" in t.split("(property")[0],
                                      in_bom="(in_bom no)" not in t.split("(property")[0])
        return cls._cache[lib_id]

    @classmethod
    def embed(cls, lib_id):
        s = cls.sym(lib_id)["lines"]
        return [T + f'{T}(symbol "{lib_id}"'] + [T + l for l in s[1:]]


def xf(x, y, rot, mirror, px, py):
    if mirror == "y":
        px = -px
    if mirror == "x":
        py = -py
    if rot == 0:
        return g(x + px), g(y - py)
    if rot == 90:
        return g(x - py), g(y - px)
    if rot == 180:
        return g(x - px), g(y + py)
    if rot == 270:
        return g(x + py), g(y + px)
    raise ValueError(rot)


class Part:
    def __init__(self, sheet, lib_id, ref, x, y, rot, mirror, unit):
        self.sheet, self.lib_id, self.ref, self.x, self.y, self.rot, self.mirror, self.unit = sheet, lib_id, ref, x, y, rot, mirror, unit
        self.pins = {}
        self.names = {}
        for u, num, name, px, py, ang, et in Lib.sym(lib_id)["pins"]:
            if u in (0, unit):
                self.pins[num] = xf(x, y, rot, mirror, px, py)
                self.names.setdefault(name, []).append(num)

    def __getitem__(self, key):
        key = str(key)
        if key in self.pins:
            return self.pins[key]
        nums = self.names.get(key)
        if not nums:
            raise KeyError(f"{self.ref} ({self.lib_id}) has no pin {key}; pins: {sorted(self.pins)} names: {sorted(self.names)}")
        if len(nums) > 1:
            raise KeyError(f"{self.ref}: pin name {key} is ambiguous: {nums}")
        return self.pins[nums[0]]


def prop_inst(name, value, x, y, rot=0, hide=False, justify=None, size=1.27):
    out = [f'{T*2}(property "{esc(name)}" "{esc(value)}"', f"{T*3}(at {f(x)} {f(y)} {rot})"]
    if hide:
        out.append(f"{T*3}(hide yes)")
    out += [f"{T*3}(show_name no)", f"{T*3}(do_not_autoplace no)", f"{T*3}(effects", f"{T*4}(font", f"{T*5}(size {size} {size})", f"{T*4})"]
    if justify:
        out.append(f"{T*4}(justify {justify})")
    out += [f"{T*3})", f"{T*2})"]
    return out


def sheet_symbol(tag, name, filename, x, y, w, h, uuid, pins, page, paths):
    """Lines of a hierarchical sheet symbol, and {pin name: (x, y)}. pins: [(name, shape, side, offset)] with shape
    input/output/bidirectional/passive, side l/r, offset from the top edge. `paths` are the instance paths of the
    sheet the symbol goes on; `page` is the page number shown for the new sheet. To add a sheet to an existing
    file: schedit.Sch(parent).add(lines)."""
    out = [f"{T}(sheet", f"{T*2}(at {f(x)} {f(y)})", f"{T*2}(size {f(w)} {f(h)})", f"{T*2}(exclude_from_sim no)", f"{T*2}(in_bom yes)",
           f"{T*2}(on_board yes)", f"{T*2}(dnp no)", f"{T*2}(fields_autoplaced yes)", f"{T*2}(stroke", f"{T*3}(width 0.1524)", f"{T*3}(type solid)",
           f"{T*2})", f"{T*2}(fill", f"{T*3}(color 0 0 0 0)", f"{T*2})", f'{T*2}(uuid "{uuid}")',
           f'{T*2}(property "Sheetname" "{esc(name)}"', f"{T*3}(at {f(x)} {f(y - 0.7116)} 0)", f"{T*3}(show_name no)", f"{T*3}(do_not_autoplace no)",
           f"{T*3}(effects", f"{T*4}(font", f"{T*5}(size 1.27 1.27)", f"{T*4})", f"{T*4}(justify left bottom)", f"{T*3})", f"{T*2})",
           f'{T*2}(property "Sheetfile" "{esc(filename)}"', f"{T*3}(at {f(x)} {f(y + h + 0.5846)} 0)", f"{T*3}(show_name no)", f"{T*3}(do_not_autoplace no)",
           f"{T*3}(effects", f"{T*4}(font", f"{T*5}(size 1.27 1.27)", f"{T*4})", f"{T*4}(justify left top)", f"{T*3})", f"{T*2})"]
    pos = {}
    for pname, shape, side, off in pins:
        px = x if side == "l" else x + w
        py = y + off
        ang = 180 if side == "l" else 0
        just = "left" if side == "l" else "right"
        out += [f'{T*2}(pin "{esc(pname)}" {shape}', f"{T*3}(at {f(px)} {f(py)} {ang})", f'{T*3}(uuid "{uid(tag, "sp", uuid, pname)}")',
                f"{T*3}(effects", f"{T*4}(font", f"{T*5}(size 1.27 1.27)", f"{T*4})", f"{T*4}(justify {just})", f"{T*3})", f"{T*2})"]
        pos[pname] = (g(px), g(py))
    out += [f"{T*2}(instances", f'{T*3}(project "{PROJECT}"']
    for pth in paths:
        out += [f'{T*4}(path "{pth}"', f'{T*5}(page "{page}")', f"{T*4})"]
    out += [f"{T*3})", f"{T*2})", f"{T})"]
    return out, pos


class Sheet:
    """One .kicad_sch file. `paths` lists the hierarchical instance paths (uuids joined by '/'),
    one per place the sheet is used; `keys` gives the per-instance text substituted for {k} in refs."""

    def __init__(self, filename, sheet_uuid, paths, keys=None, paper="A4", title="", root=False, pages=None):
        self.filename, self.uuid, self.paths, self.paper, self.title, self.root = filename, sheet_uuid, paths, paper, title, root
        self.keys = keys or [""] * len(paths)
        self.pages = pages
        self.items = []
        self.libs = []
        self.parts = {}
        self.pwr_n = 0
        self.wires = []
        self.pin_points = []
        self.junctions = set()
        self.label_points = []
        self.nc_points = set()
        self.tag = os.path.splitext(os.path.basename(filename))[0]
        self.code = re.sub(r"[^A-Za-z0-9]", "", self.tag).upper()      # unique per file: used in #PWR references

    # ------------------------------------------------------------ symbols
    def place(self, lib_id, ref, x, y, rot=0, mirror=None, unit=1, value=None, dnp=False, refpos=None, valpos=None,
              show_value=True, show_ref=True, uuid=None, fields=None, justify=None, text_rot=None):
        x, y = g(x), g(y)
        L = Lib.sym(lib_id)
        if lib_id not in self.libs:
            self.libs.append(lib_id)
        part = Part(self, lib_id, ref, x, y, rot, mirror, unit)
        P = L["props"]
        refs = [ref.replace("{k}", k) for k in self.keys]
        u = uuid or uid(self.tag, "sym", ref, unit)
        npins = len(part.pins)
        two_pin = npins == 2 and not L["power"]
        # --- text positions
        def raw(px, py):
            if mirror == "y":
                px = -px
            return (x + px, y - py) if rot == 0 else (x - py, y - px) if rot == 90 else (x - px, y + py) if rot == 180 else (x + py, y + px)
        if two_pin:
            p0 = part.pins[sorted(part.pins)[0]]
            vertical = abs(p0[0] - x) < 0.01                 # as placed on the sheet
            trot = 90 if rot in (90, 270) else 0             # stored angle + symbol rotation = horizontal text
            if vertical:
                rp, vp, jst = (x + 2.54, y - 1.27), (x + 2.54, y + 1.27), "left"
            else:
                rp, vp, jst = (x, y - 5.08), (x, y - 3.048), None
        else:
            r0, v0 = P["Reference"], P["Value"]
            rp, vp = raw(r0["x"], r0["y"]), raw(v0["x"], v0["y"])
            jst = r0["justify"] if (rot == 0 and not mirror) else None
            trot = 0
        if justify is None and refpos is None and valpos is None:
            justify = jst
        refpos = refpos or rp
        valpos = valpos or vp
        if text_rot is not None:
            trot = text_rot
        val = value if value is not None else P["Value"]["value"]
        out = [f"{T}(symbol", f'{T*2}(lib_id "{lib_id}")', f"{T*2}(at {f(x)} {f(y)} {rot})"]
        if mirror:
            out.append(f"{T*2}(mirror {mirror})")
        out += [f"{T*2}(unit {unit})", f"{T*2}(body_style 1)", f"{T*2}(exclude_from_sim no)", f"{T*2}(in_bom {'yes' if L['in_bom'] else 'no'})",
                f"{T*2}(on_board yes)", f"{T*2}(in_pos_files yes)", f"{T*2}(dnp {'yes' if dnp else 'no'})", f'{T*2}(uuid "{u}")']
        is_pwr = L["power"]
        out += prop_inst("Reference", refs[0], refpos[0], refpos[1], trot, hide=is_pwr or not show_ref, justify=justify)
        out += prop_inst("Value", val, valpos[0], valpos[1], trot, hide=(not show_value), justify=justify)
        for name, p in P.items():
            if name in ("Reference", "Value") or p["private"] or name.startswith("ki_"):
                continue
            v = (fields or {}).get(name, p["value"])
            out += prop_inst(name, v, x, y, 0, hide=True)
        for num in part.pins:
            out += [f'{T*2}(pin "{num}"', f'{T*3}(uuid "{uid(self.tag, "pin", ref, unit, num)}")', f"{T*2})"]
        out += [f"{T*2}(instances", f'{T*3}(project "{PROJECT}"']
        for pth, r in zip(self.paths, refs):
            out += [f'{T*4}(path "{pth}"', f'{T*5}(reference "{r}")', f"{T*5}(unit {unit})", f"{T*4})"]
        out += [f"{T*3})", f"{T*2})", f"{T})"]
        self.items.append(out)
        self.parts[(ref, unit)] = part
        for num, pt in part.pins.items():
            self.pin_points.append((pt, ref, num))
        return part

    def power(self, name, x, y, rot=0):
        """Power symbol with its pin at (x, y). rot 0 = as drawn in the library (GND points down, rails up)."""
        self.pwr_n += 1
        lib = power_lib(name)
        ref = f"#PWR{self.code}{{k}}{self.pwr_n:03d}" if name != "PWR_FLAG" else f"#FLG{self.code}{{k}}{self.pwr_n:03d}"
        P = Lib.sym(lib)["props"]
        v0 = P["Value"]
        # value text: keep the library offset, rotated with the symbol; sideways symbols get horizontal text beside them
        dx, dy = v0["x"], v0["y"]
        off = abs(dy) + 0.635
        if rot == 0:
            vx, vy, jst, trot = x + dx, y - dy, None, 0
        elif rot == 180:
            vx, vy, jst, trot = x - dx, y + dy, None, 0
        else:
            left = (rot == 90) == (dy > 0)          # which side the symbol body points to
            vx, vy, trot = (x - 3.81 if left else x + 3.81), y, 90
            want = "right" if left else "left"
            # KiCad mirrors the justification of fields on symbols rotated by 90 degrees (not 270)
            jst = {"left": "right", "right": "left"}[want] if rot == 90 else want
        return self.place(lib, ref, x, y, rot, refpos=(x, y), valpos=(vx, vy), show_value=(name != "PWR_FLAG"), justify=jst, text_rot=trot)

    # ------------------------------------------------------------ wiring
    def wire(self, *pts):
        pts = [(g(p[0]), g(p[1])) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError(f"{self.tag}: diagonal wire {a} -> {b}")
            self.wires.append((a, b))
            self.items.append([f"{T}(wire", f"{T*2}(pts", f"{T*3}(xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})", f"{T*2})", f"{T*2}(stroke",
                               f"{T*3}(width 0)", f"{T*3}(type default)", f"{T*2})", f'{T*2}(uuid "{uid(self.tag, "w", len(self.wires), a, b)}")', f"{T})"])

    def hv(self, a, b):
        """L-shaped wire: horizontal first, then vertical."""
        self.wire(a, (b[0], a[1]), b)

    def vh(self, a, b):
        self.wire(a, (a[0], b[1]), b)

    def junction(self, x, y):
        x, y = g(x), g(y)
        if (x, y) in self.junctions:
            return
        self.junctions.add((x, y))
        self.items.append([f"{T}(junction", f"{T*2}(at {f(x)} {f(y)})", f"{T*2}(diameter 0)", f"{T*2}(color 0 0 0 0)",
                           f'{T*2}(uuid "{uid(self.tag, "j", x, y)}")', f"{T})"])

    def nc(self, *pts):
        for p in pts:
            x, y = g(p[0]), g(p[1])
            self.nc_points.add((x, y))
            self.items.append([f"{T}(no_connect", f"{T*2}(at {f(x)} {f(y)})", f'{T*2}(uuid "{uid(self.tag, "nc", x, y)}")', f"{T})"])

    def label(self, name, x, y, rot=0):
        x, y = g(x), g(y)
        just = {0: "left bottom", 90: "left bottom", 180: "right bottom", 270: "right bottom"}[rot]
        self.label_points.append(((x, y), name))
        self.items.append([f'{T}(label "{esc(name)}"', f"{T*2}(at {f(x)} {f(y)} {rot})", f"{T*2}(effects", f"{T*3}(font", f"{T*4}(size 1.27 1.27)",
                           f"{T*3})", f"{T*3}(justify {just})", f"{T*2})", f'{T*2}(uuid "{uid(self.tag, "l", name, x, y)}")', f"{T})"])

    def hlabel(self, name, x, y, shape="input", rot=0):
        x, y = g(x), g(y)
        just = {0: "left", 90: "left", 180: "right", 270: "right"}[rot]
        self.label_points.append(((x, y), name))
        self.hlabels = getattr(self, "hlabels", []) + [(name, shape)]
        self.items.append([f'{T}(hierarchical_label "{esc(name)}"', f"{T*2}(shape {shape})", f"{T*2}(at {f(x)} {f(y)} {rot})", f"{T*2}(effects",
                           f"{T*3}(font", f"{T*4}(size 1.27 1.27)", f"{T*3})", f"{T*3}(justify {just})", f"{T*2})",
                           f'{T*2}(uuid "{uid(self.tag, "hl", name, x, y)}")', f"{T})"])

    # --- convenience: stub + label / power
    def net(self, pt, name, d="r", n=2.54, hier=None):
        """Wire stub of length n from pt in direction d (l/r/u/d) ending in a label (or hierarchical label)."""
        dx, dy = {"l": (-n, 0), "r": (n, 0), "u": (0, -n), "d": (0, n)}[d]
        e = (pt[0] + dx, pt[1] + dy)
        self.wire(pt, e)
        rot = {"l": 180, "r": 0, "u": 90, "d": 270}[d]
        if hier:
            self.hlabel(name, e[0], e[1], hier, rot)
        else:
            self.label(name, e[0], e[1], rot)
        return e

    def pwr(self, pt, name, d=None, n=2.54):
        """Wire stub from pt to a power symbol. Default direction: down for grounds, up for rails."""
        gnd = name.startswith("GND")
        d = d or ("d" if gnd else "u")
        dx, dy = {"l": (-n, 0), "r": (n, 0), "u": (0, -n), "d": (0, n)}[d]
        e = (pt[0] + dx, pt[1] + dy)
        if n:
            self.wire(pt, e)
        if gnd:
            rot = {"d": 0, "r": 90, "u": 180, "l": 270}[d]
        else:
            rot = {"u": 0, "l": 90, "d": 180, "r": 270}[d]
        self.power(name, e[0], e[1], rot)
        return e

    # ------------------------------------------------------------ graphics
    def text(self, s, x, y, size=1.27, bold=False, justify="left bottom"):
        self.items.append([f'{T}(text "{esc(s)}"', f"{T*2}(exclude_from_sim no)", f"{T*2}(at {f(x)} {f(y)} 0)", f"{T*2}(effects", f"{T*3}(font",
                           f"{T*4}(size {size} {size})"] + ([f"{T*4}(bold yes)"] if bold else []) + [f"{T*3})", f"{T*3}(justify {justify})", f"{T*2})",
                           f'{T*2}(uuid "{uid(self.tag, "t", s[:40], x, y)}")', f"{T})"])

    def box(self, x1, y1, x2, y2, title=None, dash=True):
        self.items.append([f"{T}(rectangle", f"{T*2}(start {f(x1)} {f(y1)})", f"{T*2}(end {f(x2)} {f(y2)})", f"{T*2}(stroke", f"{T*3}(width 0)",
                           f"{T*3}(type {'dash' if dash else 'default'})", f"{T*2})", f"{T*2}(fill", f"{T*3}(type none)", f"{T*2})",
                           f'{T*2}(uuid "{uid(self.tag, "box", x1, y1, x2, y2)}")', f"{T})"])
        if title:
            self.text(title, x1 + 1.27, y1 + 3.175, 1.524, bold=True)

    def raw(self, lines):
        self.items.append(list(lines))

    # ------------------------------------------------------------ sub-sheets
    def subsheet(self, name, filename, x, y, w, h, uuid, pins, page):
        """Sheet symbol on this sheet. pins: [(name, shape, side, offset)], side l/r, offset from the top edge.
        Returns {pin name: (x, y)}."""
        lines, pos = sheet_symbol(self.tag, name, filename, x, y, w, h, uuid, pins, page, self.paths)
        for pname, pt in pos.items():
            self.pin_points.append((pt, name, pname))
        self.items.append(lines)
        return pos

    # ------------------------------------------------------------ output
    def auto_junctions(self):
        """Junction wherever a wire end, pin or label... touches the inside of another wire, or 3+ ends meet."""
        ends = {}
        for a, b in self.wires:
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
        pts = set(ends) | {p for p, _, _ in self.pin_points}
        for p in pts:
            inside = False
            for a, b in self.wires:
                if p != a and p != b and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]):
                    inside = True
                    break
            n = ends.get(p, 0) + sum(1 for q, _, _ in self.pin_points if q == p)
            if inside or n >= 3:
                self.junction(*p)

    def check(self):
        """Dangling wire ends and unconnected pins (cheap sanity check before ERC)."""
        problems = []
        ends = {}
        for a, b in self.wires:
            for p in (a, b):
                ends[p] = ends.get(p, 0) + 1
        pinpts = {p for p, _, _ in self.pin_points}
        lblpts = {p for p, _ in self.label_points}

        def on_wire(p):
            return any(min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]) for a, b in self.wires)
        for p, n in ends.items():
            if n == 1 and p not in pinpts and p not in lblpts and p not in self.junctions and p not in self.nc_points:
                inside = any(p != a and p != b and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
                             for a, b in self.wires)
                if not inside:
                    problems.append(f"dangling wire end at {p}")
        for p, name in self.label_points:
            if not on_wire(p) and p not in pinpts:
                problems.append(f"label {name} at {p} is not on a wire or pin")
        return problems

    def text_out(self):
        self.auto_junctions()
        head = ["(kicad_sch", f"{T}(version 20260306)", f'{T}(generator "eeschema")', f'{T}(generator_version "10.0")', f'{T}(uuid "{self.uuid}")',
                f'{T}(paper "{self.paper}")']
        if self.title:
            head += [f"{T}(title_block", f'{T*2}(title "{esc(self.title)}")', f'{T*2}(rev "1.0")', f'{T*2}(company "{esc(COMPANY)}")', f"{T})"]
        libs = [f"{T}(lib_symbols"] + [l for lid in self.libs for l in Lib.embed(lid)] + [f"{T})"] if self.libs else [f"{T}(lib_symbols)"]
        tail = []
        if self.root:
            tail += [f"{T}(sheet_instances", f'{T*2}(path "/"', f'{T*3}(page "1")', f"{T*2})", f"{T})"]
        tail += [f"{T}(embedded_fonts no)", ")", ""]
        return "\n".join(head + libs + [l for it in self.items for l in it] + tail)

    def save(self, directory):
        p = self.check()
        for m in p:
            print(f"  [{self.tag}] {m}")
        open(os.path.join(directory, self.filename), "w").write(self.text_out())
        n_sym = sum(1 for it in self.items if it[0] == f"{T}(symbol")
        print(f"{self.filename}: {n_sym} symbols, {len(self.wires)} wires, {len(self.junctions)} junctions, {len(p)} check messages")


# ---------------------------------------------------------------- helpers for sheet scripts
R = lambda v: "mri_preamp:R_" + v               # R("22R_0603"): one library symbol per orderable part
C = lambda v: "mri_preamp:C_" + v               # C("100p_C0G_0603")
L = lambda v: "mri_preamp:L_" + v               # L("680n_1008")


def inst_path(*ids):
    """Instance path of a sheet: the uuids of the sheet symbols from the root down, e.g. inst_path(sheet_uuids()["Data acquisition"])."""
    return "/" + "/".join((ROOT,) + ids)


def sheet_uuids(sch):
    """{sheet name: (uuid of the sheet symbol, file name)} for the sheet symbols drawn in the file `sch`."""
    out = {}
    for b in blocks(open(sch).read().split("\n"), T):
        if b[0] == T + "(sheet":
            t = "\n".join(b)
            out[re.search(r'\(property "Sheetname" "([^"]*)"', t).group(1)] = (re.search(r'\n\t\t\(uuid "([^"]+)"\)', t).group(1),
                                                                             re.search(r'\(property "Sheetfile" "([^"]*)"', t).group(1))
    return out


def rv(S, lib, ref, x, y, **kw):
    """Vertical two-pin part centred at (x, y): pin 1 on top."""
    return S.place(lib, ref, x, y, 0, **kw)


def rh(S, lib, ref, x, y, **kw):
    """Horizontal two-pin part centred at (x, y): pin 1 on the left."""
    return S.place(lib, ref, x, y, 90, **kw)


def shunt(S, lib, ref, pt, gnd="GND", **kw):
    """Vertical part hanging from pt (pin 1 at pt) to a ground symbol."""
    p = rv(S, lib, ref, pt[0], pt[1] + 3.81, **kw)
    S.power(gnd, p["2"][0], p["2"][1])
    return p


def decap(S, lib, ref, x, y, rail, gnd="GND", **kw):
    """Stand-alone decoupling capacitor: rail symbol on top, ground below. (x, y) is the cap centre."""
    p = rv(S, lib, ref, x, y, **kw)
    S.power(rail, p["1"][0], p["1"][1])
    S.power(gnd, p["2"][0], p["2"][1])
    return p


def tp(S, ref, pt, d="r", n=2.54):
    """Test point on a stub from pt, in direction d (l/r/u/d)."""
    dx, dy = {"l": (-n, 0), "r": (n, 0), "u": (0, -n), "d": (0, n)}[d]
    e = (pt[0] + dx, pt[1] + dy)
    S.wire(pt, e)
    rot = {"u": 0, "l": 90, "d": 180, "r": 270}[d]
    rp = {"u": (e[0], e[1] - 3.81), "d": (e[0], e[1] + 3.81), "l": (e[0] - 3.175, e[1]), "r": (e[0] + 3.175, e[1])}[d]
    just = {"u": None, "d": None, "l": "left", "r": "left"}[d]      # sideways: horizontal text beside the pad
    return S.place("Connector:TestPoint", ref, e[0], e[1], rot, refpos=rp, valpos=e, show_value=False,
                   text_rot=90 if d in "lr" else 0, justify=just)
