"""Shared modelling kit for brainrot designs (see tools/creatures/README.md)."""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WHITE = "#ffffff"
BLACK = "#16161c"
MOUTH = "#4a1c26"
TONGUE = "#ff6f8e"
BLUSH = "#ff8fb3"
GOLD = "#ffcc33"


# Roblox materials that are safe to use on parts
MATERIALS = {"SmoothPlastic", "Plastic", "Neon", "Glass", "Metal", "Foil", "Wood", "WoodPlanks", "Grass", "Slate",
             "Fabric", "Marble", "Granite", "Ice", "Sand", "Cobblestone", "Concrete", "Brick", "DiamondPlate", "ForceField"}


def hex2rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


class Model:
    def __init__(self):
        self.parts = []
        self.fx = []

    def add(self, t, s, p, c, r=(0, 0, 0), m="SmoothPlastic", paint=False, tr=0.0, lid=False):
        """paint: recoloured by mutations (Gold/Diamond/Rainbow) - use for body/skin/fur parts.
        lid: blink eyelid - invisible in game except for a split second when the brainrot blinks."""
        assert m in MATERIALS, "unknown material %s" % m
        s = [max(0.05, float(v)) for v in s]
        self.parts.append({
            "t": t, "s": s, "p": [float(v) for v in p], "r": [float(v) for v in r],
            "c": hex2rgb(c), "m": m, "paint": bool(paint), "tr": float(tr), "lid": bool(lid),
        })

    # --- primitives ---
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

    # --- cute face kit (faces -Z) ---
    def eye(self, x, y, z, size, iris="#3b2a1a", look=(0, 0), lid=None, lash=False, blink=None):
        """Big cartoon eye on a surface facing -Z. lid = colour of a static half-closed lid (sleepy look).
        blink = skin colour of the blink lid (ALWAYS pass it so the eye can blink in game)."""
        s = size
        if blink:
            self.E((s * 1.04, s * 1.06, s * 0.66), (x, y, z - 0.02), blink, lid=True)
        self.E((s * 0.9, s, s * 0.55), (x, y, z), WHITE)
        ix, iy = x + look[0] * s * 0.12, y + look[1] * s * 0.12 - s * 0.05
        self.E((s * 0.62, s * 0.68, s * 0.3), (ix, iy, z - s * 0.17), iris)
        self.E((s * 0.36, s * 0.4, s * 0.2), (ix, iy, z - s * 0.25), BLACK)
        self.E(s * 0.17, (ix + s * 0.13, iy + s * 0.16, z - s * 0.32), WHITE, m="Neon")
        self.E(s * 0.08, (ix - s * 0.11, iy - s * 0.13, z - s * 0.31), WHITE, m="Neon")
        if lid:
            self.E((s * 0.98, s * 0.56, s * 0.62), (x, y + s * 0.3, z - 0.01), lid, paint=True)
        if lash:
            for i in (-1, 0, 1):
                self.B((0.06, s * 0.28, 0.06), (x + i * s * 0.22 + (s * 0.25 if x > 0 else -s * 0.25) * 0.5,
                                               y + s * 0.55, z - s * 0.1), BLACK, (0, 0, -i * 25))

    def eyes(self, y, z, spread, size, **kw):
        for sd in (-1, 1):
            self.eye(sd * spread, y, z, size, **kw)

    def brows(self, y, z, spread, w, angle, color=BLACK):
        for sd in (-1, 1):
            self.B((w, w * 0.22, 0.12), (sd * spread, y, z), color, (0, 0, -sd * angle))

    def blush(self, y, z, spread, d, yaw=22):
        for sd in (-1, 1):
            self.C(0.06, d, (sd * spread, y, z), BLUSH, r=(0, 90 - sd * yaw, 0), tr=0.25)

    def smile(self, x, y, z, w, color=MOUTH):
        n = 5
        for i in range(n):
            t = (i - (n - 1) / 2) / ((n - 1) / 2)  # -1..1
            px = x + t * w / 2
            py = y + (t * t) * w * 0.18
            self.B((w / 4.2, w * 0.09, 0.1), (px, py, z), color, (0, 0, t * 28))

    def open_mouth(self, x, y, z, w, tongue=True):
        self.E((w, w * 0.62, 0.3), (x, y, z), MOUTH)
        if tongue:
            self.E((w * 0.6, w * 0.32, 0.2), (x, y - w * 0.13, z - 0.06), TONGUE)

    def cat_mouth(self, x, y, z, w):
        for sd in (-1, 1):
            for i in (0, 1):
                self.B((w * 0.3, w * 0.08, 0.08), (x + sd * (w * 0.12 + i * w * 0.22), y - (0.04 if i == 0 else -0.02), z),
                       MOUTH, (0, 0, sd * (-30 if i == 0 else 30)))

    def sneaker(self, x, y, z, s, color, sole="#dfe1e8"):
        self.E((s * 1.0, s * 0.34, s * 1.55), (x, y + s * 0.15, z), sole)
        self.E((s * 0.92, s * 0.72, s * 1.4), (x, y + s * 0.4, z + s * 0.05), WHITE)
        self.E((s * 0.7, s * 0.42, s * 0.55), (x, y + s * 0.36, z - s * 0.48), color)
        for sd in (-1, 1):
            self.E((0.08, s * 0.24, s * 0.8), (x + sd * s * 0.44, y + s * 0.42, z + s * 0.12), color, (0, 0, 0))
        self.E((s * 0.62, s * 0.5, s * 0.45), (x, y + s * 0.5, z + s * 0.58), color)
        self.E((s * 0.5, s * 0.12, s * 0.5), (x, y + s * 0.74, z - s * 0.05), "#f4f4f4")

    def seg(self, p0, p1, d, c, kind="C", **kw):
        """Cylinder/ellipsoid stretched from p0 to p1 (limbs, antennae)."""
        dx, dy, dz = (p1[i] - p0[i] for i in range(3))
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        ux, uy, uz = dx / L, dy / L, dz / L
        a = math.asin(max(-1, min(1, uy)))
        b = math.atan2(-uz, ux) if abs(math.cos(a)) > 1e-6 else 0
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        r = (0, math.degrees(b), math.degrees(a))
        if kind == "C":
            self.add("C", (L, d, d), mid, c, r, **kw)
        else:
            self.add("E", (L + d * 0.3, d, d), mid, c, r, **kw)

    @staticmethod
    def front(center, radii, x, y, inset=0.0):
        """z of the front (-Z) surface of an ellipsoid at (x, y)."""
        cx, cy, cz = center
        rx, ry, rz = (v / 2 for v in radii)
        k = 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        return cz - rz * math.sqrt(max(0.0, k)) + inset

    # --- extra detail helpers ---
    def spots(self, center, radii, n, color, size=(0.5, 0.9), seed=1, front_only=False, ymin=None):
        """Flat oval spots stuck onto an ellipsoid surface (cow patches, freckles, stars)."""
        rnd = random.Random(seed)
        cx, cy, cz = center
        rx, ry, rz = (v / 2 for v in radii)
        for _ in range(n):
            for _try in range(20):
                th = rnd.uniform(0, math.tau)
                ph = rnd.uniform(-1.2, 1.2)
                nx, ny, nz = math.cos(ph) * math.cos(th), math.sin(ph), math.cos(ph) * math.sin(th)
                if front_only and nz > -0.2:
                    continue
                if ymin is not None and cy + ny * ry < ymin:
                    continue
                break
            px, py, pz = cx + nx * rx, cy + ny * ry, cz + nz * rz
            d = rnd.uniform(*size)
            yaw = math.degrees(math.atan2(-nz, nx))
            pitch = math.degrees(math.asin(max(-1, min(1, ny))))
            self.add("C", (0.08, d, d * rnd.uniform(0.7, 1.0)), (px, py, pz), color, (0, yaw, pitch))

    def tuft(self, x, y, z, color, n=3, size=0.5, spread=0.35, up=(0, 1, 0), paint=True):
        """Little fur / hair tuft: a fan of stretched ellipsoids."""
        for i in range(n):
            t = (i - (n - 1) / 2)
            tip = (x + t * spread + up[0] * size * 1.6, y + up[1] * size * 1.6 - abs(t) * size * 0.25, z + up[2] * size * 1.6)
            self.seg((x + t * spread * 0.4, y, z), tip, size * 0.55, color, kind="E", paint=paint)

    def stripes(self, center, radii, ys, color, thickness=0.18, paint=True):
        """Horizontal rings hugging an ellipsoid at the given heights (tiger/bee stripes, belts)."""
        cx, cy, cz = center
        rx, ry, rz = (v / 2 for v in radii)
        for yy in ys:
            k = math.sqrt(max(0.02, 1 - ((yy - cy) / ry) ** 2))
            self.E((rx * 2 * k + 0.06, thickness, rz * 2 * k + 0.06), (cx, yy, cz), color, paint=paint)

    def toes(self, x, y, z, w, color, n=3, d=0.28):
        for i in range(n):
            t = (i - (n - 1) / 2)
            self.E((d, d * 0.8, d), (x + t * w / max(1, n - 1), y, z), color)

    def teeth(self, x, y, z, w, n=2, color=WHITE, h=0.22):
        for i in range(n):
            t = (i - (n - 1) / 2)
            self.B((w / n * 0.8, h, 0.08), (x + t * w / n, y, z), color)

    def sym(self, fn):
        for sd in (-1, 1):
            fn(sd)

    def to_json(self):
        # bounding box (rotated boxes), recenter so root is the bbox center
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for p in self.parts:
            rx, ry, rz = (math.radians(a) for a in p["r"])
            R = mat_xyz(rx, ry, rz)
            hx, hy, hz = (v / 2 for v in p["s"])
            for cx in (-hx, hx):
                for cy in (-hy, hy):
                    for cz in (-hz, hz):
                        v = mul(R, (cx, cy, cz))
                        for i in range(3):
                            w = p["p"][i] + v[i]
                            lo[i] = min(lo[i], w)
                            hi[i] = max(hi[i], w)
        lo[1] = 0.0  # feet stand on the ground
        center = [(lo[i] + hi[i]) / 2 for i in range(3)]
        size = [max(2.5, hi[i] - lo[i]) for i in range(3)]
        parts = []
        for p in self.parts:
            q = dict(p)
            q["p"] = [p["p"][i] - center[i] for i in range(3)]
            parts.append(q)
        return {"size": size, "parts": parts, "fx": self.fx}


