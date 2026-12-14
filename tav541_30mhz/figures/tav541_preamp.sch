# TAV1-541NM+ preamp, signal path. Source of truth: kicad/tav541_30mhz.kicad_sch
size 1560 700
title "TAV1-541NM+ preamp, 30 MHz"
subtitle "Signal path and bias of kicad/tav541_30mhz.kicad_sch, same reference designators"

# input
term 95,250 "Coil" "J1 · MCX" side=left
wire 100,250 190,250
dot 145,250
diode 145,250 145,350 D1 BAS70-04 anti=1 side=left
gnd 145,350
cap 190,250 270,250 "C1–C3" "≈ 105 pF" var=1
wire 270,250 470,250
dot 310,250 400,250
ind 310,290 L1 "246 nH" n=3 side=left
wire 310,250 310,290
wire 310,386 310,430
diode 400,290 400,390 D2 BAS70-04 anti=1
wire 400,250 400,290
wire 400,390 400,430
wire 310,430 640,430
dot 400,430 470,430 550,430
text 350,448 BIAS1 color=blue
cap 470,430 470,530 C4 "220 nF" side=left
res 550,430 550,530 R2 "1 kΩ"
gnd 470,530 550,530

# stage 1
ic 470,200 120,110 "Q1" "TAV1-541NM+"
text 476,246 "2  G" anchor=start color=pin
text 584,246 "D  4" anchor=end color=pin
text 530,302 "S 1, 3" color=pin
wire 530,310 530,330
gnd 530,330
res 590,250 670,250 R3 "22 Ω"
wire 670,250 770,250
dot 710,250
res 710,130 710,210 R4 "100 Ω"
wire 710,210 710,250
wire 710,130 710,115
text 710,107 VDD color=blue
res 640,430 710,430 R1 "6.2 kΩ"
wire 710,430 710,250
cap 770,250 840,250 C5 "1 nF"
wire 840,250 880,250

# stage 2
dot 860,250
res 880,250 950,250 R6 "22 Ω"
ic 950,200 120,110 "Q2" "TAV1-541NM+"
text 956,246 "2  G" anchor=start color=pin
text 1064,246 "D  4" anchor=end color=pin
text 1010,302 "S 1, 3" color=pin
wire 1010,310 1010,330
gnd 1010,330
wire 860,250 860,150
wire 860,150 890,150
cap 890,150 970,150 C7 "1 nF"
res 970,150 1060,150 R11 "220 Ω"
wire 1060,150 1110,150 1110,250
wire 1070,250 1190,250
dot 1110,250 1160,250
res 860,290 860,380 R7 "1 kΩ"
wire 860,250 860,290
wire 860,380 860,430
wire 860,430 1030,430
dot 910,430 990,430
text 885,422 BIAS2 color=blue
cap 910,430 910,530 C6 "220 nF" side=left
res 990,430 990,530 R8 "1 kΩ"
gnd 910,530 990,530
res 1030,430 1110,430 R9 "6.2 kΩ"
wire 1110,430 1110,250
res 1160,130 1160,210 R10 "137 Ω"
wire 1160,210 1160,250
wire 1160,130 1160,115
text 1160,107 VDD color=blue

# output and DC feed
res 1190,250 1260,250 R12 "33 Ω"
cap 1260,250 1330,250 C8 "1 nF"
wire 1330,250 1395,250
dot 1350,250
wire 1350,250 1350,226
ind 1350,130 L2 "3.3 µH" n=3
wire 1350,130 1350,115
text 1350,107 VIN color=blue
term 1400,250 RF_OUT "J2 MCX · DC in" side=right

note "Series resonance of C1–C3 with L1 makes the input impedance about the loss resistance of L1 (0.76 Ω simulated)."
note "Supply current about 36 mA: 20 mA in Q1, 16 mA in Q2. R5, in parallel with R4, is not fitted: see the README."
note "Not drawn: C9, C10 (VDD) and C11 (VIN), 220 nF each to ground. Each transistor takes its gate bias from its own drain node."
note "VIN comes in on the output coax through L2, or on header J3 with L2 not fitted. It feeds VDD through solder jumper R15 (+4.75 V in) or the optional regulator U1, LM317L (+8 to +12 V in). Never both."
