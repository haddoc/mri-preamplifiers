#!/usr/bin/env python3
"""Run every analysis quoted in README.md from preamp.kicad_sch (ngspice from KiCad, through kicad-sim/simulate.py).

    python3 tav541_30mhz/sim/preamp/run_checks.py            # all
    python3 tav541_30mhz/sim/preamp/run_checks.py bias clamp # some: model paper match bias band stab comp clamp kick power layout reg option

The netlist comes from the schematic; variants are text substitutions on it, printed with the results.
NF is computed from .noise with source and circuit both at 27 C. 1/f noise is included (KF in tav1_541nm.lib) unless it says kf=0.
"""
import cmath, math, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(HERE, "..", "..", "..", ".claude", "skills", "kicad-sim", "simulate.py")
NET = subprocess.run([sys.executable, SIM, os.path.join(HERE, "preamp.kicad_sch"), "--netlist"], capture_output=True, text=True, check=True).stdout
NET = re.sub(r'\.include ".*?parts\.lib"', ".include parts.lib", NET)
NET = "\n".join(l for l in NET.split("\n") if not l.startswith((".ac", ".end")))


def sub(text, pairs):
    for a, b in pairs:
        if a not in text:
            sys.exit(f"not in the netlist or models: {a!r}")
        text = text.replace(a, b)
    return text


def run(ctl, subs=(), lib=(), net=None):
    """Run control lines on the netlist with `subs`, and `lib` substitutions in tav1_541nm.lib. Returns ({name: value}, wrdata rows)."""
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(os.path.join(HERE, "parts.lib"), d)
        open(d + "/tav1_541nm.lib", "w").write(sub(open(HERE + "/tav1_541nm.lib").read(), lib))
        open(d + "/a.cir", "w").write(sub(net or NET, subs) + "\n.end\n")
        open(d + "/a.ctl", "w").write(ctl.replace("OUTFILE", d + "/w"))
        r = subprocess.run([sys.executable, SIM, d + "/a.cir", "--control", d + "/a.ctl"], capture_output=True, text=True)
        v = {a.lower(): float(b) for a, b in re.findall(r"^(\S+)\s+=\s+([-+\d.eE]+)", r.stdout, re.M)}
        rows = [list(map(float, l.split())) for l in open(d + "/w")] if os.path.exists(d + "/w") else []
        if not v and not rows:
            sys.exit(r.stdout + r.stderr)
        return v, rows


MEAS = """op
let id1=(v(vdd)-v(/drain1))/100*1000
let id2=(v(vdd)-v(/drain2))/137*1000
let vds1=v(net-_q1-d_)
let vds2=v(/drain2)
let isup=-i(v2)*1000
print id1 id2 vds1 vds2 isup
noise v(/out) V1 lin 3 29.9Meg 30.1Meg
setplot noise1
let nf=10*log10(inoise_spectrum[1]^2/(4*1.380649e-23*300.15*50))
print nf
ac lin 1 30Meg 30Meg
let z=50*v(/rf_in)/(v(/src)-v(/rf_in))
let rin=real(z)
let xin=imag(z)
let s21=db(2*v(/out))
print rin xin s21
""".replace("v(net-_q1-d_)", 'v("net-_q1-d_")')


def line(tag, subs=(), lib=()):
    v, _ = run(MEAS, subs, lib)
    print(f"{tag:34s} Id {v['id1']:5.1f}/{v['id2']:4.1f} mA  Vds {v['vds1']:.2f}/{v['vds2']:.2f} V  Isup {v['isup']:4.0f} mA | Zin {v['rin']:.2f}{v['xin']:+.2f}j ohm  S21 {v['s21']:.1f} dB  NF {v['nf']:.2f} dB")


VT = "VTO=0.1904"; KF = "KF=8.9e-13"; L1 = "L_AIR L=246n"; CT = "CT=27.5p"


def model():
    print("--- transistor model alone, 3 V, 60 mA, with the test board's lead inductance: compare with the vendor S2P")
    net = """* dut
.include tav1_541nm.lib
V1 p1 0 DC 0 AC 1 portnum 1 z0 50
V2 p2 0 DC 0 AC 0 portnum 2 z0 50
C1 p1 a 1
C2 p2 b 1
LB1 a vg 1
LB2 b vd 1
VG vg 0 0.4815
VD vd 0 3
LX a g 3.9n
LY b d 3.3n
X1 0 g 0 d TAV1_541NM
"""
    v, rows = run("op\nlet idd=-i(vd)*1000\nprint idd\nsp dec 100 10Meg 1G 1\nlet m11=db(s_1_1)\nlet p11=180/pi*ph(s_1_1)\nlet m21=db(s_2_1)\nlet p21=180/pi*ph(s_2_1)\n"
                  "let m12=db(s_1_2)\nlet m22=db(s_2_2)\nlet rnn=real(rn)\nwrdata OUTFILE m11 p11 m21 p21 m12 m22 rnn", net=net)
    print(f"Id {v['idd']:.1f} mA")
    for f in (30, 100, 200, 500, 1000):
        r = min(rows, key=lambda x: abs(x[0] - f * 1e6))
        print(f"{r[0] / 1e6:6.0f} MHz  S11 {r[1]:.2f} dB {r[3]:.1f}  S21 {r[5]:.2f} dB {r[7]:.1f}  S12 {r[9]:.1f} dB  S22 {r[11]:.2f} dB  Rn {r[13]:.2f} ohm")


