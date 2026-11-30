"""CosmicCapybara - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "CosmicCapybara"


def build(stage=1):
    m = Model()
    b, face, star = "#2a2f6b", "#3d4590", "#bff4ff"
    m.E((3.0, 2.6, 4.2), (0, 2.1, 0.35), b, paint=True)
    m.E((2.4, 2.2, 2.6), (0, 3.05, -1.9), b, paint=True)
    m.E((2.2, 1.6, 1.4), (0, 2.65, -2.95), face, paint=True)
    m.E((1.2, 0.5, 0.5), (0, 3.15, -3.55), "#1b1f45")
    m.sym(lambda sd: m.E((0.16, 0.22, 0.1), (sd * 0.3, 3.05, -3.78), "#0d0f25"))
    m.smile(0, 2.35, -3.62, 0.5, color="#11132e")
    m.sym(lambda sd: m.E((0.55, 0.5, 0.32), (sd * 0.85, 4.05, -1.55), b, paint=True))
    m.sym(lambda sd: m.E((0.3, 0.28, 0.15), (sd * 0.85, 4.05, -1.7), "#8b7bff"))
    m.eyes(3.4, -2.9, 0.72, 0.68, iris="#9ef0ff", lid=b)
    m.blush(2.75, -3.2, 0.95, 0.4)
    for x in (-0.9, 0.9):
        for z in (-1.0, 1.6):
            m.E((0.85, 1.2, 0.9), (x, 0.65, z), b, paint=True)
            m.E((0.8, 0.35, 0.95), (x, 0.17, z - 0.1), face, paint=True)
    rnd = random.Random(12)
    for _ in range(18):
        a = rnd.uniform(0.15, math.pi - 0.15)
        t = rnd.uniform(-0.9, 0.9)
        f = math.sqrt(1 - t * t)
        m.E(rnd.uniform(0.1, 0.2), (math.cos(a) * 1.5 * f, 2.1 + math.sin(a) * 1.3 * f, 0.35 + t * 2.1), star, m="Neon")
    m.E((1.6, 0.1, 1.1), (0.45, 3.38, 0.6), "#c86bff", (0, 30, 0), m="Neon", tr=0.45)
    m.E((1.1, 0.1, 0.8), (-0.5, 3.3, 1.4), "#ff6bd5", (0, -20, 0), m="Neon", tr=0.5)
    m.E(0.85, (0, 4.45, -1.95), "#ff9f1c")
    m.E((0.25, 0.1, 0.4), (0.12, 4.9, -1.95), "#4caf50", (0, 0, 20))
    for i in range(12):
        a = i * math.tau / 12
        m.E(0.2, (math.cos(a) * 0.85, 5.55, -1.95 + math.sin(a) * 0.85), "#fff06a", m="Neon")
    m.C(0.05, 5.6, (0, 2.4, 0.35), "#9ef0ff", r=(28, 0, 90), m="Neon", tr=0.65)
    m.C(0.06, 4.6, (0, 2.4, 0.35), "#c86bff", r=(28, 0, 90), m="Neon", tr=0.6)
    m.E(0.55, (2.7, 4.3, 0.9), "#b9bfd6")
    m.E(0.18, (2.82, 4.42, 0.68), "#8d93aa")
    m.fx.append("sparkle")
    if stage == 2:
        mega_placeholder(m)
    return m
