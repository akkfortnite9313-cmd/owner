#!/usr/bin/env python3
"""
Designs the ranch upgrade look (docs/SPEC_v4.md section 3) and writes:
  src/server/RanchData.luau   (used by src/server/RanchStyle.luau)
  tools/preview/ranch.json    (same data for tools/preview/ranchup.js)

What is in it (all plot-local, same frame as WorldBuilder.buildPlot: lawn top y = 0.6, +Z = gate side,
fence line at +-24.6, barn strip behind z = -25):
  Templates   prop templates in the WorldData part format; parts flagged PAINT (16) / PAINT2 (32) get recoloured by
              the ranch paint (main / trim colour), optionally darkened or lightened by a Shade factor
  Fence[lv]   fence tiers 1..5 (level 1 = today's picket / rail fence, same layout as design_world.py)
  Barn[lv]    barn tiers 1..5, laid out for a barn on the plot's -X side (RanchStyle mirrors x for +X farms)
  Garden[lv]  garden tiers 1..5 (level 1 = plain lawn: no pieces), Lawn[lv] the lawn colour
  Pads[lv]    podium trims (one placement per pad, Pad1..Pad20 order)
  DecorSlots  the 10 decoration spots {x, z, yaw}, in unlock order (Garden level gives 2 / 4 / 6 / 8 / 10)
  Decor       decorId -> template; DecorParts: extra placements (spinning bits) relative to the slot
Placements: {template, x, y, z, yawDeg, scale, attrs?}. A template name may contain "{fence}" / "{barn}": RanchStyle
puts the farm's fence style ("picket" | "rail") / barn style ("gambrel" | "cupola" | "gable") there (level 1 only).

Run:  python3 tools/design_ranch.py   (prints the part budget per tier and checks the layout rules)
"""
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_world as dw  # noqa: E402  (templates / colours of today's farms; importing it writes nothing)
from design_creatures import fmt  # noqa: E402
from kit import Model, mat_xyz, mul  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOLID, GHOST, PAINT, PAINT2 = 8, 4, 16, 32
FL = 24.6                      # fence line (plot-local)
TOP = 0.6                      # lawn top
PADS = [(x, z) for z in (16, 7, -2, -11) for x in (-15, -7.5, 0, 7.5, 15)]   # Pad1..Pad20 (WorldBuilder order)
POD_R = 2.8                    # podium radius
GATE = (-9.0, 9.0)             # the gate gap on the front edge (z = +25) stays open
BARN_BOX = (-24.3, -3.95, -39.5, -25.3)   # x0, x1, z0, z1: where a barn on the -X side may stand (yard props, lanes)
MAIN0, TRIM0 = "#dc343b", "#fff6e6"     # template colours of painted parts (only the preview of a raw template)
CREAM = (255, 246, 230)                 # Classic trim colour (docs/SPEC_v4.md)

BUDGET = {"Fence": 220, "Barn": 260, "Garden": 160, "Pads": 120, "Decor": 45}


# ---------------------------------------------------------------------------------------------------- helpers
class M(Model):
    """Model with flag helpers acting on the last n parts (flags are OR-ed, so SOLID | PAINT works).
    The primitives return the model so flags can be chained: m.B(...).S().P(k=0.7)."""

    def B(self, *a, **kw):
        Model.B(self, *a, **kw)
        return self

    def E(self, *a, **kw):
        Model.E(self, *a, **kw)
        return self

    def C(self, *a, **kw):
        Model.C(self, *a, **kw)
        return self

    def W(self, *a, **kw):
        Model.W(self, *a, **kw)
        return self

    def _mark(self, n, flag, k=None):
        for p in self.parts[-n:]:
            p["flags"] = p.get("flags", 0) | flag
            if k is not None and abs(k - 1) > 1e-6:
                p["k"] = k

    def P(self, n=1, k=None):     # main paint colour (x shade k)
        self._mark(n, PAINT, k)
        return self

    def T(self, n=1, k=None):     # trim paint colour (x shade k)
        self._mark(n, PAINT2, k)
        return self

    def S(self, n=1):             # always collides
        self._mark(n, SOLID)
        return self

    def G(self, n=1):             # never collides
        self._mark(n, GHOST)
        return self

    def ghost_all(self):
        for p in self.parts:
            p["flags"] = (p.get("flags", 0) & ~SOLID) | GHOST
        return self


def sh(h, k):
    """'#rrggbb' darkened (k < 1) or lightened toward white (k > 1); same rule as RanchStyle / ranchup.js."""
    return dw.shade(h, k)


def main(k=1.0):
    return sh(MAIN0, k)


def trim(k=1.0):
    return sh(TRIM0, k)


def roof_z(m, p0, p1, depth, color, t=0.45, ext0=0.0, ext1=0.0, mat="WoodPlanks"):
    """Roof plank on the profile segment p0 -> p1 (x, y; ridge along Z); outward normal up (dw.roof_slab)."""
    dw.roof_slab(m, p0, p1, depth, color, t=t, ext0=ext0, ext1=ext1)
    m.parts[-1]["m"] = mat


def roof_x(m, p0, p1, length, color, t=0.45, ext0=0.0, ext1=0.0, mat="WoodPlanks", x=0.0):
    """Roof plank on the profile segment p0 -> p1 (z, y; ridge along X, p1.z > p0.z); outward normal up."""
    dz, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dz, dy)
    uz, uy = dz / L, dy / L
    a = (p0[0] - uz * ext0, p0[1] - uy * ext0)
    b = (p1[0] + uz * ext1, p1[1] + uy * ext1)
    nz, ny = -uy, uz              # Rx(theta) * (0, 1, 0) = (0, uz, -uy): normal y = uz > 0
    cz, cy = (a[0] + b[0]) / 2 + nz * t / 2, (a[1] + b[1]) / 2 + ny * t / 2
    m.B((length, t, L + ext0 + ext1), (x, cy, cz), color, (math.degrees(math.atan2(-dy, dz)), 0, 0), m=mat)


def gable_x(m, x, w, top, rise, depth, color, mat="WoodPlanks"):
    """Triangular gable end in the YZ plane at x (ridge along X): two wedges, thickness w."""
    for sd in (-1, 1):
        # wedge: full height at local +Z; turned 180 deg its full side faces -Z (the ridge at z = 0)
        m.W((w, rise, depth / 2), (x, top + rise / 2, sd * depth / 4), color, (0, 0 if sd < 0 else 180, 0), m=mat)


def gable_z(m, z, w, top, rise, width, color, mat="WoodPlanks"):
    """Triangular gable end in the XY plane at z (ridge along Z): two wedges, thickness w (as t_farmbarn)."""
    for sd in (-1, 1):
        m.W((w, rise, width / 2), (sd * width / 4, top + rise / 2, z), color, (0, -sd * 90, 0), m=mat)


def window(m, x, y, z, w, h, face=1, shutters=False, frame_k=1.0, glass="#bfe6ff", lit=False, box=False):
    """Window on a wall facing +Z (face 1) or -Z (face -1): trim frame, glass, optional shutters / flower box."""
    m.B((w + 0.36, h + 0.36, 0.12), (x, y, z + face * 0.06), trim(frame_k), m="Wood").T(k=frame_k)
    if lit:
        m.B((w, h, 0.14), (x, y, z + face * 0.09), "#ffe7a3", m="Neon", tr=0.25)
    else:
        m.B((w, h, 0.14), (x, y, z + face * 0.09), glass, m="Glass", tr=0.15)
    if shutters:
        for sd in (-1, 1):
            m.B((w * 0.5, h + 0.2, 0.1), (x + sd * (w * 0.75 + 0.3), y, z + face * 0.08), main(0.6), m="WoodPlanks").P(k=0.6)
    if box:
        m.B((w + 0.5, 0.4, 0.5), (x, y - h / 2 - 0.35, z + face * 0.3), main(0.7), m="WoodPlanks").P(k=0.7)
        m.E((w + 0.3, 0.45, 0.42), (x, y - h / 2 - 0.05, z + face * 0.3), "#ff6fa0")


def window_x(m, x, y, z, w, h, face=1, glass="#bfe6ff", lit=False):
    """Window on a wall facing +X (face 1) or -X (face -1)."""
    m.B((0.12, h + 0.36, w + 0.36), (x + face * 0.06, y, z), trim(), m="Wood").T()
    if lit:
        m.B((0.14, h, w), (x + face * 0.09, y, z), "#ffe7a3", m="Neon", tr=0.25)
    else:
        m.B((0.14, h, w), (x + face * 0.09, y, z), glass, m="Glass", tr=0.15)


def blooms(m, pts, pal, size=0.6, mat="SmoothPlastic"):
    for i, (x, y, z) in enumerate(pts):
        m.E(size, (x, y, z), pal[i % len(pal)], m=mat)


FLOWERS = ["#ff4f7b", "#ffd23f", "#ffffff", "#ff8ad1", "#ff7a3d", "#c77dff"]


# ---------------------------------------------------------------------------------------------------- fence
def f1_picket():
    """Level 1: today's picket section (design_world t_picket), pickets / rails in the trim colour."""
    m = M()
    for i in range(7):
        x = -6 + 12 * (i + 0.5) / 7
        m.B((0.5, 2.25, 0.2), (x, 1.12, 0), trim(), m="Wood").S().T()
    for y in (0.7, 1.65):
        m.B((12.0, 0.26, 0.14), (0, y, 0.17), trim(), m="Wood").S().T()
    return m


def f1_picketpost():
    m = M()
    m.B((0.62, 2.85, 0.62), (0, 1.42, 0), trim(), m="Wood").S().T()
    m.E(0.85, (0, 3.0, 0), main()).P()
    return m


def f1_rail():
    m = M()
    for y in (0.9, 1.9):
        m.C(12.0, 0.42, (0, y, 0), "#a8743f", axis="x", m="Wood")
        m.S()
    return m


def f1_railpost():
    m = M()
    m.C(2.8, 0.7, (0, 1.4, 0), "#8b5a33", m="Wood")
    m.S()
    m.E((0.8, 0.5, 0.8), (0, 2.85, 0), main()).P()
    return m


# Levels 2-5 share one layout (corner posts, a post every 12.3, front wings from the gate pillars at x = +-12.6).
# Segment templates run along X with the lawn on their +Z side; parametrised by length L.
def f2_seg(L):
    """Flower fence: a tall painted board fence with a trim cap rail and planter boxes full of flowers on the lawn
    side."""
    m = M()
    m.B((L, 1.95, 0.22), (0, 0.98, 0), main(), m="WoodPlanks").S().P()
    m.B((L + 0.1, 0.22, 0.44), (0, 2.02, 0), trim(), m="Wood").S().T()
    m.B((L, 0.16, 0.1), (0, 1.55, 0.14), trim(), m="Wood").T()
    m.B((L - 0.9, 0.7, 0.7), (0, 0.35, 0.48), main(0.7), m="WoodPlanks").S().P(k=0.7)
    m.B((L - 0.7, 0.12, 0.82), (0, 0.74, 0.48), trim(), m="Wood").T()
    m.E((L - 1.2, 0.66, 0.64), (0, 0.86, 0.48), "#4caf43", m="Grass")
    n = 6
    pal = ["#ff4f7b", "#ffd23f", "#ff8ad1", "#ffffff", "#ff7a3d", "#c77dff"]
    blooms(m, [(-L / 2 + 0.8 + (L - 1.6) * (i + 0.5) / n, 1.22 + (0.1 if i % 2 else 0), 0.48 + (0.1 if i % 2 else -0.1)) for i in range(n)], pal, 0.7)
    return m


def f2_post():
    m = M()
    m.B((0.75, 2.45, 0.75), (0, 1.22, 0), trim(), m="Wood").S().T()
    m.C(0.62, 0.95, (0, 2.75, 0), main(0.8), m="WoodPlanks").P(k=0.8)
    m.E((1.0, 0.75, 1.0), (0, 3.2, 0), "#ff6fa0")
    return m


def f2_gate():
    m = M()
    m.B((1.15, 3.0, 1.15), (0, 1.5, 0), trim(), m="Wood").S().T()
    m.B((1.4, 0.25, 1.4), (0, 3.12, 0), main(), m="Wood").P()
    m.C(0.7, 1.15, (0, 3.58, 0), main(0.8), m="WoodPlanks").P(k=0.8)
    m.E((1.25, 0.8, 1.25), (0, 4.1, 0), "#ff6fa0")
    m.E(0.6, (0.25, 4.45, 0.1), "#ffd23f")
    return m


STONE = "#b3ab9f"


def f3_seg(L):
    """Stone wall: grey rubble wall with a trim-coloured coping, a few accent stones and some ivy."""
    m = M()
    m.B((L, 1.55, 0.95), (0, 0.78, 0), STONE, m="Cobblestone").S()
    m.B((L + 0.1, 0.26, 1.15), (0, 1.68, 0), trim(0.96), m="Concrete").S().T(k=0.96)
    rnd = random.Random(int(L * 10) + 3)
    for i in range(3):
        x = -L / 2 + L * (i + 0.5) / 3 + rnd.uniform(-1.2, 1.2)
        m.B((rnd.uniform(0.9, 1.4), rnd.uniform(0.45, 0.6), 0.12), (x, rnd.uniform(0.45, 1.15), 0.5), sh(STONE, rnd.uniform(0.82, 0.92)), m="Slate")
    m.E((1.9, 1.1, 0.35), (-L * 0.28, 1.25, 0.5), "#3f9a36", m="Grass")
    m.E((1.3, 0.8, 0.3), (L * 0.31, 1.32, 0.5), "#46a83c", m="Grass")
    return m


def lantern(m, y, s=1.0):
    m.B((0.75 * s, 0.14 * s, 0.75 * s), (0, y, 0), "#2d2d35", m="Metal")
    m.B((0.56 * s, 0.72 * s, 0.56 * s), (0, y + 0.43 * s, 0), "#ffd98a", m="Neon", tr=0.1)
    m.B((0.86 * s, 0.16 * s, 0.86 * s), (0, y + 0.87 * s, 0), "#2d2d35", m="Metal")
    m.E((0.42 * s, 0.32 * s, 0.42 * s), (0, y + 1.06 * s, 0), "#2d2d35", m="Metal")


def f3_post(gate=False):
    m = M()
    w = 1.75 if gate else 1.45
    h = 3.0 if gate else 2.5
    m.B((w, h, w), (0, h / 2, 0), main(0.92), m="Brick").S().P(k=0.92)
    m.B((w + 0.3, 0.3, w + 0.3), (0, h + 0.15, 0), trim(0.96), m="Concrete").S().T(k=0.96)
    if gate:
        m.B((w + 0.1, 0.22, w + 0.1), (0, 0.35, 0), trim(0.96), m="Concrete").T(k=0.96)
    lantern(m, h + 0.37, 1.25 if gate else 1.0)
    return m


IRON, GOLD = "#25252e", "#ffc933"


def f4_seg(L):
    """Wrought iron on a painted brick base: 7 bars, gold spear tips on every other bar, a top rail."""
    m = M()
    m.B((L, 0.75, 0.8), (0, 0.38, 0), main(0.85), m="Brick").S().P(k=0.85)
    m.B((L, 0.15, 0.15), (0, 2.45, 0), IRON, m="Metal").S()
    n = 7
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        tall = i % 2 == 1
        m.B((0.14, 2.15 if tall else 1.75, 0.14), (x, 0.75 + (2.15 if tall else 1.75) / 2, 0), IRON, m="Metal").S()
    for i in range(1, n, 2):
        x = -L / 2 + L * (i + 0.5) / n
        m.E((0.3, 0.5, 0.3), (x, 3.0, 0), GOLD, m="Metal")
    return m


