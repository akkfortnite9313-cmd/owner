#!/usr/bin/env python3
"""
Tiny ambient critters for the map (butterflies, bees, birds, chickens, ducks, fish, bunnies, fireflies, leaves,
tumbleweeds, lizards, lava bubbles, embers, penguins, snowbirds, snow puffs).

Same modelling kit as the brainrots (tools/creatures/kit.py: E ellipsoid, B box, C cylinder, W wedge; the face
looks toward -Z), but every critter is only 3-14 parts (the tumbleweed 22) and sized to be seen next to 3-6 stud
brainrots and 5 stud avatars from the default camera, also on a phone: a chicken is ~2.4 studs tall, a duck ~3 long,
a penguin ~2.5 tall, butterflies and bees ~1.4 across.
The client (src/client/Ambience.client.luau) builds them from the generated data and animates them at the
life markers that WorldBuilder places in workspace.Map.Life.

Writes:
  src/shared/CritterModels.luau   (used by the game)
  tools/preview/critters.json     (used by the preview renderer, tools/preview/critters.js)

Usage:  python3 tools/critters.py

Pivot (the model origin) of each critter, which is what the client moves:
  walkers (chicken, chick, bunny, lizard, penguin, snowbird): on the ground under the body, feet at y = 0
  swimmers (duck, duckling): on the water line (the pond surface is y = 0)
  everything else (flyers, fish, leaves, tumbleweed, bubbles, embers, snow puffs): the centre of the body

Part format (Luau): { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, flags, transparency, joint }
  flags: 4 = glow (fireflies pulse it), 8 = blob shadow (kept flat on the ground under the critter),
         16 = droplet (splash/pop fx, placed in world space by the client), 32 = splash disc
  joint: 0 = rigid body part, otherwise an index into Joints = { { name, px, py, pz, axis, sign } }.
         The client rotates the joint's parts around the pivot by angle * sign about the axis, so the same angle
         on WingL / WingR (sign -1 / +1) flaps both wings mirrored. SnowPuff joints are moved (not rotated).
"""
import json
import math
import os
import random
import sys
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from design_creatures import Model, fmt  # noqa: E402
from kit import mat_xyz, mm, mul  # noqa: E402  (design_creatures put tools/creatures on sys.path)

GLOW, SHADOW, DROP, DISC = 4, 8, 16, 32
WHITE = "#ffffff"
BLACK = "#1c1a24"
SHADOW_C = "#141018"


class Critter(Model):
    def __init__(self):
        super().__init__()
        self.joints = []  # [name, [px, py, pz], axis, sign]
        self.cur = 0

    def joint(self, name, pivot, axis, sign=1):
        self.joints.append([name, [float(v) for v in pivot], axis, sign])
        return len(self.joints)

    @contextmanager
    def on(self, j):
        old, self.cur = self.cur, j
        yield
        self.cur = old

    def add(self, t, s, p, c, r=(0, 0, 0), m="SmoothPlastic", paint=False, tr=0.0, lid=False, j=None, fl=0):
        super().add(t, s, p, c, r, m=m, paint=paint, tr=tr, lid=lid)
        self.parts[-1]["j"] = self.cur if j is None else j
        self.parts[-1]["fl"] = fl

    def shadow(self, w, d, x=0.0, z=0.0):
        """Soft blob shadow: a flat dark ellipse the client keeps on the ground (cheap, no shadow map)."""
        self.E((w, 0.05, d), (x, 0.03, z), SHADOW_C, tr=0.68, fl=SHADOW)

    def scaled(self, k):
        for p in self.parts:
            p["s"] = [max(0.05, v * k) for v in p["s"]]
            p["p"] = [v * k for v in p["p"]]
        for jt in self.joints:
            jt[1] = [v * k for v in jt[1]]
        return self

    def export(self):
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for p in self.parts:
            if p["fl"] & (SHADOW | DROP | DISC):
                continue
            R = mat_xyz(*(math.radians(a) for a in p["r"]))
            hx, hy, hz = (v / 2 for v in p["s"])
            for cx in (-hx, hx):
                for cy in (-hy, hy):
                    for cz in (-hz, hz):
                        v = mul(R, (cx, cy, cz))
                        for i in range(3):
                            lo[i] = min(lo[i], p["p"][i] + v[i])
                            hi[i] = max(hi[i], p["p"][i] + v[i])
        return {
            "size": [round(hi[i] - lo[i], 3) for i in range(3)],
            "joints": self.joints,
            "parts": [dict(q) for q in self.parts],
        }


