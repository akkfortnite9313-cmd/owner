"""BobbaTurtle - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby mint-green turtle whose shell is a bubble-tea cup: clear cup walls full of milk tea with
brown-sugar streaks and tapioca pearls settled at the bottom, a translucent glass dome lid with a heap of
pearls inside, a fat striped pink straw, pink heart stickers on the cup, a big spotted head with huge eyes
and a happy open mouth, stubby legs with toenails and a little tail.
Mega: Boba Fortress - the cup becomes a castle keep with gold rim bands and sugar-cube battlements, two
mini boba-cup turrets with pennants on neon straws, a glowing neon straw, glowing popping boba (pink,
yellow, mint) heaped between the pearls under the dome, a little gold knight helmet with a pink gem and a
plume of popping boba, and gold leg cuffs.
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

ID = "BobbaTurtle"


# ------------------------------------------------------------------ palette
SKIN, SKIN2, BELLY = "#8ad66c", "#5cae4f", "#eaf7b4"
NAIL = "#fff6dc"
TEA, TEA2, SYRUP = "#dd9d5e", "#c27a3c", "#7a3a14"
PEARL = "#1e100a"
CUPC, RIM = "#f2fbff", "#ffffff"
STRAW, STRAW2 = "#ff6fae", "#ffd1e6"
GOLDC, GOLD2 = "#ffc933", "#e0a419"

CX, CZ = 0.0, 0.6                    # cup axis
CUP_Y0, CUP_Y1, CUP_R = 0.62, 2.45, 1.95
TEA_R = 1.68
DOME_C, DOME_R = (CX, CUP_Y1, CZ), (3.76, 2.0, 3.76)
MOUND_C, MOUND_R = (CX, CUP_Y1, CZ), (3.34, 0.9, 3.34)
HEAD_C, HEAD_R = (0, 2.3, -2.2), (2.75, 2.45, 2.4)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def pearl(m, p, d=0.46, mat="SmoothPlastic"):
    m.E(d, p, PEARL, m=mat)


def cup(m, mega=False):
    """The shell: a clear boba cup full of milk tea, pearls settled at the bottom, a glass dome lid."""
    h = CUP_Y1 - CUP_Y0
    m.C(h, TEA_R * 2, (CX, CUP_Y0 + h / 2, CZ), TEA, axis="y", paint=True)                 # milk tea
    m.C(h - 0.02, CUP_R * 2, (CX, CUP_Y0 + h / 2 - 0.01, CZ), CUPC, axis="y", m="Glass", tr=0.7)
    m.C(0.2, CUP_R * 2 + 0.08, (CX, CUP_Y0 + 0.08, CZ), GOLDC if mega else RIM, axis="y", m="Metal" if mega else "SmoothPlastic")
    m.C(0.26, CUP_R * 2 + 0.2, (CX, CUP_Y1, CZ), GOLDC if mega else RIM, axis="y", m="Metal" if mega else "SmoothPlastic")
    # brown sugar syrup streaks running down the inside of the cup
    for ang, y, L in ((-62, 1.85, 0.9), (62, 1.8, 1.0), (105, 1.9, 0.8), (-110, 1.75, 1.0), (150, 1.85, 0.9),
                      (-155, 1.8, 0.8)):
        x, _, z = cyl_pt(CX, CZ, TEA_R + 0.01, ang, y)
        m.E((0.16, L, 0.16), (x, y, z), SYRUP, (0, -ang, 0))
    # pearls pressed against the cup wall (front hidden by the head)
    rows = [(0.96, (-50, 50, -88, 88, -126, 126, 180)), (1.38, (-68, 68, -106, 106, -150, 150))]
    if mega:
        rows = [(0.98, (-50, 50, -82, 82, -114, 114, -150, 150, 180)), (1.38, (-66, 66, -98, 98))]
    for y, angs in rows:
        for ang in angs:
            pearl(m, cyl_pt(CX, CZ, TEA_R - 0.03, ang, y), 0.44)
    # glass dome lid with a heap of pearls on the tea inside
    m.E(MOUND_R, MOUND_C, TEA2, paint=True)
    heap = [(0, 0, 0.5)] + [(0.78, a, 0.48) for a in (20, 80, 140, 200, 260, 320)] + \
           [(1.36, a, 0.44) for a in (-10, 40, 95, 150, 205, 255, 305)]
    if mega:
        heap = [(0, 0, 0.5)] + [(0.82, a, 0.48) for a in (0, 72, 144, 216, 288)] + [(1.38, a, 0.44) for a in (36, 108, 180, 252, 324)]
    pop = ("#ff5fb8", "#ffe14d", "#6dffb5")
    for i, (r, a, d) in enumerate(heap):
        x, _, z = cyl_pt(CX, CZ, r, a, 0)
        y = MOUND_C[1] + MOUND_R[1] / 2 * math.sqrt(max(0, 1 - (r / (MOUND_R[0] / 2)) ** 2)) + 0.06
        if mega and i % 2 == 1:                              # glowing popping boba between the pearls
            m.E(d, (x, y, z), pop[(i // 2) % 3], m="Neon")
        else:
            pearl(m, (x, y, z), d)
    m.E(DOME_R, DOME_C, "#eef9ff", m="Glass", tr=0.66)


def heart_sticker(m, ang, y, s, color):
    """Flat heart sticker on the outside of the cup wall at angle ang (0 = front)."""
    f = Frame(m, cyl_pt(CX, CZ, CUP_R + 0.03, ang, y), (0, -ang, 0))
    for sd in (-1, 1):
        f.C(0.06, s * 0.6, (sd * s * 0.2, s * 0.1, 0), color, axis="z")
    f.B((s * 0.5, s * 0.5, 0.06), (0, -s * 0.12, 0), color, (0, 0, 45))


def straw(m, mega=False):
    a, b = (0.5, 2.75, 0.75), (1.25, 5.25, 1.55)
    d = 0.56
    col = "#ff4fd8" if mega else STRAW
    m.seg(a, b, d, col, m="Neon" if mega else "SmoothPlastic")
    ax = _norm([b[i] - a[i] for i in range(3)])
    L = math.dist(a, b)
    # collar where the straw goes through the dome, white stripes, dark opening at the top
    t = 0.3
    p = [a[i] + ax[i] * L * t for i in range(3)]
    m.add("C", (0.12, d + 0.24, d + 0.24), p, RIM, euler(ax, (0, 0, 1)))
    for t, w in ((0.72, 0.16), (0.84, 0.16)):
        p = [a[i] + ax[i] * L * t for i in range(3)]
        m.add("C", (w, d + 0.03, d + 0.03), p, "#7cf6ff" if mega else STRAW2, euler(ax, (0, 0, 1)),
              m="Neon" if mega else "SmoothPlastic")
    p = [b[i] + ax[i] * 0.01 for i in range(3)]
    m.add("C", (0.04, d * 0.72, d * 0.72), p, "#9c2a66", euler(ax, (0, 0, 1)))
    return b, ax


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, SKIN, paint=True)
    m.E((1.5, 1.3, 1.4), (0, 1.62, -1.42), SKIN, paint=True)                                # neck
    m.E((1.3, 0.36, 1.3), (0, 1.78, -1.5), SKIN2, (10, 0, 0), paint=True)                   # neck fold
    # pale chin / lower face
    decal(m, "E", (1.7, 0.5, 0.9), HEAD_C, HEAD_R, on_head(0, 1.62), BELLY, sink=0.32, paint=True)
    # darker turtle spots on the head
    for (x, y, s) in ((0.0, 3.42, 0.6), (-0.68, 3.26, 0.42), (0.72, 3.22, 0.46), (-1.18, 2.8, 0.34), (1.2, 2.86, 0.3)):
        decal(m, "E", (s, 0.08, s * 0.8), HEAD_C, HEAD_R, (x - HEAD_C[0], y - HEAD_C[1], -0.45), SKIN2, sink=0.02,
              paint=True)
    for sd in (-1, 1):
        x, y = sd * 0.6, 2.5
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.14, 1.06, iris="#5a3418", look=(0, -0.05), blink=SKIN)
        decal(m, "C", (0.06, 0.52, 0.52), HEAD_C, HEAD_R, on_head(sd * 1.02, 1.98), BLUSH, tr=0.2)
    # nostrils + big happy open mouth with a tongue
    for sd in (-1, 1):
        decal(m, "E", (0.11, 0.05, 0.08), HEAD_C, HEAD_R, on_head(sd * 0.13, 2.04), "#2e5a24", sink=-0.01)
    # wide "D" smile: dark mouth, upper lip line, tongue, and two cheek dimples
    decal(m, "E", (1.0, 0.2, 0.44), HEAD_C, HEAD_R, on_head(0, 1.8), MOUTH, sink=0.07)
    decal(m, "E", (0.5, 0.14, 0.2), HEAD_C, HEAD_R, on_head(0, 1.7), TONGUE, sink=0.0)
    for sd in (-1, 1):
        decal(m, "E", (0.12, 0.06, 0.12), HEAD_C, HEAD_R, on_head(sd * 0.56, 1.9), "#2e5a24", sink=-0.01)


LEGS = [(-1, -0.95, 1.0), (1, -0.95, 1.0), (-1, 1.75, 0.95), (1, 1.75, 0.95)]


def legs(m, mega=False):
    for sd, z, k in LEGS:
        front = z < 0
        hip = (sd * 1.2, 0.85, z + (0.15 if front else -0.15))
        knee = (sd * 1.92, 0.42, z - (0.25 if front else -0.1))
        m.seg(hip, knee, 0.9 * k, SKIN, kind="E", paint=True)
        fx, fz = knee[0] + sd * 0.05, knee[2] - 0.1
        m.E((0.98, 0.46, 1.1), (fx, 0.22, fz), SKIN, paint=True)
        decal(m, "E", (0.32, 0.06, 0.26), (fx, 0.22, fz), (0.98, 0.46, 1.1), (sd * 0.15, 0.6, 0.1), SKIN2, sink=0.02,
              paint=True)
        for t in (-1, 0, 1):
            m.E((0.2, 0.16, 0.2), (fx + t * 0.26, 0.11, fz - 0.5 + abs(t) * 0.07), NAIL)
    # stubby tail and the plastron peeking out under the cup
    m.seg((0, 0.62, 2.3), (0.12, 0.34, 3.05), 0.62, SKIN, kind="E", paint=True)
    m.E((0.34, 0.3, 0.36), (0.15, 0.26, 3.14), SKIN, paint=True)                              # tail tip
    m.E((3.6, 0.5, 3.7), (CX, 0.62, CZ), BELLY, paint=True)


# ------------------------------------------------------------------ Mega pieces
def merlons(m):
    for i in range(10):
        ang = i * 36 + 18
        x, _, z = cyl_pt(CX, CZ, CUP_R + 0.02, ang, 0)
        m.B((0.56, 0.44, 0.32), (x, CUP_Y1 + 0.32, z), "#fff1dc", (0, -ang, 0))


def tower(m, sd):
    """Mini boba-cup turret on the side of the fortress, with crenellations and a neon flag straw."""
    ang = sd * 152
    x, _, z = cyl_pt(CX, CZ, CUP_R + 0.32, ang, 0)
    y0, y1 = 0.3, 3.35
    h = y1 - y0
    m.C(h, 0.92, (x, y0 + h / 2, z), TEA, axis="y")
    m.C(h - 0.02, 1.1, (x, y0 + h / 2, z), CUPC, axis="y", m="Glass", tr=0.6)
    for k, yy in enumerate((0.62, 0.95)):
        a = math.radians(ang + sd * 70 + k * 140)
        pearl(m, (x + math.sin(a) * 0.4, yy, z - math.cos(a) * 0.4), 0.36)
    m.C(0.22, 1.32, (x, y1, z), GOLDC, axis="y", m="Metal")
    for k in range(4):
        a = math.radians(k * 90 + 45)
        m.B((0.3, 0.3, 0.2), (x + math.sin(a) * 0.58, y1 + 0.24, z - math.cos(a) * 0.58), "#fff3df", (0, -(k * 90 + 45), 0))
    # mini neon straw flag pole with a pennant
    m.C(1.3, 0.16, (x, y1 + 0.75, z), "#7cf6ff", axis="y", m="Neon")
    m.W((0.06, 0.5, 0.7), (x + sd * 0.0, y1 + 1.15, z - 0.37), "#ff4fd8", (0, 0, 0))


def armour(m):
    """Little gold knight helmet on the top of the head (forehead plate, crest) with a plume of glowing
    popping boba, and gold cuffs on the legs."""
    hc, hr = (0, 3.32, -2.18), (2.3, 1.2, 2.1)
    m.E(hr, hc, GOLDC, m="Metal")
    m.E((2.38, 0.2, 2.18), (0, 3.0, -2.18), GOLD2, m="Metal")                                   # rim band
    m.E((0.3, 1.3, 2.2), hc, GOLD2, m="Metal")                                                  # crest ridge
    fy = 3.2
    m.E((0.5, 0.34, 0.14), (0, fy, Model.front(hc, hr, 0, fy) - 0.02), "#ff4fd8", (-20, 0, 0), m="Neon")
    for k, (z, d, col) in enumerate(((-2.6, 0.4, "#ff5fb8"), (-2.18, 0.48, "#ffe14d"), (-1.76, 0.42, "#6dffb5"))):
        y = hc[1] + hr[1] / 2 * math.sqrt(max(0, 1 - ((z - hc[2]) / (hr[2] / 2)) ** 2)) + 0.12
        m.E(d, (0, y, z), col, m="Neon")
    for sd, z, k in LEGS:
        front = z < 0
        m.C(0.18, 0.8, (sd * 1.86, 0.5, z - (0.25 if front else -0.1)), GOLD2, r=(0, 0, 90 + sd * 35), m="Metal")


def build(stage=1):
    m = Model()
    mega = stage == 2
    cup(m, mega)
    for ang in (-100, 100):
        heart_sticker(m, ang, 1.88, 0.62, "#ff6fae" if not mega else "#ff4fd8")
    head(m, mega)
    legs(m, mega)
    straw(m, mega)
    if not mega:
        return m

    # ---------------------------------------------------------------- Mega: Boba Fortress
    merlons(m)
    for sd in (-1, 1):
        tower(m, sd)
    armour(m)
    m.fx.append("sparkle")
    return m
