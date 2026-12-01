"""Bonkfather - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a jet-black Bonkus grown into a mafia boss - stern eyes peeking over gold-rimmed shades,
bushy silver brows and a curled silver mustache over a smirk with a gold tooth, puffy godfather
jowls and a little scar (his "bonk" days are long over). Pinstripe-free sharp suit: white shirt,
satin lapels, red striped tie with a gold clip, pocket square, a red rose boutonniere and a gold
watch chain. Tilted fedora with a red band and feather, white gloves with cufflinks and a pinky
ring, patent shoes with white spats.
Mega: The Godfather on his golden throne - red velvet cushions, tufted backrest with a ruby
crest, a thick gold chain with a ruby medallion, a gold-knobbed cane, gold hat band with a big
plume and a fluffy white kitten on the armrest that he pets.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Bonkfather"


# ------------------------------------------------------------------ local geometry helpers
def _norm(v):
    ln = math.sqrt(sum(a * a for a in v)) or 1.0
    return [a / ln for a in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def euler(xa, ya):
    """Euler XYZ angles (deg) of a frame whose local X / Y point along xa / ya."""
    xa = _norm(xa)
    za = _norm(_cross(xa, ya))
    ya = _cross(za, xa)
    b = math.asin(max(-1.0, min(1.0, za[0])))
    if abs(za[0]) > 0.99999:
        a, c = math.atan2(za[0] * xa[1], ya[1]), 0.0
    else:
        a = math.atan2(-za[1], za[2])
        c = math.atan2(-ya[0], xa[0])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def surf(c, r, d):
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(md, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
    """Part lying on an ellipsoid surface. E/B: thin axis = local Y = normal. C: axis = normal."""
    p, n = surf(c, r, d)
    ref = [0, 1, 0] if abs(n[1]) < 0.9 else [0, 0, -1]
    t = _norm(_cross(n, ref))
    b = _cross(n, t)
    s, co = math.sin(math.radians(spin)), math.cos(math.radians(spin))
    t2 = [t[i] * co + b[i] * s for i in range(3)]
    pos = [p[i] - n[i] * sink for i in range(3)]
    if kind == "C":
        md.add("C", size, pos, color, euler(n, t2), **kw)
    else:
        md.add(kind, size, pos, color, euler(t2, n), **kw)
    return pos, n


def fdir(c, r, x, y):
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def _mat(e):
    return mat_xyz(*[math.radians(a) for a in e])


def _to_euler(R):
    b = math.asin(max(-1.0, min(1.0, R[0][2])))
    if abs(R[0][2]) > 0.99999:
        a, c = math.atan2(R[2][1], R[1][1]), 0.0
    else:
        a, c = math.atan2(-R[1][2], R[2][2]), math.atan2(-R[0][1], R[0][0])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


class Xf:
    """Draw a sub-assembly in its own local frame (pivot + rotation + scale), e.g. a tilted hat."""

    def __init__(self, md, pivot, rot=(0, 0, 0), k=1.0):
        self.md, self.o, self.R, self.k = md, pivot, _mat(rot), k

    def P(self, p):
        v = mul(self.R, [c * self.k for c in p])
        return [self.o[i] + v[i] for i in range(3)]

    def add(self, t, s, p, c, r=(0, 0, 0), **kw):
        self.md.add(t, [v * self.k for v in s], self.P(p), c, _to_euler(mm(self.R, _mat(r))), **kw)

    def E(self, s, p, c, r=(0, 0, 0), **kw):
        if isinstance(s, (int, float)):
            s = (s, s, s)
        self.add("E", s, p, c, r, **kw)

    def B(self, s, p, c, r=(0, 0, 0), **kw):
        self.add("B", s, p, c, r, **kw)

    def C(self, length, d, p, c, axis="y", r=None, **kw):
        base = {"x": (0, 0, 0), "y": (0, 0, 90), "z": (0, 90, 0)}[axis]
        self.add("C", (length, d, d), p, c, r if r is not None else base, **kw)

    def seg(self, p0, p1, d, c, kind="C", **kw):
        self.md.seg(self.P(p0), self.P(p1), d * self.k, c, kind=kind, **kw)


# ------------------------------------------------------------------ palette
K, K2 = "#202028", "#2c2c36"
SILVER, SILVER2 = "#d3d6df", "#aeb3c0"
LAPEL, HAT, HAT2 = "#3c3c4c", "#30303b", "#1d1d25"
RED, RED2, ROSE, ROSE2 = "#c1121f", "#8e0c18", "#e0213a", "#a50f28"
GOLDC, LEAF = "#f2c230", "#3f9d48"
VELVET, VELVET2 = "#9b1020", "#7a0b18"
BR = (3.8, 3.6, 3.6)


class Boss:
    def __init__(self, oy):
        self.oy = oy
        self.cy = 2.15 + oy
        self.BC = (0, self.cy, 0)

    def on(self, md, kind, size, x, y, color, spin=0.0, lift=0.0, **kw):
        """Part lying on the body's front surface at (x, y)."""
        return decal(md, kind, size, self.BC, BR, fdir(self.BC, BR, x, y), color, spin=spin, sink=-lift, **kw)

    def fz(self, x, y, out=0.0):
        return Model.front(self.BC, BR, x, y) - out


