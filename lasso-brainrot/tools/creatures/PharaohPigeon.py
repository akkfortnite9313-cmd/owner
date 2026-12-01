"""PharaohPigeon - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a plump blue-grey pigeon with an iridescent neck, black wing bars and pink feet, wearing a clean
gold-and-lapis striped nemes headdress (hood, headband, flaring side flaps, striped lappets, a little gold
cobra on the brow), kohl eyeliner, a stepped usekh collar and a striped shepherd's crook.
Mega: Sun-God Pigeon - huge spread golden wings with lapis tips, a glowing sun disc with rays standing on the
nemes, a jewelled scarab pectoral, golden tail fan, crook and flail crossed in front of the chest.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PharaohPigeon"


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


def trapezoid(m, top, bot, w_top, w_bot, th, color, **kw):
    """Flat trapezoid sheet facing -Z between the top and bottom centre points (box + two side wedges)."""
    up = _norm([top[i] - bot[i] for i in range(3)])
    n = _norm(_cross((1, 0, 0), up))
    L = math.sqrt(sum((top[i] - bot[i]) ** 2 for i in range(3)))
    c = [(top[i] + bot[i]) / 2 for i in range(3)]
    m.add("B", (w_top, L, th), c, color, euler((1, 0, 0), up), **kw)
    wx = (w_bot - w_top) / 2
    for sd in (-1, 1):
        xa = [sd * v for v in n]
        cc = [c[0] + sd * (w_top / 2 + wx / 2), c[1], c[2]]
        m.add("W", (th, L, wx), cc, color, euler(xa, up), **kw)


def feather(f, base, ang, L, w, color, tip=None, th=0.14, tipc=None):
    """Long flat feather in a Frame's XY plane: from base, pointing at angle ang (deg, 0 = down, 90 = out +X)."""
    d = (math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0)
    c = [base[i] + d[i] * L / 2 for i in range(3)]
    f.add("E", (w, L, th), c, color, (0, 0, ang))
    if tipc:
        t = [base[i] + d[i] * (L * 0.5 + L * 0.27) for i in range(3)]
        t[2] -= 0.025
        f.add("E", (w * 0.9, L * 0.44, th + 0.03), t, tipc, (0, 0, ang))


# ------------------------------------------------------------------ palette
G_HEAD, G_BODY, G_LIGHT, G_DARK = "#7f879e", "#9ca3b8", "#c6cbd9", "#5b6072"
BAR, TEAL, PURP = "#2c2e3a", "#22b39c", "#8a4fd0"
GOLDP, GOLD2, LAPIS, TURQ, RUBY = "#ffd23f", "#e6a91c", "#2350c8", "#28c7b7", "#e63946"
FOOT, BEAK, CERE = "#ec8b98", "#3f414d", "#eef0f5"

BODY_C, BODY_R = (0, 1.75, 0.3), (2.9, 2.6, 3.0)
CHEST_C, CHEST_R = (0, 2.0, -0.45), (2.3, 2.1, 1.7)
HEAD_C, HEAD_R = (0, 3.9, -0.45), (2.15, 2.0, 2.0)
HOOD_C, HOOD_R = (0, 4.27, -0.2), (2.34, 1.76, 2.2)
WING_C, WING_R = (1.36, 1.85, 0.5), (0.62, 1.7, 2.5)
EYE_Y = 3.9


def body(m, mega=False):
    m.E(BODY_R, BODY_C, G_BODY, paint=True)
    m.E(CHEST_R, CHEST_C, G_LIGHT, paint=True)
    # iridescent neck: teal ring with a purple sheen ring under it
    m.E((1.75, 0.95, 1.65), (0, 3.0, -0.2), TEAL, paint=True)
    ering(m, BODY_C, BODY_R, 2.86 - BODY_C[1], PURP, th=0.24, grow=0.06, paint=True)
    # tail fan: three dark feathers with black tips
    for k in (-1, 0, 1):
        f = Frame(m, (k * 0.22, 1.32, 1.72), (-24, k * 24, 0))
        col = GOLDP if mega else G_DARK
        f.E((0.62, 0.22, 1.5), (0, 0, 0.62), col, paint=not mega)
        f.E((0.6, 0.25, 0.4), (0, 0.0, 1.22), LAPIS if mega else BAR)


