"""BurritoBandito - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chubby toasted-tortilla burrito standing in a crinkled foil wrapper, lettuce, tomato, cheese,
rice and beans bursting out of the top like hair, a black bandit mask with big eyes, cheeky cocked brows,
a grin with a gold tooth, a red polka-dot neckerchief, a brown cowboy hat with a chili charm, cowboy boots
with spurs, one hand on the hip and a stolen bottle of hot sauce held up in the other.
Mega: El Jefe Dorado - the outlaw boss: gold foil wrapper, extra-loaded fillings (guacamole, sour cream,
glowing jalapeno slices), a black hat with a gold brim and band and a ruby concho, a belt with a big gold
buckle, a rocket pack of two jumbo hot-sauce bottles blasting neon flames, a loot sack of gold coins and
glowing spurs; spicy fire sparks.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403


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

    def seg(self, p0, p1, d, c, kind="C", **kw):
        self.m.seg(self.pt(p0), self.pt(p1), d, c, kind=kind, **kw)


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


def surface_line(m, c, r, pts, w, color, sink=0.02):
    """Thin line (mouth, seams) drawn along an ellipsoid's front surface through (x, y) points."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        spin = -math.degrees(math.atan2(y1 - y0, x1 - x0))
        decal(m, "B", (L + w * 0.6, 0.08, w), c, r, fdir(c, r, (x0 + x1) / 2, (y0 + y1) / 2), color, spin=spin,
              sink=sink)


