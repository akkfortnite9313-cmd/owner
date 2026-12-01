"""LlamaDrama - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a fluffy cream llama with a big head, long banana ears, a wool fringe, a wool collar, rump puffs
and a fluffy wool belly, short chunky legs (wool "pants", fluffy cuffs, hooves), lashy eyes peeking over
pink heart sunglasses slid down the snout, buck teeth and a red/yellow/teal striped saddle blanket draped
over the back with orange pom-pom tassels.
Mega: Diva Llama - on a red-velvet show stage ringed with marquee bulbs and framed by theatre curtains
(gold tie-backs, scalloped valance), a pink feather boa, a gold tiara with a glowing heart jewel, gold-framed
heart glasses, a glam pink hairdo, gold hooves and a purple/gold/pink blanket with gold pom-poms.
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

ID = "LlamaDrama"


# ------------------------------------------------------------------ palette
FUR, FLUFF, SNOUT = "#f4dfbd", "#fff8ec", "#e9c999"
HOOF, INNER = "#6b4a3a", "#ffb7c5"
B_RED, B_YEL, B_TEAL, B_ORANGE = "#e63946", "#ffd23f", "#2ec4b6", "#ff9f1c"
PINK, HOTPINK, GOLDC = "#ff8fc8", "#ff3d8b", "#ffcc33"
PURPLE = "#7b2cbf"

BODY_C, BODY_R = (0, 2.35, 0.55), (2.5, 2.0, 3.2)
HEAD_C, HEAD_R = (0, 4.85, -1.15), (2.05, 1.8, 1.9)
MUZ_C, MUZ_R = (0, 4.42, -1.92), (1.3, 1.0, 1.1)
LEGS = [(-1, -0.35), (1, -0.35), (-1, 1.45), (1, 1.45)]
WOOL_C, WOOL_R = (0, 1.6, 0.55), (2.8, 1.05, 3.0)


def puff(m, p, d, color=FLUFF):
    m.E(d, p, color, paint=True)


def body(m, mega=False):
    m.E(BODY_R, BODY_C, FUR, paint=True)
    # wool: chest, rump and lower flanks
    for p, d in (((0, 2.35, -0.95), 0.95), ((-0.5, 2.0, -0.85), 0.8), ((0.5, 2.0, -0.85), 0.8),
                 ((-0.62, 2.62, 1.9), 0.95), ((0.62, 2.62, 1.9), 0.95), ((0, 2.95, 1.95), 0.9)):
        puff(m, p, d)
    # fluffy tail
    for p, d in (((0, 2.75, 2.3), 0.62), ((0, 2.45, 2.5), 0.56), ((0.05, 2.12, 2.55), 0.46)):
        puff(m, p, d)


def legs(m, mega=False):
    """Short, chunky legs: wool 'pants' at the top, a fluffy cuff and a split hoof."""
    for sd, z in LEGS:
        x = sd * 0.66
        puff(m, (x, 1.42, z), (0.9, 0.86, 0.9))
        m.E((0.62, 1.12, 0.62), (x, 0.82, z), FUR, paint=True)
        puff(m, (x, 0.44, z), (0.82, 0.4, 0.82))
        m.E((0.68, 0.34, 0.82), (x, 0.17, z - 0.06), GOLDC if mega else HOOF, m="Metal" if mega else "SmoothPlastic")


def _inside(p, c, r):
    return sum(((p[i] - c[i]) / (r[i] / 2)) ** 2 for i in range(3)) < 1.0


def blanket(m, mega=False):
    """Striped saddle blanket draped over the back: three nested ellipsoid layers (each a little wider and
    shorter than the last) show as a border, a stripe and a centre band that follow the body's curve. A
    fluffy wool belly hides their lower ends, so the blanket ends in a hem with pom-pom tassels."""
    base, s1, s2 = (B_RED, B_YEL, B_TEAL) if not mega else (PURPLE, GOLDC, "#ff8fc8")
    zc, yc = 0.6, BODY_C[1] + 0.05
    layers = (((BODY_R[0] + 0.16, BODY_R[1] + 0.14, 2.55), base), ((BODY_R[0] + 0.24, BODY_R[1] + 0.2, 1.85), s1),
              ((BODY_R[0] + 0.32, BODY_R[1] + 0.26, 1.15), s2))
    for r, col in layers:
        m.E(r, (0, yc, zc), col, m="Fabric")
    m.E(WOOL_R, WOOL_C, FLUFF, paint=True)                                                    # wool belly
    # pom-poms where the outer layer dips under the wool belly
    r0 = layers[0][0]
    for sd in (-1, 1):
        for dz in (-0.75, 0.0, 0.75):
            z, y, x = zc + dz, yc, 0.0
            while y > 1.2:
                k = 1 - ((y - yc) / (r0[1] / 2)) ** 2 - (dz / (r0[2] / 2)) ** 2
                if k <= 0:
                    break
                x = r0[0] / 2 * math.sqrt(k)
                if _inside((x, y, z), WOOL_C, WOOL_R):
                    break
                y -= 0.03
            m.E((0.36, 0.4, 0.36), (sd * (x + 0.12), y - 0.04, z), GOLDC if mega else B_ORANGE,
                m="Metal" if mega else "Fabric")


def heart(m, x, y, z, s, color, mat="SmoothPlastic", tr=0.0, depth=0.12):
    """Heart shape facing -Z: two round lobes and a diamond point."""
    for sd in (-1, 1):
        m.C(depth, s * 0.6, (x + sd * s * 0.2, y + s * 0.1, z), color, axis="z", m=mat, tr=tr)
    m.B((s * 0.5, s * 0.5, depth), (x, y - s * 0.12, z), color, (0, 0, 45), m=mat, tr=tr)


def sunglasses_heart(m, mega=False):
    y, s = 4.72, 0.74
    frame = GOLDC if mega else WHITE
    for sd in (-1, 1):
        x = sd * 0.47
        z = Model.front(MUZ_C, MUZ_R, x * 0.8, y) - 0.1
        heart(m, x, y, z + 0.04, s * 1.16, frame, mat="Metal" if mega else "SmoothPlastic", depth=0.1)
        heart(m, x, y + 0.01, z - 0.03, s, HOTPINK, mat="Glass", depth=0.1)
        m.E((0.14, 0.07, 0.04), (x - sd * 0.0 + 0.12, y + 0.12, z - 0.09), WHITE, (0, 0, -30), m="Neon", tr=0.2)
        m.seg((sd * 0.86, y + 0.08, z + 0.02), (sd * 0.8, y + 0.18, z + 0.72), 0.07, frame)   # arms into the head
    m.B((0.3, 0.08, 0.08), (0, y + 0.12, Model.front(MUZ_C, MUZ_R, 0, y) - 0.08), frame)


def head(m, mega=False):
    # neck with a wool collar
    m.E((1.34, 1.9, 1.24), (0, 3.7, -0.8), FUR, (-12, 0, 0), paint=True)
    for p, d in (((0, 3.15, -1.25), 1.0), ((-0.55, 3.25, -1.02), 0.88), ((0.55, 3.25, -1.02), 0.88),
                 ((-0.66, 3.45, -0.5), 0.82), ((0.66, 3.45, -0.5), 0.82)):
        puff(m, p, d)
    m.E(HEAD_R, HEAD_C, FUR, paint=True)
    m.E(MUZ_R, MUZ_C, SNOUT, paint=True)
    # llama nose: two slanted nostrils and the split lip
    for sd in (-1, 1):
        decal(m, "E", (0.2, 0.06, 0.1), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.19, 4.36), "#6b4a3a", spin=sd * 35,
              sink=-0.01)
    surface_line(m, MUZ_C, MUZ_R, [(0, 4.28), (0, 4.14)], 0.06, "#6b4a3a", sink=0.0)
    surface_line(m, MUZ_C, MUZ_R, [(-0.34, 4.19), (-0.14, 4.1), (0.14, 4.1), (0.34, 4.19)], 0.06,
                 "#6b4a3a", sink=0.0)
    for sd in (-1, 1):                                                                      # buck teeth
        decal(m, "B", (0.12, 0.06, 0.14), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.075, 4.02), WHITE, sink=-0.0)
    # big eyes with lashes peeking over the heart sunglasses
    for sd in (-1, 1):
        x, y = sd * 0.5, 5.1
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 0.74, iris="#6a3f8f", look=(0, 0.2), lash=True,
              blink=FUR)
        decal(m, "C", (0.06, 0.36, 0.36), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.86, 4.5), BLUSH, tr=0.2)
    sunglasses_heart(m, mega)
    # long banana ears with pink insides
    for sd in (-1, 1):
        m.E((0.46, 1.12, 0.38), (sd * 0.68, 5.82, -0.98), FUR, (0, 0, -sd * 18), paint=True)
        m.E((0.24, 0.74, 0.16), (sd * 0.71, 5.86, -1.15), INNER, (0, 0, -sd * 18))
    # fluffy fringe on top of the head
    for p, d in (((0, 5.7, -1.48), 0.64), ((-0.34, 5.6, -1.62), 0.52), ((0.34, 5.6, -1.62), 0.52),
                 ((0.0, 5.5, -1.86), 0.46), ((-0.12, 5.86, -1.15), 0.56)):
        puff(m, p, d, "#ffd0ea" if mega else FLUFF)            # Mega: glam pink hairdo


# ------------------------------------------------------------------ Mega pieces
def boa(m):
    """Hot-pink feather boa around the neck, both ends trailing down the chest."""
    ring = []
    for i in range(8):
        a = math.radians(-157.5 + i * 45)
        ring.append((math.sin(a) * 0.78, 3.62 + math.cos(a) * 0.12, -0.78 - math.cos(a) * 0.72))
    rnd = random.Random(7)
    for i, p in enumerate(ring[:-1]):
        m.E((0.72, 0.5, 0.62), p, PINK if i % 2 else HOTPINK, (rnd.uniform(-40, 40), rnd.uniform(0, 180), rnd.uniform(-40, 40)),
            m="Fabric")
    for sd in (-1, 1):
        for k, (dx, y, z) in enumerate(((0.66, 3.0, -1.45), (0.74, 2.45, -1.42), (0.8, 1.92, -1.25))):
            m.E((0.66, 0.52, 0.58), (sd * dx, y, z), HOTPINK if k % 2 else PINK,
                (rnd.uniform(-40, 40), rnd.uniform(0, 180), 60 + rnd.uniform(-20, 20)), m="Fabric")


def heart_tiara(m):
    """Gold tiara band hidden in the glam hairdo with a big glowing heart jewel and two side gems."""
    m.C(0.14, 1.3, (0, 5.62, -1.12), GOLDC, r=(0, 0, 90 - 0), m="Metal")
    hz = -1.62
    heart(m, 0, 6.02, hz + 0.05, 0.62, GOLDC, mat="Metal", depth=0.1)
    heart(m, 0, 6.03, hz - 0.01, 0.46, HOTPINK, mat="Neon", depth=0.1)
    for sd in (-1, 1):
        m.E((0.18, 0.22, 0.12), (sd * 0.5, 5.86, -1.45), "#7cf6ff", (0, sd * 30, 0), m="Neon")


def curtains(m):
    """Red velvet theatre curtains pulled aside with gold tie-backs and a swagged valance on a gold rod."""
    zc, top = 1.85, 5.05
    for sd in (-1, 1):
        x = sd * 1.72
        m.E((1.2, 3.1, 0.55), (x - sd * 0.05, 3.6, zc), "#b5121b", m="Fabric")                  # upper drape
        m.E((1.3, 2.1, 0.62), (x + sd * 0.05, 1.33, zc), "#9e0f17", m="Fabric")                 # flared hem on the stage
        m.E((0.8, 0.24, 0.62), (x, 2.2, zc), GOLDC, m="Metal")                                   # tie-back
        m.E((0.22, 0.46, 0.22), (x - sd * 0.38, 1.9, zc - 0.26), GOLDC, m="Metal")               # tassel
    m.C(4.6, 0.18, (0, top + 0.12, zc), GOLDC, axis="x", m="Metal")                              # curtain rod
    for x in (-1.36, 0.0, 1.36):
        m.E((1.54, 0.78, 0.62), (x, top - 0.18, zc - 0.04), "#c8141e", m="Fabric")              # swags
    for x in (-0.68, 0.68):
        m.E(0.26, (x, top - 0.42, zc - 0.28), GOLDC, m="Metal")


def show_stage(m):
    """Little round show stage: gold base, red velvet top and marquee bulbs."""
    m.C(0.2, 4.7, (0, 0.1, 0.4), GOLDC, axis="y", m="Metal")
    m.C(0.2, 4.4, (0, 0.28, 0.4), "#c1121f", axis="y", m="Fabric")
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        m.E(0.24, (math.sin(a) * 2.32, 0.2, 0.4 - math.cos(a) * 2.32), "#fff2a8", m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    legs(m, mega)
    blanket(m, mega)
    head(m, mega)
    if not mega:
        return m

    # ---------------------------------------------------------------- Mega: Diva Llama
    boa(m)
    heart_tiara(m)
    # lift the llama onto a show stage framed by velvet curtains
    for p in m.parts:
        p["p"][1] += 0.38
    show_stage(m)
    curtains(m)
    m.fx.append("sparkle")
    return m
