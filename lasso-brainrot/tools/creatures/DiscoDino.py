"""DiscoDino - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby purple chibi T-rex peeking over cyan sunglasses that slid down his snout, with a toothy
grin, a gold chain with a gold-record medallion, pink/cyan neon back spikes from head to tail, a lavender
striped belly, tiny arms in the disco pose (one finger up, spinning a mirror disco ball) and white toe claws.
Mega: Rockstar Dino - neon-pink star shades pushed up on a tall neon mohawk, a black studded vest, a neon
flying-V guitar slung across the belly, a lightning-bolt chain and light-up platform shoes.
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
        if mega:
            continue
        m.E((1.08, 0.46, 1.55), (sd * 1.02, 0.23, -0.05), PURP, paint=True)
        for t in (-1, 0, 1):
            m.W((0.17, 0.24, 0.3), (sd * 1.02 + t * 0.32, 0.12, -0.86), WHITE, (0, 0, 0))


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, PURP, paint=True)
    m.E(SNOUT_R, SNOUT_C, PURP, paint=True)
    # grin: open mouth along the lower snout with a row of teeth and a tongue
    zf = Model.front(SNOUT_C, SNOUT_R, 0, 3.66)
    m.E((1.6, 0.42, 0.9), (0, 3.66, zf + 0.34), MOUTH, (-8, 0, 0))
    m.E((0.8, 0.2, 0.5), (0, 3.58, zf + 0.22), TONGUE)
    for i in range(5):
        x = (i - 2) * 0.27
        z = Model.front(SNOUT_C, SNOUT_R, x, 3.8) - 0.01
        m.W((0.15, 0.2, 0.12), (x, 3.78, z), WHITE, (0, 0, 180))
    # nostrils
    for sd in (-1, 1):
        zn = Model.front(SNOUT_C, SNOUT_R, sd * 0.32, 4.3)
        m.E((0.2, 0.12, 0.12), (sd * 0.32, 4.3, zn + 0.02), PURP_D)
    for sd in (-1, 1):
        x = sd * 0.62
        z = Model.front(HEAD_C, HEAD_R, x, EYE_Y) + 0.14
        m.eye(x, EYE_Y, z, 0.74, iris="#7b2fd6", look=(0, -0.15), blink=PURP)
        by = EYE_Y + (0.62 if sd < 0 else 0.5)  # one smug raised brow
        zb = Model.front(HEAD_C, HEAD_R, sd * 0.66, by)
        m.B((0.5, 0.12, 0.12), (sd * 0.66, by, zb), PURP_D, (0, sd * 15, -sd * 8 if sd < 0 else sd * 6))
        decal(m, "C", (0.05, 0.44, 0.44), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 1.15, 4.3), BLUSH, tr=0.2)


def shades(m, y=4.47, mega=False):
    """Sunglasses that slid down the snout (eyes peek over them)."""
    frame, lens = (BLACK, CYAN) if not mega else (PINKN, CYAN)
    for sd in (-1, 1):
        x = sd * 0.48
        z = Model.front(SNOUT_C, SNOUT_R, x, y - 0.05) - 0.06
        m.E((0.78, 0.52, 0.14), (x, y, z + 0.03), frame, (-28, sd * 10, 0))
        m.E((0.64, 0.4, 0.16), (x, y, z - 0.01), lens, (-28, sd * 10, 0), m="Neon", tr=0.15)
        m.E((0.2, 0.08, 0.05), (x - 0.13, y + 0.08, z - 0.1), WHITE, (-28, 0, 25), m="Neon")
        m.seg((sd * 0.86, y + 0.04, z + 0.12), (sd * 1.05, y + 0.25, z + 0.85), 0.07, frame)
    zb = Model.front(SNOUT_C, SNOUT_R, 0, y + 0.08) - 0.02
    m.B((0.3, 0.08, 0.08), (0, y + 0.08, zb), frame)


def _inside(c, r, p):
    return sum(((p[i] - c[i]) / (r[i] / 2)) ** 2 for i in range(3)) < 1


def chain(m, medal="record"):
    """Chunky gold chain hugging the neck (dips onto the belly at the front) + medallion."""
    for i in range(14):
        a = i * math.tau / 14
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
    else:  # lightning bolt
        for (dx, dy, rz_) in ((0.07, 0.17, 25), (-0.07, -0.15, 25)):
            m.B((0.2, 0.44, 0.12), (dx, y + dy, z - 0.05), YELN, (0, 0, rz_), m="Neon")
        m.B((0.36, 0.12, 0.12), (0, y, z - 0.06), YELN, (0, 0, -10), m="Neon")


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
            continue  # the mohawk replaces the head spikes
        spine_spike(m, c, r, ang, h, w, (CYAN, PINKN)[i % 2])


def arms(m, mega=False):
    if mega:
        # tiny arms play the guitar: right hand on the neck, left hand strums
        for sh, tgt in (((-0.9, 3.0, -0.48), (-0.42, 2.92, -1.62)), ((0.9, 3.0, -0.48), (0.62, 2.28, -1.66))):
            m.seg(sh, tgt, 0.36, PURP, kind="E", paint=True)
            m.E(0.3, tgt, PURP, paint=True)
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
def platform_shoes(m):
    """Light-up platform shoes: black platform with neon light strips + chrome uppers and toe claws."""
    for sd in (-1, 1):
        x = sd * 1.02
        m.B((1.14, 0.7, 1.58), (x, 0.35, -0.08), "#1b1726")
        for k, col in enumerate((PINKN, CYAN)):
            m.B((1.18, 0.1, 1.62), (x, 0.2 + k * 0.3, -0.08), col, m="Neon")
        m.E((1.12, 0.66, 1.62), (x, 0.92, -0.1), CHROME)
        m.E((0.56, 0.24, 0.3), (x, 1.04, -0.86), PINKN, m="Neon")
        for t in (-1, 0, 1):
            m.W((0.17, 0.22, 0.28), (x + t * 0.32, 0.82, -0.92), WHITE)


def mohawk(m):
    cols = (PINKN, YELN, CYAN, PINKN, YELN)
    for i, (ang, h, w) in enumerate(((-26, 1.0, 0.85), (-2, 1.3, 0.95), (22, 1.45, 1.0), (45, 1.25, 0.95),
                                     (66, 1.0, 0.85))):
        spine_spike(m, HEAD_C, HEAD_R, ang, h, w, cols[i])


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


def vest(m):
    """Black studded vest: two side panels hugging the body (the belly shows between the lapels)."""
    for sd in (-1, 1):
        m.E((1.62, 1.95, 3.08), (sd * 0.74, 2.75, 0.4), "#1b1726")
        for k in range(3):
            y = 3.25 - k * 0.42
            x = sd * (0.95 + 0.04 * k)
            z = Model.front((sd * 0.74, 2.75, 0.4), (1.62, 1.95, 3.08), x, y)
            m.E(0.14, (x, y, z - 0.02), CHROME, m="Metal")


def guitar(m, k=1.3):
    """Flying-V guitar slung across the belly: hot-pink body, dark neck with neon strings, neon headstock."""
    f = Frame(m, (0.55, 1.85, -1.42), (0, 0, 36))
    for sd in (-1, 1):
        f.E((0.52 * k, 1.35 * k, 0.24), (sd * 0.3 * k, -0.42 * k, 0), "#ff2fa8", (0, 0, sd * 22))
        f.E((0.2 * k, 0.9 * k, 0.26), (sd * 0.34 * k, -0.5 * k, -0.02), YELN, (0, 0, sd * 22), m="Neon")
    f.E((0.85 * k, 0.55 * k, 0.28), (0, 0.0, 0), "#ff2fa8")
    f.B((0.36 * k, 0.16 * k, 0.1), (0, -0.05 * k, -0.14), "#1b1726")
    f.B((0.22 * k, 1.8 * k, 0.14), (0, 1.15 * k, -0.04), "#2a1b3d")
    f.W((0.36 * k, 0.55 * k, 0.18), (0, 2.25 * k, -0.04), CYAN, m="Neon")
    for j in (-1, 1):
        f.B((0.03, 1.95 * k, 0.03), (j * 0.05 * k, 0.98 * k, -0.13), CYAN, m="Neon")
    # strap over the shoulder
    m.seg((0.85, 3.5, -0.75), (0.6, 2.05, -1.32), 0.14, "#1b1726", kind="C")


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

    # ---------------------------------------------------------------- Mega: Rockstar Dino
    vest(m)
    chain(m, medal="bolt")
    mohawk(m)
    star_shades(m)
    guitar(m)
    lift = 0.72
    for p in m.parts:
        p["p"][1] += lift
    platform_shoes(m)
    m.fx.append("disco")
    m.fx.append("sparkle")
    return m