def f4_post(gate=False):
    m = M()
    w = 1.6 if gate else 1.25
    h = 3.2 if gate else 2.75
    m.B((w, h, w), (0, h / 2, 0), main(0.85), m="Brick").S().P(k=0.85)
    m.B((w + 0.3, 0.28, w + 0.3), (0, h + 0.14, 0), trim(), m="Marble").S().T()
    m.E(0.75 if gate else 0.6, (0, h + 0.62, 0), GOLD, m="Metal")
    if gate:
        m.B((w + 0.1, 0.25, w + 0.1), (0, 1.0, 0), trim(), m="Marble").T()
        m.C(0.5, 0.25, (0, h + 1.2, 0), GOLD, m="Metal")
    return m


CRYSTALS = ["#3fe6ff", "#ff4fe8", "#a35cff"]


def f5_seg(L):
    """Glowing crystal fence: marble base, a glass panel tinted in the main colour, a glowing cyan rail and big
    neon crystal shards on top and at the foot."""
    m = M()
    m.B((L, 0.6, 0.9), (0, 0.3, 0), trim(), m="Marble").S().T()
    m.B((L - 0.2, 1.7, 0.18), (0, 1.45, 0), main(1.08), m="Glass", tr=0.4).S().P(k=1.08)
    m.B((L, 0.2, 0.34), (0, 2.38, 0), "#52e6ff", m="Neon")
    rnd = random.Random(int(L * 10) + 5)
    for i in range(3):
        x = -L / 2 + L * (i + 0.5) / 3 + rnd.uniform(-0.9, 0.9)
        h = rnd.uniform(1.3, 1.9)
        m.B((0.55, h, 0.55), (x, 2.45 + h * 0.38, 0), CRYSTALS[i % 3], (rnd.uniform(-12, 12), 45, rnd.uniform(-14, 14)), m="Neon", tr=0.05)
    for i in range(2):
        x = (-0.25 if i == 0 else 0.3) * L
        m.B((0.6, 1.0, 0.6), (x, 0.5, 0.6), CRYSTALS[(i + 1) % 3], (12, 45, -10 if i else 10), m="Neon", tr=0.1)
    return m


def f5_post(gate=False):
    m = M()
    s = 1.3 if gate else 1.0
    m.B((1.3 * s, 0.7 * s, 1.3 * s), (0, 0.35 * s, 0), trim(), m="Marble").S().T()
    m.B((0.85 * s, 3.1 * s, 0.85 * s), (0, 0.7 * s + 1.55 * s, 0), "#8fe9ff", (0, 45, 0), m="Glass", tr=0.25).S()
    m.B((0.4 * s, 2.8 * s, 0.4 * s), (0, 0.7 * s + 1.45 * s, 0), "#3fe0ff", (0, 45, 0), m="Neon")
    for k in range(3):
        a = k * math.tau / 3
        m.B((0.42 * s, 1.25 * s, 0.42 * s), (math.cos(a) * 0.55 * s, 3.55 * s, math.sin(a) * 0.55 * s), CRYSTALS[(k + 1) % 3],
            (math.sin(a) * 22, 45 + k * 30, math.cos(a) * 22), m="Neon", tr=0.05)
    if gate:
        m.B((0.55, 1.3, 0.55), (0.8, 1.35, 0.8), CRYSTALS[1], (15, 45, -12), m="Neon", tr=0.05)
        m.B((0.5, 1.0, 0.5), (-0.8, 1.15, -0.75), CRYSTALS[0], (-12, 45, 14), m="Neon", tr=0.05)
        m.E(0.8, (0, 4.95, 0), "#e9fdff", m="Neon")
    return m


# ---------------------------------------------------------------------------------------------------- barn
def b1(style):
    """Level 1: today's farm barn (design_world t_farmbarn), walls in the main colour, trims and roof in the trim
    colour, doors darker main. Same geometry for every variant of the style."""
    m = M()
    W, D, H = 13.0, 9.0, 6.0
    A = W / 2
    base = 0.45
    top = base + H
    m.B((W + 0.5, base, D + 0.5), (0, base / 2, 0), "#9b9ba8", m="Cobblestone").S()
    m.B((W, H, D), (0, base + H / 2, 0), main(), m="WoodPlanks").S().P()
    if style == "gambrel":
        kx, kh, rh = 4.4, 2.9, 4.6
        m.B((2 * kx, kh, D), (0, top + kh / 2, 0), main(), m="WoodPlanks").S().P()
        for sd in (-1, 1):
            m.W((D, kh, A - kx), (sd * (A + kx) / 2, top + kh / 2, 0), main(), (0, -sd * 90, 0), m="WoodPlanks").S().P()
            m.W((D, rh - kh, kx), (sd * kx / 2, top + kh + (rh - kh) / 2, 0), main(), (0, -sd * 90, 0), m="WoodPlanks").S().P()
        prof = [(-A, top), (-kx, top + kh), (0, top + rh), (kx, top + kh), (A, top)]
    else:
        rh = 4.3
        for sd in (-1, 1):
            m.W((D, rh, A), (sd * A / 2, top + rh / 2, 0), main(), (0, -sd * 90, 0), m="WoodPlanks").S().P()
        prof = [(-A, top), (0, top + rh), (A, top)]
    ridge = top + rh
    for i in range(len(prof) - 1):
        first, last = i == 0, i == len(prof) - 2
        dw.roof_slab(m, prof[i], prof[i + 1], D + 1.1, trim(0.97), ext0=0.8 if first else 0.0, ext1=0.8 if last else 0.0)
        m.S().T(k=0.97)
    m.C(D + 1.2, 0.7, (0, ridge + 0.3, 0), trim(0.8), axis="z", m="WoodPlanks").S().T(k=0.8)
    zf = D / 2
    m.B((5.6, 4.9, 0.2), (0, base + 2.45, zf + 0.05), trim(), m="Wood").S().T()
    for sd in (-1, 1):
        m.B((2.5, 4.4, 0.22), (sd * 1.33, base + 2.2, zf + 0.13), main(0.7), m="WoodPlanks").S().P(k=0.7)
    for sd in (-1, 1):
        for k in (-1, 1):
            m.B((0.24, 4.9, 0.1), (sd * 1.33, base + 2.2, zf + 0.26), trim(), (0, 0, k * 29), m="Wood").S().T()
    ly = top + (1.7 if style == "gambrel" else 1.35)
    m.B((2.3, 2.0, 0.2), (0, ly, zf + 0.05), trim(), m="Wood").S().T()
    m.B((1.7, 1.4, 0.24), (0, ly, zf + 0.09), "#ffd76a", m="Neon", tr=0.15)
    m.S()
    for sd in (-1, 1):
        m.B((0.4, H, 0.4), (sd * (A - 0.05), base + H / 2, zf + 0.02), trim(), m="Wood").S().T()
    m.B((2.7, 3.8, 0.16), (-2.6, base + 1.9, -zf - 0.03), trim(), m="Wood").S().T()
    m.B((2.2, 3.4, 0.2), (-2.6, base + 1.7, -zf - 0.1), main(0.7), m="WoodPlanks").S().P(k=0.7)
    for k in (-1, 1):
        m.B((0.2, 3.9, 0.08), (-2.6, base + 1.7, -zf - 0.22), trim(), (0, 0, k * 33), m="Wood").S().T()
    m.B((1.6, 1.4, 0.2), (2.4, base + 4.0, -zf - 0.05), trim(), m="Wood").S().T()
    for sd in (-1, 1):
        m.B((0.4, H, 0.4), (sd * (A - 0.05), base + H / 2, -zf - 0.02), trim(), m="Wood").S().T()
    if style == "cupola":
        m.B((1.9, 1.7, 1.9), (0, ridge + 1.0, 0), trim(), m="WoodPlanks").S().T()
        m.E((2.6, 1.8, 2.6), (0, ridge + 2.0, 0), trim(0.97), m="WoodPlanks").S().T(k=0.97)
    return m


def x_braces(m, cx, y, z, w, h, n=2, k=1.0):
    ang = math.degrees(math.atan2(h, w))
    L = math.hypot(w, h) - 0.2
    for s in (-1, 1):
        m.B((L, 0.22, 0.1), (cx, y, z), trim(k), (0, 0, s * ang), m="Wood").T(k=k)


def b2():
    """Big barn: a tall gambrel barn with a hay loft (open hay door, hoist beam, pulley and a hanging bale),
    window rows, battens, a stone foundation and a louvred cupola (the weather vane is its own Spin model)."""
    m = M()
    W, D, H = 17.0, 11.2, 7.4
    A = W / 2
    base = 0.55
    top = base + H
    zf = D / 2
    m.B((W + 0.6, base, D + 0.6), (0, base / 2, 0), "#9b9ba8", m="Cobblestone").S()
    m.B((W, H, D), (0, base + H / 2, 0), main(), m="WoodPlanks").S().P()
    kx, kh, rh = 5.7, 3.7, 6.2
    m.B((2 * kx, kh, D), (0, top + kh / 2, 0), main(), m="WoodPlanks").S().P()
    for sd in (-1, 1):
        m.W((D, kh, A - kx), (sd * (A + kx) / 2, top + kh / 2, 0), main(), (0, -sd * 90, 0), m="WoodPlanks").S().P()
        m.W((D, rh - kh, kx), (sd * kx / 2, top + kh + (rh - kh) / 2, 0), main(), (0, -sd * 90, 0), m="WoodPlanks").S().P()
    prof = [(-A, top), (-kx, top + kh), (0, top + rh), (kx, top + kh), (A, top)]
    ridge = top + rh
    rk = 0.5
    for i in range(len(prof) - 1):
        first, last = i == 0, i == len(prof) - 2
        roof_z(m, prof[i], prof[i + 1], D + 1.3, main(rk), t=0.5, ext0=0.9 if first else 0.0, ext1=0.9 if last else 0.0)
        m.S().P(k=rk)
    m.C(D + 1.4, 0.8, (0, ridge + 0.35, 0), trim(0.9), axis="z", m="WoodPlanks").S().T(k=0.9)
    # eave / knee trim boards on the front and back gables
    for zs in (1, -1):
        z = zs * (zf + 0.06)
        for i in range(len(prof) - 1):
            (x0, y0), (x1, y1) = prof[i], prof[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            m.B((L + 0.3, 0.3, 0.12), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.2, z), trim(), (0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))), m="Wood").T()
        m.B((W + 0.2, 0.3, 0.14), (0, top, z), trim(), m="Wood").T()
        for sd in (-1, 1):
            m.B((0.45, H, 0.45), (sd * (A - 0.1), base + H / 2, zs * (zf + 0.02)), trim(), m="Wood").S().T()
    # front: big sliding doors in a frame, X braces, header
    m.B((7.0, 6.0, 0.2), (0, base + 3.0, zf + 0.05), trim(), m="Wood").T()
    for sd in (-1, 1):
        m.B((3.15, 5.5, 0.22), (sd * 1.65, base + 2.75, zf + 0.14), main(0.68), m="WoodPlanks").P(k=0.68)
        x_braces(m, sd * 1.65, base + 2.75, zf + 0.28, 3.0, 5.4)
    m.B((7.6, 0.4, 0.5), (0, base + 6.1, zf + 0.2), trim(), m="Wood").T()
    m.B((0.25, 0.25, 7.6), (0, base + 6.45, zf + 0.25), "#3a3a44", (0, 90, 0), m="Metal")
    # lanterns either side of the doors
    for sd in (-1, 1):
        m.B((0.3, 0.3, 0.5), (sd * 4.2, base + 5.0, zf + 0.25), "#2d2d35", m="Metal")
        m.B((0.5, 0.65, 0.5), (sd * 4.2, base + 4.6, zf + 0.55), "#ffd98a", m="Neon", tr=0.1)
    # front windows (one each side of the doors) and the hay loft
    for sd in (-1, 1):
        window(m, sd * 6.1, base + 4.4, zf, 1.5, 1.6)
        x_braces(m, sd * 6.1, base + 4.4, zf + 0.2, 1.4, 1.5)
    ly = top + 1.9
    m.B((3.3, 3.0, 0.2), (0, ly, zf + 0.05), trim(), m="Wood").T()
    m.B((2.7, 2.5, 0.12), (0, ly, zf + 0.12), "#3a2516", m="WoodPlanks")
    m.E((2.4, 1.3, 0.6), (0, ly - 0.7, zf + 0.12), "#f2c64f", m="Grass")
    m.B((1.3, 2.4, 0.14), (2.1, ly, zf + 0.75), main(0.68), (0, -55, 0), m="WoodPlanks").P(k=0.68)   # open hay door
    # hoist beam, pulley, rope and a hanging bale
    m.B((0.55, 0.55, 1.9), (0, ridge - 1.1, zf + 0.55), "#7a5030", m="Wood")
    m.C(0.25, 0.75, (0, ridge - 1.55, zf + 1.15), "#3a3a44", axis="x", m="Metal")
    m.C(2.6, 0.1, (0, ridge - 3.0, zf + 1.15), "#c9a46a", m="Fabric")
    m.B((1.4, 0.95, 0.85), (0, ridge - 4.7, zf + 1.15), "#f2c64f", m="Grass")
    m.B((1.45, 0.12, 0.9), (0, ridge - 4.45, zf + 1.15), "#b8862e", m="Fabric")
    # side windows (both sides: the template is not mirrored for farms with the barn on the +X side)
    for sx in (-1, 1):
        for z in (-2.6, 2.6):
            window_x(m, sx * A, base + 4.6, z, 1.5, 1.6, face=sx)
    # battens on the front wall
    for x in (-7.5, -4.8, 4.8, 7.5):
        m.B((0.18, H - 0.6, 0.08), (x, base + (H - 0.6) / 2 + 0.2, zf + 0.04), main(0.82), m="Wood").P(k=0.82)
    # back door
    m.B((3.0, 4.2, 0.16), (-3.0, base + 2.1, -zf - 0.05), trim(), m="Wood").T()
    m.B((2.5, 3.8, 0.2), (-3.0, base + 1.9, -zf - 0.12), main(0.68), m="WoodPlanks").P(k=0.68)
    # hay bales by the front corners, flower boxes under the front windows, a ladder on each side
    for x, n in ((-7.15, 2), (7.25, 1)):
        for i in range(n):
            m.B((1.5 - i * 0.2, 0.9, 0.95), (x + i * 0.1, 0.45 + i * 0.9, zf + 0.6), "#f2c64f", m="Grass")
            m.B((0.12, 0.9, 0.97), (x + i * 0.1, 0.45 + i * 0.9, zf + 0.6), "#c99a35", m="Fabric")
    for sd in (-1, 1):
        m.B((2.0, 0.4, 0.5), (sd * 6.1, base + 3.25, zf + 0.3), main(0.6), m="WoodPlanks").P(k=0.6)
        m.E((1.8, 0.45, 0.42), (sd * 6.1, base + 3.55, zf + 0.3), "#ff6fa0" if sd < 0 else "#ffd23f")
    for sx in (-1, 1):
        for sd in (-1, 1):
            m.B((0.16, 5.6, 0.16), (sx * (A + 0.45), base + 2.6, -1.0 + sd * 0.55), "#a8743f", (0, 0, sx * -8), m="Wood")
        for i in range(4):
            m.B((0.12, 0.12, 1.1), (sx * (A + 0.45 - (0.5 + i * 1.25) * math.sin(math.radians(8)) * 1), base + 0.6 + i * 1.25, -1.0), "#a8743f", m="Wood")
    # louvred cupola on the ridge (the vane on top is a separate Spin model)
    m.B((2.6, 0.4, 2.6), (0, ridge + 0.75, 0), trim(), m="WoodPlanks").T()
    m.B((2.0, 1.8, 2.0), (0, ridge + 1.85, 0), main(), m="WoodPlanks").P()
    for sd in (-1, 1):
        m.B((1.3, 1.2, 0.1), (0, ridge + 1.85, sd * 1.02), trim(), m="Wood").T()
    gable_z(m, 0, 2.7, ridge + 2.75, 1.3, 2.7, main(rk))
    m.P(2, k=rk)
    return m


