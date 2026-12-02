#!/usr/bin/env python3
"""
Designs the map decoration and writes:
  src/server/WorldData.luau  (used by the game: terrain, prop templates, placements, ambient particle volumes)
  tools/preview/world.json   (same data for the preview renderer)

Functional pieces (plots, pads, gates, signs with text) are built in WorldBuilder.luau.
Run:  python3 tools/design_world.py      (prints a part estimate per zone - the whole map must stay under 17000 parts)
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design_creatures import Model, fmt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HALF_W = 120          # playable X half width of the zones (Config.MapHalfWidth)
BASE_Z = (-240, 10)   # ranch area z range (map v4 "Horseshoe Village", docs/MAP_v4.md)
RANCH_X = 170         # ranch area half width; invisible walls at x = +-171, z = -241
ZONES = [(10, 190), (190, 370), (370, 550), (550, 730)]   # Config.Zones ZMin/ZMax
PLOT = 50
# v1-v3 ranch layout: only used to keep drawing the same random numbers, so every zone prop keeps its place
OLD_BASE_Z0 = -150
OLD_PLOT_X = (-90, -30, 30, 90)
OLD_PLOT_Z = (-40, -110)

TERRAIN_COLORS = {
    "Grass": "#6fc94c", "LeafyGrass": "#5fb847", "Ground": "#b48a5a", "Sand": "#efd59a", "Sandstone": "#d9a46b",
    "Basalt": "#3b3343", "CrackedLava": "#ff7a1a", "Rock": "#aebfe3", "Mud": "#a8794a",
    "Slate": "#5d6470", "Cobblestone": "#dcb98e", "Snow": "#dfe9f5", "Glacier": "#9ccbee", "Ice": "#7fbfee",
    # v5 zone pass: desert ripples (Salt), mesa stripes (Limestone), volcano ash patches (Asphalt)
    "Salt": "#e6c88c", "Limestone": "#d2804a", "Asphalt": "#5a4870",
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
    m.parts[-1]["flags"] = SOLID  # pine0's trunk is only 2 long: under WorldBuilder's size rule it would not collide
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
    for p in m.parts:                     # pole and base always collide; the lantern bits at head height never snag
        p["flags"] = 8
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


# ====================================================================== v4: ranch village templates
# Part flags (written into the part's flags field, read by WorldBuilder.buildTemplate):
#   SOLID = 8: always collides (walls, trunks, posts); GHOST = 4: never collides. No flag: the template-name rules.
SOLID, GHOST = 8, 4


def solid(m, n=1):
    for p in m.parts[-n:]:
        p["flags"] = SOLID


def ghost(m, n=1):
    for p in m.parts[-n:]:
        p["flags"] = GHOST


def shade(h, k):
    """Darken (k < 1) or lighten (k > 1, towards white) a '#rrggbb' colour."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if k <= 1:
        c = [round(v * k) for v in c]
    else:
        t = min(1.0, k - 1)
        c = [round(v + (255 - v) * t) for v in c]
    return "#%02x%02x%02x" % tuple(max(0, min(255, v)) for v in c)


def mat_rx(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0], [0, c, -s], [0, s, c]]


def mat_ry(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def mat_rz(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0], [s, c, 0], [0, 0, 1]]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def euler_xyz(R):
    """Degrees (rx, ry, rz) with Rx(rx) * Ry(ry) * Rz(rz) == R (Roblox CFrame.Angles / three.js 'XYZ')."""
    b = math.asin(max(-1.0, min(1.0, R[0][2])))
    if abs(math.cos(b)) > 1e-6:
        a = math.atan2(-R[1][2], R[2][2])
        c = math.atan2(-R[0][1], R[0][0])
    else:
        a = math.atan2(R[2][1], R[1][1])
        c = 0.0
    return (round(math.degrees(a), 3), round(math.degrees(b), 3), round(math.degrees(c), 3))


VARIANTS = {
    # barn wall / roof / trim colours, accent (fence caps, sign frame), barn style, barn side (L = plot-local -X),
    # fence: picket colour or "rail" (rustic wooden rails)
    "red":   dict(body="#dc343b", roof="#f7f2ea", trim="#ffffff", accent="#ff3b48", style="gambrel", side="L", fence="#ffffff"),
    "sky":   dict(body="#4da6f5", roof="#f7f2ea", trim="#ffffff", accent="#2f8ff5", style="cupola", side="R", fence="#ffffff"),
    "sunny": dict(body="#ffd03a", roof="#ff5f33", trim="#ffffff", accent="#ff8a1f", style="gable", side="L", fence="rail"),
    "berry": dict(body="#f46aae", roof="#f7f2ea", trim="#ffffff", accent="#ff4fa3", style="gambrel", side="R", fence="#ffd9ec"),
    "mint":  dict(body="#4fd69a", roof="#f7f2ea", trim="#ffffff", accent="#19c27e", style="cupola", side="R", fence="#ffffff"),
    "peach": dict(body="#ffac70", roof="#faf0dc", trim="#ffffff", accent="#ff7f2a", style="gambrel", side="L", fence="rail"),
    "grape": dict(body="#b07eec", roof="#ffc935", trim="#ffffff", accent="#a85cff", style="cupola", side="R", fence="#ece0ff"),
    "cream": dict(body="#fbf0d9", roof="#e2363d", trim="#e2363d", accent="#e2363d", style="gable", side="L", fence="#fff6e4"),
}
VARIANT_ORDER = ["red", "sky", "sunny", "berry", "mint", "peach", "grape", "cream"]


