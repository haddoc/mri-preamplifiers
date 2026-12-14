#!/usr/bin/env python3
"""Board of the TL5500 preamplifier. Run with KiCad's Python (see pcbgen.py); overwrites tl5500_13c_3t.kicad_pcb.

Signal path left to right: JP1 -> C17 -> L1 -> MATCH shunts -> C7 -> U2 -> C9 -> R3 -> JP2; supply along the top.
F.Cu signal + GND, In1 solid GND, In2 VDD/VIN + GND, B.Cu GND only.
"""
import os, sys
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".claude", "skills", "kicad-board"))
from design import Design                                              # noqa: E402
from pcbgen import Board                                               # noqa: E402

W, H = 37.5, 17.0
b = Board(Design(os.path.join(HERE, "..")), W, H)
b.title = "TL5500 13C preamplifier, 3 T (30-33 MHz)"
UX, UY = 20.55, 10.0

b.place({
    # input: DC block, coil, shunts on MATCH, coupling
    "JP1": (4.25, 12.6, 0), "D1": (10.25, 14.2, 270), "C17": (1.5, 6.3, 90), "L1": (8.3, 4.3, 0), "C1": (10.98, 10.35, 180),
    "C20": (12.94, 13.8, 270), "D4": (14.1, 11.25, 90), "D5": (16.3, 11.75, 0), "D3": (15.9, 14.85, 180), "C7": (16.2, 10.0, 0),
    # TL5500 with its bias and bypass parts
    "U2": (UX, UY, 0), "C2": (16.4, 8.1, 0), "C15": (19.9, 6.42, 90), "R6": (21.9, 6.27, 0), "R1": (24.75, 5.35, 90),
    "C6": (19.25, 13.7, 270), "C3": (20.65, 14.15, 270), "C16": (22.3, 13.7, 270), "C10": (23.86, 7.77, 90), "C18": (23.55, 15.65, 180),
    # output
    "L5": (24.75, 12.69, 90), "C9": (24.7, 10.0, 0), "C5": (25.83, 8.5, 0), "R3": (27.7, 10.0, 0), "C8": (28.35, 8.78, 180),
    "D2": (29.37, 6.4, 0), "C14": (29.25, 3.5, 0), "L3": (34.24, 6.6, 180), "JP2": (33.25, 12.6, 0), "JP3": (32.8, 2.2, 90),
    # regulator option
    "U1": (18.5, 2.65, 90), "C19": (14.98, 2.1, 90), "R10": (14.98, 5.3, 270), "R9": (17.2, 6.27, 180), "R8": (22.53, 4.75, 180),
    "C4": (22.0, 2.1, 90), "C11": (23.98, 2.1, 90), "R7": (26.25, 2.05, 270), "C12": (26.47, 5.72, 270),
})

# input
b.track("/RF_IN", 0.36, ["JP1.1", (4.25, 9.3), (3.45, 8.5), (1.9, 8.5), (1.5, 8.1), "C17.1"]); b.track("/RF_IN", 0.36, ["JP1.1", (9.0, 12.6), "D1.3"])
b.track("Net-(C17-Pad2)", 1.0, ["C17.2", "L1.1"])
b.track("/MATCH", 0.8, ["L1.2", (12.93, 3.8), "C1.1"]); b.track("/MATCH", 0.6, ["C1.1", "C20.1"])
b.track("/MATCH", 0.8, ["C1.1", (14.1, 10.35), (14.7, 10.0), "C7.1"]); b.track("/MATCH", 0.4, [(14.1, 10.35), "D4.2"])
b.track("/MATCH", 0.5, [(15.2, 10.0), (15.1, 11.0), (15.1, 14.0), "D3.3"]); b.track("/MATCH", 0.4, [(15.1, 11.75), "D5.1"])
b.track("/LNA_IN", 0.25, ["C7.2", "U2.3"]); b.track("/LNA_IN", 0.8, ["C7.2", (17.5, 10.0)])

