"""Camelamp - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a tan chibi camel whose hump is a golden genie lamp (lid with knob, spout pointing back, loop
handle, ruby and sapphire gems) puffing a curly lavender smoke wisp, sitting on a plush purple saddle cloth
that hugs the back (gold inset line, teal diamond medallions, teal tassels on the hem); a smooth arched neck
with a pale throat, big heavy-lidded lashy eyes, droopy split lips with a little smile, a red fez with a
black tassel, knobbly legs with padded two-toed feet and a tufted tail.
Mega: Genie Camel - kneeling on a magic carpet (gold border, medallion, curled front edge, gold tassels)
that floats on a little genie cloud, a teal turban with a ruby brooch and a feather plume, gold hoop
earrings, a jewelled gold collar, gold anklets, a bigger lamp, a glowing genie smoke swirl and a
magenta/gold saddle cloth with glowing ruby medallions.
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

ID = "Camelamp"


# ------------------------------------------------------------------ palette
TAN, TAN2, CREAM = "#e3ae6a", "#c98f4c", "#f6d9a6"
DARK = "#5a3a22"
GOLDC, GOLD2, GOLD3 = "#ffc933", "#e0a419", "#fff0a0"
FEZ, FEZ2 = "#d7263d", "#a3172b"
SMOKE, SMOKE2 = "#b78bff", "#7fe3ff"
CLOTH, CLOTH2 = "#5b2a86", "#2ec4b6"
RUBY, SAPPH = "#ff2e63", "#3cc8ff"

BODY_C, BODY_R = (0, 2.3, 0.5), (2.3, 1.9, 3.1)
HEAD_C, HEAD_R = (0, 4.8, -1.6), (1.98, 1.72, 1.9)
MUZ_C, MUZ_R = (0, 4.42, -2.42), (1.4, 1.1, 1.28)
LEGS = [(-1, -0.4), (1, -0.4), (-1, 1.42), (1, 1.42)]


def body(m, mega=False):
    m.E(BODY_R, BODY_C, TAN, paint=True)
    m.E((1.8, 1.0, 2.5), (0, 1.75, 0.45), CREAM, paint=True)                               # belly
    # neck arching forward and up, shaggy throat fur
    m.seg((0, 2.55, -0.55), (0, 4.45, -1.55), 1.12, TAN, kind="E", paint=True)
    m.seg((0, 2.7, -0.95), (0, 4.0, -1.75), 0.62, CREAM, kind="E", paint=True)               # pale throat
    # tail with a dark tuft
    m.seg((0, 2.6, 2.0), (0.08, 1.85, 2.3), 0.2, TAN, kind="E", paint=True)
    m.E((0.3, 0.45, 0.3), (0.1, 1.68, 2.34), DARK, paint=True)


def legs(m):
    """Chibi camel legs: knobbly knees and big two-toed padded feet."""
    for sd, z in LEGS:
        x = sd * 0.62
        m.E((0.7, 1.1, 0.7), (x, 1.22, z), TAN, paint=True)
        m.E((0.5, 0.86, 0.5), (x, 0.52, z), TAN, paint=True)
        m.E((0.8, 0.3, 0.95), (x, 0.15, z - 0.12), CREAM, paint=True)
        m.B((0.05, 0.2, 0.3), (x, 0.18, z - 0.48), TAN2)
        for t in (-1, 1):                                                                      # toenails
            m.E((0.16, 0.12, 0.12), (x + t * 0.17, 0.12, z - 0.55), DARK)


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, TAN, paint=True)
    m.E(MUZ_R, MUZ_C, CREAM, paint=True)
    # droopy split upper lip + floppy lower lip
    for sd in (-1, 1):
        m.E((0.66, 0.46, 0.54), (sd * 0.3, 4.08, -2.9), CREAM, (0, 0, sd * 10), paint=True)
    m.E((0.76, 0.3, 0.5), (0, 3.83, -2.76), TAN2, (12, 0, 0), paint=True)
    for sd in (-1, 1):                                                                       # nostril slits
        decal(m, "E", (0.26, 0.06, 0.08), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.27, 4.58), DARK, spin=-sd * 50,
              sink=-0.01)
    m.smile(0, 3.97, -3.03, 0.44, color=DARK)
    # big sleepy eyes with heavy lids and long lashes
    for sd in (-1, 1):
        x, y = sd * 0.56, 5.02
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.13, 0.8, iris="#3b2a1a", look=(0, -0.1), lid=TAN,
              lash=True, blink=TAN)
        decal(m, "C", (0.06, 0.4, 0.4), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.86, 4.55), BLUSH, tr=0.2)
    # little rounded ears
    for sd in (-1, 1):
        m.E((0.32, 0.52, 0.24), (sd * 0.95, 5.4, -1.35), TAN, (0, 0, -sd * 42), paint=True)
        m.E((0.17, 0.32, 0.1), (sd * 0.97, 5.39, -1.46), "#f2a3a3", (0, 0, -sd * 42))


def fez(m):
    f = Frame(m, (0.14, 5.5, -1.62), (-6, 0, -10))
    f.C(0.62, 0.95, (0, 0.3, 0), FEZ)
    f.C(0.08, 0.84, (0, 0.63, 0), FEZ2)
    f.C(0.08, 0.98, (0, 0.06, 0), FEZ2)
    f.E(0.12, (0, 0.68, 0), BLACK)
    f.add("C", (0.5, 0.05, 0.05), (0.22, 0.6, -0.05), BLACK, (0, 0, -60))                   # tassel cord
    f.E((0.18, 0.4, 0.18), (0.44, 0.38, -0.07), BLACK, (0, 0, 8))


LAMP_C = (0, 3.55, 0.45)


def lamp(m, mega=False):
    """The hump: a golden genie lamp with a lid, a spout pointing back and a handle at the front."""
    x, y, z = LAMP_C
    k = 1.12 if mega else 1.0
    m.C(0.28, 1.05 * k, (x, y - 0.42 * k, z), GOLD2, axis="y", m="Metal")                   # foot
    m.E((1.72 * k, 0.95 * k, 2.05 * k), (x, y, z), GOLDC, m="Metal")                         # bowl
    m.E((1.76 * k, 0.12, 2.09 * k), (x, y - 0.05, z), GOLD2, m="Metal")                      # rim band
    m.C(0.14, 0.9 * k, (x, y + 0.42 * k, z), GOLD2, axis="y", m="Metal")
    m.E((0.8 * k, 0.5 * k, 0.8 * k), (x, y + 0.56 * k, z), GOLDC, m="Metal")                # lid
    m.E(0.26 * k, (x, y + 0.86 * k, z), GOLD3, m="Metal")                                    # knob
    # spout curving up and back
    sp = [(x, y + 0.05, z + 0.85 * k), (x, y + 0.3, z + 1.45 * k), (x, y + 0.62, z + 1.85 * k)]
    m.seg(sp[0], sp[1], 0.46 * k, GOLDC, kind="E", m="Metal")
    m.seg(sp[1], sp[2], 0.3 * k, GOLDC, kind="E", m="Metal")
    ax = _norm([sp[2][i] - sp[1][i] for i in range(3)])
    tip = tuple(sp[2][i] + ax[i] * 0.1 for i in range(3))
    m.add("C", (0.1, 0.32 * k, 0.32 * k), tip, GOLD2, euler(ax, (1, 0, 0) if abs(ax[0]) < 0.9 else (0, 1, 0)), m="Metal")
    # loop handle at the front
    hp = [(x, y + 0.25, z - 0.85 * k), (x, y + 0.38, z - 1.2 * k), (x, y + 0.05, z - 1.38 * k), (x, y - 0.2, z - 1.1 * k)]
    tube(m, hp, 0.16, GOLDC, m="Metal")
    # gems
    for sd in (-1, 1):
        m.E((0.12, 0.3, 0.3), (sd * 0.86 * k, y + 0.05, z), RUBY, m="Neon")
    m.E((0.24, 0.24, 0.12), (x, y + 0.1, z - 1.02 * k), SAPPH, m="Neon")
    return tip


def _inside(p, c, r):
    return sum(((p[i] - c[i]) / (r[i] / 2)) ** 2 for i in range(3)) < 1.0


def saddle(m, mega=False):
    """Plush saddle cloth under the lamp: nested ellipsoid layers that hug the back (purple with a gold inset
    line), diamond medallions on the flanks and tassels hanging from the hem."""
    base, line, tas = (CLOTH, GOLDC, CLOTH2) if not mega else ("#8a1fb8", GOLDC, GOLDC)
    yc, zc = 2.45, 0.45
    layers = (((2.44, 1.8, 2.5), base), ((2.5, 1.84, 2.0), line), ((2.56, 1.88, 1.7), base))
    for r, col in layers:
        m.E(r, (0, yc, zc), col, m="Fabric")
    for sd in (-1, 1):
        decal(m, "B", (0.46, 0.06, 0.46), (0, yc, zc), layers[2][0], (sd, 0.05, 0), CLOTH2 if not mega else RUBY,
              spin=45, sink=-0.01, m="Neon" if mega else "Fabric")
    r0 = layers[0][0]
    for sd in (-1, 1):
        for dz in (-0.8, 0.0, 0.8):
            z, y, x = zc + dz, yc, 0.0
            while y > 1.4:
                k = 1 - ((y - yc) / (r0[1] / 2)) ** 2 - (dz / (r0[2] / 2)) ** 2
                if k <= 0:
                    break
                x = r0[0] / 2 * math.sqrt(k)
                if _inside((x, y, z), BODY_C, BODY_R):
                    break
                y -= 0.03
            m.E((0.2, 0.34, 0.2), (sd * (x + 0.02), y - 0.12, z), tas, m="Metal" if mega else "Fabric")


def smoke(m, tip, mega=False):
    pts = [(0.0, 0.2, 0.04, 0.26), (0.1, 0.46, 0.04, 0.36), (0.12, 0.78, -0.02, 0.46), (-0.04, 1.08, -0.1, 0.54),
           (-0.24, 1.38, -0.16, 0.6), (-0.16, 1.72, -0.22, 0.58), (0.14, 1.92, -0.26, 0.5), (0.36, 1.74, -0.28, 0.36)]
    if mega:
        pts = [(0.0, 0.22, 0.04, 0.3), (0.12, 0.52, 0.04, 0.42), (0.14, 0.88, -0.02, 0.54), (-0.06, 1.22, -0.1, 0.64),
               (-0.3, 1.56, -0.18, 0.7), (-0.2, 1.96, -0.26, 0.68), (0.18, 2.2, -0.3, 0.58), (0.46, 2.0, -0.32, 0.42),
               (0.4, 1.74, -0.32, 0.28)]
    for i, (dx, dy, dz, d) in enumerate(pts):
        col = SMOKE if i % 2 == 0 else (SMOKE2 if mega else "#e2c4ff")
        glow = mega and i % 3 == 1
        m.E(d, (tip[0] + dx, tip[1] + dy, tip[2] + dz), col, m="Neon" if glow else "SmoothPlastic",
            tr=0.1 if glow else 0.18)


# ------------------------------------------------------------------ Mega pieces
def turban(m):
    f = Frame(m, (0, 5.42, -1.55), (-8, 0, 0))
    f.E((2.1, 1.05, 2.05), (0, 0.3, 0), CLOTH2, m="Fabric")                                 # big round wrap
    f.E((2.12, 0.3, 2.06), (0, 0.32, 0), "#7ff0e4", (0, 0, 16), m="Fabric")                 # crossing folds
    f.E((1.9, 0.28, 1.86), (0, 0.55, 0.02), "#7ff0e4", (0, 0, -18), m="Fabric")
    f.E((1.2, 0.7, 1.2), (0, 0.78, 0.08), CLOTH2, m="Fabric")
    f.C(0.1, 0.56, (0, 0.42, -1.02), GOLDC, axis="z", m="Metal")                            # brooch
    f.E((0.32, 0.38, 0.14), (0, 0.42, -1.08), RUBY, m="Neon")
    f.seg((0, 0.62, -0.98), (0.14, 1.35, -0.8), 0.24, WHITE, kind="E")                      # feather plume
    f.seg((0.14, 1.3, -0.8), (0.3, 1.66, -0.62), 0.17, "#fff3c4", kind="E")


def carpet(m):
    """Flying carpet hovering above the ground: gold fringe border, medallion, curled front edge."""
    y = 0.62
    m.B((3.5, 0.12, 4.5), (0, y, 0.35), GOLDC, m="Fabric")
    m.B((3.2, 0.16, 4.2), (0, y + 0.03, 0.35), "#b5179e", m="Fabric")
    m.B((2.5, 0.04, 3.5), (0, y + 0.115, 0.35), "#7209b7", m="Fabric")
    m.B((0.9, 0.06, 0.9), (0, y + 0.13, 1.85), GOLDC, (0, 45, 0), m="Fabric")
    m.C(3.4, 0.34, (0, y + 0.14, -1.95), "#b5179e", axis="x", m="Fabric")                  # curled front edge
    m.C(3.42, 0.2, (0, y + 0.3, -1.98), GOLDC, axis="x", m="Fabric")
    for sx in (-1, 1):
        for zz in (-1.95, 2.6):
            m.E((0.24, 0.34, 0.24), (sx * 1.78, y - 0.12, zz), GOLDC, m="Metal")
    # a little genie cloud under the carpet holds it up (and keeps the model standing on the ground)
    for p, d in (((0, 0.26, 0.35), (1.7, 0.52, 2.2)), ((-0.62, 0.42, -0.3), (0.95, 0.62, 0.95)),
                 ((0.6, 0.42, 1.0), (0.95, 0.62, 0.95)), ((0.1, 0.45, 1.75), (0.8, 0.5, 0.8))):
        m.E(d, p, "#e9d8ff", tr=0.25)


def folded_legs(m):
    for sd in (-1, 1):
        m.E((0.62, 0.55, 1.5), (sd * 0.82, 0.98, 1.3), TAN, paint=True)                    # hind legs tucked
        m.E((0.6, 0.55, 1.4), (sd * 0.7, 0.98, -0.75), TAN, paint=True)                    # front legs folded
        m.E((0.52, 0.42, 0.56), (sd * 0.72, 1.02, -1.45), TAN2, paint=True)                # knee
        m.E((0.75, 0.3, 0.9), (sd * 0.66, 0.9, -1.85), CREAM, paint=True)                  # foot poking out
        m.C(0.16, 0.5, (sd * 0.72, 1.14, -1.2), GOLDC, axis="z", m="Metal")               # gold anklet


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    head(m, mega)
    saddle(m, mega)
    tip = lamp(m, mega)
    if not mega:
        legs(m)
        fez(m)
        smoke(m, tip)
        return m

    # ---------------------------------------------------------------- Mega: Genie Camel on a magic carpet
    turban(m)
    for sd in (-1, 1):                                                                       # gold hoop earrings
        m.add("C", (0.06, 0.34, 0.34), (sd * 0.99, 4.93, -1.5), GOLDC, (0, 90 - sd * 45, 0), m="Metal")
    smoke(m, tip, mega=True)
    # jewelled gold collar around the neck
    m.E((1.3, 0.24, 1.3), (0, 3.12, -0.85), GOLDC, (-28, 0, 0), m="Metal")
    for p, col in (((0, 2.83, -1.41), RUBY), ((-0.4, 2.9, -1.28), SAPPH), ((0.4, 2.9, -1.28), SAPPH)):
        m.E((0.24, 0.26, 0.16), p, col, (-28, 0, 0), m="Neon")
    # sit the camel down onto the carpet (lower everything built so far), then add carpet + folded legs
    for p in m.parts:
        p["p"][1] -= 0.62
    carpet(m)
    folded_legs(m)
    m.fx.append("sparkle")
    return m
