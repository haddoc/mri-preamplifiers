#!/usr/bin/env python3
"""Board of the TAV1-541NM+ preamplifier. Run with KiCad's Python (see pcbgen.py); overwrites tav541_30mhz.kicad_pcb.

Signal path: J1 -> C1-C3 -> L1/Q1 along the left and bottom, stage 2 in the middle, J2 bottom right; supply top right.
F.Cu signal + GND, In1 solid GND, In2 VDD/VIN/bias + GND, B.Cu GND only.
"""
import os, sys
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".claude", "skills", "kicad-board"))
from design import Design                                              # noqa: E402
from pcbgen import Board, strip_inductance, via_inductance             # noqa: E402

W, H = 37.0, 17.0
b = Board(Design(os.path.join(HERE, "..")), W, H)
b.title = "TAV1-541NM+ preamplifier, 30 MHz"

b.place({
    # input: series C, coil, clamps, bias bypass
    "J1": (4.25, 12.6, 0), "C1": (11.1, 10.4, 0), "C2": (11.1, 13.05, 0), "C3": (11.1, 14.55, 0), "D1": (15.6, 14.75, 180),
    "L1": (8.1, 4.3, 180), "C4": (1.5, 6.0, 270), "D2": (15.65, 3.6, 180), "R2": (15.7, 6.8, 180),
    # stage 1
    "Q1": (15.5, 10.6, 0), "R3": (17.95, 10.2, 0), "R4": (18.65, 7.6, 270), "R5": (20.12, 7.6, 270), "C9": (19.6, 5.1, 0),
    "R1": (18.5, 12.55, 90), "C5": (20.35, 10.2, 0),
    # stage 2
    "R6": (22.75, 10.2, 0), "Q2": (25.25, 9.8, 0), "C7": (22.6, 11.65, 0), "R11": (23.9, 13.0, 0), "R10": (27.9, 11.3, 90), "C10": (22.57, 8.2, 0),
    "R7": (20.9, 12.55, 270), "C6": (22.7, 15.55, 0), "R8": (19.1, 15.6, 180), "R9": (25.9, 15.55, 0),
    "R12": (27.75, 7.9, 0), "C8": (30.2, 7.9, 0), "J2": (32.75, 12.6, 0),
    # supply
    "L2": (32.55, 6.6, 270), "C11": (35.0, 6.6, 270), "J3": (32.4, 2.2, 90), "U1": (28.0, 2.65, 90), "R13": (27.2, 6.3, 180),
    "R14": (23.9, 6.3, 180), "C12": (23.6, 4.6, 180), "R15": (23.6, 2.0, 180),
})

# RF_IN: low impedance, so wide copper (its resistance adds to Zin)
b.track("/RF_IN", 1.6, ["J1.1", (9.2, 12.6)])
b.zone("/RF_IN", "F", [(8.5, 9.6), (9.7, 9.6), (10.3, 12.4), (10.85, 12.4), (10.85, 15.1), (8.5, 15.1)], prio=5)
b.track("/RF_IN", 0.6, [(9.2, 14.7), (9.2, 15.6), (9.6, 16.0), (13.6, 16.0), (14.3, 15.3), "D1.3"])
# GATE1: 1 mm wide. Wider copper has less resistance but more loss in the FR4 under it (46 ohm of reactance here)
b.track("/GATE1", 1.0, ["C3.2", "C2.2", (12.1, 11.6), "C1.2", (13.05, 5.0)])
b.track("/GATE1", 0.6, [(13.05, 5.0), (13.05, 3.6), "D2.3"])
b.track("/GATE1", 0.4, ["C1.2", (13.65, 11.0)]); b.track("/GATE1", 0.2, [(13.65, 11.0), "Q1.2"])
# BIAS1: bypassed by C4 at the cold end of L1; the rest is DC, on In2
b.track("/BIAS1", 1.2, ["C4.1", (2.6, 5.05), (4.1, 5.05)])
b.track("/BIAS1", 0.5, ["D2.1", "D2.2", (16.59, 6.8)])
b.via("/BIAS1", (4.1, 8.35), (17.1, 7.75)); b.track("/BIAS1", 0.5, ["L1.2", (4.1, 8.35)]); b.track("/BIAS1", 0.4, ["R2.1", (17.1, 7.75)])
b.track("/BIAS1", 0.5, [(4.1, 8.35), (4.4, 8.05), (14.3, 8.05), (14.6, 7.75), (17.1, 7.75)], "In2")
b.via("/BIAS1", (18.5, 14.2)); b.track("/BIAS1", 0.3, ["R1.1", (18.5, 14.2)])
b.track("/BIAS1", 0.3, [(17.1, 7.75), (17.1, 12.8), (18.5, 14.2)], "In2")

