"""Chonkadillo - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a round, chonky periwinkle armadillo - a born digger on the job: banded dome shell with soft
scute bumps and a rim, a cream belly, segmented tail, big pink-lined ears poking out under a yellow
construction hard hat (orange safety band, headlamp), puffy cheeks, freckled snout with a pink nose, a
buck-tooth smile, stubby clawed feet and a little shovel strapped to the side of the shell.
Mega: Dozer-dillo - gold-plated bands with gold rivets and glowing hazard emblems, tank treads with gold
hubs and headlights instead of legs, a yellow bulldozer blade with hazard stripes and push arms, a chrome
exhaust stack puffing smoke on the back, and a gold hard hat with a glowing orange beacon.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403


# ------------------------------------------------------------------ local geometry helpers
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
    if abs(za[0]) > 0.99999:
        a, c = math.atan2(za[0] * xa[1], ya[1]), 0.0
    else:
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

    def seg(self, p0, p1, d, c, kind="C", **kw):
        self.m.seg(self.pt(p0), self.pt(p1), d, c, kind=kind, **kw)


def surf(c, r, d):
    """Point and outward normal on ellipsoid (centre c, diameters r) in direction d from the centre."""
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(md, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
    """Part lying on an ellipsoid surface. E/B: thin axis = local Y = normal. C: cylinder axis = normal."""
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
    """Direction from the ellipsoid centre to its front (-Z) surface point at (x, y)."""
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def surface_line(m, c, r, pts, w, color, sink=0.02):
    """Thin line (mouth, seams) drawn along an ellipsoid's front surface through (x, y) points."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        spin = -math.degrees(math.atan2(y1 - y0, x1 - x0))
        decal(m, "B", (L + w * 0.6, 0.08, w), c, r, fdir(c, r, (x0 + x1) / 2, (y0 + y1) / 2), color, spin=spin,
              sink=sink)


