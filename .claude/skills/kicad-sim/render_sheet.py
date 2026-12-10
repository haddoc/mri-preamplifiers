#!/usr/bin/env python3
"""Render a KiCad schematic sheet to a PNG, to look at it with the Read tool.

    python3 .claude/skills/kicad-sim/render_sheet.py <file.kicad_sch> <out.png> [--width 2600]
    python3 .claude/skills/kicad-sim/render_sheet.py <sch> <out.png> --crop X,Y,W,H   # in mm

kicad-cli only exports SVG, and macOS Quick Look thumbnails are square, so the SVG is padded
to a square, rasterised with qlmanage and cropped back with sips. Write the PNG to the
scratchpad, not into the repo.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sch"); ap.add_argument("png")
    ap.add_argument("--width", type=int, default=2600, help="pixels across the whole sheet")
    ap.add_argument("--crop", help="X,Y,W,H in mm: render only this part of the sheet")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([CLI, "sch", "export", "svg", "-o", d, "--exclude-drawing-sheet",
                            "--no-background-color", a.sch], capture_output=True, text=True)
        svgs = [f for f in os.listdir(d) if f.endswith(".svg")]
        if not svgs:
            sys.exit(f"kicad-cli svg export failed:\n{r.stdout}{r.stderr}")
        s = open(os.path.join(d, svgs[0])).read()
        tag = re.search(r"<svg[^>]*>", s).group(0)
        w, h = (float(v) for v in re.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+) ([\d.]+)"', tag).groups())
        side = max(w, h)
        sq = re.sub(r'width="[^"]*"', f'width="{side}mm"', tag)
        sq = re.sub(r'height="[^"]*"', f'height="{side}mm"', sq)
        sq = re.sub(r'viewBox="[^"]*"', f'viewBox="0 0 {side} {side}"', sq)
        open(os.path.join(d, "sq.svg"), "w").write(
            s.replace(tag, sq + '<rect width="100%" height="100%" fill="white"/>', 1))
        subprocess.run(["qlmanage", "-t", "-s", str(a.width), "-o", d, os.path.join(d, "sq.svg")],
                       capture_output=True)
        thumb = os.path.join(d, "sq.svg.png")
        if not os.path.exists(thumb):
            sys.exit("qlmanage produced no thumbnail")
        k = a.width / side                                   # px per mm
        x, y, cw, ch = (float(v) for v in a.crop.split(",")) if a.crop else (0, 0, w, h)
        out = os.path.join(d, "crop.png")
        subprocess.run(["sips", "-c", str(round(ch * k)), str(round(cw * k)), "--cropOffset",
                        str(round(y * k)), str(round(x * k)), thumb, "-o", out], capture_output=True)
        shutil.copy(out if os.path.exists(out) else thumb, a.png)
    print("wrote", a.png)


if __name__ == "__main__":
    main()
