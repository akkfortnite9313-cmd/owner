#!/usr/bin/env python3
"""
Designs the map decoration and writes:
  src/server/WorldData.luau  (used by the game: terrain, prop templates, placements, ambient particle volumes)
  tools/preview/world.json   (same data for the preview renderer)

Functional pieces (plots, pads, gates, signs with text) are built in WorldBuilder.luau.
Run:  python3 tools/design_world.py      (prints a part estimate - keep the whole map under ~14k parts)
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design_creatures import Model, fmt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HALF_W = 120          # playable X half width (Config.MapHalfWidth)
BASE_Z = (-150, 10)   # ranch area
ZONES = [(10, 190), (190, 370), (370, 550), (550, 730)]   # Config.Zones ZMin/ZMax
PLOT_X = (-90, -30, 30, 90)
PLOT_Z = (-40, -110)
PLOT = 50

TERRAIN_COLORS = {
    "Grass": "#6fc94c", "LeafyGrass": "#5fb847", "Ground": "#b48a5a", "Sand": "#efd59a", "Sandstone": "#d9a46b",
    "Basalt": "#3b3343", "CrackedLava": "#ff7a1a", "Rock": "#8a93a4", "Mud": "#7a5a3a",
    "Slate": "#5d6470", "Cobblestone": "#9a9aa4", "Snow": "#dfe9f5", "Glacier": "#9ccbee", "Ice": "#7fbfee",
}

SNOW = "#eaf1fa"      # snow on props (Sand material reads as packed snow)
SNOW_SHADE = "#c6d8ec"


# ---------------------------------------------------------------- prop templates
def t_oak(v):
    m = Model()
    trunk = "#8b5a33"
    h = 5.5 + v * 1.5
    m.C(h, 1.4, (0, h / 2, 0), trunk, m="Wood")
    m.seg((0, h * 0.6, 0), (1.4, h * 0.85, 0.3), 0.6, trunk, m="Wood")
    greens = ["#4fae3f", "#5fc24a", "#3f9a36"]
    rnd = random.Random(v)
    blobs = [(0, h + 1.2, 0, 5.0), (1.8, h + 0.4, 0.6, 3.6), (-1.7, h + 0.6, -0.4, 3.8), (0.3, h + 2.6, 0.4, 3.4), (-0.6, h + 0.2, 1.6, 3.2)]
    for i, (x, y, z, d) in enumerate(blobs):
        m.E((d, d * 0.85, d), (x, y, z), greens[i % 3], m="Grass")
    for _ in range(5):
        a = rnd.uniform(0, math.tau)
        m.E(0.5, (math.cos(a) * 2.3, h + rnd.uniform(0, 2.2), math.sin(a) * 2.3), "#ff5a5a")  # apples
    return m


def t_pine(v):
    m = Model()
    h = 2.0 + v
    m.C(h, 1.0, (0, h / 2, 0), "#7a4b2a", m="Wood")
    cols = ["#2f7d43", "#358d4b", "#3d9c53", "#46ad5c"]
    for i in range(4):
        d = 6.2 - i * 1.35
        m.E((d, 2.4, d), (0, h + 0.6 + i * 1.7, 0), cols[i], m="Grass")
    m.E(0.9, (0, h + 7.6, 0), "#4fbf66", m="Grass")
    return m


def t_blossom(v):
    m = Model()
    h = 5.0
    m.C(h, 1.2, (0, h / 2, 0), "#6e4a3a", m="Wood")
    m.seg((0, h * 0.7, 0), (-1.5, h + 0.5, 0.2), 0.5, "#6e4a3a", m="Wood")
    pinks = ["#ffb7d5", "#ff9ec7", "#ffc9e0"]
    for i, (x, y, z, d) in enumerate([(0, h + 1.3, 0, 4.6), (1.6, h + 0.6, 0.5, 3.3), (-1.8, h + 0.8, -0.2, 3.5), (0.2, h + 2.5, 0.3, 3.0)]):
        m.E((d, d * 0.85, d), (x, y, z), pinks[i % 3], m="Grass")
    return m


def t_bush(v):
    m = Model()
    rnd = random.Random(100 + v)
    for _ in range(4):
        d = rnd.uniform(1.6, 2.6)
        m.E((d, d * 0.8, d), (rnd.uniform(-1, 1), d * 0.35, rnd.uniform(-1, 1)), rnd.choice(["#4fae3f", "#5cbc48", "#45a03a"]), m="Grass")
    if v % 2 == 0:
        for _ in range(5):
            m.E(0.35, (rnd.uniform(-1.3, 1.3), rnd.uniform(0.8, 1.6), rnd.uniform(-1.3, 1.3)), rnd.choice(["#ff6b9a", "#ffd23f", "#ffffff"]))
    return m


def t_flowers(v):
    m = Model()
    rnd = random.Random(200 + v)
    palette = [["#ff6b9a", "#ffd23f"], ["#7fb8ff", "#ffffff"], ["#ffffff", "#ffd23f"], ["#c18cff", "#ffe066"]][v % 4]
    for _ in range(7):
        x, z = rnd.uniform(-1.6, 1.6), rnd.uniform(-1.6, 1.6)
        h = rnd.uniform(0.7, 1.3)
        m.C(h, 0.08, (x, h / 2, z), "#3f9a36")
        for k in range(5):
            a = k * math.tau / 5
            m.E((0.32, 0.08, 0.2), (x + math.cos(a) * 0.17, h, z + math.sin(a) * 0.17), palette[0], (0, -math.degrees(a), 0))
        m.E(0.16, (x, h + 0.03, z), palette[1])
    return m


def t_mushroom(v):
    m = Model()
    rnd = random.Random(300 + v)
    for i in range(3 if v else 2):
        s = rnd.uniform(0.6, 1.2)
        x, z = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
        m.C(1.0 * s, 0.45 * s, (x, 0.5 * s, z), "#f5ecd9")
        m.E((1.5 * s, 0.9 * s, 1.5 * s), (x, 1.05 * s, z), "#e63946")
        for k in range(4):
            a = rnd.uniform(0, math.tau)
            m.E(0.2 * s, (x + math.cos(a) * 0.5 * s, 1.3 * s, z + math.sin(a) * 0.5 * s), "#ffffff")
    return m


def t_rock(v, color="#8d8f98"):
    m = Model()
    rnd = random.Random(400 + v)
    for _ in range(3):
        s = rnd.uniform(1.2, 2.6)
        m.E((s * 1.3, s * 0.8, s), (rnd.uniform(-0.8, 0.8), s * 0.3, rnd.uniform(-0.8, 0.8)), color, (rnd.uniform(-15, 15), rnd.uniform(0, 90), 0), m="Slate")
    return m


def t_log(v):
    m = Model()
    m.C(4.5, 1.3, (0, 0.65, 0), "#7a4b2a", axis="x", m="Wood")
    m.C(0.05, 1.15, (2.27, 0.65, 0), "#e3b77d", axis="x")
    m.C(0.05, 1.15, (-2.27, 0.65, 0), "#e3b77d", axis="x")
    m.E((0.8, 0.3, 0.6), (0.5, 1.3, 0.1), "#5fc24a", m="Grass")
    return m


def t_cactus(v):
    m = Model()
    g = "#4caf50"
    h = 5 + v * 1.5
    m.C(h, 1.6, (0, h / 2, 0), g)
    m.E((1.6, 1.0, 1.6), (0, h, 0), g)
    for i in range(6):
        a = i * math.tau / 6
        m.B((0.12, h - 0.4, 0.12), (math.cos(a) * 0.78, h / 2, math.sin(a) * 0.78), "#3b8f3e")
    m.C(1.2, 0.8, (1.2, h * 0.5, 0), g, axis="x")
    m.C(1.6, 0.8, (1.65, h * 0.5 + 0.8, 0), g)
    m.E(0.8, (1.65, h * 0.5 + 1.6, 0), g)
    if v != 1:
        m.C(1.0, 0.7, (-1.1, h * 0.65, 0), g, axis="x")
        m.C(1.2, 0.7, (-1.5, h * 0.65 + 0.6, 0), g)
        m.E(0.7, (-1.5, h * 0.65 + 1.2, 0), g)
    m.E(0.55, (0, h + 0.45, 0), "#ff6fb5")
    return m


def t_palm(v):
    m = Model()
    h = 9
    pts = [(0, 0, 0)]
    for i in range(1, 6):
        pts.append((math.sin(i * 0.35) * 1.2, i * h / 5, 0))
    for a, b in zip(pts, pts[1:]):
        m.seg(a, b, 1.1 - 0.08 * pts.index(a), "#a8743f", m="Wood")
    top = pts[-1]
    for k in range(7):
        ang = k * math.tau / 7
        tip = (top[0] + math.cos(ang) * 4.5, top[1] - 1.8, top[2] + math.sin(ang) * 4.5)
        m.seg(top, tip, 0.9, "#3fae4f", kind="E", m="Grass")
    for k in range(3):
        ang = k * math.tau / 3
        m.E(0.8, (top[0] + math.cos(ang) * 0.6, top[1] - 0.6, top[2] + math.sin(ang) * 0.6), "#7a5230")
    return m


def t_bones(v):
    m = Model()
    m.E((1.6, 1.3, 1.5), (0, 0.65, 0), "#f2ead8")
    for sd in (-1, 1):
        m.E((0.4, 0.45, 0.2), (sd * 0.35, 0.75, -0.72), "#2a2420")
    m.B((0.7, 0.5, 0.6), (0, 0.3, -0.6), "#f2ead8")
    m.C(2.2, 0.3, (1.6, 0.15, 0.6), "#f2ead8", axis="x", r=(0, 30, 0))
    m.E(0.5, (2.55, 0.2, 0.05), "#f2ead8")
    return m


def t_crystal(v):
    m = Model()
    rnd = random.Random(500 + v)
    col = ["#ff3df0", "#3de0ff", "#ffb13d", "#a46bff"][v % 4]
    for _ in range(5):
        h = rnd.uniform(2.5, 7)
        m.B((1.1, h, 1.1), (rnd.uniform(-1.2, 1.2), h / 2 - 0.4, rnd.uniform(-1.2, 1.2)), col,
            (rnd.uniform(-20, 20), rnd.uniform(0, 90), rnd.uniform(-20, 20)), m="Neon")
    m.E((3.2, 1.0, 3.2), (0, 0.2, 0), "#2a2233", m="Slate")
    return m


def t_deadtree(v):
    m = Model()
    c = "#2b2230"
    m.seg((0, 0, 0), (0.3, 6, 0), 1.0, c, m="Wood")
    m.seg((0.2, 3.5, 0), (2.2, 5.6, 0.4), 0.45, c, m="Wood")
    m.seg((0.25, 4.5, 0), (-1.8, 6.5, -0.3), 0.4, c, m="Wood")
    m.seg((0.3, 6, 0), (1.0, 7.4, 0.5), 0.3, c, m="Wood")
    return m


def t_lava_pool(v):
    m = Model()
    m.E((7, 0.6, 5), (0, 0.05, 0), "#2a2233", m="Slate")
    m.E((5.8, 0.5, 4), (0, 0.12, 0), "#ff6a00", m="Neon")
    m.E((3, 0.52, 2), (0.6, 0.14, 0.3), "#ffc83d", m="Neon")
    m.fx.append("lava")
    return m


def t_lamp(v):
    m = Model()
    m.C(0.4, 1.2, (0, 0.2, 0), "#2d2d35", m="Metal")
    m.C(6.0, 0.35, (0, 3.2, 0), "#2d2d35", m="Metal")
    m.B((0.9, 0.12, 0.9), (0, 6.25, 0), "#2d2d35", m="Metal")
    m.B((0.8, 1.0, 0.8), (0, 6.85, 0), "#ffd98a", m="Neon", tr=0.1)
    m.B((1.05, 0.25, 1.05), (0, 7.45, 0), "#2d2d35", m="Metal")
    m.E((0.6, 0.4, 0.6), (0, 7.7, 0), "#2d2d35", m="Metal")
    m.fx.append("lamp")
    return m


def t_fence(v):
    """6-stud white picket fence segment along X, centred."""
    m = Model()
    w = "#f7f4ee"
    for i in range(5):
        x = -2.4 + i * 1.2
        m.B((0.42, 2.2, 0.2), (x, 1.1, 0), w, m="Wood")
        m.W((0.42, 0.45, 0.2), (x, 2.42, 0), w, (0, 90, 0), m="Wood")
    for y in (0.7, 1.7):
        m.B((6.0, 0.28, 0.14), (0, y, 0.15), w, m="Wood")
    return m


def t_barn(v):
    m = Model()
    red, trim, roof = "#c8323c", "#f7f4ee", "#7a2a2f"
    m.B((9, 6, 8), (0, 3, 0), red, m="WoodPlanks")
    m.B((9.3, 0.4, 8.3), (0, 0.2, 0), "#8a8a95", m="Cobblestone")
    for sd in (-1, 1):
        # roof halves: vertical face at the ridge, slope down and outward
        m.W((9.6, 3.4, 4.6), (0, 7.7, sd * 2.25), roof, (0, 180 if sd > 0 else 0, 0), m="WoodPlanks")
        m.W((8.6, 3.0, 4.0), (0, 7.5, sd * 2.0), red, (0, 180 if sd > 0 else 0, 0), m="WoodPlanks")
    m.B((4, 4.4, 0.3), (0, 2.2, 4.05), "#9e2530", m="WoodPlanks")
    for sd in (-1, 1):
        m.B((0.3, 6.2, 0.3), (sd * 4.5, 3.1, 4.05), trim, m="Wood")
        m.B((0.3, 6.6, 0.25), (sd * 0.0 + sd * 1.4, 2.2, 4.25), trim, (0, 0, sd * 42), m="Wood")
    m.B((4.3, 0.3, 0.3), (0, 4.5, 4.25), trim, m="Wood")
    m.B((9.2, 0.3, 0.3), (0, 6.0, 4.1), trim, m="Wood")
    m.B((1.6, 1.4, 0.2), (0, 7.4, 4.1), "#ffe8a3", m="Neon", tr=0.2)
    m.E((2.5, 1.2, 2.5), (-5.6, 0.6, 3.2), "#e8c36a", m="Grass")  # hay bale
    m.C(1.6, 1.4, (5.4, 0.8, 3.0), "#e8c36a", axis="x")
    return m


def t_cloudish(v):
    m = Model()
    rnd = random.Random(700 + v)
    for _ in range(6):
        d = rnd.uniform(8, 16)
        m.E((d * 1.5, d * 0.7, d), (rnd.uniform(-10, 10), rnd.uniform(-1, 3), rnd.uniform(-6, 6)), "#ffffff")
    return m


# ---------------------------------------------------------------- v3: shared detail props
def t_tulips(v):
    """6-stud strip of tulips along X with a low leafy hedge (path borders)."""
    m = Model()
    rnd = random.Random(1300 + v)
    pal = [["#ff4f7b", "#ff9cbc"], ["#ffd23f", "#ff9f1c"], ["#b388ff", "#ffffff"], ["#ff6b6b", "#ffe066"]][v % 4]
    m.E((6.4, 0.7, 1.3), (0, 0.0, 0), "#4fae3f", m="Grass")
    for i in range(6):
        x = -2.5 + i + rnd.uniform(-0.15, 0.15)
        z = rnd.uniform(-0.3, 0.3)
        h = rnd.uniform(0.85, 1.25)
        m.C(h, 0.1, (x, h / 2, z), "#3f9a36")
        m.E((0.42, 0.56, 0.42), (x, h + 0.16, z), pal[i % 2])
    return m


def t_stones(v, color="#a3a3ab"):
    """Flat stepping stones."""
    m = Model()
    rnd = random.Random(1400 + v)
    for k in range(4):
        d = rnd.uniform(1.5, 2.2)
        m.C(0.32, d, (rnd.uniform(-0.5, 0.5) + (k % 2) * 0.6, 0.06, k * 2.2 - 3.3), color, m="Slate")
    return m


def t_railfence(v):
    """8-stud rustic rail fence along X (v=1: snowy)."""
    m = Model()
    wood = "#8b5a33"
    for x in (-3.8, 3.8):
        m.C(3.0, 0.55, (x, 1.5, 0), wood, m="Wood")
    for y in (1.15, 2.25):
        m.C(7.9, 0.32, (0, y, 0), "#9a6a3c", axis="x", m="Wood")
    if v == 1:
        for x in (-3.8, 3.8):
            m.E((0.75, 0.4, 0.75), (x, 3.05, 0), SNOW, m="Sand")
        m.B((7.4, 0.14, 0.38), (0, 2.45, 0), SNOW, m="Sand")
    return m


def t_well(v):
    m = Model()
    stone, wood = "#9a9aa4", "#7a4b2a"
    m.C(2.4, 5.2, (0, 1.2, 0), stone, m="Cobblestone")
    m.C(0.3, 5.5, (0, 2.3, 0), "#b4b4bc", m="Cobblestone")
    m.C(0.12, 4.3, (0, 2.5, 0), "#2f6fb0", m="Glass")
    for sd in (-1, 1):
        m.B((0.42, 4.6, 0.42), (sd * 2.3, 4.6, 0), wood, m="Wood")
        m.W((5.8, 1.5, 1.9), (0, 7.55, sd * 0.95), "#a33a32", (0, 180 if sd > 0 else 0, 0), m="WoodPlanks")
    m.C(4.8, 0.26, (0, 5.9, 0), wood, axis="x", m="Wood")
    m.B((0.07, 1.4, 0.07), (0, 5.15, 0), "#d8c49a")
    m.C(0.8, 0.85, (0, 4.1, 0), wood, m="WoodPlanks")
    m.B((0.2, 0.6, 0.2), (2.6, 5.9, -0.3), wood, m="Wood")  # crank handle
    return m


def t_windmill(v):
    m = Model()
    body, roof, wood, sail = "#f3ead8", "#9a3b2f", "#6e4426", "#fffaf0"
    m.C(6.0, 9.2, (0, 3.0, 0), body, m="Concrete")
    m.C(6.0, 7.8, (0, 9.0, 0), body, m="Concrete")
    m.C(4.4, 6.6, (0, 14.2, 0), body, m="Concrete")
    m.C(0.5, 7.4, (0, 16.4, 0), roof, m="WoodPlanks")
    m.E((7.0, 5.2, 7.0), (0, 17.0, 0), roof, m="WoodPlanks")
    m.B((2.4, 3.6, 0.5), (0, 1.8, -4.45), wood, m="WoodPlanks")
    m.B((1.3, 1.5, 0.3), (0, 8.6, -3.85), "#9fd3ff", m="Glass")
    m.B((1.1, 1.3, 0.3), (2.6, 12.0, -2.2), "#9fd3ff", (0, 45, 0), m="Glass")
    hub = (0.0, 15.6, -4.2)
    m.C(1.8, 0.9, (0, 15.6, -3.6), wood, axis="z", m="Wood")
    m.E(1.2, (0, 15.6, -4.6), "#4a2e1a", m="Wood")
    for k in range(4):
        a = math.radians(30 + k * 90)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        rot = (0, 0, math.degrees(a) - 90)
        m.B((0.36, 8.0, 0.26), (hub[0] + dx * 4.2, hub[1] + dy * 4.2, -4.75), wood, rot, m="Wood")
        m.B((1.9, 5.6, 0.1), (hub[0] + dx * 4.9 + px * 1.05, hub[1] + dy * 4.9 + py * 1.05, -4.8), sail, rot, m="Fabric")
    return m


def t_scarecrow(v):
    m = Model()
    wood, straw = "#7a4b2a", "#e8c36a"
    m.C(6.4, 0.38, (0, 3.2, 0), wood, m="Wood")
    m.C(4.6, 0.3, (0, 4.75, 0), wood, axis="x", m="Wood")
    m.B((2.0, 2.2, 1.0), (0, 4.4, 0), "#3a86ff", m="Fabric")
    m.B((4.2, 0.75, 0.75), (0, 4.95, 0), "#d64545", m="Fabric")
    for sd in (-1, 1):
        m.E((0.6, 0.9, 0.6), (sd * 2.35, 4.85, 0), straw, m="Grass")
    m.E((1.6, 1.75, 1.45), (0, 6.6, 0), "#f0d9a0", m="Fabric")
    for sd in (-1, 1):
        m.B((0.28, 0.28, 0.1), (sd * 0.35, 6.8, -0.72), "#1c1c22")
    m.B((0.8, 0.1, 0.1), (0, 6.2, -0.7), "#1c1c22")
    m.C(0.12, 2.6, (0, 7.35, 0), straw, m="Grass")
    m.C(1.0, 1.3, (0, 7.85, 0), straw, m="Grass")
    m.C(0.22, 1.33, (0, 7.5, 0), "#d64545")
    return m


def t_haybale(v):
    m = Model()
    if v == 0:
        m.C(2.4, 2.6, (0, 1.3, 0), "#e8c36a", axis="x", m="Grass")
        m.C(2.42, 1.6, (0, 1.3, 0), "#d9ad4f", axis="x")
    else:
        m.B((3.2, 1.6, 2.0), (0, 0.8, 0), "#e8c36a", m="Grass")
        m.B((2.6, 1.4, 1.8), (0.2, 2.3, 0.1), "#e2bb5c", (0, 12, 0), m="Grass")
        for sd in (-1, 1):
            m.B((0.12, 1.62, 2.04), (sd * 0.8, 0.8, 0), "#b8893e")
    return m


def t_picnic(v):
    m = Model()
    m.B((4.4, 0.08, 4.4), (0, 0.04, 0), "#e63946", m="Fabric")
    for k in range(-1, 2):
        m.B((0.7, 0.09, 4.42), (k * 1.47, 0.045, 0), "#ffffff", m="Fabric")
    m.B((1.2, 0.8, 0.9), (0.9, 0.45, 0.8), "#b07a3c", m="WoodPlanks")
    m.seg((0.4, 0.85, 0.8), (1.4, 0.85, 0.8), 0.1, "#8a5a2c")
    m.E(0.45, (-0.9, 0.3, -0.6), "#ff5a5a")
    m.E(0.45, (-0.3, 0.3, -1.0), "#7ed957")
    return m


def t_tumbleweed(v):
    m = Model()
    rnd = random.Random(1500 + v)
    d = 1.8 + v * 0.5
    m.E(d, (0, d / 2, 0), "#b08a4f", m="Fabric", tr=0.25)
    m.E(d * 0.7, (0, d / 2, 0), "#8a6a3a", m="Fabric")
    for _ in range(3):
        a = rnd.uniform(0, math.tau)
        m.seg((0, d / 2, 0), (math.cos(a) * d * 0.55, d / 2 + rnd.uniform(-0.4, 0.4), math.sin(a) * d * 0.55), 0.12, "#7a5a30", m="Wood")
    return m


def t_wagon(v):
    m = Model()
    wood, dark = "#9a6a3c", "#5a3a20"
    m.B((3.6, 1.2, 7.0), (0, 2.1, 0), wood, m="WoodPlanks")
    m.B((3.8, 0.25, 7.2), (0, 1.45, 0), dark, m="Wood")
    for sd in (-1, 1):
        for zz in (-2.4, 2.4):
            m.C(0.3, 2.8, (sd * 2.0, 1.4, zz), dark, axis="x", m="Wood")
            m.C(0.34, 0.7, (sd * 2.05, 1.4, zz), "#c9c9d1", axis="x", m="Metal")
    m.E((4.2, 5.0, 6.6), (0, 2.6, 0), "#f4ecd8", m="Fabric")
    for zz in (-2.2, 0, 2.2):
        m.E((4.3, 5.1, 0.25), (0, 2.62, zz), "#e2d6b8", m="Fabric")
    m.seg((0, 1.6, -3.5), (0, 1.0, -6.0), 0.25, dark, m="Wood")
    m.C(0.8, 0.9, (1.2, 3.0, 3.3), "#7a4b2a", m="WoodPlanks")
    return m


def t_obsidian(v):
    m = Model()
    rnd = random.Random(1600 + v)
    for k in range(3):
        h = rnd.uniform(3.5, 7.5) * (1.0 if k == 0 else 0.7)
        m.B((1.6, h, 1.4), (rnd.uniform(-1.2, 1.2), h / 2 - 0.5, rnd.uniform(-1.2, 1.2)), "#2a1f3a",
            (rnd.uniform(-18, 18), rnd.uniform(0, 90), rnd.uniform(-18, 18)), m="Glass")
    m.B((0.25, 3.0, 0.25), (0.2, 1.2, -0.75), "#ff5a1f", (0, 0, 12), m="Neon")
    m.E((3.6, 0.9, 3.4), (0, 0.1, 0), "#3b3343", m="Slate")
    return m


def t_geyser(v):
    m = Model()
    m.E((6.0, 2.6, 6.0), (0, 0.2, 0), "#3b3343", m="Slate")
    m.E((4.2, 2.0, 4.2), (0, 0.9, 0), "#2a2233", m="Slate")
    # unrotated, so the game's ParticleEmitter (EmissionDirection = Top) on this first Neon part sprays upward
    m.E((2.2, 0.5, 2.2), (0, 1.8, 0), "#ff7a1a", m="Neon")
    m.fx.append("geyser")
    return m


def t_bridge(v):
    """Stone bridge for the path (runs along Z). Deck top at y = 1.2, ramps both ends."""
    m = Model()
    stone, dark = "#7a7284", "#4a4252"
    m.B((10, 0.7, 8), (0, 0.85, 0), stone, m="Cobblestone")
    m.W((10, 1.2, 4), (0, 0.6, -6), stone, (0, 0, 0), m="Cobblestone")
    m.W((10, 1.2, 4), (0, 0.6, 6), stone, (0, 180, 0), m="Cobblestone")
    for sd in (-1, 1):
        m.B((0.7, 1.0, 8.4), (sd * 4.8, 1.7, 0), dark, m="Cobblestone")
        for zz in (-4.2, 4.2):
            m.B((1.0, 1.9, 1.0), (sd * 4.8, 2.05, zz), dark, m="Cobblestone")
        m.B((0.6, 0.6, 0.6), (sd * 4.8, 3.3, 4.2), "#ffb347", m="Neon")
    m.fx.append("lamp")
    return m


# ---------------------------------------------------------------- v3: Frosty Peaks props
def t_snowpine(v):
    m = Model()
    h = 2.2 + v * 0.8
    m.C(h + 1.0, 1.0, (0, (h + 1.0) / 2, 0), "#6e4426", m="Wood")
    greens = ["#1f6b45", "#257a4e", "#2c8857", "#349660"]
    for i in range(4):
        d = 6.4 - i * 1.4
        y = h + 0.6 + i * 1.75
        m.E((d, 2.5, d), (0, y, 0), greens[i], m="Grass")
        m.E((d * 0.8, 1.0, d * 0.8), (0, y + 0.8, 0), SNOW, (0, i * 37, 0), m="Sand")
    m.E((1.3, 1.5, 1.3), (0, h + 7.7, 0), SNOW, m="Sand")
    return m


def t_icecrystal(v):
    m = Model()
    rnd = random.Random(900 + v)
    cols = [["#3fd8ff", "#c9f6ff", "#2fa8ff"], ["#7fe8ff", "#ffffff", "#3fc4ff"], ["#5fb8ff", "#b4ecff", "#3a8cff"]][v % 3]
    for i in range(5):
        h = 7.5 if i == 0 else rnd.uniform(2.5, 5.5)
        x, z = (0, 0) if i == 0 else (rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4))
        tx, tz = (rnd.uniform(-8, 8), rnd.uniform(-8, 8)) if i == 0 else (x * 14, -z * 14)
        yaw = rnd.uniform(0, 90)
        w = 1.25 if i == 0 else 0.9
        col = cols[i % 3]
        m.B((w, h, w), (x, h / 2 - 0.3, z), col, (tz, yaw, tx), m="Neon", tr=0.12)
        # pointed tip: a box turned on its edge, sitting on top of the shard
        ux = -math.sin(math.radians(tx)) * h / 2
        uz = math.sin(math.radians(tz)) * h / 2
        m.B((w * 0.72, w * 0.72, w * 0.72), (x + ux, h - 0.3, z + uz), col, (45 + tz, yaw, 35 + tx), m="Neon", tr=0.12)
    m.E((3.8, 1.2, 3.8), (0, 0.1, 0), SNOW, m="Sand")
    return m


def t_snowman(v):
    m = Model()
    W = "#f2f6fc"
    coal = "#1c1c22"
    m.E((3.6, 3.2, 3.6), (0, 1.5, 0), W, m="Sand")
    m.E((2.7, 2.5, 2.7), (0, 3.9, 0), W, m="Sand")
    m.E((2.0, 1.9, 2.0), (0, 5.85, 0), W, m="Sand")
    for sd in (-1, 1):
        m.E((0.28, 0.32, 0.2), (sd * 0.36, 6.08, -0.86), coal)
    m.seg((0, 5.85, -0.85), (0, 5.72, -2.0), 0.32, "#ff8a1f", kind="E")
    for k in range(4):
        t = (k - 1.5) / 1.5
        m.E(0.15, (t * 0.42, 5.4 + t * t * 0.12, -0.88 + abs(t) * 0.12), coal)
    for y, z in ((4.35, -1.27), (3.75, -1.33)):
        m.E((0.28, 0.28, 0.18), (0, y, z), coal)
    for sd in (-1, 1):
        m.seg((sd * 1.15, 4.15, 0), (sd * 2.7, 5.1, 0.1), 0.18, "#6b4423", m="Wood")
        m.seg((sd * 2.3, 4.85, 0.08), (sd * 2.75, 4.75, -0.3), 0.12, "#6b4423", m="Wood")
    scarf = "#e63946" if v == 0 else "#2a9d8f"
    m.C(0.55, 2.1, (0, 5.0, 0), scarf, m="Fabric")
    m.B((0.5, 1.5, 0.16), (0.55, 4.35, -1.02), scarf, (8, 0, 10), m="Fabric")
    if v == 0:
        m.C(0.12, 2.0, (0, 6.65, 0), coal)
        m.C(1.3, 1.25, (0, 7.3, 0), coal)
        m.C(0.25, 1.28, (0, 6.85, 0), "#e63946")
    else:
        m.E((1.75, 1.2, 1.75), (0, 6.55, 0), "#2a9d8f", m="Fabric")
        m.C(0.3, 1.85, (0, 6.35, 0), "#ffffff", m="Fabric")
        m.E(0.6, (0, 7.2, 0), "#ffffff", m="Fabric")
    return m


def t_igloo(v):
    """Igloo, entrance toward -Z. The dome is a non-colliding ellipsoid; two invisible cylinders give it collision."""
    m = Model()
    m.E((15, 12, 15), (0, 0, 0), SNOW, m="Sand")
    for y in (1.7, 3.4, 4.8):
        k = math.sqrt(1 - (y / 6.0) ** 2)
        m.E((15 * k + 0.14, 0.24, 15 * k + 0.14), (0, y, 0), SNOW_SHADE, m="Sand")
    for a in (35, 100, 160, 215, 280, 325):  # a few vertical block seams on the lower ring
        r = math.radians(a)
        m.B((0.18, 1.6, 0.18), (math.sin(r) * 7.0, 0.85, math.cos(r) * 7.0), SNOW_SHADE, (0, a, -10), m="Sand")
    m.C(4.6, 6.0, (0, 0, -7.6), SNOW, axis="z", m="Sand")
    m.C(0.5, 6.5, (0, 0, -9.7), SNOW_SHADE, axis="z", m="Sand")
    m.E((3.4, 4.6, 0.5), (0, 0.3, -10.0), "#1e2c44")
    m.E((2.0, 1.3, 0.3), (5.3, 3.2, -3.3), "#8fd8ff", (0, -58, 0), m="Ice")  # ice window
    m.C(3.0, 13.4, (0, 1.5, 0), SNOW, tr=1)    # collision
    m.C(2.6, 9.6, (0, 4.2, 0), SNOW, tr=1)     # collision
    return m


def t_candylamp(v):
    m = Model()
    R, Wt = "#e8283c", "#fbfbfb"
    H = 6.6
    m.C(0.4, 1.7, (0, 0.2, 0), SNOW, m="Sand")
    m.C(H, 0.62, (0, H / 2, 0), Wt)
    for i in range(7):
        m.C(0.3, 0.68, (0, 0.65 + i * 0.88, 0), R, r=(0, 0, 68))
    pts = []
    for k in range(6):
        th = math.radians(180 - k * 36)
        pts.append((0.9 + 0.9 * math.cos(th), H + 0.9 * math.sin(th), 0))
    pts.append((1.8, H - 0.45, 0))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 0.62, R if k % 2 == 0 else Wt)
    m.B((0.08, 0.45, 0.08), (1.8, H - 0.7, 0), "#3a3a44", m="Metal")
    m.B((0.85, 0.16, 0.85), (1.8, H - 0.95, 0), "#2f7d43", m="Metal")
    m.B((0.68, 0.85, 0.68), (1.8, H - 1.45, 0), "#fff1c9", m="Neon", tr=0.1)
    m.B((0.85, 0.16, 0.85), (1.8, H - 1.95, 0), "#2f7d43", m="Metal")
    m.E((0.5, 0.3, 0.3), (0.1, H - 1.2, -0.32), "#2f9e4f")  # holly
    m.E(0.2, (0.1, H - 1.05, -0.45), R)
    m.fx.append("lamp")
    return m


def t_presents(v):
    m = Model()
    rnd = random.Random(1100 + v)
    combos = [("#e63946", "#ffd23f"), ("#3a86ff", "#ffffff"), ("#2a9d8f", "#ff5fa8"), ("#9b5de5", "#ffd23f")]
    for i, (x, z, s) in enumerate([(0, 0, 1.7), (1.8, 0.6, 1.2), (-0.6, 1.7, 1.0)]):
        box, rib = combos[(v + i) % 4]
        yaw = rnd.uniform(0, 90)
        m.B((s, s * 0.9, s), (x, s * 0.45, z), box, (0, yaw, 0))
        m.B((s + 0.04, s * 0.9 + 0.04, s * 0.22), (x, s * 0.45, z), rib, (0, yaw, 0))
        m.B((s * 0.22, s * 0.9 + 0.04, s + 0.04), (x, s * 0.45, z), rib, (0, yaw, 0))
        m.E((s * 0.5, s * 0.3, s * 0.5), (x, s * 0.9 + 0.08, z), rib, (0, yaw + 45, 0))
    return m


def t_sled(v):
    m = Model()
    for sd in (-1, 1):
        m.B((0.16, 0.16, 4.2), (sd * 0.9, 0.1, 0.1), "#c0c6d0", m="Metal")
        m.seg((sd * 0.9, 0.1, -2.0), (sd * 0.9, 0.95, -2.5), 0.16, "#c0c6d0", m="Metal")
        for zz in (-1.3, 1.4):
            m.B((0.14, 0.5, 0.14), (sd * 0.9, 0.4, zz), "#7a4b2a", m="Wood")
    m.B((2.2, 0.18, 3.8), (0, 0.72, 0.1), "#c8323c", m="WoodPlanks")
    m.seg((0, 0.8, -1.9), (0.8, 0.05, -3.4), 0.07, "#d8c49a")
    return m


def t_drift(v):
    m = Model()
    rnd = random.Random(1200 + v)
    for _ in range(3):
        d = rnd.uniform(3, 6)
        m.E((d * 1.6, d * 0.45, d), (rnd.uniform(-2, 2), 0, rnd.uniform(-1.5, 1.5)), SNOW, (0, rnd.uniform(0, 180), 0), m="Sand")
    return m


def t_icerock(v):
    m = Model()
    rnd = random.Random(1250 + v)
    for _ in range(3):
        s = rnd.uniform(1.2, 2.6)
        x, z = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8)
        yaw = rnd.uniform(0, 90)
        m.E((s * 1.3, s * 0.8, s), (x, s * 0.3, z), "#8592a8", (0, yaw, 0), m="Slate")
        m.E((s * 1.0, s * 0.32, s * 0.78), (x, s * 0.62, z), SNOW, (0, yaw, 0), m="Sand")
    return m


def t_icespike(v):
    """Big glassy ice shards for the backdrop (outside the walls)."""
    m = Model()
    rnd = random.Random(1700 + v)
    for k in range(4):
        h = rnd.uniform(9, 17) * (1 if k == 0 else 0.65)
        w = rnd.uniform(2.2, 3.4)
        x, z = rnd.uniform(-2.5, 2.5), rnd.uniform(-2.5, 2.5)
        m.B((w, h, w), (x, h / 2 - 1, z), "#a9dcff", (rnd.uniform(-14, 14), rnd.uniform(0, 90), rnd.uniform(-14, 14)), m="Ice")
    m.E((9, 2.4, 9), (0, 0, 0), SNOW, m="Sand")
    return m


def t_icehole(v):
    m = Model()
    m.C(0.26, 4.0, (0, 0.05, 0), SNOW, m="Sand")
    m.C(0.1, 3.0, (0, 0.17, 0), "#16324f", m="Glass")
    m.seg((1.9, 0.12, 0.6), (0.3, 2.7, 0.15), 0.14, "#7a4b2a", m="Wood")
    m.B((0.04, 2.5, 0.04), (0.3, 1.45, 0.15), "#f0f0f0")
    m.C(0.95, 0.9, (2.5, 0.48, -0.9), "#9aa4b2", m="Metal")
    m.E((0.9, 0.35, 0.3), (2.45, 1.0, -0.9), "#ff9a3c", (0, 0, 25))
    m.B((0.7, 0.3, 0.9), (-2.0, 0.15, 0.8), "#7a4b2a", m="WoodPlanks")  # little stool
    return m


TEMPLATES = {}
for v in range(3):
    TEMPLATES[f"oak{v}"] = t_oak(v)
    TEMPLATES[f"pine{v}"] = t_pine(v)
    TEMPLATES[f"cactus{v}"] = t_cactus(v)
    TEMPLATES[f"snowpine{v}"] = t_snowpine(v)
    TEMPLATES[f"icecrystal{v}"] = t_icecrystal(v)
for v in range(2):
    TEMPLATES[f"blossom{v}"] = t_blossom(v)
    TEMPLATES[f"palm{v}"] = t_palm(v)
    TEMPLATES[f"deadtree{v}"] = t_deadtree(v)
    TEMPLATES[f"railfence{v}"] = t_railfence(v)
    TEMPLATES[f"haybale{v}"] = t_haybale(v)
    TEMPLATES[f"tumbleweed{v}"] = t_tumbleweed(v)
    TEMPLATES[f"snowman{v}"] = t_snowman(v)
    TEMPLATES[f"stones{v}"] = t_stones(v)
    TEMPLATES[f"sandstones{v}"] = t_stones(v + 2, "#c99a66")
    TEMPLATES[f"icestones{v}"] = t_stones(v + 4, "#b8d2ea")
    TEMPLATES[f"obsidian{v}"] = t_obsidian(v)
    TEMPLATES[f"icespike{v}"] = t_icespike(v)
for v in range(4):
    TEMPLATES[f"bush{v}"] = t_bush(v)
    TEMPLATES[f"flowers{v}"] = t_flowers(v)
    TEMPLATES[f"crystal{v}"] = t_crystal(v)
    TEMPLATES[f"rock{v}"] = t_rock(v)
    TEMPLATES[f"sandrock{v}"] = t_rock(v, "#d39a62")
    TEMPLATES[f"darkrock{v}"] = t_rock(v, "#3a3242")
    TEMPLATES[f"tulips{v}"] = t_tulips(v)
    TEMPLATES[f"drift{v}"] = t_drift(v)
    TEMPLATES[f"icerock{v}"] = t_icerock(v)
    TEMPLATES[f"presents{v}"] = t_presents(v)
for v in range(2):
    TEMPLATES[f"mushroom{v}"] = t_mushroom(v)
TEMPLATES["log0"] = t_log(0)
TEMPLATES["bones0"] = t_bones(0)
TEMPLATES["lava0"] = t_lava_pool(0)
TEMPLATES["lamp0"] = t_lamp(0)
TEMPLATES["fence0"] = t_fence(0)
TEMPLATES["barn0"] = t_barn(0)
TEMPLATES["well0"] = t_well(0)
TEMPLATES["windmill0"] = t_windmill(0)
TEMPLATES["scarecrow0"] = t_scarecrow(0)
TEMPLATES["picnic0"] = t_picnic(0)
TEMPLATES["wagon0"] = t_wagon(0)
TEMPLATES["geyser0"] = t_geyser(0)
TEMPLATES["bridge0"] = t_bridge(0)
TEMPLATES["igloo0"] = t_igloo(0)
TEMPLATES["candylamp0"] = t_candylamp(0)
TEMPLATES["sled0"] = t_sled(0)
TEMPLATES["icehole0"] = t_icehole(0)


# ---------------------------------------------------------------- layout
terrain = []      # ["block", cx, cy, cz, sx, sy, sz, mat] | ["ball", cx, cy, cz, r, mat] | ["cyl", cx, cy, cz, h, r, mat]
place = []        # [template, x, y, z, yaw, scale]
ambient = []      # [kind, cx, cy, cz, sx, sy, sz, rate]  big invisible particle volumes (WorldBuilder.buildAmbient)
signposts = []    # [x, y, z, yaw]  zone signpost (text from Config.Zones, built in WorldBuilder)
rnd = random.Random(2024)


def block(cx, cy, cz, sx, sy, sz, mat):
    terrain.append(["block", cx, cy, cz, sx, sy, sz, mat])


def ball(cx, cy, cz, r, mat):
    terrain.append(["ball", cx, cy, cz, r, mat])


def cyl(cx, cy, cz, h, r, mat):
    terrain.append(["cyl", cx, cy, cz, h, r, mat])


def outside_x(side, x, y, r, wall=HALF_W + 1):
    """Push a hill ball outward so it never bulges into the playable area (ground there must stay flat at y = 0)."""
    reach = math.sqrt(max(0.0, r * r - y * y))
    return side * max(abs(x), wall + reach)


def put(t, x, z, yaw=None, scale=1.0, y=0.0):
    place.append([t, x, y, z, rnd.uniform(0, 360) if yaw is None else yaw, scale])


def free_near_plot(x, z, pad=4):
    for px in PLOT_X:
        for pz in PLOT_Z:
            if abs(x - px) < PLOT / 2 + pad and abs(z - pz) < PLOT / 2 + pad:
                return False
    return True


# landmarks (v3) - the older random layout below is cleared around these afterwards
WINDMILL = (150, -75)
WELL = (-24, 1)
SIGNPOST = (11, 1.5)        # back arrow must not reach the front path (z < -4)
VOLCANO = (236, 462)       # backdrop beside zone 3, outside the east wall
RIVER_Z = 464              # lava river across zone 3 (bridge on the path)
POND = (-60, 644)          # frozen pond in zone 4
IGLOO = (74, 676)

# ground: playable floor top at y = 0
W_OUT = 320
block(0, -6, (BASE_Z[0] + BASE_Z[1]) / 2 - 60, W_OUT * 2, 12, (BASE_Z[1] - BASE_Z[0]) + 120, "Grass")
zone_mats = ["Grass", "Sand", "Basalt", "Snow"]
for i, (z0, z1) in enumerate(ZONES):
    block(0, -6, (z0 + z1) / 2, W_OUT * 2, 12, z1 - z0, zone_mats[i])
block(0, -6, ZONES[-1][1] + 120, W_OUT * 2, 12, 240, "Snow")

# paths (dirt) - 8 wide, aligned to the 4-stud voxel grid
block(0, -2, (BASE_Z[0] + ZONES[0][1]) / 2, 8, 4, ZONES[0][1] - BASE_Z[0], "Ground")
block(0, -2, (ZONES[1][0] + ZONES[1][1]) / 2, 8, 4, ZONES[1][1] - ZONES[1][0], "Sandstone")
block(0, -2, (ZONES[2][0] + ZONES[2][1]) / 2, 8, 4, ZONES[2][1] - ZONES[2][0], "Slate")
block(0, -2, (ZONES[3][0] + ZONES[3][1]) / 2, 8, 4, ZONES[3][1] - ZONES[3][0], "Glacier")
block(0, -2, -75, 232, 4, 8, "Ground")
block(0, -2, -8, 232, 4, 8, "Ground")

# volcano zone: lava cracks in the ground
for _ in range(14):
    x = rnd.choice([-1, 1]) * rnd.uniform(30, 112)
    z = rnd.uniform(ZONES[2][0] + 10, ZONES[2][1] - 10)
    block(round(x / 4) * 4, -2, round(z / 4) * 4, rnd.choice([8, 12, 16]), 4, rnd.choice([4, 8]), "CrackedLava")

# rolling hills outside the walls (zones 1-3 + start of zone 4; same random sequence as before)
for side in (-1, 1):
    z = BASE_Z[0] - 40
    while z < 610:
        zi = 0 if z < ZONES[0][1] else (1 if z < ZONES[1][1] else (2 if z < ZONES[2][1] else 3))
        mat = zone_mats[zi]
        r = rnd.uniform(26, 44)
        hx = side * rnd.uniform(150, 175)
        hy = rnd.uniform(-18, -6)
        if not (side == 1 and abs(z - WINDMILL[1]) < 42):  # keep the windmill clearing flat
            ball(round(outside_x(side, hx, hy, r), 2), hy, z, r, mat)
        if zi == 1 and rnd.random() < 0.5:
            sx2, sy2, sz2, sr2 = side * rnd.uniform(140, 160), rnd.uniform(-10, -4), z + 15, rnd.uniform(14, 20)
            ball(round(outside_x(side, sx2, sy2, sr2), 2), sy2, sz2, sr2, "Sandstone")
        z += rnd.uniform(24, 34)
for x in range(-200, 201, 40):  # behind the ranches
    ball(x + rnd.uniform(-8, 8), rnd.uniform(-20, -10), BASE_Z[0] - 55, rnd.uniform(30, 42), "Grass")

# stepped pyramid in the desert (outside the wall)
for i in range(7):
    s = 44 - i * 6
    block(-158, 2 + i * 4, 290, s, 4, s, "Sandstone")

# (the volcano used to stand behind zone 3 at z = 650; it now sits beside zone 3, see the v3 section)

# ---- props
# ranch area: trees between/behind plots, lamps along paths, flowers
for x in range(-110, 111, 20):
    put(rnd.choice(["oak0", "oak1", "oak2", "blossom0", "pine1"]), x + rnd.uniform(-4, 4), BASE_Z[0] + 6, scale=rnd.uniform(0.9, 1.15))
for z in range(-140, 5, 30):
    put("lamp0", 6.5, z, yaw=0)
    put("lamp0", -6.5, z + 15, yaw=0)
for x in (-60, 0, 60):
    put("lamp0", x, -70, yaw=0)
for _ in range(40):
    x, z = rnd.uniform(-115, 115), rnd.uniform(-145, 5)
    if free_near_plot(x, z, 2) and abs(x) > 6 and not (-80 < z < -70) and not (-12 < z < -4):
        put(rnd.choice(["flowers0", "flowers1", "flowers2", "flowers3", "bush0", "bush1", "mushroom0"]), x, z)

# meadow
for _ in range(70):
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(55, 116)
    z = rnd.uniform(ZONES[0][0] + 6, ZONES[0][1] - 6)
    t = rnd.choices(["oak0", "oak1", "oak2", "pine0", "pine1", "pine2", "blossom0", "blossom1", "bush0", "bush1", "bush2", "bush3",
                     "flowers0", "flowers1", "flowers2", "flowers3", "mushroom0", "mushroom1", "rock0", "rock1", "log0"],
                    weights=[4, 4, 4, 3, 3, 3, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 2, 2, 2, 2, 1])[0]
    put(t, x, z, scale=rnd.uniform(0.85, 1.2))
for _ in range(30):
    x, z = rnd.uniform(-50, 50), rnd.uniform(ZONES[0][0] + 6, ZONES[0][1] - 6)
    if abs(x) > 6:
        put(rnd.choice(["flowers0", "flowers1", "flowers2", "flowers3"]), x, z)
for _ in range(45):  # outside the wall, bigger trees for depth
    side = rnd.choice([-1, 1])
    put(rnd.choice(["oak0", "oak1", "pine0", "pine2", "blossom1"]), side * rnd.uniform(126, 150), rnd.uniform(BASE_Z[0], ZONES[0][1]), scale=rnd.uniform(1.2, 1.7))

# desert
for _ in range(45):
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(50, 116)
    z = rnd.uniform(ZONES[1][0] + 8, ZONES[1][1] - 8)
    t = rnd.choices(["cactus0", "cactus1", "cactus2", "sandrock0", "sandrock1", "sandrock2", "bones0", "palm0", "palm1"],
                    weights=[4, 4, 4, 3, 3, 3, 2, 2, 2])[0]
    put(t, x, z, scale=rnd.uniform(0.9, 1.25))
for _ in range(25):
    side = rnd.choice([-1, 1])
    put(rnd.choice(["palm0", "palm1", "cactus0", "cactus2"]), side * rnd.uniform(126, 150), rnd.uniform(ZONES[1][0], ZONES[1][1]), scale=rnd.uniform(1.2, 1.6))

# volcano
for _ in range(45):
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(45, 116)
    z = rnd.uniform(ZONES[2][0] + 8, ZONES[2][1] - 8)
    t = rnd.choices(["crystal0", "crystal1", "crystal2", "crystal3", "darkrock0", "darkrock1", "deadtree0", "deadtree1", "lava0"],
                    weights=[3, 3, 3, 3, 3, 3, 2, 2, 3])[0]
    put(t, x, z, scale=rnd.uniform(0.9, 1.3))
for _ in range(20):
    side = rnd.choice([-1, 1])
    put(rnd.choice(["crystal0", "crystal1", "crystal3", "deadtree0"]), side * rnd.uniform(126, 150), rnd.uniform(ZONES[2][0], ZONES[2][1]), scale=rnd.uniform(1.4, 2.0))

# lamps along the zone paths (zones 1-3; Frosty Peaks gets candy-cane lamps)
for z in range(ZONES[0][0] + 20, ZONES[2][1], 40):
    put("lamp0", 6.5, z, yaw=0)
    put("lamp0", -6.5, z + 20, yaw=0)

# per-plot decoration: fences on 3 sides + barn (plot centre relative, applied for every plot)
plot_props = []
for i in range(8):
    x = -21 + i * 6
    plot_props.append(["fence0", x, 0.6, -24.6, 0, 1])
for i in range(8):
    z = -21 + i * 6
    plot_props.append(["fence0", -24.6, 0.6, z, 90, 1])
    plot_props.append(["fence0", 24.6, 0.6, z, 90, 1])
plot_props.append(["barn0", -16.5, 0.6, -19.5, 0, 1])

# clouds (parts, high up)
for _ in range(16):
    put(f"cloud{_ % 4}", rnd.uniform(-260, 260), rnd.uniform(-200, 700), y=rnd.uniform(110, 150), scale=rnd.uniform(0.9, 1.6))
for v in range(4):
    TEMPLATES[f"cloud{v}"] = t_cloudish(v)


# ====================================================================== v3 additions
# (separate random generator so everything above keeps its old placement)
r2 = random.Random(31337)


def put2(t, x, z, yaw=None, scale=1.0, y=0.0):
    place.append([t, round(x, 2), y, round(z, 2), round(r2.uniform(0, 360), 1) if yaw is None else yaw, round(scale, 3)])


def face_path(x, jitter=20):
    """Yaw that turns a prop's front (-Z) toward the path at x = 0."""
    return round((90 if x > 0 else -90) + r2.uniform(-jitter, jitter), 1)