def paper():
    print("--- first stage of the paper at 13.6 MHz (330 pF, 405 nH, 10 k gate resistor) with this transistor model, noise taken at the drain")
    for q, kf in ((1e6, "0"), (50, "0"), (50, "8.9e-13")):
        net = f"""* paper
.include tav1_541nm.lib
V1 s 0 DC 0 AC 1
RS s i 50
C11 i m 330p
L3 m l 405n
RL3 l 0 {2 * math.pi * 13.6e6 * 405e-9 / q}
C3 m g 1n
R3 g b 10k
C1 b 0 10n
VB b 0 0.415
X1 0 g 0 d TAV1_541NM
VD v 0 5
R4 v d 68
C4 d o 1n
R5 o 0 150
R6 o p 39
R7 p 0 50
"""
        v, _ = run("op\nnoise v(d) V1 lin 3 13.5Meg 13.7Meg\nsetplot noise1\nlet nf=10*log10(inoise_spectrum[1]^2/(4*1.380649e-23*300.15*50))\nprint nf\n"
                   "ac lin 1 13.6Meg 13.6Meg\nlet z=50*v(i)/(v(s)-v(i))\nlet rin=real(z)\nprint rin", lib=[(KF, "KF=" + kf)], net=net)
        print(f"L3 Q {q:g}, KF {kf}: Re Zin {v['rin']:.2f} ohm, NF {v['nf']:.2f} dB")


def match():
    print("--- input network, 30 MHz")
    line("as drawn (L1 246 nH)")
    line("as drawn, kf=0", lib=[(KF, "KF=0")])
    line("C1 trimmer +5 pF", [(CT, "CT=32.5p")]); line("C1 trimmer -5 pF", [(CT, "CT=22.5p")])
    line("L1 Q 75", [("QL=93", "QL=75")])
    for L, ct in (("206n", "49p"), ("307n", "3.5p"), ("380n", "-14.2p")):
        line(f"L1 {L}, C1+C2+C3 = {78 + float(ct[:-1]):.1f} pF", [(L1, "L_AIR L=" + L), (CT, "CT=" + ct)])


def bias():
    print("--- threshold, beta and supply spread")
    line("Vth -80 mV (datasheet min)", lib=[(VT, "VTO=0.1104")]); line("Vth +120 mV (datasheet max)", lib=[(VT, "VTO=0.3104")])
    line("beta -30 %", lib=[("BETA=0.5513", "BETA=0.386")]); line("beta +30 %", lib=[("BETA=0.5513", "BETA=0.717")])
    line("4.5 V", [("VSUP=4.75", "VSUP=4.5")]); line("5 V", [("VSUP=4.75", "VSUP=5")])
    line("Vth -80 mV and beta +30 %", lib=[(VT, "VTO=0.1104"), ("BETA=0.5513", "BETA=0.717")])


PORTS = [("RS /SRC /RF_IN 50", "CP1 /SRC /RF_IN 1"), ("AC 1", "AC 1 portnum 1 z0 50"), ("RL /OUT GND 50", "VP2 /OUT GND DC 0 AC 0 portnum 2 z0 50"),
         ("CT /RF_OUT /OUT 1u", "CT /RF_OUT /OUT 1"), ("LT /RF_OUT Net-_LT-Pad2_ 100u", "LT /RF_OUT Net-_LT-Pad2_ 1")]


def sp(lib=(), lo="1Meg", hi="1G", n=60, subs=()):
    _, rows = run(f"""op
sp dec {n} {lo} {hi} 0
let de=s_1_1*s_2_2-s_1_2*s_2_1
let mu1=(1-mag(s_1_1)^2)/(mag(s_2_2-de*conj(s_1_1))+mag(s_1_2*s_2_1))
let mu2=(1-mag(s_2_2)^2)/(mag(s_1_1-de*conj(s_2_2))+mag(s_1_2*s_2_1))
let d21=db(s_2_1)
let d22=db(s_2_2)
let d12=db(s_1_2)
wrdata OUTFILE mu1 mu2 d21 d22 d12
""", PORTS + list(subs), lib)
    return [(r[0], r[1], r[3], r[5], r[7], r[9]) for r in rows]


