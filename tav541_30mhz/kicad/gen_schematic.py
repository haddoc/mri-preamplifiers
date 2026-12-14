#!/usr/bin/env python3
"""Generator of tav541_30mhz.kicad_sch and of the simulation sheet sim/preamp/preamp.kicad_sch (2026-12-13).

    python3 tav541_30mhz/kicad/gen_schematic.py <outdir>          # board sheet
    python3 tav541_30mhz/kicad/gen_schematic.py <outdir> --sim    # simulation sheet: same parts and references

Both sheets come from build(), so values and references cannot drift apart. It writes whole files: once a
sheet has been edited in KiCad, edit it in place (kicad-sim/schedit.py) and do not regenerate it here.

Superseded for the board sheet: edited in place on 2026-12-14 (MCX connectors, DC header, LM317L option), so this script
no longer matches it. Do not regenerate the board sheet.
The simulation sheet is still what --sim writes: it is the default build (R15 bridged, so VIN = VDD).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".claude", "skills", "kicad-board"))
from schgen import *  # noqa: F401,F403
from schgen import T, Sheet, prop_inst, rh, rv, set_project, uid

LIB = "mri_preamp:"
Y = 101.6                      # signal row
YB = Y + 22.86                 # bias rows
YF = Y - 17.78                 # feedback row
YV = Y - 33.02                 # VDD end of the drain resistors
R = {"100": "R_100R_0603", "137": "R_137R_0603", "22": "R_22R_0603", "33": "R_33R_0603", "220": "R_220R_0603", "1k": "R_1k_0603", "6.2k": "R_6k2_0603"}


def build(sim=False):
    project = "preamp" if sim else "tav541_30mhz"
    root = uid("root", "tav541_30mhz", project)
    set_project(project, root)
    S = Sheet(project + ".kicad_sch", root, ["/" + root], root=True,
              title="TAV1-541NM+ preamplifier, 30 MHz" + (" - SIMULATION" if sim else ""))

    def model(name, pins, params=""):
        """Attach a SPICE subcircuit of parts.lib to the symbol placed last (simulation sheet only)."""
        if not sim:
            return
        out = S.items[-1]
        i = next(k for k, l in enumerate(out) if l.startswith(T * 2 + "(pin "))
        fields = [("Sim.Library", "parts.lib"), ("Sim.Name", name), ("Sim.Device", "SUBCKT"), ("Sim.Pins", pins)] + ([("Sim.Params", params)] if params else [])
        new = []
        for k, v in fields:
            new += prop_inst(k, v, 0, 0, 0, hide=True)
        out[i:i] = new

    def c(place, sym, ref, x, y, val, **kw):
        p = place(S, LIB + sym, ref, x, y, **kw)
        if sym.startswith(("C_220n",)):
            model("C_BYP", "1=1 2=2", "C=" + val)
        else:
            model("C_RF", "1=1 2=2", "C=" + val)
        return p

    def q(ref, x):
        p = S.place(LIB + "TAV1-541NM+", ref, x, Y + 2.54, refpos=(x - 5.08, Y - 5.08), valpos=(x - 5.08, Y - 7.62), justify="left")
        model("Q_MOUNTED", "1=1 2=2 3=3 4=4")
        S.wire(p["1"], p["3"]); S.pwr(p["1"], "GND")
        return p

    def clamp(ref, x, y):
        p = S.place(LIB + "BAS70-04-7-F", ref, x, y, rot=180, refpos=(x, y + 3.81), valpos=(x, y + 6.35))
        model("BAS70_04", "1=1 2=2 3=3")
        return p

    # ---------------------------------------------------------------- input: RF_IN, clamp D1, series C, L1, clamp D2
    if sim:
        S.place("Simulation_SPICE:VSIN", "V1", 22.86, Y + 10.16, value="V1", show_value=False)
        out = S.items[-1]
        for k, l in enumerate(out):
            if '"Sim.Params"' in l:
                out[k] = f'{T*2}(property "Sim.Params" "dc=0 ampl={{VIN}} f=30Meg ac=1"'
        v1 = S.parts[("V1", 1)]
        S.pwr(v1["2"], "GND")
        rs = rh(S, "Device:R", "RS", 30.48, Y, value="50")
        S.wire(v1["1"], (22.86, Y), rs["1"]); S.label("SRC", 22.86, Y)
        start = rs["2"]
    else:
        jp1 = S.place(LIB + "Conn_01x05_ASP-142798-01", "JP1", 22.86, Y, mirror="y", refpos=(22.86, Y - 8.89), valpos=(22.86, Y + 8.89), show_value=False)
        S.wire(jp1["1"], jp1["2"]); S.pwr(jp1["1"], "GND", d="u")
        S.wire(jp1["4"], jp1["5"]); S.pwr(jp1["5"], "GND")
        S.text("RF in (coil)\npin 3 signal,\n1/2/4/5 GND", 12.7, Y + 20.32)
        start = jp1["3"]
    xa, xb = 54.61, 62.23                                     # the two ends of C1 || C2 || C3
    d1 = clamp("D1", 43.18, Y + 6.35)
    S.wire(d1["3"], (43.18, Y))
    for n in ("1", "2"):
        S.pwr(d1[n], "GND")
    c1 = c(rh, "C_Trim_8-40p_JZ400", "C1", 58.42, Y, "{CT}")
    S.wire(start, (43.18, Y), c1["1"]); S.label("RF_IN", 45.72, Y)
    c2 = c(rh, "C_39p_C0G_0603", "C2", 58.42, Y - 11.43, "39p")
    c3 = c(rh, "C_39p_C0G_0603", "C3", 58.42, Y - 22.86, "39p")
    S.wire(c1["1"], c2["1"]); S.wire(c2["1"], c3["1"]); S.wire(c1["2"], c2["2"]); S.wire(c2["2"], c3["2"])
    l1 = rv(S, LIB + "L_246n_132-15SM", "L1", 72.39, Y + 11.43)
    model("L_AIR", "1=1 2=2", "L=246n Q={QL}")
    S.wire((72.39, Y), l1["1"]); S.wire(l1["2"], (72.39, YB))
    d2 = clamp("D2", 90.17, Y + 8.89)
    S.wire(d2["3"], (90.17, Y))
    for n in ("1", "2"):
        S.wire(d2[n], (d2[n][0], YB))

    # ---------------------------------------------------------------- stage 1
    q1 = q("Q1", 121.92)
    S.wire(c1["2"], (72.39, Y), (90.17, Y), q1["2"]); S.label("GATE1", 101.6, Y)
    r3 = rh(S, LIB + R["22"], "R3", 137.16, Y)
    S.wire(q1["4"], r3["1"])
    xd = 146.05
    r4 = rv(S, LIB + R["100"], "R4", xd, YV + 7.62)
    r5 = rv(S, LIB + R["100"], "R5", xd + 8.89, YV + 7.62, dnp=True)
    if sim:                                                   # KiCad's SPICE netlist keeps DNP parts
        S.items[-1] = [l.replace("(exclude_from_sim no)", "(exclude_from_sim yes)") for l in S.items[-1]]
    for r in (r4, r5):
        S.pwr(r["1"], "VDD")
    S.wire(r4["2"], (xd, Y)); S.wire(r5["2"], (xd + 8.89, Y))
    c5 = c(rh, "C_1n_X7R_0402", "C5", 163.83, Y, "1n")
    S.wire(r3["2"], (xd, Y), (xd + 8.89, Y), c5["1"]); S.label("DRAIN1", 147.32, Y)
    r1 = rh(S, LIB + R["6.2k"], "R1", 134.62, YB)
    S.wire((xd, Y), (xd, YB), r1["2"])
    c4 = c(rv, "C_220n_X7R_0805", "C4", 107.95, YB + 6.35, "220n")
    r2 = rv(S, LIB + R["1k"], "R2", 118.11, YB + 6.35)
    for p in (c4, r2):
        S.wire(p["1"], (p["1"][0], YB)); S.pwr(p["2"], "GND")
    S.wire((72.39, YB), d2["2"] and (d2["2"][0], YB), (d2["1"][0], YB), (107.95, YB), (118.11, YB), r1["1"]); S.label("BIAS1", 100.33, YB)

    # ---------------------------------------------------------------- stage 2 (shunt feedback R11, C7)
    xg = 171.45
    r6 = rh(S, LIB + R["22"], "R6", 180.34, Y)
    q2 = q("Q2", 195.58)
    S.wire(c5["2"], (xg, Y), r6["1"]); S.wire(r6["2"], q2["2"])
    r7 = rv(S, LIB + R["1k"], "R7", xg, Y + 11.43)
    S.wire((xg, Y), r7["1"]); S.wire(r7["2"], (xg, YB))
    xo = 209.55
    c7 = c(rh, "C_1n_X7R_0402", "C7", 182.88, YF, "1n")
    r11 = rh(S, LIB + R["220"], "R11", 196.85, YF)
    S.wire((xg, Y), (xg, YF), c7["1"]); S.wire(c7["2"], r11["1"]); S.wire(r11["2"], (xo, YF), (xo, Y))
    r9 = rh(S, LIB + R["6.2k"], "R9", 201.93, YB)
    S.wire((xo, Y), (xo, YB), r9["2"])
    c6 = c(rv, "C_220n_X7R_0805", "C6", 179.07, YB + 6.35, "220n")
    r8 = rv(S, LIB + R["1k"], "R8", 189.23, YB + 6.35)
    for p in (c6, r8):
        S.wire(p["1"], (p["1"][0], YB)); S.pwr(p["2"], "GND")
    S.wire((xg, YB), (179.07, YB), (189.23, YB), r9["1"]); S.label("BIAS2", 190.5, YB)
    r10 = rv(S, LIB + R["137"], "R10", 218.44, YV + 7.62)
    S.pwr(r10["1"], "VDD"); S.wire(r10["2"], (218.44, Y))
    r12 = rh(S, LIB + R["33"], "R12", 227.33, Y)
    S.wire(q2["4"], (xo, Y), (218.44, Y), r12["1"]); S.label("DRAIN2", 210.82, Y)
    c8 = c(rh, "C_1n_X7R_0402", "C8", 238.76, Y, "1n")
    S.wire(r12["2"], c8["1"])

    # ---------------------------------------------------------------- output, DC feed over the coax
    l2 = rv(S, LIB + "L_3u3_1008", "L2", 247.65, YV + 7.62)
    model("L_CHOKE", "1=1 2=2", "L=3.3u RDC=3.4 SRF=110Meg")
    S.wire(l2["2"], (247.65, Y))
    S.wire(l2["1"], (247.65, YV)); S.pwr((247.65, YV), "VDD")
    S.power("PWR_FLAG", 255.27, YV); S.wire((247.65, YV), (255.27, YV))
    if not sim:
        jp2 = S.place(LIB + "Conn_01x05_ASP-142798-01", "JP2", 274.32, Y, refpos=(274.32, Y - 8.89), valpos=(274.32, Y + 8.89), show_value=False)
        S.wire(c8["2"], (247.65, Y), jp2["3"])
        S.wire(jp2["1"], jp2["2"]); S.pwr(jp2["1"], "GND", d="u")
        S.wire(jp2["4"], jp2["5"]); S.pwr(jp2["5"], "GND")
        S.text("RF out + 4.75 V in (coax)\npin 3 signal, 1/2/4/5 GND", 251.46, Y + 20.32)
    else:                                                     # ideal bias tee and 50 ohm load
        lt = rv(S, "Device:L", "LT", 259.08, Y + 11.43, value="100u")
        ct = rh(S, "Device:C", "CT", 266.7, Y, value="1u")
        S.wire(c8["2"], (247.65, Y), (259.08, Y), ct["1"]); S.wire((259.08, Y), lt["1"])
        vs = S.place("Simulation_SPICE:VDC", "V2", 259.08, Y + 24.13, value="{VSUP}")
        S.wire(lt["2"], vs["1"]); S.pwr(vs["2"], "GND")
        rl = rv(S, "Device:R", "RL", 278.13, Y + 11.43, value="50")
        S.wire(ct["2"], (278.13, Y), rl["1"]); S.pwr(rl["2"], "GND"); S.label("OUT", 271.78, Y)
    S.label("RF_OUT", 248.92, Y)
    for ref, x in (("C9", 38.1), ("C10", 48.26), ("C11", 58.42)):
        p = c(rv, "C_220n_X7R_0805", ref, x, 50.8, "220n")
        S.pwr(p["2"], "GND")
    S.wire((38.1, 46.99), (48.26, 46.99), (58.42, 46.99)); S.pwr((48.26, 46.99), "VDD")
    S.power("PWR_FLAG", 264.16, 154.94); S.wire((264.16, 154.94), (269.24, 154.94)); S.pwr((269.24, 154.94), "GND")
    if not sim:
        S.text("C9 at R4, C10 at R10, C11 at L2", 73.66, 50.8)

    # ---------------------------------------------------------------- notes
    S.text("TAV1-541NM+ two-stage preamplifier, 30 MHz, input impedance below 1 Ω" + (" (simulation)" if sim else ""), 20.32, 22.86, 1.524, bold=True)
    if sim:
        S.text(".param CT=27.5p QL=93 VSUP=4.75 VIN=1m", 20.32, 33.02)
        S.text(".ac dec 200 1Meg 300Meg", 101.6, 33.02)
        S.text("Same parts and references as kicad/tav541_30mhz.kicad_sch.  V1 + RS: 50 Ω source.  LT, CT, V2: ideal bias tee.  Models: parts.lib, tav1_541nm.lib.\n"
               "Other analyses (noise figure, Zin, stability, compression, overload): run_checks.py in this folder.", 20.32, 165.1)
    else:
        S.text("After Zhang et al., ICET 2026 (ATF-54143 + BFR193, 13.6 MHz), scaled to 30 MHz.  Both transistors are now TAV1-541NM+ (active, non-magnetic lead frame).\n"
               "Every part has a Non-magnetic field; D1, D2, C1, JP1 and JP2 are UNVERIFIED.", 20.32, 30.48)
        S.text("INPUT:  C1 + C2 + C3 = 86-118 pF series-resonates with L1 (and the gate capacitance): about 105 pF at 30 MHz.  Trim C1 for zero reactance at RF_IN.\n"
               "L1's cold end carries the gate bias, so no gate resistor loads the input.  Lower noise, higher Zin: L1 = 307 nH with C3 = 22 pF, or 380 nH without C3.\n"
               "BIAS:  R1/R2 and R9/R8 take the gate voltage from each drain node and stabilise the current against the threshold spread: 20 mA + 16 mA typical, R5 not fitted.\n"
               "R3, R6: stability stoppers, do not omit.  LAYOUT: 0.2-0.5 nH from each source pad to ground (both pads, vias in or at the pad).\n"
               "SUPPLY:  +4.75 V, about 36 mA, on the output coax, ramped in 10 µs or more.  At power-up Q1 sees the full supply plus overshoot, and its limit is 5 V:\ndo not hot-plug, and do not use 5 V unless the supply ramps in 100 µs or more.", 20.32, 165.1)
    return S


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--sim"]
    if len(a) != 1:
        sys.exit(__doc__)
    os.makedirs(a[0], exist_ok=True)
    build("--sim" in sys.argv).save(a[0])
