"""DiscoDino - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "DiscoDino"


def build(stage=1):
    m = Model()
    p, belly, spk = "#8e44e0", "#c9a6ff", "#3dffd0"
    m.E((2.8, 3.0, 3.0), (0, 2.25, 0.4), p, paint=True)
    m.E((1.9, 2.2, 0.7), (0, 2.05, -1.0), belly, paint=True)
    for sd in (-1, 1):
        m.E((1.1, 1.4, 1.4), (sd * 1.0, 0.85, 0.5), p, paint=True)
        m.E((1.0, 0.42, 1.45), (sd * 1.0, 0.21, 0.0), p, paint=True)
        for t in (-1, 0, 1):
            m.W((0.18, 0.22, 0.3), (sd * 1.0 + t * 0.3, 0.12, -0.78), WHITE)
    m.E((1.2, 1.2, 2.0), (0, 1.65, 2.0), p, (-15, 0, 0), paint=True)
    m.E((0.8, 0.8, 1.6), (0, 1.25, 3.2), p, (-10, 0, 0), paint=True)
    m.E(0.5, (0, 1.05, 4.0), p, paint=True)
    m.E((2.8, 2.4, 2.8), (0, 4.45, -0.85), p, paint=True)
    m.E((2.2, 1.2, 1.7), (0, 3.92, -1.85), p, paint=True)
    m.E((2.0, 0.42, 1.4), (0, 3.55, -1.8), MOUTH)
    for i in range(6):
        m.W((0.18, 0.22, 0.12), (-0.62 + i * 0.25, 3.72, -2.55), WHITE, (0, 0, 180))
    m.sym(lambda sd: m.E((0.18, 0.12, 0.1), (sd * 0.35, 4.3, -2.68), "#4b1f80"))
    sunglasses(m, 4.82, -2.15, 0.62, 0.85, lens="#18e6ff")
    m.sym(lambda sd: m.E((0.4, 0.85, 0.4), (sd * 1.15, 2.75, -1.0), p, (-40, 0, sd * 10), paint=True))
    pts = [(5.6, -0.6, 0.9), (5.3, 0.4, 0.8), (4.3, 1.3, 0.75), (3.5, 2.2, 0.65), (2.7, 3.0, 0.55), (2.1, 3.7, 0.45)]
    for (y, z, s) in pts:
        m.W((0.25, s, s * 1.1), (0, y, z), spk, (-25, 180, 0), m="Neon")
    for i in range(12):
        a = i * math.tau / 12
        m.E(0.22, (math.cos(a) * 1.15, 3.3 - (0.25 if math.sin(a) < 0 else 0) * abs(math.sin(a)), -0.55 + math.sin(a) * 1.15),
            GOLD, m="Metal")
    m.E((0.55, 0.55, 0.15), (0, 2.85, -1.75), GOLD, m="Metal")
    m.E(1.15, (0, 6.75, -0.85), "#d6dbe5", m="Metal")
    rnd = random.Random(9)
    for i in range(12):
        a, b = rnd.uniform(0, math.tau), rnd.uniform(-1.1, 1.1)
        r = 0.6
        m.E(0.14, (math.cos(a) * math.cos(b) * r, 6.75 + math.sin(b) * r, -0.85 + math.sin(a) * math.cos(b) * r),
            ("#ff3df0", "#3dffd0", "#ffe14d", "#ffffff")[i % 4], m="Neon")
    m.C(0.5, 0.06, (0, 7.55, -0.85), "#cccccc")
    m.fx.append("disco")
    if stage == 2:
        mega_placeholder(m)
    return m
