"""Cactoni - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: Cactoni Spikolini - a ribbed saguaro cactus in a terracotta pot with a painted band, soil
and pebbles, two bent arms (one with a pink flower bud), spine clusters, big eyes under bushy
brows, a curly handlebar mustache, a happy smile and a straw sombrero with a zigzag band,
pompoms and a pink flower.
Mega: Mariachi Cactoni - black and gold charro sombrero ringed with a crown of glowing flowers,
a black bolero jacket with silver buttons over a white shirt, a big red bow tie, a singing
mouth, a gold-rimmed blue talavera pot and a wooden guitar he strums.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Cactoni"


# ------------------------------------------------------------------ local helpers
def _norm(v):
    ln = math.sqrt(sum(a * a for a in v)) or 1.0
    return [a / ln for a in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def euler(xa, ya):
    """Euler XYZ angles (deg, Roblox CFrame.Angles order) of a frame whose local X / Y point along xa / ya."""
    xa = _norm(xa)
    za = _norm(_cross(xa, ya))
    ya = _cross(za, xa)
    b = math.asin(max(-1.0, min(1.0, za[0])))
    a = math.atan2(-za[1], za[2])
    c = math.atan2(-ya[0], xa[0])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def _rot(r):
    return mat_xyz(*(math.radians(v) for v in r))


def _m2e(R):
    return euler([R[0][0], R[1][0], R[2][0]], [R[0][1], R[1][1], R[2][1]])


class Frame:
    """Local coordinate frame: parts are given in local coordinates and rotated/moved into the model."""

    def __init__(self, m, origin, r=(0, 0, 0)):
        self.m, self.o, self.R = m, origin, _rot(r)

    def pt(self, p):
        v = mul(self.R, p)
        return [self.o[i] + v[i] for i in range(3)]

    def add(self, t, s, p, c, r=(0, 0, 0), **kw):
        self.m.add(t, s, self.pt(p), c, _m2e(mm(self.R, _rot(r))), **kw)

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


def merge(m, sub, offset=(0, 0, 0), r=(0, 0, 0), k=1.0):
    """Copy every part of the sub-model into m, scaled by k, rotated by r and moved by offset."""
    R = _rot(r)
    for p in sub.parts:
        q = dict(p)
        v = mul(R, [c * k for c in p["p"]])
        q["p"] = [offset[i] + v[i] for i in range(3)]
        q["s"] = [c * k for c in p["s"]]
        q["r"] = list(_m2e(mm(R, _rot(p["r"]))))
        m.parts.append(q)
    m.fx.extend(f for f in sub.fx if f not in m.fx)


def surf(c, r, d):
    """Point and outward normal on ellipsoid (centre c, diameters r) in direction d from the centre."""
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(mdl, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
    """Part lying on an ellipsoid surface. E/B: thin axis = local Y = normal. C: cylinder axis = normal."""
    p, n = surf(c, r, d)
    ref = [0, 1, 0] if abs(n[1]) < 0.9 else [0, 0, -1]
    t = _norm(_cross(n, ref))
    b = _cross(n, t)
    s, co = math.sin(math.radians(spin)), math.cos(math.radians(spin))
    t2 = [t[i] * co + b[i] * s for i in range(3)]
    pos = [p[i] - n[i] * sink for i in range(3)]
    if kind == "C":
        mdl.add("C", size, pos, color, euler(n, t2), **kw)
    else:
        mdl.add(kind, size, pos, color, euler(t2, n), **kw)
    return pos, n


def fdir(c, r, x, y):
    """Direction from the ellipsoid centre to its front (-Z) surface point at (x, y)."""
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def surface_line(m, c, r, pts, w, color, sink=0.02):
    """Thin line (mouth, seams) drawn along an ellipsoid's front surface through (x, y) points."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        spin = -math.degrees(math.atan2(y1 - y0, x1 - x0))
        decal(m, "B", (L + w * 0.6, 0.08, w), c, r, fdir(c, r, (x0 + x1) / 2, (y0 + y1) / 2), color, spin=spin,
              sink=sink)


