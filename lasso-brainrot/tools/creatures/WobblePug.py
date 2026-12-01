"""WobblePug - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby fawn pug with a big round head, dark velvet muzzle and droopy ears, forehead
wrinkles, huge shiny eyes, a long tongue hanging out, a tight curly tail, a cream chest, stubby
legs with little toenails, a red collar with a gold paw tag and a striped propeller beanie.
Mega: Ace Pilot Pug - leather aviator cap with fur trim and ear flaps (the propeller now spins
on top of it), brass goggles, a long red scarf fluttering behind, little red plane wings with star
roundels and glowing navigation lights, a tail fin and a golden pilot-wings badge.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "WobblePug"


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
FAWN, FAWN2, CREAM, MASK, MASK2 = "#e6c391", "#d9b27c", "#f7e6c4", "#5a3d2c", "#1c120c"
WRINKLE, NAIL = "#b48a58", "#4e3a2c"
RED, GOLDC = "#e63946", "#ffc93a"
BODY_C, BODY_R = (0, 1.85, 0.55), (2.6, 2.1, 3.2)
HEAD_C, HEAD_R = (0, 3.3, -1.15), (2.8, 2.45, 2.35)
MUZ_C, MUZ_R = (0, 2.88, -1.98), (1.72, 1.18, 0.98)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def pug(m, mega=False):
    # body, cream chest/belly, back rolls
    m.E(BODY_R, BODY_C, FAWN, paint=True)
    m.E((2.1, 1.5, 2.8), (0, 1.6, 0.35), CREAM, paint=True)
    for k, z in enumerate((-0.05, 0.3)):
        m.E((2.0 - k * 0.2, 0.12, 0.2), (0, 2.82 - k * 0.04, z), WRINKLE, (8, 0, 0), paint=True)
    # legs + paws with toenails
    for sd in (-1, 1):
        m.E((0.72, 1.35, 0.72), (sd * 0.72, 0.72, -0.4), FAWN, paint=True)
        m.E((0.95, 1.25, 1.3), (sd * 0.88, 1.18, 1.45), FAWN, paint=True)
        m.E((0.66, 0.95, 0.66), (sd * 0.82, 0.52, 1.6), FAWN, paint=True)
        for z in (-0.55, 1.42):
            x = sd * (0.72 if z < 0 else 0.82)
            m.E((0.8, 0.4, 0.92), (x, 0.2, z), CREAM, paint=True)
            for t in (-1, 0, 1):
                m.E((0.12, 0.09, 0.12), (x + t * 0.21, 0.13, z - 0.42 + abs(t) * 0.05), NAIL)
    # head + muzzle + jowls
    m.E(HEAD_R, HEAD_C, FAWN, paint=True)
    m.E(MUZ_R, MUZ_C, MASK, paint=True)
    for sd in (-1, 1):
        m.E((0.72, 0.56, 0.7), (sd * 0.36, 2.5, -2.0), MASK, paint=True)
    decal(m, "E", (0.62, 0.22, 0.32), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0, 3.3), FAWN2, sink=0.06, paint=True)  # nose fold
    # nose
    decal(m, "E", (0.7, 0.4, 0.44), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0, 3.04), MASK2, sink=0.08)
    decal(m, "E", (0.2, 0.06, 0.12), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, -0.13, 3.16), WHITE, sink=-0.13, m="Neon")
    for sd in (-1, 1):
        decal(m, "E", (0.12, 0.06, 0.08), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.15, 2.98), "#0a0604", sink=-0.12)
    # mouth: lip split + smile on the muzzle, tongue hanging out
    surface_line(m, MUZ_C, MUZ_R, [(0, 2.84), (0, 2.66)], 0.06, BLACK, sink=0.0)
    surface_line(m, MUZ_C, MUZ_R, [(-0.5, 2.74), (-0.25, 2.62), (0, 2.6), (0.25, 2.62), (0.5, 2.74)], 0.07, BLACK,
                 sink=0.0)
    tp, tn = decal(m, "E", (0.46, 0.2, 0.7), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0.12, 2.42), TONGUE, sink=0.02)
    decal(m, "B", (0.04, 0.22, 0.4), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0.12, 2.4), "#e0557a", sink=-0.02)
    # eyes, blush, forehead wrinkles
    for sd in (-1, 1):
        x, y = sd * 0.7, 3.46
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 0.96, iris="#5a3214", look=(-sd * 0.12, -0.05),
              blink=FAWN)
        decal(m, "C", (0.06, 0.5, 0.5), HEAD_C, HEAD_R, on_head(sd * 1.12, 2.92), BLUSH, tr=0.2)
    for k, (y, w) in enumerate(((3.98, 0.42), (4.14, 0.5), (4.3, 0.36))):
        surface_line(m, HEAD_C, HEAD_R, [(-w, y - 0.06), (0, y + 0.03), (w, y - 0.06)], 0.07, WRINKLE, sink=0.01)
    # droopy ears (flap + folded tip)
    for sd in (-1, 1):
        m.E((0.82, 1.02, 0.3), (sd * 1.3, 3.85, -1.22), MASK, (8, 0, sd * 42), paint=True)
        m.E((0.6, 0.62, 0.28), (sd * 1.56, 3.42, -1.36), MASK, (12, 0, sd * 12), paint=True)
    # tight curly tail on the rump
    cx, cy, cz = 0.12, 2.98, 1.92
    for i in range(6):
        a = math.radians(-60 + i * 62)
        r = 0.36 - i * 0.035
        m.E(0.44 - i * 0.035, (cx + math.cos(a) * r, cy + math.sin(a) * r, cz + i * 0.04), FAWN if i % 2 else FAWN2,
            paint=True)
    # collar with buckle and a round gold tag with a paw print
    m.E((2.3, 0.34, 2.2), (0, 2.36, -1.02), RED, (22, 0, 0))
    m.B((0.3, 0.32, 0.12), (0.78, 2.18, -1.82), GOLDC, (0, -38, -10), m="Metal")
    m.E((0.44, 0.44, 0.1), (0, 2.02, -2.08), GOLDC, (14, 0, 0), m="Metal")
    m.E((0.16, 0.13, 0.04), (0, 1.98, -2.14), "#b07a10", (14, 0, 0))


def beanie(m, x, y, z, w):
    """Striped propeller beanie: dome, two stripes, brim, post, hub and two crossed twin blades."""
    m.E((w * 1.06, w * 0.7, w * 1.06), (x, y, z), "#3c78ff")
    for i, (col, dy) in enumerate((("#ff4d4d", 0.06), ("#ffd23f", 0.2))):
        k = math.sqrt(max(0.02, 1 - (dy / 0.35) ** 2))
        m.E((w * 1.06 * k + 0.06, w * 0.12, w * 1.06 * k + 0.06), (x, y + w * dy, z), col)
    m.C(0.12, w * 1.12, (x, y - w * 0.1, z), "#ffd23f")
    m.E((w * 0.5, 0.1, w * 0.36), (x, y - w * 0.06, z - w * 0.5), "#ffd23f", (-14, 0, 0))     # little visor
    m.C(w * 0.3, 0.14, (x, y + w * 0.46, z), "#9aa0aa", m="Metal")
    for yaw, col in ((25, "#ff4d4d"), (115, "#3cc8ff")):
        m.B((w * 1.45, 0.07, w * 0.26), (x, y + w * 0.62, z), col, (0, yaw, 6))
    m.E(0.22, (x, y + w * 0.66, z), "#ffd23f")


# ------------------------------------------------------------------ Mega pieces
LEATHER, LEATHER2, FUR = "#7a4a25", "#5c3519", "#f4ead8"


def aviator_cap(m):
    c = (0, 3.72, -1.1)
    m.E((2.92, 1.88, 2.48), c, LEATHER)
    for sd in (-1, 1):
        m.E((0.5, 1.1, 0.95), (sd * 1.38, 3.1, -1.2), LEATHER, (0, 0, sd * 8))            # ear flaps
        m.E((0.2, 0.3, 0.3), (sd * 1.58, 2.7, -1.3), "#c9a24a", m="Metal")                 # snap
    m.E((2.3, 0.4, 0.9), (0, 4.15, -2.05), FUR, (-32, 0, 0), m="Fabric")                    # fur front trim
    m.E((0.14, 1.9, 2.5), (0, 3.74, -1.1), LEATHER2)                                       # centre seam
    return (0, 4.6, -1.1)


def goggles(m):
    gy, gz = 4.0, -2.3
    m.E((2.6, 0.26, 2.3), (0, gy, -1.1), "#3a2a20", (-12, 0, 0))                           # strap around the cap
    for sd in (-1, 1):
        x = sd * 0.5
        f = Frame(m, (x, gy + 0.02, gz - 0.02), (-20, -sd * 10, 0))
        f.C(0.26, 0.82, (0, 0, 0), "#c9a24a", axis="z", m="Metal")
        f.C(0.1, 0.62, (0, 0, -0.12), "#8fd7ff", axis="z", m="Glass", tr=0.25)
        f.E((0.16, 0.1, 0.05), (sd * -0.12, 0.14, -0.17), WHITE, m="Neon")
    m.B((0.3, 0.1, 0.12), (0, gy + 0.04, gz - 0.06), "#c9a24a", m="Metal")


def scarf(m):
    red, red2 = "#e8283c", "#b5142b"
    m.E((2.4, 0.46, 2.3), (0, 2.4, -1.0), red, (22, 0, 0), m="Fabric")
    m.E((0.55, 0.45, 0.42), (-0.62, 2.2, -1.9), red2, m="Fabric")                         # knot
    # long tail fluttering backward along the back
    pts = [(-0.85, 2.35, -1.55), (-1.0, 2.62, -0.75), (-0.8, 2.86, 0.15), (-0.66, 2.8, 1.0), (-0.5, 2.78, 1.85)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 0.36 - i * 0.02, red if i % 2 == 0 else red2, kind="E", m="Fabric")
    for k in (-1, 0, 1):
        m.B((0.07, 0.08, 0.3), (pts[-1][0] + k * 0.1, pts[-1][1], pts[-1][2] + 0.28), WHITE)   # fringe


def plane_wing(m, sd):
    f = Frame(m, (sd * 1.15, 2.05, 0.35), (0, 0, sd * 8))
    f.B((1.7, 0.16, 0.95), (sd * 0.8, 0, 0), "#e63946")
    f.C(1.7, 0.16, (sd * 0.8, 0, -0.475), "#e63946", axis="x")                             # rounded leading edge
    f.E((0.3, 0.17, 0.95), (sd * 1.65, 0, 0), "#e63946")                                   # rounded tip
    f.C(0.04, 0.62, (sd * 0.95, 0.09, 0.0), WHITE, axis="y")                               # roundel
    f.C(0.05, 0.34, (sd * 0.95, 0.1, 0.0), "#2b59d9", axis="y")
    f.E((0.18, 0.16, 0.24), (sd * 1.78, 0, -0.1), "#ff3030" if sd < 0 else "#2bff6a", m="Neon")   # nav light


def big_propeller(m, top):
    x, y, z = top
    m.C(0.4, 0.18, (x, y + 0.15, z), "#9aa0aa", m="Metal")
    m.E((0.42, 0.36, 0.42), (x, y + 0.42, z), RED)                                          # spinner cone
    for k in range(3):
        a = k * 120 + 15
        ar = math.radians(a)
        m.B((0.95, 0.07, 0.28), (x + math.cos(ar) * 0.55, y + 0.38, z - math.sin(ar) * 0.55), "#b8834a", (0, a, 8),
            m="Wood")
        m.B((0.2, 0.08, 0.29), (x + math.cos(ar) * 0.98, y + 0.38, z - math.sin(ar) * 0.98), GOLDC, (0, a, 8))


def badge(m):
    m.E((0.3, 0.3, 0.1), (0.5, 1.7, -1.1), GOLDC, m="Metal")
    for sd in (-1, 1):
        m.E((0.4, 0.14, 0.06), (0.5 + sd * 0.28, 1.74, -1.12), GOLDC, (0, 0, sd * 15), m="Metal")


def build(stage=1):
    m = Model()
    pug(m)
    if stage != 2:
        beanie(m, 0, 4.42, -1.12, 1.85)
        return m

    # ---------------------------------------------------------------- Mega: Ace Pilot Pug
    top = aviator_cap(m)
    goggles(m)
    scarf(m)
    for sd in (-1, 1):
        plane_wing(m, sd)
    big_propeller(m, top)
    badge(m)
    m.fx.append("sparkle")
    return m