def clear_around(x, z, radius, keep=()):
    """Remove older random props that would stand inside a new landmark."""
    place[:] = [p for p in place if p[0] in keep or p[0].startswith("cloud") or math.hypot(p[1] - x, p[3] - z) > radius]


def free(x, z, radius, ignore=("cloud",)):
    for p in place:
        if p[0].startswith(ignore):
            continue
        if math.hypot(p[1] - x, p[3] - z) < radius:
            return False
    return True


def scatter(names, n, xr, zr, min_gap, ok=None, scale=(0.9, 1.2), weights=None, tries=40, mirror=True):
    """Place n props from names at random spots (both sides of the path when mirror) keeping min_gap to others."""
    done = 0
    for _ in range(n):
        for _try in range(tries):
            x = r2.uniform(*xr) * (r2.choice([-1, 1]) if mirror else 1)
            z = r2.uniform(*zr)
            if ok and not ok(x, z):
                continue
            if not free(x, z, min_gap):
                continue
            t = r2.choices(names, weights=weights)[0] if weights else r2.choice(names)
            put2(t, x, z, scale=r2.uniform(*scale))
            done += 1
            break
    return done


clear_around(*WINDMILL, 16)
clear_around(*WELL, 6)
clear_around(*SIGNPOST, 3.5)
clear_around(0, RIVER_Z, 9, keep=("lamp0",))

