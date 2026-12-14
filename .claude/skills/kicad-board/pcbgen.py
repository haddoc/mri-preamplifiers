#!/usr/bin/env python3
"""Write a 4-layer RF board from a Python description, with KiCad's own pcbnew. Example: tav541_30mhz/kicad/gen_layout.py

    KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $KPY <design>/kicad/gen_layout.py [out.kicad_pcb]

Needs KiCad's Python (pcbnew). Coordinates are mm from the board's top-left corner, y down; angles are KiCad's.
Footprints come from the schematic's netlist and keep the symbol's UUID, fields and DNP flag, so *Update PCB from
Schematic* keeps working. Re-running the script overwrites the board: only do it while nobody has edited it in KiCad.

    b = Board(Design("tav541_30mhz"), 37, 17)
    b.place({"J1": (4.25, 12.6, 0), ...})         # ref -> x, y, angle
    b.track("/RF_IN", 1.0, ["J1.1", (9, 12.6)])   # a point is (x, y), "REF.PAD" or ("REF.PAD", dx, dy)
    b.via("VDD", (20, 5)); b.zone("VDD", "In2", [(x, y), ...]); b.keepout([...], layers, tracks=True)
    b.ground()                                    # GND pour on all layers, a via at each GND pad, stitching
    b.labels(); b.save(out)
"""
import math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew                                          # noqa: E402
from netlist import export, find, sexpr, val           # noqa: E402

KICAD_FP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib")
OX, OY = 100.0, 60.0                                   # board corner on the page
LAYER = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
CU = list(LAYER.values())
mm = pcbnew.FromMM
H_PREPREG, ER = 0.2104, 4.4                            # outer prepreg (7628) of the stackup below

STACKUP = f"""(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness {H_PREPREG}) (material "FR4 7628") (epsilon_r {ER}) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 2" (type "core") (thickness 1.02) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 3" (type "prepreg") (thickness {H_PREPREG}) (material "FR4 7628") (epsilon_r {ER}) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "Immersion silver")
			(dielectric_constraints no)
		)"""


def strip_inductance(w, h=H_PREPREG, t=0.035):
    """nH per mm of a strip over a ground plane (Hammerstad, air line: L' = Z_air / c)."""
    u = w / h + t / (math.pi * h) * (1 + math.log(2 * h / t))
    z = 60 * math.log(8 / u + u / 4) if u <= 1 else 120 * math.pi / (u + 1.393 + 0.667 * math.log(u + 1.444))
    return z / 299.792458


def via_inductance(h=H_PREPREG, d=0.3):
    """nH of a via of length h to a plane (Goldfarb and Pucel)."""
    r = d / 2; s = math.hypot(r, h)
    return 0.2 * (h * math.log((h + s) / r) + 1.5 * (r - s))


