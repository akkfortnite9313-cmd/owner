"""NoodleMoo - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby white cow with black patches, a pink snout, long-lashed eyes, curved horns,
pink-lined ears, cloven hooves, a red collar with a golden bell and a tufted tail. She wears an
instant-noodle cup as a hat (noodles spilling over, foil lid peeled back, chopsticks stuck in) and
slurps wavy noodles.
Mega: Ramen Moo - she bathes in a royal red-lacquer ramen bowl with a gold lip and foot ring, front
hooves folded over the rim. Broth with noodles, a naruto swirl, soft-boiled eggs and green onions,
nori sheets behind her, golden chopsticks, steam, a hachimaki headband, gold horn tips and a glowing bell.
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
HOOF, HORN, NOODLE = "#4a3426", "#f3e6c4", "#ffd966"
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


def slurp_noodles(m):
    """Three long wavy noodles dangling from the smile (mid-slurp)."""
    for x0, pts in ((-0.2, ((-0.27, 2.42), (-0.2, 2.06))),
                    (0.02, ((0.08, 2.38), (-0.02, 1.98), (0.06, 1.7))),
                    (0.22, ((0.3, 2.44), (0.24, 2.12)))):
        p = (x0, 2.78, Model.front(SN_C, SN_R, x0, 2.78) + 0.03)
        for j, (xx, yy) in enumerate(pts):
            q = (xx, yy, p[2] - 0.05)
            m.seg(p, q, 0.1, NOODLE)
            m.E(0.1, q, NOODLE)
            p = q


def cow(m, mega):
    m.E(BODY_R, BODY_C, W, paint=True)
    # patches (unpainted, so a Gold or Rainbow cow keeps her spots)
    side_patch(m, 1, 2.55, -0.35, (1.2, 1.3, 1.6))
    if not mega:
        side_patch(m, 1, 2.05, 1.45, (1.0, 1.0, 1.3))
    else:
        side_patch(m, 1, 2.75, 1.35, (0.9, 0.9, 1.1))
    side_patch(m, -1, 2.55, 0.65, (1.2, 1.4, 1.9))
    side_patch(m, -1, 2.95, -0.75, (0.8, 0.8, 0.9))
    top_patch(m, 0.35, 1.25, (1.4, 0.9, 1.4))
    if not mega:
        # legs with cloven hooves (two toes each)
        for (x, z) in LEGS:
            m.E((0.8, 1.6, 0.8), (x, 1.05, z), W, paint=True)
            for k in (-1, 1):
                m.E((0.42, 0.42, 0.84), (x + k * 0.2, 0.21, z - 0.04), HOOF)
        m.E((0.5, 0.62, 0.62), (1.1, 1.3, -0.8), SP)          # patch on one front leg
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
    slurp_noodles(m)


def noodle_cup(m):
    """Stage-1 signature: an instant-noodle cup worn as a hat, noodles spilling over, chopsticks stuck in."""
    tilt = math.radians(-14)                       # leans toward her left ear
    u = (math.sin(-tilt), math.cos(tilt), 0.0)     # cup axis
    side = (math.cos(tilt), math.sin(tilt), 0.0)
    T = (0.08, 4.72, -1.45)

    def P(x, y, z):
        return [T[0] + side[0] * x + u[0] * y, T[1] + side[1] * x + u[1] * y, T[2] + z]

    def cyl(h, d, y, col, mat="SmoothPlastic"):
        m.add("C", (h, d, d), P(0, y, 0), col, euler(u, (0, 0, 1)), m=mat)

    cyl(0.42, 0.74, 0.16, "#fff3dc")                 # cup body
    cyl(0.3, 0.84, 0.5, "#e63946")                   # red top band
    cyl(0.1, 0.62, 0.22, "#ffcf3f")                  # yellow label stripe
    cyl(0.07, 0.9, 0.66, WHITE)                      # rim
    m.add("E", (0.78, 0.3, 0.78), P(0, 0.7, 0), NOODLE, euler(side, u))   # noodle mound
    # noodles spilling over the rim
    for sx, sz in ((0.42, -0.12), (-0.38, -0.18)):
        a = P(sx * 0.9, 0.72, sz)
        b = P(sx * 1.12, 0.48, sz - 0.05)
        c = P(sx * 1.05, 0.26, sz - 0.02)
        m.seg(a, b, 0.11, NOODLE, kind="E")
        m.seg(b, c, 0.11, NOODLE, kind="E")
    # peeled-back foil lid
    lid_c = P(0.0, 0.92, 0.5)
    m.add("C", (0.05, 0.8, 0.8), lid_c, "#ffdf7a", euler((0, 0.45, 1), (1, 0, 0)))
    m.add("C", (0.06, 0.34, 0.34), [lid_c[0], lid_c[1] - 0.03, lid_c[2] - 0.06], "#e63946",
          euler((0, 0.45, 1), (1, 0, 0)))
    # chopsticks
    for a, b in ((P(0.1, 0.6, -0.05), P(0.62, 1.45, 0.12)), (P(-0.05, 0.6, 0.05), P(0.45, 1.5, 0.32))):
        m.seg(a, b, 0.09, "#d9a066")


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
        pts = [(0, 2.85, 2.25), (0.2, 3.4, 2.7), (0.32, 3.95, 2.75)]
    else:
        pts = [(0, 2.95, 2.1), (0.1, 2.55, 2.75), (0.16, 1.95, 2.95)]
    for a, b in zip(pts, pts[1:]):
        m.seg(a, b, 0.16, W, kind="E", paint=True)
    e = pts[-1]
    dy = 0.2 if mega else -0.2
    m.E((0.34, 0.42, 0.34), (e[0], e[1] + dy, e[2]), SP)
    m.E(0.26, (e[0] + 0.12, e[1] + dy * 1.4, e[2] + 0.05), SP)
    m.E(0.24, (e[0] - 0.1, e[1] + dy * 1.3, e[2] - 0.04), SP)


# ------------------------------------------------------------------ Mega: Ramen Moo bathing in a royal ramen bowl
BOWL_Z, BOWL_D, RIM_Y = 0.45, 4.9, 2.3
LACQ, LACQ2 = "#d62828", "#8e1010"


def ramen_bowl(m):
    R = BOWL_D / 2
    m.C(0.42, 2.5, (0, 0.21, BOWL_Z), GOLD, axis="y")                                 # golden foot ring
    m.E((BOWL_D, 2.0, BOWL_D), (0, RIM_Y - 1.0, BOWL_Z), LACQ)                          # rounded bottom
    m.C(1.0, BOWL_D, (0, RIM_Y - 0.5, BOWL_Z), LACQ, axis="y")                          # straight upper wall
    m.C(0.16, BOWL_D + 0.16, (0, RIM_Y, BOWL_Z), GOLD, axis="y")                       # golden lip
    m.C(0.22, BOWL_D + 0.04, (0, RIM_Y - 0.48, BOWL_Z), WHITE, axis="y")               # white band
    m.C(0.05, BOWL_D - 0.1, (0, RIM_Y + 0.06, BOWL_Z), "#f0b04a", axis="y")            # broth
    # gold diamond pattern on the white band
    for i in range(10):
        a = math.radians(i * 36 + 18)
        n = (math.cos(a), 0, math.sin(a))
        pos = (n[0] * (R + 0.03), RIM_Y - 0.48, BOWL_Z + n[2] * (R + 0.03))
        m.add("B", (0.07, 0.2, 0.2), pos, GOLD, (45, -math.degrees(a), 0))
    # soft dark bands just under the lip
    m.C(0.08, BOWL_D + 0.02, (0, RIM_Y - 0.14, BOWL_Z), LACQ2, axis="y")


def front_hooves(m):
    """Front legs folded over the front rim of the bowl, like resting her arms on a bathtub."""
    for sd in (-1, 1):
        a, b = (sd * 0.95, 2.45, -0.95), (sd * 1.15, 2.6, -2.1)
        m.seg(a, b, 0.62, W, kind="E", paint=True)
        for k in (-1, 1):
            m.E((0.3, 0.3, 0.5), (sd * 1.15 + k * 0.15, 2.58, -2.32), HOOF, (25, 0, 0))


def toppings(m):
    y = RIM_Y + 0.09
    # noodles swirling on the broth beside her
    for pts in (((-1.75, -0.9), (-2.0, -0.2), (-1.7, 0.5), (-2.0, 1.2), (-1.6, 1.85)),
                ((1.8, 1.2), (1.55, 1.9), (0.9, 2.3))):
        for a, b in zip(pts, pts[1:]):
            m.seg((a[0], y, a[1]), (b[0], y, b[1]), 0.15, NOODLE, kind="E")
    # naruto fishcake
    m.C(0.12, 0.74, (1.75, y + 0.03, 0.35), WHITE, axis="y")
    m.C(0.13, 0.42, (1.75, y + 0.04, 0.35), "#ff6fa0", axis="y")
    m.C(0.14, 0.16, (1.75, y + 0.05, 0.35), WHITE, axis="y")
    # soft-boiled egg halves at the front corners
    for (x, z, yaw) in ((-1.5, -1.35, 25), (1.55, -1.25, -30)):
        m.E((0.72, 0.42, 0.92), (x, y, z), "#fffaf0", (0, yaw, 0))
        m.E((0.4, 0.14, 0.5), (x, y + 0.19, z), "#ffa51f", (0, yaw, 0))
    # green onion rings
    for (x, z) in ((1.95, -0.45), (-1.25, 2.3), (1.3, 1.65), (-2.05, -1.25), (0.3, -1.85)):
        m.C(0.08, 0.22, (x, y + 0.02, z), "#6ad04a", axis="y")
    # nori sheets standing up behind her like a backrest
    for sd in (-1, 1):
        m.B((0.95, 1.25, 0.06), (sd * 0.75, 2.85, 2.55), "#1e3b2a", (-12, -sd * 18, sd * 6))
    # golden chopsticks stuck in the bowl at the back
    for (a, b) in (((1.25, 2.3, 1.7), (2.0, 4.6, 2.55)), ((1.55, 2.3, 1.45), (2.45, 4.45, 2.1))):
        m.seg(a, b, 0.13, GOLD)
        d = [b[i] - a[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in d))
        tip = [b[i] - d[i] / L * 0.35 for i in range(3)]
        m.seg(tip, b, 0.15, LACQ)
    # steam curling up from the broth
    for (p, s) in (((-1.78, 2.58, 1.95), 0.55), ((-1.92, 2.95, 2.08), 0.46), ((-1.8, 3.27, 2.2), 0.36)):
        m.E((s, s * 0.8, s), p, WHITE, tr=0.45)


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
        noodle_cup(m)
        return m
    ramen_bowl(m)
    front_hooves(m)
    toppings(m)
    headband(m)
    m.fx.append("sparkle")
    return m
