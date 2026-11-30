"""WobblePug - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "WobblePug"


def build(stage=1):
    m = Model()
    f, mask, wr = "#e6c391", "#4a3326", "#c09a66"
    m.E((2.4, 2.0, 3.2), (0, 1.85, 0.6), f, paint=True)
    for x in (-0.7, 0.7):
        for z in (-0.4, 1.5):
            m.E((0.68, 1.3, 0.68), (x, 0.72, z), f, paint=True)
            m.E((0.72, 0.42, 0.85), (x, 0.2, z - 0.1), "#f3dcb6")
    m.E((2.7, 2.35, 2.3), (0, 3.25, -1.15), f, paint=True)
    m.E((1.8, 1.35, 0.9), (0, 2.88, -1.98), mask)
    m.sym(lambda sd: m.B((0.8, 0.08, 0.1), (sd * 0.35, 3.95, -2.2), wr, (0, 0, sd * 10)))
    m.sym(lambda sd: m.E((0.85, 1.05, 0.32), (sd * 1.3, 3.55, -1.25), mask, (0, 0, sd * 35)))
    m.eyes(3.38, -2.1, 0.65, 0.9, iris="#5a3214")
    m.E((0.6, 0.38, 0.3), (0, 3.06, -2.45), BLACK)
    m.E((0.45, 0.6, 0.15), (0.12, 2.45, -2.38), TONGUE)
    m.smile(0, 2.75, -2.43, 0.75, color="#22140e")
    for (x, y, z) in ((0, 2.85, 2.15), (0.25, 3.25, 1.95), (0.05, 3.5, 1.6)):
        m.E(0.55, (x, y, z), f, paint=True)
    m.C(0.32, 2.0, (0, 2.3, -1.05), "#e63946", r=(20, 0, 90))
    m.E(0.38, (0, 2.0, -2.0), GOLD, m="Metal")
    propeller_beanie(m, 0, 4.2, -1.15, 1.8)
    if stage == 2:
        mega_placeholder(m)
    return m
