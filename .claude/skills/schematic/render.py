"""Render a .sch text file as <name>.svg + <name>.png next to it.

    python3 .claude/skills/schematic/render.py <design>/figures/<name>.sch [more.sch ...]

A .sch file is a list of hand-placed drawing commands, one per line (see
SKILL.md for the command reference). Coordinates are "x,y" in pixels; y is
offset by OY so the title fits above the drawing.
"""

import re
import shlex
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

INKSCAPE = "/Applications/Inkscape.app/Contents/MacOS/inkscape"
OY = 70
INK = "#222"
COLORS = {"black": INK, "grey": "#555", "pin": "#777", "blue": "#2a5db0",
          "green": "#2f6e46", "red": "#a33"}
KWARG = re.compile(r"^([a-z]+)=(\S*)$")


class Drawing:
    def __init__(self):
        self.out: list[str] = []
        self.size = (1200, 800)
        self.title = ""
        self.subtitle = ""
        self.notes: list[str] = []

    # ---- primitives ----
    def text(self, x, y, s, size=12, weight="normal", anchor="middle", fill=INK):
        self.out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{fill}">{escape(s)}</text>'
        )

    def wire(self, pts, color=INK, width=1.6):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        self.out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    def dot(self, x, y):
        self.out.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{INK}"/>')

    def term(self, x, y, label="", sub="", side="left"):
        self.out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" stroke="{INK}" '
                        f'stroke-width="1.6"/>')
        if side in ("left", "right"):
            dx, anchor = (-10, "end") if side == "left" else (12, "start")
            if label:
                self.text(x + dx, y - 4 if sub else y + 4, label, 12, "bold", anchor)
            if sub:
                self.text(x + dx, y + 11, sub, 11, anchor=anchor, fill=COLORS["grey"])
        else:
            yy = y - 17 if side == "above" else y + 25
            if label:
                self.text(x, yy, label, 11.5, "bold")
            if sub:
                self.text(x, yy + (-14 if side == "above" else 14), sub, 11, fill=COLORS["grey"])

    def gnd(self, x, y):
        for i, half in enumerate((12, 8, 4)):
            self.wire([(x - half, y + i * 5), (x + half, y + i * 5)])

    def _labels(self, p1, p2, ref, val, side, off=0):
        """off: extra clearance for symbols wider than a resistor."""
        (x1, y1), (x2, y2) = p1, p2
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if y1 == y2:
            yy = cy + 27 + off if side == "below" else cy - 17 - off
            self.text(cx, yy, f"{ref}  {val}".strip(), 12)
        else:
            dx, anchor = (-20 - off, "end") if side == "left" else (20 + off, "start")
            self.text(cx + dx, cy - 2, ref, 12, anchor=anchor)
            self.text(cx + dx, cy + 13, val, 12, anchor=anchor)

    def _two_pin(self, p1, p2, half):
        """Wire the segment p1-p2 up to a gap of +-half around its centre."""
        (x1, y1), (x2, y2) = p1, p2
        if x1 != x2 and y1 != y2:
            raise ValueError(f"two-pin part must be horizontal or vertical: {p1} {p2}")
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if y1 == y2:
            s = 1 if x2 > x1 else -1
            self.wire([p1, (cx - s * half, cy)])
            self.wire([(cx + s * half, cy), p2])
        else:
            s = 1 if y2 > y1 else -1
            self.wire([p1, (cx, cy - s * half)])
            self.wire([(cx, cy + s * half), p2])
        return cx, cy, y1 == y2

    def res(self, p1, p2, ref="", val="", side="right", fill="white"):
        cx, cy, horiz = self._two_pin(p1, p2, 28)
        w, h = (56, 18) if horiz else (18, 56)
        f = "#ddd" if fill == "grey" else "#fff"
        self.out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
                        f'fill="{f}" stroke="{INK}" stroke-width="1.6"/>')
        self._labels(p1, p2, ref, val, side)

    def cap(self, p1, p2, ref="", val="", side="right", var=False):
        cx, cy, horiz = self._two_pin(p1, p2, 4)
        for d in (-4, 4):
            a, b = ((cx + d, cy - 13), (cx + d, cy + 13)) if horiz else \
                   ((cx - 13, cy + d), (cx + 13, cy + d))
            self.wire([a, b], width=2.4)
        if var:  # trimmer: arrow through the plates
            x0, y0, x1, y1 = cx - 14, cy + 14, cx + 14, cy - 14
            self.wire([(x0, y0), (x1, y1)], width=1.3)
            self.out.append(f'<path d="M{x1},{y1} l-8,2 l6,6 Z" fill="{INK}"/>')
        self._labels(p1, p2, ref, val, side, off=6 if var else 0)

    def ind(self, x, y, n=4, ref="", val="", dir="down", side="right"):
        """Inductor: n bumps of 32 px going down (bumps to the right) or right
        (bumps upward) from (x, y)."""
        step = "0,32" if dir == "down" else "32,0"
        bumps = " ".join(f"a16,16 0 0 1 {step}" for _ in range(n))
        self.out.append(f'<path d="M{x},{y} {bumps}" fill="none" stroke="#3f8a5a" '
                        f'stroke-width="2.2"/>')
        end = (x, y + 32 * n) if dir == "down" else (x + 32 * n, y)
        if dir == "down" and side == "right":
            self._labels((x, y), end, ref, val, side, off=10)
        else:
            self._labels((x, y), end, ref, val, side, off=8 if dir == "right" else 0)

    def diode(self, p1, p2, ref="", val="", side="right", anti=False):
        """Diode conducting from p1 to p2, or with anti=True an anti-parallel
        pair (clamp). The symbol takes the middle 48 px of the segment."""
        cx, cy, horiz = self._two_pin(p1, p2, 24)
        (x1, y1), (x2, y2) = p1, p2
        ang = (0 if x2 > x1 else 180) if horiz else (90 if y2 > y1 else -90)
        g = []

        def ln(*pts):
            g.append('<path d="M' + " L".join(f"{a},{b}" for a, b in pts) +
                     f'" fill="none" stroke="{INK}" stroke-width="1.6"/>')

        def tri(xa, xb, yc):  # triangle base at xa, tip at xb, bar at xb
            g.append(f'<path d="M{xa},{yc - 7} L{xa},{yc + 7} L{xb},{yc} Z" '
                     f'fill="{INK}"/>')
            g.append(f'<path d="M{xb},{yc - 7} L{xb},{yc + 7}" stroke="{INK}" '
                     f'stroke-width="2"/>')
        if anti:
            ln((-24, 0), (-14, 0)); ln((14, 0), (24, 0))
            ln((-14, -11), (-14, 11)); ln((14, -11), (14, 11))
            ln((-14, -11), (-7, -11)); ln((7, -11), (14, -11)); tri(-7, 7, -11)
            ln((-14, 11), (-7, 11)); ln((7, 11), (14, 11)); tri(7, -7, 11)
        else:
            ln((-24, 0), (-7, 0)); ln((7, 0), (24, 0)); tri(-7, 7, 0)
        self.out.append(f'<g transform="translate({cx},{cy}) rotate({ang})">'
                        + "".join(g) + "</g>")
        self._labels(p1, p2, ref, val, side, off=6 if anti else 0)

    def ic(self, x, y, w, h, name, sub=""):
        """IC box, top-left (x, y). Put pin names inside with text color=pin."""
        self.out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
                        f'fill="#fbefe0" stroke="#b87a2e" stroke-width="1.8"/>')
        self.text(x + w / 2, y + h / 2 - (4 if sub else -4), name, 14, "bold")
        if sub:
            self.text(x + w / 2, y + h / 2 + 13, sub, 11, fill=COLORS["grey"])

    def opamp(self, x, y, name, inv="", non="", out="", shdn="", en="", plus="bottom"):
        """Left edge at x, centre y. Inputs at y-25 and y+25, output at (x+100, y)."""
        self.out.append(f'<path d="M{x},{y - 50} L{x},{y + 50} L{x + 100},{y} Z" fill="#fbefe0" '
                        f'stroke="#b87a2e" stroke-width="1.8"/>')
        top, bot = ("+", "−") if plus == "top" else ("−", "+")
        self.text(x + 13, y - 20, top, 16)
        self.text(x + 13, y + 31, bot, 16)
        self.text(x + 42, y + 4, name, 12, "bold")
        n_top, n_bot = (non, inv) if plus == "top" else (inv, non)
        self.text(x - 7, y - 31, n_top, 10.5, anchor="end", fill=COLORS["pin"])
        self.text(x - 7, y + 19, n_bot, 10.5, anchor="end", fill=COLORS["pin"])
        self.text(x + 106, y - 6, out, 10.5, anchor="start", fill=COLORS["pin"])
        if shdn:
            self.wire([(x + 50, y + 25), (x + 50, y + 48)])
            self.text(x + 57, y + 50, f"SHDN ({shdn})", 11, anchor="start", fill=COLORS["red"])
        if en:
            self.wire([(x + 50, y + 25), (x + 50, y + 48)])
            self.text(x + 57, y + 50, f"EN ({en})", 11, anchor="start", fill=COLORS["red"])

    def buffer(self, x, y, name):
        """Logic buffer: left edge at x, centre y, output at (x+56, y)."""
        self.out.append(f'<path d="M{x},{y - 28} L{x},{y + 28} L{x + 56},{y} Z" fill="#e8eef9" '
                        f'stroke="#4a6fa5" stroke-width="1.8"/>')
        self.text(x + 18, y + 4, name, 11.5, "bold")

    def region(self, x, y, w, h, label):
        self.out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="none" '
                        f'stroke="#8a8a8a" stroke-width="1.2" stroke-dasharray="6 4"/>')
        self.text(x + 10, y + h - 9, label, 11, anchor="start", fill=COLORS["grey"])

    # ---- output ----
    def svg(self):
        w, h = self.size
        notes = "\n".join(
            f'<text x="20" y="{h - 16 - 18 * (len(self.notes) - 1 - i)}" font-size="12.5" '
            f'fill="#333">{escape(n)}</text>' for i, n in enumerate(self.notes))
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"
     font-family="Helvetica Neue, Helvetica, Arial, sans-serif">