def front(center, radii, x, y):
    return Model.front(center, radii, x, y)


# ------------------------------------------------------------------------------------------------ flyers
def butterfly(wing, wing2, spot, body="#3a2a55"):
    m = Critter()
    m.E((0.09, 0.09, 0.34), (0, 0, 0.03), body)
    m.E(0.13, (0, 0.015, -0.17), body)
    m.seg((0.03, 0.05, -0.2), (0.1, 0.17, -0.33), 0.05, body)
    m.seg((-0.03, 0.05, -0.2), (-0.1, 0.17, -0.33), 0.05, body)
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.04, 0, 0), "Z", sd)
        with m.on(j):
            m.E((0.42, 0.05, 0.34), (sd * 0.24, 0, -0.08), wing, r=(0, -sd * 18, 0))
            m.E((0.3, 0.05, 0.26), (sd * 0.17, -0.004, 0.13), wing2, r=(0, sd * 24, 0))
            m.E((0.13, 0.06, 0.11), (sd * 0.3, 0.012, -0.1), spot)
    return m.scaled(1.42)  # ~1.4 studs across


def bee():
    YEL, BLK = "#ffd23f", "#2a2230"
    m = Critter()
    c, rad = (0, 0, 0), (0.42, 0.38, 0.5)
    m.E(rad, c, YEL)
    for z in (0.05, 0.16):
        k = math.sqrt(max(0.05, 1 - (z / 0.25) ** 2))
        m.E((0.42 * k + 0.03, 0.38 * k + 0.03, 0.07), (0, 0, z), BLK)
    for sd in (-1, 1):
        m.E((0.08, 0.1, 0.05), (sd * 0.09, 0.05, front(c, rad, sd * 0.09, 0.05) - 0.005), BLK)
        m.seg((sd * 0.05, 0.15, -0.15), (sd * 0.11, 0.29, -0.25), 0.05, BLK)
    m.E((0.07, 0.07, 0.13), (0, -0.02, 0.29), BLK)
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.06, 0.17, 0.0), "Z", sd)
        with m.on(j):
            m.E((0.32, 0.05, 0.2), (sd * 0.2, 0.24, 0.03), "#eaf7ff", r=(0, 0, sd * 22), tr=0.3)
    return m.scaled(1.95)  # ~1.4 studs across the wings


def bird(body, belly, wing, beak="#ffb22e"):
    m = Critter()
    m.E((0.55, 0.5, 0.85), (0, 0, 0.05), body)
    m.E((0.42, 0.36, 0.62), (0, -0.1, -0.03), belly)
    m.E(0.46, (0, 0.17, -0.38), body)
    m.E((0.13, 0.1, 0.24), (0, 0.13, -0.66), beak)
    for sd in (-1, 1):
        m.E(0.09, (sd * 0.17, 0.23, -0.52), BLACK)
    m.E((0.42, 0.06, 0.44), (0, 0.06, 0.58), wing, r=(-12, 0, 0))
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.2, 0.08, -0.02), "Z", sd)
        with m.on(j):
            m.E((0.95, 0.07, 0.44), (sd * 0.62, 0.08, 0.0), wing, r=(0, sd * 8, 0))
    return m.scaled(1.25)


