"""Expected connections for check_design.py. Pin numbers from the datasheets:
TL5500 SLAS093C p.4 (Pin Functions, RGP QFN-20; exposed pad = footprint pad 21, to GND per p.13),
TPD2E001 SLLS684I (Pin Functions, DRS column; exposed pad = footprint pad 7),
BAS70-04 SOT-23 (pin 1 anode, 2 cathode, 3 common), Device:C/L/R pin 1/2,
LM317L SLCS144G p.3 (Table 4-1, PK = SOT-89 column: 1 ADJ, 2 OUTPUT, 3 INPUT),
MCX jack: footprint pad 1 = centre contact, pads 2 = the four ground posts; JP3: pin 1 +, pin 2 GND."""

GND_PINS_U2 = ["2", "4", "5", "7", "9", "10", "12", "14", "18", "21"]
VDD_PINS_U2 = ["6", "11", "15", "19"]

PINS = {
    # TL5500
    ("U2", "3"): "/LNA_IN",
    ("U2", "13"): "/LNA_OUT",
    ("U2", "20"): "VDD",              # EN: +5 V = on
    ("U2", "16"): "GND",              # BG: not used, to GND
    **{("U2", p): "VDD" for p in VDD_PINS_U2},
    **{("U2", p): "GND" for p in GND_PINS_U2},
    # input: connector, ESD, DC block, match
    ("JP1", "1"): "/RF_IN", ("JP1", "2"): "GND",
    ("D1", "3"): "/RF_IN", ("D1", "1"): "VDD", ("D1", "4"): "GND", ("D1", "7"): "GND",
    ("C17", "1"): "/RF_IN",
    ("L1", "2"): "/MATCH", ("C1", "1"): "/MATCH", ("C20", "1"): "/MATCH", ("D3", "3"): "/MATCH",
    ("D4", "2"): "/MATCH", ("D5", "1"): "/MATCH", ("C7", "1"): "/MATCH",
    ("C1", "2"): "GND", ("C20", "2"): "GND", ("D3", "1"): "GND", ("D3", "2"): "GND", ("D4", "1"): "GND", ("D5", "2"): "GND",
    ("C7", "2"): "/LNA_IN",
    # bias and decoupling
    ("R1", "2"): "GND",
    ("C2", "1"): "GND", ("C3", "2"): "GND",
    # output: load inductor, series C, R3, DC feed, ESD, connector
    ("L5", "2"): "/LNA_OUT", ("L5", "1"): "VDD",
    ("C9", "1"): "/LNA_OUT", ("C5", "1"): "/LNA_OUT",
    ("R3", "2"): "/RF_OUT", ("L3", "2"): "/RF_OUT", ("L3", "1"): "/VIN", ("C8", "1"): "/RF_OUT",
    ("JP2", "1"): "/RF_OUT", ("JP2", "2"): "GND",
    ("D2", "4"): "GND", ("D2", "7"): "GND",
    # supply: VIN (coax through L3, or header JP3) -> VDD through R7 (+5 V in) or R8 + U1 (+9 to +12 V in)
    ("JP3", "1"): "/VIN", ("JP3", "2"): "GND",
    ("R7", "1"): "/VIN", ("R7", "2"): "VDD", ("R8", "1"): "/VIN",
    ("U1", "2"): "VDD",
    ("R9", "1"): "VDD", ("R10", "2"): "GND", ("C19", "2"): "GND",
    ("C4", "2"): "GND", **{(c, "1"): "VDD" for c in ("C11", "C12")}, **{(c, "2"): "GND" for c in ("C11", "C12")},
}

SAME = [
    [("U2", "17"), ("R6", "1")],                  # REXT -> R6 -> R1 -> GND (155 ohm)
    [("R6", "2"), ("R1", "1")],
    [("U2", "1"), ("C2", "2")],                   # DECAP1
    [("U2", "8"), ("C3", "1")],                   # DECAP2
    [("C17", "2"), ("L1", "1")],
    [("C9", "2"), ("C5", "2"), ("R3", "1")],
    [("C8", "2"), ("D2", "3")],                   # ESD behind a DC block: RF_OUT carries VDD
    [("D2", "1"), ("C14", "1")],                  # D2 VCC floats on C14 (SLLS684I 8.2.2 option 2)
    [("C6", "1"), ("C10", "1"), ("C15", "1"), ("C16", "1"), ("C18", "1"), ("U2", "6")],
    [("R8", "2"), ("C4", "1"), ("U1", "3")],      # regulator input, behind R8
    [("U1", "1"), ("R9", "2"), ("R10", "1"), ("C19", "1")],   # ADJ: VDD = 1.25 V x (1 + R10/R9) + 50 uA x R10 = 4.97 V
]

LDO = {"U1", "R8", "R9", "R10", "C4", "C11", "C12", "C19"}   # regulator option; R7 is a solder jumper
DNP = {"C5", "D4", "D5", "JP3"} | LDO