def roof_slab(m, p0, p1, depth, color, t=0.45, ext0=0.0, ext1=0.0):
    """A roof plank lying on the 2D profile segment p0 -> p1 (x, y; ridge along Z), outward normal up."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    a = (p0[0] - ux * ext0, p0[1] - uy * ext0)
    b = (p1[0] + ux * ext1, p1[1] + uy * ext1)
    nx, ny = -uy, ux
    cx, cy = (a[0] + b[0]) / 2 + nx * t / 2, (a[1] + b[1]) / 2 + ny * t / 2
    m.B((L + ext0 + ext1, t, depth), (cx, cy, 0), color, (0, 0, math.degrees(math.atan2(dy, dx))), m="WoodPlanks")


def t_farmbarn(c):
    """Chunky farm barn, doors on +Z (faces the lawn). Origin at the ground centre. ~13 x 9 footprint."""
    m = Model()
    W, D, H = 13.0, 9.0, 6.0
    A = W / 2
    base = 0.45
    top = base + H
    body, roof, trim = c["body"], c["roof"], c["trim"]
    door = shade(body, 0.7)
    m.B((W + 0.5, base, D + 0.5), (0, base / 2, 0), "#9b9ba8", m="Cobblestone")
    solid(m)
    m.B((W, H, D), (0, base + H / 2, 0), body, m="WoodPlanks")
    solid(m)
    if c["style"] == "gambrel":
        kx, kh, rh = 4.4, 2.9, 4.6           # knee (x, height above the walls), ridge height
        m.B((2 * kx, kh, D), (0, top + kh / 2, 0), body, m="WoodPlanks")
        for sd in (-1, 1):
            m.W((D, kh, A - kx), (sd * (A + kx) / 2, top + kh / 2, 0), body, (0, -sd * 90, 0), m="WoodPlanks")
            m.W((D, rh - kh, kx), (sd * kx / 2, top + kh + (rh - kh) / 2, 0), body, (0, -sd * 90, 0), m="WoodPlanks")
        prof = [(-A, top), (-kx, top + kh), (0, top + rh), (kx, top + kh), (A, top)]
        ridge = top + rh
    else:
        rh = 4.3
        for sd in (-1, 1):
            m.W((D, rh, A), (sd * A / 2, top + rh / 2, 0), body, (0, -sd * 90, 0), m="WoodPlanks")
        prof = [(-A, top), (0, top + rh), (A, top)]
        ridge = top + rh
    for i in range(len(prof) - 1):
        first, last = i == 0, i == len(prof) - 2
        roof_slab(m, prof[i], prof[i + 1], D + 1.1, roof, ext0=0.8 if first else 0.0, ext1=0.8 if last else 0.0)
    m.C(D + 1.2, 0.7, (0, ridge + 0.3, 0), shade(roof, 0.82), axis="z", m="WoodPlanks")
    # front: big double doors with X braces, trim, hay loft
    zf = D / 2
    m.B((5.6, 4.9, 0.2), (0, base + 2.45, zf + 0.05), trim, m="Wood")
    for sd in (-1, 1):
        m.B((2.5, 4.4, 0.22), (sd * 1.33, base + 2.2, zf + 0.13), door, m="WoodPlanks")
    for sd in (-1, 1):
        for k in (-1, 1):
            m.B((0.24, 4.9, 0.1), (sd * 1.33, base + 2.2, zf + 0.26), trim, (0, 0, k * 29), m="Wood")
    ly = top + (1.7 if c["style"] == "gambrel" else 1.35)
    m.B((2.3, 2.0, 0.2), (0, ly, zf + 0.05), trim, m="Wood")
    m.B((1.7, 1.4, 0.24), (0, ly, zf + 0.09), "#ffd76a", m="Neon", tr=0.15)
    for sd in (-1, 1):
        m.B((0.4, H, 0.4), (sd * (A - 0.05), base + H / 2, zf + 0.02), trim, m="Wood")
    # back: a small X-braced door in a trim frame, a hay-loft window and corner trim (seen from the farm loop)
    m.B((2.7, 3.8, 0.16), (-2.6, base + 1.9, -zf - 0.03), trim, m="Wood")
    m.B((2.2, 3.4, 0.2), (-2.6, base + 1.7, -zf - 0.1), door, m="WoodPlanks")
    for k in (-1, 1):
        m.B((0.2, 3.9, 0.08), (-2.6, base + 1.7, -zf - 0.22), trim, (0, 0, k * 33), m="Wood")
    m.B((1.6, 1.4, 0.2), (2.4, base + 4.0, -zf - 0.05), trim, m="Wood")
    for sd in (-1, 1):
        m.B((0.4, H, 0.4), (sd * (A - 0.05), base + H / 2, -zf - 0.02), trim, m="Wood")
    if c["style"] == "cupola":
        m.B((1.9, 1.7, 1.9), (0, ridge + 1.0, 0), trim, m="WoodPlanks")
        m.E((2.6, 1.8, 2.6), (0, ridge + 2.0, 0), roof, m="WoodPlanks")
    return m


def t_picket(c):
    """12-stud fence section along X (no posts; see t_picketpost): pickets in the farm's colour, or rustic rails.
    Origin at the ground centre."""
    m = Model()
    if c["fence"] == "rail":
        for y in (0.9, 1.9):
            m.C(12.0, 0.42, (0, y, 0), "#a8743f", axis="x", m="Wood")
        solid(m, 2)
        return m
    w = c["fence"]
    for i in range(7):
        x = -6 + 12 * (i + 0.5) / 7
        m.B((0.5, 2.25, 0.2), (x, 1.12, 0), w, m="Wood")
    for y in (0.7, 1.65):
        m.B((12.0, 0.26, 0.14), (0, y, 0.17), w, m="Wood")
    solid(m, 9)
    return m


def t_picketpost(c):
    m = Model()
    if c["fence"] == "rail":
        m.C(2.8, 0.7, (0, 1.4, 0), "#8b5a33", m="Wood")
        solid(m)
        m.E((0.8, 0.5, 0.8), (0, 2.85, 0), c["accent"])
        return m
    m.B((0.62, 2.85, 0.62), (0, 1.42, 0), c["fence"], m="Wood")
    solid(m)
    m.E(0.85, (0, 3.0, 0), c["accent"])
    return m


def t_wheat(v, w=10.0, d=9.0):
    """Little wheat field: soil and rows of golden wheat."""
    m = Model()
    m.B((w, 0.3, d), (0, 0.15, 0), "#8a6338", m="Sand")
    rows = 5
    for r in range(rows):
        z = -d / 2 + d * (r + 0.5) / rows
        m.E((w - 0.8, 1.9, d / rows * 0.8), (0, 0.9, z), ["#f2c94c", "#e9bb3a"][r % 2], m="Grass")
    return m


def t_silo(c):
    m = Model()
    wall = c.get("silo", "#f4f1ea")
    m.C(12.0, 5.0, (0, 6.0, 0), wall, m="Concrete")
    solid(m)
    m.E((5.3, 3.6, 5.3), (0, 12.0, 0), c["roof"], m="Metal")
    for y in (3.4, 8.4):
        m.C(0.35, 5.14, (0, y, 0), c["accent"])
    m.B((0.9, 11.0, 0.16), (0, 5.8, 2.56), "#5b5b66", m="Metal")
    return m


def t_vane(v):
    """Weather vane; spins about its own Y (pivot at the pin base)."""
    m = Model()
    gold, dark = "#ffc933", "#34343e"
    m.C(2.2, 0.16, (0, 1.1, 0), dark, m="Metal")
    m.E(0.45, (0, 2.0, 0), gold, m="Metal")
    m.B((2.8, 0.13, 0.13), (0, 2.45, 0), dark, m="Metal")
    m.B((0.6, 0.13, 0.6), (1.45, 2.45, 0), gold, (0, 45, 0), m="Metal")
    m.B((0.75, 0.6, 0.08), (-1.3, 2.5, 0), gold, m="Metal")
    if v == 1:  # rooster on the signpost vane
        m.E((0.9, 0.75, 0.16), (0.1, 3.0, 0), "#e63946")
        m.E((0.35, 0.35, 0.18), (0.55, 3.35, 0), "#e63946")
    return m


def t_pinwheel(v):
    """Toy pinwheel head; spins about its own Z (pivot at the hub)."""
    m = Model()
    pal = [["#ff4d6d", "#ffd23f", "#3fa7ff", "#5ee07a"], ["#ff8a3d", "#c77dff", "#ffd23f", "#2ec4f0"],
           ["#ff5fa8", "#ffffff", "#ff5fa8", "#ffffff"]][v % 3]
    for k in range(4):
        a = math.radians(k * 90 + 20)
        ca, sa = math.cos(a), math.sin(a)
        m.B((1.35, 0.62, 0.06), (ca * 0.74 - sa * 0.2, sa * 0.74 + ca * 0.2, 0), pal[k], (0, 0, math.degrees(a)))
    m.E((0.36, 0.36, 0.3), (0, 0, 0), "#ffffff")
    return m


def t_flowerbed(v, w=5.4, d=3.0, sticks=((-1.6, 0.0), (1.6, 0.0))):
    """Raised wooden flower bed with pinwheel sticks (pinwheel heads are separate Spin models at stick top)."""
    m = Model()
    rnd = random.Random(2100 + v)
    wood = "#a36a3a"
    pal = [["#ff4f7b", "#ffd23f", "#ffffff"], ["#3f8cff", "#8fd3ff", "#ffffff"], ["#c77dff", "#ff9ec7", "#ffe066"],
           ["#ff6b3d", "#ffd23f", "#ff4f7b"]][v % 4]
    for sd in (-1, 1):
        m.B((w + 0.4, 0.7, 0.3), (0, 0.35, sd * d / 2), wood, m="WoodPlanks")
        m.B((0.3, 0.7, d), (sd * w / 2, 0.35, 0), wood, m="WoodPlanks")
    m.E((w - 0.2, 1.0, d - 0.3), (0, 0.6, 0), "#46a83a", m="Grass")
    n = int(w * 1.5)
    for i in range(n):
        x = -w / 2 + 0.6 + (w - 1.2) * (i + 0.5) / n + rnd.uniform(-0.2, 0.2)
        z = rnd.uniform(-d / 2 + 0.6, d / 2 - 0.6)
        m.E(0.62, (x, 1.12 + rnd.uniform(-0.1, 0.12), z), pal[i % len(pal)])
    for sx, sz in sticks:
        m.C(3.0, 0.13, (sx, 1.5, sz), "#f5f5f5")
    return m


def t_posy(v):
    """Cheap flower cluster: a leafy mound with five blooms."""
    m = Model()
    rnd = random.Random(2200 + v)
    pal = [["#ff4f7b", "#ffd23f"], ["#7fb8ff", "#ffffff"], ["#ffffff", "#ffd23f"], ["#c18cff", "#ffe066"],
           ["#ff8a3d", "#ff4f7b"], ["#ff9ec7", "#ffffff"]][v % 6]
    m.E((2.4, 0.9, 2.0), (0, 0.25, 0), ["#4fae3f", "#5cbc48", "#45a03a"][v % 3], m="Grass")
    for k in range(5):
        a = k * math.tau / 5 + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(0.35, 0.8)
        m.E(0.52, (math.cos(a) * r, 0.75 + rnd.uniform(-0.05, 0.15), math.sin(a) * r * 0.8), pal[k % 2])
    return m


def t_clover(v):
    m = Model()
    rnd = random.Random(2300 + v)
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.4, 0.4)
        m.E((2.6, 0.5, 2.1), (math.cos(a) * 1.0, 0.1, math.sin(a) * 1.0), ["#3f9a36", "#4caf43", "#368f30"][k], (0, rnd.uniform(0, 180), 0), m="Grass")
    for k in range(3):
        a = rnd.uniform(0, math.tau)
        m.E(0.42, (math.cos(a) * 1.2, 0.42, math.sin(a) * 1.2), ["#ffffff", "#ffb3d1", "#ffffff"][k])
    return m


def t_shroom(v):
    m = Model()
    caps = ["#e63946", "#ff8a3d", "#c77dff"][v % 3]
    for i, (x, z, s) in enumerate(((0, 0, 1.0), (0.9, 0.5, 0.65))):
        m.C(0.9 * s, 0.42 * s, (x, 0.45 * s, z), "#f5ecd9")
        m.E((1.4 * s, 0.85 * s, 1.4 * s), (x, 0.98 * s, z), caps)
    return m


def t_haystack(v):
    m = Model()
    m.E((4.6, 5.0, 4.6), (0, 1.2, 0), "#f2c64f", m="Grass")
    m.E((2.4, 1.8, 2.4), (0, 3.55, 0), "#e8b941", m="Grass")
    if v == 1:
        m.C(0.35, 4.62, (0, 1.6, 0), "#c8962e")
    return m


def t_haycart(v):
    m = Model()
    wood, dark = "#b07a44", "#6b4423"
    m.B((3.2, 0.5, 5.0), (0, 1.55, 0), wood, m="WoodPlanks")
    solid(m)
    for sd in (-1, 1):
        m.B((0.25, 0.9, 5.0), (sd * 1.55, 2.1, 0), wood, m="WoodPlanks")
    for sd in (-1, 1):
        m.C(0.35, 2.4, (sd * 1.8, 1.2, -0.6), dark, axis="x", m="Wood")
    m.seg((-0.8, 1.5, 2.5), (-0.8, 0.9, 5.0), 0.22, dark, m="Wood")
    m.seg((0.8, 1.5, 2.5), (0.8, 0.9, 5.0), 0.22, dark, m="Wood")
    m.E((3.0, 2.0, 4.6), (0, 2.4, 0), "#f2c64f", m="Grass")
    return m


def t_coop(v):
    """Chicken coop on little stilts, door and ramp on +Z."""
    m = Model()
    wall = ["#fff5e6", "#ffd6e6"][v % 2]
    roof = ["#e2363d", "#4da6f5"][v % 2]
    for sx in (-1.9, 1.9):
        for sz in (-1.4, 1.4):
            m.B((0.3, 0.9, 0.3), (sx, 0.45, sz), "#7a4b2a", m="Wood")
    m.B((4.4, 2.6, 3.4), (0, 2.2, 0), wall, m="WoodPlanks")
    solid(m)
    m.W((4.9, 1.5, 2.0), (0, 4.25, -1.0), roof, (0, 0, 0), m="WoodPlanks")
    m.W((4.9, 1.5, 2.0), (0, 4.25, 1.0), roof, (0, 180, 0), m="WoodPlanks")
    m.B((1.1, 1.25, 0.1), (0.8, 1.75, 1.74), "#4a2e1a")
    m.B((1.0, 0.14, 2.3), (0.8, 0.55, 2.7), "#a36a3a", (-24, 0, 0), m="WoodPlanks")
    m.B((0.9, 0.7, 0.1), (-1.0, 2.6, 1.74), "#ffd76a", m="Glass")
    m.B((1.3, 1.1, 1.4), (2.85, 1.7, 0), wall, m="WoodPlanks")
    m.B((1.5, 0.15, 1.6), (2.9, 2.32, 0), roof, (0, 0, -12))
    return m


def t_hive(v):
    m = Model()
    m.B((1.9, 0.5, 1.9), (0, 0.25, 0), "#8b5a33", m="Wood")
    for i in range(3):
        m.B((1.7, 0.7, 1.7), (0, 0.85 + i * 0.7, 0), "#ffd23f" if i % 2 == 0 else "#fff4d6", m="WoodPlanks")
    m.B((2.15, 0.32, 2.15), (0, 2.66, 0), "#f7f2ea", m="WoodPlanks")
    m.B((0.8, 0.2, 0.06), (0, 0.66, 0.86), "#3a2a1a")
    return m


def t_veggies(v, w=9.0, d=7.0):
    """Veggie garden: a soil bed with three rows (cabbages, carrots, lettuce/beets)."""
    m = Model()
    rnd = random.Random(2400 + v)
    m.B((w, 0.35, d), (0, 0.17, 0), "#7a5232", m="Sand")
    rows = 3
    for r in range(rows):
        z = -d / 2 + d * (r + 0.5) / rows
        m.B((w - 0.6, 0.3, 1.0), (0, 0.45, z), "#5e3d24", m="Sand")
        n = max(3, int(w / 2.2))
        for i in range(n):
            x = -w / 2 + 0.9 + (w - 1.8) * i / (n - 1) + rnd.uniform(-0.15, 0.15)
            if r == 0:
                m.E((1.15, 0.85, 1.15), (x, 0.95, z), "#7bd95a", m="Grass")
            elif r == 1:
                m.E((0.55, 0.3, 0.55), (x, 0.68, z), "#ff8a1f")
                m.E((0.5, 0.95, 0.5), (x, 1.15, z), "#4fbf3a", m="Grass")
            else:
                m.E((0.95, 0.65, 0.95), (x, 0.85, z), "#b8e65c" if v % 2 == 0 else "#a3348f", m="Grass")
    return m


def t_pumpkins(v):
    m = Model()
    rnd = random.Random(2500 + v)
    spots = [(0, 0, 1.0), (1.8, 0.9, 0.8), (-1.5, 1.2, 0.7)]
    for x, z, s in spots:
        m.E((1.9 * s, 1.35 * s, 1.9 * s), (x, 0.6 * s, z), "#ff8a1f")
        m.C(0.45 * s, 0.22 * s, (x, 1.32 * s, z), "#4f8a2c", r=(0, 0, 80 + rnd.uniform(-10, 10)))
    for k in range(2):
        a = rnd.uniform(0, math.tau)
        m.E((1.6, 0.18, 1.1), (math.cos(a) * 1.4, 0.12, math.sin(a) * 1.4), "#3f9a36", (0, rnd.uniform(0, 180), 0), m="Grass")
    return m


def t_sunflowers(v):
    """Three tall sunflowers, heads facing -Z."""
    m = Model()
    rnd = random.Random(2600 + v)
    for k, x in enumerate((-1.3, 0.0, 1.3)):
        h = rnd.uniform(3.6, 4.8)
        z = rnd.uniform(-0.4, 0.4)
        m.C(h, 0.22, (x, h / 2, z), "#4f9a32")
        m.E((1.0, 0.12, 0.5), (x + 0.4, h * 0.5, z), "#4fae3f", (0, 0, 20))
        m.C(0.3, 1.8, (x, h, z - 0.1), "#ffd21f", axis="z")
        m.C(0.34, 0.85, (x, h, z - 0.18), "#6b3e1e", axis="z")
    return m


def t_fruittree(v):
    m = Model()
    wood = "#8b5a33"
    canopy = [["#4fae3f", "#5fc24a", "#3f9a36"], ["#5cbc48", "#6fcf52", "#4fae3f"], ["#ffb7d5", "#ff9ec7", "#ffc9e0"]][v % 3]
    fruit = ["#ff4b4b", "#ffa63d", "#ffffff"][v % 3]
    m.C(3.2, 0.75, (0, 1.6, 0), wood, m="Wood")
    solid(m)
    m.E((3.8, 3.1, 3.8), (0, 4.0, 0), canopy[0], m="Grass")
    m.E((2.5, 2.2, 2.5), (1.1, 4.9, 0.4), canopy[1], m="Grass")
    m.E((2.6, 2.2, 2.6), (-0.9, 4.7, -0.6), canopy[2], m="Grass")
    rnd = random.Random(2700 + v)
    for k in range(4):
        a = k * math.tau / 4 + rnd.uniform(-0.4, 0.4)
        m.E(0.48, (math.cos(a) * 1.75, 3.6 + rnd.uniform(0, 1.2), math.sin(a) * 1.75), fruit)
    return m


def t_bigoak(v):
    m = Model()
    wood = "#7a4b2a"
    m.C(7.5, 2.5, (0, 3.75, 0), wood, m="Wood")
    solid(m)
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        m.E((2.6, 1.0, 1.2), (math.cos(a) * 1.3, 0.3, math.sin(a) * 1.3), wood, (0, -math.degrees(a), 0), m="Wood")
    m.seg((0, 6.0, 0), (2.6, 8.4, 0.6), 1.0, wood, m="Wood")
    m.seg((0, 6.4, 0), (-2.4, 8.6, -0.8), 0.9, wood, m="Wood")
    greens = ["#4fae3f", "#5fc24a", "#3f9a36", "#58b845"]
    blobs = [(0, 10.6, 0, 8.4), (3.2, 9.6, 1.0, 6.0), (-3.2, 9.8, -0.8, 6.2), (0.6, 12.6, 0.6, 5.6),
             (-1.0, 9.4, 3.0, 5.4), (1.2, 9.6, -3.0, 5.4)]
    for i, (x, y, z, d) in enumerate(blobs):
        m.E((d, d * 0.82, d), (x, y, z), greens[i % 4], m="Grass")
    rnd = random.Random(2800)
    for k in range(6):
        a = rnd.uniform(0, math.tau)
        m.E(0.6, (math.cos(a) * 4.0, 9.0 + rnd.uniform(0, 3.0), math.sin(a) * 4.0), "#ff4b4b")
    return m


def t_bench(v):
    m = Model()
    wood, iron = "#c07a3e", "#3a3a44"
    m.B((4.2, 0.3, 1.3), (0, 1.3, 0), wood, m="WoodPlanks")
    solid(m)
    m.B((4.2, 1.0, 0.25), (0, 2.05, 0.6), wood, (-8, 0, 0), m="WoodPlanks")
    for sd in (-1, 1):
        m.B((0.3, 1.3, 1.3), (sd * 1.85, 0.65, 0.05), iron, m="Metal")
    return m


def t_tub(v):
    m = Model()
    pal = [["#ff4f7b", "#ffd23f"], ["#c77dff", "#ffffff"], ["#ff8a3d", "#ffe066"], ["#3f8cff", "#ff9ec7"]][v % 4]
    m.C(1.3, 2.3, (0, 0.65, 0), "#a36a3a", m="WoodPlanks")
    m.C(0.25, 2.4, (0, 0.9, 0), "#4a4a55", m="Metal")
    m.E((2.2, 1.1, 2.2), (0, 1.45, 0), "#4fae3f", m="Grass")
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        m.E(0.62, (math.cos(a) * 0.55, 1.95, math.sin(a) * 0.55), pal[k % 2])
    return m


def t_lilypads(v):
    """Lily pads floating on the water (origin at the water surface)."""
    m = Model()
    rnd = random.Random(2900 + v)
    for k in range(4):
        a = k * math.tau / 4 + rnd.uniform(-0.5, 0.5)
        r = rnd.uniform(1.0, 2.2)
        d = rnd.uniform(1.4, 2.0)
        m.C(0.1, d, (math.cos(a) * r, 0.03, math.sin(a) * r), "#3fae4f")
    for k in range(2):
        a = rnd.uniform(0, math.tau)
        m.E((0.6, 0.45, 0.6), (math.cos(a) * 1.4, 0.25, math.sin(a) * 1.4), ["#ff8fc7", "#ffffff"][k])
    return m


def t_reeds(v):
    m = Model()
    rnd = random.Random(3000 + v)
    for k in range(5):
        h = rnd.uniform(2.2, 3.6)
        x, z = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8)
        m.C(h, 0.16, (x, h / 2 - 0.6, z), "#5aa83a", r=(0, rnd.uniform(0, 180), 90 + rnd.uniform(-8, 8)))
        if k < 2:
            m.C(0.8, 0.34, (x, h - 0.5, z), "#7a4b2a")
    return m


def t_duckhouse(v):
    m = Model()
    m.C(0.3, 3.0, (0, 0.05, 0), "#a36a3a", m="WoodPlanks")
    m.B((1.7, 1.3, 1.5), (0, 0.85, 0), "#ffe36b", m="WoodPlanks")
    m.W((2.1, 0.8, 1.0), (0, 1.9, -0.5), "#e2363d", (0, 0, 0), m="WoodPlanks")
    m.W((2.1, 0.8, 1.0), (0, 1.9, 0.5), "#e2363d", (0, 180, 0), m="WoodPlanks")
    m.C(0.12, 0.7, (0, 0.75, 0.76), "#3a2a1a", axis="z")
    return m


def t_dock(v):
    """Little wooden dock; origin at the shore end, runs along +Z over the water."""
    m = Model()
    wood = "#b07a44"
    m.B((2.6, 0.3, 6.5), (0, 0.35, 3.0), wood, m="WoodPlanks")
    solid(m)
    for sx in (-1.15, 1.15):
        for sz in (1.2, 6.0):
            m.C(2.0, 0.4, (sx, 0.0, sz), "#7a4b2a", m="Wood")
    m.C(0.5, 0.5, (1.0, 0.75, 5.9), "#7a4b2a", m="Wood")
    return m


def t_fountain(v):
    m = Model()
    stone, light, water = "#b5b5c3", "#e6e6ee", "#45c3ff"
    m.C(1.1, 10.0, (0, 0.55, 0), stone, m="Cobblestone")
    solid(m)
    m.C(0.3, 10.6, (0, 1.2, 0), light, m="Marble")
    solid(m)
    m.C(0.14, 9.1, (0, 1.33, 0), water, m="Glass", tr=0.12)
    ghost(m)
    m.C(2.6, 1.7, (0, 2.6, 0), light, m="Marble")
    solid(m)
    m.C(0.55, 4.6, (0, 3.95, 0), light, m="Marble")
    m.C(0.12, 3.9, (0, 4.25, 0), water, m="Glass", tr=0.12)
    ghost(m)
    m.C(1.3, 0.75, (0, 4.95, 0), light, m="Marble")
    m.E((1.1, 0.8, 1.1), (0, 5.75, 0), "#9be9ff", m="Neon")
    m.fx.append("fountain")
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        m.E(0.7, (math.cos(a) * 5.05, 1.6, math.sin(a) * 5.05), "#ffc933", m="Metal")
    return m


def t_spawnrose(v):
    m = Model()
    m.C(0.12, 9.6, (0, 0.06, 0), "#f2ead6", m="Marble")
    m.C(0.14, 7.4, (0, 0.07, 0), "#5bb8ff", m="Marble")
    for a in (0, 90):
        m.B((7.2, 0.16, 1.1), (0, 0.08, 0), "#ffcc33", (0, a + 45, 0), m="Marble")
    ghost(m, 4)
    return m


def t_buntpole(v):
    m = Model()
    m.C(9.6, 0.42, (0, 4.8, 0), "#f7f2ea", m="Wood")
    solid(m)
    m.E(0.62, (0, 9.7, 0), "#ffc933", m="Metal")
    return m


def t_pennant(v):
    """Little flag on a bunting pole top; Sway model pivoted at the pole top."""
    m = Model()
    col = ["#ff4d6d", "#3fa7ff", "#ffd23f", "#5ee07a"][v % 4]
    m.C(1.6, 0.14, (0, 0.8, 0), "#f7f2ea", m="Wood")
    m.W((0.08, 1.0, 1.9), (0, 1.15, 0.95), col, (0, 0, 0), m="Fabric")
    return m


def t_hedge(v):
    m = Model()
    m.B((5.4, 2.4, 2.6), (0, 1.2, 0), ["#3f9a36", "#46a83c"][v % 2], m="Grass")
    solid(m)
    for x in (-1.4, 1.4):
        m.E((3.0, 1.5, 2.6), (x, 2.4, 0), ["#4fae3f", "#5cbc48"][v % 2], m="Grass")
    return m


def t_windmillbody(v):
    """Windmill tower without its sails; the hub sits on +Z (windmillrotor0 is placed there)."""
    m = Model()
    body, roof, wood = "#f6eedd", "#c8413a", "#6e4426"
    m.C(6.0, 9.2, (0, 3.0, 0), body, m="Concrete")
    solid(m)
    m.C(6.0, 7.8, (0, 9.0, 0), body, m="Concrete")
    solid(m)
    m.C(4.4, 6.6, (0, 14.2, 0), body, m="Concrete")
    m.C(0.5, 7.4, (0, 16.4, 0), roof, m="WoodPlanks")
    m.E((7.0, 5.4, 7.0), (0, 17.1, 0), roof, m="WoodPlanks")
    m.B((2.4, 3.6, 0.5), (0, 1.8, 4.45), wood, m="WoodPlanks")
    m.B((1.3, 1.5, 0.3), (0, 8.6, 3.85), "#9fd3ff", m="Glass")
    m.B((1.1, 1.3, 0.3), (2.6, 12.0, 2.2), "#9fd3ff", (0, -45, 0), m="Glass")
    m.C(1.8, 1.0, (0, 15.6, 3.6), wood, axis="z", m="Wood")
    return m


WINDMILL_HUB = (0.0, 15.6, 4.6)


def t_windmillrotor(v):
    """Windmill sails; Spin about its own Z (pivot at the hub)."""
    m = Model()
    wood, sail = "#6e4426", "#fffaf0"
    m.E(1.3, (0, 0, 0.2), "#4a2e1a", m="Wood")
    for k in range(4):
        a = math.radians(30 + k * 90)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        rot = (0, 0, math.degrees(a) - 90)
        m.B((0.36, 8.2, 0.26), (dx * 4.3, dy * 4.3, 0.15), wood, rot, m="Wood")
        m.B((1.9, 5.6, 0.1), (dx * 5.0 + px * 1.05, dy * 5.0 + py * 1.05, 0.2), sail, rot, m="Fabric")
    return m


def t_millhut(v):
    """Watermill hut; its wheel side faces +Z."""
    m = Model()
    m.B((7.2, 0.6, 6.2), (0, 0.3, 0), "#9b9ba8", m="Cobblestone")
    solid(m)
    m.B((6.4, 4.6, 5.4), (0, 2.9, 0), "#f4ead6", m="Concrete")
    solid(m)
    for sd in (-1, 1):
        m.W((7.4, 2.6, 3.4), (0, 6.5, sd * 1.7), "#8c5434", (0, 0 if sd < 0 else 180, 0), m="WoodPlanks")
    m.B((1.5, 2.6, 0.2), (-1.6, 1.9, 2.75), "#7a4b2a", m="WoodPlanks")
    m.B((1.2, 1.1, 0.2), (1.4, 3.3, 2.75), "#9fd3ff", m="Glass")
    m.B((1.0, 2.6, 1.0), (2.2, 7.0, -1.0), "#9b9ba8", m="Cobblestone")
    return m


def t_millwheel(v):
    """Water wheel; Spin about its own X (the axle, pivot at the axle centre)."""
    m = Model()
    wood, dark = "#a36a3a", "#6b4423"
    m.C(3.6, 0.5, (-1.2, 0, 0), dark, axis="x", m="Wood")
    for sx in (-0.85, 0.85):
        m.C(0.25, 6.4, (sx, 0, 0), wood, axis="x", m="WoodPlanks")
    m.C(2.0, 1.3, (0, 0, 0), dark, axis="x", m="Wood")
    for k in range(8):
        a = k * 45
        r = math.radians(a)
        m.B((1.5, 0.22, 1.3), (0, math.sin(r) * 3.05, math.cos(r) * 3.05), wood, (a, 0, 0), m="WoodPlanks")
    return m


def t_trough(v):
    m = Model()
    m.B((2.8, 0.9, 1.1), (0, 0.45, 0), "#a36a3a", m="WoodPlanks")
    m.B((2.5, 0.08, 0.8), (0, 0.88, 0), "#45c3ff", m="Glass")
    return m


def t_sacks(v):
    m = Model()
    for x, z, s in ((0, 0, 1.0), (1.1, 0.3, 0.85), (0.5, -0.9, 0.8)):
        m.E((1.1 * s, 1.4 * s, 0.9 * s), (x, 0.6 * s, z), "#e8d8b0", m="Fabric")
    return m


def t_curb(gaps, r=18.45, piece=3.0):
    """Low stone curb ring around the village square (origin at its centre); gaps = [(compass deg, half width)]."""
    m = Model()
    blocked = []
    for a, hw in gaps:
        da = math.degrees(math.asin(min(1.0, hw / r)))
        blocked.append((a - da, a + da))
    step = math.degrees(piece / r)
    a = 0.0
    while a < 360:
        mid = a + step / 2
        if not any(lo <= mid <= hi or lo <= mid - 360 <= hi or lo <= mid + 360 <= hi for lo, hi in blocked):
            rad = math.radians(mid)
            m.B((piece + 0.05, 0.55, 0.9), (r * math.sin(rad), 0.27, r * math.cos(rad)), "#f2dfb8", (0, mid, 0), m="Cobblestone")
        a += step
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
r6 = random.Random(6060)  # round-3 polish only (seams, backdrop hills, knolls, transition decor): every older prop keeps its place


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


# landmarks (v3) - the older random layout below is cleared around these afterwards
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

# paths (dirt) - 8 wide, aligned to the 4-stud voxel grid (the ranch village lanes are in the v4 section)
block(0, -2, (ZONES[0][0] + ZONES[0][1]) / 2, 8, 4, ZONES[0][1] - ZONES[0][0], "Ground")
block(0, -2, (ZONES[1][0] + ZONES[1][1]) / 2, 8, 4, ZONES[1][1] - ZONES[1][0], "Sandstone")
block(0, -2, (ZONES[2][0] + ZONES[2][1]) / 2, 8, 4, ZONES[2][1] - ZONES[2][0], "Slate")
block(0, -2, (ZONES[3][0] + ZONES[3][1]) / 2, 8, 4, ZONES[3][1] - ZONES[3][0], "Glacier")

# feathered zone seams (round-3 polish): ground-flush discs of the next zone's ground poke up to 10 studs into the
# previous zone and the other way round, so no zone change is one ruler-straight colour edge. The arch footprint
# (|x| < 16) stays clean; the ground stays flat (creatures still wander everywhere). Later terrain paints over them.
SEAM_DISCS = []
for zi in range(1, len(ZONES)):
    z0 = ZONES[zi][0]
    for mat, zr in ((zone_mats[zi], (-10.0, 1.5)), (zone_mats[zi - 1], (-1.5, 10.0))):
        for k in range(12):
            sd = -1 if k % 2 == 0 else 1
            rr = r6.uniform(3, 9)
            x = sd * r6.uniform(16 + rr, 124)
            z = z0 + r6.uniform(*zr)
            # the disc reaches at most 10 studs past the seam
            z = min(z, z0 + 10 - rr * 0.6) if zr[1] > 5 else max(z, z0 - 10 + rr * 0.6)
            cyl(round(x, 1), -2, round(z, 1), 4, round(rr, 1), mat)
            SEAM_DISCS.append((zi, x, z, rr, mat))

# volcano zone: lava blotches in the ground. They were axis-aligned blocks (square orange tiles); now each is an
# irregular blob of round discs (a main disc and one or two lobes along its long side) in a purple ash ring, like
# the v5 blotches. The same rnd numbers are drawn, so nothing else moves.
for _k in range(14):
    x = rnd.choice([-1, 1]) * rnd.uniform(30, 112)
    z = rnd.uniform(ZONES[2][0] + 10, ZONES[2][1] - 10)
    _cx, _cz, _sx, _sz = round(x / 4) * 4, round(z / 4) * 4, rnd.choice([8, 12, 16]), rnd.choice([4, 8])
    _s1 = 1 if _k % 2 else -1
    _blob = [(_cx, _cz, (_sx + _sz) / 4 + 1)]
    if _sx > _sz:
        _blob.append((_cx + _s1 * (_sx / 2 - 1), _cz + _s1 * _sz / 4, 2.5 + (_k % 3) * 0.5))
        if _sx >= 12:
            _blob.append((_cx - _s1 * (_sx / 2 - 2), _cz - _s1 * _sz / 4, 2.0 + ((_k + 1) % 3) * 0.5))
    for _bx, _bz, _br in _blob:
        cyl(_bx, -2, _bz, 4, round(_br + (1.8 if _br > 4 else 1.2), 1), "Asphalt")
    for _bx, _bz, _br in _blob:
        cyl(_bx, -2, _bz, 4, round(_br, 1), "CrackedLava")

# rolling hills outside the walls (zones 1-3 + start of zone 4; same random sequence as before)
for side in (-1, 1):
    z = OLD_BASE_Z0 - 40
    while z < 610:
        zi = 0 if z < ZONES[0][1] else (1 if z < ZONES[1][1] else (2 if z < ZONES[2][1] else 3))
        mat = zone_mats[zi]
        r = rnd.uniform(26, 44)
        hx = side * rnd.uniform(150, 175)
        hy = rnd.uniform(-18, -6)
        # beside the ranch (z < 10) the walls stand at x = +-171, so those hills move further out
        ball(round(outside_x(side, hx, hy, r, RANCH_X + 1 if z - r < ZONES[0][0] else HALF_W + 1), 2), hy, z, r, mat)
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
# The v1-v3 ranch decoration (tree row, lamps, random flowers) is gone: the v4 ranch village below replaces it.
# It drew from the shared `rnd`, so the same numbers are still drawn here and every zone prop keeps its place.
def _burn_old_ranch_draws():
    def old_free(x, z, pad):
        return all(not (abs(x - px) < PLOT / 2 + pad and abs(z - pz) < PLOT / 2 + pad)
                   for px in OLD_PLOT_X for pz in OLD_PLOT_Z)
    for _x in range(-110, 111, 20):     # tree row: choice, x jitter, scale, yaw
        rnd.choice(range(5)), rnd.uniform(-4, 4), rnd.uniform(0.9, 1.15), rnd.uniform(0, 360)
    for _ in range(40):                 # random flowers: x, z, then choice + yaw when the spot was free
        x, z = rnd.uniform(-115, 115), rnd.uniform(-145, 5)
        if old_free(x, z, 2) and abs(x) > 6 and not (-80 < z < -70) and not (-12 < z < -4):
            rnd.choice(range(7)), rnd.uniform(0, 360)


_burn_old_ranch_draws()


# v1-v4 zone props are gone: the v5 zone pass (end of this file) replaces them. The old loops below still draw the
# same random numbers, so the trees beside the ranch walls and the clouds keep their places.
def _burn(t, x, z, yaw=None, scale=1.0, y=0.0):
    if yaw is None:
        rnd.uniform(0, 360)


for _ in range(70):     # old meadow props
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(55, 116)
    z = rnd.uniform(ZONES[0][0] + 6, ZONES[0][1] - 6)
    rnd.choices(range(21), weights=[4, 4, 4, 3, 3, 3, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 2, 2, 2, 2, 1])
    _burn("", x, z, scale=rnd.uniform(0.85, 1.2))
for _ in range(30):     # old meadow flowers
    x, z = rnd.uniform(-50, 50), rnd.uniform(ZONES[0][0] + 6, ZONES[0][1] - 6)
    if abs(x) > 6:
        rnd.choice(range(4))
        _burn("", x, z)
for _ in range(45):  # outside the wall, bigger trees for depth (only the ones beside the ranch are still placed)
    side = rnd.choice([-1, 1])
    t, x, z = rnd.choice(["oak0", "oak1", "pine0", "pine2", "blossom1"]), rnd.uniform(126, 150), rnd.uniform(OLD_BASE_Z0, ZONES[0][1])
    if z < ZONES[0][0] + 4:             # beside the (wider) ranch: outside its walls at x = +-171
        x += 52
        put(t, side * x, z, scale=rnd.uniform(1.2, 1.7))
    else:
        _burn(t, side * x, z, scale=rnd.uniform(1.2, 1.7))
for _ in range(45):     # old desert props
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(50, 116)
    z = rnd.uniform(ZONES[1][0] + 8, ZONES[1][1] - 8)
    rnd.choices(range(9), weights=[4, 4, 4, 3, 3, 3, 2, 2, 2])
    _burn("", x, z, scale=rnd.uniform(0.9, 1.25))
for _ in range(25):
    side = rnd.choice([-1, 1])
    _burn(rnd.choice(range(4)), side * rnd.uniform(126, 150), rnd.uniform(ZONES[1][0], ZONES[1][1]), scale=rnd.uniform(1.2, 1.6))
for _ in range(45):     # old volcano props
    side = rnd.choice([-1, 1])
    x = side * rnd.uniform(45, 116)
    z = rnd.uniform(ZONES[2][0] + 8, ZONES[2][1] - 8)
    rnd.choices(range(9), weights=[3, 3, 3, 3, 3, 3, 2, 2, 3])
    _burn("", x, z, scale=rnd.uniform(0.9, 1.3))
for _ in range(20):
    side = rnd.choice([-1, 1])
    _burn(rnd.choice(range(4)), side * rnd.uniform(126, 150), rnd.uniform(ZONES[2][0], ZONES[2][1]), scale=rnd.uniform(1.4, 2.0))

# lamps along the zone paths (zones 1-3; Frosty Peaks gets candy-cane lamps)
for z in range(ZONES[0][0] + 20, ZONES[2][1], 40):
    put("lamp0", 6.5, z, yaw=0)
    put("lamp0", -6.5, z + 20, yaw=0)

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


# (the v3 Frosty Peaks props and the v3 meadow / desert / volcano details moved into the v5 zone pass below)

# fences flanking every arch (snowy ones at Frosty Peaks)
for zi, (z0, _z1) in enumerate(ZONES):
    for sd in (-1, 1):
        for k in range(3):
            put2("railfence%d" % (1 if zi == 3 else 0), sd * (20 + k * 8), z0 + 1.2, yaw=0)

# more clouds, also over Frosty Peaks and the mountains
for k in range(8):
    put2(f"cloud{k % 4}", r2.uniform(-260, 260), r2.uniform(560, 900), y=r2.uniform(115, 160), scale=r2.uniform(1.0, 1.7))

# ---------------------------------------------------------------- props outside the walls stand on the hills
def ground_y(x, z):
    top = -1e9
    for op in terrain:
        if op[-1] in ("Air", "Water") or op[0] not in ("block", "ball", "cyl"):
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


# ====================================================================== v4: the ranch village layout
# "Horseshoe Village" (docs/MAP_v4.md): a cobbled square with a fountain inside the meadow arch, 8 farms at their
# own angles around it (gates facing the square), dirt lanes, ponds, a brook with a watermill, backcountry.
r4 = random.Random(4040)

for v in range(8):
    c = VARIANTS[VARIANT_ORDER[v]]
    TEMPLATES["farmbarn%d" % v] = t_farmbarn(c)
    TEMPLATES["picket%d" % v] = t_picket(c)
    TEMPLATES["picketpost%d" % v] = t_picketpost(c)
TEMPLATES["silo0"] = t_silo(dict(VARIANTS["red"], roof="#e8e8ef"))
TEMPLATES["silo1"] = t_silo(dict(VARIANTS["grape"], silo="#efe6fb"))
for v in range(2):
    TEMPLATES["vane%d" % v] = t_vane(v)
    TEMPLATES["coop%d" % v] = t_coop(v)
    TEMPLATES["haystack%d" % v] = t_haystack(v)
    TEMPLATES["veggies%d" % v] = t_veggies(v, *((9.0, 7.0) if v == 0 else (5.5, 7.0)))
for v in range(3):
    TEMPLATES["pinwheel%d" % v] = t_pinwheel(v)
    TEMPLATES["shroom%d" % v] = t_shroom(v)
    TEMPLATES["fruittree%d" % v] = t_fruittree(v)
    TEMPLATES["pumpkins%d" % v] = t_pumpkins(v)
    TEMPLATES["sunflowers%d" % v] = t_sunflowers(v)
    TEMPLATES["clover%d" % v] = t_clover(v)
    TEMPLATES["lilypads%d" % v] = t_lilypads(v)
    TEMPLATES["reeds%d" % v] = t_reeds(v)
for v in range(4):
    TEMPLATES["flowerbed%d" % v] = t_flowerbed(v)
    TEMPLATES["tub%d" % v] = t_tub(v)
    TEMPLATES["pennant%d" % v] = t_pennant(v)
for v in range(6):
    TEMPLATES["posy%d" % v] = t_posy(v)
for v in range(2):
    TEMPLATES["hedge%d" % v] = t_hedge(v)
TEMPLATES["minibed0"] = t_flowerbed(1, w=4.4, d=2.4, sticks=((-1.2, 0.0), (1.2, 0.0)))   # sky farm, blue
TEMPLATES["minibed1"] = t_flowerbed(0, w=4.0, d=2.4, sticks=())                          # mint farm
TEMPLATES["hive0"] = t_hive(0)
TEMPLATES["haycart0"] = t_haycart(0)
TEMPLATES["bigoak0"] = t_bigoak(0)
TEMPLATES["bench0"] = t_bench(0)
TEMPLATES["duckhouse0"] = t_duckhouse(0)
TEMPLATES["dock0"] = t_dock(0)
TEMPLATES["fountain0"] = t_fountain(0)
TEMPLATES["spawnrose0"] = t_spawnrose(0)
TEMPLATES["buntpole0"] = t_buntpole(0)
TEMPLATES["windmillbody0"] = t_windmillbody(0)
TEMPLATES["windmillrotor0"] = t_windmillrotor(0)
TEMPLATES["millhut0"] = t_millhut(0)
TEMPLATES["millwheel0"] = t_millwheel(0)
TEMPLATES["trough0"] = t_trough(0)
TEMPLATES["sacks0"] = t_sacks(0)
_sc1 = t_scarecrow(0)                              # backcountry scarecrow holds a pinwheel stick in its right hand
_sc1.C(1.6, 0.1, (2.35, 5.5, 0), "#f5f5f5")
TEMPLATES["scarecrow1"] = _sc1

# ---------------------------------------------------------------- data from docs/MAP_v4.md (sections 5-10, 13)
SQUARE = (0.0, -24.0, 18.0)
SPAWN = (0.0, -12.0)
SIGNPOST_V4 = (-18.0, -1.0)
# (x, z, yawDegrees, variant) in Plot index order (shortest meadow trip first)
PLOTS = [
    (-43.0, -54.0, 47, "red"),     # Plot1 Square Farm West
    (104.5, -35.5, -72, "sky"),    # Plot2 Meadow Corner Farm
    (-121.5, -27.5, 82, "sunny"),  # Plot3 Oak Corner Farm
    (40.0, -71.0, -42, "berry"),   # Plot4 Square Farm East
    (-114.0, -102.0, 62, "mint"),  # Plot5 Willow Farm
    (116.0, -118.0, -16, "peach"), # Plot6 Orchard Farm
    (-51.0, -144.0, 31, "grape"),  # Plot7 Pond Farm
    (18.0, -151.0, 19, "cream"),   # Plot8 Windmill Farm
]
LANE_CONTROL = {
    "west": [(-11.28, -19.9), (-26, -10), (-44, -10), (-58, -22), (-74, -38), (-84, -48), (-91, -55), (-94.5, -63),
             (-96.96, -68.02), (-92.26, -76.85), (-86.63, -87.45), (-80.99, -98.04), (-78.18, -103.34)],
    "sw_leg": [(-71, -104), (-71, -110), (-72.8, -116), (-78, -122), (-84.4, -128), (-90.8, -134), (-97, -140),
               (-103.4, -146), (-109.6, -152), (-113, -160), (-113, -172), (-109, -194)],
    "east": [(11.82, -21.92), (28, -22.5), (47.5, -29.5), (58, -42.5), (68.35, -55.8), (78, -66.6), (88, -77.6), (99.5, -90.5)],
    "p6front": [(78.62, -96.47), (88.23, -93.71), (99.48, -90.49), (107.46, -88.2), (118.99, -84.89), (128.6, -82.14),
                (138.22, -79.38), (152, -84), (157, -110), (157, -148)],
    "middle": [(0, -36), (-1.5, -50), (-2, -62), (-4, -80), (-8, -98)],
    "court_w": [(-8, -98), (-14, -112), (-16.18, -128.76), (-24.75, -123.61), (-35.03, -117.43), (-45.32, -111.25),
                (-53.89, -106.1), (-64.18, -99.92), (-72, -103)],
    "court_e": [(-8, -98), (-4.06, -110.62), (7.29, -114.53), (16.75, -117.78), (28.09, -121.69), (39.44, -125.6),
                (48.89, -128.85), (58, -116), (70, -106), (78.62, -96.47)],
    "drive1": [(-10.98, -28.88), (-20.33, -32.86)],
    "drive4": [(8.49, -32.49), (19.26, -47.96)],
    "drive2": [(52.75, -36), (75.02, -25.92)],
    "drive3": [(-62, -26), (-90.8, -23.19)],
    "loop": [(-109, -194), (-74, -204), (-30, -209), (20, -209), (66, -199), (104, -183), (136, -171), (157, -148)],
}
CREEK = [(-176, -150), (-160, -151), (-146, -154), (-133, -158), (-120, -163.5), (-108, -170), (-98, -175.5), (-90, -180)]
PONDS = [(-27.0, -93.0, 8.0), (-90.0, -181.0, 8.0)]       # Village Pond (courtyard), Mill Pond (end of the brook)
WATER_Y = -0.6                                            # pond / brook surface
INNER_HILLS = [(16, -230, 12, 4.0), (-140, -240, 14, 6.0), (124, -240, 14, 6.0), (166, -42, 10, 4.0)]  # x, z, ground r, top
LIFE = [
    ["Ducks", -27, WATER_Y, -93, 5, 3], ["Fish", -27, WATER_Y, -93, 5, 2], ["Ducks", -90, WATER_Y, -181, 5, 2],
    ["Fish", -90, WATER_Y, -181, 5, 1], ["Fireflies", -27, 2, -93, 14, 5], ["Fireflies", -90, 2, -181, 14, 4],
    ["Butterflies", 55, 2, -12, 8, 3], ["Butterflies", -48, 2, 3, 8, 3], ["Butterflies", 0, 2, -2, 22, 3],
    ["Butterflies", -140, 2, -204, 14, 3], ["Butterflies", 66, 2, -223, 14, 2], ["Butterflies", 68, 2, -168, 10, 2],
    ["Bees", 106, 2, -214, 8, 4], ["Bees", 140, 3, -206, 14, 3], ["Bees", 130.3, 2, -56.5, 5, 4],
    ["Birds", 0, 46, -100, 70, 5], ["Birds", 16, 38, -230, 30, 3], ["Chickens", -68, 0, -224, 8, 4],
    ["Chickens", -147.0, 0, -106.0, 4, 3], ["Chickens", 19.3, 0, -184.2, 4, 3], ["Bunnies", -140, 0, -204, 11, 3],
    ["Bunnies", -82, 0, -15, 4, 2], ["Leaves", -76, 9, -8, 7, 4], ["Leaves", 140, 6, -206, 14, 3],
]


def chaikin(pts, iters=3):
    for _ in range(iters):
        out = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            q = (0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1])
            r = (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])
            if i > 0:
                out.append(q)
            if i < len(pts) - 2:
                out.append(r)
        out.append(pts[-1])
        pts = out
    return pts


def seg_nearest(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / L2))
    q = (a[0] + dx * t, a[1] + dz * t)
    return q, math.hypot(p[0] - q[0], p[1] - q[1])


def poly_nearest(p, pts):
    best = (None, 1e9)
    for a, b in zip(pts, pts[1:]):
        q, d = seg_nearest(p, a, b)
        if d < best[1]:
            best = (q, d)
    return best


LANES = {k: chaikin([tuple(map(float, p)) for p in v]) for k, v in LANE_CONTROL.items()}
_smoothed = {k: list(v) for k, v in LANES.items()}
for _name, _pts in LANES.items():           # a lane end within 8 studs of another lane gets one point on it
    for _end in (0, -1):
        _best = (None, 8.0)
        for _other, _opts in _smoothed.items():
            if _other != _name:
                _q, _d = poly_nearest(_pts[_end], _opts)
                if 0.05 < _d < _best[1]:
                    _best = (_q, _d)
        if _best[0]:
            if _end == 0:
                _pts.insert(0, _best[0])
            else:
                _pts.append(_best[0])
CREEK_PTS = chaikin([tuple(map(float, p)) for p in CREEK])


def lane_dist(x, z):
    return min(poly_nearest((x, z), pts)[1] for pts in LANES.values())


def creek_dist(x, z):
    return poly_nearest((x, z), CREEK_PTS)[1]


def plot_frame(pl):
    a = math.radians(pl[2])
    return pl[0], pl[1], math.cos(a), math.sin(a)


def to_world(pl, lx, lz):
    x, z, c, s = plot_frame(pl)
    return (x + lx * c + lz * s, z - lx * s + lz * c)


def to_local(pl, wx, wz):
    x, z, c, s = plot_frame(pl)
    dx, dz = wx - x, wz - z
    return (dx * c - dz * s, dx * s + dz * c)


def in_farm(x, z, margin=0.0):
    """Inside a plot footprint (lawn + barn strip) or its gate apron, grown by margin."""
    for pl in PLOTS:
        lx, lz = to_local(pl, x, z)
        if -25 - margin <= lx <= 25 + margin and -37 - margin <= lz <= 25 + margin:
            return True
        if -12 - margin <= lx <= 12 + margin and 25 <= lz <= 37 + margin:
            return True
    return False


def in_water(x, z, margin=0.0):
    if any(math.hypot(x - px, z - pz) < pr + 2.5 + margin for px, pz, pr in PONDS):
        return True
    return creek_dist(x, z) < 5 + margin


village = []       # [template, x, y, z, yaw, scale, attrs?]; added to `place` after the outside-the-walls ground pass
taken = []         # (x, z, r) footprints of placed village props, so scattered decor keeps clear of them


def vput(t, x, z, yaw=0.0, scale=1.0, y=0.0, attrs=None, r=None):
    e = [t, round(x, 2), round(y, 2), round(z, 2), round(yaw % 360, 1), round(scale, 3)]
    if attrs:
        e.append(attrs)
    village.append(e)
    if r:
        taken.append((x, z, r))
    return e


def is_free(x, z, r):
    return all(math.hypot(x - tx, z - tz) >= r + tr for tx, tz, tr in taken)


def open_ground(x, z, r, lane_gap=1.0, farm_gap=2.0):
    """A spot on flat open grass inside the ranch walls, clear of farms, lanes, water, the square and other props."""
    if not (-RANCH_X + 4 + r <= x <= RANCH_X - 4 - r and BASE_Z[0] + 4 + r <= z <= BASE_Z[1] - 2 - r):
        return False
    if math.hypot(x - SQUARE[0], z - SQUARE[1]) < SQUARE[2] + 1.5 + r:
        return False
    if abs(x) < 7 + r and z > -10:                  # cobbled approach to the arch
        return False
    if any(math.hypot(x - hx, z - hz) < hr + 1 + r for hx, hz, hr, _t in INNER_HILLS):
        return False
    return (not in_farm(x, z, farm_gap + r) and not in_water(x, z, 0.5 + r)
            and lane_dist(x, z) >= 4 + lane_gap + r and is_free(x, z, r))


def yaw_to(x, z, tx, tz):
    """Yaw that turns a prop's -Z (Roblox front) toward (tx, tz)."""
    return math.degrees(math.atan2(-(tx - x), -(tz - z)))


