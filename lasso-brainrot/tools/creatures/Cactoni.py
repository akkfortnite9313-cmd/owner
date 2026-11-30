"""Cactoni - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Cactoni"


def build(stage=1):
    m = Model()
    g, dk, pot, rim = "#4caf50", "#2e7d32", "#c8643c", "#e07b50"
    m.C(1.1, 2.6, (0, 0.55, 0), pot)
    m.C(0.32, 2.95, (0, 1.12, 0), rim)
    m.C(0.1, 2.5, (0, 1.25, 0), "#5a3d2b")
    m.C(2.4, 2.0, (0, 2.45, 0), g, paint=True)
    m.E((2.0, 1.5, 2.0), (0, 3.65, 0), g, paint=True)
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        m.B((0.12, 2.5, 0.12), (math.cos(a) * 0.98, 2.5, math.sin(a) * 0.98), dk, paint=True)
    m.C(1.0, 0.75, (1.35, 2.5, 0), g, axis="x", paint=True)
    m.C(1.0, 0.75, (1.82, 3.0, 0), g, paint=True)
    m.E(0.75, (1.82, 3.5, 0), g, paint=True)
    m.C(0.9, 0.7, (-1.3, 2.2, 0), g, axis="x", paint=True)
    m.C(0.7, 0.7, (-1.72, 2.55, 0), g, paint=True)
    m.E(0.7, (-1.72, 2.9, 0), g, paint=True)
    rnd = random.Random(3)
    for _ in range(14):
        a = rnd.uniform(0, math.tau)
        y = rnd.uniform(1.6, 3.9)
        m.B((0.05, 0.05, 0.28), (math.cos(a) * 1.05, y, math.sin(a) * 1.05), "#fffbe6", (0, -math.degrees(a) + 90, 0))
    m.eyes(3.25, -0.92, 0.45, 0.78, iris="#2b5f2b")
    m.brows(3.82, -0.98, 0.45, 0.5, -12)
    m.sym(lambda sd: m.E((0.75, 0.32, 0.25), (sd * 0.33, 2.75, -1.02), BLACK, (0, 0, -sd * 15)))
    m.smile(0, 2.5, -1.02, 0.45)
    sombrero(m, 0, 4.25, 0, 1.15)
    for i in range(5):
        a = i * math.tau / 5
        m.E((0.45, 0.14, 0.32), (1.05 + math.cos(a) * 0.25, 4.45, -0.55 + math.sin(a) * 0.25), "#ff6fb5", (0, -math.degrees(a), 0))
    m.E(0.25, (1.05, 4.5, -0.55), "#ffe14d")
    if stage == 2:
        mega_placeholder(m)
    return m
