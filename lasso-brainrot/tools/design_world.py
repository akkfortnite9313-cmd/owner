#!/usr/bin/env python3
"""
Designs the map decoration and writes:
  src/server/WorldData.luau  (used by the game: terrain, prop templates, placements)
  tools/preview/world.json   (same data for the preview renderer)

Functional pieces (plots, pads, gates, signs with text) are built in WorldBuilder.luau.
Run:  python3 tools/design_world.py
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
ZONES = [(10, 190), (190, 370), (370, 550)]
PLOT_X = (-90, -30, 30, 90)
PLOT_Z = (-40, -110)
PLOT = 50

TERRAIN_COLORS = {
    "Grass": "#6fc94c", "LeafyGrass": "#5fb847", "Ground": "#b48a5a", "Sand": "#efd59a", "Sandstone": "#d9a46b",
    "Basalt": "#3b3343", "CrackedLava": "#ff7a1a", "Rock": "#8d8f98", "Mud": "#7a5a3a", "Water": "#4aa8ff",
    "Slate": "#5d6470", "Cobblestone": "#9a9aa4",
}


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


TEMPLATES = {}
for v in range(3):
    TEMPLATES[f"oak{v}"] = t_oak(v)
    TEMPLATES[f"pine{v}"] = t_pine(v)
    TEMPLATES[f"cactus{v}"] = t_cactus(v)
for v in range(2):
    TEMPLATES[f"blossom{v}"] = t_blossom(v)
    TEMPLATES[f"palm{v}"] = t_palm(v)
    TEMPLATES[f"deadtree{v}"] = t_deadtree(v)
for v in range(4):
    TEMPLATES[f"bush{v}"] = t_bush(v)
    TEMPLATES[f"flowers{v}"] = t_flowers(v)
    TEMPLATES[f"crystal{v}"] = t_crystal(v)
    TEMPLATES[f"rock{v}"] = t_rock(v)
    TEMPLATES[f"sandrock{v}"] = t_rock(v, "#d39a62")
    TEMPLATES[f"darkrock{v}"] = t_rock(v, "#3a3242")
for v in range(2):
    TEMPLATES[f"mushroom{v}"] = t_mushroom(v)
TEMPLATES["log0"] = t_log(0)
TEMPLATES["bones0"] = t_bones(0)
TEMPLATES["lava0"] = t_lava_pool(0)
TEMPLATES["lamp0"] = t_lamp(0)
TEMPLATES["fence0"] = t_fence(0)
TEMPLATES["barn0"] = t_barn(0)


# ---------------------------------------------------------------- layout
terrain = []      # ["block", cx, cy, cz, sx, sy, sz, mat] | ["ball", cx, cy, cz, r, mat] | ["cyl", cx, cy, cz, h, r, mat]
place = []        # [template, x, y, z, yaw, scale]
rnd = random.Random(2024)


def block(cx, cy, cz, sx, sy, sz, mat):
    terrain.append(["block", cx, cy, cz, sx, sy, sz, mat])


def ball(cx, cy, cz, r, mat):
    terrain.append(["ball", cx, cy, cz, r, mat])


def cyl(cx, cy, cz, h, r, mat):
    terrain.append(["cyl", cx, cy, cz, h, r, mat])


def put(t, x, z, yaw=None, scale=1.0, y=0.0):
    place.append([t, x, y, z, rnd.uniform(0, 360) if yaw is None else yaw, scale])


def free_near_plot(x, z, pad=4):
    for px in PLOT_X:
        for pz in PLOT_Z:
            if abs(x - px) < PLOT / 2 + pad and abs(z - pz) < PLOT / 2 + pad:
                return False
    return True


# ground: playable floor top at y = 0
W_OUT = 320
block(0, -6, (BASE_Z[0] + BASE_Z[1]) / 2 - 60, W_OUT * 2, 12, (BASE_Z[1] - BASE_Z[0]) + 120, "Grass")
zone_mats = ["Grass", "Sand", "Basalt"]
for i, (z0, z1) in enumerate(ZONES):
    block(0, -6, (z0 + z1) / 2, W_OUT * 2, 12, z1 - z0, zone_mats[i])
block(0, -6, ZONES[-1][1] + 120, W_OUT * 2, 12, 240, "Basalt")

# paths (dirt) - 8 wide, aligned to the 4-stud voxel grid
block(0, -2, (BASE_Z[0] + ZONES[0][1]) / 2, 8, 4, ZONES[0][1] - BASE_Z[0], "Ground")
block(0, -2, (ZONES[1][0] + ZONES[1][1]) / 2, 8, 4, ZONES[1][1] - ZONES[1][0], "Sandstone")
block(0, -2, (ZONES[2][0] + ZONES[2][1]) / 2, 8, 4, ZONES[2][1] - ZONES[2][0], "Slate")
block(0, -2, -75, 232, 4, 8, "Ground")
block(0, -2, -8, 232, 4, 8, "Ground")

# volcano zone: lava cracks in the ground
for _ in range(14):
    x = rnd.choice([-1, 1]) * rnd.uniform(30, 112)
    z = rnd.uniform(ZONES[2][0] + 10, ZONES[2][1] - 10)
    block(round(x / 4) * 4, -2, round(z / 4) * 4, rnd.choice([8, 12, 16]), 4, rnd.choice([4, 8]), "CrackedLava")

# rolling hills outside the walls
for side in (-1, 1):
    z = BASE_Z[0] - 40
    while z < ZONES[-1][1] + 60:
        zi = 0 if z < ZONES[0][1] else (1 if z < ZONES[1][1] else 2)
        mat = ["Grass", "Sand", "Basalt"][zi]
        r = rnd.uniform(26, 44)
        ball(side * rnd.uniform(150, 175), rnd.uniform(-18, -6), z, r, mat)
        if zi == 1 and rnd.random() < 0.5:
            ball(side * rnd.uniform(140, 160), rnd.uniform(-10, -4), z + 15, rnd.uniform(14, 20), "Sandstone")
        z += rnd.uniform(24, 34)
for x in range(-200, 201, 40):  # behind the ranches
    ball(x + rnd.uniform(-8, 8), rnd.uniform(-20, -10), BASE_Z[0] - 55, rnd.uniform(30, 42), "Grass")

# stepped pyramid in the desert (outside the wall)
for i in range(7):
    s = 44 - i * 6
    block(-158, 2 + i * 4, 290, s, 4, s, "Sandstone")

# volcano behind the last zone
for i in range(9):
    cyl(0, i * 9 + 4.5, 650, 9, 95 - i * 9.5, "Basalt")
cyl(0, 85, 650, 6, 16, "CrackedLava")
for i in range(6):
    a = i * math.tau / 6
    ball(math.cos(a) * 60, 10, 650 + math.sin(a) * 40, 22, "Basalt")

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

# lamps along the zone paths
for z in range(ZONES[0][0] + 20, ZONES[-1][1], 40):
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


def main():
    tdata = {k: v.to_json() for k, v in TEMPLATES.items()}
    # props keep their own origin at the ground: undo the recentring done by to_json
    for k, v in TEMPLATES.items():
        d = tdata[k]
        d["parts"] = [dict(p) for p in v.parts]
        d["size"] = None

    lines = ["-- AUTO-GENERATED by tools/design_world.py. Do not edit by hand.",
             "-- Terrain ops, decoration prop templates (same part format as CreatureModels) and placements.",
             "local W = {}", "", "W.TerrainColors = {"]
    for k, v in TERRAIN_COLORS.items():
        lines.append('\t%s = "%s",' % (k, v))
    lines += ["}", "", "W.Terrain = {"]
    for op in terrain:
        lines.append("\t{ %s }," % ", ".join('"%s"' % v if isinstance(v, str) else fmt(v) for v in op))
    lines += ["}", "", "W.Templates = {"]
    for k, d in tdata.items():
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
    lines += ["}", "", "return W", ""]
    with open(os.path.join(ROOT, "src", "server", "WorldData.luau"), "w") as f:
        f.write("\n".join(lines))

    with open(os.path.join(ROOT, "tools", "preview", "world.json"), "w") as f:
        json.dump({"terrainColors": TERRAIN_COLORS, "terrain": terrain, "templates": tdata, "place": place,
                   "plotProps": plot_props, "plots": [[x, z] for z in PLOT_Z for x in PLOT_X], "zones": ZONES}, f)
    n = sum(len(tdata[p[0]]["parts"]) for p in place) + 8 * sum(len(tdata[p[0]]["parts"]) for p in plot_props)
    print("terrain ops:", len(terrain), "props:", len(place), "plot props:", len(plot_props), "parts total ~", n)


if __name__ == "__main__":
    main()
