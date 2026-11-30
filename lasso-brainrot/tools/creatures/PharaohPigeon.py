"""PharaohPigeon - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PharaohPigeon"


def build(stage=1):
    m = Model()
    g, br, teal, purp, blue = "#8e93a6", "#aab0c2", "#35b6a6", "#8a5ad8", "#2b4fc4"
    m.E((2.8, 2.6, 3.2), (0, 1.95, 0.3), g, paint=True)
    m.E((2.2, 2.0, 1.0), (0, 2.25, -1.08), br, paint=True)
    m.E((2.0, 1.2, 1.8), (0, 3.15, -0.5), teal)
    m.E((1.8, 0.8, 1.6), (0, 3.45, -0.5), purp)
    m.E((1.9, 1.8, 1.9), (0, 4.15, -0.8), g, paint=True)
    m.E((0.52, 0.36, 0.85), (0, 3.95, -1.85), "#3a3a42")
    m.E((0.32, 0.2, 0.3), (0, 4.12, -1.6), "#f0f0f0")
    m.eyes(4.25, -1.58, 0.46, 0.62, iris="#ff7b00")
    m.sym(lambda sd: m.B((0.55, 0.07, 0.08), (sd * 0.72, 4.0, -1.62), BLACK, (0, 0, -sd * 15)))
    # nemes headdress (smooth)
    hc, hr = (0, 4.15, -0.8), (1.9, 1.8, 1.9)
    m.E((2.1, 1.25, 2.15), (0, 4.55, -0.62), GOLD, m="Metal")
    for i, yy in enumerate((4.3, 4.55, 4.8)):
        k = math.sqrt(max(0.05, 1 - ((yy - 4.55) / 0.63) ** 2))
        m.E((2.1 * k + 0.04, 0.12, 2.15 * k + 0.04), (0, yy, -0.62), blue)
    m.E((1.5, 1.6, 0.6), (0, 3.6, 0.1), GOLD, m="Metal")
    for yy in (3.2, 3.55, 3.9):
        m.E((1.52, 0.13, 0.62), (0, yy, 0.1), blue)
    for sd in (-1, 1):
        m.E((0.28, 1.3, 0.75), (sd * 0.98, 3.65, -0.95), GOLD, (0, 0, -sd * 6), m="Metal")
        for yy in (3.3, 3.62, 3.94):
            m.E((0.3, 0.11, 0.77), (sd * 0.98, yy, -0.95), blue, (0, 0, -sd * 6))
    m.E((0.3, 0.45, 0.25), (0, 5.05, -1.72), GOLD, m="Metal")
    m.E(0.16, (0, 5.2, -1.86), "#e63946", m="Neon")
    m.E((2.1, 0.32, 2.0), (0, 3.0, -0.5), GOLD, m="Metal")
    m.E((2.2, 0.18, 2.1), (0, 2.82, -0.5), blue)
    m.sym(lambda sd: m.E((0.45, 1.6, 2.4), (sd * 1.45, 2.05, 0.4), g, (0, 0, sd * 10), paint=True))
    m.sym(lambda sd: m.E((0.4, 0.8, 1.0), (sd * 1.5, 1.6, 1.35), "#5a5e6e", (0, 0, sd * 10)))
    m.E((1.2, 0.3, 1.4), (0, 1.85, 2.0), "#5a5e6e", (-20, 0, 0))
    m.sym(lambda sd: m.C(0.7, 0.2, (sd * 0.55, 0.45, 0.3), "#e88a9a"))
    m.sym(lambda sd: m.E((0.7, 0.14, 0.9), (sd * 0.55, 0.08, 0.05), "#e88a9a"))
    m.fx.append("sparkle")
    if stage == 2:
        mega_placeholder(m)
    return m
