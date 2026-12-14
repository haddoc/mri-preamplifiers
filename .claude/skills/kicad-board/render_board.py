#!/usr/bin/env python3
"""A design's board as PNGs, to look at with Read: each copper layer with the pads and outline, the assembly drawing, the 3D view.

    python3 .claude/skills/kicad-board/render_board.py <outdir> --design D [--pcb copy.kicad_pcb] [--px 1800] [--figures]
"""
import os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CLI, INK, pop_design  # noqa: E402

VIEWS = {"1_F.Cu": "F.Cu,F.Mask,F.SilkS,Edge.Cuts", "2_In1": "In1.Cu,Edge.Cuts", "3_In2": "In2.Cu,Edge.Cuts", "4_B.Cu": "B.Cu,B.Mask,Edge.Cuts",
         "5_assembly": "F.Fab,F.CrtYd,F.Mask,Edge.Cuts", "6_silk": "F.Mask,F.SilkS,Edge.Cuts"}


def opt(args, name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default


if __name__ == "__main__":
    args = sys.argv[1:]
    figures = "--figures" in args                      # also <design>/figures/board_{layout,assembly}.png, shown in the README
    if figures:
        args.remove("--figures")
    d = pop_design(args)
    pcb = opt(args, "--pcb", os.path.join(d.kicad_dir, d.project + ".kicad_pcb")); px = opt(args, "--px", "1800")
    out = args[0]; os.makedirs(out, exist_ok=True)
    for name, layers in VIEWS.items():
        svg = os.path.join(out, name + ".svg")
        subprocess.run([CLI, "pcb", "export", "svg", "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet", "-l", layers, "-o", svg, pcb], check=True, capture_output=True)
        subprocess.run([INK, svg, "--export-type=png", f"--export-filename={svg[:-4]}.png", f"--export-width={px}", "--export-background=white"], check=True, capture_output=True)
        os.remove(svg); print(svg[:-4] + ".png")
    for side in ("top", "bottom"):
        png = os.path.join(out, f"7_3d_{side}.png")
        subprocess.run([CLI, "pcb", "render", "--side", side, "-w", px, "-h", str(int(px) * 6 // 10), "--background", "opaque", "-o", png, pcb], check=True, capture_output=True)
        print(png)
    if figures:
        for src, dst in (("1_F.Cu", "board_layout"), ("5_assembly", "board_assembly")):
            shutil.copy(os.path.join(out, src + ".png"), os.path.join(d.dir, "figures", dst + ".png"))