# TL5500: GND pins to the exposed pad, 14 vias in it, bypass capacitors at the pins
for p in "2 4 5 7 9 10 12 14 16 18".split():
    x, y = b.pt("U2." + p); dx, dy = x - UX, y - UY
    b.track("GND", 0.25, [(x, y), (x - .9 * (dx > 0) + .9 * (dx < 0), y)] if abs(dx) > abs(dy) else [(x, y), (x, y - .9 * (dy > 0) + .9 * (dy < 0))])
G = (-.975, -.325, .325, .975)
b.via("GND", *[(UX + x, UY + y) for x in G for y in G if (x, y) not in ((G[0], G[0]), (G[3], G[3]))])
b.track("Net-(U2-DECAP1)", 0.25, ["C2.2", (17.69, 8.1), (18.59, 9.0), "U2.1"])
b.track("Net-(U2-DECAP2)", 0.25, ["U2.8", "C3.1"])
b.track("Net-(U2-REXT)", 0.25, ["U2.17", "R6.1"]); b.track("Net-(R1-Pad1)", 0.3, ["R6.2", "R1.1"])
V = "VDD"
b.track(V, 0.25, ["U2.19", (20.05, 7.3), "C15.1"]); b.track(V, 0.25, ["U2.20", (19.55, 7.3), "C15.1"])
b.via(V, (19.0, 7.35)); b.track(V, 0.4, ["C15.1", (19.45, 7.05), (19.0, 7.35)])
b.track(V, 0.25, ["U2.6", (19.55, 12.6), "C6.1"]); b.via(V, (18.5, 13.2)); b.track(V, 0.4, ["C6.1", (18.5, 13.2)])
b.track(V, 0.25, ["U2.11", (22.95, 11.2), (22.95, 12.5), "C16.1"]); b.via(V, (23.05, 13.4)); b.track(V, 0.4, ["C16.1", (23.05, 13.4)])
b.track(V, 0.25, ["U2.15", (23.1, 9.0), "C10.1"]); b.via(V, (23.05, 8.0)); b.track(V, 0.4, ["C10.1", (23.05, 8.0)])

# output
O = "/LNA_OUT"
b.track(O, 0.25, ["U2.13", (23.35, 10.0)]); b.track(O, 0.5, [(23.35, 10.0), "C9.1"])
b.track(O, 0.5, ["C9.1", (24.4, 10.8), "L5.2"]); b.track(O, 0.3, ["C9.1", (24.15, 9.4), "C5.1"])
b.track("Net-(C5-Pad2)", 0.36, ["C9.2", "R3.1"]); b.track("Net-(C5-Pad2)", 0.36, ["C5.2", "R3.1"])
b.track("/RF_OUT", 0.36, ["R3.2", (29.1, 10.5), (29.1, 11.6), (30.1, 12.6), "JP2.1"]); b.track("/RF_OUT", 0.36, ["R3.2", "C8.1", (29.2, 8.48), (31.4, 8.48), "L3.2"])
b.track("Net-(D2-IO1)", 0.3, ["C8.2", "D2.3"]); b.track("Net-(D2-VCC)", 0.4, ["D2.1", "C14.1"])
b.track(V, 0.8, ["L5.1", "C18.1"]); b.via(V, (26.35, 13.9), (26.35, 14.5)); b.track(V, 0.6, ["L5.1", (26.35, 13.9)]); b.track(V, 0.5, [(26.35, 13.9), (26.35, 14.5)])