def yaw_front_to(x, z, tx, tz):
    """Yaw that turns a prop's +Z toward (tx, tz)."""
    return math.degrees(math.atan2(tx - x, tz - z))


def hill_ball(gr, top):
    """Terrain ball (centre y, radius) whose cap is `top` high with ground radius gr."""
    R = (gr * gr + top * top) / (2 * top)
    return top - R, R


# ---------------------------------------------------------------- terrain: lanes, square, water, hills
TERRAIN_V4_START = len(terrain)
# darker leafy-grass patches break up the lawn green (terrain costs no parts); lanes, square and water paint over
for _ in range(46):
    for _try in range(20):
        x, z = r4.uniform(-RANCH_X + 6, RANCH_X - 6), r4.uniform(BASE_Z[0] + 6, BASE_Z[1] - 4)
        rr = r4.uniform(5, 11)
        if not in_farm(x, z, -4) and math.hypot(x - SQUARE[0], z - SQUARE[1]) > SQUARE[2] + rr:
            cyl(round(x, 1), -2, round(z, 1), 4, round(rr, 1), "LeafyGrass")
            break
for name in ("west", "sw_leg", "east", "p6front", "middle", "court_w", "court_e", "drive1", "drive4", "drive2", "drive3", "loop"):
    terrain.append(["path", 4, 0, 4, "Ground", [round(v, 2) for p in LANES[name] for v in p]])
cyl(SQUARE[0], -2, SQUARE[1], 4, SQUARE[2], "Cobblestone")
terrain.append(["path", 6, 0, 4, "Cobblestone", [0, 12, 0, -10]])
# brook: sand banks, carved bed, water at WATER_Y (it starts under the west wall and ends in the Mill Pond)
_cp = [round(v, 2) for p in CREEK_PTS for v in p]
terrain.append(["path", 5, 0, 4, "Sand", _cp])
for px, pz, pr in PONDS:
    cyl(px, -2, pz, 4, pr + 2.5, "Sand")
terrain.append(["path", 3, 2, 6, "Air", _cp])
terrain.append(["path", 3, -4, 2, "Sand", _cp])
terrain.append(["path", 3, WATER_Y, 4 + WATER_Y, "Water", _cp])
for px, pz, pr in PONDS:
    cyl(px, -1, pz, 6, pr, "Air")
    cyl(px, -5, pz, 2, pr, "Sand")
    cyl(px, round(-2 + WATER_Y / 2, 2), pz, 4 + WATER_Y, pr, "Water")
for hx, hz, gr, top in INNER_HILLS:
    cy, R = hill_ball(gr, top)
    ball(hx, round(cy, 2), hz, round(R, 2), "Grass")
# outer ring of soft hills beyond the walls (round-3 polish: jittered size, spot and height so the skyline behind the
# farms is not an egg carton; 2 of the 9 back-row hills dropped). Nothing bulges over the walls: the side hills go
# through outside_x, the back row is kept beyond the south wall (z = -241).
def outside_z(z, y, r, wall=BASE_Z[0] - 2):
    return min(z, wall - math.sqrt(max(0.0, r * r - y * y)))


for i, x in enumerate(range(-220, 221, 55)):
    if i in (2, 6):
        continue
    hr, hy = r6.uniform(24, 46), r6.uniform(-20, -8)
    hx, hz = x + r6.uniform(-12, 12), -282 + r6.uniform(-12, 12)
    ball(round(hx, 1), round(hy, 1), round(outside_z(hz, hy, hr), 1), round(hr, 1), "Grass")
for sd in (-1, 1):
    for i, z in enumerate(range(-240, 1, 48)):
        hr, hy = r6.uniform(24, 46), r6.uniform(-20, -8)
        hx, hz = sd * 210 + r6.uniform(-12, 12), z + r6.uniform(-12, 12)
        ball(round(outside_x(sd, hx, hy, hr, RANCH_X + 1), 1), round(hy, 1), round(hz, 1), round(hr, 1), "Grass")
# smaller knolls a little closer in behind the south wall, each with a tree clump (trees placed at the end of the
# village section)
KNOLLS = []
for kx in (-150.0, -58.0, 54.0, 146.0):
    kr, ktop = r6.uniform(14, 20), r6.uniform(4.5, 7.0)
    ky = ktop - kr
    kx += r6.uniform(-10, 10)
    kz = outside_z(-258 + r6.uniform(-4, 4), ky, kr)
    ball(round(kx, 1), round(ky, 1), round(kz, 1), round(kr, 1), "Grass")
    KNOLLS.append((round(kx, 1), round(kz, 1), kr, ktop))
# farmyard dirt under each barn
for pl in PLOTS:
    side = -1 if VARIANTS[pl[3]]["side"] == "L" else 1
    bx, bz = to_world(pl, side * 12.5, -31.2)
    terrain.append(["rblock", round(bx, 2), -2, round(bz, 2), 24, 4, 11.5, pl[2], "Ground"])
# gate aprons: the dirt drive runs right up to the lawn curb (plot-local x -4.5..4.5, z 25..31), flush with the ground
for pl in PLOTS:
    ax, az = to_world(pl, 0, 28)
    terrain.append(["rblock", round(ax, 2), -2, round(az, 2), 9, 4, 6, pl[2], "Ground"])

# ---------------------------------------------------------------- the 8 farms: per-variant barn strip (plot-local)
PLOT_PROPS = {}
for vi, vname in enumerate(VARIANT_ORDER):
    c = VARIANTS[vname]
    props = []

    def pp(t, lx, lz, yaw=0.0, scale=1.0, y=0.0, attrs=None):
        e = [t, round(lx, 2), round(y, 2), round(lz, 2), round(yaw % 360, 1), round(scale, 3)]
        if attrs:
            e.append(attrs)
        props.append(e)

    # picket fence on the lawn's back and sides (front open: gate + sign), posts in the variant accent
    for k in range(4):
        u = -18 + 12 * k
        pp("picket%d" % vi, u, -24.6, 0, y=0.6)
        pp("picket%d" % vi, -24.6, u, 90, y=0.6)
        pp("picket%d" % vi, 24.6, u, 90, y=0.6)
    for k in range(5):
        u = -24 + 12 * k
        pp("picketpost%d" % vi, u, -24.6, y=0.6)
        if k > 0:
            pp("picketpost%d" % vi, -24.6, u, y=0.6)
            pp("picketpost%d" % vi, 24.6, u, y=0.6)
    s = 1 if c["side"] == "L" else -1          # yard half: +X when the barn stands on the left
    pp("farmbarn%d" % vi, -s * 12.5, -31.2, scale=1.15)
    pp("trough0", -s * 3.6, -27.0, 90)
    if vname == "red":
        pp("silo0", s * 19.0, -31.0)
        pp("vane0", s * 19.0, -31.0, 30, y=13.7, attrs={"Spin": 15, "SpinAxis": "Y"})
        pp("sunflowers0", s * 8.0, -35.4, 180)
        pp("sunflowers1", s * 12.5, -35.6, 180)
        pp("haystack0", s * 10.5, -29.0)
    elif vname == "sky":
        for k, lx in enumerate((7.5, 12.0, 16.5)):
            pp("hive0", s * lx, -33.6, r4.uniform(-12, 12))
        pp("minibed0", s * 12.0, -27.6)
        for sx in (-1.2, 1.2):
            pp("pinwheel%d" % (0 if sx < 0 else 1), s * 12.0 + sx, -27.6, 0, y=3.05, attrs={"Spin": 120, "SpinAxis": "Z"})
        pp("posy1", s * 21.5, -34.0)
    elif vname == "sunny":
        pp("haystack0", s * 5.5, -34.0)
        pp("haystack1", s * 9.5, -30.5)
        pp("haystack0", s * 21.0, -34.5, scale=0.85)
        pp("haycart0", s * 16.0, -29.5, s * 70)
        # flag on the barn ridge (gable barn: ridge y = 0.45 + 6 + 4.3)
        pp("pennant2", -s * 12.5, -31.2, 90, y=12.7, attrs={"Sway": 4})
    elif vname == "berry":
        pp("veggies0", s * 10.5, -31.0)
        pp("scarecrow0", s * 20.5, -31.0, 180 - s * 30, scale=0.75, attrs={"Sway": 3})
    elif vname == "mint":
        pp("coop0", s * 20.5, -31.0, -s * 90)
        pp("sacks0", s * 6.0, -35.2)
        pp("minibed1", s * 4.0, -27.4)
        pp("posy4", s * 23.0, -26.6)
    elif vname == "peach":
        pp("fruittree1", s * 6.5, -33.5, r4.uniform(0, 360))
        pp("fruittree1", s * 13.0, -28.8, r4.uniform(0, 360), attrs={"Sway": 1.5})
        pp("fruittree0", s * 20.0, -33.5, r4.uniform(0, 360))
        pp("haystack1", s * 14.0, -35.0, scale=0.8)
    elif vname == "grape":
        pp("pumpkins0", s * 6.0, -32.5, r4.uniform(0, 360))
        pp("pumpkins1", s * 11.5, -33.0, r4.uniform(0, 360))
        pp("pumpkins2", s * 8.5, -27.8, r4.uniform(0, 360))
        pp("silo1", s * 19.0, -31.0)
        pp("vane0", s * 19.0, -31.0, 200, y=13.7, attrs={"Spin": 15, "SpinAxis": "Y"})
    elif vname == "cream":
        pp("coop1", s * 20.5, -31.0, -s * 90)
        pp("veggies1", s * 4.8, -31.0, 90)
        pp("sacks0", s * 12.0, -35.6)
    PLOT_PROPS[vname] = props

# ---------------------------------------------------------------- village square, spawn, signpost
SX, SZ, SR = SQUARE
taken.append((SX, SZ, SR + 1.0))                       # the square itself: only square props placed directly
vput("fountain0", SX, SZ)
vput("spawnrose0", SPAWN[0], SPAWN[1])
TEMPLATES["curb0"] = t_curb([(0, 7.0), (92, 6.0), (138, 6.0), (180, 6.0), (246, 6.0), (295, 6.0)])
vput("curb0", SX, SZ)
signposts.append([SIGNPOST_V4[0], 0, SIGNPOST_V4[1], 0])
vput("vane1", SIGNPOST_V4[0], SIGNPOST_V4[1], 0, scale=1.3, y=9.6, attrs={"Spin": 12, "SpinAxis": "Y"}, r=3)
POLES = []
for k, a in enumerate((40, 112, 213, 325)):
    px, pz = SX + 17 * math.sin(math.radians(a)), SZ + 17 * math.cos(math.radians(a))
    POLES.append((px, pz))
    vput("buntpole0", px, pz, r=1)
    vput("pennant%d" % k, px, pz, a + 90, y=10.0, attrs={"Sway": 6})
    vput("tub%d" % k, px + 1.6 * math.sin(math.radians(a)), pz + 1.6 * math.cos(math.radians(a)))
# bunting: three strings (not over the spawn -> arch view), flags hang below
bunt = Model()
_flag_cols = ["#ff4d6d", "#ffd23f", "#3fa7ff", "#5ee07a", "#c77dff", "#ff8a3d"]
for i in range(3):
    (ax, az), (bx, bz) = POLES[i], POLES[i + 1]
    ax, az, bx, bz = ax - SX, az - SZ, bx - SX, bz - SZ
    y0, sag = 8.8, 1.3
    mx, mz, my = (ax + bx) / 2, (az + bz) / 2, y0 - sag
    for (p0, p1) in (((ax, y0, az), (mx, my, mz)), ((mx, my, mz), (bx, y0, bz))):
        bunt.seg(p0, p1, 0.09, "#f7f2ea")
        L = math.dist(p0, p1)
        n = int(L / 1.6)
        heading = math.atan2(p1[0] - p0[0], p1[2] - p0[2])
        for j in range(n):
            t = (j + 0.5) / n
            fx, fy, fz = (p0[k] + (p1[k] - p0[k]) * t for k in range(3))
            R = mat_mul(mat_ry(heading), mat_rx(math.radians(45)))
            bunt.W((0.06, 0.95, 0.95), (fx, fy - 0.05, fz), _flag_cols[(i * 7 + j + (p0 == (ax, y0, az)) * 3) % 6],
                   euler_xyz(R), m="Fabric")
TEMPLATES["bunting0"] = bunt
vput("bunting0", SX, SZ)
# two benches facing the fountain, between the lane mouths
for a, br in ((52, 13.5), (214, 13.0)):     # clear of the lane mouths, the spawn pad and the poles
    bx, bz = SX + br * math.sin(math.radians(a)), SZ + br * math.cos(math.radians(a))
    vput("bench0", bx, bz, yaw_to(bx, bz, SX, SZ), r=2.5)

# ---------------------------------------------------------------- landmarks around the village
vput("bigoak0", -76, -8, r4.uniform(0, 360), attrs={"Sway": 2}, r=4)
for bx, bz, bv, br in ((55, -12, 0, 5), (-48, 3, 2, 4)):
    yaw = yaw_front_to(bx, bz, SX, SZ)
    vput("flowerbed%d" % bv, bx, bz, yaw, r=br)
    for k, sx in enumerate((-1.6, 1.6)):
        a = math.radians(yaw)
        wx, wz = bx + sx * math.cos(a), bz - sx * math.sin(a)
        vput("pinwheel%d" % ((bv + k) % 3), wx, wz, yaw, y=3.1, attrs={"Spin": 120, "SpinAxis": "Z"})
vput("haycart0", 36.5, 2.5, 115, r=3.2)
vput("haystack0", 31.5, -1.0, r=2.4)
vput("haystack1", 40.5, -2.2, scale=0.8, r=2.0)
vput("picnic0", -42, -100, 25, r=3)
# sunflower patch inside the farm loop
for k in range(5):
    a = k * math.tau / 5 + 0.3
    sx, sz = 68 + math.cos(a) * 4.6, -168 + math.sin(a) * 4.6
    vput("sunflowers%d" % (k % 3), sx, sz, yaw_to(sx, sz, 30, -100))
vput("sunflowers1", 68, -168, yaw_to(68, -168, 30, -100))
taken.append((68, -168, 8))

# ---------------------------------------------------------------- water: ponds with lily pads, reeds, duck house, dock
for i, (px, pz, pr) in enumerate(PONDS):
    taken.append((px, pz, pr + 2.5))
    for k in range(3 if i == 0 else 2):
        a = math.radians(40 + k * 125 + i * 30)
        vput("lilypads%d" % (k % 3), px + math.cos(a) * pr * 0.5, pz + math.sin(a) * pr * 0.5, r4.uniform(0, 360), y=WATER_Y)
    for k in range(4 if i == 0 else 3):
        a = math.radians(100 + k * 70 + i * 50)
        vput("reeds%d" % (k % 3), px + math.cos(a) * (pr - 0.4), pz + math.sin(a) * (pr - 0.4), r4.uniform(0, 360))
vput("duckhouse0", -24.0, -96.5, 200, y=WATER_Y)
# dock on the Village Pond's west shore, toward the water (+Z of the dock points into the pond)
_dx, _dz = -27 - 10.0, -93 + 1.5
vput("dock0", _dx, _dz, yaw_front_to(_dx, _dz, -27, -93), y=0)
vput("duckhouse0", -87.5, -183.0, 60, y=WATER_Y)

# watermill on the brook's south bank: the wheel hangs over the water, its axle across the flow
_mill = (-131.0, -168.0)
_q, _d = poly_nearest(_mill, CREEK_PTS)
_nx, _nz = (_q[0] - _mill[0]) / _d, (_q[1] - _mill[1]) / _d      # hut -> brook
_hut = (_q[0] - _nx * 8.6, _q[1] - _nz * 8.6)
vput("millhut0", _hut[0], _hut[1], yaw_front_to(_hut[0], _hut[1], _q[0], _q[1]), r=4.5)
# wheel local -X points back at the hut: local X -> world (cos yaw, -sin yaw) = brook direction (nx, nz)
_wyaw = math.degrees(math.atan2(-_nz, _nx))
_wc = (_q[0] - _nx * 3.2, _q[1] - _nz * 3.2)
vput("millwheel0", _wc[0], _wc[1], _wyaw, y=2.4, attrs={"Spin": 40, "SpinAxis": "X"})
vput("woodbridge0", -113.0, -167.3, 177.8)        # warm wooden Mill Bridge (the meadow footbridge), not volcano basalt

# ---------------------------------------------------------------- backcountry
# windmill on Windmill Hill, sails toward the village (+Z)
_wm_scale = 1.3
_wm_y = 3.3
vput("windmillbody0", 16, -230, 0, _wm_scale, y=_wm_y, r=7)
vput("windmillrotor0", 16 + WINDMILL_HUB[0] * _wm_scale, -230 + WINDMILL_HUB[2] * _wm_scale, 0, _wm_scale,
     y=_wm_y + WINDMILL_HUB[1] * _wm_scale, attrs={"Spin": 30, "SpinAxis": "Z"})
# chicken farmyard: the chickens roam r 8 around (-68, -224); coop and sacks inside, a rail fence round the back
# (south-west), the well and trough outside it toward the farm loop
_fy = (-68.0, -224.0)
_coop = (_fy[0] - 5.5, _fy[1] - 4.5)
vput("coop0", _coop[0], _coop[1], yaw_front_to(_coop[0], _coop[1], *_fy), 1.25)
vput("sacks0", _fy[0] + 1.5, _fy[1] - 7.0, 40)
for k in range(6):
    a = math.radians(150 + k * 26)
    fx, fz = _fy[0] + math.cos(a) * 12.5, _fy[1] + math.sin(a) * 12.5
    vput("railfence0", fx, fz, -math.degrees(a) - 90)
vput("well0", _fy[0] + 9.5, _fy[1] + 5.5, 15)
vput("trough0", _fy[0] + 3.0, _fy[1] + 8.5, 75)
taken.append((_fy[0], _fy[1], 13.5))
for k, (hx, hz, s) in enumerate(((-34, -229.5, 1.0), (-29.0, -226.0, 0.85), (-35.5, -224.5, 0.7))):
    vput("haystack%d" % (k % 2), hx, hz, r4.uniform(0, 360), s, r=2.2 * s)
# pumpkin patch with a scarecrow
for k in range(9):
    a = k * math.tau / 9 + r4.uniform(-0.2, 0.2)
    rr = 4.0 + (k % 2) * 4.0
    vput("pumpkins%d" % (k % 3), 66 + math.cos(a) * rr, -223 + math.sin(a) * rr * 0.8, r4.uniform(0, 360))
vput("pumpkins1", 66, -223, 40)
taken.append((66, -223, 11))
vput("scarecrow1", 84, -212, yaw_to(84, -212, 30, -150), r=1.5)     # no Sway: its pinwheel is a separate Spin model
_sc = math.radians(yaw_to(84, -212, 30, -150))
vput("pinwheel2", 84 + 2.35 * math.cos(_sc), -212 - 2.35 * math.sin(_sc), math.degrees(_sc), y=6.35,
     attrs={"Spin": 90, "SpinAxis": "Z"})
# orchard: jittered rows, three trees sway
_orch = []
for row, zz in enumerate((-216, -206, -196)):
    for col, xx in enumerate((130, 140, 150) if row != 1 else (125, 135, 145, 155)):
        if len(_orch) < 8 and not (row == 2 and col == 2):
            _orch.append((xx + r4.uniform(-1.2, 1.2), zz + r4.uniform(-1.2, 1.2)))
for k, (ox, oz) in enumerate(_orch):
    vput("fruittree%d" % (k % 3), ox, oz, r4.uniform(0, 360), r4.uniform(1.05, 1.25),
         attrs={"Sway": 1.5} if k in (1, 4, 6) else None, r=2.6)
# bee meadow
for k, (hx, hz) in enumerate(((103, -216), (106.5, -217.5), (110, -215), (104.5, -211.5))):
    vput("hive0", hx, hz, r4.uniform(-20, 20), r=1.2)
for k in range(4):
    a = k * math.tau / 4 + 0.6
    vput("posy%d" % (k % 6), 106 + math.cos(a) * 5.5, -214 + math.sin(a) * 5.0, r4.uniform(0, 360), r=1.3)
# clover field (bunnies and butterflies)
for k in range(9):
    a = k * math.tau / 9 + r4.uniform(-0.25, 0.25)
    rr = r4.uniform(2.0, 10.0)
    vput("clover%d" % (k % 3), -140 + math.cos(a) * rr, -204 + math.sin(a) * rr, r4.uniform(0, 360))
for k in range(4):
    a = k * math.tau / 4 + 0.4
    vput("posy%d" % ((k + 2) % 6), -140 + math.cos(a) * 7.5, -204 + math.sin(a) * 7.5, r4.uniform(0, 360))
taken.append((-140, -204, 11))

# hedgerows
for hi, line in enumerate(([(-152, -62), (-142, -66), (-130, -68)], [(84, -128), (88, -148), (94, -168)])):
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, round(L / 5.2))
        yaw = math.degrees(math.atan2(-(bz - az), bx - ax))
        for k in range(n):
            t = (k + 0.5) / n
            vput("hedge%d" % ((k + hi) % 2), ax + (bx - ax) * t, az + (bz - az) * t, yaw, r=2.0)

# tree clumps (the courtyard tree sways)
_clump_trees = ["oak0", "oak1", "oak2", "blossom0", "blossom1", "pine0", "pine1", "fruittree2"]
for cx, cz, cr in ((-160, 2, 6), (160, 2, 6), (-16.8, -150, 4), (-158, -128, 5), (45, -175, 5), (60, -150, 4),
                   (-104, -226, 5), (-8, -232, 4), (92, -232, 4)):
    if (cx, cz) == (-16.8, -150):
        vput("oak1", cx, cz, r4.uniform(0, 360), 1.1, attrs={"Sway": 2}, r=3)
        continue
    n = 3 if cr >= 5 else 2
    for k in range(n):
        a = k * math.tau / n + r4.uniform(0, 1.5)
        rr = cr * 0.45 if n > 1 else 0
        vput(r4.choice(_clump_trees), cx + math.cos(a) * rr, cz + math.sin(a) * rr, r4.uniform(0, 360),
             r4.uniform(0.95, 1.25), r=2.2)
    taken.append((cx, cz, cr))

# ---------------------------------------------------------------- lanes: lamps and flowers / bushes / stones along them
for name, step in (("west", 34), ("east", 34), ("middle", 30), ("sw_leg", 40), ("p6front", 40), ("loop", 44)):
    pts = LANES[name]
    acc, side = step * 0.6, 1
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        acc += L
        if acc < step or L == 0:
            continue
        nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        for sd in (side, -side):
            lx, lz = b[0] + nx * 5.6 * sd, b[1] + nz * 5.6 * sd
            if open_ground(lx, lz, 0.6, lane_gap=0.9):
                vput("lamp0", lx, lz, 0, r=1.0)
                acc, side = 0.0, -side
                break
_deco = ["posy0", "posy1", "posy2", "posy3", "posy4", "posy5", "bush1", "bush3", "bush0", "stones0", "stones1",
         "shroom0", "shroom1", "shroom2", "rock0", "rock1"]
_deco_w = [5, 5, 5, 5, 4, 4, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1]
_deco_r = {"bush0": 1.6, "bush1": 1.4, "bush3": 1.4, "stones0": 1.8, "stones1": 1.8, "rock0": 1.6, "rock1": 1.6}
for name in ("west", "sw_leg", "east", "p6front", "middle", "court_w", "court_e", "loop", "drive3", "drive2"):
    pts = LANES[name]
    acc = r4.uniform(0, 6)
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L == 0:
            continue
        acc += L
        if acc < 6.5:
            continue
        acc = r4.uniform(-2, 1.5)
        nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        t = r4.choices(_deco, weights=_deco_w)[0]
        rr = _deco_r.get(t, 1.2)
        for sd in r4.sample((-1, 1), 2):
            off = 4 + 1.2 + rr + r4.uniform(0, 1.5)
            x, z = b[0] + nx * off * sd, b[1] + nz * off * sd
            if open_ground(x, z, rr, lane_gap=1.0):
                vput(t, x, z, r4.uniform(0, 360), r4.uniform(0.9, 1.15), r=rr)
                break

# meadow edge: open to the meadow, only a low flower strip and bushes (no collision)
for sd in (-1, 1):
    x = 10.0
    while x < RANCH_X - 50:
        xx, zz = sd * (x + r4.uniform(-1.5, 1.5)), r4.uniform(5.0, 7.5)
        t = r4.choices(["posy0", "posy1", "posy2", "posy3", "posy4", "posy5", "bush1", "bush3"], weights=[3, 3, 3, 3, 3, 3, 2, 2])[0]
        if open_ground(xx, zz, 1.3, lane_gap=0.5):
            vput(t, xx, zz, r4.uniform(0, 360), r4.uniform(0.9, 1.1), r=1.3)
        x += r4.uniform(7, 10)

# wheat fields with rustic rail fences (backcountry and the big gaps between farms)
TEMPLATES["wheat0"] = t_wheat(0)
_wheat = 0
for cx, cz in ((38, -229), (-150, -170), (-120, -224), (140, -150), (-85, -150), (138, -230), (-150, -88)):
    if _wheat >= 4:
        break
    if not open_ground(cx, cz, 8.5, lane_gap=1.0):
        continue
    yaw = r4.uniform(-12, 12)
    vput("wheat0", cx, cz, yaw, r=8.5)
    a = math.radians(yaw)
    ux, uz = math.cos(a), -math.sin(a)          # field local X
    vx, vz = math.sin(a), math.cos(a)           # field local Z
    for lx, lz, fyaw in ((-3.6, -5.6, 0), (3.6, -5.6, 0), (-3.6, 5.6, 0), (6.4, -2.0, 90), (6.4, 2.0, 90), (-6.4, -2.0, 90)):
        vput("railfence0", cx + ux * lx + vx * lz, cz + uz * lx + vz * lz, yaw + fyaw)
    _wheat += 1
# groves: little clusters of trees in the open corners
for _ in range(9):
    for _try in range(60):
        x, z = r4.uniform(-RANCH_X + 12, RANCH_X - 12), r4.uniform(BASE_Z[0] + 12, BASE_Z[1] - 14)
        if open_ground(x, z, 7.5, lane_gap=2.0, farm_gap=3.0):
            n = r4.choice([3, 3, 4])
            a0 = r4.uniform(0, math.tau)
            for k in range(n):
                a = a0 + k * math.tau / n + r4.uniform(-0.3, 0.3)
                rr = r4.uniform(2.8, 4.2)
                vput(r4.choice(_clump_trees), x + math.cos(a) * rr, z + math.sin(a) * rr, r4.uniform(0, 360), r4.uniform(0.9, 1.25))
            for k in range(2):
                a = r4.uniform(0, math.tau)
                vput(r4.choice(["bush1", "bush3", "posy2", "shroom1"]), x + math.cos(a) * 6.0, z + math.sin(a) * 6.0, r4.uniform(0, 360))
            taken.append((x, z, 7.5))
            break
# flower meadows: clusters of blooms and clover on open grass
for _ in range(12):
    for _try in range(60):
        x, z = r4.uniform(-RANCH_X + 10, RANCH_X - 10), r4.uniform(BASE_Z[0] + 10, BASE_Z[1] - 8)
        if open_ground(x, z, 6.0, lane_gap=1.5):
            for k in range(5):
                a = k * math.tau / 5 + r4.uniform(-0.4, 0.4)
                rr = r4.uniform(1.5, 4.8) if k else 0.0
                vput(r4.choice(["posy0", "posy1", "posy2", "posy3", "posy4", "posy5", "clover0", "clover2"]),
                     x + math.cos(a) * rr, z + math.sin(a) * rr, r4.uniform(0, 360), r4.uniform(0.9, 1.2))
            taken.append((x, z, 6.0))
            break

