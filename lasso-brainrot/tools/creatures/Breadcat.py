"""Breadcat - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a cat that is a loaf of bread - soft pale crumb sides, a puffy golden crust top with
scoring slashes and sesame seeds, a big round bun head with a crust "hood" (the scoring doubles as
tabby stripes), crusty cat ears, green eyes, whiskers, tucked loaf paws, a breadstick tail and a
melting butter pat on its head.
Mega: Royal Brioche Cat - a glossy fluted brioche body sprinkled with pearl sugar, a whipped-cream
ruff, a dripping strawberry-jam crown with glowing berry gems, two flaky croissant wings and a
braided brioche tail.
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
CRUST, CRUST2, CRUMB, CRUMB2 = "#c47a33", "#9c5a22", "#f8e3b8", "#ecd09a"
SCORE, INNER, WHISK, IRIS = "#f3d394", "#ffb0be", "#6b4a2b", "#58b947"
BUTTER, BUTTER2 = "#ffe36b", "#fff4b0"
# Mega brioche palette
BRI, BRI2, BCRUMB, JAM, JAM2 = "#b9611c", "#8e4512", "#ffe0a0", "#d8163c", "#ff4f74"

HEAD_C, HEAD_R = (0, 2.4, -0.55), (3.0, 2.5, 2.55)
CAP_C, CAP_R = (0, 3.02, -0.34), (2.98, 1.92, 2.6)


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
    for x, ln in ((-0.42, 0.5), (0.0, 0.62), (0.42, 0.5)):
        decal(m, "E", (0.15, 0.07, ln), CAP_C, CAP_R, (x, 0.75, -1.0), CRUMB2 if mega else SCORE, sink=0.0)
    # ears
    for sd in (-1, 1):
        ear(m, (sd * 0.86, 3.62, -0.42), -sd * 17, crust, INNER)
    # face
    for sd in (-1, 1):
        x, y = sd * 0.66, 2.3
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 0.94, iris=IRIS, look=(-sd * 0.1, -0.05),
              blink=crumb)
    decal(m, "E", (0.34, 0.16, 0.24), HEAD_C, HEAD_R, on_head(0, 1.98), "#ff8ea6", sink=0.02)     # nose
    decal(m, "E", (0.1, 0.05, 0.07), HEAD_C, HEAD_R, on_head(-0.06, 2.02), WHITE, sink=-0.07)     # nose shine
    m.cat_mouth(0, 1.8, Model.front(HEAD_C, HEAD_R, 0, 1.8) - 0.02, 0.52)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.5, 0.5), HEAD_C, HEAD_R, on_head(sd * 1.02, 1.98), BLUSH, tr=0.2)
    # whiskers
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
    # hind haunches + feet peeking out at the back
    for sd in (-1, 1):
        m.E((0.55, 1.0, 1.3), (sd * 1.36, 0.62, 1.55), crumb, paint=True)
        m.E((0.6, 0.38, 0.85), (sd * 1.42, 0.19, 1.02), crumb, paint=True)


def loaf(m):
    """Sandwich-loaf body: pale crumb block with rounded edges and a puffy golden crust top."""
    zc, h = 0.8, 1.32
    m.B((2.8, h, 2.3), (0, h / 2, zc), CRUMB, paint=True)
    m.B((2.1, h, 3.0), (0, h / 2, zc), CRUMB, paint=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.C(h, 0.7, (sx * 1.05, h / 2, zc + sz * 1.15), CRUMB, paint=True)
    top_c, top_r = (0, 1.38, zc), (3.05, 1.2, 3.25)
    m.E(top_r, top_c, CRUST, paint=True)
    for zz in (0.35, 0.85, 1.32):
        decal(m, "E", (1.3, 0.07, 0.22), top_c, top_r, (0.0, 0.62, zz), SCORE, spin=-28, sink=0.0)
    rnd = random.Random(5)
    for _ in range(6):
        d = (rnd.uniform(-1.0, 1.0), 1.0, rnd.uniform(-0.6, 1.2))
        decal(m, "E", (0.13, 0.05, 0.07), top_c, top_r, d, "#fff8e8", spin=rnd.uniform(0, 180), sink=-0.01)
    for x, y in ((-0.6, 0.55), (0.45, 0.8), (-0.1, 0.35), (0.75, 0.4)):
        m.E((0.18, 0.14, 0.08), (x, y, zc + 1.5), CRUMB2)                          # air pockets on the back


def breadstick_tail(m):
    pts = [(0.45, 0.95, 2.15), (0.85, 1.45, 2.72), (0.98, 2.2, 2.88), (0.78, 2.82, 2.62), (0.42, 3.02, 2.3)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m.seg(a, b, 0.5 - i * 0.03, CRUST, kind="E", paint=True)
    m.E(0.4, pts[-1], CRUST2, paint=True)
    for i, p in enumerate(pts[1:-1]):
        m.E(0.47 - i * 0.03, p, CRUST, paint=True)
    for a, b in ((pts[1], pts[2]), (pts[2], pts[3])):
        mid = [(a[i] + b[i]) / 2 for i in range(3)]
        d = [b[i] - a[i] for i in range(3)]
        m.add("E", (0.1, 0.5, 0.18), [mid[0] + 0.2, mid[1], mid[2] - 0.12], SCORE, euler(_cross(d, (1, 0, 0)), d))


def butter_pat(m):
    f = Frame(m, (0.3, 3.92, -0.62), (-14, 24, -8))
    f.B((0.74, 0.24, 0.74), (0, 0, 0), BUTTER)
    f.B((0.56, 0.05, 0.56), (0, 0.12, 0), BUTTER2)
    f.E((0.28, 0.5, 0.22), (-0.3, -0.12, -0.36), BUTTER)
    f.E(0.22, (-0.3, -0.4, -0.38), BUTTER)


# ------------------------------------------------------------------ Mega pieces
def brioche_body(m):
    """Round fluted brioche (like a brioche mould) with a glossy dome top and pearl sugar."""
    c = (0, 0.8, 0.85)
    m.E((3.0, 1.6, 3.1), c, BCRUMB, paint=True)
    for i in range(12):
        a = i * math.tau / 12
        m.E((0.62, 1.45, 0.62), (c[0] + math.cos(a) * 1.3, 0.72, c[2] + math.sin(a) * 1.35), "#cf7c30", paint=True)
    top_c, top_r = (0, 1.45, 0.85), (3.2, 1.3, 3.3)
    m.E(top_r, top_c, BRI, paint=True)
    decal(m, "E", (1.4, 0.06, 0.5), top_c, top_r, (-0.4, 1.0, 0.5), "#e09a52", spin=30, sink=0.0)   # egg-wash shine
    rnd = random.Random(11)
    for _ in range(6):
        d = (rnd.uniform(-1.0, 1.0), 1.0, rnd.uniform(-0.3, 1.2))
        decal(m, "B", (0.13, 0.12, 0.13), top_c, top_r, d, WHITE, spin=rnd.uniform(0, 90), sink=0.0)


def royal_collar(m):
    m.E((2.1, 0.34, 1.95), (0, 1.24, -0.62), "#b0102e", m="Fabric")
    m.E((2.16, 0.1, 2.01), (0, 1.38, -0.62), "#f2b632")
    m.E(0.46, (0, 1.0, -1.58), "#ffc93a", m="Metal")                                    # bell
    m.B((0.3, 0.05, 0.06), (0, 0.92, -1.8), "#7a4a00")
    m.E(0.1, (0, 0.82, -1.78), "#7a4a00")
    for sd in (-1, 1):
        m.E((0.2, 0.2, 0.1), (sd * 0.62, 1.24, -1.5), "#ff3d6e", m="Neon")


def jam_crown(m):
    f = Frame(m, (0, 4.0, -0.42), (-8, 0, 0))
    gold = "#ffc93a"
    f.C(0.36, 1.66, (0, 0.02, 0), JAM)
    f.C(0.12, 1.72, (0, -0.15, 0), gold, m="Metal")
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 40)
        px, pz = math.cos(a) * 0.74, math.sin(a) * 0.74
        yaw = -math.degrees(a) - 90
        pf = Frame(m, f.pt((px, 0.18, pz)), (-8, yaw, 0))
        h, hw = (0.62 if i == 2 else 0.5), 0.26
        pf.W((0.16, h, hw), (hw / 2, h / 2, 0), JAM, (0, -90, 0))
        pf.W((0.16, h, hw), (-hw / 2, h / 2, 0), JAM, (0, 90, 0))
        f.E(0.17, (px * 0.98, 0.18 + h + 0.03, pz * 0.98), JAM2)
    for k in (-1, 0, 1):
        a = math.radians(-90 + k * 40)
        f.E((0.22, 0.22, 0.1), (math.cos(a) * 0.86, 0.04, math.sin(a) * 0.86), "#ff9a2e" if k else "#43c6ff", m="Neon",
            r=(0, -math.degrees(a) - 90, 0))
    for x, ln in ((-0.55, 0.42), (0.62, 0.3)):
        f.E((0.17, ln, 0.15), (x, -0.16 - ln / 2, -0.62 + abs(x) * 0.25), JAM)                # jam drips


def croissant_wing(m, sd):
    """Croissant wing: an arc of overlapping puffy segments (fat middle, tapered horns) with dark grooves."""
    f = Frame(m, (sd * 0.9, 1.8, 1.3), (0, -sd * 30, sd * 40))
    R, n = 1.45, 7
    gold, gold2, groove = "#dc8f3e", "#e8a352", "#9a531a"

    def seg(u):
        ph = u * 55
        pr = math.radians(ph)
        x = R * math.sin(pr) + R * math.sin(math.radians(55))
        y = R * (math.cos(pr) - 1) + R * (1 - math.cos(math.radians(55)))
        a = abs(u)
        return sd * x, y, ph, 1.0 - 0.52 * a ** 1.2, 0.9 - 0.45 * a

    for i in range(n):
        u = (i - (n - 1) / 2) / ((n - 1) / 2)
        x, y, ph, hr, dd = seg(u)
        f.E((0.62 - 0.14 * abs(u), hr, dd), (x, y, 0), gold if i % 2 == 0 else gold2, (0, 0, -sd * ph), paint=True)
        if i < n - 1:
            u2 = (i + 0.5 - (n - 1) / 2) / ((n - 1) / 2)
            x, y, ph, hr, dd = seg(u2)
            f.E((0.08, hr * 0.9, dd * 0.9), (x, y, 0), groove, (0, 0, -sd * ph))


def braid_tail(m):
    pts = [(0.4, 0.95, 2.2), (0.8, 1.5, 2.7), (0.95, 2.2, 2.85), (0.72, 2.85, 2.6), (0.35, 3.05, 2.3)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        mid = [(a[k] + b[k]) / 2 for k in range(3)]
        for s in (-1, 1):
            off = 0.12 * s
            m.seg((a[0] + off, a[1], a[2]), (mid[0] - off, mid[1], mid[2]), 0.36, BRI if s > 0 else "#d4823a",
                  kind="E", paint=True)
    m.E(0.42, pts[-1], BRI2, paint=True)


def build(stage=1):
    m = Model()
    if stage != 2:
        loaf(m)
        paws(m)
        cat_head(m)
        breadstick_tail(m)
        butter_pat(m)
        return m

    # ---------------------------------------------------------------- Mega: Royal Brioche Cat
    brioche_body(m)
    paws(m, mega=True)
    cat_head(m, mega=True)
    royal_collar(m)
    jam_crown(m)
    for sd in (-1, 1):
        croissant_wing(m, sd)
    braid_tail(m)
    m.fx.append("sparkle")
    return m
