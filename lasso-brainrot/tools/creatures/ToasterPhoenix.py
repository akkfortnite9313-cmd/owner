"""ToasterPhoenix - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a bird made of a rounded retro chrome toaster: big googly eyes and a golden beak on the front panel,
a toast slice popping out of the front slot as a crest with a little neon flame licking out of the back slot,
two toast slices fanned on each side as wings, a browning dial and a push lever, a black bakelite base,
orange bird legs, a curly power cord and a fan of flaming neon tail feathers.
Mega: Blazing Phoenix Toaster - gold-trimmed chrome glowing red-hot through the slots, a crown of neon flames,
three golden toast slices per wing with flame-edged glow, fiery eyes and a huge blazing tail.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "ToasterPhoenix"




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


def ering(m, c, rad, dy, color, th=0.14, grow=0.05, r=(0, 0, 0), **kw):
    """Ring slice hugging a (rotated) ellipsoid at local height dy (stripes, bands, collars)."""
    k = math.sqrt(max(0.02, 1 - (dy / (rad[1] / 2)) ** 2))
    pos = Frame(m, c, r).pt((0, dy, 0))
    m.E((rad[0] * k + grow, th, rad[2] * k + grow), pos, color, r, **kw)


# ------------------------------------------------------------------ palette
CHROME, CHROME_D, CHROME_L = "#d5dbe5", "#9aa3b2", "#f4f7fb"
BAKELITE, SLOT = "#22202a", "#2d1a14"
CRUST, CRUMB, TOASTED = "#b8642a", "#f3c97a", "#d9973f"
GCRUST, GCRUMB = "#e0a31a", "#ffd86b"
FLAME_R, FLAME_O, FLAME_Y = "#ff2200", "#ff5a00", "#ffa200"
BEAK, LEG = "#ffa21f", "#ff9a2a"
BODY_MEGA = "#e0302a"                 # candy-apple red chrome for the Mega form

W, H, D, R = 2.7, 2.5, 2.0, 0.5       # toaster body (rounded box)
Y0 = 1.0                              # bottom of the body (legs below)
FZ = -D / 2                           # front panel z
TOP = Y0 + H


def rounded_toaster(m, color, trim):
    """Rounded box: rounded vertical edges and top edges (bottom hidden by the bakelite base)."""
    P = dict(paint=True)
    cy = Y0 + (H - R) / 2
    hb = H - R
    m.B((W - 2 * R, hb, D), (0, cy, 0), color, **P)
    m.B((W, hb, D - 2 * R), (0, cy, 0), color, **P)
    m.B((W - 2 * R, R, D - 2 * R), (0, TOP - R / 2, 0), color, **P)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W / 2 - R), sz * (D / 2 - R)
            m.C(hb, 2 * R, (x, cy, z), color, axis="y", **P)
            m.E(2 * R, (x, TOP - R, z), color, **P)
    for sz in (-1, 1):
        m.C(W - 2 * R, 2 * R, (0, TOP - R, sz * (D / 2 - R)), color, axis="x", **P)
    for sx in (-1, 1):
        m.C(D - 2 * R, 2 * R, (sx * (W / 2 - R), TOP - R, 0), color, axis="z", **P)
    # bakelite base with a trim line
    m.B((W + 0.14, 0.28, D + 0.14), (0, Y0 + 0.1, 0), BAKELITE)
    m.B((W + 0.04, 0.08, D + 0.04), (0, Y0 + 0.34, 0), trim)


def toast(f, p, w, h, th, crust, crumb, rz=0.0, marks=True):
    """Bread slice in a Frame's XY plane centred at p (crust outline, crumb face on both sides)."""
    g = Frame(f.m, f.pt(p), (0, 0, 0))
    g.R = mm(f.R, _rot((0, 0, rz)))
    g.B((w, h * 0.62, th), (0, -h * 0.19, 0), crust, paint=True)
    g.E((w * 1.14, h * 0.62, th), (0, h * 0.18, 0), crust, paint=True)
    g.B((w * 0.82, h * 0.52, th + 0.05), (0, -h * 0.18, 0), crumb, paint=True)
    g.E((w * 0.94, h * 0.5, th + 0.05), (0, h * 0.17, 0), crumb, paint=True)
    if marks:
        g.B((w * 0.6, 0.07, th + 0.07), (0, h * 0.05, 0), TOASTED, (0, 0, 12))
    return g