def body_and_face(m, b, mega):
    cy = b.cy
    m.E(BR, b.BC, K, paint=True)
    if not mega:  # jacket half-belt with two buttons on the back (hidden by the throne in Mega)
        decal(m, "E", (1.5, 0.14, 0.3), b.BC, BR, (0, -0.12, 1), LAPEL, sink=0.03)
        for sd in (-1, 1):
            decal(m, "E", (0.16, 0.1, 0.16), b.BC, BR, (sd * 0.36, -0.12, 1), GOLDC, sink=-0.06, m="Metal")
    m.E((0.62, 0.56, 0.5), (0, cy - 0.9, 1.68), K, paint=True)              # tail puff
    for sd in (-1, 1):                                                       # puffy godfather jowls
        b.on(m, "E", (0.78, 0.5, 0.62), sd * 0.62, cy - 0.3, K, spin=-sd * 25, lift=-0.14, paint=True)

    # stern eyes peeking over gold-rimmed shades
    ey = cy + 0.8
    for sd in (-1, 1):
        x = sd * 0.72
        m.eye(x, ey, b.fz(x, ey) + 0.1, 0.85, iris="#6b3a1e", look=(0, 0.3), blink=K)
    gy, w = cy + 0.5, 0.95
    zl = b.fz(0.72, gy) - 0.17
    for sd in (-1, 1):
        x = sd * 0.72
        m.E((w * 1.12, w * 0.8, 0.14), (x, gy, zl + 0.03), GOLDC, m="Metal")
        m.E((w * 0.98, w * 0.68, 0.18), (x, gy, zl - 0.02), "#1c0f18", m="Glass")
        m.E((w * 0.3, w * 0.13, 0.05), (x + w * 0.2, gy + w * 0.15, zl - 0.12), WHITE, (0, 0, -25), m="Neon", tr=0.3)
        m.seg((sd * (0.72 + w * 0.52), gy + 0.08, zl + 0.05), (sd * 1.42, gy + 0.1, b.fz(1.42, gy + 0.1) + 0.12),
              0.07, GOLDC, m="Metal")
    m.B((0.62, 0.09, 0.09), (0, gy + 0.14, b.fz(0, gy + 0.14) - 0.05), GOLDC, m="Metal")
    # bushy silver brows (inner ends down = stern)
    for sd in (-1, 1):
        b.on(m, "E", (0.88, 0.24, 0.3), sd * 0.66, cy + 1.2, "#c3c8d4", spin=-sd * 22, lift=0.2)

    # curled silver mustache
    my = cy + 0.15
    b.on(m, "E", (0.5, 0.26, 0.3), 0, my, SILVER, lift=0.05)
    for sd in (-1, 1):
        p0 = (sd * 0.12, my, b.fz(0.12, my, 0.1))
        p1 = (sd * 0.6, my - 0.12, b.fz(0.6, my - 0.12, 0.08))
        p2 = (sd * 0.8, my + 0.1, b.fz(0.8, my + 0.1, 0.06))
        m.seg(p0, p1, 0.3, SILVER, kind="E")
        m.seg(p1, p2, 0.17, SILVER2, kind="E")
    # smirk with a gold tooth
    mx, myy = 0.1, cy - 0.17
    m.E((0.56, 0.22, 0.2), (mx, myy, b.fz(mx, myy) + 0.05), MOUTH, (0, 0, 8))
    m.B((0.11, 0.08, 0.06), (mx - 0.1, myy + 0.05, b.fz(mx - 0.1, myy + 0.05) - 0.03), WHITE, (0, 0, 8))
    m.B((0.11, 0.09, 0.06), (mx + 0.06, myy + 0.06, b.fz(mx + 0.06, myy + 0.06) - 0.03), GOLDC, (0, 0, 8), m="Metal")
    # a hint of blush under the shades (he is still a Bonkus at heart)
    for sd in (-1, 1):
        b.on(m, "C", (0.06, 0.5, 0.42), sd * 1.12, cy + 0.12, BLUSH, tr=0.3)


