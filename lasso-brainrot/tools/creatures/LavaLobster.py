"""LavaLobster - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chunky red chibi lobster with big googly eyes on short stalks, neat curved antennae, two raised
crusher claws with glowing lava between the pincers, tidy jointed walking legs, a segmented tail with
basalt plates and a fan, and glowing lava cracks running through dark cooled-rock patches on its back.
Mega: Magma Emperor - deeper crimson shell crackling with lava seams, an obsidian crown with molten spikes
and drips, obsidian-plated claws with blazing neon pincers (one holding a molten orb), a royal crimson cape
with gold trim and a lava hem, and a glowing tail fan.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "LavaLobster"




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
RED, RED_D, RED_L, CRIM, CRIM_D = "#e3342f", "#a91f1a", "#ff7a5c", "#b81d2a", "#7d1020"
ROCK, ROCK_D = "#3b2b2b", "#2a1d24"
LAVA, LAVA_Y, LAVA_R = "#ff7a1a", "#ffc23a", "#ff3d1a"
GOLDL = "#ffcc33"

CARA_C, CARA_R = (0, 1.68, -0.1), (2.6, 2.3, 2.6)
EYE_Y = 3.95


def shell(mega):
    return (CRIM, CRIM_D) if mega else (RED, RED_D)


def carapace(m, mega=False):
    col, dk = shell(mega)
    m.E(CARA_R, CARA_C, col, paint=True)
    # little rostrum spike between the eye stalks
    zr = Model.front(CARA_C, CARA_R, 0, 2.5)
    m.seg((0, 2.38, zr + 0.1), (0, 2.6, zr - 0.36), 0.24, col, kind="E", paint=True)
    # face: wide open smile with a tongue, little mandibles, blush
    zm = Model.front(CARA_C, CARA_R, 0, 1.62)
    m.E((0.86, 0.48, 0.3), (0, 1.62, zm + 0.05), MOUTH)
    m.E((0.5, 0.2, 0.2), (0, 1.51, zm - 0.03), TONGUE)
    m.teeth(0, 1.78, zm - 0.06, 0.4, n=2, h=0.13)
    for sd in (-1, 1):
        zz = Model.front(CARA_C, CARA_R, sd * 0.5, 1.45)
        m.E((0.16, 0.26, 0.12), (sd * 0.5, 1.45, zz), dk)
        # glowing lava veins on the upper cheeks
        for d, L, spin in (((sd * 0.62, 0.42, -0.66), 0.42, sd * 60), ((sd * 0.74, 0.22, -0.64), 0.32, -sd * 30)):
            decal(m, "B", (L, 0.1, 0.08), CARA_C, CARA_R, d, LAVA, spin=spin, sink=-0.02, m="Neon")
        decal(m, "C", (0.05, 0.46, 0.46), CARA_C, CARA_R, fdir(CARA_C, CARA_R, sd * 0.85, 1.85), BLUSH, tr=0.2)
    # cooled-lava rock patches on the back with glowing seams
    for d, s, spin in (((0.0, 1.0, 0.25), (1.25, 0.1, 1.0), 0), ((0.62, 0.62, 0.6), (0.95, 0.1, 0.8), 30),
                       ((-0.62, 0.62, 0.6), (0.95, 0.1, 0.8), -30)):
        decal(m, "E", s, CARA_C, CARA_R, d, ROCK, spin=spin, sink=0.03)
    for d, L, spin in (((0.3, 0.9, 0.45), 0.7, 60), ((-0.3, 0.9, 0.45), 0.7, -60), ((0.0, 0.75, 0.75), 0.6, 0),
                       ((0.75, 0.4, 0.35), 0.55, 80), ((-0.75, 0.4, 0.35), 0.55, -80)):
        decal(m, "B", (L, 0.12, 0.09), CARA_C, CARA_R, d, LAVA, spin=spin, sink=-0.02, m="Neon")


def eyes(m, mega=False):
    col, dk = shell(mega)
    for sd in (-1, 1):
        base = (sd * 0.42, 2.55, -0.85)
        top = (sd * 0.6, EYE_Y - 0.25, -1.0)
        m.seg(base, top, 0.32, col, kind="C", paint=True)
        m.E((0.4, 0.14, 0.4), (sd * 0.5, 3.05, -0.92), dk, paint=True)  # stalk ring
        sock = (sd * 0.62, EYE_Y, -1.0)
        m.E(0.74, sock, col, paint=True)
        m.eye(sd * 0.62, EYE_Y, -1.0 - 0.37 + 0.12, 0.72, iris="#ffb000", look=(0, -0.05), blink=col)


def antennae(m, mega=False):
    """Two neat curved antennae (tapering bead chain) sweeping up, out and back."""
    col, dk = shell(mega)
    for sd in (-1, 1):
        pts = [(sd * 0.22, 2.3, -1.15), (sd * 0.42, 3.3, -1.55), (sd * 0.85, 4.25, -1.6), (sd * 1.35, 4.85, -1.2),
               (sd * 1.75, 5.05, -0.55)]
        for k in range(len(pts) - 1):
            m.seg(pts[k], pts[k + 1], 0.19 - k * 0.03, col, kind="E", paint=True)
        m.E(0.14, pts[-1], LAVA if not mega else LAVA_Y, m="Neon")


def claw(m, sd, mega=False):
    col, dk = shell(mega)
    sh, el, wr = (sd * 1.05, 1.75, -0.5), (sd * 1.62, 2.25, -0.8), (sd * 1.8, 2.95, -1.0)
    m.seg(sh, el, 0.5, col, kind="E", paint=True)
    m.E(0.48, el, dk, paint=True)
    m.seg(el, wr, 0.58, col, kind="E", paint=True)
    f = Frame(m, (sd * 1.85, 3.48, -1.1), (52, sd * -14, sd * 8))
    f.E((1.1, 1.0, 1.3), (0, 0, 0), col, paint=True)                          # palm
    if mega:  # molten glowing pincers
        f.E((0.6, 0.44, 1.25), (0, 0.27, -1.0), LAVA, (-12, 0, 0), m="Neon")
        f.E((0.52, 0.38, 1.05), (0, -0.3, -0.88), LAVA_R, (16, 0, 0), m="Neon")
    else:
        f.E((0.6, 0.44, 1.25), (0, 0.27, -1.0), col, (-12, 0, 0), paint=True)     # upper (fixed) finger
        f.E((0.52, 0.38, 1.05), (0, -0.3, -0.88), dk, (16, 0, 0), paint=True)     # lower finger
    glow = LAVA_Y if mega else LAVA
    f.E((0.38, 0.24, 0.8), (0, -0.02, -0.92), glow, (2, 0, 0), m="Neon")      # lava glowing between pincers
    if mega:
        f.E((1.14, 0.62, 1.1), (0, 0.24, 0.12), ROCK_D)                         # obsidian knuckle plate
        f.B((0.9, 0.08, 0.1), (0, 0.56, 0.08), LAVA, (0, 30, 0), m="Neon")      # seam across it
    for k in range(2):
        f.E(0.14, (0, 0.08, -0.74 - k * 0.32), WHITE)                         # pincer teeth
    if not mega:
        f.B((0.08, 0.1, 0.7), (sd * 0.56, 0.12, -0.1), LAVA, (0, 0, 0), m="Neon")  # crack on the palm
    return f


def legs(m, mega=False):
    col, dk = shell(mega)
    for sd in (-1, 1):
        for i, z in enumerate((-0.5, 0.1, 0.62)):
            hip = (sd * (0.95 - i * 0.05), 0.95, z)
            knee = (sd * 1.5, 1.02, z + 0.05 + i * 0.06)
            foot = (sd * 1.66, 0.14, z + 0.1 + i * 0.1)
            m.seg(hip, knee, 0.28, col, kind="E", paint=True)
            m.E(0.3, knee, dk, paint=True)
            m.seg(knee, foot, 0.25, col, kind="E", paint=True)
            m.E((0.26, 0.2, 0.3), (foot[0], 0.1, foot[2] - 0.04), dk, paint=True)


def tail(m, mega=False):
    col, dk = shell(mega)
    segs = [((0, 1.3, 1.05), (2.1, 1.45, 1.05)), ((0, 1.13, 1.68), (1.75, 1.25, 0.95)),
            ((0, 0.96, 2.25), (1.45, 1.05, 0.85)), ((0, 0.8, 2.75), (1.15, 0.85, 0.75))]
    for i, (c, r) in enumerate(segs):
        m.E(r, c, col if i % 2 == 0 else dk, paint=True)
        if not mega:
            decal(m, "E", (r[0] * 0.62, 0.08, r[2] * 0.55), c, r, (0, 1, 0.15), ROCK, sink=0.04)
    for c in ((0, 1.39, 1.37), (0, 1.18, 1.98), (0, 0.98, 2.52)):
        m.B((0.9, 0.08, 0.1), c, LAVA, (-12, 0, 0), m="Neon")
    # tail fan: telson + 4 uropods
    fan = LAVA if mega else col
    for k, (ang, L) in enumerate(((0, 0.95), (-26, 0.85), (26, 0.85), (-50, 0.72), (50, 0.72))):
        a = math.radians(ang)
        c = (math.sin(a) * L * 0.5, 0.7, 3.05 + math.cos(a) * L * 0.5)
        m.E((0.5, 0.16, L), c, fan if k == 0 else col, (0, ang, 0), paint=fan != LAVA or k != 0,
            m="Neon" if (mega and k == 0) else "SmoothPlastic")


# ------------------------------------------------------------------ Mega pieces
def spike(m, base, h, w, color, r=(0, 0, 0), th=0.22, mat="SmoothPlastic"):
    """Isosceles spike (two wedges back to back) standing on base (rotated by r)."""
    f = Frame(m, base, r)
    f.W((th, h, w / 2), (0, h / 2, -w / 4), color, m=mat)
    f.W((th, h, w / 2), (0, h / 2, w / 4), color, (0, 180, 0), m=mat)
    return f.pt((0, h, 0))


def obsidian_crown(m):
    cy, cz = 2.72, 0.0
    m.C(0.6, 1.62, (0, cy + 0.28, cz), ROCK_D, axis="y")
    m.C(0.16, 1.7, (0, cy + 0.06, cz), GOLDL, axis="y", m="Metal")
    m.C(0.16, 1.7, (0, cy + 0.52, cz), GOLDL, axis="y", m="Metal")
    m.C(0.1, 1.36, (0, cy + 0.6, cz), LAVA, axis="y", m="Neon")  # molten pool on top
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 46)
        x, z = math.cos(a) * 0.66, cz + math.sin(a) * 0.66
        h = 1.3 if k == 2 else (1.05 if k in (1, 3) else 0.85)
        tip = spike(m, (x, cy + 0.5, z), h, 0.56, ROCK_D, r=(0, -math.degrees(a) + 90, 0))
        m.E(0.24, tip, LAVA_Y, m="Neon")
    for x, L in ((-0.45, 0.34), (0.48, 0.3)):
        z = cz - math.sqrt(max(0, 0.8 ** 2 - x * x))
        m.E((0.14, L, 0.14), (x, cy + 0.3 - L * 0.2, z + 0.02), LAVA, m="Neon")  # drips
    m.E((0.3, 0.36, 0.14), (0, cy + 0.3, cz - 0.82), "#ff2a6a", m="Neon")


def lava_train(m):
    """Molten lava flowing down the back of the tail like an emperor's train, with dark crust flecks."""
    for i, (c, r) in enumerate((((0, 1.3, 1.05), (2.1, 1.45, 1.05)), ((0, 1.13, 1.68), (1.75, 1.25, 0.95)),
                                ((0, 0.96, 2.25), (1.45, 1.05, 0.85)), ((0, 0.8, 2.75), (1.15, 0.85, 0.75)))):
        decal(m, "E", (r[0] * 0.5, 0.1, r[2] * 0.95), c, r, (0, 1, 0.2), LAVA, sink=0.0, m="Neon")
        decal(m, "E", (r[0] * 0.18, 0.1, r[2] * 0.3), c, r, ((-1) ** i * 0.12, 1, 0.1), ROCK_D, sink=-0.03)


def molten_orb(m, f):
    m.E(0.6, f.pt((0, -0.02, -1.5)), LAVA, m="Neon")
    m.E(0.3, f.pt((0, 0.06, -1.62)), LAVA_Y, m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    carapace(m, mega)
    eyes(m, mega)
    antennae(m, mega)
    frames = {sd: claw(m, sd, mega) for sd in (-1, 1)}
    legs(m, mega)
    tail(m, mega)
    m.fx.append("fire")
    if not mega:
        return m

    # ---------------------------------------------------------------- Mega: Magma Emperor
    obsidian_crown(m)
    lava_train(m)
    molten_orb(m, frames[1])
    m.fx.append("sparkle")
    return m