def band():
    print("--- frequency response")
    d = sp(lo="5Meg", hi="200Meg")
    for f in (10, 20, 25, 28, 30, 32, 35, 40, 64, 128):
        r = min(d, key=lambda x: abs(x[0] - f * 1e6))
        print(f"{r[0] / 1e6:6.1f} MHz  S21 {r[3]:6.1f}  S22 {r[4]:6.1f}  S12 {r[5]:6.1f} dB")
    p = max(d, key=lambda x: x[3]); print(f"gain peak {p[3]:.1f} dB at {p[0] / 1e6:.0f} MHz")


def stab():
    print("--- stability factor mu (two-port, 1 MHz - 1 GHz; the model is fitted up to 1 GHz, s2p_cascade.py goes higher)")
    for t, l in (("as drawn", ()), ("Vth -80 mV", [(VT, "VTO=0.1104")]), ("Vth +120 mV", [(VT, "VTO=0.3104")])):
        d = sp(l); m = min(d, key=lambda x: min(x[1], x[2]))
        print(f"{t:14s} min mu {min(m[1], m[2]):.5f} at {m[0] / 1e6:.1f} MHz")


TEE = [("LT /RF_OUT Net-_LT-Pad2_ 100u", "LT /RF_OUT Net-_LT-Pad2_ 10u")]
amp = lambda dbm: 2 * math.sqrt(2 * 50 * 1e-3 * 10 ** (dbm / 10))          # EMF of a 50 ohm source, peak


def comp():
    print("--- compression, 30 MHz")
    g0 = None
    for p in (-50, -40, -32, -28, -26, -25, -24, -22, -20):
        _, w = run("tran 0.1n 3u 2u 0.1n\nlinearize v(/out)\nwrdata OUTFILE v(/out)", TEE + [("VIN=1m", f"VIN={amp(p):.6g}")])
        w = w[:-1]                                         # 1 us = 30 whole cycles
        v = {k: 2 / len(w) * abs(sum(y * cmath.exp(-2j * math.pi * n * 30e6 * x) for x, y in w)) for k, n in (("a", 1), ("h", 2))}
        po = 10 * math.log10(v["a"] ** 2 / 100 / 1e-3); g0 = g0 or po - p
        print(f"Pin {p:4d} dBm  Pout {po:6.1f} dBm  gain {po - p:5.2f} dB ({po - p - g0:+.2f})  2nd harmonic {20 * math.log10(v['h'] / v['a']):.0f} dBc")


def clamp():
    print("--- overload at 30 MHz, device limits: Vgs -5..+0.7 V, Vgd > -5 V")
    off = lambda r: [(l, "* " + l) for l in NET.split("\n") if l.startswith("X" + r + " ")]
    for t, s in (("D1 and D2", []), ("D1 only (paper)", off("D2")), ("D2 only", off("D1"))):
        for p in (10, 20, 23, 26, 30):
            v, _ = run('tran 0.25n 3u 2u 0.25n\nlet vgs=v(/gate1)\nlet vgd=v(/gate1)-v("net-_q1-d_")\nmeas tran hi max vgs\nmeas tran lo min vgs\nmeas tran gd min vgd', TEE + s + [("VIN=1m", f"VIN={amp(p):.6g}")])
            print(f"{t:16s} {p:3d} dBm  Vgs {v['lo']:.2f}..{v['hi']:.2f} V  Vgd min {v['gd']:.2f} V")


def kick():
    print("--- ring-down after a 1 mA, 1 ns kick at RF_IN: peak output and residual at 1.8-2 us")
    for rs in ("50", "0.01", "10", "1e7"):
        v, _ = run("tran 0.02n 2u 0 0.02n\nmeas tran pk max v(/out) from=10n to=100n\nmeas tran late pp v(/out) from=1.8u to=2u",
                   TEE + [("RS /SRC /RF_IN 50", f"RS /SRC /RF_IN {rs}\nIK 0 /RF_IN PULSE(0 1m 10n 0.2n 0.2n 1n 1)"), ("VIN=1m", "VIN=0")])
        print(f"source {rs:>5s} ohm  peak {v['pk'] * 1e3:8.3f} mV  residual {v['late'] * 1e6:.3f} uV pp")