# supply: VDD and VIN planes on In2
b.zone(V, "In2", [(15.7, 1.2), (23.9, 1.2), (23.9, 4.4), (23.15, 4.4), (23.15, 6.1), (25.4, 6.1), (25.4, 2.1), (27.6, 2.1), (27.6, 3.4), (27.1, 3.4), (27.1, 14.9), (18.0, 14.9), (18.0, 8.6), (15.7, 8.6)], prio=3)
b.zone("/VIN", "In2", [(24.1, 0.8), (36.9, 0.8), (36.9, 7.4), (35.6, 7.4), (35.6, 4.4), (31.2, 4.4), (31.2, 1.9), (25.2, 1.9), (25.2, 5.9), (23.35, 5.9), (23.35, 4.6), (24.1, 4.6)], prio=4)
b.via(V, (11.2, 11.85)); b.track(V, 0.4, ["D1.1", (11.2, 11.85)]); b.track(V, 0.5, [(11.2, 11.85), (11.2, 8.9), (11.8, 8.3), (16.0, 8.3)], "In2")
b.zone(V, "F", [(16.8, 2.2), (20.2, 2.2), (20.2, 3.7), (16.8, 3.7)], prio=5)                                       # heat from the tab of U1
b.via(V, (17.2, 2.75), (17.2, 3.35), (19.8, 2.75), (19.8, 3.35)); b.track(V, 0.6, ["U1.2", (18.3, 5.6), "R9.1"])
b.via(V, (23.45, 2.15)); b.track(V, 0.4, ["C11.1", (23.45, 2.15)]); b.via(V, (27.25, 2.95)); b.track(V, 0.5, ["R7.2", (27.25, 2.95)])
b.via(V, (26.8, 4.1)); b.track(V, 0.4, ["C12.1", (26.8, 4.1)])
b.via("/VIN", (27.3, 1.25), (25.22, 1.25)); b.track("/VIN", 0.5, ["R7.1", (27.3, 1.25)]); b.track("/VIN", 0.5, ["R7.1", (25.22, 1.25)])
b.via("/VIN", (23.65, 5.52)); b.track("/VIN", 0.3, ["R8.1", (23.65, 5.52)])
b.via("/VIN", (36.1, 4.4), (36.7, 4.4)); b.track("/VIN", 0.8, ["L3.1", (36.3, 4.5)]); b.track("/VIN", 0.5, [(36.1, 4.4), (36.7, 4.4)])
I = "Net-(U1-VI)"
b.track(I, 0.4, ["U1.3", "C4.1"]); b.track(I, 0.4, ["U1.3", "R8.2"])
ADJ = "Net-(U1-ADJ)"
b.track(ADJ, 0.3, ["U1.1", "R10.1"]); b.track(ADJ, 0.3, ["R10.1", "C19.1"]); b.track(ADJ, 0.3, ["U1.1", "R9.2"])

VOID = [(5.55, 0), (13.45, 0), (13.45, 5.7), (12.5, 5.7), (12.5, 7.7), (5.55, 7.7)]
b.keepout(VOID, ["F"], "L1: no pour under the coil"); b.keepout(VOID, ["In1", "In2", "B"], "L1: no copper under the coil", tracks=True)
for x, y, dx, dy in ((10.25, 14.2, .6, 0), (29.37, 6.4, 0, .6)):            # exposed pads of the ESD parts D1, D2
    b.via("GND", (x - dx, y - dy), (x, y), (x + dx, y + dy))
b.via("GND", (22.98, 0.8), (22.98, 1.4)); b.track("GND", 0.4, ["C4.2", "C11.2"])        # shared, so that they do not cut VIN on In2
b.ground(skip=["U2." + p for p in "2 4 5 7 9 10 12 14 16 18 21".split()] + ["D1.7", "D2.7", "C11.2"])
B = pcbnew.B_SilkS
b.text("IN", 4.25, 16.4); b.text("OUT", 33.25, 16.4); b.text("+", 32.8, 0.6)
b.text("TL5500 13C PREAMP 3T  REV 1.0", 18.75, 5.0, 1.0, B, bold=True); b.text("IN", 4.25, 8.1, 1.0, B); b.text("OUT +DC", 33.0, 8.0, 1.0, B)
b.labels(fixed={"R7": (28.4, 1.5, 0)})
b.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "tl5500_13c_3t.kicad_pcb"))
