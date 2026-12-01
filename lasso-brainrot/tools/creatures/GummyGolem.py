"""GummyGolem - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chunky translucent pink gummy-bear golem: barrel chest with a glowing heart core, big round ears,
a pale muzzle with a gumdrop nose, determined brows, huge golem forearms and knuckle fists wrapped in red
licorice bands, stubby legs with toe beans, lime/orange/lemon gummy chunks stuck on like golem stones,
a sprinkle of sugar crystals and a little swirl lollipop stuck in his head.
Mega: Candy Titan - deeper raspberry gummy, giant swirl-lollipop shoulder armour, a chocolate-bar chest plate
around the blazing heart, a licorice belt with a candy buckle, jawbreaker knuckles, glowing rock-candy
crystals on the back and a gumdrop crown.
"""
import math  # noqa: F401
import random  # noqa: F401
from kit import *  # noqa: F401,F403

ID = "GummyGolem"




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


def ering(m, c, rad, dy, color, th=0.14, grow=0.05, r=(0, 0, 0), **kw):
    """Ring slice hugging a (rotated) ellipsoid at local height dy (stripes, bands, collars)."""
    k = math.sqrt(max(0.02, 1 - (dy / (rad[1] / 2)) ** 2))
    pos = Frame(m, c, r).pt((0, dy, 0))
    m.E((rad[0] * k + grow, th, rad[2] * k + grow), pos, color, r, **kw)


# ------------------------------------------------------------------ palette
PINK, PINK_L, PINK_M, PINK_D = "#ff5aa0", "#ffc2dc", "#ff9cc6", "#d9307a"
RASP, RASP_L = "#e8306f", "#ff8db5"
CORE, NOSE = "#ff2d7a", "#c2185b"
LIME, ORANGE, LEMON, MINT = "#7be05a", "#ffa62b", "#ffe14d", "#5fe0c8"
LICORICE, LICO_D = "#e0223f", "#8f0f24"
CHOC, CHOC_L = "#6b3a1f", "#8a5030"
SUGAR = "#ffffff"

TORSO_C, TORSO_R = (0, 2.55, 0.1), (3.2, 2.8, 2.5)
HEAD_C, HEAD_R = (0, 4.62, -0.25), (2.7, 2.4, 2.3)
EYE_Y = 4.82


def gummy(mega):
    col = RASP if mega else PINK
    return col, dict(m="Glass", tr=0.18, paint=True)


def torso(m, mega=False):
    col, G = gummy(mega)
    m.E(TORSO_R, TORSO_C, col, **G)
    # glossy gummy shine streaks
    for c, r, d, sz in ((TORSO_C, TORSO_R, (-0.55, 0.45, -0.7), (0.7, 0.05, 0.2)),
                        (TORSO_C, TORSO_R, (-0.7, 0.2, -0.65), (0.22, 0.05, 0.16)),
                        (HEAD_C, HEAD_R, (-0.45, 0.75, -0.5), (0.6, 0.05, 0.18))):
        decal(m, "E", sz, c, r, d, WHITE, spin=-35, sink=-0.01, tr=0.35)
    # glowing heart core set into the chest (+ soft glow halo)
    y = 2.85
    z = Model.front(TORSO_C, TORSO_R, 0, y)
    m.E((1.3, 1.2, 0.5), (0, y - 0.05, z + 0.12), "#ffd0e4", m="Glass", tr=0.45)
    for sd in (-1, 1):
        m.E(0.56, (sd * 0.2, y + 0.1, z - 0.05), CORE, m="Neon")
    m.B((0.56, 0.56, 0.4), (0, y - 0.16, z - 0.03), CORE, (0, 0, 45), m="Neon")
    m.E(0.16, (-0.24, y + 0.24, z - 0.3), WHITE, m="Neon")


