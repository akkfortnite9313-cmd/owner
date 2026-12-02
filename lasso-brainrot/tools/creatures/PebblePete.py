"""PebblePete - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a lumpy, sleepy grey boulder with a mossy cap, cracks, little embedded pebbles, a tiny
mushroom, stubby arms folded on his belly, tiny toes and a slightly crooked top hat.
Mega: a crystal geode boulder - the back of his head has split open into a glowing amethyst
cluster, crystals sprout from his shoulders, his cracks glow, gems sparkle in his rock and he
cradles a big glowing gem. The top hat gets a velvet band and a gem buckle.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PebblePete"


# ------------------------------------------------------------------ local surface helpers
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
    if abs(za[0]) > 0.99999:  # gimbal lock (local Z along world X): fold the roll into X
        a, c = math.atan2(za[0] * xa[1], ya[1]), 0.0
    else:
        a = math.atan2(-za[1], za[2])
        c = math.atan2(-ya[0], xa[0])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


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


def star(m, pos, s, color, normal=(0, 0, -1), mat="Neon"):
    """5-point star (centre disc + 10 half-point wedges) lying on a surface with the given outward normal."""
    n = _norm(normal)
    ref = [0, 1, 0] if abs(n[1]) < 0.9 else [0, 0, -1]
    t = _norm(_cross(n, ref))
    u = _cross(n, t)
    if u[1] < 0:
        u = [-v for v in u]
        t = [-v for v in t]
    m.add("C", (0.1, s * 0.9, s * 0.9), list(pos), color, euler(n, u), m=mat)
    h, w = s * 0.62, s * 0.5
    for k in range(5):
        a = math.radians(90 + k * 72)
        dirv = [t[i] * math.cos(a) + u[i] * math.sin(a) for i in range(3)]
        ray = [pos[i] + dirv[i] * (s * 0.36 + h / 2) for i in range(3)]
        for sg in (1, -1):
            xa = [sg * v for v in n]
            zl = _cross(xa, dirv)
            c = [ray[i] - zl[i] * w / 4 for i in range(3)]
            m.add("W", (0.1, h, w / 2), c, color, euler(xa, dirv), m=mat)

# ------------------------------------------------------------------ design
BODY_C, BODY_R = (0, 1.45, 0), (3.5, 2.8, 3.1)
TOP_C, TOP_R = (0.25, 2.55, 0.2), (2.7, 2.0, 2.5)
LEFT_C, LEFT_R = (-0.95, 2.35, 0.35), (1.9, 1.5, 2.0)
BACK_C, BACK_R = (-0.1, 1.7, 1.05), (2.2, 1.8, 1.5)
MOSS, MOSS2 = "#58b334", "#3f8f2a"


def palette(mega):
    if mega:
        return "#7c70b4", "#5f5596", "#9a8fd0"   # amethyst-tinted granite
    return "#9a9ca6", "#7d7f8a", "#b2b4bd"


def rock(m, mega):
    g, d, lt = palette(mega)
    m.E(BODY_R, BODY_C, g, paint=True)
    m.E(TOP_R, TOP_C, g, paint=True)
    m.E(LEFT_R, LEFT_C, d, paint=True)
    m.E((1.6, 1.3, 1.6), (1.05, 2.0, 0.75), lt, paint=True)
    m.E(BACK_R, BACK_C, g, paint=True)
    m.E((1.0, 0.9, 1.0), (1.6, 1.0, -0.15), d, paint=True)
    m.E((0.9, 0.8, 0.9), (-1.62, 1.05, -0.3), lt, paint=True)


def crack(m, c, r, dirs, color, w=0.06, mat="SmoothPlastic", sink=0.0):
    """Zig-zag crack: thin boxes lying on the ellipsoid surface between consecutive directions."""
    pts = [surf(c, r, d) for d in dirs]
    for (p0, _), (p1, _) in zip(pts, pts[1:]):
        mid = [(p0[i] + p1[i]) / 2 - c[i] for i in range(3)]
        pm, n = surf(c, r, mid)
        seg = [p1[i] - p0[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in seg))
        m.add("B", (L + 0.05, 0.05, w), [pm[i] - n[i] * sink for i in range(3)], color, euler(seg, n), m=mat)


CRACKS = [
    (BODY_C, BODY_R, [(-1, 0.0, 0.1), (-1, 0.22, 0.28), (-0.95, 0.42, 0.18), (-1, 0.6, 0.38)]),
    (BACK_C, BACK_R, [(0.35, -0.2, 1), (0.1, 0.05, 1), (0.28, 0.3, 1), (0.05, 0.55, 1)]),
    (TOP_C, TOP_R, [(1, 0.05, -0.75), (0.95, 0.28, -0.55), (1, 0.42, -0.3)]),
    (TOP_C, TOP_R, [fdir(TOP_C, TOP_R, 0.55, 2.66), fdir(TOP_C, TOP_R, 0.82, 2.8), fdir(TOP_C, TOP_R, 0.7, 2.98),
                    fdir(TOP_C, TOP_R, 0.9, 3.1)]),
]


def face(m, mega):
    g = palette(mega)[0]
    ey = 2.02
    for sd in (-1, 1):
        x = sd * 0.62
        z = Model.front(BODY_C, BODY_R, x, ey) + 0.08
        m.eye(x, ey, z, 0.92, iris="#8a4dff" if mega else "#3a7bd5", look=(0, -0.25), lid=g, blink=g)
    # sleepy little "o" mouth and a drool drop
    zm = Model.front(BODY_C, BODY_R, 0.05, 1.33)
    m.E((0.46, 0.34, 0.2), (0.05, 1.33, zm + 0.02), MOUTH)
    m.E((0.28, 0.14, 0.12), (0.05, 1.27, zm - 0.04), TONGUE)
    m.E((0.1, 0.16, 0.08), (0.29, 1.2, Model.front(BODY_C, BODY_R, 0.29, 1.2) - 0.02), "#bfefff", m="Glass",
        tr=0.2)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.5, 0.5), BODY_C, BODY_R, fdir(BODY_C, BODY_R, sd * 1.1, 1.68), BLUSH, tr=0.2)


def arms_feet(m, mega):
    g, d, lt = palette(mega)
    for sd in (-1, 1):
        hx, hy = (0.5, 0.8) if mega else (0.78, 0.97)
        m.seg((sd * 1.55, 1.45, -0.55), (sd * (hx + 0.1), hy + 0.05, -1.34), 0.5, g, kind="E", paint=True)
        m.E((0.46, 0.4, 0.42), (sd * hx, hy, -1.42 if mega else -1.4), lt, paint=True)
        x = sd * 0.8
        m.E((0.95, 0.5, 1.15), (x, 0.25, -0.55), d, paint=True)
        toe = "#c9a6ff" if mega else lt
        for k, (dx, dz) in enumerate(((-0.27, -1.04), (0.0, -1.1), (0.27, -1.04))):
            if mega:
                m.E((0.22, 0.2, 0.24), (x + dx, 0.17, dz), toe, m="Glass")
            else:
                m.E((0.24, 0.2, 0.24), (x + dx, 0.17, dz), toe, paint=True)


def top_hat(m, base, w, tilt_z, band="#c8102e", mega=False):
    """Top hat whose parts all follow the same tilt (rotation about Z, + leans toward -X)."""
    a = math.radians(tilt_z)
    up = (-math.sin(a), math.cos(a), 0)

    def at(h):
        return [base[i] + up[i] * h for i in range(3)]
    rot = euler(up, (math.cos(a), math.sin(a), 0))
    m.add("C", (0.14, w * 1.55, w * 1.55), at(0.07), BLACK, rot)
    m.add("C", (w * 1.05, w * 0.95, w * 0.95), at(0.14 + w * 0.52), BLACK, rot)
    m.add("C", (w * 0.24, w * 0.98, w * 0.98), at(0.14 + w * 0.15), band, rot)
    m.add("C", (0.06, w * 0.96, w * 0.96), at(0.14 + w * 1.05), "#2a2a33", rot)  # top rim highlight
    side = (math.cos(a), math.sin(a), 0)
    fz = -w * 0.49
    pb = at(0.14 + w * 0.15)
    if mega:
        g = [pb[0], pb[1], pb[2] + fz - 0.02]
        m.E((0.3, 0.3, 0.14), g, "#5ef0ff", m="Neon")
        m.E((0.42, 0.4, 0.1), [g[0], g[1], g[2] + 0.04], GOLD, m="Metal")
    else:
        # little daisy tucked in the band (front-left)
        c = [pb[0] - side[0] * 0.28, pb[1] - side[1] * 0.28 + 0.04, pb[2] + fz + 0.04]
        for k in range(4):
            ang = math.radians(45 + k * 90)
            m.E((0.2, 0.2, 0.06), [c[0] + math.cos(ang) * 0.1, c[1] + math.sin(ang) * 0.1, c[2]], WHITE)
        m.E((0.12, 0.12, 0.08), [c[0], c[1], c[2] - 0.03], "#ffd23f")


def moss(m, mega):
    # mossy blanket over the top lump and the left lump, a few drips hanging over the edge
    if not mega:
        m.E((2.3, 1.1, 2.1), (0.25, 3.07, 0.2), MOSS, paint=False)
        for th, s in ((-55, 0.36), (-105, 0.32), (-150, 0.3), (25, 0.34), (75, 0.3)):
            t = math.radians(th)
            m.E((s, s * 1.15, s), (0.25 + math.cos(t) * 1.12, 3.0, 0.2 + math.sin(t) * 1.0), MOSS2)
        for (x, z, lean) in ((0.95, -0.25, -15), (0.75, 0.75, 10), (-0.55, 0.85, 20), (1.05, 0.25, -25),
                             (0.55, -0.6, -5)):
            yb = 3.07 + 0.55 * math.sqrt(max(0.0, 1 - ((x - 0.25) / 1.15) ** 2 - ((z - 0.2) / 1.05) ** 2))
            m.seg((x, yb - 0.05, z), (x + math.sin(math.radians(lean)) * 0.4, yb + 0.38, z), 0.1, "#5fae3c",
                  kind="E")
        # tiny mushroom on the left lump
        m.E((0.16, 0.34, 0.16), (-1.25, 3.2, 0.0), "#f3ead6")
        m.E((0.5, 0.26, 0.5), (-1.27, 3.42, -0.02), "#e63946")
        m.E(0.09, (-1.36, 3.5, -0.1), WHITE)
        m.E(0.08, (-1.15, 3.5, 0.05), WHITE)
    m.E((1.6, 0.9, 1.7), (-0.95, 2.72, 0.35), MOSS, paint=False)
    m.E((0.34, 0.38, 0.3), (-1.55, 2.65, 0.0), MOSS2)
    m.E((0.3, 0.34, 0.28), (-1.1, 2.62, -0.45), MOSS2)
    # small moss patches on the lower sides
    for d, s in (((1, -0.35, 0.5), 0.55), ((-0.8, -0.3, 0.9), 0.5), ((0.6, -0.45, 1), 0.45)):
        decal(m, "E", (s, 0.12, s * 0.8), BODY_C, BODY_R, d, MOSS, sink=0.02)


def pebbles(m, mega):
    cols = ("#cdbb9c", "#8d939e", "#b9b0c8", "#d9cfc0", "#a39d8e")
    dirs = ((1, -0.3, 0.25), (-1, -0.25, 0.45), (0.45, -0.2, 1), (0.85, 0.35, 0.7), (-0.9, 0.05, -0.15))
    for i, d in enumerate(dirs):
        if mega:
            gem = ("#5ef0ff", "#ff6bd5", "#ffe14d", "#7dffa1", "#c77dff")[i]
            pos, n = decal(m, "E", (0.36, 0.3, 0.3), BODY_C, BODY_R, d, gem, spin=i * 40, sink=0.06, m="Neon")
            decal(m, "E", (0.5, 0.2, 0.42), BODY_C, BODY_R, d, "#3b3550", spin=i * 40, sink=0.03)
        else:
            decal(m, "E", (0.42, 0.24, 0.34), BODY_C, BODY_R, d, cols[i], spin=i * 40, sink=0.06, m="Slate")


# ------------------------------------------------------------------ Mega pieces
def crystal(m, base, dirv, L, w, glass, core):
    """Crystal column (box) with a chisel tip (wedge pair), growing from base along dirv."""
    dv = _norm(dirv)
    ref = (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)
    xa = _norm(_cross(dv, ref))
    xb = _cross(dv, xa)
    xa = _norm([xa[i] + xb[i] for i in range(3)])          # turn 45 deg so an edge faces outward
    body_len = L * 0.64
    c = [base[i] + dv[i] * body_len / 2 for i in range(3)]
    m.add("B", (w, body_len, w), c, glass, euler(xa, dv), m="Glass", tr=0.1)
    m.add("B", (w * 0.45, body_len * 0.9, w * 0.45), c, core, euler(xa, dv), m="Neon")
    h = L - body_len
    tb = [base[i] + dv[i] * (body_len + h / 2) for i in range(3)]
    for sg in (1, -1):
        xs = [sg * v for v in xa]
        zl = _cross(xs, dv)
        cc = [tb[i] - zl[i] * w / 4 for i in range(3)]
        m.add("W", (w, h, w / 2), cc, glass, euler(xs, dv), m="Glass", tr=0.1)


def cluster(m, base, n, spec, glass, core):
    """spec: list of (tilt_a, tilt_b, L, w) - tilt the crystal away from normal n."""
    n = _norm(n)
    t1 = _norm(_cross(n, (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)))
    t2 = _cross(n, t1)
    for (a, b, L, w) in spec:
        d = [n[i] + t1[i] * a + t2[i] * b for i in range(3)]
        bp = [base[i] + t1[i] * a * 0.35 + t2[i] * b * 0.35 for i in range(3)]
        crystal(m, bp, d, L, w, glass, core)


def geode(m):
    purple, core = "#9b5cff", "#b57bff"
    gd = (0, 0.65, 1)
    p, n = surf(TOP_C, TOP_R, gd)
    decal(m, "E", (1.9, 0.3, 1.6), TOP_C, TOP_R, gd, "#b3a9e6", sink=0.08)   # broken rim
    decal(m, "E", (1.55, 0.3, 1.3), TOP_C, TOP_R, gd, "#2d2540", sink=0.04)  # dark cavity
    decal(m, "E", (1.1, 0.25, 0.9), TOP_C, TOP_R, gd, "#7b2ff7", sink=0.0, m="Neon")
    base = [p[i] - n[i] * 0.1 for i in range(3)]
    up = _norm([n[0], n[1] + 0.9, n[2]])
    cluster(m, base, up, [(0.0, 0.0, 2.7, 0.56), (0.6, 0.1, 2.0, 0.46), (-0.6, 0.1, 2.0, 0.46),
                          (0.25, 0.65, 1.5, 0.38), (-0.3, 0.6, 1.45, 0.38)], purple, core)


def shoulder_crystals(m):
    p, n = surf(LEFT_C, LEFT_R, (-1, 0.55, -0.1))
    cluster(m, [p[i] - n[i] * 0.08 for i in range(3)], n, [(0.0, 0.0, 1.35, 0.4), (0.45, 0.3, 1.0, 0.32),
                                                           (-0.4, 0.35, 0.95, 0.3)], "#5ec8ff", "#5fe3ff")
    p, n = surf((1.05, 2.0, 0.75), (1.6, 1.3, 1.6), (1, 0.6, 0.2))
    cluster(m, [p[i] - n[i] * 0.08 for i in range(3)], n, [(0.0, 0.0, 1.25, 0.38), (-0.4, 0.3, 0.95, 0.3),
                                                           (0.45, -0.3, 0.9, 0.28)], "#ff6bd5", "#ff7ee0")


def held_gem(m):
    # big gem (a cube standing on its corner) cradled in both hands
    rot = (35.26, 0, 45)
    m.B((0.42, 0.42, 0.42), (0, 0.76, -1.56), "#5ef0ff", rot, m="Neon")
    m.B((0.53, 0.53, 0.53), (0, 0.76, -1.56), "#bdf8ff", rot, m="Glass", tr=0.45)


def crystal_shroom(m):
    m.E((0.16, 0.34, 0.16), (-1.25, 3.2, 0.0), "#e3c2ff", m="Neon")
    m.E((0.5, 0.26, 0.5), (-1.27, 3.42, -0.02), "#9b5cff", m="Glass", tr=0.1)
    m.E((0.3, 0.12, 0.3), (-1.27, 3.5, -0.02), "#e3c2ff", m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    rock(m, mega)
    if mega:
        for (c, r, dirs) in CRACKS:
            crack(m, c, r, dirs, "#c77dff", w=0.09, mat="Neon", sink=-0.01)
    else:
        for (c, r, dirs) in CRACKS:
            crack(m, c, r, dirs, "#55575f")
    face(m, mega)
    arms_feet(m, mega)
    if not mega:
        moss(m, mega)
    pebbles(m, mega)
    if not mega:
        top_hat(m, (-0.1, 3.55, 0.2), 1.25, 10)
        return m

    # ---------------------------------------------------------------- Mega: crystal geode boulder
    top_hat(m, (-0.1, 3.5, 0.15), 1.3, 10, band="#7b2ff7", mega=True)
    geode(m)
    shoulder_crystals(m)
    held_gem(m)
    crystal_shroom(m)
    m.fx.append("sparkle")
    return m