def firefly():
    m = Critter()
    m.E((0.12, 0.12, 0.2), (0, 0, -0.02), "#3b3050")
    m.E(0.11, (0, 0.01, -0.15), "#2a2238")
    m.E((0.24, 0.24, 0.26), (0, -0.02, 0.14), "#d9ff3a", m="Neon", fl=GLOW)
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.04, 0.06, -0.02), "Z", sd)
        with m.on(j):
            m.E((0.2, 0.05, 0.13), (sd * 0.13, 0.08, -0.02), "#eef8ff", tr=0.4)
    return m.scaled(1.3)


# ------------------------------------------------------------------------------------------------ farm
def chicken():
    W, RED, OR = "#fffaf0", "#ff3b3b", "#ffa62b"
    m = Critter()
    m.E((0.95, 0.85, 1.1), (0, 0.78, 0.05), W)
    hc, hr = (0, 1.32, -0.36), (0.62, 0.62, 0.62)
    m.E(hr, hc, W)
    m.E((0.16, 0.32, 0.38), (0, 1.66, -0.34), RED)
    m.E((0.2, 0.14, 0.26), (0, 1.27, -0.7), OR)
    for sd in (-1, 1):
        m.E((0.1, 0.13, 0.06), (sd * 0.19, 1.4, front(hc, hr, sd * 0.19, 0.08) + 0.01), BLACK)
    m.E((0.5, 0.62, 0.3), (0, 1.12, 0.58), W, r=(-25, 0, 0))
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.44, 1.0, 0.05), "Z", sd)
        with m.on(j):
            m.E((0.16, 0.5, 0.72), (sd * 0.47, 0.8, 0.1), "#f3e7d3", r=(10, 0, 0))
    for sd, name in ((-1, "LegL"), (1, "LegR")):
        j = m.joint(name, (sd * 0.22, 0.42, 0.05), "X", 1)
        with m.on(j):
            m.seg((sd * 0.22, 0.42, 0.05), (sd * 0.22, 0.06, 0.03), 0.09, OR)
            m.E((0.26, 0.08, 0.34), (sd * 0.22, 0.04, -0.07), OR)
    m.shadow(1.0, 1.15, 0, 0.05)
    return m.scaled(1.32)  # ~2.4 studs tall


def chick():
    Y, OR = "#ffe14d", "#ff9f1c"
    m = Critter()
    m.E((0.6, 0.52, 0.62), (0, 0.34, 0.03), Y)
    hc, hr = (0, 0.66, -0.1), (0.44, 0.44, 0.44)
    m.E(hr, hc, Y)
    m.E((0.14, 0.09, 0.16), (0, 0.63, -0.36), OR)
    for sd in (-1, 1):
        m.E((0.07, 0.09, 0.05), (sd * 0.11, 0.72, front(hc, hr, sd * 0.11, 0.06) + 0.005), BLACK)
    m.E((0.07, 0.2, 0.07), (0, 0.92, -0.1), Y, r=(-15, 0, 20))
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.27, 0.45, 0.03), "Z", sd)
        with m.on(j):
            m.E((0.08, 0.24, 0.32), (sd * 0.29, 0.34, 0.05), "#ffd21f")
    for sd, name in ((-1, "LegL"), (1, "LegR")):
        j = m.joint(name, (sd * 0.12, 0.12, 0.0), "X", 1)
        with m.on(j):
            m.E((0.14, 0.06, 0.2), (sd * 0.12, 0.03, -0.05), OR)
    m.shadow(0.62, 0.66, 0, 0.02)
    return m.scaled(1.16)  # ~1.2 studs tall


