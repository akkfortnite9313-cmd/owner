"""NoodleMoo - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "NoodleMoo"


def build(stage=1):
    m = Model()
    w, sp, pk, hoof = "#f7f7f7", "#2a2a30", "#ffb3c7", "#5a4636"
    m.E((2.8, 2.4, 4.0), (0, 2.25, 0.45), w, paint=True)
    m.C(0.1, 1.3, (1.36, 2.45, 0.9), sp, axis="x")
    m.C(0.1, 0.95, (-1.36, 2.05, -0.1), sp, axis="x")
    m.C(0.1, 0.7, (-1.3, 2.6, 1.5), sp, axis="x")
    m.E((1.2, 0.16, 1.0), (0.35, 3.42, 1.1), sp)
    for x in (-0.85, 0.85):
        for z in (-0.85, 1.55):
            m.E((0.8, 1.6, 0.8), (x, 1.0, z), w, paint=True)
            m.E((0.82, 0.42, 0.85), (x, 0.2, z - 0.03), hoof)
    m.E((2.5, 2.2, 2.2), (0, 3.65, -1.85), w, paint=True)
    m.E((1.95, 1.15, 1.0), (0, 3.02, -2.8), pk)
    m.sym(lambda sd: m.E((0.26, 0.32, 0.1), (sd * 0.4, 3.08, -3.3), "#c86b8a"))
    m.E((0.95, 0.75, 0.3), (0.62, 4.15, -2.78), sp)
    m.eyes(3.9, -2.82, 0.55, 0.78, iris="#7a4a22")
    m.smile(0, 2.72, -3.28, 0.6)
    m.sym(lambda sd: m.E((0.95, 0.38, 0.55), (sd * 1.45, 4.1, -1.75), w, (0, 0, sd * 25)))
    m.sym(lambda sd: m.E((0.6, 0.22, 0.35), (sd * 1.47, 4.1, -1.86), pk, (0, 0, sd * 25)))
    m.sym(lambda sd: m.C(0.75, 0.26, (sd * 0.85, 4.75, -1.75), "#f3e6c4", r=(0, 0, 90 - sd * 30)))
    m.C(0.22, 2.0, (0, 2.85, -1.5), "#e63946", r=(25, 0, 90))
    m.E(0.55, (0, 2.38, -2.45), GOLD, m="Metal")
    m.C(1.6, 0.16, (0, 2.5, 2.6), w, r=(-40, 0, 90))
    m.E(0.45, (0, 2.0, 3.05), sp)
    if stage == 2:
        mega_placeholder(m)
    return m
