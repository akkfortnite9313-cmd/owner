"""Toastoad - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby lime-green frog with big amber eyes on round eye bumps, a wide happy grin with a
little tongue blep, back spots and sticky toe pads. A big slice of golden toast (crust, grill marks,
a melting butter pat with a drip) is stuck upright in the top of his head like a crest, so the
bread silhouette reads from any camera angle.
Mega: Ninja Toastoad - he dodges lassos, so he evolved into a toast ninja: cool half-lidded eyes with
determined brows, a slice of toast clamped in his grin (late-for-school style), an indigo obi sash
with flying tails, bandage wraps on his arms, a toast shuriken with a glowing core raised in one hand,
a butter-yellow katana strapped across his back and a smoke-bomb cloud puffing around his feet.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "Toastoad"


# ------------------------------------------------------------------ local helpers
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


def merge(m, sub, offset=(0, 0, 0), r=(0, 0, 0), k=1.0):
    """Copy every part of the sub-model into m, scaled by k, rotated by r and moved by offset."""
    R = _rot(r)
    for p in sub.parts:
        q = dict(p)
        v = mul(R, [c * k for c in p["p"]])
        q["p"] = [offset[i] + v[i] for i in range(3)]
        q["s"] = [c * k for c in p["s"]]
        q["r"] = list(_m2e(mm(R, _rot(p["r"]))))
        m.parts.append(q)
    m.fx.extend(f for f in sub.fx if f not in m.fx)


def surf(c, r, d):
    """Point and outward normal on ellipsoid (centre c, diameters r) in direction d from the centre."""
    h = [v / 2 for v in r]
    t = 1.0 / math.sqrt(sum((d[i] / h[i]) ** 2 for i in range(3)))
    p = [c[i] + d[i] * t for i in range(3)]
    n = _norm([(p[i] - c[i]) / h[i] ** 2 for i in range(3)])
    return p, n


def decal(mdl, kind, size, c, r, d, color, spin=0.0, sink=0.0, **kw):
    """Part lying on an ellipsoid surface. E/B: thin axis = local Y = normal. C: cylinder axis = normal."""
    p, n = surf(c, r, d)
    ref = [0, 1, 0] if abs(n[1]) < 0.9 else [0, 0, -1]
    t = _norm(_cross(n, ref))
    b = _cross(n, t)
    s, co = math.sin(math.radians(spin)), math.cos(math.radians(spin))
    t2 = [t[i] * co + b[i] * s for i in range(3)]
    pos = [p[i] - n[i] * sink for i in range(3)]
    if kind == "C":
        mdl.add("C", size, pos, color, euler(n, t2), **kw)
    else:
        mdl.add(kind, size, pos, color, euler(t2, n), **kw)
    return pos, n


def fdir(c, r, x, y):
    """Direction from the ellipsoid centre to its front (-Z) surface point at (x, y)."""
    return (x - c[0], y - c[1], Model.front(c, r, x, y) - c[2])


def surface_line(m, c, r, pts, w, color, sink=0.02):
    """Thin line (mouth, seams) drawn along an ellipsoid's front surface through (x, y) points."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        spin = -math.degrees(math.atan2(y1 - y0, x1 - x0))
        decal(m, "B", (L + w * 0.6, 0.08, w), c, r, fdir(c, r, (x0 + x1) / 2, (y0 + y1) / 2), color, spin=spin,
              sink=sink)


# ------------------------------------------------------------------ palette
G, G2, DK, BELLY, PAD = "#5ccf5c", "#4cbc52", "#3a9b45", "#eef9c4", "#a6ea6a"
CRUST, TOAST, CRUMB, GRILL = "#a2602a", "#e3a14f", "#f6d28a", "#b9733a"
BUTTER, BUTTER2 = "#ffe36b", "#fff4b0"
INDIGO, INDIGO2, WRAP = "#4b37b5", "#33248a", "#f4f1ea"
BODY_C, BODY_R = (0, 1.55, 0.2), (3.6, 2.9, 3.2)
BUMP_R = (1.45, 1.35, 1.35)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