def duck():
    m = Critter()
    m.E((0.85, 0.6, 1.25), (0, 0.12, 0.05), "#e2d6c2")
    m.E((0.7, 0.56, 0.52), (0, 0.22, -0.4), "#8a4b2e")
    hc, hr = (0, 0.7, -0.52), (0.52, 0.52, 0.52)
    m.E(hr, hc, "#2fae62")
    m.E((0.44, 0.08, 0.44), (0, 0.47, -0.5), WHITE)
    m.E((0.28, 0.1, 0.36), (0, 0.63, -0.86), "#ffc42e")
    for sd in (-1, 1):
        m.E((0.08, 0.1, 0.06), (sd * 0.17, 0.78, front(hc, hr, sd * 0.17, 0.08) + 0.01), BLACK)
    m.E((0.3, 0.12, 0.38), (0, 0.32, 0.66), "#3a3a48", r=(-30, 0, 0))
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.38, 0.36, 0.05), "Z", sd)
        with m.on(j):
            m.E((0.14, 0.34, 0.8), (sd * 0.4, 0.24, 0.12), "#a08566")
    return m.scaled(1.58)  # ~3 studs long


def duckling():
    Y = "#ffe14d"
    m = Critter()
    m.E((0.42, 0.34, 0.55), (0, 0.08, 0.03), Y)
    hc, hr = (0, 0.36, -0.2), (0.33, 0.33, 0.33)
    m.E(hr, hc, Y)
    m.E((0.16, 0.06, 0.18), (0, 0.33, -0.41), "#ff9f1c")
    for sd in (-1, 1):
        m.E((0.06, 0.07, 0.05), (sd * 0.09, 0.41, front(hc, hr, sd * 0.09, 0.05) + 0.005), BLACK)
        j = m.joint("WingL" if sd < 0 else "WingR", (sd * 0.19, 0.18, 0.05), "Z", sd)
        with m.on(j):
            m.E((0.07, 0.17, 0.3), (sd * 0.2, 0.1, 0.06), "#ffd21f")
    m.E((0.14, 0.1, 0.16), (0, 0.18, 0.3), Y, r=(-30, 0, 0))
    return m.scaled(1.57)  # ~1.4 studs long


def fish(body, belly, fin):
    m = Critter()
    c, rad = (0, 0, 0), (0.38, 0.5, 1.0)
    m.E(rad, c, body)
    m.E((0.3, 0.3, 0.7), (0, -0.1, -0.05), belly)
    m.E((0.06, 0.32, 0.45), (0, 0.26, 0.05), fin, r=(10, 0, 0))
    j = m.joint("Tail", (0, 0, 0.42), "Y", 1)
    with m.on(j):
        m.E((0.06, 0.52, 0.42), (0, 0, 0.66), fin)
    for sd in (-1, 1):
        m.E((0.2, 0.05, 0.17), (sd * 0.2, -0.09, -0.12), fin, r=(0, 0, sd * 25))
        m.E(0.15, (sd * 0.15, 0.07, -0.3), WHITE)
        m.E(0.08, (sd * 0.2, 0.07, -0.33), BLACK)
    # splash fx: hidden inside the body until the client throws them out
    m.E((0.3, 0.05, 0.3), (0, 0, 0), "#eefaff", tr=0.25, fl=DISC)
    for i in range(3):
        m.E(0.13, (0, 0, -0.1 + 0.1 * i), "#d6f3ff", fl=DROP)
    return m.scaled(1.35)  # ~1.85 studs long


def bunny(fur, inner="#ffb3c8", tail=WHITE):
    m = Critter()
    m.E((0.72, 0.66, 0.86), (0, 0.38, 0.06), fur)
    hc, hr = (0, 0.78, -0.3), (0.58, 0.54, 0.56)
    m.E(hr, hc, fur)
    for sd, name in ((-1, "EarL"), (1, "EarR")):
        j = m.joint(name, (sd * 0.12, 1.0, -0.26), "X", 1)
        with m.on(j):
            m.E((0.17, 0.6, 0.1), (sd * 0.13, 1.28, -0.24), fur, r=(0, 0, -sd * 8))
            m.E((0.09, 0.42, 0.05), (sd * 0.13, 1.27, -0.295), inner, r=(0, 0, -sd * 8))
    for sd in (-1, 1):
        m.E((0.09, 0.12, 0.06), (sd * 0.15, 0.84, front(hc, hr, sd * 0.15, 0.06) + 0.01), BLACK)
        m.E((0.2, 0.12, 0.42), (sd * 0.22, 0.06, 0.1), fur)
    m.E((0.1, 0.07, 0.06), (0, 0.74, front(hc, hr, 0, -0.04) + 0.005), inner)
    m.E(0.26, (0, 0.42, 0.5), tail)
    m.shadow(0.8, 0.95, 0, 0.05)
    return m.scaled(1.26)  # ~2 studs tall (ears up)


