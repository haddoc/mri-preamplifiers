#!/usr/bin/env python3
"""Run a KiCad simulation schematic (or a SPICE netlist) in KiCad's bundled libngspice.

    python3 .claude/skills/kicad-sim/simulate.py <design>/sim/<name>/<name>.kicad_sch
    python3 .claude/skills/kicad-sim/simulate.py <sch> --control run.ctl --set Lcoil=12u
    python3 .claude/skills/kicad-sim/simulate.py <sch> --netlist      # print the netlist only

Without --control the analysis command on the sheet (.tran / .ac …) runs and nothing is
measured, which only tells you that it converges. With --control FILE the sheet's analysis
command is dropped and FILE (ngspice control-language lines: tran/ac/op, meas, print, fourier,
echo) runs instead. One ngspice run per process: call the script again for another run.
"""
import argparse, ctypes, os, re, subprocess, sys, tempfile

KICAD = "/Applications/KiCad/KiCad.app/Contents"
CLI = f"{KICAD}/MacOS/kicad-cli"
SIM = f"{KICAD}/PlugIns/sim"
ANALYSES = (".tran", ".ac", ".op", ".dc", ".noise", ".tf", ".pz", ".sens", ".four")


def netlist_of(path):
    if not path.endswith(".kicad_sch"):
        return open(path).read()
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "net.cir")
        r = subprocess.run([CLI, "sch", "export", "netlist", "--format", "spice", "-o", out, path],
                           capture_output=True, text=True)
        if r.returncode or not os.path.exists(out):
            sys.exit(f"kicad-cli netlist export failed:\n{r.stdout}{r.stderr}")
        return open(out).read()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help=".kicad_sch or SPICE netlist")
    ap.add_argument("--control", help="file of ngspice control-language lines to run")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                    help="override a .param value (repeatable)")
    ap.add_argument("--sub", action="append", default=[], metavar="OLD=>NEW",
                    help="replace literal text in the netlist, e.g. a source line (repeatable)")
    ap.add_argument("--compat", default="ltpsa", help="ngspice ngbehavior (default ltpsa: LTspice + PSpice)")
    ap.add_argument("--netlist", action="store_true", help="print the netlist and exit")
    ap.add_argument("--raw", action="store_true", help="print all ngspice output")
    a = ap.parse_args()

    src = os.path.abspath(a.source)
    net = netlist_of(src)
    for s in a.set:
        name, val = s.split("=", 1)
        net, n = re.subn(rf"(?im)^(\.param\b.*?\b{re.escape(name)}\s*=\s*)\S+", lambda m: m.group(1) + val, net)
        if not n:
            sys.exit(f"--set: no .param named {name}")
    for s in a.sub:
        old, new = s.split("=>", 1)
        if old not in net:
            sys.exit(f"--sub: text not found: {old}")
        net = net.replace(old, new)
    if a.control:
        ctl = open(a.control).read().strip()
        lines = [l for l in net.split("\n")
                 if not l.strip().lower().startswith(ANALYSES) and l.strip().lower() != ".end"]
        net = "\n".join(lines).rstrip() + f"\n.control\n{ctl}\n.endc\n.end\n"
    if a.netlist:
        print(net)
        return

    os.chdir(os.path.dirname(src))            # relative .include lines resolve from the project
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(net)
    lib = ctypes.CDLL(f"{SIM}/libngspice.dylib")
    PRINT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    keep = re.compile(r"^\S+\s+=\s|=\s*[-+]?\d|THD|rror|arning|failed|singular|onverge|^Fourier|^\s*\d+\s+\d")
    noise = ("spinit", "Reference value", "Doing analysis at TEMP")
    errors = []

    def out(s, _i, _p):
        t = s.decode(errors="replace")
        body = t.split(" ", 1)[1] if t.startswith(("stdout ", "stderr ")) else t
        if "rror" in body and "spinit" not in body:
            errors.append(body)
        if a.raw or (keep.search(body) and not any(n in body for n in noise)):
            print(body)
        return 0

    cb = (PRINT(out), PRINT(lambda s, i, p: 0), EXIT(lambda *x: 0))
    lib.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    # The shared library has no spinit, so the XSPICE code models TI's macromodels need
    # (switches, limiters, tables) must be loaded by hand before the netlist is parsed.
    for m in ("analog", "digital", "spice2poly", "table", "tlines", "xtradev", "xtraevt"):
        lib.ngSpice_Command(f"codemodel {SIM}/ngspice/{m}.cm".encode())
    lib.ngSpice_Command(f"set ngbehavior={a.compat}".encode())
    lib.ngSpice_Command(f"source {f.name}".encode())
    if not a.control:
        lib.ngSpice_Command(b"run")
    os.unlink(f.name)
    sys.stdout.flush()
    os._exit(1 if errors else 0)              # skip libngspice teardown, which can hang


if __name__ == "__main__":
    main()
