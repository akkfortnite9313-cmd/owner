"""BurritoBandito - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a toasted tortilla burrito standing in a crinkled foil wrapper, fillings (lettuce, tomato, cheese,
rice, beans) peeking out under a straw sombrero with pom-poms, a red polka-dot bandana mask knotted at the
back, cheeky cocked brows, a curly handlebar mustache, a grin with a gold tooth, one hand on the hip and a
hot-sauce bottle in the other, teal sneakers with white socks.
Mega: El Gran Burrito - taller, in a red striped serape poncho with a fringe and a gold medallion, a golden
sombrero with glowing gems, shaking two maracas, yellow sneakers.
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

ID = "BurritoBandito"


# ------------------------------------------------------------------ palette
TORT, TORT2, CHAR = "#ecc47c", "#d5a55c", "#a8692e"
FOIL, FOIL2 = "#d4d9e1", "#eef1f6"
BAND, BAND2 = "#d62828", "#a4161a"
STACHE = "#2a1a12"
STRAW, STRAW2 = "#e2b85c", "#b98f3c"
GOLDC, GOLD2 = "#ffcc33", "#d9a21b"
R = 1.25                                           # burrito radius


def fz(x, r=R):
    """z of the front surface of a vertical cylinder of radius r at x."""
    return -math.sqrt(max(0.0, r * r - x * x))


def ang_pt(a, y, r=R):
    t = math.radians(a)
    return (math.sin(t) * r, y, -math.cos(t) * r)


def burrito(m, top):
    """Tortilla roll from y=1 to top, sitting in a crinkled foil wrapper, fillings peeking out on top."""
    h = top - 1.0
    m.C(h, R * 2, (0, 1.0 + h / 2, 0), TORT, axis="y", paint=True)
    m.E((R * 2, 0.9, R * 2), (0, top, 0), TORT, paint=True)
    # the tortilla's outer edge spiralling around the back, toasted spots
    edge = [ang_pt(a, y, R + 0.03) for a, y in ((75, 1.75), (125, 2.15), (175, 2.55), (225, 2.95))]
    tube(m, edge, 0.16, TORT2, paint=True)
    rnd = random.Random(5)
    for a in (-128, -62, 60, 140, -165):
        y = rnd.uniform(1.8, top - 0.3)
        p = ang_pt(a, y, R + 0.005)
        d = rnd.uniform(0.18, 0.3)
        m.add("C", (0.05, d, d), p, CHAR, (0, -a + 90, 0), paint=True)
    # foil wrapper (bottom) with a crinkled upper edge
    m.C(1.05, R * 2 + 0.12, (0, 0.98, 0), FOIL, axis="y")
    m.E((R * 2 + 0.12, 1.1, R * 2 + 0.12), (0, 1.0, 0), FOIL)
    for k in range(9):
        a = k * 40 + 10
        x, _, z = ang_pt(a, 0, R + 0.06)
        m.E((0.52, 0.28, 0.14), (x, 1.5, z), FOIL2 if k % 2 else FOIL, (0, -a, 18 if k % 2 else -18))
    for a, y in ((-35, 1.05), (25, 0.8), (-80, 0.75)):                       # crease highlights
        x, _, z = ang_pt(a, 0, R + 0.065)
        m.E((0.06, 0.42, 0.1), (x, y, z), WHITE, (0, -a, 25 if a > 0 else -25))
    # fillings: lettuce ruffles, tomato, cheese, rice, beans
    t = top + 0.18
    for a, col, s, k in ((-30, "#6fcf3f", (0.7, 0.3, 0.42), 0), (40, "#6fcf3f", (0.66, 0.28, 0.4), 0),
                         (150, "#5cb82e", (0.7, 0.3, 0.42), 0), (-120, "#6fcf3f", (0.62, 0.28, 0.4), 0),
                         (0, "#e63946", (0.34, 0.3, 0.34), 1), (95, "#e63946", (0.32, 0.28, 0.32), 1),
                         (-75, "#ffd23f", (0.5, 0.12, 0.14), 1), (65, "#fff4dc", (0.24, 0.2, 0.24), 1),
                         (-170, "#6b3e26", (0.28, 0.22, 0.24), 1)):
        x, _, z = ang_pt(a, 0, 0.92 if k == 0 else 0.62)
        m.E(s, (x, t - (0.06 if k == 0 else 0), z), col, (0, -a, -25 if k == 0 else 15))


def face(m, fy, mega=False):
    """fy = eye height. Bandana mask, eyes, cheeky brows, handlebar mustache, grin with a gold tooth."""
    by = fy - 0.02
    m.C(0.64, R * 2 + 0.1, (0, by, 0), BAND, axis="y", m="Fabric")
    for a, dy in ((-50, 0.12), (50, -0.1), (-80, -0.1), (80, 0.12)):
        x, y, z = ang_pt(a, by + dy, R + 0.06)
        m.add("C", (0.04, 0.16, 0.16), (x, y, z), WHITE, (0, 90 - a, 0))
    # knot + tails at the back
    m.E((0.55, 0.46, 0.36), (0.28, by, R + 0.08), BAND2, m="Fabric")
    for sd in (-1, 1):
        m.E((0.26, 0.72, 0.12), (0.28 + sd * 0.2, by - 0.42, R + 0.16), BAND, (8, 0, sd * 18), m="Fabric")
    for sd in (-1, 1):
        x = sd * 0.5
        m.eye(x, fy, fz(x, R + 0.05) - 0.07, 0.8, iris="#4a2a10", look=(0.1, -0.05), blink=BAND)
    # one brow cocked up, the other low: cheeky bandit look
    for x, dy, roll in ((-0.5, 0.58, 12), (0.52, 0.5, 16)):
        yaw = -math.degrees(math.asin(x / R))
        m.B((0.62, 0.17, 0.16), (x, fy + dy, fz(x) - 0.04), STACHE, (0, yaw, roll))
    # handlebar mustache
    my = fy - 0.62
    for sd in (-1, 1):
        m.E((0.72, 0.36, 0.3), (sd * 0.3, my - 0.02, fz(0.3) - 0.1), STACHE, (0, sd * 14, sd * -14))
        m.seg((sd * 0.56, my - 0.1, fz(0.56) - 0.08), (sd * 0.86, my + 0.06, fz(0.86) - 0.06), 0.24, STACHE, kind="E")
        m.seg((sd * 0.86, my + 0.02, fz(0.86) - 0.06), (sd * 0.82, my + 0.3, fz(0.82) - 0.06), 0.18, STACHE, kind="E")
    # grin with a gold tooth and a white tooth
    gy = my - 0.33
    m.E((0.62, 0.26, 0.2), (0, gy, fz(0) + 0.02), MOUTH)
    m.B((0.12, 0.11, 0.05), (0.12, gy + 0.05, fz(0) - 0.08), GOLDC, m="Metal")
    m.B((0.12, 0.11, 0.05), (-0.04, gy + 0.05, fz(0) - 0.08), WHITE)
    for sd in (-1, 1):
        x, y, z = ang_pt(sd * 42, my + 0.02, R + 0.01)
        m.add("C", (0.05, 0.42, 0.42), (x, y, z), BLUSH, (0, 90 - sd * 42, 0), tr=0.25)


def arm(m, sh, el, hand, d=0.5):
    m.seg(sh, el, d, TORT, kind="E", paint=True)
    m.E(0.5, hand, TORT, paint=True)


def feet(m, mega=False):
    for sd in (-1, 1):
        x = sd * 0.62
        m.C(0.4, 0.5, (x, 0.62, -0.15), WHITE, axis="y")                                  # sock
        m.sneaker(x, 0, -0.25, 0.9, "#ffd23f" if mega else "#2ec4b6")
        for k in (-1, 1):
            m.B((0.4, 0.05, 0.07), (x, 0.66, -0.4 + k * 0.1), WHITE, (0, k * 16, 0))


def sombrero_hat(m, base, w, mega=False):
    """Sombrero tilted back a little: brim with a darker rim, crown, band and pom-poms."""
    f = Frame(m, base, (8, 0, 0))
    main, rim = (GOLDC, GOLD2) if mega else (STRAW, STRAW2)
    mat = "Metal" if mega else "SmoothPlastic"
    f.C(0.14, w * 2.9, (0, 0.07, 0), main)
    f.C(0.1, w * 3.0, (0, 0.03, 0), rim)
    f.C(w * 0.66, w, (0, w * 0.36, 0), main, m=mat)
    f.E((w, w * 0.62, w), (0, w * 0.68, 0), main, m=mat)
    f.C(w * 0.2, w * 1.03, (0, w * 0.17, 0), BAND)
    f.C(w * 0.06, w * 1.05, (0, w * 0.3, 0), "#2a9d3a")
    cols = ("#d62828", "#2a9d3a", "#ffd23f")
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        f.E(0.24 if mega else 0.2, (math.sin(a) * w * 1.42, -0.07, -math.cos(a) * w * 1.42), cols[k % 3])
    if mega:
        for k, a in enumerate((-35, 0, 35)):
            t = math.radians(a)
            f.E((0.2, 0.24, 0.1), (math.sin(t) * w * 0.52, w * 0.17, -math.cos(t) * w * 0.52), "#7cf6ff" if k != 1 else "#ff3d8b",
                (0, -a, 0), m="Neon")


# ------------------------------------------------------------------ Mega pieces
def poncho(m):
    """Striped serape poncho over the shoulders with a fringe."""
    base = "#c1121f"
    m.C(1.0, R * 2 + 0.36, (0, 1.78, 0), base, axis="y", m="Fabric")
    m.E((R * 2 + 0.36, 0.7, R * 2 + 0.36), (0, 2.28, 0), base, m="Fabric")
    for y, h, col in ((1.4, 0.08, "#ffd23f"), (1.52, 0.14, "#2a9d3a"), (1.64, 0.08, "#ffd23f"),
                      (1.95, 0.1, WHITE), (2.06, 0.14, "#2b59d9"), (2.17, 0.1, WHITE)):
        m.C(h, R * 2 + 0.4, (0, y, 0), col, axis="y", m="Fabric")
    for k in range(12):
        a = k * 30 + 15
        x, _, z = ang_pt(a, 0, R + 0.18)
        m.B((0.09, 0.26, 0.09), (x, 1.17, z), "#d62828" if k % 2 else "#ffd23f", (0, -a, 0))


def maraca(m, hand, lean, colors):
    x, y, z = hand
    s = 1 if x > 0 else -1
    top = (x + s * math.sin(math.radians(lean)) * 0.62, y + math.cos(math.radians(lean)) * 0.62, z)
    m.seg((x, y - 0.1, z), top, 0.13, "#8a5a2b", m="Wood")
    hc = (x + s * math.sin(math.radians(lean)) * 1.05, y + math.cos(math.radians(lean)) * 1.05, z)
    m.E((0.78, 0.92, 0.78), hc, colors[0], (0, 0, -s * lean))
    m.E((0.82, 0.18, 0.82), hc, colors[1], (0, 0, -s * lean), m="Neon")
    m.E(0.18, (hc[0] + s * math.sin(math.radians(lean)) * 0.48, hc[1] + math.cos(math.radians(lean)) * 0.48, z),
        colors[1])


def build(stage=1):
    m = Model()
    mega = stage == 2
    top = 4.25 if mega else 3.8
    fy = top - 0.68
    burrito(m, top)
    face(m, fy, mega)
    feet(m, mega)
    if not mega:
        # right hand on the hip, left hand holding up a hot sauce bottle
        arm(m, (1.1, 2.55, 0.0), (1.62, 1.95, -0.15), (1.6, 1.78, -0.25))
        m.E(0.22, (1.5, 1.92, -0.48), TORT, paint=True)
        arm(m, (-1.1, 2.6, 0.0), (-1.72, 3.1, -0.3), (-1.8, 3.2, -0.34))
        m.C(0.9, 0.44, (-1.8, 3.6, -0.42), "#e63946", axis="y")
        m.C(0.32, 0.46, (-1.8, 3.58, -0.42), WHITE, axis="y")
        m.C(0.2, 0.3, (-1.8, 4.12, -0.42), "#2a9d3a", axis="y")
        m.E((0.16, 0.14, 0.06), (-1.8, 3.58, -0.66), "#ff8c1a")                              # chili on the label
        sombrero_hat(m, (0, top + 0.32, 0.08), 1.25)
        return m

    # ---------------------------------------------------------------- Mega: El Gran Burrito
    poncho(m)
    m.C(0.1, 0.62, (0, 1.82, -(R + 0.2)), GOLDC, axis="z", m="Metal")                    # gold medallion
    m.E((0.24, 0.24, 0.1), (0, 1.82, -(R + 0.27)), "#ff3d8b", m="Neon")
    arm(m, (1.12, 2.6, 0.0), (1.75, 3.0, -0.25), (1.85, 3.08, -0.32))
    arm(m, (-1.12, 2.6, 0.0), (-1.75, 3.0, -0.25), (-1.85, 3.08, -0.32))
    maraca(m, (1.85, 3.08, -0.32), 25, ("#ff4fa0", "#7cf6ff"))
    maraca(m, (-1.85, 3.08, -0.32), 25, ("#2ec4b6", "#ffd23f"))
    sombrero_hat(m, (0, top + 0.32, 0.08), 1.45, mega=True)
    m.fx.append("sparkle")
    return m