def mat_xyz(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return mm(mm(Rx, Ry), Rz)


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mul(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


# ---------------------------------------------------------------- accessories
def crown(m, x, y, z, w, color=None, gem="#ff3d6e"):
    """Gold crown with spikes and gems (good for Mega forms)."""
    color = color or GOLD
    m.C(w * 0.42, w, (x, y + w * 0.21, z), color, m="Metal")
    for i in range(6):
        a = i * math.tau / 6
        m.W((w * 0.18, w * 0.42, w * 0.22), (x + math.cos(a) * w * 0.44, y + w * 0.62, z + math.sin(a) * w * 0.44),
            color, (0, -math.degrees(a) + 90, 0), m="Metal")
        m.E(w * 0.1, (x + math.cos(a) * w * 0.44, y + w * 0.88, z + math.sin(a) * w * 0.44), color, m="Metal")
    m.E((w * 0.2, w * 0.24, w * 0.1), (x, y + w * 0.24, z - w * 0.5), gem, m="Neon")


def cape(m, x, y, z, w, h, color="#c1121f", trim=GOLD):
    """Flowing cape hanging behind (+Z) from the shoulders at (x, y, z)."""
    m.E((w, h, 0.25), (x, y - h * 0.45, z + 0.15), color, (-12, 0, 0), m="Fabric")
    m.E((w * 1.02, h * 0.12, 0.3), (x, y - h * 0.92, z + 0.35), trim, (-12, 0, 0), m="Fabric")
    m.sym(lambda sd: m.E(w * 0.14, (x + sd * w * 0.42, y, z - 0.1), trim, m="Metal"))


def aura_ring(m, y, r, color, n=14, size=0.28, tilt=0):
    """Ring of glowing orbs floating around the body."""
    for i in range(n):
        a = i * math.tau / n
        yy = y + math.sin(a) * math.sin(math.radians(tilt)) * r
        m.E(size, (math.cos(a) * r, yy, math.sin(a) * r), color, m="Neon")


def mega_placeholder(m):
    """Temporary Mega dressing until the creature gets its own evolved design."""
    top = max(p["p"][1] + p["s"][1] / 2 for p in m.parts)
    crown(m, 0, top - 0.1, 0, 1.4)
    aura_ring(m, 0.4, 2.6, "#ffe14d", n=12)
    m.fx.append("sparkle")


def top_hat(m, x, y, z, w, tilt=(0, 0, 0)):
    m.C(0.14, w * 1.5, (x, y + 0.07, z), BLACK, r=(tilt[0], tilt[1], 90 + tilt[2]))
    m.C(w * 1.1, w * 0.95, (x, y + w * 0.6, z), BLACK, r=(tilt[0], tilt[1], 90 + tilt[2]))
    m.C(w * 0.22, w * 0.97, (x, y + w * 0.22, z), "#c8102e", r=(tilt[0], tilt[1], 90 + tilt[2]))


def sombrero(m, x, y, z, w, band="#d62828"):
    straw = "#e8c36a"
    m.C(0.16, w * 2.6, (x, y + 0.08, z), straw)
    m.C(0.12, w * 2.7, (x, y + 0.02, z), "#c9a24a")
    m.C(w * 0.7, w * 0.95, (x, y + w * 0.4, z), straw)
    m.E((w * 0.95, w * 0.6, w * 0.95), (x, y + w * 0.75, z), straw)
    m.C(w * 0.2, w * 0.98, (x, y + w * 0.2, z), band)
    for i in range(8):
        a = i * math.pi / 4
        m.E(0.16, (x + math.cos(a) * w * 1.25, y + 0.14, z + math.sin(a) * w * 1.25), "#3aa655" if i % 2 else "#ffd23f")


def propeller_beanie(m, x, y, z, w):
    m.E((w * 1.05, w * 0.7, w * 1.05), (x, y, z), "#3c78ff")
    for i, col in enumerate(("#ff4d4d", "#ffd23f")):
        m.E((w * 1.07, w * 0.12, w * 1.07), (x, y + w * (0.05 + i * 0.16), z), col)
    m.C(0.1, w * 1.1, (x, y - w * 0.12, z), "#ffd23f")
    m.C(w * 0.35, 0.12, (x, y + w * 0.45, z), "#9aa0aa")
    m.B((w * 1.4, 0.07, w * 0.28), (x, y + w * 0.62, z), "#ff4d4d", (0, 25, 0))
    m.B((w * 1.4, 0.07, w * 0.28), (x, y + w * 0.62, z), "#3cc8ff", (0, 115, 0))
    m.E(0.18, (x, y + w * 0.66, z), "#ffd23f")


def party_cone(m, x, y, z, w):
    cols = ("#ff5fa8", "#5fc8ff", "#ffe066", "#7be07b")
    for i in range(4):
        d = w * (1 - i * 0.22)
        m.C(w * 0.32, d, (x, y + w * 0.16 + i * w * 0.3, z), cols[i % 4])
    m.E(w * 0.32, (x, y + w * 1.35, z), "#ffffff")


def sunglasses(m, y, z, spread, w, lens="#121418", frame=BLACK, shape="E"):
    for sd in (-1, 1):
        m.E((w * 1.12, w * 0.8, 0.16), (sd * spread, y, z + 0.03), frame)
        m.E((w * 0.95, w * 0.66, 0.2), (sd * spread, y, z - 0.03), lens, m="Glass")
        m.E((w * 0.28, w * 0.14, 0.05), (sd * spread + w * 0.2, y + w * 0.16, z - 0.13), WHITE, (0, 0, -25), m="Neon", tr=0.25)
        m.seg((sd * (spread + w * 0.5), y + w * 0.1, z + 0.05), (sd * (spread + w * 0.62), y + w * 0.12, z + 0.9), 0.08, frame)
    m.B((spread * 2 - w * 0.9, 0.1, 0.1), (0, y + w * 0.15, z), frame)


