"""GummyGolem - brainrot design. build(stage): 1 = normal, 2 = Mega (evolved).

Stage 1: a chunky, glossy strawberry gummy-bear golem: classic gummy-bear head with round ears, a pale muzzle
with a gumdrop nose and a little tooth, big eyes with determined brows, a pear-shaped body with a jelly window
on the chest showing a glowing heart core, huge golem arms with knuckle fists and licorice wrist bands,
stubby legs with toe beans, lime/lemon/orange gummy chunks pressed in like golem stones, a sour gummy worm
draped over one shoulder and a swirl lollipop raised like a torch.
Mega: Candy Titan - deeper raspberry gummy, glowing rock-candy crystals bursting out of the shoulders and back,
a gumdrop crown, royal-icing dots piped around a blazing heart core, a licorice belt with a wrapped-candy
buckle, jawbreaker knuckles and a striped candy-cane staff.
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
PINK, PINK_L, PINK_M, PINK_D = "#ff5c9e", "#ffd0e3", "#ff9dc6", "#c9306f"
RASP, RASP_L, RASP_D = "#e8306f", "#ffa3c4", "#a8174a"
CORE, NOSE = "#ff1050", "#b8195a"
LIME, ORANGE, LEMON, MINT, GRAPE = "#86e35a", "#ffa62b", "#ffe14d", "#5fe0c8", "#b06cff"
LICORICE, LICO_D = "#e0223f", "#2a1420"
CRY_P, CRY_M, CRY_Y = "#ff3fae", "#2fe0bd", "#ffd23a"

TORSO_C, TORSO_R = (0, 2.3, 0.1), (3.0, 3.0, 2.4)
HEAD_C, HEAD_R = (0, 4.55, -0.2), (2.75, 2.4, 2.3)
EYE_Y = 4.74
HEART_Y = 2.62


def gummy(mega):
    """Body colour + material: opaque glossy gummy (Glass at 0 transparency = shiny candy, no see-through mess)."""
    return (RASP if mega else PINK), dict(m="Glass", paint=True)


def torso(m, mega=False):
    col, G = gummy(mega)
    m.E(TORSO_R, TORSO_C, col, **G)
    m.E(0.5, (0, 1.25, 1.2), col, **G)                                        # little round gummy tail
    # jelly window on the chest with the glowing heart core inside
    zf = Model.front(TORSO_C, TORSO_R, 0, HEART_Y)
    m.E((1.45, 1.35, 0.8), (0, HEART_Y, zf + 0.12), "#ffc4dc", m="Glass", tr=0.6)
    zh = zf + 0.0
    for sd in (-1, 1):
        m.E((0.5, 0.5, 0.36), (sd * 0.18, HEART_Y + 0.1, zh), CORE, m="Neon")
    m.B((0.48, 0.48, 0.3), (0, HEART_Y - 0.12, zh + 0.02), CORE, (0, 0, 45), m="Neon")
    # glossy shine streaks
    for c, r, d, sz in ((TORSO_C, TORSO_R, (-0.62, 0.5, -0.6), (0.75, 0.05, 0.22)),
                        (HEAD_C, HEAD_R, (-0.5, 0.78, -0.4), (0.7, 0.05, 0.2)),
                        (HEAD_C, HEAD_R, (-0.62, 0.55, -0.55), (0.2, 0.05, 0.15))):
        decal(m, "E", sz, c, r, d, WHITE, spin=-35, sink=-0.01, tr=0.3)


def head(m, mega=False):
    col, G = gummy(mega)
    light = RASP_L if mega else PINK_L
    m.E(HEAD_R, HEAD_C, col, **G)
    for sd in (-1, 1):
        ec = (sd * 1.02, 5.5, -0.1)
        m.E((0.95, 0.95, 0.75), ec, col, **G)
        m.E((0.55, 0.55, 0.2), (ec[0] * 1.01, ec[1] - 0.02, ec[2] - 0.32), PINK_M if not mega else RASP_L)
    # muzzle, gumdrop nose, smile + tooth
    my = 4.06
    zm = Model.front(HEAD_C, HEAD_R, 0, my)
    m.E((1.3, 0.88, 0.7), (0, my, zm + 0.2), light, paint=True)
    m.E((0.44, 0.32, 0.28), (0, my + 0.24, zm - 0.12), NOSE)
    m.E(0.1, (-0.08, my + 0.31, zm - 0.25), WHITE, m="Neon")
    m.smile(0, my - 0.15, zm - 0.12, 0.52)
    m.B((0.13, 0.14, 0.06), (0.1, my - 0.24, zm - 0.13), WHITE)
    for sd in (-1, 1):
        x = sd * 0.58
        z = Model.front(HEAD_C, HEAD_R, x, EYE_Y) + 0.13
        m.eye(x, EYE_Y, z, 0.76, iris="#7a1f4a", look=(0, -0.05), blink=col)
        zb = Model.front(HEAD_C, HEAD_R, sd * 0.62, EYE_Y + 0.55)
        m.B((0.5, 0.14, 0.14), (sd * 0.62, EYE_Y + 0.55, zb + 0.03), PINK_D if not mega else RASP_D,
            (0, sd * 12, -sd * 14))
    m.blush(EYE_Y - 0.48, Model.front(HEAD_C, HEAD_R, 0.98, EYE_Y - 0.48) - 0.01, 0.98, 0.42)


def arm(m, sd, mega=False):
    col, G = gummy(mega)
    sh = (sd * 1.6, 3.35, 0.1)
    el = (sd * 2.05, 2.3, 0.0)
    wr = (sd * 2.25, 1.4, -0.25)
    fist = (sd * 2.3, 0.85, -0.3)
    m.E(1.25, sh, col, **G)
    m.seg(sh, el, 0.9, col, kind="E", **G)
    m.seg(el, wr, 1.15, col, kind="E", **G)
    m.E((1.45, 1.25, 1.45), fist, col, **G)
    for k in (-1, 0, 1):                                                      # knuckles / jawbreakers
        kc = (fist[0] + k * 0.38, 0.74, fist[2] - 0.62)
        if mega:
            m.E(0.44, kc, (LEMON, MINT, ORANGE)[k + 1], m="Glass")
        else:
            m.E(0.38, kc, col, **G)
    m.E((0.44, 0.56, 0.46), (fist[0] - sd * 0.64, 1.02, fist[2] - 0.28), col, **G)  # thumb
    # licorice wrist band with a stripe
    d = [wr[i] - el[i] for i in range(3)]
    p = [el[i] + d[i] * 0.72 for i in range(3)]
    m.add("C", (0.3, 1.24, 1.24), p, LICO_D if mega else LICORICE, euler(d, (0, 0, 1)))
    m.add("C", (0.1, 1.28, 1.28), p, "#ffd23f" if mega else WHITE, euler(d, (0, 0, 1)))


def legs(m, mega=False):
    col, G = gummy(mega)
    bean = RASP_L if mega else PINK_M
    for sd in (-1, 1):
        m.E((1.25, 1.2, 1.25), (sd * 0.78, 0.85, 0.15), col, **G)
        m.E((1.3, 0.6, 1.55), (sd * 0.8, 0.3, -0.15), col, **G)
        for k in (-1, 0, 1):
            m.E((0.34, 0.28, 0.34), (sd * 0.8 + k * 0.36, 0.2, -0.86), bean, m="Glass")


def chunks(m):
    """Other-flavour gummy chunks pressed in like golem stones."""
    for (c, r), d, col, s in (
        (((-1.6, 3.35, 0.1), (1.25, 1.25, 1.25)), (-0.3, 0.9, -0.3), LIME, (0.66, 0.34, 0.56)),
        ((TORSO_C, TORSO_R), (0.85, -0.4, -0.5), LEMON, (0.56, 0.3, 0.48)),
        ((TORSO_C, TORSO_R), (-0.8, -0.65, -0.4), ORANGE, (0.5, 0.28, 0.44)),
        ((TORSO_C, TORSO_R), (0.4, 0.3, 1.0), GRAPE, (0.6, 0.3, 0.5)),
        (((2.05, 2.3, 0.0), (1.05, 1.05, 1.05)), (0.75, 0.1, -0.65), LIME, (0.46, 0.26, 0.4)),
    ):
        decal(m, "E", s, c, r, d, col, spin=30, sink=0.1, m="Glass")


def worm(m):
    """Sour gummy worm (orange/lime) draped over the right shoulder."""
    pts = [(1.2, 3.95, -0.5), (1.72, 4.12, -0.52), (2.2, 3.85, -0.4), (2.38, 3.3, -0.48), (2.42, 2.8, -0.66)]
    for k in range(len(pts) - 1):
        m.seg(pts[k], pts[k + 1], 0.32, (ORANGE, LIME)[k % 2], kind="E", m="Glass")
    m.E(0.32, pts[0], ORANGE, m="Glass")


def lollipop(m):
    """Swirl lollipop held up in the left fist like a torch."""
    base, tip = (-2.3, 1.0, -0.95), (-2.3, 2.75, -1.55)
    m.seg(base, tip, 0.14, WHITE, kind="C")
    c = (tip[0], tip[1] + 0.35, tip[2] - 0.05)
    m.C(0.2, 1.05, c, "#ff4fa0", axis="z")
    for k, (dd, col) in enumerate(((0.8, WHITE), (0.54, MINT), (0.26, WHITE))):
        m.C(0.24 + k * 0.04, dd, c, col, axis="z")


# ------------------------------------------------------------------ Mega pieces
def crystal(m, base, d, h, col, w=0.36):
    """Rock-candy crystal: glowing prism with a pointed tip, growing from base along direction d."""
    d = _norm(d)
    perp = _norm(_cross(d, (0, 0, 1))) if abs(d[2]) < 0.95 else (1, 0, 0)
    m.add("B", (w, h, w), [base[k] + d[k] * h / 2 for k in range(3)], col, euler(perp, d), m="Neon", tr=0.05)
    m.add("W", (w, w * 1.1, w), [base[k] + d[k] * (h + w * 0.55) for k in range(3)], col, euler(perp, d),
          m="Neon", tr=0.05)


def crystals(m):
    # clusters bursting out of both shoulders
    for sd in (-1, 1):
        sh, r = (sd * 1.6, 3.35, 0.1), (1.25, 1.25, 1.25)
        for (dx, dy, dz), h, col in (((0.3, 1.0, 0.05), 1.35, CRY_P), ((0.85, 0.75, 0.2), 1.0, CRY_M),
                                     ((0.05, 0.85, 0.6), 0.9, CRY_Y)):
            p, n = surf(sh, r, (sd * dx, dy, dz))
            crystal(m, [p[k] - n[k] * 0.15 for k in range(3)], (sd * dx, dy + 0.3, dz), h, col)
    # and out of the back
    for x, y, lean, h, col in ((-0.55, 3.2, -25, 1.1, CRY_M), (0.5, 3.3, 25, 1.25, CRY_P),
                               (0.0, 2.55, 0, 0.9, CRY_Y)):
        p, n = surf(TORSO_C, TORSO_R, (x, y - TORSO_C[1], 1.0))
        d = (n[0] + math.sin(math.radians(lean)) * 0.7, n[1] + 0.9, n[2])
        crystal(m, [p[k] - n[k] * 0.18 for k in range(3)], d, h, col, w=0.4)


def chest_deco(m):
    """Royal-icing dots piped around the heart window."""
    for k in range(10):
        a = math.radians(90 + k * 36)
        x, y = math.cos(a) * 0.82, HEART_Y + math.sin(a) * 0.76
        z = Model.front(TORSO_C, TORSO_R, x, y)
        m.E(0.2, (x, y, z - 0.03), WHITE)


def candy_cane(m):
    """Striped candy-cane staff held up in the left fist."""
    pts = [(-2.3, 0.9, -0.98), (-2.3, 1.55, -1.18), (-2.3, 2.2, -1.38), (-2.3, 2.85, -1.58), (-2.3, 3.45, -1.76)]
    for k in range(len(pts) - 1):
        m.seg(pts[k], pts[k + 1], 0.28, ("#e8283c", WHITE)[k % 2], kind="C")
    cx, cy, cz = -2.3 + 0.38, 3.45, -1.76
    prev = pts[-1]
    for k in range(1, 4):
        a = math.radians(180 - k * 50)
        p = (cx + math.cos(a) * 0.38, cy + math.sin(a) * 0.42, cz)
        m.seg(prev, p, 0.28, ("#e8283c", WHITE)[(k + 1) % 2], kind="E")
        prev = p


def belt(m):
    y = 1.32
    ering(m, TORSO_C, TORSO_R, y - TORSO_C[1], LICO_D, th=0.3, grow=0.12)
    z = Model.front(TORSO_C, TORSO_R, 0, y) - 0.12
    m.E((0.7, 0.48, 0.42), (0, y, z), "#ff3d8b")                               # wrapped-candy buckle
    m.E((0.72, 0.16, 0.44), (0, y, z), WHITE)
    for sd in (-1, 1):
        m.W((0.12, 0.42, 0.34), (sd * 0.42, y, z + 0.1), "#ffd23f", (0, sd * 90, 0))


def gumdrop_crown(m):
    cols = (LIME, LEMON, ORANGE, MINT, GRAPE, "#ff4f7a")
    for i, col in enumerate(cols):
        a = math.radians(-90 + (i - 2.5) * 30)
        x, z = math.cos(a) * 0.75, HEAD_C[2] + math.sin(a) * 0.62
        k = 1 - (x / (HEAD_R[0] / 2)) ** 2 - ((z - HEAD_C[2]) / (HEAD_R[2] / 2)) ** 2
        y = HEAD_C[1] + HEAD_R[1] / 2 * math.sqrt(max(0, k)) - 0.08
        m.E((0.46, 0.5, 0.46), (x, y + 0.16, z), col, m="Glass")
        m.E((0.52, 0.18, 0.52), (x, y + 0.0, z), col, m="Glass")
    top = HEAD_C[1] + HEAD_R[1] / 2
    m.E(0.52, (0, top + 0.12, HEAD_C[2] + 0.15), "#ff3d8b", m="Neon")


def build(stage=1):
    m = Model()
    mega = stage == 2
    torso(m, mega)
    head(m, mega)
    for sd in (-1, 1):
        arm(m, sd, mega)
    legs(m, mega)
    chunks(m)
    if not mega:
        worm(m)
        lollipop(m)
        m.fx.append("sparkle")
        return m

    # ---------------------------------------------------------------- Mega: Candy Titan
    crystals(m)
    chest_deco(m)
    candy_cane(m)
    belt(m)
    gumdrop_crown(m)
    m.fx.append("sparkle")
    return m