def suit(m, b, mega):
    cy = b.cy
    # white shirt front between the lapels (a soft oval hugging the chest)
    ty = cy - 0.36
    top = (0, ty, b.fz(0, ty) + 0.02)
    b.on(m, "E", (0.95, 0.4, 1.35), 0, cy - 0.92, "#f7f7f7", lift=-0.08)
    # satin lapels along the V
    for sd in (-1, 1):
        b.on(m, "E", (0.3, 0.18, 1.3), sd * 0.45, cy - 0.9, LAPEL, spin=sd * 20, lift=0.03, m="Foil")
    # little gold shirt studs
    for yy in (cy - 0.78, cy - 1.06):
        b.on(m, "E", (0.12, 0.1, 0.12), 0, yy, GOLDC, lift=0.11, m="Metal")
    # red bow tie (gold in Mega)
    bt = GOLDC if mega else RED
    bz = top[2] - 0.08
    m.E((0.2, 0.2, 0.16), (0, ty - 0.02, bz - 0.04), RED2 if not mega else "#d9a21a",
        m="Metal" if mega else "Fabric")
    for sd in (-1, 1):
        m.E((0.44, 0.32, 0.15), (sd * 0.25, ty - 0.02, bz), bt, (0, 0, sd * 14), m="Metal" if mega else "Fabric")
    # pocket square (wearer's right) + gold watch chain
    b.on(m, "B", (0.55, 0.1, 0.07), 0.98, cy - 0.78, "#121218", lift=0.02)
    for k in (-1, 1):
        b.on(m, "E", (0.18, 0.1, 0.27), 0.98 + k * 0.1, cy - 0.66, WHITE, spin=k * 14, lift=0.04)
    pts = [(0.38, cy - 1.25), (0.68, cy - 1.42), (0.98, cy - 1.28)]
    for i in range(2):
        a, c2 = pts[i], pts[i + 1]
        m.seg((a[0], a[1], b.fz(a[0], a[1], 0.06)), (c2[0], c2[1], b.fz(c2[0], c2[1], 0.06)), 0.07, GOLDC, m="Metal")
    # red rose boutonniere on the left lapel
    p, n = b.on(m, "E", (0.2, 0.1, 0.2), -0.82, cy - 0.5, ROSE2, lift=0.1)
    rc = [p[i] + n[i] * 0.12 for i in range(3)]
    m.E(0.3, rc, ROSE)
    for k in range(3):
        a = math.radians(90 + k * 120)
        m.E((0.22, 0.2, 0.16), (rc[0] + math.cos(a) * 0.13, rc[1] + math.sin(a) * 0.13, rc[2] + 0.04), ROSE2)
    for sd in (-1, 1):
        b.on(m, "E", (0.34, 0.1, 0.15), -0.82 + sd * 0.17, cy - 0.66, LEAF, spin=sd * 35, lift=0.07)


def fedora(m, b, mega):
    h = Xf(m, (0, b.cy + 1.52, 0.12), (-4, 0, -7))
    h.C(0.1, 3.0, (0, 0, 0), HAT)                                   # brim
    h.C(0.06, 3.06, (0, -0.03, 0), HAT2)
    h.E((1.5, 0.1, 0.8), (0, -0.04, -1.12), HAT, (10, 0, 0))         # snap-brim dipping at the front
    h.C(0.55, 2.1, (0, 0.3, 0), HAT)                                 # crown
    h.E((2.1, 0.78, 1.95), (0, 0.58, 0.02), HAT)                     # rounded crown top
    h.E((0.36, 0.22, 1.5), (0, 0.93, 0.1), HAT2)                     # centre crease
    band = GOLDC if mega else RED
    h.C(0.26, 2.15, (0, 0.18, 0), band, m="Metal" if mega else "Fabric")
    h.E((0.14, 0.24, 0.36), (1.07, 0.18, -0.14), band, m="Metal" if mega else "Fabric")
    if mega:  # big red plume
        h.seg((1.0, 0.25, 0.25), (1.55, 1.45, 0.7), 0.06, "#e8e8ee")
        h.seg((1.05, 0.45, 0.32), (1.5, 1.5, 0.68), 0.34, ROSE, kind="E")
        h.seg((1.3, 1.1, 0.55), (1.68, 1.7, 0.85), 0.2, ROSE2, kind="E")
    else:
        h.seg((1.03, 0.25, 0.22), (1.36, 0.98, 0.45), 0.06, "#e8e8ee")
        h.seg((1.06, 0.38, 0.25), (1.34, 1.0, 0.44), 0.22, RED2, kind="E")