# ------------------------------------------------------------------------------------------------ leaves
def leaf(blade, rib, stem="#7a5230"):
    m = Critter()
    m.E((0.5, 0.05, 0.32), (0, 0, 0), blade)
    m.B((0.44, 0.06, 0.05), (0, 0.004, 0), rib)
    m.C(0.14, 0.05, (0.3, 0, 0), stem, axis="x")
    return m.scaled(1.15)


def blossom():
    m = Critter()
    for i in range(5):
        a = i * math.tau / 5
        m.E((0.22, 0.05, 0.15), (math.cos(a) * 0.12, 0, math.sin(a) * 0.12), "#ffb8d9", r=(0, -math.degrees(a), 0))
    m.E((0.1, 0.07, 0.1), (0, 0.012, 0), "#ffe066")
    return m.scaled(1.2)


# ------------------------------------------------------------------------------------------------ desert
def tumbleweed():
    """A tangled ball of dry twigs, all opaque, about 2.6 studs across: three crossed loops (5 slim twig segments
    each, tilted against each other and bent out of their plane, each segment a stretched ellipsoid so the corners
    blend like bent twigs), 5 stick chords through the inside and a small dense heart, in two browns, plus a blob
    shadow that stays on the ground while it bounces."""
    DARK, LIGHT = "#96693c", "#be8c50"  # (150,105,60) / (190,140,80)
    m = Critter()
    R, SEG = 1.3, 5  # loop radius (segment centre line) and segments per loop
    rnd = random.Random(5)
    for k, (tilt, spin, col) in enumerate(((12, 0, DARK), (78, 40, LIGHT), (48, 125, LIGHT))):
        # loop k lies roughly in its local XY plane, turned about X by tilt and then about Y by spin
        Rt = mm(mat_xyz(0, math.radians(spin), 0), mat_xyz(math.radians(tilt), 0, 0))
        pts = []
        for i in range(SEG):
            a = (i + 0.3 * k) * math.tau / SEG
            r = R * rnd.uniform(0.9, 1.0)
            w = (0.3 if i % 2 else -0.3) * rnd.uniform(0.6, 1.0)  # bend out of the plane: a loop, not a frame
            q = (r * math.cos(a), r * math.sin(a), w)
            n = math.sqrt(sum(v * v for v in q))
            pts.append(mul(Rt, [v / n * r for v in q]))  # keep it on the ball
        for i in range(SEG):
            p0, p1 = pts[i], pts[(i + 1) % SEG]
            # overshoot both ends a little so neighbouring segments overlap into one bent twig
            p0e = [p0[j] + (p0[j] - p1[j]) * 0.1 for j in range(3)]
            p1e = [p1[j] + (p1[j] - p0[j]) * 0.1 for j in range(3)]
            m.seg(p0e, p1e, 0.14, col, kind="E", m="Wood")

    def on_ball(r):
        while True:
            v = [rnd.uniform(-1, 1) for _ in range(3)]
            n = math.sqrt(sum(a * a for a in v))
            if 0.3 < n <= 1:
                return [a / n * r for a in v]
    for i in range(5):  # twig chords ending on the loops' sphere, so the ball keeps its round outline
        while True:
            a, b = on_ball(R * 0.95), on_ball(R * 0.95)
            if 1.4 < math.dist(a, b) < 2.1:
                break
        m.seg(a, b, 0.11, (DARK, LIGHT)[i % 2], kind="E", m="Wood")
    m.E((1.1, 1.0, 1.05), (0.05, -0.03, 0.04), DARK, m="Wood")  # the dense heart of the tangle
    m.shadow(2.1, 2.1)
    return m


