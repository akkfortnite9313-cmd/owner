"""YetiSpaghetti - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a big fluffy frost-blue yeti with a periwinkle face, glossy eyes, curled ivory horns and
a happy grin with two tiny fangs - a spaghetti noodle still dangling from its mouth down into the
red bowl of spaghetti and meatballs it hugs against its tummy. A red-and-white checkered napkin
is tucked under its chin, the other paw holds up a fork with a wound-up spaghetti twirl, sauce
and a meatball. Shaggy fur hem, cheek fluff, a sauce smear and big fluffy feet with claws.
Mega: Chef Yeti - tall pleated chef's toque with a glowing snowflake emblem, curled chef's
mustache, bigger horns tipped with glowing frost crystals, a golden bowl overflowing with
spaghetti and three meatballs, and a giant gold-banded fork staff (frost-glowing rings, ice gem)
topped with a huge spaghetti twirl, sauce and a meatball.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "YetiSpaghetti"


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


# ------------------------------------------------------------------ palette / measurements
FUR, FUR2, FACE = "#d3e5ff", "#b6d0f7", "#8aaef2"
HORN, HORN2, CLAW = "#f6e7c6", "#dcc597", "#6f82a8"
BROW, NOSE = "#5d7fc4", "#3b4a86"
PASTA, PASTA2, SAUCE, MEAT = "#f8d572", "#e7b94b", "#e0382c", "#8a4a2b"
BASIL, SILVER = "#3fae49", "#cdd5e0"
CHECK, GOLDC, FROST = "#e63946", "#ffc93c", "#8ff3ff"
BOWL, BOWL2 = "#e8503a", "#fff4e6"
B_C, B_R = (0, 1.8, 0.1), (3.6, 3.1, 3.2)
H_C, H_R = (0, 3.5, -0.1), (3.3, 2.9, 3.0)
F_C, F_R = (0, 3.45, -1.05), (2.25, 1.8, 1.4)


def zf(x, y):
    """Front surface of head + face patch + body at (x, y)."""
    z = 9.0
    for c, r in ((B_C, B_R), (H_C, H_R), (F_C, F_R)):
        if ((x - c[0]) / (r[0] / 2)) ** 2 + ((y - c[1]) / (r[1] / 2)) ** 2 < 1:
            z = min(z, Model.front(c, r, x, y))
    return z


def noodle_ball(m, c, d, col=PASTA, band=PASTA2, rots=((20, 0, 12), (75, 35, 0), (-35, 80, 40))):
    """Wound-up spaghetti: a ball wrapped in thin noodle bands."""
    m.E((d, d * 0.88, d), c, col)
    for r in rots:
        m.E((d * 1.07, d * 0.95, d * 0.13), c, band, r)


def strand(m, pts, d=0.09, col=PASTA):
    for i in range(len(pts) - 1):
        m.seg(pts[i], pts[i + 1], d, col, kind="E")


# ------------------------------------------------------------------ yeti
def yeti(m, mega):
    m.E(B_R, B_C, FUR, paint=True)
    m.E(H_R, H_C, FUR, paint=True)
    m.E(F_R, F_C, FACE, paint=True)
    # eyes + brows
    for sd in (-1, 1):
        x, y = sd * 0.5, 3.64
        m.eye(x, y, zf(x, y) + 0.1, 0.86, iris="#2b55b8", look=(0, -0.08), blink=FACE)
        decal(m, "E", (0.5, 0.08, 0.13), F_C, F_R, fdir(F_C, F_R, sd * 0.56, 4.14), BROW, spin=sd * 14, sink=-0.02)
    m.tuft(0, 4.62, -1.05, FUR, n=3, size=0.36, spread=0.3, up=(0, 0.55, -0.83))
    m.tuft(0, 4.85, 0.1, FUR2, n=3, size=0.4, spread=0.32, up=(0, 1, 0.15))
    # nose
    zn = zf(0, 3.28)
    m.E((0.46, 0.3, 0.3), (0, 3.28, zn - 0.08), NOSE)
    m.E((0.14, 0.07, 0.05), (-0.08, 3.36, zn - 0.23), WHITE, tr=0.3)
    # grin with two little fangs
    zm = zf(0, 2.95)
    m.E((0.74, 0.44, 0.3), (0, 2.94, zm + 0.06), MOUTH)
    m.E((0.44, 0.2, 0.2), (0, 2.83, zm - 0.03), TONGUE)
    for sd in (-1, 1):
        m.E((0.12, 0.19, 0.1), (sd * 0.2, 3.04, zm - 0.06), WHITE)
    # blush + sauce smear on the cheek
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.48, 0.4), F_C, F_R, fdir(F_C, F_R, sd * 0.86, 3.12), BLUSH, sink=-0.03, tr=0.25)
    if not mega:
        decal(m, "E", (0.28, 0.08, 0.17), F_C, F_R, fdir(F_C, F_R, 0.56, 2.92), SAUCE, spin=-20, sink=-0.02)
    # curled ivory horns with ridges (Mega: bigger, frost-crystal tips)
    k = 1.25 if mega else 1.0
    for sd in (-1, 1):
        if mega:
            p0, p1, p2 = (sd * 1.05, 4.35, -0.05), (sd * 1.75, 4.62, 0.05), (sd * 1.92, 5.15, -0.12)
        else:
            p0, p1, p2 = (sd * 0.85, 4.5, -0.05), (sd * 1.27, 4.98, 0.05), (sd * 1.17, 5.3, -0.12)
        m.seg(p0, p1, 0.36 * k, HORN, kind="E")
        m.seg(p1, p2, 0.24 * k, HORN, kind="E")
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        m.add("E", (0.4 * k, 0.1, 0.4 * k), mid, HORN2, euler([p1[i] - p0[i] for i in range(3)], (0, 0, 1)))
        if mega:
            m.add("E", (0.24, 0.42, 0.24), [p2[0], p2[1] + 0.22, p2[2]], FROST, (0, 0, -sd * 18), m="Neon")
    # cheek fluff (mane)
    for sd in (-1, 1):
        m.seg((sd * 1.3, 3.45, -0.4), (sd * 1.82, 3.12, -0.32), 0.52, FUR, kind="E", paint=True)
        m.seg((sd * 1.25, 3.0, -0.3), (sd * 1.72, 2.66, -0.18), 0.46, FUR2, kind="E", paint=True)
    # shaggy fur hem around the lower body + tufts on the back of the head
    yb = 0.78
    kk = math.sqrt(1 - ((yb - B_C[1]) / (B_R[1] / 2)) ** 2)
    rx, rz = B_R[0] / 2 * kk, B_R[2] / 2 * kk
    for i in range(6):
        a = math.radians(i * 60 + 30)
        x, z = math.cos(a) * rx, B_C[2] + math.sin(a) * rz
        out = _norm((math.cos(a), 0, math.sin(a)))
        p0 = (x - out[0] * 0.2, yb + 0.22, z - out[2] * 0.2)
        p1 = (x + out[0] * 0.1, yb - 0.22, z + out[2] * 0.1)
        m.seg(p0, p1, 0.68, FUR2 if i % 2 else FUR, kind="E", paint=True)
    for (dx, dy, sp) in ((-0.45, -0.15, 25), (0.45, -0.2, -25)):
        decal(m, "E", (0.7, 0.34, 1.05), H_C, H_R, (dx, dy, 1), FUR2, spin=sp, sink=0.04, paint=True)
    # big fluffy feet with toes and claws
    for sd in (-1, 1):
        x, z = sd * 0.82, -0.75
        m.E((1.05, 0.6, 1.35), (x, 0.3, z), FUR, paint=True)
        for t in (-1, 0, 1):
            tx = x + t * 0.3
            m.E((0.34, 0.3, 0.34), (tx, 0.2, z - 0.6), FUR2, paint=True)
            m.E((0.11, 0.1, 0.15), (tx, 0.16, z - 0.8), CLAW)


def right_arm(m):
    """Raised right arm; returns the paw centre (it grips a vertical handle)."""
    paw = (2.12, 2.5, -1.05)
    m.seg((1.5, 2.65, -0.05), paw, 0.95, FUR, kind="E", paint=True)
    m.seg((1.95, 2.45, -0.45), (2.4, 2.08, -0.38), 0.42, FUR2, kind="E", paint=True)
    m.E((0.8, 0.75, 0.8), paw, FUR, paint=True)
    return paw


def napkin(m, gold=False):
    """Triangular checkered napkin tucked under the chin (two wedges = an upside-down triangle)."""
    top, tip, hw = (0, 2.55, -1.42), (0, 1.72, -1.5), 0.72
    down = _norm([tip[i] - top[i] for i in range(3)])
    L = math.sqrt(sum((tip[i] - top[i]) ** 2 for i in range(3)))
    mid = [(top[i] + tip[i]) / 2 for i in range(3)]
    for sd in (-1, 1):
        zl = (-sd, 0, 0)
        xa = _cross(down, zl)
        m.add("W", (0.1, L, hw), (sd * hw / 2, mid[1], mid[2]), CHECK, euler(xa, down), m="Fabric")
    m.E((hw * 2 + 0.08, 0.2, 0.24), (0, top[1] + 0.02, top[2] + 0.04), GOLDC if gold else CHECK,
        m="Metal" if gold else "Fabric")   # rolled top edge
    for (x, y) in ((-0.45, 2.36), (0.0, 2.36), (0.45, 2.36), (-0.22, 2.06), (0.22, 2.06)):
        t = (top[1] - y) / (top[1] - tip[1])
        z = top[2] + (tip[2] - top[2]) * t - 0.06
        m.B((0.21, 0.21, 0.05), (x, y, z), WHITE, m="Fabric")


def fork(m, paw, big=False):
    k = 1.5 if big else 1.0
    x, z = paw[0] + (0.1 if big else 0.0), paw[2] - (0.12 if big else 0.1)
    y0 = 0.5 if big else 1.52
    L = (4.3 if big else 2.6)
    m.C(L, 0.16 * (1.6 if big else 1.0), (x, y0 + L / 2, z), SILVER, axis="y", m="Metal")
    yt = y0 + L
    if big:
        for y in (1.25, 3.85):
            m.C(0.22, 0.36, (x, y, z), GOLDC, axis="y", m="Metal")
        for y in (0.62, 3.3):
            m.C(0.12, 0.34, (x, y, z), FROST, axis="y", m="Neon")
        m.B((0.95, 0.42, 0.22), (x, yt, z), GOLDC, m="Metal")
        m.E((0.26, 0.3, 0.12), (x, yt, z - 0.13), FROST, m="Neon")
    else:
        m.E(0.22, (x, y0, z), SILVER, m="Metal")
        m.B((0.46, 0.24, 0.1), (x, yt, z), SILVER, m="Metal")
    for t in (-1.5, -0.5, 0.5, 1.5):
        m.B((0.07 * k, 0.5 * k, 0.07 * k), (x + t * 0.11 * k, yt + 0.3 * k, z), SILVER, m="Metal")
    # wound-up spaghetti twirl on the tines + dangling strands, sauce, meatball, basil
    bc = (x, yt + 0.42 * k, z)
    noodle_ball(m, bc, 0.92 * k)
    for (ox, oz, L2, sw) in ((-0.36, -0.2, 0.95, -0.14), (0.3, -0.24, 0.75, 0.16)):
        p0 = (x + ox * 0.8 * k, bc[1] - 0.2 * k, z + oz * 0.8 * k)
        p1 = (p0[0] + sw * k, p0[1] - L2 * 0.5 * k, p0[2] - 0.03)
        p2 = (p0[0] - sw * 0.3 * k, p0[1] - L2 * k, p0[2])
        strand(m, (p0, p1, p2), 0.065 * k)
    m.E((0.6 * k, 0.24 * k, 0.6 * k), (x, bc[1] + 0.38 * k, z), SAUCE)
    mc = (x, bc[1] + 0.62 * k, z)
    m.E(0.52 * k, mc, MEAT)
    if big:  # the meatball on top came alive: a happy little meatball buddy
        r = 0.26 * k
        for sd in (-1, 1):
            m.E((0.12, 0.15, 0.08), (x + sd * 0.13, mc[1] + 0.06, z - r + 0.02), BLACK)
            m.E(0.05, (x + sd * 0.13 + 0.03, mc[1] + 0.1, z - r - 0.02), WHITE, m="Neon")
            m.C(0.04, 0.12, (x + sd * 0.25, mc[1] - 0.06, z - r + 0.08), BLUSH, axis="z", tr=0.2)
        m.E((0.16, 0.08, 0.06), (x, mc[1] - 0.1, z - r + 0.02), MOUTH)
        m.C(0.16, 0.42, (x, mc[1] + r + 0.02, z), WHITE, axis="y", m="Fabric")      # tiny chef hat
        m.E((0.5, 0.36, 0.5), (x, mc[1] + r + 0.26, z), WHITE, m="Fabric")
    else:
        m.E((0.28 * k, 0.05 * k, 0.15 * k), (x + 0.1 * k, bc[1] + 0.9 * k, z - 0.02), BASIL, (0, 30, 12))


def bowl(m, c, gold=False, n_balls=2):
    """Bowl of spaghetti and meatballs; c = centre of the bowl body."""
    x, y, z = c
    col = GOLDC if gold else BOWL
    mat = "Metal" if gold else "SmoothPlastic"
    m.E((1.62, 1.0, 1.62), (x, y, z), col, m=mat)
    m.C(0.12, 1.7, (x, y + 0.34, z), col if not gold else "#ffe08a", axis="y", m=mat)          # rim
    m.E((1.66, 0.14, 1.66), (x, y - 0.02, z), BOWL2 if not gold else "#ff3d6e",
        m="SmoothPlastic" if not gold else "Neon")                                             # stripe
    m.E((1.42, 0.72, 1.42), (x, y + 0.48, z), PASTA)                                         # noodle mound
    for r in ((8, 30, 4), (-10, 100, 6)):
        m.E((1.48, 0.62, 0.12), (x, y + 0.5, z), PASTA2, (r[0], r[1], r[2] + 90))
    m.E((0.86, 0.26, 0.86), (x + 0.05, y + 0.84, z - 0.05), SAUCE)
    pos = ((-0.22, 0.98, -0.2), (0.26, 0.96, 0.05), (0.0, 1.02, 0.32))[:n_balls]
    for (ox, oy, oz) in pos:
        m.E(0.42, (x + ox, y + oy, z + oz), MEAT)
    m.E((0.3, 0.05, 0.16), (x + 0.02, y + 1.22, z - 0.12), BASIL, (0, 25, 10))


def left_arm_bowl(m, c):
    """Left arm hugging the bowl against the tummy."""
    paw = (c[0] - 0.72, c[1] + 0.05, c[2] - 0.05)
    m.seg((-1.6, 2.5, -0.1), (-1.55, 1.75, -0.95), 0.92, FUR, kind="E", paint=True)
    m.seg((-1.85, 2.2, -0.45), (-2.2, 1.85, -0.4), 0.4, FUR2, kind="E", paint=True)
    m.E((0.74, 0.7, 0.74), paw, FUR, paint=True)


# ------------------------------------------------------------------ Mega pieces
def chef_hat(m):
    m.C(0.62, 2.42, (0, 4.82, -0.12), WHITE, axis="y", m="Fabric")
    for i in range(5):
        a = math.radians(-90 + i * 72)
        m.E((1.15, 1.25, 1.15), (math.cos(a) * 0.55, 5.62, -0.12 + math.sin(a) * 0.55), WHITE, m="Fabric")
    m.E((1.4, 1.15, 1.4), (0, 6.02, -0.12), WHITE, m="Fabric")
    # glowing snowflake emblem on the band
    zc = -0.12 - 1.21 - 0.02
    for ang in (0, 60, 120):
        m.B((0.48, 0.07, 0.05), (0, 4.84, zc), FROST, (0, 0, ang), m="Neon")
    m.E(0.14, (0, 4.84, zc - 0.03), WHITE, m="Neon")


def mustache(m):
    y = 3.1
    m.E((0.42, 0.22, 0.24), (0, y, zf(0, y) - 0.06), FUR2)
    for sd in (-1, 1):
        p0 = (sd * 0.12, y, zf(0.12, y) - 0.08)
        p1 = (sd * 0.55, y - 0.08, zf(0.55, y - 0.08) - 0.05)
        p2 = (sd * 0.72, y + 0.14, zf(0.72, y + 0.14) - 0.03)
        m.seg(p0, p1, 0.26, FUR, kind="E")
        m.seg(p1, p2, 0.16, FUR2, kind="E")


def build(stage=1):
    m = Model()
    mega = stage == 2
    yeti(m, mega)
    paw = right_arm(m)
    bc = (-0.78, 1.02, -1.78)
    if not mega:
        napkin(m)
        fork(m, paw)
        bowl(m, bc)
        left_arm_bowl(m, bc)
        # slurp! a noodle still hanging from the mouth down into the bowl
        zm = zf(0, 2.82)
        strand(m, ((0.04, 2.8, zm - 0.12), (-0.08, 2.4, zm - 0.3), (-0.38, 2.0, -2.05), (-0.62, 1.68, -2.05)), 0.09)
        return m
    chef_hat(m)
    mustache(m)
    napkin(m, gold=True)
    fork(m, paw, big=True)
    bowl(m, bc, gold=True, n_balls=3)
    left_arm_bowl(m, bc)
    m.fx.append("sparkle")
    return m