def head(m, mega=False):
    col, G = gummy(mega)
    m.E(HEAD_R, HEAD_C, col, **G)
    for sd in (-1, 1):
        ec = (sd * 1.0, 5.68, -0.1)
        m.E((0.98, 0.98, 0.8), ec, col, **G)
        m.E((0.56, 0.56, 0.2), (ec[0] * 1.02, ec[1] - 0.02, ec[2] - 0.34), PINK_M)
    # muzzle, gumdrop nose, smile + tooth
    my = EYE_Y - 0.65
    zm = Model.front(HEAD_C, HEAD_R, 0, my)
    m.E((1.25, 0.86, 0.72), (0, my, zm + 0.22), PINK_L if not mega else RASP_L)
    m.E((0.46, 0.32, 0.28), (0, my + 0.25, zm - 0.12), NOSE)
    m.E(0.1, (-0.08, my + 0.32, zm - 0.24), WHITE, m="Neon")
    m.smile(0, my - 0.15, zm - 0.12, 0.52)
    m.B((0.13, 0.13, 0.06), (0.1, my - 0.23, zm - 0.12), WHITE)
    for sd in (-1, 1):
        x = sd * 0.56
        z = Model.front(HEAD_C, HEAD_R, x, EYE_Y) + 0.13
        m.eye(x, EYE_Y, z, 0.76, iris="#7a1f4a", look=(0, -0.05), blink=col)
        zb = Model.front(HEAD_C, HEAD_R, sd * 0.6, EYE_Y + 0.52)
        m.B((0.52, 0.14, 0.14), (sd * 0.6, EYE_Y + 0.52, zb + 0.02), PINK_D, (0, sd * 12, -sd * 14))
    m.blush(EYE_Y - 0.45, Model.front(HEAD_C, HEAD_R, 0.95, EYE_Y - 0.45) - 0.01, 0.95, 0.42)


def arm(m, sd, mega=False):
    col, G = gummy(mega)
    sh = (sd * 1.68, 3.4, 0.1)
    el = (sd * 2.12, 2.25, 0.0)
    wr = (sd * 2.28, 1.35, -0.25)
    fist = (sd * 2.3, 0.9, -0.3)
    m.E(1.38, sh, col, **G)
    m.seg(sh, el, 0.95, col, kind="E", **G)
    m.seg(el, wr, 1.2, col, kind="E", **G)
    m.E((1.5, 1.3, 1.5), fist, col, **G)
    # knuckles / jawbreakers
    for k in (-1, 0, 1):
        kc = (fist[0] + k * 0.38, 0.76, fist[2] - 0.64)
        if mega:
            m.E(0.44, kc, (LEMON, MINT, ORANGE)[k + 1], m="SmoothPlastic")
        else:
            m.E(0.38, kc, col, **G)
    m.E((0.44, 0.56, 0.46), (fist[0] - sd * 0.66, 1.05, fist[2] - 0.28), col, **G)  # thumb
    # licorice wrist band
    d = [wr[i] - el[i] for i in range(3)]
    p = [el[i] + d[i] * 0.72 for i in range(3)]
    m.add("C", (0.3, 1.3, 1.3), p, LICO_D if mega else LICORICE, euler(d, (0, 0, 1)))
    p2 = [el[i] + d[i] * 0.72 for i in range(3)]
    m.add("C", (0.1, 1.34, 1.34), p2, WHITE if not mega else "#ffd23f", euler(d, (0, 0, 1)))


def legs(m, mega=False):
    col, G = gummy(mega)
    for sd in (-1, 1):
        m.E((1.3, 1.35, 1.3), (sd * 0.8, 0.85, 0.15), col, **G)
        m.E((1.35, 0.6, 1.62), (sd * 0.82, 0.3, -0.12), col, **G)
        for k in (-1, 0, 1):
            m.E((0.36, 0.32, 0.36), (sd * 0.82 + k * 0.36, 0.2, -0.86), col, **G)


