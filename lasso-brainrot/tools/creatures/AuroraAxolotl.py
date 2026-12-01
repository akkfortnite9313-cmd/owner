"""AuroraAxolotl - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a pastel-pink chibi axolotl standing on stubby legs: wide round head with a huge happy smile, big
glossy violet eyes, blush and freckles, six feathery gill fronds that glow in aurora colours (neon green /
purple / pink filaments with glowing tips), lavender spots, a creamy belly, a waving four-fingered hand and a
long tail with a translucent glowing aurora fin running from the head down the back to the tail tip.
Mega: Cosmic Axolotl - a gold star crown with a big glowing star, longer star-tipped gills, a starry violet
cosmic body with neon star freckles, a nebula fin, and two floating aurora ribbons swirling around it.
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


def star(m, pos, s, color, normal=(0, 0, -1), mat="Neon"):
    """5-point star (centre disc + 10 half-point wedges) lying on a plane with the given normal."""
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


# ------------------------------------------------------------------ palette + body frame
PINK, PINK2, BELLY, SPOT = "#ffa3cf", "#f27fb8", "#ffdcec", "#b98cff"
IRIS = "#6a2fa8"
AUR = ("#2bff8f", "#a45bff", "#ff4fc8")          # aurora neon: green, purple, pink
AUR_D = ("#12c96b", "#7b35f0", "#f0309f")        # deeper versions for the frond stalks
COSMIC, COSMIC2 = "#c39bff", "#a77cf2"

HEAD_C, HEAD_R = (0, 3.95, -0.25), (3.7, 2.5, 2.8)
BODY_C, BODY_R = (0, 1.7, 0.2), (2.5, 2.7, 2.3)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def hz(x, y):
    return Model.front(HEAD_C, HEAD_R, x, y)


def body(m, mega=False):
    skin = COSMIC if mega else PINK
    m.E(HEAD_R, HEAD_C, skin, paint=True)
    m.E(BODY_R, BODY_C, skin, paint=True)
    m.E((1.45, 1.75, 1.0), (0, 1.55, -0.66), BELLY, paint=True)
    # tail: three tapering segments sweeping back and up
    m.seg((0, 1.15, 0.9), (0, 0.75, 2.2), 1.15, skin, kind="E", paint=True)
    m.seg((0, 0.75, 2.1), (0, 0.85, 3.0), 0.78, skin, kind="E", paint=True)
    m.seg((0, 0.85, 2.9), (0, 1.25, 3.65), 0.46, skin, kind="E", paint=True)
    # stubby hind legs with four toes
    for sd in (-1, 1):
        x = sd * 0.92
        m.E((0.85, 0.9, 1.05), (x, 0.45, -0.15), skin, paint=True)
        for t in range(4):
            a = math.radians(-sd * (t - 1.5) * 22)
            m.E((0.2, 0.18, 0.32), (x + math.sin(a) * 0.42 + sd * 0.05, 0.1, -0.15 - math.cos(a) * 0.5),
                COSMIC2 if mega else PINK2,
                (0, math.degrees(a), 0))


def face(m, mega=False):
    for sd in (-1, 1):
        x = sd * 0.95
        m.eye(x, 4.15, hz(x, 4.15) + 0.13, 1.08, iris=IRIS, look=(-0.15, -0.05), blink=COSMIC if mega else PINK)
        decal(m, "C", (0.06, 0.55, 0.55), HEAD_C, HEAD_R, on_head(sd * 1.45, 3.6), BLUSH, sink=-0.02, tr=0.15)
        for (fx, fy) in ((1.3, 3.85), (1.62, 3.82)):
            decal(m, "C", (0.05, 0.1, 0.1), HEAD_C, HEAD_R, on_head(sd * fx, fy), "#e0609a", sink=-0.025)
    # huge axolotl smile hugging the curved face, with a little open middle and tongue
    n = 7
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        x = t * 0.85
        y = 3.32 + t * t * 0.2
        m.B((0.3, 0.075, 0.1), (x, y, hz(x, y) + 0.02), MOUTH, (0, -t * 28, t * 26))
    m.E((0.42, 0.26, 0.2), (0, 3.26, hz(0, 3.26) + 0.04), MOUTH)
    m.E((0.24, 0.12, 0.12), (0, 3.21, hz(0, 3.21) - 0.0), TONGUE)


def spots(m):
    for (x, y) in ((-0.55, 5.0), (0.75, 4.95), (0.1, 5.15), (-1.25, 4.6), (1.3, 4.55)):
        d = (x - HEAD_C[0], y - HEAD_C[1], 0.25)
        decal(m, "C", (0.06, 0.3, 0.3), HEAD_C, HEAD_R, (d[0], d[1], 0.2), SPOT, sink=-0.01)
    for (x, y, z) in ((0.75, 2.4, 1.0), (-0.85, 1.9, 1.05)):
        decal(m, "C", (0.06, 0.32, 0.32), BODY_C, BODY_R, (x, y - BODY_C[1], z), SPOT, sink=-0.01)


def arms(m, mega=False):
    # right arm resting on the belly, left arm waving
    for sd, (p0, p1) in ((1, ((1.0, 2.55, -0.25), (1.4, 1.75, -0.75))), (-1, ((-1.0, 2.6, -0.25), (-1.75, 3.25, -0.6)))):
        skin = COSMIC if mega else PINK
        m.seg(p0, p1, 0.52, skin, kind="E", paint=True)
        hand = [p1[i] + (p1[i] - p0[i]) * 0.12 for i in range(3)]
        m.E((0.5, 0.46, 0.44), hand, skin, paint=True)
        ax = _norm([p1[i] - p0[i] for i in range(3)])
        side = _norm(_cross(ax, (0, 0, 1)))
        for f in (-1, 0, 1):
            tipd = _norm([ax[i] + side[i] * f * 0.55 for i in range(3)])
            m.seg(hand, [hand[i] + tipd[i] * 0.42 for i in range(3)], 0.15, COSMIC2 if mega else PINK2, kind="E")


GILLS = (  # (base y, base z, direction, length, colour index)
    (4.85, 0.1, (0.55, 0.83, 0.05), 1.7, 0),
    (4.3, 0.15, (0.93, 0.36, 0.06), 1.72, 1),
    (3.7, 0.1, (0.95, -0.25, 0.08), 1.5, 2),
)


def gills(m, mega=False):
    for sd in (-1, 1):
        for (by, bz, d, L, ci) in GILLS:
            L = L * (1.18 if mega else 1.0)
            p, n = surf(HEAD_C, HEAD_R, (sd * 1.0, by - HEAD_C[1], bz - HEAD_C[2]))
            base = _add(p, n, -0.12)
            dv = _norm((sd * d[0], d[1], d[2]))
            tip = _add(base, dv, L)
            col = AUR[ci]
            m.seg(base, _add(base, dv, L * 0.4), 0.42, COSMIC2 if mega else PINK2, kind="E", paint=True)
            m.seg(_add(base, dv, L * 0.3), tip, 0.3, AUR_D[ci], kind="E")
            # feathery glowing filaments along the upper side of the stalk
            side = _norm(_cross(dv, (0, 0, 1)))
            if side[1] < 0:
                side = [-v for v in side]
            for k, t in enumerate((0.4, 0.62, 0.84)):
                q = _add(base, dv, L * t)
                fd = _norm([side[i] * 0.8 + dv[i] * 0.6 for i in range(3)])
                m.seg(q, _add(q, fd, 0.5 - k * 0.07), 0.2, col, kind="E", m="Neon")
            m.E(0.3 if mega else 0.28, _add(tip, dv, 0.05), "#fff2a8" if mega else col, m="Neon")


def aurora_fin(m, mega=False):
    """Translucent glowing crest from the back of the head down the back to the tail tip."""
    tr = 0.18
    if mega:
        cols = ("#3fd2ff", "#a45bff", "#ff4fc8")
    else:
        cols = AUR
    segs = (((0, 4.9, 0.85), (0, 2.9, 1.45), 0.85), ((0, 3.1, 1.4), (0, 1.35, 2.25), 0.8),
            ((0, 1.5, 2.1), (0, 1.45, 3.75), 0.7))
    for i, (a, b, h) in enumerate(segs):
        d = _norm([b[k] - a[k] for k in range(3)])
        c = [(a[k] + b[k]) / 2 for k in range(3)]
        L = math.sqrt(sum((b[k] - a[k]) ** 2 for k in range(3)))
        up = _norm(_cross((1, 0, 0), d))
        if up[1] < 0:
            up = [-v for v in up]
        m.add("E", (0.1, h * (1.25 if mega else 1.0), L + 0.5), _add(c, up, 0.18), cols[i],
              euler((1, 0, 0), up), m="Neon", tr=tr)
    # tail underside fin
    m.add("E", (0.1, 0.5, 1.6), (0, 0.55, 3.1), cols[2], euler((1, 0, 0), _norm((0, 1, 0.35))), m="Neon", tr=tr)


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
def star_crown(m):
    c = (0, 5.0, -0.3)
    m.C(0.3, 1.75, c, GOLD, axis="y", m="Metal")
    m.C(0.1, 1.82, (c[0], c[1] - 0.12, c[2]), "#e8a92a", axis="y", m="Metal")
    for k in (0, 1, 3, 4):
        a = math.radians(-90 + (k - 2) * 42)
        b = (math.cos(a) * 0.8, 5.1, math.sin(a) * 0.8 - 0.3)
        t = (math.cos(a) * 1.02, 5.62 - abs(k - 2) * 0.1, math.sin(a) * 1.02 - 0.3)
        m.seg(b, t, 0.3, GOLD, kind="E", m="Metal")
        m.E(0.2, t, "#ff7ad6" if k in (1, 3) else "#7dfcff", m="Neon")
    # big glowing star at the front of the crown
    m.seg((0, 5.1, -1.12), (0, 5.42, -1.15), 0.26, GOLD, m="Metal")
    star(m, (0, 5.78, -1.15), 0.78, "#ffe14d", normal=(0, 0.12, -1))


def cosmic_speckles(m):
    rnd = random.Random(7)
    pts = ((0.9, 2.3, 0.6), (-0.95, 1.6, 0.7), (0.5, 0.9, 1.0), (-0.4, 2.7, 1.0), (1.1, 1.3, -0.2),
           (-1.15, 2.4, -0.1), (0.0, 0.85, 2.6), (0.25, 1.05, 3.2), (-0.35, 0.95, 1.9))
    for (x, y) in ((-0.6, 5.0), (0.7, 4.98), (1.35, 4.5), (-1.3, 4.55)):
        decal(m, "C", (0.06, 0.16, 0.16), HEAD_C, HEAD_R, (x, y - HEAD_C[1], 0.2), "#fff6c8", sink=-0.02, m="Neon")
    for i, (x, y, z) in enumerate(pts):
        if z > 1.5:
            p = (x * 0.6, y + 0.32, z)
            m.E(rnd.uniform(0.1, 0.16), p, "#fff6c8" if i % 2 else "#bff4ff", m="Neon")
        else:
            dd = rnd.uniform(0.13, 0.2)
            decal(m, "C", (0.06, dd, dd), BODY_C, BODY_R,
                  (x, y - BODY_C[1], z), "#fff6c8" if i % 2 else "#bff4ff", sink=-0.02, m="Neon")


def ribbon(m, y0, r, tilt, a0, sweep, cols, n=10, zc=0.5, w0=0.12, w1=0.3):
    """Floating aurora ribbon: thin glowing translucent strip along a tilted circular arc."""
    def pt(a):
        return (math.cos(a) * r, y0 + math.sin(a) * math.tan(math.radians(tilt)) * r, math.sin(a) * r + zc)
    for k in range(n):
        a, a2 = a0 + sweep * k / n, a0 + sweep * (k + 1) / n
        p, q = pt(a), pt(a2)
        d = _norm([q[i] - p[i] for i in range(3)])
        c = [(p[i] + q[i]) / 2 for i in range(3)]
        L = math.sqrt(sum((q[i] - p[i]) ** 2 for i in range(3)))
        w = w0 + (w1 - w0) * math.sin(math.pi * (k + 0.5) / n)
        m.add("E", (L + 0.32, w, 0.06), c, cols[k % len(cols)], euler(d, (0, 1, 0)), m="Neon", tr=0.2)


def ribbons(m):
    # low swirl around the legs and tail, and a high arc sweeping behind the head and gills
    ribbon(m, 0.95, 2.3, 12, -2.4, 4.6, ("#2bff8f", "#3fd2ff"))
    ribbon(m, 5.2, 2.45, -18, 0.15, 2.85, ("#ff4fc8", "#a45bff"), zc=0.4)


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    face(m, mega)
    arms(m, mega)
    gills(m, mega)
    aurora_fin(m, mega)
    if not mega:
        spots(m)
        snow_clip(m)
        m.fx.append("sparkle")
        return m
    # ---------------------------------------------------------------- Mega: Cosmic Axolotl
    star_crown(m)
    cosmic_speckles(m)
    ribbons(m)
    m.fx.append("sparkle")
    return m