def folded_wings(m):
    """Folded grey wings with the two black pigeon wing bars and darker primaries."""
    for sd in (-1, 1):
        wc = (sd * WING_C[0], WING_C[1], WING_C[2])
        m.E(WING_R, wc, G_BODY, paint=True)
        for zz in (0.55, 0.95):
            decal(m, "E", (0.16, 0.08, 1.15), wc, WING_R, (sd, -0.15, zz), BAR, spin=90 - sd * 12, sink=0.03)
        m.E((0.48, 0.85, 1.35), (sd * 1.28, 1.42, 1.55), G_DARK, (-25, 0, 0), paint=True)


def collar(m):
    """Stepped usekh collar on the chest (rings hug the chest pouf, so only the front shows)."""
    for y, col in ((2.86, GOLDP), (2.66, LAPIS), (2.46, TURQ), (2.26, GOLDP)):
        ering(m, CHEST_C, CHEST_R, y - CHEST_C[1], col, th=0.22, grow=0.12)
    for i in range(5):
        x = (i - 2) * 0.36
        y = 2.04 + abs(i - 2) * 0.05
        z = Model.front(CHEST_C, CHEST_R, x, y) - 0.03
        m.E((0.17, 0.25, 0.13), (x, y, z), GOLD2 if i % 2 else RUBY)


def head(m, mega=False):
    m.E(HEAD_R, HEAD_C, G_HEAD, paint=True)
    for sd in (-1, 1):
        x = sd * 0.5
        z = Model.front(HEAD_C, HEAD_R, x, EYE_Y) + 0.13
        m.eye(x, EYE_Y, z, 0.74, iris="#ff8a1f", look=(0, -0.1), blink=G_HEAD)
        # kohl eyeliner: black upper rim peeking above the eye + a flick at the outer corner
        m.E((0.8, 0.5, 0.42), (x + sd * 0.02, EYE_Y + 0.18, z + 0.05), BLACK)
        zf = Model.front(HEAD_C, HEAD_R, sd * 0.86, EYE_Y + 0.16) - 0.0
        m.B((0.36, 0.09, 0.1), (sd * 0.86, EYE_Y + 0.17, zf), BLACK, (0, sd * 35, sd * 22))
        if mega:
            zf2 = Model.front(HEAD_C, HEAD_R, sd * 0.56, EYE_Y - 0.5) - 0.01
            m.B((0.08, 0.3, 0.08), (sd * 0.56, EYE_Y - 0.5, zf2), BLACK, (0, 0, sd * 10))
        decal(m, "C", (0.05, 0.34, 0.34), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.64, 3.5), BLUSH, tr=0.2)
    # beak: white cere, dark upper and lower beak
    zb = Model.front(HEAD_C, HEAD_R, 0, 3.55)
    m.E((0.42, 0.24, 0.34), (0, 3.66, zb + 0.02), CERE)
    m.E((0.34, 0.26, 0.62), (0, 3.5, zb - 0.16), BEAK, (14, 0, 0))
    m.E((0.26, 0.13, 0.4), (0, 3.36, zb - 0.06), "#5a5c68", (-8, 0, 0))


