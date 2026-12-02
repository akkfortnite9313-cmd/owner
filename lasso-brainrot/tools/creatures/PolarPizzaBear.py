"""PolarPizzaBear - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby chibi polar bear delivery driver: big round head with a cream muzzle, shiny black nose,
icy-blue eyes, pink cheeks and a happy smile with a tongue blep, ears squished out sideways by a red delivery cap
(white round badge with a little pizza icon), a red bow tie, and a whole pizza slice worn as a cape - golden crust
over the shoulders, melty cheese with pepperoni, pepper bits and drips. He hugs a stack of two pizza boxes; stubby
legs with toe beans.
Mega: Pizza Paladin - crust armour (chest plate with a gold-ringed pepperoni crest, shoulder pauldrons dripping
cheese, belt, gauntlets and greaves), a crown of little cheese slices on a crust band with glowing pepperoni gems
and cheese dripping down the head, a pizza shield, a giant pizza-cutter sword (steel wheel with a glowing edge on
a gold fork) and a bigger slice cape with glowing cheese drips.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "PolarPizzaBear"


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


def spike(m, base, dv, h, w, color, th=0.1, mat="SmoothPlastic", tr=0.0):
    """Pointed spike: two crossed flat triangles (4 wedges) rising from base along dv."""
    dv = _norm(dv)
    n1 = _norm(_cross(dv, (0, 0, 1) if abs(dv[2]) < 0.9 else (1, 0, 0)))
    n2 = _cross(dv, n1)
    for nn in (n1, n2):
        for sg in (1, -1):
            xa = [sg * v for v in nn]
            zl = _cross(xa, dv)
            c = [base[i] + dv[i] * h / 2 - zl[i] * w / 4 for i in range(3)]
            m.add("W", (th, h, w / 2), c, color, euler(xa, dv), m=mat, tr=tr)


def tri(m, top_c, tip, half_w, th, color, off=0.0, mat="SmoothPlastic", paint=False):
    """Flat isosceles triangle (2 wedges): base edge centred at top_c (along world X), apex at tip.
    off moves it along the sheet normal (the side facing away from +X x up)."""
    up = _norm([top_c[i] - tip[i] for i in range(3)])
    nrm = _norm(_cross((1, 0, 0), up))
    L = math.sqrt(sum((top_c[i] - tip[i]) ** 2 for i in range(3)))
    mid = [(top_c[i] + tip[i]) / 2 + nrm[i] * off for i in range(3)]
    ya = [-v for v in up]
    for sd in (-1, 1):
        za = (-sd, 0, 0)
        xa = _cross(ya, za)
        c = [mid[0] + sd * half_w / 2, mid[1], mid[2]]
        m.add("W", (th, L, half_w), c, color, euler(xa, ya), m=mat, paint=paint)
    return up, nrm, L


def tri2(m, base_c, apex, ux, half_w, th, color, mat="SmoothPlastic"):
    """Flat isosceles triangle from 2 wedges: base edge centred at base_c along unit vector ux, apex at apex."""
    ya = _norm([apex[i] - base_c[i] for i in range(3)])
    L = math.sqrt(sum((apex[i] - base_c[i]) ** 2 for i in range(3)))
    mid = [(apex[i] + base_c[i]) / 2 for i in range(3)]
    for sd in (-1, 1):
        za = [-sd * v for v in ux]
        xa = _cross(ya, za)
        c = [mid[i] + sd * ux[i] * half_w / 2 for i in range(3)]
        m.add("W", (th, L, half_w), c, color, euler(xa, ya), m=mat)


# ------------------------------------------------------------------ palette + body frame
FUR, FUR2, CREAM = "#f5f7fb", "#dfe6f0", "#fff0d4"
PAD, NOSE, INEAR = "#4d3f47", "#1d1820", "#f4b9c8"
IRIS = "#3f8fe8"
CAP, CAP2, CAPW = "#e8343f", "#c41f2c", "#ffffff"
BOX, BOX2, BOXR = "#e2b67a", "#c8955a", "#e8343f"
CRUST, CRUST2, BREAD = "#e6a24c", "#c27a2e", "#f4c98a"
CHEESE, CHEESE2, PEP, PEP2, GREEN = "#ffd23f", "#ffb92a", "#d93a2e", "#a9261e", "#3daa48"

TORSO_C, TORSO_R = (0, 1.75, 0.15), (3.3, 3.0, 2.9)
HEAD_C, HEAD_R = (0, 4.0, -0.15), (3.4, 2.9, 2.9)
MUZ_C, MUZ_R = (0, 3.48, -1.42), (1.6, 1.08, 1.02)


def on_head(x, y):
    return fdir(HEAD_C, HEAD_R, x, y)


def on_torso(x, y):
    return fdir(TORSO_C, TORSO_R, x, y)


def body(m, mega=False):
    m.E(TORSO_R, TORSO_C, FUR, paint=True)
    m.E(HEAD_R, HEAD_C, FUR, paint=True)
    # cheek fluff
    for sd in (-1, 1):
        m.E((0.7, 0.55, 0.8), (sd * 1.62, 3.5, -0.5), FUR, (0, 0, sd * 30), paint=True)
        m.E((0.5, 0.4, 0.6), (sd * 1.72, 3.18, -0.35), FUR, (0, 0, sd * 50), paint=True)
    # stubby legs with toe beans
    for sd in (-1, 1):
        x = sd * 0.82
        m.E((1.18, 1.0, 1.3), (x, 0.5, -0.12), FUR, paint=True)
        m.E((0.95, 0.24, 1.05), (x, 0.1, -0.2), FUR2, paint=True)
        if not mega:
            for t in (-1, 0, 1):
                m.E((0.2, 0.16, 0.1), (x + t * 0.26, 0.26, -0.71 + abs(t) * 0.07), PAD)
    # tiny tail + cream belly patch
    m.E(0.6, (0, 0.95, 1.55), FUR, paint=True)
    m.E((2.3, 1.9, 1.0), (0, 1.35, -1.02), CREAM, paint=True)


def ears(m, mega=False):
    for sd in (-1, 1):
        x, y = sd * (1.48 if not mega else 1.35), (5.0 if not mega else 5.15)
        roll = sd * (32 if not mega else 18)
        m.E((0.86, 0.8, 0.5), (x, y, 0.0), FUR, (0, 0, roll), paint=True)
        m.E((0.5, 0.46, 0.2), (x - sd * 0.02, y - 0.02, -0.2), INEAR, (0, 0, roll))


def face(m, mega=False):
    m.E(MUZ_R, MUZ_C, CREAM, paint=True)
    m.E((0.58, 0.4, 0.38), (0, 3.82, -1.86), NOSE)
    m.E((0.18, 0.09, 0.08), (-0.1, 3.94, -2.02), WHITE, (0, 0, 15))
    m.B((0.05, 0.22, 0.05), (0, 3.56, -1.95), PAD)
    # happy smile arc hugging the muzzle with a little tongue blep in the middle
    n = 5
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        x, y = t * 0.36, 3.34 + t * t * 0.13
        m.B((0.19, 0.07, 0.1), (x, y, Model.front(MUZ_C, MUZ_R, x, y) + 0.02), MOUTH, (0, -t * 30, t * 30))
    m.E((0.24, 0.24, 0.14), (0, 3.24, Model.front(MUZ_C, MUZ_R, 0, 3.24) + 0.02), TONGUE)
    m.B((0.03, 0.12, 0.03), (0, 3.25, Model.front(MUZ_C, MUZ_R, 0, 3.25) - 0.05), "#e0507a")
    for sd in (-1, 1):
        x = sd * 0.78
        z = Model.front(HEAD_C, HEAD_R, x, 4.28)
        m.eye(x, 4.28, z + 0.12, 1.08, iris=IRIS, look=(-0.15, -0.05), blink=FUR)
        decal(m, "C", (0.06, 0.5, 0.5), HEAD_C, HEAD_R, on_head(sd * 1.18, 3.72), BLUSH, sink=-0.02, tr=0.2)



def cap(m):
    m.E((2.78, 1.5, 2.78), (0, 5.12, 0.0), CAP, m="Fabric")
    m.E((2.82, 0.22, 2.82), (0, 4.98, 0.0), CAP2, m="Fabric")                    # band
    # white round badge on the front with a little pizza-slice icon
    p, n = surf((0, 5.12, 0.0), (2.78, 1.5, 2.78), (0, 0.22, -1))
    disc(m, _add(p, n, -0.01), n, 0.8, 0.1, CAPW)
    up = _norm(_cross(n, (1, 0, 0)))
    if up[1] < 0:
        up = [-v for v in up]
    ic = _add(p, n, 0.06)
    tri(m, _add(ic, up, 0.17), _add(ic, up, -0.25), 0.21, 0.05, CHEESE2)
    m.add("B", (0.46, 0.1, 0.06), _add(_add(ic, up, 0.2), n, 0.005), CRUST2, euler((1, 0, 0), up))
    for (dx, du) in ((-0.06, 0.04), (0.06, -0.1)):
        disc(m, [ic[0] + dx + n[0] * 0.03, ic[1] + up[1] * du + n[1] * 0.03, ic[2] + up[2] * du + n[2] * 0.03], n, 0.09,
             0.03, PEP)
    # brim + top button
    m.E((2.05, 0.16, 1.5), (0, 5.0, -1.62), CAP2, (-8, 0, 0), m="Fabric")
    m.E((0.32, 0.18, 0.32), (0, 5.86, 0.0), CAPW)


def bow_tie(m):
    for sd in (-1, 1):
        m.E((0.5, 0.36, 0.22), (sd * 0.3, 2.72, -1.04), CAP, (0, 0, sd * 12))
    m.E((0.22, 0.24, 0.22), (0, 2.72, -1.14), CAP2)


def boxes(m):
    for i, y in enumerate((1.62, 1.96)):
        m.B((2.0, 0.32, 2.0), (0, y, -1.72), BOX, (0, 4 - i * 9, 0))
        m.B((2.03, 0.07, 2.03), (0, y, -1.72), BOXR, (0, 4 - i * 9, 0))
    top = (0, 2.13, -1.72)
    m.add("C", (0.04, 0.95, 0.95), (top[0], top[1] + 0.01, top[2]), BOXR, (0, 0, 90))
    # tiny slice icon on the lid (lying flat): 2 wedges pointing toward the viewer
    for sd in (-1, 1):
        za = (-sd, 0, 0)
        ya = (0, 0, -1)
        xa = _cross(ya, za)
        m.add("W", (0.04, 0.5, 0.25), (sd * 0.125, 2.17, -1.72), CHEESE, euler(xa, ya))
    m.B((0.52, 0.05, 0.1), (0, 2.18, -1.48), CRUST2)
    m.B((1.0, 0.04, 0.05), (0, 2.135, -2.62), BOX2, (0, -5, 0))                # lid seam
    m.E((0.24, 0.46, 0.14), (0.45, 1.6, -2.74), CHEESE)                         # cheese oozing out of the box
    m.E(0.2, (0.45, 1.36, -2.75), CHEESE)


def arms(m):
    for sd in (-1, 1):
        m.seg((sd * 1.45, 2.7, -0.2), (sd * 1.15, 1.95, -1.55), 0.8, FUR, kind="E", paint=True)
        m.E((0.62, 0.68, 0.7), (sd * 1.06, 1.86, -1.75), FUR, paint=True)
        m.E((0.3, 0.32, 0.12), (sd * 1.32, 1.84, -1.78), PAD, (0, sd * 90, 0))    # paw pad peeking out


# ------------------------------------------------------------------ the pizza slice cape
def pizza_cape(m, big=False):
    s = 1.18 if big else 1.0
    top, tip = (0, 3.0, 1.15), (0, 3.0 - (2.62 if big else 2.7), 1.15 + 1.25 * s)
    hw = 2.0 * s
    up, nrm, L = tri(m, top, tip, hw, 0.16, BREAD, off=-0.02)
    dn = [-v for v in up]
    ctip = [tip[i] + up[i] * 0.22 for i in range(3)]
    tri(m, [top[i] + dn[i] * 0.05 for i in range(3)], ctip, hw - 0.18, 0.08, CHEESE, off=0.1)
    # crust across the shoulders (rounded ends) with toasty spots
    m.add("C", (hw * 2 - 0.1, 0.62, 0.62), [top[i] + nrm[i] * 0.06 for i in range(3)], CRUST, (0, 0, 0))
    m.sym(lambda sd: m.E((0.4, 0.6, 0.62), [top[0] + sd * (hw - 0.05), top[1] + nrm[1] * 0.06, top[2] + nrm[2] * 0.06],
                         CRUST))

    def at(x, sdist, lift=0.0):
        return [top[i] + dn[i] * sdist + nrm[i] * (0.15 + lift) + (x if i == 0 else 0) for i in range(3)]

    for (x, sd_) in ((-1.2, 0.0), (0.5, 0.05), (1.45, 0.0)):
        disc(m, [top[0] + x, top[1] + 0.2, top[2] + 0.2], (0, 0.6, 0.8), 0.18, 0.05, CRUST2)
    peps = ((-0.85, 0.65, 0.66), (0.78, 0.7, 0.62), (0.0, 1.35, 0.64), (-0.32, 2.1, 0.5), (0.45, 1.85, 0.46))
    if big:
        peps = ((-0.95, 0.72, 0.62), (0.95, 0.76, 0.6), (0.0, 1.5, 0.66), (-0.12, 2.35, 0.42), (0.55, 2.0, 0.42),
                (-0.64, 1.62, 0.4), (1.62, 0.44, 0.36))
    for i, (x, d, w) in enumerate(peps):
        p = at(x, d)
        disc(m, p, nrm, w, 0.08, PEP)
        if i < 3:
            disc(m, [p[k] + nrm[k] * 0.03 + (0.1 if k == 0 else 0) for k in range(3)], nrm, w * 0.22, 0.04, PEP2)
    for (x, d, ang) in ((-0.3, 0.62, 30), (0.4, 1.15, -40), (-0.62, 1.35, 75)):
        p = at(x, d)
        a = math.radians(ang)
        m.add("B", (0.34, 0.05, 0.1), p, GREEN, euler((math.cos(a), math.sin(a) * up[1], math.sin(a) * up[2]), nrm))
    # melty cheese drips hanging from the side edges
    for sd in (-1, 1):
        for d in ((0.75, 1.75) if not big else (0.7, 1.5, 2.3)):
            hwd = (hw - 0.18) * (1 - d / L)
            p = [top[0] + sd * (hwd - 0.05), top[1] + dn[1] * d, top[2] + dn[2] * d + nrm[2] * 0.1]
            m.E((0.2, 0.55, 0.16), (p[0], p[1] - 0.22, p[2]), CHEESE2, m="Neon" if big else "SmoothPlastic")
            m.E(0.2, (p[0], p[1] - 0.5, p[2]), CHEESE2, m="Neon" if big else "SmoothPlastic")
    return top, up, nrm


# ------------------------------------------------------------------ Mega pieces
GOLDM, GLOW, EDGE, BLADE = "#ffcc33", "#ff2238", "#fff2a8", "#dfe6ee"


def pizza_crown(m):
    """Crown of little pizza slices standing tip-up on a golden crust band, each with a glowing pepperoni gem,
    and melted cheese dripping from the band down the head."""
    y = 5.05
    k = math.sqrt(1 - ((y - HEAD_C[1]) / (HEAD_R[1] / 2)) ** 2)
    rx, rz = HEAD_R[0] / 2 * k + 0.08, HEAD_R[2] / 2 * k + 0.08
    m.E((rx * 2, 0.36, rz * 2), (0, y, HEAD_C[2]), CRUST)
    m.E((rx * 2 + 0.04, 0.1, rz * 2 + 0.04), (0, y - 0.1, HEAD_C[2]), GOLDM, m="Metal")
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 36)
        nrm = (math.cos(a) / rx, 0, math.sin(a) / rz)
        nrm = _norm(nrm)
        base = (math.cos(a) * rx * 0.97, y + 0.03, HEAD_C[2] + math.sin(a) * rz * 0.97)
        h = 1.05 - abs(i - 2) * 0.12
        apex = (base[0] + nrm[0] * 0.18, base[1] + h, base[2] + nrm[2] * 0.18)
        ux = (-nrm[2], 0, nrm[0])
        tri2(m, base, apex, ux, 0.27, 0.14, CHEESE)
        g = [base[j] + (apex[j] - base[j]) * 0.4 + nrm[j] * 0.08 for j in range(3)]
        disc(m, g, nrm, 0.17, 0.06, GLOW if i % 2 == 0 else "#ff5a2e", m="Neon")
    # melted cheese running down from the band
    for (x, L) in ((0.0, 0.5), (-1.52, 0.48), (1.55, 0.42)):
        yc = y - 0.1 - L / 2
        p, n = decal(m, "E", (0.3, 0.12, L), HEAD_C, HEAD_R, on_head(x, yc), CHEESE2, sink=0.0)
        q, nq = surf(HEAD_C, HEAD_R, on_head(x, yc - L * 0.42))
        m.E((0.28, 0.28, 0.2), _add(q, nq, 0.03), CHEESE2)


def armour(m):
    # chest plate: a little pizza with a crust rim and a glowing pepperoni emblem
    m.E((2.7, 2.35, 1.3), (0, 1.9, -0.98), CRUST, m="SmoothPlastic")
    m.E((2.3, 1.95, 1.22), (0, 1.92, -1.05), CHEESE)
    p, n = surf((0, 1.92, -1.05), (2.3, 1.95, 1.22), (0, 0.05, -1))
    disc(m, _add(p, n, 0.0), n, 1.15, 0.14, GOLDM, m="Metal")
    disc(m, _add(p, n, 0.06), n, 0.86, 0.1, PEP)
    for (dx, dy, d) in ((-0.18, 0.14, 0.17), (0.2, 0.08, 0.13), (0.0, -0.22, 0.15)):
        disc(m, [p[0] + dx, p[1] + dy, p[2] - 0.12], n, d, 0.04, PEP2)
    disc(m, [p[0] - 0.22, p[1] + 0.24, p[2] - 0.125], n, 0.1, 0.03, "#ffffff", m="Neon")
    # shoulder pauldrons (crust domes dripping cheese)
    for sd in (-1, 1):
        m.E((1.35, 0.9, 1.4), (sd * 1.5, 2.95, -0.05), CRUST, (0, 0, sd * -18))
        m.E((1.0, 0.5, 1.05), (sd * 1.58, 3.22, -0.08), CHEESE, (0, 0, sd * -18))
        disc(m, (sd * 1.62, 3.42, -0.1), (sd * 0.35, 1, 0), 0.4, 0.06, PEP)
        m.E((0.2, 0.5, 0.16), (sd * 1.95, 2.55, -0.5), CHEESE2)
    # belt with a gold buckle
    yb = 0.82
    k = math.sqrt(1 - ((yb - TORSO_C[1]) / (TORSO_R[1] / 2)) ** 2)
    m.E((TORSO_R[0] * k + 0.14, 0.34, TORSO_R[2] * k + 0.14), (0, yb, TORSO_C[2]), CRUST2)
    zf = TORSO_C[2] - (TORSO_R[2] * k + 0.14) / 2
    m.B((0.62, 0.46, 0.14), (0, yb, zf + 0.02), GOLDM, m="Metal")
    m.B((0.36, 0.24, 0.1), (0, yb, zf - 0.04), PEP)
    # crust greaves on the legs
    for sd in (-1, 1):
        m.C(0.42, 1.08, (sd * 0.82, 0.62, -0.12), CRUST, axis="y")


def cutter_arm(m):
    """Right arm raised, holding a giant pizza-cutter sword: steel wheel with a glowing edge on a gold fork."""
    m.seg((1.45, 2.75, -0.2), (1.95, 3.35, -0.85), 0.82, FUR, kind="E", paint=True)
    m.C(0.42, 0.84, (1.83, 3.22, -0.7), CRUST, r=euler((0.5, 0.6, -0.65), (0, 0, 1)))       # gauntlet
    hand = (2.02, 3.45, -0.98)
    ax = _norm((0.15, 1, -0.25))
    h0 = _add(hand, ax, -0.6)
    h1 = _add(hand, ax, 0.62)
    m.seg(h0, h1, 0.26, CAP)                                                  # handle
    for k in (-0.38, 0.38):                                                   # grip bands
        m.add("C", (0.08, 0.3, 0.3), _add(hand, ax, k), GOLDM, euler(ax, (0, 0, 1)), m="Metal")
    m.E((0.34, 0.3, 0.34), h0, GOLDM, m="Metal")                              # pommel
    m.E((0.7, 0.7, 0.7), hand, FUR, paint=True)
    wn = (1.0, 0.0, -0.8)                                                     # wheel axle, perpendicular to the handle
    wn = _norm([wn[i] - ax[i] * sum(wn[j] * ax[j] for j in range(3)) for i in range(3)])
    side = _cross(ax, wn)
    m.add("B", (0.2, 0.16, 0.5), h1, GOLDM, euler(side, ax), m="Metal")             # fork base
    hub = _add(h1, ax, 0.95)
    disc(m, hub, wn, 2.0, 0.06, EDGE, m="Neon")                               # glowing sharp edge
    disc(m, hub, wn, 1.86, 0.12, BLADE)                                       # steel wheel
    u = side
    v = _cross(wn, u)
    for k in range(4):                                                        # wheel cut-outs
        a = math.radians(45 + k * 90)
        disc(m, [hub[i] + (u[i] * math.cos(a) + v[i] * math.sin(a)) * 0.52 for i in range(3)], wn, 0.3, 0.14,
             "#a9b4c4")
    for sd in (-1, 1):                                                        # fork arms on both sides of the wheel
        m.seg(_add(h1, wn, sd * 0.18), _add(hub, wn, sd * 0.18), 0.13, GOLDM, m="Metal")
    disc(m, hub, wn, 0.42, 0.5, GOLDM, m="Metal")                             # axle cap


def shield_arm(m):
    """Left arm holding a round pizza shield."""
    m.seg((-1.45, 2.7, -0.2), (-1.8, 2.05, -0.85), 0.8, FUR, kind="E", paint=True)
    m.E((0.64, 0.66, 0.66), (-1.85, 1.98, -0.98), FUR, paint=True)
    c = (-2.05, 1.95, -1.3)
    n = _norm((-0.8, 0.1, -0.75))
    disc(m, c, n, 2.3, 0.3, CRUST)
    disc(m, _add(c, n, 0.12), n, 1.95, 0.1, CHEESE)
    u = _norm(_cross((0, 1, 0), n))
    v = _cross(n, u)
    for (a, r, d) in ((0.3, 0.55, 0.48), (2.0, 0.6, 0.48), (3.6, 0.55, 0.44), (5.0, 0.62, 0.44), (0, 0, 0.5)):
        p = [c[i] + n[i] * 0.18 + (u[i] * math.cos(a) + v[i] * math.sin(a)) * r for i in range(3)]
        disc(m, p, n, d, 0.06, PEP)
    for (a, r, sp) in ((1.15, 0.7, 30), (4.3, 0.35, -50)):
        p = [c[i] + n[i] * 0.18 + (u[i] * math.cos(a) + v[i] * math.sin(a)) * r for i in range(3)]
        sa = math.radians(sp)
        m.add("B", (0.32, 0.05, 0.1), p, GREEN, euler([u[i] * math.cos(sa) + v[i] * math.sin(sa) for i in range(3)], n))


# ------------------------------------------------------------------ build
def build(stage=1):
    m = Model()
    mega = stage == 2
    body(m, mega)
    ears(m, mega)
    face(m, mega)
    if not mega:
        cap(m)
        bow_tie(m)
        boxes(m)
        arms(m)
        pizza_cape(m)
        m.fx.append("sparkle")
        return m
    # ---------------------------------------------------------------- Mega: Pizza Paladin
    pizza_crown(m)
    armour(m)
    cutter_arm(m)
    shield_arm(m)
    pizza_cape(m, big=True)
    m.fx.append("sparkle")
    return m
