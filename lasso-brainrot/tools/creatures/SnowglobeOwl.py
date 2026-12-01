"""SnowglobeOwl - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a round periwinkle owl ball with cream facial discs, huge amber eyes, a tiny open beak, feather ear
tufts and snow speckles. Its belly is a glass snowglobe set in a gold rim: a night-sky backdrop with stars, a
snow drift, a tiny decorated pine with a gold star and falling flakes. A red/white knitted scarf with fringed
tails, folded wings with layered tip feathers, orange taloned feet and a little tail fan.
Mega: Archmage Owl - a tall bent starry wizard hat with a glowing rune band (ear tufts poking out), a fluffy
feather beard, an indigo robe-cape with a rune-trimmed hem and a gem clasp, a snowflake staff with a glowing
orb held in its wing, a brighter enchanted snowglobe (ornate rim with gems, glowing pine lights) and a snowy
pedestal ringed with glowing runes.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "SnowglobeOwl"


# ------------------------------------------------------------------ local geometry helpers
def _norm(v):
    ln = math.sqrt(sum(a * a for a in v)) or 1.0
    return [a / ln for a in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _add(a, b, k=1.0):
    return [a[i] + b[i] * k for i in range(3)]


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


def surf(c, r, d):
    """Point and outward normal on ellipsoid (centre c, diameters r) in direction d from the centre."""
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def fdir(c, r, x, y):
    """Direction from the ellipsoid centre to its front (-Z) surface point at (x, y)."""
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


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


def disc(md, pos, n, d, th, color, **kw):
    """Flat cylinder (coin) centred at pos with its axis along n."""
    up = (0, 1, 0) if abs(n[1]) < 0.9 else (0, 0, 1)
    md.add("C", (th, d, d), list(pos), color, euler(n, up), **kw)


def spike(m, base, dv, h, w, color, th=0.1, mat="SmoothPlastic", tr=0.0):
    """Pointed spike: two crossed flat triangles (4 wedges) rising from base along dv."""
    dv = _norm(dv)
    n1 = _norm(_cross(dv, (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)))
    n2 = _cross(dv, n1)
    for nn in (n1, n2):
        for sg in (1, -1):
            xa = [sg * v for v in nn]
            zl = _cross(xa, dv)
            c = [base[i] + dv[i] * h / 2 - zl[i] * w / 4 for i in range(3)]
            m.add("W", (th, h, w / 2), c, color, euler(xa, dv), m=mat, tr=tr)


def snowflake(m, pos, n, size, color, mat="Neon", branches=True, tips=None, th=0.08, w=0.13):
    """Six-armed snowflake lying in the plane perpendicular to n: 3 crossing bars (+ side branches / tip gems)."""
    n = _norm(n)
    ref = (0, 1, 0) if abs(n[1]) < 0.9 else (0, 0, 1)
    u = _norm(_cross(ref, n))
    v = _cross(n, u)
    for k in range(3):
        a = math.radians(90 + k * 60)
        dv = [u[i] * math.cos(a) + v[i] * math.sin(a) for i in range(3)]
        m.add("B", (size * w, size, th), list(pos), color, euler(_cross(dv, n), dv), m=mat)
    for k in range(6):
        a = math.radians(90 + k * 60)
        dv = [u[i] * math.cos(a) + v[i] * math.sin(a) for i in range(3)]
        if tips:
            m.add("B", (size * 0.17, size * 0.17, th * 1.6), _add(pos, dv, size * 0.47), tips,
                  euler(_cross(dv, n), [dv[i] + _cross(n, dv)[i] for i in range(3)]), m=mat)
        if branches:
            base = _add(pos, dv, size * 0.3)
            for sg in (-1, 1):
                b = math.radians(sg * 40)
                bd = [dv[i] * math.cos(b) + _cross(n, dv)[i] * math.sin(b) for i in range(3)]
                m.add("B", (size * 0.08, size * 0.24, th * 0.9), _add(base, bd, size * 0.1), color,
                      euler(_cross(bd, n), bd), m=mat)


# ------------------------------------------------------------------ palette + body frame
PLUM, PLUM2, PLUM3, BIB = "#8aa2f2", "#6378d8", "#4b59b5", "#b9caff"
SPECK = "#eef3ff"
FACE, RUFF = "#fff4e2", "#5d6fd0"
IRIS = "#ffa51f"
BEAK, BEAK2 = "#ffa83a", "#e2761a"
SCARF, SCARF2 = "#e8394f", "#fff7f0"
RIM, RIM2, NAVY = "#ffc94a", "#e8a92a", "#2440c8"
PINE, PINE2, SNOW, TRUNK = "#22b85a", "#14914a", "#ffffff", "#8a5a33"
GLASS = "#cdeeff"
TALON = "#5a4a52"

BODY_C, BODY_R = (0, 2.65, 0), (4.3, 5.0, 3.9)
EYE_Y, EYE_X, EYE_S = 4.0, 0.8, 1.32
GLOBE_Y, GLOBE_D = 1.85, 2.36
GLOBE_OUT = -0.06
MANTLE_C, MANTLE_R = (0, 2.9, 0.42), (4.05, 4.5, 3.45)
ROBE_C, ROBE_R = (0, 2.55, 0.6), (4.5, 5.0, 3.6)          # sphere centre offset along the belly normal (negative = sunk into the belly)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def on_back(x, y):
    return (x - BODY_C[0], y - BODY_C[1], -(Model.front(BODY_C, BODY_R, x, y) - BODY_C[2]))


def body(m, mega=False):
    m.E(BODY_R, BODY_C, PLUM, paint=True)
    # darker mantle over the back and crown, lighter chest bib behind the snowglobe
    if mega:   # Mega: an indigo wizard robe over the back and sides instead of the dark mantle
        m.E(ROBE_R, ROBE_C, ROBE, m="Fabric")
    else:
        m.E(MANTLE_R, MANTLE_C, PLUM2, paint=True)
    m.E((3.3, 3.1, 1.7), (0, 1.75, -1.1), BIB, paint=True)
    if mega:
        return
    # snow speckles on the plumage
    for (x, y) in ((1.6, 2.55), (-1.62, 1.6), (1.3, 0.95)):
        decal(m, "E", (0.26, 0.08, 0.22), BODY_C, BODY_R, on_body(x, y), SPECK, sink=0.012, paint=True)
    for (x, y) in ((-0.6, 3.6), (0.75, 2.75), (-0.45, 1.95), (0.3, 4.45), (1.25, 1.6)):
        d = (x - MANTLE_C[0], y - MANTLE_C[1], -(Model.front(MANTLE_C, MANTLE_R, x, y) - MANTLE_C[2]))
        decal(m, "E", (0.28, 0.08, 0.24), MANTLE_C, MANTLE_R, d, SPECK, sink=0.012, paint=True)
    # tail fan at the back
    for t in (-1, 0, 1):
        m.add("E", (0.62, 0.22, 1.15), (t * 0.36, 0.85 - abs(t) * 0.06, 2.05), PLUM3 if t == 0 else PLUM2,
              (28, t * -24, 0), paint=True)


def face(m, mega=False):
    for sd in (-1, 1):
        x = sd * EYE_X
        # dark ruff outline + cream facial disc
        decal(m, "E", (2.14, 0.9, 2.1), BODY_C, BODY_R, on_body(x * 1.02, EYE_Y - 0.02), RUFF, sink=0.42)
        p, n = decal(m, "E", (1.92, 0.9, 1.88), BODY_C, BODY_R, on_body(x, EYE_Y - 0.04), FACE, sink=0.34)
        front = p[2] + n[2] * 0.45
        m.eye(x, EYE_Y, front + 0.24, EYE_S, iris=IRIS, look=(-0.2, -0.05), blink=FACE)
        # feather brow on the upper inner edge of the disc (inner end lower: a cheeky "V")
        t2 = _norm(_cross(n, (0, 1, 0)))
        up = _cross(t2, n)
        dx, dy = -sd * 0.12, 0.66
        h = 0.45 * math.sqrt(max(0.0, 1 - (dx / 0.96) ** 2 - (dy / 0.94) ** 2))
        bp = [p[i] + t2[i] * dx + up[i] * dy + n[i] * (h - 0.02) for i in range(3)]
        a = math.radians(sd * 20)
        bx = [t2[i] * math.cos(a) + up[i] * math.sin(a) for i in range(3)]
        m.add("E", (0.9, 0.2, 0.3), bp, PLUM3, euler(bx, _norm([n[i] + up[i] * 0.5 for i in range(3)])), paint=True)
    # little open beak: upper hook, lower mandible, mouth + tongue
    p, n = surf(BODY_C, BODY_R, on_body(0, 3.48))
    m.E((0.5, 0.56, 0.5), (0, 3.52, p[2] - 0.1), BEAK, (-12, 0, 0))
    m.E((0.28, 0.3, 0.28), (0, 3.27, p[2] - 0.3), BEAK2, (-20, 0, 0))
    m.E((0.36, 0.22, 0.26), (0, 3.12, p[2] - 0.12), MOUTH)
    m.E((0.22, 0.1, 0.14), (0, 3.09, p[2] - 0.2), TONGUE)
    # blush on the facial discs
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.42, 0.42), BODY_C, BODY_R, on_body(sd * 1.3, 3.42), BLUSH, sink=-0.06, tr=0.2)


def tufts(m, mega=False):
    """Feather ear tufts (Mega: sticking out sideways under the hat brim)."""
    for sd in (-1, 1):
        if mega:
            m.seg((sd * 1.5, 4.5, 0.05), (sd * 2.4, 4.85, 0.2), 0.5, PLUM2, kind="E", paint=True)
            m.seg((sd * 1.55, 4.3, 0.25), (sd * 2.2, 4.45, 0.5), 0.36, PLUM3, kind="E", paint=True)
        else:
            m.seg((sd * 1.05, 4.75, 0.1), (sd * 1.55, 5.62, 0.2), 0.62, PLUM2, kind="E", paint=True)
            m.seg((sd * 1.2, 4.7, 0.15), (sd * 1.9, 5.3, 0.25), 0.46, PLUM3, kind="E", paint=True)


def wings(m, raise_left=False):
    for sd in (-1, 1):
        if raise_left and sd == -1:
            continue
        m.E((0.9, 3.05, 2.7), (sd * 1.88, 2.3, 0.35), PLUM2, (0, 0, sd * 8), paint=True)
        for i, z in enumerate((-0.3, 0.3, 0.9)):
            m.seg((sd * 2.05, 1.85, z * 0.8), (sd * 2.2, 0.85 + i * 0.08, z + 0.25), 0.5,
                  PLUM3 if i % 2 == 0 else PLUM2, kind="E", paint=True)


def feet(m, talons=True, talon_col=TALON):
    for sd in (-1, 1):
        x = sd * 0.78
        m.E((0.8, 0.42, 0.8), (x, 0.24, -0.75), BEAK)
        for t in (-1, 0, 1):
            yaw = -t * 16
            tx, tz = x + t * 0.25, -1.25
            m.E((0.26, 0.24, 0.66), (tx, 0.13, tz), BEAK, (0, yaw, 0))
            if talons:
                m.E((0.13, 0.13, 0.2), (tx + t * 0.09, 0.1, tz - 0.33), talon_col, (0, yaw, 0))


def scarf(m):
    y = 3.2
    k = math.sqrt(1 - ((y - BODY_C[1]) / (BODY_R[1] / 2)) ** 2)
    a, b = BODY_R[0] / 2 * k + 0.02, BODY_R[2] / 2 * k + 0.02
    n = 12
    for i in range(n):
        th = i * math.tau / n + math.pi / 12
        pos = (a * math.cos(th), y, b * math.sin(th))
        tan = (-a * math.sin(th), 0, b * math.cos(th))
        m.add("E", (1.55, 0.46, 0.5), pos, SCARF, euler(tan, (0, 1, 0)), m="Fabric")
    # knot on the side + two tails with white stripes lying on the body
    kp, kn = surf(BODY_C, BODY_R, on_body(-1.5, 3.12))
    m.E((0.6, 0.55, 0.46), _add(kp, kn, 0.16), SCARF, m="Fabric")
    for (x, y0, spin) in ((-1.5, 2.35, 10), (-1.86, 2.5, -16)):
        decal(m, "E", (0.44, 0.2, 1.3), BODY_C, BODY_R, on_body(x, y0), SCARF, spin=spin, sink=-0.02, m="Fabric")
        decal(m, "E", (0.46, 0.21, 0.2), BODY_C, BODY_R, on_body(x + (0.02 if spin > 0 else -0.05), y0 - 0.42),
              SCARF2, spin=spin, sink=-0.03, m="Fabric")


# ------------------------------------------------------------------ the snowglobe belly
def globe(m, mega=False):
    S, n = surf(BODY_C, BODY_R, on_body(0, GLOBE_Y))
    R = GLOBE_D / 2
    G = _add(S, n, GLOBE_OUT)
    u = _norm(_cross((0, 1, 0), n))
    v = _cross(n, u)
    # gold rim (sinks into the body) + night-sky backdrop
    disc(m, _add(S, n, -0.34), n, GLOBE_D + 0.28 + (0.2 if mega else 0), 0.72, RIM, m="Metal")
    if mega:
        disc(m, _add(S, n, -0.22), n, GLOBE_D + 0.12, 0.62, RIM2, m="Metal")
        for k in range(4):
            a = math.radians(45 + k * 90)
            d = [u[i] * math.cos(a) + v[i] * math.sin(a) for i in range(3)]
            m.E(0.26, _add(_add(S, n, 0.04), d, R + 0.2), "#5ff3ff" if k % 2 else "#ff5fd2", m="Neon")
    disc(m, _add(S, n, 0.09), n, GLOBE_D - 0.14, 0.1, "#5a2fd0" if mega else NAVY)
    # tiny stars painted on the backdrop
    for (a, rr) in ((0.6, 0.8), (2.25, 0.74), (1.3, 0.92), (2.8, 0.5)):
        p = _add(_add(S, n, 0.145), [u[i] * math.cos(a) * rr + v[i] * math.sin(a) * rr for i in range(3)])
        disc(m, p, n, 0.1, 0.03, "#fff6b0", m="Neon")
    # snow drift at the bottom of the globe
    m.E((1.4, 0.7, 0.86), (0, G[1] - 0.58, -2.32), SNOW)
    m.E((0.7, 0.45, 0.5), (0.42, G[1] - 0.4, -2.47), SNOW)
    # tiny pine standing on the drift
    px, pz = 0.0, -2.47
    yb = G[1] - 0.28
    m.C(0.3, 0.14, (px, yb + 0.02, pz), TRUNK, axis="y")
    tiers = ((0.86, 0.36, yb + 0.26), (0.66, 0.34, yb + 0.5), (0.46, 0.32, yb + 0.72))
    for i, (w, h, ty) in enumerate(tiers):
        m.E((w, h, w * 0.66), (px, ty, pz), PINE if i % 2 == 0 else PINE2)
        m.E((w * 0.62, h * 0.42, w * 0.4), (px, ty + h * 0.32, pz - 0.02), SNOW)
    m.E((0.2, 0.2, 0.1), (px, yb + 0.96, pz - 0.02), GOLD, m="Neon")
    lights = ((-0.3, yb + 0.23, "#ff4f6d"), (0.26, yb + 0.46, "#ffd84a"), (-0.13, yb + 0.6, "#5fd3ff"))
    if mega:
        lights += ((0.15, yb + 0.7, "#c77dff"),)
    for (lx, ly, lc) in lights:
        m.E(0.1 if not mega else 0.12, (px + lx, ly, pz - 0.2 + abs(lx) * 0.3), lc, m="Neon")
    # falling flakes
    flakes = ((-0.6, 0.3, -0.5), (0.62, 0.12, -0.45), (0.45, 0.6, -0.5), (-0.25, 0.62, -0.62),
              (-0.42, -0.1, -0.7), (0.2, 0.8, -0.4))
    for (fx, fy, fz) in flakes[:4 if mega else 6]:
        m.E(0.085, (G[0] + fx, G[1] + fy, G[2] + fz), "#ffffff", m="Neon")
    # glass dome + a glossy highlight
    m.E(GLOBE_D, G, GLASS, m="Glass", tr=0.88)
    for (hx, hy, L, w) in ((0.5, 0.5, 0.5, 0.16), (-0.42, -0.5, 0.26, 0.1)):
        hd = _norm((hx, hy, -0.72))
        m.add("E", (L, 0.05, w), _add(G, hd, R - 0.02), "#ffffff", euler(_norm((0.7, -0.7, 0)), hd), m="Neon",
              tr=0.3)
    return S, n


# ------------------------------------------------------------------ Mega pieces
HAT, BAND, RUNE, RUNE2 = "#3431a3", "#ffc94a", "#46e8ff", "#c79bff"
ROBE, ROBE2 = "#4b2c9e", "#34207e"


def wizard_hat(m):
    m.C(0.16, 3.5, (0, 4.88, 0.05), HAT, axis="y")                     # brim
    m.C(0.1, 3.64, (0, 4.82, 0.05), BAND, axis="y", m="Metal")         # gold brim edge
    # smooth bent cone: long, heavily overlapping ellipsoids along a path that flops over at the top
    pts = [(0, 4.8, 0.05)]
    ang = 0.0
    for i in range(14):
        ang += (0, 0, 0, 1, 2, 4, 6, 8, 11, 14, 18, 22, 26, 30)[i]
        a = math.radians(ang)
        q = pts[-1]
        pts.append((q[0] + math.sin(a) * 0.28 * 0.8, q[1] + math.cos(a) * 0.28, q[2] + math.sin(a) * 0.28 * 0.5))
    for i in range(10):
        d = 2.3 - (2.3 - 0.24) * i / 9.4
        m.seg(pts[i], pts[min(14, i + 5)], d, HAT, kind="E")
        if i in (2, 6):                                               # little stars stuck on the cone
            c = [(pts[i][k] + pts[i + 3][k]) / 2 for k in range(3)]
            dv = _norm((-0.55 if i == 2 else 0.6, 0.12, -0.85))
            disc(m, _add(c, dv, d / 2 - 0.04), dv, 0.3 if i == 2 else 0.24, 0.06, "#fff3a0", m="Neon")
    tip = pts[-1]
    m.E(0.42, tip, BAND, m="Metal")                                   # tip bobble
    m.E(0.2, (tip[0] - 0.05, tip[1] - 0.05, tip[2] - 0.2), RUNE, m="Neon")
    m.C(0.36, 2.29, (0, 5.15, 0.05), BAND, axis="y", m="Metal")         # gold band
    # glowing runes on the band
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 30)
        p = (math.cos(a) * 1.15, 5.15, math.sin(a) * 1.15 + 0.05)
        nn = (math.cos(a), 0, math.sin(a))
        m.add("B", (0.07, 0.24, 0.08 if k % 2 else 0.2), list(p), RUNE, euler(nn, (0, 1, 0)), m="Neon")


def beard(m):
    for (x, y, z, s) in ((0, 3.0, -1.98, 0.74), (-0.4, 3.12, -1.86, 0.58), (0.4, 3.12, -1.86, 0.58),
                         (0, 2.6, -2.1, 0.48)):
        m.E((s * 1.15, s, s * 0.8), (x, y, z), "#f6f8ff", paint=True)


def robe(m):
    """Glowing runes + a neon hem on the indigo robe, standing collar and gem clasps."""
    yh = 0.75
    k = math.sqrt(1 - ((yh - ROBE_C[1]) / (ROBE_R[1] / 2)) ** 2)
    m.E((ROBE_R[0] * k + 0.08, 0.16, ROBE_R[2] * k + 0.08), (0, yh, ROBE_C[2]), RUNE, m="Neon")
    for (x, y, spin) in ((1.95, 2.0, -15),):
        d = (x - ROBE_C[0], y - ROBE_C[1], -(Model.front(ROBE_C, ROBE_R, x, y) - ROBE_C[2]))
        decal(m, "B", (0.5, 0.06, 0.12), ROBE_C, ROBE_R, d, RUNE, spin=spin, sink=-0.01, m="Neon")
        decal(m, "B", (0.12, 0.06, 0.34), ROBE_C, ROBE_R, d, RUNE2, spin=spin + 50, sink=-0.012, m="Neon")
    # big glowing snowflake emblem on the back of the robe
    d = (0, 1.95 - ROBE_C[1], 1.0)
    p, n = surf(ROBE_C, ROBE_R, d)
    snowflake(m, _add(p, n, 0.02), n, 1.3, RUNE, branches=False, th=0.06)
    m.E((0.3, 0.3, 0.12), _add(p, n, 0.04), RUNE2, m="Neon")
    m.sym(lambda sd: m.E((1.5, 1.15, 0.3), (sd * 0.82, 4.3, 1.3), ROBE2, (-25, sd * -28, sd * 14), m="Fabric"))
    m.sym(lambda sd: m.E(0.36, (sd * 1.52, 3.55, -0.85), BAND, m="Metal"))
    m.sym(lambda sd: m.E(0.2, (sd * 1.6, 3.58, -1.0), RUNE2, m="Neon"))


def staff(m):
    """Wooden staff held by the raised left wing, topped with a glowing snowflake and orb."""
    base, top = (-2.55, 0.0, -0.7), (-2.75, 5.0, -0.95)
    m.seg(base, top, 0.22, "#7a4a28", m="Wood")
    ax = _norm([top[i] - base[i] for i in range(3)])
    m.add("C", (0.5, 0.3, 0.3), [base[i] + (top[i] - base[i]) * 0.5 for i in range(3)], "#d6e2f0", euler(ax, (0, 0, 1)),
          m="Metal")
    m.E((0.36, 0.26, 0.36), top, BAND, m="Metal")
    orb = (-2.78, 5.55, -0.98)
    snowflake(m, orb, (0.2, 0, -1), 1.55, RUNE, branches=False, tips="#e9fdff", th=0.12, w=0.15)
    m.E(0.4, orb, "#dcffff", m="Neon")
    m.E(0.62, orb, "#8ff6ff", m="Glass", tr=0.5)
    # raised left wing gripping the staff
    m.seg((-1.9, 3.0, 0.2), (-2.45, 2.45, -0.55), 1.05, ROBE, kind="E", m="Fabric")
    m.seg((-2.36, 2.55, -0.44), (-2.56, 2.35, -0.68), 0.92, BAND, m="Metal")
    m.E((0.7, 0.62, 0.62), (-2.62, 2.3, -0.8), PLUM2, paint=True)
    for i in range(3):
        m.seg((-2.55, 2.42 - i * 0.18, -0.62), (-2.6 + 0.05 * i, 2.2 - i * 0.2, -1.12), 0.26,
              PLUM3 if i % 2 == 0 else PLUM, kind="E", paint=True)


PED_H = 0.28                                                  # Mega stands on a snowy rune pedestal


def rune_pedestal(m):
    """Round snowy pedestal under the feet with a continuous glowing rune ring and rune glyphs on top."""
    m.C(PED_H, 5.4, (0, PED_H / 2, -0.1), "#3b3496", axis="y")             # indigo magic slab
    m.C(0.12, 5.66, (0, 0.06, -0.1), "#eef4ff", axis="y")                  # snowy rim at the bottom
    r, n = 2.42, 12
    for k in range(n):
        a = k * math.tau / n
        tan = (-math.sin(a), 0, math.cos(a))
        p = (math.cos(a) * r, PED_H + 0.01, math.sin(a) * r - 0.1)
        m.add("B", (1.32, 0.05, 0.14), list(p), RUNE, euler(tan, (0, 1, 0)), m="Neon")
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        q = (math.cos(a) * (r - 0.36), PED_H + 0.01, math.sin(a) * (r - 0.36) - 0.1)
        m.add("B", (0.26, 0.05, 0.26), list(q), RUNE2, (0, 45 + math.degrees(a), 0), m="Neon")


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    face(m, mega)
    tufts(m, mega)
    globe(m, mega)
    if not mega:
        feet(m)
        wings(m)
        scarf(m)
        m.fx.append("sparkle")
        return m

    # ---------------------------------------------------------------- Mega: Archmage Owl
    feet(m, talons=False)
    wizard_hat(m)
    beard(m)
    robe(m)
    staff(m)
    p, n = surf(BODY_C, BODY_R, on_body(0, 4.66))                  # glowing rune gem on the forehead
    m.add("B", (0.2, 0.06, 0.2), _add(p, n, 0.0), RUNE, euler(_norm(_cross(n, (0, 1, 0))), n), m="Neon")
    for q in m.parts:                                              # lift the owl onto its pedestal
        q["p"][1] += PED_H
    rune_pedestal(m)
    m.fx.append("sparkle")
    return m
