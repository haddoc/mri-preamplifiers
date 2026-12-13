# Preamplifier simulation, 30 MHz

`preamp.kicad_sch` has the same parts and references as the board's schematic: both are drawn by `../../kicad/gen_schematic.py`. V1 and RS are the 50 Ω source; LT, CT and V2 are an ideal bias tee.

```bash
python3 tav541_30mhz/sim/preamp/run_checks.py                 # everything below except the cascade, about a minute
python3 tav541_30mhz/sim/preamp/run_checks.py match stab      # some of it
<python with numpy> tav541_30mhz/sim/preamp/s2p_cascade.py <TAV1-541NM+_Plus25DegC_Voltage3V.s2p>
```

The numbers come from `kicad-cli` and KiCad's `libngspice`, not from the simulator window. Nothing has run on hardware.

## Transistor model

`tav1_541nm.lib` is **fitted for this repo, not a vendor model**. DC comes from the datasheet's curves (read by eye) and table; RF comes from [Mini-Circuits' S2P](https://www.minicircuits.com/pages/s-params/TAV1-541NM+_S2P.zip) at 3 V, 60 mA.

| | Model | Vendor |
|---|---|---|
| I_D at V_GS 0.48 V, V_DS 3 V | 59.6 mA | 60 mA |
| S21 at 30 MHz / 500 MHz | 29.2 / 27.0 dB | 29.3 / 27.0 dB |
| S11 phase at 30 / 500 MHz | −6.8° / −108° | −6.8° / −104° |
| S22 at 30 / 500 MHz | −6.0 / −7.2 dB | −6.0 / −7.9 dB |
| Rn | 2.3 Ω at 30 MHz | 2.0–2.5 Ω at 0.5–1 GHz (SAV-541+, same type in another package, 40 mA) |

**1/f noise is the weak point.** Nobody publishes it for this transistor at 30 MHz. `KF` is a rough estimate from the gap between the paper's measured noise figure and theory. The noise figure is therefore quoted as a range: 0.44 dB without it, 0.49 dB with it, 4.75 V supply.

**Check against the paper** (its first stage at 13.6 MHz, with this transistor model):

| | Re Zin | NF |
|---|---|---|
| Model, lossless L3, no 1/f | 0.14 Ω | 0.56 dB |
| Model, L3 with Q = 50, no 1/f | 0.85 Ω | 0.74 dB |
| Model, L3 with Q = 50, with 1/f | 0.85 Ω | 0.93 dB |
| Paper, simulated | 0.14 Ω | 0.36 dB |
| Paper, measured | 0.87 Ω | 0.69 dB |

Q = 50 was chosen to match the measured impedance, so that agreement is not independent; the lossless case is. The model's noise is higher than the paper's measurement, so the estimates here lean pessimistic for the transistor. They leave out connector and board losses.

## Results, as drawn, 4.75 V

| Case | I_D Q1 / Q2 | Zin | S21 | NF |
|---|---|---|---|---|
| Nominal | 32.5 / 20.0 mA | 0.77 + 0.27j Ω | 31.1 dB | 0.49 dB |
| C1 ±5 pF | | 0.77 + 2.6j, 0.76 − 2.2j Ω | 31.0–31.1 dB | 0.48–0.50 dB |
| L1 Q 75 instead of 93 | | 0.91 + 0.27j Ω | 31.0 dB | 0.51 dB |
| Threshold −80 / +120 mV (datasheet limits) | 39 / 24, 23 / 14 mA | 0.77, 0.84 Ω (real) | 31.5, 29.8 dB | 0.48, 0.53 dB |
| Beta ∓30 % | 29 / 19, 35 / 21 mA | 0.75, 0.78 Ω (real) | 28.6, 32.7 dB | 0.58, 0.44 dB |
| 4.5 V / 5 V | 30 / 18, 36 / 22 mA | 0.76, 0.77 Ω (real) | 30.6, 31.5 dB | 0.50, 0.48 dB |

- **Response:** 28.6 dB at 25 MHz, 32.3 dB at 35 MHz, peak 32.7 dB at 43 MHz, still 30 dB at 126 MHz. The preamp is not a band filter.
- **Compression:** −0.9 dB at −26 dBm in, −1.3 dB at −25 dBm. Output at that point about +4 dBm.
- **Overload** (continuous 30 MHz from 50 Ω; the limit is V_GD > −5 V): D1 + D2 reach −4.95 V at +23 dBm. At +20 dBm, D1 alone gives −5.5 V and D2 alone −5.3 V.
- **Power-up:** Q1's drain peaks at 4.88 V (4.75 V in 10 µs), 5.24 V (4.75 V in 1 µs), 5.13 V (5 V in 10 µs), 4.64 V (5 V in 100 µs). The limit is 5 V.

## Stability

- **Fitted model, 1 MHz–1 GHz:** μ > 1 at every frequency, also at the threshold limits. Far from 30 MHz the input is almost a pure reactance, so μ is only just above 1. After a 1 ns kick the output rings down with the source open, shorted, 10 Ω or 50 Ω.
- **Measured S-parameters in both positions, 100 MHz–20 GHz** (`s2p_cascade.py`, 60 mA, so more gain than in the circuit):

| R3, R6 | Source inductance | Lowest μ |
|---|---|---|
| none | 0.1–0.7 nH | below 1 in every case |
| 22 Ω, none | 0.5 nH | 0.81 at 1.84 GHz |
| **22 Ω, 22 Ω** | **0.2–0.5 nH** | **above 1** |
| 22 Ω, 22 Ω | 0.1 nH | 0.79 at 100 MHz |
| 22 Ω, 22 Ω | 0.7 nH | −0.36 at 2.46 GHz |

The 0.1 nH result at 100 MHz is near the measurement error of the S2P's S11, which is above 0 dB at some lower frequencies. The cascade also confirms the 30 MHz impedance: 0.76 Ω real.

## Not simulated

PCB parasitics other than the source and bypass inductances, temperature, coil and matching network, transmit pulses with a detuned coil, gate current under overload. The BAS70-04 model uses generic values.