def nemes(m, mega=False):
    """Clean nemes: striped hood + headband, a flared striped back sheet, striped lappets, cobra, queue."""
    gold, band = GOLDP, (TURQ if mega else GOLD2)
    m.E(HOOD_R, HOOD_C, gold)
    for y in (4.64, 4.87, 5.06):
        ering(m, HOOD_C, HOOD_R, y - HOOD_C[1], LAPIS, th=0.13, grow=0.05)
    ering(m, HOOD_C, HOOD_R, 4.42 - HOOD_C[1], band, th=0.22, grow=0.1)  # headband
    # flared sheet behind the head (visible as the trapezoid 'wings' beside the face)
    zt, top_y, bot_y, wt, wb = -0.12, 4.3, 2.62, 2.2, 3.05
    trapezoid(m, (0, top_y, zt), (0, bot_y, zt), wt, wb, 0.5, gold)
    for i in range(4):
        y = 2.86 + i * 0.36
        w = wt + (wb - wt) * (top_y - y) / (top_y - bot_y)
        m.B((w + 0.02, 0.17, 0.56), (0, y, zt), LAPIS)
    m.B((wb + 0.04, 0.1, 0.58), (0, bot_y + 0.05, zt), band)  # hem
    # lappets: flat striped bands hanging in front of the shoulders
    for sd in (-1, 1):
        n = 5
        top, bot = (sd * 0.84, 3.4, -0.85), (sd * 0.9, 2.4, -0.87)
        for i in range(n):
            t = (i + 0.5) / n
            p = [top[k] + (bot[k] - top[k]) * t for k in range(3)]
            m.B((0.38 + t * 0.08, (top[1] - bot[1]) / n + 0.01, 0.2), p, LAPIS if i % 2 else gold, (0, 0, sd * 4))
        m.E((0.48, 0.24, 0.22), (bot[0], bot[1] - 0.02, bot[2]), band, (0, 0, sd * 4))
    if not mega:
        # cobra on the brow
        zc = Model.front(HOOD_C, HOOD_R, 0, 4.6)
        m.seg((0, 4.4, zc - 0.03), (0, 4.74, zc - 0.07), 0.14, GOLD2, kind="E")
        m.E((0.3, 0.34, 0.1), (0, 4.76, zc - 0.1), gold)
        m.E((0.12, 0.14, 0.08), (0, 4.74, zc - 0.17), RUBY, m="Neon")
    # braided queue at the back
    m.seg((0, 4.05, 0.9), (0, 3.0, 1.15), 0.32, gold, kind="C")
    for y in (3.75, 3.35):
        z = 0.9 + (4.05 - y) / 1.05 * 0.25
        m.C(0.1, 0.36, (0, y, z), LAPIS, r=(0, 0, 90 - 13))


def legs(m, mega=False):
    for sd in (-1, 1):
        x = sd * 0.58
        m.seg((x, 0.75, 0.15), (x + sd * 0.03, 0.14, 0.0), 0.22, FOOT, kind="E")
        m.C(0.12 if mega else 0.1, 0.32, (x + sd * 0.02, 0.42, 0.08), GOLDP if mega else GOLD2, axis="y")
        for k in (-1, 0, 1):
            a = math.radians(k * 30)
            m.E((0.15, 0.12, 0.52), (x + sd * 0.03 + math.sin(a) * 0.22, 0.07, -0.22 * math.cos(a)), FOOT,
                (0, -k * 30, 0))
        m.E((0.13, 0.1, 0.32), (x + sd * 0.03, 0.06, 0.2), FOOT)


def crook(m, x, z, top=3.5, bottom=0.6, hand=G_BODY):
    """Shepherd's crook (heka) held in the wing tip at x."""
    sd = 1 if x > 0 else -1
    m.C(top - bottom, 0.15, (x, (top + bottom) / 2, z), GOLDP, axis="y")
    for i in range(3):
        m.C(0.22, 0.18, (x, bottom + 0.35 + i * 0.55, z), LAPIS, axis="y")
    cx = x + sd * 0.24
    for k in range(5):
        a = math.radians(180 - k * 45)
        m.E(0.17, (cx - sd * math.cos(a) * 0.24, top + math.sin(a) * 0.26, z), GOLDP if k % 2 == 0 else LAPIS)
    m.E((0.42, 0.5, 0.46), (x - sd * 0.08, 2.0, z + 0.05), hand, paint=hand == G_BODY)  # wing-tip 'hand'


