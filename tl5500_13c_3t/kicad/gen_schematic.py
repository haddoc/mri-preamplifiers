#!/usr/bin/env python3
"""Generator of tl5500_13c_3t.kicad_sch (first version 2026-12-10; LDO option and L3 = 10 uH 2026-12-13).

    python3 tl5500_13c_3t/kicad/gen_schematic.py <outdir>

It writes a whole file. Once the sheet has been edited in KiCad, do not regenerate it into this
folder: edit it in place (kicad-sim/schedit.py) or in KiCad. It stays as the record of how the
sheet was drawn and as an example of schgen.py.

Superseded for the board sheet: edited in place on 2026-12-14 (MCX connectors, DC header, LM317L option), so this script
no longer matches it. Do not regenerate the board sheet.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".claude", "skills", "kicad-board"))
from schgen import *  # noqa: F401,F403
from schgen import uid, set_project, Sheet, rh, rv

PROJECT = "tl5500_13c_3t"
LIB = "mri_preamp:"
ROOT_UUID = uid("root", PROJECT)
Y = 88.9                       # input signal row
YO = 83.82                     # output signal row (LNA_OUT pin)


def build():
    set_project(PROJECT, ROOT_UUID)
    S = Sheet(PROJECT + ".kicad_sch", ROOT_UUID, ["/" + ROOT_UUID], title="TL5500 13C preamplifier, 3 T (30-33 MHz)", root=True)

    # ---------------------------------------------------------------- input connector + ESD
    jp1 = S.place(LIB + "Conn_01x05_ASP-142798-01", "JP1", 22.86, Y, mirror="y", refpos=(22.86, 80.01), valpos=(22.86, 97.79), show_value=False)
    S.wire(jp1["1"], jp1["2"]); S.pwr(jp1["1"], "GND", d="u")
    S.wire(jp1["4"], jp1["5"]); S.pwr(jp1["5"], "GND")
    S.text("RF in (coil)\npin 3 signal,\n1/2/4/5 GND", 7.62, 104.14)
    d1 = S.place(LIB + "TPD2E001DRST-NM", "D1", 43.18, 111.76, valpos=(55.88, 121.92), justify="left")
    S.wire(jp1["3"], (33.02, Y), (41.91, Y))
    S.label("RF_IN", 34.29, Y)
    S.wire((33.02, Y), d1["3"])
    S.nc(d1["6"])
    S.wire(d1["1"], (53.34, 99.06)); S.pwr((53.34, 99.06), "VDD")
    S.wire(d1["4"], d1["7"]); S.pwr(d1["4"], "GND")

    # ---------------------------------------------------------------- input match
    c17 = rh(S, LIB + "C_820p_C0G_0505", "C17", 45.72, Y)
    l1 = rh(S, LIB + "L_307n_132-16SM", "L1", 60.96, Y)
    S.wire(c17["2"], l1["1"])
    c1 = rv(S, LIB + "C_Trim_8-40p_JZ400", "C1", 71.12, 92.71)
    c20 = rv(S, LIB + "C_22p_C0G_0603", "C20", 78.74, 92.71)
    d3 = S.place(LIB + "BAS70-04", "D3", 93.98, 93.98, rot=180, refpos=(93.98, 99.06), valpos=(93.98, 101.6))
    d4 = S.place(LIB + "D_PIN_MPP4201-206", "D4", 104.14, 92.71, rot=90, dnp=True, show_value=False)
    d5 = S.place(LIB + "D_PIN_MPP4201-206", "D5", 111.76, 92.71, rot=270, dnp=True, show_value=False)
    c7 = rh(S, LIB + "C_470p_C0G_0505", "C7", 123.19, Y)
    S.wire(l1["2"], c1["1"], c20["1"], d3["3"], d4["2"], d5["1"], c7["1"])
    S.label("MATCH", 64.77, Y)
    for p in (c1["2"], c20["2"], d3["1"], d3["2"], d4["1"], d5["2"]):
        S.pwr(p, "GND")

    # ---------------------------------------------------------------- TL5500
    u2 = S.place(LIB + "TL5500RGPT-NM", "U2", 165.1, 91.44, refpos=(181.61, 71.12), justify="left")
    S.wire(c7["2"], u2["3"]); S.label("LNA_IN", 128.27, Y)
    # DECAP1 -> C2 (GND above: the signal row runs below)
    c2 = rv(S, LIB + "C_100p_C0G_0603", "C2", 132.08, 80.01)
    S.wire(u2["1"], c2["2"]); S.pwr(c2["1"], "GND", d="u")
    S.wire(u2["20"], (134.62, 93.98)); S.pwr((134.62, 93.98), "VDD", d="l")
    S.wire(u2["16"], (134.62, 96.52)); S.pwr((134.62, 96.52), "GND")
    # VDD pins and their 1 nF decoupling (one per pin, at the pin on the board)
    vdd_pins = [u2[n] for n in ("6", "11", "15", "19")]
    for p in vdd_pins:
        S.wire(p, (p[0], 50.8))
    S.wire((104.14, 50.8), (167.64, 50.8))
    for ref, x in (("C6", 114.3), ("C16", 124.46), ("C10", 134.62), ("C15", 144.78)):
        c = rv(S, LIB + "C_1n_X7R_0402", ref, x, 54.61)
        S.pwr(c["2"], "GND")
    c18 = rv(S, LIB + "C_220n_X7R_0805", "C18", 104.14, 54.61)
    S.pwr(c18["2"], "GND")
    S.pwr((154.94, 50.8), "VDD")                         # driven by U1 OUT (a power output), so no PWR_FLAG here
    S.text("C6 -> pin 6, C16 -> pin 11, C10 -> pin 15, C15 -> pin 19 (TI ref. placement)", 104.14, 40.64)
    # GND pins and exposed pad
    gnd_pins = [u2[n] for n in ("2", "4", "5", "7", "9", "10", "12", "14", "18", "21")]
    for p in gnd_pins:
        S.wire(p, (p[0], 114.3))
    S.wire((gnd_pins[0][0], 114.3), (gnd_pins[-1][0], 114.3))
    S.pwr((165.1, 114.3), "GND")
    S.power("PWR_FLAG", 182.88, 114.3); S.wire((177.8, 114.3), (182.88, 114.3))
    # DECAP2 -> C3, REXT -> R6 + R1 = 155 ohm
    S.wire(u2["8"], (193.04, 93.98))
    c3 = rv(S, LIB + "C_100p_C0G_0603", "C3", 193.04, 97.79)
    S.pwr(c3["2"], "GND")
    S.wire(u2["17"], (203.2, Y))
    r6 = rv(S, LIB + "R_18R_0603", "R6", 203.2, 92.71)
    r1 = rv(S, LIB + "R_137R_0603", "R1", 203.2, 100.33)
    S.pwr(r1["2"], "GND")
    S.text("REXT = R1 + R6 = 155 Ω", 207.01, 106.68)

    # ---------------------------------------------------------------- output match
    l5 = rv(S, LIB + "L_680n_1008", "L5", 200.66, 80.01)
    S.pwr(l5["1"], "VDD")
    c9 = rh(S, LIB + "C_39p_C0G_0603", "C9", 210.82, YO)
    c5 = rh(S, LIB + "C_10p_C0G_0603", "C5", 210.82, 76.2, dnp=True)
    S.wire(u2["13"], l5["2"], c9["1"])
    S.wire(c9["1"], (207.01, 76.2)); S.wire(c9["2"], (214.63, 76.2))
    S.label("LNA_OUT", 190.5, YO)
    r3 = rh(S, LIB + "R_22R_0603", "R3", 223.52, YO)
    S.wire(c9["2"], r3["1"])
    l3 = rv(S, LIB + "L_10u_1812", "L3", 233.68, 80.01)
    S.net(l3["1"], "VIN", "u")
    c8 = rv(S, LIB + "C_1n_X7R_0402", "C8", 241.3, 87.63)
    jp2 = S.place(LIB + "Conn_01x05_ASP-142798-01", "JP2", 276.86, YO, refpos=(276.86, 74.93), valpos=(276.86, 92.71), show_value=False)
    S.wire(r3["2"], l3["2"], c8["1"], jp2["3"])
    S.label("RF_OUT", 254.0, YO)
    S.wire(jp2["1"], jp2["2"]); S.pwr(jp2["1"], "GND", d="u")
    S.wire(jp2["4"], jp2["5"]); S.pwr(jp2["5"], "GND")
    S.text("RF out + DC in (coax)\npin 3 signal, 1/2/4/5 GND", 264.16, 121.92)
    d2 = S.place(LIB + "TPD2E001DRST-NM", "D2", 251.46, 111.76, valpos=(240.03, 132.08))
    S.wire(c8["2"], d2["3"])
    S.nc(d2["6"])
    S.wire(d2["1"], (251.46, 88.9), (261.62, 88.9))
    c14 = rv(S, LIB + "C_220n_X7R_0805", "C14", 261.62, 92.71)
    S.pwr(c14["2"], "GND")
    S.wire(d2["4"], d2["7"]); S.pwr(d2["4"], "GND")

    # ---------------------------------------------------------------- supply: VIN (from the coax) -> VDD (+5 V)
    YS = 35.56
    S.text("SUPPLY: bridge R7 for +5 V in, OR fit the LDO for +10 V in. NEVER BOTH.", 187.96, 17.78, bold=True)
    u1 = S.place(LIB + "TPS715A01DRBT-NM", "U1", 220.98, 40.64, dnp=True)
    r7 = S.place(LIB + "SolderJumper_2_Open", "R7", 213.36, 25.4)
    r8 = rh(S, LIB + "R_18R_0603", "R8", 195.58, YS, dnp=True)
    S.wire((185.42, YS), r8["1"]); S.label("VIN", 185.42, YS)
    S.wire((190.5, YS), (190.5, 25.4), r7["1"])
    S.wire(r7["2"], (237.49, 25.4), (237.49, YS))
    c4 = rv(S, LIB + "C_220n_X7R_0805", "C4", 201.93, 39.37, dnp=True)
    S.pwr(c4["2"], "GND")
    S.wire(r8["2"], c4["1"], u1["1"])
    S.power("PWR_FLAG", 205.74, YS)
    for n in ("2", "3", "4", "6", "7", "9"):             # NC pins to GND for heat (SBVS047I table 4-1)
        S.wire(u1[n], (u1[n][0], 53.34))
    S.wire((u1["2"][0], 53.34), (u1["9"][0], 53.34))
    S.pwr((u1["4"][0], 53.34), "GND")
    r10 = rv(S, LIB + "R_3k9_0603", "R10", 240.03, 39.37, dnp=True)
    r9 = rv(S, LIB + "R_1k2_0603", "R9", 240.03, 49.53, dnp=True)
    S.wire(r10["2"], (240.03, 44.45), r9["1"])
    S.wire(u1["5"], (236.22, u1["5"][1]), (236.22, 44.45), (240.03, 44.45))
    S.pwr(r9["2"], "GND")
    for ref, x in (("C11", 250.19), ("C12", 260.35), ("C19", 270.51)):
        c = rv(S, LIB + "C_220n_X7R_0805", ref, x, 39.37, dnp=True)
        S.pwr(c["2"], "GND")
    S.wire(u1["8"], (270.51, YS))
    S.pwr((246.38, YS), "VDD")

    # ---------------------------------------------------------------- notes
    S.text("TL5500 low-noise preamplifier for 13C at 3 T: 30.96 MHz (2.89 T) to 32.13 MHz (3.0 T)", 20.32, 25.4, 1.524, bold=True)
    S.text("Circuit: TI SLAS093C Fig. 29, TI reference designators kept; C20 added.  DC (about 22 mA) comes in on the output coax through L3 as VIN.\n"
           "VDD is the +5 V rail (TI: VREG).  Every part is non-magnetic: see the Non-magnetic field of each symbol.",
           20.32, 33.02)
    S.text("FIRST-CUT MATCHING VALUES, NOT YET SIMULATED OR MEASURED (TI specifies the TL5500 only at 63.87 / 127.74 MHz):\n"
           "Input L network kept at TI's Q = 1.25 (X_L1 = 62 Ω, X_C1 = 102 Ω):  L1 = 307 nH air core;  C1 + C20 = 30-62 pF covers the ~50 pF needed.\n"
           "C7 = 470 pF and C17 = 820 pF keep TI's reactances (12 Ω, 6 Ω).  Output: C9 = 39 pF into R3 + 50 Ω, L5 = 680 nH resonates\n"
           "the IC output capacitance (6.6 pF, from both TI columns).  L3 = 10 µH: 2 kΩ at 32 MHz (SRF 70 MHz min).  Derivation: tl5500_13c_3t/README.md.",
           20.32, 144.78)
    S.text("SUPPLY OPTIONS (the sheet and BOM show the +5 V build):\n"
           "+5 V in (default):  bridge R7 with solder;  U1, R8, R9, R10, C4, C11, C12, C19 not fitted.\n"
           "+10 V in (7 V to 10.5 V):  leave R7 OPEN;  fit those eight parts.  VDD = 1.205 V x (1 + R10/R9) = 5.12 V.\n"
           "R7 bridged with +10 V in puts 10 V on U2 (absolute maximum 6 V) and destroys it.",
           20.32, 160.02)
    S.text("DNP: C5 (output trim), D4, D5 (MPP4201-206 PIN diodes, active detuning option), LDO option.  JP1, JP2: Samtec ASP-142798-01 (TI reference).", 20.32, 166.37)
    return S


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    os.makedirs(sys.argv[1], exist_ok=True)
    build().save(sys.argv[1])
