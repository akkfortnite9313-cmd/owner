"""Popsiclezilla - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chibi kaiju made of a melting rainbow popsicle: a rounded popsicle-bar body in stacked rainbow
layers (purple, blue, green, yellow, orange, cherry-red rounded top), big glossy eyes with grumpy-cute brows,
a roaring orange snout with fangs, a yellow jaw and tongue, tiny T-rex arms with ice claws, chunky purple legs,
a dorsal row of icy crystal spikes, colourful drips running over every layer edge, a rainbow melt puddle and a
wooden popsicle stick for a tail.
Mega: Frozen King Popsiclezilla - a crown of glowing ice crystals, a glowing rainbow core behind an ice chest
plate with frost cracks, ice armour (pauldrons, gauntlets, knee guards), bigger back spikes with glowing cores,
icicles hanging from the jaw and arms, and the stick tail frozen in ice shards.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Popsiclezilla"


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


def tri(m, base_c, apex, ux, half_w, th, color, mat="SmoothPlastic", tr=0.0):
    """Flat isosceles triangle from 2 wedges: base edge centred at base_c along unit vector ux, apex at apex."""
    ya = _norm([apex[i] - base_c[i] for i in range(3)])
    L = math.sqrt(sum((apex[i] - base_c[i]) ** 2 for i in range(3)))
    mid = [(apex[i] + base_c[i]) / 2 for i in range(3)]
    for sd in (-1, 1):
        za = [-sd * v for v in ux]
        xa = _cross(ya, za)
        c = [mid[i] + sd * ux[i] * half_w / 2 for i in range(3)]
        m.add("W", (th, L, half_w), c, color, euler(xa, ya), m=mat, tr=tr)


# ------------------------------------------------------------------ palette + body frame
PURPLE, BLUE, GREEN, YELLOW, ORANGE, RED = "#a46bff", "#4da3ff", "#43d97f", "#ffe04a", "#ff9a3c", "#ff4f6a"
LAYERS = (PURPLE, BLUE, GREEN, YELLOW, ORANGE)
ICE, ICE2, CORE = "#d2f5ff", "#a6e6ff", "#7dfcff"
WOOD, WOOD2 = "#e3b981", "#c79a5e"
CLAW = "#eefbff"

Y0, LH = 1.0, 0.68                       # bar bottom, layer height
W0, D0, TAPER = 3.6, 2.7, 0.08           # bottom layer width/depth, shrink per layer
Y_TOP = Y0 + LH * len(LAYERS)            # 4.4: where the rounded cherry top starts
W_T, D_T = W0 - TAPER * len(LAYERS), D0 - TAPER * len(LAYERS) * 0.75


def lay_wd(i):
    return W0 - TAPER * i, D0 - TAPER * i * 0.75


def layer_y(i):
    return Y0 + LH * i


def front_z(i):
    """z of the flat front face of layer i."""
    return -lay_wd(i)[1] / 2


def popsicle_body(m):
    for i, col in enumerate(LAYERS):
        w, d = lay_wd(i)
        yc = layer_y(i) + LH / 2
        m.B((w - d, LH, d), (0, yc, 0), col, paint=True)
        m.sym(lambda sd: m.C(LH, d, (sd * (w - d) / 2, yc, 0), col, axis="y", paint=True))
    # rounded cherry top: two spheres + a cylinder = a capsule end matching the stadium section
    m.sym(lambda sd: m.E(D_T, (sd * (W_T - D_T) / 2, Y_TOP, 0), RED, paint=True))
    m.C(W_T - D_T, D_T, (0, Y_TOP, 0), RED, axis="x", paint=True)
    # wet glossy shine on the rounded top
    c = ((W_T - D_T) / 2, Y_TOP, 0)
    n = _norm((0.55, 0.62, -0.56))
    m.add("E", (0.75, 0.05, 0.24), [c[i] + n[i] * (D_T / 2 - 0.01) for i in range(3)], WHITE,
          euler(_norm(_cross((0, 1, 0), n)), n), m="Neon", tr=0.35)


def cap_front(x, y):
    """z of the front of the rounded top at (x, y) (y >= Y_TOP)."""
    cx = max(-(W_T - D_T) / 2, min((W_T - D_T) / 2, x))
    r2 = (D_T / 2) ** 2 - (x - cx) ** 2 - (y - Y_TOP) ** 2
    return -math.sqrt(max(0.0, r2))


def drips(m, mega=False):
    """Melting drips: the colour of a layer running down over the edge onto the layer below."""
    spots_ = ((1, 0.95), (2, -0.75), (3, 0.55), (4, -0.4), (5, 0.9), (5, -1.0))
    if mega:
        spots_ = spots_[:3] + spots_[4:5]
    for (i, x) in spots_:
        col = LAYERS[i] if i < len(LAYERS) else RED
        yb = layer_y(i)
        z = front_z(i - 1) - 0.03
        L = 0.62 if i % 2 else 0.5
        m.E((0.34, L, 0.16), (x, yb - L * 0.3, z), col, paint=True)
        m.E((0.3, 0.32, 0.22), (x, yb - L * 0.72, z - 0.03), col, paint=True)
    # drips on the back, and juice running down onto the stick
    for (i, x) in (((2, 0.7), (4, -0.6)) if not mega else ()):
        col = LAYERS[i]
        z = -front_z(i - 1) + 0.03
        m.E((0.34, 0.55, 0.16), (x, layer_y(i) - 0.16, z), col, paint=True)
        m.E((0.3, 0.3, 0.22), (x, layer_y(i) - 0.4, z + 0.03), col, paint=True)
    if not mega:
        m.E((0.3, 0.12, 0.6), (0.08, 1.33, 1.42), PURPLE, (-27, 0, 0), paint=True)
        m.E(0.22, (0.1, 1.2, 1.72), PURPLE, paint=True)
    # side drips running down the rounded sides
    for (i, sd) in (((3, 1), (2, -1), (5, -1)) if not mega else ((3, 1),)):
        col = LAYERS[i] if i < len(LAYERS) else RED
        w, d = lay_wd(i - 1)
        x = sd * ((w - d) / 2 + d / 2 * 0.93)
        z = -d / 2 * 0.35
        m.E((0.16, 0.5, 0.26), (x, layer_y(i) - 0.16, z), col, paint=True)


def puddle(m, mega=False):
    if mega:   # frozen solid: an ice puddle
        m.E((4.7, 0.12, 4.0), (0, 0.05, -0.15), ICE, m="Ice", tr=0.2)
        return
    m.E((4.6, 0.1, 3.9), (0, 0.04, -0.15), "#ff8fc8", tr=0.3)
    m.E((2.3, 0.12, 1.7), (1.25, 0.05, -1.05), "#6fc1ff", tr=0.3)
    m.E((1.9, 0.12, 1.5), (-1.35, 0.055, -1.0), "#ffe36a", tr=0.3)


def face(m, mega=False):
    ey = 4.72
    for sd in (-1, 1):
        x = sd * 0.64
        m.eye(x, ey, cap_front(x, ey) + 0.14, 1.06, iris="#2b6fd6" if not mega else "#13b8d9", look=(-0.15, -0.1),
              blink=RED)
        # grumpy-cute brows on the rounded top (lying on the surface, inner ends lower)
        bx, by = sd * 0.6, 5.3
        c = (sd * (W_T - D_T) / 2, Y_TOP, 0)
        p = (bx, by, cap_front(bx, by))
        n = _norm([p[i] - c[i] for i in range(3)])
        t = _norm(_cross((0, 1, 0), n))
        a = math.radians(-sd * 18)
        up = _cross(n, t)
        xa = [t[i] * math.cos(a) + up[i] * math.sin(a) for i in range(3)]
        m.add("E", (0.62, 0.2, 0.2), [p[i] + n[i] * 0.02 for i in range(3)], "#5a1022", euler(xa, n))
    # roaring snout with a wide open mouth, fangs and a little yellow chin
    zf = front_z(4)
    sc, sr = (0, 4.02, zf - 0.3), (1.8, 1.1, 1.3)
    m.E(sr, sc, "#ff6b62", paint=True)
    mz = Model.front(sc, sr, 0, 3.62)
    m.E((1.25, 0.5, 0.42), (0, 3.62, mz + 0.12), MOUTH)
    m.E((0.7, 0.2, 0.3), (0, 3.5, mz + 0.0), TONGUE)
    for sd in (-1, 1):
        x = sd * 0.42
        m.E((0.17, 0.32, 0.16), (x, 3.66, Model.front(sc, sr, x, 3.72) - 0.02), WHITE, (0, 0, sd * 8))   # fangs
        x = sd * 0.16
        m.E((0.15, 0.2, 0.13), (x, 3.75, Model.front(sc, sr, x, 3.78) - 0.0), WHITE)
        m.E((0.15, 0.2, 0.13), (sd * 0.3, 3.45, mz + 0.06), WHITE)                                        # lower teeth
        x = sd * 0.32
        m.E((0.22, 0.14, 0.14), (x, 4.32, Model.front(sc, sr, x, 4.32) + 0.03), "#b3471a", (-30, 0, 0))  # nostrils
    for sd in (-1, 1):
        m.add("C", (0.06, 0.5, 0.5), (sd * 1.22, 4.38, cap_front(sd * 1.22, 4.4) - 0.02), BLUSH,
              euler(_norm((sd * 0.45, 0, -1)), (0, 1, 0)), tr=0.15)


def arms(m, mega=False):
    for sd in (-1, 1):
        p0, p1 = (sd * 1.45, 3.12, -0.55), (sd * 1.88, 2.7, -1.28)
        m.seg(p0, p1, 0.56, GREEN, kind="E", paint=True)
        hand = (sd * 1.95, 2.62, -1.42)
        m.E((0.52, 0.46, 0.46), hand, GREEN, paint=True)
        for t in (-1, 0, 1):
            m.seg((hand[0] + t * 0.13, hand[1] - 0.05, hand[2] - 0.12),
                  (hand[0] + t * 0.18, hand[1] - 0.28, hand[2] - 0.38), 0.13, CLAW, kind="E")


def legs(m, mega=False):
    for sd in (-1, 1):
        x = sd * 1.05
        m.E((1.35, 1.5, 1.6), (x, 0.72, 0.05), PURPLE, paint=True)
        m.E((1.32, 0.55, 1.85), (x, 0.27, -0.28), "#8c55e8", paint=True)
        for t in (-1, 0, 1):
            m.seg((x + t * 0.38, 0.25, -1.0), (x + t * 0.46, 0.18, -1.38), 0.24, CLAW, kind="E")


def stick_tail(m, mega=False):
    a, b = (0, 1.6, 0.8), (0, 0.24, 3.55)
    d = _norm([b[i] - a[i] for i in range(3)])
    L = math.sqrt(sum((b[i] - a[i]) ** 2 for i in range(3)))
    nrm = _cross(d, (1, 0, 0))                      # the stick's flat face normal (points up)
    c = [(a[i] + b[i]) / 2 for i in range(3)]
    m.add("B", (0.95, 0.22, L), c, WOOD, euler((1, 0, 0), nrm), m="Wood")
    m.add("C", (0.22, 0.95, 0.95), list(b), WOOD, euler(nrm, d), m="Wood")
    for x in (-0.18, 0.2):                          # wood grain
        m.add("B", (0.05, 0.04, L * 0.7), [c[0] + x, c[1] + nrm[1] * 0.11, c[2] + nrm[2] * 0.11], WOOD2,
              euler((1, 0, 0), nrm))
    return a, b, d, nrm


PLATES = (  # base centre, spine tangent (base edge direction), outward direction, height, base width
    ((0, Y_TOP + 1.12, -0.15), (0, 0, 1), (0, 1, 0.12), 1.0, 0.95),
    ((0, Y_TOP + 0.8, 0.82), (0, -0.6, 0.8), (0, 0.72, 0.7), 1.2, 1.05),
    ((0, 4.0, D0 / 2 - 0.22), (0, -1, 0.08), (0, 0.35, 0.94), 1.1, 1.0),
    ((0, 3.0, D0 / 2 - 0.12), (0, -1, 0.05), (0, 0.3, 0.95), 0.95, 0.9),
    ((0, 2.0, D0 / 2 - 0.08), (0, -1, 0.03), (0, 0.22, 0.97), 0.75, 0.78),
)


def back_spikes(m, mega=False):
    """Godzilla-style dorsal plates of ice: flat crystal triangles along the spine (Mega: bigger, glowing cores)."""
    k = 1.3 if mega else 1.0
    for i, (b, ux, out, h, w) in enumerate(PLATES):
        ux, out = _norm(ux), _norm(out)
        apex = [b[j] + out[j] * h * k for j in range(3)]
        tri(m, b, apex, ux, w * k / 2, 0.3, ICE if i % 2 == 0 else ICE2, mat="Ice")
        if mega:
            m.add("E", (0.34, h * k * 0.62, w * k * 0.32), [b[j] + out[j] * h * k * 0.3 for j in range(3)], CORE,
                  euler(_cross(out, ux), out), m="Neon")


def ice_cubes(m):
    """Two little ice cubes melting in the rainbow puddle."""
    m.B((0.42, 0.36, 0.42), (1.75, 0.16, -1.55), ICE, (0, 25, 8), m="Ice", tr=0.15)
    m.B((0.32, 0.28, 0.32), (-1.95, 0.13, -1.1), ICE, (0, -35, -6), m="Ice", tr=0.15)


# ------------------------------------------------------------------ Mega pieces
def ice_crown(m):
    """Crown of flat ice-crystal points around the rounded top, with glowing cores."""
    by = Y_TOP + 0.78
    m.C(0.26, 2.05, (0, by - 0.05, 0.0), "#e8fbff", axis="y", m="Ice")
    for k in range(5):
        a = math.radians(-90 + (k - 2) * 40)
        r = 0.98
        b = (math.cos(a) * r, by, math.sin(a) * r * 0.85)
        h = 1.25 - abs(k - 2) * 0.22
        out = (math.cos(a) * 0.35, 1, math.sin(a) * 0.3)
        apex = [b[i] + _norm(out)[i] * h for i in range(3)]
        ux = (-math.sin(a), 0, math.cos(a))
        tri(m, b, apex, ux, 0.32, 0.22, ICE if k % 2 else ICE2, mat="Ice")
        if k % 2 == 0:
            m.E((0.16, h * 0.45, 0.16), [b[i] + _norm(out)[i] * h * 0.32 for i in range(3)], CORE,
                euler((1, 0, 0), out), m="Neon")


def ice_armour(m):
    # chest plate of ice over a glowing rainbow core, with frost cracks
    zf = front_z(2)
    m.E((1.0, 1.0, 0.7), (0, 2.5, zf + 0.02), "#ffffff", m="Neon")
    m.E((0.75, 0.75, 0.6), (0, 2.5, zf - 0.12), "#ff7ad6", m="Neon", tr=0.2)
    m.E((2.2, 1.7, 0.75), (0, 2.45, zf - 0.04), ICE, m="Ice", tr=0.5)
    for (ang, L) in ((25, 0.62), (155, 0.55), (-35, 0.5), (-145, 0.55)):
        a = math.radians(ang)
        p = (math.cos(a) * (0.5 + L / 2), 2.45 + math.sin(a) * (0.42 + L / 2) * 0.6, zf - 0.4)
        m.B((L, 0.06, 0.05), p, CORE, (0, 0, ang * 0.6), m="Neon")
    for sd in (-1, 1):
        # faceted ice-block pauldron with a crystal on top
        m.B((1.0, 0.75, 1.45), (sd * 1.62, 3.6, -0.1), ICE, (0, sd * 8, -sd * 28), m="Ice", tr=0.1)
        m.B((0.42, 0.95, 0.42), (sd * 1.9, 4.1, -0.1), ICE2, (0, 45, -sd * 22), m="Ice")
        # gauntlet, knee guard, icicle under the arm
        m.C(0.42, 0.66, (sd * 1.83, 2.74, -1.22), ICE, r=euler((sd * 0.43, -0.42, -0.73), (0, 0, 1)), m="Ice", tr=0.1)
        m.B((0.9, 0.55, 0.3), (sd * 1.05, 0.98, -0.78), ICE, (0, sd * 10, 45), m="Ice", tr=0.1)
        m.seg((sd * 1.7, 2.95, -0.85), (sd * 1.75, 2.45, -0.9), 0.16, ICE2, kind="E", m="Ice")
        m.seg((sd * 1.9, 3.2, -0.55), (sd * 1.95, 2.75, -0.58), 0.14, ICE, kind="E", m="Ice")   # pauldron icicle
    # frost cracks glowing on the cherry top
    for sd in (-1, 1):
        p = (sd * 1.1, 4.55, cap_front(sd * 1.1, 4.55) + 0.0)
        m.add("B", (0.45, 0.05, 0.05), p, CORE, euler(_norm((sd * 0.3, 1, 0.2)), _norm((sd, 0, -1))), m="Neon")


def icicles(m):
    zf = front_z(4)
    for (x, L) in ((-0.45, 0.36), (0.45, 0.4)):
        m.seg((x, 3.2, zf - 0.62), (x, 3.2 - L, zf - 0.66), 0.13, ICE, kind="E", m="Ice")


def frozen_tail(m, a, b, d, nrm):
    p = [a[i] + (b[i] - a[i]) * 0.72 + nrm[i] * 0.1 for i in range(3)]
    spike(m, p, [nrm[i] + d[i] * 0.4 for i in range(3)], 0.6, 0.45, ICE2, th=0.2, mat="Ice")


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    popsicle_body(m)
    face(m, mega)
    arms(m, mega)
    legs(m, mega)
    tail = stick_tail(m, mega)
    back_spikes(m, mega)
    drips(m, mega)
    puddle(m, mega)
    m.fx.append("sparkle")
    if not mega:
        ice_cubes(m)
        return m
    # ---------------------------------------------------------------- Mega: Frozen King Popsiclezilla
    ice_crown(m)
    ice_armour(m)
    icicles(m)
    frozen_tail(m, *tail)
    return m
