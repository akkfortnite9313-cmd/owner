"""AuroraAxolotl - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a pastel-pink chibi axolotl standing on stubby legs: a wide round head with a sweet little smile,
big glossy violet eyes, blush and freckles, six feathery gill fronds that glow in aurora colours (neon green /
purple / pink filaments with glowing tips), soft lavender spots, a creamy belly, a waving hand, a glowing
aurora crest of fin scallops running down the spine (green -> teal -> purple -> pink) and a translucent glowing
paddle fin on the tail. A tiny icy snowflake hair clip.
Mega: Moon Rider Axolotl - lilac skin with glowing star freckles, standing in a big glowing crescent moon
(craters, twinkle stars on its horns), a gold circlet with a glowing teardrop moonstone, longer aurora
gills tipped with twinkle stars, a taller aurora crest, a big nebula tail fin with sparkles and a glowing
wish-star cradled in both hands.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "AuroraAxolotl"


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


# ------------------------------------------------------------------ palette + body frame
PINK, PINK2, BELLY, SPOT = "#ffa3cf", "#f27fb8", "#ffdcec", "#c49bff"
IRIS = "#6a2fa8"
AUR = ("#2bff8f", "#a45bff", "#ff4fc8")          # aurora neon: green, purple, pink
AUR_D = ("#12c96b", "#7b35f0", "#f0309f")        # deeper versions for the frond stalks
CREST = ("#19e57a", "#14d6b4", "#1fb3ff", "#5a6bff", "#9446ff", "#d23cf0", "#ff3dbb")
LILAC, LILAC2, LBELLY = "#d7a6ff", "#b783f2", "#f8e4ff"
STARC, MOON, CRATER = "#fff3b0", "#ffeb99", "#f2c552"
LIFT = 0.85                                      # Mega stands in the crescent moon

HEAD_C, HEAD_R = (0, 4.0, -0.25), (3.6, 2.65, 2.7)
BODY_C, BODY_R = (0, 1.7, 0.2), (2.5, 2.7, 2.3)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def hz(x, y):
    return Model.front(HEAD_C, HEAD_R, x, y)


def skin(mega):
    return (LILAC, LILAC2, LBELLY) if mega else (PINK, PINK2, BELLY)


def body(m, mega=False):
    sk, sk2, bel = skin(mega)
    m.E(HEAD_R, HEAD_C, sk, paint=True)
    m.E(BODY_R, BODY_C, sk, paint=True)
    m.E((1.45, 1.75, 1.0), (0, 1.55, -0.66), bel, paint=True)
    # tail: two tapering segments sweeping back, ending in a glowing paddle fin
    m.seg((0, 1.2, 0.9), (0, 0.8, 2.25), 1.1, sk, kind="E", paint=True)
    m.seg((0, 0.82, 2.1), (0, 1.0, 3.25), 0.7, sk, kind="E", paint=True)
    fin_up = _norm((0, 1, -0.22))
    if mega:
        m.add("E", (0.08, 1.75, 2.75), (0, 1.12, 2.95), "#7b6bff", euler((1, 0, 0), fin_up), m="Neon", tr=0.3)
        m.add("E", (0.12, 1.1, 1.85), (0, 1.1, 3.0), "#ff6fd8", euler((1, 0, 0), fin_up), m="Neon", tr=0.25)
        for (y, z, s) in ((1.62, 3.55, 0.36), (0.72, 3.35, 0.28)):
            twinkle(m, (0, y, z), s, STARC, (1, 0, 0))
    else:
        m.add("E", (0.08, 1.3, 2.25), (0, 1.0, 2.85), AUR[2], euler((1, 0, 0), fin_up), m="Neon", tr=0.3)
        m.add("E", (0.12, 0.75, 1.45), (0, 1.0, 2.95), "#ffb3e6", euler((1, 0, 0), fin_up), m="Neon", tr=0.2)
    # stubby hind legs with four toes
    for sd in (-1, 1):
        x = sd * 0.92
        m.E((0.88, 0.92, 1.05), (x, 0.46, -0.15), sk, paint=True)
        for t in range(4):
            a = math.radians(-sd * (t - 1.5) * 22)
            m.E((0.2, 0.18, 0.32), (x + math.sin(a) * 0.42 + sd * 0.05, 0.1, -0.15 - math.cos(a) * 0.5), sk2,
                (0, math.degrees(a), 0), paint=True)


def twinkle(m, pos, s, color, n=(0, 0, -1)):
    """4-point twinkle star: two crossed slim ellipsoids lying in the plane perpendicular to n."""
    n = _norm(n)
    ref = (0, 1, 0) if abs(n[1]) < 0.9 else (0, 0, 1)
    u = _norm(_cross(ref, n))
    v = _cross(n, u)
    m.add("E", (s, s * 0.26, 0.07), list(pos), color, euler(u, v), m="Neon")
    m.add("E", (s * 1.35, s * 0.26, 0.07), list(pos), color, euler(v, [-a for a in u]), m="Neon")


def face(m, mega=False):
    sk = skin(mega)[0]
    for sd in (-1, 1):
        x = sd * 0.92
        m.eye(x, 4.12, hz(x, 4.12) + 0.14, 1.14, iris=IRIS, look=(-0.15, -0.05), blink=sk)
        decal(m, "C", (0.06, 0.5, 0.5), HEAD_C, HEAD_R, on_head(sd * 1.38, 3.62), BLUSH, sink=-0.02, tr=0.15)
        for (fx, fy) in ((1.22, 3.92), (1.55, 3.86)):
            if mega:
                decal(m, "C", (0.05, 0.12, 0.12), HEAD_C, HEAD_R, on_head(sd * fx, fy), STARC, sink=-0.025, m="Neon")
            else:
                decal(m, "C", (0.05, 0.1, 0.1), HEAD_C, HEAD_R, on_head(sd * fx, fy), "#e0609a", sink=-0.025)
    # sweet axolotl smile hugging the curved face, with a little open middle and tongue
    n = 5
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        x = t * 0.5
        y = 3.5 + t * t * 0.16
        m.B((0.27, 0.075, 0.1), (x, y, hz(x, y) + 0.02), MOUTH, (0, -t * 18, t * 24))
    m.E((0.34, 0.22, 0.2), (0, 3.45, hz(0, 3.45) + 0.04), MOUTH)
    m.E((0.2, 0.1, 0.12), (0, 3.41, hz(0, 3.41) - 0.005), TONGUE)


def back_pt(c, r, deg):
    """Point + normal on the back (+Z) of an ellipsoid in the x = 0 plane, deg measured from +Z toward +Y."""
    a = math.radians(deg)
    return surf(c, r, (0, math.sin(a), math.cos(a)))


def crest(m, mega=False):
    """Glowing aurora fin scallops running down the spine from the crown of the head to the tail."""
    pts = [back_pt(HEAD_C, HEAD_R, d) for d in (74, 50, 26)] + [back_pt(BODY_C, BODY_R, d) for d in (58, 34, 10)]
    pts.append(((0, 1.62, 1.55), _norm((0, 1, 0.25))))          # on top of the tail root
    k = 1.2 if mega else 1.0
    for i, (p, n) in enumerate(pts):
        h = (1.05 if i < 3 else 0.95 if i < 6 else 0.75) * k
        L = 1.05 if i < 6 else 0.9
        m.add("E", (0.1, h, L), _add(p, n, h * 0.24), CREST[i], euler((1, 0, 0), n), m="Neon", tr=0.05)


def spots(m, mega=False):
    if mega:
        return
    for (x, y) in ((-0.55, 5.05), (0.7, 4.98), (-1.3, 4.62), (1.32, 4.55)):
        decal(m, "E", (0.32, 0.08, 0.3), HEAD_C, HEAD_R, (x, y - HEAD_C[1], 0.25), SPOT, sink=-0.0, paint=True)
    for (x, y, z) in ((0.78, 2.4, 0.9), (-0.85, 1.95, 0.95), (0.95, 1.2, 0.6)):
        decal(m, "E", (0.34, 0.08, 0.32), BODY_C, BODY_R, (x, y - BODY_C[1], z), SPOT, sink=-0.0, paint=True)


def arms(m, mega=False):
    sk, sk2, _ = skin(mega)
    if mega:   # both hands cradle a glowing wish-star in front of the belly
        poses = ((1, ((0.95, 2.6, -0.3), (0.55, 2.0, -1.1))), (-1, ((-0.95, 2.6, -0.3), (-0.55, 2.0, -1.1))))
    else:      # right arm resting on the belly, left arm waving
        poses = ((1, ((1.0, 2.55, -0.25), (1.4, 1.75, -0.75))), (-1, ((-1.0, 2.6, -0.25), (-1.75, 3.25, -0.6))))
    for sd, (p0, p1) in poses:
        m.seg(p0, p1, 0.52, sk, kind="E", paint=True)
        hand = [p1[i] + (p1[i] - p0[i]) * 0.12 for i in range(3)]
        m.E((0.5, 0.46, 0.44), hand, sk, paint=True)
        ax = _norm([p1[i] - p0[i] for i in range(3)])
        side = _norm(_cross(ax, (0, 0, 1)))
        for f in (-1, 0, 1):
            tipd = _norm([ax[i] + side[i] * f * 0.55 for i in range(3)])
            m.seg(hand, [hand[i] + tipd[i] * 0.4 for i in range(3)], 0.15, sk2, kind="E", paint=True)


GILLS = (  # (base y, base z, direction, length, colour index)
    (4.9, 0.05, (0.66, 0.75, 0.08), 1.65, 0),
    (4.32, 0.12, (0.95, 0.3, 0.1), 1.72, 1),
    (3.72, 0.08, (0.93, -0.32, 0.1), 1.5, 2),
)


def gills(m, mega=False):
    sk2 = skin(mega)[1]
    for sd in (-1, 1):
        for (by, bz, d, L, ci) in GILLS:
            L = L * (1.2 if mega else 1.0)
            p, n = surf(HEAD_C, HEAD_R, (sd * 1.0, by - HEAD_C[1], bz - HEAD_C[2]))
            base = _add(p, n, -0.12)
            dv = _norm((sd * d[0], d[1], d[2]))
            tip = _add(base, dv, L)
            col = AUR[ci]
            m.seg(base, _add(base, dv, L * 0.4), 0.44, sk2, kind="E", paint=True)
            m.seg(_add(base, dv, L * 0.3), tip, 0.3, AUR_D[ci], kind="E")
            # feathery glowing filaments, alternating sides of the stalk
            side = _norm(_cross(dv, (0, 0, 1)))
            if side[1] < 0:
                side = [-v for v in side]
            for k, t in enumerate((0.42, 0.62, 0.82)):
                q = _add(base, dv, L * t)
                sg = 1 if k % 2 == 0 else -1
                fd = _norm([side[i] * 0.8 * sg + dv[i] * 0.6 for i in range(3)])
                m.seg(q, _add(q, fd, (0.5 - k * 0.06) * (1.15 if mega else 1.0)), 0.2, col, kind="E", m="Neon")
            if mega:
                twinkle(m, _add(tip, dv, 0.12), 0.62, STARC, (0, 0, -1))
            else:
                m.E(0.28, _add(tip, dv, 0.05), col, m="Neon")


def snow_clip(m):
    """Little icy snowflake hair clip on the head (zone 4 souvenir)."""
    p, n = surf(HEAD_C, HEAD_R, (0.75, 1.0, -0.55))
    c = _add(p, n, 0.03)
    t = _norm(_cross(n, (0, 0, 1)))
    u = _cross(n, t)
    for k in range(3):
        a = math.radians(k * 60 + 15)
        d = [t[i] * math.cos(a) + u[i] * math.sin(a) for i in range(3)]
        m.add("B", (0.1, 0.62, 0.06), c, "#bff4ff", euler(_cross(d, n), d), m="Neon")
    m.E((0.2, 0.2, 0.1), _add(c, n, 0.02), "#ffffff", m="Neon")


# ------------------------------------------------------------------ Mega pieces
def moon_circlet(m):
    """Gold circlet hugging the head with a glowing teardrop moonstone over the forehead."""
    y = 4.98
    k = math.sqrt(1 - ((y - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.24, 0.26, HEAD_R[2] * k + 0.24), (0, y, HEAD_C[2]), GOLD, m="Metal")
    zf = hz(0, y)
    m.E((0.56, 0.5, 0.24), (0, y + 0.02, zf - 0.14), GOLD, m="Metal")              # setting
    m.E((0.36, 0.52, 0.22), (0, y - 0.08, zf - 0.24), "#7dfcff", m="Neon")         # teardrop moonstone
    m.E((0.24, 0.24, 0.2), (0, y - 0.38, zf - 0.04), "#7dfcff", m="Neon")
    for sd in (-1, 1):                                                         # small side gems
        x = sd * 0.75
        m.E((0.2, 0.2, 0.12), (x, y, hz(x, y) - 0.16), "#ff7ad6", m="Neon")


def crescent_moon(m):
    """Big glowing crescent moon (horns up) lying on the ground; the axolotl stands in its hollow."""
    cx, cy, cz, R = 0.0, 3.03, -0.1, 2.7
    a0, a1, n = 198.0, 342.0, 9

    def th(deg):                                   # thickness profile: fat middle, pointed horns
        return 0.22 + 0.8 * math.sin(math.pi * (deg - a0) / (a1 - a0))

    def pt(deg, dz=0.0):
        a = math.radians(deg)
        return (cx + math.cos(a) * R, cy + math.sin(a) * R, cz + dz)

    step = (a1 - a0) / n
    for i in range(n):
        ov = step * 0.8
        d0, d1 = a0 + i * step - (0 if i == 0 else ov), a0 + (i + 1) * step + (0 if i == n - 1 else ov)
        m.seg(pt(d0), pt(d1), th((d0 + d1) / 2), MOON, kind="E")
        m.parts[-1]["s"][2] *= 1.35                     # deeper moon (local Z = world Z for arcs in the XY plane)
    for (deg, d) in ((236, 0.3), (262, 0.42), (298, 0.3), (318, 0.2)):     # craters on the front face
        disc(m, pt(deg, -th(deg) * 1.35 / 2 + 0.05), (0, 0, -1), d, 0.06, CRATER)
    for deg in (a0, a1):                                                   # twinkles on the horn tips
        q = pt(deg)
        twinkle(m, (q[0] * 1.03, q[1] + 0.3, q[2]), 0.7, STARC)


def wish_star(m):
    """Glowing wish-star cradled in both hands."""
    c = (0, 2.08, -1.5)
    m.E(0.66, c, "#fff6c8", m="Neon")
    m.E(0.92, c, "#ffe14d", m="Glass", tr=0.55)
    twinkle(m, (c[0], c[1], c[2] - 0.45), 1.0, "#ffffff")


def cosmic_speckles(m):
    for (x, y) in ((-0.6, 5.2), (0.75, 5.15), (1.4, 4.62), (-1.45, 4.55)):
        decal(m, "C", (0.06, 0.16, 0.16), HEAD_C, HEAD_R, (x, y - HEAD_C[1], 0.25), STARC, sink=-0.02, m="Neon")
    for (x, y, z) in ((0.95, 2.2, 0.55), (-0.98, 1.55, 0.6), (1.05, 1.05, -0.2), (-1.12, 2.35, -0.1)):
        decal(m, "C", (0.06, 0.17, 0.17), BODY_C, BODY_R, (x, y - BODY_C[1], z), "#bff4ff" if x < 0 else STARC,
              sink=-0.02, m="Neon")


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    face(m, mega)
    arms(m, mega)
    gills(m, mega)
    crest(m, mega)
    spots(m, mega)
    if not mega:
        snow_clip(m)
        m.fx.append("sparkle")
        return m
    # ---------------------------------------------------------------- Mega: Moon Empress Axolotl
    moon_circlet(m)
    wish_star(m)
    cosmic_speckles(m)
    for p in m.parts:                      # lift the axolotl into the hollow of the moon
        p["p"][1] += LIFT
    crescent_moon(m)
    m.fx.append("sparkle")
    return m
