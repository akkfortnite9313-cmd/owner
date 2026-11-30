"""PebblePete - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PebblePete"


def build(stage=1):
    m = Model()
    g, moss = "#9a9ca6", "#6dbb4a"
    d = "#777983"
    m.E((3.4, 2.9, 3.1), (0, 1.55, 0), g, paint=True)
    m.E((2.5, 2.1, 2.3), (0.55, 2.55, 0.3), g, (0, 20, 10), paint=True)
    m.E((2.1, 1.7, 2.1), (-0.75, 2.35, 0.45), d, (10, 0, -15), paint=True)
    m.E((1.0, 0.8, 1.0), (1.2, 0.6, -0.9), d, paint=True)
    for (x, z, s) in ((0.6, 0.3, 1.5), (-0.6, 0.8, 1.0), (1.3, 0.9, 0.7)):
        m.E((s, 0.3, s * 0.85), (x, 3.42 if x > 0 else 3.05, z), moss)
    m.eyes(2.05, -1.38, 0.62, 0.9, iris="#3a7bd5", lid=g)
    m.smile(0, 1.42, -1.47, 0.75)
    m.blush(1.75, -1.3, 1.1, 0.45)
    m.sym(lambda sd: m.E((0.95, 0.5, 1.15), (sd * 0.8, 0.25, -0.55), d))
    top_hat(m, -0.35, 3.5, 0.25, 1.25, tilt=(0, 0, 8))
    if stage == 2:
        mega_placeholder(m)
    return m
