"""Toastoad - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Toastoad"


def build(stage=1):
    m = Model()
    g, dk, belly = "#5ccf5c", "#3a9b45", "#dcf7b4"
    m.E((3.6, 2.6, 3.2), (0, 1.6, 0.2), g, paint=True)
    m.E((2.4, 1.3, 0.5), (0, 1.1, -1.18), belly, paint=True)
    m.sym(lambda sd: m.E(1.35, (sd * 0.85, 2.95, -0.55), g, paint=True))
    m.eyes(3.0, -1.12, 0.85, 0.92, iris="#e8b21f")
    m.smile(0, 2.05, Model.front((0, 1.6, 0.2), (3.6, 2.6, 3.2), 0, 2.05, -0.05), 1.1)
    m.blush(2.05, -1.1, 1.4, 0.5)
    for sd in (-1, 1):
        m.E((0.6, 0.9, 0.6), (sd * 1.2, 0.5, -1.0), g, paint=True)
        for t in (-1, 0, 1):
            m.E(0.28, (sd * 1.2 + t * 0.22, 0.12, -1.32), g, paint=True)
        m.E((1.2, 0.85, 1.6), (sd * 1.6, 0.6, 0.75), dk, paint=True)
    for (x, z) in ((0.6, 0.9), (-0.7, 1.1), (0.0, 1.4)):
        m.E((0.5, 0.15, 0.5), (x, 2.85, z), dk)
    m.B((1.95, 0.35, 1.75), (0, 3.45, 0.45), "#b8763a", (0, 15, 6))
    m.B((1.75, 0.4, 1.55), (0, 3.48, 0.45), "#f3d08a", (0, 15, 6))
    m.B((0.55, 0.18, 0.55), (0.1, 3.74, 0.4), "#ffe066", (0, 30, 6))
    if stage == 2:
        mega_placeholder(m)
    return m
