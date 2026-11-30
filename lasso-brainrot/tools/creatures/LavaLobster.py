"""LavaLobster - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "LavaLobster"


def build(stage=1):
    m = Model()
    r, dk, lava = "#e3342f", "#a31f1a", "#ff8c1a"
    m.E((2.4, 2.0, 2.4), (0, 1.75, -0.3), r, paint=True)
    for i in range(4):
        s = 1 - i * 0.18
        m.E((2.0 * s, 1.5 * s, 1.0), (0, 1.5 - i * 0.12, 1.0 + i * 0.68), r if i % 2 == 0 else dk, paint=True)
    m.sym(lambda sd: m.E((0.8, 0.25, 0.9), (sd * 0.5, 1.0, 3.75), r, (0, sd * 25, 0), paint=True))
    m.E((0.7, 0.25, 1.0), (0, 1.0, 3.85), r, paint=True)
    for sd in (-1, 1):
        m.seg((sd * 1.0, 1.8, -0.8), (sd * 1.9, 2.2, -1.5), 0.45, r, kind="E", paint=True)
        m.E((1.2, 0.95, 1.55), (sd * 2.1, 2.45, -1.85), r, paint=True)
        m.E((0.7, 0.38, 1.15), (sd * 2.1, 2.9, -2.55), r, (15, 0, 0), paint=True)
        m.E((0.62, 0.32, 0.95), (sd * 2.1, 2.08, -2.5), dk, (-15, 0, 0), paint=True)
        for i in range(3):
            z0 = -0.6 + i * 0.6
            m.seg((sd * 0.9, 1.2, z0), (sd * 1.55, 0.75, z0 + 0.1), 0.2, dk)
            m.seg((sd * 1.55, 0.75, z0 + 0.1), (sd * 1.85, 0.05, z0 + 0.2), 0.16, dk)
        m.C(0.75, 0.2, (sd * 0.5, 2.95, -1.15), r)
        m.seg((sd * 0.3, 2.2, -1.4), (sd * 0.9, 3.6, -3.0), 0.09, dk)
        m.seg((sd * 0.9, 3.6, -3.0), (sd * 1.4, 4.3, -3.4), 0.07, dk)
    m.eye(-0.5, 3.45, -1.3, 0.62, iris="#ffb000")
    m.eye(0.5, 3.45, -1.3, 0.62, iris="#ffb000")
    m.smile(0, 1.6, -1.5, 0.6)
    m.blush(1.95, -1.35, 0.95, 0.4)
    rnd = random.Random(6)
    for _ in range(6):
        z = rnd.uniform(-0.8, 2.5)
        m.B((rnd.uniform(0.4, 0.9), 0.08, 0.12), (rnd.uniform(-0.5, 0.5), 2.62 - max(0, z) * 0.18, z), lava,
            (0, rnd.uniform(-40, 40), 0), m="Neon")
    for (x, y, z) in ((0.9, 1.2, -1.3), (-1.0, 1.4, 0.2), (0.7, 1.1, 1.6)):
        m.E((0.26, 0.4, 0.26), (x, y, z), lava, m="Neon")
    m.fx.append("fire")
    if stage == 2:
        mega_placeholder(m)
    return m
