# TAV1-541NM+ preamplifier, 30 MHz

A two-stage low-noise preamplifier with an input impedance below 1 Ω for preamp decoupling, after:

> M. Zhang et al., "Design and Implementation of an Ultra-Low Input Impedance LNA for Low-Field MRI", ICET 2026, doi 10.1109/ICET69987.2026.11659228 (13.6 MHz, ATF-54143 + BFR193)

The paper's first transistor is obsolete and its second is at last-time-buy. Both are replaced by the Mini-Circuits **TAV1-541NM+**, an active E-pHEMT with a non-magnetic lead frame. The input network is redesigned for 30 MHz.

**Status (2026-12-14):**
- The schematic is drawn, ERC-clean and checked against the pin table. The PCB is placed and routed (37 × 17 mm, 4 layers, all parts on top), DRC-clean and in step with the schematic: see *Layout*. Check the MCX footprint before ordering boards.
- The circuit is simulated with a transistor model fitted for this repo (no vendor model was found). Nothing has been built or measured.
- The transistor is active, but no small-quantity price was found: see *Sourcing*.

| At 30 MHz | This design, simulated | Paper, simulated | Paper, measured |
|---|---|---|---|
| Input impedance | 0.76 + 0.10j Ω | 0.14 − 0.10j Ω | 0.87 − 0.08j Ω |
| Gain S21 | 31.0 dB | 32.7 dB | 32.2 dB |
| Noise figure, 50 Ω source | 0.48–0.52 dB | 0.36 dB | 0.69 dB |
| S22 | −39 dB | −32 dB | −32 dB |
| Input P1dB | about −27 dBm | | −33 dBm |
| Supply | 4.75 V, 36 mA (26–43 mA over the threshold range) | 5 V | 5 V |

The paper's columns are at 13.6 MHz. Our simulation includes the loss of L1; the paper's simulated 0.14 Ω matches a lossless inductor (see [sim/preamp](sim/preamp/README.md)). Expect a built board to be noisier than simulated.

## Circuit

![Signal path and bias](figures/tav541_preamp.svg)

*Source: `figures/tav541_preamp.sch`. `kicad/tav541_30mhz.kicad_sch` is the reference.*

| Block | Parts | Function |
|---|---|---|
| Input match | C1 (trimmer 8–40 pF) ∥ C2 ∥ C3 (39 pF each), L1 246 nH | Series resonance at 30 MHz with about 105 pF. RF_IN sees only the losses |
| Clamps | D1 at RF_IN, D2 across L1 (BAS70-04, wired anti-parallel) | Limit the gate voltage during transmit |
| Stage 1 | Q1, R3 22 Ω, R4 100 Ω (R5 not fitted) | 20 mA, V_DS 2.2 V |
| Stage 2 | Q2, R6 22 Ω, R10 137 Ω, feedback R11 220 Ω + C7 | 16 mA, V_DS 2.4 V |
| Bias | R1/R2 + C4 and R9/R8 + C6, R7 | Each gate voltage is 1/7.2 of its own drain node |
| Output | R12 33 Ω, C8; L2 3.3 µH | 50 Ω output; DC comes in on the output coax through L2 |
| Connectors | J1, J2: MCX jacks, or coax soldered to the same through-hole pads. J3: optional 2.54 mm DC header, or wires | J2 carries RF out and DC in; J3 is the alternative DC input |
| Supply | R15 (solder jumper) or U1, R13, R14, C12 | `VIN` to `VDD`: see *Supply options* |

### Changes from the paper