def lizard(skin, spot, belly):
    m = Critter()
    m.E((0.36, 0.22, 0.7), (0, 0.16, 0.05), skin)
    m.E((0.3, 0.2, 0.34), (0, 0.2, -0.4), skin)
    for sd in (-1, 1):
        m.E(0.14, (sd * 0.11, 0.3, -0.42), WHITE)
        m.E(0.08, (sd * 0.14, 0.31, -0.47), BLACK)
    j = m.joint("Tail", (0, 0.14, 0.36), "Y", 1)
    with m.on(j):
        m.seg((0, 0.14, 0.36), (0, 0.08, 1.0), 0.15, skin, kind="E")
    for sd in (-1, 1):
        for zz, yaw in ((-0.18, 30), (0.26, -30)):
            m.E((0.24, 0.07, 0.1), (sd * 0.22, 0.05, zz), belly, r=(0, sd * yaw, 0))
    m.E((0.13, 0.05, 0.13), (0, 0.27, -0.04), spot)
    m.E((0.11, 0.05, 0.11), (0, 0.25, 0.17), spot)
    m.shadow(0.5, 1.0, 0, 0.1)
    return m.scaled(1.87)  # ~3 studs long


# ------------------------------------------------------------------------------------------------ volcano
def lava_bubble():
    m = Critter()
    m.E(0.95, (0, 0, 0), "#ff6a1a", m="Neon")
    m.E((0.3, 0.16, 0.22), (-0.14, 0.36, -0.12), "#fff1a8", m="Neon", tr=0.15)
    for i in range(3):
        m.E(0.2, (0, 0, 0), "#ffb02e", m="Neon", fl=DROP)
    return m


def ember():
    m = Critter()
    m.E(0.22, (0, 0, 0), "#ffe14d", m="Neon", fl=GLOW)
    m.E(0.36, (0, 0, 0), "#ff5a1f", m="Neon", tr=0.45, fl=GLOW)
    m.B((0.1, 0.1, 0.1), (0.13, 0.1, 0), "#fff3b0", m="Neon", fl=GLOW)
    return m


# ------------------------------------------------------------------------------------------------ snow
def penguin():
    NAVY, OR = "#283453", "#ff9f1c"
    m = Critter()
    bc, br = (0, 0.66, 0.02), (0.92, 1.2, 0.86)
    m.E(br, bc, NAVY)
    m.E((0.72, 0.96, 0.5), (0, 0.6, -0.2), WHITE)
    for sd in (-1, 1):
        z = front(bc, br, sd * 0.15, 0.32) - 0.02
        m.E((0.14, 0.18, 0.08), (sd * 0.15, 0.98, z), BLACK)
        m.E(0.06, (sd * 0.13, 1.02, z - 0.04), WHITE, m="Neon")
    m.E((0.2, 0.1, 0.22), (0, 0.87, front(bc, br, 0, 0.21) - 0.06), OR)
    m.E((0.98, 0.2, 0.93), (0, 0.7, 0.02), "#ff3b5c")
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.42, 0.86, 0.02), "Z", sd)
        with m.on(j):
            m.E((0.14, 0.6, 0.32), (sd * 0.49, 0.58, 0.04), NAVY, r=(0, 0, sd * 12))
    for sd in (-1, 1):
        m.E((0.26, 0.08, 0.36), (sd * 0.18, 0.04, -0.1), OR)
    m.shadow(0.95, 0.95, 0, 0)
    return m.scaled(1.98)  # ~2.5 studs tall


