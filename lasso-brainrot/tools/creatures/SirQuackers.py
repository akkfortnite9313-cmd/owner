"""SirQuackers - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "SirQuackers"


def build(stage=1):
    m = Model()
    w, o, o2 = "#fbfbfb", "#ff9a1f", "#e07d10"
    m.E((3.0, 2.6, 3.4), (0, 1.75, 0.3), w, paint=True)
    m.E((2.3, 2.2, 2.2), (0, 3.55, -0.65), w, paint=True)
    m.E((1.35, 0.38, 1.15), (0, 3.18, -1.85), o)
    m.E((1.1, 0.28, 0.9), (0, 2.97, -1.72), o2)
    m.eyes(3.8, -1.58, 0.5, 0.72, iris="#1f6fe0")
    m.blush(3.3, -1.42, 0.86, 0.42)
    m.sym(lambda sd: m.E((0.5, 1.6, 2.2), (sd * 1.52, 1.85, 0.45), w, (0, 0, sd * 12), paint=True))
    m.E((1.2, 0.6, 1.0), (0, 2.45, 2.0), w, (-35, 0, 0), paint=True)
    m.sym(lambda sd: m.C(0.7, 0.22, (sd * 0.6, 0.5, 0.3), o))
    m.sym(lambda sd: m.E((0.85, 0.16, 1.05), (sd * 0.6, 0.1, 0.0), o))
    party_cone(m, 0.15, 4.55, -0.65, 0.95)
    m.sym(lambda sd: m.E((0.6, 0.42, 0.25), (sd * 0.33, 2.62, -1.38), "#e63946", (0, 0, sd * 12)))
    m.E(0.26, (0, 2.62, -1.45), "#b81d2b")
    if stage == 2:
        mega_placeholder(m)
    return m
