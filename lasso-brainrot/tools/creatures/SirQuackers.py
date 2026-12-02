"""SirQuackers - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a plump white duck who plays knight: a folded blue paper hat with a red feather, a wooden
toy sword, a saucepan lid as a shield, a polka-dot bowtie and a medal; layered wing feathers, beak
with nostrils, upturned tail, webbed feet.
Mega: Sir Quackers in shining armour - the toys became real: a steel helm (coif, gold brow band and
nasal guard, glowing gem) with a red and white feather plume, a breastplate with a blue heraldic
panel, pauldrons, greaves with spurs, a glowing knight sword with a tassel, a blue and gold kite
shield and a gold bowtie.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "SirQuackers"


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
W, W2, CREAM = "#fbfbfb", "#e3e7ef", "#ffefcf"
OR, OR2, OR3 = "#ff9a1f", "#e07d10", "#ffb347"
STEEL, STEEL2, GOLDC = "#a3b4d4", "#7f92b8", "#ffc61a"
BODY_C, BODY_R = (0, 1.8, 0.3), (3.0, 2.6, 3.4)
HEAD_C, HEAD_R = (0, 3.6, -0.65), (2.3, 2.2, 2.2)


def duck(m, mega):
    m.E(BODY_R, BODY_C, W, paint=True)
    if not mega:
        m.E((2.2, 1.8, 1.2), (0, 1.55, -0.85), CREAM, paint=True)      # fluffy belly
    m.E(HEAD_R, HEAD_C, W, paint=True)
    # beak: upper bill, lower bill, nail, nostrils
    m.E((1.45, 0.46, 1.28), (0, 3.25, -1.9), OR)
    m.E((1.1, 0.32, 0.95), (0, 3.08, -1.8), OR2)
    m.E((0.36, 0.12, 0.16), (0, 3.33, -2.43), OR3)
    m.sym(lambda sd: m.E((0.1, 0.06, 0.14), (sd * 0.18, 3.445, -2.12), "#a8520a"))
    # eyes, brows, blush
    for sd in (-1, 1):
        x = sd * 0.5
        z = Model.front(HEAD_C, HEAD_R, x, 3.9) + 0.07
        m.eye(x, 3.9, z, 0.74, iris="#1f6fe0", look=(0, -0.05), blink=W)
        ang = -sd * 12 if mega else sd * 8
        decal(m, "E", (0.42, 0.08, 0.11), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.56, 4.42), BLACK, spin=ang,
              sink=-0.01)
        decal(m, "C", (0.06, 0.46, 0.46), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, sd * 0.86, 3.38), BLUSH, tr=0.2)
    if not mega:
        # feather cowlick at the back of the head
        m.seg((0.0, 4.3, 0.2), (0.12, 4.78, 0.58), 0.2, W, kind="E", paint=True)
        m.seg((0.05, 4.2, 0.3), (-0.2, 4.58, 0.75), 0.17, W, kind="E", paint=True)
    # perky upturned tail: a base, a pointed tip and two flat side feathers
    m.E((1.15, 0.65, 1.0), (0, 2.4, 1.95), W, (-32, 0, 0), paint=True)
    m.E((0.62, 0.4, 1.0), (0, 2.85, 2.3), W, (-55, 0, 0), paint=True)
    for sd in (-1, 1):
        d = (sd * 0.45, 0.55, 0.7)
        m.add("E", (1.0, 0.14, 0.42), (sd * 0.42, 2.62, 2.2), W2, euler(d, (0, 0.6, -0.5)), paint=True)
    # legs + webbed feet (palm + three toes)
    for sd in (-1, 1):
        x = sd * 0.6
        m.seg((x, 0.85, 0.3), (x, 0.12, 0.15), 0.26, OR)
        m.E((0.6, 0.16, 0.55), (x, 0.08, 0.05), OR)
        for k in (-1, 0, 1):
            a = math.radians(k * 28)
            m.E((0.24, 0.14, 0.62), (x + math.sin(a) * 0.32, 0.07, -0.18 - math.cos(a) * 0.3), OR, (0, -k * 28, 0))


def wings(m, right_to, left_to=None, left_color=W):
    """Right wing reaches forward to right_to (it holds the sword); left wing rests or reaches left_to."""
    def wing(sd, frm, to, col):
        d = [to[i] - frm[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in d))
        mid = [(frm[i] + to[i]) / 2 for i in range(3)]
        m.add("E", (L + 0.35, 1.25, 0.46), mid, col, euler(d, (0, 1, 0)), paint=True)
        # three layered primary feathers at the back end
        for k in range(3):
            m.E((0.18, 0.4, 1.0), (sd * (abs(frm[0]) + 0.05), frm[1] - 0.25 - k * 0.22, frm[2] + 0.35 + k * 0.06),
                (W, "#eef0f6", W2)[k], (k * 12 - 8, 0, sd * 10), paint=True)
    wing(1, (1.5, 2.15, 1.05), right_to, W)
    if left_to:
        wing(-1, (-1.5, 2.15, 1.05), left_to, W)
    else:
        m.E((0.5, 1.55, 2.2), (-1.52, 1.85, 0.45), W, (0, 0, -12), paint=True)
        for k in range(3):
            m.E((0.18, 0.4, 1.0), (-1.55, 1.6 - k * 0.22, 1.45 + k * 0.06), (W, "#eef0f6", W2)[k],
                (k * 12 - 8, 0, -10), paint=True)


def bowtie(m, z, col="#e63946", knot="#b81d2b", dots=True, glow=False):
    for sd in (-1, 1):
        m.E((0.62, 0.46, 0.26), (sd * 0.34, 2.6, z), col, (0, sd * 8, sd * 12))
        if dots:
            m.E((0.11, 0.11, 0.05), (sd * 0.42, 2.67, z - 0.12), WHITE)
            m.E((0.09, 0.09, 0.05), (sd * 0.27, 2.52, z - 0.125), WHITE)
    m.E((0.26, 0.3, 0.24), (0, 2.6, z - 0.08), knot, m="Neon" if glow else "SmoothPlastic")


def medal(m):
    m.B((0.14, 0.42, 0.05), (-0.07, 2.3, -1.36), "#2b59d9", (0, 0, -12))
    m.B((0.14, 0.42, 0.05), (0.07, 2.3, -1.365), "#e63946", (0, 0, 12))
    p, n = surf(BODY_C, BODY_R, fdir(BODY_C, BODY_R, 0, 2.0))
    m.add("C", (0.08, 0.44, 0.44), [p[i] + n[i] * 0.12 for i in range(3)], GOLDC, euler(n, (0, 1, 0)))
    m.add("C", (0.06, 0.26, 0.26), [p[i] + n[i] * 0.16 for i in range(3)], "#ffe680", euler(n, (0, 1, 0)))


def paper_hat(m):
    """Folded blue paper 'knight' hat perched on the head, tilted toward +X, with a red feather and a sticker."""
    t = math.radians(-10)
    u = (-math.sin(t), math.cos(t), 0.0)
    side = (math.cos(t), math.sin(t), 0.0)
    base = (0.1, 4.6, -0.62)

    def P(x, y, z=0.0):
        return [base[0] + side[0] * x + u[0] * y, base[1] + side[1] * x + u[1] * y, base[2] + z]
    paper, band = "#4f9dff", "#9fd0ff"
    for sd in (-1, 1):
        # one half of the triangle (Roblox wedge: tall side toward the centre line, slope going down outward)
        m.add("W", (0.46, 1.25, 0.95), P(sd * 0.475, 0.72), paper, euler((0, 0, sd), u))
    m.add("B", (2.0, 0.32, 0.6), P(0, 0.08), band, euler(side, u))                      # folded band
    m.add("B", (0.06, 1.2, 0.47), P(0, 0.72), "#3a86e8", euler(side, u))                  # centre fold line
    m.add("C", (0.06, 0.34, 0.34), P(0.38, 0.62, -0.25), "#ffd84a", euler((0, 0, -1), u))  # gold sticker
    # red feather tucked into the band
    a, b, c = P(-0.78, 0.15, 0.1), P(-1.05, 0.85, 0.32), P(-1.2, 1.3, 0.52)
    m.seg(a, b, 0.2, "#e63946", kind="E", m="Fabric")
    m.seg(b, c, 0.16, "#ff6b6b", kind="E", m="Fabric")


def pot_lid(m, c, n):
    """Saucepan lid used as a toy shield (held by the left wing)."""
    n = _norm(n)
    m.add("C", (0.1, 1.28, 1.28), c, "#c3ccd8", euler(n, (0, 1, 0)))
    m.add("C", (0.08, 1.38, 1.38), [c[i] - n[i] * 0.03 for i in range(3)], "#8e99aa", euler(n, (0, 1, 0)))
    m.add("C", (0.1, 0.62, 0.62), [c[i] + n[i] * 0.05 for i in range(3)], "#dfe5ee", euler(n, (0, 1, 0)))
    m.add("E", (0.3, 0.3, 0.22), [c[i] + n[i] * 0.16 for i in range(3)], "#e63946", euler(n, (0, 1, 0)))


def toy_sword(m, grip):
    d = _norm((0.05, 1, -0.28))
    ref = (1, 0, 0)

    def at(t):
        return [grip[i] + d[i] * t for i in range(3)]
    rot = euler(ref, d)
    m.add("C", (0.42, 0.15, 0.15), at(0.0), "#8b4513", euler(d, (1, 0, 0)), m="Wood")
    m.add("E", (0.2, 0.2, 0.2), at(-0.27), GOLDC, rot)
    m.add("B", (0.72, 0.14, 0.16), at(0.25), "#b5651d", rot, m="Wood")
    m.add("B", (0.26, 1.45, 0.09), at(1.05), "#e8c695", rot, m="Wood")
    for sg in (1, -1):
        xs = (sg, 0, 0)
        zz = _cross(xs, d)
        cc = [at(1.92)[i] - zz[i] * 0.065 for i in range(3)]
        m.add("W", (0.09, 0.3, 0.13), cc, "#e8c695", euler(xs, d), m="Wood")


# ------------------------------------------------------------------ Mega pieces
def helmet(m):
    """Knight helm: low steel dome above the eyes, gold brow band, raised visor with eye slits,
    cheek guards framing the face, gold crest and a red/white feather plume."""
    hc, hr = (0, 4.58, -0.62), (2.5, 1.8, 2.44)
    # steel coif wrapping the sides and back of the head, so the face peeks out of the helm
    m.E((2.52, 2.3, 2.3), (0, 3.72, -0.38), STEEL)
    m.E(hr, hc, STEEL)                                                                   # dome
    m.E((hr[0] + 0.1, 0.24, hr[2] + 0.1), hc, GOLDC)                                    # gold band at the widest
    m.E((0.24, hr[1] / 2 + 0.12, hr[2] * 0.9), (0, hc[1] + 0.25, hc[2]), GOLDC)           # ridge over the top
    # gold nasal guard between the eyes
    decal(m, "B", (0.17, 0.1, 0.7), HEAD_C, HEAD_R, fdir(HEAD_C, HEAD_R, 0, 4.05), GOLDC, sink=0.03)
    decal(m, "E", (0.3, 0.12, 0.34), hc, (hr[0] + 0.1, 0.24, hr[2] + 0.1), (0, 0, -1), "#5ec8ff", sink=-0.03,
          m="Neon")
    # gold rivets along the coif
    for sd in (-1, 1):
        for y in (3.3, 3.85):
            decal(m, "E", (0.14, 0.08, 0.14), (0, 3.72, -0.38), (2.52, 2.3, 2.3), (sd * 1.0, y - 3.72, -0.25),
                  GOLDC, sink=-0.02)
    m.E((0.26, 0.4, 1.9), (0, 5.3, -0.5), GOLDC)                                         # crest
    # feather plume: a fountain of red and white plumes from a gold socket, arching back
    root = (0, 5.46, -0.35)
    m.C(0.3, 0.36, (0, 5.42, -0.35), GOLDC, axis="y")
    plumes = [(0, -12, 1.35, "#e63946"), (0, 22, 1.6, WHITE), (0, 52, 1.75, "#e63946"), (0, 82, 1.6, WHITE),
              (-28, 40, 1.35, WHITE), (28, 40, 1.35, WHITE), (-16, 68, 1.45, "#e63946"), (16, 68, 1.45, "#e63946")]
    for (yaw, tilt, L, col) in plumes:
        t, y = math.radians(tilt), math.radians(yaw)
        dv = (math.sin(y) * math.sin(t), math.cos(t), math.cos(y) * math.sin(t))
        tip = [root[i] + dv[i] * L for i in range(3)]
        tip[1] -= (tilt / 90.0) ** 2 * 0.45   # droop
        m.seg(root, tip, 0.36, col, kind="E", m="Fabric")


def breastplate(m):
    pc, pr = (0, 1.75, -0.8), (2.6, 2.3, 1.4)
    m.E(pr, pc, STEEL)
    for (x, y) in ((-0.95, 2.4), (0.95, 2.4), (-1.0, 1.1), (1.0, 1.1)):
        decal(m, "E", (0.13, 0.08, 0.13), pc, pr, fdir(pc, pr, x, y), GOLDC, sink=-0.02)
    # gold trim along the lower edge of the armour
    yt = 0.85
    kk = math.sqrt(1 - ((yt - BODY_C[1]) / (BODY_R[1] / 2)) ** 2)
    m.E((BODY_R[0] * kk + 0.14, 0.18, BODY_R[2] * kk + 0.14), (0, yt, BODY_C[2]), GOLDC)
    # heraldic chest panel: gold rim, royal blue enamel, medallion with a glowing gem
    m.E((1.66, 1.36, 0.7), (0, 1.9, -1.17), GOLDC)
    m.E((1.5, 1.2, 0.7), (0, 1.9, -1.2), "#2b59d9")
    p, n = surf((0, 1.9, -1.2), (1.5, 1.2, 0.7), fdir((0, 1.9, -1.2), (1.5, 1.2, 0.7), 0, 1.9))
    m.add("C", (0.1, 0.6, 0.6), [p[i] + n[i] * 0.03 for i in range(3)], GOLDC, euler(n, (0, 1, 0)))
    m.add("C", (0.1, 0.3, 0.3), [p[i] + n[i] * 0.07 for i in range(3)], "#5ec8ff", euler(n, (0, 1, 0)), m="Neon")


def pauldrons(m):
    for sd in (-1, 1):
        m.E((0.95, 0.72, 1.35), (sd * 1.5, 2.62, 0.3), STEEL)
        m.E((1.0, 0.2, 1.4), (sd * 1.52, 2.36, 0.3), GOLDC)
        m.E(0.14, (sd * 1.62, 2.98, -0.15), GOLDC)


def greaves(m):
    for sd in (-1, 1):
        m.C(0.42, 0.38, (sd * 0.6, 0.5, 0.24), STEEL, axis="y")
        m.C(0.08, 0.42, (sd * 0.6, 0.72, 0.25), GOLDC, axis="y")
        m.W((0.12, 0.16, 0.3), (sd * 0.6, 0.2, 0.42), GOLDC, (0, 180, 0))   # spur


def knight_sword(m, grip):
    d = _norm((0.06, 1, -0.22))

    def at(t):
        return [grip[i] + d[i] * t for i in range(3)]
    rot = euler((1, 0, 0), d)
    m.add("C", (0.45, 0.16, 0.16), at(0.0), "#6b3a1a", euler(d, (1, 0, 0)))
    m.add("E", (0.24, 0.24, 0.24), at(-0.3), GOLDC, rot)
    m.add("B", (1.0, 0.16, 0.2), at(0.28), GOLDC, rot)
    m.add("E", (0.14, 0.14, 0.12), [at(0.28)[0], at(0.28)[1], at(0.28)[2] - 0.11], "#5ec8ff", rot, m="Neon")
    m.add("B", (0.3, 2.2, 0.08), at(1.48), "#eef3fb", rot)
    m.add("B", (0.08, 2.0, 0.1), at(1.42), "#7fd8ff", rot, m="Neon")
    for sg in (1, -1):
        xs = (sg, 0, 0)
        zz = _cross(xs, d)
        cc = [at(2.76)[i] - zz[i] * 0.075 for i in range(3)]
        m.add("W", (0.08, 0.36, 0.15), cc, "#eef3fb", euler(xs, d))
    m.E((0.55, 0.5, 0.6), grip, STEEL)   # gauntlet
    # red tassel hanging from the pommel
    pm = at(-0.38)
    m.seg(pm, (pm[0] + 0.05, pm[1] - 0.35, pm[2] - 0.05), 0.07, "#e63946")
    m.E((0.16, 0.26, 0.16), (pm[0] + 0.06, pm[1] - 0.45, pm[2] - 0.06), "#e63946", m="Fabric")


def kite_shield(m, c, n):
    """Kite shield centred at c, facing along n (outward)."""
    n = _norm(n)
    up = _norm(_cross(_cross(n, (0, 1, 0)), n))
    if up[1] < 0:
        up = [-v for v in up]
    side = _cross(up, n)

    def shape(off, w, h_top, h_tip, col, th):
        cc = [c[i] + n[i] * off for i in range(3)]
        m.add("B", (th, h_top, w), [cc[i] + up[i] * h_top / 2 for i in range(3)], col, euler(n, up))
        down = [-v for v in up]
        for sg in (1, -1):
            xs = [sg * v for v in n]
            zz = _cross(xs, down)
            q = [cc[i] + down[i] * h_tip / 2 - zz[i] * w / 4 for i in range(3)]
            m.add("W", (th, h_tip, w / 2), q, col, euler(xs, down))
    shape(-0.02, 1.5, 0.95, 1.05, GOLDC, 0.1)
    shape(0.04, 1.3, 0.85, 0.9, "#2b59d9", 0.1)
    # emblem: white disc + gold duck foot
    e = [c[i] + n[i] * 0.1 + up[i] * 0.2 for i in range(3)]
    m.add("C", (0.06, 0.62, 0.62), e, WHITE, euler(n, up))
    m.add("E", (0.06, 0.2, 0.26), [e[i] + n[i] * 0.03 - up[i] * 0.06 for i in range(3)], GOLDC, euler(n, up))
    for k in (-1, 0, 1):
        a = math.radians(k * 32)
        dv = [up[i] * math.cos(a) + side[i] * math.sin(a) for i in range(3)]
        q = [e[i] + n[i] * 0.03 + dv[i] * 0.14 for i in range(3)]
        m.add("E", (0.06, 0.22, 0.09), q, GOLDC, euler(n, dv))


def build(stage=1):
    m = Model()
    mega = stage == 2
    duck(m, mega)
    if not mega:
        grip = (1.78, 1.72, -0.95)
        wings(m, grip, left_to=(-1.85, 1.75, -0.3))
        toy_sword(m, grip)
        pot_lid(m, (-2.02, 1.75, -0.38), (-0.85, 0.05, -0.45))
        bowtie(m, -1.25)
        medal(m)
        paper_hat(m)
        return m

    # ---------------------------------------------------------------- Mega: Sir Quackers in shining armour
    grip = (1.85, 1.85, -1.0)
    shield_c = (-2.02, 1.75, -0.35)
    wings(m, grip, left_to=(-1.85, 1.75, -0.3))
    breastplate(m)
    bowtie(m, -1.42, col=GOLDC, knot="#5ec8ff", dots=False, glow=True)
    helmet(m)
    pauldrons(m)
    greaves(m)
    knight_sword(m, grip)
    kite_shield(m, shield_c, (-0.85, 0.05, -0.45))
    m.fx.append("sparkle")
    return m