# ---------------------------------------------------------------- volcano backdrop (beside zone 3, outside the wall)
VX, VZ = VOLCANO
V_LAYERS, V_STEP = 20, 4
V_TOP = V_LAYERS * V_STEP


def volcano_r(h):
    return 16 + 80 * (1 - h / V_TOP) ** 1.7


for i in range(V_LAYERS):
    cyl(VX, i * V_STEP + V_STEP / 2, VZ, V_STEP, round(volcano_r(i * V_STEP), 1), "Basalt")
cyl(VX, V_TOP + 2, VZ, 4, 17, "Basalt")            # crater rim
cyl(VX, V_TOP + 3.1, VZ, 2, 12, "CrackedLava")      # lava lake
for a0 in (152, 184, 212):                          # lava flows down the side facing the play area
    a = a0
    for h in range(V_TOP - 2, 2, -3):                # overlapping balls -> one continuous glowing stream
        a += r2.uniform(-2.5, 2.5)
        rad = 3.2 + (V_TOP - h) * 0.03
        rr = volcano_r(h) - rad * 0.55
        ball(round(VX + math.cos(math.radians(a)) * rr, 1), h, round(VZ + math.sin(math.radians(a)) * rr, 1),
             round(rad, 2), "CrackedLava")
for i in range(7):                                  # rocky foothills
    a = i * math.tau / 7 + 0.3
    ball(round(VX + math.cos(a) * 74, 1), 6, round(VZ + math.sin(a) * 58, 1), 20, "Basalt")