def vane(gold=GOLD):
    """Weather vane with a rooster; Spin model pivoted on its pin."""
    m = M()
    dark = "#34343e"
    m.C(2.0, 0.16, (0, 1.0, 0), dark, m="Metal")
    m.E(0.4, (0, 1.8, 0), gold, m="Metal")
    m.B((2.6, 0.12, 0.12), (0, 2.2, 0), dark, m="Metal")
    m.B((0.55, 0.12, 0.55), (1.35, 2.2, 0), gold, (0, 45, 0), m="Metal")
    m.E((0.9, 0.75, 0.16), (-0.2, 2.75, 0), "#e63946")
    m.E((0.35, 0.35, 0.18), (0.25, 3.1, 0), "#e63946")
    m.W((0.12, 0.6, 0.5), (-0.75, 2.85, 0), gold, (0, 90, 0), m="Metal")
    return m


def b3():
    """Farmhouse: a two-storey house (gable roof along X, shuttered windows with flower boxes, a front porch with
    posts, railings and steps, a brick chimney with smoke) and a little barn wing beside it."""
    m = M()
    # chimney smoke source first: WorldBuilder hangs the "steam" emitter on the template's first Neon part
    cx = -8.6
    m.B((0.9, 0.3, 0.9), (cx, 15.15, -1.6), "#3a3a3a", m="Neon")    # hidden inside the chimney cap
    m.fx.append("steam")
    base = 0.5
    hx0, hx1 = -9.5, 3.3                 # house
    hw = hx1 - hx0
    hc = (hx0 + hx1) / 2
    zb, zfw = -5.45, 3.55                # house back / front wall
    hd = zfw - zb
    hz = (zb + zfw) / 2
    H = 9.6
    top = base + H
    m.B((hw + 0.5, base, hd + 0.5), (hc, base / 2, hz), "#9b9ba8", m="Cobblestone").S()
    m.B((hw, H, hd), (hc, base + H / 2, hz), main(), m="WoodPlanks").S().P()
    m.B((hw + 0.12, 0.3, hd + 0.12), (hc, base + 4.8, hz), trim(), m="Wood").T()
    for sx in (hx0, hx1):
        for sz in (zb, zfw):
            m.B((0.4, H, 0.4), (sx, base + H / 2, sz), trim(), m="Wood").T()
    rise = 4.6
    rk = 0.45
    roof_x(m, (zb, top), (hz, top + rise), hw + 0.6, main(rk), t=0.5, ext0=0.8, x=hc)
    m.S().P(k=rk)
    roof_x(m, (hz, top + rise), (zfw, top), hw + 0.6, main(rk), t=0.5, ext1=0.8, x=hc)
    m.S().P(k=rk)
    m.C(hw + 0.7, 0.7, (hc, top + rise + 0.3, hz), trim(0.9), axis="x", m="WoodPlanks").T(k=0.9)
    for sx in (hx0, hx1):
        gable_x(m, sx, 0.2 if sx == hx1 else 0.3, top, rise, hd, main())
        m.S(2).P(2)
    for sz in (zb - 0.06, zfw + 0.06):
        m.B((hw + 0.2, 0.3, 0.14), (hc, top - 0.05, sz), trim(), m="Wood").T()
    # chimney (brick, on the -X gable end)
    m.B((1.7, 13.5, 1.7), (cx, base + 13.5 / 2 + 1.0, -1.6), "#a4553f", m="Brick").S()
    m.B((2.0, 0.35, 2.0), (cx, base + 14.65, -1.6), "#6e6e78", m="Concrete")
    # front door with transom, knob
    dx = hc + 1.6
    m.B((2.0, 3.6, 0.14), (dx, base + 1.95, zfw + 0.06), trim(), m="Wood").T()
    m.B((1.5, 3.1, 0.16), (dx, base + 1.65, zfw + 0.1), main(0.55), m="WoodPlanks").P(k=0.55)
    m.B((1.3, 0.45, 0.16), (dx, base + 3.45, zfw + 0.1), "#ffe7a3", m="Glass", tr=0.2)
    m.E(0.22, (dx + 0.5, base + 1.6, zfw + 0.22), GOLD, m="Metal")
    # windows: 2 down, 3 up (shutters, flower boxes up), 1 + 1 on each side
    for x in (hc - 3.8, hc + 4.5):
        window(m, x, base + 2.4, zfw, 1.4, 1.8, shutters=True)
    for x in (hc - 4.0, hc, hc + 4.0):
        window(m, x, base + 7.2, zfw, 1.4, 1.7, shutters=True, box=True)
    for sx, face in ((hx0, -1), (hx1, 1)):
        window_x(m, sx, base + 7.2, hz + 1.4, 1.4, 1.6, face=face)
        if face < 0:
            window_x(m, sx, base + 2.4, hz + 1.8, 1.4, 1.6, face=face)
    # porch: deck, steps, 4 posts, roof, fascia, railings
    pz0, pz1 = zfw, zfw + 3.2
    pzc = (pz0 + pz1) / 2
    m.B((hw + 0.2, 0.5, pz1 - pz0), (hc, base + 0.0, pzc), "#c49a6c", m="WoodPlanks").S()
    for i, (dz, dy) in enumerate(((0.5, -0.12), )):
        m.B((2.6, 0.3, 0.9), (dx, 0.15, pz1 + 0.35), "#b5a58f", m="Concrete").S()
    posts = [hx0 + 0.4, hc - 1.5, hc + 4.0 - 0.2, hx1 - 0.4]
    for x in posts:
        m.B((0.42, 4.3, 0.42), (x, base + 2.35, pz1 - 0.35), trim(), m="Wood").S().T()
    roof_x(m, (pz0 - 0.2, base + 5.6), (pz1 + 0.3, base + 4.65), hw + 0.4, main(rk), t=0.35, x=hc)
    m.P(k=rk)
    m.B((hw + 0.4, 0.35, 0.12), (hc, base + 4.55, pz1 + 0.38), trim(), m="Wood").T()
    for x0, x1 in ((hx0 + 0.6, dx - 1.5), (dx + 1.5, hx1 - 0.6)):
        if x1 - x0 < 0.5:
            continue
        m.B((x1 - x0, 0.18, 0.18), ((x0 + x1) / 2, base + 1.3, pz1 - 0.35), trim(), m="Wood").T()
        n = max(2, int((x1 - x0) / 1.3))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            m.B((0.14, 1.0, 0.14), (x, base + 0.75, pz1 - 0.35), trim(), m="Wood").T()
    # rocking chair, hanging plants, flower pots on the steps, ground-floor window boxes, a doormat
    rx_, rz_ = hc - 3.9, pzc + 0.2
    m.B((1.1, 0.14, 1.0), (rx_, base + 0.85, rz_), "#a8743f", m="WoodPlanks")
    m.B((1.1, 1.3, 0.14), (rx_, base + 1.5, rz_ - 0.5), "#a8743f", (-10, 0, 0), m="WoodPlanks")
    for sd in (-1, 1):
        m.B((0.12, 0.3, 1.5), (rx_ + sd * 0.5, base + 0.4, rz_), "#7a5030", m="Wood")
    for x in (posts[1], posts[2]):
        m.C(0.5, 0.7, (x, base + 3.9, pz1 - 0.35), "#b5653f", m="Concrete")
        m.E((0.95, 0.75, 0.95), (x, base + 3.55, pz1 - 0.35), "#46a83c", m="Grass")
    for sd in (-1, 1):
        m.C(0.55, 0.6, (dx + sd * 1.1, 0.6, pz1 + 0.35), "#b5653f", m="Concrete")
        m.E((0.7, 0.6, 0.7), (dx + sd * 1.1, 1.05, pz1 + 0.35), "#ff6fa0" if sd < 0 else "#ffd23f")
    m.B((1.3, 0.05, 0.8), (dx, base + 0.27, zfw + 0.6), "#c8102e", m="Fabric")
    # porch lantern
    m.B((0.45, 0.6, 0.45), (dx - 1.4, base + 3.2, zfw + 0.24), "#ffd98a", m="Neon", tr=0.1)
    # barn wing on +X: lower gable along Z, X-braced door
    ax0, ax1 = hx1, 9.7
    aw = ax1 - ax0
    ac = (ax0 + ax1) / 2
    az0, az1 = -5.45, 2.6
    ad = az1 - az0
    azc = (az0 + az1) / 2
    AH = 5.4
    atop = base + AH
    m.B((aw + 0.3, base, ad + 0.4), (ac + 0.15, base / 2, azc), "#9b9ba8", m="Cobblestone").S()
    m.B((aw, AH, ad), (ac, base + AH / 2, azc), main(0.92), m="WoodPlanks").S().P(k=0.92)
    arise = 3.0
    for sd in (-1, 1):
        m.W((ad, arise, aw / 2), (ac + sd * aw / 4, atop + arise / 2, azc), main(0.92), (0, -sd * 90, 0), m="WoodPlanks").S().P(k=0.92)
    roof_z(m, (-aw / 2, atop), (0, atop + arise), ad + 0.9, main(rk), t=0.4, ext0=0.25)
    m.parts[-1]["p"][0] += ac
    m.S().P(k=rk)
    roof_z(m, (0, atop + arise), (aw / 2, atop), ad + 0.9, main(rk), t=0.4, ext1=0.25)
    m.parts[-1]["p"][0] += ac
    m.S().P(k=rk)
    m.B((3.6, 4.0, 0.16), (ac, base + 2.0, az1 + 0.05), trim(), m="Wood").T()
    m.B((3.1, 3.6, 0.18), (ac, base + 1.8, az1 + 0.12), main(0.62), m="WoodPlanks").P(k=0.62)
    x_braces(m, ac, base + 1.8, az1 + 0.24, 3.0, 3.5)
    m.B((1.4, 1.2, 0.14), (ac, atop + 0.9, az1 + 0.06), trim(), m="Wood").T()
    m.B((1.0, 0.85, 0.16), (ac, atop + 0.9, az1 + 0.1), "#3a2516", m="WoodPlanks")
    return m


def b4():
    """Manor: a three-storey block with quoins, cornice and tall windows, a columned portico with a pediment and a
    balcony, and two round towers with domes and spires (their flags are Sway models)."""
    m = M()
    base = 0.6
    W, D, H = 11.6, 10.0, 12.6
    zc = -1.2
    zf = zc + D / 2                       # front wall z (3.8)
    top = base + H
    rk = 0.42
    m.B((W + 0.6, base, D + 0.6), (0, base / 2, zc), "#c9c3b8", m="Concrete").S()
    m.B((W, H, D), (0, base + H / 2, zc), main(1.05), m="Concrete").S().P(k=1.05)
    for y in (base + 4.3, base + 8.6):
        m.B((W + 0.16, 0.3, D + 0.16), (0, y, zc), trim(), m="Concrete").T()
    m.B((W + 0.7, 0.5, D + 0.7), (0, top - 0.1, zc), trim(), m="Concrete").T()          # cornice
    # quoins up the two front corners
    for sd in (-1, 1):
        for i in range(5):
            y = base + 1.0 + i * 2.5
            m.B((0.9 if i % 2 else 0.6, 0.9, 0.12), (sd * (W / 2 - 0.35), y, zf + 0.06), trim(0.95), m="Concrete").T(k=0.95)
    # roof: low gable along X with a front pediment over the centre
    rise = 3.6
    roof_x(m, (zc - D / 2, top + 0.15), (zc, top + 0.15 + rise), W + 0.8, main(rk), t=0.45, ext0=0.5)
    m.S().P(k=rk)
    roof_x(m, (zc, top + 0.15 + rise), (zf, top + 0.15), W + 0.8, main(rk), t=0.45, ext1=0.5)
    m.S().P(k=rk)
    for sx in (-W / 2, W / 2):
        gable_x(m, sx, 0.3, top + 0.15, rise, D, main(1.05))
        m.S(2).P(2, k=1.05)
    m.C(W + 0.9, 0.55, (0, top + 0.4 + rise, zc), trim(0.9), axis="x", m="Concrete").T(k=0.9)
    # windows: 3 rows x 2 (the centre column is the entrance / balcony door / round window)
    for row, y in enumerate((base + 2.3, base + 6.5, base + 10.6)):
        for x in (-3.6, 3.6):
            window(m, x, y, zf, 1.5, 2.3 if row < 2 else 1.8, lit=row == 1)
            m.C(0.14, 1.5, (x, y + (1.25 if row < 2 else 1.0), zf + 0.08), trim(), axis="z", m="Concrete")
            m.T()
    m.C(0.2, 1.8, (0, base + 10.6, zf + 0.08), trim(), axis="z", m="Concrete")
    m.T()
    m.C(0.22, 1.3, (0, base + 10.6, zf + 0.12), "#bfe6ff", axis="z", m="Glass")
    # side windows (both sides)
    for sx in (-1, 1):
        for y in (base + 2.3, base + 6.5):
            window_x(m, sx * W / 2, y, zc - 1.0, 1.4, 2.0, face=sx)
    # entrance: double door, steps, 4 columns, entablature, pediment, balcony with balustrade
    m.B((2.6, 3.6, 0.14), (0, base + 1.9, zf + 0.06), trim(), m="Concrete").T()
    m.B((2.1, 3.3, 0.16), (0, base + 1.75, zf + 0.1), main(0.5), m="WoodPlanks").P(k=0.5)
    m.C(0.16, 2.1, (0, base + 3.4, zf + 0.1), "#ffe7a3", axis="z", m="Glass", tr=0.2)
    pz = zf + 2.2
    m.B((6.4, 0.45, 2.9), (0, base + 0.1, zf + 1.45), trim(0.94), m="Marble").S().T(k=0.94)
    m.B((4.0, 0.3, 0.9), (0, 0.15, zf + 3.0), trim(0.9), m="Marble").S().T(k=0.9)
    for x in (-2.7, -1.0, 1.0, 2.7):
        m.C(4.0, 0.62, (x, base + 2.35, pz), trim(), m="Marble")
        m.S().T()
    m.B((6.6, 0.5, 2.9), (0, base + 4.6, zf + 1.45), trim(), m="Marble").S().T()
    # balcony on top of the portico: balustrade
    m.B((6.4, 0.18, 0.2), (0, base + 5.9, zf + 2.75), trim(), m="Marble").T()
    for i in range(7):
        m.C(1.0, 0.24, (-2.7 + i * 0.9, base + 5.35, zf + 2.75), trim(), m="Marble")
        m.T()
    window(m, 0, base + 6.5, zf, 1.4, 2.4, lit=True)
    # pediment over the balcony door
    gable_z(m, zf + 0.15, 0.3, base + 8.05, 1.2, 3.0, trim())
    m.T(2)
    # lamp posts flanking the steps, flower urns on the portico corners
    for sd in (-1, 1):
        m.C(0.4, 0.5, (sd * 2.7, 0.2, zf + 3.1), "#2d2d35", m="Metal")
        m.C(2.6, 0.18, (sd * 2.7, 1.5, zf + 3.1), "#2d2d35", m="Metal")
        m.B((0.5, 0.65, 0.5), (sd * 2.7, 3.1, zf + 3.1), "#ffd98a", m="Neon", tr=0.1)
        m.C(0.6, 0.9, (sd * 3.0, base + 0.65, zf + 2.6), trim(), m="Marble").T()
        m.E((1.0, 0.8, 1.0), (sd * 3.0, base + 1.25, zf + 2.6), "#ff6fa0")
    # round towers at the front corners, domes, spires
    for sd in (-1, 1):
        tx, tz, tr_ = sd * 7.45, zf - 0.6, 2.2
        th = 15.0
        m.C(th, 2 * tr_, (tx, base + th / 2, tz), main(0.95), m="Concrete").S().P(k=0.95)
        m.C(0.35, 2 * tr_ + 0.3, (tx, base + 4.3, tz), trim(), m="Concrete").T()
        m.C(0.45, 2 * tr_ + 0.45, (tx, base + th, tz), trim(), m="Concrete").T()
        m.E((2 * tr_ + 0.2, 4.2, 2 * tr_ + 0.2), (tx, base + th + 1.2, tz), main(rk), m="Concrete").S().P(k=rk)
        m.C(1.6, 0.35, (tx, base + th + 3.8, tz), GOLD, m="Metal")
        m.E(0.6, (tx, base + th + 4.75, tz), GOLD, m="Metal")
        for y in (base + 2.4, base + 6.8, base + 11.0):
            m.B((1.0, 1.7, 0.14), (tx, y, tz + tr_ + 0.02), "#ffe7a3" if y > 6 else "#bfe6ff", m="Neon" if y > 6 else "Glass", tr=0.25 if y > 6 else 0.15)
            m.B((1.3, 0.2, 0.3), (tx, y - 0.95, tz + tr_ + 0.08), trim(), m="Concrete").T()
    return m


