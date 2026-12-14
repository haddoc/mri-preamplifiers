"""Expected connections for check_design.py. Pin numbers from the datasheets:
TAV1-541NM+ REV. A p.6 (pad 2 RF-IN = gate, pad 4 RF-OUT = drain, pads 1 and 3 ground = source),
BAS70-04 SOT-23 (pin 1 anode, 2 cathode, 3 common; NXP BAS70 series Rev. 09), Device:C/L/R pin 1/2,
LM317L SLCS144G p.3 (Table 4-1, PK = SOT-89 column: 1 ADJ, 2 OUTPUT, 3 INPUT),
MCX jack: footprint pad 1 = centre contact, pads 2 = the four ground posts; J3: pin 1 +, pin 2 GND."""

PINS = {
    ("Q1", "2"): "/GATE1", ("Q1", "1"): "GND", ("Q1", "3"): "GND",
    ("Q2", "4"): "/DRAIN2", ("Q2", "1"): "GND", ("Q2", "3"): "GND",
    # input: connector, clamp, series C, inductor to the bias node, clamp across the inductor
    ("J1", "1"): "/RF_IN", ("J1", "2"): "GND",
    ("D1", "3"): "/RF_IN", ("D1", "1"): "GND", ("D1", "2"): "GND",
    **{(c, "1"): "/RF_IN" for c in ("C1", "C2", "C3")}, **{(c, "2"): "/GATE1" for c in ("C1", "C2", "C3")},
    ("L1", "1"): "/GATE1", ("L1", "2"): "/BIAS1",
    ("D2", "3"): "/GATE1", ("D2", "1"): "/BIAS1", ("D2", "2"): "/BIAS1",
    # stage 1 bias and load
    ("C4", "1"): "/BIAS1", ("C4", "2"): "GND", ("R2", "1"): "/BIAS1", ("R2", "2"): "GND",
    ("R1", "1"): "/BIAS1", ("R1", "2"): "/DRAIN1", ("R3", "2"): "/DRAIN1",
    ("R4", "1"): "VDD", ("R5", "1"): "VDD", ("R4", "2"): "/DRAIN1", ("R5", "2"): "/DRAIN1", ("C5", "1"): "/DRAIN1",
    # stage 2 bias, feedback and load
    ("R7", "2"): "/BIAS2", ("C6", "1"): "/BIAS2", ("C6", "2"): "GND", ("R8", "1"): "/BIAS2", ("R8", "2"): "GND",
    ("R9", "1"): "/BIAS2", ("R9", "2"): "/DRAIN2", ("R10", "1"): "VDD", ("R10", "2"): "/DRAIN2",
    ("R11", "2"): "/DRAIN2", ("R12", "1"): "/DRAIN2",
    # output, DC feed, decoupling
    ("C8", "2"): "/RF_OUT", ("L2", "2"): "/RF_OUT", ("L2", "1"): "/VIN",
    ("J2", "1"): "/RF_OUT", ("J2", "2"): "GND",
    # supply: VIN (coax through L2, or header J3) -> VDD through R15 (+4.75 V in) or U1 (+8 to +12 V in)
    ("J3", "1"): "/VIN", ("J3", "2"): "GND", ("C11", "1"): "/VIN", ("R15", "1"): "/VIN", ("R15", "2"): "VDD",
    ("U1", "3"): "/VIN", ("U1", "2"): "VDD", ("R13", "1"): "VDD", ("R14", "2"): "GND", ("C12", "2"): "GND",
    **{(c, "1"): "VDD" for c in ("C9", "C10")}, **{(c, "2"): "GND" for c in ("C9", "C10", "C11")},
}

SAME = [
    [("Q1", "4"), ("R3", "1")],                              # stopper in the drain lead
    [("C5", "2"), ("R6", "1"), ("R7", "1"), ("C7", "1")],    # stage 2 input: coupling, stopper, bias, feedback
    [("R6", "2"), ("Q2", "2")],
    [("C7", "2"), ("R11", "1")],
    [("R12", "2"), ("C8", "1")],
    [("U1", "1"), ("R13", "2"), ("R14", "1"), ("C12", "1")],   # ADJ: VDD = 1.25 V x (1 + R14/R13) + 50 uA x R14 = 4.55 V
]

DNP = {"U1", "R13", "R14", "C12", "J3", "R5"}   # regulator option, DC header, R5 (higher-current option); R15 is a solder jumper