# lava river across zone 3 (a chain of flat discs, top flush with the floor at y = 0) with a stone bridge on the path
def river_z(x):
    return RIVER_Z + 5 * math.sin(x / 23) + 2 * math.sin(x / 9 + 1.3) - 2 * math.sin(1.3)


for x in range(-116, 117, 4):
    cyl(x, -2, round(river_z(x), 1), 4, 4.5 + 0.8 * abs(math.sin(x / 13)), "CrackedLava")
    clear_around(x, river_z(x), 6, keep=("lamp0",))  # nothing stands in the lava river
put2("bridge0", 0, RIVER_Z, yaw=0)

# ---------------------------------------------------------------- Frosty Peaks (zone 4)
Z4 = ZONES[3]
PX, PZ = POND
POND_DISCS = [(-9, -3, 15), (8, 4, 14), (-1, 11, 11), (2, -10, 10), (-15, 9, 8)]   # (dx, dz, r): an organic blob
for dx, dz, r in POND_DISCS:                        # glacier rim, 3 studs wider than the ice
    cyl(PX + dx, -2, PZ + dz, 4, r + 3, "Glacier")
for dx, dz, r in POND_DISCS:                        # frozen pond: Ice terrain, top flat at y = 0
    cyl(PX + dx, -2, PZ + dz, 4, r, "Ice")