| Paper | Here | Reason |
|---|---|---|
| ATF-54143, BFR193 | TAV1-541NM+ twice | Obsolete / last-time-buy; the TAV1 is stated non-magnetic |
| 405 nH, 330 pF | 246 nH, about 105 pF | 30 MHz. A higher reactance than the paper's (46 Ω against 35 Ω) gives more voltage at the gate, so less noise |
| Gate biased through 10 kΩ | Biased through the cold end of L1 | A 10 kΩ resistor at the gate would add about 0.2 Ω to the input impedance, and noise (calculated) |
| Fixed gate divider from the supply | Divider from the drain node | The threshold ranges from 0.18 to 0.38 V. Q1 stays within 14–24 mA over that range |
| Attenuators between stages and at the output | Feedback around Q2, series R12 | Sets the gain and the 50 Ω output |
| Diodes at RF_IN only | D1 and D2 | Together they keep V_GD within its limit to +26 dBm, against less than +20 dBm for D1 alone and less than +23 dBm for D2 alone |

### Supply current

The target is 50 mA at most, preferably 30–40 mA. Simulated at 4.75 V:

| | As drawn | Higher-current option |
|---|---|---|
| R5, R10 | not fitted, 137 Ω | 100 Ω, 100 Ω |
| Supply current, typical | 36 mA | 53 mA |
| Lowest threshold (datasheet) | 43 mA | 63 mA |
| Lowest threshold and beta +30 % | 45 mA | 67 mA |
| Re Zin | 0.76 Ω | 0.77 Ω |
| Gain | 31.0 dB | 31.1 dB |
| NF | 0.52 dB | 0.49 dB |
| Input P1dB | −27 dBm | −26 dBm |

- The larger drain load makes up for the lower transconductance, and Zin is mostly the loss of L1. So the lower current costs little.
- With R10 = 220 Ω the current drops to 31 mA, but input P1dB falls to about −30 dBm.
- The regulator option adds about 6 mA in R13 and R14 (calculated): about 41 mA in total. With the lowest threshold and the highest VDD that becomes about 51 mA.

### Supply options

`VIN` is the DC input, `VDD` the rail of the two stages.

| | +4.75 V in (default, as on the sheet and BOM) | +8 to +12 V in |
|---|---|---|
| R15 (solder jumper, open as made) | **bridge with solder** | **leave open** |
| U1 LM317LCPK, R13 220 Ω, R14 576 Ω, C12 220 nF | not fitted | fit all four |
| VDD | VIN less about 0.1 V in L2 | 1.25 V × (1 + R14/R13) + 50 µA × R14 = 4.55 V nominal |
| Power-up | ramp in 10 µs or more, do not hot-plug | C12 ramps VDD: time constant about 0.13 ms |

**Never bridge R15 on a board that gets more than 4.75 V:** the transistors' limit is 5 V.

**Coax or header, not both.** When DC comes in on J3, leave L2 out. Otherwise L2 puts the same DC on the output coax, and on whatever is connected to it. Without L2 the header voltage reaches VDD undiminished; about 4.6 V there matches 4.75 V on the coax. J3 pin 1 is +, pin 2 is ground. There is no reverse-polarity protection.

**Regulator:** the LM317LCPK ($0.64) is shared with `tl5500_13c_3t`.
- **It is not stated to be non-magnetic.** TI lists a tin lead finish for the SOT-89 package, so there is no nickel layer, but not the lead-frame alloy. Test it with a magnet.
- **Output, worst case** (reference and 1 % resistors, calculated): 4.28–4.83 V, so it stays below the 5 V limit. Over that range the simulated gain is 30.3–31.3 dB, NF 0.55–0.51 dB, Zin 0.75–0.76 Ω (real).
- **Power-up:** with VDD rising to 4.83 V at that time constant, Q1's drain peaks at 3.3 V (simulated with an ideal ramp, not with a model of the LM317L). Check VDD for overshoot on the first board.
- It needs 2.5 V across it, hence 8 V minimum in. Heat: about 0.22 W at 10 V in, roughly 12 °C rise at 51.5 °C/W; 0.31 W and 16 °C at 12 V.
- C11 sits on `VIN` next to L2 and U1: it bypasses the cold end of L2 in both builds.

### Choosing L1: impedance against noise

All options use the same footprint. Simulated, 1/f estimate included:

