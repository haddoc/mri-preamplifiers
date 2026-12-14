#!/usr/bin/env python3
"""Check a design's board: DRC (errors and warnings both fail), unconnected items, and the board against the schematic.

    python3 .claude/skills/kicad-board/check_board.py --design D [--pcb copy.kicad_pcb]

A copy needs its .kicad_pro and .kicad_sch beside it: the rules and the schematic are read from there. Exit 0 only if all pass.
"""
import json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CLI, pop_design  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    d = pop_design(args)
    pcb = args[args.index("--pcb") + 1] if "--pcb" in args else os.path.join(d.kicad_dir, d.project + ".kicad_pcb")
    out = os.path.join(tempfile.mkdtemp(prefix="kicad-board-"), "drc.json")
    r = subprocess.run([CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", out, pcb], capture_output=True, text=True)
    if not os.path.exists(out):
        sys.exit(f"DRC did not run:\n{r.stdout}{r.stderr}")
    j = json.load(open(out)); bad = 0
    for key, name in (("violations", "DRC"), ("unconnected_items", "unconnected"), ("schematic_parity", "board against schematic")):
        print(f"{name}: {len(j[key])}"); bad += len(j[key])
        for v in j[key]:
            print(f"  {v['severity']} {v['type']}: {v['description']} | " + "; ".join(f"{i['description']} at {i['pos']['x']:.2f}, {i['pos']['y']:.2f}" for i in v["items"]))
    print("FAIL" if bad else "PASS")
    sys.exit(bool(bad))