# source leads: their length sets 0.2-0.5 nH to ground, see the README. GND copper is kept off them
SRC_W, SRC_L = 0.3, 1.5
for q in ("Q1", "Q2"):
    b.track("GND", SRC_W, [f"{q}.3", (f"{q}.3", 0, -SRC_L)]); b.via("GND", (f"{q}.3", 0, -SRC_L))
    b.track("GND", SRC_W, [f"{q}.1", (f"{q}.1", 0, SRC_L)]); b.via("GND", (f"{q}.1", 0, SRC_L))
    (x3, y3), (x1, y1) = b.pt(f"{q}.3"), b.pt(f"{q}.1")
    b.keepout([(x3 - .55, y3 - SRC_L + .25), (x3 + .55, y3 - SRC_L + .25), (x3 + .55, y3 - .3), (x1 + .75, y3 - .3), (x1 + .75, y1 + .3), (x1 + .55, y1 + .3),
               (x1 + .55, y1 + SRC_L - .25), (x1 - .55, y1 + SRC_L - .25), (x1 - .55, y1 + .3), (x3 - .75, y1 + .3), (x3 - .75, y3 - .3), (x3 - .55, y3 - .3)],
              ["F"], f"{q}: no pour, source lead length is controlled")
L = (strip_inductance(SRC_W) * SRC_L + via_inductance()) / 2
print(f"source inductance, both leads in parallel: {L:.2f} nH (wanted 0.2-0.5)")

