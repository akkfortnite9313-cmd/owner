"""BurritoBandito - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "BurritoBandito"


def build(stage=1):
    m = Model()
    t, ts = "#eac27a", "#c99a50"
    m.C(3.2, 2.4, (0, 2.35, 0), t, paint=True)
    m.E((2.4, 0.9, 2.4), (0, 0.8, 0), t, paint=True)
    m.E((2.4, 0.9, 2.4), (0, 3.95, 0), t, paint=True)
    m.C(0.22, 2.48, (0, 1.6, 0), ts, r=(18, 0, 90), paint=True)
    rnd = random.Random(5)
    for _ in range(8):
        a, y = rnd.uniform(0, math.tau), rnd.uniform(1.0, 3.6)
        m.C(0.05, rnd.uniform(0.25, 0.45), (math.cos(a) * 1.2, y, math.sin(a) * 1.2), "#b88442",
            r=(0, -math.degrees(a), 0))
    for (x, z, col) in ((-0.5, -0.3, "#e63946"), (0.4, 0.2, "#7ccf4a"), (0, -0.6, "#ffd23f"), (0.6, -0.4, "#6b3e26"), (-0.3, 0.5, "#7ccf4a")):
        m.E(0.62, (x, 4.32, z), col)
    m.C(0.62, 2.5, (0, 3.05, 0), "#d62828")
    m.sym(lambda sd: m.E((0.4, 0.55, 0.3), (sd * 0.25, 3.05, 1.3), "#d62828", (0, 0, sd * 30)))
    m.sym(lambda sd: m.E((0.25, 0.7, 0.15), (sd * 0.25, 2.55, 1.32), "#d62828", (0, 0, sd * 15)))
    m.eyes(3.06, -1.28, 0.5, 0.76, iris="#4a2a10")
    m.brows(3.55, -1.32, 0.5, 0.55, 18)
    m.sym(lambda sd: m.E((0.85, 0.36, 0.28), (sd * 0.38, 2.45, -1.25), BLACK, (0, 0, -sd * 18)))
    m.smile(0, 2.15, -1.22, 0.55)
    m.sym(lambda sd: m.E((0.5, 1.2, 0.5), (sd * 1.42, 2.2, -0.2), t, (0, 0, sd * 25), paint=True))
    m.sym(lambda sd: m.sneaker(sd * 0.62, 0, -0.25, 0.9, "#2ec4b6"))
    sombrero(m, 0, 4.4, 0, 1.25)
    if stage == 2:
        mega_placeholder(m)
    return m
