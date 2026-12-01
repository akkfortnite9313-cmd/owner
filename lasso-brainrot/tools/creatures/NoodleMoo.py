"""NoodleMoo - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby white cow with black patches, a pink snout with nostrils, long-lashed eyes,
a forelock, curved horns, pink-lined ears, cloven hooves, a red collar with a golden bell, a
tufted tail - and noodles dangling from her mouth mid-slurp.
Mega: Ramen Moo - she wears a giant ramen bowl as armour: broth with noodles, a naruto swirl,
soft-boiled eggs and green onions, nori sheets rising behind her like a cape, noodles spilling
over the rim, crossed chopsticks, steam, a hachimaki headband and a glowing golden bell.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "NoodleMoo"


# ------------------------------------------------------------------ local surface helpers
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
    if abs(za[0]) > 0.99999:  # gimbal lock (local Z along world X): fold the roll into X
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


def star(m, pos, s, color, normal=(0, 0, -1), mat="Neon"):
    """5-point star (centre disc + 10 half-point wedges) lying on a surface with the given outward normal."""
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

# ------------------------------------------------------------------ design
W, SP, PK, PK2 = "#f7f7f7", "#2a2a30", "#ffb3c7", "#e88aa6"
HOOF, HORN, NOODLE = "#4a3426", "#f3e6c4", "#ffd35c"
BODY_C, BODY_R = (0, 2.3, 0.45), (2.9, 2.4, 4.0)
HEAD_C, HEAD_R = (0, 3.75, -1.85), (2.5, 2.2, 2.2)
SN_C, SN_R = (0, 3.1, -2.8), (1.95, 1.15, 1.0)
LEGS = [(-0.85, -0.75), (0.85, -0.75), (-0.85, 1.5), (0.85, 1.5)]


def side_patch(m, sd, y, z, size, c=BODY_C, r=BODY_R, out=0.08):
    """Black cow patch: an ellipsoid sunk into the body so only a soft cap pokes out on side sd."""
    hx = r[0] / 2 * math.sqrt(max(0.05, 1 - ((y - c[1]) / (r[1] / 2)) ** 2 - ((z - c[2]) / (r[2] / 2)) ** 2))
    m.E(size, (sd * (hx + out - size[0] / 2), y, z), SP)


def top_patch(m, x, z, size, c=BODY_C, r=BODY_R, out=0.08):
    hy = r[1] / 2 * math.sqrt(max(0.05, 1 - ((x - c[0]) / (r[0] / 2)) ** 2 - ((z - c[2]) / (r[2] / 2)) ** 2))
    m.E(size, (x, c[1] + hy + out - size[1] / 2, z), SP)


def smile_on(m, c, r, x, y, w, color=MOUTH):
    for i in range(5):
        t = (i - 2) / 2.0
        d = fdir(c, r, x + t * w / 2, y + t * t * w * 0.18)
        decal(m, "B", (w / 4.0, 0.07, w * 0.1), c, r, d, color, spin=-t * 30, sink=-0.01)


def cow(m, mega):
    m.E(BODY_R, BODY_C, W, paint=True)
    # patches (unpainted, so a Gold or Rainbow cow keeps her spots)
    side_patch(m, 1, 2.55, -0.35, (1.2, 1.3, 1.6))
    side_patch(m, 1, 2.05, 1.45, (1.0, 1.0, 1.3))
    side_patch(m, -1, 2.4, 0.65, (1.2, 1.5, 1.9))
    side_patch(m, -1, 2.95, -0.75, (0.8, 0.8, 0.9))
    top_patch(m, 0.35, 1.25, (1.4, 0.9, 1.4))
    # legs with cloven hooves (two toes each)
    for (x, z) in LEGS:
        m.E((0.8, 1.6, 0.8), (x, 1.05, z), W, paint=True)
        for k in (-1, 1):
            m.E((0.42, 0.42, 0.84), (x + k * 0.2, 0.21, z - 0.04), HOOF)
    # head, face patch, snout, nostrils, smile
    m.E(HEAD_R, HEAD_C, W, paint=True)
    m.E((1.25, 1.05, 1.2), (0.75, 4.25, -2.05), SP)
    m.E(SN_R, SN_C, PK)
    for sd in (-1, 1):
        decal(m, "E", (0.26, 0.1, 0.34), SN_C, SN_R, fdir(SN_C, SN_R, sd * 0.4, 3.18), "#a04a6a", sink=0.02)
    smile_on(m, SN_C, SN_R, 0, 2.8, 0.62)
    # eyes with lashes, blush
    for sd in (-1, 1):
        x = sd * 0.56
        z = Model.front(HEAD_C, HEAD_R, x, 3.98) + 0.07
        m.eye(x, 3.98, z, 0.8, iris="#7a4a22", look=(0, -0.05), lash=True, blink=W)
        decal(m, "C", (0.06, 0.46, 0.46), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 1.0, 3.45), BLUSH, tr=0.2)
    # ears (right one black) with pink insides
    for sd in (-1, 1):
        col = SP if sd > 0 else W
        m.E((0.95, 0.38, 0.58), (sd * 1.45, 4.12, -1.75), col, (0, 0, sd * 25), paint=(sd < 0))
        m.E((0.6, 0.22, 0.36), (sd * 1.47, 4.1, -1.88), PK, (0, 0, sd * 25))
    # curved horns
    tip_col = GOLD if mega else "#fff8e6"
    for sd in (-1, 1):
        m.seg((sd * 0.6, 4.55, -1.7), (sd * 0.88, 4.95, -1.72), 0.28, HORN, kind="E")
        m.seg((sd * 0.88, 4.95, -1.72), (sd * 0.82, 5.22, -1.66), 0.2, tip_col, kind="E")
    # forelock tuft
    m.tuft(0, 4.72, -2.2, W, n=3, size=0.28, spread=0.2, up=(0, 0.55, -0.8))
    # noodles dangling from the mouth (mid-slurp)
    for (x0, pts) in ((-0.2, ((0.07, -0.3, -0.08), (-0.08, -0.32, 0.04))),
                      (0.03, ((-0.07, -0.34, -0.1), (0.08, -0.34, 0.0), (-0.06, -0.3, 0.08))),
                      (0.24, ((0.07, -0.26, -0.06),))):
        p = (x0, 2.8, Model.front(SN_C, SN_R, x0, 2.8) - 0.02)
        for (dx, dy, dz) in pts:
            q = (p[0] + dx, p[1] + dy, p[2] + dz)
            m.seg(p, q, 0.12, NOODLE)
            m.E(0.12, q, NOODLE)
            p = q


def collar_bell(m, mega):
    col = GOLD if mega else "#e63946"
    yc = 2.85
    k = math.sqrt(1 - ((yc - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.08, 0.26, HEAD_R[2] * k + 0.08), (0, yc, HEAD_C[2]), col)
    bc = (0, 2.42, -2.47)
    m.E((0.22, 0.16, 0.1), (0, 2.72, -2.48), "#e0a81e")
    m.E((0.56, 0.6, 0.56), bc, GOLD)
    m.C(0.1, 0.62, (0, bc[1] - 0.25, bc[2]), "#e0a81e", axis="y")
    m.E(0.18, (0, bc[1] - 0.34, bc[2]), "#fff1a8" if mega else "#5a4636", m="Neon" if mega else "SmoothPlastic")


def tail(m, mega):
    if mega:
        pts = [(0, 2.8, 1.95), (0.15, 3.3, 2.45), (0.25, 3.75, 2.55)]
    else:
        pts = [(0, 2.95, 2.1), (0.1, 2.55, 2.75), (0.16, 1.95, 2.95)]
    for a, b in zip(pts, pts[1:]):
        m.seg(a, b, 0.16, W, kind="E", paint=True)
    e = pts[-1]
    dy = 0.2 if mega else -0.2
    m.E((0.34, 0.42, 0.34), (e[0], e[1] + dy, e[2]), SP)
    m.E(0.26, (e[0] + 0.12, e[1] + dy * 1.4, e[2] + 0.05), SP)
    m.E(0.24, (e[0] - 0.1, e[1] + dy * 1.3, e[2] - 0.04), SP)


# ------------------------------------------------------------------ Mega: ramen bowl armour
BOWL_Y0, BOWL_TOP, BOWL_D, BOWL_Z = 1.85, 2.55, 4.6, 0.45


def ramen_bowl(m):
    red, red2 = "#d62828", "#a51818"
    m.C(BOWL_TOP - BOWL_Y0, BOWL_D, (0, (BOWL_Y0 + BOWL_TOP) / 2, BOWL_Z), red, axis="y")
    m.E((BOWL_D, 1.4, BOWL_D), (0, BOWL_Y0, BOWL_Z), red)
    m.C(0.12, BOWL_D + 0.12, (0, BOWL_TOP - 0.04, BOWL_Z), GOLD, axis="y")           # golden lip
    m.C(0.12, BOWL_D + 0.04, (0, 2.18, BOWL_Z), WHITE, axis="y")                     # white band
    for i in range(8):                                                                # band pattern
        a = math.radians(i * 45 + 22)
        m.E((0.22, 0.22, 0.12), (math.cos(a) * (BOWL_D / 2 + 0.03), 2.18, BOWL_Z + math.sin(a) * (BOWL_D / 2 + 0.03)),
            red2, (0, -math.degrees(a) + 90, 0))
    m.C(0.05, BOWL_D - 0.25, (0, BOWL_TOP + 0.01, BOWL_Z), "#f2b54d", axis="y")      # broth


def toppings(m):
    y = BOWL_TOP + 0.04
    # noodles swirling on the broth
    for (pts) in (((1.55, -1.3), (1.85, -0.6), (1.6, 0.1), (1.9, 0.8)),
                  ((-1.6, 0.6), (-1.9, 1.3), (-1.55, 1.95)),
                  ((-0.9, 2.3), (-0.2, 2.62), (0.6, 2.45))):
        for a, b in zip(pts, pts[1:]):
            m.seg((a[0], y, a[1]), (b[0], y, b[1]), 0.13, NOODLE, kind="E")
    # naruto swirl
    m.C(0.12, 0.72, (1.4, y + 0.02, 1.7), WHITE, axis="y")
    m.C(0.13, 0.4, (1.4, y + 0.03, 1.7), "#ff6fa0", axis="y")
    m.C(0.14, 0.16, (1.4, y + 0.04, 1.7), WHITE, axis="y")
    # soft-boiled egg halves
    for (x, z, yaw) in ((-1.55, -0.85, 20), (0.95, -1.25, -30)):
        m.E((0.75, 0.45, 0.95), (x, y, z), "#fffaf0", (0, yaw, 0))
        m.E((0.4, 0.14, 0.5), (x, y + 0.2, z), "#ffa51f", (0, yaw, 0))
    # green onion rings
    for (x, z) in ((1.15, 0.65), (-1.2, 1.75), (1.75, 1.15), (-1.85, -0.2)):
        m.C(0.08, 0.2, (x, y + 0.02, z), "#6ad04a", axis="y")
    # nori sheets rising behind like a cape
    for sd in (-1, 1):
        m.B((0.85, 1.05, 0.06), (sd * 0.55, 2.95, 2.4), "#1e3b2a", (-14, sd * 14, 0))
    # crossed chopsticks behind
    for (a, b) in (((-1.3, 2.4, 1.8), (-0.2, 5.0, 2.55)), ((-0.5, 2.4, 2.1), (-1.75, 4.9, 2.6))):
        m.seg(a, b, 0.12, "#c1121f")
        d = [b[i] - a[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in d))
        tip = [b[i] - d[i] / L * 0.2 for i in range(3)]
        m.seg(tip, b, 0.13, GOLD)
    # noodles spilling over the back rim and draping down the side of the bowl (noodle cape)
    R = BOWL_D / 2 + 0.07
    for (th0, wig) in ((68, 5), (92, -5), (116, 5)):
        ys = (2.62, 2.3, 2.0, 1.72, 1.42)
        pts = []
        for j, yy in enumerate(ys):
            th = math.radians(th0 + (wig if j % 2 else -wig) * 0.6)
            rr = R if yy >= BOWL_Y0 else (BOWL_D / 2) * math.sqrt(max(0.0, 1 - ((BOWL_Y0 - yy) / 0.7) ** 2)) + 0.07
            pts.append((math.cos(th) * rr, yy, BOWL_Z + math.sin(th) * rr))
        for a, b in zip(pts, pts[1:]):
            m.seg(a, b, 0.15, NOODLE)
    # steam curling up from the broth
    for (p, s) in (((-1.55, 3.0, 0.2), 0.55), ((-1.78, 3.38, 0.08), 0.44), ((-1.6, 3.72, -0.02), 0.34)):
        m.E((s, s * 0.8, s), p, WHITE, tr=0.5)


def headband(m):
    yb = 4.5
    k = math.sqrt(1 - ((yb - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.08, 0.26, HEAD_R[2] * k + 0.08), (0, yb, HEAD_C[2]), "#e63946", m="Fabric")
    p, n = surf(HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, 0, yb + 0.02))
    m.add("C", (0.08, 0.42, 0.42), [p[i] + n[i] * 0.06 for i in range(3)], WHITE, euler(n, (0, 1, 0)))
    m.add("C", (0.09, 0.24, 0.24), [p[i] + n[i] * 0.08 for i in range(3)], "#ff6fa0", euler(n, (0, 1, 0)))
    # knot tails at the back
    m.seg((0.1, yb, HEAD_C[2] + 0.75), (0.45, yb - 0.4, HEAD_C[2] + 1.2), 0.16, "#e63946", kind="E", m="Fabric")
    m.seg((-0.1, yb, HEAD_C[2] + 0.75), (-0.4, yb - 0.5, HEAD_C[2] + 1.15), 0.16, "#e63946", kind="E",
          m="Fabric")


def build(stage=1):
    m = Model()
    mega = stage == 2
    cow(m, mega)
    collar_bell(m, mega)
    tail(m, mega)
    if not mega:
        return m
    ramen_bowl(m)
    toppings(m)
    headband(m)
    m.fx.append("sparkle")
    return m