def glove_arm(m, b, shoulder, wrist, hand, thumb, ring=False):
    m.seg(shoulder, wrist, 0.74, K, kind="E", paint=True)
    d = [wrist[i] - shoulder[i] for i in range(3)]
    cuff = [shoulder[i] + d[i] * 0.88 for i in range(3)]
    m.add("C", (0.2, 0.78, 0.78), cuff, "#f2f2f2", euler(d, (0, 1, 0)))
    dn = _norm(d)
    side = _norm(_cross(dn, (0, 1, 0)))
    m.add("C", (0.08, 0.16, 0.16), [cuff[i] - side[i] * 0.0 + (0, 0.36, 0)[i] for i in range(3)], GOLDC,
          euler((0, 1, 0), (1, 0, 0)), m="Metal")
    m.E((0.72, 0.68, 0.72), hand, "#f7f7f7")
    m.E((0.27, 0.32, 0.27), thumb, "#f7f7f7")
    if ring:
        rp = (hand[0], hand[1] + 0.3, hand[2] - 0.16)
        m.C(0.12, 0.26, rp, GOLDC, axis="x", m="Metal")
        m.E(0.15, (rp[0], rp[1] + 0.09, rp[2] - 0.02), "#ff2448", m="Neon")


def spat_shoes(m, z=-0.5, y0=0.0):
    for sd in (-1, 1):
        x = sd * 0.8
        m.E((1.0, 0.28, 1.5), (x, y0 + 0.14, z), "#0a0a0c")
        m.E((0.95, 0.62, 1.42), (x, y0 + 0.36, z), "#121217", m="Foil")
        m.E((0.72, 0.42, 0.56), (x, y0 + 0.33, z - 0.5), "#121217", m="Foil")
        m.E((0.86, 0.5, 0.9), (x, y0 + 0.58, z + 0.12), "#efefef", m="Fabric")
        m.E((0.22, 0.07, 0.13), (x - 0.12, y0 + 0.52, z - 0.62), WHITE, (0, 0, 10), tr=0.35)


# ------------------------------------------------------------------ Mega pieces
def throne(m):
    gold, gm = "#e9b824", "Metal"
    m.B((5.2, 0.3, 4.4), (0, 0.15, 0.35), gold, m=gm)                         # golden stand
    m.B((4.8, 0.1, 4.0), (0, 0.33, 0.35), VELVET2, m="Fabric")               # velvet top
    m.E((4.1, 0.75, 3.6), (0, 0.66, 0.55), VELVET, m="Fabric")               # seat cushion
    # arched backrest: gold frame, tufted velvet front, velvet back with a gold crest
    m.B((4.5, 4.3, 0.5), (0, 2.45, 2.4), gold, m=gm)
    m.E((4.5, 2.7, 0.56), (0, 4.6, 2.4), gold, m=gm)
    m.B((3.7, 3.5, 0.14), (0, 2.6, 2.12), VELVET, m="Fabric")
    m.E((3.7, 2.1, 0.22), (0, 4.35, 2.12), VELVET, m="Fabric")
    m.B((3.6, 3.4, 0.12), (0, 2.6, 2.66), VELVET2, m="Fabric")
    m.E((3.6, 2.0, 0.2), (0, 4.35, 2.66), VELVET2, m="Fabric")
    m.C(0.1, 1.1, (0, 3.6, 2.74), gold, axis="z", m=gm)                    # crest on the back
    m.E((0.42, 0.5, 0.12), (0, 3.6, 2.8), "#ff2448", m="Neon")
    m.E((0.7, 0.82, 0.3), (0, 5.55, 2.2), "#ff2448", m="Neon")              # ruby on top of the arch
    m.C(0.12, 1.0, (0, 5.55, 2.32), gold, axis="z", m=gm)
    # money bag on the stand
    m.E((0.85, 0.85, 0.8), (-1.62, 0.78, -1.35), "#cdb47a", m="Fabric")
    m.C(0.14, 0.42, (-1.62, 1.2, -1.35), GOLDC, axis="y", m="Metal")
    m.E((0.42, 0.3, 0.42), (-1.62, 1.38, -1.35), "#cdb47a", m="Fabric")
    for sd in (-1, 1):
        m.E(0.55, (sd * 2.25, 4.75, 2.4), gold, m=gm)                        # corner finials
        x = sd * 2.25
        m.B((0.66, 0.45, 3.5), (x, 1.85, 0.55), gold, m=gm)                  # armrest
        m.E((0.6, 0.26, 3.1), (x, 2.12, 0.6), VELVET, m="Fabric")            # armrest pad
        m.B((0.56, 1.5, 0.56), (x, 1.0, -0.95), gold, m=gm)                  # front support
        m.E(0.58, (x, 2.08, -1.25), gold, m=gm)                              # front finial
        m.E(0.22, (x, 2.1, -1.55), "#36e07a", m="Neon")                      # emerald