# outside-the-wall snow hills for the rest of zone 4
for side in (-1, 1):
    z = 610
    while z < 790:
        hx, hy, hr = side * r2.uniform(150, 175), r2.uniform(-18, -6), r2.uniform(26, 44)
        ball(round(outside_x(side, hx, hy, hr), 1), round(hy, 1), round(z, 1), round(hr, 1), "Snow")
        if r2.random() < 0.45:
            gx, gy, gr = side * r2.uniform(136, 150), r2.uniform(-8, -3), r2.uniform(10, 16)
            ball(round(outside_x(side, gx, gy, gr), 1), round(gy, 1), round(z + 12, 1), round(gr, 1), "Glacier")
        z += r2.uniform(24, 34)


# ice mountains behind the zone (z > 730)
def mountain(cx, cz, R, H, seed):
    """Snowy peak: stacked 4-stud discs (smooth slopes in game) with a slight random lean, a rocky foot,
    and rock outcrops / glacier patches on the side facing the play area."""
    mr = random.Random(seed)
    n = int(H / 4)
    ox = oz = 0.0
    lean = (mr.uniform(-1, 1), mr.uniform(-1, 1))

    def radius(t):
        return 2.5 + (R - 2.5) * (1 - t) ** 1.25

    for i in range(n):
        t = i / n
        ox += (lean[0] * 0.35 + mr.uniform(-0.4, 0.4))
        oz += (lean[1] * 0.35 + mr.uniform(-0.4, 0.4))
        r = radius(t) * mr.uniform(0.98, 1.02)
        cyl(round(cx + ox, 1), i * 4 + 2, round(cz + oz, 1), 4, round(r, 1), "Rock" if t < 0.2 else "Snow")
    for k in range(2):                              # rocky ridges running down the side facing the zone (-Z)
        a = mr.uniform(math.pi * 1.15, math.pi * 1.85)
        t = mr.uniform(0.6, 0.78)
        while t > 0.18:                             # overlapping balls so the terrain merges them into one ridge
            a += mr.uniform(-0.04, 0.04)
            r = radius(t)
            rad = r * 0.045 + 1.8
            ball(round(cx + ox * t + math.cos(a) * (r - rad * 0.3), 1), round(t * H, 1),
                 round(cz + oz * t + math.sin(a) * (r - rad * 0.3), 1), round(rad, 1), "Rock")
            t -= 3.0 / H


