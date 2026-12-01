"""Breadcat - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a cat that is a loaf of bread ("cat loaf") - a golden sandwich-loaf body with a puffy darker
crust top (scoring slashes, sesame seeds) and a sliced-open back end that shows the soft crumb and its
air pockets, cream crumb paws, a round bun head with a crust hood whose score marks double as tabby
stripes, crusty cat ears with pink insides, big green eyes, whiskers, a breadstick tail and a melting
butter pat on its head.
Mega: Brioche Lion - the house cat grew up into the king of the bakery: a huge lion mane of glossy
brioche rolls framing its face, confident brows, a fresh-from-the-oven glossy loaf whose scoring glows
hot orange with steam curling up, pearl sugar, a lion tail ending in a puffy croissant tuft and a gold
wheat medallion on a red ribbon.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Breadcat"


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
CRUST, CRUST2, LOAF, CRUMB, CRUMB2 = "#c47a33", "#9c5a22", "#e3a65c", "#f8e3b8", "#ecd09a"
SCORE, INNER, WHISK, IRIS = "#f3d394", "#ffb0be", "#6b4a2b", "#58b947"
BUTTER, BUTTER2 = "#ffe36b", "#fff4b0"
# Mega brioche palette
BRI, BRI2, BRI3, BCRUMB = "#c2671f", "#8e4512", "#de8e3c", "#ffe0a0"
HOT, GOLDM, RIBBON = "#ff7a1a", "#ffc93a", "#c8102e"
HEAD_C, HEAD_R = (0, 2.4, -0.55), (3.0, 2.5, 2.55)
CAP_C, CAP_R = (0, 3.12, -0.34), (3.0, 1.66, 2.6)
LOAF_ZC, LOAF_H = 0.8, 1.32
TOP_C, TOP_R = (0, 1.38, 0.8), (3.05, 1.2, 3.25)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def ear(m, base, roll, color, inner, w=1.02, h=1.05, t=0.2):
    """Pointy cat ear: crossed wedge triangles (front + side profile) on a round base, with a pink inner ear."""
    f = Frame(m, base, (8, 0, roll))
    hw = w / 2
    f.E((w * 0.9, 0.5, 0.6), (0, 0.06, 0.04), color, paint=True)                     # rounded ear base
    f.W((t, h, hw), (hw / 2, h / 2, 0), color, (0, -90, 0), paint=True)
    f.W((t, h, hw), (-hw / 2, h / 2, 0), color, (0, 90, 0), paint=True)
    f.W((0.3, h * 0.94, 0.32), (0, h * 0.47, -0.16), color, paint=True)              # side profile (front half)
    f.W((0.3, h * 0.94, 0.32), (0, h * 0.47, 0.16), color, (0, 180, 0), paint=True)  # side profile (back half)
    iw, ih = w * 0.58, h * 0.66
    f.W((0.06, ih, iw / 2), (iw / 4, ih / 2 + 0.12, -t / 2 - 0.02), inner, (0, -90, 0))
    f.W((0.06, ih, iw / 2), (-iw / 4, ih / 2 + 0.12, -t / 2 - 0.02), inner, (0, 90, 0))


def cat_head(m, mega=False):
    crust = BRI if mega else CRUST
    crumb = BCRUMB if mega else CRUMB
    m.E(HEAD_R, HEAD_C, crumb, paint=True)
    m.E(CAP_R, CAP_C, crust, paint=True)                                            # crust "hood"
    # scoring slashes on the forehead crust = tabby stripes
    for x, ln in ((-0.42, 0.46), (0.0, 0.58), (0.42, 0.46)):
        decal(m, "E", (0.15, 0.07, ln), CAP_C, CAP_R, (x, 0.8, -1.0), CRUMB2 if mega else SCORE, sink=0.0)
    for sd in (-1, 1):
        ear(m, (sd * 0.88, 3.66, -0.4), -sd * 17, crust, INNER)
    # face: big eyes, pink nose, :3 mouth, blush, whiskers
    for sd in (-1, 1):
        x, y = sd * 0.68, 2.4
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 1.02, iris=IRIS, look=(-sd * 0.1, -0.05),
              blink=crumb)
        if mega:   # confident brows on the crust edge
            decal(m, "B", (0.5, 0.1, 0.13), HEAD_C, HEAD_R, on_head(sd * 0.7, 3.04), BRI2, spin=sd * 12, sink=-0.02)
    decal(m, "E", (0.34, 0.16, 0.24), HEAD_C, HEAD_R, on_head(0, 1.98), "#ff8ea6", sink=0.02)     # nose
    decal(m, "E", (0.1, 0.05, 0.07), HEAD_C, HEAD_R, on_head(-0.06, 2.02), WHITE, sink=-0.07)     # nose shine
    m.cat_mouth(0, 1.8, Model.front(HEAD_C, HEAD_R, 0, 1.8) - 0.02, 0.52)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.46, 0.46), HEAD_C, HEAD_R, on_head(sd * 1.05, 1.95), BLUSH, tr=0.2)
    for sd in (-1, 1):
        for k, a in enumerate((14, 0, -14)):
            y0 = 1.95 - k * 0.11
            p0 = (sd * 0.72, y0, Model.front(HEAD_C, HEAD_R, sd * 0.72, y0) + 0.06)
            ar = math.radians(a)
            p1 = (p0[0] + sd * math.cos(ar) * 0.9, y0 + math.sin(ar) * 0.9, p0[2] + 0.26)
            m.seg(p0, p1, 0.05, WHISK)


def paws(m, mega=False):
    crumb = BCRUMB if mega else CRUMB
    for sd in (-1, 1):
        x = sd * 0.62
        m.E((0.8, 0.55, 0.92), (x, 0.27, -1.0), crumb, paint=True)
        for t in (-1, 0, 1):
            m.E((0.25, 0.24, 0.24), (x + t * 0.21, 0.13, -1.43 + abs(t) * 0.04), crumb, paint=True)
    # hind haunches + feet peeking out at the sides
    for sd in (-1, 1):
        m.E((0.42, 0.85, 1.15), (sd * 1.33, 0.58, 1.5), BRI3 if mega else LOAF, paint=True)
        m.E((0.6, 0.38, 0.85), (sd * 1.42, 0.19, 1.02), crumb, paint=True)


def loaf(m, mega=False):
    """Sandwich-loaf body: golden crust block with rounded edges, a puffy darker crust top, and a sliced-open
    back end showing the crumb. Mega: glossy brioche with glowing hot scoring and pearl sugar."""
    zc, h = LOAF_ZC, LOAF_H
    side, top, score = (BRI3, BRI, HOT) if mega else (LOAF, CRUST, SCORE)
    m.B((2.8, h, 2.3), (0, h / 2, zc), side, paint=True)
    m.B((2.1, h, 3.0), (0, h / 2, zc), side, paint=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.C(h, 0.7, (sx * 1.05, h / 2, zc + sz * 1.15), side, paint=True)
    m.E(TOP_R, TOP_C, top, paint=True)
    for zz in (0.35, 0.85, 1.32):
        decal(m, "E", (1.3, 0.07, 0.22), TOP_C, TOP_R, (0.0, 0.62, zz), score, spin=-28, sink=0.0,
              m="Neon" if mega else "SmoothPlastic")
    rnd = random.Random(5)
    for _ in range(6):
        d = (rnd.uniform(-1.0, 1.0), 1.0, rnd.uniform(-0.6, 1.2))
        if mega:
            decal(m, "B", (0.13, 0.12, 0.13), TOP_C, TOP_R, d, WHITE, spin=rnd.uniform(0, 90), sink=0.0)   # pearl sugar
        else:
            decal(m, "E", (0.13, 0.05, 0.07), TOP_C, TOP_R, d, "#fff8e8", spin=rnd.uniform(0, 180), sink=-0.01)
    if mega:
        decal(m, "E", (1.3, 0.06, 0.42), TOP_C, TOP_R, (-0.45, 1.0, 0.25), "#f0aa5c", spin=30, sink=0.0)  # egg-wash gloss
    # sliced back end: crumb face with air pockets
    bz = zc + 1.5
    m.B((2.0, h - 0.12, 0.06), (0, h / 2 + 0.02, bz), BCRUMB if mega else CRUMB, paint=True)
    m.C(0.06, 0.62, (-0.72, h / 2 + 0.02, bz), BCRUMB if mega else CRUMB, axis="z", paint=True)
    m.C(0.06, 0.62, (0.72, h / 2 + 0.02, bz), BCRUMB if mega else CRUMB, axis="z", paint=True)
    for x, y in ((-0.6, 0.5), (0.45, 0.82), (-0.1, 0.32), (0.75, 0.42), (-0.25, 0.9)):
        m.E((0.18, 0.13, 0.06), (x, y, bz + 0.03), CRUMB2)


def tail(m, mega=False):
    """Breadstick tail (cylinder segments + round joints = one smooth stick).
    Mega: thicker, ending in a puffy croissant tuft like a lion's tail."""
    pts = [(0.45, 1.05, 2.1), (0.85, 1.5, 2.62), (1.0, 2.2, 2.82), (0.8, 2.85, 2.6), (0.45, 3.1, 2.3)]
    col = BRI if mega else CRUST
    d = 0.46 if mega else 0.44
    for a, b in zip(pts, pts[1:]):
        m.seg(a, b, d, col, kind="C", paint=True)
    for p in pts[1:-1]:
        m.E(d, p, col, paint=True)
    if not mega:
        m.E(d, pts[-1], CRUST2, paint=True)
        return
    # croissant tuft: three curved puffs fanning out of the tail tip
    tip = pts[-1]
    for k, (dx, dy, s) in enumerate(((-0.3, 0.25, 0.62), (0.05, 0.42, 0.7), (0.3, 0.2, 0.58))):
        m.E((s, s * 0.75, s * 0.8), (tip[0] + dx, tip[1] + dy, tip[2] - 0.05), BRI3 if k != 1 else "#eaa252",
            (0, 0, -dx * 70), paint=True)


