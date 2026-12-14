# TL5500 13C preamp, RF chain. Source of truth: kicad/tl5500_13c_3t.kicad_sch
size 1420 650
title "TL5500 preamp for ¹³C at 3 T (30–33 MHz)"
subtitle "Signal path of kicad/tl5500_13c_3t.kicad_sch, with TI's reference designators"

# input port and ESD
term 95,200 "Coil" "JP1 · MCX" side=left
wire 100,200 180,200
dot 140,200
diode 140,200 140,300 D1 ESD anti=1 side=left
gnd 140,300

# input match
cap 180,200 260,200 C17 "820 pF"
wire 260,200 280,200
ind 280,200 L1 "307 nH" n=3 dir=right
wire 376,200 640,200
dot 430,200 520,200 620,200
text 480,190 MATCH color=blue
cap 430,200 430,300 C20 "22 pF"
cap 520,200 520,300 C1 "8–40 pF" var=1
diode 620,200 620,300 D3 BAS70-04 anti=1
gnd 430,300 520,300 620,300
cap 640,200 720,200 C7 "470 pF"
wire 720,200 740,200

# TL5500
ic 740,120 190,200 TL5500 "U2 · 28 dB, NF ≤ 0.5 dB"
text 746,196 "3  LNA_IN" anchor=start color=pin
text 924,196 "LNA_OUT  13" anchor=end color=pin
text 835,136 "EN 20 · VDD 6, 11, 15, 19" color=pin
wire 835,120 835,80
text 835,72 VDD color=blue
text 822,100 "1 nF per pin, 220 nF bulk" anchor=end color=grey
text 770,312 "REXT 17" color=pin
wire 770,320 770,340
res 770,340 770,420 "R1 + R6" "155 Ω" side=left
gnd 770,420
text 845,312 "DECAP 1, 8" color=pin
cap 845,320 845,420 "C2, C3" "100 pF"
gnd 845,420
text 910,312 "BG 16" color=pin
wire 910,320 910,340
gnd 910,340

# output match and DC feed
wire 930,200 990,200
dot 970,200
wire 970,200 970,176
ind 970,80 L5 "680 nH" n=3
wire 970,80 970,60
text 970,52 VDD color=blue
cap 990,200 1070,200 C9 "39 pF"
res 1070,200 1150,200 R3 "22 Ω"
wire 1150,200 1275,200
dot 1180,200 1230,200
wire 1180,200 1180,176
ind 1180,80 L3 "10 µH" n=3
wire 1180,80 1180,60
text 1180,52 VIN color=blue
cap 1230,200 1230,280 C8 "1 nF"
diode 1230,280 1230,370 D2 ESD anti=1
gnd 1230,370
term 1280,200 RF_OUT "JP2 MCX · DC in" side=right

note "Values are a first cut for 31.5 MHz, not yet simulated or measured. C1 tunes the input match over 30–33 MHz; L5 and C5 trim the output."
note "Not drawn: C5 10 pF across C9 and PIN diodes D4/D5 on MATCH (both DNP). D1 and D2 are TPD2E001 arrays: D1's VCC on VDD, D2's on C14 220 nF."
note "DC (about 22 mA) comes in as VIN, on the output coax through L3 (a bench test then needs a bias tee) or on header JP3 with L3 not fitted."
note "VIN feeds VDD (+5 V) through solder jumper R7 (+5 V in) or through the optional regulator U1, LM317L (+9 to +12 V in). Never both."