# DRAIN1, stage 2 input, feedback
b.track("/DRAIN1", 0.5, ["R3.2", "C5.1"]); b.track("/DRAIN1", 0.5, ["R4.2", "R3.2", "R1.2"]); b.track("/DRAIN1", 0.4, ["R5.2", "R4.2"])
b.track("Net-(Q1-D)", 0.2, ["Q1.4", "R3.1"])
N2, G2 = "Net-(C5-Pad2)", "Net-(Q2-G)"
b.track(N2, 0.5, ["C5.2", "R6.1"]); b.track(N2, 0.3, [(20.95, 10.2), "R7.1"]); b.track(N2, 0.3, ["R7.1", "C7.1"])
b.track(G2, 0.2, ["R6.2", "Q2.2"])
b.track("Net-(C7-Pad2)", 0.3, ["C7.2", "R11.1"])
# DRAIN2
D2N = "/DRAIN2"
b.track(D2N, 0.2, ["Q2.4", (26.5, 9.39)])
b.track(D2N, 0.4, ["R12.1", (26.9, 9.0), (26.5, 9.4), (26.6, 10.0), "R10.2"])
b.track(D2N, 0.3, [(26.5, 9.4), (26.5, 12.4), (25.9, 13.0), "R11.2"]); b.track(D2N, 0.3, [(26.5, 12.4), (26.73, 12.9), "R9.2"])
# BIAS2
b.track("/BIAS2", 0.3, ["R7.2", (20.9, 14.15), (20.3, 14.75), "R8.1"]); b.track("/BIAS2", 0.3, [(20.9, 14.15), (21.75, 15.0), "C6.1"])
b.track("/BIAS2", 0.25, [(20.9, 14.15), (24.4, 14.15), (25.07, 14.8), "R9.1"])
# RF_OUT
b.track("Net-(C8-Pad1)", 0.36, ["R12.2", "C8.1"])
b.track("/RF_OUT", 0.36, ["C8.2", (32.75, 9.97), "J2.1"]); b.track("/RF_OUT", 0.36, ["C8.2", "L2.2"])
# VDD and VIN planes on In2
b.zone("VDD", "In2", [(18.0, 1.0), (23.4, 1.0), (23.4, 2.4), (29.7, 2.4), (29.7, 3.7), (28.75, 3.7), (28.75, 12.9), (27.2, 12.9), (27.2, 9.3), (20.6, 9.3), (20.6, 7.3), (18.0, 7.3)], prio=3)
b.zone("/VIN", "In2", [(23.8, 1.0), (35.8, 1.0), (35.8, 6.6), (29.6, 6.6), (29.6, 4.0), (30.0, 4.0), (30.0, 2.15), (23.8, 2.15)], prio=3)
b.zone("VDD", "F", [(17.9, 4.4), (19.2, 4.4), (19.2, 6.2), (20.6, 6.2), (20.6, 7.2), (18.2, 7.2), (17.9, 6.5)], prio=5)
b.via("VDD", (18.3, 4.2), (19.0, 4.1)); b.track("VDD", 0.4, ["C9.1", (18.3, 4.2)]); b.track("VDD", 0.4, ["C9.1", (19.0, 4.1)])
b.via("VDD", (21.6, 7.15)); b.track("VDD", 0.4, ["C10.1", (21.6, 7.15)])
b.via("VDD", (22.0, 3.1)); b.track("VDD", 0.5, ["R15.2", (22.2, 2.6), (22.0, 3.1)])
b.track("VDD", 0.6, ["U1.2", "R13.1"]); b.via("VDD", (28.45, 5.3)); b.track("VDD", 0.4, [(28.0, 5.3), (28.45, 5.3)])
b.zone("VDD", "F", [(26.35, 2.2), (29.65, 2.2), (29.65, 3.7), (26.35, 3.7)], prio=5)        # heat from the tab of U1
b.via("VDD", (26.7, 2.75), (26.7, 3.35), (29.3, 2.75), (29.3, 3.35)); b.via("VDD", (27.9, 13.0)); b.track("VDD", 0.4, ["R10.1", (27.9, 13.0)])
b.via("/VIN", (25.25, 1.25), (25.25, 1.85)); b.track("/VIN", 0.5, ["R15.1", (25.25, 1.25)]); b.track("/VIN", 0.5, ["R15.1", (25.25, 1.85)])
b.via("/VIN", (30.3, 5.7)); b.track("/VIN", 0.5, ["U1.3", (29.6, 5.0), (30.3, 5.7)])
b.track("/VIN", 0.6, ["L2.1", "C11.1"]); b.via("/VIN", (34.0, 4.8)); b.track("/VIN", 0.5, ["C11.1", (34.0, 4.8)])
# ADJ
ADJ = "Net-(U1-ADJ)"
b.track(ADJ, 0.3, ["U1.1", "R13.2"]); b.track(ADJ, 0.3, ["R13.2", "R14.1"]); b.track(ADJ, 0.3, ["R14.1", "C12.1"])

# no copper under the coil (body and hot pad): the ground would lower its Q, and FR4 under the hot pad adds loss
VOID = [(5.35, 0), (13.3, 0), (13.3, 5.7), (12.35, 5.7), (12.35, 7.7), (5.35, 7.7)]
b.keepout(VOID, ["F"], "L1: no pour under the coil"); b.keepout(VOID, ["In1", "In2", "B"], "L1: no copper under the coil", tracks=True)
b.ground(skip=("Q1.1", "Q1.3", "Q2.1", "Q2.3"))
b.text("IN", 4.25, 16.4); b.text("OUT", 32.75, 16.4); b.text("+", 32.4, 0.6)
B = pcbnew.B_SilkS
b.text("TAV1-541NM+ PREAMP 30 MHz  REV 1.0", 18.5, 5.0, 1.0, B, bold=True)
b.text("IN", 4.25, 8.1, 1.0, B); b.text("OUT +DC", 32.5, 8.0, 1.0, B)
b.labels(fixed={"R15": (20.7, 2.0, 0)})
b.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "tav541_30mhz.kicad_pcb"))