def butter_pat(m):
    f = Frame(m, (0.3, 3.9, -0.6), (-14, 24, -8))
    f.B((0.74, 0.24, 0.74), (0, 0, 0), BUTTER)
    f.B((0.56, 0.05, 0.56), (0, 0.12, 0), BUTTER2)
    f.E((0.28, 0.5, 0.22), (-0.3, -0.12, -0.36), BUTTER)
    f.E(0.22, (-0.3, -0.4, -0.38), BUTTER)


# ------------------------------------------------------------------ Mega pieces
def brioche_mane(m):
    """Lion mane: two rings of glossy brioche rolls framing the face (open at the chin)."""
    cx, cy = HEAD_C[0], HEAD_C[1] + 0.05
    rings = ((1.74, 1.5, -0.9, 11, 0.0, (0.95, 0.8, 0.72), ("#f2b350", "#e89a35")),
             (2.08, 1.84, -0.5, 10, 0.5, (1.08, 0.9, 0.86), ("#c96d1f", "#b05a18")))
    for rx, ry, z, n, off, size, cols in rings:
        a0, a1 = -48, 228
        for i in range(n):
            a = a0 + (i + off) * (a1 - a0) / (n - 1 + off)
            ar = math.radians(a)
            m.E(size, (cx + math.cos(ar) * rx, cy + math.sin(ar) * ry, z), cols[i % 2], (0, 0, a), paint=True)
    # a few glossy highlights on the front rolls
    for a in (20, 100, 160):
        ar = math.radians(a)
        m.E((0.34, 0.16, 0.1), (cx + math.cos(ar) * 1.82, cy + math.sin(ar) * 1.56 + 0.12, -1.24), "#ffe2b0",
            (0, 0, a - 90))