# ------------------------------------------------------------------ palette
G, G2, G3 = "#4caf50", "#3c9a44", "#6cc56a"
POT, POT2, RIM, SOIL = "#c8643c", "#a84e2c", "#e07b50", "#5b3820"
STACHE, SPINE = "#2a1a12", "#fffbe6"
BODY_C, BODY_R = (0, 2.75, 0), (2.1, 3.4, 2.0)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def radial(m, kind, size, a, r, y, color, **kw):
    """Part on a vertical ring: local X points radially outward at angle a (deg, 270 = front)."""
    ar = math.radians(a)
    m.add(kind, size, (math.cos(ar) * r, y, math.sin(ar) * r), color, (0, -a, 0), **kw)


def pot(m, mega=False):
    body, rim = ("#f4f0e6", "#f5b82e") if mega else (POT, RIM)
    m.C(0.12, 2.32, (0, 0.06, 0), POT2 if not mega else "#1f4fb5")              # foot ring
    m.C(0.55, 2.2, (0, 0.3, 0), body)
    m.C(0.5, 2.45, (0, 0.78, 0), body)
    m.C(0.36, 2.86, (0, 1.17, 0), rim)
    m.C(0.1, 2.55, (0, 1.33, 0), SOIL)
    if mega:
        for i in range(8):
            a = i * 45 + 22.5
            radial(m, "C", (0.06, 0.36, 0.36), a, 1.225, 0.78, "#1f4fb5")
            radial(m, "C", (0.07, 0.16, 0.16), a, 1.235, 0.78, "#ffc93a")
            radial(m, "C", (0.06, 0.16, 0.16), a + 22.5, 1.225, 0.78, "#1f4fb5")
        for i in range(6):
            radial(m, "C", (0.06, 0.18, 0.18), i * 60, 1.1, 0.32, "#1f4fb5")
    else:
        for i in range(8):
            a = i * 45 + 22.5
            radial(m, "C", (0.06, 0.32 if i % 2 else 0.24, 0.32 if i % 2 else 0.24), a, 1.225, 0.78,
                   "#fff1d6" if i % 2 else "#2f8fd8")
        for x, z in ((0.95, -0.55), (-1.05, -0.3), (0.3, -1.1)):
            m.E((0.24, 0.14, 0.2), (x, 1.4, z), "#9aa0aa")


def cactus(m, mega=False):
    m.E(BODY_R, BODY_C, G, paint=True)
    for a in (335, 20, 65, 110, 155, 200):
        radial(m, "E", (0.5, 3.0, 0.5), a, 0.84, 2.72, G2, paint=True)
    # spine clusters: a white areole with two spines
    spots = [(335, 3.4), (20, 2.4), (155, 3.0), (200, 2.2), (238, 2.05), (302, 2.1)]
    if mega:
        spots = [(335, 3.4), (20, 2.4), (155, 3.0), (200, 2.2)]
    for a, y in spots:
        ar = math.radians(a)
        k = math.sqrt(max(0.05, 1 - ((y - BODY_C[1]) / 1.7) ** 2))
        r = 1.04 * k
        p = (math.cos(ar) * r, y, math.sin(ar) * r)
        m.E(0.14, p, SPINE)
        for s in (-1, 1):
            m.add("B", (0.32, 0.035, 0.035), (p[0] + math.cos(ar) * 0.14, p[1] + s * 0.05, p[2] + math.sin(ar) * 0.14),
                  SPINE, (0, -a, s * 25))


def arms(m, mega=False):
    if not mega:
        # right arm: out then up, with a flower bud; left arm lower and shorter
        segs = [((0.8, 2.55, 0.1), (1.58, 2.5, 0.1), (1.66, 3.42, 0.1)),
                ((-0.8, 2.12, 0.1), (-1.45, 2.08, 0.1), (-1.52, 2.72, 0.1))]
    else:
        # left arm holds the guitar neck up high, right arm bends down to strum
        segs = [((0.8, 2.25, -0.1), (1.45, 2.1, -0.55), (0.78, 1.56, -1.66)),
                ((-0.8, 2.35, -0.1), (-1.5, 2.3, -0.5), (-1.5, 2.46, -1.32))]
    for a, b, c in segs:
        m.seg(a, b, 0.68, G, kind="E", paint=True)
        m.E(0.72, b, G, paint=True)
        m.seg(b, c, 0.64, G, kind="E", paint=True)
        m.E(0.64, c, G3 if mega else G, paint=True)
    if not mega:
        tip = segs[0][2]
        for k in range(3):
            a = math.radians(90 + k * 120)
            m.E((0.3, 0.2, 0.18), (tip[0] + math.cos(a) * 0.12, tip[1] + 0.38, tip[2] + math.sin(a) * 0.12), "#ff6fb5")
        m.E(0.16, (tip[0], tip[1] + 0.44, tip[2]), "#ffe14d")