# scattered open-ground charm: flowers, mushrooms, rocks, logs and a few extra trees
_fill = [("posy0", 1.3), ("posy2", 1.3), ("posy3", 1.3), ("posy5", 1.3), ("shroom0", 1.0), ("shroom2", 1.0),
         ("rock2", 1.6), ("rock3", 1.6), ("log0", 2.4), ("bush0", 1.6), ("bush2", 1.6)]
for _ in range(34):
    for _try in range(30):
        x, z = r4.uniform(-RANCH_X + 8, RANCH_X - 8), r4.uniform(BASE_Z[0] + 8, BASE_Z[1] - 6)
        t, rr = r4.choice(_fill)
        if open_ground(x, z, rr + 0.8, lane_gap=1.5):
            vput(t, x, z, r4.uniform(0, 360), r4.uniform(0.9, 1.2), r=rr + 0.8)
            break
_trees = ["oak0", "oak1", "oak2", "blossom0", "blossom1", "pine0", "pine2"]
for _ in range(16):                                    # trees along the inside of the walls
    for _try in range(40):
        sd = r4.choice([-1, 1])
        if r4.random() < 0.6:
            x, z = sd * r4.uniform(RANCH_X - 14, RANCH_X - 6), r4.uniform(BASE_Z[0] + 8, -20)
        else:
            x, z = r4.uniform(-RANCH_X + 10, RANCH_X - 10), r4.uniform(BASE_Z[0] + 6, BASE_Z[0] + 14)
        if open_ground(x, z, 3.0, lane_gap=2.0, farm_gap=3.0):
            vput(r4.choice(_trees), x, z, r4.uniform(0, 360), r4.uniform(1.0, 1.3), r=3.0)
            break
# beyond the walls: big trees on the outer hills (south and the sides of the ranch)
for _ in range(16):
    for _try in range(30):
        if r4.random() < 0.55:
            x, z = r4.uniform(-230, 230), r4.uniform(BASE_Z[0] - 22, BASE_Z[0] - 60)
        else:
            sd = r4.choice([-1, 1])
            x, z = sd * r4.uniform(RANCH_X + 14, RANCH_X + 50), r4.uniform(BASE_Z[0] - 20, -30)
        if is_free(x, z, 6):
            g = min(ground_y(x + dx, z + dz) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)))
            vput(r4.choice(["oak0", "oak1", "pine0", "pine2", "blossom1"]), x, z, r4.uniform(0, 360),
                 r4.uniform(1.3, 1.8), y=max(0.0, g - 0.4), r=6)
            break

# ---------------------------------------------------------------- round-3 polish: knoll trees, brook spring
# (own generator r6 and placed after every r4 prop, so the village above keeps its exact layout)
def clear_village(x, z, radius, keep=()):
    """Drop small village decor that would stand inside a new feature."""
    village[:] = [e for e in village if e[0] in keep or math.hypot(e[1] - x, e[3] - z) > radius]


for kx, kz, kr, ktop in KNOLLS:                       # 2-4 trees on each knoll behind the south wall
    for _k in range(r6.choice([2, 3, 3, 4])):
        for _try in range(20):
            a, rr = r6.uniform(0, math.tau), r6.uniform(0, kr * 0.45)
            x, z = kx + math.cos(a) * rr, kz + math.sin(a) * rr
            if is_free(x, z, 3.2):
                g = min(ground_y(x + dx, z + dz) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)))
                vput(r6.choice(["oak0", "oak1", "oak2", "blossom0", "pine0", "pine2", "fruittree2"]), x, z, r6.uniform(0, 360),
                     r6.uniform(1.2, 1.6), y=max(0.0, g - 0.4), r=3.2)
                break

# brook spring: the brook comes out of a stone culvert set into a grassy bank just inside the west wall, with mossy
# sandstone rocks on both sides, reeds and a mossy log
_sx = -168.5
_sq, _ = poly_nearest((_sx, -150.5), CREEK_PTS)
_sz = _sq[1]
clear_village(-164.0, _sz, 9.5)
vput("culvert0", _sx, _sz, 90, r=7)
_mcy, _mR = hill_ball(10.0, 5.6)
ball(-180.5, round(_mcy, 2), round(_sz, 2), round(_mR, 2), "Grass")
for bx, bdz, br in ((-165.6, 6.9, 3.4), (-165.4, -7.0, 3.6), (-161.8, 7.9, 3.0), (-162.2, -7.9, 2.8)):
    ball(bx, -1.3, round(_sz + bdz, 2), br, "Sandstone")
    ball(bx + 0.4, round(-1.3 + br - 2.4, 2), round(_sz + bdz, 2), 2.6, "LeafyGrass")
vput("reeds0", -160.5, _sz - 4.4, 30)
vput("reeds2", -157.8, _sz + 4.6, 140)
vput("reeds1", -163.4, _sz + 4.2, 250)
vput("mossylog0", -155.8, _sz + 9.6, 12, r=2.5)
vput("shroom1", -156.8, _sz - 6.8, 40)

# the windmill stands on its hill
for e in village:
    if e[0].startswith("windmill"):
        continue

# ====================================================================== v5: zone detail pass (templates)
# docs/MAP_v4.md section 17. Part flags: SOLID (8) = always collides, GHOST (4) = never collides. New template
# names are not in WorldBuilder's SOLID prefix table, so a part only collides when it is flagged SOLID here.

def ghost_all(m):
    for p in m.parts:
        p["flags"] = GHOST
    return m


def solid_all(m):
    for p in m.parts:
        p["flags"] = SOLID
    return m


RAINBOW = ["#ff4f6b", "#ff9a3d", "#ffd84a", "#ff8fd1", "#b07dff", "#5fb8ff", "#ffffff"]
CRYSTAL_COLS = ["#ff3df0", "#3de0ff", "#ffb13d", "#a46bff", "#7dff5a"]
SHROOM_NEON = [("#3dfff0", "#d9fffb"), ("#ff4fd8", "#ffd6f6"), ("#9dff3d", "#efffd6"), ("#b77dff", "#efe4ff")]
AURORA = [("#5dffb0", "#c8ffe6", "#2fe0a0"), ("#3ff0e0", "#c9fbff", "#28c8e8"), ("#b07dff", "#e6d6ff", "#8a5cff"),
          ("#ff8fe0", "#ffd6f4", "#ff5fc8")]


# ---------------------------------------------------------------- Meme Meadow
def t_roundoak(v):
    """Lollipop oak: one big round crown, two side puffs and a sunny top (cheap grove tree)."""
    m = Model()
    trunk = "#8b5a33"
    g0, g1 = [("#4fae3f", "#62c24b"), ("#3f9a36", "#52b043"), ("#6cc94a", "#86da5c")][v % 3]
    h = 4.2 + v * 0.5
    m.C(h, 1.2, (0, h / 2, 0), trunk, m="Wood")
    solid(m)
    m.E((2.6, 0.7, 2.6), (0, 0.15, 0), trunk, m="Wood")
    m.E((6.2, 5.6, 6.2), (0, h + 2.2, 0), g0, m="Grass")
    m.E((3.6, 3.2, 3.6), (2.3, h + 1.0, 0.8), g1, m="Grass")
    m.E((3.4, 3.0, 3.4), (-2.0, h + 1.4, -1.0), g1, m="Grass")
    m.E((2.4, 1.6, 2.4), (-0.6, h + 4.4, 0.6), shade(g0, 1.18), m="Grass")
    return m


def t_birch(v):
    """White birch with dark bark marks and an airy crown (v1: golden autumn crown)."""
    m = Model()
    h = 7.0 + v * 0.8
    m.C(h, 0.85, (0, h / 2, 0), "#f4f1ea", m="Wood")
    solid(m)
    for k, y in enumerate((1.5, 3.1, 4.7, 6.0)):
        a = k * 2.2 + 0.4
        m.B((0.46, 0.16, 0.12), (math.cos(a) * 0.41, y, math.sin(a) * 0.41), "#2b2a2e", (0, 90 - math.degrees(a), 0))
    m.seg((0, h * 0.62, 0), (1.3, h * 0.86, 0.3), 0.32, "#e8e3d8", m="Wood")
    cols = [("#9ad85a", "#b4e46e", "#86c94c"), ("#ffd84a", "#ffe27a", "#ffc23a")][v % 2]
    m.E((3.8, 4.4, 3.8), (0, h + 0.6, 0), cols[0], m="Grass")
    m.E((2.8, 3.2, 2.8), (1.4, h - 0.7, 0.5), cols[1], m="Grass")
    m.E((2.6, 3.0, 2.6), (-1.2, h - 0.3, -0.6), cols[2], m="Grass")
    return m


def t_giantblossom(v):
    """Landmark cherry blossom tree with petals on the grass (meadow edge, sways)."""
    m = Model()
    wood = "#6e4a3a"
    m.C(7.0, 2.2, (0, 3.5, 0), wood, m="Wood")
    solid(m)
    for k in range(3):
        a = k * math.tau / 3 + 0.3
        m.E((2.6, 1.0, 1.2), (math.cos(a) * 1.2, 0.3, math.sin(a) * 1.2), wood, (0, -math.degrees(a), 0), m="Wood")
    m.seg((0, 5.5, 0), (3.2, 8.4, 0.8), 0.9, wood, m="Wood")
    m.seg((0, 6.0, 0), (-3.0, 8.8, -0.6), 0.85, wood, m="Wood")
    pinks = ["#ffb7d5", "#ff9ec7", "#ffc9e0", "#ffd6e8"]
    for i, (x, y, z, d) in enumerate([(0, 10.4, 0, 8.6), (3.6, 9.4, 1.0, 6.2), (-3.4, 9.6, -0.8, 6.4),
                                      (0.4, 12.6, 0.4, 5.8), (-1.0, 9.0, 3.2, 5.6), (1.2, 9.2, -3.2, 5.6)]):
        m.E((d, d * 0.82, d), (x, y, z), pinks[i % 4], m="Grass")
    for x, z, d in ((3.5, 2.0, 2.6), (-2.6, 3.4, 2.0), (1.0, -4.0, 2.3)):
        m.C(0.06, d, (x, 0.04, z), "#ffc4dc")
        ghost(m)
    return m


def t_flowerrow(v, L=16.0):
    """One colour band of a flower field: a leafy row, bloom carpets and single blooms (all walk-through)."""
    m = Model()
    rnd = random.Random(5100 + v)
    c = RAINBOW[v % len(RAINBOW)]
    m.E((L + 0.6, 0.6, 2.8), (0, 0.1, 0), "#4caf43", m="Grass")
    n = 4
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        m.E((L / n + 1.0, 0.8, 2.6), (x, 0.5, rnd.uniform(-0.1, 0.1)), c)
    for i in range(6):
        x = -L / 2 + 1.2 + (L - 2.4) * i / 5 + rnd.uniform(-0.4, 0.4)
        m.E(0.8, (x, 0.98, rnd.uniform(-0.6, 0.6)), shade(c, 1.3) if i % 2 else shade(c, 0.9))
    return ghost_all(m)


def t_mushring(v):
    """Fairy ring: nine toadstools around a spotted big one (walk-through)."""
    m = Model()
    rnd = random.Random(5200 + v)
    caps = [["#e63946", "#ff6b6b"], ["#ff8a3d", "#ffd23f"], ["#c77dff", "#ff8fd1"]][v % 3]
    n = 9
    for k in range(n):
        a = k * math.tau / n + rnd.uniform(-0.15, 0.15)
        r = 3.4 + rnd.uniform(-0.3, 0.3)
        s = rnd.uniform(0.6, 1.0)
        x, z = math.cos(a) * r, math.sin(a) * r
        m.C(0.8 * s, 0.36 * s, (x, 0.4 * s, z), "#f5ecd9")
        m.E((1.3 * s, 0.75 * s, 1.3 * s), (x, 0.88 * s, z), caps[k % 2])
    m.C(1.4, 0.6, (0, 0.7, 0), "#f5ecd9")
    m.E((2.2, 1.2, 2.2), (0, 1.55, 0), caps[0])
    for a in (0.3, 2.4, 4.4):
        m.E((0.42, 0.22, 0.42), (math.cos(a) * 0.62, 2.0, math.sin(a) * 0.62), "#ffffff")
    return ghost_all(m)


def t_woodbridge(v):
    """Wooden footbridge for the meadow path over the brook (runs along Z): deck top y = 1.3, ramps both ends."""
    m = Model()
    plank, dark, rail = "#c08850", "#7a4b2a", "#a36a3a"
    m.B((8.0, 0.5, 7.0), (0, 1.05, 0), plank, m="WoodPlanks")
    m.W((8.0, 1.3, 5.0), (0, 0.65, -6.0), plank, (0, 0, 0), m="WoodPlanks")
    m.W((8.0, 1.3, 5.0), (0, 0.65, 6.0), plank, (0, 180, 0), m="WoodPlanks")
    for sx in (-2.8, 2.8):
        m.B((0.6, 0.6, 16.4), (sx, 0.5, 0), dark, m="Wood")
    for sd in (-1, 1):
        x = sd * 3.75
        m.seg((x, 1.7, -8.3), (x, 2.75, -3.4), 0.3, rail, m="Wood")
        m.seg((x, 2.75, -3.4), (x, 2.75, 3.4), 0.3, rail, m="Wood")
        m.seg((x, 2.75, 3.4), (x, 1.7, 8.3), 0.3, rail, m="Wood")
        for z, y0, y1 in ((-8.3, 0.0, 1.9), (-3.4, 1.3, 2.95), (3.4, 1.3, 2.95), (8.3, 0.0, 1.9)):
            m.C(y1 - y0, 0.42, (x, (y0 + y1) / 2, z), dark, m="Wood")
    solid_all(m)
    for sd in (-1, 1):                                      # flower boxes on the deck posts
        m.E((0.9, 0.5, 0.9), (sd * 3.75, 3.1, -3.4), "#ff6b9a")
        m.E((0.9, 0.5, 0.9), (sd * 3.75, 3.1, 3.4), "#ffd84a")
        ghost(m, 2)
    return m


def t_parasol(v):
    m = Model()
    m.C(4.4, 0.18, (0, 2.2, 0), "#f5f5f5", m="Metal")
    m.E((5.2, 1.3, 5.2), (0, 4.3, 0), ["#ff4f6b", "#3fa7ff"][v % 2], m="Fabric")
    m.E((3.0, 1.2, 3.0), (0, 4.65, 0), "#ffffff", m="Fabric")
    m.E(0.4, (0, 5.3, 0), "#ffd84a")
    return ghost_all(m)


def t_stick(v):
    m = Model()
    m.C(1.7, 0.13, (0, 0.85, 0), "#f5f5f5")
    return ghost_all(m)


def t_skep(v):
    """Straw beehive dome on a stump stand."""
    m = Model()
    m.C(0.9, 2.0, (0, 0.45, 0), "#8b5a33", m="Wood")
    m.E((2.2, 2.6, 2.2), (0, 2.1, 0), "#e8b941", m="Fabric")
    for y in (1.55, 2.25, 2.85):
        k = 2.2 * math.sqrt(max(0.05, 1 - ((y - 2.1) / 1.3) ** 2))
        m.E((k + 0.08, 0.18, k + 0.08), (0, y, 0), "#c8962e", m="Fabric")
    m.E((0.55, 0.45, 0.25), (0, 1.3, -0.98), "#3a2a1a")
    return ghost_all(m)


def t_stump(v):
    m = Model()
    m.C(1.4, 2.2, (0, 0.7, 0), "#7a4b2a", m="Wood")
    m.C(0.06, 1.9, (0, 1.42, 0), "#e3b77d")
    m.E((1.2, 0.5, 0.9), (0.9, 0.35, 0.6), "#5fc24a", m="Grass")
    return ghost_all(m)


def t_tuft(v):
    """Tall grass tuft: three leaning blades (walk-through)."""
    m = Model()
    rnd = random.Random(5300 + v)
    greens = ["#5cbc48", "#4caf43", "#6fcf52"]
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.3, 0.3)
        h = rnd.uniform(1.5, 2.3)
        m.E((0.32, h, 0.55), (math.cos(a) * 0.3, h * 0.38, math.sin(a) * 0.3), greens[(k + v) % 3],
            (0, -math.degrees(a), rnd.uniform(10, 22)), m="Grass")
    return ghost_all(m)


def t_rowboat(v):
    m = Model()
    m.E((2.4, 1.1, 4.8), (0, 0.1, 0), "#b0703c", m="WoodPlanks")
    m.E((2.0, 0.9, 4.2), (0, 0.32, 0), "#7a4b2a", m="WoodPlanks")
    m.B((2.0, 0.16, 0.7), (0, 0.45, 0.2), "#c08850", m="WoodPlanks")
    for sd in (-1, 1):
        m.seg((sd * 0.8, 0.6, 0.4), (sd * 2.2, 0.0, -0.9), 0.14, "#d8b07a", m="Wood")
    return ghost_all(m)


# ---------------------------------------------------------------- Desert of Drip
def t_saguaro(v):
    """Saguaro cactus; v0/v2/v3 carry blooms (pink / yellow / white)."""
    m = Model()
    g = ["#4caf50", "#43a64a", "#52b556", "#4caf50"][v % 4]
    h = 5.6 + (v % 3) * 1.3
    m.C(h, 1.7, (0, h / 2, 0), g)
    solid(m)
    m.E((1.7, 1.1, 1.7), (0, h, 0), g)
    arms = [(1, 0.45, 1.3), (-1, 0.62, 1.0)] if v % 2 == 0 else [(1, 0.55, 1.6)]
    tops = [(0, h + 0.45, 0)]
    for sd, fy, L in arms:
        y = h * fy
        m.C(1.3, 0.85, (sd * 1.2, y, 0), g, axis="x")
        m.C(L + 0.4, 0.85, (sd * 1.75, y + (L + 0.4) / 2 - 0.2, 0), g)
        m.E(0.85, (sd * 1.75, y + L + 0.2, 0), g)
        tops.append((sd * 1.75, y + L + 0.55, 0))
    bloom = {0: "#ff5fa8", 2: "#ffd23f", 3: "#ffffff"}.get(v % 4)
    if bloom:
        for x, y, z in tops:
            m.E((0.62, 0.38, 0.62), (x, y, z), bloom)
    return m


def t_barrelcactus(v):
    m = Model()
    col = ["#5bb85a", "#4fae5a", "#6cc463"][v % 3]
    m.E((2.2, 1.9, 2.2), (0, 0.85, 0), col)
    m.E((2.32, 0.5, 2.32), (0, 0.85, 0), shade(col, 0.82))
    m.E((0.95, 0.45, 0.95), (0, 1.82, 0), ["#ff5fa8", "#ffb13d", "#ff4f4f"][v % 3])
    m.E(0.36, (0, 1.98, 0), "#ffe066")
    return ghost_all(m)


def t_pricklypear(v):
    m = Model()
    g = ["#5fae4f", "#6cbc5a"][v % 2]
    pads = [(0, 1.0, 0, 0), (0.9, 2.2, 0, -25), (-0.8, 2.0, 0.1, 30), (0.2, 3.1, 0, 5), (1.6, 3.0, 0.1, -40)]
    for x, y, z, rz in pads:
        m.E((1.6, 2.1, 0.45), (x, y, z), g, (0, 0, rz))
    fruit = ["#ff3d8b", "#ffd23f"][v % 2]
    for x, y in ((0.25, 4.15), (1.35, 3.25), (2.15, 3.85)):
        m.E((0.5, 0.45, 0.42), (x, y, 0), fruit)
    return ghost_all(m)


def t_dflowers(v):
    m = Model()
    rnd = random.Random(5400 + v)
    pal = [["#ff7a3d", "#ffd23f"], ["#ff4fa0", "#ffffff"], ["#ffd23f", "#ff4f4f"], ["#c77dff", "#ffe066"]][v % 4]
    m.E((1.9, 0.55, 1.6), (0, 0.15, 0), "#8fae5a", m="Grass")
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.3, 0.3)
        m.E(0.58, (math.cos(a) * 0.5, 0.62 + rnd.uniform(0, 0.15), math.sin(a) * 0.45), pal[k % 2])
    return ghost_all(m)


def t_ribcage(v):
    """Half-buried giant skeleton: spine along X, four rib pairs arching over (walk-through)."""
    m = Model()
    bone = "#f2ead8"
    m.C(15.0, 1.0, (0, 0.5, 0), bone, axis="x")
    for i in range(4):
        x = -4.5 + i * 3.0
        s = 1.0 - abs(i - 1.5) * 0.12
        for sd in (-1, 1):
            p0, p1, p2 = (x, 0.8, 0), (x + 0.4, 4.6 * s, sd * 2.4 * s), (x + 0.9, -0.2, sd * 4.4 * s)
            m.seg(p0, p1, 0.6, bone)
            m.seg(p1, p2, 0.55, bone)
    return ghost_all(m)


def t_column(v):
    """Sandstone column: v0 intact with capital, v1 broken, v2 toppled (lying along X)."""
    m = Model()
    sand, dark = "#ecc995", "#d2a86e"
    m.B((2.8, 0.8, 2.8), (0, 0.4, 0), dark, m="Concrete")
    if v == 0:
        m.C(7.4, 1.9, (0, 4.5, 0), sand, m="Concrete")
        m.B((2.7, 0.7, 2.7), (0, 8.5, 0), dark, m="Concrete")
    elif v == 1:
        m.C(4.2, 1.9, (0, 2.9, 0), sand, m="Concrete")
        m.W((1.9, 1.0, 1.0), (0.2, 5.5, -0.3), sand, (0, 30, 0), m="Concrete")
    else:
        m.C(6.0, 1.9, (4.2, 0.95, 0), sand, axis="x", m="Concrete")
        m.C(1.6, 1.9, (8.4, 0.9, 0.6), sand, r=(0, 20, 0), m="Concrete")
    solid_all(m)
    return m


def t_lintel(v):
    m = Model()
    m.B((2.8, 1.3, 9.6), (0, 0, 0), "#d9b07a", m="Concrete")
    m.B((2.9, 0.3, 9.7), (0, -0.55, 0), "#b8875a", m="Concrete")
    return solid_all(m)


def t_ruinwall(v):
    m = Model()
    sand, dark = "#e2bd84", "#b8875a"
    m.B((8.0, 3.2, 1.6), (0, 1.6, 0), sand, m="Concrete")
    m.B((3.2, 1.8, 1.6), (-2.4, 4.1, 0), sand, m="Concrete")
    m.W((1.6, 1.3, 2.0), (-0.1, 3.85, 0), sand, (0, 90, 0), m="Concrete")
    solid(m, 3)
    m.B((7.6, 0.35, 1.7), (0, 2.4, 0), dark, m="Concrete")
    m.B((1.4, 1.0, 1.2), (3.2 + v, 0.5, 2.0), sand, (0, 25, 8), m="Concrete")
    m.B((1.0, 0.8, 1.0), (1.4, 0.4, 2.6), sand, (0, 50, 0), m="Concrete")
    return m


def t_obelisk(v):
    m = Model()
    sand, gold = "#ecc995", "#ffcc33"
    m.B((3.2, 0.9, 3.2), (0, 0.45, 0), "#d2a86e", m="Concrete")
    m.B((1.9, 8.6, 1.9), (0, 5.2, 0), sand, m="Concrete")
    solid(m, 2)
    m.B((1.3, 1.3, 1.3), (0, 9.7, 0), gold, (45, 0, 45), m="Foil")
    for y in (3.4, 6.6):
        m.B((1.96, 0.3, 1.96), (0, y, 0), "#c1813f", m="Concrete")
    return m


def t_minipyramid(v):
    m = Model()
    cols = ["#e8c58e", "#dcb47a", "#e8c58e", "#dcb47a"]
    for i in range(4):
        s = 9.0 - i * 2.2
        m.B((s, 1.8, s), (0, 0.9 + i * 1.8, 0), cols[i], m="Concrete")
    solid(m, 4)
    m.B((1.4, 1.4, 1.4), (0, 7.6, 0), "#ffcc33", (45, 0, 45), m="Foil")
    return m


def t_brokenwagon(v):
    m = Model()
    wood, dark = "#9a6a3c", "#5a3a20"
    m.B((3.6, 1.0, 6.4), (0.3, 1.25, 0), wood, (0, 0, 14), m="WoodPlanks")
    solid(m)
    for zz in (-2.2, 2.2):
        m.C(0.3, 2.8, (2.15, 1.4, zz), dark, axis="x", m="Wood")
    m.C(0.3, 2.8, (-3.7, 0.15, 1.8), dark, m="Wood")
    m.C(0.34, 0.7, (-3.7, 0.3, 1.8), "#c9c9d1", m="Metal")
    m.seg((1.9, 1.9, 1.2), (0.7, 4.0, 1.2), 0.2, dark, m="Wood")
    m.seg((0.7, 4.0, 1.2), (-0.8, 3.3, 1.2), 0.2, dark, m="Wood")
    m.E((3.0, 0.25, 2.6), (-1.6, 0.9, -1.0), "#f4ecd8", (0, 10, 36), m="Fabric")
    m.B((1.4, 1.4, 1.4), (-2.6, 0.7, -2.6), "#b07a44", (0, 20, 0), m="WoodPlanks")
    m.C(1.5, 1.2, (3.8, 0.6, -1.2), "#8b5a33", axis="z", m="WoodPlanks")
    return m


def t_windpump(v):
    """Western windpump tower (the fan wheel is the separate Spin model windfan0 at WINDPUMP_HUB)."""
    m = Model()
    steel, dark = "#c9ccd6", "#5a5f6e"
    H = 12.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.seg((sx * 1.8, 0, sz * 1.8), (sx * 0.45, H, sz * 0.45), 0.28, steel, m="Metal")
    solid(m, 4)
    for sz in (-1, 1):
        m.seg((-1.45, 2.8, sz * 1.45), (1.05, 7.0, sz * 1.05), 0.16, steel, m="Metal")
        m.seg((1.45, 2.8, sz * 1.45), (-1.05, 7.0, sz * 1.05), 0.16, steel, m="Metal")
    m.B((1.6, 0.3, 1.6), (0, H, 0), dark, m="Metal")
    m.C(2.4, 0.8, (0, H + 0.9, 0.1), dark, axis="z", m="Metal")
    m.seg((0, H + 0.9, 1.2), (0, H + 1.0, 4.0), 0.16, dark, m="Metal")
    m.B((0.1, 1.6, 2.4), (0, H + 1.3, 4.6), "#d64545", m="Metal")
    m.C(2.6, 3.6, (3.8, 1.3, 0.6), "#8b5a33", m="WoodPlanks")
    m.C(0.3, 3.7, (3.8, 2.2, 0.6), "#5a5f6e", m="Metal")
    return m


WINDPUMP_HUB = (0.0, 12.9, -1.25)


def t_windfan(v):
    """Windpump fan wheel; spins about its own Z (pivot at the hub)."""
    m = Model()
    m.E(0.8, (0, 0, 0), "#5a5f6e", m="Metal")
    for k in range(10):
        a = k * math.tau / 10
        rot = euler_xyz(mat_mul(mat_rz(a - math.pi / 2), mat_ry(math.radians(25))))
        m.B((0.7, 2.3, 0.06), (math.cos(a) * 1.75, math.sin(a) * 1.75, 0), ["#f0f0f4", "#d64545"][k % 2], rot, m="Metal")
    return ghost_all(m)


def t_hoodoo(v):
    """Balancing rock spire (desert edge)."""
    m = Model()
    cols = [["#d39a62", "#e0aa70", "#c98a55", "#b97a48"], ["#e0aa70", "#d39a62", "#e8b47a", "#c98a55"]][v % 2]
    k = 1.0 + 0.25 * (v % 3)
    m.E((3.4, 2.8, 3.2), (0, 1.1, 0), cols[0], m="Slate")
    m.E((2.3, 3.2 * k, 2.1), (0.1, 2.4 + 1.6 * k, 0), cols[1], m="Slate")
    solid(m, 2)
    m.E((1.5, 2.2, 1.5), (-0.1, 3.8 + 3.0 * k, 0.1), cols[2], m="Slate")
    m.E((3.2, 1.1, 2.8), (0.2, 4.9 + 3.6 * k, 0), cols[3], m="Slate")
    return m


def t_pottery(v):
    m = Model()
    clay = ["#c8643c", "#d98a4e"][v % 2]
    m.E((1.4, 1.8, 1.4), (0, 0.85, 0), clay)
    m.C(0.7, 0.62, (0, 1.95, 0), clay)
    m.C(0.14, 0.86, (0, 2.3, 0), shade(clay, 0.8))
    m.E((1.1, 1.0, 1.0), (1.4, 0.3, 0.6), clay, (0, 0, 70))
    m.B((0.5, 0.08, 0.4), (1.0, 0.04, -0.8), clay, (0, 30, 0))
    return ghost_all(m)


