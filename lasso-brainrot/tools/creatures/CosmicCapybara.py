"""CosmicCapybara - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chill, half-lidded deep-space capybara - indigo fur full of twinkling stars and
nebula clouds, a blunt muzzle with buck teeth and whiskers, an orange balanced on its head,
a golden costume halo on a springy wire and a Saturn ring (with its own little moon) around
its belly.
Mega: Galaxy Capybara - purple galaxy fur swirling with brighter nebulae and stars, loafing on
top of its own banded mini planet (all four paws hugging it, a tiny pink "claimed!" flag planted
in it) that floats on a puffy stardust cloud, with a beaded orbit carrying three moons; the
orange now glows like a little sun and the halo grew bigger.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "CosmicCapybara"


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
    """Direction from the ellipsoid centre to its front (-Z) surface point at (x, y)."""
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def basis(n):
    n = _norm(n)
    ref = [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]
    u = _norm(_cross(n, ref))
    v = _cross(n, u)
    return u, v


def ring_pt(c, n, rad, a):
    u, v = basis(n)
    return [c[i] + rad * (math.cos(a) * u[i] + math.sin(a) * v[i]) for i in range(3)]


def bead_ring(md, c, n, rad, k, d, color, **kw):
    """Closed ring of k overlapping stretched ellipsoids (a glowing hoop) around normal n."""
    pts = [ring_pt(c, n, rad, i * math.tau / k) for i in range(k)]
    for i in range(k):
        md.seg(pts[i], pts[(i + 1) % k], d, color, kind="E", **kw)


def disc(md, c, n, d, color, th=0.05, **kw):
    md.add("C", (th, d, d), list(c), color, euler(n, basis(n)[0]), **kw)


def twinkle(m, pos, s, color, n=(0, 0, -1)):
    """Four-point twinkle star: two thin crossed ellipsoids lying on a surface."""
    u, v = basis(n)
    m.add("E", (s, s * 0.2, 0.06), list(pos), color, euler(u, v), m="Neon")
    m.add("E", (s * 0.2, s, 0.06), list(pos), color, euler(u, v), m="Neon")


# ------------------------------------------------------------------ palette
FUR, FUR2, FURD = "#3a40a6", "#5862cc", "#2c3184"
TOE, NOSE, NOST = "#8a93f0", "#1b1e4d", "#090a20"
STAR = "#e3f8ff"
NEB = ("#c86bff", "#ff6bd5", "#5ad1ff")
ORANGE, ORANGE2, LEAF = "#ff9a1f", "#e8780c", "#4fbf4a"
HALO, WIRE = "#ffc629", "#e0b84a"
INNER = "#8b7bff"
MEGA_FUR, MEGA_FUR2 = "#4630a6", "#6a56d0"
PLANET, PLANET_D, PLANET_L = "#3fc7c0", "#1f97a1", "#b8fff0"


# ------------------------------------------------------------------ capybara parts
class Capy:
    """All body measurements of one pose, so stage 1 (standing) and Mega (loafing) share the face code."""

    def __init__(self, base_y, base_z, fur, fur2):
        self.fur, self.fur2 = fur, fur2
        y, z = base_y, base_z
        self.B_C, self.B_R = (0, y + 2.05, z + 0.55), (3.1, 2.7, 4.0)
        self.H_C, self.H_R = (0, y + 3.05, z - 1.75), (2.6, 2.3, 2.5)
        self.M_C, self.M_R = (0, y + 2.72, z - 2.85), (2.2, 1.55, 1.6)
        self.y, self.z = y, z


def head(m, c):
    y, z = c.y, c.z
    m.E(c.H_R, c.H_C, c.fur, paint=True)
    m.E(c.M_R, c.M_C, c.fur2, paint=True)
    # big blunt capybara nose with nostrils and a shine
    m.E((1.15, 0.5, 0.55), (0, y + 3.15, z - 3.43), NOSE)
    m.sym(lambda sd: m.E((0.17, 0.2, 0.1), (sd * 0.27, y + 3.1, z - 3.67), NOST))
    m.E((0.34, 0.09, 0.14), (-0.2, y + 3.37, z - 3.52), WHITE, (0, 0, 8), tr=0.35)
    # philtrum + soft "w" mouth + buck teeth
    m.B((0.05, 0.3, 0.05), (0, y + 2.75, z - 3.64), NOSE)
    for sd in (-1, 1):
        m.seg((0, y + 2.6, z - 3.64), (sd * 0.3, y + 2.66, z - 3.6), 0.07, NOSE, kind="E")
    m.sym(lambda sd: m.B((0.14, 0.18, 0.06), (sd * 0.075, y + 2.49, z - 3.6), WHITE))
    # whiskers
    for sd in (-1, 1):
        for k, dy in enumerate((0.0, -0.16)):
            p0 = (sd * 0.8, y + 2.58 + dy, z - 3.28)
            p1 = (sd * 1.38, y + 2.62 + dy * 2.0, z - 3.32)
            m.seg(p0, p1, 0.035, "#9fb0ff")
    # chill half-lidded eyes
    for sd in (-1, 1):
        x, ey = sd * 0.7, y + 3.48
        ez = Model.front(c.H_C, c.H_R, x, ey) - 0.06
        m.eye(x, ey, ez, 0.76, iris="#8ff0ff", look=(0, -0.1), lid=c.fur, blink=c.fur)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.46, 0.38), c.M_C, c.M_R, fdir(c.M_C, c.M_R, sd * 0.86, y + 2.86), BLUSH, tr=0.25)
    # round ears with lavender insides
    for sd in (-1, 1):
        ex, ey, ez = sd * 0.95, y + 3.92, z - 1.35
        m.E((0.56, 0.5, 0.34), (ex, ey, ez), c.fur, paint=True)
        m.E((0.32, 0.3, 0.12), (ex, ey - 0.02, ez - 0.13), INNER)
    # star freckles on the muzzle cheeks
    for sd in (-1, 1):
        for fx, fy, fs in ((0.62, 2.98, 0.11), (0.78, 2.84, 0.08)):
            decal(m, "E", (fs, 0.06, fs), c.M_C, c.M_R, fdir(c.M_C, c.M_R, sd * fx, y + fy), STAR, sink=-0.02, m="Neon")


def orange(m, x, y, z, s=1.0, glow=False):
    """Orange balanced on the head; (x, y, z) = the touching point on top of the head."""
    oc = (x, y + 0.42 * s, z)
    m.E((0.98 * s, 0.86 * s, 0.98 * s), oc, ORANGE)
    if glow:  # Mega: the orange glows like a tiny sun
        m.E((1.22 * s, 1.1 * s, 1.22 * s), oc, "#ffb347", m="Neon", tr=0.72)
    m.E((0.22 * s, 0.08 * s, 0.22 * s), (x, oc[1] + 0.42 * s, z), ORANGE2)
    m.C(0.16 * s, 0.07 * s, (x, oc[1] + 0.48 * s, z), "#6b4a2a", axis="y")
    m.E((0.46 * s, 0.06 * s, 0.22 * s), (x + 0.22 * s, oc[1] + 0.5 * s, z - 0.03 * s), LEAF, (0, 20, 22))
    m.E((0.34 * s, 0.06 * s, 0.18 * s), (x - 0.15 * s, oc[1] + 0.49 * s, z + 0.08 * s), "#3a9a40", (0, -40, -18))
    m.E((0.26 * s, 0.16 * s, 0.1 * s), (x - 0.22 * s, oc[1] + 0.2 * s, z - 0.38 * s), WHITE, (0, 0, 30), tr=0.45)


def halo(m, x, y, z, rad, hook, k=10):
    """Glowing halo centred at (x, y, z) on a springy golden wire coming up from the back of the head at hook."""
    c = (x, y, z)
    bead_ring(m, c, (0, 1, 0.3), rad, k, 0.13, HALO, m="Neon")
    back = max((ring_pt(c, (0, 1, 0.3), rad, i * math.tau / k) for i in range(k)), key=lambda p: p[2])
    mid = (x, (hook[1] + back[1]) / 2 + 0.05, (hook[2] + back[2]) / 2 + 0.22)
    m.seg(hook, mid, 0.07, WIRE, m="Metal")
    m.seg(mid, back, 0.07, WIRE, m="Metal")


def stars_on(m, c, r, n, seed, ymin=0.05, zmax=9.0, size=(0.1, 0.2), color=STAR):
    rnd = random.Random(seed)
    out = 0
    while out < n:
        d = (rnd.uniform(-1, 1), rnd.uniform(ymin, 1), rnd.uniform(-1, 1))
        p, nn = surf(c, r, d)
        if p[2] > zmax:
            continue
        m.E(rnd.uniform(*size), p, color, m="Neon")
        out += 1


# ------------------------------------------------------------------ stage 1
def build_stage1(m):
    c = Capy(0.0, 0.0, FUR, FUR2)
    m.E(c.B_R, c.B_C, FUR, paint=True)
    m.E((2.0, 1.6, 1.0), (0, 1.75, -1.22), FUR2, paint=True)   # chest bib
    head(m, c)
    orange(m, 0, 4.14, -1.75)
    halo(m, 0, 5.4, -1.78, 0.56, (0, 3.9, -0.95))

    # stubby legs (front ones with toes)
    for x in (-0.95, 0.95):
        for zl in (-0.75, 1.65):
            m.E((0.95, 1.2, 1.0), (x, 0.78, zl), FUR, paint=True)
            m.E((0.86, 0.42, 1.06), (x, 0.21, zl - 0.14), FUR2, paint=True)
            if zl < 0:
                m.toes(x, 0.14, zl - 0.66, 0.46, TOE, n=3, d=0.26)

    # star speckles, twinkles and nebula clouds on the back and head
    stars_on(m, c.B_C, c.B_R, 15, seed=12, ymin=0.15, size=(0.1, 0.2))
    stars_on(m, c.H_C, c.H_R, 3, seed=5, ymin=0.45, zmax=-1.2, size=(0.09, 0.14))
    for d, s in (((0.55, 1.0, 0.35), 0.62), ((-0.7, 0.75, 1.1), 0.5)):
        p, n = surf(c.B_C, c.B_R, d)
        twinkle(m, p, s, STAR, n)
    for d, size, col, tr in (((0.35, 1.0, 0.2), (1.8, 0.1, 0.9), NEB[0], 0.55),
                             ((-0.45, 1.0, 0.9), (1.4, 0.1, 0.7), NEB[1], 0.6),
                             ((0.95, 0.35, 0.15), (0.8, 0.1, 0.45), NEB[2], 0.6)):
        decal(m, "E", size, c.B_C, c.B_R, d, col, spin=30, m="Neon", tr=tr)

    # Saturn ring around the belly + its little moon riding on it
    rc, rn = (0, 2.15, 0.45), _norm((0.22, 1, -0.32))
    disc(m, rc, rn, 5.7, "#9ef0ff", m="Neon", tr=0.7)
    disc(m, rc, rn, 4.9, NEB[0], th=0.06, m="Neon", tr=0.6)
    disc(m, rc, rn, 4.25, NEB[1], th=0.07, m="Neon", tr=0.6)
    mp = ring_pt(rc, rn, 2.45, math.radians(-40))
    mc = [mp[i] + rn[i] * 0.26 for i in range(3)]
    m.E(0.6, mc, "#c3c8de")
    decal(m, "C", (0.06, 0.2, 0.2), mc, (0.6, 0.6, 0.6), (-0.6, 0.5, -0.6), "#8f95b0")
    decal(m, "C", (0.06, 0.13, 0.13), mc, (0.6, 0.6, 0.6), (0.1, 0.9, -0.5), "#8f95b0")
    m.fx.append("sparkle")


# ------------------------------------------------------------------ Mega
def build_mega(m):
    # puffy stardust cloud the planet floats on
    for (x, y, z, w, h, d) in ((0, 0.4, 0.4, 2.3, 0.8, 2.0), (-1.05, 0.38, 0.1, 1.2, 0.76, 1.1),
                               (1.0, 0.4, 0.75, 1.2, 0.8, 1.1), (0.25, 0.32, -0.62, 1.0, 0.64, 0.9),
                               (-0.35, 0.34, 1.42, 1.0, 0.68, 0.9)):
        m.E((w, h, d), (x, y, z), "#d9c6ff", m="Neon", tr=0.3)
    for (x, z) in ((-1.35, -0.2), (1.3, 1.25), (0.5, -0.95)):
        m.E(0.16, (x, 0.5, z), STAR, m="Neon")
    # banded mini planet with craters, a ring and a tiny "claimed!" flag
    P_C, P_D = (0, 1.95, 0.4), 3.3
    P_R = (P_D, P_D, P_D)
    m.E(P_R, P_C, PLANET)
    m.stripes(P_C, P_R, (1.32, 2.5), PLANET_D, thickness=0.5, paint=False)
    m.stripes(P_C, P_R, (1.92,), PLANET_L, thickness=0.3, paint=False)
    for d, sz in (((-0.6, -0.12, -0.8), 0.55), ((0.72, 0.28, -0.62), 0.4), ((0.25, -0.5, -0.85), 0.3)):
        decal(m, "C", (0.08, sz, sz), P_C, P_R, d, PLANET_D)
    pn = _norm((-0.3, 1, -0.12))
    disc(m, P_C, pn, 5.3, "#ff8fd8", m="Neon", tr=0.55)
    disc(m, P_C, pn, 4.5, "#9ef0ff", th=0.06, m="Neon", tr=0.5)
    fp, fn = surf(P_C, P_R, (-0.95, 0.42, 0.25))
    ftop = [fp[i] + fn[i] * 0.85 + (0, 0.35, 0)[i] for i in range(3)]
    m.seg(fp, ftop, 0.07, "#e8e8f0", m="Metal")
    m.B((0.05, 0.36, 0.5), (ftop[0], ftop[1] - 0.18, ftop[2] - 0.25), "#ff5fa8", (0, 0, 0))

    # beaded orbit with three moons (crosses the planet's ring)
    on = _norm((0.5, 1, 0.35))
    bead_ring(m, P_C, on, 2.42, 14, 0.09, "#fff1a8", m="Neon", tr=0.15)
    for a, d, col, crater in ((200, 0.56, "#c3c8de", "#8f95b0"), (330, 0.46, "#ff9bd2", "#e06aa9"),
                              (95, 0.42, "#8ff0ff", "#4fc3dc")):
        p = ring_pt(P_C, on, 2.42, math.radians(a))
        m.E(d, p, col)
        decal(m, "C", (0.06, d * 0.36, d * 0.36), p, (d, d, d), (-0.5, 0.6, -0.6), crater)

    # the capybara loafing on top of the planet, all four paws hugging it
    by, bz = 2.12, 0.55
    c = Capy(by, bz, MEGA_FUR, MEGA_FUR2)
    c.B_R = (2.95, 2.3, 3.7)
    c.B_C = (0, by + 2.03, bz + 0.55)
    m.E(c.B_R, c.B_C, MEGA_FUR, paint=True)
    head(m, c)
    orange(m, 0, by + 4.14, bz - 1.75, glow=True)
    halo(m, 0, by + 5.45, bz - 1.78, 0.72, (0, by + 3.9, bz - 0.95), k=12)

    rp = P_D / 2
    for sd in (-1, 1):
        for front, sh, dn0 in ((True, (sd * 0.82, by + 1.7, bz - 0.95), (sd * 0.5, 0.42, -0.76)),
                               (False, (sd * 0.98, by + 1.55, bz + 1.45), (sd * 0.55, 0.42, 0.72))):
            dn = _norm(dn0)
            pad = [P_C[i] + dn[i] * (rp + 0.1) for i in range(3)]
            m.seg(sh, pad, 0.64 if front else 0.72, MEGA_FUR, kind="E", paint=True)
            m.add("E", (0.7, 0.32, 0.84), pad, MEGA_FUR2, euler((1, 0, 0), dn), paint=True)
            if front:
                fwd = _norm(_cross((1, 0, 0), dn))
                for k in (-1, 0, 1):
                    tp = [pad[i] + fwd[i] * 0.4 for i in range(3)]
                    tp[0] += k * 0.2
                    m.add("E", (0.22, 0.18, 0.22), tp, TOE, euler((1, 0, 0), dn))

    # galaxy fur: nebula swirls, lots of stars, a twinkle on the forehead
    for d, size, col, tr in (((0.3, 1.0, 0.1), (2.0, 0.1, 1.0), NEB[0], 0.45),
                             ((-0.5, 1.0, 0.8), (1.6, 0.1, 0.8), NEB[1], 0.5),
                             ((0.9, 0.45, 0.2), (1.2, 0.1, 0.6), NEB[0], 0.55),
                             ((-0.85, 0.35, -0.1), (1.2, 0.1, 0.6), NEB[1], 0.55),
                             ((0.3, 1.0, 0.95), (1.0, 0.1, 0.55), "#ffd36b", 0.55)):
        decal(m, "E", size, c.B_C, c.B_R, d, col, spin=35, m="Neon", tr=tr)
    stars_on(m, c.B_C, c.B_R, 14, seed=31, ymin=0.1, size=(0.1, 0.22))
    stars_on(m, c.H_C, c.H_R, 4, seed=8, ymin=0.45, zmax=bz - 1.2, size=(0.09, 0.15))
    p, n = surf(c.H_C, c.H_R, (0, 0.62, -1.0))
    twinkle(m, p, 0.5, "#fff3a8", n)
    for d, s in (((0.6, 1.0, 0.4), 0.7), ((-0.75, 0.8, 1.2), 0.55)):
        p, n = surf(c.B_C, c.B_R, d)
        twinkle(m, p, s, STAR, n)

    m.fx.append("sparkle")


def build(stage=1):
    m = Model()
    if stage == 2:
        build_mega(m)
    else:
        build_stage1(m)
    return m
