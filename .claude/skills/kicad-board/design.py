#!/usr/bin/env python3
"""Locate a design of this repo: one top-level directory per preamplifier.

    <repo>/<design>/kicad/<project>.kicad_pro      the KiCad project (one per design)
    <repo>/<design>/kicad/<project>.kicad_sch      its root sheet
    <repo>/<design>/kicad/sym-lib-table            points at ${KIPRJMOD}/../../lib/*.kicad_sym
    <repo>/<design>/BOM.csv                         bom.py
    <repo>/<design>/expected_pins.py                check_design.py (optional)
    <repo>/lib/<nick>.kicad_sym                     shared symbol libraries (symlib.py)

Every script of the skill takes `--design <dir>` (a name such as tl5500_13c_3t, or a path). Without
it, the design is the one containing the current directory, if any.

    from design import Design
    d = Design("tl5500_13c_3t")
    d.root_sch, d.project, d.bom, d.kicad_dir
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LIB_DIR = os.path.join(REPO, "lib")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
INK = "/Applications/Inkscape.app/Contents/MacOS/inkscape"


class Design:
    def __init__(self, name=None):
        path = self._resolve(name)
        self.dir = path
        self.name = os.path.basename(path)
        self.kicad_dir = os.path.join(path, "kicad")
        pros = [f for f in os.listdir(self.kicad_dir) if f.endswith(".kicad_pro")] if os.path.isdir(self.kicad_dir) else []
        if len(pros) > 1:
            sys.exit(f"{self.kicad_dir}: more than one .kicad_pro: {pros}")
        self.project = pros[0][:-len(".kicad_pro")] if pros else self.name
        self.root_sch = os.path.join(self.kicad_dir, self.project + ".kicad_sch")
        self.bom = os.path.join(path, "BOM.csv")

    @staticmethod
    def _resolve(name):
        if name:
            for cand in (name, os.path.join(REPO, name)):
                if os.path.isdir(cand):
                    return os.path.abspath(cand)
            sys.exit(f"no design directory {name!r} (looked in . and {REPO})")
        cwd = os.path.abspath(os.getcwd())
        if cwd.startswith(REPO + os.sep):
            top = cwd[len(REPO) + 1:].split(os.sep)[0]
            if os.path.isdir(os.path.join(REPO, top, "kicad")):
                return os.path.join(REPO, top)
        sys.exit("say which design: --design <dir> (e.g. tl5500_13c_3t)")

    def __repr__(self):
        return f"Design({self.name}: {self.root_sch})"


def designs():
    """Every directory of the repo that has a kicad/ folder."""
    return sorted(d for d in os.listdir(REPO) if os.path.isdir(os.path.join(REPO, d, "kicad")))


def pop_design(argv):
    """Remove `--design X` from argv (in place) and return the Design."""
    name = None
    if "--design" in argv:
        i = argv.index("--design")
        name = argv[i + 1]
        del argv[i:i + 2]
    return Design(name)


if __name__ == "__main__":
    for d in designs():
        print(Design(d))
