"""Sharkwich - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Sharkwich"


def build(stage=1):
    m = Model()
    b, belly = "#5b8fd9", "#eef3fb"
    m.E((3.0, 2.6, 3.8), (0, 1.95, 0.25), b, paint=True)
    m.E((2.3, 1.8, 0.8), (0, 1.55, -1.45), belly, paint=True)
    m.W((0.3, 1.4, 1.5), (0, 3.6, 1.1), b, (0, 180, 0), paint=True)
    m.E((0.42, 1.3, 0.65), (0, 2.6, 2.3), b, (30, 0, 0), paint=True)
    m.E((0.42, 1.1, 0.6), (0, 1.55, 2.25), b, (-35, 0, 0), paint=True)
    m.sym(lambda sd: m.E((1.25, 0.26, 0.75), (sd * 1.55, 1.5, -0.15), b, (0, 0, -sd * 30), paint=True))
    m.E((1.6, 0.72, 0.4), (0, 1.8, -1.78), MOUTH)
    m.E((0.9, 0.3, 0.2), (0, 1.62, -1.86), TONGUE)
    for i in range(5):
        m.W((0.2, 0.24, 0.1), (-0.56 + i * 0.28, 2.02, -1.95), WHITE, (0, 0, 180))
    m.eyes(2.62, -1.6, 0.62, 0.82, iris="#1f3b73")
    m.blush(2.1, -1.5, 1.15, 0.45)
    m.E((2.45, 0.2, 2.25), (0, 3.02, -0.35), "#7ccf4a")
    m.E((2.3, 0.18, 2.1), (0, 3.1, -0.35), "#ffcc33")
    m.E((2.2, 0.95, 2.0), (0, 3.38, -0.35), "#e0a458")
    rnd = random.Random(8)
    for _ in range(9):
        a, rr = rnd.uniform(0, math.tau), rnd.uniform(0.2, 0.8)
        m.E((0.16, 0.08, 0.1), (math.cos(a) * rr, 3.82, -0.35 + math.sin(a) * rr), "#fff6dc", (0, math.degrees(a), 0))
    m.sym(lambda sd: m.sneaker(sd * 0.75, 0, -0.2, 0.95, "#e63946"))
    if stage == 2:
        mega_placeholder(m)
    return m
