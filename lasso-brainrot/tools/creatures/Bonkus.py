"""Bonkus - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved)."""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Bonkus"


def build(stage=1):
    m = Model()
    yel, pale = "#ffd93b", "#fff0a6"
    m.E((3.6, 3.4, 3.4), (0, 2.05, 0), yel, paint=True)
    m.E((2.5, 2.2, 0.7), (0, 1.75, -1.42), pale, paint=True)
    m.eyes(2.55, -1.5, 0.72, 1.05, iris="#2d5bd7")
    m.blush(2.0, -1.38, 1.28, 0.6)
    m.open_mouth(0, 1.9, -1.66, 0.62)
    m.sym(lambda sd: m.E((0.7, 1.0, 0.7), (sd * 1.85, 1.75, -0.2), yel, (0, 0, sd * 35), paint=True))
    m.sym(lambda sd: m.sneaker(sd * 0.8, 0, -0.35, 0.95, "#ff7b1c"))
    m.C(0.6, 0.12, (0, 3.95, 0), "#3fa34d")
    m.sym(lambda sd: m.E((0.85, 0.12, 0.45), (sd * 0.38, 4.28, 0), "#56c35a", (0, 0, sd * 25)))
    if stage == 2:
        mega_placeholder(m)
    return m