def body_pt(x, y, out=0.0, back=False):
    """Point on the body surface at (x, y), on the front (-Z) or back (+Z), pushed out along Z."""
    cx, cy, cz = BODY_C
    rx, ry, rz = (v / 2 for v in BODY_R)
    k = math.sqrt(max(0.0, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2))
    return (x, y, cz + (rz * k + out) * (1 if back else -1))


def rtri(m, A, B, C, t, color, **kw):
    """Right-triangle wedge with the right angle at A, legs A->B and A->C, thickness t."""
    ab = [B[i] - A[i] for i in range(3)]
    ac = [C[i] - A[i] for i in range(3)]
    ya = _norm(ab)
    za = _norm([-v for v in ac])
    xa = _cross(ya, za)
    size = (t, math.sqrt(sum(v * v for v in ab)), math.sqrt(sum(v * v for v in ac)))
    pos = [A[i] + ab[i] / 2 + ac[i] / 2 for i in range(3)]
    m.add("W", size, pos, color, euler(xa, ya), **kw)


# ------------------------------------------------------------------ frog
def frog(m, mega=False):
    # body + belly + eye bumps
    m.E(BODY_R, BODY_C, G, paint=True)
    m.E((3.0, 2.0, 2.8), (0, 1.1, -0.02), BELLY, paint=True)   # pale underside bulging out of the front
    for sd in (-1, 1):
        bc = (sd * 0.86, 2.85, -0.62)
        m.E(BUMP_R, bc, G, paint=True)
        if mega:   # determined brows instead of the soft lid ridge
            decal(m, "E", (0.86, 0.14, 0.3), bc, BUMP_R, (-sd * 0.12, 0.78, -0.62), DK, spin=-sd * 18, sink=0.02,
                  paint=True)
        else:
            decal(m, "E", (0.92, 0.12, 0.34), bc, BUMP_R, (0, 0.8, -0.62), DK, sink=0.03, paint=True)
        z = Model.front(bc, BUMP_R, bc[0], 2.82) + 0.13
        m.eye(bc[0], 2.82, z, 0.98, iris="#e8a91f", look=(-sd * 0.15, -0.1), blink=G, lid=G if mega else None)
    # nostrils
    for sd in (-1, 1):
        decal(m, "E", (0.15, 0.06, 0.1), BODY_C, BODY_R, on_body(sd * 0.22, 2.2), "#2f7a36", sink=0.0)
    # wide grin with dimples (+ a little tongue blep on stage 1; Mega clamps a toast slice in it)
    pts = [(x, 1.78 + 0.2 * (x / 1.1) ** 2) for x in (-1.1, -0.72, -0.36, 0, 0.36, 0.72, 1.1)]
    surface_line(m, BODY_C, BODY_R, pts, 0.09, MOUTH, sink=0.0)
    for sd in (-1, 1):
        decal(m, "E", (0.2, 0.08, 0.1), BODY_C, BODY_R, on_body(sd * 1.13, 2.03), MOUTH, spin=-sd * 55, sink=0.02)
    if not mega:
        decal(m, "E", (0.34, 0.12, 0.36), BODY_C, BODY_R, on_body(0.14, 1.67), TONGUE, sink=0.035)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.42, 0.42), BODY_C, BODY_R, on_body(sd * 1.22, 2.28), BLUSH, tr=0.2)
    # back spots
    for d, s in [((0.55, 1.0, 0.55), 0.62), ((-0.6, 0.9, 0.85), 0.5), ((0.1, 0.75, 1.4), 0.55),
                 ((1.05, 0.5, 0.95), 0.42), ((-1.1, 0.45, 0.5), 0.46), ((0.75, 0.25, 1.5), 0.36),
                 ((-0.5, 0.3, 1.6), 0.4)]:
        decal(m, "C", (0.08, s, s), BODY_C, BODY_R, d, DK, sink=0.02, paint=True)
    # front legs: arm, flat hand, three fingers with round sticky pads (Mega: left arm raised)
    for sd in (-1, 1):
        if mega and sd < 0:
            continue
        m.seg((sd * 1.12, 1.15, -0.82), (sd * 1.3, 0.3, -1.22), 0.52, G, kind="E", paint=True)
        hx, hz = sd * 1.33, -1.32
        m.E((0.72, 0.22, 0.6), (hx, 0.11, hz), G, paint=True)
        for a in (-38, 0, 38):
            ar = math.radians(a + sd * 12)
            tip = (hx + math.sin(ar) * 0.45, 0.1, hz - math.cos(ar) * 0.45)
            m.seg((hx, 0.1, hz), tip, 0.15, G2, kind="E", paint=True)
            m.E((0.22, 0.17, 0.22), tip, PAD, paint=True)
    # hind legs: big thigh, folded shin, long webbed foot with three toes
    for sd in (-1, 1):
        m.E((1.2, 1.0, 1.85), (sd * 1.55, 0.68, 0.6), G, (0, -sd * 12, 0), paint=True)
        m.seg((sd * 1.8, 0.62, 1.15), (sd * 1.95, 0.28, -0.05), 0.5, G2, kind="E", paint=True)
        fx, fz = sd * 2.0, -0.3
        m.E((0.62, 0.2, 1.2), (fx, 0.1, fz), G, (0, -sd * 10, 0), paint=True)
        m.E((0.7, 0.06, 0.42), (fx + sd * 0.04, 0.04, fz - 0.6), G2, (0, -sd * 10, 0), paint=True)   # webbing
        for a in (-32, 0, 32):
            ar = math.radians(a + sd * 18)
            base = (fx + sd * 0.03, 0.09, fz - 0.5)
            tip = (base[0] + math.sin(ar) * 0.55, 0.09, base[2] - math.cos(ar) * 0.55)
            m.seg(base, tip, 0.15, G2, kind="E", paint=True)
            m.E((0.24, 0.18, 0.24), tip, PAD, paint=True)


