#!/usr/bin/env python3
"""Second opinion on stability: nodal analysis of the same circuit with the vendor's measured S-parameters in both transistor positions.

    <python with numpy> s2p_cascade.py <TAV1-541NM+_Plus25DegC_Voltage3V.s2p>

The file comes from https://www.minicircuits.com/pages/s-params/TAV1-541NM+_S2P.zip (not committed). It is measured at 3 V, 60 mA, so
the transistors have more gain here than in the circuit. Values are typed in: keep them in step with preamp.kicad_sch.
Below 100 MHz the S11 of the file is above 0 dB (measurement error), so mu is judged from 100 MHz up; run_checks.py covers the rest.
"""
import sys
import numpy as np

NODES = "in g1 b1 q1 d1 g2 d2 o vdd s1 s2 b2 h2 p1 p2".split()          # p1, p2: gate pads of Q1 and Q2, behind their tracks


def read(fn):
    v = np.array([[float(x) for x in l.split()] for l in open(fn) if l.strip() and l[0] not in "!#"])
    c = lambda i: 10 ** (v[:, i] / 20) * np.exp(1j * np.radians(v[:, i + 1]))
    return v[:, 0], np.moveaxis(np.array([[c(1), c(5)], [c(3), c(7)]]), 2, 0)


def solve(f, Sd, R3, R6, lgnd, board=False):
    ix = {n: i for i, n in enumerate(NODES)}; I = np.eye(2); out = []
    for ff, Sx in zip(f, Sd):
        s = 2j * np.pi * ff; Y = np.zeros((len(NODES),) * 2, complex)

        def el(a, b, y):
            Y[ix[a], ix[a]] += y
            if b:
                Y[ix[b], ix[b]] += y; Y[ix[a], ix[b]] -= y; Y[ix[b], ix[a]] -= y
        Yd = (I - Sx) @ np.linalg.inv(I + Sx) / 50
        M = np.zeros((3, 3), complex); M[:2, :2] = Yd; M[2, :2] = -Yd.sum(0); M[:2, 2] = -Yd.sum(1); M[2, 2] = Yd.sum()
        for nodes in (("p1", "q1", "s1"), ("p2", "d2", "s2")):
            k = [ix[n] for n in nodes]; Y[np.ix_(k, k)] += M
        ser = lambda L, C, R: 1 / (s * L + 1 / (s * C) + R)                       # series R-L-C branch
        byp = ser(.8e-9, 220e-9, .03)
        lead = (lambda a, b, L: el(a, b, 1 / (s * L + 1e-3)))
        lead("g1", "p1", .7e-9 if board else 1e-12); lead("h2", "p2", .4e-9 if board else 1e-12)
        x_in, x_l1, x_fb = (.8e-9, 1.7e-9, 2.5e-9) if board else (0, 0, 0)         # tracks of the routed board, as LAYOUT in run_checks.py
        if board:
            for n, c in (("in", 3.4), ("g1", 2.2), ("d1", .8), ("g2", .5), ("d2", 1.1), ("o", 1.4)):
                el(n, None, s * c * 1e-12 * (1 - .02j))
        for x in ("s1", "s2"):
            el(x, None, 1 / (s * lgnd + 1e-3))
        el("in", "g1", ser(1e-9 + x_in, 105.5e-12, .1))                                  # C1-C3
        el("g1", "b1", 1 / (s * (246e-9 + x_l1) + .5 * (ff / 30e6) ** .5) + s * 4.2e-12)     # L1 with D2
        el("b1", None, byp + 1e-3); el("q1", "d1", 1 / R3); el("d1", "b1", 1 / 6200); el("d1", "vdd", 1 / (100 + s * .5e-9))
        el("d1", "g2", ser(.5e-9, 1e-9, .1)); el("g2", "h2", 1 / R6); el("g2", "b2", 1e-3); el("b2", None, byp + 1e-3)
        el("d2", "b2", 1 / 6200); el("d2", "vdd", 1 / 137); el("d2", "g2", ser(1e-9 + x_fb, 1e-9, 220)); el("d2", "o", ser(.5e-9, 1e-9, 33))
        el("o", "vdd", 1 / (s * 3.3e-6 + 3.4) + s * .63e-12); el("vdd", None, 3 * byp)
        k = [ix["in"], ix["o"]]; Z = np.linalg.inv(Y)[np.ix_(k, k)]
        out.append((Z - 50 * I) @ np.linalg.inv(Z + 50 * I))
    return np.array(out)


f, Sd = read(sys.argv[1])
i30 = np.argmin(abs(f - 30e6)); hi = f >= 100e6
for R3, R6, board in ((1e-3, 1e-3, 0), (22, 1e-3, 0), (22, 22, 0), (22, 22, 1)):
    for l in (.1, .2, .26, .3, .4, .5, .7):
        S = solve(f, Sd, R3, R6, l * 1e-9, board); a, b, c, d = S[:, 0, 0], S[:, 0, 1], S[:, 1, 0], S[:, 1, 1]; de = a * d - b * c
        mu = np.minimum((1 - abs(a) ** 2) / (abs(d - de * a.conj()) + abs(b * c)), (1 - abs(d) ** 2) / (abs(a - de * d.conj()) + abs(b * c)))
        z = 50 * (1 + a[i30]) / (1 - a[i30]); m = np.argmin(np.where(hi, mu, 9)); bad = f[hi & (mu < 1)] / 1e6
        print(f"{'routed board' if board else 'ideal tracks'} R3 {R3:4.0f} R6 {R6:4.0f} ohm, source lead {l:.2f} nH | 30 MHz: Zin {z:.2f} ohm, S21 {20 * np.log10(abs(c[i30])):.1f} dB | "
              f"min mu {mu[m]:.3f} at {f[m] / 1e6:.0f} MHz" + (f", below 1 in {bad.min():.0f}-{bad.max():.0f} MHz" if len(bad) else ""))