def tube(md, pts, d, color, kind="E", taper=0.0, **kw):
    """Chain of segments through points (curved handles, tails, mustache curls). taper shrinks d per segment."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        md.seg(a, b, max(0.05, d - taper * i), color, kind=kind, **kw)


def cyl_pt(cx, cz, r, ang, y):
    """Point on a vertical circle; ang 0 = front (-Z), positive = toward +X."""
    a = math.radians(ang)
    return (cx + math.sin(a) * r, y, cz - math.cos(a) * r)

ID = "Chonkadillo"


# ------------------------------------------------------------------ palette
SHELL, BAND, SCUTE = "#8a97cf", "#6872a8", "#c9d1f2"
FACE, BELLY, PINKC = "#f6d2b8", "#fde9d8", "#ff9fba"
NOSE, CLAW = "#ff7fa3", "#5a4250"
HAT, HAT2 = "#ffcc3a", "#f0a91a"
GOLDC, GOLD2, STEEL, STEEL2 = "#ffc933", "#e0a419", "#5d6470", "#3c424c"

SHELL_C, SHELL_R = (0, 2.1, 0.35), (3.5, 3.0, 3.7)
HEAD_C, HEAD_R = (0, 1.78, -1.72), (2.15, 1.9, 1.65)
BANDS = (-0.85, -0.2, 0.45, 1.1, 1.75)


def shell_k(z):
    return math.sqrt(max(0.02, 1 - ((z - SHELL_C[2]) / (SHELL_R[2] / 2)) ** 2))


def shell(m, mega=False):
    m.E(SHELL_R, SHELL_C, SHELL, paint=True)
    # soft belly bulging out under the shell rim
    m.E((2.95, 1.5, 3.05), (0, 1.0, 0.35), BELLY, paint=True)
    k = math.sqrt(1 - ((1.3 - SHELL_C[1]) / (SHELL_R[1] / 2)) ** 2)
    m.E((SHELL_R[0] * k + 0.12, 0.26, SHELL_R[2] * k + 0.12), (0, 1.3, SHELL_C[2]), GOLD2 if mega else BAND,
        m="Metal" if mega else "SmoothPlastic", paint=not mega)
    # banded ridges (Mega: gold plated)
    for z in BANDS:
        f = shell_k(z)
        m.E((SHELL_R[0] * f + 0.1, SHELL_R[1] * f + 0.1, 0.46 if mega else 0.36), (0, SHELL_C[1], z), GOLDC if mega else BAND,
            m="Metal" if mega else "SmoothPlastic", paint=not mega)
    # little raised scutes between the bands
    a, b = SHELL_R[0] / 2, SHELL_R[1] / 2
    rows = [(BANDS[i] + BANDS[i + 1]) / 2 for i in range(len(BANDS) - 1)] + [BANDS[0] - 0.36, BANDS[-1] + 0.32]
    for z in rows:
        f = shell_k(z)
        for th in (-62, -24, 24, 62):
            t = math.radians(th)
            d = (a * f * math.sin(t), b * f * math.cos(t), z - SHELL_C[2])
            if mega:   # gold rivets on the armour plates
                p, _ = surf(SHELL_C, SHELL_R, d)
                m.E(0.2, p, GOLD2, m="Metal")
            else:
                decal(m, "E", (0.36, 0.12, 0.3), SHELL_C, SHELL_R, d, SCUTE, sink=0.0, paint=True)
    # segmented tail
    for i, (y, z, d) in enumerate(((1.25, 2.2, 0.62), (1.0, 2.5, 0.52), (0.8, 2.76, 0.42), (0.62, 2.98, 0.32))):
        col = (GOLDC if i == 3 else BAND) if mega else (SHELL if i % 2 == 0 else BAND)
        m.E((d, d, d * 1.15), (0, y, z), col, m="Metal" if mega and i == 3 else "SmoothPlastic",
            paint=not (mega and i == 3))


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, FACE, paint=True)
    # big upright ears
    for sd in (-1, 1):
        m.E((0.56, 0.95, 0.26), (sd * 1.02, 2.55, -1.5), FACE, (0, sd * 10, -sd * 52), paint=True)
        m.E((0.32, 0.62, 0.12), (sd * 1.04, 2.55, -1.63), PINKC, (0, sd * 10, -sd * 52))
    # puffy cheeks, snout, pink nose
    for sd in (-1, 1):
        m.E((0.72, 0.6, 0.5), (sd * 0.62, 1.38, -2.25), FACE, paint=True)
    m.E((0.86, 0.66, 0.95), (0, 1.48, -2.48), FACE, (-8, 0, 0), paint=True)
    m.E((0.42, 0.34, 0.28), (0, 1.58, -2.96), NOSE)
    for sd in (-1, 1):
        m.E((0.08, 0.1, 0.05), (sd * 0.09, 1.56, -3.1), "#8a3a52")
    m.E((0.12, 0.08, 0.05), (-0.08, 1.67, -3.08), WHITE, m="Neon")
    # eyes, blush, happy mouth with one buck tooth
    for sd in (-1, 1):
        x, y = sd * 0.55, 2.06
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 0.74, iris="#3d2410", look=(0, -0.05), blink=FACE)
        decal(m, "C", (0.06, 0.42, 0.42), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.88, 1.6), BLUSH, tr=0.2)
    m.E((0.46, 0.22, 0.2), (0, 1.13, -2.5), MOUTH, (-20, 0, 0))
    m.E((0.26, 0.1, 0.12), (0, 1.07, -2.56), TONGUE, (-20, 0, 0))
    m.B((0.13, 0.12, 0.05), (0.06, 1.2, -2.6), WHITE, (-20, 0, 0))
    for x, y, z in ((-0.3, 1.55, -2.86), (-0.38, 1.4, -2.82), (0.32, 1.5, -2.85)):           # snout freckles
        m.E((0.07, 0.07, 0.04), (x, y, z), "#b07a52")


def legs(m):
    for sd in (-1, 1):
        for z in (-0.75, 1.4):
            x = sd * 1.02
            m.E((0.88, 0.72, 1.0), (x, 0.34, z), FACE, paint=True)
            for t in (-1, 0, 1):
                m.E((0.14, 0.12, 0.24), (x + t * 0.22, 0.17, z - 0.47 + abs(t) * 0.06), CLAW)


def hard_hat(m, x, y, z, w, mega=False):
    """Construction hard hat with a top ridge, a brim and a headlamp (Mega: gold with a hazard beacon)."""
    main, dark = (GOLDC, GOLD2) if mega else (HAT, HAT2)
    mat = "Metal" if mega else "SmoothPlastic"
    dc, dr = (x, y, z), (w * 1.08, w * 0.74, w * 1.1)
    m.E(dr, dc, main, m=mat)
    m.E((w * 0.24, w * 0.78, w * 1.16), (x, y + 0.01, z), dark, m=mat)                       # ridge
    m.E((w * 1.3, 0.12, w * 1.36), (x, y - w * 0.12, z - w * 0.1), main, m=mat)               # brim
    m.C(0.05 + w * 0.1, w * 1.1, (x, y - w * 0.05, z), "#ff7a1a", axis="y")                  # orange safety band
    ly = y + w * 0.12
    lz = Model.front(dc, dr, x, ly) - 0.02
    m.C(0.2, 0.42, (x, ly, lz), "#c9ced8", axis="z", m="Metal")                              # headlamp
    m.C(0.06, 0.3, (x, ly, lz - 0.11), "#fff6b0", axis="z", m="Neon")
    if mega:                                                                                   # spinning beacon
        m.C(0.16, 0.44, (x, y + w * 0.38, z + 0.05), "#3c424c", axis="y")
        m.E((0.4, 0.42, 0.4), (x, y + w * 0.5, z + 0.05), "#ff8a1a", m="Neon")


def shovel(m):
    """Little shovel strapped along the side of the shell (an armadillo is a born digger)."""
    a, b = (1.68, 1.72, -0.5), (1.66, 2.62, 1.05)
    m.seg(a, b, 0.14, "#b5793e", m="Wood")
    ax = _norm([b[i] - a[i] for i in range(3)])
    m.add("C", (0.42, 0.13, 0.13), [b[i] + ax[i] * 0.04 for i in range(3)], "#7a4422",
          euler((0, -ax[2], ax[1]), (1, 0, 0)))                                                  # T-grip
    m.add("E", (0.7, 0.1, 0.52), [a[i] - ax[i] * 0.3 for i in range(3)], "#c3cad6", euler(ax, (1, 0, 0)))
    m.add("C", (0.08, 0.2, 0.2), (1.72, 2.17, 0.27), "#7a4422", euler((1, 0, 0), (0, 1, 0)))   # strap rivet


# ------------------------------------------------------------------ Mega pieces
def treads(m):
    """Two tank tracks instead of legs: rounded track belts, gold wheel hubs, glowing headlights."""
    m.B((2.2, 0.36, 2.3), (0, 0.72, 0.3), STEEL)                                               # chassis / axles
    for sd in (-1, 1):
        x = sd * 1.25
        m.B((0.8, 0.84, 2.7), (x, 0.42, 0.3), STEEL2)
        for z in (-1.05, 1.65):
            m.C(0.8, 0.84, (x, 0.42, z), STEEL2, axis="x")
        for k in range(5):                                                                   # tread cleats on top
            m.B((0.82, 0.08, 0.16), (x, 0.86, -0.75 + k * 0.6), STEEL)
        for z in (-0.95, 0.3, 1.55):
            m.C(0.06, 0.62, (x + sd * 0.41, 0.42, z), STEEL, axis="x")
            m.C(0.08, 0.3, (x + sd * 0.44, 0.42, z), GOLDC, axis="x", m="Metal")
        m.E((0.32, 0.26, 0.12), (x, 0.52, -1.48), "#fff3a0", m="Neon")


def exhaust(m):
    """Chrome exhaust stack on the back of the shell puffing smoke rings."""
    x, z = 0.75, 1.25
    y0 = SHELL_C[1] + SHELL_R[1] / 2 * math.sqrt(max(0, 1 - (x / (SHELL_R[0] / 2)) ** 2 - ((z - SHELL_C[2]) / (SHELL_R[2] / 2)) ** 2))
    m.C(0.3, 0.62, (x, y0, z), STEEL2, axis="y", m="Metal")
    m.C(1.0, 0.36, (x, y0 + 0.6, z), "#c9ced8", axis="y", m="Metal")
    m.C(0.14, 0.46, (x, y0 + 1.1, z), GOLDC, axis="y", m="Metal")
    for k, (dy, d) in enumerate(((1.45, 0.5), (1.85, 0.64), (2.3, 0.8))):
        m.E(d, (x + k * 0.12, y0 + dy, z + k * 0.18), "#d9dde6", tr=0.25 + k * 0.12)


def dozer_blade(m):
    """Bulldozer blade in front of the treads with hazard stripes and push arms."""
    zb = -2.05
    m.B((3.4, 1.0, 0.2), (0, 0.62, zb), "#ffc933", (-12, 0, 0))
    m.B((3.46, 0.14, 0.3), (0, 0.1, zb - 0.1), STEEL, m="Metal")
    m.B((3.46, 0.12, 0.28), (0, 1.12, zb + 0.1), GOLD2, m="Metal")
    for x in (-1.2, -0.4, 0.4, 1.2):
        m.B((0.16, 0.7, 0.05), (x, 0.62, zb - 0.12), "#23232b", (-12, 0, 35))
    for sd in (-1, 1):
        m.seg((sd * 1.25, 0.55, zb + 0.15), (sd * 1.25, 0.5, -1.0), 0.24, STEEL2, m="Metal")


def emblem(m):
    for sd in (-1, 1):
        d = (sd * 1.0, 0.25, -0.1)
        decal(m, "C", (0.08, 0.8, 0.8), SHELL_C, SHELL_R, d, GOLDC, sink=-0.06, m="Metal")
        decal(m, "C", (0.08, 0.5, 0.5), SHELL_C, SHELL_R, d, "#ff8a1a", sink=-0.1, m="Neon")


def grow(m, k):
    """Scale the finished model about the ground origin (keeps the feet on y = 0)."""
    for p in m.parts:
        p["p"] = [v * k for v in p["p"]]
        p["s"] = [v * k for v in p["s"]]


def build(stage=1):
    m = Model()
    mega = stage == 2
    if not mega:
        shell(m)
        head(m)
        legs(m)
        shovel(m)
        hard_hat(m, 0, 2.72, -1.68, 1.4)
        grow(m, 1.08)
        return m

    # ---------------------------------------------------------------- Mega: Dozer-dillo
    shell(m, mega=True)
    head(m, mega=True)
    hard_hat(m, 0, 2.72, -1.68, 1.45, mega=True)
    emblem(m)
    exhaust(m)
    # rivets along the shell rim
    for k in range(10):
        a = math.radians(k * 36 + 18)
        kk = math.sqrt(1 - ((1.3 - SHELL_C[1]) / (SHELL_R[1] / 2)) ** 2)
        m.E(0.16, (math.sin(a) * (SHELL_R[0] * kk / 2 + 0.06), 1.42, SHELL_C[2] - math.cos(a) * (SHELL_R[2] * kk / 2 + 0.06)),
            GOLD2, m="Metal")
    # lift the armadillo onto its treads
    for p in m.parts:
        p["p"][1] += 0.55
    treads(m)
    dozer_blade(m)
    grow(m, 1.08)
    m.fx.append("sparkle")
    return m