# ------------------------------------------------------------------ toast slice (local frame, thin along Y)
def toast_slice(f, w=2.2, d=2.0, th=0.3, layers=3):
    """Slice of toast in frame f: a rectangle with the classic two-shouldered domed top toward local +Z.
    Both faces at y = +-(th/2 + 0.035 per extra layer). layers: 1 crust only, 2 + toasted face, 3 + soft centre.
    Returns the y of the top face."""
    lr = w * 0.27                              # radius of the two shoulder lobes
    zl = d / 2 - lr                            # z of the lobes
    zb0 = -d / 2                               # bottom edge of the slice
    for i, (col, ins) in enumerate(((CRUST, 0.0), (TOAST, 0.13), (CRUMB, 0.36))[:layers]):
        t = th + i * 0.035
        rw = w * 0.84 - 2 * ins
        rl = (zl - zb0) - ins
        f.B((rw, t, rl), (0, 0, zb0 + ins + rl / 2), col)
        for sd in (-1, 1):
            f.C(t, (lr - ins) * 2, (sd * (w / 2 - lr), 0, zl), col, axis="y")
        if i < 2:
            f.C(t, (lr - ins) * 1.7, (0, 0, zl + lr * 0.12), col, axis="y")
    return th / 2 + (layers - 1) * 0.0175


def head_toast(m):
    """Big toast slice stuck upright in the top of the head, face toward the camera, butter melting down."""
    f = Frame(m, (0.08, 3.62, 0.42), (-74, 9, 0))     # local +Y = front face, local +Z = up (dome)
    top = toast_slice(f, w=2.3, d=2.15, th=0.32)
    for k in (-1, 0, 1):                                                     # grill marks
        f.B((1.15, 0.03, 0.09), (k * 0.1 - 0.1, top + 0.012, k * 0.42 + 0.1), GRILL, (0, 35, 0))
    bx, bz = 0.3, 0.32
    f.B((0.66, 0.2, 0.62), (bx, top + 0.09, bz), BUTTER, (0, 18, 0))                 # butter pat
    f.B((0.48, 0.05, 0.44), (bx, top + 0.2, bz), BUTTER2, (0, 18, 0))
    f.E((0.3, 0.07, 0.8), (bx - 0.1, top + 0.01, bz - 0.55), BUTTER)                 # melting streak
    f.E((0.26, 0.2, 0.26), (bx - 0.12, top + 0.04, bz - 0.98), BUTTER)               # drop


