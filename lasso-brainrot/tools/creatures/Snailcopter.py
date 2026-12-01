"""Snailcopter - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby sky-blue snail whose spiral pastel shell carries a little helicopter rotor (and a
tiny tail rotor on the tip of its tail), with big eyes on wobbly eye stalks and a happy grin.
Mega: Jet Snailcopter - an indigo, hot-pink and gold "night jet" shell with a glowing racing stripe,
twin jet pods with neon thrusters, swept wings with navigation lights, a coaxial twin turbo rotor,
gold pilot goggles and a flying pink scarf.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Snailcopter"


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
BODY, BELLY, SPOT = "#7fd0ff", "#c9ecff", "#58b4ee"
PINK, LAV, BUTTER = "#ff9ccc", "#a98bff", "#ffe08a"
FOOT_C, FOOT_R = (0, 0.55, 0.5), (2.3, 1.1, 5.0)
HEAD_C, HEAD_R = (0, 1.6, -1.45), (2.2, 2.6, 2.0)
SHELL_C, SHELL_R = (0, 2.55, 0.95), (2.1, 3.0, 3.0)


def snail(m, mega):
    # foot, a tail tip that flicks up, and a chubby head
    m.E(FOOT_R, FOOT_C, BODY, paint=True)
    m.E((0.9, 0.55, 1.3), (0, 0.32, 3.0), BODY, paint=True)
    m.seg((0, 0.4, 3.3), (0, 1.0, 3.6), 0.24, BODY, kind="E", paint=True)
    m.E(HEAD_R, HEAD_C, BODY, paint=True)
    # spots along the foot
    for sd in (-1, 1):
        for d, s in (((sd, 0.35, -0.1), 0.3), ((sd, 0.2, 0.42), 0.26)):
            decal(m, "C", (0.06, s, s), FOOT_C, FOOT_R, d, SPOT, paint=True)


def face(m, mega):
    # eye stalks with joints, eye balls and big eyes
    for sd in (-1, 1):
        base, tip = (sd * 0.42, 2.55, -1.55), (sd * 0.72, 3.55, -1.85)
        m.seg(base, tip, 0.3, BODY, kind="E", paint=True)
        d = [tip[i] - base[i] for i in range(3)]
        for t in (0.42, 0.72):
            p = [base[i] + d[i] * t for i in range(3)]
            m.add("E", (0.38, 0.1, 0.38), p, BELLY, euler(_cross(d, (0, 0, 1)), d), paint=True)
        bc = (sd * 0.75, 3.78, -1.9)
        m.E((0.92, 0.92, 0.76), bc, BODY, paint=True)
        m.eye(bc[0], bc[1], bc[2] - 0.38 + 0.12, 0.8, iris="#5b3fd1", look=(0, -0.1), blink=BODY)
    # lower feelers
    for sd in (-1, 1):
        a, b = (sd * 0.45, 1.05, -2.2), (sd * 0.72, 0.78, -2.72)
        m.seg(a, b, 0.22, BODY, kind="E", paint=True)
        m.E(0.26, b, BODY, paint=True)
    # happy open grin, blush
    zf = Model.front(HEAD_C, HEAD_R, 0, 1.72)
    m.open_mouth(0, 1.72, zf, 0.86)
    m.B((0.16, 0.13, 0.06), (0, 1.9, zf - 0.13), WHITE)   # one goofy tooth
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.52, 0.52), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.8, 1.95), BLUSH, tr=0.2)
        for fx, fy in ((0.66, 2.16), (0.9, 2.2), (0.78, 2.08)):
            decal(m, "E", (0.08, 0.05, 0.08), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * fx, fy), "#3d8fc4",
                  sink=-0.03)


WHORLS = [((0.3, 2.55, 0.95), (1.75, 2.6, 2.6)), ((0.56, 2.82, 1.18), (1.42, 1.8, 1.8)),
          ((0.8, 3.0, 1.34), (1.12, 1.1, 1.1)), ((1.18, 3.1, 1.44), (0.5, 0.46, 0.46))]


def shell(m, base, w1, w2, w3, apex, mat="SmoothPlastic", dots=True):
    """Shell with eccentric whorls on both sides (each smaller one shifted up and back = spiral)."""
    m.E(SHELL_R, SHELL_C, base, m=mat, paint=True)
    cols = (w1, w2, w3, apex)
    for sd in (-1, 1):
        for (c, r), col in zip(WHORLS, cols):
            m.E(r, (sd * c[0], c[1], c[2]), col, m=mat)
        if dots:
            # a dotted spiral line winding in toward the apex
            for k in range(7):
                t = k / 7.0
                ang = math.radians(150 + t * 330)
                rr = 1.15 - t * 0.7
                cy, cz = 2.55 + t * 0.5, 0.95 + t * 0.45
                y = cy + math.sin(ang) * rr
                z = cz + math.cos(ang) * rr
                for (wc, wr) in WHORLS[2::-1]:
                    q = ((y - wc[1]) / (wr[1] / 2)) ** 2 + ((z - wc[2]) / (wr[2] / 2)) ** 2
                    if q < 0.82:
                        x = sd * (wc[0] + wr[0] / 2 * math.sqrt(1 - q))
                        m.E(0.16, (x, y, z), WHITE)
                        break


def rotor(m, mega):
    hub_y = 4.62
    m.C(0.14, 0.58, (0, 4.05, 0.95), GOLD, axis="y")
    m.C(0.58 if not mega else 1.0, 0.18, (0, 4.32 if not mega else 4.53, 0.95), "#aab3c5", axis="y")
    m.E((0.46, 0.32, 0.46), (0, hub_y, 0.95), "#ffd23f")
    levels = [(hub_y, 0)] if not mega else [(hub_y, 0), (hub_y + 0.42, 45)]
    if mega:
        m.E((0.4, 0.28, 0.4), (0, hub_y + 0.42, 0.95), "#ffd23f")
        m.E((0.26, 0.26, 0.26), (0, hub_y + 0.6, 0.95), "#3dfcff", m="Neon")
    else:
        m.E(0.22, (0, hub_y + 0.16, 0.95), "#ff7a8a")
    L = 4.2 if not mega else 4.1
    for (yy, off) in levels:
        for yaw in (25 + off, 115 + off):
            a = math.radians(yaw)
            m.B((L, 0.07, 0.36), (0, yy, 0.95), "#f4f6fb", (0, yaw, 0))
            for sd in (-1, 1):
                p = (sd * math.cos(a) * (L / 2 - 0.25), yy + 0.005, 0.95 - sd * math.sin(a) * (L / 2 - 0.25))
                if mega:
                    m.B((0.5, 0.09, 0.4), p, "#3dfcff" if off == 0 else "#ff7ac8", (0, yaw, 0), m="Neon")
                else:
                    m.B((0.5, 0.09, 0.4), p, "#ff7a8a", (0, yaw, 0))


def tail_rotor(m):
    hub = (0.14, 1.06, 3.62)
    m.E(0.22, hub, "#ffd23f")
    for rx in (25, 115):
        m.B((0.05, 0.95, 0.15), (0.2, hub[1], hub[2]), "#f4f6fb", (rx, 0, 0))
    m.E(0.12, (0.26, hub[1], hub[2]), "#ff7a8a")


# ------------------------------------------------------------------ Mega pieces
def goggles(m):
    # pilot goggles pushed up on the forehead: leather strap around the head, two glass lenses
    k = math.sqrt(1 - ((2.35 - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.1, 0.24, HEAD_R[2] * k + 0.1), (0, 2.35, HEAD_C[2]), "#6a3fb8", (8, 0, 0))
    for sd in (-1, 1):
        p, n = surf(HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.42, 2.42))
        m.add("C", (0.22, 0.62, 0.62), [p[i] + n[i] * 0.06 for i in range(3)], "#ffc61a", euler(n, (0, 1, 0)))
        m.add("C", (0.12, 0.48, 0.48), [p[i] + n[i] * 0.15 for i in range(3)], "#7fe9ff", euler(n, (0, 1, 0)),
              m="Glass")
        m.add("E", (0.14, 0.05, 0.08), [p[i] + n[i] * 0.22 + (0.08, 0.1, 0)[i] for i in range(3)], WHITE,
              euler(n, (0, 1, 0)), m="Neon")
    pc = fdir(HEAD_C, HEAD_R, 0, 2.45)
    decal(m, "B", (0.3, 0.12, 0.12), HEAD_C, HEAD_R, pc, "#ffc61a", sink=-0.04)


def scarf(m):
    red, red2 = "#ff4fa3", "#d6307f"
    k = math.sqrt(1 - ((1.05 - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    m.E((HEAD_R[0] * k + 0.25, 0.42, HEAD_R[2] * k + 0.25), (0, 1.05, HEAD_C[2] + 0.05), red, m="Fabric")
    # knot and two tails flying back along the side
    m.E((0.42, 0.36, 0.36), (0.78, 1.05, -2.0), red2, m="Fabric")
    m.add("E", (1.35, 0.42, 0.12), (1.18, 1.25, -1.2), red, euler((0.4, 0.3, 1), (0, 1, -0.3)), m="Fabric")
    m.add("E", (1.15, 0.36, 0.12), (1.42, 1.32, -0.15), red2, euler((0.15, -0.15, 1), (0, 1, 0.15)), m="Fabric")


def jets(m):
    pod, dark = "#f4f6fb", "#3a3f55"
    for sd in (-1, 1):
        x, y, z0, z1 = sd * 1.35, 1.95, 0.35, 2.35
        zc = (z0 + z1) / 2
        m.C(z1 - z0, 0.78, (x, y, zc), pod, axis="z")
        m.C(0.18, 0.86, (x, y, z0 - 0.02), GOLD, axis="z")                       # intake lip
        m.C(0.08, 0.6, (x, y, z0 - 0.1), dark, axis="z")                        # intake
        m.C(0.3, 0.66, (x, y, z1 + 0.1), "#4b2bc4", axis="z")                    # nozzle
        m.E((0.56, 0.56, 1.1), (x, y, z1 + 0.62), "#3dfcff", m="Neon", tr=0.15)  # thruster glow
        m.E((0.3, 0.3, 0.7), (x, y, z1 + 0.42), WHITE, m="Neon")
        m.seg((sd * 0.75, 2.2, zc), (x, y, zc), 0.26, pod)                       # pylon
        m.C(0.12, 0.82, (x, y, zc + 0.35), "#ff7ac8", axis="z")                  # pod stripe
        # swept-back wing from the pod, pink tip, fin and navigation light at the tip
        root, tip = (x + sd * 0.3, y + 0.12, zc - 0.2), (sd * 2.6, y + 0.28, zc + 0.55)
        d = [tip[i] - root[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in d))
        mid = [(root[i] + tip[i]) / 2 for i in range(3)]
        m.add("B", (L, 0.1, 0.62), mid, pod, euler(d, (0, 1, 0)))
        tp = [root[i] + d[i] * 0.86 for i in range(3)]
        m.add("B", (L * 0.3, 0.12, 0.64), tp, "#ff7ac8", euler(d, (0, 1, 0)))
        m.add("W", (0.08, 0.42, 0.46), (tip[0], tip[1] + 0.25, tip[2] + 0.05), "#ff7ac8", (0, 0, 0))
        m.E(0.22, (tip[0] + sd * 0.04, tip[1], tip[2] - 0.2), "#ff3d5a" if sd < 0 else "#3dff7a", m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    snail(m, mega)
    face(m, mega)
    tail_rotor(m)
    if not mega:
        shell(m, LAV, PINK, LAV, PINK, BUTTER)
        m.E((0.2, SHELL_R[1] + 0.05, SHELL_R[2] + 0.05), SHELL_C, BUTTER)   # ridge along the shell
        rotor(m, False)
        return m

    # ---------------------------------------------------------------- Mega: Jet Snailcopter
    shell(m, "#4b2bc4", "#ff5fb8", "#6d48ec", "#ffc61a", "#3dfcff", dots=False)
    m.E((0.16, SHELL_R[1] + 0.06, SHELL_R[2] + 0.06), SHELL_C, "#3dfcff", m="Neon")   # racing stripe
    rotor(m, True)
    jets(m)
    goggles(m)
    scarf(m)
    m.fx.append("sparkle")
    return m
