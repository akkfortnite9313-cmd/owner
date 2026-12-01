"""Toastoad - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby lime-green frog with big amber eyes on round eye bumps, a wide happy grin with a
little tongue blep, back spots, sticky toe pads, and a golden slice of toast (crust, grill marks,
melting butter pat) sitting on his head like a beret.
Mega: King Toastoad - sits on a throne made of toast (giant toast backrest with a jam heart,
toast seat, butter-stick armrests, gold feet), wears a chrome toaster crown with two slices
popping out of glowing slots, a red royal cape with ermine trim and holds a butter-knife sceptre.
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
G, G2, DK, BELLY, PAD = "#5ccf5c", "#4cbc52", "#3a9b45", "#e2f8b8", "#a6ea6a"
CRUST, TOAST, CRUMB, GRILL = "#a2602a", "#e3a14f", "#f6d28a", "#b9733a"
BUTTER, BUTTER2 = "#ffe36b", "#fff4b0"
BODY_C, BODY_R = (0, 1.55, 0.2), (3.6, 2.9, 3.2)
BUMP_R = (1.45, 1.35, 1.35)


def on_body(x, y):
    return fdir(BODY_C, BODY_R, x, y)


# ------------------------------------------------------------------ frog
def frog(m, mega=False):
    # body + belly + eye bumps
    m.E(BODY_R, BODY_C, G, paint=True)
    m.E((3.0, 2.0, 2.8), (0, 1.1, -0.02), BELLY, paint=True)   # pale underside bulging out of the front
    for sd in (-1, 1):
        bc = (sd * 0.86, 2.85, -0.62)
        m.E(BUMP_R, bc, G, paint=True)
        # darker lid ridge hugging the top of the bump
        decal(m, "E", (0.92, 0.12, 0.34), bc, BUMP_R, (0, 0.8, -0.62), DK, sink=0.03, paint=True)
        z = Model.front(bc, BUMP_R, bc[0], 2.82) + 0.13
        m.eye(bc[0], 2.82, z, 0.98, iris="#e8a91f", look=(-sd * 0.15, -0.1), blink=G, lid=G if mega else None)
    # nostrils
    for sd in (-1, 1):
        decal(m, "E", (0.15, 0.06, 0.1), BODY_C, BODY_R, on_body(sd * 0.22, 2.2), "#2f7a36", sink=0.0)
    # wide grin with dimples and a little tongue blep
    pts = [(x, 1.78 + 0.2 * (x / 1.1) ** 2) for x in (-1.1, -0.72, -0.36, 0, 0.36, 0.72, 1.1)]
    surface_line(m, BODY_C, BODY_R, pts, 0.09, MOUTH, sink=0.0)
    for sd in (-1, 1):
        decal(m, "E", (0.13, 0.08, 0.13), BODY_C, BODY_R, on_body(sd * 1.16, 2.02), MOUTH, sink=0.02)
    decal(m, "E", (0.34, 0.12, 0.36), BODY_C, BODY_R, on_body(0.14, 1.67), TONGUE, sink=0.035)
    for sd in (-1, 1):
        decal(m, "C", (0.06, 0.56, 0.56), BODY_C, BODY_R, on_body(sd * 1.25, 2.12), BLUSH, tr=0.2)
    # back spots
    spots = [((0.55, 1.0, 0.55), 0.62), ((-0.6, 0.9, 0.85), 0.5), ((0.1, 0.75, 1.4), 0.55), ((1.05, 0.5, 0.95), 0.42),
             ((-1.1, 0.45, 0.5), 0.46), ((0.75, 0.25, 1.5), 0.36), ((-0.5, 0.3, 1.6), 0.4)]
    if mega:
        spots = []      # hidden by the throne
    for d, s in spots:
        decal(m, "C", (0.08, s, s), BODY_C, BODY_R, d, DK, paint=True)
    # front legs: arm, flat hand, three fingers with round sticky pads
    for sd in (-1, 1):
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
        m.E((0.95, 0.07, 0.55), (fx + sd * 0.05, 0.04, fz - 0.62), PAD, (0, -sd * 10, 0))
        for a in (-32, 0, 32):
            ar = math.radians(a + sd * 18)
            base = (fx + sd * 0.03, 0.09, fz - 0.5)
            tip = (base[0] + math.sin(ar) * 0.55, 0.09, base[2] - math.cos(ar) * 0.55)
            m.seg(base, tip, 0.15, G2, kind="E", paint=True)
            m.E((0.24, 0.18, 0.24), tip, PAD, paint=True)


# ------------------------------------------------------------------ toast slice (local frame, thin along Y)
def toast_slice(f, w=2.2, d=2.0, th=0.3, layers=3, butter=True, grill=True):
    """Slice of toast in frame f: a rectangle with the classic two-shouldered domed top toward local +Z.
    Top face at y = th/2 (+0.035 per extra layer). layers: 1 crust only, 2 + toasted face, 3 + soft centre."""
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
    top = th / 2 + (layers - 1) * 0.0175
    if grill:
        for k in (-1, 0, 1):
            f.B((w * 0.5, 0.03, 0.08), (k * 0.12, top + 0.012, k * 0.38 - 0.05), GRILL, (0, 35, 0))
    if butter:
        f.B((0.66, 0.2, 0.66), (0.12, top + 0.09, -0.08), BUTTER, (0, 22, 0))
        f.B((0.5, 0.05, 0.5), (0.12, top + 0.2, -0.08), BUTTER2, (0, 22, 0))
        f.E((0.55, 0.08, 0.75), (-0.28, top + 0.0, -0.45), BUTTER, (0, -20, 0))     # melted puddle
        f.E((0.26, 0.44, 0.2), (-0.45, top - 0.2, -d / 2 + 0.03), BUTTER)            # drip over the edge
        f.E(0.21, (-0.45, top - 0.43, -d / 2 + 0.04), BUTTER)


# ------------------------------------------------------------------ Mega pieces
GOLDM = "#ffc93a"


def throne(m):
    # seat: a thick toast cushion on a crust slab with four gold ball feet
    toast_slice(Frame(m, (0, 0.66, 0.4), (0, 180, 0)), w=4.1, d=3.3, th=0.34, layers=2, butter=False, grill=False)
    m.B((3.4, 0.36, 2.6), (0, 0.38, 0.45), CRUST)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.E((0.46, 0.4, 0.46), (sx * 1.45, 0.2, 0.45 + sz * 0.95), GOLDM, m="Metal")
    # backrest: a giant upright toast slice with a glossy jam heart
    back = Frame(m, (0, 3.0, 1.98), (-80, 0, 0))          # local +Z (dome) up, face toward the front
    toast_slice(back, w=4.7, d=4.8, th=0.36, layers=3, butter=False, grill=False)
    hf = Frame(m, back.pt((0, 0.27, 0.5)), (10, 0, 0))
    for sd in (-1, 1):
        hf.E((0.95, 0.85, 0.2), (sd * 0.3, 0.12, 0), "#e8264f", (0, 0, sd * 32))
    hf.B((0.72, 0.72, 0.16), (0, -0.28, 0.01), "#e8264f", (0, 0, 45))
    hf.E((0.22, 0.16, 0.08), (-0.34, 0.3, -0.1), "#ffb3c4", m="Neon")
    # armrests: butter sticks with a gold band and a jam-jewel on the front
    for sd in (-1, 1):
        x = sd * 2.12
        m.B((0.62, 0.6, 2.6), (x, 1.13, 0.55), BUTTER)
        m.B((0.48, 0.06, 2.45), (x, 1.44, 0.55), BUTTER2)
        m.B((0.66, 0.64, 0.2), (x, 1.13, -0.25), GOLDM, m="Metal")
        m.E((0.3, 0.3, 0.12), (x, 1.13, -0.77), "#ff3d6e", m="Neon")


def toaster_crown(m, base, r=(0, 0, 0)):
    f = Frame(m, base, r)
    chrome, chrome2 = "#d7dde8", "#8e98aa"
    w, h, d = 1.75, 0.9, 1.1
    f.B((w, h, d - 0.4), (0, h / 2, 0), chrome, m="Metal")
    for sd in (-1, 1):
        f.C(w, 0.4, (0, h / 2, sd * (d / 2 - 0.2)), chrome, axis="x", m="Metal")
    f.B((w * 1.05, 0.24, d * 1.05), (0, 0.12, 0), GOLDM, m="Metal")              # gold crown band
    for k in (-1, 0, 1):
        f.E((0.22, 0.22, 0.1), (k * 0.52, 0.13, -d * 0.525 - 0.02), "#ff3d6e" if k == 0 else "#43c6ff", m="Neon")
    # two slots with glowing coils and two big slices popping up
    for sd in (-1, 1):
        f.B((w * 0.62, 0.06, 0.18), (0, h - 0.01, sd * 0.24), "#ff5a14", m="Neon")
        sl = Frame(m, f.pt((0, h + 0.5, sd * 0.24)), (r[0] - 90, r[1], r[2] + sd * 6))
        toast_slice(sl, w=1.05, d=1.05, th=0.16, layers=2, butter=False, grill=False)
    # lever on the side, browning dial and a red "on" light on the front
    f.B((0.14, 0.42, 0.14), (w / 2 + 0.05, h * 0.55, 0), chrome2, m="Metal")
    f.B((0.32, 0.13, 0.22), (w / 2 + 0.16, h * 0.74, 0), BLACK)
    f.C(0.08, 0.26, (0.48, h * 0.55, -d / 2 + 0.01), BLACK, axis="z")
    f.E((0.14, 0.14, 0.07), (-0.5, h * 0.55, -d / 2 + 0.01), "#ff3030", m="Neon")


def royal_sash(m, dy):
    """Blue royal sash across the belly (shoulder to hip) with a gold toast medal."""
    c = (BODY_C[0], BODY_C[1] + dy, BODY_C[2])
    pts = [(1.5, 1.62), (0.8, 1.3), (0.0, 0.98), (-0.8, 0.7), (-1.4, 0.52)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        spin = -math.degrees(math.atan2(y1 - y0, x1 - x0))
        decal(m, "B", (L + 0.12, 0.1, 0.42), c, BODY_R, fdir(c, BODY_R, (x0 + x1) / 2, (y0 + y1) / 2 + dy), "#2b59d9",
              spin=spin, sink=0.0)
    pos, n = decal(m, "C", (0.12, 0.62, 0.62), c, BODY_R, fdir(c, BODY_R, 0.42, 1.16 + dy), GOLDM, sink=-0.04, m="Metal")
    m.add("C", (0.1, 0.32, 0.32), [pos[i] + n[i] * 0.07 for i in range(3)], "#ff3d6e", euler(n, (0, 1, 0)), m="Neon")


def sceptre(m, hand):
    """Butter-knife sceptre gripped in the hand, leaning outward a little."""
    silver = "#e3e8f0"
    f = Frame(m, hand, (0, 0, -12))
    f.E((0.3, 0.22, 0.3), (0, 0.08, 0), GOLDM, m="Metal")                             # pommel in the hand
    f.C(1.1, 0.17, (0, 0.65, 0), GOLDM, axis="y", m="Metal")                         # handle
    f.B((0.5, 0.14, 0.18), (0, 1.22, 0), GOLDM, m="Metal")                           # guard
    f.E(0.26, (0, 1.22, -0.14), "#43c6ff", m="Neon")
    f.B((0.36, 1.1, 0.07), (0, 1.84, 0), silver, m="Metal")                          # butter-knife blade
    f.E((0.36, 0.36, 0.07), (0, 2.39, 0), silver, m="Metal")                         # rounded tip
    f.B((0.3, 0.32, 0.09), (0.02, 1.62, -0.01), BUTTER)                              # a smear of butter


def _build(stage):
    m = Model()
    if stage != 2:
        frog(m)
        tf = Frame(m, (0.05, 3.14, 0.28), (-5, 18, 5))
        toast_slice(tf, d=1.85)
        tf.E((0.26, 0.5, 0.24), (0.55, -0.32, 0.86), BUTTER)          # butter dripping down onto the head
        for x, z in ((0.95, -0.2), (-1.05, 0.25), (0.6, 1.3)):          # toast crumbs on the head
            k = 1 - (x / (BODY_R[0] / 2)) ** 2 - ((z - BODY_C[2]) / (BODY_R[2] / 2)) ** 2
            y = BODY_C[1] + BODY_R[1] / 2 * math.sqrt(max(0.0, k))
            m.B((0.1, 0.08, 0.1), (x, y, z), CRUMB, (0, 30 * x, 20))
        return m

    # ---------------------------------------------------------------- Mega: King Toastoad
    throne(m)
    fr = Model()
    frog(fr, mega=True)
    dy = 0.82
    merge(m, fr, (0, dy, 0))
    royal_sash(m, dy)
    toaster_crown(m, (0.0, 2.95 + dy, 0.4), (-8, 0, 0))
    sceptre(m, (1.36, 0.14 + dy, -1.34))
    m.fx.append("sparkle")
    return m


def build(stage=1):
    # the frog is modelled a little small; scale both forms by the same factor so stage 1 is ~4 studs tall
    m = Model()
    merge(m, _build(stage), k=1.1)
    return m