def face(m, mega=False):
    for sd in (-1, 1):
        x, y = sd * 0.46, 3.3
        m.eye(x, y, Model.front(BODY_C, BODY_R, x, y) + 0.12, 0.8, iris="#2b5f2b", look=(-sd * 0.1, 0), blink=G)
        decal(m, "B", (0.58, 0.14, 0.16), BODY_C, BODY_R, on_body(sd * 0.48, 3.84), STACHE, spin=sd * 14, sink=-0.02)
        decal(m, "C", (0.06, 0.42, 0.42), BODY_C, BODY_R, on_body(sd * 0.74, 2.98), BLUSH, tr=0.2)
    # handlebar mustache: two lobes and curled tips
    for sd in (-1, 1):
        decal(m, "E", (0.62, 0.3, 0.34), BODY_C, BODY_R, on_body(sd * 0.27, 2.78), STACHE, spin=-sd * 12, sink=0.06)
        p0 = list(surf(BODY_C, BODY_R, on_body(sd * 0.56, 2.84))[0])
        p1 = [sd * 0.82, 3.02, p0[2] + 0.2]
        m.seg(p0, p1, 0.17, STACHE, kind="E")
        m.E(0.17, (sd * 0.8, 3.12, p0[2] + 0.17), STACHE)
    if mega:
        z = Model.front(BODY_C, BODY_R, 0, 2.5)
        m.E((0.36, 0.28, 0.24), (0, 2.5, z), MOUTH)                                      # singing "O"
        m.E((0.2, 0.1, 0.12), (0, 2.44, z - 0.07), TONGUE)
    else:
        surface_line(m, BODY_C, BODY_R, [(-0.28, 2.56), (-0.12, 2.48), (0.12, 2.48), (0.28, 2.56)], 0.07, MOUTH)


def sombrero(m, mega=False):
    y = 4.22
    if mega:
        hat, hat2, trim = "#1b1b24", "#2c2c3a", "#ffc93a"
    else:
        hat, hat2, trim = "#e8c36a", "#c9a24a", "#d62828"
    if mega:
        m.C(0.1, 3.42, (0, y + 0.02, 0), "#f5b82e")                                         # gold brim edge
    m.C(0.16, 3.25, (0, y + 0.08, 0), hat)
    m.C(0.1, 3.05, (0, y - 0.03, 0), hat2)
    m.C(0.8, 1.12, (0, y + 0.55, 0), hat)
    m.E((1.14, 0.62, 1.14), (0, y + 0.95, 0), hat)
    m.C(0.24, 1.16, (0, y + 0.3, 0), "#f5b82e" if mega else "#d62828")
    if mega:
        # embroidered gold dots on the brim + crown of glowing flowers
        for i in range(8):
            a = math.radians(i * 45 + 22.5)
            m.E((0.2, 0.06, 0.2), (math.cos(a) * 1.35, y + 0.17, math.sin(a) * 1.35), trim)
        cols = ("#ff4f8b", "#ff2d55", "#ffd23f", "#ff8c2e", "#ffffff", "#c86bff", "#ff4f8b")
        for i in range(7):
            a = math.radians(i * 360 / 7 + 270)
            p = (math.cos(a) * 0.68, y + 0.32, math.sin(a) * 0.68)
            m.E((0.5, 0.36, 0.5), p, cols[i], (0, 0, 0))
            m.E(0.18, (p[0] + math.cos(a) * 0.2, p[1] + 0.06, p[2] + math.sin(a) * 0.2), "#fff36b", m="Neon")
        for sd in (-1, 1):
            m.E((0.42, 0.1, 0.22), (sd * 0.9, y + 0.2, -0.45), "#3aa655", (0, sd * 30, 0))   # leaves
    else:
        for i in range(6):
            a = math.radians(i * 60 + 30)
            m.E((0.16, 0.16, 0.16), (math.cos(a) * 0.58, y + 0.3, math.sin(a) * 0.58), "#ffd23f" if i % 2 else "#3aa655")
        for i in range(8):
            a = math.radians(i * 45 + 22.5)
            m.E(0.2, (math.cos(a) * 1.5, y - 0.12, math.sin(a) * 1.5), ("#d62828", "#ffd23f", "#3aa655")[i % 3])
        # pink flower tucked into the band
        fx, fz = 0.42, -0.5
        for k in range(5):
            a = math.radians(k * 72)
            m.E((0.36, 0.14, 0.26), (fx + math.cos(a) * 0.17, y + 0.34, fz + math.sin(a) * 0.17), "#ff6fb5",
                (0, -math.degrees(a), 0))
        m.E(0.2, (fx, y + 0.38, fz), "#ffe14d")