def face(m, mega=False):
    ey = 2.62
    skin = BODY_MEGA if mega else CHROME
    for sd in (-1, 1):
        m.E((0.86, 0.95, 0.3), (sd * 0.6, ey - 0.02, FZ + 0.1), BAKELITE)  # dark rim so the eyes pop on chrome
        m.eye(sd * 0.6, ey, FZ + 0.06, 0.86, iris="#ff8a00" if mega else "#3b6fe0", look=(0, -0.05), blink=skin)
        m.B((0.46, 0.1, 0.1), (sd * 0.62, ey + 0.6, FZ - 0.03), BAKELITE, (0, 0, -sd * 10))
        m.C(0.06, 0.46, (sd * 1.0, 1.98, FZ - 0.01), "#ffb8cc" if mega else BLUSH, r=(0, 90, 0), tr=0.15)
    # golden beak
    m.E((0.62, 0.36, 0.7), (0, 2.02, FZ - 0.26), BEAK, (12, 0, 0))
    m.E((0.46, 0.2, 0.48), (0, 1.8, FZ - 0.16), "#e8820f", (-6, 0, 0))
    m.E(0.12, (-0.12, 2.14, FZ - 0.5), WHITE, m="Neon")


def dial_and_lever(m, mega=False):
    # browning dial on the lower front
    m.C(0.12, 0.42, (0.85, 1.42, FZ - 0.04), BAKELITE, r=(0, 90, 0))
    m.B((0.05, 0.16, 0.05), (0.85, 1.5, FZ - 0.12), WHITE)
    m.B((1.1, 0.06, 0.04), (-0.35, 1.42, FZ - 0.0), CHROME_D)  # decorative chrome line
    # push lever on the right end (below the wing)
    xs = -W / 2
    m.B((0.06, 0.9, 0.16), (xs - 0.0, 1.85, -0.25), SLOT)
    m.B((0.36, 0.16, 0.32), (xs - 0.18, 1.72, -0.25), "#e8283c" if not mega else GOLD)


def slots(m, mega=False):
    for z in (-0.35, 0.35):
        m.B((W - 0.7, 0.06, 0.3), (0, TOP + 0.005, z), SLOT)
        if mega:
            m.B((W - 0.8, 0.07, 0.12), (0, TOP + 0.01, z), FLAME_O, m="Neon")  # red-hot coils


def crest(m, mega=False):
    """Toast popping out of the front slot + a flame licking out of the back slot."""
    f = Frame(m, (0, TOP + 0.35, -0.35), (0, 0, -6))
    toast(f, (0, 0.0, 0), 1.45, 1.5, 0.2, GCRUST if mega else CRUST, GCRUMB if mega else CRUMB)
    if not mega:
        for x, tx, h, col in ((0.0, 0.05, 1.15, FLAME_O), (-0.55, -0.8, 0.8, FLAME_R), (0.55, 0.8, 0.85, FLAME_R)):
            m.seg((x, TOP - 0.05, 0.38), (tx, TOP + h, 0.5), 0.46, col, kind="E", m="Neon")
        m.seg((0.0, TOP + 0.0, 0.38), (0.05, TOP + 0.7, 0.45), 0.26, FLAME_Y, kind="E", m="Neon")


def wings(m, mega=False):
    n = 3 if mega else 2
    crust, crumb = (GCRUST, GCRUMB) if mega else (CRUST, CRUMB)
    for sd in (-1, 1):
        f = Frame(m, (sd * (W / 2 + 0.05), 2.55, 0.15), (0, sd * 22, 0))
        for i in range(n):
            t = i / max(1, n - 1)
            ang = 18 + t * (52 if mega else 40)
            a = math.radians(ang)
            L = 0.75 + (0.08 if mega else 0.0)
            p = (sd * (0.25 + math.sin(a) * L), math.cos(a) * L - 0.1 - t * 0.15, 0.12 * i)
            w_, h_ = (1.15, 1.35) if not mega else (1.2 + 0.1 * t, 1.45 + 0.1 * t)
            toast(f, p, w_, h_, 0.18, crust, crumb, rz=-sd * ang, marks=i == 0)
        # flame flight feathers fanning out behind the toast slices (they make the toast read as wings)
        feathers = (((22, 2.0), (48, 1.85), (74, 1.5)) if not mega else
                    ((6, 2.5), (24, 2.8), (42, 2.65), (60, 2.3), (76, 1.7)))
        for j, (phi, L) in enumerate(feathers):
            a = math.radians(phi)
            root = (sd * 0.15, -0.05, -0.12)
            d = (sd * math.sin(a), math.cos(a), 0)
            c = [root[k] + d[k] * L / 2 for k in range(3)]
            f.E((0.5 if mega else 0.42, L, 0.14), c, FLAME_R if j % 2 else FLAME_O, (0, 0, -sd * phi), m="Neon")
            if mega and j in (1, 2, 3):
                c2 = [root[k] + d[k] * L * 0.4 for k in range(3)]
                f.E((0.26, L * 0.6, 0.18), c2, FLAME_Y, (0, 0, -sd * phi), m="Neon")