# ------------------------------------------------------------------ Mega pieces
def mouth_toast(m):
    """Slice of toast clamped in the grin, sticking out toward the front-left."""
    f = Frame(m, (-0.42, 1.72, -1.72), (-14, 154, 8))     # dome points away from the mouth
    top = toast_slice(f, w=1.25, d=1.2, th=0.17, layers=3)
    for k in (-1, 1):
        f.B((0.62, 0.025, 0.06), (k * 0.12, top + 0.01, 0.1 + k * 0.18), GRILL, (0, 35, 0))


def raised_arm(m):
    """Left front leg raised high with a bandage wrap, the hand gripping a toast shuriken."""
    sh, el, hd = (-1.3, 1.5, -0.62), (-2.0, 1.95, -0.85), (-2.18, 2.6, -0.95)
    m.seg(sh, el, 0.54, G, kind="E", paint=True)
    m.seg(el, hd, 0.48, G, kind="E", paint=True)
    m.E((0.58, 0.48, 0.5), hd, G, paint=True)
    for a in (-34, 0, 34):
        ar = math.radians(a)
        tip = (hd[0] + math.sin(ar) * 0.34, hd[1] + math.cos(ar) * 0.3, hd[2] - 0.1)
        m.E((0.21, 0.2, 0.21), tip, PAD, paint=True)
    for t in (0.3, 0.6):
        p = [el[i] + (hd[i] - el[i]) * t for i in range(3)]
        q = [el[i] + (hd[i] - el[i]) * (t + 0.1) for i in range(3)]
        m.seg(p, q, 0.54, WRAP)
    drawn_katana(m, hd)


def drawn_katana(m, hd):
    """Butter-knife katana held high: indigo-wrapped grip through the fist, gold guard, silver blade with a
    rounded butter-knife tip and a smear of butter."""
    d = _norm((-0.12, 1.0, 0.08))
    side = _norm(_cross(d, (0, 0, 1)))

    def at(t):
        return [hd[i] + d[i] * t for i in range(3)]
    m.seg(at(-0.38), at(0.42), 0.19, INDIGO2)                                          # grip
    m.E((0.22, 0.22, 0.22), at(-0.42), "#c99a1a", m="Metal")                            # pommel
    m.add("C", (0.08, 0.52, 0.52), at(0.46), "#c99a1a", euler(d, (0, 0, 1)), m="Metal")  # tsuba
    m.E((0.13, 0.13, 0.13), [at(0.46)[0], at(0.46)[1], at(0.46)[2] - 0.22], "#43c6ff", m="Neon")
    m.add("B", (1.85, 0.32, 0.08), at(1.42), "#e6ecf6", euler(d, side))                  # blade
    m.add("C", (0.08, 0.32, 0.32), at(2.34), "#e6ecf6", euler((0, 0, 1), d))             # rounded butter-knife tip
    m.add("B", (1.7, 0.07, 0.1), [at(1.4)[i] - side[i] * 0.1 for i in range(3)], "#aab6c8", euler(d, side))  # edge


def shuriken(m, c, spin=0.0):
    """Toast shuriken: four golden-brown blades (wedge pairs) around a crumb ring with a glowing core, facing -Z."""
    L, w, t = 0.52, 0.32, 0.1
    for k in range(4):
        a = math.radians(spin + k * 90)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        A = c
        tip = (c[0] + ux * L, c[1] + uy * L, c[2])
        for s in (-1, 1):
            B = (c[0] + s * vx * w / 2, c[1] + s * vy * w / 2, c[2])
            rtri(m, A, B, tip, t, TOAST if s > 0 else CRUST)
    m.C(0.14, 0.34, c, CRUMB, axis="z")
    m.C(0.18, 0.17, c, "#ffb02e", axis="z", m="Neon")