# ------------------------------------------------------------------ Mega pieces
def charro_jacket(m):
    m.E((2.28, 1.34, 2.16), (0, 2.02, 0.04), "#1b1b24", paint=False)
    m.E((0.66, 0.8, 0.34), (0, 1.94, -0.97), WHITE)                                       # shirt front
    for sd in (-1, 1):
        for k in range(3):
            y = 1.62 + k * 0.32
            x = sd * (0.5 + k * 0.03)
            z = Model.front((0, 2.02, 0.04), (2.28, 1.34, 2.16), x, y)
            m.E(0.14, (x, y, z), "#e8eef5", m="Metal")
        m.E((0.5, 0.14, 0.4), (sd * 1.0, 2.62, -0.3), "#ffc93a", (0, 0, -sd * 30))         # gold shoulder trim


def bow_tie(m):
    y = 2.18
    z = Model.front(BODY_C, BODY_R, 0, y) - 0.12
    for sd in (-1, 1):
        m.E((0.55, 0.4, 0.22), (sd * 0.3, y, z), "#d62828", (0, 0, sd * 12))
    m.E((0.2, 0.22, 0.2), (0, y, z - 0.05), "#a01818")


def guitar(m):
    g = Model()
    _guitar(g)
    merge(m, g, (0.32, 1.45, -1.55), (-8, 0, 65), k=0.86)


def _guitar(m):
    f = Frame(m, (0, 0, 0))
    wood, wood2, dark = "#e7ad62", "#a8692e", "#4e2e18"
    f.E((1.28, 1.16, 0.32), (0, 0, 0), wood)
    f.E((0.98, 0.9, 0.32), (0, 0.8, 0), wood)
    f.E((1.34, 1.22, 0.26), (0, 0, 0.05), wood2)                                           # darker sides
    f.C(0.04, 0.48, (0, 0.6, -0.15), "#ffc93a", axis="z")                                  # rosette
    f.C(0.05, 0.36, (0, 0.6, -0.16), "#1a0f08", axis="z")                                  # sound hole
    f.B((0.46, 0.1, 0.07), (0, -0.22, -0.17), dark)                                         # bridge
    f.B((0.2, 1.35, 0.12), (0, 1.85, -0.08), dark)                                          # neck
    f.B((0.3, 0.42, 0.12), (0, 2.7, -0.06), wood2)                                          # headstock
    for sx in (-1, 1):
        for k in (0, 1):
            f.E((0.12, 0.1, 0.1), (sx * 0.2, 2.6 + k * 0.18, -0.06), "#e8eef5", m="Metal")
    for k in (-1, 0, 1):
        f.B((0.025, 2.5, 0.025), (k * 0.06, 1.05, -0.17 if abs(k) else -0.175), "#f2f2f2")


def build(stage=1):
    m = Model()
    mega = stage == 2
    pot(m, mega)
    cactus(m, mega)
    arms(m, mega)
    face(m, mega)
    sombrero(m, mega)
    if mega:
        charro_jacket(m)
        bow_tie(m)
        guitar(m)
        m.fx.append("sparkle")
    return m