def flag(color="#ff4f7b", pole=3.2):
    """Flag on a short pole; Sway model pivoted at the pole foot."""
    m = M()
    m.C(pole, 0.14, (0, pole / 2, 0), "#e8e2d4", m="Metal")
    m.E(0.3, (0, pole + 0.1, 0), GOLD, m="Metal")
    m.B((0.08, 1.0, 1.7), (0, pole - 0.55, 0.88), color, m="Fabric")
    return m


def b5():
    """Golden castle-barn: castle walls with merlons, two square towers with golden domes and spires (their
    flags are Sway models), a golden gambrel barn roof on the keep, an arched golden barn gate, banners and a
    glowing golden star."""
    m = M()
    # the Neon star carries the glow by itself: no fx "glow" PointLight (light budget: at most one light per ranch,
    # the campfire's; 8 maxed plots x 4 lights would roughly double the map's ~23 PointLights)
    base = 0.6
    W, D, H = 11.4, 10.0, 10.5
    zc = -1.4
    zf = zc + D / 2
    top = base + H
    kx, kh, rh = 3.9, 2.6, 4.5
    ridge = top + rh
    m.E((1.2, 1.2, 0.5), (0, ridge + 1.6, zf - 0.6), "#fff1a8", m="Neon")
    stone = main(1.0)
    m.B((W + 0.8, base, D + 0.8), (0, base / 2, zc), "#c9c3b8", m="Cobblestone").S()
    m.B((W, H, D), (0, base + H / 2, zc), stone, m="Slate").S().P()
    m.B((W + 0.3, 0.45, D + 0.3), (0, top - 0.6, zc), GOLD, m="Metal")
    # golden gambrel roof on the keep
    A = W / 2
    m.B((2 * kx, kh, D - 0.4), (0, top + kh / 2, zc), main(0.9), m="Slate").S().P(k=0.9)
    for sd in (-1, 1):
        m.W((D - 0.4, kh, A - kx), (sd * (A + kx) / 2, top + kh / 2, zc), main(0.9), (0, -sd * 90, 0), m="Slate").S().P(k=0.9)
        m.W((D - 0.4, rh - kh, kx), (sd * kx / 2, top + kh + (rh - kh) / 2, zc), main(0.9), (0, -sd * 90, 0), m="Slate").S().P(k=0.9)
    prof = [(-A, top), (-kx, top + kh), (0, top + rh), (kx, top + kh), (A, top)]
    for i in range(len(prof) - 1):
        first, last = i == 0, i == len(prof) - 2
        roof_z(m, prof[i], prof[i + 1], D + 0.6, GOLD, t=0.45, ext0=0.6 if first else 0.0, ext1=0.6 if last else 0.0, mat="Metal")
        m.parts[-1]["p"][2] += zc
        m.S()
    m.C(D + 0.8, 0.7, (0, ridge + 0.3, zc), "#fff0b0", axis="z", m="Metal")
    # star on the front gable (glow part above) + its gold frame
    m.C(0.3, 2.2, (0, ridge + 1.6, zf - 0.75), GOLD, axis="z", m="Metal")
    # arched golden barn gate
    gz = zf + 0.06
    m.B((5.2, 5.6, 0.2), (0, base + 2.8, gz), GOLD, m="Metal")
    m.C(0.22, 5.2, (0, base + 5.6, gz), GOLD, axis="z", m="Metal")
    for sd in (-1, 1):
        m.B((2.1, 5.2, 0.22), (sd * 1.08, base + 2.6, gz + 0.1), main(0.5), m="WoodPlanks").P(k=0.5)
    m.C(0.24, 4.3, (0, base + 5.25, gz + 0.1), main(0.5), axis="z", m="WoodPlanks")
    m.P(k=0.5)
    for sd in (-1, 1):
        x_braces(m, sd * 1.08, base + 2.6, gz + 0.24, 1.9, 5.0, k=1.0)
    m.B((0.2, 5.6, 0.12), (0, base + 2.8, gz + 0.3), GOLD, m="Metal")
    # hay loft window in a gold frame, two arrow-slit windows, banners
    window(m, 0, top + 1.3, zf - 0.1, 1.8, 1.6, lit=True)
    for sd in (-1, 1):
        m.B((0.5, 2.0, 0.14), (sd * 3.6, base + 6.3, gz), "#2a2a35", m="Slate")
        m.B((1.6, 3.6, 0.1), (sd * 3.6, base + 3.4, gz + 0.04), trim(), m="Fabric").T()
        m.W((0.1, 0.9, 0.8), (sd * 3.6 - 0.4, base + 1.15, gz + 0.04), trim(), (0, 90, 180), m="Fabric").T()
        m.W((0.1, 0.9, 0.8), (sd * 3.6 + 0.4, base + 1.15, gz + 0.04), trim(), (0, -90, 180), m="Fabric").T()
        m.E((0.8, 0.8, 0.12), (sd * 3.6, base + 3.9, gz + 0.12), GOLD, m="Metal")
    # merlons along the keep's front / back edges (the gambrel roof sits behind them)
    for zs in (1, -1):
        for i in range(6):
            x = -W / 2 + 0.55 + i * (W - 1.1) / 5
            m.B((0.95, 1.0, 0.7), (x, top + 0.2, zc + zs * (D / 2 - 0.35)), stone, m="Slate").P()
    # side walls with merlons, sitting on both sides of the keep (the outer wall line)
    # two square towers at the front corners
    for sd in (-1, 1):
        tx, tz, tw = sd * 7.6, zf - 1.5, 4.0
        th = 14.0
        m.B((tw, th, tw), (tx, base + th / 2, tz), main(0.94), m="Slate").S().P(k=0.94)
        m.B((tw + 0.5, 0.6, tw + 0.5), (tx, base + th, tz), main(0.86), m="Slate").S().P(k=0.86)
        m.B((tw + 0.55, 0.3, tw + 0.55), (tx, base + 4.0, tz), GOLD, m="Metal")
        for a in range(4):
            for j in (-1, 1):
                ox, oz = [(j * 1.35, 2.0), (j * 1.35, -2.0), (2.0, j * 1.35), (-2.0, j * 1.35)][a]
                m.B((0.9 if a < 2 else 0.55, 0.9, 0.55 if a < 2 else 0.9), (tx + ox, base + th + 0.75, tz + oz), main(0.86), m="Slate").P(k=0.86)
        m.E((3.0, 3.6, 3.0), (tx, base + th + 1.6, tz), GOLD, m="Metal")
        m.C(1.8, 0.3, (tx, base + th + 4.0, tz), GOLD, m="Metal")
        for y in (base + 6.5, base + 10.5):
            m.B((0.8, 1.6, 0.14), (tx, y, tz + tw / 2 + 0.02), "#ffe7a3", m="Neon", tr=0.25)
            m.B((1.2, 0.25, 0.3), (tx, y - 0.9, tz + tw / 2 + 0.1), GOLD, m="Metal")
        m.B((tw + 0.2, 0.5, tw + 0.2), (tx, base + 0.25, tz), "#c9c3b8", m="Cobblestone")
    return m


# ---------------------------------------------------------------------------------------------------- podium trims
def p_trim(lv):
    """Trim around one podium (the marble base is a 5.6-wide, 0.7-tall disc on the lawn; template origin = lawn top
    at the pad centre)."""
    m = M()
    if lv == 2:   # wooden stage: plank skirt + a painted band
        m.C(0.36, 6.4, (0, 0.18, 0), "#8f5a33", m="WoodPlanks")
        m.C(0.12, 5.95, (0, 0.7, 0), main(), m="WoodPlanks").P()
    elif lv == 3:  # gold rim
        m.C(0.32, 6.3, (0, 0.16, 0), GOLD, m="Metal")
        m.C(0.12, 5.95, (0, 0.7, 0), main(), m="Metal").P()
        m.C(0.08, 5.95, (0, 0.745, 0), GOLD, m="Metal")
    elif lv == 4:  # diamond gems on a gold rim
        m.C(0.32, 6.3, (0, 0.16, 0), GOLD, m="Metal")
        m.C(0.12, 5.95, (0, 0.7, 0), trim(), m="Marble").T()
        for k in range(4):
            a = k * math.tau / 4 + math.pi / 4
            m.B((0.55, 0.55, 0.55), (math.cos(a) * 3.05, 0.42, math.sin(a) * 3.05), "#9ff0ff", (45, k * 90 + 45, 35), m="Glass", tr=0.1)
    elif lv == 5:  # rainbow ring: stepped discs
        cols = ["#ff4f6b", "#ff9a3d", "#ffd84a", "#5ee07a", "#5fb8ff", "#b07dff"]
        for i, c in enumerate(cols):
            m.C(0.13, 6.9 - i * 0.2, (0, 0.065 + i * 0.12, 0), c, m="SmoothPlastic")
    for p in m.parts:
        p["flags"] = p.get("flags", 0) | GHOST
    return m


# ---------------------------------------------------------------------------------------------------- garden
GREEN, GREEN2, GREEN3 = "#4caf43", "#3f9a36", "#58bd4a"


def g_border(L=11.0):
    """Back flower border: a trim-coloured edging board, a leafy mound and a row of big blooms (lawn side = +Z)."""
    m = M()
    m.B((L, 0.36, 0.14), (0, 0.18, 0.55), trim(), m="Wood").T()
    m.E((L - 0.3, 0.9, 1.1), (0, 0.3, 0), GREEN, m="Grass")
    n = 6
    blooms(m, [(-L / 2 + 0.7 + (L - 1.4) * (i + 0.5) / n, 0.85 + (0.12 if i % 2 else 0), 0.15 if i % 2 else -0.15) for i in range(n)],
           ["#ff4f7b", "#ffd23f", "#ffffff", "#c77dff", "#ff8ad1", "#ff7a3d"], 0.8)
    return m.ghost_all()


def g_patch(v):
    """Side flower patch (about 4.4 x 3.4): two leafy mounds, tall stems with blooms and a few low flowers."""
    m = M()
    rnd = random.Random(500 + v)
    m.E((4.0, 0.8, 2.8), (-0.2, 0.2, 0.1), GREEN, m="Grass")
    m.E((2.4, 1.0, 2.0), (0.8, 0.3, -0.3), GREEN2, m="Grass")
    pal = [["#ff4f7b", "#ffd23f", "#ffffff"], ["#c77dff", "#ff8ad1", "#ffffff"], ["#ff7a3d", "#ffd23f", "#ff4f7b"]][v % 3]
    for i in range(6):
        a = i * math.tau / 6 + rnd.uniform(-0.3, 0.3)
        r = rnd.uniform(0.5, 1.4)
        m.E(0.7, (math.cos(a) * r * 1.3, 0.75 + rnd.uniform(0.0, 0.25), math.sin(a) * r * 0.85), pal[i % 3])
    m.C(1.6, 0.12, (0.2, 1.3, 0.1), "#3f9a36")
    m.E((0.9, 0.55, 0.9), (0.2, 2.1, 0.1), pal[0])
    return m.ghost_all()


def g_frontbed():
    """Front bed beside the gate path: a trim-coloured box, soil, blooms."""
    m = M()
    w, d = 5.2, 1.5
    m.B((w, 0.45, d), (0, 0.22, 0), trim(), m="WoodPlanks").T()
    m.B((w - 0.3, 0.12, d - 0.3), (0, 0.42, 0), "#6b4a2e", m="Sand")
    m.E((w - 0.4, 0.5, d - 0.4), (0, 0.5, 0), GREEN, m="Grass")
    n = 7
    blooms(m, [(-w / 2 + 0.5 + (w - 1.0) * (i + 0.5) / n, 0.85, 0.18 if i % 2 else -0.18) for i in range(n)],
           ["#ff4f7b", "#ffd23f", "#ff8ad1", "#ffffff"], 0.58)
    return m.ghost_all()


def g_slab(w, d, v=0, color="#d8d0c2", mat="Slate"):
    m = M()
    m.B((w, 0.1, d), (0, 0.05, 0), color, (0, (v * 7) % 9 - 4, 0), m=mat)
    return m.ghost_all()


def g_step(v=0, color="#d2cabb"):
    m = M()
    m.C(0.1, 1.45 + 0.1 * (v % 3), (0, 0.05, 0), color, m="Slate")
    return m.ghost_all()


def g_stones(n=4, v=0):
    """Row of small rounded border stones along X (about 4 long)."""
    m = M()
    rnd = random.Random(700 + v)
    for i in range(n):
        x = -2.0 + 4.0 * (i + 0.5) / n
        s = rnd.uniform(0.55, 0.75)
        m.E((s * 1.2, s * 0.6, s), (x, 0.08, rnd.uniform(-0.08, 0.08)), sh("#c7c0b4", rnd.uniform(0.85, 1.05)), m="Slate")
    return m.ghost_all()


def g_hedge(L=11.0, gold=False):
    """Low box hedge along X (back of the lawn); gold = royal garden: gold capping and finials."""
    m = M()
    m.B((L, 1.25, 1.0), (0, 0.62, 0), "#3f9a36", m="Grass")
    for x in (-L / 4, L / 4):
        m.E((L / 2 - 0.2, 0.5, 0.9), (x, 1.25, 0), "#4caf43", m="Grass")
    if gold:
        m.B((L + 0.1, 0.12, 0.14), (0, 0.6, 0.54), GOLD, m="Metal")
        for sd in (-1, 1):
            m.C(0.3, 0.5, (sd * (L / 2 - 0.3), 1.45, 0), GOLD, m="Metal")
            m.E(0.45, (sd * (L / 2 - 0.3), 1.8, 0), GOLD, m="Metal")
    else:
        blooms(m, [(-3.6, 1.5, 0.2), (-0.4, 1.5, -0.1), (2.8, 1.5, 0.2)], ["#ffffff", "#ff8ad1", "#ffffff"], 0.45)
    return m.ghost_all()


def g_topiary(kind, gold=False):
    """Topiary in a pot: ball on a stem, a cone or a tiered (poodle) cut. The pot takes the trim colour (gold for the
    royal garden)."""
    m = M()
    if gold:
        m.C(0.8, 1.3, (0, 0.4, 0), GOLD, m="Metal")
        m.C(0.18, 1.45, (0, 0.85, 0), "#fff0b0", m="Metal")
    else:
        m.C(0.8, 1.3, (0, 0.4, 0), trim(0.92), m="Concrete").T(k=0.92)
        m.C(0.18, 1.45, (0, 0.85, 0), trim(), m="Concrete").T()
    if kind == "ball":
        m.C(1.4, 0.22, (0, 1.6, 0), "#7a4b2a", m="Wood")
        m.E(1.9, (0, 2.9, 0), "#3f9a36", m="Grass")
        m.E(0.9, (0, 1.2, 0), "#4caf43", m="Grass")
    elif kind == "cone":
        for i, (d, h) in enumerate(((1.7, 1.2), (1.35, 1.1), (1.0, 1.0), (0.62, 0.9))):
            m.E((d, h * 1.3, d), (0, 1.35 + i * 0.85, 0), "#3f9a36" if i % 2 == 0 else "#45a33b", m="Grass")
    else:   # tiered
        m.C(3.4, 0.2, (0, 2.2, 0), "#7a4b2a", m="Wood")
        for i, (y, d) in enumerate(((1.45, 1.4), (2.55, 1.15), (3.55, 0.85))):
            m.E((d, d * 0.85, d), (0, y, 0), "#3f9a36", m="Grass")
    if gold:
        m.E(0.4, (0, {"ball": 4.0, "cone": 4.6, "tiered": 4.1}[kind], 0), GOLD, m="Metal")
    return m.ghost_all()


