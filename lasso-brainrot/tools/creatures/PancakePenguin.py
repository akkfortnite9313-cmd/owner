"""PancakePenguin - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby navy penguin with a heart-shaped white face, big glossy eyes, a tiny open beak
and a teal knitted scarf, wearing a wobbly stack of three pancakes as a hat - butter pat, maple
syrup pooling on top and dripping down the sides, blueberries and a fork stuck in it. Waves with
one flipper, stands on orange webbed feet.
Mega: King of Breakfast - a six-pancake tower crowned with a golden crown full of glowing gems,
strawberry and butter on top, a glossy syrup cape with drippy hem held by gold clasps, a golden
spatula sceptre and white figure-skates with silver blades and pom-poms.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PancakePenguin"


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
    """Draw a sub-assembly in its own local frame (pivot + rotation)."""

    def __init__(self, md, pivot, rot=(0, 0, 0)):
        self.md, self.o, self.R = md, pivot, _mat(rot)

    def P(self, p):
        v = mul(self.R, list(p))
        return [self.o[i] + v[i] for i in range(3)]

    def add(self, t, s, p, c, r=(0, 0, 0), **kw):
        self.md.add(t, s, self.P(p), c, _to_euler(mm(self.R, _mat(r))), **kw)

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

    def seg(self, p0, p1, d, c, kind="C", **kw):
        self.md.seg(self.P(p0), self.P(p1), d, c, kind=kind, **kw)


# ------------------------------------------------------------------ palette
NAVY, BELLY = "#273352", "#f7f8fc"
BEAK, BEAK2 = "#ffa424", "#f07f12"
SCARF, SCARF2 = "#2ec4b6", "#ffffff"
CAKE, CAKE2, CRUST = "#f2bb68", "#e9aa55", "#b8682a"
SYRUP, BUTTER, BUTTER2 = "#c8650f", "#ffe27a", "#fff3b0"
BERRY, STRAW = "#3d4fc4", "#ff3b5c"
GOLDC = "#ffc93c"
CAPE, CAPE2 = "#e8344e", "#c21f3c"
B_R, W_R = (3.4, 3.9, 3.2), (3.1, 3.6, 3.0)


class Peng:
    def __init__(self, ly):
        self.ly = ly
        self.B_C = (0, 2.05 + ly, 0)
        self.W_C = (0, 1.92 + ly, -0.3)

    def zf(self, x, y):
        """Front (-Z) surface of body + white belly at (x, y)."""
        z = Model.front(self.B_C, B_R, x, y)
        cx, cy, cz = self.W_C
        if ((x - cx) / (W_R[0] / 2)) ** 2 + ((y - cy) / (W_R[1] / 2)) ** 2 < 1:
            z = min(z, Model.front(self.W_C, W_R, x, y))
        return z


def strip(md, p0, p1, w, th, color, n=(0, 0, -1), **kw):
    """Flat ribbon from p0 to p1 lying on a surface with normal n."""
    ya = _norm([p1[i] - p0[i] for i in range(3)])
    xa = _norm(_cross(ya, n))
    L = math.sqrt(sum((p1[i] - p0[i]) ** 2 for i in range(3)))
    c = [(p0[i] + p1[i]) / 2 for i in range(3)]
    md.add("E", (w, L * 1.08, th), c, color, euler(xa, ya), **kw)


def penguin(m, pg, mega):
    ly = pg.ly
    m.E(B_R, pg.B_C, NAVY, paint=True)
    m.E(W_R, pg.W_C, BELLY, paint=True)
    # heart-shaped white face: two round patches around the eyes
    ey = 3.18 + ly
    for sd in (-1, 1):
        x = sd * 0.56
        m.E((1.32, 1.38, 0.6), (x, ey, pg.zf(x, ey) + 0.19), BELLY, paint=True)
    for sd in (-1, 1):
        x = sd * 0.56
        zc = pg.zf(x, ey) + 0.19 - 0.3
        m.eye(x, ey + 0.02, zc + 0.12, 0.95, iris="#2f4a9a", look=(0, -0.05), blink=BELLY)
    # tiny open beak with tongue + nostril dots
    by = 2.62 + ly
    zb = pg.zf(0, by)
    m.E((0.5, 0.32, 0.88), (0, by + 0.12, zb - 0.2), BEAK, (16, 0, 0))
    m.E((0.4, 0.2, 0.56), (0, by - 0.1, zb - 0.1), BEAK2, (-12, 0, 0))
    m.E((0.24, 0.1, 0.26), (0, by - 0.01, zb - 0.22), TONGUE, (-6, 0, 0))
    m.E((0.18, 0.07, 0.12), (-0.1, by + 0.27, zb - 0.38), "#ffe0a8", (14, 0, 0), tr=0.3)
    # blush
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.48, 0.4), pg.B_C, B_R, fdir(pg.B_C, B_R, sd * 1.06, 2.66 + ly), BLUSH, sink=-0.04, tr=0.25)
    # tail
    m.E((0.95, 0.3, 0.85), (0, 0.82 + ly, 1.25), NAVY, (-35, 0, 0), paint=True)
    # flippers: right one waving (broad face forward), left one hanging (broad face sideways)
    d = _norm((0.75, 0.6, -0.22))
    sh = (1.45, 2.5 + ly, -0.05)
    c = [sh[i] + d[i] * 0.62 for i in range(3)]
    m.add("E", (1.5, 0.62, 0.24), c, NAVY, euler(d, (-d[1], d[0], 0)), paint=True)
    m.add("E", (0.6, 0.4, 0.1), [sh[i] + d[i] * 1.0 + (0, 0, -0.1)[i] for i in range(3)], "#3b4a72",
          euler(d, (-d[1], d[0], 0)), paint=True)
    d2 = _norm((-0.42, -1, -0.12))
    sh2 = (-1.5, 2.45 + ly, 0.0)
    c2 = [sh2[i] + d2[i] * 0.6 for i in range(3)]
    m.add("E", (1.45, 0.6, 0.24), c2, NAVY, euler(d2, (0, 0, 1)), paint=True)
    return d, sh, d2, sh2


def scarf(m, pg, mega):
    ly = pg.ly
    sy = 2.25 + ly
    k = math.sqrt(1 - ((sy - pg.B_C[1]) / (B_R[1] / 2)) ** 2)
    rx, rz = B_R[0] * k, B_R[2] * k
    stripe = GOLDC if mega else SCARF2
    # chunky knitted scarf: a loop of fat segments, every third one a stripe
    n_seg = 12
    pts = [(math.cos(i * math.tau / n_seg) * (rx / 2 + 0.02), sy, -0.07 + math.sin(i * math.tau / n_seg) * (rz / 2 + 0.06))
           for i in range(n_seg)]
    for i in range(n_seg):
        col = (stripe if mega else "#eafaf7") if i % 3 == 1 else SCARF
        m.seg(pts[i], pts[(i + 1) % n_seg], 0.42, col, kind="E", m="Fabric")
    kx = -0.62
    kz = pg.zf(kx, sy) - 0.2
    m.E((0.46, 0.4, 0.34), (kx, sy - 0.04, kz + 0.04), SCARF, m="Fabric")
    for k2, (ex, ey) in enumerate(((-0.78, 1.2 + ly), (-1.08, 1.42 + ly))):
        p0 = (kx - 0.02 * k2, sy - 0.15, kz + 0.06)
        p1 = (ex, ey, pg.zf(ex, ey) - 0.08)
        strip(m, p0, p1, 0.42, 0.12, SCARF, m="Fabric")
        t = 0.72
        pm = [p0[i] + (p1[i] - p0[i]) * t for i in range(3)]
        strip(m, [pm[i] - (p1[i] - p0[i]) * 0.05 for i in range(3)], [pm[i] + (p1[i] - p0[i]) * 0.05 for i in range(3)],
              0.43, 0.13, stripe, m="Fabric")
        m.E((0.34, 0.2, 0.16), (p1[0], p1[1] + 0.02, p1[2] + 0.01), stripe if not mega else SCARF, m="Fabric")


def pancake_hat(m, pg, n_cakes, mega):
    ly = pg.ly
    h = Xf(m, (0, 3.92 + ly, 0.05), (-6, 0, 7))
    top = 0.0
    for k in range(n_cakes):
        y = k * 0.38
        dk = 2.05 - k * (0.05 if not mega else 0.07)
        h.E((dk, 0.46, dk), (0, y, 0), CAKE if k % 2 == 0 else CAKE2)
        h.C(0.07, dk * 0.95, (0, y - 0.2, 0), CRUST)
        top = y
    rt = (2.05 - (n_cakes - 1) * (0.05 if not mega else 0.07)) / 2
    h.E((rt * 1.7, 0.2, rt * 1.7), (0, top + 0.17, 0), SYRUP, m="Glass", tr=0.08)
    # syrup drips down the sides
    rnd = random.Random(4)
    angles = (15, 75, 140, 200, 255, 320) if not mega else (10, 60, 115, 170, 225, 280, 330)
    for a in angles:
        L = rnd.uniform(0.35, 0.75) + (0.25 if mega else 0.0)
        ar = math.radians(a)
        rr = rt * 0.95
        x, z = math.cos(ar) * rr, math.sin(ar) * rr
        h.E((0.2, L, 0.16), (x, top + 0.12 - L / 2, z), SYRUP, (0, 90 - a, 0), m="Glass", tr=0.08)
        h.E((0.27, 0.3, 0.24), (x * 1.01, top + 0.1 - L, z * 1.01), SYRUP, (0, 90 - a, 0), m="Glass", tr=0.08)
    return h, top, rt


def topping_stage1(h, top):
    h.E((0.85, 0.08, 0.85), (0.05, top + 0.26, 0.0), BUTTER2)
    h.B((0.62, 0.26, 0.62), (0.05, top + 0.38, 0.0), BUTTER, (0, 25, 0))
    h.E((0.16, 0.3, 0.1), (0.05, top + 0.2, -0.36), BUTTER2)        # melting butter drip
    h.E(0.25, (0.62, top + 0.3, -0.22), BERRY)
    h.E(0.23, (0.32, top + 0.28, 0.52), BERRY)
    h.E(0.22, (-0.55, top + 0.29, 0.3), BERRY)
    h.E((0.42, 0.46, 0.42), (-0.4, top + 0.42, -0.42), STRAW)
    h.E((0.3, 0.07, 0.3), (-0.4, top + 0.66, -0.42), "#3fae49")


def syrup_bottle(m, tip):
    x, y, z = tip[0] - 0.08, tip[1] - 0.35, tip[2] - 0.22
    m.C(0.62, 0.42, (x, y, z), SYRUP, axis="y", m="Glass", tr=0.05)
    m.C(0.26, 0.44, (x, y, z), "#fff4dc", axis="y")
    m.C(0.2, 0.2, (x, y + 0.4, z), SYRUP, axis="y", m="Glass", tr=0.05)
    m.C(0.12, 0.24, (x, y + 0.54, z), "#e63946", axis="y")


def feet(m):
    for sd in (-1, 1):
        x = sd * 0.65
        m.E((0.62, 0.5, 0.62), (x, 0.36, -0.42), NAVY, paint=True)          # stubby leg
        m.E((0.86, 0.3, 1.02), (x, 0.15, -0.72), BEAK)
        m.toes(x, 0.13, -1.18, 0.5, BEAK2, n=3, d=0.28)


# ------------------------------------------------------------------ Mega pieces
def crown_top(h, top, rt):
    yc = top + 0.32
    w = 1.55
    h.C(0.34, w, (0, yc + 0.12, 0), GOLDC, m="Metal")
    h.C(0.08, w * 1.04, (0, yc + 0.27, 0), "#ffe08a", m="Metal")
    gems = ("#ff3d6e", "#3dd6ff", "#7dff6a", "#ff3d6e", "#3dd6ff")
    for i in range(5):
        a = math.radians(-90 + i * 72)
        x, z = math.cos(a) * w * 0.44, math.sin(a) * w * 0.44
        h.E((0.2, 0.62, 0.2), (x, yc + 0.48, z), GOLDC, m="Metal")                       # spike
        h.E(0.17, (x, yc + 0.8, z), gems[i], m="Neon")                                     # gem on its tip
        h.E((0.16, 0.18, 0.1), (math.cos(a) * w * 0.51, yc + 0.12, math.sin(a) * w * 0.51), gems[(i + 2) % 5],
            (0, -math.degrees(a) - 90, 0), m="Neon")                                       # band gem
    # butter + strawberry inside the crown
    h.B((0.55, 0.24, 0.55), (0.0, yc + 0.32, 0.05), BUTTER, (0, 20, 0))
    h.E((0.5, 0.58, 0.5), (0.05, yc + 0.68, 0.05), STRAW)
    h.E((0.36, 0.08, 0.36), (0.05, yc + 0.98, 0.05), "#3fae49")


def sheet(md, top, bot, w_top, w_bot, color, th=0.12, **kw):
    """Trapezoid sheet (box + two flaring wedges) from top to bottom, facing backwards (+Z)."""
    up = _norm([top[i] - bot[i] for i in range(3)])
    n = _norm(_cross((1, 0, 0), up))
    L = math.sqrt(sum((top[i] - bot[i]) ** 2 for i in range(3)))
    c = [(top[i] + bot[i]) / 2 for i in range(3)]
    md.add("B", (w_top, L, th), c, color, euler((1, 0, 0), up), **kw)
    wx = (w_bot - w_top) / 2
    for sd in (-1, 1):
        xa = [sd * v for v in n]
        md.add("W", (th, L, wx), [c[0] + sd * (w_top / 2 + wx / 2), c[1], c[2]], color, euler(xa, up), **kw)
    return up, n


def berry_cape(m, pg):
    """Royal strawberry-velvet cape with a whipped-cream hem and strawberry-seed sparkles."""
    ly = pg.ly
    yt = 2.45 + ly
    m.E((2.3, 0.5, 0.9), (0, yt, 1.42), CAPE2, (-10, 0, 0), m="Fabric")                       # gathered collar
    m.E((2.3, yt + 0.2, 0.34), (0, yt / 2 + 0.05, 1.72), CAPE, (-9, 0, 0), m="Fabric")          # back panel
    for sd in (-1, 1):
        m.E((1.25, yt, 0.3), (sd * 1.12, yt / 2 + 0.1, 1.28), CAPE, (-8, sd * 38, 0), m="Fabric")  # side panels
        m.E(0.34, (sd * 1.12, yt + 0.02, 0.98), GOLDC, m="Metal")                                 # clasps
        m.E(0.16, (sd * 1.12, yt + 0.02, 0.8), STRAW, m="Neon")
    # whipped-cream hem along the bottom edge
    for i in range(7):
        a = math.radians(200 + i * 23.3)
        x, z = math.cos(a) * 1.65, 0.85 - math.sin(a) * 1.0
        m.E((0.5, 0.42, 0.42), (x, 0.24, z), "#fffaf2")


def skates(m):
    for sd in (-1, 1):
        x = sd * 0.68
        m.B((0.09, 0.2, 1.5), (x, 0.13, -0.5), "#e6edf5")
        m.B((0.05, 0.05, 1.42), (x, 0.025, -0.5), "#9ff3ff", m="Neon")
        m.C(0.09, 0.32, (x, 0.26, -1.22), "#e6edf5", axis="x")
        for zz in (-0.95, -0.05):
            m.B((0.14, 0.36, 0.2), (x, 0.38, zz), "#cfd8e4")
        m.E((0.84, 0.82, 1.05), (x, 0.9, -0.42), WHITE)
        m.E((0.66, 0.5, 0.58), (x, 0.74, -0.9), WHITE)
        m.E((0.88, 0.24, 0.92), (x, 1.28, -0.4), SCARF, m="Fabric")
        for k in range(2):
            m.B((0.46, 0.05, 0.06), (x, 0.92 + k * 0.17, -0.9 + k * 0.04), "#9aa3b5", (18, 0, 0))
        m.E(0.3, (x, 1.33, -0.9), SCARF2, m="Fabric")


def spatula(m, tip):
    x, y, z = tip
    p0, p1 = (x, y - 0.55, z), (x + 0.15, y + 1.5, z - 0.1)
    m.seg(p0, p1, 0.14, GOLDC, m="Metal")
    m.E(0.22, p0, GOLDC, m="Metal")
    m.E((0.26, 0.3, 0.26), (x + 0.15, y + 1.5, z - 0.1), "#ff3d6e", m="Neon")                   # ruby collar
    hc = (x + 0.18, y + 1.9, z - 0.12)
    m.B((0.66, 0.72, 0.08), hc, GOLDC, (0, 0, -4), m="Metal")
    m.E((0.66, 0.3, 0.08), (hc[0] - 0.03, hc[1] + 0.36, hc[2]), GOLDC, (0, 0, -4), m="Metal")    # rounded top
    for k in (-1, 1):
        m.B((0.09, 0.44, 0.1), (hc[0] + k * 0.15, hc[1] + 0.05, hc[2]), "#b8860b", (0, 0, -4), m="Metal")


def build(stage=1):
    m = Model()
    mega = stage == 2
    pg = Peng(0.55 if mega else 0.0)
    d, sh, d2, sh2 = penguin(m, pg, mega)
    scarf(m, pg, mega)
    if not mega:
        h, top, rt = pancake_hat(m, pg, 3, False)
        topping_stage1(h, top)
        feet(m)
        syrup_bottle(m, [sh2[i] + d2[i] * 1.32 for i in range(3)])
        return m

    h, top, rt = pancake_hat(m, pg, 6, True)
    crown_top(h, top, rt)
    berry_cape(m, pg)
    skates(m)
    tip = [sh[i] + d[i] * 1.35 for i in range(3)]
    spatula(m, tip)
    m.fx.append("sparkle")
    return m