def t_palmb(v):
    """Cheaper palm: three trunk segments, six fronds, coconuts (oasis and backdrop)."""
    m = Model()
    h = 8.0 + v
    sd = 1 if v % 2 == 0 else -1
    pts = [(0, 0, 0)] + [(sd * math.sin(i * 0.45) * 1.5, i * h / 3, 0) for i in (1, 2, 3)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 1.05 - 0.12 * i, ["#a8743f", "#b8844a", "#a8743f"][i], m="Wood")
    solid(m, 3)
    top = pts[-1]
    for k in range(6):
        ang = k * math.tau / 6 + 0.3
        tip = (top[0] + math.cos(ang) * 4.6, top[1] - 1.9, top[2] + math.sin(ang) * 4.6)
        m.seg(top, tip, 1.0, ["#3fae4f", "#4fc05a"][k % 2], kind="E", m="Grass")
    for k in range(2):
        ang = k * math.pi + 0.8
        m.E(0.8, (top[0] + math.cos(ang) * 0.55, top[1] - 0.6, top[2] + math.sin(ang) * 0.55), "#7a5230")
    return m


def t_keg(v):
    m = Model()
    m.C(1.7, 1.4, (0, 0.85, 0), "#9a6a3c", m="WoodPlanks")
    m.C(0.16, 1.48, (0, 0.4, 0), "#4a4a55", m="Metal")
    m.C(0.16, 1.48, (0, 1.3, 0), "#4a4a55", m="Metal")
    return ghost_all(m)


# ---------------------------------------------------------------- Neon Volcano
def t_bigcrystal(v):
    """Big glowing crystal cluster (edge decor, PointLight in its colour)."""
    m = Model()
    rnd = random.Random(5500 + v)
    col = CRYSTAL_COLS[v % len(CRYSTAL_COLS)]
    col2 = shade(col, 1.35)
    m.B((1.9, 11.0, 1.9), (0, 5.0, 0), col, (rnd.uniform(-6, 6), rnd.uniform(0, 90), rnd.uniform(-6, 6)), m="Neon")
    solid(m)
    m.B((1.35, 1.35, 1.35), (0, 10.6, 0), col2, (45, 20, 45), m="Neon")
    for k in range(5):
        a = k * math.tau / 5 + rnd.uniform(-0.3, 0.3)
        h = rnd.uniform(3.5, 7.0)
        x, z = math.cos(a) * 1.6, math.sin(a) * 1.6
        tilt = rnd.uniform(14, 28)
        m.B((1.2, h, 1.2), (x, h / 2 - 0.4, z), col2 if k % 2 else col, (math.sin(a) * tilt, rnd.uniform(0, 90), -math.cos(a) * tilt), m="Neon")
    m.E((5.6, 1.6, 5.6), (0, 0.1, 0), "#2a2233", m="Slate")
    if v % 2 == 0:                                  # light on some colours only (fewer PointLights for phones)
        m.fx.append("glow")
    return m


def t_neonshroom(v):
    """Three glowing mushrooms (walk-through)."""
    m = Model()
    cap = SHROOM_NEON[v % 4][0]
    for x, z, s in ((0, 0, 1.0), (1.0, 0.6, 0.7), (-0.8, 0.9, 0.55)):
        m.C(1.1 * s, 0.38 * s, (x, 0.55 * s, z), "#e8e0f0")
        m.E((1.5 * s, 0.8 * s, 1.5 * s), (x, 1.15 * s, z), cap, m="Neon")
    return ghost_all(m)


def t_bigshroom(v):
    """Giant glowing mushroom (edge decor)."""
    m = Model()
    cap, spot = SHROOM_NEON[v % 4]
    m.E((7.8, 3.6, 7.8), (0, 6.8, 0), cap, m="Neon")
    m.C(6.0, 1.6, (0, 3.0, 0), "#e8e0f0")
    solid(m)
    m.E((2.6, 0.8, 2.6), (0, 0.2, 0), "#d8cce6")
    m.E((7.4, 1.2, 7.4), (0, 5.8, 0), shade(cap, 0.45))
    m.E((1.4, 0.45, 1.4), (0, 8.62, 0), spot)
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        t = 18.7
        m.E((1.25, 0.42, 1.25), (math.cos(a) * 2.3, 8.22, math.sin(a) * 2.3), spot,
            (math.sin(a) * t, 0, -math.cos(a) * t))
    if v % 2 == 0:                                  # light on half the colours only (fewer PointLights for phones)
        m.fx.append("glow")
    return m


def t_ashtree(v):
    """Charred tree with lavender-grey ash puffs and glowing ember fruit."""
    m = Model()
    bark = "#2b2230"
    m.seg((0, 0, 0), (0.2, 4.2, 0), 1.0, bark, m="Wood")
    solid(m)
    m.seg((0.15, 3.0, 0), (1.8, 4.6, 0.3), 0.5, bark, m="Wood")
    m.seg((0.15, 3.4, 0), (-1.6, 4.9, -0.2), 0.45, bark, m="Wood")
    cols = [("#a77fd0", "#c39ae6", "#8e66b8"), ("#8f7fc9", "#ab9de0", "#7565ad")][v % 2]   # ashen lilac puffs
    m.E((4.8, 3.6, 4.8), (0.1, 5.7, 0), cols[0], m="Grass")
    m.E((3.0, 2.4, 3.0), (1.9, 4.9, 0.5), cols[1], m="Grass")
    m.E((2.8, 2.2, 2.8), (-1.7, 5.2, -0.3), cols[2], m="Grass")
    for a, y in ((0.4, 5.0), (2.5, 6.3), (4.4, 4.7)):
        m.E(0.5, (math.cos(a) * 2.2, y, math.sin(a) * 2.2), "#ff8a2a", m="Neon")
    m.B((0.16, 1.6, 0.12), (0.12, 1.7, -0.48), "#ff6a1a", m="Neon")
    return m


def t_obspike(v):
    """Tall obsidian spike with a glowing crack (edge decor)."""
    m = Model()
    rnd = random.Random(5600 + v)
    h = 7.0 + v * 2.0
    m.B((2.0, h, 2.0), (0, h / 2 - 0.5, 0), "#2a1f3a", (rnd.uniform(-5, 5), 45, rnd.uniform(-5, 5)), m="Glass")
    solid(m)
    m.B((1.3, h * 0.3, 1.3), (0, h - 0.2, 0), "#3a2d4e", (0, 20, 0), m="Glass")
    for sd in (-1, 1):
        hh = h * rnd.uniform(0.4, 0.55)
        m.B((1.2, hh, 1.2), (sd * 1.4, hh / 2 - 0.4, rnd.uniform(-0.6, 0.6)), "#2a1f3a", (0, rnd.uniform(0, 90), -sd * 18), m="Glass")
    m.B((0.22, h * 0.55, 0.22), (0.2, h * 0.4, -1.02), "#ff5a1f", (0, 0, 6), m="Neon")
    return m


def t_vent(v):
    """Steam vent: a low rock ring with a glowing throat; the game puts a steam ParticleEmitter on the glow."""
    m = Model()
    m.E((1.3, 0.2, 1.3), (0, 0.62, 0), "#ff9a3d", m="Neon")
    m.E((4.6, 1.0, 4.6), (0, 0.0, 0), "#4a4058", m="Slate")
    m.E((2.2, 0.5, 2.2), (0, 0.36, 0), "#1e1826", m="Slate")
    for a in (0.6, 2.7, 4.6):
        m.E((0.9, 0.6, 0.8), (math.cos(a) * 2.5, 0.15, math.sin(a) * 2.5), "#3b3343", m="Slate")
    m.fx.append("steam")
    return ghost_all(m)


def t_lavapool(v):
    """Bubbling lava pool on a basalt rim (light + sparks on the first Neon part, which stays unrotated)."""
    m = Model()
    m.E((5.6, 0.36, 4.0), (0, 0.16, 0), "#ff6a00", m="Neon")
    m.E((7.2, 0.6, 5.4), (0, 0.04, 0), "#2a2233", m="Slate")
    m.E((2.8, 0.38, 2.0), (0.6, 0.2, 0.3), "#ffc83d", m="Neon")
    m.E((1.4, 0.8, 1.1), (3.2, 0.2, 1.2), "#3b3343", m="Slate")
    m.E((1.1, 0.7, 1.0), (-3.0, 0.2, -1.4), "#3b3343", m="Slate")
    m.fx.append("lava")
    return ghost_all(m)


def t_basalt(v):
    """Cluster of basalt columns with a glowing seam (edge decor)."""
    m = Model()
    rnd = random.Random(5700 + v)
    for k in range(5):
        a = k * math.tau / 5 + rnd.uniform(-0.3, 0.3)
        r = 0.0 if k == 0 else rnd.uniform(1.6, 2.2)
        h = rnd.uniform(6.5, 9.5) if k == 0 else rnd.uniform(2.5, 6.5)
        m.C(h, rnd.uniform(1.7, 2.3), (math.cos(a) * r, h / 2 - 0.3, math.sin(a) * r), ["#3a3346", "#463e55"][k % 2], m="Slate")
    solid(m, 5)
    m.B((0.2, 3.0, 0.2), (0.9, 1.3, -0.9), "#ff6a1a", (0, 45, 0), m="Neon")
    return m


def t_pedestal(v):
    m = Model()
    m.E((4.2, 0.9, 4.2), (0, 0.1, 0), "#2a2233", m="Slate")
    m.C(1.7, 2.6, (0, 0.85, 0), "#3b3343", m="Slate")
    solid(m)
    m.C(0.3, 2.8, (0, 1.55, 0), CRYSTAL_COLS[v % 5], m="Neon")
    return m


def t_floatgem(v):
    """Floating gem; spins about its own Y (pivot at its centre)."""
    m = Model()
    col = CRYSTAL_COLS[v % 5]
    m.B((1.5, 2.6, 1.5), (0, 0, 0), col, (0, 45, 0), m="Neon", tr=0.05)
    m.B((1.06, 1.06, 1.06), (0, 1.3, 0), shade(col, 1.3), (45, 0, 45), m="Neon", tr=0.05)
    m.B((1.06, 1.06, 1.06), (0, -1.3, 0), shade(col, 0.85), (45, 0, 45), m="Neon", tr=0.05)
    return ghost_all(m)


# ---------------------------------------------------------------- Frosty Peaks
def t_auroracrystal(v):
    """Aurora-coloured ice crystal cluster (big ones glow)."""
    m = Model()
    rnd = random.Random(5800 + v)
    cols = AURORA[v % 4]
    for i in range(4):
        h = 8.0 if i == 0 else rnd.uniform(3.0, 5.6)
        x, z = (0, 0) if i == 0 else (rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5))
        tx, tz = (rnd.uniform(-6, 6), rnd.uniform(-6, 6)) if i == 0 else (x * 13, -z * 13)
        w = 1.4 if i == 0 else 1.0
        yaw = rnd.uniform(0, 90)
        m.B((w, h, w), (x, h / 2 - 0.3, z), cols[i % 3], (tz, yaw, tx), m="Neon", tr=0.1)
        if i < 2:
            ux = -math.sin(math.radians(tx)) * h / 2
            uz = math.sin(math.radians(tz)) * h / 2
            m.B((w * 0.72, w * 0.72, w * 0.72), (x + ux, h - 0.3, z + uz), cols[1], (45 + tz, yaw, 35 + tx), m="Neon", tr=0.1)
    m.E((4.2, 1.3, 4.2), (0, 0.1, 0), SNOW, m="Sand")
    if v in (0, 2):                                 # 4-7 are the light-free backdrop copies; 1 and 3 lost theirs too
        m.fx.append("glow")
    return m


def t_skate(v):
    """Skating marks on the frozen pond: thin, faint blade lines (v0 figure eight, v1 spiral, v2 heart), 36 short
    strokes each so the curves read smooth."""
    m = Model()
    pts = []
    n = 36
    for i in range(n + 1):
        t = i / n * math.tau
        if v == 0:
            pts.append((6.5 * math.sin(t), 3.6 * math.sin(2 * t)))
        elif v == 1:
            a, r = t * 1.6, 1.2 + 4.6 * i / n
            pts.append((math.cos(a) * r, math.sin(a) * r))
        else:
            # lobes toward +Z, point toward -Z: reads the right way up for players coming from the arch
            pts.append((0.32 * 16 * math.sin(t) ** 3, 0.32 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        m.B((L + 0.06, 0.05, 0.24), ((x0 + x1) / 2, 0.08, (z0 + z1) / 2), "#d7ebff",
            (0, math.degrees(math.atan2(-dz, dx)), 0), tr=0.3)
    return ghost_all(m)


def t_candycane(v):
    """Big candy cane stuck in the snow."""
    m = Model()
    R, Wt = "#e8283c", "#fbfbfb"
    H = 7.4
    m.C(0.5, 2.1, (0, 0.1, 0), SNOW, m="Sand")
    m.C(H, 0.8, (0, H / 2, 0), Wt)
    solid(m)
    for i in range(5):
        m.C(0.42, 0.86, (0, 0.9 + i * 1.3, 0), R, r=(0, 0, 68))
    pts = []
    for k in range(5):
        th = math.radians(180 - k * 45)
        pts.append((1.1 + 1.1 * math.cos(th), H + 1.1 * math.sin(th), 0))
    pts.append((2.2, H - 0.7, 0))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 0.8, R if k % 2 == 0 else Wt)
    return m


def t_fishhut(v):
    m = Model()
    m.B((4.0, 3.4, 3.4), (0, 1.7, 0), "#d64545", m="WoodPlanks")
    solid(m)
    m.W((4.5, 1.4, 1.9), (0, 4.1, -0.95), SNOW, (0, 0, 0), m="Sand")
    m.W((4.5, 1.4, 1.9), (0, 4.1, 0.95), SNOW, (0, 180, 0), m="Sand")
    m.B((1.1, 2.2, 0.1), (-0.8, 1.1, -1.74), "#5a3a20", m="WoodPlanks")
    m.B((0.9, 0.8, 0.1), (0.9, 2.2, -1.74), "#ffd76a", m="Glass")
    m.C(1.4, 0.5, (1.3, 4.6, 0.5), "#4a4a55", m="Metal")
    m.B((4.1, 0.3, 3.5), (0, 0.15, 0), "#f7f4ee", m="WoodPlanks")
    return m


def t_snowballs(v):
    m = Model()
    for x, y, z, d in ((0, 0.5, 0, 1.1), (0.95, 0.45, 0.2, 1.0), (0.45, 0.45, 0.9, 1.0), (0.5, 1.25, 0.35, 0.95)):
        m.E(d, (x, y, z), SNOW, m="Sand")
    return ghost_all(m)


def t_skis(v):
    m = Model()
    for sd in (-1, 1):
        m.B((0.42, 4.4, 0.12), (sd * 0.35, 1.9, 0), ["#3a86ff", "#ff5fa8"][v % 2], (8, 0, sd * 4))
        m.C(3.6, 0.12, (sd * 1.3, 1.6, 0.4), "#c0c6d0", r=(0, 0, 90 + sd * 12), m="Metal")
    m.E((2.6, 0.5, 1.4), (0, 0.1, 0.2), SNOW, m="Sand")
    return ghost_all(m)


def t_xmastree(v):
    """Decorated pine with glowing baubles and a star (Frosty Peaks edge)."""
    m = Model()
    m.C(2.2, 1.3, (0, 1.1, 0), "#6e4426", m="Wood")
    solid(m)
    greens = ["#1f6b45", "#257a4e", "#2c8857", "#349660"]
    for i in range(4):
        d = 8.4 - i * 1.8
        y = 2.6 + i * 2.2
        m.E((d, 3.0, d), (0, y, 0), greens[i], m="Grass")
        if i % 2 == 0:
            m.E((d * 0.75, 1.0, d * 0.75), (0, y + 1.0, 0), SNOW, (0, i * 30, 0), m="Sand")
    cols = ["#ff3d5a", "#ffd23f", "#3fa7ff", "#ff5fd8"]
    for k in range(8):
        a = k * 2.4
        tier = k % 4
        d = 8.4 - tier * 1.8
        y = 2.2 + tier * 2.2
        m.E(0.62, (math.cos(a) * d * 0.47, y, math.sin(a) * d * 0.47), cols[k % 4], m="Neon")
    m.B((1.3, 1.3, 0.35), (0, 11.4, 0), "#ffd23f", (0, 0, 45), m="Neon")
    m.B((1.3, 1.3, 0.35), (0, 11.4, 0), "#ffe680", m="Neon")
    return m


def t_icearch(v):
    """Natural ice arch for the backdrop."""
    m = Model()
    pts = [(-9 + 18 * (1 - math.cos(math.pi * k / 6)) / 2, 11 * math.sin(math.pi * k / 6), 0) for k in range(7)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 3.4 - 0.5 * math.sin(math.pi * (k + 0.5) / 6), "#a9dcff", m="Ice")
    m.E((5.0, 1.4, 3.6), (0, 11.9, 0), SNOW, m="Sand")
    m.E((4.0, 1.6, 4.0), (-9, 0.2, 0), SNOW, m="Sand")
    m.E((4.0, 1.6, 4.0), (9, 0.2, 0), SNOW, m="Sand")
    return m


# ---------------------------------------------------------------- cheap ground cover for every zone
def t_drygrass(v):
    """Golden desert grass tuft (walk-through)."""
    m = Model()
    rnd = random.Random(5900 + v)
    cols = ["#e2c065", "#d4a94e", "#c9b45a"]
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.3, 0.3)
        h = rnd.uniform(1.2, 1.9)
        m.E((0.28, h, 0.5), (math.cos(a) * 0.28, h * 0.36, math.sin(a) * 0.28), cols[(k + v) % 3],
            (0, -math.degrees(a), rnd.uniform(14, 26)), m="Grass")
    return ghost_all(m)


def t_shards(v):
    """Little glowing crystal shards poking out of the ground (walk-through)."""
    m = Model()
    rnd = random.Random(6000 + v)
    col = CRYSTAL_COLS[v % len(CRYSTAL_COLS)]
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.4, 0.4)
        h = rnd.uniform(1.0, 2.2) if k else 2.6
        x, z = (0.0, 0.0) if k == 0 else (math.cos(a) * 0.6, math.sin(a) * 0.6)
        tilt = 0 if k == 0 else 24
        m.B((0.55, h, 0.55), (x, h / 2 - 0.2, z), shade(col, 1.25) if k else col,
            (math.sin(a) * tilt, rnd.uniform(0, 90), -math.cos(a) * tilt), m="Neon")
    return ghost_all(m)


def t_iceshards(v):
    """Small icy shards in a snow lump (walk-through)."""
    m = Model()
    rnd = random.Random(6100 + v)
    cols = AURORA[v % 4] if v >= 2 else (("#7fe8ff", "#d8f8ff", "#3fc4ff") if v == 0 else ("#5fb8ff", "#c4ecff", "#3a8cff"))
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.4, 0.4)
        h = rnd.uniform(1.2, 2.0) if k else 2.8
        x, z = (0.0, 0.0) if k == 0 else (math.cos(a) * 0.55, math.sin(a) * 0.55)
        tilt = 0 if k == 0 else 22
        m.B((0.6, h, 0.6), (x, h / 2 - 0.2, z), cols[k], (math.sin(a) * tilt, rnd.uniform(0, 90), -math.cos(a) * tilt),
            m="Neon", tr=0.1)
    m.E((2.0, 0.7, 2.0), (0, 0.0, 0), SNOW, m="Sand")
    return ghost_all(m)


def t_pebbles(v):
    """Three flat pebbles (v0 grey, v1 sand, v2 dark with an ember glow, v3 icy)."""
    m = Model()
    rnd = random.Random(6200 + v)
    col = ["#a3a3ab", "#d2a26c", "#3a3242", "#b8d2ea"][v % 4]
    for k in range(3):
        a = k * math.tau / 3 + rnd.uniform(-0.5, 0.5)
        d = rnd.uniform(0.7, 1.3)
        m.E((d * 1.3, d * 0.5, d), (math.cos(a) * 0.9, d * 0.15, math.sin(a) * 0.9), col, (0, rnd.uniform(0, 180), 0), m="Slate")
    if v == 2:
        m.parts[-1]["c"] = [255, 106, 26]
        m.parts[-1]["m"] = "Neon"
    return ghost_all(m)


def t_dripcactus(v):
    """The Desert of Drip mascot: a saguaro in shades and a gold chain."""
    m = t_saguaro(0)
    h = 5.6
    for sd in (-1, 1):
        m.E((0.75, 0.5, 0.25), (sd * 0.42, h - 0.75, -0.86), "#16161c")
    m.B((0.5, 0.1, 0.1), (0, h - 0.68, -0.9), "#16161c")
    m.E((0.26, 0.12, 0.08), (-0.55, h - 0.62, -0.99), "#ffffff")
    for k in range(5):
        a = math.radians(200 + k * 35)
        m.E(0.32, (math.cos(a) * 0.86, h - 1.9 - 0.32 * math.sin(math.radians(k * 45)), math.sin(a) * 0.86), "#ffcc33", m="Foil")
    m.C(0.12, 0.62, (0, h - 2.35, -0.88), "#ffcc33", axis="z", m="Foil")
    return m


V5_TEMPLATES = {}
for v in range(4):
    V5_TEMPLATES["pebbles%d" % v] = t_pebbles(v)
    V5_TEMPLATES["iceshards%d" % v] = t_iceshards(v)
for v in range(3):
    V5_TEMPLATES["drygrass%d" % v] = t_drygrass(v)
for v in range(5):
    V5_TEMPLATES["shards%d" % v] = t_shards(v)
V5_TEMPLATES["dripcactus0"] = t_dripcactus(0)
for v in range(3):
    V5_TEMPLATES["roundoak%d" % v] = t_roundoak(v)
    V5_TEMPLATES["mushring%d" % v] = t_mushring(v)
    V5_TEMPLATES["tuft%d" % v] = t_tuft(v)
    V5_TEMPLATES["barrelcactus%d" % v] = t_barrelcactus(v)
    V5_TEMPLATES["column%d" % v] = t_column(v)
    V5_TEMPLATES["hoodoo%d" % v] = t_hoodoo(v)
    V5_TEMPLATES["obspike%d" % v] = t_obspike(v)
    V5_TEMPLATES["skate%d" % v] = t_skate(v)
for v in range(2):
    V5_TEMPLATES["birch%d" % v] = t_birch(v)
    V5_TEMPLATES["parasol%d" % v] = t_parasol(v)
    V5_TEMPLATES["pricklypear%d" % v] = t_pricklypear(v)
    V5_TEMPLATES["ruinwall%d" % v] = t_ruinwall(v)
    V5_TEMPLATES["pottery%d" % v] = t_pottery(v)
    V5_TEMPLATES["palmb%d" % v] = t_palmb(v)
    V5_TEMPLATES["ashtree%d" % v] = t_ashtree(v)
    V5_TEMPLATES["basalt%d" % v] = t_basalt(v)
    V5_TEMPLATES["skis%d" % v] = t_skis(v)
for v in range(4):
    V5_TEMPLATES["saguaro%d" % v] = t_saguaro(v)
    V5_TEMPLATES["dflowers%d" % v] = t_dflowers(v)
    V5_TEMPLATES["neonshroom%d" % v] = t_neonshroom(v)
    V5_TEMPLATES["bigshroom%d" % v] = t_bigshroom(v)
for v in range(8):                                  # 0-3 glow (edge band), 4-7 same colours without a light (backdrop)
    V5_TEMPLATES["auroracrystal%d" % v] = t_auroracrystal(v)
for v in range(5):
    V5_TEMPLATES["bigcrystal%d" % v] = t_bigcrystal(v)
    V5_TEMPLATES["pedestal%d" % v] = t_pedestal(v)
    V5_TEMPLATES["floatgem%d" % v] = t_floatgem(v)
for v in range(len(RAINBOW)):
    V5_TEMPLATES["flowerrow%d" % v] = t_flowerrow(v)
for name, fn in (("giantblossom0", t_giantblossom), ("woodbridge0", t_woodbridge), ("skep0", t_skep), ("stick0", t_stick), ("stump0", t_stump),
                 ("rowboat0", t_rowboat), ("ribcage0", t_ribcage), ("lintel0", t_lintel), ("obelisk0", t_obelisk),
                 ("minipyramid0", t_minipyramid), ("brokenwagon0", t_brokenwagon), ("windpump0", t_windpump),
                 ("windfan0", t_windfan), ("keg0", t_keg), ("vent0", t_vent), ("lavapool0", t_lavapool),
                 ("candycane0", t_candycane), ("fishhut0", t_fishhut), ("snowballs0", t_snowballs),
                 ("xmastree0", t_xmastree), ("icearch0", t_icearch)):
    V5_TEMPLATES[name] = fn(0)
assert not set(V5_TEMPLATES) & set(TEMPLATES), set(V5_TEMPLATES) & set(TEMPLATES)
TEMPLATES.update(V5_TEMPLATES)


# ---------------------------------------------------------------- round-3 polish templates
def t_culvert(v):
    """Little stone culvert arch where the ranch brook comes out from under the hill; the opening runs along local Z,
    springing line at the water surface. Origin at the water centre (y 0 = ground)."""
    m = Model()
    stone, key = "#e2cda5", "#c9ad7d"
    ri, ro, depth, cy, n = 3.9, 5.3, 1.8, WATER_Y, 7
    rm = (ri + ro) / 2
    for k in range(n):
        am = math.pi * (k + 0.5) / n
        L = 2 * rm * math.sin(math.pi / n / 2) + 0.3
        m.B((L, ro - ri, depth), (math.cos(am) * rm, cy + math.sin(am) * rm, 0), key if k == n // 2 else stone,
            (0, 0, math.degrees(am) + 90), m="Cobblestone")
    for sd in (-1, 1):
        m.B((ro - ri, 1.8, depth), (sd * rm, cy - 0.9, 0), stone, m="Cobblestone")          # abutments in the water
        m.B((2.6, 3.4, depth + 0.2), (sd * (ro + 1.1), 1.1, 0), stone, m="Cobblestone")     # wing walls into the banks
    m.B((2 * ro + 2.2, 0.6, depth + 0.5), (0, cy + ro + 0.3, 0), key, m="Cobblestone")       # cap stone
    solid(m, n + 5)
    m.E((2 * ri, 2 * ri, 0.3), (0, cy, -depth / 2 - 0.5), "#262a34")                          # dark tunnel behind
    for x, y, z, d in ((-2.6, cy + ro + 0.65, 0.2, 2.2), (3.2, cy + ro + 0.6, -0.3, 1.6), (-6.4, 2.9, 0.1, 1.8)):
        m.E((d, 0.5, d * 0.7), (x, y, z), "#5cb947", m="Grass")                             # moss
    ghost(m, 4)
    return m


def t_mossylog(v):
    m = t_log(0)
    m.parts[0]["flags"] = SOLID
    m.E((1.5, 0.4, 1.0), (-1.2, 1.25, -0.15), "#4fae3f", m="Grass")
    m.E((0.9, 0.3, 0.7), (1.6, 1.2, 0.3), "#62c24b", m="Grass")
    m.C(0.4, 0.22, (0.9, 0.2, -0.75), "#f5ecd9")
    m.E((0.6, 0.32, 0.6), (0.9, 0.46, -0.75), "#ff8a3d")
    ghost(m, 4)
    return m


def t_steppers(v):
    """Stepping stones across a zone brook (along local Z): they rest on the wading floor, tops just above the water."""
    m = Model()
    rnd = random.Random(6400 + v)
    for k in range(5):
        d = rnd.uniform(1.7, 2.1)
        m.C(1.6, d, (rnd.uniform(-0.35, 0.35), -0.65, (k - 2) * 1.8), "#cfc2aa", m="Slate")
    solid(m, 5)
    m.E((1.0, 0.25, 0.8), (0.3, 0.17, 3.6), "#5cb947", m="Grass")
    ghost(m)
    return m


def t_pengsign(v):
    """Penguin-crossing sign: a yellow diamond with a little penguin on a post (front -Z)."""
    m = Model()
    m.C(4.7, 0.3, (0, 2.35, 0), "#8b8f99", m="Metal")
    solid(m)
    m.B((2.6, 2.6, 0.1), (0, 4.5, -0.2), "#1c1c22", (0, 0, 45))
    m.B((2.3, 2.3, 0.14), (0, 4.5, -0.27), "#ffd23f", (0, 0, 45))
    m.E((0.95, 1.35, 0.12), (0.05, 4.3, -0.36), "#1c1c22")
    m.E((0.58, 0.95, 0.1), (0.12, 4.2, -0.41), "#ffffff")
    m.E((0.62, 0.56, 0.12), (0.0, 5.08, -0.36), "#1c1c22")
    m.E((0.34, 0.14, 0.1), (-0.4, 5.02, -0.4), "#ff9a3c")
    m.E((0.6, 0.16, 0.1), (0.05, 3.58, -0.38), "#ff9a3c")
    m.E((1.0, 0.36, 0.5), (0, 6.12, -0.24), SNOW, m="Sand")
    m.E((1.9, 0.55, 1.9), (0, 0.1, 0), SNOW, m="Sand")
    ghost(m, 9)
    return m