def power():
    print("--- power-up: supply ramp, device limit Vds 5 V")
    for vs, tr in (("4.5", "10u"), ("4.75", "1u"), ("4.75", "10u"), ("4.75", "100u"), ("5", "10u"), ("5", "100u"), ("5.25", "100u")):
        v, _ = run('tran 50n 3m 0 50n\nmeas tran d1 max v("net-_q1-d_")\nmeas tran d2 max v(/drain2)\nmeas tran g1 max v(/gate1)\nmeas tran g2 max v("net-_q2-g_")',
                   TEE + [("DC {VSUP}", f"PULSE(0 {vs} 1u {tr} {tr} 1 2)"), ("VIN=1m", "VIN=0")])
        print(f"{vs:>4s} V in {tr:>4s}s: max Vds {v['d1']:.2f}/{v['d2']:.2f} V, max Vgs {v['g1']:.2f}/{v['g2']:.2f} V")


# What the routed board adds (../../kicad/gen_layout.py), calculated, not field-solved. Strips on F.Cu over In1 (0.21 mm, FR4, tan d 0.02):
# length x nH/mm from pcbgen.strip_inductance; copper 1.43 mohm/square at 30 MHz, times 1.5 for the ground return; copper area x 0.185 pF/mm2.
LAYOUT = [("XC1 /RF_IN", "LP1 /RF_IN ra 0.8n\nRP1 ra /RFC 9m\nXC1 /RFC"), ("XC2 /RF_IN", "XC2 /RFC"), ("XC3 /RF_IN", "XC3 /RFC"),                # J1 to C1-C3
          ("XL1 /GATE1 /BIAS1", "LP2 /GATE1 rb 1.3n\nRP2 rb lhot 16m\nLP3 lcold rc 0.4n\nRP3 rc /BIAS1 5m\nXL1 lhot lcold"),               # C1-C3 to L1, L1 to C4
          ("XQ1 GND /GATE1 GND Net-_Q1-D_ Q_MOUNTED", "LP4 /GATE1 g1 0.7n\nXQ1 GND g1 GND Net-_Q1-D_ Q_MOUNTED LGND={LG}"),                  # gate and source leads
          ("XQ2 GND Net-_Q2-G_ GND /DRAIN2 Q_MOUNTED", "XQ2 GND Net-_Q2-G_ GND /DRAIN2 Q_MOUNTED LGND={LG}"),
          ("R11 Net-_C7-Pad2_ /DRAIN2 220", "R11 Net-_C7-Pad2_ fb 220\nLP5 fb /DRAIN2 2.5n"),                                                 # feedback return
          ("XC9 VDD GND", "CSTR1 /RF_IN GND 3.4p\nCSTR2 /GATE1 GND 2.2p\nRP4 /GATE1 GND 121k\nCSTR3 /DRAIN1 GND 0.8p\nCSTR4 Net-_C5-Pad2_ GND 0.5p\n"
           "CSTR5 /DRAIN2 GND 1.1p\nCSTR6 /RF_OUT GND 1.4p\nXC9 VDD GND")]


def layout():
    print("--- with the parasitics of the routed board")
    line("board 0.26nH, C1 at 24 pF", [(a, b.replace("{LG}", "0.26n")) for a, b in LAYOUT] + [(CT, "CT=24p")])
    for lg in ("0.26n", "0.2n", "0.35n"):
        s = [(a, b.replace("{LG}", lg)) for a, b in LAYOUT]
        line(f"board, source leads {lg}H", s); m = min(sp(subs=s), key=lambda x: min(x[1], x[2]))
        print(f"{'':34s} min mu {min(m[1], m[2]):.5f} at {m[0] / 1e6:.1f} MHz")


def reg():
    print("--- regulator build: VDD from an ideal source (R15 open), DC feed of the coax on its own node")
    cut = ("XL2 VDD /RF_OUT", "XL2 VINX /RF_OUT")
    for v in (4.28, 4.55, 4.83):
        line(f"VDD {v} V", [cut, ("R10 VDD", f"VREG VDD 0 DC {v}\nR10 VDD")])
    v, _ = run('tran 50n 3m 0 50n\nmeas tran d1 max v("net-_q1-d_")', TEE + [cut, ("R10 VDD", "VREG VDD 0 EXP(0 4.83 1u 130u 1 1)\nR10 VDD"), ("VIN=1m", "VIN=0")])
    print(f"VDD rising to 4.83 V with 0.13 ms: Q1 drain peaks at {v['d1']:.2f} V")


def option():
    print("--- higher-current option: R5 fitted (100 ohm), R10 100 ohm (the printed Id are scaled for the default resistors: use Isup)")
    hi = [("R4 VDD /DRAIN1 100", "R4 VDD /DRAIN1 50"), ("R10 VDD /DRAIN2 137", "R10 VDD /DRAIN2 100")]
    line("R5 fitted, R10 100", hi); line("same, Vth -80 mV", hi, [(VT, "VTO=0.1104")])


if __name__ == "__main__":
    for name in sys.argv[1:] or ("model", "paper", "match", "bias", "band", "stab", "comp", "clamp", "kick", "power", "layout", "reg", "option"):
        globals()[name]()
