"""GummyGolem - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "GummyGolem"


def build(stage=1):
    m = Model()
    p, lt = "#ff5aa0", "#ffc2dc"
    G = dict(m="Glass", tr=0.28, paint=True)
    m.E((3.0, 3.0, 2.4), (0, 2.75, 0), p, **G)
    m.E((2.5, 2.3, 2.3), (0, 4.75, -0.1), p, **G)
    m.sym(lambda sd: m.E(0.95, (sd * 0.9, 5.75, 0.0), p, **G))
    m.E((1.15, 0.85, 0.7), (0, 4.42, -1.08), lt, m="Glass", tr=0.2)
    m.E(0.3, (0, 4.6, -1.45), "#c2185b")
    m.sym(lambda sd: m.E((1.0, 2.0, 1.0), (sd * 1.9, 2.75, 0), p, (0, 0, sd * 15), **G))
    m.sym(lambda sd: m.E(1.15, (sd * 2.15, 1.75, 0), p, **G))
    m.sym(lambda sd: m.E((1.15, 1.45, 1.15), (sd * 0.75, 0.72, 0), p, **G))
    m.E(0.6, (-0.18, 2.95, -0.2), "#ff2d7a", m="Neon")
    m.E(0.6, (0.18, 2.95, -0.2), "#ff2d7a", m="Neon")
    m.E((0.7, 0.5, 0.45), (0, 2.65, -0.2), "#ff2d7a", (0, 0, 0), m="Neon")
    rnd = random.Random(11)
    for _ in range(14):
        a, y = rnd.uniform(0, math.tau), rnd.uniform(1.6, 5.4)
        r = 1.45 if y < 3.9 else 1.1
        m.B((0.14, 0.14, 0.14), (math.cos(a) * r, y, math.sin(a) * r * 0.85), "#ffffff", (rnd.uniform(0, 90), rnd.uniform(0, 90), 0))
    m.sym(lambda sd: m.C(0.8, 0.3, (sd * 0.55, 5.95, -0.3), "#fff3d6", r=(0, 0, 90 - sd * 25)))
    m.eyes(4.95, -1.05, 0.5, 0.72, iris="#7a1f4a")
    m.smile(0, 4.1, -1.38, 0.5)
    m.blush(4.4, -1.1, 0.95, 0.4)
    m.fx.append("sparkle")
    if stage == 2:
        mega_placeholder(m)
    return m