def chunks(m, worm=True):
    """Other-flavour gummy chunks pressed in like golem stones + a sour gummy worm draped over a shoulder."""
    G = dict(m="Glass", tr=0.05)
    for (c, r), d, col, s in (
        (((-1.68, 3.4, 0.1), (1.38, 1.38, 1.38)), (-0.35, 0.9, -0.3), LIME, (0.7, 0.36, 0.6)),
        ((TORSO_C, TORSO_R), (0.9, -0.35, -0.55), LEMON, (0.6, 0.3, 0.5)),
        ((TORSO_C, TORSO_R), (-0.75, -0.75, -0.45), ORANGE, (0.55, 0.28, 0.48)),
        (((2.12, 2.25, 0.0), (1.1, 1.1, 1.1)), (0.7, 0.1, -0.7), LIME, (0.5, 0.26, 0.42)),
    ):
        decal(m, "E", s, c, r, d, col, spin=30, sink=0.08, **G)
    if not worm:
        return
    # gummy worm over the right shoulder (orange/lime segments)
    pts = [(1.25, 4.0, -0.45), (1.75, 4.15, -0.5), (2.25, 3.85, -0.35), (2.45, 3.25, -0.4), (2.5, 2.75, -0.62)]
    for k in range(len(pts) - 1):
        m.seg(pts[k], pts[k + 1], 0.3, (ORANGE, LIME)[k % 2], kind="E", m="Glass", tr=0.05)
    m.E(0.3, pts[0], ORANGE, m="Glass", tr=0.05)


def sugar(m, n=16, seed=11):
    rnd = random.Random(seed)
    for i in range(n):
        c, r = ((TORSO_C, TORSO_R), (HEAD_C, HEAD_R))[i % 2]
        d = (rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.9), rnd.uniform(-1, 0.2))
        p, nrm = surf(c, r, d)
        if abs(p[0]) < 0.9 and p[1] > 4.0 and p[2] < -0.8:
            continue  # keep the face clear
        m.B((0.13, 0.13, 0.13), p, SUGAR, (rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)))


def lollipop(m):
    """Swirl lollipop held up in the left fist like a torch."""
    base, tip = (-2.3, 1.05, -0.95), (-2.3, 2.75, -1.55)
    m.seg(base, tip, 0.14, WHITE, kind="C")
    c = (tip[0], tip[1] + 0.35, tip[2] - 0.05)
    m.C(0.2, 1.05, c, "#ff4fa0", axis="z")
    for k, (dd, col) in enumerate(((0.82, WHITE), (0.56, MINT), (0.28, WHITE))):
        m.C(0.24 + k * 0.04, dd, c, col, axis="z")


# ------------------------------------------------------------------ Mega pieces
def pauldron(m, sd):
    """Giant swirl lollipop strapped on the shoulder (tilted to face the camera), stick pointing up and back."""
    c = (sd * 1.95, 3.9, -0.05)
    n = _norm((sd * 0.62, 0.45, -0.62))
    up = (0, 1, 0)
    m.add("C", (0.32, 2.05, 2.05), c, "#ff3d8b", euler(n, up))
    for k, (dd, col) in enumerate(((1.66, WHITE), (1.24, MINT), (0.82, WHITE), (0.4, LEMON))):
        p = [c[i] + n[i] * (0.03 + k * 0.025) for i in range(3)]
        m.add("C", (0.32, dd, dd), p, col, euler(n, up))
    m.add("C", (0.36, 2.1, 2.1), [c[i] - n[i] * 0.06 for i in range(3)], "#c81e63", euler(n, up))  # rim
    s0 = [c[i] - n[i] * 0.25 for i in range(3)]
    m.seg(s0, (sd * 1.35, 5.0, 1.05), 0.17, WHITE, kind="C")
    m.C(0.12, 0.2, (sd * 1.35, 5.0, 1.05), "#ff3d8b", axis="y")


def chest_deco(m):
    """Royal-icing dots piped around the heart core."""
    y0 = 2.85
    for k in range(9):
        a = math.radians(90 + k * 40)
        x, y = math.cos(a) * 0.72, y0 + 0.02 + math.sin(a) * 0.62
        z = Model.front(TORSO_C, TORSO_R, x, y)
        m.E(0.2, (x, y, z - 0.02), WHITE)


