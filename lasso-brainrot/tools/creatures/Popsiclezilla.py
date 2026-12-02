"""Popsiclezilla - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chibi kaiju made of a melting rainbow popsicle: a smooth rounded popsicle bar in rainbow bands
(purple, blue, green, yellow, orange, cherry-red rounded top), big glossy eyes with grumpy-cute brows, a roaring
snout with fangs and a tongue, tiny T-rex arms with ice claws, chunky purple legs, a dorsal row of icy crystal
plates, colourful drips where each band melts over the next, a rainbow melt puddle with ice cubes and a wooden
popsicle stick for a tail.
Mega: Sundae Kaiju - the head is dipped in glossy chocolate (drips running down) with rainbow sprinkles and a
cherry on top, the crystal plates grow huge and glow in atomic rainbow colours down the spine, glowing ice claws,
a golden "winner" stick tail and a frozen ice puddle with crystal clusters.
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
CLAW, CLAW_M = "#eefbff", "#9ff3ff"
CHOC, CHOC2 = "#6e3b22", "#3b1d0e"
SPRINKLES = ("#ff4f6a", "#ffe04a", "#43d97f", "#4da3ff", "#a46bff", "#ffffff", "#ff9ad5")
ATOMIC = ("#ff2d6f", "#ff7a1a", "#ffc800", "#1fe07a", "#1aa8ff")
ATOMIC_ICE = ("#ffd1e0", "#ffdcc2", "#fff1b0", "#c8ffe0", "#c9ecff")

Y0, LH = 1.0, 0.68                       # bar bottom, layer height
W0, D0 = 3.6, 2.7                        # bar width / depth (a straight popsicle bar: every band the same size)
HW, RB = (W0 - D0) / 2, D0 / 2           # half length of the flat front, radius of the rounded sides
Y_TOP = Y0 + LH * len(LAYERS)            # 4.4: where the rounded cherry top starts
DIP = 0.06                               # Mega chocolate shell thickness


def layer_y(i):
    return Y0 + LH * i


def bar_pt(x, y, back=False):
    """Point + outward normal on the side of the bar at (x, y) (front -Z, or back +Z)."""
    if abs(x) <= HW:
        p, n = [x, y, -RB], [0.0, 0.0, -1.0]
    else:
        dx = x - math.copysign(HW, x)
        dz = -math.sqrt(max(0.0, RB * RB - dx * dx))
        p, n = [x, y, dz], [dx / RB, 0.0, dz / RB]
    if back:
        p[2], n[2] = -p[2], -n[2]
    return p, n


def popsicle_body(m):
    for i, col in enumerate(LAYERS):
        yc = layer_y(i) + LH / 2
        m.B((W0 - D0, LH, D0), (0, yc, 0), col, paint=True)
        m.sym(lambda sd: m.C(LH, D0, (sd * HW, yc, 0), col, axis="y", paint=True))
    # rounded cherry top: two spheres + a cylinder = a capsule end matching the stadium section
    m.sym(lambda sd: m.E(D0, (sd * HW, Y_TOP, 0), RED, paint=True))
    m.C(W0 - D0, D0, (0, Y_TOP, 0), RED, axis="x", paint=True)


def shine(m, mega=False):
    """Wet glossy highlight on the rounded top."""
    c = (HW, Y_TOP, 0)
    n = _norm((0.55, 0.62, -0.56))
    r = RB + (DIP if mega else 0)
    m.add("E", (0.75, 0.05, 0.24), [c[i] + n[i] * (r - 0.01) for i in range(3)], WHITE,
          euler(_norm(_cross((0, 1, 0), n)), n), m="Neon", tr=0.35)


def cap_front(x, y, extra=0.0):
    """z of the front of the rounded top at (x, y) (y >= Y_TOP); extra grows the radius (chocolate shell)."""
    cx = max(-HW, min(HW, x))
    r2 = (RB + extra) ** 2 - (x - cx) ** 2 - (y - Y_TOP) ** 2
    return -math.sqrt(max(0.0, r2))


def drip(m, x, yb, L, col, back=False, w=0.36, paint=True):
    """A melt drip on the side of the bar: a streak from the band edge at yb down to a round bulb."""
    p, n = bar_pt(x, yb - L / 2 + 0.12, back)
    t = _norm(_cross((0, 1, 0), n))
    m.add("E", (w, L + 0.24, 0.14), _add(p, n, -0.01), col, euler(t, (0, 1, 0)), paint=paint)
    q, n2 = bar_pt(x, yb - L + 0.16, back)
    m.add("E", (w * 1.12, w * 1.06, 0.17), _add(q, n2, 0.0), col, euler(t, (0, 1, 0)), paint=paint)


def drips(m, mega=False):
    """Each band melting over the band below (colour of the upper band). (band index, x, length)"""
    front = ((5, 1.62, 0.6), (5, -1.6, 0.5), (4, 1.12, 0.55), (3, -0.55, 0.6), (3, 1.42, 0.45),
             (2, 0.62, 0.55), (1, -0.95, 0.5))
    back = ((3, 0.6, 0.6), (5, -0.7, 0.55), (2, -1.2, 0.45))
    if mega:
        front, back = ((3, -0.55, 0.6), (2, 0.62, 0.55), (1, -0.95, 0.5)), ((3, 0.6, 0.6),)
    for (i, x, L) in front:
        drip(m, x, layer_y(i), L, LAYERS[i] if i < len(LAYERS) else RED)
    for (i, x, L) in back:
        drip(m, x, layer_y(i), L, LAYERS[i] if i < len(LAYERS) else RED, back=True)
    if not mega:   # purple juice running down onto the stick
        m.E((0.3, 0.12, 0.6), (0.08, 1.33, 1.42), PURPLE, (-27, 0, 0), paint=True)
        m.E(0.22, (0.1, 1.2, 1.72), PURPLE, paint=True)


def puddle(m, mega=False):
    if mega:   # frozen solid: an ice puddle with crystal clusters
        m.E((4.7, 0.12, 4.0), (0, 0.05, -0.15), ICE, m="Ice", tr=0.2)
        for (x, z, s, yaw) in ((1.85, -1.3, 0.5, 20), (-1.9, -0.9, 0.42, -30), (1.5, 1.2, 0.38, 50)):
            m.B((s * 0.55, s * 1.3, s * 0.55), (x, s * 0.45, z), ICE2, (0, yaw, 18), m="Ice")
            m.B((s * 0.4, s * 0.9, s * 0.4), (x + 0.22, s * 0.3, z - 0.12), ICE, (0, yaw + 30, -24), m="Ice")
        return
    m.E((4.6, 0.1, 3.9), (0, 0.04, -0.15), "#ff8fc8", tr=0.3)
    m.E((2.3, 0.12, 1.7), (1.25, 0.05, -1.05), "#6fc1ff", tr=0.3)
    m.E((1.9, 0.12, 1.5), (-1.35, 0.055, -1.0), "#ffe36a", tr=0.3)


def face(m, mega=False):
    ey = 4.72
    ex = DIP if mega else 0.0
    lidc = CHOC if mega else RED
    for sd in (-1, 1):
        x = sd * 0.64
        m.eye(x, ey, cap_front(x, ey, ex) + 0.14, 1.06, iris="#2b6fd6" if not mega else "#13b8d9", look=(-0.15, -0.1),
              blink=lidc)
        # grumpy-cute brows on the rounded top (lying on the surface, inner ends lower)
        bx, by = sd * 0.6, 5.3
        c = (sd * HW, Y_TOP, 0)
        p = (bx, by, cap_front(bx, by, ex))
        n = _norm([p[i] - c[i] for i in range(3)])
        t = _norm(_cross((0, 1, 0), n))
        a = math.radians(-sd * 18)
        up = _cross(n, t)
        xa = [t[i] * math.cos(a) + up[i] * math.sin(a) for i in range(3)]
        m.add("E", (0.62, 0.2, 0.22) if not mega else (0.66, 0.24, 0.24), [p[i] + n[i] * 0.02 for i in range(3)],
              "#5a1022" if not mega else CHOC2, euler(xa, n))
    # roaring snout with a wide open mouth, fangs and a tongue
    zf = -RB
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
        x, y = sd * 1.18, 4.5
        p = (x, y, cap_front(x, y, ex))
        n = _norm([p[0] - sd * HW, p[1] - Y_TOP, p[2]])
        m.add("C", (0.06, 0.5, 0.5), _add(p, n, 0.01), BLUSH, euler(n, (0, 1, 0)), tr=0.1)


def arms(m, mega=False):
    for sd in (-1, 1):
        p0, p1 = (sd * 1.45, 3.12, -0.55), (sd * 1.88, 2.7, -1.28)
        m.seg(p0, p1, 0.56, GREEN, kind="E", paint=True)
        hand = (sd * 1.95, 2.62, -1.42)
        m.E((0.52, 0.46, 0.46), hand, GREEN, paint=True)
        for t in (-1, 0, 1):
            m.seg((hand[0] + t * 0.13, hand[1] - 0.05, hand[2] - 0.12),
                  (hand[0] + t * 0.18, hand[1] - 0.3, hand[2] - 0.4), 0.14 if mega else 0.13,
                  CLAW_M if mega else CLAW, kind="E", m="Neon" if mega else "SmoothPlastic")


def legs(m, mega=False):
    for sd in (-1, 1):
        x = sd * 1.05
        m.E((1.35, 1.5, 1.6), (x, 0.72, 0.05), PURPLE, paint=True)
        m.E((1.32, 0.55, 1.85), (x, 0.27, -0.28), "#8c55e8", paint=True)
        for t in (-1, 0, 1):
            m.seg((x + t * 0.38, 0.25, -1.0), (x + t * 0.46, 0.18, -1.38), 0.24, CLAW_M if mega else CLAW, kind="E",
                  m="Neon" if mega else "SmoothPlastic")


def stick_tail(m, mega=False):
    a, b = (0, 1.6, 0.8), (0, 0.24, 3.55)
    d = _norm([b[i] - a[i] for i in range(3)])
    L = math.sqrt(sum((b[i] - a[i]) ** 2 for i in range(3)))
    nrm = _cross(d, (1, 0, 0))                      # the stick's flat face normal (points up)
    c = [(a[i] + b[i]) / 2 for i in range(3)]
    col, col2, mat = ("#ffd447", "#f0b429", "Metal") if mega else (WOOD, WOOD2, "Wood")
    m.add("B", (0.95, 0.22, L), c, col, euler((1, 0, 0), nrm), m=mat)
    m.add("C", (0.22, 0.95, 0.95), list(b), col, euler(nrm, d), m=mat)
    for x in (-0.18, 0.2):                          # wood grain / engraved lines
        m.add("B", (0.05, 0.04, L * 0.7), [c[0] + x, c[1] + nrm[1] * 0.11, c[2] + nrm[2] * 0.11], col2,
              euler((1, 0, 0), nrm), m=mat)
    if mega:                                        # a glowing star stamped near the tip: the winner stick!
        p = [b[i] - d[i] * 0.35 + nrm[i] * 0.115 for i in range(3)]
        m.add("C", (0.04, 0.42, 0.42), p, "#fff3a0", euler(nrm, d), m="Neon")


PLATES = (  # base centre, spine tangent (base edge direction), outward direction, height, base width
    ((0, Y_TOP + 1.12, -0.15), (0, 0, 1), (0, 1, 0.12), 1.0, 0.95),
    ((0, Y_TOP + 0.8, 0.82), (0, -0.6, 0.8), (0, 0.72, 0.7), 1.2, 1.05),
    ((0, 4.0, D0 / 2 - 0.22), (0, -1, 0.08), (0, 0.35, 0.94), 1.1, 1.0),
    ((0, 3.0, D0 / 2 - 0.12), (0, -1, 0.05), (0, 0.3, 0.95), 0.95, 0.9),
    ((0, 2.0, D0 / 2 - 0.08), (0, -1, 0.03), (0, 0.22, 0.97), 0.75, 0.78),
)


def back_spikes(m, mega=False):
    """Godzilla-style dorsal plates of ice: flat crystal triangles along the spine (Mega: huge, atomic glow)."""
    k = 1.38 if mega else 1.0
    for i, (b, ux, out, h, w) in enumerate(PLATES):
        if mega and i == 0:          # the cherry sits on top of the head instead
            continue
        ux, out = _norm(ux), _norm(out)
        apex = [b[j] + out[j] * h * k for j in range(3)]
        if not mega:
            tri(m, b, apex, ux, w * k / 2, 0.3, ICE if i % 2 == 0 else ICE2, mat="Ice")
            continue
        tri(m, b, apex, ux, w * k / 2, 0.3, ATOMIC_ICE[i], mat="Ice")
        m.add("E", (0.44, h * k * 0.72, w * k * 0.4), [b[j] + out[j] * h * k * 0.3 for j in range(3)],
              ATOMIC[i], euler(_cross(out, ux), out), m="Neon")
        m.add("E", (0.48, h * k * 0.3, w * k * 0.15), [b[j] + out[j] * h * k * 0.42 for j in range(3)],
              "#fffbe6", euler(_cross(out, ux), out), m="Neon")


def ice_cubes(m):
    """Two little ice cubes melting in the rainbow puddle."""
    m.B((0.42, 0.36, 0.42), (1.75, 0.16, -1.55), ICE, (0, 25, 8), m="Ice", tr=0.15)
    m.B((0.32, 0.28, 0.32), (-1.95, 0.13, -1.1), ICE, (0, -35, -6), m="Ice", tr=0.15)


# ------------------------------------------------------------------ Mega pieces
def choc_dip(m):
    """Glossy chocolate shell over the rounded top (same capsule, slightly bigger) with drips and sprinkles."""
    r = RB + DIP
    m.sym(lambda sd: m.E(2 * r, (sd * HW, Y_TOP, 0), CHOC))
    m.C(W0 - D0, 2 * r, (0, Y_TOP, 0), CHOC, axis="x")
    edge = Y_TOP - 0.3            # where the shell disappears into the bar
    for (x, L, back) in ((1.25, 0.85, False), (-1.3, 0.62, False), (1.68, 0.5, False), (-1.72, 0.78, False),
                         (0.0, 0.9, True), (0.85, 0.6, True), (-0.9, 0.75, True), (1.6, 0.45, True),
                         (-1.62, 0.55, True)):
        drip(m, x, edge + 0.08, L, CHOC, back=back, w=0.32, paint=False)
    rnd = random.Random(11)
    n = 0
    while n < 16:
        cx = rnd.uniform(-HW, HW)
        d = _norm((rnd.uniform(-1, 1), rnd.uniform(0.35, 1), rnd.uniform(-1, 1)))
        if d[2] < -0.35 and d[1] < 0.75:          # keep the face clear
            continue
        if abs(d[0]) > 0.15:
            cx = math.copysign(HW, d[0])
        else:
            d = _norm((0, d[1], d[2]))
        if abs(cx) < 0.5 and d[2] > -0.1 and d[1] > 0.6:   # keep the top clear for the cherry
            continue
        p = (cx + d[0] * r, Y_TOP + d[1] * r, d[2] * r)
        t = _norm(_cross(d, (rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))))
        m.add("E", (0.4, 0.13, 0.13), _add(p, d, 0.02), SPRINKLES[n % len(SPRINKLES)], euler(t, d))
        n += 1


def cherry(m):
    """Glossy cherry on top with a curly stem and a leaf."""
    c = (0.0, Y_TOP + RB + DIP + 0.3, -0.05)
    m.E(0.82, c, "#e8183c")
    m.E((0.22, 0.14, 0.1), (c[0] - 0.16, c[1] + 0.2, c[2] - 0.34), WHITE, (0, 0, 30), m="Neon")
    top = (c[0] + 0.05, c[1] + 0.38, c[2])
    mid = (c[0] + 0.2, c[1] + 0.8, c[2] + 0.1)
    m.seg(top, mid, 0.09, "#6b4a2a")
    m.seg(mid, (c[0] + 0.45, c[1] + 1.05, c[2] + 0.12), 0.08, "#6b4a2a")
    m.add("E", (0.42, 0.08, 0.22), (c[0] + 0.42, c[1] + 0.82, c[2] + 0.1), "#43c05a", (0, 0, -35))


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    popsicle_body(m)
    face(m, mega)
    arms(m, mega)
    legs(m, mega)
    stick_tail(m, mega)
    back_spikes(m, mega)
    drips(m, mega)
    puddle(m, mega)
    m.fx.append("sparkle")
    if not mega:
        shine(m)
        ice_cubes(m)
        return m
    # ---------------------------------------------------------------- Mega: Sundae Kaiju
    choc_dip(m)
    shine(m, mega=True)
    cherry(m)
    return m