| L1 | Series C | How to build it | Re Zin | NF | Gain |
|---|---|---|---|---|---|
| 206 nH (132-13SM) | 127 pF | needs a larger C2 or C3 | 0.62 Ω | 0.70 dB | 29.3 dB |
| **246 nH (132-15SM), as drawn** | 105 pF | C2 = C3 = 39 pF | 0.76 Ω | 0.52 dB | 31.0 dB |
| 307 nH (132-16SM) | 82 pF | C3 = 22 pF | 1.01 Ω | 0.39 dB | 33.0 dB |
| 380 nH (132-17SM) | 64 pF | omit C3 | 1.37 Ω | 0.31 dB | 35.0 dB |

With a lossless match to 50 Ω, the resistance blocking the coil current is (50 Ω / Re Zin) times the coil resistance: 66 times for 246 nH (about 36 dB of decoupling), 36 times for 380 nH (about 31 dB). This is calculated; losses in the coil's matching network reduce it.

## Layout

![Top copper](figures/board_layout.png)

![Assembly](figures/board_assembly.png)

*Drawn by `kicad/gen_layout.py`. Most parts have no room for a silkscreen reference: use the assembly drawing (the F.Fab layer). It also shows the parts that are not fitted: R5, J3, U1, R13, R14, C12.*

| Layer | Use |
|---|---|
| F.Cu | All parts, RF tracks, ground pour |
| In1 | Ground, unbroken except under L1 |
| In2 | VDD and VIN areas, BIAS1 track, ground |
| B.Cu | Ground only, so the board can lie flat on a shield |

**Order with this stackup:** 1.6 mm, 1 oz copper, outer prepreg 0.21 mm (7628). The prepreg thickness sets the source inductance: with another one, change `SRC_L` in `gen_layout.py`.

- **Source leads:** each source pad goes through a 0.3 mm wide, 1.5 mm long track to its own via. The ground pour is kept off it.
- **L1:** no copper under the coil on any layer. Ground there would lower its Q, and FR4 under its hot pad adds loss. The opening runs to the board edge, so there is no closed copper ring around it.
- **GATE1 is 1 mm wide on purpose.** It sits at about 46 Ω, so wider copper gains less in resistance than it loses in the FR4 below. RF_IN is below 1 Ω, so there wide copper is better.
- **Input loop:** C4 grounds the cold end of L1 next to the ground posts of J1. Input and output are at opposite ends, and L2 is at right angles to L1.
- There are no mounting holes: the connectors or cables hold the board.

**Effect of the board** (parasitics calculated, then simulated): Zin 0.85 Ω instead of 0.76 Ω, gain 31.2 dB, NF 0.51 dB, trimmer about 3.5 pF lower. With the vendor's S-parameters, μ stays above 1 from 100 MHz to 20 GHz for source leads of 0.2–0.5 nH.

## Limits to respect

- **Supply without the regulator: 4.75 V, ramped in 10 µs or more. Do not hot-plug.** At power-up Q1 is off and sees the whole supply plus overshoot, and its limit is 5 V. Simulated peaks: 4.65 V with a 10 µs ramp, 5.01 V with 1 µs. 5 V is only safe with a ramp of 100 µs or more. This supply is *not* the +5 V / +10 V of `tl5500_13c_3t`.
- **R3 and R6 prevent oscillation.** Without them, the vendor's S-parameters show potential instability up to about 1.7–2.5 GHz.
- **Source pads to ground: 0.2–0.5 nH** (both pads of a transistor in parallel). Outside that range the stability margin disappears again. The board has 0.26 nH (calculated), set by the length of the source tracks. **Do not put vias in the source pads or let the ground pour touch them:** with the ground plane 0.21 mm below, that gives less than 0.1 nH.
- **Transmit:** above about +26 dBm at the input, V_GD exceeds its 5 V limit. Forward V_GS already peaks at 0.76 V at +10 dBm, against a 0.7 V rating, and the model does not predict gate current (limit 2 mA). Detune the coil during transmit; do not rely on the clamps.
- **30 MHz is below the transistor's specified 45–6000 MHz.** The vendor's S-parameters do cover 10 MHz upwards. Noise at 30 MHz is not published.