def g_arch():
    """Flower arch over a path (walk-through): trim-coloured posts and a 6-piece arc covered in blooms."""
    m = M()
    w, h = 3.8, 3.0
    for sd in (-1, 1):
        m.B((0.36, h, 0.36), (sd * w / 2, h / 2, 0), trim(), m="Wood").T()
        m.E((0.6, h * 0.75, 0.55), (sd * w / 2, h * 0.5, 0), GREEN2, m="Grass")
    n = 6
    R = w / 2
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        x0, y0 = math.cos(a0) * R, math.sin(a0) * R * 0.8
        x1, y1 = math.cos(a1) * R, math.sin(a1) * R * 0.8
        L = math.hypot(x1 - x0, y1 - y0) + 0.14
        m.B((L, 0.36, 0.36), ((x0 + x1) / 2, h + (y0 + y1) / 2, 0), trim(), (0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))), m="Wood").T()
    pts = []
    for i in range(6):
        a = math.pi * (i + 0.5) / 6
        pts.append((math.cos(a) * R, h + math.sin(a) * R * 0.8 + 0.12, 0.2 if i % 2 else -0.2))
    blooms(m, pts, ["#ff4f7b", "#ffffff", "#ff8ad1", "#ffd23f"], 0.62)
    return m.ghost_all()


def g_urn():
    m = M()
    m.B((1.2, 0.8, 1.2), (0, 0.4, 0), "#f1ece2", m="Marble")
    m.C(0.5, 0.7, (0, 1.05, 0), GOLD, m="Metal")
    m.E((1.5, 1.0, 1.5), (0, 1.65, 0), GOLD, m="Metal")
    m.E((1.4, 0.7, 1.4), (0, 2.25, 0), GREEN, m="Grass")
    blooms(m, [(0.35, 2.6, 0.2), (-0.35, 2.6, 0.15), (0, 2.75, -0.3)], ["#ff4f7b", "#ffffff", "#ffd23f"], 0.5)
    return m.ghost_all()


def g_stripe(L, w, color):
    m = M()
    m.B((L, 0.04, w), (0, 0.02, 0), color, m="Grass")
    return m.ghost_all()


def g_daisies(L=34.0, n=8, v=0):
    """Little lawn flowers scattered along a strip (between two pad rows), almost flush with the grass."""
    m = M()
    rnd = random.Random(900 + v)
    pal = ["#ffffff", "#fff27a", "#ffffff", "#ffb3d9"]
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n + rnd.uniform(-0.8, 0.8)
        z = rnd.uniform(-0.9, 0.9)
        m.E((0.55, 0.28, 0.55), (x, 0.12, z), pal[i % 4])
    return m.ghost_all()


def g_carpet(L=4.8, w=2.6):
    """Royal red carpet with gold edges (flat, walk-on)."""
    m = M()
    m.B((w, 0.08, L), (0, 0.04, 0), "#c8102e", m="Fabric")
    for sd in (-1, 1):
        m.B((0.22, 0.1, L), (sd * (w / 2 + 0.05), 0.05, 0), GOLD, m="Metal")
    return m.ghost_all()


# ---------------------------------------------------------------------------------------------------- decor
def d_flowerbed():
    m = M()
    m.C(0.7, 4.2, (0, 0.35, 0), "#b9b2a6", m="Cobblestone").S()
    m.C(0.12, 3.8, (0, 0.72, 0), "#6b4a2e", m="Sand")
    m.E((3.7, 0.7, 3.7), (0, 0.8, 0), GREEN, m="Grass")
    rnd = random.Random(31)
    pal = ["#ff4f7b", "#ffd23f", "#ffffff", "#c77dff", "#ff8ad1", "#ff7a3d"]
    for i in range(12):
        a = i * math.tau / 12 + rnd.uniform(-0.1, 0.1)
        m.E(0.6, (math.cos(a) * 1.45, 1.15 + rnd.uniform(-0.05, 0.08), math.sin(a) * 1.45), pal[i % 6])
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        x, z = math.cos(a) * 0.55, math.sin(a) * 0.55
        m.C(1.3, 0.12, (x, 1.6, z), "#3f9a36")
        m.E((0.9, 0.5, 0.9), (x, 2.3, z), ["#ff4f7b", "#ffd23f", "#c77dff"][k])
        m.E(0.3, (x, 2.45, z), "#fff4b0")
    return m


def d_gnome():
    m = M()
    m.C(0.3, 2.6, (0, 0.15, 0), "#8f8a80", m="Slate").S()
    # gnome
    m.E((1.3, 1.3, 1.1), (0, 1.05, 0), "#3f7fe0", m="Fabric")             # body
    m.E((0.55, 0.5, 0.75), (-0.32, 0.45, 0.15), "#6b3f22")                # boots
    m.E((0.55, 0.5, 0.75), (0.32, 0.45, 0.15), "#6b3f22")
    m.B((1.25, 0.18, 1.05), (0, 1.15, 0), "#3a2516", m="Fabric")           # belt
    m.B((0.3, 0.22, 0.08), (0, 1.15, 0.53), GOLD, m="Metal")
    m.E((0.95, 0.9, 0.9), (0, 1.95, 0), "#ffd7b5")                         # head
    m.E((1.0, 1.0, 0.55), (0, 1.55, 0.3), "#ffffff")                       # beard
    m.E(0.32, (0, 1.95, 0.48), "#ff9a8a")                                  # nose
    for sd in (-1, 1):
        m.E(0.14, (sd * 0.2, 2.12, 0.42), "#1a1a22")
        m.E((0.38, 0.6, 0.38), (sd * 0.62, 1.15, 0.12), "#3f7fe0", (0, 0, sd * 25), m="Fabric")
        m.E(0.3, (sd * 0.72, 0.85, 0.25), "#ffd7b5")
    for i, (d, h) in enumerate(((1.05, 0.5), (0.8, 0.5), (0.55, 0.5), (0.3, 0.45))):
        m.E((d, h * 1.2, d), (0, 2.35 + i * 0.36, -0.05 - i * 0.06), "#e63946", m="Fabric")
    # toadstools and a lantern-ish mushroom
    for x, z, s in ((1.1, 0.5, 1.0), (-1.0, 0.7, 0.7)):
        m.C(0.6 * s, 0.32 * s, (x, 0.3 + 0.3 * s, z), "#f5ecd9")
        m.E((1.0 * s, 0.6 * s, 1.0 * s), (x, 0.3 + 0.7 * s, z), "#e63946")
        m.E(0.16 * s, (x + 0.2 * s, 0.3 + 0.92 * s, z + 0.15 * s), "#ffffff")
    m.E((1.2, 0.35, 0.9), (0.4, 0.3, -0.7), GREEN, m="Grass")
    return m


def d_lantern():
    m = M()
    m.C(0.35, 1.4, (0, 0.18, 0), "#2d2d35", m="Metal").S()
    m.C(4.8, 0.3, (0, 2.7, 0), "#2d2d35", m="Metal").S()
    m.C(0.4, 0.55, (0, 0.55, 0), "#2d2d35", m="Metal")
    m.B((2.6, 0.16, 0.16), (0, 4.5, 0), "#2d2d35", m="Metal")
    for sd in (-1, 1):
        m.E((0.4, 0.4, 0.4), (sd * 1.35, 4.5, 0), "#2d2d35", m="Metal")
        m.C(0.4, 0.06, (sd * 1.2, 4.2, 0), "#2d2d35", m="Metal")
        # hanging lantern
        m.B((0.7, 0.12, 0.7), (sd * 1.2, 3.95, 0), "#2d2d35", m="Metal")
        m.B((0.55, 0.75, 0.55), (sd * 1.2, 3.5, 0), "#ffcf70", m="Neon", tr=0.1)
        m.B((0.7, 0.12, 0.7), (sd * 1.2, 3.07, 0), "#2d2d35", m="Metal")
    lantern(m, 5.1, 1.2)
    # flower basket
    m.C(0.5, 1.1, (0, 2.0, 0), "#7a4b2a", m="WoodPlanks")
    m.E((1.2, 0.6, 1.2), (0, 2.3, 0), GREEN, m="Grass")
    blooms(m, [(0.35, 2.55, 0.2), (-0.35, 2.55, 0.15), (0, 2.6, -0.35)], ["#ff4f7b", "#ffd23f", "#ffffff"], 0.36)
    return m


def d_bench():
    """Picnic bench: a table with two bench seats, a checkered cloth, a basket and two cups."""
    m = M()
    wood, dark = "#c07a3e", "#8f5a33"
    m.B((4.0, 0.25, 1.9), (0, 1.75, 0), wood, m="WoodPlanks").S()
    for sd in (-1, 1):
        m.B((4.0, 0.22, 0.75), (0, 1.0, sd * 1.65), wood, m="WoodPlanks").S()
        m.B((0.25, 2.2, 0.25), (sd * 1.6, 1.0, 0), dark, (35, 0, 0), m="WoodPlanks")
        m.B((0.25, 2.2, 0.25), (sd * 1.6, 1.0, 0), dark, (-35, 0, 0), m="WoodPlanks")
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.B((0.22, 0.9, 0.22), (sx * 1.6, 0.45, sz * 1.65), dark, m="WoodPlanks")
    m.B((2.2, 0.06, 1.95), (0, 1.9, 0), "#e8434f", m="Fabric")
    for i in range(3):
        m.B((2.25, 0.07, 0.3), (0, 1.91, -0.65 + i * 0.65), "#ffffff", m="Fabric")
    m.B((0.9, 0.55, 0.6), (-0.5, 2.2, 0), "#b5834a", m="WoodPlanks")
    m.B((0.08, 0.5, 0.08), (-0.5, 2.6, 0), "#8f5a33", (0, 0, 0))
    m.C(0.36, 0.3, (0.8, 2.12, 0.4), "#3fa7ff")
    m.C(0.36, 0.3, (1.1, 2.12, -0.4), "#ffd23f")
    m.E((0.6, 0.35, 0.6), (0.4, 2.05, -0.3), "#e63946")
    return m


def d_birdbath():
    m = M()
    stone, light = "#c7c0b4", "#e6e1d6"
    m.C(0.4, 1.6, (0, 0.2, 0), stone, m="Marble").S()
    m.C(1.8, 0.6, (0, 1.2, 0), light, m="Marble").S()
    m.E((1.0, 0.6, 1.0), (0, 0.65, 0), light, m="Marble")
    m.C(0.4, 2.8, (0, 2.25, 0), light, m="Marble")
    m.C(0.2, 3.1, (0, 2.45, 0), stone, m="Marble")
    m.C(0.12, 2.4, (0, 2.53, 0), "#45c3ff", m="Glass", tr=0.15)
    m.E((0.9, 0.3, 0.9), (0, 2.1, 0), light, m="Marble")
    # two birds on the rim
    for sd, col in ((-1, "#5fb8ff"), (1, "#ffd23f")):
        x = sd * 1.2
        m.E((0.55, 0.42, 0.42), (x, 2.82, 0.1), col)
        m.E(0.32, (x + sd * 0.25, 3.08, 0.1), col)
        m.W((0.12, 0.12, 0.25), (x + sd * 0.45, 3.06, 0.1), "#ff9a3d", (0, -sd * 90, 0))
        m.E(0.08, (x + sd * 0.33, 3.15, 0.25), "#1a1a22")
        m.E((0.4, 0.12, 0.3), (x - sd * 0.25, 2.92, 0.1), sh(col, 0.85), (0, 0, sd * 25))
    m.E((1.5, 0.4, 1.0), (0.8, 0.2, 0.6), GREEN, m="Grass")
    blooms(m, [(0.6, 0.45, 0.8), (1.0, 0.45, 0.5)], ["#ff8ad1", "#ffffff"], 0.36)
    return m


def d_campfire():
    m = M()
    # flames first: fx "lava" puts its light and sparks on the first Neon part (the only PointLight a ranch has)
    m.E((0.9, 1.5, 0.9), (0, 0.95, 0), "#ff8a1f", m="Neon", tr=0.15)
    m.fx.append("lava")
    m.E((0.55, 1.1, 0.55), (0.12, 1.05, 0.1), "#ffd23f", m="Neon", tr=0.1)
    m.E((0.5, 0.9, 0.5), (-0.2, 0.75, -0.1), "#ff4f2b", m="Neon", tr=0.15)
    rnd = random.Random(41)
    for i in range(8):
        a = i * math.tau / 8
        s = rnd.uniform(0.5, 0.65)
        m.E((s * 1.2, s * 0.8, s), (math.cos(a) * 1.15, 0.27, math.sin(a) * 1.15), sh("#8f8a80", rnd.uniform(0.85, 1.1)), (0, -math.degrees(a), 0), m="Slate")
    for k in range(3):
        a = k * math.tau / 3 + 0.3
        m.C(1.7, 0.32, (math.cos(a) * 0.25, 0.45, math.sin(a) * 0.25), "#7a4b2a", r=(0, -math.degrees(a), 18), m="Wood")
    # log seats
    for sd in (-1, 1):
        m.C(1.9, 0.6, (sd * 1.9, 0.3, 0.3 * sd), "#8b5a33", axis="z", m="Wood").S()
        m.C(0.05, 0.5, (sd * 1.9, 0.3, 0.3 * sd + 0.96), "#d8b483", axis="z", m="Wood")
    # marshmallow stick
    m.C(1.6, 0.06, (1.3, 0.75, -0.6), "#c49a6c", r=(0, 30, 28))
    m.B((0.22, 0.22, 0.22), (0.62, 1.12, -0.2), "#ffffff")
    return m


def d_fountain():
    m = M()
    stone, light, water = "#b5b5c3", "#e6e6ee", "#45c3ff"
    # spout first: fx "fountain" sprays from the first Neon part
    m.E((0.55, 0.45, 0.55), (0, 3.55, 0), "#9be9ff", m="Neon")
    m.fx.append("fountain")
    m.C(0.85, 4.4, (0, 0.42, 0), stone, m="Cobblestone").S()
    m.C(0.22, 4.6, (0, 0.95, 0), light, m="Marble").S()
    m.C(0.12, 3.8, (0, 1.03, 0), water, m="Glass", tr=0.12)
    m.C(1.6, 0.9, (0, 1.6, 0), light, m="Marble")
    m.C(0.4, 2.3, (0, 2.45, 0), light, m="Marble")
    m.C(0.1, 1.9, (0, 2.62, 0), water, m="Glass", tr=0.12)
    m.C(0.8, 0.45, (0, 3.0, 0), light, m="Marble")
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        m.E(0.45, (math.cos(a) * 2.2, 1.12, math.sin(a) * 2.2), GOLD, m="Metal")
    m.E((0.6, 0.35, 0.45), (0.9, 1.0, 0.6), "#ff9a3d")   # a goldfish
    return m


def d_hottub():
    m = M()
    m.C(1.45, 3.8, (0, 0.72, 0), "#a36a3a", m="WoodPlanks").S()
    for y in (0.35, 1.15):
        m.C(0.12, 3.88, (0, y, 0), "#4a4a55", m="Metal")
    m.C(0.12, 3.4, (0, 1.47, 0), "#5fe0ff", m="Neon", tr=0.2)
    # bubbles and a little steam
    for (x, z, d) in ((-0.6, 0.3, 0.32), (0.3, 0.7, 0.26), (-0.1, -0.6, 0.3), (0.9, 0.1, 0.22)):
        m.E((d, d * 0.6, d), (x, 1.55, z), "#ffffff", tr=0.15)
    # steps
    m.B((1.6, 0.45, 0.5), (0, 0.22, 2.05), "#c07a3e", m="WoodPlanks").S()
    m.B((1.6, 0.9, 0.5), (0, 0.45, 1.65), "#a36a3a", m="WoodPlanks")
    # rubber duck
    m.E((0.55, 0.42, 0.5), (0.6, 1.62, -0.4), "#ffd23f")
    m.E(0.34, (0.6, 1.95, -0.25), "#ffd23f")
    m.E((0.2, 0.1, 0.22), (0.6, 1.92, -0.05), "#ff8a1f")
    # towel
    m.B((0.9, 0.12, 0.7), (-1.4, 1.58, 0.6), "#ff8ad1", (0, 30, 0), m="Fabric")
    return m
