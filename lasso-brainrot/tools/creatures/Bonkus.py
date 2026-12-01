"""Bonkus - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a round sunshine-yellow blob with a leafy sprout (and a tiny ladybug friend on it),
a band-aid from his last "bonk", a waving stubby arm and orange sneakers.
Mega: Super Bonkus - superhero with a domino mask, a red cape with a star, a glowing star
belt buckle, power boots, spiky golden hair around a blooming sprout and his ladybug
sidekick (now with its own cape) riding on his shoulder.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Bonkus"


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
YEL, YEL2, PALE = "#ffd21f", "#f2b705", "#ffe692"
LEAF, LEAF2, STEM = "#5ccb52", "#3a9a40", "#3fa34d"
RED, RED2, BLUE, GOLDC = "#e8283c", "#b5142b", "#2b59d9", "#ffc61a"
BODY_C, BODY_R = (0, 2.1, 0), (3.7, 3.4, 3.4)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def body(m, mega=False):
    m.E(BODY_R, BODY_C, YEL, paint=True)
    if not mega:
        # soft belly patch (bulges a little in the middle, sinks into the body at the edges) + belly button
        m.E((2.2, 1.6, 1.0), (0, 1.38, -1.16), PALE, paint=True)
    # little round tail puff with a curl
    m.E((0.62, 0.56, 0.5), (0, 1.25, 1.66), YEL, paint=True)
    m.seg((0, 1.42, 1.86), (0.12, 1.72, 1.9), 0.18, YEL2, kind="E", paint=True)
    m.seg((0.12, 1.72, 1.9), (-0.02, 1.86, 1.84), 0.16, YEL2, kind="E", paint=True)


def face(m, mega=False):
    ey = 2.62
    for sd in (-1, 1):
        x = sd * 0.74
        z = Model.front(BODY_C, BODY_R, x, ey) + 0.12
        m.eye(x, ey, z, 1.1, iris="#2d5bd7", look=(0, -0.1), blink=YEL)
    if mega:
        # confident grin with a row of teeth
        m.E((0.86, 0.48, 0.3), (0, 1.98, -1.69), MOUTH)
        m.B((0.6, 0.13, 0.06), (0, 2.12, -1.815), WHITE)
        m.E((0.5, 0.22, 0.2), (0, 1.86, -1.77), TONGUE)
    else:
        # open "O" mouth with two buck teeth
        m.open_mouth(0, 1.95, -1.70, 0.62)
        m.sym(lambda sd: m.B((0.13, 0.14, 0.06), (sd * 0.075, 2.06, -1.835), WHITE))
    # blush + freckles
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.62, 0.62), BODY_C, BODY_R, on_body(sd * 1.25, 2.02), BLUSH, tr=0.2)
        for fx, fy in ((1.05, 2.22), (1.3, 2.26), (1.18, 2.1)):
            decal(m, "E", (0.09, 0.05, 0.09), BODY_C, BODY_R, on_body(sd * fx, fy), "#d9822b", sink=-0.03)


R_ARM = ((1.55, 1.95, -0.3), (2.15, 1.3, -0.5))
L_ARM = ((-1.5, 2.25, -0.3), (-2.3, 3.05, -0.5))


def arms(m, cuff=None):
    # right arm resting, left arm waving (Mega: fist up)
    m.seg(R_ARM[0], R_ARM[1], 0.68, YEL, kind="E", paint=True)
    m.E((0.6, 0.55, 0.6), (2.22, 1.2, -0.55), YEL, paint=True)
    m.E(0.24, (2.06, 1.18, -0.82), YEL, paint=True)
    m.seg(L_ARM[0], L_ARM[1], 0.68, YEL, kind="E", paint=True)
    m.E((0.62, 0.62, 0.56), (-2.38, 3.18, -0.55), YEL, paint=True)
    m.E(0.24, (-2.16, 3.12, -0.8), YEL, paint=True)
    if cuff:
        for a, b in (R_ARM, L_ARM):
            d = [b[i] - a[i] for i in range(3)]
            p = [a[i] + d[i] * 0.8 for i in range(3)]
            m.add("C", (0.22, 0.76, 0.76), p, cuff, euler(d, (0, 0, 1)))


def ladybug(m, p, yaw=0.0, s=1.0, cape=False):
    """Tiny ladybug friend (body centre p, facing -Z turned by yaw degrees, scale s)."""
    x, y, z = p
    fx, fz = math.sin(math.radians(yaw)), -math.cos(math.radians(yaw))
    m.E((0.3 * s, 0.2 * s, 0.27 * s), (x, y, z), RED, (0, yaw, 0))
    m.E((0.15 * s, 0.12 * s, 0.13 * s), (x + fx * 0.15 * s, y - 0.02 * s, z + fz * 0.15 * s), BLACK)
    m.E(0.08 * s, (x - 0.06 * s, y + 0.085 * s, z - 0.02 * s), BLACK)
    m.E(0.07 * s, (x + 0.07 * s, y + 0.08 * s, z + 0.05 * s), BLACK)
    if cape:
        for k in (-1, 1):
            m.E(0.055 * s, (x + fx * 0.2 * s + k * 0.045 * s, y + 0.0, z + fz * 0.2 * s), WHITE)
        m.E((0.32 * s, 0.05 * s, 0.3 * s), (x - fx * 0.08 * s, y + 0.1 * s, z - fz * 0.08 * s), BLUE, (-15, yaw, 0))


def sprout(m):
    m.E((0.5, 0.2, 0.5), (0, 3.78, 0.05), YEL2, paint=True)
    m.seg((0, 3.75, 0.05), (0.06, 4.2, 0.0), 0.14, STEM)
    m.seg((0.06, 4.2, 0.0), (-0.02, 4.58, 0.02), 0.13, STEM)
    for sd in (-1, 1):
        cx, cy = sd * 0.5, 4.64
        m.E((1.05, 0.13, 0.52), (cx, cy, 0.0), LEAF, (0, sd * 8, sd * 24))
        a = math.radians(sd * 24)
        m.E((0.78, 0.05, 0.07), (cx - math.sin(a) * 0.065, cy + math.cos(a) * 0.065, 0.0), LEAF2, (0, sd * 8, sd * 24))
        # small lower leaf pair, turned 90 degrees
        d = (sd * 0.35, 0.45, sd * 0.75)
        dn = _norm(d)
        m.add("E", (0.62, 0.1, 0.32), (0.05 + dn[0] * 0.3, 4.12 + dn[1] * 0.3, dn[2] * 0.3), LEAF, euler(d, (0, 1, 0)))
    m.E((0.22, 0.32, 0.22), (-0.02, 4.66, 0.02), "#93e36d")
    m.E((0.13, 0.11, 0.13), (-0.62, 4.62, -0.06), "#bff3ff", m="Glass", tr=0.25)  # dew drop on the leaf
    ladybug(m, (0.68, 4.85, 0.02), yaw=-20)


def bandaid(m):
    d = (0.55, 0.85, -0.3)
    decal(m, "B", (0.95, 0.07, 0.28), BODY_C, BODY_R, d, "#ffc7a1", spin=40, sink=0.01)
    decal(m, "B", (0.95, 0.07, 0.28), BODY_C, BODY_R, d, "#ffc7a1", spin=-50, sink=0.005)
    decal(m, "B", (0.3, 0.09, 0.3), BODY_C, BODY_R, d, "#f39b86", spin=-5, sink=-0.01)


def sneakers(m):
    for sd in (-1, 1):
        x, z, s = sd * 0.8, -0.5, 0.95
        m.sneaker(x, 0, z, s, "#ff7b1c")
        for k in (-1, 1):
            m.B((0.4, 0.05, 0.07), (x, 0.705, z - 0.16 + k * 0.1), WHITE, (0, k * 18, 0))
        m.B((0.22, 0.3, 0.08), (x, 0.72, z + 0.74), "#ff7b1c", (-15, 0, 0))
        m.E((0.8, 0.2, 0.3), (x, 0.24, z - 0.66), "#f4f4f4")  # rubber toe bumper


# ------------------------------------------------------------------ Mega pieces
def mega_mask(m):
    for sd in (-1, 1):
        decal(m, "E", (1.66, 0.6, 1.34), BODY_C, BODY_R, on_body(sd * 0.74, 2.66), BLUE, spin=-sd * 15, sink=0.25)
    decal(m, "E", (0.8, 0.42, 0.46), BODY_C, BODY_R, on_body(0, 2.82), BLUE, sink=0.16)


def mega_belt(m):
    yb = 1.15
    k = math.sqrt(1 - ((yb - BODY_C[1]) / (BODY_R[1] / 2)) ** 2)
    m.E((BODY_R[0] * k + 0.1, 0.32, BODY_R[2] * k + 0.1), (0, yb, 0), "#1c2c6e")
    zf = -(BODY_R[2] * k + 0.1) / 2
    m.sym(lambda sd: m.B((0.34, 0.3, 0.22), (sd * 1.02, yb, zf * 0.8), RED, (0, sd * 40, 0)))
    # big round buckle with a glowing star, tilted up a little so it reads from the game camera
    p, n = surf(BODY_C, BODY_R, on_body(0, yb + 0.02))
    n = _norm([n[0], n[1] + 0.3, n[2]])
    up = (0, 1, 0)
    m.add("C", (0.14, 1.0, 1.0), [p[i] + n[i] * 0.1 for i in range(3)], GOLDC, euler(n, up))
    m.add("C", (0.1, 0.82, 0.82), [p[i] + n[i] * 0.15 for i in range(3)], RED, euler(n, up))
    star(m, [p[i] + n[i] * 0.2 for i in range(3)], 0.35, "#fff06a", n)


def spike(m, base, dv, h, w, color, th=0.1, mat="SmoothPlastic"):
    """Pointed spike: two crossed flat triangles (4 wedges) rising from base along dv."""
    dv = _norm(dv)
    n1 = _norm(_cross(dv, (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)))
    n2 = _cross(dv, n1)
    for nn in (n1, n2):
        for sg in (1, -1):
            xa = [sg * v for v in nn]
            zl = _cross(xa, dv)
            c = [base[i] + dv[i] * h / 2 - zl[i] * w / 4 for i in range(3)]
            m.add("W", (th, h, w / 2), c, color, euler(xa, dv), m=mat)


def mega_hair(m):
    """Spiky golden hair swept up and back around the sprout, which grew into a blooming golden flower."""
    gold, deep = "#ffc400", "#ffa600"
    spikes = [(0.0, -0.55, 0, -14, 1.35), (0.55, -0.3, 28, -6, 1.15), (-0.55, -0.3, -28, -6, 1.15),
              (0.95, 0.1, 55, 12, 0.95), (-0.95, 0.1, -55, 12, 0.95), (0.45, 0.55, 24, 40, 1.15),
              (-0.45, 0.55, -24, 40, 1.15)]
    for i, (x, z, lean_x, lean_z, h) in enumerate(spikes):
        yb = BODY_C[1] + BODY_R[1] / 2 * math.sqrt(max(0, 1 - (x / 1.85) ** 2 - (z / 1.7) ** 2)) - 0.12
        lx, lz = math.radians(lean_x), math.radians(lean_z)
        dv = (math.sin(lx), math.cos(lx) * math.cos(lz), math.sin(lz))
        spike(m, (x, yb, z), dv, h, 0.62, gold if i % 2 == 0 else deep)
    # the sprout, grown up: taller stem, two leaf pairs and a golden flower
    m.seg((0, 3.75, 0.05), (0.05, 4.5, 0.0), 0.17, STEM)
    m.seg((0.05, 4.5, 0.0), (-0.02, 5.05, 0.02), 0.15, STEM)
    for sd in (-1, 1):
        m.E((1.25, 0.14, 0.6), (sd * 0.6, 5.0, 0.0), LEAF, (0, sd * 8, sd * 26))
        m.E((0.9, 0.12, 0.45), (sd * 0.42, 4.55, 0.0), LEAF, (0, 90 + sd * 8, sd * 30))
    fc = (-0.02, 5.2, -0.02)
    for k in range(5):
        a = math.radians(90 + k * 72)
        d = (math.cos(a), math.sin(a) * 0.6, -0.35)
        dn = _norm(d)
        m.add("E", (0.36, 0.1, 0.24), [fc[i] + dn[i] * 0.2 for i in range(3)], "#ffd84a", euler(dn, (0, 0.5, 1)))
    m.E(0.24, (fc[0], fc[1], fc[2] - 0.06), "#ff9a1a", m="Neon")


def mega_cape(m):
    """Trapezoid cape: a narrow drape over the back of the head + a flaring lower sheet (boxes + wedges)."""
    def frame(tilt):
        t = math.radians(tilt)
        return (0, math.cos(t), -math.sin(t)), (0, math.sin(t), math.cos(t))

    def sheet(top, bot, w_top, w_bot, color, th=0.12):
        up = _norm([top[i] - bot[i] for i in range(3)])
        n = _norm(_cross((1, 0, 0), up))  # points backwards (+Z)
        L = math.sqrt(sum((top[i] - bot[i]) ** 2 for i in range(3)))
        c = [(top[i] + bot[i]) / 2 for i in range(3)]
        m.add("B", (w_top, L, th), c, color, euler((1, 0, 0), up), m="Fabric")
        wx = (w_bot - w_top) / 2
        if wx > 0.02:
            for sd in (-1, 1):
                xa = [sd * v for v in n]
                cc = [c[0] + sd * (w_top / 2 + wx / 2), c[1], c[2]]
                m.add("W", (th, L, wx), cc, color, euler(xa, up), m="Fabric")
        return up, n

    top, mid, bot = (0, 3.55, 1.02), (0, 2.45, 1.8), (0, 0.16, 2.3)
    sheet(top, mid, 1.3, 2.0, RED2)
    up, n = sheet(mid, bot, 2.0, 4.5, RED)
    m.E((1.5, 0.34, 0.36), (0, 3.52, 1.0), RED2, (-34, 0, 0), m="Fabric")   # rolled collar
    m.add("B", (4.52, 0.18, 0.16), [bot[i] + up[i] * 0.07 + n[i] * 0.02 for i in range(3)], GOLDC,
          euler((1, 0, 0), up))
    # star on the back
    up2, n2 = up, n
    c = [mid[i] + (bot[i] - mid[i]) * 0.36 for i in range(3)]
    m.add("C", (0.08, 1.0, 1.0), [c[i] + n2[i] * 0.08 for i in range(3)], GOLDC, euler(n2, up2))
    star(m, [c[i] + n2[i] * 0.13 for i in range(3)], 0.36, "#fff06a", n2)


def mega_boots(m):
    for sd in (-1, 1):
        x, z = sd * 0.82, -0.45
        m.E((1.0, 0.36, 1.5), (x, 0.17, z), "#8a1020")                    # sole
        m.E((0.98, 0.95, 1.38), (x, 0.52, z + 0.05), RED)                 # boot
        m.E((0.72, 0.5, 0.6), (x, 0.42, z - 0.55), RED)                   # toe
        m.C(0.22, 0.98, (x, 0.96, z + 0.08), GOLDC, axis="y")             # gold cuff
        m.W((0.2, 0.42, 0.34), (x, 1.07, z - 0.4), GOLDC)                 # cuff point
        m.E((0.26, 0.2, 0.08), (x, 0.55, z - 0.83), "#ffe680", m="Neon")  # toe glow


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    face(m, mega)
    if not mega:
        arms(m)
        sprout(m)
        bandaid(m)
        sneakers(m)
        return m

    # ---------------------------------------------------------------- Mega: Super Bonkus
    mega_mask(m)
    mega_belt(m)
    arms(m, cuff=GOLDC)
    mega_hair(m)
    mega_cape(m)
    mega_boots(m)
    bandaid(m)
    ladybug(m, (-2.36, 3.6, -0.55), yaw=25, s=1.7, cape=True)
    m.fx.append("sparkle")
    return m
