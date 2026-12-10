#!/usr/bin/env python3
"""Check a design's schematic: ERC, the expected pin -> net table, and the sourcing fields.

    python3 .claude/skills/kicad-board/check_design.py --design tl5500_13c_3t [--sch copy/x.kicad_sch]

1. kicad-cli ERC over the whole hierarchy (errors and warnings both fail).
2. <design>/expected_pins.py, if present, defines
       PINS = {("U2", "3"): "/LNA_IN", ("U2", "17"): "Net-(R6-Pad1)", ...}   # exact net names
       SAME = [[("U2", "6"), ("U2", "11"), ("C6", "1")], ...]                 # pins that must share one net
       DNP = {"C5", "D4", "D5"}                                               # exactly these refs are DNP
   Pin numbers come from the datasheet of the exact package, never from memory.
3. Every placed part (not power symbols or #refs) has a footprint and every sourcing field of
   symlib.FIELDS, filled in (the Non-magnetic field may say UNVERIFIED, which is reported).

Exit 0 only if everything passes. Run it after every schematic change.
"""
import json, os, runpy, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CLI, pop_design
from netlist import board_netlist
from symlib import FIELDS


def erc(sch):
    out = os.path.join(tempfile.mkdtemp(prefix="erc-"), "erc.json")
    subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", out, sch], capture_output=True, text=True)
    if not os.path.exists(out):
        return ["kicad-cli erc produced no report"]
    rep = json.load(open(out))
    msgs = []
    for sheet in rep.get("sheets", []):
        for v in sheet.get("violations", []):
            items = "; ".join(i.get("description", "") for i in v.get("items", []))
            msgs.append(f"[{v.get('severity')}] {sheet.get('path', '')} {v.get('type')}: {v.get('description')} ({items})")
    return msgs


def main():
    a = sys.argv[1:]
    d = pop_design(a)
    sch = d.root_sch
    if "--sch" in a:
        sch = os.path.abspath(a[a.index("--sch") + 1])
    fails, notes = [], []

    e = erc(sch)
    print(f"ERC: {len(e)} violations")
    for m in e:
        print("  ", m)
    fails += e

    nl = board_netlist(sch)
    exp_file = os.path.join(d.dir, "expected_pins.py")
    if os.path.exists(exp_file):
        exp = runpy.run_path(exp_file)
        n = 0
        for (ref, pin), net in exp.get("PINS", {}).items():
            got = nl.net_of(ref, pin)
            n += 1
            if got != net:
                fails.append(f"{ref}.{pin}: expected net {net!r}, got {got!r}")
        for group in exp.get("SAME", []):
            nets = {nl.net_of(r, p) for r, p in group}
            n += 1
            if len(nets) != 1 or None in nets:
                fails.append(f"pins {group} should share one net, got {sorted(map(str, nets))}")
        if "DNP" in exp:
            dnp = {r for r, c in nl.comps.items() if c["dnp"]}
            n += 1
            if dnp != set(exp["DNP"]):
                fails.append(f"DNP parts {sorted(dnp)} differ from expected {sorted(exp['DNP'])}")
        print(f"expected_pins.py: {n} checks")
    else:
        notes.append(f"no {exp_file}: pin table not checked")

    unverified = []
    for ref, c in sorted(nl.comps.items()):
        if ref.startswith("#"):
            continue
        if not c["footprint"]:
            fails.append(f"{ref}: no footprint")
        missing = [k for k in FIELDS if not c["fields"].get(k, "").strip()]
        if missing:
            fails.append(f"{ref}: missing {', '.join(missing)}")
        if "UNVERIFIED" in c["fields"].get("Non-magnetic", "").upper():
            unverified.append(f"{ref} ({c['fields'].get('Manufacturer Part Number', '')})")
    print(f"parts: {sum(1 for r in nl.comps if not r.startswith('#'))}, sourcing fields checked")
    if unverified:
        notes.append("non-magnetic status UNVERIFIED: " + ", ".join(unverified))

    for m in notes:
        print("note:", m)
    for m in fails:
        print("FAIL:", m)
    print("PASS" if not fails else f"{len(fails)} failures")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