POLISH_TEMPLATES = {"culvert0": t_culvert(0), "mossylog0": t_mossylog(0), "steppers0": t_steppers(0),
                    "steppers1": t_steppers(1), "pengsign0": t_pengsign(0), "minisnowman0": ghost_all(t_snowman(1))}
assert not set(POLISH_TEMPLATES) & set(TEMPLATES), set(POLISH_TEMPLATES) & set(TEMPLATES)
TEMPLATES.update(POLISH_TEMPLATES)


# ====================================================================== v5: zone detail pass (layout)
# Every zone keeps its creature wander area (|x| <= 110, ZMin + 12 .. ZMax - 12) on flat ground at y = 0 with only
# small walk-through decor, ground-flush terrain features (patches, brook, oasis, lava, ice) and sparse groves.
# Big decor stands in the edge band (|x| 100..119) and beyond the walls as backdrop.
r5 = random.Random(5050)
WANDER = HALF_W - 10             # creature wander half width (Creatures.randomPointIn)
EDGE_IN = HALF_W - 1             # inside face of the zone side walls
TERRAIN_V5_START = len(terrain)
zone_late = []                   # props with their own heights outside the walls (added after the ground pass)
ztaken = [(p[1], p[3], 4.2 if p[0].startswith("railfence") else (11.0 if p[0] == "bridge0" else 1.4))
          for p in place if ZONES[0][0] <= p[3] <= ZONES[-1][1] and not p[0].startswith("cloud") and abs(p[1]) < HALF_W]
zlife = []                       # zone life markers (appended to LIFE)
zspin = []                       # (name, x, z, kind, value, axis) for the docs


def zput(t, x, z, yaw=None, scale=1.0, y=0.0, attrs=None, r=None, late=False):
    e = [t, round(x, 2), round(y, 2), round(z, 2), round((r5.uniform(0, 360) if yaw is None else yaw) % 360, 1), round(scale, 3)]
    if attrs:
        e.append(attrs)
        zspin.append((t, round(x, 1), round(z, 1), "Spin" if "Spin" in attrs else "Sway",
                      attrs.get("Spin", attrs.get("Sway")), attrs.get("SpinAxis", "")))
    (zone_late if late else place).append(e)
    if r:
        ztaken.append((x, z, r))
    return e


def zfree(x, z, r):
    return all(math.hypot(x - tx, z - tz) >= r + tr for tx, tz, tr in ztaken)


def zone_ok(zi, x, z, r):
    """Inside the zone walls, off the path and lamps, clear of both arches and their fences."""
    z0, z1 = ZONES[zi]
    if abs(x) > EDGE_IN - r * 0.5 or abs(x) < 7.5 + r:
        return False
    if not (z0 + 2 + r <= z <= z1 - 3 - r):
        return False
    if abs(x) < 42 + r and (z < z0 + 8 + r or z > z1 - 5 - r):
        return False
    return True


def wander(zi, x, z, pad=0.0):
    z0, z1 = ZONES[zi]
    return abs(x) <= WANDER + pad and z0 + 12 - pad <= z <= z1 - 12 + pad


def zscatter(zi, names, n, xr, zr, r, ok=None, scale=(0.9, 1.2), weights=None, tries=60, mirror=True, attrs=None):
    done = []
    for _ in range(n):
        for _try in range(tries):
            x = r5.uniform(*xr) * (r5.choice([-1, 1]) if mirror else 1)
            z = r5.uniform(*zr)
            if not zone_ok(zi, x, z, r) or (ok and not ok(x, z, r)) or not zfree(x, z, r):
                continue
            t = r5.choices(names, weights=weights)[0] if weights else r5.choice(names)
            done.append(zput(t, x, z, scale=r5.uniform(*scale), r=r, attrs=attrs))
            break
    return done


def flat_patch(x, z, rr, mat):
    cyl(round(x, 1), -2, round(z, 1), 4, round(rr, 1), mat)


def strip(x, z, L, w, yaw, mat):
    terrain.append(["rblock", round(x, 2), -2, round(z, 2), round(L, 1), 4, round(w, 1), round(yaw, 1), mat])


def outside(zi, n, names, xr, zr=None, scale=(1.2, 1.7), gap=7.0, ok=None):
    """Backdrop props beyond the side walls (the ground pass stands them on the hills)."""
    z0, z1 = ZONES[zi]
    zr = zr or (z0 + 2, z1 - 2)
    out = 0
    for _ in range(n):
        for _try in range(30):
            x = r5.choice([-1, 1]) * r5.uniform(*xr)
            z = r5.uniform(*zr)
            if (ok and not ok(x, z)) or not zfree(x, z, gap):
                continue
            zput(r5.choice(names), x, z, scale=r5.uniform(*scale), r=gap)
            out += 1
            break
    return out


def grove(zi, x, z, names, n, spread=(2.8, 4.6), extras=(), n_extra=2, scale=(0.9, 1.25), sway_one=0.0):
    """A clump of n trees around (x, z), plus small extras around it."""
    a0 = r5.uniform(0, math.tau)
    for k in range(n):
        a = a0 + k * math.tau / n + r5.uniform(-0.35, 0.35)
        rr = r5.uniform(*spread) if n > 1 else 0.0
        attrs = {"Sway": sway_one} if (sway_one and k == 0) else None
        zput(r5.choice(names), x + math.cos(a) * rr, z + math.sin(a) * rr, scale=r5.uniform(*scale), attrs=attrs)
    for k in range(n_extra if extras else 0):
        a = r5.uniform(0, math.tau)
        rr = spread[1] + r5.uniform(1.5, 3.0)
        zput(r5.choice(extras), x + math.cos(a) * rr, z + math.sin(a) * rr, scale=r5.uniform(0.9, 1.2))
    ztaken.append((x, z, spread[1] + 3.5))


def ground_at(x, z):
    g = min(ground_y(x + dx, z + dz) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)))
    return max(0.0, g - 0.4)


def stream_terrain(pts, ponds, water_y=WATER_Y, bank=5.0, half=3.0):
    """Brook with sand banks, carved bed (y -4, one whole 4-stud voxel of water) and water at water_y (the round-1
    village brook recipe)."""
    flat = [round(v, 2) for p in pts for v in p]
    if flat:
        terrain.append(["path", bank, 0, 4, "Sand", flat])
    for px, pz, pr in ponds:
        cyl(px, -2, pz, 4, pr + 2.5, "Sand")
    if flat:
        terrain.append(["path", half, 2, 6, "Air", flat])
        terrain.append(["path", half, -4, 2, "Sand", flat])
        terrain.append(["path", half, water_y, 4 + water_y, "Water", flat])
    for px, pz, pr in ponds:
        cyl(px, -1, pz, 6, pr, "Air")
        cyl(px, -5, pz, 2, pr, "Sand")
        cyl(px, round(-2 + water_y / 2, 2), pz, 4 + water_y, pr, "Water")


# Zone water (meadow brook + Lily Pond, desert oasis) lies inside the creature wander rectangles: its surface sits at
# y -0.2 so wandering brainrots (kept at y 0) never visibly hover, and an invisible wading floor (top y -1.4) under
# the water inside the walls lets a kid chasing one walk through instead of dropping in and swimming. The terrain
# bed stays a whole water voxel (y -4..0), which renders the same with or without terrain shorelines.
ZONE_WATER_Y = -0.2
WADE_TOP = -1.4


def wade_floor(name, pts, ponds, oz, width=6.4, step=9.0, xmax=HALF_W - 2):
    """Template of invisible, always-colliding floor slabs (top WADE_TOP) along a brook polyline and in ponds,
    in world coordinates relative to (0, 0, oz): placed once at (0, 0, oz) with yaw 0."""
    m = Model()
    ys = WADE_TOP - 0.2
    if pts:
        res, acc = [pts[0]], 0.0                    # resample the smoothed polyline every ~step studs
        for a, b in zip(pts, pts[1:]):
            acc += math.hypot(b[0] - a[0], b[1] - a[1])
            if acc >= step:
                res.append(b)
                acc = 0.0
        if res[-1] != pts[-1]:
            res.append(pts[-1])
        for a, b in zip(res, res[1:]):
            mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if abs(mx) > xmax:
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m.B((L + 1.6, 0.4, width), (mx, ys, mz - oz), "#e9d29a", (0, math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])), 0), tr=1)
    for px, pz, pr in ponds:
        m.C(0.4, 2 * pr - 0.4, (px, ys, pz - oz), "#e9d29a", tr=1)
    for p in m.parts:
        p["flags"] = SOLID
    TEMPLATES[name] = m
    return m


# ---------------------------------------------------------------- zone 1: Meme Meadow
Z1 = ZONES[0]
M_POND = (-74.0, 133.0, 9.0)                  # Lily Pond (the brook runs through it)
M_BROOK = chaikin([(-127.0, 110.0), (-121.0, 112.0), (-104.0, 119.0), (-90.0, 126.0), (-82.0, 130.0), (-74.0, 133.0),
                   (-64.0, 137.0), (-46.0, 142.0), (-24.0, 143.5), (-8.0, 141.5), (0.0, 140.5), (10.0, 140.0),
                   (30.0, 141.0), (52.0, 145.5), (76.0, 152.0), (98.0, 157.0), (121.0, 161.0), (127.0, 162.0)])


def brook_dist(x, z):
    return min(poly_nearest((x, z), M_BROOK)[1], math.hypot(x - M_POND[0], z - M_POND[1]) - M_POND[2])


def brook_z(x):
    best = min(M_BROOK, key=lambda p: abs(p[0] - x))
    return best[1]


M_FIELDS = [  # x, z, yaw, band colours (RAINBOW indices): flower fields in colour bands
    (-50.0, 64.0, 8.0, [0, 1, 2, 3, 4, 5, 6]),
    (62.0, 100.0, -12.0, [3, 6, 4, 3, 6, 4]),
    (-40.0, 170.0, 4.0, [5, 6, 2, 5, 6]),
    (78.0, 38.0, 18.0, [0, 2, 1, 2, 0]),
    (-62.0, 100.0, -24.0, [2, 6, 2, 6]),
    (36.0, 162.0, 10.0, [4, 3, 0, 3, 4]),
]
BAND_W = 3.0


def m_ok(x, z, r):
    if brook_dist(x, z) < 6.5 + r:
        return False
    for fx, fz, _y, bands in M_FIELDS:
        if abs(x - fx) < 10 + r and abs(z - fz) < len(bands) * BAND_W / 2 + 2 + r:
            return False
    return True


# ground variety (free): leafy-grass patches; tilled soil under the flower fields
for _ in range(26):
    for _try in range(20):
        x, z, rr = r5.uniform(-116, 116), r5.uniform(Z1[0] + 6, Z1[1] - 4), r5.uniform(5, 10)
        if abs(x) > 6 + rr and m_ok(x, z, rr * 0.3):
            flat_patch(x, z, rr, "LeafyGrass")
            break
for fx, fz, fyaw, bands in M_FIELDS:
    strip(fx, fz, 17.5, len(bands) * BAND_W + 0.4, fyaw, "Mud")
stream_terrain(M_BROOK, [M_POND], water_y=ZONE_WATER_Y)
wade_floor("wadefloor0", M_BROOK, [M_POND], 140.0)
zput("wadefloor0", 0, 140.0, yaw=0)

# the path crosses the brook on a wooden footbridge; tulip borders line the path
BRIDGE_Z = round(brook_z(0.0), 1)
zput("woodbridge0", 0, BRIDGE_Z, yaw=0, r=10)
lamp_z1 = [p[3] for p in place if p[0] == "lamp0" and Z1[0] <= p[3] <= Z1[1]]
for z in range(Z1[0] + 9, Z1[1] - 6, 8):
    for sd in (-1, 1):
        if min(abs(z - lz) for lz in lamp_z1) < 4 or abs(z - BRIDGE_Z) < 12:
            continue
        zput("tulips%d" % r5.randrange(4), sd * 6.3, z, yaw=90)

# flower fields: rows of one colour each, like a striped tulip farm
for fx, fz, fyaw, bands in M_FIELDS:
    a = math.radians(fyaw)
    for i, b in enumerate(bands):
        off = (i - (len(bands) - 1) / 2) * BAND_W
        # band runs along the field's local X; local +Z offset turned by yaw (Roblox: x' = x c + z s, z' = -x s + z c)
        zput("flowerrow%d" % b, fx + off * math.sin(a), fz + off * math.cos(a), yaw=fyaw)
    ztaken.append((fx, fz, 10 + len(bands) * BAND_W / 2))
    for sd in (-1, 1):                              # a few tufts and posies at the field ends
        ex, ez = fx + sd * 10.5 * math.cos(a), fz - sd * 10.5 * math.sin(a)
        zput("posy%d" % r5.randrange(6), ex, ez)

# Lily Pond: lily pads, reeds, a dock and a rowboat, a duck house; picnic by the shore
PX1, PZ1, PR1 = M_POND
for k, a in enumerate((0.5, 2.2, 3.9)):
    zput("lilypads%d" % k, PX1 + math.cos(a) * 4.5, PZ1 + math.sin(a) * 4.5, y=ZONE_WATER_Y)
for k, a in enumerate((1.2, 2.6, 4.6, 5.5)):
    zput("reeds%d" % (k % 3), PX1 + math.cos(a) * (PR1 + 1.0), PZ1 + math.sin(a) * (PR1 + 1.0))
zput("dock0", PX1 + 1.0, PZ1 - PR1 - 2.6, yaw=0, r=2)            # shore end on the south bank, runs +Z over the water
zput("rowboat0", PX1 - 3.5, PZ1 - 1.0, yaw=60, y=ZONE_WATER_Y)
zput("duckhouse0", PX1 - 2.0, PZ1 + 4.0, yaw=200, y=ZONE_WATER_Y)
ztaken.append((PX1, PZ1, PR1 + 3))
PIC = (-52.0, 158.0)
zput("picnic0", PIC[0], PIC[1], yaw=20, r=4)
zput("parasol0", PIC[0] + 2.4, PIC[1] + 2.2, yaw=0)
zput("log0", PIC[0] - 3.6, PIC[1] + 0.6, yaw=80, r=2)
zput("stick0", PIC[0] + 2.4, PIC[1] - 2.6, yaw=0)
zput("pinwheel0", PIC[0] + 2.4, PIC[1] - 2.6 - 0.12, yaw=0, y=1.6, attrs={"Spin": 110, "SpinAxis": "Z"})

# giant blossom tree (west edge) and a big oak (east edge); sunflowers and beehives by the second field
zput("giantblossom0", -108, 86, yaw=30, r=9, attrs={"Sway": 1.5})
zput("bigoak0", 108, 168, yaw=200, r=9, attrs={"Sway": 1.2})
for k, (x, z) in enumerate(((107, 122), (110, 128), (106, 134))):
    zput("sunflowers%d" % k, x, z, yaw=90 + r5.uniform(-15, 15), r=2.5)
for (x, z), t in zip(((104.0, 98.0), (108.0, 104.0), (103.5, 109.0), (109.0, 112.0)), ("hive0", "skep0", "hive0", "skep0")):
    zput(t, x, z, yaw=-90 + r5.uniform(-20, 20), r=1.8)
for x, z in ((99.5, 103.0), (100.5, 112.5), (112.0, 96.0)):
    zput("posy%d" % r5.randrange(6), x, z)

# mushroom fairy rings
for k, (x, z) in enumerate(((-88.0, 44.0), (34.0, 118.0), (86.0, 176.0))):
    zput("mushring%d" % k, x, z, r=5)

# groves of mixed trees along both edges (oak, birch, blossom, fruit, pine), a few sparse ones in the field
EDGE_TREES = ["roundoak0", "roundoak1", "roundoak2", "birch0", "birch0", "birch1", "blossom0", "blossom1", "fruittree0",
              "fruittree1", "fruittree2", "oak0", "oak1", "pine0", "pine2"]
for sd in (-1, 1):
    z = Z1[0] + 16 + r5.uniform(0, 6)
    while z < Z1[1] - 10:
        x = sd * r5.uniform(106, 113)
        if zfree(x, z, 5) and brook_dist(x, z) > 9:
            grove(0, x, z, EDGE_TREES, r5.choice([2, 3, 3]), extras=["bush0", "bush1", "bush2", "bush3", "log0", "stump0", "rock2"],
                  n_extra=2, sway_one=1.6 if r5.random() < 0.3 else 0.0)
        z += r5.uniform(13, 19)
for x, z in ((-82.0, 94.0), (28.0, 52.0), (88.0, 132.0), (-20.0, 108.0), (66.0, 178.0), (-96.0, 158.0), (-28.0, 34.0),
             (46.0, 74.0), (-62.0, 40.0), (20.0, 128.0), (-70.0, 172.0), (96.0, 74.0), (-18.0, 76.0)):
    if zfree(x, z, 5) and m_ok(x, z, 4):
        grove(0, x, z, ["roundoak0", "roundoak1", "roundoak2", "birch0", "blossom0", "fruittree2", "birch1", "fruittree0"],
              r5.choice([1, 2, 2, 3]), extras=["bush1", "bush3", "bush0", "posy2", "posy4", "stump0", "mushroom0"], n_extra=3, sway_one=1.5)
# flower meadows: five posies and clover around a centre, all over the open grass
for _ in range(18):
    for _try in range(40):
        x, z = r5.uniform(-104, 104), r5.uniform(Z1[0] + 12, Z1[1] - 10)
        if zone_ok(0, x, z, 5) and m_ok(x, z, 5) and zfree(x, z, 5):
            for k in range(5):
                a = k * math.tau / 5 + r5.uniform(-0.4, 0.4)
                rr = r5.uniform(1.6, 4.4) if k else 0.0
                zput(r5.choice(["posy0", "posy1", "posy2", "posy3", "posy4", "posy5", "clover0", "clover2"]),
                     x + math.cos(a) * rr, z + math.sin(a) * rr, scale=r5.uniform(0.9, 1.2))
            ztaken.append((x, z, 5))
            break

# scattered small stuff: bushes and logs near the edges, posies, tufts and stepping stones in the field
zscatter(0, ["bush0", "bush1", "bush2", "bush3", "log0", "stump0", "rock2", "rock3", "mushroom0"], 40, (86, 116), (Z1[0] + 6, Z1[1] - 4), 2.2, m_ok)
zscatter(0, ["posy0", "posy1", "posy2", "posy3", "posy4", "posy5", "clover0", "clover1"], 40, (12, 100), (Z1[0] + 8, Z1[1] - 6), 2.0, m_ok)
zscatter(0, ["tuft0", "tuft1", "tuft2"], 110, (9, 112), (Z1[0] + 6, Z1[1] - 4), 1.1, m_ok)
zscatter(0, ["shroom0", "shroom1", "shroom2", "pebbles0"], 22, (12, 110), (Z1[0] + 8, Z1[1] - 6), 1.6, m_ok)
zscatter(0, ["haybale0", "haybale1"], 4, (60, 96), (Z1[0] + 20, Z1[1] - 20), 3.5, m_ok)
for z in range(Z1[0] + 18, Z1[1] - 8, 30):
    x = r5.choice([-1, 1]) * r5.uniform(12, 20)
    if zone_ok(0, x, z, 3) and m_ok(x, z, 3) and zfree(x, z, 3):
        zput("stones%d" % r5.randrange(2), x, z, yaw=r5.uniform(-40, 40), r=3)
for x, z in ((-70.0, 112.0), (86.0, 66.0)):
    if zfree(x, z, 3):
        zput("scarecrow0", x, z, yaw=(90 if x > 0 else -90) + r5.uniform(-20, 20), r=3)

# beyond the walls: a forest on the hills
outside(0, 60, ["roundoak0", "roundoak1", "roundoak2", "oak0", "oak1", "birch0", "birch1", "blossom1", "pine0", "pine2", "fruittree1"],
        (126, 168), scale=(1.3, 1.8), gap=6.5)

zlife += [
    ["Butterflies", -50, 2, 64, 11, 3], ["Butterflies", 62, 2, 100, 9, 2], ["Butterflies", -40, 2, 170, 8, 2],
    ["Butterflies", 78, 2, 38, 8, 2], ["Bees", 105, 2, 106, 8, 3], ["Bunnies", -86, 0, 72, 9, 2], ["Bunnies", 62, 0, 132, 8, 2],
    ["Birds", 0, 44, 120, 60, 4], ["Leaves", -108, 10, 86, 6, 3], ["Leaves", 108, 9, 168, 6, 3],
    ["Ducks", PX1, ZONE_WATER_Y, PZ1, 6, 3], ["Fish", PX1, ZONE_WATER_Y, PZ1, 6, 2],
]

# ---------------------------------------------------------------- zone 2: Desert of Drip
Z2 = ZONES[1]
OASIS = [(-106.0, 300.0, 10.0), (-96.0, 309.0, 6.5)]      # two overlapping pools (x, z, r)
RUINS = (110.0, 248.0)


def oasis_dist(x, z):
    return min(math.hypot(x - ox, z - oz) - orr for ox, oz, orr in OASIS)


def d_ok(x, z, r):
    return oasis_dist(x, z) > 9 + r and math.hypot(x - RUINS[0], z - RUINS[1]) > 22 + r


# sand ripples (a second sand colour), the oasis (green ring, sand shore, water), mesas and dunes beyond the walls
for _ in range(12):
    for _try in range(20):
        x, z = r5.uniform(-110, 110), r5.uniform(Z2[0] + 10, Z2[1] - 10)
        L = r5.uniform(18, 30)
        if abs(x) > 6 + L / 2 and oasis_dist(x, z) > 16 + L / 2:
            a, ph, amp = math.radians(r5.uniform(-18, 18)), r5.uniform(0, math.tau), r5.uniform(1.0, 1.8)
            for j in (-1, 0, 1):                    # three parallel wind ripples, the middle one longest
                pts = []
                LL = L * (1.0 if j == 0 else 0.72)
                for k in range(7):
                    u = (k / 6 - 0.5) * LL
                    w = amp * math.sin(ph + k * 1.1) + j * 5.0
                    pts += [round(x + u * math.cos(a) - w * math.sin(a), 2), round(z - u * math.sin(a) - w * math.cos(a), 2)]
                terrain.append(["path", round(r5.uniform(1.3, 1.7), 2), 0, 4, "Salt", pts])
            break
for ox, oz, orr in OASIS:
    flat_patch(ox, oz, orr + 7.5, "LeafyGrass")
for a, rr in ((0.9, 5.0), (2.6, 4.0), (4.1, 5.5), (5.5, 3.5)):     # grass blobs so the ring is not a perfect circle
    flat_patch(OASIS[0][0] + math.cos(a) * 17.5, OASIS[0][1] + math.sin(a) * 17.5, rr, "LeafyGrass")
stream_terrain([], OASIS, water_y=ZONE_WATER_Y)
wade_floor("wadefloor1", [], OASIS, 300.0)
zput("wadefloor1", 0, 300.0, yaw=0)
for ox, oz, orr in OASIS:
    ztaken.append((ox, oz, orr + 2.5))


def mesa(cx, cz, R, H, seed):
    """Striped flat-top mesa: 4-stud layers alternating two rock colours with a slight taper, plus a lower shoulder
    mesa leaning on it so the outline is not a plain drum."""
    mr = random.Random(seed)
    a = mr.uniform(0, math.tau)
    for k, (ox, oz, rr, hh) in enumerate(((0.0, 0.0, R, H), (math.cos(a) * R * 0.7, math.sin(a) * R * 0.7, R * 0.62, H * 0.62))):
        n = max(2, int(hh / 4))
        for i in range(-1, n):
            t = max(0, i) / n
            r = rr * (1 - 0.14 * t + 0.32 * max(0.0, 0.3 - t) / 0.3) * mr.uniform(0.96, 1.04)   # talus skirt at the foot
            mat = "Sandstone" if (i + k) % 2 == 0 else "Limestone"
            cyl(round(cx + ox + mr.uniform(-0.8, 0.8), 1), i * 4 + 2, round(cz + oz + mr.uniform(-0.8, 0.8), 1), 4, round(r, 1), mat)


for i, (mx, mz, mR, mH) in enumerate([(-186, 222, 26, 24), (-208, 346, 32, 32), (-152, 366, 12, 16),
                                       (182, 212, 26, 24), (204, 302, 32, 36), (170, 352, 16, 20), (152, 246, 9, 14)]):
    mesa(mx, mz, mR, mH, 5900 + i)
for i, (dx, dz, dr) in enumerate([(-138, 206, 22), (-142, 248, 18), (140, 228, 20), (146, 286, 24), (136, 336, 18), (-136, 334, 20)]):
    ball(round(outside_x(1 if dx > 0 else -1, dx, -dr * 0.62, dr), 1), round(-dr * 0.62, 1), dz, dr, "Sand")  # dunes behind the walls
# natural rock arch beyond the east wall, seen side-on from the path
_ab = ground_at(152, 278)
for k in range(13):
    t = k / 12 * math.pi
    ball(round(152 + math.sin(t) * 1.5, 1), round(_ab + math.sin(t) * 15, 1), round(278 + math.cos(t) * 13, 1), 4.2, "Sandstone")

# oasis: palms (some sway), reeds, lily pads, flowers
PALMS = []
for k, a in enumerate((0.2, 1.2, 2.1, 3.3, 4.3, 1.0)):   # the last palm sits NE of the small pool (it used to cross palm 0)
    ox, oz, orr = OASIS[0] if k < 4 else OASIS[1]
    rr = orr + 3.5 + r5.uniform(0, 1.5)
    x, z = ox + math.cos(a) * rr, oz + math.sin(a) * rr
    # keep clear of the other pool too, and at least 6.5 studs from every other palm (no crossed trunks, room to sway)
    while oasis_dist(x, z) < 3.2 or any(math.hypot(x - qx, z - qz) < 6.5 for qx, qz in PALMS):
        rr += 0.5
        x, z = ox + math.cos(a) * rr, oz + math.sin(a) * rr
    PALMS.append((x, z))
    zput("palmb%d" % (k % 2), x, z, scale=r5.uniform(1.0, 1.25), attrs={"Sway": 1.6} if k % 2 == 0 else None)
for k, a in enumerate((0.7, 2.6, 3.8, 5.0)):
    ox, oz, orr = OASIS[0]
    zput("reeds%d" % (k % 3), ox + math.cos(a) * (orr + 0.8), oz + math.sin(a) * (orr + 0.8))
zput("lilypads1", OASIS[0][0] + 2, OASIS[0][1] - 2, y=ZONE_WATER_Y)
zput("lilypads2", OASIS[1][0], OASIS[1][1] + 1, y=ZONE_WATER_Y)
for k in range(5):
    a = r5.uniform(0, math.tau)
    ox, oz, orr = OASIS[k % 2]
    zput("dflowers%d" % (k % 4), ox + math.cos(a) * (orr + 6), oz + math.sin(a) * (orr + 6))

# ruins of the Temple of Drip (east edge): colonnade with a lintel, broken wall, obelisk, pots
RX, RZ = RUINS
for k, (dz, v) in enumerate(((-12, 0), (-4, 0), (4, 1), (12, 0), (20, 2))):
    zput("column%d" % v, RX, RZ + dz, yaw=(90 if v == 2 else r5.uniform(0, 90)), r=2)
zput("lintel0", RX, RZ - 8, yaw=0, y=9.5)
zput("ruinwall0", RX + 4, RZ + 30, yaw=90, r=4)
zput("ruinwall1", RX - 3, RZ - 24, yaw=12, r=4)
zput("obelisk0", RX - 8, RZ + 8, yaw=10, r=2)
zput("pottery0", RX - 6, RZ - 3, r=1.5)
zput("pottery1", RX - 5, RZ + 14, r=1.5)
zput("minipyramid0", 108, 336, yaw=8, r=6)
for x, z, t, yaw in ((-110.0, 340.0, "column1", 20.0), (-104.0, 332.0, "column2", 120.0), (-112.0, 326.0, "column0", 0.0),
                     (-100.0, 346.0, "ruinwall1", 70.0), (-106.0, 318.0, "pottery1", 0.0), (-98.0, 336.0, "pottery0", 0.0)):
    zput(t, x, z, yaw=yaw, r=2.5)
zput("minipyramid0", 134, 318, yaw=20, scale=2.0, r=9)

# big skeleton half buried at the west edge, skull at the head end; windpump with a water tank
zput("ribcage0", -106, 224, yaw=80, r=8)
zput("bones0", -107, 214, yaw=170, scale=2.4, r=3)
WP = (-104.0, 256.0)
zput("windpump0", WP[0], WP[1], yaw=-90, r=5)
_hx, _hy, _hz = WINDPUMP_HUB
_wa = math.radians(-90)
zput("windfan0", WP[0] + _hx * math.cos(_wa) + _hz * math.sin(_wa), WP[1] - _hx * math.sin(_wa) + _hz * math.cos(_wa),
     yaw=-90, y=_hy, attrs={"Spin": 70, "SpinAxis": "Z"})
zput("trough0", WP[0] + 5, WP[1] + 3, yaw=0, r=2)

# broken wagon by the path, with a barrel
zput("brokenwagon0", 26, 300, yaw=24, r=5)
zput("keg0", 31, 306, r=1.2)
zput("bones0", 35, 292, yaw=140, r=2)