def snowbird(body, breast, cap, wing, beak="#2a2230"):
    m = Critter()
    m.E((0.5, 0.46, 0.6), (0, 0.3, 0.03), body)
    m.E((0.38, 0.34, 0.3), (0, 0.27, -0.15), breast)
    hc, hr = (0, 0.55, -0.14), (0.36, 0.36, 0.36)
    m.E(hr, hc, body)
    m.E((0.37, 0.2, 0.37), (0, 0.66, -0.13), cap)
    m.E((0.08, 0.06, 0.13), (0, 0.53, -0.35), beak)
    for sd in (-1, 1):
        m.E(0.065, (sd * 0.1, 0.59, front(hc, hr, sd * 0.1, 0.04) + 0.005), BLACK)
    for sd, name in ((-1, "WingL"), (1, "WingR")):
        j = m.joint(name, (sd * 0.22, 0.38, 0.05), "Z", sd)
        with m.on(j):
            m.E((0.08, 0.26, 0.4), (sd * 0.25, 0.3, 0.08), wing)
    m.E((0.16, 0.05, 0.34), (0, 0.32, 0.42), wing, r=(-20, 0, 0))
    m.shadow(0.5, 0.6, 0, 0.03)
    return m.scaled(1.88)  # ~1.3 studs tall


def snow_puff():
    m = Critter()
    balls = [(0.55, (0, 0, 0), "#f6fbff"), (0.42, (0.26, 0.08, 0.1), "#eaf4ff"),
             (0.38, (-0.21, 0.1, -0.12), "#f6fbff"), (0.32, (0.05, 0.22, -0.22), "#e2efff")]
    for i, (d, p, col) in enumerate(balls):
        j = m.joint("Puff%d" % (i + 1), p, "Y", 1)
        with m.on(j):
            m.E(d, p, col)
    return m


# ------------------------------------------------------------------------------------------------ catalogue
def designs():
    return {
        "ButterflyPink": butterfly("#ff5fb4", "#ff9ad0", "#fff35c"),
        "ButterflyBlue": butterfly("#3fb6ff", "#8ad8ff", "#ffffff"),
        "ButterflyLemon": butterfly("#ffd23f", "#ffa62b", "#ff5f5f"),
        "Bee": bee(),
        "BirdBlue": bird("#3d8bff", "#cfe6ff", "#2a64d6"),
        "BirdRed": bird("#ff4d4d", "#ffd0c4", "#d63131"),
        "BirdYellow": bird("#ffd23f", "#fff3c4", "#f0a020", beak="#ff7a1a"),
        "Chicken": chicken(),
        "Chick": chick(),
        "Duck": duck(),
        "Duckling": duckling(),
        "FishKoi": fish("#ff7b2e", "#fff1e0", "#ff5a1f"),
        "FishBlue": fish("#2fc3ff", "#e6fbff", "#1a8fe0"),
        "BunnyWhite": bunny("#fdf8f4"),
        "BunnyBrown": bunny("#c98b55", tail="#fff4e8"),
        "Firefly": firefly(),
        "LeafGreen": leaf("#5ccf3a", "#3c9a28"),
        "LeafOrange": leaf("#ff9a1f", "#d9661a"),
        "Blossom": blossom(),
        "Tumbleweed": tumbleweed(),
        "LizardGreen": lizard("#4fd65a", "#ffe14d", "#3bb047"),
        "LizardSand": lizard("#f2a541", "#3fd0c9", "#d98a2b"),
        "LavaBubble": lava_bubble(),
        "Ember": ember(),
        "Penguin": penguin(),
        "Snowbird": snowbird("#f1f5ff", "#ffd84a", "#3d8bff", "#3d8bff"),
        "Robin": snowbird("#a8764e", "#ff6a3a", "#7a4f33", "#7a4f33", beak="#ffb22e"),
        "SnowPuff": snow_puff(),
    }