def medallion(m):
    """Red ribbon around the neck with a gold wheat-sheaf medallion."""
    m.E((2.2, 0.32, 2.05), (0, 1.3, -0.62), RIBBON, m="Fabric")
    m.B((0.16, 0.3, 0.06), (0, 1.16, -1.66), RIBBON, (-10, 0, 0))
    c = (0, 0.98, -1.72)
    m.C(0.14, 0.62, c, GOLDM, axis="z", m="Metal")
    m.C(0.16, 0.42, (c[0], c[1], c[2] - 0.02), "#ffe58a", axis="z", m="Neon")
    for k in (-1, 0, 1):                                   # wheat sheaf: three stalks
        m.add("E", (0.08, 0.3, 0.06), (c[0] + k * 0.08, c[1] + 0.02, c[2] - 0.11), "#b8860b", (0, 0, -k * 22))


def steam(m):
    """Two curls of steam rising from the hot loaf behind the head."""
    for sd, x0 in ((-1, -0.75), (1, 0.6)):
        y0 = 1.95
        pts = [(x0, y0, 1.35), (x0 + sd * 0.25, y0 + 0.55, 1.45), (x0 - sd * 0.05, y0 + 1.05, 1.55)]
        for i, p in enumerate(pts):
            s = 0.55 - i * 0.1
            m.E((s, s * 0.85, s), p, WHITE, tr=0.35 + i * 0.12)


def build(stage=1):
    m = Model()
    if stage != 2:
        loaf(m)
        paws(m)
        cat_head(m)
        tail(m)
        butter_pat(m)
        return m
    # ---------------------------------------------------------------- Mega: Brioche Lion
    loaf(m, mega=True)
    paws(m, mega=True)
    brioche_mane(m)
    cat_head(m, mega=True)
    medallion(m)
    tail(m, mega=True)
    m.fx.append("sparkle")
    return m
