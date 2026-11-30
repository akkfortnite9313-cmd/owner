"""Bonkfather - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Bonkfather"


def build(stage=1):
    m = Model()
    k, suit, shirt = "#1d1d22", "#2c2c33", "#f5f5f5"
    m.E((3.8, 3.6, 3.6), (0, 2.15, 0), k, paint=True)
    m.E((1.5, 1.9, 0.5), (0, 1.75, -1.6), shirt)
    m.sym(lambda sd: m.B((0.5, 1.7, 0.14), (sd * 0.58, 1.85, -1.68), suit, (0, sd * 10, sd * 20)))
    m.B((0.32, 1.25, 0.12), (0, 1.55, -1.86), "#c1121f")
    m.E((0.36, 0.3, 0.2), (0, 2.25, -1.86), "#a00d1a")
    m.E(0.4, (0.98, 2.45, -1.52), "#e63946")
    m.E((0.35, 0.1, 0.2), (0.8, 2.25, -1.55), "#4caf50", (0, 0, 30))
    sunglasses(m, 2.85, -1.72, 0.7, 0.95)
    m.brows(3.45, -1.62, 0.7, 0.75, 14)
    for sd in (-1, 1):
        m.E((0.85, 0.32, 0.3), (sd * 0.42, 2.25, -1.78), "#3b2a1e", (0, 0, -sd * 12))
        m.E(0.26, (sd * 0.85, 2.38, -1.72), "#3b2a1e")
    m.smile(0, 2.0, -1.82, 0.5, color="#000000")
    m.C(0.16, 3.3, (0, 4.0, 0), "#2a2a30")
    m.E((2.15, 1.35, 2.15), (0, 4.55, 0), "#2a2a30")
    m.C(0.3, 2.2, (0, 4.2, 0), "#c1121f")
    m.B((0.9, 0.08, 0.6), (0, 5.22, 0), "#222228")
    for sd in (-1, 1):
        m.E((0.8, 1.15, 0.8), (sd * 1.95, 1.95, -0.3), k, (0, 0, sd * 30), paint=True)
        m.E(0.7, (sd * 2.25, 1.35, -0.45), "#f2f2f2")
        m.C(0.12, 0.42, (sd * 2.25, 1.4, -0.82), GOLD, axis="z", m="Metal")
        m.E((1.0, 0.45, 1.4), (sd * 0.8, 0.22, -0.4), "#0d0d10", m="Foil")
    m.fx.append("sparkle")
    if stage == 2:
        mega_placeholder(m)
    return m
