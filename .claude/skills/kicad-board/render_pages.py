#!/usr/bin/env python3
"""Render the pages of a design's schematic to PNG, to look at them with the Read tool.

    python3 .claude/skills/kicad-board/render_pages.py <outdir> --design tl5500_13c_3t           # all pages
    python3 .claude/skills/kicad-board/render_pages.py <outdir> --design tl5500_13c_3t --area 20,30,150,120 --dpi 250
    python3 .claude/skills/kicad-board/render_pages.py <outdir> --sch copy/tl5500_13c_3t.kicad_sch

kicad-cli exports one SVG per sheet instance, named after the sheet path ("Gradient amplifiers-Shim
channel 0", the root page is "root"); Inkscape rasterises them. --page keeps the pages whose name
contains the text. --area is x0,y0,x1,y1 in sheet mm: use it with a higher --dpi to read a dense
corner (the A3 microcontroller page is unreadable whole). Write to the scratchpad, not the repo.
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CLI, INK, Design


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--page", default="", help="only pages whose name contains this text")
    ap.add_argument("--dpi", type=int, default=115)
    ap.add_argument("--area", help="x0,y0,x1,y1 in mm")
    ap.add_argument("--sch", help="root sheet (default: the design's)")
    ap.add_argument("--design", help="design directory, e.g. tl5500_13c_3t")
    ap.add_argument("--no-frame", action="store_true", help="leave out the drawing frame and title block")
    a = ap.parse_args()
    a.sch = a.sch or Design(a.design).root_sch
    os.makedirs(a.outdir, exist_ok=True)
    for f in os.listdir(a.outdir):
        if f.endswith(".svg"):
            os.remove(os.path.join(a.outdir, f))
    cmd = [CLI, "sch", "export", "svg", "-o", a.outdir, "--no-background-color"] + (["--exclude-drawing-sheet"] if a.no_frame else []) + [a.sch]
    r = subprocess.run(cmd, capture_output=True, text=True)
    prefix = os.path.splitext(os.path.basename(a.sch))[0]
    pages = []
    for f in sorted(os.listdir(a.outdir)):
        if not f.endswith(".svg"):
            continue
        name = f[len(prefix):].lstrip("-") if f.startswith(prefix) else f
        name = name if name != ".svg" else "root.svg"
        os.rename(os.path.join(a.outdir, f), os.path.join(a.outdir, name))
        if a.page.lower() in name.lower():
            pages.append(name)
        else:
            os.remove(os.path.join(a.outdir, name))
    if not pages:
        sys.exit(f"no page matches {a.page!r}\n{r.stdout}{r.stderr}")
    if not os.path.exists(INK):
        sys.exit(f"Inkscape not found at {INK}; the SVGs are in {a.outdir}")
    for name in pages:
        svg, png = os.path.join(a.outdir, name), os.path.join(a.outdir, name[:-4] + ".png")
        cmd = [INK, svg, "--export-type=png", "--export-background=white", f"--export-dpi={a.dpi}", f"--export-filename={png}"]
        if a.area:
            x0, y0, x1, y1 = (float(v) for v in a.area.split(","))
            k = 96 / 25.4                                  # Inkscape's export area is in px at 96 dpi
            cmd.append(f"--export-area={x0 * k}:{y0 * k}:{x1 * k}:{y1 * k}")
        subprocess.run(cmd, capture_output=True, text=True)
        os.remove(svg)
        print(png if os.path.exists(png) else f"FAILED {png}")


if __name__ == "__main__":
    main()