# Life marker Kind (contract C2) -> model names. The client gives critter i of a marker the model
# KINDS[kind][(i - 1) % #list + 1]: the first Chicken is a hen with chicks behind, the first Duck the mother.
KINDS = {
    "Butterflies": ["ButterflyPink", "ButterflyBlue", "ButterflyLemon"],
    "Bees": ["Bee"],
    "Birds": ["BirdBlue", "BirdRed", "BirdYellow"],
    "Chickens": ["Chicken", "Chick", "Chick"],
    "Ducks": ["Duck", "Duckling", "Duckling"],
    "Fish": ["FishKoi", "FishBlue"],
    "Bunnies": ["BunnyWhite", "BunnyBrown"],
    "Fireflies": ["Firefly"],
    "Leaves": ["LeafGreen", "LeafOrange", "Blossom"],
    "Tumbleweed": ["Tumbleweed"],
    "Lizards": ["LizardGreen", "LizardSand"],
    "LavaBubbles": ["LavaBubble"],
    "Embers": ["Ember"],
    "Penguins": ["Penguin"],
    "Snowbirds": ["Snowbird", "Robin"],
    "SnowPuffs": ["SnowPuff"],
}


def write_luau(models):
    lines = [
        "-- AUTO-GENERATED by tools/critters.py. Do not edit by hand.",
        "-- Ambient critters for src/client/Ambience.client.luau (client only, never replicated).",
        "-- Each part: { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, flags, transparency, joint }",
        "-- kind: E ellipsoid, B box, C cylinder, W wedge. flags: 4 glow, 8 blob shadow, 16 droplet fx, 32 splash disc.",
        "-- joint: 0 = rigid, else index into Joints { name, px, py, pz, axis, sign } (rotate parts around the pivot).",
        "-- Positions are relative to the critter pivot (walkers: feet at y = 0; swimmers: water line; others: body centre).",
        "return {",
        "\tKinds = {",
    ]
    for k, names in KINDS.items():
        lines.append('\t\t%s = { %s },' % (k, ", ".join('"%s"' % n for n in names)))
    lines.append("\t},")
    lines.append("\tModels = {")
    for name, d in models.items():
        lines.append('\t\t["%s"] = {' % name)
        lines.append("\t\t\tSize = { %s }," % ", ".join(fmt(v) for v in d["size"]))
        js = ", ".join('{ "%s", %s, %s, %s, "%s", %d }' % (jt[0], fmt(jt[1][0]), fmt(jt[1][1]), fmt(jt[1][2]), jt[2], jt[3])
                       for jt in d["joints"])
        lines.append("\t\t\tJoints = { %s }," % js)
        lines.append("\t\t\tParts = {")
        for p in d["parts"]:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t\t\t{ "%s", %s, "%s", %d, %s, %d },' % (p["t"], ", ".join(vals), p["m"], p["fl"], fmt(p["tr"]), p["j"]))
        lines.append("\t\t\t},")
        lines.append("\t\t},")
    lines.append("\t},")
    lines.append("}")
    with open(os.path.join(ROOT, "src", "shared", "CritterModels.luau"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    models = {name: m.export() for name, m in designs().items()}
    for k, names in KINDS.items():
        for n in names:
            assert n in models, "%s lists unknown model %s" % (k, n)
    write_luau(models)
    out = {"kinds": KINDS, "models": {}}
    for name, d in models.items():
        out["models"][name] = {
            "size": d["size"],
            "joints": [{"name": j[0], "p": j[1], "axis": j[2], "sign": j[3]} for j in d["joints"]],
            "parts": [{"t": p["t"], "s": p["s"], "p": p["p"], "r": p["r"], "c": p["c"], "m": p["m"], "tr": p["tr"],
                       "j": p["j"], "fl": p["fl"]} for p in d["parts"]],
        }
    with open(os.path.join(ROOT, "tools", "preview", "critters.json"), "w") as f:
        json.dump(out, f)
    total = 0
    for name, d in models.items():
        n = len(d["parts"])
        total += n
        cap = 22 if name == "Tumbleweed" else 14
        assert 3 <= n <= cap, "%s has %d parts (3-%d allowed)" % (name, n, cap)
        print("%-15s parts=%2d size=%s joints=%s" % (name, n, [round(v, 2) for v in d["size"]],
                                                     ",".join(j[0] for j in d["joints"]) or "-"))
    print("models:", len(models), "total parts:", total)


if __name__ == "__main__":
    main()