def d_arcade():
    m = M()
    body, side = "#5a2ea8", "#2a1650"
    m.B((2.2, 4.6, 2.0), (0, 2.3, -0.2), body, m="SmoothPlastic").S()
    for sd in (-1, 1):
        m.B((0.12, 4.7, 2.2), (sd * 1.15, 2.35, -0.2), side)
        m.B((0.14, 2.5, 0.25), (sd * 1.16, 2.2, 0.4), "#ff4fd8", m="Neon")
    m.B((2.0, 1.6, 0.12), (0, 3.15, 0.84), "#1a1a28")
    m.B((1.7, 1.3, 0.1), (0, 3.15, 0.9), "#3dfff0", m="Neon", tr=0.05)
    m.B((1.0, 0.25, 0.1), (-0.2, 3.3, 0.96), "#ffffff", m="Neon")
    m.B((0.25, 0.25, 0.1), (0.5, 2.85, 0.96), "#ff4f7b", m="Neon")
    m.W((2.2, 0.55, 0.8), (0, 2.05, 1.2), "#2a1650", (0, 180, 0))
    m.B((2.2, 0.2, 0.9), (0, 1.75, 1.15), "#2a1650")
    m.C(0.4, 0.1, (-0.5, 2.25, 1.15), "#cccccc")
    m.E(0.28, (-0.5, 2.48, 1.15), "#ff4f7b")
    for i, c in enumerate(("#ffd23f", "#3fa7ff", "#5ee07a")):
        m.C(0.08, 0.26, (0.15 + i * 0.35, 2.22, 1.1 - (i % 2) * 0.12), c, r=(0, 0, 90))
    m.B((2.3, 0.8, 0.5), (0, 4.4, 0.65), "#ffd23f", m="Neon", tr=0.1)
    m.B((2.4, 0.15, 2.2), (0, 4.65, -0.15), side)
    m.B((1.8, 0.5, 0.08), (0, 1.0, 0.82), "#ff4fd8", m="Neon")
    return m


def d_beacon():
    """Spinning light bar on top of the arcade (Spin model)."""
    m = M()
    m.C(0.3, 0.6, (0, 0.15, 0), "#2a1650")
    m.B((1.5, 0.3, 0.3), (0, 0.45, 0), "#ff4f7b", m="Neon")
    m.B((0.3, 0.3, 1.5), (0, 0.45, 0), "#3dfff0", m="Neon")
    m.E(0.4, (0, 0.65, 0), "#ffffff", m="Neon")
    return m


def d_disco():
    """Dance floor with a metal arch; the mirror ball itself is a separate Spin model."""
    m = M()
    cols = ["#ff2fd0", "#22e5ff", "#ffcc00", "#39ff6a", "#9b5cff", "#ff7a1f", "#2f8fff", "#ff3b5c", "#f4f0ff"]
    # Neon tiles read as lit by themselves (no fx "glow" PointLight: light budget, see b5)
    m.B((1.3, 0.1, 1.3), (0, 0.14, 0), cols[0], m="Neon", tr=0.1)
    k = 1
    for i in range(3):
        for j in range(3):
            if i == 1 and j == 1:
                continue
            m.B((1.3, 0.1, 1.3), ((i - 1) * 1.36, 0.14, (j - 1) * 1.36), cols[k % len(cols)], m="Neon", tr=0.1)
            k += 1
    m.B((4.3, 0.12, 4.3), (0, 0.06, 0), "#1a1a28")
    for sd in (-1, 1):
        m.C(4.9, 0.2, (sd * 2.0, 2.45, -1.9), "#c0c0cc", m="Metal").S()
        m.C(0.3, 0.6, (sd * 2.0, 0.15, -1.9), "#4a4a55", m="Metal")
    m.C(4.2, 0.18, (0, 4.9, -1.9), "#c0c0cc", axis="x", m="Metal")
    m.B((0.1, 0.1, 1.9), (0, 4.9, -0.95), "#c0c0cc", m="Metal")
    m.C(0.9, 0.06, (0, 4.45, 0), "#c0c0cc", m="Metal")
    return m


def d_discoball():
    m = M()
    m.E(1.3, (0, 0, 0), "#e8eaf2", m="Foil")
    for k in range(4):
        a = k * math.tau / 4
        m.B((0.3, 0.3, 0.06), (math.cos(a) * 0.64, 0.15 * (k % 2), math.sin(a) * 0.64), ["#ff4fd8", "#3dfff0", "#ffd23f", "#ffffff"][k],
            (0, -math.degrees(a) + 90, 0), m="Neon")
    m.C(0.2, 0.2, (0, 0.68, 0), "#c0c0cc", m="Metal")
    return m


def d_trophy():
    m = M()
    m.B((2.6, 0.5, 2.6), (0, 0.25, 0), "#f1ece2", m="Marble").S()
    m.B((2.0, 1.4, 2.0), (0, 1.2, 0), "#2a2a35", m="Marble").S()
    m.B((2.3, 0.2, 2.3), (0, 1.95, 0), "#f1ece2", m="Marble")
    m.B((1.1, 0.4, 0.08), (0, 1.25, 1.02), GOLD, m="Metal")
    m.C(0.3, 1.1, (0, 2.2, 0), GOLD, m="Metal")
    m.C(0.7, 0.35, (0, 2.65, 0), GOLD, m="Metal")
    m.E((0.7, 0.5, 0.7), (0, 3.0, 0), GOLD, m="Metal")
    m.C(1.4, 1.5, (0, 3.75, 0), GOLD, m="Metal")
    m.E((1.5, 0.9, 1.5), (0, 3.15, 0), GOLD, m="Metal")
    m.C(0.12, 1.65, (0, 4.45, 0), "#fff0b0", m="Metal")
    for sd in (-1, 1):
        m.C(0.18, 1.0, (sd * 0.9, 3.75, 0), GOLD, r=(0, 90, 0), m="Metal")
        m.B((0.25, 0.9, 0.25), (sd * 1.12, 3.75, 0), GOLD, m="Metal")
    m.B((0.7, 0.7, 0.15), (0, 4.95, 0), "#ffe066", (0, 0, 45), m="Neon")
    m.B((0.7, 0.7, 0.15), (0, 4.95, 0), "#ffe066", (0, 0, 0), m="Neon")
    m.B((0.5, 0.35, 0.06), (0, 3.7, 0.76), "#e63946")
    return m


def d_rainbow():
    """A rainbow (6 bands on a tall half-ellipse) standing on two clouds."""
    m = M()
    cols = ["#ff4f6b", "#ff9a3d", "#ffd84a", "#5ee07a", "#5fb8ff", "#b07dff"]
    n = 6
    R0, K = 1.9, 1.45              # outer half width, height stretch
    bw = 0.27
    for b, c in enumerate(cols):
        R = R0 - b * bw
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
            x0, y0 = math.cos(a0) * R, math.sin(a0) * R * K
            x1, y1 = math.cos(a1) * R, math.sin(a1) * R * K
            L = math.hypot(x1 - x0, y1 - y0) + 0.1
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            m.B((L, bw + 0.02, 0.6), ((x0 + x1) / 2, 0.45 + (y0 + y1) / 2, 0), c, (0, 0, ang), m="SmoothPlastic")
    for sd in (-1, 1):
        x = sd * (R0 - 0.55)
        m.E((1.6, 1.1, 1.3), (x, 0.55, 0), "#ffffff")
        m.E((1.0, 0.9, 1.0), (x + sd * 0.4, 0.45, 0.2), "#ffffff")
        m.E((1.0, 0.9, 0.9), (x - sd * 0.45, 0.9, -0.1), "#f2f6ff")
    return m
def d_pedestal():
    """Statue pedestal: the golden brainrot statue stands on top (RanchStyle builds it), a gold plaque in front
    shows its name (or "?" while the ranch is empty)."""
    m = M()
    m.B((3.6, 0.45, 3.6), (0, 0.22, 0), "#e6e1d6", m="Marble").S()
    m.B((3.0, 1.0, 3.0), (0, 0.95, 0), "#f1ece2", m="Marble").S()
    m.B((3.4, 0.3, 3.4), (0, 1.6, 0), "#e6e1d6", m="Marble").S()
    m.B((3.45, 0.1, 3.45), (0, 1.45, 0), GOLD, m="Metal")
    m.B((2.2, 0.62, 0.08), (0, 0.95, 1.52), GOLD, m="Metal")     # plaque (RanchStyle writes on its front)
    for sd in (-1, 1):
        m.E(0.32, (sd * 1.45, 1.9, 1.45), GOLD, m="Metal")
        m.E(0.32, (sd * 1.45, 1.9, -1.45), GOLD, m="Metal")
    return m


STATUE = {"Top": 1.75, "Height": 4.5, "Width": 3.6, "Plaque": [0, 0.95, 1.52, 2.2, 0.62, 0.08]}


def d_crystaltree():
    m = M()
    pal = ["#ff4fe8", "#3fe6ff", "#a35cff", "#bff8ff"]
    # Neon crystals read as lit by themselves (no fx "glow" PointLight: light budget, see b5)
    m.B((0.8, 1.4, 0.8), (0.0, 5.0, 0.0), "#c9a0ff", (20, 45, 15), m="Neon", tr=0.1)
    m.E((2.6, 0.6, 2.2), (0, 0.3, 0), "#8b87a0", m="Slate").S()
    m.seg((0, 0.2, 0), (0, 2.6, 0.1), 0.65, "#e9e6f5", m="Marble")
    m.S()
    m.seg((0, 2.4, 0.1), (0.15, 4.2, -0.1), 0.48, "#e9e6f5", m="Marble")
    for (x, y, z) in ((1.3, 3.6, 0.3), (-1.2, 3.9, -0.2), (0.4, 4.4, 1.1), (-0.3, 4.6, -1.0)):
        m.seg((0, 2.9, 0), (x, y, z), 0.26, "#e9e6f5", m="Marble")
    rnd = random.Random(55)
    spots = [(1.35, 3.9, 0.4), (-1.3, 4.2, -0.3), (0.5, 4.8, 1.2), (-0.4, 5.0, -1.15), (1.0, 5.4, -0.6), (-1.0, 5.3, 0.8),
             (0.2, 6.0, 0.2), (1.45, 4.7, -0.5), (-1.45, 4.8, 0.3), (0.7, 3.6, -1.05)]
    for i, (x, y, z) in enumerate(spots):
        s = rnd.uniform(0.6, 0.9)
        m.B((s, s * 1.5, s), (x, y, z), pal[i % 4], (rnd.uniform(-25, 25), 45, rnd.uniform(-25, 25)),
            m="Glass" if i % 3 == 2 else "Neon", tr=0.15 if i % 3 == 2 else 0.1)
    for k in range(3):
        a = k * math.tau / 3 + 0.6
        m.B((0.45, 0.9, 0.45), (math.cos(a) * 1.1, 0.6, math.sin(a) * 0.9), pal[k], (15, 45 + k * 20, -12), m="Glass", tr=0.15)
    return m


def d_ufo_base():
    """Landing spot of the UFO: a scorched ring, a beam of light and a cow being beamed up."""
    m = M()
    m.C(0.06, 4.3, (0, 0.03, 0), "#3c3a46", m="Slate")
    m.C(0.08, 3.5, (0, 0.05, 0), "#8affb0", m="Neon", tr=0.4)
    m.C(3.6, 2.6, (0, 1.95, 0), "#9dffc0", m="Neon", tr=0.78)
    # cow floating in the beam
    cy = 1.9
    m.E((1.1, 0.7, 0.7), (0, cy, 0), "#ffffff")
    m.E((0.45, 0.45, 0.45), (0.65, cy + 0.15, 0), "#ffffff")
    m.E((0.35, 0.3, 0.4), (0.4, cy + 0.15, 0.36), "#1a1a22")
    m.E((0.3, 0.25, 0.3), (-0.25, cy + 0.1, -0.33), "#1a1a22")
    m.E((0.25, 0.2, 0.28), (0.85, cy + 0.08, 0), "#ffb3c1")
    for sx in (-0.35, 0.35):
        for sz in (-0.2, 0.2):
            m.C(0.45, 0.14, (sx, cy - 0.45, sz), "#ffffff", r=(0, 0, 90 + (12 if sx > 0 else -12)))
    for p in m.parts:
        p["flags"] = p.get("flags", 0) | GHOST
    return m


def d_ufo():
    """The saucer (Spin model, pivot at its centre)."""
    m = M()
    m.C(0.5, 4.3, (0, 0, 0), "#b9c0cc", m="Metal")
    m.C(0.4, 3.0, (0, -0.4, 0), "#8a90a0", m="Metal")
    m.C(0.2, 1.4, (0, -0.65, 0), "#9dffc0", m="Neon")
    m.E((2.2, 1.6, 2.2), (0, 0.55, 0), "#a8f0ff", m="Glass", tr=0.35)
    # alien pilot
    m.E((0.7, 0.75, 0.7), (0, 0.65, 0), "#7dff5a")
    for sd in (-1, 1):
        m.E((0.26, 0.32, 0.12), (sd * 0.17, 0.75, 0.3), "#1a1a22")
    for k in range(8):
        a = k * math.tau / 8
        m.E(0.32, (math.cos(a) * 2.0, 0.02, math.sin(a) * 2.0), ["#ff4fd8", "#ffd23f", "#3dfff0", "#7dff5a"][k % 4], m="Neon")
    m.C(0.12, 4.45, (0, 0.27, 0), "#dfe4ee", m="Metal")
    for p in m.parts:
        p["flags"] = p.get("flags", 0) | GHOST
    return m


# ---------------------------------------------------------------------------------------------------- templates
TEMPLATES = {}
SEG_L, WING_L = 12.3, 12.0

TEMPLATES["rfence1_picket"] = f1_picket()
TEMPLATES["rfpost1_picket"] = f1_picketpost()
TEMPLATES["rfence1_rail"] = f1_rail()
TEMPLATES["rfpost1_rail"] = f1_railpost()
for lv, (seg, post) in {2: (f2_seg, f2_post), 3: (f3_seg, f3_post), 4: (f4_seg, f4_post), 5: (f5_seg, f5_post)}.items():
    TEMPLATES["rfence%d" % lv] = seg(SEG_L)
    TEMPLATES["rfencew%d" % lv] = seg(WING_L)
    if lv == 2:
        TEMPLATES["rfpost2"], TEMPLATES["rfgate2"] = f2_post(), f2_gate()
    else:
        TEMPLATES["rfpost%d" % lv], TEMPLATES["rfgate%d" % lv] = post(), post(gate=True)
for st in ("gambrel", "cupola", "gable"):
    TEMPLATES["rbarn1_" + st] = b1(st)
TEMPLATES["rbarn2"] = b2()
TEMPLATES["rbarn3"] = b3()
TEMPLATES["rbarn4"] = b4()
TEMPLATES["rbarn5"] = b5()
TEMPLATES["rbvane"] = vane()
TEMPLATES["rbflag0"] = flag("#ff4f7b")
TEMPLATES["rbflag1"] = flag("#3fa7ff")
TEMPLATES["rbflag2"] = flag("#ffd23f", pole=4.0)
for lv in range(2, 6):
    TEMPLATES["rpad%d" % lv] = p_trim(lv)
TEMPLATES["rgborder"] = g_border()
for v in range(3):
    TEMPLATES["rgpatch%d" % v] = g_patch(v)
