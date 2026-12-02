"""LavaLobster - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a round, glossy red chibi lobster carrying a little smoking volcano on its back like a backpack.
Big amber eyes on short stalks, a pale peach muzzle with an open grin and buck teeth, long whip antennae
sweeping back behind the eyes, two chunky "pinch pinch" claws held out at the sides with lava glowing
between the pincers, six stubby legs, a segmented tail and a five-lobed tail fan.
Mega: Magma Emperor - the volcano has grown into an erupting obsidian peak ringed with glowing spikes and a
lava fountain, molten rivers run down the shell, the claws wear obsidian gauntlets with gold cuffs and
molten pincers, obsidian plates with lava seams line the tail and the tail fan glows.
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




def spike(m, base, h, w, color, r=(0, 0, 0), th=0.22, mat="SmoothPlastic"):
    """Isosceles spike (two wedges back to back) standing on base (rotated by r). Returns the tip."""
    f = Frame(m, base, r)
    f.W((th, h, w / 2), (0, h / 2, -w / 4), color, m=mat)
    f.W((th, h, w / 2), (0, h / 2, w / 4), color, (0, 180, 0), m=mat)
    return f.pt((0, h, 0))


# ------------------------------------------------------------------ palette
RED, RED_M, RED_D = "#ff4a36", "#ec3a2b", "#c4281f"
CRIM, CRIM_M, CRIM_D = "#e0262f", "#c81e2a", "#8e1220"
PEACH = "#ffdcc4"
ROCK, ROCK_D, OBSID = "#7a7286", "#4f4858", "#2b2433"
LAVA, LAVA_Y, LAVA_R = "#ff6a14", "#ffc02e", "#ff3b1a"
GOLDL = "#ffcc33"

CARA_C, CARA_R = (0, 1.6, 0.0), (2.9, 2.5, 2.7)
MUZ_C, MUZ_R = (0, 1.36, -0.95), (1.9, 1.25, 1.0)
EYE_Y = 3.3
VOL_X, VOL_Z = 0.0, 0.22
TAIL = [((0, 1.2, 1.45), (2.0, 1.35, 1.05)), ((0, 0.98, 2.05), (1.65, 1.12, 0.92)),
        ((0, 0.78, 2.58), (1.3, 0.92, 0.8)), ((0, 0.6, 3.02), (0.98, 0.72, 0.68))]


def pal(mega):
    return (CRIM, CRIM_M, CRIM_D) if mega else (RED, RED_M, RED_D)


def shell(m, mega=False):
    col, mid, dk = pal(mega)
    m.E(CARA_R, CARA_C, col, paint=True)
    m.E(MUZ_R, MUZ_C, PEACH, paint=True)                       # pale muzzle / underside
    # rostrum: little nose spike between the eye stalks
    m.seg((0, 2.45, -0.78), (0, 2.62, -1.22), 0.24, col, kind="E", paint=True)
    # face: open grin with buck teeth and a tongue, blush
    zm = Model.front(MUZ_C, MUZ_R, 0, 1.36)
    m.E((0.78, 0.46, 0.3), (0, 1.36, zm + 0.06), MOUTH)
    m.E((0.46, 0.2, 0.2), (0, 1.25, zm - 0.01), TONGUE)
    m.teeth(0, 1.52, zm - 0.05, 0.34, n=2, h=0.15)
    for sd in (-1, 1):
        decal(m, "C", (0.05, 0.38, 0.38), MUZ_C, MUZ_R, fdir(MUZ_C, MUZ_R, sd * 0.6, 1.56), BLUSH, tr=0.15)
    # shell speckles on the back (darker dots) - stage 1 only, the Mega has lava rivers instead
    if not mega:
        for d in ((0.8, 0.55, 0.15), (-0.85, 0.5, 0.25), (0.55, 0.35, 0.8), (-0.5, 0.3, 0.85)):
            decal(m, "C", (0.06, 0.34, 0.3), CARA_C, CARA_R, d, dk, sink=0.02, paint=True)


def eyes(m, mega=False):
    col, mid, dk = pal(mega)
    for sd in (-1, 1):
        m.seg((sd * 0.48, 2.5, -0.72), (sd * 0.62, 3.05, -0.92), 0.36, col, kind="C", paint=True)
        sock = (sd * 0.64, EYE_Y, -0.95)
        m.E(0.9, sock, col, paint=True)
        m.eye(sd * 0.64, EYE_Y, -0.95 - 0.45 + 0.1, 0.8, iris=("#ff7a00" if mega else "#ffad1f"),
              look=(-sd * 0.15, -0.1), blink=col)


def antennae(m, mega=False):
    """Two long whip antennae rising behind the eye stalks and sweeping back over the volcano."""
    col, mid, dk = pal(mega)
    for sd in (-1, 1):
        pts = [(sd * 0.2, 2.62, -0.62), (sd * 0.32, 3.55, -0.55), (sd * 0.78, 4.3, -0.15),
               (sd * 1.32, 4.55, 0.5), (sd * 1.72, 4.38, 1.1)]
        for k in range(len(pts) - 1):
            m.seg(pts[k], pts[k + 1], 0.17 - k * 0.025, col if k % 2 == 0 else mid, kind="E", paint=True)
        m.E(0.16, pts[-1], LAVA_Y if mega else LAVA, m="Neon")


def claw(m, sd, mega=False):
    col, mid, dk = pal(mega)
    sh, el = (sd * 1.2, 1.4, -0.45), (sd * 1.8, 1.5, -0.8)
    f = Frame(m, (sd * 2.12, 1.98, -1.3), (24, -sd * 26, sd * 6))
    wr = f.pt((0, 0, 0.52))
    m.seg(sh, el, 0.46, col, kind="E", paint=True)
    m.E(0.44, el, mid, paint=True)
    m.seg(el, wr, 0.5, col, kind="E", paint=True)
    f.E((1.08, 0.98, 1.18), (0, 0, 0), col, paint=True)                         # palm
    if mega:
        f.E((0.6, 0.46, 1.2), (0, 0.25, -0.86), LAVA, (12, 0, 0), m="Neon")      # molten pincers
        f.E((0.5, 0.38, 0.98), (0, -0.25, -0.78), LAVA_R, (-14, 0, 0), m="Neon")
        f.E((1.16, 0.7, 1.0), (0, 0.22, 0.12), OBSID)                            # obsidian gauntlet
        f.E((1.12, 0.12, 1.12), (0, -0.02, 0.4), GOLDL, (70, 0, 0), m="Metal")    # gold cuff
        f.E((0.24, 0.24, 0.12), (0, 0.42, -0.36), LAVA_Y, m="Neon")              # gem on the gauntlet
    else:
        f.E((0.6, 0.46, 1.2), (0, 0.25, -0.86), col, (12, 0, 0), paint=True)     # upper finger
        f.E((0.5, 0.38, 0.98), (0, -0.25, -0.78), mid, (-14, 0, 0), paint=True)  # lower finger
        f.E((0.34, 0.12, 0.34), (0, 0.5, 0.0), dk, paint=True)                   # knuckle bump
    f.E((0.3, 0.18, 0.62), (0, 0.0, -0.78), LAVA_Y if mega else LAVA, m="Neon")  # lava between the pincers
    for k in range(2):
        f.E(0.13, (0, 0.07, -0.62 - k * 0.3), WHITE)                            # pincer teeth
    return f


def legs(m, mega=False):
    col, mid, dk = pal(mega)
    for sd in (-1, 1):
        for z, hx in ((-0.42, 0.88), (0.12, 0.95), (0.62, 0.74)):
            hip = (sd * hx, 0.72, z)
            foot = (sd * (hx + 0.5), 0.13, z + 0.06)
            m.seg(hip, foot, 0.27, mid, kind="E", paint=True)
            m.E((0.32, 0.22, 0.38), (foot[0] + sd * 0.04, 0.11, foot[2] - 0.05), dk, paint=True)


def tail(m, mega=False):
    col, mid, dk = pal(mega)
    for i, (c, r) in enumerate(TAIL):
        m.E(r, c, col if i % 2 == 0 else mid, paint=True)
    # tail fan: telson + 4 uropods
    for k, (ang, L) in enumerate(((0, 0.95), (-28, 0.85), (28, 0.85), (-54, 0.72), (54, 0.72))):
        a = math.radians(ang)
        c = (math.sin(a) * L * 0.5, 0.42, 3.22 + math.cos(a) * L * 0.5)
        if mega and k == 0:
            m.E((0.52, 0.17, L), c, LAVA, (0, ang, 0), m="Neon")
        else:
            m.E((0.52, 0.16, L), c, col if k % 2 == 0 else mid, (0, ang, 0), paint=True)


def volcano(m, mega=False):
    """Little volcano worn on the back: a ribbed rock cone (radial ridges round a rocky core), a crater lip,
    a lava pool and lava streams running down the valleys. Returns (crater top y, core centre, core radii)."""
    x, z = VOL_X, VOL_Z
    k = 1.2 if mega else 1.0
    Rb, H, y0 = 1.1 * k, 2.0 * k, 2.15
    core_c, core_r = (x, y0 + 0.12, z), (1.56 * k, 2.6 * k, 1.56 * k)
    rock, ridge = (OBSID, OBSID) if mega else (ROCK_D, ROCK)
    m.E(core_r, core_c, rock)
    n = 8
    slope = math.degrees(math.atan2(-H, Rb))
    L = math.hypot(H, Rb)
    nl = _norm((0, Rb, -H))
    for i in range(n):
        th = math.radians(-90 + 22.5 + i * 360 / n)
        phi = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
        c = (x + math.cos(th) * Rb / 2, y0 + H / 2, z + math.sin(th) * Rb / 2)
        f = Frame(m, c, (0, phi, 0))
        f.W((0.46 * k, H, Rb), (0, 0, 0), ridge if i % 2 else rock)
        if i in (0, 3, 5, 7):   # lava streams running down the ridges from the crater
            t, ln = (0.62, 0.62) if i in (0, 7) else (0.7, 0.45)
            pc = (0, -H / 2 + H * t, -Rb / 2 + Rb * t)
            f.E((0.22 * k, 0.1, L * ln), [pc[q] + nl[q] * 0.02 for q in range(3)], LAVA, (slope, 0, 0), m="Neon")
    top = y0 + H - 0.2 * k
    m.C(0.26, 0.9 * k, (x, top, z), ROCK_D if not mega else OBSID, axis="y")         # crater lip
    m.C(0.1, 0.7 * k, (x, top + 0.1, z), LAVA, axis="y", m="Neon")                    # lava pool
    if not mega:
        m.E((0.3, 0.24, 0.3), (x + 0.08, top + 0.16, z - 0.05), LAVA_Y, m="Neon")  # bubbling blob
    return top, core_c, core_r


# ------------------------------------------------------------------ Mega pieces
def eruption(m, top, pk_c, pk_r):
    """Lava fountain shooting out of the crater with blobs; glowing obsidian crystals jut out of the peak."""
    x, z = VOL_X, VOL_Z
    m.E((0.5, 1.3, 0.5), (x, top + 0.62, z), LAVA, m="Neon")
    m.E((0.28, 1.0, 0.28), (x, top + 0.68, z - 0.12), LAVA_Y, m="Neon")
    m.E(0.66, (x, top + 1.32, z), LAVA, m="Neon")
    m.E(0.36, (x + 0.42, top + 1.14, z - 0.1), LAVA_Y, m="Neon")
    m.E(0.3, (x - 0.4, top + 1.06, z + 0.12), LAVA_R, m="Neon")
    for i, d in enumerate(((0.95, 0.15, -0.3), (-0.95, 0.2, -0.2), (0.15, 0.25, 1.0))):
        p, n = surf(pk_c, pk_r, d)
        n = _norm([n[0], n[1] + 0.6, n[2]])
        base = [p[q] - n[q] * 0.15 for q in range(3)]
        tip = spike(m, base, 0.8 if i < 2 else 0.65, 0.42, OBSID,
                    r=euler(_norm(_cross(n, (0, 0, 1))) if abs(n[2]) < 0.9 else (1, 0, 0), n), th=0.22)
        m.E(0.17, tip, LAVA_Y, m="Neon")


def lava_rivers(m):
    """Molten rivers running from the volcano down the shell and tail."""
    for d, s, spin in (((0.55, 0.7, -0.1), (0.2, 0.1, 0.9), 0), ((-0.6, 0.65, 0.0), (0.2, 0.1, 0.85), 0),
                       ((0.85, 0.2, 0.45), (0.18, 0.1, 0.7), 20), ((-0.85, 0.25, 0.5), (0.18, 0.1, 0.7), -20)):
        decal(m, "E", s, CARA_C, CARA_R, d, LAVA, spin=spin, sink=0.03, m="Neon")
    for i, (c, r) in enumerate(TAIL[:3]):
        decal(m, "E", (r[0] * 0.6, 0.12, r[2] * 0.56), c, r, (0, 1, 0.12), OBSID, sink=0.04)
    for i, (c, r) in enumerate(TAIL[:3]):
        top = (c[0], c[1] + r[1] / 2 - 0.05, c[2] + 0.05)
        tip = spike(m, top, 0.42 - i * 0.06, 0.5, OBSID, th=0.16)
        m.E(0.12, tip, LAVA_Y, m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    shell(m, mega)
    eyes(m, mega)
    antennae(m, mega)
    for sd in (-1, 1):
        claw(m, sd, mega)
    legs(m, mega)
    tail(m, mega)
    top, pk_c, pk_r = volcano(m, mega)
    m.fx.append("fire")
    if not mega:
        return m

    # ---------------------------------------------------------------- Mega: Magma Emperor
    eruption(m, top, pk_c, pk_r)
    lava_rivers(m)
    m.fx.append("sparkle")
    return m