for i, (mx, mz, mR, mH) in enumerate([(-255, 845, 80, 132), (-150, 800, 62, 102), (-45, 868, 96, 174),
                                       (62, 808, 60, 110), (165, 850, 84, 144), (275, 818, 70, 114)]):
    mountain(mx, mz, mR, mH, 4000 + i)
    # a lower shoulder peak beside each one so the skyline reads as a ridge, not a row of cones
    sd = 1 if i % 2 == 0 else -1
    mountain(mx + sd * mR * 0.62, mz + mR * 0.25, mR * 0.62, mH * 0.58, 4100 + i)
for x in range(-300, 301, 50):                      # snowy foothills right behind the wall
    fy, fr = r2.uniform(-16, -8), r2.uniform(30, 40)
    fz = max(r2.uniform(768, 782), Z4[1] + 2 + math.sqrt(fr * fr - fy * fy))
    ball(x + round(r2.uniform(-10, 10), 1), round(fy, 1), round(fz, 1), round(fr, 1), "Snow")


def ok4(x, z):
    if abs(x) < 10:                                 # path + lamps
        return False
    if ((x - PX) / 31) ** 2 + ((z - PZ) / 31) ** 2 < 1:  # frozen pond (keep it open)
        return False
    if abs(x - IGLOO[0]) < 17 and abs(z - IGLOO[1]) < 15:
        return False
    return Z4[0] + 8 < z < Z4[1] - 4