<rect width="{w}" height="{h}" fill="#fbfaf7"/>
<text x="20" y="36" font-size="21" font-weight="bold" fill="#1a1a1a">{escape(self.title)}</text>
<text x="20" y="56" font-size="12.5" fill="#666">{escape(self.subtitle)}</text>
<g transform="translate(0,{OY})">
{chr(10).join(self.out)}
</g>
{notes}
</svg>
"""


def pt(tok):
    x, y = tok.split(",")
    return float(x), float(y)


def parse(path):
    d = Drawing()
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        toks = shlex.split(line, comments=True)
        if not toks:
            continue
        cmd, args, kw = toks[0], [], {}
        for tok in toks[1:]:
            m = KWARG.match(tok)
            if m:
                kw[m.group(1)] = m.group(2)
            else:
                args.append(tok)
        try:
            if cmd == "size":
                d.size = (int(args[0]), int(args[1]))
            elif cmd in ("title", "subtitle"):
                setattr(d, cmd, args[0])
            elif cmd == "note":
                d.notes.append(args[0])
            elif cmd == "wire":
                d.wire([pt(a) for a in args])
            elif cmd in ("dot", "gnd"):
                for a in args:
                    getattr(d, cmd)(*pt(a))
            elif cmd == "term":
                d.term(*pt(args[0]), *args[1:3], **kw)
            elif cmd == "res":
                d.res(pt(args[0]), pt(args[1]), *args[2:4], **kw)
            elif cmd == "cap":
                kw["var"] = kw.get("var") == "1"
                d.cap(pt(args[0]), pt(args[1]), *args[2:4], **kw)
            elif cmd == "diode":
                kw["anti"] = kw.get("anti") == "1"
                d.diode(pt(args[0]), pt(args[1]), *args[2:4], **kw)
            elif cmd == "ind":
                kw["n"] = int(kw.get("n", 4))
                d.ind(*pt(args[0]), **dict(zip(("ref", "val"), args[1:3])), **kw)
            elif cmd == "ic":
                d.ic(*pt(args[0]), *pt(args[1]), *args[2:4])
            elif cmd == "opamp":
                d.opamp(*pt(args[0]), args[1], **kw)
            elif cmd == "buffer":
                d.buffer(*pt(args[0]), args[1])
            elif cmd == "region":
                d.region(*pt(args[0]), *pt(args[1]), args[2])
            elif cmd == "text":
                d.text(*pt(args[0]), args[1], size=float(kw.get("size", 11.5)),
                       weight=kw.get("weight", "normal"), anchor=kw.get("anchor", "middle"),
                       fill=COLORS[kw.get("color", "black")])
            else:
                raise ValueError(f"unknown command {cmd!r}")
        except Exception as e:
            sys.exit(f"{path}:{lineno}: {e}\n    {line.strip()}")
    return d


def main(paths):
    if not paths:
        sys.exit(__doc__)
    inkscape = shutil.which("inkscape") or (INKSCAPE if Path(INKSCAPE).exists() else None)
    for p in map(Path, paths):
        svg_path = p.with_suffix(".svg")
        svg_path.write_text(parse(p).svg())
        print(f"wrote {svg_path}")
        if inkscape is None:
            print("inkscape not found: PNG not updated", file=sys.stderr)
            continue
        png_path = p.with_suffix(".png")
        subprocess.run([inkscape, str(svg_path), "--export-type=png",
                        f"--export-filename={png_path}", "--export-dpi=144"],
                       check=True, capture_output=True)
        print(f"wrote {png_path}")
    if inkscape is None:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
