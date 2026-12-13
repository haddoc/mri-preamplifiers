# TAV1-541NM+ preamplifier, 30 MHz

A two-stage low-noise preamplifier with an input impedance below 1 Ω for preamp decoupling, after:

> M. Zhang et al., "Design and Implementation of an Ultra-Low Input Impedance LNA for Low-Field MRI", ICET 2026, doi 10.1109/ICET69987.2026.11659228 (13.6 MHz, ATF-54143 + BFR193)

The paper's first transistor is obsolete and its second is at last-time-buy. Both are replaced by the Mini-Circuits **TAV1-541NM+**, an active E-pHEMT with a non-magnetic lead frame. The input network is redesigned for 30 MHz.

**Status (2026-12-13):**
- The schematic is drawn, ERC-clean and checked against the pin table. There is no PCB layout.
- The circuit is simulated with a transistor model fitted for this repo (no vendor model was found). Nothing has been built or measured.
- The transistor is active, but no small-quantity price was found: see *Sourcing*.

| At 30 MHz | This design, simulated | Paper, simulated | Paper, measured |
|---|---|---|---|
| Input impedance | 0.77 + 0.27j Ω | 0.14 − 0.10j Ω | 0.87 − 0.08j Ω |
| Gain S21 | 31.1 dB | 32.7 dB | 32.2 dB |
| Noise figure, 50 Ω source | 0.44–0.49 dB | 0.36 dB | 0.69 dB |
| S22 | −33 dB | −32 dB | −32 dB |
| Input P1dB | about −26 dBm | | −33 dBm |
| Supply | 4.75 V, 53 mA | 5 V | 5 V |

The paper's columns are at 13.6 MHz. Our simulation includes the loss of L1; the paper's simulated 0.14 Ω matches a lossless inductor (see [sim/preamp](sim/preamp/README.md)). Expect a built board to be noisier than simulated.

## Circuit

![Signal path and bias](figures/tav541_preamp.svg)

*Source: `figures/tav541_preamp.sch`. `kicad/tav541_30mhz.kicad_sch` is the reference.*

| Block | Parts | Function |
|---|---|---|
| Input match | C1 (trimmer 8–40 pF) ∥ C2 ∥ C3 (39 pF each), L1 246 nH | Series resonance at 30 MHz with about 105 pF. RF_IN sees only the losses |
| Clamps | D1 at RF_IN, D2 across L1 (BAS70-04, wired anti-parallel) | Limit the gate voltage during transmit |
| Stage 1 | Q1, R3 22 Ω, R4 ∥ R5 50 Ω | 33 mA, V_DS 2.2 V |
| Stage 2 | Q2, R6 22 Ω, R10 100 Ω, feedback R11 220 Ω + C7 | 20 mA, V_DS 2.6 V |
| Bias | R1/R2 + C4 and R9/R8 + C6, R7 | Each gate voltage is 1/7.2 of its own drain node |
| Output | R12 33 Ω, C8; L2 3.3 µH | 50 Ω output; DC comes in on the output coax |

### Changes from the paper

| Paper | Here | Reason |
|---|---|---|
| ATF-54143, BFR193 | TAV1-541NM+ twice | Obsolete / last-time-buy; the TAV1 is stated non-magnetic |
| 405 nH, 330 pF | 246 nH, about 105 pF | 30 MHz. A higher reactance than the paper's (46 Ω against 35 Ω) gives more voltage at the gate, so less noise |
| Gate biased through 10 kΩ | Biased through the cold end of L1 | A 10 kΩ resistor at the gate would add about 0.2 Ω to the input impedance, and noise (calculated) |
| Fixed gate divider from the supply | Divider from the drain node | The threshold ranges from 0.18 to 0.38 V. Q1 stays within 23–39 mA over that range |
| Attenuators between stages and at the output | Feedback around Q2, series R12 | Sets the gain and the 50 Ω output |
| Diodes at RF_IN only | D1 and D2 | Together they keep V_GD within its limit to +23 dBm, against less than +20 dBm for either one alone |

### Choosing L1: impedance against noise

All options use the same footprint. Simulated, 1/f estimate included:

| L1 | Series C | How to build it | Re Zin | NF | Gain |
|---|---|---|---|---|---|
| 206 nH (132-13SM) | 127 pF | needs a larger C2 or C3 | 0.62 Ω | 0.65 dB | 29.4 dB |
| **246 nH (132-15SM), as drawn** | 105 pF | C2 = C3 = 39 pF | 0.77 Ω | 0.49 dB | 31.1 dB |
| 307 nH (132-16SM) | 82 pF | C3 = 22 pF | 1.02 Ω | 0.36 dB | 33.1 dB |
| 380 nH (132-17SM) | 64 pF | omit C3 | 1.40 Ω | 0.29 dB | 35.1 dB |

With a lossless match to 50 Ω, the resistance blocking the coil current is (50 Ω / Re Zin) times the coil resistance: 65 times for 246 nH (about 36 dB of decoupling), 36 times for 380 nH (about 31 dB). This is calculated; losses in the coil's matching network reduce it.

## Limits to respect

- **Supply: 4.75 V, ramped in 10 µs or more. Do not hot-plug.** At power-up Q1 is off and sees the whole supply plus overshoot, and its limit is 5 V. Simulated peaks: 4.88 V with a 10 µs ramp, 5.24 V with 1 µs. 5 V is only safe with a ramp of 100 µs or more. This supply is *not* the +5 V / +10 V of `tl5500_13c_3t`.
- **R3 and R6 prevent oscillation.** Without them, the vendor's S-parameters show potential instability up to about 1.5–2 GHz.
- **Source pads to ground: 0.2–0.5 nH.** Outside that range the stability margin disappears again. Put vias in or at both source pads, over a ground plane close below, and check the inductance at layout.
- **Transmit:** above about +23 dBm at the input, V_GD exceeds its 5 V limit. Forward V_GS already peaks at 0.77 V at +10 dBm, against a 0.7 V rating, and the model does not predict gate current (limit 2 mA). Detune the coil during transmit; do not rely on the clamps.
- **30 MHz is below the transistor's specified 45–6000 MHz.** The vendor's S-parameters do cover 10 MHz upwards. Noise at 30 MHz is not published.

## Sourcing (2026-12-13)

Prices are in `BOM.csv` (DigiKey qty-1, from page summaries: re-check before ordering). The six priced lines total $15.92; nine lines have no price.

| Status | Parts |
|---|---|
| **Blocker** | **TAV1-541NM+**: active, but not stocked at DigiKey (reel of 500 at $2.73 each, 18 weeks). The datasheet lists reels from 20 pieces: ask Mini-Circuits. SAV-541+ is electrically similar but has another package and no non-magnetic statement, so use it only for bench tests away from the magnet |
| Quote needed | Coilcraft 132-15SMGLD and 1008CS-332XJLC (`L` termination only). IMS RC3-0603 resistors (22, 33, 100, 220 Ω, 6.2 kΩ): no non-magnetic part of these values is stocked at DigiKey. Samtec ASP-142798-01 |
| Check with a magnet | BAS70-04-7-F (only 3 in stock), JZ400 trimmer, ASP-142798-01: the makers do not state they are non-magnetic |
| OK | Knowles Syfer capacitors, Susumu NRG 1 kΩ |

| Replaced part | Status at DigiKey |
|---|---|
| ATF-54143-TR1G (Broadcom) | Obsolete |
| BFR193E6327HTSA1 (Infineon) | Last time buy |

**Datasheets:** TAV1-541NM+ REV. A (ECO-019401), S2P set of 2023-09-27, land pattern PL-758; Coilcraft Doc 185 (12/01/21) and 101 (08/05/22). The footprint `MiniCircuits_TE2769` is drawn from the datasheet's land pattern (p. 7). The package's centre paddle has no land there, so keep vias and bare copper out from under it.

## Checks

```bash
python3 .claude/skills/kicad-board/check_design.py --design tav541_30mhz   # ERC, expected_pins.py, sourcing fields
python3 .claude/skills/kicad-board/bom.py --design tav541_30mhz --check
python3 tav541_30mhz/sim/preamp/run_checks.py                              # every simulated number above
```

- **Checked by script:** ERC, pin-to-net table (68 checks), sourcing fields.
- **Simulated:** everything in the results and L1 tables, bias spread, overload, power-up, stability.
- **Calculated:** decoupling ratio, effect of a gate resistor.
- **Measured:** nothing.

## Next

1. Ask Mini-Circuits for a small quantity of TAV1-541NM+, and Coilcraft and IMS for quotes.
2. Lay out the PCB (silver or bare-copper finish, no ENIG) and extract the source inductance.
3. On the first board: bias currents, S-parameters to 3 GHz (oscillation), then noise figure at 30 MHz. The 1/f noise of the transistor is the least certain number here.