put2("igloo0", IGLOO[0], IGLOO[1], yaw=90)          # entrance faces the path (-X)
put2("presents0", IGLOO[0] - 13, IGLOO[1] + 9, yaw=20)
put2("presents2", IGLOO[0] + 2, IGLOO[1] + 12, yaw=200)
put2("sled0", IGLOO[0] - 14, IGLOO[1] - 10, yaw=120)
put2("icehole0", PX - 8, PZ - 6, yaw=30)
put2("icehole0", PX + 9, PZ + 8, yaw=250)
for z in range(Z4[0] + 20, Z4[1], 40):              # candy-cane lamps along the path, hooks over the path
    put2("candylamp0", 6.5, z, yaw=180)
    if z + 20 < Z4[1]:
        put2("candylamp0", -6.5, z + 20, yaw=0)
for x, z, v in ((-26, 592, 0), (34, 612, 1), (-98, 702, 1), (100, 598, 0), (-30, 696, 0), (44, 700, 1)):
    put2("snowman%d" % v, x, z, yaw=face_path(x))  # faces the path
# snowy pines: dense along the sides, a few groves in the middle
scatter(["snowpine0", "snowpine1", "snowpine2"], 46, (54, 116), (Z4[0] + 8, Z4[1] - 4), 6.5, ok4, scale=(0.95, 1.35))
scatter(["snowpine0", "snowpine1", "snowpine2"], 14, (18, 54), (Z4[0] + 14, Z4[1] - 8), 9, ok4, scale=(0.9, 1.2))
for k in range(9):                                  # trees ring the far (west) side of the pond
    a = math.radians(100 + k * 20)
    x, z = PX + math.cos(a) * 36, PZ + math.sin(a) * 34
    if free(x, z, 5):
        put2("snowpine%d" % (k % 3), x, z, scale=r2.uniform(1.0, 1.3))
scatter(["icecrystal0", "icecrystal1", "icecrystal2"], 16, (24, 116), (Z4[0] + 10, Z4[1] - 4), 7, ok4, scale=(0.9, 1.4))
scatter(["icerock0", "icerock1", "icerock2", "icerock3"], 14, (16, 116), (Z4[0] + 8, Z4[1] - 4), 5, ok4)
scatter(["drift0", "drift1", "drift2", "drift3"], 26, (12, 116), (Z4[0] + 6, Z4[1] - 2), 6, ok4, scale=(0.8, 1.3))
scatter(["presents1", "presents3"], 3, (20, 90), (Z4[0] + 20, Z4[1] - 20), 8, ok4)
for k in range(10):                                 # snow banks around the pond
    a = k * math.tau / 10
    put2("drift%d" % (k % 4), PX + math.cos(a) * 28, PZ + math.sin(a) * 28, scale=r2.uniform(0.9, 1.3))
for z in range(Z4[0] + 14, Z4[1] - 4, 22):          # icy stepping stones beside the path
    put2("icestones%d" % (z % 2), r2.choice([-1, 1]) * r2.uniform(8.5, 9.5), z + r2.uniform(-3, 3), yaw=r2.uniform(-12, 12))
# outside the walls: big snowy pines, ice spikes and crystals
for _ in range(36):
    side = r2.choice([-1, 1])
    put2(r2.choice(["snowpine0", "snowpine1", "snowpine2", "snowpine2"]), side * r2.uniform(126, 158), r2.uniform(Z4[0] + 4, Z4[1] + 30), scale=r2.uniform(1.3, 1.9))
for _ in range(12):
    side = r2.choice([-1, 1])
    put2(r2.choice(["icespike0", "icespike1"]), side * r2.uniform(130, 165), r2.uniform(Z4[0], Z4[1] + 40), scale=r2.uniform(1.0, 1.6))
for _ in range(8):
    put2(r2.choice(["icecrystal0", "icecrystal1", "icecrystal2"]), r2.uniform(-110, 110), r2.uniform(742, 760), scale=r2.uniform(1.6, 2.4))
for _ in range(14):                                 # pines on the foothills behind the back wall
    put2(r2.choice(["snowpine0", "snowpine1", "snowpine2"]), r2.uniform(-150, 150), r2.uniform(744, 770), scale=r2.uniform(1.4, 2.0))

# ---------------------------------------------------------------- more detail in the older zones
# ranch: well, windmill, zone signpost, flower borders
put2("well0", WELL[0], WELL[1], yaw=15)
put2("windmill0", WINDMILL[0], WINDMILL[1], yaw=90, scale=1.35)
put2("haybale0", WINDMILL[0] - 9, WINDMILL[1] + 9, yaw=30)
put2("haybale1", WINDMILL[0] - 8, WINDMILL[1] - 10, yaw=80)
signposts.append([SIGNPOST[0], 0, SIGNPOST[1], 0])
for x in range(12, 116, 8):                         # tulips on the zone side of the front path
    for sd in (-1, 1):
        xx = sd * x
        if abs(xx - WELL[0]) < 6 or abs(xx - SIGNPOST[0]) < 4:
            continue
        put2("tulips%d" % r2.randrange(4), xx, -1.6, yaw=0)