def gold_chain(m, b):
    cy = b.cy
    pts = []
    for i in range(9):
        t = i / 8.0
        x = -1.15 + 2.3 * t
        y = cy - 0.05 - 0.8 * (1 - (2 * t - 1) ** 2)
        pts.append((x, y, b.fz(x, y, 0.14)))
    for i in range(8):
        m.seg(pts[i], pts[i + 1], 0.21, GOLDC, kind="E", m="Metal")
    p, n = b.on(m, "C", (0.14, 0.78, 0.78), 0, cy - 1.0, GOLDC, lift=0.22, m="Metal")
    m.add("E", (0.36, 0.12, 0.42), [p[i] + n[i] * 0.09 for i in range(3)], "#ff2448", euler((1, 0, 0), n), m="Neon")


def kitten(m, base):
    x, y, z = base
    fur, pink = "#fbfbff", "#ffb3c7"
    m.E((0.62, 0.56, 0.78), (x, y + 0.27, z + 0.05), fur)
    m.E((0.66, 0.58, 0.58), (x, y + 0.7, z - 0.25), fur)
    for sd in (-1, 1):
        m.W((0.18, 0.3, 0.2), (x + sd * 0.2, y + 1.02, z - 0.24), fur, (0, 180, -sd * 14))
        m.W((0.06, 0.18, 0.1), (x + sd * 0.2, y + 0.99, z - 0.35), pink, (0, 180, -sd * 14))
        m.E((0.1, 0.13, 0.06), (x + sd * 0.13, y + 0.74, z - 0.53), BLACK)
        m.E(0.15, (x + sd * 0.12, y + 0.08, z - 0.3), fur)
    m.E((0.08, 0.06, 0.05), (x, y + 0.65, z - 0.54), pink)
    m.seg((x, y + 0.25, z + 0.42), (x + 0.12, y + 0.6, z + 0.62), 0.13, fur, kind="E")
    m.seg((x + 0.12, y + 0.6, z + 0.62), (x + 0.05, y + 0.85, z + 0.55), 0.12, fur, kind="E")


def build(stage=1):
    m = Model()
    mega = stage == 2
    b = Boss(0.5 if mega else 0.0)
    body_and_face(m, b, mega)
    suit(m, b, mega)
    fedora(m, b, mega)
    cy = b.cy
    if not mega:
        glove_arm(m, b, (1.6, cy - 0.15, -0.2), (2.12, cy - 0.85, -0.6), (2.2, cy - 0.98, -0.72),
                  (2.0, cy - 0.88, -1.0))
        glove_arm(m, b, (-1.6, cy, -0.3), (-2.0, cy - 0.2, -1.15), (-2.05, cy - 0.18, -1.42),
                  (-1.8, cy - 0.02, -1.62), ring=True)
        spat_shoes(m)
        m.fx.append("sparkle")
        return m

    # ---------------------------------------------------------------- Mega: The Godfather
    throne(m)
    gold_chain(m, b)
    # right hand on the gold-knobbed cane
    hx, hz = 1.95, -1.55
    m.C(1.5, 0.14, (hx, 1.08, hz), "#121217", axis="y", m="Foil")
    m.C(0.14, 0.18, (hx, 0.38, hz), GOLDC, axis="y", m="Metal")
    m.E(0.38, (hx, 1.95, hz), GOLDC, m="Metal")
    glove_arm(m, b, (1.55, cy - 0.1, -0.35), (1.92, 2.45, -1.3), (hx, 2.25, hz), (hx - 0.2, 2.3, hz - 0.28),
              ring=True)
    # left hand petting the kitten on the armrest
    kitten(m, (-2.25, 2.24, -0.3))
    glove_arm(m, b, (-1.6, cy + 0.05, -0.2), (-2.0, 3.05, -0.4), (-2.18, 3.28, -0.5), (-1.95, 3.22, -0.78))
    # short legs down to the stand, spat shoes resting on it
    for sd in (-1, 1):
        m.seg((sd * 0.7, 1.35, -0.85), (sd * 0.8, 0.75, -1.45), 0.6, K, kind="E", paint=True)
    spat_shoes(m, z=-1.55, y0=0.38)
    m.fx.append("sparkle")
    return m
