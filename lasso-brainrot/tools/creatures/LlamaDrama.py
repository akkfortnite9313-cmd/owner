"""LlamaDrama - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "LlamaDrama"


def build(stage=1):
    m = Model()
    c, fl, sn = "#f6e7cb", "#fffaf0", "#e7cfa6"
    m.E((2.6, 2.0, 3.4), (0, 2.65, 0.6), c, paint=True)
    rnd = random.Random(4)
    for _ in range(9):
        m.E(rnd.uniform(0.9, 1.3), (rnd.uniform(-1.0, 1.0), rnd.uniform(2.6, 3.4), rnd.uniform(-0.6, 1.9)), fl, paint=True)
    for x in (-0.7, 0.7):
        for z in (-0.4, 1.6):
            m.E((0.62, 1.9, 0.62), (x, 1.1, z), c, paint=True)
            m.E((0.62, 0.36, 0.72), (x, 0.18, z - 0.05), "#6b5040")
    m.C(1.9, 1.0, (0, 3.95, -0.85), c, r=(-12, 0, 90), paint=True)
    for i in range(5):
        a = i * math.tau / 5
        m.E(0.75, (math.cos(a) * 0.45, 3.5, -0.85 + math.sin(a) * 0.45), fl, paint=True)
    m.E((1.65, 1.55, 1.95), (0, 5.15, -1.2), c, paint=True)
    m.E((1.05, 0.85, 0.95), (0, 4.78, -2.02), sn)
    m.sym(lambda sd: m.E((0.12, 0.18, 0.08), (sd * 0.2, 4.9, -2.48), "#6b4a3a"))
    m.smile(0, 4.55, -2.47, 0.45, color="#5a3a2a")
    m.sym(lambda sd: m.E((0.38, 0.95, 0.35), (sd * 0.5, 6.05, -1.0), c, (0, 0, -sd * 12), paint=True))
    m.sym(lambda sd: m.E((0.2, 0.6, 0.2), (sd * 0.5, 6.05, -1.12), "#ffb7c5", (0, 0, -sd * 12)))
    for (x, y) in ((-0.3, 5.9), (0.1, 6.0), (0.35, 5.85), (0, 5.75)):
        m.E(0.5, (x, y, -1.4), fl, paint=True)
    sunglasses(m, 5.3, -2.05, 0.4, 0.62, lens="#ff3d8b", frame="#ffffff")
    m.B((2.75, 0.2, 2.0), (0, 3.68, 0.65), "#e63946")
    for i, col in enumerate(("#ffd23f", "#2ec4b6", "#ffd23f")):
        m.B((2.8, 0.22, 0.25), (0, 3.7, 0.0 + i * 0.6), col)
    for sd in (-1, 1):
        for i in range(4):
            m.E(0.22, (sd * 1.42, 3.5, -0.1 + i * 0.5), "#ff9f1c")
    if stage == 2:
        mega_placeholder(m)
    return m