## Sourcing (2026-12-13, connectors and regulator 2026-12-14)

Prices are in `BOM.csv` (DigiKey qty-1, from page summaries: re-check before ordering). The fitted parts with a price total $15.92. Twelve lines have no price, including the MCX jacks, and two of those lines are for options that are not fitted.

| Status | Parts |
|---|---|
| **Blocker** | **TAV1-541NM+**: active, but not stocked at DigiKey (reel of 500 at $2.73 each, 18 weeks). The datasheet lists reels from 20 pieces: ask Mini-Circuits. SAV-541+ is electrically similar but has another package and no non-magnetic statement, so use it only for bench tests away from the magnet |
| Quote needed | Coilcraft 132-15SMGLD and 1008CS-332XJLC (`L` termination only). IMS RC3-0603 resistors (22, 33, 100, 137, 220 Ω, 6.2 kΩ; 576 Ω for the regulator): no non-magnetic part of these values is stocked at DigiKey. Samtec ASP-142798-01 (J3, optional; whether it can be cut to two pins is not confirmed) |
| Check with a magnet | BAS70-04-7-F (only 3 in stock), JZ400 trimmer, ASP-142798-01, LM317LCPK (optional): the makers do not state they are non-magnetic |
| Check price and drawing | Amphenol 919-NM109J-51P (J1, J2): stated non-magnetic by the maker, active at DigiKey, 12 weeks; current price and stock not found. **Check the footprint before ordering boards:** `MCX_Jack_Vertical_THT_5.08mm` uses the holes of Samtec's MCX-J-P-X-ST-TH1 drawing, because Amphenol's could not be downloaded |
| OK | Knowles Syfer capacitors, Susumu NRG 1 kΩ |

| Replaced part | Status at DigiKey |
|---|---|
| ATF-54143-TR1G (Broadcom) | Obsolete |
| BFR193E6327HTSA1 (Infineon) | Last time buy |

**Datasheets:** TAV1-541NM+ REV. A (ECO-019401), S2P set of 2023-09-27, land pattern PL-758; Coilcraft Doc 185 (12/01/21) and 101 (08/05/22); TI LM317L SLCS144G. The footprint `MiniCircuits_TE2769` is drawn from the datasheet's land pattern (p. 7). The package's centre paddle has no land there, so keep vias and bare copper out from under it.

## Checks

```bash
python3 .claude/skills/kicad-board/check_design.py --design tav541_30mhz   # ERC, expected_pins.py, sourcing fields
python3 .claude/skills/kicad-board/bom.py --design tav541_30mhz --check
python3 tav541_30mhz/sim/preamp/run_checks.py                              # every simulated number above
```

- **Checked by script:** ERC, pin-to-net table (72 checks, also on the board's pads), sourcing fields, DRC, board against schematic.
- **Simulated:** everything in the results and L1 tables, bias spread, supply options, overload, power-up, stability.
- **Simulated, but not in `run_checks.py`:** the R10 = 220 Ω variant, and P1dB and the 67 mA case of the higher-current option (2026-12-14).
- **Calculated:** board parasitics (formulas, not a field solver), decoupling ratio, effect of a gate resistor, regulator tolerance, current and heat.
- **Measured:** nothing.

## Next

1. Ask Mini-Circuits for a small quantity of TAV1-541NM+, and Coilcraft and IMS for quotes.
2. Check the MCX footprint against Amphenol's drawing, then order boards: the stackup under *Layout*, silver or bare-copper finish, no ENIG.
3. On the first board: bias currents, S-parameters to 3 GHz (oscillation), then noise figure at 30 MHz. The 1/f noise of the transistor is the least certain number here.