# ------------------------------------------------------------------ Mega pieces
def sun_disc(m):
    c = (0, 6.15, 0.0)
    m.C(0.24, 2.1, c, GOLD2, axis="z")
    m.C(0.28, 1.8, (c[0], c[1], c[2] - 0.03), "#ff7a1a", axis="z", m="Neon")
    m.C(0.32, 1.1, (c[0], c[1], c[2] - 0.06), "#ffd23a", axis="z", m="Neon")
    for k in range(12):
        a = math.radians(k * 30 + 15)
        if math.sin(a) < -0.5:
            continue  # no rays into the hood
        d = (math.cos(a), math.sin(a), 0)
        base = [c[0] + d[0] * 1.0, c[1] + d[1] * 1.0, c[2] + 0.02]
        m.add("W", (0.08, 0.6, 0.28), [base[i] + d[i] * 0.3 for i in range(3)], "#ffe36b", euler((0, 0, 1), d),
              m="Neon")
    # cobra rising from the brow in front of the disc
    zc = Model.front(HOOD_C, HOOD_R, 0, 4.7)
    m.seg((0, 4.45, zc - 0.03), (0, 5.15, zc - 0.12), 0.17, GOLD2, kind="E")
    m.E((0.38, 0.44, 0.12), (0, 5.2, zc - 0.16), GOLDP)
    m.E((0.15, 0.17, 0.08), (0, 5.18, zc - 0.24), RUBY, m="Neon")


def golden_wing(m, sd):
    """Big raised wing behind the shoulder: gold arm, lapis + turquoise covert rows, a fan of long gold feathers."""
    f = Frame(m, (sd * 0.95, 2.6, 0.8), (0, -sd * 25, 0))
    wx, wy = 0.95, 1.45                                   # wrist (in the frame, +X = outward for sd)
    L = math.hypot(wx, wy)
    ang = math.degrees(math.atan2(wy, wx))
    px, py = wy / L, -wx / L                               # perpendicular, pointing outward/down
    n = 8
    for i in range(n):
        t = i / (n - 1)
        tb = 0.25 + 0.75 * min(1.0, t * 1.3)
        base = (sd * wx * tb, wy * tb, 0.1 + 0.012 * (n - i))
        feather(f, base, sd * (58 + t * 110), 1.2 + t * 0.85 - abs(t - 0.75) * 0.25, 0.66,
                GOLDP if i % 2 == 0 else "#f4b92a")
    f.add("E", (L + 0.5, 0.5, 0.34), [sd * wx / 2, wy / 2, 0], GOLDP, (0, 0, sd * ang))
    f.E(0.5, (sd * wx, wy, 0), GOLDP)
    for k, col, w in ((0.28, LAPIS, 0.3), (0.55, TURQ, 0.28)):
        f.add("E", (L + 0.25 - k * 0.5, w, 0.3), [sd * (wx / 2 + px * k), wy / 2 + py * k, 0.04], col,
              (0, 0, sd * ang))


def scarab(m):
    y = 1.62
    z = Model.front(CHEST_C, CHEST_R, 0, y)
    m.E((0.5, 0.56, 0.26), (0, y, z - 0.04), "#1d7f6e")
    m.E((0.3, 0.2, 0.2), (0, y + 0.32, z - 0.03), "#14594d")
    for sd in (-1, 1):
        m.E((0.74, 0.36, 0.12), (sd * 0.46, y + 0.06, z + 0.02), GOLDP, (0, sd * 20, sd * 18))
        m.E((0.56, 0.22, 0.12), (sd * 0.46, y + 0.06, z - 0.02), TURQ, (0, sd * 20, sd * 18), m="Neon")
    m.E(0.18, (0, y + 0.52, z - 0.05), RUBY, m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    collar(m)
    head(m, mega)
    nemes(m, mega)
    legs(m, mega)
    if not mega:
        folded_wings(m)
        crook(m, -1.66, -0.38)
        return m

    # ---------------------------------------------------------------- Mega: Sun-God Pigeon
    for sd in (-1, 1):
        golden_wing(m, sd)
        # folded inner wing turned gold with a lapis bar
        wc = (sd * WING_C[0], WING_C[1], WING_C[2])
        m.E(WING_R, wc, GOLDP)
        decal(m, "E", (0.2, 0.08, 1.2), wc, WING_R, (sd, -0.15, 0.75), LAPIS, spin=90 - sd * 12, sink=0.03)
    crook(m, -1.66, -0.38, hand=GOLDP)
    sun_disc(m)
    scarab(m)
    m.fx.append("sparkle")
    return m