def tail(m, mega=False):
    """Fan of flaming neon tail feathers out of the back."""
    root = (0, 2.55, D / 2 - 0.2)
    phis = (-56, -28, 0, 28, 56) if not mega else (-66, -44, -22, 0, 22, 44, 66)
    for i, phi in enumerate(phis):
        p = math.radians(phi)
        d = _norm((math.sin(p) * 0.8, 0.55 + 0.45 * math.cos(p), 0.62))
        L = (1.95 if not mega else 2.45) - abs(phi) / 150.0
        tip = [root[k] + d[k] * L for k in range(3)]
        m.seg(root, tip, 0.5, FLAME_R if i % 2 else FLAME_O, kind="E", m="Neon")
        mid = [root[k] + d[k] * L * 0.55 for k in range(3)]
        m.seg(root, mid, 0.28, FLAME_Y, kind="E", m="Neon")


def legs(m):
    for sd in (-1, 1):
        x = sd * 0.62
        m.seg((x, Y0 + 0.05, 0.05), (x, 0.12, -0.05), 0.26, LEG, kind="E")
        for k in (-1, 0, 1):
            a = math.radians(k * 32)
            m.E((0.15, 0.12, 0.55), (x + math.sin(a) * 0.24, 0.07, -0.05 - 0.24 * math.cos(a)), LEG, (0, -k * 32, 0))
        m.E((0.13, 0.1, 0.34), (x, 0.06, 0.14), LEG)


def cord(m):
    """Curly power cord trailing behind, with a little plug on the ground."""
    pts = [(0.75, Y0 + 0.3, D / 2), (1.05, 0.75, 1.35), (0.8, 0.35, 1.7), (1.15, 0.12, 1.95)]
    for k in range(len(pts) - 1):
        m.seg(pts[k], pts[k + 1], 0.12, BAKELITE, kind="E")
    m.B((0.3, 0.22, 0.34), (1.18, 0.11, 2.12), BAKELITE)
    for sd in (-1, 1):
        m.B((0.05, 0.05, 0.18), (1.18 + sd * 0.07, 0.11, 2.36), CHROME_D)


# ------------------------------------------------------------------ Mega pieces
def flame_crown(m):
    """Crown of neon flame tongues fanning out of the back slot, gold bands along the top edges."""
    for k, phi in enumerate((-50, -25, 0, 25, 50)):
        p = math.radians(phi)
        d = _norm((math.sin(p) * 0.7, 1.0, 0.15))
        L = 1.35 - abs(phi) / 160.0
        base = (phi / 50 * 0.75, TOP - 0.05, 0.35)
        tip = [base[i] + d[i] * L for i in range(3)]
        m.seg(base, tip, 0.5, (FLAME_R, FLAME_O, FLAME_O, FLAME_O, FLAME_R)[k], kind="E", m="Neon")
        mid = [base[i] + d[i] * L * 0.6 for i in range(3)]
        m.seg(base, mid, 0.28, FLAME_Y, kind="E", m="Neon")
    for sz in (-1, 1):
        m.C(W - 2 * R + 0.02, 0.18, (0, TOP - 0.02, sz * (D / 2 - 0.12)), GOLD, axis="x", m="Metal")
    m.E(0.24, (0, TOP + 0.04, -(D / 2 - 0.12)), FLAME_O, m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    rounded_toaster(m, BODY_MEGA if mega else CHROME, GOLD if mega else CHROME_D)
    face(m, mega)
    dial_and_lever(m, mega)
    slots(m, mega)
    wings(m, mega)
    tail(m, mega)
    legs(m)
    m.fx.append("fire")
    if not mega:
        crest(m)
        cord(m)
        return m

    # ---------------------------------------------------------------- Mega: Blazing Phoenix Toaster
    crest(m, mega=True)
    flame_crown(m)
    cord(m)
    m.fx.append("sparkle")
    return m