class Board:
    def __init__(self, design, w, h):
        self.d, self.w, self.h = design, w, h
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(4)
        root = sexpr(open(export(design.root_sch)).read())
        self.nets = {}
        pin_net = {}
        for n in find(find(root, "nets")[0], "net"):
            ni = pcbnew.NETINFO_ITEM(self.b, val(n, "name")); self.b.Add(ni); self.nets[val(n, "name")] = ni
            for x in find(n, "node"):
                pin_net[(val(x, "ref"), val(x, "pin"))] = ni
        self.fp = {}
        for c in find(find(root, "components")[0], "comp"):
            self._footprint(c, pin_net)
        self._outline()
        self.voids = []

    def _footprint(self, c, pin_net):
        ref, fpid = val(c, "ref"), val(c, "footprint")
        nick, name = fpid.split(":")
        libdir = os.path.join(LIB if nick == "mri_preamp" else KICAD_FP, nick + ".pretty")
        f = pcbnew.FootprintLoad(libdir, name)
        if f is None:
            sys.exit(f"{ref}: footprint {fpid} not found")
        f.SetFPID(pcbnew.LIB_ID(nick, name)); f.SetReference(ref); f.SetValue(val(c, "value"))
        f.SetPath(pcbnew.KIID_PATH("/" + val(c, "tstamps")))
        f.SetSheetname("/"); f.SetSheetfile(os.path.basename(self.d.root_sch))
        fields = {val(x, "name"): x[2] if len(x) > 2 else "" for x in find(find(c, "fields")[0], "field")}
        fields["Datasheet"], fields["Description"] = val(c, "datasheet"), val(c, "description")
        for k, v in fields.items():
            if k != "Footprint":
                f.SetField(k, v)
                fl = f.GetField(k); fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
        props = {val(p, "name") for p in find(c, "property")}
        f.SetDNP("dnp" in props); f.SetExcludedFromBOM("exclude_from_bom" in props)
        self.b.Add(f)
        for p in f.Pads():
            if (ref, p.GetNumber()) in pin_net:
                p.SetNet(pin_net[(ref, p.GetNumber())])
        self.fp[ref] = f

    def _outline(self, r=1.0):
        w, h = self.w, self.h; k = r * (1 - math.sqrt(.5))
        def add(shape, *pts):
            s = pcbnew.PCB_SHAPE(self.b, shape); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
            if shape == pcbnew.SHAPE_T_ARC:
                s.SetArcGeometry(*[self.v(p) for p in pts])
            else:
                s.SetStart(self.v(pts[0])); s.SetEnd(self.v(pts[1]))
            self.b.Add(s)
        S, A = pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_ARC
        add(S, (r, 0), (w - r, 0)); add(S, (w, r), (w, h - r)); add(S, (w - r, h), (r, h)); add(S, (0, h - r), (0, r))
        add(A, (0, r), (k, k), (r, 0)); add(A, (w - r, 0), (w - k, k), (w, r))
        add(A, (w, h - r), (w - k, h - k), (w - r, h)); add(A, (r, h), (k, h - k), (0, h - r))

    # ---- geometry
    def v(self, p):
        return pcbnew.VECTOR2I(mm(round(OX + p[0], 4)), mm(round(OY + p[1], 4)))

    def pad(self, s):
        ref, num = s.split(".")
        ps = [p for p in self.fp[ref].Pads() if p.GetNumber() == num]
        if not ps:
            sys.exit(f"no pad {s}")
        return ps[0]

    def pt(self, p):
        dx = dy = 0
        if isinstance(p, tuple) and isinstance(p[0], str):
            p, dx, dy = p
        if isinstance(p, str):
            c = self.pad(p).GetPosition(); p = (c.x / 1e6 - OX, c.y / 1e6 - OY)
        return p[0] + dx, p[1] + dy

    # ---- items
    def place(self, pos):
        for ref, (x, y, a) in pos.items():
            self.fp[ref].SetPosition(self.v((x, y))); self.fp[ref].SetOrientationDegrees(a)
        missing = set(self.fp) - set(pos)
        if missing:
            sys.exit(f"not placed: {sorted(missing)}")

    def track(self, net, w, pts, layer="F"):
        for s in pts:                                                     # a pad named in a track must be on its net
            s = s[0] if isinstance(s, tuple) and isinstance(s[0], str) else s
            if isinstance(s, str) and self.pad(s).GetNetname() != net:
                sys.exit(f"track on {net}: pad {s} is on {self.pad(s).GetNetname()}")
        pts = [self.pt(p) for p in pts]
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(self.v(a)); t.SetEnd(self.v(c)); t.SetWidth(mm(w))
            t.SetLayer(LAYER[layer]); t.SetNet(self.nets[net]); self.b.Add(t)

    def via(self, net, *pts, d=0.5, drill=0.3):
        for p in pts:
            q = pcbnew.PCB_VIA(self.b); q.SetPosition(self.v(self.pt(p))); q.SetWidth(mm(d)); q.SetDrill(mm(drill))
            q.SetNet(self.nets[net]); self.b.Add(q)

    def zone(self, net, layers, pts, prio=1, clearance=0.2, solid=True, min_w=0.2):
        z = pcbnew.ZONE(self.b); ls = pcbnew.LSET()
        for l in ([layers] if isinstance(layers, str) else layers):
            ls.AddLayer(LAYER[l])
        z.SetLayerSet(ls); z.SetNet(self.nets[net]); z.SetAssignedPriority(prio)
        z.AddPolygon(pcbnew.VECTOR_VECTOR2I([self.v(p) for p in pts]))
        z.SetLocalClearance(mm(clearance)); z.SetMinThickness(mm(min_w))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.6))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(f"{net} {'/'.join(layers) if not isinstance(layers, str) else layers}")
        self.b.Add(z); return z

    def keepout(self, pts, layers, name, tracks=False):
        z = pcbnew.ZONE(self.b); z.SetIsRuleArea(True); ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(LAYER[l])
        z.SetLayerSet(ls); z.AddPolygon(pcbnew.VECTOR_VECTOR2I([self.v(p) for p in pts])); z.SetZoneName(name)
        z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(tracks)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        self.b.Add(z)
        self.voids.append(z)

    # ---- ground
    def _via_ok(self, p, d=0.5, drill=0.3, gap=0.2, planes=True):
        x, y = p
        if not (d / 2 + 0.5 <= x <= self.w - d / 2 - 0.5 and d / 2 + 0.5 <= y <= self.h - d / 2 - 0.5):
            return False
        if min(x, self.w - x) + min(y, self.h - y) < 2.2:                 # rounded corners
            return False
        v = self.v(p); r = mm(d / 2)
        for z in self.voids:
            if z.Outline().Collide(v, r):
                return False
        for z in self.b.Zones():                                          # copper areas of other nets; a plane on In2 may be pierced
            if planes and z.IsOnLayer(pcbnew.In2_Cu):
                continue
            if not z.GetIsRuleArea() and z.GetNetname() != "GND" and z.Outline().Collide(v, r + mm(gap)):
                return False
        for f in self.fp.values():
            for q in f.Pads():
                g = gap if q.GetNetname() != "GND" else 0.1
                if any(q.IsOnLayer(l) and q.GetEffectiveShape(l).Collide(v, r + mm(g)) for l in CU):
                    return False
        for t in self.b.GetTracks():
            if t.GetClass() == "PCB_VIA":
                c = t.GetPosition(); dist = math.hypot(c.x - v.x, c.y - v.y)
                if dist < mm(drill + 0.25) or (t.GetNetname() != "GND" and dist < r + t.GetWidth(pcbnew.F_Cu) / 2 + mm(gap)):
                    return False
            elif t.GetNetname() != "GND" and t.GetEffectiveShape().Collide(v, r + mm(gap)):
                return False
        return True

    def ground(self, skip=(), pitch=1.3, edge=0.8):
        """GND on all layers. A via beside every SMD GND pad (not those in `skip`), then stitching on a grid and along the edge."""
        e = 0.5
        box = [(e, e), (self.w - e, e), (self.w - e, self.h - e), (e, self.h - e)]
        self.zone("GND", ["F", "In1", "In2", "B"], box, prio=0, solid=False)
        far = []
        for ref, f in sorted(self.fp.items()):
            for q in f.Pads():
                if q.GetNetname() != "GND" or q.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or f"{ref}.{q.GetNumber()}" in skip:
                    continue
                c = q.GetPosition(); cx, cy = c.x / 1e6 - OX, c.y / 1e6 - OY; n = 0
                cand = sorted((math.hypot(dx, dy), dx, dy) for i in range(-14, 15) for j in range(-14, 15) for dx, dy in [(i * .125, j * .125)])
                for dist, dx, dy in cand:
                    if dist < 1.7 and self._via_ok((cx + dx, cy + dy)):
                        self.via("GND", (cx + dx, cy + dy)); self.track("GND", 0.4 if min(q.GetSizeX(), q.GetSizeY()) > mm(.5) else 0.25, [(cx, cy), (cx + dx, cy + dy)]); n += 1
                        if n == (2 if min(q.GetSizeX(), q.GetSizeY()) > mm(0.8) else 1):
                            break
                if not n:
                    far.append(f"{ref}.{q.GetNumber()}")
        if far:
            print("no via within 1.7 mm of GND pads:", *far)
        pts = []
        nx, ny = round((self.w - 2 * edge) / pitch), round((self.h - 2 * edge) / pitch)
        for i in range(nx + 1):
            for j in range(ny + 1):
                on_edge = i in (0, nx) or j in (0, ny)
                pts.append((0 if on_edge else 1, edge + i * (self.w - 2 * edge) / nx, edge + j * (self.h - 2 * edge) / ny))
        for _, x, y in sorted(pts):
            near = any(t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and
                       math.hypot(t.GetPosition().x - self.v((x, y)).x, t.GetPosition().y - self.v((x, y)).y) < mm(0.8 * pitch) for t in self.b.GetTracks())
            if not near and self._via_ok((x, y), planes=False):
                self.via("GND", (x, y))

    # ---- text
    def text(self, s, x, y, size=0.8, layer=pcbnew.F_SilkS, angle=0, bold=False):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetPosition(self.v((x, y))); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * (.18 if bold else .15)))
        t.SetTextAngleDegrees(angle); t.SetMirrored(layer == pcbnew.B_SilkS); self.b.Add(t); return t

    def labels(self, size=0.8, fixed={}, skip_silk=()):
        """Reference on the fab layer at every part, and on the silkscreen where it fits beside the part."""
        blocks = []                                                        # boxes no silk text may touch
        for f in self.fp.values():
            for p in f.Pads():
                bb = p.GetBoundingBox(); bb.Inflate(mm(.1)); blocks.append(bb)
            cy = f.GetCourtyard(pcbnew.F_CrtYd).BBox(); cy.Inflate(mm(-.28)); blocks.append(cy)
        for t in self.b.GetDrawings():
            if t.GetLayer() == pcbnew.F_SilkS:
                blocks.append(t.GetBoundingBox())
        lost = []
        for ref, f in sorted(self.fp.items(), key=lambda k: -k[1].GetArea()):
            for it in list(f.GraphicalItems()):
                if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == "PCB_TEXT" and it.GetText() == "${REFERENCE}":
                    it.SetTextAngleDegrees(0 if f.GetOrientationDegrees() % 180 == 0 else 90)
            if not any(it.GetClass() == "PCB_TEXT" and it.GetText() == "${REFERENCE}" for it in f.GraphicalItems()):
                c = f.GetPosition(); self.text(ref, c.x / 1e6 - OX, c.y / 1e6 - OY, size * .75, pcbnew.F_Fab)       # solder jumpers have none
            f.Value().SetVisible(False)
            r = f.Reference(); r.SetVisible(True); r.SetLayer(pcbnew.F_SilkS)
            r.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); r.SetTextThickness(mm(size * .15)); r.SetKeepUpright(True)
            bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox(); c = bb.Centre(); hw, hh = bb.GetWidth() / 2, bb.GetHeight() / 2
            cands = []
            if ref in fixed:
                x, y, a = fixed[ref]; r.SetPosition(self.v((x, y))); r.SetTextAngleDegrees(a); blocks.append(r.GetBoundingBox()); continue
            for a in (0, 90):
                tw, th = (len(ref) * size * .9, size) if a == 0 else (size, len(ref) * size * .9)
                tw, th = mm(tw) / 2, mm(th) / 2
                for k in [i * .2 for i in range(-5, 6)]:
                    for s in (-1, 1):
                        cands += [(abs(k) + a / 90 * .3, a, c.x + k * hw, c.y + s * (hh + th - mm(.1))), (abs(k) + a / 90 * .3, a, c.x + s * (hw + tw - mm(.1)), c.y + k * hh)]
            for _, a, x, y in sorted(cands):
                r.SetPosition(pcbnew.VECTOR2I(int(x), int(y))); r.SetTextAngleDegrees(a); tb = r.GetBoundingBox()
                inside = tb.GetLeft() > mm(OX + .2) and tb.GetRight() < mm(OX + self.w - .2) and tb.GetTop() > mm(OY + .2) and tb.GetBottom() < mm(OY + self.h - .2)
                if inside and not any(tb.Intersects(o) for o in blocks):
                    blocks.append(tb); break
            else:
                r.SetVisible(False); r.SetPosition(f.GetPosition()); lost.append(ref)
        if lost:
            print("no room for a silkscreen reference (fab layer only):", *lost)

    # ---- output
    def save(self, out):
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())
        pcbnew.SaveBoard(out, self.b, True)
        t = open(out).read()
        t = re.sub(r"\n\t\t\(stackup\n.*?\n\t\t\)", "", t, flags=re.S)
        t = t.replace("(setup\n", "(setup\n\t\t" + STACKUP + "\n", 1)
        t = re.sub(r'\(title_block.*?\n\t\)\n\t', "", t, flags=re.S)
        t = t.replace('(paper "A4")', f'(paper "A4")\n\t(title_block\n\t\t(title "{self.title}")\n\t\t(rev "1.0")\n\t)', 1)
        open(out, "w").write(t)
        n = sum(1 for x in self.b.GetTracks() if x.GetClass() == "PCB_VIA")
        court = sum(f.GetCourtyard(pcbnew.F_CrtYd).Area() for f in self.fp.values()) / 1e12
        print(f"{out}: {self.w} x {self.h} mm = {self.w * self.h:.0f} mm2, courtyards {court:.0f} mm2 ({100 * court / self.w / self.h:.0f} %), {n} vias")

    title = ""
