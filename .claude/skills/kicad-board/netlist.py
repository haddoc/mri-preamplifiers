#!/usr/bin/env python3
"""Export and read the netlist of a design's schematic.

    python3 .claude/skills/kicad-board/netlist.py --design tl5500_13c_3t [ref ...]   # every net; refs given are left out

As a library:

    from design import Design
    from netlist import board_netlist
    nl = board_netlist(Design("tl5500_13c_3t").root_sch)   # exports with kicad-cli, then parses
    nl.net_of("U2", 3)                   # -> "/LNA_IN"
    nl.comps["C7"]                       # value, footprint, fields (symbol properties), sheet, dnp
    nl.nets["VDD"]                       # [(ref, pin, pin function), ...]

Net names: global (power symbol) nets are bare ("VDD"); labelled nets carry the sheet path
("/LNA_IN" on the root sheet); unlabelled ones are "Net-(R1-Pad2)"; open pins "unconnected-(...)".
"""
import os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import CLI, REPO, pop_design  # noqa: E402


def sexpr(text):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    pos = 0

    def parse():
        nonlocal pos
        t = tok[pos]; pos += 1
        if t == "(":
            lst = []
            while tok[pos] != ")":
                lst.append(parse())
            pos += 1
            return lst
        if t.startswith('"'):
            return t[1:-1].replace('\\"', '"')
        return t
    return parse()


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def val(node, key, default=""):
    f = find(node, key)
    return f[0][1] if f and len(f[0]) > 1 else default


class Netlist:
    def __init__(self, path):
        root = sexpr(open(path).read())
        self.comps = {}
        for c in find(find(root, "components")[0], "comp"):
            fields = {}
            for p in find(c, "property"):
                fields[val(p, "name")] = val(p, "value")
            fl = find(c, "fields")
            if fl:
                for f in find(fl[0], "field"):
                    fields[val(f, "name")] = f[2] if len(f) > 2 and not isinstance(f[2], list) else ""
            self.comps[val(c, "ref")] = dict(value=val(c, "value"), footprint=val(c, "footprint"), fields=fields, dnp="dnp" in fields,
                                             sheet=val(find(c, "sheetpath")[0], "names") if find(c, "sheetpath") else "")
        self.nets = {}
        self.pin_net = {}
        for n in find(find(root, "nets")[0], "net"):
            name = val(n, "name")
            nodes = [(val(x, "ref"), val(x, "pin"), val(x, "pinfunction")) for x in find(n, "node")]
            self.nets[name] = nodes
            for r, p, f in nodes:
                self.pin_net[(r, p)] = name

    def net_of(self, ref, pin):
        return self.pin_net.get((ref, str(pin)))


def export(sch, out=None):
    """Export the netlist of `sch` (the whole hierarchy below it) and return the file's path."""
    out = out or os.path.join(tempfile.mkdtemp(prefix="kicad-board-"), "board.net")
    r = subprocess.run([CLI, "sch", "export", "netlist", "-o", out, sch], capture_output=True, text=True)
    if not os.path.exists(out):
        sys.exit(f"kicad-cli netlist export failed:\n{r.stdout}{r.stderr}")
    return out


def board_netlist(sch):
    return Netlist(export(sch))


if __name__ == "__main__":
    args = sys.argv[1:]
    nl = board_netlist(pop_design(args).root_sch)
    skip = set(args)
    for name, nodes in sorted(nl.nets.items()):
        nodes = [n for n in nodes if n[0] not in skip]
        if nodes:
            print(name, ":", " ".join(f"{r}[{nl.comps[r]['value'][:10]}].{p}{'/' + f if f else ''}" for r, p, f in nodes))
