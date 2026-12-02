"""Cactoni - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: Cactoni Spikolini - a cheerful Italian saguaro: ribbed green body in a terracotta pot painted
with Amalfi lemons, two saguaro arms bent upward (one with a pink flower), spine clusters, big eyes
under bushy brows, a curly handlebar mustache, a happy smile, a red neckerchief and a straw boater hat
with a red ribbon.
Mega: Gondoliere Spikolini - he left the pot and stands in his own little gondola (black lacquer hull,
gold trim, a silver prow comb, a red velvet seat and a glowing lantern), wearing a red-and-white striped
gondolier shirt and a boater with a gold band and long ribbon tails. He serenades with an open "O"
mouth, holds a long oar, and glowing cactus flowers bloom on his arms and hat.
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
STRAW, STRAW2, RIBBON = "#f2d38a", "#d9b56a", "#d62828"
LEMON, LEAF = "#ffe14d", "#3aa655"
HULL, HULL2, GOLDM, VELVET = "#1d1b26", "#2e2a3a", "#ffc93a", "#b3122e"
BODY_C0, BODY_R = (0, 2.75, 0), (2.1, 3.4, 2.0)


def radial(m, kind, size, a, r, y, color, **kw):
    """Part on a vertical ring: local X points radially outward at angle a (deg, 270 = front)."""
    ar = math.radians(a)
    m.add(kind, size, (math.cos(ar) * r, y, math.sin(ar) * r), color, (0, -a, 0), **kw)


class Cactus:
    """The cactus character, lifted by dy (the pot or gondola it stands in)."""

    def __init__(self, m, dy, mega=False):
        self.m, self.dy, self.mega = m, dy, mega
        self.c = (0, BODY_C0[1] + dy, 0)

    def on_body(self, x, y):
        return fdir(self.c, BODY_R, x, y + self.dy)

    def front(self, x, y):
        return Model.front(self.c, BODY_R, x, y + self.dy)

    def body(self):
        m, dy = self.m, self.dy
        m.E(BODY_R, self.c, G, paint=True)
        for a in (335, 20, 65, 110, 155, 200):
            radial(m, "E", (0.5, 3.0, 0.5), a, 0.84, 2.72 + dy, G2, paint=True)
        spots = [(335, 3.4), (20, 2.4), (155, 3.0), (200, 2.2), (226, 1.6), (314, 1.65)]
        for a, y in spots:
            ar = math.radians(a)
            k = math.sqrt(max(0.05, 1 - ((y - BODY_C0[1]) / 1.7) ** 2))
            r = 1.04 * k
            p = (math.cos(ar) * r, y + dy, math.sin(ar) * r)
            m.E(0.14, p, SPINE)
            for s in (-1, 1):
                m.add("B", (0.32, 0.035, 0.035), (p[0] + math.cos(ar) * 0.14, p[1] + s * 0.05,
                                                  p[2] + math.sin(ar) * 0.14), SPINE, (0, -a, s * 25))

    def arms(self):
        """Saguaro arms bent upward: smooth tubes (cylinders + round joints) with a rib line and spines."""
        m, dy = self.m, self.dy
        if self.mega:   # right arm raised in song, left arm holds the oar out front
            arms = [((0.8, 2.05), (1.6, 2.0, 0.0), (1.72, 3.35, -0.1)),
                    ((-0.8, 1.85), (-1.5, 1.85, -0.45), (-1.62, 2.65, -0.75))]
        else:
            arms = [((0.8, 2.05), (1.58, 2.0, 0.0), (1.66, 3.25, 0.0)),
                    ((-0.8, 1.8), (-1.46, 1.78, 0.0), (-1.52, 2.6, 0.0))]
        tips = []
        for (sx, sy), el, tip in arms:
            sh = (sx * 0.9, sy + dy, el[2] * 0.3)
            el = (el[0], el[1] + dy, el[2])
            tip = (tip[0], tip[1] + dy, tip[2])
            m.seg(sh, el, 0.6, G, kind="C", paint=True)
            m.E(0.6, el, G, paint=True)
            m.seg(el, tip, 0.58, G, kind="C", paint=True)
            m.E(0.58, tip, G3, paint=True)
            # rib line down the front of the upright part
            a = (el[0], el[1] + 0.1, el[2] - 0.27)
            b = (tip[0], tip[1] - 0.05, tip[2] - 0.27)
            m.seg(a, b, 0.07, G2, paint=True)
            tips.append(tip)
            sp = (tip[0] + (0.29 if tip[0] > 0 else -0.29), tip[1] - 0.35, tip[2])
            m.E(0.11, sp, SPINE)
        return tips

    def flower(self, p, glow=False, s=1.0):
        m = self.m
        for k in range(5):
            a = math.radians(k * 72)
            m.E((0.3 * s, 0.14 * s, 0.22 * s), (p[0] + math.cos(a) * 0.15 * s, p[1], p[2] + math.sin(a) * 0.15 * s),
                "#ff5fa8" if glow else "#ff6fb5", (0, -math.degrees(a), 0), m="Neon" if glow else "SmoothPlastic")
        m.E(0.16 * s, (p[0], p[1] + 0.05 * s, p[2]), "#ffe14d", m="Neon" if glow else "SmoothPlastic")

    def face(self):
        m, mega = self.m, self.mega
        for sd in (-1, 1):
            x, y = sd * 0.47, 3.3
            m.eye(x, y + self.dy, self.front(x, y) + 0.12, 0.88, iris="#2b5f2b", look=(-sd * 0.1, 0), blink=G)
            decal(m, "B", (0.6, 0.15, 0.16), self.c, BODY_R, self.on_body(sd * 0.5, 3.86), STACHE, spin=sd * 14,
                  sink=-0.02)
            decal(m, "C", (0.06, 0.4, 0.4), self.c, BODY_R, self.on_body(sd * 0.76, 2.96), BLUSH, tr=0.2)
        # handlebar mustache: two lobes and curled tips
        for sd in (-1, 1):
            decal(m, "E", (0.62, 0.3, 0.34), self.c, BODY_R, self.on_body(sd * 0.27, 2.78), STACHE, spin=-sd * 12,
                  sink=0.06)
            p0 = list(surf(self.c, BODY_R, self.on_body(sd * 0.56, 2.84))[0])
            p1 = [sd * 0.82, 3.02 + self.dy, p0[2] + 0.2]
            m.seg(p0, p1, 0.17, STACHE, kind="E")
            m.E(0.17, (sd * 0.8, 3.12 + self.dy, p0[2] + 0.17), STACHE)
        if mega:   # serenading "O" mouth
            z = self.front(0, 2.5)
            m.E((0.38, 0.32, 0.24), (0, 2.5 + self.dy, z), MOUTH)
            m.E((0.22, 0.11, 0.12), (0, 2.43 + self.dy, z - 0.07), TONGUE)
        else:
            surface_line(m, self.c, BODY_R, [(-0.28, 2.56 + self.dy), (-0.12, 2.48 + self.dy),
                                             (0.12, 2.48 + self.dy), (0.28, 2.56 + self.dy)], 0.07, MOUTH)

    def scarf(self):
        """Red neckerchief: a band round the body under the mouth, knotted in front with two little ends."""
        m, dy = self.m, self.dy
        y = 2.2 + dy
        m.E((2.28, 0.3, 2.22), (0, y, 0), RIBBON, m="Fabric")
        kz = self.front(0.32, 2.2) - 0.12
        m.E((0.32, 0.28, 0.26), (0.32, y - 0.02, kz), "#a8151e", m="Fabric")
        for sd, ang in ((-1, 20), (1, -25)):
            m.E((0.24, 0.46, 0.14), (0.32 + sd * 0.14, y - 0.27, kz - 0.02), RIBBON, (8, 0, ang), m="Fabric")

    def boater(self, mega=False):
        """Straw boater: flat brim, flat-topped crown, ribbon band with two tails at the back."""
        m = self.m
        y = 4.25 + self.dy
        band = GOLDM if mega else RIBBON
        m.C(0.12, 2.75, (0, y + 0.02, 0), STRAW2)
        m.C(0.1, 2.68, (0, y + 0.1, 0), STRAW)
        m.C(0.62, 1.5, (0, y + 0.45, 0), STRAW)
        m.C(0.08, 1.46, (0, y + 0.77, 0), STRAW2)                                       # flat top rim
        m.C(0.24, 1.54, (0, y + 0.28, 0), band, m="Metal" if mega else "Fabric")
        tail_len = 1.2 if mega else 0.6
        for sd in (-1, 1):
            p0 = (sd * 0.18, y + 0.28, 0.76)
            p1 = (sd * 0.34, y + 0.28 - tail_len * 0.55, 0.76 + tail_len * 0.8)
            m.seg(p0, p1, 0.2, RIBBON, kind="E", m="Fabric")
        if mega:
            self.flower((0.62, y + 0.4, -0.5), glow=True, s=1.1)
            self.flower((-0.55, y + 0.38, -0.55), glow=True, s=0.85)


# ------------------------------------------------------------------ pot (stage 1)
def pot(m):
    m.C(0.12, 2.32, (0, 0.06, 0), POT2)                                                  # foot ring
    m.C(0.55, 2.2, (0, 0.3, 0), POT)
    m.C(0.5, 2.45, (0, 0.78, 0), POT)
    m.C(0.36, 2.86, (0, 1.17, 0), RIM)
    m.C(0.1, 2.55, (0, 1.33, 0), SOIL)
    # painted Amalfi lemons with leaves round the pot belly
    for i in range(6):
        a = i * 60 + 30
        radial(m, "E", (0.1, 0.26, 0.38), a, 1.215, 0.76, LEMON)
        radial(m, "E", (0.08, 0.12, 0.22), a + 9, 1.2, 0.95, LEAF)
    for x, z in ((0.95, -0.55), (-1.05, -0.3), (0.3, -1.1)):
        m.E((0.24, 0.14, 0.2), (x, 1.4, z), "#9aa0aa")


# ------------------------------------------------------------------ gondola (Mega)
def gondola(m):
    """Little gondola the cactus stands in: lacquered hull, gold trim, deck, prow comb, stern curl, seat, lantern."""
    m.E((4.5, 1.1, 1.75), (0, 0.55, 0), HULL)
    m.E((3.86, 0.13, 1.5), (0, 0.86, 0), GOLDM, m="Metal")                                 # gold rim trim
    m.E((3.7, 0.12, 1.3), (0, 0.98, 0), "#5b3a22", m="Wood")                               # deck
    m.C(0.12, 1.6, (0, 1.06, 0), SOIL)                                                   # soil patch
    for x in (-1.35, 1.35):
        m.E((0.5, 0.14, 1.38), (x, 0.66, 0), HULL2)                                      # side panels
    # prow (+X): a curving neck topped by the silver comb
    pts = [(1.9, 0.7, 0), (2.35, 1.15, 0), (2.5, 1.7, 0)]
    for a, b in zip(pts, pts[1:]):
        m.seg(a, b, 0.34, HULL, kind="E")
    f = Frame(m, (2.55, 2.05, 0))
    f.B((0.14, 0.75, 0.42), (0, 0, 0), "#dfe4ee", m="Metal")
    for k in range(4):
        f.B((0.32, 0.08, 0.3), (0.2, 0.32 - k * 0.2, 0), "#dfe4ee", m="Metal")
    f.E((0.3, 0.3, 0.3), (-0.02, 0.45, 0), "#dfe4ee", m="Metal")
    # stern (-X): a smaller curl
    m.seg((-1.95, 0.72, 0), (-2.3, 1.15, 0), 0.32, HULL, kind="E")
    m.E((0.3, 0.3, 0.3), (-2.32, 1.3, 0), GOLDM, m="Metal")
    # red velvet seat and a glowing lantern on a gold post
    m.B((0.75, 0.3, 0.95), (-1.25, 1.15, 0), VELVET, m="Fabric")
    m.B((0.79, 0.06, 0.99), (-1.25, 1.31, 0), GOLDM)
    m.C(0.9, 0.08, (1.55, 1.45, 0.35), GOLDM, axis="y", m="Metal")
    m.E((0.3, 0.38, 0.3), (1.55, 2.0, 0.35), "#ffcf5a", m="Neon")
    m.C(0.08, 0.36, (1.55, 2.2, 0.35), GOLDM, axis="y", m="Metal")


def striped_shirt(cac):
    """Red-and-white gondolier shirt over the lower body."""
    m, dy = cac.m, cac.dy
    sc, sr = (0, 1.95 + dy, 0), (2.28, 1.8, 2.2)
    m.E(sr, sc, WHITE, m="Fabric")
    m.stripes(sc, sr, [1.38 + dy, 1.72 + dy, 2.06 + dy, 2.4 + dy], RIBBON, thickness=0.2, paint=False)


def sleeves(cac):
    """Short striped sleeves where the arms leave the body."""
    m, dy = cac.m, cac.dy
    for (sx, sy), ex in (((0.8, 2.05), 1.6), ((-0.8, 1.85), -1.5)):
        sh = (sx * 0.95, sy + dy, 0.0)
        d = _norm((ex - sh[0], 0.0, 0.0))
        e = [sh[i] + d[i] * 0.42 for i in range(3)]
        m.seg(sh, e, 0.74, WHITE, m="Fabric")
        e2 = [sh[i] + d[i] * 0.47 for i in range(3)]
        m.seg(e, e2, 0.76, RIBBON, m="Fabric")


def oar(cac, hand):
    m = cac.m
    top = (hand[0] + 0.05, hand[1] + 1.25, hand[2] + 0.1)
    low = (hand[0] - 0.5, 0.92, hand[2] - 0.3)
    m.seg(top, low, 0.14, "#b8834a", m="Wood")
    d = _norm([low[i] - top[i] for i in range(3)])
    bc = [low[i] + d[i] * 0.4 for i in range(3)]
    m.add("B", (0.95, 0.42, 0.08), bc, "#c9925a", euler(d, (0, 0, 1)), m="Wood")          # blade
    m.E(0.2, top, GOLDM, m="Metal")


def build(stage=1):
    m = Model()
    if stage != 2:
        pot(m)
        cac = Cactus(m, 0.0)
        cac.body()
        tips = cac.arms()
        cac.flower((tips[0][0], tips[0][1] + 0.33, tips[0][2]))
        cac.face()
        cac.scarf()
        cac.boater()
        return m

    # ---------------------------------------------------------------- Mega: Gondoliere Spikolini
    gondola(m)
    cac = Cactus(m, 0.0, mega=True)
    cac.body()
    striped_shirt(cac)
    tips = cac.arms()
    sleeves(cac)
    cac.flower((tips[0][0], tips[0][1] + 0.33, tips[0][2]), glow=True)
    oar(cac, tips[1])
    cac.face()
    cac.scarf()
    cac.boater(mega=True)
    m.fx.append("sparkle")
    return m