TEMPLATES["rgfrontbed"] = g_frontbed()
TEMPLATES["rgslab0"] = g_slab(3.8, 2.3, 0)
TEMPLATES["rgslab1"] = g_slab(3.4, 2.2, 1, "#cfc6b6")
TEMPLATES["rgslab2"] = g_slab(3.8, 1.5, 2)
TEMPLATES["rgslabm"] = g_slab(3.8, 2.3, 3, "#f3efe8", "Marble")
TEMPLATES["rgslabm2"] = g_slab(3.8, 1.5, 4, "#f3efe8", "Marble")
for v in range(3):
    TEMPLATES["rgstep%d" % v] = g_step(v)
TEMPLATES["rgstones"] = g_stones()
TEMPLATES["rghedge"] = g_hedge()
TEMPLATES["rghedgeg"] = g_hedge(gold=True)
for kind in ("ball", "cone", "tiered"):
    TEMPLATES["rgtop" + kind] = g_topiary(kind)
    TEMPLATES["rgtopg" + kind] = g_topiary(kind, gold=True)
TEMPLATES["rgarch"] = g_arch()
TEMPLATES["rgdaisies"] = g_daisies()
TEMPLATES["rgcarpet"] = g_carpet()
TEMPLATES["rgstripe"] = g_stripe(36.0, 3.0, "#78d35e")
TEMPLATES["rgurn"] = g_urn()
DECOR_T = {
    "FlowerBed": d_flowerbed, "Gnome": d_gnome, "Lantern": d_lantern, "Bench": d_bench, "Birdbath": d_birdbath,
    "Campfire": d_campfire, "Fountain": d_fountain, "HotTub": d_hottub, "Arcade": d_arcade, "DiscoBall": d_disco,
    "Trophy": d_trophy, "RainbowArch": d_rainbow, "Statue": d_pedestal, "CrystalTree": d_crystaltree, "UFO": d_ufo_base,
}
for did, fn in DECOR_T.items():
    TEMPLATES["rd" + did.lower()] = fn()
TEMPLATES["rdbeacon"] = d_beacon()
TEMPLATES["rdmirrorball"] = d_discoball()
TEMPLATES["rdsaucer"] = d_ufo()


# ---------------------------------------------------------------------------------------------------- layouts
def pl(t, x, y, z, yaw=0.0, scale=1.0, attrs=None):
    e = [t, round(x, 3), round(y, 3), round(z, 3), round(yaw % 360, 2), round(scale, 3)]
    if attrs:
        e.append(attrs)
    return e


# fence level 1: exactly today's layout (design_world.py PLOT_PROPS: picket sections + posts)
FENCE = {1: []}
for k in range(4):
    u = -18 + 12 * k
    FENCE[1].append(pl("rfence1_{fence}", u, TOP, -FL, 0))
    FENCE[1].append(pl("rfence1_{fence}", -FL, TOP, u, 90))
    FENCE[1].append(pl("rfence1_{fence}", FL, TOP, u, 90))
for k in range(5):
    u = -24 + 12 * k
    FENCE[1].append(pl("rfpost1_{fence}", u, TOP, -FL))
    if k > 0:
        FENCE[1].append(pl("rfpost1_{fence}", -FL, TOP, u))
        FENCE[1].append(pl("rfpost1_{fence}", FL, TOP, u))
# levels 2-5: back + sides + front wings, the lawn on each segment's +Z side
for lv in range(2, 6):
    L = []
    for k in range(4):
        u = -FL + SEG_L * (k + 0.5)
        L.append(pl("rfence%d" % lv, u, TOP, -FL, 0))          # back: lawn toward +Z
        L.append(pl("rfence%d" % lv, -FL, TOP, u, 90))         # left side: lawn toward +X
        L.append(pl("rfence%d" % lv, FL, TOP, u, 270))         # right side: lawn toward -X
    for sd in (-1, 1):
        L.append(pl("rfencew%d" % lv, sd * (12.6 + WING_L / 2), TOP, FL, 180))   # front wings: lawn toward -Z
    for k in range(5):
        L.append(pl("rfpost%d" % lv, -FL + SEG_L * k, TOP, -FL))
    for sd in (-1, 1):
        for k in range(1, 5):
            L.append(pl("rfpost%d" % lv, sd * FL, TOP, -FL + SEG_L * k))
        L.append(pl("rfgate%d" % lv, sd * 12.6, TOP, FL, 0 if sd < 0 else 180))
    FENCE[lv] = L

# barns: laid out for a barn on the plot's -X side (RanchStyle mirrors x / yaw for +X farms). Templates are centred
# in x so the mirrored footprint stays in the barn spot.
BX = -14.35
BARN = {
    1: [pl("rbarn1_{barn}", -12.5, 0, -31.2, 0, 1.15)],
    2: [pl("rbarn2", BX, 0, -32.5), pl("rbvane", BX, 18.1, -32.5, 30, 1.0, {"Spin": 15, "SpinAxis": "Y"})],
    3: [pl("rbarn3", BX, 0, -33.0), pl("rbvane", BX + 6.5, 9.1, -33.0 - 1.425, 200, 0.8, {"Spin": 15, "SpinAxis": "Y"})],
    4: [pl("rbarn4", BX, 0, -32.6)],
    5: [pl("rbarn5", BX, 0, -32.0)],
}
# manor tower flags (tower tops: base 0.6 + 15 + dome), castle tower flags (base 0.6 + 14 + dome)
for sd in (-1, 1):
    BARN[4].append(pl("rbflag%d" % (0 if sd < 0 else 1), BX + sd * 7.45, 0.6 + 15.0 + 4.6, -32.6 + 3.2, 90, 1.0, {"Sway": 6}))
    BARN[5].append(pl("rbflag%d" % (0 if sd < 0 else 1), BX + sd * 7.6, 0.6 + 14.0 + 4.6, -32.0 + 2.1, 90, 1.0, {"Sway": 6}))
BARN[5].append(pl("rbflag2", BX, 0.6 + 10.5 + 4.5 + 0.55, -32.0 - 1.4, 90, 1.0, {"Sway": 5}))

# podium trims: one placement per pad (Pad1..Pad20)
PADS_T = {1: []}
for lv in range(2, 6):
    PADS_T[lv] = [pl("rpad%d" % lv, x, TOP, z) for x, z in PADS]

# decoration slots, in unlock order (2 per Garden level): front corners, back centre, sides front, back outer, sides
SLOTS = [(-19.3, 21.2, 90), (19.3, 21.2, 270), (-6.0, -19.0, 0), (6.0, -19.0, 0), (-20.6, 7.0, 90), (20.6, 7.0, 270),
         (-18.0, -19.0, 0), (18.0, -19.0, 0), (-20.6, -5.0, 90), (20.6, -5.0, 270)]
DECOR = {did: "rd" + did.lower() for did in DECOR_T}
DECOR_PARTS = {
    "Arcade": [pl("rdbeacon", 0, 4.72, -0.15, 0, 1.0, {"Spin": 140, "SpinAxis": "Y"})],
    "DiscoBall": [pl("rdmirrorball", 0, 3.75, 0, 0, 1.0, {"Spin": 45, "SpinAxis": "Y"})],
    "UFO": [pl("rdsaucer", 0, 4.25, 0, 0, 1.0, {"Spin": 60, "SpinAxis": "Y"})],
}

# garden tiers (cumulative ideas, each tier one full set)
SIDE_ZONES = [-11.8, 1.0, 14.2]              # free side spots between the side decor slots (z)


def garden(lv):
    g = []
    if lv == 1:
        return g
    royal = lv == 5
    # back of the lawn behind the back slots: a flower border (2-3) or a box hedge (4-5)
    for k in range(4):
        x = -17.4 + 11.6 * k
        if lv <= 3:
            g.append(pl("rgborder", x, TOP, -22.85))
        else:
            g.append(pl("rghedgeg" if royal else "rghedge", x, TOP, -22.9))
    # free side spots between the side slots: flower patches (2-3), big topiary (4-5)
    kinds = ["cone", "ball", "tiered"]
    for sd in (-1, 1):
        for i, z in enumerate(SIDE_ZONES):
            if lv <= 3:
                g.append(pl("rgpatch%d" % ((i + (sd > 0)) % 3), sd * 21.0, TOP, z, 90 * sd))
            else:
                g.append(pl(("rgtopg" if royal else "rgtop") + kinds[i], sd * 21.0, TOP, z, 0, 1.2))
    # front beds beside the gate path
    for sd in (-1, 1):
        g.append(pl("rgfrontbed", sd * (13.6 if royal else 12.9), TOP, 22.75))
    # lawn flowers in the gaps between the pad rows (2-4)
    if lv <= 4:
        for i, z in enumerate((11.5, 2.5, -6.5)):
            g.append(pl("rgdaisies", 0, TOP, z, 0, 1.0))
    if lv >= 3:
        slab = "rgslabm" if royal else "rgslab"
        if royal:
            g.append(pl("rgcarpet", 0, TOP, 22.0))
        else:
            for z in (23.1, 20.9):
                g.append(pl("rgslab0", 0, TOP, z, 0))
        for i, x in enumerate((-15.0, -11.0, -7.0, -3.4, 3.4, 7.0, 11.0, 15.0)):
            if royal and abs(x) < 4:
                continue
            g.append(pl(slab + ("2" if royal else "%d" % (1 + i % 2)), x, TOP, 20.35, 0))
        for i in range(9):
            g.append(pl(slab + "2", -16.0 + 4.0 * i, TOP, -14.85, 0))
        if lv == 4:
            for lx in (-11.25, -3.75, 3.75, 11.25):
                for z in (11.5, -6.5):
                    g.append(pl("rgstep%d" % (int(lx + z) % 3), lx, TOP, z))
    if lv >= 4:
        # mowing stripes across the lawn (under the pads), topiary / golden urns flanking the gate inside
        for z in (11.5, 2.5, -6.5):
            g.append(pl("rgstripe", 0, TOP, z))
        for sd in (-1, 1):
            g.append(pl("rgurn" if royal else "rgtopcone", sd * 10.2, TOP, 23.5, 0, 1.0 if royal else 0.85))
    if royal:
        g.append(pl("rgarch", 0, TOP, 23.0))
        g.append(pl("rgarch", 0, TOP, -14.85))
    return g


GARDEN = {lv: garden(lv) for lv in range(1, 6)}
LAWN = {1: [128, 214, 92], 2: [118, 210, 84], 3: [106, 204, 78], 4: [94, 196, 72], 5: [84, 190, 70]}


# ---------------------------------------------------------------------------------------------------- checks
def part_corners(p, scale=1.0):
    R = mat_xyz(*[math.radians(a) for a in p["r"]])
    hx, hy, hz = (v / 2 for v in p["s"])
    out = []
    if p["t"] == "C":
        # cylinder: axis = local X; sample the rim
        for t in range(16):
            a = t * math.tau / 16
            for cx in (-hx, hx):
                out.append(mul(R, (cx, math.cos(a) * hy, math.sin(a) * hz)))
    elif p["t"] == "E":
        for t in range(16):
            a = t * math.tau / 16
            out.append(mul(R, (math.cos(a) * hx, 0, math.sin(a) * hz)))
            out.append(mul(R, (0, math.cos(a) * hy, math.sin(a) * hz)))
            out.append(mul(R, (math.cos(a) * hx, math.sin(a) * hy, 0)))
    else:
        for cx in (-hx, hx):
            for cy in (-hy, hy):
                for cz in (-hz, hz):
                    out.append(mul(R, (cx, cy, cz)))
    return [[(p["p"][i] + v[i]) * scale for i in range(3)] for v in out]


def placed_points(e, mirror=False):
    name, x, y, z, yaw, s = e[:6]
    if mirror:
        x, yaw = -x, -yaw
    c, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    pts = []
    for p in TEMPLATES[name].parts:
        if p["tr"] >= 0.99:
            continue
        for (px, py, pz) in part_corners(p, s):
            # CFrame.Angles(0, yaw, 0): (x, z) -> (x cos + z sin, -x sin + z cos)
            pts.append((x + px * c + pz * si, y + py, z - px * si + pz * c))
    return pts


def bbox(pts):
    xs, ys, zs = zip(*pts)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def resolve(name, fence="picket", barn="gambrel"):
    return name.replace("{fence}", fence).replace("{barn}", barn)


def count_parts(lst, fence="picket", barn="gambrel"):
    return sum(len(TEMPLATES[resolve(e[0], fence, barn)].parts) for e in lst)