# cacti: tall saguaros (sparse in the open, thicker at the edges), barrels, prickly pears, desert flowers
SAG = ["saguaro0", "saguaro1", "saguaro2", "saguaro3"]
# the mascot: cacti in shades and gold chains by the path
for x, z, yaw in ((-17.0, 236.0, -45.0), (17.0, 330.0, 45.0)):
    zput("dripcactus0", x, z, yaw=yaw, r=3)
# cactus gardens: a saguaro with barrels, a prickly pear and flowers around it, spread over the open sand
for _ in range(9):
    for _try in range(40):
        x, z = r5.uniform(-100, 100), r5.uniform(Z2[0] + 16, Z2[1] - 14)
        if zone_ok(1, x, z, 6) and d_ok(x, z, 6) and zfree(x, z, 9):
            zput(r5.choice(SAG), x, z, scale=r5.uniform(0.85, 1.15))
            for k, t in enumerate(r5.sample(["barrelcactus0", "barrelcactus1", "barrelcactus2", "pricklypear0", "pricklypear1",
                                             "dflowers0", "dflowers1", "dflowers2", "dflowers3", "drygrass0", "sandrock1"], 5)):
                a = k * math.tau / 5 + r5.uniform(-0.4, 0.4)
                rr = r5.uniform(2.6, 4.6)
                zput(t, x + math.cos(a) * rr, z + math.sin(a) * rr)
            ztaken.append((x, z, 7))
            break
zscatter(1, SAG, 8, (22, 96), (Z2[0] + 14, Z2[1] - 12), 9, d_ok, scale=(0.9, 1.2))
zscatter(1, SAG, 22, (100, 117), (Z2[0] + 6, Z2[1] - 6), 3.5, d_ok, scale=(1.0, 1.45))
zscatter(1, ["barrelcactus0", "barrelcactus1", "barrelcactus2"], 22, (12, 112), (Z2[0] + 8, Z2[1] - 6), 2.5, d_ok)
zscatter(1, ["pricklypear0", "pricklypear1"], 16, (14, 114), (Z2[0] + 8, Z2[1] - 6), 3, d_ok)
zscatter(1, ["dflowers0", "dflowers1", "dflowers2", "dflowers3"], 50, (10, 112), (Z2[0] + 6, Z2[1] - 4), 1.6, d_ok)
zscatter(1, ["drygrass0", "drygrass1", "drygrass2"], 70, (9, 114), (Z2[0] + 6, Z2[1] - 4), 1.1, d_ok)
zscatter(1, ["pebbles1"], 18, (10, 112), (Z2[0] + 6, Z2[1] - 4), 1.5, d_ok)
zscatter(1, ["hoodoo0", "hoodoo1", "hoodoo2"], 9, (105, 117), (Z2[0] + 8, Z2[1] - 8), 4, d_ok)
zscatter(1, ["sandrock0", "sandrock1", "sandrock2", "sandrock3"], 22, (14, 116), (Z2[0] + 8, Z2[1] - 6), 3, d_ok)
zscatter(1, ["bones0"], 3, (30, 100), (Z2[0] + 20, Z2[1] - 20), 3, d_ok)
zscatter(1, ["pottery0", "pottery1"], 3, (60, 104), (Z2[0] + 20, Z2[1] - 20), 2, d_ok)
zscatter(1, ["tumbleweed0", "tumbleweed1"], 5, (16, 108), (Z2[0] + 10, Z2[1] - 10), 3, d_ok)
for z in range(Z2[0] + 14, Z2[1] - 6, 30):
    x = r5.choice([-1, 1]) * r5.uniform(12, 24)
    if zone_ok(1, x, z, 3) and zfree(x, z, 3):
        zput("sandstones%d" % r5.randrange(2), x, z, yaw=r5.uniform(-40, 40), r=3)
outside(1, 30, ["palmb0", "palmb1", "saguaro0", "saguaro1", "saguaro2", "saguaro3", "hoodoo1"], (126, 162), scale=(1.2, 1.7), gap=7)

zlife += [
    ["Tumbleweed", 0, 0, 282, 45, 3], ["Tumbleweed", -54, 0, 232, 28, 2],
    ["Lizards", 44, 0, 334, 7, 3], ["Lizards", -66, 0, 346, 7, 2], ["Lizards", 96, 0, 250, 6, 2],
    ["Birds", 0, 50, 284, 55, 4], ["Butterflies", OASIS[0][0] + 6, 2, OASIS[0][1] + 4, 9, 2],
]

# ---------------------------------------------------------------- zone 3: Neon Volcano
Z3 = ZONES[2]
V_POOLS = [(-62.0, 404.0, 1.6), (54.0, 420.0, 1.4), (-28.0, 444.0, 1.2), (-86.0, 508.0, 1.7), (72.0, 522.0, 1.5), (26.0, 500.0, 1.3)]


def v_ok(x, z, r):
    if abs(z - river_z(x)) < 8 + r:
        return False
    return all(math.hypot(x - px, z - pz) > 4.5 * ps + r for px, pz, ps in V_POOLS)


# ground: purple ash patches and small glowing lava blotches (free); basalt organ-pipe cliffs beyond the walls
for _ in range(26):
    for _try in range(20):
        x, z, rr = r5.uniform(-116, 116), r5.uniform(Z3[0] + 6, Z3[1] - 4), r5.uniform(5, 11)
        if abs(x) > 6 + rr and abs(z - river_z(x)) > 7 + rr:
            flat_patch(x, z, rr, "Asphalt")
            break
for _ in range(12):
    for _try in range(20):
        x, z, rr = r5.uniform(-112, 112), r5.uniform(Z3[0] + 10, Z3[1] - 8), r5.uniform(2.5, 4.0)
        if abs(x) > 8 + rr and v_ok(x, z, rr + 3):
            flat_patch(x, z, rr + 1.8, "Asphalt")
            flat_patch(x, z, rr, "CrackedLava")
            break
for sd in (-1, 1):
    for k in range(9 if sd < 0 else 5):
        x = sd * r5.uniform(126, 160)
        z = r5.uniform(Z3[0] + 4, Z3[1] - 4)
        if sd > 0 and math.hypot(x - VX, z - VZ) < 120:
            continue
        g = ground_at(x, z)
        for j in range(3):                          # a clump of three pipes of falling height
            h = r5.uniform(7, 14) * (1 - 0.25 * j)
            rr = r5.uniform(3.0, 4.4)
            px, pz = x + r5.uniform(-4, 4) * (j > 0), z + r5.uniform(-4, 4) * (j > 0)
            cyl(round(px, 1), round(g + h / 2 - 2, 1), round(pz, 1), round(h + 4, 1), round(rr, 1), "Basalt")

# lava pools (glow + sparks), steam vents
for px, pz, ps in V_POOLS:
    zput("lavapool0", px, pz, scale=ps, r=4.0 * ps)
zscatter(2, ["vent0"], 9, (14, 100), (Z3[0] + 14, Z3[1] - 12), 4, v_ok, scale=(0.9, 1.2))
zscatter(2, ["geyser0"], 3, (30, 96), (Z3[0] + 20, Z3[1] - 20), 6, v_ok)

# edges: big glowing crystal clusters, giant neon mushrooms, obsidian spikes, basalt columns, ash trees
zscatter(2, ["bigcrystal0", "bigcrystal1", "bigcrystal2", "bigcrystal3", "bigcrystal4"], 10, (104, 116), (Z3[0] + 8, Z3[1] - 6), 6, v_ok, scale=(0.9, 1.3))
big_shrooms = zscatter(2, ["bigshroom0", "bigshroom1", "bigshroom2", "bigshroom3"], 8, (104, 115), (Z3[0] + 8, Z3[1] - 6), 6, v_ok, scale=(0.9, 1.2))
zscatter(2, ["obspike0", "obspike1", "obspike2"], 8, (103, 117), (Z3[0] + 6, Z3[1] - 6), 4, v_ok, scale=(0.9, 1.2))
zscatter(2, ["basalt0", "basalt1"], 8, (104, 116), (Z3[0] + 6, Z3[1] - 6), 4, v_ok)
zscatter(2, ["ashtree0", "ashtree1"], 16, (100, 116), (Z3[0] + 6, Z3[1] - 6), 4.0, v_ok, scale=(1.0, 1.35))
zscatter(2, ["neonshroom0", "neonshroom1", "neonshroom2", "neonshroom3", "shards1", "shards3", "darkrock0"], 30, (100, 117), (Z3[0] + 6, Z3[1] - 4), 1.8, v_ok, scale=(1.0, 1.6))
# inside: sparse ash trees, small crystals, glowing mushrooms, obsidian shards and dark rocks
zscatter(2, ["ashtree0", "ashtree1"], 9, (26, 94), (Z3[0] + 16, Z3[1] - 14), 12, v_ok)
zscatter(2, ["crystal0", "crystal1", "crystal2", "crystal3"], 22, (14, 104), (Z3[0] + 10, Z3[1] - 8), 4, v_ok, scale=(0.7, 1.1))
zscatter(2, ["neonshroom0", "neonshroom1", "neonshroom2", "neonshroom3"], 44, (10, 110), (Z3[0] + 8, Z3[1] - 6), 2.0, v_ok, scale=(0.9, 1.4))
zscatter(2, ["shards0", "shards1", "shards2", "shards3", "shards4"], 46, (9, 112), (Z3[0] + 6, Z3[1] - 4), 1.4, v_ok, scale=(0.8, 1.3))
zscatter(2, ["pebbles2"], 24, (9, 112), (Z3[0] + 6, Z3[1] - 4), 1.5, v_ok)
# glowing gardens: a crystal with mushrooms and shards around it
for _ in range(8):
    for _try in range(40):
        x, z = r5.uniform(-100, 100), r5.uniform(Z3[0] + 16, Z3[1] - 14)
        if zone_ok(2, x, z, 6) and v_ok(x, z, 6) and zfree(x, z, 8):
            zput("crystal%d" % r5.randrange(4), x, z, scale=r5.uniform(0.8, 1.1))
            for k, t in enumerate(r5.sample(["neonshroom0", "neonshroom1", "neonshroom2", "neonshroom3", "shards0", "shards1",
                                             "shards3", "pebbles2", "darkrock1"], 5)):
                a = k * math.tau / 5 + r5.uniform(-0.4, 0.4)
                rr = r5.uniform(2.6, 4.4)
                zput(t, x + math.cos(a) * rr, z + math.sin(a) * rr, scale=r5.uniform(0.9, 1.2))
            ztaken.append((x, z, 6.5))
            break
zscatter(2, ["obsidian0", "obsidian1"], 6, (24, 100), (Z3[0] + 12, Z3[1] - 8), 5, v_ok)
zscatter(2, ["darkrock0", "darkrock1", "darkrock2", "darkrock3"], 12, (14, 116), (Z3[0] + 8, Z3[1] - 6), 3, v_ok)
# floating gems on pedestals beside the bridge
for sd, v in ((-1, 0), (1, 1)):
    x, z = sd * 15.0, RIVER_Z - 14.0
    zput("pedestal%d" % v, x, z, yaw=0, r=3)
    zput("floatgem%d" % v, x, z, yaw=0, y=4.6, attrs={"Spin": 40, "SpinAxis": "Y"})
outside(2, 22, ["bigcrystal1", "bigcrystal3", "crystal0", "crystal2", "ashtree0", "ashtree1", "obspike1"], (126, 160), scale=(1.2, 1.8), gap=8,
        ok=lambda x, z: math.hypot(x - VX, z - VZ) > 105)

zlife += [
    ["LavaBubbles", V_POOLS[0][0], round(0.34 * V_POOLS[0][2], 2), V_POOLS[0][1], round(2.0 * V_POOLS[0][2], 1), 3],
    ["LavaBubbles", V_POOLS[1][0], round(0.34 * V_POOLS[1][2], 2), V_POOLS[1][1], round(2.0 * V_POOLS[1][2], 1), 3],
    ["LavaBubbles", V_POOLS[3][0], round(0.34 * V_POOLS[3][2], 2), V_POOLS[3][1], round(2.0 * V_POOLS[3][2], 1), 3],
    ["LavaBubbles", V_POOLS[4][0], round(0.34 * V_POOLS[4][2], 2), V_POOLS[4][1], round(2.0 * V_POOLS[4][2], 1), 3],
    ["LavaBubbles", 26, 0.05, round(river_z(26), 1), 3.5, 2], ["LavaBubbles", -48, 0.05, round(river_z(-48), 1), 3.5, 2],
    ["Embers", V_POOLS[0][0], 0.5, V_POOLS[0][1], 6, 4], ["Embers", V_POOLS[3][0], 0.5, V_POOLS[3][1], 6, 4],
    ["Embers", V_POOLS[4][0], 0.5, V_POOLS[4][1], 6, 4], ["Embers", 40, 0.5, round(river_z(40), 1), 9, 4],
]
for e in big_shrooms[:2]:
    zlife.append(["Fireflies", round(e[1] - math.copysign(6, e[1]), 1), 3, e[3], 10, 5])

# ---------------------------------------------------------------- zone 4: Frosty Peaks
Z4 = ZONES[3]
IG2 = [(100.0, 698.0, 0.62, 130.0), (102.0, 652.0, 0.58, 50.0)]   # two small igloos beside the big one


def in_pond(x, z, margin=0.0):
    return any(math.hypot(x - (PX + dx), z - (PZ + dz)) < r + margin for dx, dz, r in POND_DISCS)


def f_ok(x, z, r):
    if in_pond(x, z, 4 + r):
        return False
    if abs(x - IGLOO[0]) < 15 + r and abs(z - IGLOO[1]) < 14 + r:
        return False
    return True


# ground: blue glacier patches (free)
for _ in range(14):
    for _try in range(20):
        x, z, rr = r5.uniform(-116, 116), r5.uniform(Z4[0] + 6, Z4[1] - 4), r5.uniform(4, 9)
        if abs(x) > 6 + rr and f_ok(x, z, rr):
            flat_patch(x, z, rr, "Glacier")
            break

# igloo village: the big igloo, two small ones, presents, sled, snowballs, skis, a decorated tree
zput("igloo0", IGLOO[0], IGLOO[1], yaw=90, r=12)                    # entrance faces the path (-X)
for x, z, s, yaw in IG2:
    zput("igloo0", x, z, yaw=yaw, scale=s, r=8)
zput("presents0", IGLOO[0] - 13, IGLOO[1] + 9, yaw=20, r=2)
zput("presents2", IGLOO[0] + 2, IGLOO[1] + 12, yaw=200, r=2)
zput("sled0", IGLOO[0] - 14, IGLOO[1] - 10, yaw=120, r=2.5)
zput("snowballs0", IGLOO[0] - 11, IGLOO[1] - 3, r=1.5)
zput("skis0", IGLOO[0] + 6, IGLOO[1] - 11, yaw=-20, r=1.5)
zput("xmastree0", 106, 622, yaw=0, r=6)
zput("presents1", 101, 618, yaw=40, r=2)
zput("presents3", 103, 628, yaw=-30, r=2)

# frozen pond: ice-fishing holes, a fishing hut, skating marks (figure eight, spiral, heart)
zput("icehole0", PX - 8, PZ - 6, yaw=30, r=2)
zput("icehole0", PX + 9, PZ + 8, yaw=250, r=2)
zput("fishhut0", PX + 15, PZ + 1, yaw=-70, r=3)
zput("skate0", PX - 8, PZ + 7, yaw=15, scale=1.3)
# (the spiral, skate1, is gone: it read like road paint)
zput("skate2", PX - 18, PZ - 3, yaw=-20, scale=1.2)
for k in range(10):                                  # snow banks around the pond
    a = k * math.tau / 10
    x, z = PX + math.cos(a) * 29, PZ + math.sin(a) * 29
    if zfree(x, z, 2):
        zput("drift%d" % (k % 4), x, z, scale=r5.uniform(0.9, 1.3))

# candy canes: a pair at the arch, more along the edges; candy-cane lamps along the path
for sd in (-1, 1):
    zput("candycane0", sd * 46, Z4[0] + 9, yaw=90 - sd * 90, scale=1.3, r=2)
for z in range(Z4[0] + 20, Z4[1], 40):              # lamps: hooks over the path
    zput("candylamp0", 6.5, z, yaw=180, r=1.4)
    if z + 20 < Z4[1]:
        zput("candylamp0", -6.5, z + 20, yaw=0, r=1.4)
zscatter(3, ["candycane0"], 6, (100, 116), (Z4[0] + 10, Z4[1] - 10), 3, f_ok, scale=(1.0, 1.3))

# snowmen
for x, z, v in ((-26, 592, 0), (34, 612, 1), (-98, 702, 1), (60, 598, 0), (-30, 696, 0), (44, 700, 1), (-100, 600, 0)):
    zput("snowman%d" % v, x, z, yaw=(90 if x > 0 else -90) + r5.uniform(-20, 20), r=3)

# snowy pines: thick along both edges, a few sparse groves in the open
PINES = ["snowpine0", "snowpine1", "snowpine2"]
for sd in (-1, 1):
    z = Z4[0] + 10 + r5.uniform(0, 4)
    while z < Z4[1] - 4:
        x = sd * r5.uniform(104, 116)
        if zfree(x, z, 4) and f_ok(x, z, 3):
            zput(r5.choice(PINES), x, z, scale=r5.uniform(1.0, 1.4), r=4, attrs={"Sway": 1.2} if r5.random() < 0.12 else None)
        z += r5.uniform(7, 11)
pine_groves = []
for x, z in ((-40.0, 620.0), (30.0, 652.0), (-88.0, 580.0), (70.0, 714.0), (-76.0, 712.0), (30.0, 590.0)):
    if zfree(x, z, 5) and f_ok(x, z, 5):
        grove(3, x, z, PINES, 3, spread=(3.2, 4.8), extras=["drift0", "drift2", "icerock1", "snowballs0"], n_extra=2)
        pine_groves.append((x, z))
# aurora-coloured crystals (big glowing ones at the edges), cyan crystals, rocks, drifts, stepping stones
zscatter(3, ["auroracrystal0", "auroracrystal1", "auroracrystal2", "auroracrystal3"], 12, (100, 116), (Z4[0] + 8, Z4[1] - 6), 4, f_ok, scale=(1.0, 1.4))
zscatter(3, ["iceshards0", "iceshards1", "iceshards2", "iceshards3"], 44, (9, 112), (Z4[0] + 8, Z4[1] - 4), 1.6, f_ok, scale=(0.8, 1.3))
zscatter(3, ["pebbles3", "snowballs0"], 14, (10, 112), (Z4[0] + 8, Z4[1] - 4), 1.6, f_ok)
zscatter(3, PINES, 10, (94, 103), (Z4[0] + 10, Z4[1] - 6), 4.5, f_ok, scale=(0.9, 1.2))
zscatter(3, ["icecrystal0", "icecrystal1", "icecrystal2"], 10, (20, 100), (Z4[0] + 12, Z4[1] - 10), 8, f_ok, scale=(0.7, 1.0))
zscatter(3, ["icerock0", "icerock1", "icerock2", "icerock3"], 10, (60, 116), (Z4[0] + 8, Z4[1] - 4), 4, f_ok)
zscatter(3, ["drift0", "drift1", "drift2", "drift3"], 18, (12, 112), (Z4[0] + 8, Z4[1] - 4), 5, f_ok, scale=(0.8, 1.2))
zscatter(3, ["snowballs0", "skis0", "skis1", "presents1", "presents3"], 6, (20, 96), (Z4[0] + 16, Z4[1] - 16), 3, f_ok)
for z in range(Z4[0] + 14, Z4[1] - 4, 22):          # icy stepping stones beside the path
    x = r5.choice([-1, 1]) * r5.uniform(8.5, 9.5)
    zput("icestones%d" % (z % 2), x, z + r5.uniform(-3, 3), yaw=r5.uniform(-12, 12))

# beyond the walls: big snowy pines, ice spikes, aurora crystals and two ice arches; pines and crystals behind the back wall
outside(3, 34, ["snowpine0", "snowpine1", "snowpine2", "snowpine2"], (126, 158), zr=(Z4[0] + 4, Z4[1] + 30), scale=(1.3, 1.9), gap=6)
outside(3, 10, ["icespike0", "icespike1"], (130, 165), zr=(Z4[0], Z4[1] + 40), scale=(1.0, 1.6), gap=8)
outside(3, 6, ["auroracrystal4", "auroracrystal6", "auroracrystal7"], (128, 150), scale=(1.5, 2.2), gap=8)
zput("icearch0", -138, 612, yaw=90, scale=1.4, r=12)
zput("icearch0", 140, 690, yaw=80, scale=1.2, r=12)
for _ in range(8):
    x, z = r5.uniform(-110, 110), r5.uniform(742, 760)
    if zfree(x, z, 6):
        zput(r5.choice(["icecrystal0", "icecrystal1", "auroracrystal5", "auroracrystal7"]), x, z, scale=r5.uniform(1.6, 2.4), r=6)
for _ in range(14):
    x, z = r5.uniform(-150, 150), r5.uniform(744, 770)
    if zfree(x, z, 5):
        zput(r5.choice(PINES), x, z, scale=r5.uniform(1.4, 2.0), r=5)

zlife += [
    ["Penguins", PX + 2, 0.05, PZ + 2, 12, 4], ["Penguins", IGLOO[0] + 12, 0, IGLOO[1] - 4, 8, 3],
    ["Snowbirds", 42, 0, 604, 8, 3], ["Snowbirds", -92, 0, 690, 8, 2],
    # ice-fishing holes: water disc r 1.5, glass top y 0.22 -> leaps start within 0.65 r and land within 0.85 r < 1.5
    ["Fish", PX - 8, 0.23, PZ - 6, 1.7, 1], ["Fish", PX + 9, 0.23, PZ + 8, 1.7, 1],
]


def pine_puffs(cx, cz, n, count, near=6.0):
    """SnowPuffs markers centred on single snow pines near (cx, cz): y on the third tier's snow cap, radius inside
    that tier, so the puffs start on a branch."""
    pines = sorted((p for p in place if p[0].startswith("snowpine") and math.hypot(p[1] - cx, p[3] - cz) < near),
                   key=lambda p: math.hypot(p[1] - cx, p[3] - cz))
    for p in pines[:n]:
        h = 2.2 + int(p[0][-1]) * 0.8              # t_snowpine: tier i sits at h + 0.6 + 1.75 i, diameter 6.4 - 1.4 i
        zlife.append(["SnowPuffs", p[1], round((h + 4.7) * p[5] + p[2], 2), p[3], round(1.6 * p[5], 2), count])


for x, z in pine_groves[:3]:
    pine_puffs(x, z, 2, 2)
pine_puffs(-110, 640, 1, 1, near=12.0)

# ---------------------------------------------------------------- round-3 polish (own generator r6, placed last)
# two more crossings over the meadow brook: stepping stones resting on the wading floor
for k, sx in enumerate((60.0, -44.0)):
    (qx, qz), _d = poly_nearest((sx, brook_z(sx)), M_BROOK)
    i = min(range(len(M_BROOK) - 1), key=lambda j: seg_nearest((qx, qz), M_BROOK[j], M_BROOK[j + 1])[1])
    fx, fz = M_BROOK[i + 1][0] - M_BROOK[i][0], M_BROOK[i + 1][1] - M_BROOK[i][1]
    zput("steppers%d" % k, qx, qz, yaw=math.degrees(math.atan2(-fz, fx)), r=4)    # local Z across the flow


# transition decor along the zone seams (walk-through only): dry grass on the last meadow strip, grass tufts and
# flowers on the first sand, ash flecks and dark pebbles into the sand, frost shards and snow lumps on the basalt
def seam_ok(z0, x, z, r):
    if abs(x) < 18 + r or abs(x) > EDGE_IN - 1 - r:
        return False
    if abs(x) < 44 + r and abs(z - z0) < 4 + r:     # the rail fences flanking the arch
        return False
    return zfree(x, z, r)


SEAM_DECOR = [  # (seam z, z range relative to the seam, templates, count, footprint r)
    (ZONES[1][0], (-9.0, -1.0), ["drygrass0", "drygrass1", "drygrass2"], 16, 1.1),
    (ZONES[1][0], (1.0, 9.0), ["tuft0", "tuft1", "tuft2", "posy0", "posy3", "dflowers1"], 10, 1.2),
    (ZONES[2][0], (-9.0, -1.0), ["pebbles2", "pebbles2", "drygrass1"], 12, 1.4),
    (ZONES[2][0], (1.0, 8.0), ["drygrass0", "drygrass2", "pebbles1"], 7, 1.2),
    (ZONES[3][0], (-9.0, -1.0), ["iceshards0", "iceshards1", "pebbles3", "snowballs0"], 14, 1.4),
]
for z0, (za, zb), names, n, rr in SEAM_DECOR:
    for _ in range(n):
        for _try in range(30):
            x, z = r6.choice([-1, 1]) * r6.uniform(18, 116), z0 + r6.uniform(za, zb)
            if seam_ok(z0, x, z, rr):
                zput(r6.choice(names), x, z, yaw=r6.uniform(0, 360), scale=r6.uniform(0.85, 1.15), r=rr)
                break
for _ in range(10):                                   # ash flecks drifting into the last desert strip (terrain, free)
    x, z = r6.choice([-1, 1]) * r6.uniform(18, 116), ZONES[2][0] - r6.uniform(1, 12)
    flat_patch(x, z, r6.uniform(1.0, 2.2), "Asphalt")
for _ in range(8):                                    # little frost patches on the last basalt strip
    x, z = r6.choice([-1, 1]) * r6.uniform(18, 116), ZONES[3][0] - r6.uniform(1, 12)
    flat_patch(x, z, r6.uniform(1.2, 2.6), "Glacier")

# Frosty Peaks entrance (|x| 12..40, z 558..590): snow lumps, snowball piles, ice shards, a mini snowman and a
# penguin-crossing sign, so the first view of the zone is not a bare white foreground (all walk-through but the post)
for spots, t, yaw, sc, rr in ((((-15.0, 574.0), (-16.0, 580.0), (-14.0, 586.0), (-24.0, 570.0), (-20.0, 563.0)), "pengsign0", None, 1.0, 1.5),
                              (((24.0, 575.0), (30.0, 570.0), (18.0, 580.0)), "minisnowman0", -160.0, 0.62, 2.0)):
    for x, z in spots:                                # the first free spot of a few hand-picked ones
        if zfree(x, z, rr):                           # the sign faces a player walking in through the arch
            zput(t, x, z, yaw=yaw_to(x, z, 0.0, Z4[0]) if yaw is None else yaw, scale=sc, r=rr)
            break
for names, n, rr in ((["drift0", "drift1", "drift2", "drift3"], 5, 3.0), (["snowballs0"], 3, 1.4),
                     (["iceshards0", "iceshards1", "iceshards2", "iceshards3"], 5, 1.4), (["tuft1"], 0, 1.0)):
    for _ in range(n):
        for _try in range(30):
            x, z = r6.choice([-1, 1]) * r6.uniform(12, 40), r6.uniform(Z4[0] + 8, Z4[0] + 40)
            if abs(x) > 10.5 + rr and zfree(x, z, rr):
                zput(r6.choice(names), x, z, yaw=r6.uniform(0, 360), scale=r6.uniform(0.6, 0.9) if rr >= 3 else r6.uniform(0.9, 1.2), r=rr)
                break

for lf in zlife:
    LIFE.append([lf[0]] + [round(v, 2) if isinstance(v, float) else v for v in lf[1:]])


# ranch butterflies particle volume now covers the wider ranch (life markers add the real critters)
RANCH_AMBIENT = ["butterflies", 0, 4, (BASE_Z[0] + BASE_Z[1]) / 2, 2 * RANCH_X - 4, 5, BASE_Z[1] - BASE_Z[0] - 4, 6]



SPIKY = ("obspike", "bigcrystal", "icespike", "auroracrystal", "basalt", "hoodoo", "icecrystal", "crystal")
for p in place:
    if p[0].startswith("cloud"):
        continue
    if abs(p[1]) > HALF_W + 2 or p[3] > ZONES[-1][1] + 2 or p[3] < BASE_Z[0] - 2:
        # sample a few points around the foot and use the lowest, so nothing floats on a slope
        gs = [ground_y(p[1] + dx, p[3] + dz) for dx, dz in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))]
        g = min(gs)
        sink = 0.4
        if p[0].startswith(SPIKY):
            # tall rigid props with a wide base: sink deeper on steep hill sides so the downhill edge never floats
            slope = (max(gs) - g) / 3.0
            sink = 0.5 + min(2.0, 0.6 * 2.5 * p[5] * slope)
        p[2] = round(max(0.0, g - sink), 2)

place.extend(village)   # v4 village props carry their own heights (added after the ground pass)
place.extend(zone_late)  # v5 zone props with their own heights

