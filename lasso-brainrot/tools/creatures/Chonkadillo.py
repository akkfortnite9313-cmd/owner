"""Chonkadillo - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Chonkadillo"


def build(stage=1):
    m = Model()
    sh, band, face = "#9c7a5b", "#7a5c42", "#e6bf9a"
    cx, cy, cz, rx, ry, rz = 0, 1.95, 0.3, 1.8, 1.5, 1.9
    m.E((rx * 2, ry * 2, rz * 2), (cx, cy, cz), sh, paint=True)
    for z in (-0.75, 0.1, 0.95, 1.7):
        f = math.sqrt(max(0.05, 1 - ((z - cz) / rz) ** 2))
        m.E((rx * 2 * f + 0.06, ry * 2 * f + 0.06, 0.32), (cx, cy, z), band, paint=True)
    rnd = random.Random(2)
    for _ in range(8):
        a = rnd.uniform(0.3, math.pi - 0.3)
        z = rnd.uniform(-0.6, 1.8)
        f = math.sqrt(max(0.05, 1 - ((z - cz) / rz) ** 2))
        m.E((0.32, 0.12, 0.32), (math.cos(a) * rx * f, cy + math.sin(a) * ry * f, z), "#b8957a", paint=True)
    m.E((2.0, 1.8, 1.4), (0, 1.7, -1.5), face, paint=True)
    m.sym(lambda sd: m.E((0.5, 0.75, 0.25), (sd * 0.68, 2.62, -1.6), face, (0, 0, -sd * 15)))
    m.sym(lambda sd: m.E((0.3, 0.45, 0.15), (sd * 0.68, 2.62, -1.7), "#ffb7c5", (0, 0, -sd * 15)))
    m.E((0.75, 0.55, 0.65), (0, 1.48, -2.15), face)
    m.E(0.3, (0, 1.55, -2.5), "#ff8fab")
    m.eyes(1.98, -2.12, 0.46, 0.62, iris="#3d2410")
    m.blush(1.55, -2.0, 0.78, 0.35)
    m.smile(0, 1.2, -2.38, 0.35)
    for x in (-1.0, 1.0):
        for z in (-0.8, 1.2):
            m.E((0.85, 0.55, 0.95), (x, 0.27, z), face, paint=True)
    m.E((0.42, 0.42, 1.1), (0, 1.0, 2.25), sh, (25, 0, 0), paint=True)
    propeller_beanie(m, 0, 3.35, 0.0, 1.5)
    if stage == 2:
        mega_placeholder(m)
    return m
