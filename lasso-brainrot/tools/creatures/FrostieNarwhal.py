"""FrostieNarwhal - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby pale-blue baby narwhal lounging on its cream belly like a seal, tail curled up
behind it with two big flukes, flippers resting on the ground. Its tusk is a strawberry-vanilla
soft-serve swirl in a waffle-cone collar (sprinkles, a chocolate wafer stick and melting drips
running down its forehead). Big glossy eyes, blush with frosty freckles, a happy open mouth,
mottled back spots, a blowhole and a glowing snowflake clip.
Mega: Crystal Frostie - the swirl tusk froze into a long glowing ice-crystal horn with shards at
its base, a crown of ice crystals grows on its head, a ridge of crystals runs down its back, the
flukes and flippers are sheathed in glowing crystal armour and its spots glow like frost. It
lounges on its own little snowy ice floe with icicles and ice chunks.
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


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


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
    """Point and outward normal on ellipsoid (centre c, diameters r) in direction d from the centre."""
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(md, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
    """Part lying on an ellipsoid surface. E/B: thin axis = local Y = normal. C: axis = normal."""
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


def plate(md, c, along, normal, size, color, **kw):
    """Ellipsoid whose local X runs along `along` and whose thin local Y follows `normal`."""
    md.add("E", size, list(c), color, euler(along, normal), **kw)


def shard(md, base, dv, h, w, color, face=(0, 0, -1), th=0.1, **kw):
    """Flat pointed crystal (two wedges = a triangle) growing from base along dv, its flat side facing `face`."""
    dv = _norm(dv)
    nn = _norm([face[i] - dv[i] * _dot(face, dv) for i in range(3)])
    for sg in (1, -1):
        xa = [sg * v for v in nn]
        zl = _cross(xa, dv)
        c = [base[i] + dv[i] * h / 2 - zl[i] * w / 4 for i in range(3)]
        md.add("W", (th, h, w / 2), c, color, euler(xa, dv), **kw)


def star_shard(md, base, dv, h, w, color, **kw):
    """Crossed crystal spike (4 wedges) that looks pointed from every side."""
    dv = _norm(dv)
    a = _norm(_cross(dv, (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)))
    b = _cross(dv, a)
    shard(md, base, dv, h, w, color, face=a, **kw)
    shard(md, base, dv, h, w, color, face=b, **kw)


# ------------------------------------------------------------------ palette / measurements
SKIN, SKIN2, BELLY = "#9ad8ff", "#6fbdf0", "#fff7ea"
SPOT = "#5aa3dc"
PINK, CREAM, WAFFLE, WAFFLE2 = "#ff9ec7", "#fff1d6", "#e0a256", "#b87532"
CHOC = "#6b3b22"
ICE, ICE2, GLOW, FROST = "#d4f6ff", "#a8e9ff", "#7ff6ff", "#e9fdff"
MEGA_SKIN, MEGA_SKIN2 = "#7cc4f7", "#4f9fe0"
PINKGLOW = "#ff8fd6"
FLOE, FLOE2, CRYS, CRYS2 = "#86d3f2", "#a4e2f7", "#6fe0ff", "#9cecff"
SPR = ("#ff4f7b", "#ffd23f", "#4fd1ff", "#7be07b", "#b06bff", "#ffffff")


class Pose:
    def __init__(self, ly, skin, skin2):
        self.ly, self.skin, self.skin2 = ly, skin, skin2
        self.B_C, self.B_R = (0, 1.52 + ly, 0.35), (3.3, 2.95, 4.5)     # chubby whale body
        self.H_C, self.H_R = (0, 1.75 + ly, -0.95), (3.05, 2.85, 3.05)  # big round head (front)
        self.W_C, self.W_R = (0, 0.98 + ly, -0.45), (2.65, 1.9, 3.7)    # cream belly / chin underneath
        self.horn_dir = _norm((0, 0.84, -0.54))

    def zf(self, x, y):
        """Front (-Z) surface of the head / belly at (x, y)."""
        z = 9.0
        for c, r in ((self.H_C, self.H_R), (self.W_C, self.W_R)):
            if ((x - c[0]) / (r[0] / 2)) ** 2 + ((y - c[1]) / (r[1] / 2)) ** 2 < 1:
                z = min(z, Model.front(c, r, x, y))
        return z


def body(m, pg, mega):
    ly = pg.ly
    m.E(pg.B_R, pg.B_C, pg.skin, paint=True)
    m.E(pg.H_R, pg.H_C, pg.skin, paint=True)
    m.E(pg.W_R, pg.W_C, BELLY, paint=True)
    # tail curling up behind + two big flukes
    t0, t1, t2 = (0, 1.45 + ly, 2.1), (0, 2.08 + ly, 2.9), (0, 2.9 + ly, 3.18)
    m.seg(t0, t1, 1.3, pg.skin, kind="E", paint=True)
    m.seg(t1, t2, 0.82, pg.skin, kind="E", paint=True)
    tdir = _norm([t2[i] - t1[i] for i in range(3)])
    fl = []
    for sd in (-1, 1):
        along = _norm((sd * 0.9, 0.4, 0.08))
        c = [t2[i] + along[i] * 0.62 for i in range(3)]
        n = _norm(_cross(along, tdir))
        plate(m, c, along, n, (1.45, 0.22, 0.78), pg.skin, paint=True)
        tip = [t2[i] + along[i] * 1.12 for i in range(3)]
        plate(m, tip, along, n, (0.5, 0.24, 0.5), pg.skin2, paint=True)
        fl.append((c, along, n))
    # flippers resting on the ground
    fp = []
    for sd in (-1, 1):
        along = _norm((sd * 0.84, -0.4, -0.36))
        c = (sd * 1.6, 0.42 + ly, -1.0)
        plate(m, c, along, (0, 1, 0), (1.22, 0.3, 0.74), pg.skin, paint=True)
        plate(m, [c[i] + along[i] * 0.4 for i in range(3)], along, (0, 1, 0), (0.46, 0.32, 0.52), pg.skin2, paint=True)
        fp.append((c, along))
    # blowhole on top
    decal(m, "E", (0.38, 0.1, 0.2), pg.B_C, pg.B_R, (0, 1, 0.25), pg.skin2)
    return fl, fp


def face(m, pg, mega):
    ly = pg.ly
    for sd in (-1, 1):
        x, y = sd * 0.68, 2.08 + ly
        m.eye(x, y, pg.zf(x, y) + 0.1, 0.98, iris="#2f6fbf", look=(0, -0.05), blink=pg.skin)
    # happy open mouth + blush + frosty freckles
    my = 1.38 + ly
    m.open_mouth(0, my, pg.zf(0, my) + 0.03, 0.62)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.52, 0.44), pg.H_C, pg.H_R, fdir(pg.H_C, pg.H_R, sd * 1.06, 1.62 + ly), BLUSH,
              sink=-0.03, tr=0.25)
        for (fx, fy) in ((1.32, 1.88), (1.2, 1.5)):
            decal(m, "E", (0.09, 0.05, 0.09), pg.H_C, pg.H_R, fdir(pg.H_C, pg.H_R, sd * fx, fy + ly), WHITE,
                  sink=-0.02, m="Neon")


def spots(m, pg, n, glow_every=0):
    rnd = random.Random(21)
    done = 0
    while done < n:
        d = (rnd.uniform(-1, 1), rnd.uniform(0.0, 1), rnd.uniform(-0.2, 1))
        p, nn = surf(pg.B_C, pg.B_R, d)
        if p[2] < -0.6 or p[1] < 1.2 + pg.ly:
            continue
        s = rnd.uniform(0.26, 0.5)
        glow = glow_every and done % glow_every == 0
        decal(m, "C", (0.06, s, s * 0.78), pg.B_C, pg.B_R, d, GLOW if glow else SPOT, spin=rnd.uniform(0, 180),
              m="Neon" if glow else "SmoothPlastic")
        done += 1


def horn_base(pg):
    p, n = surf(pg.H_C, pg.H_R, (0, 0.88, -0.48))
    return p


def swirl_horn(m, pg, mega):
    """Soft-serve swirl tusk (stage 1) / glowing crystal horn (Mega)."""
    base = horn_base(pg)
    a = pg.horn_dir
    xa = (1, 0, 0)
    side = _norm(_cross(a, xa))
    if not mega:  # waffle-cone collar
        m.add("C", (0.36, 1.08, 1.08), [base[i] + a[i] * 0.02 for i in range(3)], WAFFLE, euler(a, xa))
        m.add("C", (0.08, 1.14, 1.14), [base[i] + a[i] * 0.18 for i in range(3)], WAFFLE2, euler(a, xa))
        m.add("C", (0.06, 1.12, 1.12), [base[i] - a[i] * 0.06 for i in range(3)], WAFFLE2, euler(a, xa))
    n_t = 9 if mega else 8
    step = 0.27 if mega else 0.25
    tops = []
    for k in range(n_t):
        d = 1.0 - k * (0.82 / n_t) if not mega else 0.92 - k * (0.72 / n_t)
        h = 0.22 + k * step
        off = 0.06 if k % 2 else -0.06
        c = [base[i] + a[i] * h + (off, 0, 0)[i] + side[i] * (0.04 if k % 2 else -0.04) for i in range(3)]
        tilt = _norm([a[0] + (0.22 if k % 2 else -0.22), a[1], a[2]])
        if mega:
            col, mat, tr = ((GLOW if k % 4 == 1 else PINKGLOW), "Neon", 0.0) if k % 2 else (CRYS2, "Glass", 0.05)
        else:
            col, mat, tr = (PINK if k % 2 else CREAM), "SmoothPlastic", 0.0
        m.add("E", (d, 0.46, d), c, col, euler(_cross(tilt, side), tilt), m=mat, tr=tr)
        tops.append((c, d))
    tip_c = [base[i] + a[i] * (0.24 + n_t * step) for i in range(3)]
    if mega:
        star_shard(m, [tip_c[i] - a[i] * 0.2 for i in range(3)], a, 0.75, 0.32, FROST, m="Neon")
    else:
        m.add("E", (0.2, 0.42, 0.2), tip_c, PINK, euler(xa, _norm([a[0] + 0.3, a[1], a[2] - 0.35])))
    return base, tops


def sprinkles(m, tops, n=8, seed=9):
    rnd = random.Random(seed)
    for i in range(n):
        k = rnd.randrange(0, 6)
        c, d = tops[k]
        ang = rnd.uniform(-2.3, 2.3) - math.pi / 2       # mostly on the front half
        p = [c[0] + math.cos(ang) * d * 0.46, c[1] + rnd.uniform(-0.02, 0.08), c[2] + math.sin(ang) * d * 0.46]
        m.B((0.07, 0.2, 0.07), p, SPR[i % len(SPR)], (rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)),
            m="Neon")


def drips(m, pg):
    ly = pg.ly
    for (x, y, L, col) in ((-0.36, 2.9, 0.46, PINK), (0.34, 2.86, 0.36, CREAM)):
        decal(m, "E", (0.18, 0.1, L), pg.H_C, pg.H_R, fdir(pg.H_C, pg.H_R, x, y + ly), col, sink=-0.02)
        decal(m, "E", (0.24, 0.14, 0.24), pg.H_C, pg.H_R, fdir(pg.H_C, pg.H_R, x, y + ly - L * 0.46), col,
              sink=-0.03)


def snowflake(m, c, r, d, size, color, gem=None):
    for ang in (0, 60, 120):
        decal(m, "B", (size, 0.06, size * 0.14), c, r, d, color, spin=ang, sink=-0.03, m="Neon")
    decal(m, "E", (size * 0.3, 0.1, size * 0.3), c, r, d, gem or WHITE, sink=-0.05, m="Neon")


# ------------------------------------------------------------------ Mega pieces
def ice_floe(m):
    m.E((5.0, 0.8, 5.9), (0, 0.4, 0.3), FLOE, m="Ice")                           # floe
    m.E((2.6, 0.62, 2.3), (1.35, 0.31, 2.05), FLOE2, (0, 25, 0), m="Ice")          # irregular lobe
    m.E((4.7, 0.34, 5.6), (0, 0.7, 0.3), "#f7fcff", m="Sand")                      # snow blanket
    m.E((2.3, 0.28, 2.0), (1.3, 0.56, 2.05), "#f7fcff", (0, 25, 0), m="Sand")
    m.E((5.2, 0.1, 6.1), (0, 0.14, 0.3), "#56b8ec", m="Glass", tr=0.3)           # water ring
    for (x, z, s, yaw) in ((-1.85, 1.5, 0.66, 20), (1.75, 2.25, 0.58, -30)):
        m.B((s, s * 0.95, s), (x, 0.86, z), ICE2, (14, yaw, 10), m="Ice")         # ice chunks
        m.B((s * 0.5, s * 0.5, s * 0.5), (x + 0.3 * (1 if x < 0 else -1), 0.8, z - 0.38), FROST, (30, yaw + 20, 20),
            m="Ice")


def crystal_crown(m, pg, base):
    ly = pg.ly
    a = pg.horn_dir
    for sd in (-1, 1):  # shards round the base of the horn
        star_shard(m, [base[0] + sd * 0.42, base[1] - 0.08, base[2] + 0.12], (sd * 0.6, 0.78, -0.15), 0.85, 0.36,
                   CRYS, m="Glass", tr=0.1)
    # crown of crystals growing on the head behind the horn
    for (dx, dz, h, tilt) in ((-0.95, 0.1, 0.8, -0.5), (0.95, 0.1, 0.8, 0.5), (-0.45, 0.45, 1.05, -0.25),
                              (0.45, 0.45, 1.05, 0.25), (0, 0.6, 1.25, 0)):
        p, n = surf(pg.H_C, pg.H_R, (dx, 1.0, dz))
        dv = (tilt, 1, 0.12)
        shard(m, [p[i] - n[i] * 0.08 for i in range(3)], dv, h, 0.5, PINKGLOW if h > 1.1 else CRYS, face=(0, 0, -1),
              m="Neon" if h > 1.1 else "Glass", tr=0.0 if h > 1.1 else 0.1)
    p, n = surf(pg.H_C, pg.H_R, (0, 1.0, 0.25))
    m.E(0.32, [p[i] + n[i] * 0.05 for i in range(3)], PINKGLOW, m="Neon")                     # crown gem
    # ridge of crystals down the back
    for k, (z, h) in enumerate(((0.6, 0.95), (1.35, 0.8), (2.05, 0.62))):
        p, n = surf(pg.B_C, pg.B_R, (0, 1, z - pg.B_C[2]))
        dv = _norm([n[0], n[1] + 0.5, n[2] + 0.35])
        shard(m, [p[i] - n[i] * 0.1 for i in range(3)], dv, h, 0.55, CRYS if k % 2 else CRYS2, face=(1, 0, 0),
              m="Glass", tr=0.1)
        shard(m, [p[i] - n[i] * 0.1 for i in range(3)], dv, h * 0.6, 0.3, GLOW, face=(1, 0, 0), th=0.14, m="Neon")


def crystal_armour(m, pg, fl, fp):
    for c, along, n in fl:   # crystal fluke sheaths with glowing edges
        plate(m, [c[i] + n[i] * 0.06 for i in range(3)], along, n, (1.55, 0.2, 0.86), CRYS2, m="Glass", tr=0.3)
        e = [c[i] + along[i] * 0.05 - _cross(along, n)[i] * 0.0 for i in range(3)]
        plate(m, [e[i] + n[i] * 0.14 for i in range(3)], along, n, (1.3, 0.06, 0.12), GLOW, m="Neon")
    for c, along in fp:      # flipper armour
        plate(m, [c[0], c[1] + 0.1, c[2]], along, (0, 1, 0), (1.3, 0.22, 0.7), CRYS2, m="Glass", tr=0.3)
        plate(m, [c[0], c[1] + 0.22, c[2] - 0.02], along, (0, 1, 0), (1.1, 0.06, 0.1), GLOW, m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    if mega:
        pg = Pose(0.62, MEGA_SKIN, MEGA_SKIN2)
        ice_floe(m)
    else:
        pg = Pose(0.0, SKIN, SKIN2)
    fl, fp = body(m, pg, mega)
    face(m, pg, mega)
    base, tops = swirl_horn(m, pg, mega)
    if not mega:
        spots(m, pg, 12)
        sprinkles(m, tops)
        drips(m, pg)
        # chocolate wafer stick poking out of the swirl
        c0, d0 = tops[1]
        m.seg([c0[0] + 0.25, c0[1], c0[2] + 0.1], [c0[0] + 0.62, c0[1] + 0.55, c0[2] + 0.25], 0.15, CHOC)
        snowflake(m, pg.H_C, pg.H_R, (0.82, 0.55, -0.35), 0.46, GLOW)
        m.fx.append("sparkle")
        return m
    spots(m, pg, 11, glow_every=2)
    sprinkles(m, tops, n=6, seed=3)      # frozen glitter
    crystal_crown(m, pg, base)
    crystal_armour(m, pg, fl, fp)
    snowflake(m, pg.H_C, pg.H_R, (0.82, 0.55, -0.35), 0.5, GLOW, gem=WHITE)
    m.fx.append("sparkle")
    return m