# ---------------------------------------------------------------- ambient particle volumes (rates are per volume)
ambient.append(["butterflies", 0, 4, (ZONES[0][0] + ZONES[0][1]) / 2, 236, 5, ZONES[0][1] - ZONES[0][0] - 4, 9])
ambient.append(RANCH_AMBIENT)
ambient.append(["dust", 0, 3, (ZONES[1][0] + ZONES[1][1]) / 2, 236, 4, ZONES[1][1] - ZONES[1][0] - 4, 8])
ambient.append(["embers", 0, 1, (ZONES[2][0] + ZONES[2][1]) / 2, 236, 2, ZONES[2][1] - ZONES[2][0] - 4, 22])
ambient.append(["embers", 0, 0.6, RIVER_Z, 232, 1, 16, 16])
ambient.append(["haze", 0, 0.6, RIVER_Z, 232, 1, 14, 6])
ambient.append(["snow", 0, 34, (Z4[0] + Z4[1]) / 2 + 2, 300, 2, Z4[1] - Z4[0] - 4, 90])
ambient.append(["plume", VX, V_TOP + 6, VZ, 10, 4, 10, 1])


WATER = {"Color": "#3fbcff", "Transparency": 0.35, "Reflectance": 0.35, "WaveSize": 0.04, "WaveSpeed": 6}
RANCH = {"XMin": -RANCH_X, "XMax": RANCH_X, "ZMin": BASE_Z[0], "ZMax": BASE_Z[1], "Spawn": [SPAWN[0], 0.5, SPAWN[1]]}


# ---------------------------------------------------------------- checks: terrain column sampler (op order, Air carves)
_OP_BOX = None


def _op_boxes():
    boxes = []
    for op in terrain:
        k = op[0]
        if k in ("block",):
            boxes.append((op[1] - op[4] / 2, op[1] + op[4] / 2, op[3] - op[6] / 2, op[3] + op[6] / 2))
        elif k == "rblock":
            r = math.hypot(op[4], op[6]) / 2
            boxes.append((op[1] - r, op[1] + r, op[3] - r, op[3] + r))
        elif k == "ball":
            boxes.append((op[1] - op[4], op[1] + op[4], op[3] - op[4], op[3] + op[4]))
        elif k == "cyl":
            boxes.append((op[1] - op[5], op[1] + op[5], op[3] - op[5], op[3] + op[5]))
        else:
            xs, zs = op[5][0::2], op[5][1::2]
            boxes.append((min(xs) - op[1], max(xs) + op[1], min(zs) - op[1], max(zs) + op[1]))
    return boxes


def terrain_column(x, z):
    """[(y0, y1, material)] in op order for the terrain column at (x, z)."""
    global _OP_BOX
    if _OP_BOX is None or len(_OP_BOX) != len(terrain):
        _OP_BOX = _op_boxes()
    out = []
    for op, b in zip(terrain, _OP_BOX):
        if x < b[0] or x > b[1] or z < b[2] or z > b[3]:
            continue
        k = op[0]
        if k == "block":
            out.append((op[2] - op[5] / 2, op[2] + op[5] / 2, op[7]))
        elif k == "rblock":
            lx, lz = to_local((op[1], op[3], op[7]), x, z)
            if abs(lx) <= op[4] / 2 and abs(lz) <= op[6] / 2:
                out.append((op[2] - op[5] / 2, op[2] + op[5] / 2, op[8]))
        elif k == "ball":
            d = math.hypot(x - op[1], z - op[3])
            if d < op[4]:
                h = math.sqrt(op[4] ** 2 - d * d)
                out.append((op[2] - h, op[2] + h, op[5]))
        elif k == "cyl":
            if math.hypot(x - op[1], z - op[3]) <= op[5]:
                out.append((op[2] - op[4] / 2, op[2] + op[4] / 2, op[6]))
        else:
            pts = op[5]
            for i in range(0, len(pts) - 3, 2):
                if seg_nearest((x, z), (pts[i], pts[i + 1]), (pts[i + 2], pts[i + 3]))[1] <= op[1]:
                    out.append((op[2] - op[3], op[2], op[4]))
                    break
    return out


def terrain_surface(x, z):
    """(top of solid terrain, top of water above it or None)."""
    iv = terrain_column(x, z)
    water = None
    for y in sorted({v for a, b, _m in iv for v in (a, b)}, reverse=True):
        yy = y - 1e-6
        mat = None
        for y0, y1, m in iv:
            if y0 <= yy <= y1:
                mat = m
        if mat == "Water" and water is None:
            water = yy
        elif mat not in (None, "Air", "Water"):
            return yy, water
    return None, water


WALKERS = ("Chickens", "Bunnies", "Lizards", "Penguins", "Snowbirds")


def check_life():
    """Every walker disc lies on dry ground within 2.5 of its marker height (Ambience walkers raycast terrain only and
    give up on spots off by more), and off the plot lawns; water critters sit on water. Returns the report lines."""
    bad, notes = [], []
    for lf in LIFE:
        kind, x, y, z, r, n = lf
        if kind not in WALKERS and kind not in ("Ducks", "Fish"):
            continue
        wet = dry = 0
        for a in range(0, 360, 30):
            for f in ((0.0,) if a else ()) + (0.35, 0.7, 1.0):
                sx, sz = x + math.cos(math.radians(a)) * r * f, z + math.sin(math.radians(a)) * r * f
                top, water = terrain_surface(sx, sz)
                if kind in WALKERS:
                    if water is not None or top is None or abs(top - y) > 2.5:
                        bad.append("%s (%g, %g, %g) r %g: wet or off-height at (%.1f, %.1f): top %s water %s"
                                   % (kind, x, y, z, r, sx, sz, top if top is None else round(top, 2), water))
                    if z < ZONES[0][0] and any(
                            abs(to_local(pl, sx, sz)[0]) <= 26 and abs(to_local(pl, sx, sz)[1]) <= 26 for pl in PLOTS):
                        bad.append("%s (%g, %g) r %g reaches a plot lawn" % (kind, x, z, r))
                else:
                    wet += water is not None
                    dry += water is None
        if kind in WALKERS:
            near = [p[0] for p in place if math.hypot(p[1] - x, p[3] - z) < r and not p[0].startswith(
                ("posy", "tuft", "clover", "drygrass", "dflowers", "pebbles", "shroom", "flower", "iceshards", "snowballs",
                 "lilypads", "cloud", "wadefloor", "mushroom", "stones", "icestones", "sandstones", "skate", "bunting",
                 "spawnrose", "curb", "drift", "shards", "neonshroom"))]
            if near:
                notes.append("%s (%g, %g) r %g has props inside: %s" % (kind, x, z, r, ", ".join(sorted(set(near)))))
        elif dry:
            notes.append("%s (%g, %g) r %g: %d of %d samples on dry ground" % (kind, x, z, r, dry, dry + wet))
    return bad, notes


def critter_density():
    """Most critters whose marker is within 140 studs of one spot (C4: ~60 on PC)."""
    best = (0, None)
    for gx in range(-160, 161, 10):
        for gz in range(-240, 741, 10):
            n = sum(lf[5] for lf in LIFE if math.hypot(lf[1] - gx, lf[3] - gz) <= 140)
            if n > best[0]:
                best = (n, (gx, gz))
    return best


# ---------------------------------------------------------------- creature avoidance discs (WorldData.NoWander)
# Contract (docs/MAP_v4.md section 19): { x, z, r } world-space discs a wild brainrot should not walk into, for every
# placed prop / pool that comes within NW_PAD of a zone wander rectangle. r is the horizontal footprint (no padding),
# sorted by z, x.
NW_X = HALF_W - 8            # Creatures.luau BX0 / BX1 (BOUNDS_MARGIN 8): the widest of its wander bounds
NW_DZ = 8                    # ... BZ0 / BZ1 = ZMin + 8 .. ZMax - 8
NW_RECTS = [(-NW_X, NW_X, z0 + NW_DZ, z1 - NW_DZ) for z0, z1 in ZONES]
NW_CLEAR = 6.0               # parts whose bottom is higher (canopy tops, the lintel, the wind fan) are overhead
NW_TALL = 3.0                # walk-through props at least this tall (half a brainrot) and r >= 1 count too
NW_PAD = 3.0                 # Creatures.luau NW_PAD_MAX: a creature's body reaches this far past its wander rectangle
# WorldBuilder.buildTemplate collision rules (SOLID / SOLID_ROUND / ALL_SOLID, big = sx or sy > 2.5, part flags),
# mirrored here; the MAP-world harness checks the discs against the CanCollide of the built map
WB_SOLID = {"fence", "barn", "rock", "sandrock", "darkrock", "icerock", "log", "cactus", "lamp", "candylamp", "oak", "pine",
            "snowpine", "blossom", "palm", "deadtree", "igloo", "well", "windmill", "scarecrow", "haybale", "wagon",
            "bridge", "railfence", "obsidian", "icespike", "snowman"}
WB_SOLID_ROUND = {"rock", "sandrock", "darkrock", "icerock", "snowman"}
WB_ALL_SOLID = {"fence", "barn", "bridge", "well", "railfence"}
NW_WALKABLE = {"wadefloor", "woodbridge", "bridge", "steppers", "dock"}   # collide, but are walked on
# no collision, but a brainrot must not walk through them: steam vents, geysers, lava pools, ice-fishing holes,
# the picnic, beehives and the small cacti
NW_ALWAYS = {"vent", "geyser", "lavapool", "icehole", "picnic", "hive", "skep", "barrelcactus", "pricklypear"}
_nw_cache = {}


def _prefix(name):
    """Leading letters of a template name, like WorldBuilder's name:match("^(%a+)")."""
    i = 0
    while i < len(name) and name[i].isalpha():
        i += 1
    return name[:i]


def wb_collides(name, p):
    pre = _prefix(name)
    big = p["s"][0] > 2.5 or p["s"][1] > 2.5
    c = pre in WB_SOLID and (p["t"] != "E" or pre in WB_SOLID_ROUND) and big
    if pre in WB_ALL_SOLID:
        c = True
    flags = p.get("flags", 0)
    if flags & SOLID:
        c = True
    elif flags & GHOST:
        c = False
    return c


def _part_rot(p):
    rx, ry, rz = (math.radians(a) for a in p["r"])
    return mat_mul(mat_rx(rx), mat_mul(mat_ry(ry), mat_rz(rz)))


def _part_outline(p):
    """Template-space outline points of a part: box / wedge corners, cylinder rims, ellipsoid surface samples."""
    sx, sy, sz = p["s"]
    if p["t"] in ("B", "W"):
        pts = [(a * sx / 2, b * sy / 2, c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    elif p["t"] == "C":                             # axis local X, diameter min(sy, sz) like Roblox
        rr = min(sy, sz) / 2
        pts = [(a * sx / 2, rr * math.cos(k * math.tau / 16), rr * math.sin(k * math.tau / 16)) for a in (-1, 1) for k in range(16)]
    else:
        pts = [(0.0, -sy / 2, 0.0), (0.0, sy / 2, 0.0)]
        for i in range(1, 8):
            la = -math.pi / 2 + i * math.pi / 8
            pts += [(sx / 2 * math.cos(la) * math.cos(k * math.tau / 16), sy / 2 * math.sin(la),
                     sz / 2 * math.cos(la) * math.sin(k * math.tau / 16)) for k in range(16)]
    R = _part_rot(p)
    px, py, pz = p["p"]
    return [(px + R[0][0] * x + R[0][1] * y + R[0][2] * z, pz + R[2][0] * x + R[2][1] * y + R[2][2] * z) for x, y, z in pts]


def part_half_extents(kind, size, M):
    """Exact world AABB half extents of a part with rotation matrix M (box and wedge: the box; cylinder: axis = M
    column 0, diameter min(sy, sz); ellipsoid: semi-axes size / 2). The MAP-world harness uses the same formulas."""
    sx, sy, sz = size
    if kind == "C":
        rr = min(sy, sz) / 2
        return [abs(M[i][0]) * sx / 2 + rr * math.sqrt(max(0.0, 1 - M[i][0] ** 2)) for i in range(3)]
    if kind == "E":
        return [math.sqrt(sum((M[i][j] * size[j] / 2) ** 2 for j in range(3))) for i in range(3)]
    return [sum(abs(M[i][j]) * size[j] / 2 for j in range(3)) for i in range(3)]


def _template_parts(name):
    """[(part, rotation, outline xz points, collides)] per part of a template, cached."""
    if name not in _nw_cache:
        _nw_cache[name] = [(p, _part_rot(p), _part_outline(p), wb_collides(name, p)) for p in TEMPLATES[name].parts]
    return _nw_cache[name]


def prop_parts(pl):
    """World (centre, half extents, outline xz points, collides) of every part of a placed prop (yaw, then scale
    about the template origin, like WorldBuilder.placeProp)."""
    t, x0, y0, z0, yaw, sc = pl[:6]
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    Y = mat_ry(a)
    out = []
    for p, R, xz, coll in _template_parts(t):
        px, py, pz = p["p"]
        cen = (x0 + sc * (px * c + pz * s), y0 + sc * py, z0 + sc * (-px * s + pz * c))
        half = [sc * h for h in part_half_extents(p["t"], p["s"], mat_mul(Y, R))]
        out.append((cen, half, [(x0 + sc * (x * c + z * s), z0 + sc * (-x * s + z * c)) for x, z in xz], coll))
    return out


def _hull(pts):
    pts = sorted(set((round(x, 4), round(z, 4)) for x, z in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _mec(pts):
    """Smallest enclosing circle (x, z, r) of 2D points (incremental, on the hull in a fixed shuffled order)."""
    P = _hull(pts)
    random.Random(len(P)).shuffle(P)

    def circ2(a, b):
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.hypot(a[0] - b[0], a[1] - b[1]) / 2)

    def circ3(a, b, c):
        d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(d) < 1e-12:
            return max((circ2(a, b), circ2(a, c), circ2(b, c)), key=lambda t: t[2])
        ux = ((a[0] ** 2 + a[1] ** 2) * (b[1] - c[1]) + (b[0] ** 2 + b[1] ** 2) * (c[1] - a[1]) + (c[0] ** 2 + c[1] ** 2) * (a[1] - b[1])) / d
        uz = ((a[0] ** 2 + a[1] ** 2) * (c[0] - b[0]) + (b[0] ** 2 + b[1] ** 2) * (a[0] - c[0]) + (c[0] ** 2 + c[1] ** 2) * (b[0] - a[0])) / d
        return (ux, uz, math.hypot(a[0] - ux, a[1] - uz))

    def out(q, c):
        return math.hypot(q[0] - c[0], q[1] - c[1]) > c[2] + 1e-7
    c = (P[0][0], P[0][1], 0.0)
    for i, a in enumerate(P):
        if out(a, c):
            c = (a[0], a[1], 0.0)
            for j in range(i):
                if out(P[j], c):
                    c = circ2(a, P[j])
                    for k in range(j):
                        if out(P[k], c):
                            c = circ3(a, P[j], P[k])
    return (c[0], c[1], max(math.hypot(q[0] - c[0], q[1] - c[1]) for q in P))


def _clip(poly, ux, uz, lo, hi):
    """Clip a convex polygon to lo <= (x, z) . (ux, uz) <= hi."""
    for sgn, lim in ((1, lo), (-1, -hi)):
        res = []
        for i, a in enumerate(poly):
            b = poly[(i + 1) % len(poly)]
            da, db = sgn * (a[0] * ux + a[1] * uz) - lim, sgn * (b[0] * ux + b[1] * uz) - lim
            if da >= 0:
                res.append(a)
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = res
        if not poly:
            break
    return poly


def footprint_discs(hulls):
    """One smallest enclosing disc of the part hulls; an elongated footprint (fallen column, log, ruin wall,
    prickly pear) is cut into up to 5 slabs along its long axis, one disc each."""
    pts = [q for h in hulls for q in h]
    best = None
    for k in range(36):                             # long axis: the direction of least width
        a = k * math.pi / 36
        ux, uz = math.cos(a), math.sin(a)
        along = [x * ux + z * uz for x, z in pts]
        across = [-x * uz + z * ux for x, z in pts]
        w, L = max(across) - min(across), max(along) - min(along)
        if best is None or w < best[0] - 1e-9:
            best = (w, L, ux, uz, min(along))
    w, L, ux, uz, a0 = best
    n = 1 if L < 4.0 or L < 1.8 * w else min(5, math.ceil(L / (1.6 * max(w, 1.0))))
    discs = []
    for i in range(n):
        lo, hi = a0 + L * i / n - 1e-6, a0 + L * (i + 1) / n + 1e-6
        slab = [q for h in hulls for q in (_clip(h, ux, uz, lo, hi) if len(h) >= 3 else
                                            [p for p in h if lo <= p[0] * ux + p[1] * uz <= hi])]
        if slab:
            discs.append(_mec(slab))
    return discs


def rect_dist(x, z, rect):
    x0, x1, z0, z1 = rect
    return math.hypot(x - min(max(x, x0), x1), z - min(max(z, z0), z1))


def prop_obstacle(pl):
    """(discs, aabb) of a placed prop a brainrot should walk around, or None. Footprint: the parts whose bottom is
    below NW_CLEAR. Counts: anything with a colliding part (not the walk-on bridges / steppers / dock / wading floors),
    the NW_ALWAYS props, and walk-through props at least NW_TALL tall with a footprint r of 1 or more."""
    pre = _prefix(pl[0])
    if pre in NW_WALKABLE or pre == "cloud":
        return None
    parts = prop_parts(pl)
    low = [q for q in parts if q[0][1] - q[1][1] < NW_CLEAR]
    if not low:
        return None
    hulls = [_hull(q[2]) for q in low]
    discs = footprint_discs(hulls)
    aabb = (min(q[0][0] - q[1][0] for q in low), max(q[0][0] + q[1][0] for q in low),
            min(q[0][2] - q[1][2] for q in low), max(q[0][2] + q[1][2] for q in low))
    if not (any(q[3] for q in parts) or pre in NW_ALWAYS):
        if max(q[0][1] + q[1][1] for q in low) < NW_TALL or _mec([p for h in hulls for p in h])[2] < 1.0:
            return None
    return discs, aabb


def no_wander():
    """WorldData.NoWander: [[x, z, r], ...] rounded to 0.1 (r rounded up so the disc still covers), sorted by z, x."""
    raw = [(px, pz, pr) for px, pz, pr in [M_POND] + OASIS]     # standing water in the wander areas (not the brook)
    for pl in place:
        if not (ZONES[0][0] <= pl[3] <= ZONES[-1][1]) or abs(pl[1]) > HALF_W + 30:
            continue
        ob = prop_obstacle(pl)
        if not ob:
            continue
        discs, (ax0, ax1, az0, az1) = ob
        # a disc counts if it comes within NW_PAD of a rectangle: a creature centred on the edge reaches that far
        touch = [d for d in discs if any(rect_dist(d[0], d[1], r) <= d[2] + NW_PAD for r in NW_RECTS)]
        if any(ax0 <= r[1] + NW_PAD and ax1 >= r[0] - NW_PAD and az0 <= r[3] + NW_PAD and az1 >= r[2] - NW_PAD
               for r in NW_RECTS):
            touch = touch or discs                  # its bounding box reaches a (grown) wander rectangle
        raw += touch
    keep = []
    for i, (x, z, r) in enumerate(raw):             # drop discs that lie inside another one (a gem over its pedestal)
        if not any(j != i and math.hypot(x - x2, z - z2) + r <= r2 + 1e-6 and (r < r2 - 1e-9 or j < i)
                   for j, (x2, z2, r2) in enumerate(raw)):
            keep.append((x, z, r))
    out = []
    for x, z, r in keep:
        rx, rz = round(x, 1), round(z, 1)
        rr = math.ceil((r + math.hypot(rx - x, rz - z)) * 10 - 1e-6) / 10
        out.append([0.0 if rx == 0 else rx, 0.0 if rz == 0 else rz, rr])
    out.sort(key=lambda d: (d[1], d[0]))
    return out


def nw_zone(d):
    """Index of the wander rectangle a disc reaches (the nearest one)."""
    return min(range(len(NW_RECTS)), key=lambda i: rect_dist(d[0], d[1], NW_RECTS[i]))


def nw_free(discs, rect, step=4.0):
    """Fraction of a 4-stud grid over a wander rectangle that lies outside every disc."""
    x0, x1, z0, z1 = rect
    near = [d for d in discs if rect_dist(d[0], d[1], rect) <= d[2]]
    n = free = 0
    z = z0
    while z <= z1 + 1e-9:
        x = x0
        while x <= x1 + 1e-9:
            n += 1
            free += all((x - d[0]) ** 2 + (z - d[1]) ** 2 > d[2] ** 2 for d in near)
            x += step
        z += step
    return free / n


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"%s"' % v
    if isinstance(v, (int, float)):
        return fmt(v)
    if isinstance(v, dict):
        return "{ %s }" % ", ".join("%s = %s" % (k, lua(x)) for k, x in v.items())
    return "{ %s }" % ", ".join(lua(x) for x in v)


def main():
    tdata = {k: v.to_json() for k, v in TEMPLATES.items()}
    # props keep their own origin at the ground: undo the recentring done by to_json
    for k, v in TEMPLATES.items():
        d = tdata[k]
        d["parts"] = [dict(p) for p in v.parts]
        d["size"] = None

    used = {p[0] for p in place} | {p[0] for props in PLOT_PROPS.values() for p in props}
    missing = used - set(tdata)
    assert not missing, "unknown templates: %s" % missing
    assert len(PLOTS) == 8 and {p[3] for p in PLOTS} <= set(PLOT_PROPS)
    bad, notes = check_life()
    for line in notes:
        print("life note:", line)
    assert not bad, "walker discs off dry ground:\n  " + "\n  ".join(bad[:20])
    palms = [(p[1], p[3]) for p in place if p[0].startswith("palmb") and abs(p[1]) < HALF_W]
    for i, a in enumerate(palms):
        for b in palms[i + 1:]:
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 6.0 and math.hypot(a[0] - OASIS[0][0], a[1] - OASIS[0][1]) < 30:
                raise AssertionError("oasis palms too close: %s %s" % (a, b))
    nowander = no_wander()
    assert nowander and all(len(d) == 3 and d[2] > 0 for d in nowander), "NoWander discs need r > 0"

    lines = ["-- AUTO-GENERATED by tools/design_world.py. Do not edit by hand.",
             "-- Terrain ops, decoration prop templates (same part format as CreatureModels), placements,",
             "-- ranch plots + per-variant plot props, life markers, ambient particle volumes, signposts and the",
             "-- wild brainrot avoidance discs (NoWander).",
             "local W = {}", "", "W.TerrainColors = {"]
    for k, v in TERRAIN_COLORS.items():
        lines.append('\t%s = "%s",' % (k, v))
    lines += ["}", "", "-- terrain water look (Terrain.WaterColor etc.)", "W.Water = " + lua(WATER), "",
              "-- ranch area (walls just outside it) and the SpawnLocation position", "W.Ranch = " + lua(RANCH), "",
              "-- { \"block\", cx, cy, cz, sx, sy, sz, mat } | { \"rblock\", cx, cy, cz, sx, sy, sz, yawDeg, mat }",
              "-- { \"ball\", cx, cy, cz, r, mat } | { \"cyl\", cx, cy, cz, h, r, mat }",
              "-- { \"path\", r, topY, depth, mat, { x1, z1, x2, z2, ... } }  (discs of radius r stamped along the polyline)",
              "W.Terrain = {"]
    for op in terrain:
        lines.append("\t%s," % lua(op))
    lines += ["}", "", "-- part: { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, flags, transparency }",
              "-- flags: 8 = always collides, 4 = never collides (otherwise WorldBuilder's template-name rules)",
              "W.Templates = {"]
    for k, d in tdata.items():
        if k not in used:
            continue
        lines.append("\t%s = { Fx = { %s }, Parts = {" % (k, ", ".join('"%s"' % f for f in d["fx"])))
        for p in d["parts"]:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t{ "%s", %s, "%s", %d, %s },' % (p["t"], ", ".join(vals), p["m"], p.get("flags", 0), fmt(p["tr"])))
        lines.append("\t} },")
    lines += ["}", "", "-- { template, x, y, z, yawDeg, scale, attrs? }  attrs: Spin/SpinAxis or Sway (client animates them)",
              "W.Place = {"]
    for pl in place:
        lines.append("\t%s," % lua(pl))
    lines += ["}", "", "-- ranch plots in Plot index order: { x, z, yawDeg, variant }  (CFrame = (x, 0, z) * yaw; local +Z = gate)",
              "W.Plots = {"]
    for pl in PLOTS:
        lines.append("\t%s," % lua(pl))
    lines += ["}", "", "-- per-variant plot decoration in plot-local space: { template, lx, ly, lz, yawDeg, scale, attrs? }",
              "W.PlotProps = {"]
    for vname in VARIANT_ORDER:
        lines.append("\t%s = {" % vname)
        for pl in PLOT_PROPS[vname]:
            lines.append("\t\t%s," % lua(pl))
        lines.append("\t},")
    lines += ["}", "", "-- plot sign frame / accent colour per variant", "W.PlotColors = {"]
    for vname in VARIANT_ORDER:
        lines.append('\t%s = "%s",' % (vname, VARIANTS[vname]["accent"]))
    lines += ["}", "", "-- ambient life markers (client animates them): { kind, x, y, z, radius, count }", "W.Life = {"]
    for lf in LIFE:
        lines.append("\t%s," % lua(lf))
    lines += ["}", "", "-- big invisible particle volumes: { kind, cx, cy, cz, sx, sy, sz, rate }", "W.Ambient = {"]
    for a in ambient:
        lines.append("\t%s," % lua(a))
    lines += ["}", "", "-- zone signposts: { x, y, z, yaw } (boards point toward +Z, text from Config.Zones)", "W.Signposts = {"]
    for s in signposts:
        lines.append("\t%s," % lua(s))
    lines += ["}", "", "-- wild brainrot avoidance discs (docs/MAP_v4.md section 19): { x, z, r } in world space, r = horizontal",
              "-- footprint of a prop / pool reaching a zone wander rectangle, sorted by z then x", "W.NoWander = {"]
    for d in nowander:
        lines.append("\t%s," % lua(d))
    lines += ["}", "", "return W", ""]
    with open(os.path.join(ROOT, "src", "server", "WorldData.luau"), "w") as f:
        f.write("\n".join(lines))

    with open(os.path.join(ROOT, "tools", "preview", "world.json"), "w") as f:
        json.dump({"terrainColors": TERRAIN_COLORS, "terrain": terrain, "templates": tdata, "place": place,
                   "plots": [{"x": p[0], "z": p[1], "yaw": p[2], "variant": p[3]} for p in PLOTS],
                   "plotProps": PLOT_PROPS, "plotColors": {k: VARIANTS[k]["accent"] for k in VARIANT_ORDER},
                   "life": LIFE, "ranch": RANCH, "water": WATER, "zones": ZONES, "layerStart": TERRAIN_V4_START, "zoneLayerStart": TERRAIN_V5_START,
                   "ambient": ambient, "signposts": signposts, "noWander": nowander}, f)
    nparts = lambda pl: len(tdata[pl[0]]["parts"])  # noqa: E731
    deco = sum(nparts(p) for p in place)
    ranch_deco = sum(nparts(p) for p in place if p[3] < ZONES[0][0] and not p[0].startswith("cloud"))
    plots_deco = sum(nparts(pl) for p in PLOTS for pl in PLOT_PROPS[p[3]])
    # functional parts built in WorldBuilder: plots (base, curbs, sign + frame + beam + 2 posts, 20 podiums + 20 pads),
    # arches, gates, walls, signpost, ambient volumes, life markers
    plot_fn = 8 * (1 + 4 + 5 + 40)
    functional = plot_fn + len(ZONES) * 17 + (len(ZONES) - 1) + 6 + len(signposts) * 17 + len(ambient) + len(LIFE)
    print("terrain ops:", len(terrain), "props:", len(place), "templates:", len(used))
    print("ranch area: props ~%d + plot props ~%d + plot functional ~%d = ~%d"
          % (ranch_deco, plots_deco, plot_fn, ranch_deco + plots_deco + plot_fn))
    for vname in VARIANT_ORDER:
        print("   plot variant %-6s %d parts" % (vname, sum(nparts(pl) for pl in PLOT_PROPS[vname])))
    for zi, (z0, z1) in enumerate(ZONES):
        zp = [p for p in place if not p[0].startswith("cloud") and (z0 <= p[3] < z1 or (zi == len(ZONES) - 1 and p[3] >= z1))]
        print("   zone %d: props %d, parts ~%d (inside the walls %d, beyond %d)" % (
            zi + 1, len(zp), sum(nparts(p) for p in zp), sum(nparts(p) for p in zp if abs(p[1]) < HALF_W),
            sum(nparts(p) for p in zp if abs(p[1]) >= HALF_W)))
    for zi, rect in enumerate(NW_RECTS):
        print("   zone %d: NoWander discs %d, free %.1f%% of the wander rectangle (4-stud grid)"
              % (zi + 1, sum(nw_zone(d) == zi for d in nowander), 100 * nw_free(nowander, rect)))
    print("life markers: %d, critters %d, most within 140 studs of one spot: %d at %s"
          % ((len(LIFE), sum(lf[5] for lf in LIFE)) + critter_density()))
    print("parts: decoration ~%d + plot decoration ~%d + functional ~%d = ~%d (budget 17000)"
          % (deco, plots_deco, functional, deco + plots_deco + functional))


if __name__ == "__main__":
    main()
