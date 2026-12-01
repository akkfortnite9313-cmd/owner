"""DiscoDino - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby purple chibi T-rex peeking over gold-framed shades that slid down his snout, with a wide
grin and little fangs, a gold chain with a gold-record medallion, pink/cyan neon back spikes from head to tail,
a lavender striped belly, tiny arms in the disco pose (one finger up, spinning a mirror disco ball) and white
toe claws.
Mega: Disco King - a huge glossy disco afro, neon-pink star shades, a pointy white disco collar and a gold
star medallion, striking the Saturday-night pose with a giant mirror ball held high, grooving on his own
light-up dance floor.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "DiscoDino"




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
PURP, PURP_D, PURP_S, BELLY, BELLY_D = "#8e44e0", "#6a2db8", "#7434c9", "#c9a6ff", "#a983ea"
CYAN, PINKN, YELN = "#19f2d0", "#ff2bd6", "#ffd400"
CHROME, CHROME_D = "#dfe4ee", "#a9b0c0"

BODY_C, BODY_R = (0, 2.2, 0.35), (2.9, 3.0, 3.0)
BELLY_C, BELLY_R = (0, 2.05, -0.72), (2.05, 2.35, 1.2)
HEAD_C, HEAD_R = (0, 4.55, -0.7), (3.0, 2.6, 2.7)
SNOUT_C, SNOUT_R = (0, 4.02, -1.85), (2.2, 1.25, 1.55)
EYE_Y = 4.98


def spike(m, base, tilt, h, w, color, th=0.22):
    """Isosceles fin (two wedges back to back) standing on base, leaning by tilt degrees about X."""
    f = Frame(m, base, (tilt, 0, 0))
    f.W((th, h, w / 2), (0, h / 2, -w / 4), color, m="Neon")
    f.W((th, h, w / 2), (0, h / 2, w / 4), color, (0, 180, 0), m="Neon")


def body(m, mega=False):
    m.E(BODY_R, BODY_C, PURP, paint=True)
    m.E(BELLY_R, BELLY_C, BELLY, paint=True)
    for y in (1.45, 1.95, 2.45):
        ering(m, BELLY_C, BELLY_R, y - BELLY_C[1], BELLY_D, th=0.09, grow=0.03, paint=True)
    # tail curling up at the tip
    m.E((1.35, 1.25, 2.0), (0, 1.55, 1.95), PURP, (-12, 0, 0), paint=True)
    m.E((0.9, 0.85, 1.5), (0, 1.25, 3.05), PURP, (8, 0, 0), paint=True)
    m.E((0.58, 0.62, 0.8), (0, 1.5, 3.72), PURP, (40, 0, 0), paint=True)
    # darker spots on the back
    for d, s in (((0.9, 0.5, 0.6), 0.5), ((-0.95, 0.3, 0.55), 0.42), ((0.6, -0.2, 0.9), 0.36), ((-0.5, 0.8, 0.7), 0.4)):
        decal(m, "C", (0.06, s, s * 0.8), BODY_C, BODY_R, d, PURP_S, paint=True)


def legs(m, mega=False):
    for sd in (-1, 1):
        m.E((1.2, 1.5, 1.5), (sd * 1.02, 1.0, 0.45), PURP, paint=True)
        m.E((1.08, 0.46, 1.55), (sd * 1.02, 0.23, -0.05), PURP, paint=True)
        for t in (-1, 0, 1):
            m.W((0.17, 0.24, 0.3), (sd * 1.02 + t * 0.32, 0.12, -0.86), WHITE, (0, 0, 0))


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, PURP, paint=True)
    m.E(SNOUT_R, SNOUT_C, PURP, paint=True)
    # grin: open mouth along the lower snout, a tongue, small white teeth and two corner fangs
    zf = Model.front(SNOUT_C, SNOUT_R, 0, 3.66)
    m.E((1.6, 0.42, 0.9), (0, 3.66, zf + 0.34), MOUTH, (-8, 0, 0))
    m.E((0.8, 0.2, 0.5), (0, 3.58, zf + 0.22), TONGUE)
    for x in (-0.52, -0.18, 0.18, 0.52):
        big = abs(x) > 0.4
        y = 3.74 if big else 3.79
        z = Model.front(SNOUT_C, SNOUT_R, x, y + 0.05) + 0.03
        m.E((0.18, 0.34 if big else 0.22, 0.14), (x, y, z), WHITE)
    # nostrils
    for sd in (-1, 1):
        zn = Model.front(SNOUT_C, SNOUT_R, sd * 0.32, 4.3)
        m.E((0.2, 0.12, 0.12), (sd * 0.32, 4.3, zn + 0.02), PURP_D)
    for sd in (-1, 1):
        x = sd * 0.62
        z = Model.front(HEAD_C, HEAD_R, x, EYE_Y) + 0.14
        m.eye(x, EYE_Y, z, 0.74, iris="#7b2fd6", look=(0, -0.15), blink=PURP)
        if not mega:  # one smug raised brow (the Mega's afro + sweatband sit there instead)
            by = EYE_Y + (0.62 if sd < 0 else 0.5)
            zb = Model.front(HEAD_C, HEAD_R, sd * 0.66, by)
            m.B((0.5, 0.12, 0.12), (sd * 0.66, by, zb), PURP_D, (0, sd * 15, -sd * 8 if sd < 0 else sd * 6))
        decal(m, "C", (0.05, 0.44, 0.44), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 1.15, 4.3), BLUSH, tr=0.2)


def shades(m, y=4.47):
    """Gold-framed shades that slid down the snout (the eyes peek over them)."""
    for sd in (-1, 1):
        x = sd * 0.5
        z = Model.front(SNOUT_C, SNOUT_R, x, y - 0.05) - 0.06
        m.E((0.9, 0.6, 0.14), (x, y, z + 0.03), GOLD, (-28, sd * 10, 0), m="Metal")
        m.E((0.76, 0.48, 0.16), (x, y, z - 0.01), "#3a1a5e", (-28, sd * 10, 0), m="Glass")
        m.E((0.26, 0.09, 0.05), (x - 0.15, y + 0.1, z - 0.1), PINKN, (-28, 0, 25), m="Neon")
        m.seg((sd * 0.92, y + 0.04, z + 0.12), (sd * 1.08, y + 0.25, z + 0.85), 0.08, GOLD)
    zb = Model.front(SNOUT_C, SNOUT_R, 0, y + 0.08) - 0.02
    m.B((0.24, 0.09, 0.09), (0, y + 0.08, zb), GOLD, m="Metal")


def _inside(c, r, p):
    return sum(((p[i] - c[i]) / (r[i] / 2)) ** 2 for i in range(3)) < 1


def chain(m, medal="record", beads=14):
    """Chunky gold chain hugging the neck (dips onto the belly at the front) + medallion."""
    for i in range(beads):
        a = i * math.tau / beads
        dip = 0.3 * max(0.0, -math.sin(a))
        p, n = surf(BODY_C, BODY_R, (math.cos(a), 3.28 - dip - BODY_C[1], math.sin(a) * 1.0))
        if _inside(BELLY_C, BELLY_R, p):
            p, n = surf(BELLY_C, BELLY_R, [p[k] - BELLY_C[k] for k in range(3)])
        m.E(0.25, [p[k] + n[k] * 0.06 for k in range(3)], GOLD, m="Metal")
    y = 2.72
    z = Model.front(BELLY_C, BELLY_R, 0, y)
    if medal == "record":
        m.C(0.1, 0.66, (0, y, z - 0.03), GOLD, axis="z", m="Metal")
        m.C(0.12, 0.48, (0, y, z - 0.05), "#1e1630", axis="z")
        m.C(0.14, 0.18, (0, y, z - 0.06), YELN, axis="z", m="Neon")
    else:  # gold star medallion
        m.C(0.1, 0.5, (0, y, z - 0.03), GOLD, axis="z", m="Metal")
        star(m, (0, y, z - 0.1), 0.62, YELN, (0, 0, -1))


TAIL1_C, TAIL1_R = (0, 1.55, 1.95), (1.35, 1.25, 2.0)
TAIL2_C, TAIL2_R = (0, 1.25, 3.05), (0.9, 0.85, 1.5)
SPINE = [(HEAD_C, HEAD_R, -26, 0.9, 1.0), (HEAD_C, HEAD_R, 10, 1.05, 1.05), (HEAD_C, HEAD_R, 46, 0.9, 0.95),
         (BODY_C, BODY_R, 32, 1.0, 1.0), (BODY_C, BODY_R, 57, 0.95, 0.95), (BODY_C, BODY_R, 82, 0.8, 0.85),
         (TAIL1_C, TAIL1_R, 12, 0.7, 0.75), (TAIL2_C, TAIL2_R, 8, 0.55, 0.6)]


def spine_spike(m, c, r, ang, h, w, col):
    """Fin standing on the ellipsoid's top/back midline at angle ang (deg from +Y toward +Z)."""
    p, n = surf(c, r, (0, math.cos(math.radians(ang)), math.sin(math.radians(ang))))
    tilt = math.degrees(math.atan2(n[2], n[1]))
    spike(m, [p[k] - n[k] * 0.1 for k in range(3)], tilt, h, w, col)


