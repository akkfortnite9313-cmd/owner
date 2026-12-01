"""YetiSpaghetti - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a big fluffy white yeti with a pale icy-blue face, glossy eyes, little curled horns, a
happy open mouth with two tiny fangs and a smear of tomato sauce on its cheek. A red-and-white
checkered napkin is tucked under its chin; one paw rubs its belly, the other holds up a fork with
a twirl of spaghetti, sauce and a meatball (a few strands dangling). Shaggy fur hem, cheek fluff
and big fluffy feet with claws.
Mega: Chef Yeti - tall pleated chef's toque with a glowing snowflake emblem, a curled chef's
mustache, the checkered napkin, a wooden spoon full of sauce and a giant gold-banded fork staff
(frost-glowing rings, ice gem) topped with a huge spaghetti twirl, sauce and a meatball.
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
FUR, FUR2, FACE = "#f4f7fc", "#dfe7f2", "#bfe0f7"
HORN, PAD, CLAW = "#c5d1e2", "#9fb3cf", "#7f8da6"
PASTA, PASTA2, SAUCE, MEAT = "#f6d47c", "#eec25e", "#d8352a", "#8a4a2b"
BASIL, SILVER = "#3fae49", "#cdd5e0"
CHECK, GOLDC, FROST = "#e63946", "#ffc93c", "#8ff3ff"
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


# ------------------------------------------------------------------ yeti
def yeti(m, mega):
    m.E(B_R, B_C, FUR, paint=True)
    m.E(H_R, H_C, FUR, paint=True)
    m.E(F_R, F_C, FACE, paint=True)
    # eyes + fluffy brows
    for sd in (-1, 1):
        x, y = sd * 0.5, 3.64
        m.eye(x, y, zf(x, y) + 0.1, 0.85, iris="#2b55b8", look=(0, -0.05), blink=FACE)
        m.E((0.72, 0.26, 0.34), (sd * 0.56, 4.2, zf(sd * 0.56, 4.2) + 0.08), FUR, (0, 0, -sd * 14), paint=True)
    m.tuft(0, 4.62, -1.05, FUR, n=3, size=0.36, spread=0.3, up=(0, 0.55, -0.83))
    m.tuft(0, 4.85, 0.1, FUR, n=3, size=0.4, spread=0.32, up=(0, 1, 0.15))
    # nose
    zn = zf(0, 3.28)
    m.E((0.44, 0.3, 0.3), (0, 3.28, zn - 0.08), "#41507e")
    m.E((0.14, 0.07, 0.05), (-0.07, 3.36, zn - 0.23), WHITE, tr=0.3)
    # mouth: big happy grin with two little fangs
    zm = zf(0, 2.95)
    m.E((0.86, 0.48, 0.3), (0, 2.94, zm + 0.06), MOUTH)
    m.E((0.5, 0.22, 0.2), (0, 2.83, zm - 0.03), TONGUE)
    for sd in (-1, 1):
        m.E((0.13, 0.2, 0.1), (sd * 0.24, 2.82, zm - 0.06), WHITE)
    # blush + sauce smear on the cheek
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.48, 0.4), F_C, F_R, fdir(F_C, F_R, sd * 0.86, 3.12), BLUSH, sink=-0.03, tr=0.25)
    if not mega:
        decal(m, "E", (0.26, 0.08, 0.16), F_C, F_R, fdir(F_C, F_R, 0.52, 2.93), SAUCE, spin=-20, sink=-0.02)
    # little curled horns
    for sd in (-1, 1):
        m.seg((sd * 0.85, 4.55, -0.05), (sd * 1.22, 5.0, 0.05), 0.32, HORN, kind="E")
        m.seg((sd * 1.22, 5.0, 0.05), (sd * 1.14, 5.28, -0.1), 0.2, HORN, kind="E")
    # cheek fluff (mane)
    for sd in (-1, 1):
        m.seg((sd * 1.3, 3.45, -0.4), (sd * 1.82, 3.12, -0.32), 0.52, FUR, kind="E", paint=True)
        m.seg((sd * 1.25, 3.0, -0.3), (sd * 1.72, 2.66, -0.18), 0.46, FUR, kind="E", paint=True)
    # shaggy fur hem around the lower body + two tufts on the back
    yb = 0.78
    k = math.sqrt(1 - ((yb - B_C[1]) / (B_R[1] / 2)) ** 2)
    rx, rz = B_R[0] / 2 * k, B_R[2] / 2 * k
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        x, z = math.cos(a) * rx, B_C[2] + math.sin(a) * rz
        out = _norm((math.cos(a), 0, math.sin(a)))
        p0 = (x - out[0] * 0.2, yb + 0.22, z - out[2] * 0.2)
        p1 = (x + out[0] * 0.1, yb - 0.22, z + out[2] * 0.1)
        m.seg(p0, p1, 0.68, FUR2 if i % 2 else FUR, kind="E", paint=True)
    for (dx, dy, sp) in ((-0.5, -0.2, 25), (0.5, -0.25, -25), (0.0, 0.25, 0)):
        decal(m, "E", (0.7, 0.34, 1.05), H_C, H_R, (dx, dy, 1), FUR, spin=sp, sink=0.04, paint=True)
    # big fluffy feet with toes and claws
    for sd in (-1, 1):
        x, z = sd * 0.82, -0.75
        m.E((1.05, 0.6, 1.35), (x, 0.3, z), FUR, paint=True)
        m.E((0.86, 0.12, 1.12), (x, 0.06, z + 0.02), PAD)
        for t in (-1, 0, 1):
            tx = x + t * 0.3
            m.E((0.34, 0.3, 0.34), (tx, 0.2, z - 0.6), FUR, paint=True)
            m.E((0.11, 0.1, 0.15), (tx, 0.16, z - 0.8), CLAW)


def right_arm(m):
    """Raised right arm; returns the paw centre (it grips a vertical handle)."""
    paw = (2.12, 2.5, -1.05)
    m.seg((1.5, 2.65, -0.05), paw, 0.95, FUR, kind="E", paint=True)
    m.seg((1.95, 2.45, -0.45), (2.4, 2.08, -0.38), 0.42, FUR, kind="E", paint=True)
    m.E((0.8, 0.75, 0.8), paw, FUR, paint=True)
    return paw


def napkin(m):
    """Triangular checkered napkin tucked under the chin (two wedges = an upside-down triangle)."""
    top, tip, hw = (0, 2.5, -1.42), (0, 1.08, -1.46), 0.88
    down = _norm([tip[i] - top[i] for i in range(3)])
    L = math.sqrt(sum((tip[i] - top[i]) ** 2 for i in range(3)))
    mid = [(top[i] + tip[i]) / 2 for i in range(3)]
    for sd in (-1, 1):
        zl = (-sd, 0, 0)
        xa = _cross(down, zl)
        m.add("W", (0.1, L, hw), (sd * hw / 2, mid[1], mid[2]), CHECK, euler(xa, down), m="Fabric")
    m.E((hw * 2 + 0.06, 0.2, 0.24), (0, top[1] + 0.02, top[2] + 0.04), CHECK, m="Fabric")   # rolled top edge
    for (x, y) in ((-0.56, 2.3), (0.0, 2.3), (0.56, 2.3), (-0.27, 1.95), (0.27, 1.95), (0.0, 1.6)):
        t = (top[1] - y) / (top[1] - tip[1])
        z = top[2] + (tip[2] - top[2]) * t - 0.06
        m.B((0.26, 0.26, 0.05), (x, y, z), WHITE, m="Fabric")


def fork_stage1(m, paw):
    x, z = paw[0], paw[2] - 0.1
    m.C(2.55, 0.16, (x, 2.8, z), SILVER, axis="y", m="Metal")
    m.E(0.22, (x, 1.52, z), SILVER, m="Metal")
    m.B((0.46, 0.26, 0.1), (x, 4.15, z), SILVER, m="Metal")
    for t in (-1.5, -0.5, 0.5, 1.5):
        m.B((0.07, 0.55, 0.07), (x + t * 0.11, 4.5, z), SILVER, m="Metal")
    # spaghetti twirl around the tines
    for k, (dy, w, col) in enumerate(((4.36, 0.88, PASTA), (4.56, 0.96, PASTA2), (4.76, 0.8, PASTA))):
        m.E((w, 0.26, w), (x + (0.03 if k % 2 else -0.03), dy, z), col, (0, 0, (k - 1) * 8))
    for (ox, oz, L) in ((-0.3, -0.25, 0.75), (0.32, -0.15, 0.55), (0.05, 0.3, 0.65)):
        m.seg((x + ox, 4.35, z + oz), (x + ox * 1.15, 4.35 - L, z + oz * 1.1), 0.07, PASTA, kind="E")
    m.E((0.62, 0.22, 0.62), (x, 4.9, z), SAUCE)
    m.E(0.56, (x, 5.12, z), MEAT)
    m.E((0.26, 0.05, 0.14), (x + 0.08, 5.4, z - 0.02), BASIL, (0, 30, 12))


def left_arm_belly(m):
    m.seg((-1.6, 2.55, -0.1), (-1.25, 1.85, -1.25), 0.92, FUR, kind="E", paint=True)
    m.seg((-1.85, 2.2, -0.45), (-2.2, 1.85, -0.4), 0.4, FUR, kind="E", paint=True)
    m.E((0.78, 0.72, 0.7), (-1.05, 1.75, -1.42), FUR, paint=True)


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


def mustache(m):
    y = 3.1
    m.E((0.42, 0.22, 0.24), (0, y, zf(0, y) - 0.06), FUR)
    for sd in (-1, 1):
        p0 = (sd * 0.12, y, zf(0.12, y) - 0.08)
        p1 = (sd * 0.55, y - 0.08, zf(0.55, y - 0.08) - 0.05)
        p2 = (sd * 0.72, y + 0.14, zf(0.72, y + 0.14) - 0.03)
        m.seg(p0, p1, 0.26, FUR, kind="E")
        m.seg(p1, p2, 0.16, FUR2, kind="E")


def giant_fork(m, paw):
    x, z = paw[0] + 0.1, paw[2] - 0.12
    m.C(5.1, 0.28, (x, 2.65, z), SILVER, axis="y", m="Metal")
    for y in (1.2, 4.1):
        m.C(0.22, 0.36, (x, y, z), GOLDC, axis="y", m="Metal")
    for y in (0.7, 3.2):
        m.C(0.12, 0.34, (x, y, z), FROST, axis="y", m="Neon")
    m.B((0.95, 0.5, 0.22), (x, 5.35, z), GOLDC, m="Metal")
    m.E((0.26, 0.3, 0.12), (x, 5.35, z - 0.13), FROST, m="Neon")
    for t in (-1.5, -0.5, 0.5, 1.5):
        m.B((0.12, 1.1, 0.12), (x + t * 0.24, 6.1, z), SILVER, m="Metal")
    for k, (dy, w, col) in enumerate(((5.8, 1.6, PASTA), (6.1, 1.72, PASTA2), (6.4, 1.58, PASTA), (6.66, 1.3, PASTA2))):
        m.E((w, 0.36, w), (x + (0.05 if k % 2 else -0.05), dy, z), col, (0, 0, (k - 1.5) * 6))
    for (ox, oz, L) in ((-0.62, -0.3, 1.1), (0.6, -0.25, 0.85), (0.15, 0.55, 1.0), (-0.3, 0.5, 0.7)):
        m.seg((x + ox, 5.8, z + oz), (x + ox * 1.12, 5.8 - L, z + oz * 1.1), 0.1, PASTA, kind="E")
    m.E((1.15, 0.34, 1.15), (x, 6.86, z), SAUCE)
    m.E((0.32, 0.4, 0.26), (x - 0.45, 6.65, z - 0.35), SAUCE)
    m.E(0.98, (x, 7.25, z), MEAT)
    for sd in (-1, 1):
        m.E((0.42, 0.06, 0.22), (x + sd * 0.16, 7.72, z - 0.04), BASIL, (0, sd * 35, sd * 14))


def left_arm_spoon(m):
    """Left paw raised with a wooden spoon full of sauce."""
    paw = (-2.15, 3.0, -0.95)
    m.seg((-1.55, 2.62, -0.1), paw, 0.92, FUR, kind="E", paint=True)
    m.seg((-1.9, 2.42, -0.4), (-2.3, 2.1, -0.35), 0.42, FUR, kind="E", paint=True)
    m.E((0.78, 0.74, 0.74), paw, FUR, paint=True)
    p0, p1 = (-2.2, 2.6, -1.0), (-2.35, 4.25, -1.25)
    m.seg(p0, p1, 0.13, "#c68a4e", m="Wood")
    d = _norm([p1[i] - p0[i] for i in range(3)])
    bc = [p1[i] + d[i] * 0.28 for i in range(3)]
    m.add("E", (0.62, 0.14, 0.46), bc, "#c68a4e", euler(d, (0, 0, -1)), m="Wood")
    m.add("E", (0.44, 0.1, 0.32), [bc[0], bc[1], bc[2] - 0.05], SAUCE, euler(d, (0, 0, -1)))


def build(stage=1):
    m = Model()
    mega = stage == 2
    yeti(m, mega)
    paw = right_arm(m)
    if not mega:
        napkin(m)
        fork_stage1(m, paw)
        left_arm_belly(m)
        return m
    chef_hat(m)
    mustache(m)
    napkin(m)
    giant_fork(m, paw)
    left_arm_spoon(m)
    m.fx.append("sparkle")
    return m
