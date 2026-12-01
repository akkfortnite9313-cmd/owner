"""WobblePug - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby fawn pug with a big round head, dark velvet muzzle and droopy ears, forehead
wrinkles, huge shiny eyes, a pink tongue hanging out, a tight curly tail, a cream chest, stubby legs
with little toenails, a red collar with a buckle and a gold tag, and a striped propeller beanie.
Mega: Circus Star Pug - the wobbliest act in town: he balances (leaning a little, of course) with all
four paws on a big striped circus ball ringed with glowing marquee bulbs and a glowing star, wears a
frilly pastel ruff collar, and his beanie turned into a glittering gold-and-ruby show beanie with a
four-blade propeller and a shining star on top.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "WobblePug"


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
FAWN, FAWN2, CREAM, MASK, MASK2 = "#e6c391", "#d9b27c", "#f7e6c4", "#5a3d2c", "#1c120c"
WRINKLE, NAIL = "#b48a58", "#4e3a2c"
RED, GOLDC = "#e63946", "#ffc93a"
BODY_C, BODY_R = (0, 1.85, 0.55), (2.6, 2.1, 3.2)
HEAD_C, HEAD_R = (0, 3.3, -1.15), (2.8, 2.45, 2.35)
MUZ_C, MUZ_R = (0, 2.88, -1.98), (1.72, 1.18, 0.98)
COLLAR_C, COLLAR_R, COLLAR_TILT = (0, 2.55, -0.85), (2.3, 0.34, 1.9), -28


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def collar_pt(a, out=0.0, dy=0.0):
    """Point on the tilted collar ring at angle a (deg, 270 = front), pushed outward by `out`."""
    ar = math.radians(a)
    lx = math.cos(ar) * (COLLAR_R[0] / 2 + out)
    lz = math.sin(ar) * (COLLAR_R[2] / 2 + out)
    t = math.radians(COLLAR_TILT)
    return (COLLAR_C[0] + lx, COLLAR_C[1] + dy - math.sin(t) * lz, COLLAR_C[2] + math.cos(t) * lz)


def pug(m, mega=False):
    # body, cream chest/belly, back rolls
    m.E(BODY_R, BODY_C, FAWN, paint=True)
    m.E((2.1, 1.5, 2.8), (0, 1.6, 0.35), CREAM, paint=True)
    for k, z in enumerate((-0.05, 0.3)):
        m.E((2.0 - k * 0.2, 0.12, 0.2), (0, 2.82 - k * 0.04, z), WRINKLE, (8, 0, 0), paint=True)
    # legs + paws with toenails (Mega: all four paws gathered on top of the circus ball)
    for sd in (-1, 1):
        if mega:
            front = [((sd * 0.7, 1.45, -0.42), (sd * 0.46, 0.35, 0.02), 0.7, (sd * 0.44, 0.2, -0.08))]
            m.E((0.95, 1.2, 1.25), (sd * 0.86, 1.25, 1.35), FAWN, paint=True)
            hind = [((sd * 0.82, 1.05, 1.42), (sd * 0.48, 0.35, 1.1), 0.64, (sd * 0.46, 0.2, 1.08))]
            for a, b, d, paw in front + hind:
                m.seg(a, b, d, FAWN, kind="E", paint=True)
                m.E((0.74, 0.38, 0.86), paw, CREAM, paint=True)
                for t in (-1, 0, 1):
                    m.E((0.12, 0.09, 0.12), (paw[0] + t * 0.2, 0.13, paw[2] - 0.4 + abs(t) * 0.05), NAIL)
            continue
        m.E((0.72, 1.35, 0.72), (sd * 0.72, 0.72, -0.4), FAWN, paint=True)
        m.E((0.95, 1.25, 1.3), (sd * 0.88, 1.18, 1.45), FAWN, paint=True)
        m.E((0.66, 0.95, 0.66), (sd * 0.82, 0.52, 1.6), FAWN, paint=True)
        for z in (-0.55, 1.42):
            x = sd * (0.72 if z < 0 else 0.82)
            m.E((0.8, 0.4, 0.92), (x, 0.2, z), CREAM, paint=True)
            for t in (-1, 0, 1):
                m.E((0.12, 0.09, 0.12), (x + t * 0.21, 0.13, z - 0.42 + abs(t) * 0.05), NAIL)
    # head + muzzle + jowls
    m.E(HEAD_R, HEAD_C, FAWN, paint=True)
    m.E(MUZ_R, MUZ_C, MASK, paint=True)
    for sd in (-1, 1):
        m.E((0.72, 0.56, 0.7), (sd * 0.36, 2.5, -2.0), MASK, paint=True)
    decal(m, "E", (0.62, 0.22, 0.32), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0, 3.3), FAWN2, sink=0.06, paint=True)  # nose fold
    # nose
    decal(m, "E", (0.7, 0.4, 0.44), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, 0, 3.04), MASK2, sink=0.08)
    decal(m, "E", (0.2, 0.06, 0.12), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, -0.13, 3.16), WHITE, sink=-0.13, m="Neon")
    for sd in (-1, 1):
        decal(m, "E", (0.12, 0.06, 0.08), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.15, 2.98), "#0a0604", sink=-0.12)
    # mouth: lip split + smile on the muzzle, pink tongue hanging out below it
    surface_line(m, MUZ_C, MUZ_R, [(0, 2.84), (0, 2.66)], 0.06, BLACK, sink=0.0)
    surface_line(m, MUZ_C, MUZ_R, [(-0.5, 2.74), (-0.25, 2.62), (0, 2.6), (0.25, 2.62), (0.5, 2.74)], 0.07, BLACK,
                 sink=0.0)
    m.E((0.4, 0.56, 0.22), (0.1, 2.3, -2.42), TONGUE, (-18, 0, -6))
    m.B((0.04, 0.34, 0.05), (0.1, 2.27, -2.54), "#e0557a", (-18, 0, -6))
    # eyes, blush, forehead wrinkles
    for sd in (-1, 1):
        x, y = sd * 0.7, 3.46
        m.eye(x, y, Model.front(HEAD_C, HEAD_R, x, y) + 0.12, 0.96, iris="#5a3214", look=(-sd * 0.12, -0.05),
              blink=FAWN)
        decal(m, "C", (0.06, 0.5, 0.5), HEAD_C, HEAD_R, on_head(sd * 1.12, 2.92), BLUSH, tr=0.2)
    for k, (y, w) in enumerate(((3.98, 0.42), (4.14, 0.5), (4.3, 0.36))):
        surface_line(m, HEAD_C, HEAD_R, [(-w, y - 0.06), (0, y + 0.03), (w, y - 0.06)], 0.07, WRINKLE, sink=0.01)
    # droopy ears (flap + folded tip)
    for sd in (-1, 1):
        m.E((0.82, 1.02, 0.3), (sd * 1.3, 3.85, -1.22), MASK, (8, 0, sd * 42), paint=True)
        m.E((0.6, 0.62, 0.28), (sd * 1.56, 3.42, -1.36), MASK, (12, 0, sd * 12), paint=True)
    # tight curly tail on the rump: a spiral of overlapping beads (one smooth curl)
    tf = Frame(m, (0.08, 2.66, 1.83), (-50, 0, 0))     # lies on the sloped rump
    n = 8
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(-70 + t * 400)
        r = 0.32 - t * 0.2
        s = 0.38 - t * 0.12
        tf.E((s, s, s * 0.9), (math.cos(a) * r, math.sin(a) * r, t * 0.14), FAWN2 if i in (3, 6) else FAWN,
             paint=True)
    if not mega:
        # red collar round the neck with a gold buckle and a round gold tag with a paw print
        m.E(COLLAR_R, COLLAR_C, RED, (COLLAR_TILT, 0, 0))
        bp = collar_pt(318, out=0.02)
        m.B((0.32, 0.3, 0.1), bp, GOLDC, (COLLAR_TILT * 0.5, -40, 0), m="Metal")
        fp = collar_pt(270, out=-0.02, dy=-0.2)
        m.E((0.44, 0.44, 0.1), fp, GOLDC, (14, 0, 0), m="Metal")
        m.E((0.16, 0.13, 0.04), (fp[0], fp[1] - 0.02, fp[2] - 0.06), "#b07a10", (14, 0, 0))


def beanie(m, x, y, z, w, mega=False):
    """Striped propeller beanie: dome, two stripes, brim, visor, post, hub and blades.
    Mega: a glittering gold-and-ruby show beanie with a four-blade propeller and a glowing star on top."""
    dome, s1, s2, trim = ("#d61f45", GOLDC, "#fff1a8", GOLDC) if mega else ("#3c78ff", "#ff4d4d", "#ffd23f", "#ffd23f")
    m.E((w * 1.06, w * 0.7, w * 1.06), (x, y, z), dome)
    for i, (col, dy) in enumerate(((s1, 0.06), (s2, 0.2))):
        k = math.sqrt(max(0.02, 1 - (dy / 0.35) ** 2))
        m.E((w * 1.06 * k + 0.06, w * 0.12, w * 1.06 * k + 0.06), (x, y + w * dy, z), col,
            m="Foil" if (mega and i == 0) else "SmoothPlastic")
    m.C(0.12, w * 1.12, (x, y - w * 0.1, z), trim)
    m.E((w * 0.5, 0.1, w * 0.36), (x, y - w * 0.06, z - w * 0.5), trim, (-14, 0, 0))     # little visor
    m.C(w * 0.3, 0.14, (x, y + w * 0.46, z), "#9aa0aa", m="Metal")
    if not mega:
        for yaw, col in ((25, "#ff4d4d"), (115, "#3cc8ff")):
            m.B((w * 1.45, 0.07, w * 0.26), (x, y + w * 0.62, z), col, (0, yaw, 6))
        m.E(0.22, (x, y + w * 0.66, z), "#ffd23f")
        return
    for k in range(4):
        yaw = 20 + k * 90
        ar = math.radians(yaw)
        cx_, cz_ = x + math.cos(ar) * w * 0.42, z - math.sin(ar) * w * 0.42
        m.B((w * 0.78, 0.07, w * 0.24), (cx_, y + w * 0.62, cz_), ("#3cc8ff", "#7be07b", "#ff5fa8", "#ffd23f")[k],
            (0, yaw, 6))
        m.E((w * 0.16, 0.09, w * 0.24), (x + math.cos(ar) * w * 0.8, y + w * 0.62 + 0.06 * math.sin(math.radians(6)),
                                         z - math.sin(ar) * w * 0.8), WHITE, (0, yaw, 6), m="Neon")
    m.E(0.3, (x, y + w * 0.66, z), "#ff3d6e", m="Neon")


# ------------------------------------------------------------------ Mega pieces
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


def star(m, c, size, color, t=0.1, neon=False, normal=(0, 0, -1), up=(0, 1, 0)):
    """Five-pointed star made of 10 wedge halves, lying in the plane facing `normal`."""
    n = _norm(normal)
    u = _norm(up)
    r_ = _cross(u, n)
    R, ri = size / 2, size / 2 * 0.45
    kw = {"m": "Neon"} if neon else {}

    def p(rad, ang):
        a = math.radians(ang)
        return [c[i] + (r_[i] * math.cos(a) + u[i] * math.sin(a)) * rad for i in range(3)]
    for k in range(5):
        ang = 90 + k * 72
        tip = p(R, ang)
        for s in (-1, 1):
            inner = p(ri, ang + s * 36)
            # right angle at the foot of the tip's axis on the inner chord
            mid = p(ri * math.cos(math.radians(36)), ang)
            rtri(m, mid, inner, tip, t, color, **kw)


def circus_ball(m, R, cz):
    """Big circus ball: white with red/yellow/blue meridian bands, a gold top cap, a glowing star on the
    front and a ring of glowing marquee bulbs round the equator."""
    c = (0, R + 0.06, cz)
    d = 2 * R
    m.E(d, c, "#fdfbf6")
    for k, col in enumerate(("#e63946", "#ffc93a", "#3c78ff")):
        m.E((d * 0.5, d * 1.05, d * 1.05), c, col, (0, 30 + k * 60, 0))
    m.C(0.14, d * 0.3, (0, d + 0.04, cz), GOLDC, axis="y", m="Metal")
    star(m, (0, R * 1.08 + 0.06, cz - R * 1.04), R * 0.8, "#fff36b", t=0.1, neon=True, normal=(0, -0.08, -1))
    for i in range(10):
        a = math.radians(i * 36 + 18)
        m.E(0.2, (math.cos(a) * R * 1.03, R * 0.98 + 0.06, cz + math.sin(a) * R * 1.03),
            ("#fff36b", "#ff5fa8", "#5fe0ff")[i % 3], m="Neon")


def ruff(m):
    """Frilly pastel ruff collar: a white frill disc round the tilted neck ring with pleated puffs on it."""
    m.E((COLLAR_R[0] + 0.62, 0.26, COLLAR_R[2] + 0.62), COLLAR_C, "#fff6fb", (COLLAR_TILT, 0, 0), m="Fabric")
    n = 18
    for i in range(n):
        a = i * 360 / n + 10
        p = collar_pt(a, out=0.16)
        ar = math.radians(a)
        t = math.radians(COLLAR_TILT)
        tx, tz = -math.sin(ar) * COLLAR_R[0], math.cos(ar) * COLLAR_R[2]
        tangent = _norm((tx, -math.sin(t) * tz, math.cos(t) * tz))
        up = (0, math.cos(t), math.sin(t))
        # thin along the ring tangent, tall and wide outward: overlapping pleats
        m.add("E", (0.4, 0.6, 0.76), p, ("#ffffff", "#ffb3d1", "#ffffff", "#bff0ff")[i % 4], euler(tangent, up))
    fp = collar_pt(270, out=0.3, dy=-0.05)
    m.E(0.3, fp, "#ff4d6d")                                                                 # pom-pom button


def build(stage=1):
    m = Model()
    if stage != 2:
        pug(m)
        beanie(m, 0, 4.42, -1.12, 1.85)
        return m

    # ---------------------------------------------------------------- Mega: Circus Star Pug
    R, cz, k = 0.98, 0.45, 0.8
    circus_ball(m, R, cz)
    p = Model()
    pug(p, mega=True)
    ruff(p)
    beanie(p, 0, 4.42, -1.12, 1.85, mega=True)
    top = 2 * R - 0.04
    merge(m, p, (0.04, top, 0.0), r=(0, 0, 5), k=k)   # leaning a little: it's a wobbly act
    m.fx.append("sparkle")
    return m
