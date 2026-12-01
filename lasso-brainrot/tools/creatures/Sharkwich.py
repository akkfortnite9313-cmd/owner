"""Sharkwich - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby blue shark with a white countershaded belly, a big grin full of sawtooth teeth,
gill slits, a swept dorsal fin, flappy pectoral fins and a two-lobed tail, standing in laced red
sneakers and wearing a burger as a hat (patty, melting cheese, ruffled lettuce, tomato and a
sesame bun).
Mega: Sub-Sharkwich - the burger grew into a submarine sandwich: a long sesame sub roll strapped on
his back like a submarine hull, stuffed with lettuce, ham, cheese and tomato, with his dorsal fin
poking up through the bread like a sail, a pickle conning tower with a periscope and a glowing lens,
a golden propeller at the back, glowing gill stripes, hi-top sneakers with neon soles and a gold
chain with an anchor pendant.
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
HAM, PICKLE, PICKLE2 = "#ff9aa8", "#6fae3a", "#4f8a26"
NEON1, NEON2 = "#3cf2ff", "#ff4fd8"
BODY_C, BODY_R = (0, 2.0, 0.3), (3.0, 2.8, 3.7)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def rtri(mdl, A, B, C, t, color, **kw):
    """Right-triangle wedge with the right angle at A, legs A->B and A->C, thickness t."""
    ab = [B[i] - A[i] for i in range(3)]
    ac = [C[i] - A[i] for i in range(3)]
    ya = _norm(ab)
    za = _norm([-v for v in ac])
    xa = _cross(ya, za)
    size = (t, math.sqrt(sum(v * v for v in ab)), math.sqrt(sum(v * v for v in ac)))
    pos = [A[i] + ab[i] / 2 + ac[i] / 2 for i in range(3)]
    mdl.add("W", size, pos, color, euler(xa, ya), **kw)


def tooth(m, x, y_edge, w, h, down=True):
    """Sawtooth shark tooth (right-triangle wedge facing -Z) hanging from / standing on the mouth edge."""
    z = Model.front(BODY_C, BODY_R, x, y_edge + (-h / 2 if down else h / 2)) - 0.05
    yaw = math.degrees(math.atan2(x - BODY_C[0], (BODY_C[2] - z) * 2.2))
    f = Frame(m, (x, y_edge, z), (0, -yaw, 180 if down else 0))
    f.W((0.07, h, w), (w / 2, h / 2, 0), WHITE, (0, -90, 0))


def dorsal_fin(m, base_y, z0, h=1.25, ln=1.3, color=BLUE, **kw):
    """Swept dorsal fin: one right-triangle wedge tipped back so the apex trails behind the base (its front
    corner sinks into the round body), with a rounded fillet where it meets the body."""
    t = 0.3
    a = math.radians(24)
    A = (0, base_y, z0 + ln)
    B = (0, base_y + h * math.cos(a), z0 + ln + h * math.sin(a))
    C = (0, base_y - ln * math.sin(a), z0 + ln - ln * math.cos(a))
    rtri(m, A, B, C, t, color, **kw)
    m.E((0.44, 0.55, ln * 1.1), (0, base_y - 0.12, z0 + ln * 0.55), color, **kw)


def shark(m, mega=False):
    m.E(BODY_R, BODY_C, BLUE, paint=True)
    m.E((2.5, 2.0, 3.1), (0, 1.5, 0.05), BELLY, paint=True)
    # gill slits (Mega: glowing)
    for sd in (-1, 1):
        for k in range(3):
            decal(m, "B", (0.08, 0.07, 0.62 - k * 0.08), BODY_C, BODY_R, (sd, 0.05 - k * 0.04, -0.12 + k * 0.28),
                  NEON2 if mega else BLUE2, sink=0.02, m="Neon" if mega else "SmoothPlastic")
    # fins: dorsal (swept, set behind the hat), pectorals, pelvics, tail
    dorsal_fin(m, 3.12, 0.95, h=1.25 if not mega else 1.5, ln=1.3, paint=True)
    for sd in (-1, 1):
        m.E((1.35, 0.28, 0.78), (sd * 1.58, 1.45, -0.15), BLUE, (0, sd * 10, -sd * 32), paint=True)
        m.E((0.62, 0.18, 0.42), (sd * 0.95, 0.82, 1.15), BLUE, (0, 0, -sd * 25), paint=True)
    m.E((0.9, 0.95, 1.0), (0, 1.75, 2.15), BLUE, paint=True)
    m.E((0.36, 1.4, 0.62), (0, 2.5, 2.65), BLUE, (32, 0, 0), paint=True)
    m.E((0.36, 0.95, 0.52), (0, 1.25, 2.55), BLUE, (-38, 0, 0), paint=True)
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
        m.eye(x, y, Model.front(BODY_C, BODY_R, x, y) + 0.12, 0.9, iris="#1f3b73", look=(-sd * 0.1, 0), blink=BLUE)
        decal(m, "C", (0.06, 0.46, 0.46), BODY_C, BODY_R, on_body(sd * 1.12, 2.22), BLUSH, tr=0.2)
    # stubby legs + sneakers with laces (Mega: hi-tops with neon soles)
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
def seeds(m, c, r, n, seed=4, spread=(0.25, 0.8)):
    rnd = random.Random(seed)
    for i in range(n):
        a = i * math.tau / n + rnd.uniform(-0.3, 0.3)
        rr = rnd.uniform(*spread)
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


# ------------------------------------------------------------------ Mega pieces
SUB_Y, SUB_Z, SUB_L = 3.62, 0.5, 4.1


def sub_roll(m):
    """Submarine sandwich on the back: bottom half-roll, fillings bulging out of the sides, sesame top half."""
    y, z, L = SUB_Y, SUB_Z, SUB_L
    m.E((1.5, 0.62, L * 0.97), (0, y - 0.3, z), BUN2)                                    # bottom half
    m.E((1.84, 0.16, L * 0.94), (0, y - 0.06, z), LETTUCE)                               # lettuce layer
    for k in range(5):                                                                     # lettuce frills
        zz = z - L * 0.4 + k * L * 0.2
        sd = -1 if k % 2 else 1
        m.E((0.5, 0.14, 0.62), (sd * 0.8, y - 0.1, zz * 0.92 + z * 0.08), LETTUCE2, (0, 0, -sd * 32))
    m.E((0.9, 0.14, 0.5), (0, y - 0.1, z - L * 0.47), LETTUCE2, (-25, 0, 0))             # frill at the front end
    m.E((1.62, 0.1, L * 0.9), (0, y + 0.03, z), HAM)                                      # ham
    m.B((1.5, 0.06, L * 0.86), (0, y + 0.1, z), CHEESE)                                  # cheese slice
    for k in range(4):                                                                     # tomato slices
        m.C(0.1, 0.66, (0.6 if k % 2 else -0.6, y + 0.06, z - 1.35 + k * 0.9), TOMATO, axis="y")
    for sd in (-1, 1):                                                                     # melting cheese corners
        m.E((0.2, 0.34, 0.2), (sd * 0.74, y - 0.02, z + sd * 0.7), CHEESE)
    tc, tr = (0, y + 0.38, z), (1.52, 0.86, L)
    m.E(tr, tc, BUN)                                                                       # sesame top half
    for k in (-1, 0, 1):                                                                   # baker's scoring
        decal(m, "E", (0.62, 0.05, 0.12), tc, tr, (0.0, 1.0, k * 0.55), "#f2c27a", spin=-35, sink=0.0)
    seeds(m, tc, tr, 7, seed=9, spread=(0.2, 0.9))
    return (0, y + 0.38 + 0.43, z)


def periscope(m, top):
    """Pickle conning tower with a periscope and a glowing lens, near the front of the roll."""
    x, y, z = top[0], top[1], SUB_Z - 0.9
    m.C(0.55, 0.62, (x, y + 0.12, z), PICKLE, axis="y")
    m.C(0.04, 0.66, (x, y + 0.4, z), PICKLE2, axis="y")
    for a in (30, 150, 270):                                                              # pickle bumps
        ar = math.radians(a)
        m.E(0.12, (x + math.cos(ar) * 0.31, y + 0.12, z + math.sin(ar) * 0.31), PICKLE2)
    m.C(0.7, 0.16, (x, y + 0.75, z), "#8e98aa", axis="y", m="Metal")
    m.E(0.2, (x, y + 1.1, z), "#8e98aa", m="Metal")
    m.C(0.36, 0.2, (x, y + 1.1, z - 0.18), "#8e98aa", axis="z", m="Metal")
    m.C(0.06, 0.18, (x, y + 1.1, z - 0.38), NEON1, axis="z", m="Neon")


def propeller(m):
    z = SUB_Z + SUB_L / 2 + 0.05
    y = SUB_Y + 0.1
    m.C(0.3, 0.2, (0, y, z), "#8e98aa", axis="z", m="Metal")
    m.E(0.28, (0, y, z + 0.18), GOLD, m="Metal")
    for k in range(3):
        a = math.radians(90 + k * 120)
        m.add("E", (0.55, 0.24, 0.07), (math.cos(a) * 0.3, y + math.sin(a) * 0.3, z + 0.2), GOLD,
              (0, 25, math.degrees(a)), m="Metal")


def chain(m):
    """Chunky gold chain with an anchor pendant."""
    y0 = 1.32
    for i in range(7):
        t = (i - 3) / 3
        x = t * 0.9
        y = y0 + t * t * 0.35
        m.E((0.24, 0.2, 0.14), (x, y, Model.front(BODY_C, BODY_R, x, y) - 0.04), GOLD, (0, 0, t * 30), m="Metal")
    z = Model.front(BODY_C, BODY_R, 0, 1.0) - 0.1
    m.E(0.16, (0, 1.2, z + 0.02), GOLD, m="Metal")                                       # ring
    m.B((0.08, 0.42, 0.06), (0, 0.98, z), GOLD, m="Metal")                                # shank
    m.B((0.3, 0.06, 0.06), (0, 1.08, z), GOLD, m="Metal")                                 # stock
    for sd in (-1, 1):                                                                     # flukes
        m.E((0.2, 0.08, 0.06), (sd * 0.12, 0.8, z), GOLD, (0, 0, sd * 35), m="Metal")


def build(stage=1):
    m = Model()
    mega = stage == 2
    shark(m, mega)
    if not mega:
        burger_hat(m)
        return m
    top = sub_roll(m)
    periscope(m, top)
    propeller(m)
    chain(m)
    m.fx.append("sparkle")
    return m
