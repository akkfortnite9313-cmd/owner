"""FrostieNarwhal - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby pale-blue narwhal standing upright on its tail, its flukes spread on the ground
like two big feet. Mottled back spots, a cream belly, big glossy eyes, blush with frosty freckles
and a happy open mouth. On its forehead grows a strawberry-vanilla soft-serve swirl horn sitting
in a waffle-cone collar, with rainbow sprinkles and a few melting drips; a glowing snowflake clip
and two little flippers (one waving).
Mega: Crystal Frostie - the swirl horn turned into glowing ice crystal with shards at its base,
an ice tiara, crystal ice-armour fins with neon edges and shoulder guards, an ice chest plate
with a glowing snowflake, armoured flukes and a ridge of crystals down its back.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "FrostieNarwhal"


# ------------------------------------------------------------------ local geometry helpers
def _norm(v):
    ln = math.sqrt(sum(a * a for a in v)) or 1.0
    return [a / ln for a in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def euler(xa, ya):
    """Euler XYZ angles (deg) of a frame whose local X / Y point along xa / ya."""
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
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(md, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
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
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def spike(md, base, dv, h, w, color, th=0.1, faces=2, **kw):
    """Pointed crystal: 2 wedges = a flat triangle facing sideways, 4 wedges = a crossed star spike."""
    dv = _norm(dv)
    n1 = _norm(_cross(dv, (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)))
    n2 = _cross(dv, n1)
    for nn in ((n1, n2) if faces == 4 else (n1,)):
        for sg in (1, -1):
            xa = [sg * v for v in nn]
            zl = _cross(xa, dv)
            c = [base[i] + dv[i] * h / 2 - zl[i] * w / 4 for i in range(3)]
            md.add("W", (th, h, w / 2), c, color, euler(xa, dv), **kw)


# ------------------------------------------------------------------ palette / measurements
SKIN, SKIN2, BELLY = "#93d6ff", "#74c2f2", "#f6fcff"
SPOT, BROW = "#5fa9de", "#2f5f8f"
PINK, CREAM, WAFFLE = "#ff9ec7", "#fff4e0", "#d99a4e"
ICE, ICE2, GLOW = "#c4f1ff", "#9fe6ff", "#7ff6ff"
B_C, B_R = (0, 2.7, 0.05), (3.2, 3.7, 3.0)
W_C, W_R = (0, 2.4, -0.25), (2.6, 3.2, 2.6)
HORN_DIR = _norm((0, 0.94, -0.34))


def zf(x, y):
    z = Model.front(B_C, B_R, x, y)
    if ((x - W_C[0]) / (W_R[0] / 2)) ** 2 + ((y - W_C[1]) / (W_R[1] / 2)) ** 2 < 1:
        z = min(z, Model.front(W_C, W_R, x, y))
    return z


def body(m, mega):
    m.E(B_R, B_C, SKIN, paint=True)
    m.E(W_R, W_C, BELLY, paint=True)
    # tail stalk (a little waist) + flukes spread on the ground like two big feet
    m.E((1.75, 1.55, 1.6), (0, 0.82, 0.15), SKIN, paint=True)
    m.E((1.2, 1.0, 0.7), (0, 0.95, -0.42), BELLY, paint=True)
    for sd in (-1, 1):
        m.E((1.65, 0.28, 0.88), (sd * 0.78, 0.14, -0.22), SKIN, (0, sd * 25, 0), paint=True)
        m.E((0.55, 0.22, 0.5), (sd * 1.38, 0.13, -0.5), SKIN2, (0, sd * 25, 0), paint=True)
    # face
    for sd in (-1, 1):
        x, y = sd * 0.62, 3.48
        m.eye(x, y, zf(x, y) + 0.1, 1.02, iris="#2f6fbf", look=(0, -0.05), blink=SKIN)
        decal(m, "B", (0.5, 0.08, 0.1), B_C, B_R, fdir(B_C, B_R, sd * 0.66, 4.16), BROW, spin=sd * 12, sink=-0.02)
    zm = zf(0, 2.86)
    m.smile(0, 2.9, zm - 0.02, 0.66)
    m.E((0.26, 0.2, 0.1), (0, 2.8, zf(0, 2.8) - 0.02), TONGUE)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.52, 0.44), B_C, B_R, fdir(B_C, B_R, sd * 1.02, 3.05), BLUSH, sink=-0.03, tr=0.25)
        for (fx, fy) in ((1.25, 3.2), (1.12, 2.88)):
            decal(m, "E", (0.09, 0.05, 0.09), B_C, B_R, fdir(B_C, B_R, sd * fx, fy), WHITE, sink=-0.02, m="Neon")
    # mottled spots on the back + blowhole
    rnd = random.Random(21)
    n_spots = 9 if mega else 13
    done = 0
    while done < n_spots:
        d = (rnd.uniform(-1, 1), rnd.uniform(-0.55, 0.75), rnd.uniform(0.15, 1))
        p, n = surf(B_C, B_R, d)
        if p[1] < 1.3 or p[1] > 4.3:
            continue
        s = rnd.uniform(0.22, 0.48)
        glow = mega and done % 3 == 0
        decal(m, "C", (0.06, s, s * 0.8), B_C, B_R, d, GLOW if glow else SPOT, spin=rnd.uniform(0, 180),
              m="Neon" if glow else "SmoothPlastic")
        done += 1
    decal(m, "E", (0.34, 0.1, 0.18), B_C, B_R, (0, 1, 0.55), SKIN2, sink=0.0)


def flippers(m, mega):
    out = []
    for sd, d in ((1, (0.82, 0.38, -0.3)), (-1, (-0.78, -0.48, -0.25))):
        dv = _norm(d)
        sh = (sd * 1.42, 2.6, -0.25)
        ya = _norm((-dv[1], dv[0], 0))
        m.add("E", (1.15, 0.52, 0.22), [sh[i] + dv[i] * 0.5 for i in range(3)], SKIN, euler(dv, ya), paint=True)
        if not mega:
            m.add("E", (0.46, 0.34, 0.12), [sh[i] + dv[i] * 0.85 + (0, 0, -0.06)[i] for i in range(3)], SKIN2,
                  euler(dv, ya), paint=True)
        out.append((sh, dv, ya))
    return out


def horn_base():
    p, n = surf(B_C, B_R, (0, 0.85, -0.53))
    return p


def swirl_horn(m, mega):
    base = horn_base()
    a = HORN_DIR
    xa = (1, 0, 0)
    side = _norm(_cross(a, xa))
    if not mega:
        m.add("C", (0.3, 1.0, 1.0), [base[i] + a[i] * 0.04 for i in range(3)], WAFFLE, euler(a, xa))
        m.add("C", (0.08, 1.06, 1.06), [base[i] + a[i] * 0.17 for i in range(3)], "#b8772f", euler(a, xa))
    dias = (1.0, 0.92, 0.82, 0.72, 0.61, 0.5, 0.39, 0.28)
    tops = []
    for k, d in enumerate(dias):
        h = 0.2 + k * 0.25
        off = 0.06 if k % 2 else -0.06
        c = [base[i] + a[i] * h + (off, 0, 0)[i] + side[i] * (0.04 if k % 2 else -0.04) for i in range(3)]
        tilt = _norm([a[0] + (0.22 if k % 2 else -0.22), a[1], a[2]])
        if mega:
            col, mat, tr = (GLOW, "Neon", 0.0) if k % 2 else (ICE, "Glass", 0.15)
        else:
            col, mat, tr = (PINK if k % 2 else CREAM), "SmoothPlastic", 0.0
        m.add("E", (d, 0.46, d), c, col, euler(_cross(tilt, side), tilt), m=mat, tr=tr)
        tops.append((c, d))
    tip_c = [base[i] + a[i] * (0.2 + 8 * 0.25) + side[i] * 0.08 for i in range(3)]
    m.add("E", (0.16, 0.34, 0.16), tip_c, WHITE if mega else PINK, euler(xa, _norm([a[0], a[1], a[2] - 0.5])),
          m="Neon" if mega else "SmoothPlastic")
    return base, tops


def sprinkles(m, tops):
    rnd = random.Random(9)
    cols = ("#ff4f7b", "#ffd23f", "#4fd1ff", "#7be07b", "#b06bff", "#ffffff")
    for i in range(8):
        k = rnd.randrange(0, 5)
        c, d = tops[k]
        ang = rnd.uniform(-2.4, 2.4) - math.pi / 2       # mostly on the front half
        p = [c[0] + math.cos(ang) * d * 0.47, c[1] + rnd.uniform(0.0, 0.1), c[2] + math.sin(ang) * d * 0.47]
        m.B((0.06, 0.18, 0.06), p, cols[i % len(cols)], (rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)),
            m="Neon")


def drips(m):
    for (x, y, L, col) in ((-0.32, 3.98, 0.42, PINK), (0.3, 3.95, 0.5, CREAM), (0.05, 3.9, 0.32, PINK)):
        decal(m, "E", (0.17, 0.1, L), B_C, B_R, fdir(B_C, B_R, x, y), col, sink=-0.02)
        decal(m, "E", (0.22, 0.14, 0.22), B_C, B_R, fdir(B_C, B_R, x, y - L * 0.48), col, sink=-0.03)


def snowflake(m, c, r, d, size, color, gem=None):
    p, n = surf(c, r, d)
    for ang in (0, 60, 120):
        decal(m, "B", (size, 0.06, size * 0.14), c, r, d, color, spin=ang, sink=-0.03, m="Neon")
    decal(m, "E", (size * 0.3, 0.1, size * 0.3), c, r, d, gem or WHITE, sink=-0.05, m="Neon")


# ------------------------------------------------------------------ Mega pieces
def crystal_extras(m, base):
    a = HORN_DIR
    for sd in (-1, 1):
        dv = _norm((sd * 0.55, 0.8, -0.2))
        spike(m, [base[0] + sd * 0.38, base[1] - 0.05, base[2] + 0.1], dv, 0.95, 0.42, ICE2, faces=4, m="Glass", tr=0.15)
    # ice tiara: a band around the head with four crystal points
    yb = 4.12
    k = math.sqrt(1 - ((yb - B_C[1]) / (B_R[1] / 2)) ** 2)
    rx, rz = B_R[0] / 2 * k, B_R[2] / 2 * k
    m.E((rx * 2 + 0.1, 0.14, rz * 2 + 0.1), (0, yb, B_C[2]), GLOW, m="Neon")
    for ang in (-130, -60, 60, 130):
        ar = math.radians(ang - 90)
        p = [math.cos(ar) * rx, yb + 0.05, B_C[2] + math.sin(ar) * rz]
        spike(m, p, (math.cos(ar) * 0.25, 1, math.sin(ar) * 0.25), 0.55, 0.32, GLOW, faces=2, m="Neon")
    # crystals down the back
    for k2, (y, h) in enumerate(((3.75, 0.7), (3.05, 0.6), (2.35, 0.48))):
        p, n = surf(B_C, B_R, (0, y - B_C[1], 1))
        dv = _norm([n[0], n[1] + 0.6, n[2]])
        c = [p[i] + dv[i] * h * 0.3 for i in range(3)]
        m.add("E", (0.3, h, 0.22), c, "#c8f4ff", euler(_cross(dv, (0, 0, 1)) if abs(dv[2]) < 0.9 else (1, 0, 0), dv),
              m="Ice")
    m.E((0.3, 0.36, 0.16), (0, yb + 0.02, B_C[2] - rz - 0.06), GLOW, m="Neon")        # tiara gem
    # ice band around the tail with glowing studs
    m.E((1.9, 0.26, 1.75), (0, 1.05, 0.15), ICE, m="Glass", tr=0.12)
    for sd in (-1, 0, 1):
        m.E(0.14, (sd * 0.5, 1.06, 0.15 - 0.86 * math.cos(sd * 0.55)), GLOW, m="Neon")


def ice_fins(m, fl):
    for sh, dv, ya in fl:
        c = [sh[i] + dv[i] * 0.75 for i in range(3)]
        m.add("E", (1.55, 0.6, 0.18), [c[i] + (0, 0, -0.08)[i] for i in range(3)], ICE, euler(dv, ya), m="Glass", tr=0.2)
        c2 = [sh[i] + dv[i] * 1.05 + ya[i] * 0.2 for i in range(3)]
        m.add("E", (1.0, 0.36, 0.16), [c2[i] + (0, 0, -0.12)[i] for i in range(3)], ICE2, euler(dv, ya), m="Ice")
        c3 = [sh[i] + dv[i] * 0.78 - ya[i] * 0.29 for i in range(3)]
        m.add("E", (1.4, 0.08, 0.1), [c3[i] + (0, 0, -0.1)[i] for i in range(3)], GLOW, euler(dv, ya), m="Neon")
        m.E((0.8, 0.62, 0.8), sh, ICE, m="Glass", tr=0.15)                        # shoulder guard


def armour(m):
    decal(m, "E", (1.5, 0.3, 1.15), W_C, W_R, fdir(W_C, W_R, 0, 1.95), ICE, sink=0.08, m="Glass", tr=0.15)
    snowflake(m, W_C, W_R, fdir(W_C, W_R, 0, 1.98), 0.62, GLOW, gem="#ffffff")
    for sd in (-1, 1):
        m.E((1.25, 0.12, 0.62), (sd * 0.8, 0.29, -0.24), ICE, (0, sd * 25, 0), m="Glass", tr=0.15)
        m.E((1.2, 0.06, 0.08), (sd * 0.82, 0.33, -0.5), GLOW, (0, sd * 25, 0), m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    fl = flippers(m, mega)
    base, tops = swirl_horn(m, mega)
    if not mega:
        sprinkles(m, tops)
        drips(m)
        snowflake(m, B_C, B_R, fdir(B_C, B_R, 0.98, 4.05), 0.42, GLOW)
        m.fx.append("sparkle")
        return m
    crystal_extras(m, base)
    sprinkles(m, tops)                      # now: frozen glitter
    ice_fins(m, fl)
    armour(m)
    m.fx.append("sparkle")
    return m