for x in range(12, 116, 8):                         # tulips behind the first row of ranches
    for sd in (-1, 1):
        xx = sd * x
        if min(abs(xx - lx) for lx in (-60, 0, 60)) < 4:
            continue
        put2("tulips%d" % r2.randrange(4), xx, -68.4, yaw=0)

# meadow: tulip borders along the path, stepping stones, scarecrows, hay, picnic
lamp_z = {1: [z for z in range(ZONES[0][0] + 20, ZONES[0][1], 40)], -1: [z + 20 for z in range(ZONES[0][0] + 20, ZONES[0][1], 40)]}
for z in range(ZONES[0][0] + 7, ZONES[0][1] - 3, 7):
    for sd in (-1, 1):
        if min(abs(z - lz) for lz in lamp_z[sd]) < 4:
            continue
        put2("tulips%d" % r2.randrange(4), sd * 6.3, z, yaw=90)
for z in range(ZONES[0][0] + 16, ZONES[0][1] - 6, 26):
    put2("stones%d" % r2.randrange(2), r2.choice([-1, 1]) * r2.uniform(12, 22), z, yaw=r2.uniform(-40, 40))
for x, z in ((-74, 122), (82, 64)):
    clear_around(x, z, 4)
    put2("scarecrow0", x, z, yaw=face_path(x))
scatter(["haybale0", "haybale1"], 6, (24, 110), (ZONES[0][0] + 12, ZONES[0][1] - 10), 6)
for x, z in ((38, 150), (-36, 38)):
    if free(x, z, 4):
        put2("picnic0", x, z)

# fences flanking every arch (snowy ones at Frosty Peaks)
for zi, (z0, _z1) in enumerate(ZONES):
    for sd in (-1, 1):
        for k in range(3):
            put2("railfence%d" % (1 if zi == 3 else 0), sd * (20 + k * 8), z0 + 1.2, yaw=0)

# desert: tumbleweeds, a covered wagon, sandstone stepping stones
scatter(["tumbleweed0", "tumbleweed1"], 14, (12, 112), (ZONES[1][0] + 8, ZONES[1][1] - 8), 4, scale=(0.9, 1.3))
clear_around(30, 298, 8)
put2("wagon0", 28, 300, yaw=24)
put2("bones0", 36, 292, yaw=140)
for z in range(ZONES[1][0] + 14, ZONES[1][1] - 6, 30):
    put2("sandstones%d" % r2.randrange(2), r2.choice([-1, 1]) * r2.uniform(12, 24), z, yaw=r2.uniform(-40, 40))

# volcano: obsidian shards and lava geysers
not_river = lambda x, z: abs(z - RIVER_Z) > 12  # noqa: E731
scatter(["obsidian0", "obsidian1"], 12, (20, 112), (ZONES[2][0] + 10, ZONES[2][1] - 6), 6, not_river)
scatter(["geyser0"], 3, (30, 100), (ZONES[2][0] + 20, ZONES[2][1] - 20), 10, not_river)

# more clouds, also over Frosty Peaks and the mountains
for k in range(8):
    put2(f"cloud{k % 4}", r2.uniform(-260, 260), r2.uniform(560, 900), y=r2.uniform(115, 160), scale=r2.uniform(1.0, 1.7))

# ---------------------------------------------------------------- props outside the walls stand on the hills
def ground_y(x, z):
    top = -1e9
    for op in terrain:
        if op[-1] == "Air":
            continue
        if op[0] == "block":
            if abs(x - op[1]) <= op[4] / 2 and abs(z - op[3]) <= op[6] / 2:
                top = max(top, op[2] + op[5] / 2)
        elif op[0] == "ball":
            d2 = (x - op[1]) ** 2 + (z - op[3]) ** 2
            if d2 < op[4] ** 2:
                top = max(top, op[2] + math.sqrt(op[4] ** 2 - d2))
        elif op[0] == "cyl":
            if (x - op[1]) ** 2 + (z - op[3]) ** 2 < op[5] ** 2:
                top = max(top, op[2] + op[4] / 2)
    return top


for p in place:
    if p[0].startswith("cloud"):
        continue
    if abs(p[1]) > HALF_W + 2 or p[3] > ZONES[-1][1] + 2 or p[3] < BASE_Z[0] - 2:
        # sample a few points around the foot and use the lowest, so nothing floats on a slope
        g = min(ground_y(p[1] + dx, p[3] + dz) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)))
        p[2] = round(max(0.0, g - 0.4), 2)

# ---------------------------------------------------------------- ambient particle volumes (rates are per volume)
ambient.append(["butterflies", 0, 4, (ZONES[0][0] + ZONES[0][1]) / 2, 236, 5, ZONES[0][1] - ZONES[0][0] - 4, 9])
ambient.append(["butterflies", 0, 4, -66, 236, 5, 150, 5])
ambient.append(["dust", 0, 3, (ZONES[1][0] + ZONES[1][1]) / 2, 236, 4, ZONES[1][1] - ZONES[1][0] - 4, 8])
ambient.append(["embers", 0, 1, (ZONES[2][0] + ZONES[2][1]) / 2, 236, 2, ZONES[2][1] - ZONES[2][0] - 4, 22])
ambient.append(["embers", 0, 0.6, RIVER_Z, 232, 1, 16, 16])
ambient.append(["haze", 0, 0.6, RIVER_Z, 232, 1, 14, 6])
ambient.append(["snow", 0, 34, (Z4[0] + Z4[1]) / 2 + 2, 300, 2, Z4[1] - Z4[0] - 4, 90])
ambient.append(["plume", VX, V_TOP + 6, VZ, 10, 4, 10, 1])


def main():
    tdata = {k: v.to_json() for k, v in TEMPLATES.items()}
    # props keep their own origin at the ground: undo the recentring done by to_json
    for k, v in TEMPLATES.items():
        d = tdata[k]
        d["parts"] = [dict(p) for p in v.parts]
        d["size"] = None

    used = {p[0] for p in place} | {p[0] for p in plot_props}
    missing = used - set(tdata)
    assert not missing, "unknown templates: %s" % missing

    lines = ["-- AUTO-GENERATED by tools/design_world.py. Do not edit by hand.",
             "-- Terrain ops, decoration prop templates (same part format as CreatureModels), placements,",
             "-- ambient particle volumes and signposts.",
             "local W = {}", "", "W.TerrainColors = {"]
    for k, v in TERRAIN_COLORS.items():
        lines.append('\t%s = "%s",' % (k, v))
    lines += ["}", "", "W.Terrain = {"]
    for op in terrain:
        lines.append("\t{ %s }," % ", ".join('"%s"' % v if isinstance(v, str) else fmt(v) for v in op))
    lines += ["}", "", "W.Templates = {"]
    for k, d in tdata.items():
        if k not in used:
            continue
        lines.append("\t%s = { Fx = { %s }, Parts = {" % (k, ", ".join('"%s"' % f for f in d["fx"])))
        for p in d["parts"]:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t{ "%s", %s, "%s", 0, %s },' % (p["t"], ", ".join(vals), p["m"], fmt(p["tr"])))
        lines.append("\t} },")
    lines += ["}", "", "W.Place = {"]
    for pl in place:
        lines.append('\t{ "%s", %s },' % (pl[0], ", ".join(fmt(v) for v in pl[1:])))
    lines += ["}", "", "-- placed on every ranch plot, relative to the plot centre", "W.PlotProps = {"]
    for pl in plot_props:
        lines.append('\t{ "%s", %s },' % (pl[0], ", ".join(fmt(v) for v in pl[1:])))
    lines += ["}", "", "-- big invisible particle volumes: { kind, cx, cy, cz, sx, sy, sz, rate }", "W.Ambient = {"]
    for a in ambient:
        lines.append('\t{ "%s", %s },' % (a[0], ", ".join(fmt(v) for v in a[1:])))
    lines += ["}", "", "-- zone signposts: { x, y, z, yaw } (boards point toward +Z, text from Config.Zones)", "W.Signposts = {"]
    for s in signposts:
        lines.append("\t{ %s }," % ", ".join(fmt(v) for v in s))
    lines += ["}", "", "return W", ""]
    with open(os.path.join(ROOT, "src", "server", "WorldData.luau"), "w") as f:
        f.write("\n".join(lines))

    with open(os.path.join(ROOT, "tools", "preview", "world.json"), "w") as f:
        json.dump({"terrainColors": TERRAIN_COLORS, "terrain": terrain, "templates": tdata, "place": place,
                   "plotProps": plot_props, "plots": [[x, z] for z in PLOT_Z for x in PLOT_X], "zones": ZONES,
                   "ambient": ambient, "signposts": signposts}, f)
    deco = sum(len(tdata[p[0]]["parts"]) for p in place)
    plots_deco = 8 * sum(len(tdata[p[0]]["parts"]) for p in plot_props)
    # functional parts built in WorldBuilder: plots (base, curbs, sign, podiums), arches, gates, walls, signpost
    functional = 8 * (1 + 4 + 2 + 2 + 40) + len(ZONES) * 11 + (len(ZONES) - 1) + 4 + 1 + len(signposts) * 10 + len(ambient)
    print("terrain ops:", len(terrain), "props:", len(place), "plot props:", len(plot_props), "templates:", len(used))
    print("parts: decoration ~%d + plot decoration ~%d + functional ~%d = ~%d (budget ~14000)"
          % (deco, plots_deco, functional, deco + plots_deco + functional))


if __name__ == "__main__":
    main()