def candy_cane(m):
    """Striped candy-cane staff held up in the left fist."""
    pts = [(-2.3, 0.95, -0.98), (-2.3, 1.55, -1.18), (-2.3, 2.15, -1.38), (-2.3, 2.75, -1.58), (-2.3, 3.3, -1.76)]
    for k in range(len(pts) - 1):
        m.seg(pts[k], pts[k + 1], 0.26, ("#e8283c", WHITE)[k % 2], kind="C")
    cx, cy, cz = -2.3 + 0.36, 3.3, -1.76
    prev = pts[-1]
    for k in range(1, 4):
        a = math.radians(180 - k * 50)
        p = (cx + math.cos(a) * 0.36, cy + math.sin(a) * 0.4, cz)
        m.seg(prev, p, 0.26, ("#e8283c", WHITE)[(k + 1) % 2], kind="E")
        prev = p


def belt(m):
    y = 1.38
    ering(m, TORSO_C, TORSO_R, y - TORSO_C[1], "#2a1420", th=0.3, grow=0.12)
    z = Model.front(TORSO_C, TORSO_R, 0, y) - 0.12
    # wrapped-candy buckle: striped sweet with twisted wrapper ends
    m.E((0.7, 0.48, 0.42), (0, y, z), "#ff3d8b")
    m.E((0.72, 0.16, 0.44), (0, y, z), WHITE)
    for sd in (-1, 1):
        m.W((0.12, 0.42, 0.34), (sd * 0.5, y, z + 0.04), "#ffd23f", (0, sd * 90, 0))


def crystals(m):
    for x, y, lean, h, col in ((-0.8, 3.45, -28, 1.2, MINT), (0.75, 3.5, 30, 1.35, "#ff6fc8"),
                               (0.0, 3.35, 0, 1.05, LEMON), (-0.35, 2.55, -14, 0.85, "#ff6fc8"),
                               (0.45, 2.5, 18, 0.8, MINT)):
        p, n = surf(TORSO_C, TORSO_R, (x, y - TORSO_C[1], 1.0))
        d = _norm((n[0] + math.sin(math.radians(lean)) * 0.7, n[1] + 0.9, n[2]))
        perp = _norm(_cross(d, (0, 0, 1)))
        base = [p[k] - d[k] * 0.2 for k in range(3)]
        m.add("B", (0.34, h, 0.34), [base[k] + d[k] * h / 2 for k in range(3)], col, euler(perp, d), m="Neon", tr=0.1)
        m.add("W", (0.34, 0.34, 0.34), [base[k] + d[k] * (h + 0.17) for k in range(3)], col, euler(perp, d),
              m="Neon", tr=0.1)


def gumdrop_crown(m):
    cols = (LIME, LEMON, ORANGE, MINT, "#b06cff", "#ff4f7a")
    top = HEAD_C[1] + HEAD_R[1] / 2
    for i, col in enumerate(cols):
        a = math.radians(-90 + (i - 2.5) * 34)
        x, z = math.cos(a) * 0.8, HEAD_C[2] + math.sin(a) * 0.7
        k = 1 - (x / (HEAD_R[0] / 2)) ** 2 - ((z - HEAD_C[2]) / (HEAD_R[2] / 2)) ** 2
        y = HEAD_C[1] + HEAD_R[1] / 2 * math.sqrt(max(0, k)) - 0.06
        m.E((0.46, 0.48, 0.46), (x, y + 0.14, z), col, m="Glass", tr=0.1)
        m.E((0.5, 0.18, 0.5), (x, y - 0.0, z), col, m="Glass", tr=0.1)
    m.E((0.5, 0.5, 0.5), (0, top + 0.12, HEAD_C[2] + 0.1), "#ff3d8b", m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    torso(m, mega)
    head(m, mega)
    for sd in (-1, 1):
        arm(m, sd, mega)
    legs(m, mega)
    chunks(m, worm=not mega)
    if not mega:
        sugar(m)
        lollipop(m)
        m.fx.append("sparkle")
        return m

    # ---------------------------------------------------------------- Mega: Candy Titan
    for sd in (-1, 1):
        pauldron(m, sd)
    chest_deco(m)
    candy_cane(m)
    belt(m)
    crystals(m)
    gumdrop_crown(m)
    sugar(m, n=10, seed=5)
    m.fx.append("sparkle")
    return m