def back_spikes(m, mega=False):
    for i, (c, r, ang, h, w) in enumerate(SPINE):
        if mega and i < 3:
            continue  # the afro replaces the head spikes
        spine_spike(m, c, r, ang, h, w, (CYAN, PINKN)[i % 2])


def arms(m, mega=False):
    if mega:
        # Saturday-night pose: right arm thrust up holding a giant mirror ball, left fist on the hip
        sh, el, hand = (-0.92, 3.05, -0.5), (-1.65, 3.85, -0.85), (-2.15, 4.75, -1.0)
        m.seg(sh, el, 0.4, PURP, kind="E", paint=True)
        m.seg(el, hand, 0.36, PURP, kind="E", paint=True)
        m.add("C", (0.14, 0.44, 0.44), [sh[k] + (el[k] - sh[k]) * 0.7 for k in range(3)], WHITE,
              euler([el[k] - sh[k] for k in range(3)], (0, 0, 1)))
        m.E(0.34, hand, PURP, paint=True)
        disco_ball(m, (hand[0] - 0.1, hand[1] + 0.8, hand[2]), 1.3)
        sh2, h2 = (0.92, 3.05, -0.5), (1.35, 2.5, -0.4)
        m.seg(sh2, h2, 0.4, PURP, kind="E", paint=True)
        m.E(0.32, h2, PURP, paint=True)
        m.add("C", (0.14, 0.44, 0.44), [sh2[k] + (h2[k] - sh2[k]) * 0.7 for k in range(3)], WHITE,
              euler([h2[k] - sh2[k] for k in range(3)], (0, 0, 1)))
        return
    # disco pose: right arm points up and spins the disco ball, left hand on the hip
    sh, hand, tip = (-0.9, 3.0, -0.48), (-1.5, 3.85, -0.95), (-1.58, 4.2, -1.0)
    m.seg(sh, hand, 0.38, PURP, kind="E", paint=True)
    m.add("C", (0.14, 0.42, 0.42), [sh[k] + (hand[k] - sh[k]) * 0.72 for k in range(3)], PINKN,
          euler([hand[k] - sh[k] for k in range(3)], (0, 0, 1)), m="Neon")
    m.E(0.3, hand, PURP, paint=True)
    m.seg(hand, tip, 0.12, PURP, kind="E", paint=True)  # pointing finger
    disco_ball(m, (tip[0], tip[1] + 0.47, tip[2]), 0.92)
    sh2, h2 = (0.9, 3.0, -0.48), (1.3, 2.5, -0.38)
    m.seg(sh2, h2, 0.38, PURP, kind="E", paint=True)
    m.E(0.3, h2, PURP, paint=True)
    m.add("C", (0.14, 0.42, 0.42), [sh2[k] + (h2[k] - sh2[k]) * 0.72 for k in range(3)], PINKN,
          euler([h2[k] - sh2[k] for k in range(3)], (0, 0, 1)), m="Neon")


