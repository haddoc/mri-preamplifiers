# Preamplifier simulation, 30 MHz

`preamp.kicad_sch` has the same parts and references as the board's schematic: both are drawn by `../../kicad/gen_schematic.py`. V1 and RS are the 50 Ω source; LT, CT and V2 are an ideal bias tee. The sheet is the default build: the board's R15 is bridged, so its `VIN` and `VDD` are one net here, and the connectors and the optional regulator are left out. R5 is not fitted: it is on the sheet, marked *Exclude from simulation*, because KiCad's SPICE netlist keeps parts that are only marked DNP.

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

**Bias.** The RF fit is at 60 mA, the only current Mini-Circuits publishes; the circuit runs at 20 and 16 mA. The DC model follows the datasheet's curves there: 9, 32 and 67 mA at V_GS 0.3, 0.4 and 0.5 V and V_DS 3 V, as read from the graph. Capacitance and noise at low current are extrapolated.

**1/f noise is the weak point.** Nobody publishes it for this transistor at 30 MHz. `KF` is a rough estimate from the gap between the paper's measured noise figure and theory. The noise figure is therefore quoted as a range: 0.48 dB without it, 0.52 dB with it, 4.75 V supply.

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
| Nominal | 20.3 / 16.0 mA | 0.76 + 0.10j Ω | 31.0 dB | 0.52 dB |
| C1 ±5 pF | | 0.76 + 2.4j, 0.76 − 2.4j Ω | 30.9–31.0 dB | 0.52–0.53 dB |
| L1 Q 75 instead of 93 | | 0.90 + 0.10j Ω | 30.9 dB | 0.55 dB |
| Threshold −80 / +120 mV (datasheet limits) | 24 / 19, 14 / 11 mA | 0.76, 0.77 Ω (real) | 31.4, 29.7 dB | 0.51, 0.57 dB |
| Beta ∓30 % | 19 / 15, 21 / 17 mA | 0.74, 0.77 Ω (real) | 28.7, 32.5 dB | 0.62, 0.47 dB |
| Threshold −80 mV and beta +30 % | 25 / 20 mA | 0.78 Ω (real) | 32.9 dB | 0.46 dB |
| 4.5 V / 5 V | 18 / 15, 22 / 17 mA | 0.75, 0.76 Ω (real) | 30.5, 31.4 dB | 0.54, 0.51 dB |
| R5 fitted, R10 100 Ω (higher-current option) | 32.5 / 20.0 mA | 0.77 + 0.27j Ω | 31.1 dB | 0.49 dB |

- **Response:** 28.5 dB at 25 MHz, 32.2 dB at 35 MHz, peak 32.6 dB at 43 MHz, still 30 dB at 126 MHz. The preamp is not a band filter.
- **Compression:** −0.6 dB at −28 dBm in, −1.4 dB at −26 dBm. Output at that point about +3 dBm.
- **Overload** (continuous 30 MHz from 50 Ω; the limit is V_GD > −5 V): D1 + D2 reach −4.48 V at +23 dBm and −4.88 V at +26 dBm. D1 alone gives −5.07 V at +20 dBm, D2 alone −5.45 V at +23 dBm.
- **Power-up:** Q1's drain peaks at 4.65 V (4.75 V in 10 µs), 5.01 V (4.75 V in 1 µs), 4.89 V (5 V in 10 µs), 4.40 V (5 V in 100 µs). The limit is 5 V.

## Stability

- **Fitted model, 1 MHz–1 GHz:** μ > 1 at every frequency, also at the threshold limits. Far from 30 MHz the input is almost a pure reactance, so μ is only just above 1. After a 1 ns kick the output rings down with the source open, shorted, 10 Ω or 50 Ω.
- **Measured S-parameters in both positions, 100 MHz–20 GHz** (`s2p_cascade.py`, 60 mA, so more gain than in the circuit):

| R3, R6 | Source inductance | Lowest μ |
|---|---|---|
| none | 0.1–0.7 nH | below 1 in every case |
| 22 Ω, none | 0.5 nH | −0.89 at 1.76 GHz |
| **22 Ω, 22 Ω** | **0.2–0.5 nH** | **above 1** |
| 22 Ω, 22 Ω | 0.1 nH | 0.59 at 100 MHz |
| 22 Ω, 22 Ω | 0.7 nH | −0.41 at 2.46 GHz |

The 0.1 nH result at 100 MHz is near the measurement error of the S2P's S11, which is above 0 dB at some lower frequencies. The cascade also confirms the 30 MHz impedance: 0.78 Ω real.

- **With the tracks of the routed board** (22 Ω, 22 Ω; also the S2P sets at −45 °C and at 4 V): μ above 1 for source leads of 0.2 to 0.5 nH, below 1 around 1 GHz at 0.1 nH and around 2.4 GHz at 0.7 nH. The board has 0.26 nH.

## Routed board

`run_checks.py layout` adds what the tracks add: series inductance and resistance, stray capacitance and FR4 loss. The values are listed in the script (`LAYOUT`); they come from formulas and the copper areas of the board, not from a field solver.

| Source leads | Zin | S21 | NF |
|---|---|---|---|
| 0.26 nH (board) | 0.85 + 1.72j Ω | 31.2 dB | 0.51 dB |
| 0.20 nH | 0.84 + 1.72j Ω | 31.2 dB | 0.51 dB |
| 0.35 nH | 0.85 + 1.72j Ω | 31.2 dB | 0.51 dB |

C1 at 24 pF instead of 27.5 pF brings the reactance back to zero. About 0.06 Ω of the 0.09 Ω increase is loss in copper and FR4. μ stays above 1 from 1 MHz to 1 GHz.

## Not simulated

Coupling between parts of the board (L1 to L2 in particular), temperature, coil and matching network, transmit pulses with a detuned coil, gate current under overload. The BAS70-04 model uses generic values.