def tube(md, pts, d, color, kind="E", taper=0.0, **kw):
    """Chain of segments through points (curved handles, tails, mustache curls). taper shrinks d per segment."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        md.seg(a, b, max(0.05, d - taper * i), color, kind=kind, **kw)


def cyl_pt(cx, cz, r, ang, y):
    """Point on a vertical circle; ang 0 = front (-Z), positive = toward +X."""
    a = math.radians(ang)
    return (cx + math.sin(a) * r, y, cz - math.cos(a) * r)


ID = "BurritoBandito"


# ------------------------------------------------------------------ palette
TORT, TORT2, CHAR = "#f0c67e", "#d9a457", "#a8692e"
FOIL, FOIL2, FOIL3 = "#cdd3dd", "#eef1f6", "#aab2bf"
GFOIL, GFOIL2, GFOIL3 = "#ffcc33", "#ffe58a", "#e0a419"
MASK = "#23202b"
BAND, BAND2 = "#e23b3b", "#b32424"
BROW = "#4a2a14"
RICE = "#fff4dc"
LETT, LETT2 = "#6fcf3f", "#4fb52e"
TOMATO, CHEESE, BEAN = "#e63946", "#ffd23f", "#6b3e26"
HAT, HAT2 = "#8a5532", "#6b3f22"
BOOT, BOOT2 = "#9a5b2e", "#5e3418"
GOLDC, GOLD2 = "#ffcc33", "#d9a21b"
R = 1.3                                            # burrito radius


def fz(x, r=R):
    """z of the front surface of a vertical cylinder of radius r at x."""
    return -math.sqrt(max(0.0, r * r - x * x))


def ang_pt(a, y, r=R):
    t = math.radians(a)
    return (math.sin(t) * r, y, -math.cos(t) * r)


def burrito(m, top, foil_top, mega=False):
    """Tortilla roll standing in a crinkled foil wrapper (gold foil on the Mega)."""
    h = top - 0.35 - 0.95
    m.C(h, R * 2, (0, 0.95 + h / 2, 0), TORT, axis="y", paint=True)
    m.E((R * 2, 1.3, R * 2), (0, top - 0.35, 0), TORT, paint=True)                 # rounded top of the roll
    # the tortilla's loose edge spiralling around the back, toasted grill spots
    edge = [ang_pt(a, y, R + 0.03) for a, y in ((70, foil_top + 0.25), (125, foil_top + 0.75), (180, foil_top + 1.25),
                                               (235, foil_top + 1.75))]
    tube(m, edge, 0.17, TORT2, paint=True)
    for a, y, d in ((-125, 0.55, 0.3), (-62, 0.25, 0.22), (58, 0.4, 0.26), (140, 0.95, 0.3), (-165, 1.3, 0.24)):
        p = ang_pt(a, foil_top + y, R + 0.005)
        m.add("C", (0.05, d, d), p, CHAR, (0, -a + 90, 0), paint=True)
    # foil wrapper with a crinkled upper edge and crease highlights
    f1, f2, f3 = (GFOIL, GFOIL2, GFOIL3) if mega else (FOIL, FOIL2, FOIL3)
    fh = foil_top - 0.95
    m.C(fh, R * 2 + 0.14, (0, 0.95 + fh / 2, 0), f1, axis="y")
    m.E((R * 2 + 0.14, 1.2, R * 2 + 0.14), (0, 0.95, 0), f1)
    for k in range(10):
        a = k * 36 + 8
        x, _, z = ang_pt(a, 0, R + 0.08)
        m.E((0.62, 0.32, 0.16), (x, foil_top, z), f2 if k % 2 else f1, (0, -a, 20 if k % 2 else -20))
    for a, y, roll in ((-38, foil_top - 0.45, -25), (30, foil_top - 0.7, 25), (-70, 0.75, -20)):
        x, _, z = ang_pt(a, 0, R + 0.06)
        m.E((0.07, 0.42, 0.06), (x, y, z), f2 if not mega else WHITE, (0, -a, roll))
    m.E((0.05, 0.3, 0.06), ang_pt(8, foil_top - 0.35, R + 0.06), f3, (0, -8, 10))


def leaf(m, a, y, r, size, color, droop=22):
    """Lettuce leaf hanging over the tortilla rim at angle a (0 = front)."""
    t = math.radians(a)
    d = math.radians(droop)
    xa = (math.sin(t) * math.cos(d), -math.sin(d), -math.cos(t) * math.cos(d))
    p = (math.sin(t) * r, y, -math.cos(t) * r)
    m.add("E", size, p, color, euler(xa, (0, 1, 0)))


def fillings(m, top, mega=False):
    m.E((1.9, 0.75, 1.9), (0, top + 0.2, 0), RICE)
    for k in range(8):
        a = k * 45 + 22.5
        leaf(m, a, top + 0.22, 0.85, (1.05 if mega else 0.95, 0.2, 0.62), LETT if k % 2 else LETT2, droop=32)
    for (a, r, y, rot) in ((-25, 0.55, 0.52, (20, 30, 10)), (60, 0.62, 0.48, (-15, 50, 20)), (165, 0.5, 0.55, (10, 15, -20))):
        x, _, z = ang_pt(a, 0, r)
        m.B((0.34, 0.32, 0.34), (x, top + y, z), TOMATO, rot)
    for (a, r, yaw) in ((18, 0.62, 30), (-95, 0.6, -60), (125, 0.65, 80)):
        x, _, z = ang_pt(a, 0, r)
        m.B((0.6, 0.09, 0.14), (x, top + 0.5, z), CHEESE, (0, yaw, 14))
    for (a, r) in ((-150, 0.62), (-60, 0.68)):
        x, _, z = ang_pt(a, 0, r)
        m.E((0.3, 0.22, 0.22), (x, top + 0.48, z), BEAN, (0, a, 0))
    if mega:
        m.E((0.9, 0.55, 0.85), (0.15, top + 0.62, 0.1), "#8fd14f")          # guacamole scoop
        m.E((0.55, 0.36, 0.5), (-0.3, top + 0.72, -0.25), "#fffaf0")       # sour cream dollop
        for a in (-60, 60, 180):
            x, _, z = ang_pt(a, 0, 0.75)
            m.add("C", (0.08, 0.34, 0.34), (x, top + 0.62, z), "#9dff5c", (0, -a, 70), m="Neon")


def face(m, ey, mega=False):
    """Black bandit mask with the eyes on it, cheeky brows, grin with a gold tooth, blush."""
    m.C(0.42, R * 2 + 0.08, (0, ey, 0), MASK, axis="y", m="Fabric")
    for sd in (-1, 1):
        m.E((1.02, 0.92, 0.4), (sd * 0.5, ey + 0.02, fz(0.5, R) + 0.12), MASK, (0, -sd * 22, 0), m="Fabric")
    m.E((0.52, 0.44, 0.3), (0.3, ey, R + 0.1), MASK, m="Fabric")                          # knot at the back
    for sd in (-1, 1):
        m.E((0.24, 0.8, 0.1), (0.3 + sd * 0.2, ey - 0.45, R + 0.16), MASK, (8, 0, sd * 18), m="Fabric")
    for sd in (-1, 1):
        x = sd * 0.5
        m.eye(x, ey + 0.02, fz(x, R + 0.04) - 0.03, 0.86, iris="#6b3a16", look=(0.15, -0.05), blink=MASK)
    # one brow cocked up, the other low: cheeky bandit look
    for x, dy, roll in ((-0.5, 0.55, 14), (0.52, 0.47, 18)):
        yaw = -math.degrees(math.asin(x / R))
        m.B((0.56, 0.15, 0.14), (x, ey + dy, fz(x) - 0.03), BROW, (0, yaw, roll))
    # big grin with a tongue, a gold tooth and a white tooth
    gy = ey - 0.66
    m.E((0.92, 0.46, 0.24), (0, gy, fz(0) + 0.07), MOUTH)
    m.E((0.48, 0.2, 0.14), (0.04, gy - 0.11, fz(0) - 0.04), TONGUE)
    m.B((0.15, 0.13, 0.06), (0.14, gy + 0.14, fz(0) - 0.03), GOLDC, m="Metal")
    m.B((0.15, 0.13, 0.06), (-0.05, gy + 0.14, fz(0) - 0.03), WHITE)
    for sd in (-1, 1):
        x, y, z = ang_pt(sd * 42, gy + 0.22, R + 0.01)
        m.add("C", (0.05, 0.42, 0.42), (x, y, z), BLUSH, (0, 90 - sd * 42, 0), tr=0.25)


def neckerchief(m, y, mega=False):
    """Red polka-dot bandana tied around the neck, with the bib hanging in front."""
    m.C(0.3, R * 2 + 0.18, (0, y, 0), BAND, axis="y", m="Fabric")
    # the bib: two mirrored wedges make a flat triangle pointing down
    bz = fz(0, R + 0.2)
    for sd in (-1, 1):
        m.W((0.1, 0.8, 0.52), (sd * 0.26, y - 0.27, bz), BAND, euler((0, 0, -sd), (0, -1, 0)), m="Fabric")
    m.E((0.42, 0.3, 0.28), (0.48, y + 0.02, fz(0.48, R + 0.14)), BAND2, m="Fabric")       # knot
    dot = GOLDC if mega else WHITE
    for x, dy in ((-0.22, -0.02), (0.2, -0.04), (0.0, -0.3)):
        m.C(0.04, 0.12, (x, y + dy, bz - 0.06), dot, axis="z")
    for a in (-55, 125):
        m.add("C", (0.04, 0.12, 0.12), ang_pt(a, y + 0.02, R + 0.1), dot, (0, 90 - a, 0))


def cowboy_hat(m, base, w, tilt, mega=False):
    """Cowboy hat: rolled-up brim sides, pinched crown, band with a charm."""
    f = Frame(m, base, tilt)
    felt, felt2 = ("#24202c", "#141119") if mega else (HAT, HAT2)
    band = GOLDC if mega else BAND
    if mega:
        f.E((w * 2.38, 0.12, w * 2.02), (0, -0.03, 0), GOLDC, m="Metal")                     # gold brim edge
    f.E((w * 2.3, 0.16, w * 1.96), (0, 0, 0), felt)
    for sd in (-1, 1):
        f.E((w * 0.7, 0.16, w * 1.7), (sd * w * 1.02, 0.16, 0), felt, (0, 0, sd * 38))
    f.C(w * 0.62, w * 1.0, (0, w * 0.31, 0), felt)
    f.E((w * 1.0, w * 0.5, w * 1.0), (0, w * 0.62, 0), felt)
    f.E((w * 0.2, w * 0.14, w * 0.78), (0, w * 0.86, 0), felt2)                              # crease
    f.C(w * 0.18, w * 1.03, (0, w * 0.1, 0), band, m="Metal" if mega else "Fabric")
    if mega:
        f.C(0.08, w * 0.42, (0, w * 0.16, -w * 0.52), GOLDC, axis="z", m="Metal")             # gold concho
        f.E((w * 0.2, w * 0.2, 0.1), (0, w * 0.16, -w * 0.57), "#ff3d3d", m="Neon")
    else:
        f.E((w * 0.2, w * 0.3, w * 0.16), (w * 0.3, w * 0.12, -w * 0.45), TOMATO, (0, 0, -30))  # chili charm
        f.E((w * 0.08, w * 0.12, w * 0.08), (w * 0.37, w * 0.28, -w * 0.45), LETT2)


def boots(m, mega=False):
    for sd in (-1, 1):
        x = sd * 0.6
        m.C(0.55, 0.62, (x, 0.55, -0.15), BOOT, axis="y")                                   # shaft
        m.E((0.66, 0.44, 1.0), (x, 0.24, -0.36), BOOT)
        m.E((0.72, 0.12, 1.06), (x, 0.06, -0.36), BOOT2)
        if mega:
            m.add("C", (0.06, 0.3, 0.3), (x + sd * 0.33, 0.3, 0.06), "#ff3d3d", (0, 0, 0), m="Neon")
        m.E((0.5, 0.1, 0.3), (x, 0.79, -0.18), BOOT2)                                         # boot cuff stitch


def arm(m, sh, el, hand, d=0.48):
    m.seg(sh, el, d, TORT, kind="E", paint=True)
    m.E(0.46, hand, TORT, paint=True)


def hot_sauce(m, x, y, z, s=1.0, neon=False):
    """Hot-sauce bottle standing at (x, y = bottom, z)."""
    m.C(0.85 * s, 0.42 * s, (x, y + 0.42 * s, z), "#e63946", axis="y")
    m.C(0.3 * s, 0.44 * s, (x, y + 0.4 * s, z), WHITE, axis="y")
    m.C(0.22 * s, 0.24 * s, (x, y + 0.95 * s, z), "#e63946", axis="y")
    m.C(0.16 * s, 0.3 * s, (x, y + 1.12 * s, z), "#2a9d3a" if not neon else "#9dff5c", axis="y",
        m="Neon" if neon else "SmoothPlastic")
    m.E((0.16 * s, 0.14 * s, 0.06), (x, y + 0.4 * s, z - 0.22 * s), "#ff8c1a")


# ------------------------------------------------------------------ Mega pieces
def belt(m, y):
    """Leather belt over the gold foil with a big gold buckle and a ruby."""
    m.C(0.26, R * 2 + 0.24, (0, y, 0), "#5e3418", axis="y")
    m.B((0.56, 0.4, 0.1), (0, y, fz(0, R + 0.13) - 0.02), GOLDC, m="Metal")
    m.B((0.24, 0.16, 0.06), (0, y, fz(0, R + 0.13) - 0.08), "#ff3d3d", m="Neon")


def rocket_pack(m, y0):
    """Two jumbo hot-sauce bottles strapped to the back as rockets, blasting neon flames."""
    m.E((1.9, 1.7, 0.5), (0, y0 + 0.95, R - 0.05), "#6b3f22")                             # leather back plate
    for sd in (-1, 1):
        x, z = sd * 0.5, R + 0.38
        m.C(1.55, 0.66, (x, y0 + 0.78, z), "#e63946", axis="y")
        m.C(0.5, 0.68, (x, y0 + 0.75, z), WHITE, axis="y")
        m.C(0.3, 0.36, (x, y0 + 1.68, z), "#e63946", axis="y")
        m.C(0.2, 0.42, (x, y0 + 1.9, z), "#9dff5c", axis="y", m="Neon")
        m.C(0.12, 0.5, (x, y0, z), "#3b3b46", axis="y")                                     # nozzle
        m.E((0.5, 0.9, 0.5), (x, y0 - 0.45, z), "#ff7a1a", m="Neon", tr=0.15)
        m.E((0.28, 0.55, 0.28), (x, y0 - 0.32, z), "#fff06a", m="Neon")


def money_sack(m, hand):
    """Fat burlap loot sack with a gold coin badge, held up in one hand, a coin popping out."""
    x, y, z = hand
    sc = (x - 0.15, y + 0.75, z - 0.05)
    m.E((1.15, 1.2, 1.05), sc, "#c9a26b", m="Fabric")
    m.C(0.2, 0.44, (sc[0], sc[1] + 0.62, sc[2]), "#8a5a2b", axis="y", m="Fabric")
    m.E((0.6, 0.36, 0.55), (sc[0], sc[1] + 0.82, sc[2]), "#c9a26b", m="Fabric")
    m.C(0.08, 0.6, (sc[0], sc[1] - 0.05, sc[2] - 0.5), GOLDC, axis="z", m="Metal")
    m.B((0.1, 0.36, 0.05), (sc[0], sc[1] - 0.05, sc[2] - 0.56), GOLD2)
    for dx, dz, roll in ((0.1, 0.0, 20), (-0.12, -0.1, -35)):
        m.add("C", (0.07, 0.36, 0.36), (sc[0] + dx, sc[1] + 1.02, sc[2] + dz), GOLDC, (0, 0, roll), m="Metal")


def build(stage=1):
    m = Model()
    mega = stage == 2
    top = 4.15 if mega else 3.85
    foil_top = 1.85 if mega else 1.7
    ey = top - 0.95
    burrito(m, top, foil_top, mega)
    fillings(m, top, mega)
    face(m, ey, mega)
    neckerchief(m, foil_top + 0.15, mega)
    boots(m, mega)
    if not mega:
        # right hand on the hip, left hand holding up a stolen bottle of hot sauce
        arm(m, (1.18, 2.3, 0.0), (1.66, 1.92, -0.12), (1.52, 1.74, -0.2))
        arm(m, (-1.18, 2.4, 0.0), (-1.74, 2.95, -0.28), (-1.8, 3.05, -0.32))
        hot_sauce(m, -1.8, 3.02, -0.34)
        cowboy_hat(m, (0, top + 0.42, 0.3), 1.2, (16, 0, 7))
        return m

    # ---------------------------------------------------------------- Mega: El Jefe Dorado
    belt(m, foil_top - 0.4)
    rocket_pack(m, 1.15)
    # right hand on the hip, left hand hauling a loot sack of gold coins
    arm(m, (1.18, 2.45, 0.0), (1.68, 2.05, -0.12), (1.54, 1.88, -0.2))
    arm(m, (-1.18, 2.55, 0.0), (-1.72, 2.2, -0.3), (-1.85, 2.15, -0.35))
    money_sack(m, (-1.85, 2.15, -0.35))
    cowboy_hat(m, (0, top + 0.45, 0.3), 1.4, (16, 0, -6), mega=True)
    m.fx.append("fire")
    m.fx.append("sparkle")
    return m
