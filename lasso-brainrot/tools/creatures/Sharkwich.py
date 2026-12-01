"""Sharkwich - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby blue shark with a white countershaded belly, a big grin full of sawtooth teeth,
gill slits, a dorsal fin, flappy pectoral fins and a two-lobed tail, standing in laced red
sneakers and wearing the top half of a burger as a hat (patty, melting cheese, ruffled lettuce,
tomato and a sesame bun).
Mega: Mega Burger Shark - a towering triple-stack burger hat (three patties, cheese, lettuce,
tomato, club buns, ketchup and mustard drips, a toothpick flag with an olive), glowing neon fins
with neon gill stripes, and hi-top sneakers with neon soles.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Sharkwich"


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
BLUE, BLUE2, BELLY = "#5b8fd9", "#3f6fb8", "#eef3fb"
BUN, BUN2, PATTY, CHEESE, LETTUCE, LETTUCE2, TOMATO = ("#e0a458", "#c9873a", "#7a4426", "#ffc61a", "#7ccf4a",
                                                       "#5fb336", "#e8433a")
NEON1, NEON2 = "#3cf2ff", "#ff4fd8"
BODY_C, BODY_R = (0, 2.0, 0.3), (3.0, 2.8, 3.7)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def tooth(m, x, y_edge, w, h, down=True):
    """Sawtooth shark tooth (right-triangle wedge facing -Z) hanging from / standing on the mouth edge."""
    z = Model.front(BODY_C, BODY_R, x, y_edge + (-h / 2 if down else h / 2)) - 0.05
    yaw = math.degrees(math.atan2(x - BODY_C[0], (BODY_C[2] - z) * 2.2))
    f = Frame(m, (x, y_edge, z), (0, -yaw, 180 if down else 0))
    f.W((0.07, h, w), (w / 2, h / 2, 0), WHITE, (0, -90, 0))


def shark(m, mega=False):
    fin = NEON1 if mega else BLUE
    fin_m = "Neon" if mega else "SmoothPlastic"
    fp = not mega            # normal fins are skin (recoloured by mutations); Mega neon fins keep their glow
    m.E(BODY_R, BODY_C, BLUE, paint=True)
    m.E((2.5, 2.0, 3.1), (0, 1.5, 0.05), BELLY, paint=True)
    # gill slits
    for sd in (-1, 1):
        for k in range(3):
            decal(m, "B", (0.08, 0.07, 0.62 - k * 0.08), BODY_C, BODY_R, (sd, 0.05 - k * 0.04, -0.12 + k * 0.28),
                  NEON2 if mega else BLUE2, sink=0.02, m="Neon" if mega else "SmoothPlastic")
    # fins: dorsal, pectorals, pelvics, tail
    m.W((0.3, 1.15, 1.25), (0, 3.52, 1.45), fin, (-6, 0, 0), m=fin_m, paint=fp)
    for sd in (-1, 1):
        m.E((1.35, 0.28, 0.78), (sd * 1.58, 1.45, -0.15), fin, (0, sd * 10, -sd * 32), m=fin_m, paint=fp)
        m.E((0.62, 0.18, 0.42), (sd * 0.95, 0.82, 1.15), fin, (0, 0, -sd * 25), m=fin_m, paint=fp)
    m.E((0.9, 0.95, 1.0), (0, 1.75, 2.15), BLUE, paint=True)
    m.E((0.36, 1.4, 0.62), (0, 2.5, 2.65), fin, (32, 0, 0), m=fin_m, paint=fp)
    m.E((0.36, 0.95, 0.52), (0, 1.25, 2.55), fin, (-38, 0, 0), m=fin_m, paint=fp)
    # face: big grin with sawtooth teeth, tongue, nostrils, eyes, blush
    for x, w, h in ((-0.62, 0.8, 0.62), (0.0, 0.95, 0.8), (0.62, 0.8, 0.62)):    # grin hugging the curved face
        decal(m, "E", (w, 0.26, h), BODY_C, BODY_R, on_body(x, 1.84 + abs(x) * 0.12), MOUTH, sink=0.1)
    decal(m, "E", (0.8, 0.16, 0.3), BODY_C, BODY_R, on_body(0, 1.62), TONGUE, sink=0.03)
    for i in range(6):
        x = -0.69 + i * 0.24
        tooth(m, x, 2.2 + abs(x + 0.12) * 0.1, 0.23, 0.26, down=True)
    for i in range(4):
        tooth(m, -0.46 + i * 0.24, 1.48, 0.22, 0.2, down=False)
    for sd in (-1, 1):
        decal(m, "E", (0.14, 0.06, 0.09), BODY_C, BODY_R, on_body(sd * 0.3, 2.42), BLUE2, sink=0.0)
        x, y = sd * 0.66, 2.8
        m.eye(x, y, Model.front(BODY_C, BODY_R, x, y) + 0.12, 0.86, iris="#1f3b73", look=(-sd * 0.1, 0), blink=BLUE)
        decal(m, "C", (0.06, 0.46, 0.46), BODY_C, BODY_R, on_body(sd * 1.12, 2.22), BLUSH, tr=0.2)
    # stubby legs + sneakers with laces
    for sd in (-1, 1):
        x, z = sd * 0.75, -0.2
        m.E((0.62, 0.72, 0.62), (x, 0.75, z), BLUE, paint=True)
        if mega:
            m.C(0.36, 0.78, (x, 0.82, z + 0.05), WHITE)                                    # hi-top collar
            m.C(0.08, 0.8, (x, 0.98, z + 0.05), NEON2, m="Neon")
        m.sneaker(x, 0, z, 0.95, "#e63946", sole=NEON1 if mega else "#dfe1e8")
        for k in (-1, 1):
            m.B((0.4, 0.05, 0.07), (x, 0.705, z - 0.16 + k * 0.1), WHITE, (0, k * 18, 0))


# ------------------------------------------------------------------ burger pieces
def seeds(m, c, r, n, seed=4):
    rnd = random.Random(seed)
    for i in range(n):
        a = i * math.tau / n + rnd.uniform(-0.3, 0.3)
        rr = rnd.uniform(0.25, 0.8)
        d = (math.cos(a) * rr, 1.0, math.sin(a) * rr)
        decal(m, "E", (0.17, 0.06, 0.1), c, r, d, "#fff6dc", spin=rnd.uniform(0, 180), sink=0.0)


def cheese(m, y, zc, w=1.95, yaw=40):
    m.B((w, 0.07, w), (0, y, zc), CHEESE, (0, yaw, 0))
    for k in range(3):
        a = math.radians(yaw + 45 + k * 90 + 90)
        d = w * 0.68
        m.E((0.22, 0.38, 0.22), (math.cos(a) * d, y - 0.16, zc - math.sin(a) * d), CHEESE)   # melting corners


def lettuce(m, y, zc, n=6, w=2.5):
    m.E((w, 0.16, w * 0.94), (0, y, zc), LETTUCE)
    for i in range(n):
        a = i * math.tau / n + 0.3
        m.E((0.62, 0.14, 0.72), (math.cos(a) * w * 0.45, y - 0.1, zc + math.sin(a) * w * 0.42), LETTUCE2,
            (0, -math.degrees(a), -38))


def burger_hat(m):
    zc = -0.1
    m.E((2.3, 0.42, 2.15), (0, 3.3, zc), PATTY)
    cheese(m, 3.5, zc)
    lettuce(m, 3.56, zc)
    m.C(0.12, 1.85, (0, 3.66, zc), TOMATO)
    bc, br = (0, 3.98, zc), (2.25, 1.0, 2.1)
    m.E(br, bc, BUN)
    seeds(m, bc, br, 8)


def triple_burger(m):
    """Three-tier burger hat: patty + cheese + lettuce/tomato + club bun (x3) and a seeded top bun."""
    zc, y = -0.1, 3.18
    for tier in range(3):
        m.E((2.28, 0.36, 2.14), (0, y + 0.12, zc), PATTY)
        cheese(m, y + 0.32, zc, w=1.9, yaw=40 + tier * 25)
        if tier == 1:
            m.C(0.12, 1.9, (0, y + 0.42, zc), TOMATO)
        else:
            lettuce(m, y + 0.4, zc, n=4, w=2.42)
        if tier < 2:
            m.C(0.26, 2.0, (0, y + 0.6, zc), BUN)                                           # club bun
            m.C(0.06, 2.04, (0, y + 0.72, zc), BUN2)
        y += 0.68
    bc, br = (0, y + 0.18, zc), (2.25, 1.05, 2.1)
    m.E(br, bc, BUN)
    seeds(m, bc, br, 8, seed=9)
    # ketchup and mustard drips over the edges
    for a, col in ((200, "#d81e1e"), (250, "#ffd21f"), (300, "#d81e1e")):
        ar = math.radians(a)
        m.E((0.22, 0.5, 0.22), (math.cos(ar) * 1.08, 3.62, zc + math.sin(ar) * 1.0), col)
    # toothpick with an olive and a little flag
    top = bc[1] + br[1] / 2
    m.C(1.0, 0.07, (0.05, top + 0.3, zc), "#e9d3a6", axis="y", m="Wood")
    m.E(0.36, (0.05, top + 0.12, zc), "#3f7d2a")
    m.E(0.14, (0.05, top + 0.12, zc - 0.17), "#e8433a")
    m.B((0.5, 0.3, 0.04), (0.32, top + 0.66, zc), NEON2, m="Neon")


def chain(m):
    """Chunky gold chain with a burger medallion."""
    y0 = 1.32
    for i in range(7):
        t = (i - 3) / 3
        x = t * 0.9
        y = y0 + t * t * 0.35
        m.E((0.24, 0.2, 0.14), (x, y, Model.front(BODY_C, BODY_R, x, y) - 0.04), GOLD, (0, 0, t * 30), m="Metal")
    z = Model.front(BODY_C, BODY_R, 0, 1.08) - 0.1
    m.C(0.12, 0.5, (0, 1.08, z), GOLD, axis="z", m="Metal")
    m.E((0.3, 0.16, 0.08), (0, 1.13, z - 0.07), BUN)
    m.B((0.32, 0.05, 0.06), (0, 1.06, z - 0.07), PATTY)


def build(stage=1):
    m = Model()
    mega = stage == 2
    shark(m, mega)
    if not mega:
        burger_hat(m)
        return m
    triple_burger(m)
    chain(m)
    m.fx.append("sparkle")
    return m