def disco_ball(m, c, d):
    m.E(d, c, CHROME, m="Metal")
    rnd = random.Random(3)
    cols = (CYAN, PINKN, YELN, WHITE)
    k = 0
    for lat in (-35, 0, 35):
        for j in range(4 if lat == 0 else 3):
            lon = j * (90 if lat == 0 else 120) + (45 if lat else 0) + rnd.uniform(-10, 10) + 200
            dv = (math.cos(math.radians(lat)) * math.cos(math.radians(lon)), math.sin(math.radians(lat)),
                  math.cos(math.radians(lat)) * math.sin(math.radians(lon)))
            decal(m, "B", (d * 0.2, 0.06, d * 0.2), c, (d, d, d), dv, cols[k % 4], spin=0, sink=0.01, m="Neon")
            k += 1


# ------------------------------------------------------------------ Mega pieces
def afro(m):
    """Big round disco afro hugging the top and back of the head (the face peeks out in front), a neon
    sweatband across the forehead and a gold afro pick."""
    col = "#2e1a40"
    c, r = (0, 5.4, 0.12), (3.45, 2.6, 3.05)
    m.E(r, c, col)
    for i in range(13):
        # curls spread evenly over the visible upper/back surface (golden-angle spiral, front-low area skipped)
        t = (i + 0.5) / 13
        el = math.degrees(math.asin(1 - 1.25 * t))
        ang = i * 137.5 + 20
        if el < 25 and -150 < (ang % 360) - 360 < -30:
            continue
        d = (math.cos(math.radians(el)) * math.cos(math.radians(ang)), math.sin(math.radians(el)),
             math.cos(math.radians(el)) * math.sin(math.radians(ang)))
        p, n = surf(c, r, d)
        m.E(0.95, [p[k] - n[k] * 0.3 for k in range(3)], col)
    # neon sweatband where the hair meets the forehead
    yb = 5.3
    k = math.sqrt(1 - ((yb - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.08, 0.24, HEAD_R[2] * k + 0.08), (0, yb, HEAD_C[2]), PINKN, m="Neon")
    # gold afro pick stuck in the top
    m.seg((0.75, 6.35, 0.3), (1.2, 7.05, 0.45), 0.16, GOLD, kind="C", m="Metal")
    m.E((0.44, 0.44, 0.18), (1.25, 7.13, 0.46), GOLD, (0, 0, -30), m="Metal")


def star(m, pos, s, color, normal, mat="Neon"):
    """5-point star (disc + 5 wedge points) lying on a surface with the given outward normal."""
    n = _norm(normal)
    t = _norm(_cross((0, 1, 0), n))
    u = _cross(n, t)
    m.add("C", (0.1, s * 0.62, s * 0.62), list(pos), color, euler(n, u), m=mat)
    for k in range(5):
        a = math.radians(90 + k * 72)
        dv = [t[i] * math.cos(a) + u[i] * math.sin(a) for i in range(3)]
        c = [pos[i] + dv[i] * s * 0.42 for i in range(3)]
        xa = n
        m.add("W", (0.1, s * 0.36, s * 0.26), c, color, euler(xa, dv), m=mat)


def star_shades(m, y=4.5):
    """Neon-pink star sunglasses sliding down the snout (he still peeks over them)."""
    for sd in (-1, 1):
        x = sd * 0.5
        p, n = surf(SNOUT_C, SNOUT_R, fdir(SNOUT_C, SNOUT_R, x, y))
        n = _norm((n[0] * 0.35, n[1] * 0.45, n[2] - 0.75))
        pos = [p[k] + n[k] * 0.06 for k in range(3)]
        star(m, pos, 0.86, PINKN, n)
        m.add("C", (0.14, 0.4, 0.4), [pos[k] + n[k] * 0.03 for k in range(3)], CYAN, euler(n, (0, 1, 0)),
              m="Glass", tr=0.1)
        m.seg((sd * 0.86, y + 0.04, pos[2] + 0.15), (sd * 1.08, y + 0.25, pos[2] + 0.85), 0.07, PINKN)
    p, n = surf(SNOUT_C, SNOUT_R, fdir(SNOUT_C, SNOUT_R, 0, y + 0.1))
    m.B((0.3, 0.09, 0.09), [p[k] + n[k] * 0.04 for k in range(3)], PINKN, m="Neon")


def dance_floor(m):
    """Light-up 3x3 dance floor the Disco King grooves on (tiles in four neon colours)."""
    cols = (PINKN, CYAN, YELN, "#9b5cff")
    m.B((4.3, 0.16, 4.3), (0, 0.08, 0.25), "#1b1726")
    for i in range(3):
        for j in range(3):
            m.B((1.32, 0.1, 1.32), ((i - 1) * 1.38, 0.2, 0.25 + (j - 1) * 1.38), cols[(i + 2 * j) % 4], m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    legs(m, mega)
    head(m, mega)
    back_spikes(m, mega)
    arms(m, mega)
    if not mega:
        shades(m)
        chain(m)
        m.fx.append("disco")
        return m

    # ---------------------------------------------------------------- Mega: Disco King
    chain(m, medal="star", beads=12)
    afro(m)
    star_shades(m)
    lift = 0.24
    for p in m.parts:
        p["p"][1] += lift
    dance_floor(m)
    m.fx.append("disco")
    m.fx.append("sparkle")
    return m