def bandage_wraps(m):
    p0, p1 = (1.12, 1.15, -0.82), (1.3, 0.3, -1.22)
    for t in (0.45, 0.66):
        a = [p0[i] + (p1[i] - p0[i]) * t for i in range(3)]
        b = [p0[i] + (p1[i] - p0[i]) * (t + 0.1) for i in range(3)]
        m.seg(a, b, 0.58, WRAP)


def obi_sash(m):
    """Indigo ninja sash around the belly, knotted at the front-right with two flying tails."""
    m.E((3.74, 0.56, 3.44), (0, 1.0, 0.07), INDIGO, m="Fabric")
    m.E((3.8, 0.1, 3.5), (0, 1.0, 0.07), INDIGO2, m="Fabric")                         # stitched centre line
    kp = (1.55, 1.0, -0.72)
    m.E((0.44, 0.46, 0.5), kp, INDIGO2, m="Fabric")                                   # knot on the right hip
    for d1, d2 in (((0.35, -0.2, 0.5), (0.55, -0.45, 1.05)), ((0.25, -0.45, 0.25), (0.5, -0.78, 0.6))):
        p1 = [kp[i] + d1[i] for i in range(3)]
        p2 = [kp[i] + d2[i] for i in range(3)]
        m.seg(kp, p1, 0.26, INDIGO, kind="E", m="Fabric")
        m.seg(p1, p2, 0.24, INDIGO, kind="E", m="Fabric")


def katana(m):
    """Butter-yellow katana strapped across the back, handle sticking up over the right shoulder."""
    lo, hi = (-0.62, 1.22, 1.72), (0.82, 2.7, 1.5)
    m.seg(lo, hi, 0.24, INDIGO2, kind="C")                                           # empty lacquered scabbard
    m.E((0.24, 0.24, 0.24), lo, "#c99a1a", m="Metal")                                 # chape (end cap)
    d = _norm([hi[i] - lo[i] for i in range(3)])
    for t in (0.3, 0.62):                                                              # gold bands
        p = [lo[i] + (hi[i] - lo[i]) * t for i in range(3)]
        q = [p[i] + d[i] * 0.09 for i in range(3)]
        m.seg(p, q, 0.28, "#c99a1a", m="Metal")
    m.seg(hi, [hi[i] + d[i] * 0.1 for i in range(3)], 0.27, "#c99a1a", m="Metal")      # mouth of the sheath
    shuriken(m, (0.95, 1.02, -1.5), spin=20)                                             # spare one in the sash


def smoke_cloud(m):
    """Smoke-bomb puffs around the feet (he just poofed in)."""
    rnd = random.Random(7)
    n = 9
    for i in range(n):
        a = math.radians(-10 + i * (200 / (n - 1)))          # behind the frog, from the right side to the left
        r = 1.95 + rnd.uniform(-0.1, 0.12)
        s = rnd.uniform(0.95, 1.2)
        m.E((s * 1.15, s * 0.82, s * 1.05), (math.cos(a) * r, s * 0.4, 0.75 + math.sin(a) * r * 0.85),
            "#f6f4ff" if i % 2 else "#e2dcf7", tr=0.18)
        if i % 2 == 1:                                        # smaller puffs billowing up behind
            m.E((s * 0.8, s * 0.65, s * 0.75), (math.cos(a) * r * 0.9, s * 1.05, 0.75 + math.sin(a) * r * 0.8),
                "#ffffff", tr=0.25)


def _build(stage):
    m = Model()
    if stage != 2:
        frog(m)
        head_toast(m)
        return m

    # ---------------------------------------------------------------- Mega: Ninja Toastoad
    frog(m, mega=True)
    mouth_toast(m)
    raised_arm(m)
    bandage_wraps(m)
    obi_sash(m)
    katana(m)
    smoke_cloud(m)
    m.fx.append("sparkle")
    return m


def build(stage=1):
    # the frog is modelled a little small; scale both forms by the same factor
    m = Model()
    merge(m, _build(stage), k=1.1)
    return m
