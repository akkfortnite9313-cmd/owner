#!/usr/bin/env python3
"""
Designs every brainrot out of primitives and writes:
  src/shared/CreatureModels.luau  (used by the game)
  tools/preview/models.json       (used by the preview renderer, same data)

Primitives (all face -Z, feet on y=0, studs at scale 1):
  E  ellipsoid (Part + SpecialMesh Sphere)
  B  box
  C  cylinder (Roblox: axis along X before rotation)
  W  wedge   (Roblox WedgePart)
Rotation is degrees, applied like CFrame.Angles(rx, ry, rz).

Run:  python3 tools/design_creatures.py
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WHITE = "#ffffff"
BLACK = "#16161c"
MOUTH = "#4a1c26"
TONGUE = "#ff6f8e"
BLUSH = "#ff8fb3"
GOLD = "#ffcc33"


def hex2rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


class Model:
    def __init__(self):
        self.parts = []
        self.fx = []

    def add(self, t, s, p, c, r=(0, 0, 0), m="SmoothPlastic", paint=False, tr=0.0):
        s = [max(0.05, float(v)) for v in s]
        self.parts.append({
            "t": t, "s": s, "p": [float(v) for v in p], "r": [float(v) for v in r],
            "c": hex2rgb(c), "m": m, "paint": bool(paint), "tr": float(tr),
        })

    # --- primitives ---
    def E(self, s, p, c, r=(0, 0, 0), **kw):
        if isinstance(s, (int, float)):
            s = (s, s, s)
        self.add("E", s, p, c, r, **kw)

    def B(self, s, p, c, r=(0, 0, 0), **kw):
        self.add("B", s, p, c, r, **kw)

    def W(self, s, p, c, r=(0, 0, 0), **kw):
        self.add("W", s, p, c, r, **kw)

    def C(self, length, d, p, c, axis="y", r=None, **kw):
        base = {"x": (0, 0, 0), "y": (0, 0, 90), "z": (0, 90, 0)}[axis]
        self.add("C", (length, d, d), p, c, r if r is not None else base, **kw)

    # --- cute face kit (faces -Z) ---
    def eye(self, x, y, z, size, iris="#3b2a1a", look=(0, 0), lid=None, lash=False):
        s = size
        self.E((s * 0.9, s, s * 0.55), (x, y, z), WHITE)
        ix, iy = x + look[0] * s * 0.12, y + look[1] * s * 0.12 - s * 0.05
        self.E((s * 0.62, s * 0.68, s * 0.3), (ix, iy, z - s * 0.17), iris)
        self.E((s * 0.36, s * 0.4, s * 0.2), (ix, iy, z - s * 0.25), BLACK)
        self.E(s * 0.17, (ix + s * 0.13, iy + s * 0.16, z - s * 0.32), WHITE, m="Neon")
        self.E(s * 0.08, (ix - s * 0.11, iy - s * 0.13, z - s * 0.31), WHITE, m="Neon")
        if lid:
            self.E((s * 0.98, s * 0.56, s * 0.62), (x, y + s * 0.3, z - 0.01), lid, paint=True)
        if lash:
            for i in (-1, 0, 1):
                self.B((0.06, s * 0.28, 0.06), (x + i * s * 0.22 + (s * 0.25 if x > 0 else -s * 0.25) * 0.5,
                                               y + s * 0.55, z - s * 0.1), BLACK, (0, 0, -i * 25))

    def eyes(self, y, z, spread, size, **kw):
        for sd in (-1, 1):
            self.eye(sd * spread, y, z, size, **kw)

    def brows(self, y, z, spread, w, angle, color=BLACK):
        for sd in (-1, 1):
            self.B((w, w * 0.22, 0.12), (sd * spread, y, z), color, (0, 0, -sd * angle))

    def blush(self, y, z, spread, d, yaw=22):
        for sd in (-1, 1):
            self.C(0.06, d, (sd * spread, y, z), BLUSH, r=(0, 90 - sd * yaw, 0), tr=0.25)

    def smile(self, x, y, z, w, color=MOUTH):
        n = 5
        for i in range(n):
            t = (i - (n - 1) / 2) / ((n - 1) / 2)  # -1..1
            px = x + t * w / 2
            py = y + (t * t) * w * 0.18
            self.B((w / 4.2, w * 0.09, 0.1), (px, py, z), color, (0, 0, t * 28))

    def open_mouth(self, x, y, z, w, tongue=True):
        self.E((w, w * 0.62, 0.3), (x, y, z), MOUTH)
        if tongue:
            self.E((w * 0.6, w * 0.32, 0.2), (x, y - w * 0.13, z - 0.06), TONGUE)

    def cat_mouth(self, x, y, z, w):
        for sd in (-1, 1):
            for i in (0, 1):
                self.B((w * 0.3, w * 0.08, 0.08), (x + sd * (w * 0.12 + i * w * 0.22), y - (0.04 if i == 0 else -0.02), z),
                       MOUTH, (0, 0, sd * (-30 if i == 0 else 30)))

    def sneaker(self, x, y, z, s, color, sole="#dfe1e8"):
        self.E((s * 1.0, s * 0.34, s * 1.55), (x, y + s * 0.15, z), sole)
        self.E((s * 0.92, s * 0.72, s * 1.4), (x, y + s * 0.4, z + s * 0.05), WHITE)
        self.E((s * 0.7, s * 0.42, s * 0.55), (x, y + s * 0.36, z - s * 0.48), color)
        for sd in (-1, 1):
            self.E((0.08, s * 0.24, s * 0.8), (x + sd * s * 0.44, y + s * 0.42, z + s * 0.12), color, (0, 0, 0))
        self.E((s * 0.62, s * 0.5, s * 0.45), (x, y + s * 0.5, z + s * 0.58), color)
        self.E((s * 0.5, s * 0.12, s * 0.5), (x, y + s * 0.74, z - s * 0.05), "#f4f4f4")

    def seg(self, p0, p1, d, c, kind="C", **kw):
        """Cylinder/ellipsoid stretched from p0 to p1 (limbs, antennae)."""
        dx, dy, dz = (p1[i] - p0[i] for i in range(3))
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        ux, uy, uz = dx / L, dy / L, dz / L
        a = math.asin(max(-1, min(1, uy)))
        b = math.atan2(-uz, ux) if abs(math.cos(a)) > 1e-6 else 0
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        r = (0, math.degrees(b), math.degrees(a))
        if kind == "C":
            self.add("C", (L, d, d), mid, c, r, **kw)
        else:
            self.add("E", (L + d * 0.3, d, d), mid, c, r, **kw)

    @staticmethod
    def front(center, radii, x, y, inset=0.0):
        """z of the front (-Z) surface of an ellipsoid at (x, y)."""
        cx, cy, cz = center
        rx, ry, rz = (v / 2 for v in radii)
        k = 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        return cz - rz * math.sqrt(max(0.0, k)) + inset

    def sym(self, fn):
        for sd in (-1, 1):
            fn(sd)

    def to_json(self):
        # bounding box (rotated boxes), recenter so root is the bbox center
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for p in self.parts:
            rx, ry, rz = (math.radians(a) for a in p["r"])
            R = mat_xyz(rx, ry, rz)
            hx, hy, hz = (v / 2 for v in p["s"])
            for cx in (-hx, hx):
                for cy in (-hy, hy):
                    for cz in (-hz, hz):
                        v = mul(R, (cx, cy, cz))
                        for i in range(3):
                            w = p["p"][i] + v[i]
                            lo[i] = min(lo[i], w)
                            hi[i] = max(hi[i], w)
        lo[1] = 0.0  # feet stand on the ground
        center = [(lo[i] + hi[i]) / 2 for i in range(3)]
        size = [max(2.5, hi[i] - lo[i]) for i in range(3)]
        parts = []
        for p in self.parts:
            q = dict(p)
            q["p"] = [p["p"][i] - center[i] for i in range(3)]
            parts.append(q)
        return {"size": size, "parts": parts, "fx": self.fx}


def mat_xyz(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return mm(mm(Rx, Ry), Rz)


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mul(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


# ---------------------------------------------------------------- accessories
def top_hat(m, x, y, z, w, tilt=(0, 0, 0)):
    m.C(0.14, w * 1.5, (x, y + 0.07, z), BLACK, r=(tilt[0], tilt[1], 90 + tilt[2]))
    m.C(w * 1.1, w * 0.95, (x, y + w * 0.6, z), BLACK, r=(tilt[0], tilt[1], 90 + tilt[2]))
    m.C(w * 0.22, w * 0.97, (x, y + w * 0.22, z), "#c8102e", r=(tilt[0], tilt[1], 90 + tilt[2]))


def sombrero(m, x, y, z, w, band="#d62828"):
    straw = "#e8c36a"
    m.C(0.16, w * 2.6, (x, y + 0.08, z), straw)
    m.C(0.12, w * 2.7, (x, y + 0.02, z), "#c9a24a")
    m.C(w * 0.7, w * 0.95, (x, y + w * 0.4, z), straw)
    m.E((w * 0.95, w * 0.6, w * 0.95), (x, y + w * 0.75, z), straw)
    m.C(w * 0.2, w * 0.98, (x, y + w * 0.2, z), band)
    for i in range(8):
        a = i * math.pi / 4
        m.E(0.16, (x + math.cos(a) * w * 1.25, y + 0.14, z + math.sin(a) * w * 1.25), "#3aa655" if i % 2 else "#ffd23f")


def propeller_beanie(m, x, y, z, w):
    m.E((w * 1.05, w * 0.7, w * 1.05), (x, y, z), "#3c78ff")
    for i, col in enumerate(("#ff4d4d", "#ffd23f")):
        m.E((w * 1.07, w * 0.12, w * 1.07), (x, y + w * (0.05 + i * 0.16), z), col)
    m.C(0.1, w * 1.1, (x, y - w * 0.12, z), "#ffd23f")
    m.C(w * 0.35, 0.12, (x, y + w * 0.45, z), "#9aa0aa")
    m.B((w * 1.4, 0.07, w * 0.28), (x, y + w * 0.62, z), "#ff4d4d", (0, 25, 0))
    m.B((w * 1.4, 0.07, w * 0.28), (x, y + w * 0.62, z), "#3cc8ff", (0, 115, 0))
    m.E(0.18, (x, y + w * 0.66, z), "#ffd23f")


def party_cone(m, x, y, z, w):
    cols = ("#ff5fa8", "#5fc8ff", "#ffe066", "#7be07b")
    for i in range(4):
        d = w * (1 - i * 0.22)
        m.C(w * 0.32, d, (x, y + w * 0.16 + i * w * 0.3, z), cols[i % 4])
    m.E(w * 0.32, (x, y + w * 1.35, z), "#ffffff")


def sunglasses(m, y, z, spread, w, lens="#121418", frame=BLACK, shape="E"):
    for sd in (-1, 1):
        m.E((w * 1.12, w * 0.8, 0.16), (sd * spread, y, z + 0.03), frame)
        m.E((w * 0.95, w * 0.66, 0.2), (sd * spread, y, z - 0.03), lens, m="Glass")
        m.E((w * 0.28, w * 0.14, 0.05), (sd * spread + w * 0.2, y + w * 0.16, z - 0.13), WHITE, (0, 0, -25), m="Neon", tr=0.25)
        m.seg((sd * (spread + w * 0.5), y + w * 0.1, z + 0.05), (sd * (spread + w * 0.62), y + w * 0.12, z + 0.9), 0.08, frame)
    m.B((spread * 2 - w * 0.9, 0.1, 0.1), (0, y + w * 0.15, z), frame)


# ---------------------------------------------------------------- creatures
def bonkus():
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
    return m


def pebble_pete():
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
    return m


def sir_quackers():
    m = Model()
    w, o, o2 = "#fbfbfb", "#ff9a1f", "#e07d10"
    m.E((3.0, 2.6, 3.4), (0, 1.75, 0.3), w, paint=True)
    m.E((2.3, 2.2, 2.2), (0, 3.55, -0.65), w, paint=True)
    m.E((1.35, 0.38, 1.15), (0, 3.18, -1.85), o)
    m.E((1.1, 0.28, 0.9), (0, 2.97, -1.72), o2)
    m.eyes(3.8, -1.58, 0.5, 0.72, iris="#1f6fe0")
    m.blush(3.3, -1.42, 0.86, 0.42)
    m.sym(lambda sd: m.E((0.5, 1.6, 2.2), (sd * 1.52, 1.85, 0.45), w, (0, 0, sd * 12), paint=True))
    m.E((1.2, 0.6, 1.0), (0, 2.45, 2.0), w, (-35, 0, 0), paint=True)
    m.sym(lambda sd: m.C(0.7, 0.22, (sd * 0.6, 0.5, 0.3), o))
    m.sym(lambda sd: m.E((0.85, 0.16, 1.05), (sd * 0.6, 0.1, 0.0), o))
    party_cone(m, 0.15, 4.55, -0.65, 0.95)
    m.sym(lambda sd: m.E((0.6, 0.42, 0.25), (sd * 0.33, 2.62, -1.38), "#e63946", (0, 0, sd * 12)))
    m.E(0.26, (0, 2.62, -1.45), "#b81d2b")
    return m


def noodle_moo():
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
    return m


def toastoad():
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
    return m


def wobble_pug():
    m = Model()
    f, mask, wr = "#e6c391", "#4a3326", "#c09a66"
    m.E((2.4, 2.0, 3.2), (0, 1.85, 0.6), f, paint=True)
    for x in (-0.7, 0.7):
        for z in (-0.4, 1.5):
            m.E((0.68, 1.3, 0.68), (x, 0.72, z), f, paint=True)
            m.E((0.72, 0.42, 0.85), (x, 0.2, z - 0.1), "#f3dcb6")
    m.E((2.7, 2.35, 2.3), (0, 3.25, -1.15), f, paint=True)
    m.E((1.8, 1.35, 0.9), (0, 2.88, -1.98), mask)
    m.sym(lambda sd: m.B((0.8, 0.08, 0.1), (sd * 0.35, 3.95, -2.2), wr, (0, 0, sd * 10)))
    m.sym(lambda sd: m.E((0.85, 1.05, 0.32), (sd * 1.3, 3.55, -1.25), mask, (0, 0, sd * 35)))
    m.eyes(3.38, -2.1, 0.65, 0.9, iris="#5a3214")
    m.E((0.6, 0.38, 0.3), (0, 3.06, -2.45), BLACK)
    m.E((0.45, 0.6, 0.15), (0.12, 2.45, -2.38), TONGUE)
    m.smile(0, 2.75, -2.43, 0.75, color="#22140e")
    for (x, y, z) in ((0, 2.85, 2.15), (0.25, 3.25, 1.95), (0.05, 3.5, 1.6)):
        m.E(0.55, (x, y, z), f, paint=True)
    m.C(0.32, 2.0, (0, 2.3, -1.05), "#e63946", r=(20, 0, 90))
    m.E(0.38, (0, 2.0, -2.0), GOLD, m="Metal")
    propeller_beanie(m, 0, 4.2, -1.15, 1.8)
    return m


def cactoni():
    m = Model()
    g, dk, pot, rim = "#4caf50", "#2e7d32", "#c8643c", "#e07b50"
    m.C(1.1, 2.6, (0, 0.55, 0), pot)
    m.C(0.32, 2.95, (0, 1.12, 0), rim)
    m.C(0.1, 2.5, (0, 1.25, 0), "#5a3d2b")
    m.C(2.4, 2.0, (0, 2.45, 0), g, paint=True)
    m.E((2.0, 1.5, 2.0), (0, 3.65, 0), g, paint=True)
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        m.B((0.12, 2.5, 0.12), (math.cos(a) * 0.98, 2.5, math.sin(a) * 0.98), dk, paint=True)
    m.C(1.0, 0.75, (1.35, 2.5, 0), g, axis="x", paint=True)
    m.C(1.0, 0.75, (1.82, 3.0, 0), g, paint=True)
    m.E(0.75, (1.82, 3.5, 0), g, paint=True)
    m.C(0.9, 0.7, (-1.3, 2.2, 0), g, axis="x", paint=True)
    m.C(0.7, 0.7, (-1.72, 2.55, 0), g, paint=True)
    m.E(0.7, (-1.72, 2.9, 0), g, paint=True)
    rnd = random.Random(3)
    for _ in range(14):
        a = rnd.uniform(0, math.tau)
        y = rnd.uniform(1.6, 3.9)
        m.B((0.05, 0.05, 0.28), (math.cos(a) * 1.05, y, math.sin(a) * 1.05), "#fffbe6", (0, -math.degrees(a) + 90, 0))
    m.eyes(3.25, -0.92, 0.45, 0.78, iris="#2b5f2b")
    m.brows(3.82, -0.98, 0.45, 0.5, -12)
    m.sym(lambda sd: m.E((0.75, 0.32, 0.25), (sd * 0.33, 2.75, -1.02), BLACK, (0, 0, -sd * 15)))
    m.smile(0, 2.5, -1.02, 0.45)
    sombrero(m, 0, 4.25, 0, 1.15)
    for i in range(5):
        a = i * math.tau / 5
        m.E((0.45, 0.14, 0.32), (1.05 + math.cos(a) * 0.25, 4.45, -0.55 + math.sin(a) * 0.25), "#ff6fb5", (0, -math.degrees(a), 0))
    m.E(0.25, (1.05, 4.5, -0.55), "#ffe14d")
    return m


def sharkwich():
    m = Model()
    b, belly = "#5b8fd9", "#eef3fb"
    m.E((3.0, 2.6, 3.8), (0, 1.95, 0.25), b, paint=True)
    m.E((2.3, 1.8, 0.8), (0, 1.55, -1.45), belly, paint=True)
    m.W((0.3, 1.4, 1.5), (0, 3.6, 1.1), b, (0, 180, 0), paint=True)
    m.E((0.42, 1.3, 0.65), (0, 2.6, 2.3), b, (30, 0, 0), paint=True)
    m.E((0.42, 1.1, 0.6), (0, 1.55, 2.25), b, (-35, 0, 0), paint=True)
    m.sym(lambda sd: m.E((1.25, 0.26, 0.75), (sd * 1.55, 1.5, -0.15), b, (0, 0, -sd * 30), paint=True))
    m.E((1.6, 0.72, 0.4), (0, 1.8, -1.78), MOUTH)
    m.E((0.9, 0.3, 0.2), (0, 1.62, -1.86), TONGUE)
    for i in range(5):
        m.W((0.2, 0.24, 0.1), (-0.56 + i * 0.28, 2.02, -1.95), WHITE, (0, 0, 180))
    m.eyes(2.62, -1.6, 0.62, 0.82, iris="#1f3b73")
    m.blush(2.1, -1.5, 1.15, 0.45)
    m.E((2.45, 0.2, 2.25), (0, 3.02, -0.35), "#7ccf4a")
    m.E((2.3, 0.18, 2.1), (0, 3.1, -0.35), "#ffcc33")
    m.E((2.2, 0.95, 2.0), (0, 3.38, -0.35), "#e0a458")
    rnd = random.Random(8)
    for _ in range(9):
        a, rr = rnd.uniform(0, math.tau), rnd.uniform(0.2, 0.8)
        m.E((0.16, 0.08, 0.1), (math.cos(a) * rr, 3.82, -0.35 + math.sin(a) * rr), "#fff6dc", (0, math.degrees(a), 0))
    m.sym(lambda sd: m.sneaker(sd * 0.75, 0, -0.2, 0.95, "#e63946"))
    return m


def llama_drama():
    m = Model()
    c, fl, sn = "#f6e7cb", "#fffaf0", "#e7cfa6"
    m.E((2.6, 2.0, 3.4), (0, 2.65, 0.6), c, paint=True)
    rnd = random.Random(4)
    for _ in range(9):
        m.E(rnd.uniform(0.9, 1.3), (rnd.uniform(-1.0, 1.0), rnd.uniform(2.6, 3.4), rnd.uniform(-0.6, 1.9)), fl, paint=True)
    for x in (-0.7, 0.7):
        for z in (-0.4, 1.6):
            m.E((0.62, 1.9, 0.62), (x, 1.1, z), c, paint=True)
            m.E((0.62, 0.36, 0.72), (x, 0.18, z - 0.05), "#6b5040")
    m.C(1.9, 1.0, (0, 3.95, -0.85), c, r=(-12, 0, 90), paint=True)
    for i in range(5):
        a = i * math.tau / 5
        m.E(0.75, (math.cos(a) * 0.45, 3.5, -0.85 + math.sin(a) * 0.45), fl, paint=True)
    m.E((1.65, 1.55, 1.95), (0, 5.15, -1.2), c, paint=True)
    m.E((1.05, 0.85, 0.95), (0, 4.78, -2.02), sn)
    m.sym(lambda sd: m.E((0.12, 0.18, 0.08), (sd * 0.2, 4.9, -2.48), "#6b4a3a"))
    m.smile(0, 4.55, -2.47, 0.45, color="#5a3a2a")
    m.sym(lambda sd: m.E((0.38, 0.95, 0.35), (sd * 0.5, 6.05, -1.0), c, (0, 0, -sd * 12), paint=True))
    m.sym(lambda sd: m.E((0.2, 0.6, 0.2), (sd * 0.5, 6.05, -1.12), "#ffb7c5", (0, 0, -sd * 12)))
    for (x, y) in ((-0.3, 5.9), (0.1, 6.0), (0.35, 5.85), (0, 5.75)):
        m.E(0.5, (x, y, -1.4), fl, paint=True)
    sunglasses(m, 5.3, -2.05, 0.4, 0.62, lens="#ff3d8b", frame="#ffffff")
    m.B((2.75, 0.2, 2.0), (0, 3.68, 0.65), "#e63946")
    for i, col in enumerate(("#ffd23f", "#2ec4b6", "#ffd23f")):
        m.B((2.8, 0.22, 0.25), (0, 3.7, 0.0 + i * 0.6), col)
    for sd in (-1, 1):
        for i in range(4):
            m.E(0.22, (sd * 1.42, 3.5, -0.1 + i * 0.5), "#ff9f1c")
    return m


def burrito_bandito():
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
    return m


def chonkadillo():
    m = Model()
    sh, band, face = "#9c7a5b", "#7a5c42", "#e6bf9a"
    cx, cy, cz, rx, ry, rz = 0, 1.95, 0.3, 1.8, 1.5, 1.9
    m.E((rx * 2, ry * 2, rz * 2), (cx, cy, cz), sh, paint=True)
    for z in (-0.75, 0.1, 0.95, 1.7):
        f = math.sqrt(max(0.05, 1 - ((z - cz) / rz) ** 2))
        m.E((rx * 2 * f + 0.06, ry * 2 * f + 0.06, 0.32), (cx, cy, z), band, paint=True)
    rnd = random.Random(2)
    for _ in range(8):
        a = rnd.uniform(0.3, math.pi - 0.3)
        z = rnd.uniform(-0.6, 1.8)
        f = math.sqrt(max(0.05, 1 - ((z - cz) / rz) ** 2))
        m.E((0.32, 0.12, 0.32), (math.cos(a) * rx * f, cy + math.sin(a) * ry * f, z), "#b8957a", paint=True)
    m.E((2.0, 1.8, 1.4), (0, 1.7, -1.5), face, paint=True)
    m.sym(lambda sd: m.E((0.5, 0.75, 0.25), (sd * 0.68, 2.62, -1.6), face, (0, 0, -sd * 15)))
    m.sym(lambda sd: m.E((0.3, 0.45, 0.15), (sd * 0.68, 2.62, -1.7), "#ffb7c5", (0, 0, -sd * 15)))
    m.E((0.75, 0.55, 0.65), (0, 1.48, -2.15), face)
    m.E(0.3, (0, 1.55, -2.5), "#ff8fab")
    m.eyes(1.98, -2.12, 0.46, 0.62, iris="#3d2410")
    m.blush(1.55, -2.0, 0.78, 0.35)
    m.smile(0, 1.2, -2.38, 0.35)
    for x in (-1.0, 1.0):
        for z in (-0.8, 1.2):
            m.E((0.85, 0.55, 0.95), (x, 0.27, z), face, paint=True)
    m.E((0.42, 0.42, 1.1), (0, 1.0, 2.25), sh, (25, 0, 0), paint=True)
    propeller_beanie(m, 0, 3.35, 0.0, 1.5)
    return m


def pharaoh_pigeon():
    m = Model()
    g, br, teal, purp, blue = "#8e93a6", "#aab0c2", "#35b6a6", "#8a5ad8", "#2b4fc4"
    m.E((2.8, 2.6, 3.2), (0, 1.95, 0.3), g, paint=True)
    m.E((2.2, 2.0, 1.0), (0, 2.25, -1.08), br, paint=True)
    m.E((2.0, 1.2, 1.8), (0, 3.15, -0.5), teal)
    m.E((1.8, 0.8, 1.6), (0, 3.45, -0.5), purp)
    m.E((1.9, 1.8, 1.9), (0, 4.15, -0.8), g, paint=True)
    m.E((0.52, 0.36, 0.85), (0, 3.95, -1.85), "#3a3a42")
    m.E((0.32, 0.2, 0.3), (0, 4.12, -1.6), "#f0f0f0")
    m.eyes(4.25, -1.58, 0.46, 0.62, iris="#ff7b00")
    m.sym(lambda sd: m.B((0.55, 0.07, 0.08), (sd * 0.72, 4.0, -1.62), BLACK, (0, 0, -sd * 15)))
    # nemes headdress (smooth)
    hc, hr = (0, 4.15, -0.8), (1.9, 1.8, 1.9)
    m.E((2.1, 1.25, 2.15), (0, 4.55, -0.62), GOLD, m="Metal")
    for i, yy in enumerate((4.3, 4.55, 4.8)):
        k = math.sqrt(max(0.05, 1 - ((yy - 4.55) / 0.63) ** 2))
        m.E((2.1 * k + 0.04, 0.12, 2.15 * k + 0.04), (0, yy, -0.62), blue)
    m.E((1.5, 1.6, 0.6), (0, 3.6, 0.1), GOLD, m="Metal")
    for yy in (3.2, 3.55, 3.9):
        m.E((1.52, 0.13, 0.62), (0, yy, 0.1), blue)
    for sd in (-1, 1):
        m.E((0.28, 1.3, 0.75), (sd * 0.98, 3.65, -0.95), GOLD, (0, 0, -sd * 6), m="Metal")
        for yy in (3.3, 3.62, 3.94):
            m.E((0.3, 0.11, 0.77), (sd * 0.98, yy, -0.95), blue, (0, 0, -sd * 6))
    m.E((0.3, 0.45, 0.25), (0, 5.05, -1.72), GOLD, m="Metal")
    m.E(0.16, (0, 5.2, -1.86), "#e63946", m="Neon")
    m.E((2.1, 0.32, 2.0), (0, 3.0, -0.5), GOLD, m="Metal")
    m.E((2.2, 0.18, 2.1), (0, 2.82, -0.5), blue)
    m.sym(lambda sd: m.E((0.45, 1.6, 2.4), (sd * 1.45, 2.05, 0.4), g, (0, 0, sd * 10), paint=True))
    m.sym(lambda sd: m.E((0.4, 0.8, 1.0), (sd * 1.5, 1.6, 1.35), "#5a5e6e", (0, 0, sd * 10)))
    m.E((1.2, 0.3, 1.4), (0, 1.85, 2.0), "#5a5e6e", (-20, 0, 0))
    m.sym(lambda sd: m.C(0.7, 0.2, (sd * 0.55, 0.45, 0.3), "#e88a9a"))
    m.sym(lambda sd: m.E((0.7, 0.14, 0.9), (sd * 0.55, 0.08, 0.05), "#e88a9a"))
    m.fx.append("sparkle")
    return m


def gummy_golem():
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
    return m


def disco_dino():
    m = Model()
    p, belly, spk = "#8e44e0", "#c9a6ff", "#3dffd0"
    m.E((2.8, 3.0, 3.0), (0, 2.25, 0.4), p, paint=True)
    m.E((1.9, 2.2, 0.7), (0, 2.05, -1.0), belly, paint=True)
    for sd in (-1, 1):
        m.E((1.1, 1.4, 1.4), (sd * 1.0, 0.85, 0.5), p, paint=True)
        m.E((1.0, 0.42, 1.45), (sd * 1.0, 0.21, 0.0), p, paint=True)
        for t in (-1, 0, 1):
            m.W((0.18, 0.22, 0.3), (sd * 1.0 + t * 0.3, 0.12, -0.78), WHITE)
    m.E((1.2, 1.2, 2.0), (0, 1.65, 2.0), p, (-15, 0, 0), paint=True)
    m.E((0.8, 0.8, 1.6), (0, 1.25, 3.2), p, (-10, 0, 0), paint=True)
    m.E(0.5, (0, 1.05, 4.0), p, paint=True)
    m.E((2.8, 2.4, 2.8), (0, 4.45, -0.85), p, paint=True)
    m.E((2.2, 1.2, 1.7), (0, 3.92, -1.85), p, paint=True)
    m.E((2.0, 0.42, 1.4), (0, 3.55, -1.8), MOUTH)
    for i in range(6):
        m.W((0.18, 0.22, 0.12), (-0.62 + i * 0.25, 3.72, -2.55), WHITE, (0, 0, 180))
    m.sym(lambda sd: m.E((0.18, 0.12, 0.1), (sd * 0.35, 4.3, -2.68), "#4b1f80"))
    sunglasses(m, 4.82, -2.15, 0.62, 0.85, lens="#18e6ff")
    m.sym(lambda sd: m.E((0.4, 0.85, 0.4), (sd * 1.15, 2.75, -1.0), p, (-40, 0, sd * 10), paint=True))
    pts = [(5.6, -0.6, 0.9), (5.3, 0.4, 0.8), (4.3, 1.3, 0.75), (3.5, 2.2, 0.65), (2.7, 3.0, 0.55), (2.1, 3.7, 0.45)]
    for (y, z, s) in pts:
        m.W((0.25, s, s * 1.1), (0, y, z), spk, (-25, 180, 0), m="Neon")
    for i in range(12):
        a = i * math.tau / 12
        m.E(0.22, (math.cos(a) * 1.15, 3.3 - (0.25 if math.sin(a) < 0 else 0) * abs(math.sin(a)), -0.55 + math.sin(a) * 1.15),
            GOLD, m="Metal")
    m.E((0.55, 0.55, 0.15), (0, 2.85, -1.75), GOLD, m="Metal")
    m.E(1.15, (0, 6.75, -0.85), "#d6dbe5", m="Metal")
    rnd = random.Random(9)
    for i in range(12):
        a, b = rnd.uniform(0, math.tau), rnd.uniform(-1.1, 1.1)
        r = 0.6
        m.E(0.14, (math.cos(a) * math.cos(b) * r, 6.75 + math.sin(b) * r, -0.85 + math.sin(a) * math.cos(b) * r),
            ("#ff3df0", "#3dffd0", "#ffe14d", "#ffffff")[i % 4], m="Neon")
    m.C(0.5, 0.06, (0, 7.55, -0.85), "#cccccc")
    m.fx.append("disco")
    return m


def lava_lobster():
    m = Model()
    r, dk, lava = "#e3342f", "#a31f1a", "#ff8c1a"
    m.E((2.4, 2.0, 2.4), (0, 1.75, -0.3), r, paint=True)
    for i in range(4):
        s = 1 - i * 0.18
        m.E((2.0 * s, 1.5 * s, 1.0), (0, 1.5 - i * 0.12, 1.0 + i * 0.68), r if i % 2 == 0 else dk, paint=True)
    m.sym(lambda sd: m.E((0.8, 0.25, 0.9), (sd * 0.5, 1.0, 3.75), r, (0, sd * 25, 0), paint=True))
    m.E((0.7, 0.25, 1.0), (0, 1.0, 3.85), r, paint=True)
    for sd in (-1, 1):
        m.seg((sd * 1.0, 1.8, -0.8), (sd * 1.9, 2.2, -1.5), 0.45, r, kind="E", paint=True)
        m.E((1.2, 0.95, 1.55), (sd * 2.1, 2.45, -1.85), r, paint=True)
        m.E((0.7, 0.38, 1.15), (sd * 2.1, 2.9, -2.55), r, (15, 0, 0), paint=True)
        m.E((0.62, 0.32, 0.95), (sd * 2.1, 2.08, -2.5), dk, (-15, 0, 0), paint=True)
        for i in range(3):
            z0 = -0.6 + i * 0.6
            m.seg((sd * 0.9, 1.2, z0), (sd * 1.55, 0.75, z0 + 0.1), 0.2, dk)
            m.seg((sd * 1.55, 0.75, z0 + 0.1), (sd * 1.85, 0.05, z0 + 0.2), 0.16, dk)
        m.C(0.75, 0.2, (sd * 0.5, 2.95, -1.15), r)
        m.seg((sd * 0.3, 2.2, -1.4), (sd * 0.9, 3.6, -3.0), 0.09, dk)
        m.seg((sd * 0.9, 3.6, -3.0), (sd * 1.4, 4.3, -3.4), 0.07, dk)
    m.eye(-0.5, 3.45, -1.3, 0.62, iris="#ffb000")
    m.eye(0.5, 3.45, -1.3, 0.62, iris="#ffb000")
    m.smile(0, 1.6, -1.5, 0.6)
    m.blush(1.95, -1.35, 0.95, 0.4)
    rnd = random.Random(6)
    for _ in range(6):
        z = rnd.uniform(-0.8, 2.5)
        m.B((rnd.uniform(0.4, 0.9), 0.08, 0.12), (rnd.uniform(-0.5, 0.5), 2.62 - max(0, z) * 0.18, z), lava,
            (0, rnd.uniform(-40, 40), 0), m="Neon")
    for (x, y, z) in ((0.9, 1.2, -1.3), (-1.0, 1.4, 0.2), (0.7, 1.1, 1.6)):
        m.E((0.26, 0.4, 0.26), (x, y, z), lava, m="Neon")
    m.fx.append("fire")
    return m


def cosmic_capybara():
    m = Model()
    b, face, star = "#2a2f6b", "#3d4590", "#bff4ff"
    m.E((3.0, 2.6, 4.2), (0, 2.1, 0.35), b, paint=True)
    m.E((2.4, 2.2, 2.6), (0, 3.05, -1.9), b, paint=True)
    m.E((2.2, 1.6, 1.4), (0, 2.65, -2.95), face, paint=True)
    m.E((1.2, 0.5, 0.5), (0, 3.15, -3.55), "#1b1f45")
    m.sym(lambda sd: m.E((0.16, 0.22, 0.1), (sd * 0.3, 3.05, -3.78), "#0d0f25"))
    m.smile(0, 2.35, -3.62, 0.5, color="#11132e")
    m.sym(lambda sd: m.E((0.55, 0.5, 0.32), (sd * 0.85, 4.05, -1.55), b, paint=True))
    m.sym(lambda sd: m.E((0.3, 0.28, 0.15), (sd * 0.85, 4.05, -1.7), "#8b7bff"))
    m.eyes(3.4, -2.9, 0.72, 0.68, iris="#9ef0ff", lid=b)
    m.blush(2.75, -3.2, 0.95, 0.4)
    for x in (-0.9, 0.9):
        for z in (-1.0, 1.6):
            m.E((0.85, 1.2, 0.9), (x, 0.65, z), b, paint=True)
            m.E((0.8, 0.35, 0.95), (x, 0.17, z - 0.1), face, paint=True)
    rnd = random.Random(12)
    for _ in range(18):
        a = rnd.uniform(0.15, math.pi - 0.15)
        t = rnd.uniform(-0.9, 0.9)
        f = math.sqrt(1 - t * t)
        m.E(rnd.uniform(0.1, 0.2), (math.cos(a) * 1.5 * f, 2.1 + math.sin(a) * 1.3 * f, 0.35 + t * 2.1), star, m="Neon")
    m.E((1.6, 0.1, 1.1), (0.45, 3.38, 0.6), "#c86bff", (0, 30, 0), m="Neon", tr=0.45)
    m.E((1.1, 0.1, 0.8), (-0.5, 3.3, 1.4), "#ff6bd5", (0, -20, 0), m="Neon", tr=0.5)
    m.E(0.85, (0, 4.45, -1.95), "#ff9f1c")
    m.E((0.25, 0.1, 0.4), (0.12, 4.9, -1.95), "#4caf50", (0, 0, 20))
    for i in range(12):
        a = i * math.tau / 12
        m.E(0.2, (math.cos(a) * 0.85, 5.55, -1.95 + math.sin(a) * 0.85), "#fff06a", m="Neon")
    m.C(0.05, 5.6, (0, 2.4, 0.35), "#9ef0ff", r=(28, 0, 90), m="Neon", tr=0.65)
    m.C(0.06, 4.6, (0, 2.4, 0.35), "#c86bff", r=(28, 0, 90), m="Neon", tr=0.6)
    m.E(0.55, (2.7, 4.3, 0.9), "#b9bfd6")
    m.E(0.18, (2.82, 4.42, 0.68), "#8d93aa")
    m.fx.append("sparkle")
    return m


def bonkfather():
    m = Model()
    k, suit, shirt = "#1d1d22", "#2c2c33", "#f5f5f5"
    m.E((3.8, 3.6, 3.6), (0, 2.15, 0), k, paint=True)
    m.E((1.5, 1.9, 0.5), (0, 1.75, -1.6), shirt)
    m.sym(lambda sd: m.B((0.5, 1.7, 0.14), (sd * 0.58, 1.85, -1.68), suit, (0, sd * 10, sd * 20)))
    m.B((0.32, 1.25, 0.12), (0, 1.55, -1.86), "#c1121f")
    m.E((0.36, 0.3, 0.2), (0, 2.25, -1.86), "#a00d1a")
    m.E(0.4, (0.98, 2.45, -1.52), "#e63946")
    m.E((0.35, 0.1, 0.2), (0.8, 2.25, -1.55), "#4caf50", (0, 0, 30))
    sunglasses(m, 2.85, -1.72, 0.7, 0.95)
    m.brows(3.45, -1.62, 0.7, 0.75, 14)
    for sd in (-1, 1):
        m.E((0.85, 0.32, 0.3), (sd * 0.42, 2.25, -1.78), "#3b2a1e", (0, 0, -sd * 12))
        m.E(0.26, (sd * 0.85, 2.38, -1.72), "#3b2a1e")
    m.smile(0, 2.0, -1.82, 0.5, color="#000000")
    m.C(0.16, 3.3, (0, 4.0, 0), "#2a2a30")
    m.E((2.15, 1.35, 2.15), (0, 4.55, 0), "#2a2a30")
    m.C(0.3, 2.2, (0, 4.2, 0), "#c1121f")
    m.B((0.9, 0.08, 0.6), (0, 5.22, 0), "#222228")
    for sd in (-1, 1):
        m.E((0.8, 1.15, 0.8), (sd * 1.95, 1.95, -0.3), k, (0, 0, sd * 30), paint=True)
        m.E(0.7, (sd * 2.25, 1.35, -0.45), "#f2f2f2")
        m.C(0.12, 0.42, (sd * 2.25, 1.4, -0.82), GOLD, axis="z", m="Metal")
        m.E((1.0, 0.45, 1.4), (sd * 0.8, 0.22, -0.4), "#0d0d10", m="Foil")
    m.fx.append("sparkle")
    return m


DESIGNS = {
    "Bonkus": bonkus,
    "PebblePete": pebble_pete,
    "SirQuackers": sir_quackers,
    "NoodleMoo": noodle_moo,
    "Toastoad": toastoad,
    "WobblePug": wobble_pug,
    "Cactoni": cactoni,
    "Sharkwich": sharkwich,
    "LlamaDrama": llama_drama,
    "BurritoBandito": burrito_bandito,
    "Chonkadillo": chonkadillo,
    "PharaohPigeon": pharaoh_pigeon,
    "GummyGolem": gummy_golem,
    "DiscoDino": disco_dino,
    "LavaLobster": lava_lobster,
    "CosmicCapybara": cosmic_capybara,
    "Bonkfather": bonkfather,
}


def fmt(v):
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def main():
    models = {k: fn().to_json() for k, fn in DESIGNS.items()}

    lines = [
        "-- AUTO-GENERATED by tools/design_creatures.py. Do not edit by hand.",
        "-- Each part: { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, paint, transparency }",
        "-- kind: E ellipsoid, B box, C cylinder, W wedge. Positions are relative to the model centre.",
        "return {",
    ]
    total = 0
    for name, d in models.items():
        lines.append("\t%s = {" % name)
        lines.append("\t\tSize = { %s }," % ", ".join(fmt(v) for v in d["size"]))
        lines.append("\t\tFx = { %s }," % ", ".join('"%s"' % f for f in d["fx"]))
        lines.append("\t\tParts = {")
        for p in d["parts"]:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t\t{ "%s", %s, "%s", %d, %s },' % (p["t"], ", ".join(vals), p["m"], 1 if p["paint"] else 0, fmt(p["tr"])))
            total += 1
        lines.append("\t\t},")
        lines.append("\t},")
    lines.append("}")
    out = os.path.join(ROOT, "src", "shared", "CreatureModels.luau")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")

    prev = os.path.join(ROOT, "tools", "preview")
    os.makedirs(prev, exist_ok=True)
    # names / rarities / income from the game config, for preview name tags
    import re
    cfg = open(os.path.join(ROOT, "src", "shared", "Config.luau")).read()
    for mt in re.finditer(r'Id = "(\w+)", Name = "([^"]+)", Rarity = "(\w+)", Zone = (\d+), Income = (\d+), Scale = ([\d.]+)', cfg):
        cid = mt.group(1)
        if cid in models:
            models[cid]["meta"] = {"name": mt.group(2), "rarity": mt.group(3), "zone": int(mt.group(4)), "income": int(mt.group(5)), "scale": float(mt.group(6))}
    with open(os.path.join(prev, "models.json"), "w") as f:
        json.dump(models, f)
    for k, d in models.items():
        print("%-15s parts=%3d size=%s" % (k, len(d["parts"]), [round(v, 1) for v in d["size"]]))
    print("total parts:", total)


if __name__ == "__main__":
    main()