def check():
    problems = []
    report = []
    # budgets
    for lv in range(1, 6):
        for fs in ("picket", "rail"):
            n = count_parts(FENCE[lv], fence=fs)
            if n > BUDGET["Fence"]:
                problems.append("fence %d (%s): %d parts > %d" % (lv, fs, n, BUDGET["Fence"]))
        for st in ("gambrel", "cupola", "gable"):
            n = count_parts(BARN[lv], barn=st)
            if n > BUDGET["Barn"]:
                problems.append("barn %d: %d parts" % (lv, n))
        if count_parts(GARDEN[lv]) > BUDGET["Garden"]:
            problems.append("garden %d: %d parts" % (lv, count_parts(GARDEN[lv])))
        if count_parts(PADS_T[lv]) > BUDGET["Pads"]:
            problems.append("pads %d: %d parts" % (lv, count_parts(PADS_T[lv])))
        report.append("level %d: fence %d (rail %d), barn %d (cupola %d, gable %d), garden %d, podium trims %d" % (
            lv, count_parts(FENCE[lv]), count_parts(FENCE[lv], fence="rail"), count_parts(BARN[lv]),
            count_parts(BARN[lv], barn="cupola"), count_parts(BARN[lv], barn="gable"), count_parts(GARDEN[lv]),
            count_parts(PADS_T[lv])))
    for did, t in DECOR.items():
        n = len(TEMPLATES[t].parts) + sum(len(TEMPLATES[e[0]].parts) for e in DECOR_PARTS.get(did, []))
        report.append("decor %-12s %2d parts" % (did, n))
        if n > BUDGET["Decor"]:
            problems.append("decor %s: %d parts > %d" % (did, n, BUDGET["Decor"]))

    # level 1 = today's look: same geometry as design_world's picket / farmbarn
    def same(a, b, what):
        if len(a.parts) != len(b.parts):
            problems.append("%s: %d parts, today %d" % (what, len(a.parts), len(b.parts)))
            return
        for pa, pb in zip(a.parts, b.parts):
            if pa["t"] != pb["t"] or any(abs(u - v) > 1e-6 for u, v in zip(pa["s"] + pa["p"] + pa["r"], pb["s"] + pb["p"] + pb["r"])):
                problems.append("%s differs from today's geometry" % what)
                return
    for vname in dw.VARIANT_ORDER:
        c = dw.VARIANTS[vname]
        fs = "rail" if c["fence"] == "rail" else "picket"
        same(TEMPLATES["rfence1_" + fs], dw.t_picket(c), "fence 1 " + vname)
        same(TEMPLATES["rfpost1_" + fs], dw.t_picketpost(c), "fence post 1 " + vname)
        same(TEMPLATES["rbarn1_" + c["style"]], dw.t_farmbarn(c), "barn 1 " + vname)
    today = [e for e in dw.PLOT_PROPS["red"] if e[0].startswith("picket")]
    mine = [[resolve(e[0]).replace("rfence1_picket", "picket0").replace("rfpost1_picket", "picketpost0")] + e[1:] for e in FENCE[1]]
    if sorted(map(str, today)) != sorted(map(str, mine)):
        problems.append("fence 1 layout differs from today's")
    bt = [e for e in dw.PLOT_PROPS["red"] if e[0].startswith("farmbarn")][0]
    if abs(bt[1] - BARN[1][0][1]) > 1e-6 or abs(bt[3] - BARN[1][0][3]) > 1e-6 or abs(bt[5] - BARN[1][0][5]) > 1e-6:
        problems.append("barn 1 spot differs from today's")

    # barns stay in the barn spot (and stay there when mirrored for a +X farm)
    x0, x1, z0, z1 = BARN_BOX
    for lv in range(1, 6):
        for st in ("gambrel", "cupola", "gable"):
            pts = []
            for e in BARN[lv]:
                pts += placed_points([resolve(e[0], barn=st)] + e[1:])
            bx0, bx1, by0, by1, bz0, bz1 = bbox(pts)
            if bx0 < x0 - 1e-6 or bx1 > x1 + 1e-6 or bz0 < z0 - 1e-6 or bz1 > z1 + 1e-6:
                problems.append("barn %d (%s) leaves the barn spot: x %.2f..%.2f z %.2f..%.2f" % (lv, st, bx0, bx1, bz0, bz1))
            if by0 < -0.01:
                problems.append("barn %d below ground" % lv)
            if st == "gambrel":
                report.append("barn %d footprint x %.1f..%.1f z %.1f..%.1f, height %.1f" % (lv, bx0, bx1, bz0, bz1, by1))
        for e in BARN[lv]:
            if e[0].startswith("rbarn") and lv > 1:
                bx0, bx1 = bbox(placed_points([e[0], 0, 0, 0, 0, e[5]]))[:2]
                if abs(bx0 + bx1) > 0.6:
                    problems.append("barn template %s is not centred in x (%.2f..%.2f): its mirror would move" % (e[0], bx0, bx1))
    # yard props of every variant stay clear of every barn tier (in the variant's own mirror)
    for vname in dw.VARIANT_ORDER:
        mirror = dw.VARIANTS[vname]["side"] == "R"
        yard = [e for e in dw.PLOT_PROPS[vname] if not e[0].startswith(("picket", "farmbarn"))]
        for lv in range(2, 6):
            for e in BARN[lv]:
                b = bbox(placed_points(e, mirror))
                for y in yard:
                    if y[0] not in dw.TEMPLATES:
                        continue
                    yb = yard_bbox(y)
                    if yb[0] < b[1] and yb[1] > b[0] and yb[4] < b[5] and yb[5] > b[4] and yb[3] > 0.3:
                        # a rider on the barn roof (e.g. the sunny flag) is hidden by RanchStyle at barn level 2+
                        if y[2] > 4:
                            continue
                        problems.append("barn %d overlaps yard prop %s on %s" % (lv, y[0], vname))

    # fence stays on the fence line (inner face within 1.0 of it), leaves the gate open
    for lv in range(1, 6):
        for e in FENCE[lv]:
            name = resolve(e[0])
            b = bbox(placed_points([name] + e[1:]))
            for (lo, hi) in ((b[0], b[1]), (b[4], b[5])):
                pass
            inner = min(FL - max(abs(b[0]), abs(b[1])), FL - max(abs(b[4]), abs(b[5])))
            far = max(abs(b[0]), abs(b[1]), abs(b[4]), abs(b[5]))
            if far < FL - 1.05:
                problems.append("fence %d piece %s reaches %.2f into the lawn" % (lv, name, FL - far))
            if b[5] > 23 and b[1] > GATE[0] and b[0] < GATE[1]:
                problems.append("fence %d blocks the gate: %s" % (lv, name))

    # decor slots: inside the lawn, off pads / gate path / fence, not overlapping each other
    fence_in = FL - 1.0
    foot = []
    for i, (sx, sz, syaw) in enumerate(SLOTS):
        half = (4.0, 3.0) if sz < -15 else (2.5, 2.5)
        c, s = abs(math.cos(math.radians(syaw))), abs(math.sin(math.radians(syaw)))
        hx, hz = half[0] * c + half[1] * s, half[0] * s + half[1] * c
        r = (sx - hx, sx + hx, sz - hz, sz + hz)
        foot.append(r)
        if r[0] < -fence_in or r[1] > fence_in or r[2] < -fence_in or r[3] > fence_in + 0.3:
            problems.append("slot %d footprint %s reaches the fence" % (i + 1, r))
        for (px, pz) in PADS:
            dx = max(r[0] - px, 0, px - r[1])
            dz = max(r[2] - pz, 0, pz - r[3])
            if math.hypot(dx, dz) < POD_R + 0.25:
                problems.append("slot %d footprint touches pad (%s, %s)" % (i + 1, px, pz))
        if r[1] > GATE[0] and r[0] < GATE[1] and r[3] > 18.8:
            problems.append("slot %d in the gate path" % (i + 1))
    for i in range(len(foot)):
        for j in range(i + 1, len(foot)):
            a, b = foot[i], foot[j]
            if a[0] < b[1] and a[1] > b[0] and a[2] < b[3] and a[3] > b[2]:
                problems.append("slots %d and %d overlap" % (i + 1, j + 1))
    # every decor item fits the smallest slot (5 x 5, centred), sits on the ground, nothing below it
    for did, t in DECOR.items():
        pts = placed_points([t, 0, 0, 0, 0, 1.0])
        for e in DECOR_PARTS.get(did, []):
            pts += placed_points(e)
        b = bbox(pts)
        w = max(abs(b[0]), abs(b[1])) * 2
        d = max(abs(b[4]), abs(b[5])) * 2
        if w > 4.65 or d > 4.65:
            problems.append("decor %s is %.2f x %.2f (max 4.65 x 4.65)" % (did, w, d))
        if b[2] < -0.01 or b[2] > 0.05:
            problems.append("decor %s does not stand on the ground (bottom %.2f)" % (did, b[2]))
        report.append("decor %-12s %.1f x %.1f x %.1f" % (did, w, d, b[3]))
    # garden pieces: off pads, slots, the gate path (flat walk-on stones excepted) and the fence's inner zone
    for lv in range(2, 6):
        for e in GARDEN[lv]:
            b = bbox(placed_points(e))
            flat = b[3] - TOP < 0.2
            beside = b[0] < -11.5 or b[1] > 11.5          # the front edge has a fence only beside the gate pillars
            reach = max(abs(b[0]), abs(b[1]), -b[4], b[5] if beside else -99)
            if reach > fence_in + 0.05 or b[5] > 24.45:
                problems.append("garden %d piece %s at (%.1f, %.1f) reaches the fence zone" % (lv, e[0], e[1], e[3]))
            for (px, pz) in PADS:
                dx = max(b[0] - px, 0, px - b[1])
                dz = max(b[4] - pz, 0, pz - b[5])
                if math.hypot(dx, dz) < POD_R + 0.15 and not (flat and math.hypot(dx, dz) > POD_R - 0.01):
                    problems.append("garden %d piece %s at (%.1f, %.1f) touches pad (%s, %s)" % (lv, e[0], e[1], e[3], px, pz))
            for i, r in enumerate(foot):
                if b[0] < r[1] and b[1] > r[0] and b[4] < r[3] and b[5] > r[2] and not flat:
                    problems.append("garden %d piece %s at (%.1f, %.1f) overlaps slot %d" % (lv, e[0], e[1], e[3], i + 1))
            if not flat and b[1] > GATE[0] and b[0] < GATE[1] and b[5] > 18.8 and e[0] != "rgarch":
                problems.append("garden %d piece %s blocks the gate path" % (lv, e[0]))
            if e[0] == "rgarch":
                pass
    # nothing floats: every part above the ground touches another part of its template (0.06 tolerance).
    # Allowed: today's rail sections (their posts are separate props) and podium trim bands (they rest on the podium).
    float_ok = {"rfence1_rail": None, "rpad2": {2}, "rpad3": {2, 3}, "rpad4": {2}}
    for name in sorted(TEMPLATES):
        boxes = [bbox(part_corners(p)) for p in TEMPLATES[name].parts]
        allow = float_ok.get(name, set())
        for i, b in enumerate(boxes):
            if b[2] <= 0.06 or allow is None or (i + 1) in allow:
                continue
            if not any(j != i and b[0] <= c[1] + 0.06 and b[1] >= c[0] - 0.06 and b[2] <= c[3] + 0.06 and b[3] >= c[2] - 0.06
                       and b[4] <= c[5] + 0.06 and b[5] >= c[4] - 0.06 for j, c in enumerate(boxes)):
                problems.append("template %s part %d floats (touches nothing)" % (name, i + 1))
    return problems, report


_YB = {}


def yard_bbox(e):
    key = str(e)
    if key not in _YB:
        name, x, y, z, yaw, s = e[:6]
        c, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        pts = []
        for p in dw.TEMPLATES[name].parts:
            for (px, py, pz) in part_corners(p, s):
                pts.append((x + px * c + pz * si, y + py, z - px * si + pz * c))
        _YB[key] = bbox(pts)
    return _YB[key]


# ---------------------------------------------------------------------------------------------------- output
def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"%s"' % v
    if isinstance(v, (int, float)):
        return fmt(v)
    if isinstance(v, dict):
        return "{ %s }" % ", ".join("%s = %s" % (k if re.match(r"^[A-Za-z_]\w*$", str(k)) else "[%s]" % lua(k), lua(x)) for k, x in v.items())
    return "{ %s }" % ", ".join(lua(x) for x in v)


def config_paints():
    """Config.Paints and the Pads podium looks, read from Config.luau for the preview."""
    cfg = open(os.path.join(ROOT, "src", "shared", "Config.luau")).read()
    paints = []
    for mt in re.finditer(r'\{ Id = "(\w+)", Name = "([^"]+)", Cost = \d+(.*?)\},?\n', cfg):
        d = {"Id": mt.group(1), "Name": mt.group(2)}
        rest = mt.group(3)
        for key in ("Main", "Trim"):
            mm = re.search(key + r" = rgb\((\d+), (\d+), (\d+)\)", rest)
            if mm:
                d[key] = [int(mm.group(i)) for i in (1, 2, 3)]
        mm = re.search(r'Material = "(\w+)"', rest)
        if mm:
            d["Material"] = mm.group(1)
        if "TrimNeon = true" in rest:
            d["TrimNeon"] = True
        if "Rainbow = true" in rest:
            d["Rainbow"] = True
        paints.append(d)
    pads = []
    for mt in re.finditer(r'Podium = \{ Color = rgb\((\d+), (\d+), (\d+)\), Material = "(\w+)" \}, Glow = rgb\((\d+), (\d+), (\d+)\)', cfg):
        pads.append({"Podium": [int(mt.group(i)) for i in (1, 2, 3)], "Material": mt.group(4), "Glow": [int(mt.group(i)) for i in (5, 6, 7)]})
    return paints, pads


def main_out():
    problems, report = check()
    for line in report:
        print(line)
    if problems:
        for p in problems:
            print("PROBLEM:", p)
        if "--force" not in sys.argv:
            raise SystemExit("design_ranch: %d problems (--force writes the files anyway, for previews)" % len(problems))

    used = set()
    for tier in (FENCE, BARN, GARDEN, PADS_T):
        for lst in tier.values():
            for e in lst:
                if "{fence}" in e[0]:
                    used |= {resolve(e[0], fence=f) for f in ("picket", "rail")}
                elif "{barn}" in e[0]:
                    used |= {resolve(e[0], barn=b) for b in ("gambrel", "cupola", "gable")}
                else:
                    used.add(e[0])
    used |= set(DECOR.values())
    for lst in DECOR_PARTS.values():
        used |= {e[0] for e in lst}
    missing = used - set(TEMPLATES)
    assert not missing, "unknown templates %s" % missing

    # shade factors of painted parts, keyed by part index; RanchStyle finds the part by its size + position, so
    # every shaded part needs a size + position no other part of its template has
    shade = {}
    for name in sorted(used):
        parts = TEMPLATES[name].parts
        keys = {}
        for i, p in enumerate(parts):
            key = tuple(round(v, 2) for v in p["s"] + p["p"])
            keys.setdefault(key, []).append(i)
        for i, p in enumerate(parts):
            if "k" in p and p.get("flags", 0) & (PAINT | PAINT2):
                key = tuple(round(v, 2) for v in p["s"] + p["p"])
                assert len(keys[key]) == 1, "%s part %d: shaded part shares size + position with another" % (name, i + 1)
                shade.setdefault(name, {})[i + 1] = round(p["k"], 3)

    styles_f = {v: ("rail" if dw.VARIANTS[v]["fence"] == "rail" else "picket") for v in dw.VARIANT_ORDER}
    styles_b = {v: dw.VARIANTS[v]["style"] for v in dw.VARIANT_ORDER}
    side = {v: (-1 if dw.VARIANTS[v]["side"] == "L" else 1) for v in dw.VARIANT_ORDER}

    lines = ["-- AUTO-GENERATED by tools/design_ranch.py. Do not edit by hand.",
             "-- Ranch upgrade look (docs/SPEC_v4.md section 3), built by RanchStyle.luau. Plot-local placements:",
             "-- { template, x, y, z, yawDeg, scale, attrs? }; lawn top y = 0.6, +Z = gate side, fence line at +-24.6.",
             "-- part: { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, flags, transparency }",
             "-- flags: 8 always collides, 4 never collides, 16 PAINT (main colour), 32 PAINT2 (trim colour)",
             "local D = {}", "", "D.Templates = {"]
    tdata = {}
    for name in sorted(used):
        m = TEMPLATES[name]
        tdata[name] = {"fx": m.fx, "parts": [dict(p) for p in m.parts]}
        lines.append("\t%s = { Fx = { %s }, Parts = {" % (name, ", ".join('"%s"' % f for f in m.fx)))
        for p in m.parts:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t{ "%s", %s, "%s", %d, %s },' % (p["t"], ", ".join(vals), p["m"], p.get("flags", 0), fmt(p["tr"])))
        lines.append("\t} },")
    lines += ["}", "",
              "-- Paint shade of painted parts: [template] = { [part index] = k } (k < 1 darker, k > 1 toward white)",
              "D.Shade = " + lua(shade), "",
              "-- Level 1 fence / barn: \"{fence}\" / \"{barn}\" in a template name is the farm's own style",
              "D.FenceStyle = " + lua(styles_f), "D.BarnStyle = " + lua(styles_b),
              "-- which side of the barn strip holds the barn: -1 = plot-local -X (the layout below), 1 = +X (mirrored)",
              "D.BarnSide = " + lua(side), ""]
    for key, tier in (("Fence", FENCE), ("Barn", BARN), ("Garden", GARDEN), ("Pads", PADS_T)):
        lines.append("D.%s = {" % key)
        for lv in range(1, 6):
            lines.append("\t[%d] = {" % lv)
            for e in tier[lv]:
                lines.append("\t\t%s," % lua(e))
            lines.append("\t},")
        lines.append("}")
    lines += ["", "-- lawn (plot.Base) look by Garden level", "D.Lawn = {"]
    for lv in range(1, 6):
        lines.append("\t[%d] = { Color = %s, Material = \"Grass\" }," % (lv, lua(LAWN[lv])))
    lines += ["}", "", "-- decoration slots in unlock order: { x, z, yawDeg } (items face their +Z, i.e. yaw 0 faces the gate)",
              "D.DecorSlots = {"]
    for s in SLOTS:
        lines.append("\t%s," % lua(list(s)))
    lines += ["}", "D.Decor = " + lua(DECOR),
              "-- extra placements per item, relative to the slot (moving bits: Spin models)", "D.DecorParts = {"]
    for did, lst in DECOR_PARTS.items():
        lines.append("\t%s = { %s }," % (did, ", ".join(lua(e) for e in lst)))
    lines += ["}",
              "-- statue item: pedestal top height (above the lawn), statue size limits, plaque part {x, y, z, sx, sy, sz}",
              "D.Statue = " + lua(STATUE), "", "return D", ""]
    with open(os.path.join(ROOT, "src", "server", "RanchData.luau"), "w") as f:
        f.write("\n".join(lines))

    paints, pads = config_paints()
    with open(os.path.join(ROOT, "tools", "preview", "ranch.json"), "w") as f:
        json.dump({"templates": tdata, "fence": FENCE, "barn": BARN, "garden": GARDEN, "pads": PADS_T, "lawn": LAWN,
                   "slots": SLOTS, "decor": DECOR, "decorParts": DECOR_PARTS, "statue": STATUE,
                   "fenceStyle": styles_f, "barnStyle": styles_b, "barnSide": side, "paints": paints, "padLevels": pads,
                   "cream": CREAM, "padXZ": PADS}, f)
    print("templates: %d, RanchData.luau and ranch.json written" % len(used))


if __name__ == "__main__":
    main_out()
