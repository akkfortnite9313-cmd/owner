#!/usr/bin/env python3
"""
Designs the Sky Auction island and the village balloon station (docs/SPEC_v4.md section 4) and writes:
  src/server/AuctionData.luau   (built by src/server/AuctionWorld.luau)
  tools/preview/auction.json    (same data for tools/preview/auction.js)

The island floats south of the ranch village, outside the invisible walls, so a kid carrying a brainrot home (or
standing at their gate looking at their pads) sees it hanging in the sky behind the barns. Island frame: origin O on
the walkable top (terrain Grass, top y = TOP), +Z = north (toward the village). From north to south:
  balloon pier (return balloon, arrival spot)  ->  welcome arch  ->  plaza (fountain, market stalls, consign desk)
  ->  open-air amphitheatre (curved seat tiers, red carpet, stage with the lot pedestal and the auctioneer's
  rostrum, the big board above the stage, spotlight towers, bunting)  ->  gardens behind the stage.
Underneath: a terrain cone (dirt, sandstone, lavender rock) with lumps, hanging rock spikes, roots and vines; a
waterfall pours off the north-west rim into a cloud; small floating islets and clouds all round. A white railing
and invisible walls follow one closed polygon round the whole walkable top (pier included).

Village station: a round deck with a tethered hot-air balloon by the square, at a spot picked from the real village
data (tools/design_world.py): off the lanes, the square, the spawn pad, the plot gates and every placed prop.

Data written (world coordinates):
  Terrain   {"cyl", cx, cy, cz, h, r, mat} | {"ball", cx, cy, cz, r, mat}  (FillCylinder / FillBall)
  Templates prop templates (WorldData part format; SOLID 8 / GHOST 4 flags); world templates reused through
            WorldBuilder.Templates are copied too, so the island builds even without them
  Place     {template, x, y, z, yawDeg, scale, attrs|false, group}   group: Island | Station | Sky
  Anchors   named functional parts (Spawn, HallZone, LotStage, AuctioneerSpot, Seat1..6, Board, ConsignDesk,
            the two balloon baskets, StationSpawn, light holders): {Key, Name, Parent, Shape, size, cframe, ...}
  Prompts   ProximityPrompts (TravelPrompt x2, ConsignPrompt) on anchors
  Walls     invisible walls along the rail polygon; Rail = the polygon itself
  Signs     text boards (SurfaceGui text on Front / Back)
  Billboards floating labels (BillboardGui on an invisible holder: the station's "SKY AUCTION" on its balloon)
  Lights, Beams, Emitters, Life   (<= 6 lights; Life markers go to map.Life)

Run:  python3 tools/design_auction.py     (prints the part budget, the station spot and the layout checks)
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_world as dw  # noqa: E402  (village layout + world templates; importing it writes nothing)
from design_creatures import fmt  # noqa: E402
from kit import Model  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLID, GHOST = 8, 4

# ---------------------------------------------------------------------------------------------------- placement
CX, CZ = 0.0, -535.0          # island centre (world x, z): straight behind the village, over the void south of it;
                              # its nearest piece (the pier) is still 350+ studs from (0, -100)
TOP = 152.0                   # walkable top (a terrain voxel boundary, so the grass top is exactly flat)
F = (0.0, -12.0)              # stage front centre (island-local x, z); the audience sits on +Z
PART_BUDGET = 2600
LIGHT_BUDGET = 6

# palette (bright cartoon, fancy auction house: cream, gold, red velvet, midnight blue)
CREAM, WHITE, GOLD, GOLD2 = "#fff3dc", "#ffffff", "#ffcc33", "#f2b134"
RED, RED_D, NAVY, NAVY_D = "#e0283f", "#b81d33", "#2b3178", "#1c2152"
WOOD, WOOD_D, WOOD_L = "#c98a4b", "#7d4d2b", "#e2b47a"
MARBLE, STONE, DARK = "#f3e9d6", "#e9dcc3", "#3a3846"
PINK, YELLOW, SKY, MINT, LILAC, ORANGE = "#ff6fae", "#ffd23f", "#5cc8ff", "#6fe0a8", "#b58cff", "#ff9a3d"


class M(Model):
    """Model with chainable flag helpers acting on the last n parts (like tools/design_ranch.py)."""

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

    def seg(self, *a, **kw):
        Model.seg(self, *a, **kw)
        return self

    def S(self, n=1):              # always collides
        for p in self.parts[-n:]:
            p["flags"] = SOLID
        return self

    def G(self, n=1):              # never collides
        for p in self.parts[-n:]:
            p["flags"] = GHOST
        return self


Rx, Ry, Rz, mm, euler = dw.mat_rx, dw.mat_ry, dw.mat_rz, dw.mat_mul, dw.euler_xyz
D2R = math.pi / 180


def mv(R, v):
    return tuple(sum(R[i][k] * v[k] for k in range(3)) for i in range(3))


def yaw_to(x, z, tx, tz):
    """Yaw (deg) that turns a prop's -Z (Roblox front / LookVector) toward (tx, tz)."""
    return math.degrees(math.atan2(-(tx - x), -(tz - z)))


def yaw_front_to(x, z, tx, tz):
    """Yaw (deg) that turns a prop's +Z toward (tx, tz)."""
    return math.degrees(math.atan2(tx - x, tz - z))


def rot_y(x, z, yaw):
    """Template-local (x, z) turned by yaw degrees like CFrame.Angles(0, yaw, 0)."""
    a = math.radians(yaw)
    return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)


def W(lx, ly, lz):
    """Island-local -> world."""
    return (CX + lx, TOP + ly, CZ + lz)


# ---------------------------------------------------------------------------------------------------- island shape
# walkable top = union of discs (island-local x, z, r): one big round top with four soft lobes
TOP_DISCS = [(0.0, -4.0, 54.0), (27.0, 23.0, 20.0), (-27.0, 22.0, 20.0), (29.0, -33.0, 20.0), (-28.0, -34.0, 21.0)]
PIER_ANG = 26.0                # compass angle of the pier (deg): the balloon stands off to the side of the stage
PIER_W = 4.2                   # pier neck half width          (pier frame: origin O, +Z along the pier)
PIER_Z0, PIER_Z1 = 43.0, 59.0  # neck from the plaza onto the round deck
DECK_C, DECK_R = (0.0, 64.5), 8.2   # round deck at the pier end (the return balloon stands on it)
DECK_TOP = 0.5                 # pier / deck top above TOP
RAIL_IN = 3.5                  # rail ring inset from the terrain edge (on fully filled voxels, not the smoothed rim)
RAIL_STEP = 7.6                # longest rail edge


def pier_to_island(px, pz):
    a = math.radians(PIER_ANG)
    return px * math.cos(a) + pz * math.sin(a), -px * math.sin(a) + pz * math.cos(a)


def island_to_pier(x, z):
    a = math.radians(-PIER_ANG)
    return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)


def rho(theta):
    """Edge of the walkable terrain top along the ray from O at compass angle theta (radians, 0 = +Z, pi/2 = +X)."""
    dx, dz = math.sin(theta), math.cos(theta)
    best = 0.0
    for cx, cz, r in TOP_DISCS:
        b = cx * dx + cz * dz
        c = cx * cx + cz * cz - r * r
        disc = b * b - c
        if disc >= 0:
            best = max(best, b + math.sqrt(disc))
    return best


def on_top(x, z, margin=0.0):
    return any(math.hypot(x - cx, z - cz) <= r - margin for cx, cz, r in TOP_DISCS)


def on_deck(x, z, margin=0.0):
    px, pz = island_to_pier(x, z)
    if abs(px) <= PIER_W - margin and PIER_Z0 + margin <= pz <= PIER_Z1 + 1.0:
        return True
    return math.hypot(px - DECK_C[0], pz - DECK_C[1]) <= DECK_R - margin


def floor_y(x, z):
    """Floor height above TOP at an island-local point (deck planks or the grass)."""
    return DECK_TOP if on_deck(x, z, 0.05) else 0.0


def rail_polygon():
    """Closed rail polygon (island-local; clockwise seen from above with +X right and +Z up): the inset terrain edge,
    with the pier neck and the round deck spliced in. Worked out in the pier frame, then turned back."""
    phi = math.radians(PIER_ANG)

    def rho_p(th):                                          # inset ring radius at a pier-frame compass angle
        return rho(th + phi) - RAIL_IN
    n = 44
    ring = []
    for k in range(n):
        th = k * math.tau / n - phi                         # ring vertices at fixed island angles
        r = rho_p(th)
        ring.append((r * math.sin(th), r * math.cos(th)))
    wx = PIER_W - 0.3                                       # neck rails just inside the plank edge
    dr = DECK_R - 0.3

    def ring_z(x):                                          # where the ring crosses px = x on the pier side
        lo, hi = (0.0, 0.6) if x > 0 else (-0.6, 0.0)
        for _ in range(60):
            th = (lo + hi) / 2
            if rho_p(th) * math.sin(th) < x:
                lo = th
            else:
                hi = th
        th = (lo + hi) / 2
        return rho_p(th) * math.cos(th)
    zre, zrw = ring_z(wx), ring_z(-wx)
    zj = DECK_C[1] - math.sqrt(dr * dr - wx * wx)          # neck meets the round deck
    keep = [p for p in ring if not (abs(p[0]) < wx + 0.01 and p[1] > 0)]
    key = lambda p: (math.atan2(p[0], p[1]) - 1e-9) % math.tau  # noqa: E731  clockwise from the pier
    keep.sort(key=key)
    poly = [(wx, zre)] + keep + [(-wx, zrw)]
    poly = [poly[0]] + [p for p in poly[1:-1] if math.hypot(p[0] - poly[0][0], p[1] - poly[0][1]) > 2.0
                        and math.hypot(p[0] - poly[-1][0], p[1] - poly[-1][1]) > 2.0] + [poly[-1]]
    # pier: west neck rail out, round the deck's far side, east neck rail back
    poly.append((-wx, zj))
    a0 = math.atan2(-wx, zj - DECK_C[1])
    a1 = math.atan2(wx, zj - DECK_C[1])
    steps = 9
    for k in range(1, steps):
        a = a0 + (a1 - a0) * k / steps
        poly.append((DECK_C[0] + dr * math.sin(a), DECK_C[1] + dr * math.cos(a)))
    poly.append((wx, zj))
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, math.ceil(L / RAIL_STEP))
        for j in range(k):
            out.append(pier_to_island(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k))
    return out


def poly_area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


def in_poly(x, z, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi:
            inside = not inside
        j = i
    return inside


def seg_hit(a, b, c, d):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cr(a, b, c), cr(a, b, d), cr(c, d, a), cr(c, d, b)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def poly_dist(x, z, poly):
    best = 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / L2)) if L2 else 0.0
        best = min(best, math.hypot(x - a[0] - dx * t, z - a[1] - dz * t))
    return best


RAIL = rail_polygon()

# ---------------------------------------------------------------------------------------------------- hall geometry
TIERS = 4
TIER_R0, TIER_D = 10.0, 4.0            # first tier inner radius (from F), tier depth
TIER_H0, TIER_DH = 0.6, 0.9            # tread height of tier 0, rise per tier
TIER_SPAN = 66.0                       # degrees either side of +Z
AISLE_C = 2.2                          # central aisle half width (studs)
AISLE_S, AISLE_SW = 42.0, 1.6          # side aisles: compass angle, half width
BENCH_OFF, BENCH_H, BENCH_D = 2.2, 1.0, 1.5
STAGE_W, STAGE_D, STAGE_H = 34.0, 14.0, 2.4
APRON_R = 7.0
PED_Z = -6.0                           # pedestal centre (from F)
PED_TOP = 2.55                         # pedestal disc top above the stage floor
CUSHION = (4.2, 0.5, 4.2)
SPOT_X = -12.5                         # auctioneer rostrum (from F); 8.8+ studs clear of the widest spinning Mega lot
SPOT_Z = -6.5
BOARD_C = (0.0, 19.6, -13.0)           # board centre (from F, y above the ground)
BOARD_SIZE = (24.0, 10.0, 0.5)
BOARD_TILT = -10.0                     # top leans toward the audience
NPC_SEATS = [(0, 18.0), (0, -18.0), (0, 57.5), (0, -57.5), (1, 30.0), (1, -30.0)]   # (tier, compass deg)


def tier_top(i):
    return TIER_H0 + TIER_DH * i


def bench_r(i):
    return TIER_R0 + TIER_D * i + BENCH_OFF


def hall_pt(r, deg):
    """Point at radius r, compass angle deg around F (island-local x, z)."""
    a = math.radians(deg)
    return F[0] + r * math.sin(a), F[1] + r * math.cos(a)


def bench_intervals(i):
    """Compass-angle intervals (deg) of tier i where benches stand (aisles cut out)."""
    r = bench_r(i)
    ca = math.degrees(AISLE_C / r)
    sa = math.degrees(AISLE_SW / r)
    cuts = sorted([(-ca, ca), (AISLE_S - sa, AISLE_S + sa), (-AISLE_S - sa, -AISLE_S + sa)])
    out, lo = [], -TIER_SPAN
    for a, b in cuts:
        out.append((lo, a))
        lo = b
    out.append((lo, TIER_SPAN))
    return [(a, b) for a, b in out if b - a > 0.5]


# ---------------------------------------------------------------------------------------------------- templates
T = {}


def t_stage():
    """Stage platform with a round apron, red skirts with gold bands, front steps, red carpet, footlights (origin F)."""
    m = M()
    m.B((STAGE_W, STAGE_H, STAGE_D), (0, STAGE_H / 2, -STAGE_D / 2), WOOD, m="WoodPlanks").S()
    m.C(STAGE_H, APRON_R * 2, (0, STAGE_H / 2, 0), WOOD, axis="y", m="WoodPlanks").S()
    m.B((STAGE_W, 2.0, 0.3), (0, 1.0, 0.16), RED, m="Fabric")
    for sd in (-1, 1):
        m.B((0.3, 2.0, STAGE_D), (sd * (STAGE_W / 2 + 0.15), 1.0, -STAGE_D / 2), RED, m="Fabric")
    m.C(2.0, APRON_R * 2 + 0.3, (0, 1.0, 0), RED, axis="y", m="Fabric")
    m.C(0.32, APRON_R * 2 + 0.5, (0, 2.06, 0), GOLD, axis="y", m="Metal")
    m.B((STAGE_W + 0.2, 0.32, 0.5), (0, 2.06, 0.12), GOLD, m="Metal")
    for sd in (-1, 1):
        m.B((0.5, 0.32, STAGE_D), (sd * (STAGE_W / 2 + 0.2), 2.06, -STAGE_D / 2), GOLD, m="Metal")
    # gold tassel balls along the apron skirt
    for k in range(9):
        a = math.radians(-80 + k * 20)
        m.E(0.42, (math.sin(a) * (APRON_R + 0.2), 1.75, math.cos(a) * (APRON_R + 0.2)), GOLD, m="Metal")
    # steps up the front of the apron (red carpet on top)
    m.B((5.2, 1.6, 1.6), (0, 0.8, 7.4), WOOD, m="WoodPlanks").S()
    m.B((5.2, 0.8, 1.4), (0, 0.4, 8.9), WOOD, m="WoodPlanks").S()
    m.B((3.2, 0.06, 14.2), (0, STAGE_H + 0.03, -0.1), RED, m="Fabric")
    m.B((3.2, 0.06, 1.6), (0, 1.63, 7.4), RED, m="Fabric")
    m.B((3.2, 0.06, 1.4), (0, 0.83, 8.9), RED, m="Fabric")
    for sd in (-1, 1):
        m.B((0.18, 0.08, 14.2), (sd * 1.7, STAGE_H + 0.04, -0.1), GOLD, m="Metal")
    # carpet circle round the pedestal
    m.C(0.07, 8.4, (0, STAGE_H + 0.035, PED_Z), RED, axis="y", m="Fabric")
    m.C(0.05, 8.9, (0, STAGE_H + 0.025, PED_Z), GOLD, axis="y", m="Metal")
    # footlights: little glowing shells round the apron rim
    for k in range(6):
        a = math.radians(-62 + k * 24.8)
        if abs(math.degrees(a)) < 15:
            continue
        x, z = math.sin(a) * (APRON_R - 0.55), math.cos(a) * (APRON_R - 0.55)
        m.E((0.8, 0.5, 0.5), (x, STAGE_H + 0.2, z), "#fff1b8", (0, math.degrees(a), 0), m="Neon")
    for x in (-15.5, -11.0, 11.0, 15.5):
        m.E((0.8, 0.5, 0.5), (x, STAGE_H + 0.2, -0.4), "#fff1b8", m="Neon")
    return m


def board_frame():
    """Board rotation matrix and centre (template-local, origin F)."""
    R = mm(Ry(math.pi), Rx(math.radians(BOARD_TILT)))
    return R, BOARD_C


def t_backdrop():
    """Proscenium: midnight-blue back drop with gold stars, red curtains and valance, marble pillars, top beam,
    the board's gold frame with marquee bulbs, title crest (origin F)."""
    m = M()
    bz = -STAGE_D - 0.3
    m.B((STAGE_W + 0.4, 14.6, 0.6), (0, 7.3, bz), NAVY, m="Fabric").S()
    rnd = random.Random(77)
    for k in range(16):
        x, y = rnd.uniform(-15.5, 15.5), rnd.uniform(5.5, 13.4)
        if abs(x) < 4.5 and y < 9.5:
            continue
        m.C(0.1, rnd.uniform(0.35, 0.7), (x, y, bz + 0.33), "#ffe27a", axis="z", m="Neon")
    for x, y, s in ((-9.5, 11.2, 1.5), (9.5, 11.2, 1.5), (-5.0, 13.0, 1.0), (5.0, 13.0, 1.0), (0, 12.2, 1.2)):
        m.B((s, s, 0.12), (x, y, bz + 0.36), GOLD, (0, 0, 45), m="Metal")
        m.B((s * 0.5, s * 1.5, 0.1), (x, y, bz + 0.4), GOLD, m="Metal")
    # side curtains: rounded pleats, gathered by a gold tie-back
    for sd in (-1, 1):
        for k in range(4):
            x = sd * (13.6 + 1.05 * k)
            m.C(10.6, 1.45, (x, STAGE_H + 5.3, -13.25 + 0.15 * (k % 2)), RED if k % 2 == 0 else RED_D, axis="y", m="Fabric")
        m.C(4.6, 0.35, (sd * 15.2, 7.2, -12.3), GOLD, axis="x", m="Metal")
        m.E(0.7, (sd * 13.1, 7.2, -12.3), GOLD, m="Metal")
    # valance with swags and a gold top trim
    m.B((STAGE_W + 2, 1.3, 1.0), (0, 13.8, -12.9), RED, m="Fabric")
    for k in range(7):
        x = -15.0 + k * 5.0
        m.E((5.4, 2.0, 1.0), (x, 13.1, -12.55), RED_D if k % 2 else RED, m="Fabric")
        m.E(0.45, (x, 12.15, -12.2), GOLD, m="Metal")
    m.B((STAGE_W + 2.2, 0.35, 1.2), (0, 14.55, -12.9), GOLD, m="Metal")
    # pillars on the ground either side of the stage
    for sd in (-1, 1):
        x = sd * 18.9
        m.B((3.2, 1.0, 3.2), (x, 0.5, -13.6), MARBLE, m="Marble").S()
        m.C(22.6, 2.4, (x, 12.3, -13.6), MARBLE, axis="y", m="Marble").S()
        for y in (1.8, 22.6):
            m.C(0.45, 2.75, (x, y, -13.6), GOLD, axis="y", m="Metal")
        m.B((3.4, 1.2, 3.4), (x, 24.2, -13.6), GOLD, m="Metal").S()
        m.E(1.5, (x, 28.0, -13.6), GOLD, m="Metal")
        m.C(0.8, 0.9, (x, 27.4, -13.6), GOLD, axis="y", m="Metal")
    # top beam and the arched crest above it (the title sign is a text anchor in front of it)
    m.B((41.0, 2.2, 2.6), (0, 26.0, -13.6), MARBLE, m="Marble").S()
    m.B((41.2, 0.35, 2.8), (0, 24.95, -13.6), GOLD, m="Metal")
    m.B((41.2, 0.35, 2.8), (0, 27.05, -13.6), GOLD, m="Metal")
    m.C(0.7, 15.0, (0, 27.1, -13.9), CREAM, axis="z", m="Marble")
    m.C(0.5, 15.8, (0, 27.1, -14.0), GOLD, axis="z", m="Metal")
    # board: gold frame, marquee bulbs, cream backing, struts back to the drop
    R, c = board_frame()

    def at(lx, ly, lz):
        v = mv(R, (lx, ly, lz))
        return (c[0] + v[0], c[1] + v[1], c[2] + v[2])
    rot = euler(R)
    bw, bh = BOARD_SIZE[0], BOARD_SIZE[1]
    m.B((bw + 2.4, bh + 2.4, 0.5), at(0, 0, 0.55), CREAM, rot, m="SmoothPlastic")
    for sy in (-1, 1):
        m.B((bw + 1.6, 0.8, 0.9), at(0, sy * (bh / 2 + 0.4), 0), GOLD, rot, m="Metal")
    for sx in (-1, 1):
        m.B((0.8, bh + 1.6, 0.9), at(sx * (bw / 2 + 0.4), 0, 0), GOLD, rot, m="Metal")
    nx, ny = 11, 4
    for k in range(nx):
        x = -bw / 2 + (k + 0.5) * bw / nx
        for sy in (-1, 1):
            m.E(0.5, at(x, sy * (bh / 2 + 0.4), -0.5), "#fff0a0", m="Neon")
    for k in range(ny):
        y = -bh / 2 + (k + 0.5) * bh / ny
        for sx in (-1, 1):
            m.E(0.5, at(sx * (bw / 2 + 0.4), y, -0.5), "#fff0a0", m="Neon")
    for sx in (-1, 1):
        m.seg(at(sx * 8, 3, 0.8), (sx * 8, 21.5, -14.2), 0.35, GOLD2, m="Metal")
    # gavel emblem on the crest
    m.C(4.2, 0.45, (0, 31.6, -13.2), WOOD_D, r=(0, 0, 50), m="Wood")
    m.C(2.6, 1.3, (-1.35, 33.25, -13.2), GOLD, r=(0, 0, -40), m="Metal")
    return m


def t_crest():
    """Golden star spinning on top of the proscenium (Spin about Y, pivot at its centre)."""
    m = M()
    m.B((2.6, 2.6, 0.5), (0, 0, 0), GOLD, (0, 0, 45), m="Metal").G()
    m.B((2.6, 2.6, 0.5), (0, 0, 0), GOLD, m="Metal").G()
    m.E((1.2, 1.2, 0.9), (0, 0, 0), "#ffe27a", m="Neon").G()
    return m


def t_pedestal():
    """Lot pedestal: marble column with gold bands and a gold top disc (origin: stage floor under its centre).
    The red velvet cushion on top is the LotStage anchor."""
    m = M()
    m.C(0.5, 6.4, (0, 0.25, 0), MARBLE, axis="y", m="Marble").S()
    m.C(0.3, 6.6, (0, 0.45, 0), GOLD, axis="y", m="Metal")
    m.C(1.5, 4.4, (0, 1.35, 0), MARBLE, axis="y", m="Marble").S()
    m.C(0.25, 4.7, (0, 0.85, 0), GOLD, axis="y", m="Metal")
    m.C(0.25, 4.7, (0, 1.85, 0), GOLD, axis="y", m="Metal")
    m.C(0.45, 6.8, (0, PED_TOP - 0.225, 0), GOLD, axis="y", m="Metal").S()
    for k in range(4):
        a = math.radians(45 + 90 * k)
        m.E(0.4, (math.sin(a) * 2.95, PED_TOP + 0.05, math.cos(a) * 2.95), GOLD, m="Metal")
    return m


def t_lectern():
    """Auctioneer's lectern facing the audience (+Z); origin at its base on the stage."""
    m = M()
    m.B((3.0, 3.1, 1.5), (0, 1.55, 0), WOOD_D, m="Wood").S()
    m.B((2.4, 2.2, 0.12), (0, 1.6, 0.8), RED, m="Fabric")
    m.C(0.15, 1.3, (0, 1.75, 0.88), GOLD, axis="z", m="Metal")
    m.B((0.9, 0.12, 0.1), (0, 1.75, 0.97), WOOD_D, m="Wood")
    m.B((3.4, 0.3, 1.9), (0, 3.2, -0.05), GOLD, m="Metal").S()
    m.W((3.2, 0.45, 1.6), (0, 3.57, -0.05), WOOD_D, (0, 180, 0), m="Wood")
    m.B((3.3, 0.3, 1.8), (0, 0.15, 0), GOLD, m="Metal")
    return m


def t_rostrum_trim():
    """Gold trim round the auctioneer's rostrum (the rostrum box is the AuctioneerSpot anchor)."""
    m = M()
    m.B((4.7, 0.25, 4.7), (0, 0.2, 0), GOLD, m="Metal")
    m.B((4.2, 0.06, 4.2), (0, 0.53, 0), RED, m="Fabric")
    return m


def t_tiers():
    """Curved seat tiers round F: cream terraces, red velvet benches, carpeted aisles (origin F)."""
    m = M()
    for i in range(TIERS):
        r0, r1 = TIER_R0 + TIER_D * i, TIER_R0 + TIER_D * (i + 1)
        h = tier_top(i)
        n = math.ceil(2 * TIER_SPAN * D2R * r1 / 4.2)
        dth = 2 * TIER_SPAN / n
        for j in range(n):
            th = -TIER_SPAN + (j + 0.5) * dth
            half = math.radians(dth / 2)
            inner = r0 * math.cos(half)
            w = 2 * r1 * math.sin(half) + 0.05
            dep = r1 - inner
            rm = (r1 + inner) / 2
            x, z = hall_pt(rm, th)
            hh = h + (0.02 if j % 2 else 0.0)
            m.B((w, hh, dep), (x - F[0], hh / 2, z - F[1]), "#f8ecd4" if i % 2 == 0 else "#ecd6ac", (0, th, 0), m="SmoothPlastic").S()
        # benches between the aisles
        rb = bench_r(i)
        for a, b in bench_intervals(i):
            k = max(1, math.ceil((b - a) * D2R * rb / 3.6))
            for j in range(k):
                th0, th1 = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
                th = (th0 + th1) / 2
                w = 2 * rb * math.sin(math.radians((th1 - th0) / 2))
                x, z = hall_pt(rb, th)
                m.B((w + 0.04, BENCH_H - 0.25, BENCH_D - 0.3), (x - F[0], h + (BENCH_H - 0.25) / 2, z - F[1]), CREAM, (0, th, 0), m="SmoothPlastic").S()
                m.B((w + 0.06, 0.32, BENCH_D), (x - F[0], h + BENCH_H - 0.16, z - F[1]), RED, (0, th, 0), m="Fabric").S()
        # aisle carpets on the tread
        for ang, wid, col in ((0.0, AISLE_C * 2 - 1.0, RED), (AISLE_S, AISLE_SW * 2 - 0.6, "#c9b28a"), (-AISLE_S, AISLE_SW * 2 - 0.6, "#c9b28a")):
            x, z = hall_pt((r0 + r1) / 2, ang)
            m.B((wid, 0.06, TIER_D), (x - F[0], h + 0.03 + (0.02 if i % 2 else 0), z - F[1]), col, (0, ang, 0), m="Fabric")
    # carpet from the stage steps to the first tier and from the last tier out to the plaza path
    m.B((AISLE_C * 2 - 1.0, 0.06, 0.8), (0, 0.03, 9.8), RED, m="Fabric")
    m.B((AISLE_C * 2 - 1.0, 0.06, 3.0), (0, 0.03, TIER_R0 + TIER_D * TIERS + 1.4), RED, m="Fabric")
    # gold rope posts at the carpet's plaza end
    for sd in (-1, 1):
        x, z = sd * 2.3, TIER_R0 + TIER_D * TIERS + 2.6
        m.C(1.6, 0.35, (x, 0.8, z), GOLD, axis="y", m="Metal").S()
        m.E(0.55, (x, 1.75, z), GOLD, m="Metal")
    return m


def t_spot(pitch):
    """Spotlight tower; the lamp aims along local -Z, tilted `pitch` degrees down (origin at the base)."""
    m = M()
    m.B((2.4, 0.4, 2.4), (0, 0.2, 0), DARK, m="Metal").S()
    m.C(12.0, 0.75, (0, 6.2, 0), "#4a4858", axis="y", m="Metal").S()
    for y in (3.0, 6.5, 10.0):
        m.C(0.25, 1.0, (0, y, 0), GOLD, axis="y", m="Metal")
    m.B((2.8, 0.3, 0.45), (0, 12.3, 0), DARK, m="Metal")
    for sd in (-1, 1):
        m.B((0.3, 1.7, 0.45), (sd * 1.3, 13.05, 0), DARK, m="Metal")
    R = mm(Rx(math.radians(-pitch)), Ry(math.pi / 2))
    a = mv(R, (1, 0, 0))
    hc = (0, 13.4, 0)
    rot = euler(R)
    m.C(2.8, 1.9, hc, "#2e2c38", r=rot, m="Metal")
    m.C(0.2, 2.15, (hc[0] + a[0] * 1.35, hc[1] + a[1] * 1.35, hc[2] + a[2] * 1.35), GOLD, r=rot, m="Metal")
    m.C(0.12, 1.75, (hc[0] + a[0] * 1.48, hc[1] + a[1] * 1.48, hc[2] + a[2] * 1.48), "#fff6d8", r=rot, m="Neon")
    m.C(0.5, 1.4, (hc[0] - a[0] * 1.55, hc[1] - a[1] * 1.55, hc[2] - a[2] * 1.55), "#22202a", r=rot, m="Metal")
    return m, (hc[0] + a[0] * 1.6, hc[1] + a[1] * 1.6, hc[2] + a[2] * 1.6)


FLAG_COLS = ["#ff4d6d", "#ffd23f", "#3fa7ff", "#5ee07a", "#c77dff", "#ff8a3d"]


def bunting(m, p0, p1, sag, seed=0, gap=1.55, size=0.95):
    """A string of pennants from p0 to p1 (template-local), hanging `sag` studs in the middle."""
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - sag, (p0[2] + p1[2]) / 2)
    k = 0
    for a, b in ((p0, mid), (mid, p1)):
        m.seg(a, b, 0.09, CREAM).G()
        L = math.dist(a, b)
        n = max(1, int(L / gap))
        heading = math.atan2(b[0] - a[0], b[2] - a[2])
        for j in range(n):
            t = (j + 0.5) / n
            fx, fy, fz = (a[q] + (b[q] - a[q]) * t for q in range(3))
            R = mm(Ry(heading), Rx(math.radians(45)))
            m.W((0.06, size, size), (fx, fy - 0.05, fz), FLAG_COLS[(seed + k) % len(FLAG_COLS)], euler(R), m="Fabric").G()
            k += 1


def t_balloon(cols):
    """Hot-air balloon resting on its basket (origin: basket bottom centre). The wicker basket box itself is an
    anchor (it carries the TravelPrompt); this is everything else. Sway model (pivot at the basket bottom)."""
    m = M()
    wick, wick_d = "#c8964f", "#8f6233"
    m.B((4.8, 0.45, 4.8), (0, 3.1, 0), wick_d, m="Wood")
    m.B((4.5, 0.3, 4.5), (0, 1.1, 0), wick_d, m="Wood")
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.C(4.0, 0.22, (sx * 1.95, 5.3, sz * 1.95), WOOD_D, axis="y", m="Wood").G()
    m.C(0.3, 3.8, (0, 7.35, 0), "#6c6a78", axis="y", m="Metal").G()
    m.C(1.1, 1.1, (0, 7.8, 0), "#9a98a8", axis="y", m="Metal").G()
    m.E((0.95, 1.7, 0.95), (0, 8.9, 0), "#ffb43a", m="Neon").G()
    m.C(2.0, 4.8, (0, 9.1, 0), cols[0], axis="y", m="Fabric").G()
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.seg((sx * 1.9, 7.4, sz * 1.9), (sx * 1.75, 8.2, sz * 1.75), 0.12, "#5a4632").G()
    # envelope: a big top sphere over a narrower lower lobe (teardrop), six coloured gores over white, gold band
    m.E((13.0, 12.6, 13.0), (0, 18.2, 0), WHITE, m="SmoothPlastic").G()
    m.E((8.6, 8.4, 8.6), (0, 12.9, 0), WHITE, m="SmoothPlastic").G()
    for k in range(3):
        m.E((13.2, 12.8, 4.4), (0, 18.2, 0), cols[k], (0, 60 * k, 0), m="SmoothPlastic").G()
        m.E((8.8, 8.6, 3.2), (0, 12.9, 0), cols[k], (0, 60 * k, 0), m="SmoothPlastic").G()
    m.E((13.35, 0.9, 13.35), (0, 18.2, 0), GOLD, m="SmoothPlastic").G()
    m.E((5.2, 1.7, 5.2), (0, 24.15, 0), cols[0], m="SmoothPlastic").G()
    m.C(2.2, 0.16, (0, 25.9, 0), WOOD_D, axis="y", m="Wood").G()
    m.W((0.08, 1.0, 1.6), (0, 26.4, 0.8), cols[1], m="Fabric").G()
    for k, (x, z) in enumerate(((2.45, 0.9), (2.45, -1.0), (-2.45, 0.3))):
        m.E((0.55, 0.9, 0.8), (x, 2.0, z), "#e8d8b0", m="Fabric").G()
    return m


def mooring(m, cx, cz, y0, r, n=4, a0=45.0, frame=1.9, fy=7.4):
    """Mooring posts round a balloon (template-local centre cx, cz; floor y0) with tethers to its burner frame."""
    for k in range(n):
        a = math.radians(a0 + k * 360 / n)
        x, z = cx + r * math.sin(a), cz + r * math.cos(a)
        m.C(2.8, 0.6, (x, y0 + 1.4, z), WOOD_D, axis="y", m="Wood").S()
        m.E(0.8, (x, y0 + 2.95, z), GOLD, m="Metal")
        fx, fz = cx + math.copysign(frame, x - cx), cz + math.copysign(frame, z - cz)
        m.seg((x, y0 + 2.7, z), (fx, y0 + fy, fz), 0.12, "#e8dcc0").G()


STATION_SIGN = (-5.4, 3.6)      # sign post on the deck's front-left (station frame, +Z toward the square)


def t_station():
    """Village balloon deck (origin: deck centre on the ground; +Z faces the square)."""
    m = M()
    m.C(0.45, 12.4, (0, 0.225, 0), STONE, axis="y", m="Concrete").S()
    m.C(0.8, 11.4, (0, 0.4, 0), WOOD, axis="y", m="WoodPlanks").S()
    m.C(0.2, 11.7, (0, 0.62, 0), GOLD, axis="y", m="Metal")
    m.B((3.8, 0.4, 1.5), (0, 0.2, 6.35), STONE, m="Concrete").S()
    mooring(m, 0, 0, 0.8, 4.85)
    # bunting between the two back posts (seen behind the basket from the square)
    a, b = math.radians(135), math.radians(225)
    bunting(m, (4.85 * math.sin(a), 3.5, 4.85 * math.cos(a)), (4.85 * math.sin(b), 3.5, 4.85 * math.cos(b)), 0.6, seed=2, gap=1.3, size=0.8)
    # sign post (the boards are text anchors), with a little balloon on top
    sx, sz = STATION_SIGN
    m.C(5.6, 0.5, (sx, 2.8, sz), WOOD_D, axis="y", m="Wood").S()
    m.E((1.3, 1.5, 1.3), (sx, 6.45, sz), PINK, m="SmoothPlastic")
    m.B((0.5, 0.45, 0.5), (sx, 5.75, sz), "#c8964f", m="Wood")
    return m


def t_pier():
    """Island pier: plank neck, round deck, under-struts, mooring posts with tethers, welcome arch (origin O)."""
    m = M()
    zc = (PIER_Z0 + PIER_Z1) / 2
    m.B((PIER_W * 2, 0.7, PIER_Z1 - PIER_Z0), (0, DECK_TOP - 0.35, zc), WOOD, m="WoodPlanks").S()
    m.C(0.7, DECK_R * 2, (0, DECK_TOP - 0.35, DECK_C[1]), WOOD, axis="y", m="WoodPlanks").S()
    for sd in (-1, 1):
        m.B((0.6, 0.9, PIER_Z1 - PIER_Z0), (sd * PIER_W, DECK_TOP - 0.55, zc), WOOD_D, m="Wood")
    m.C(0.5, DECK_R * 2 + 0.4, (0, DECK_TOP - 0.75, DECK_C[1]), WOOD_D, axis="y", m="Wood")
    m.C(0.12, 6.0, (0, DECK_TOP + 0.02, DECK_C[1]), GOLD, axis="y", m="Metal")
    m.C(0.1, 5.4, (0, DECK_TOP + 0.04, DECK_C[1]), "#f6e2b6", axis="y", m="SmoothPlastic")
    # struts back to the cliff under the rim
    for sd in (-1, 1):
        m.seg((sd * 3.4, -0.4, 66.0), (sd * 2.6, -15.0, 46.0), 0.7, WOOD_D, m="Wood")
        m.seg((sd * 3.6, -0.4, 56.0), (sd * 3.0, -9.0, 46.5), 0.6, WOOD_D, m="Wood")
        m.C(5.0, 0.6, (sd * 6.0, -2.4, 64.5), WOOD_D, axis="y", m="Wood")
        m.E(0.9, (sd * 6.0, -5.2, 64.5), "#ffd98a", m="Neon")
    mooring(m, DECK_C[0], DECK_C[1], DECK_TOP, 4.7)
    # welcome arch over the neck (sign board = text anchor)
    for sd in (-1, 1):
        x = sd * 4.6
        m.B((1.4, 0.8, 1.4), (x, 0.4, 46.0), STONE, m="Concrete").S()
        m.C(9.2, 0.9, (x, 4.6 + 0.4, 46.0), CREAM, axis="y", m="Marble").S()
        m.E(1.1, (x, 9.8, 46.0), GOLD, m="Metal")
        # balloon bunches on the posts
        for k, (dx, dy, col) in enumerate(((-0.6, 11.6, PINK), (0.55, 11.9, SKY), (0.0, 12.7, YELLOW))):
            m.E((1.15, 1.35, 1.15), (x + dx, dy, 46.0 + (0.3 if k == 1 else -0.2)), col, m="SmoothPlastic").G()
            m.seg((x + dx * 0.5, 10.2, 46.0), (x + dx, dy - 0.65, 46.0), 0.06, WHITE).G()
    m.B((10.6, 0.7, 0.8), (0, 8.9, 46.0), GOLD, m="Metal").G()
    return m


def rail_edges():
    """[(a, b, floor_y)] rail edges (island-local)."""
    out = []
    n = len(RAIL)
    for i in range(n):
        a, b = RAIL[i], RAIL[(i + 1) % n]
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        out.append((a, b, DECK_TOP if (on_deck(mx, mz, 0.05) and not on_top(mx, mz, 1.0)) else 0.0))
    return out


def t_rail():
    """White balustrade with gold-capped posts along the rail polygon (origin O)."""
    m = M()
    for a, b, fy in rail_edges():
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        yaw = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        m.B((L + 0.25, 0.55, 0.75), (mx, fy + 0.27, mz), STONE, (0, yaw, 0), m="Concrete").S()
        m.B((L + 0.15, 0.32, 0.42), (mx, fy + 3.05, mz), WHITE, (0, yaw, 0), m="SmoothPlastic").S()
        m.B((L, 0.22, 0.26), (mx, fy + 1.75, mz), WHITE, (0, yaw, 0), m="SmoothPlastic").S()
        afy = fy
        m.B((0.7, 3.5, 0.7), (a[0], afy + 1.75, a[1]), WHITE, (0, yaw, 0), m="SmoothPlastic").S()
        m.E(0.62, (a[0], afy + 3.65, a[1]), GOLD, m="Metal")
    return m


def t_roots():
    """Roots and flowering vines dangling from the rim (origin O)."""
    m = M()
    rnd = random.Random(31)
    for k in range(20):
        th = (k + rnd.uniform(-0.3, 0.3)) * math.tau / 20
        if abs(math.atan2(math.sin(th - math.radians(PIER_ANG)), math.cos(th - math.radians(PIER_ANG)))) < 0.22:   # not under the pier
            continue
        r = rho(th) - 0.6
        sx, sz = math.sin(th), math.cos(th)
        L1, L2 = rnd.uniform(4, 7), rnd.uniform(3, 6)
        p0 = (r * sx, -2.2, r * sz)
        p1 = ((r + 0.8) * sx, -2.2 - L1, (r + 0.8) * sz)
        p2 = ((r + 0.2) * sx + rnd.uniform(-1, 1), -2.2 - L1 - L2, (r + 0.2) * sz + rnd.uniform(-1, 1))
        d = rnd.uniform(0.55, 0.85)
        m.seg(p0, p1, d, "#6b4423", m="Wood").G()
        m.seg(p1, p2, d * 0.7, "#7a5030", m="Wood").G()
        if k % 2 == 0:
            q0 = ((r + 0.3) * sx + 1.2 * sz, -1.6, (r + 0.3) * sz - 1.2 * sx)
            q1 = ((r + 1.0) * sx + 1.4 * sz, -1.6 - rnd.uniform(6, 9), (r + 1.0) * sz - 1.4 * sx)
            m.seg(q0, q1, 0.25, "#4fae3f").G()
            for t in (0.3, 0.65, 1.0):
                px, py, pz = (q0[i] + (q1[i] - q0[i]) * t for i in range(3))
                m.E((0.9, 0.6, 0.9), (px, py, pz), "#5cbc48", m="Grass").G()
            m.E(0.45, (q1[0], q1[1] - 0.2, q1[2]), [PINK, YELLOW, LILAC][k % 3]).G()
    return m


def t_stall(v):
    """Market stall with a striped awning; customers stand on local +Z (origin at the counter front centre)."""
    m = M()
    col, goods = [(PINK, "balloons"), (YELLOW, "lemonade"), (MINT, "icecream"), (SKY, "toys")][v]
    m.B((6.0, 2.4, 1.8), (0, 1.2, -0.9), WOOD, m="WoodPlanks").S()
    m.B((6.4, 0.3, 2.2), (0, 2.55, -0.9), CREAM, m="SmoothPlastic").S()
    m.B((5.6, 1.6, 0.12), (0, 1.25, 0.02), col, m="SmoothPlastic")
    m.B((6.0, 2.6, 0.3), (0, 3.9, -3.6), WOOD_L, m="WoodPlanks").S()
    m.B((6.0, 2.6, 0.3), (0, 1.3, -3.6), WOOD_L, m="WoodPlanks").S()
    for sx in (-1, 1):
        for z in (-3.5, -0.1):
            m.C(6.4 if z < -1 else 5.6, 0.35, (sx * 2.9, (6.4 if z < -1 else 5.6) / 2, z), WHITE, axis="y", m="Wood").S()
    # awning stripes sloping down to the front, scalloped valance
    tilt = 17
    for k in range(6):
        x = -2.75 + k * 1.1
        m.B((1.12, 0.18, 4.6), (x, 6.0, -1.4), col if k % 2 == 0 else WHITE, (tilt, 0, 0), m="Fabric").G()
    for k in range(6):
        x = -2.75 + k * 1.1
        m.E((1.1, 0.8, 0.25), (x, 5.05, 0.85), WHITE if k % 2 == 0 else col, m="Fabric").G()
    rnd = random.Random(900 + v)
    if goods == "balloons":
        for k, c in enumerate([PINK, YELLOW, SKY, MINT, LILAC]):
            x = -2.0 + k * 1.0
            m.seg((x * 0.3, 2.75, -1.0), (x, 4.3 + (k % 2) * 0.5, -1.2), 0.05, WHITE).G()
            m.E((0.85, 1.0, 0.85), (x, 4.75 + (k % 2) * 0.5, -1.2), c).G()
    elif goods == "lemonade":
        m.C(1.6, 1.2, (-1.4, 3.5, -1.0), "#fff6a8", axis="y", m="Glass", tr=0.3)
        m.C(0.25, 1.3, (-1.4, 4.4, -1.0), WHITE, axis="y")
        for k in range(5):
            m.E(0.55, (0.4 + (k % 3) * 0.6, 2.95 + (k // 3) * 0.4, -0.7 - (k % 2) * 0.5), YELLOW)
        m.E(0.5, (2.2, 2.95, -1.1), "#7fd34f")
    elif goods == "icecream":
        for k, c in enumerate(["#ffb3d1", "#fff0c9", "#9fe8c4", "#b88a5a"]):
            x = -1.8 + k * 1.2
            m.C(0.9, 0.5, (x, 3.15, -0.9), "#e8b36a", axis="y")
            m.E(0.8, (x, 3.85, -0.9), c)
        m.E(0.32, (-1.8, 4.3, -0.9), "#ff3d5a")
    else:
        for k, c in enumerate([PINK, SKY, YELLOW]):
            x = -1.6 + k * 1.6
            m.E((1.1, 1.2, 1.0), (x, 3.3, -1.0), c)
            m.E((0.55, 0.55, 0.5), (x - 0.35, 4.0, -1.0), c)
            m.E((0.55, 0.55, 0.5), (x + 0.35, 4.0, -1.0), c)
    # crates and a barrel beside the stall
    m.B((1.5, 1.4, 1.5), (3.9, 0.7, -1.2), WOOD_L, (0, 12, 0), m="WoodPlanks").S()
    m.B((1.1, 1.0, 1.1), (3.85, 1.9, -1.25), WOOD, (0, -8, 0), m="WoodPlanks")
    m.C(1.7, 1.3, (-3.9, 0.85, -1.4), WOOD_D, axis="y", m="WoodPlanks").S()
    return m


def t_consign():
    """'Sell yours' booth: red and gold, a giant gavel on the roof, money bags (origin: counter front centre; the
    counter itself is the ConsignDesk anchor). Customers stand on +Z."""
    m = M()
    m.B((9.2, 3.0, 0.4), (0, 1.5, -4.2), RED_D, m="WoodPlanks").S()
    m.B((9.2, 3.2, 0.4), (0, 4.6, -4.2), CREAM, m="SmoothPlastic").S()
    for sx in (-1, 1):
        m.B((0.4, 6.2, 4.4), (sx * 4.6, 3.1, -2.2), RED_D, m="WoodPlanks").S()
        m.C(7.4, 0.6, (sx * 4.6, 3.7, 0.15), GOLD, axis="y", m="Metal").S()
        m.E(0.9, (sx * 4.6, 7.6, 0.15), GOLD, m="Metal")
    # roof: red and white stripes and a gold trim, sloping to the front
    for k in range(8):
        x = -4.2 + k * 1.2
        m.B((1.22, 0.22, 5.4), (x, 7.25, -1.9), RED if k % 2 == 0 else WHITE, (12, 0, 0), m="Fabric").G()
    m.B((10.0, 0.4, 0.4), (0, 6.65, 0.75), GOLD, m="Metal").G()
    for k in range(8):
        m.E((1.15, 0.8, 0.25), (-4.2 + k * 1.2, 6.15, 0.85), WHITE if k % 2 == 0 else RED, m="Fabric").G()
    # (the giant gavel on the roof is its own swaying model: skygavel)
    # money bags and a little bell on the counter (the counter top is at y 2.7)
    for x, s in ((-3.3, 1.0), (-2.4, 0.8)):
        m.E((1.0 * s, 1.1 * s, 1.0 * s), (x, 2.75 + 0.5 * s, -1.0), "#5fbf55", m="Fabric")
        m.C(0.25 * s, 0.6 * s, (x, 2.75 + 1.05 * s, -1.0), GOLD, axis="y", m="Metal")
    m.E((0.7, 0.55, 0.7), (2.9, 2.95, -0.9), GOLD, m="Metal")
    m.C(0.12, 1.0, (2.9, 2.72, -0.9), WOOD_D, axis="y", m="Wood")
    # price tags / stacked coins
    for k in range(3):
        m.C(0.18, 0.7, (1.2 + k * 0.08, 2.8 + k * 0.18, -1.2), GOLD, axis="y", m="Metal")
    return m


def t_gavel():
    """Giant gavel leaning on the consign roof; Sway model pivoted at the handle's foot (it rocks gently)."""
    m = M()
    a = math.radians(55)
    d = (math.cos(a), math.sin(a))
    m.C(5.2, 0.55, (d[0] * 2.6, d[1] * 2.6, 0), WOOD_L, r=(0, 0, 55), m="Wood").G()
    hx, hy = d[0] * 5.3, d[1] * 5.3
    m.C(3.2, 1.7, (hx, hy, 0), WOOD_D, r=(0, 0, 145), m="Wood").G()
    ax, ay = math.cos(math.radians(145)), math.sin(math.radians(145))
    for sd in (-1, 1):
        m.C(0.35, 1.8, (hx + sd * 1.35 * ax, hy + sd * 1.35 * ay, 0), GOLD, r=(0, 0, 145), m="Metal").G()
    m.E(0.7, (0, 0, 0), GOLD, m="Metal").G()
    return m


def t_bunch(v):
    """Three party balloons on strings tied to a little gold weight (origin); Sway model."""
    m = M()
    cols = [(PINK, YELLOW, SKY), (MINT, LILAC, ORANGE), (RED, WHITE, YELLOW)][v]
    m.E((0.5, 0.4, 0.5), (0, 0.2, 0), GOLD, m="Metal").G()
    for k, (dx, dy, dz) in enumerate(((-0.75, 5.2, 0.2), (0.7, 5.6, -0.25), (0.05, 6.5, 0.15))):
        m.seg((0, 0.35, 0), (dx, dy - 0.75, dz), 0.05, WHITE).G()
        m.E((1.25, 1.45, 1.25), (dx, dy, dz), cols[k], m="SmoothPlastic").G()
    return m


def t_skylamp(v):
    """Park lamp: white post, glowing globe(s), gold cap. v = 1 is the double-arm version."""
    m = M()
    m.C(0.5, 1.3, (0, 0.25, 0), DARK, axis="y", m="Metal").S()
    m.C(6.0, 0.4, (0, 3.4, 0), WHITE, axis="y", m="Metal").S()
    if v == 0:
        m.E(1.3, (0, 7.0, 0), "#fff1c4", m="Neon")
        m.C(0.35, 1.0, (0, 6.35, 0), GOLD, axis="y", m="Metal")
        m.E((0.9, 0.5, 0.9), (0, 7.75, 0), GOLD, m="Metal")
    else:
        m.B((3.2, 0.25, 0.3), (0, 6.3, 0), WHITE, m="Metal")
        for sx in (-1, 1):
            m.E(1.05, (sx * 1.5, 6.95, 0), "#fff1c4", m="Neon")
            m.E((0.7, 0.4, 0.7), (sx * 1.5, 7.55, 0), GOLD, m="Metal")
        m.E(0.6, (0, 6.9, 0), GOLD, m="Metal")
    return m


def t_spring():
    """Stone spring basin by the north-west rail; its spout reaches over the rim (origin at the basin centre,
    local +Z points out over the edge)."""
    m = M()
    m.C(0.9, 6.0, (0, 0.45, 0), "#cfc3ad", axis="y", m="Cobblestone").S()
    m.C(0.1, 5.0, (0, 0.86, 0), "#56c8ff", axis="y", m="Glass", tr=0.15)
    for k in range(5):
        a = math.radians(30 + k * 72)
        m.E((1.4, 0.9, 1.2), (math.sin(a) * 3.0, 0.75, math.cos(a) * 3.0), "#b9b0a0", (0, k * 40, 0), m="Slate")
    m.B((1.4, 0.5, 6.0), (0, 0.62, 4.6), "#cfc3ad", m="Cobblestone")
    m.B((1.0, 0.08, 6.0), (0, 0.9, 4.6), "#56c8ff", m="Glass", tr=0.15)
    m.E((1.6, 0.7, 1.2), (0, 0.85, 7.7), "#eafaff", m="SmoothPlastic", tr=0.2)
    for k in range(3):
        a = math.radians(-60 + k * 60)
        m.C(2.6, 0.18, (math.sin(a) * 2.2 - 1.5, 1.4, math.cos(a) * 2.2 - 1.0), "#5aa83a", axis="y")
    return m


def t_waterfall(h):
    """Water sheet falling from the spout lip (origin) straight down h studs, with white foam streaks; local +Z is
    outward (away from the cliff)."""
    m = M()
    m.B((4.6, h, 0.4), (0, -h / 2, 0.45), "#86dcff", m="Glass", tr=0.3).G()
    for x, w in ((-1.5, 0.45), (-0.3, 0.6), (0.8, 0.4), (1.7, 0.35)):
        m.B((w, h * 0.94, 0.1), (x, -h * 0.47 - 0.3, 0.7), "#f4fdff", m="SmoothPlastic", tr=0.35).G()
    m.E((5.2, 1.4, 1.8), (0, -0.4, 0.55), "#f4fdff", m="SmoothPlastic", tr=0.2).G()
    return m


T["skystage"] = t_stage()
T["skybackdrop"] = t_backdrop()
T["skycrest"] = t_crest()
T["skypedestal"] = t_pedestal()
T["skylectern"] = t_lectern()
T["skyrostrum"] = t_rostrum_trim()
T["skytiers"] = t_tiers()
T["skystation"] = t_station()
T["skypier"] = t_pier()
T["skyrail"] = t_rail()
T["skyroots"] = t_roots()
T["skyballoon0"] = t_balloon([PINK, YELLOW, SKY])
T["skyballoon1"] = t_balloon([MINT, LILAC, ORANGE])
for _v in range(4):
    T["skystall%d" % _v] = t_stall(_v)
T["skyconsign"] = t_consign()
T["skygavel"] = t_gavel()
for _v in range(3):
    T["skybunch%d" % _v] = t_bunch(_v)
T["skylamp0"] = t_skylamp(0)
T["skylamp1"] = t_skylamp(1)
T["skyspring"] = t_spring()

# spotlight towers: at the back corners of the seats, aiming at the lot
SPOT_TOWERS = [(-28.0, 3.0), (28.0, 3.0)]                 # island-local
PED_WORLD_L = (F[0], STAGE_H + PED_TOP + CUSHION[1], F[1] + PED_Z)   # island-local (x, y, z) of the lot base
_lot_target = (PED_WORLD_L[0], PED_WORLD_L[1] + 2.5, PED_WORLD_L[2])
_d0 = math.hypot(_lot_target[0] - SPOT_TOWERS[0][0], _lot_target[2] - SPOT_TOWERS[0][1])
SPOT_PITCH = math.degrees(math.atan2(13.4 - _lot_target[1], _d0))
T["skyspot"], SPOT_LENS = t_spot(SPOT_PITCH)

# bunting over the hall: pillar tops -> tower tops, and tower to tower over the back rows (origin F)
_bunt = M()
for sd in (-1, 1):
    tx, tz = SPOT_TOWERS[0 if sd < 0 else 1]
    bunting(_bunt, (sd * 18.9, 22.0, -13.0), (tx - F[0], 12.6, tz - F[1]), 3.2, seed=sd + 2)
T["skybunting"] = _bunt

# ---------------------------------------------------------------------------------------------------- layout
terrain = []      # world terrain ops
place = []        # [template, x, y, z, yaw, scale, attrs|False, group]
anchors = []      # dicts, see emit
prompts = []
signs = []
lights = []
beams = []
emitters = []
life = []
billboards = []   # floating labels (BillboardGui on an invisible holder), see billboard()
footprints = []   # (x, z, r) island-local props on the top (for the spacing checks)


def cyl(lx, ly, lz, h, r, mat):
    x, y, z = W(lx, ly, lz)
    terrain.append(["cyl", round(x, 2), round(y, 2), round(z, 2), round(h, 2), round(r, 2), mat])


def ball(lx, ly, lz, r, mat):
    x, y, z = W(lx, ly, lz)
    terrain.append(["ball", round(x, 2), round(y, 2), round(z, 2), round(r, 2), mat])


def put(t, lx, lz, yaw=0.0, scale=1.0, ly=None, attrs=None, r=None, group="Island"):
    """Place a template at island-local (lx, lz) standing on the floor there (or at ly)."""
    y = floor_y(lx, lz) if ly is None else ly
    x, yy, z = W(lx, y, lz)
    place.append([t, round(x, 3), round(yy, 3), round(z, 3), round(yaw % 360, 2), round(scale, 3), attrs or False, group])
    if r:
        footprints.append((lx, lz, r))


def put_world(t, x, y, z, yaw=0.0, scale=1.0, attrs=None, group="Station"):
    place.append([t, round(x, 3), round(y, 3), round(z, 3), round(yaw % 360, 2), round(scale, 3), attrs or False, group])


def anchor(key, name, size, cf, color, material, parent="", shape="Block", tr=0.0, collide=True, cast=True):
    """cf = (x, y, z, rx, ry, rz) world, degrees (CFrame.new(x, y, z) * CFrame.Angles(rx, ry, rz))."""
    anchors.append({"Key": key, "Name": name, "Parent": parent, "Shape": shape, "Size": [round(v, 3) for v in size],
                    "CFrame": [round(v, 3) for v in cf], "Color": hexrgb(color),
                    "Material": material, "Transparency": tr, "Collide": collide, "Shadow": cast})


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def sign(x, y, z, yaw, size, color, front, back, text="#fff8e6", group="Island", material="WoodPlanks", ppu=25):
    signs.append({"CFrame": [round(x, 3), round(y, 3), round(z, 3), 0, round(yaw, 2), 0], "Size": [round(v, 3) for v in size],
                  "Color": hexrgb(color), "Material": material, "Front": front, "Back": back, "Text": hexrgb(text),
                  "Group": group, "PPU": ppu})


def billboard(name, pos, size, offset, lines, group="Island", max_distance=300.0, size_px=(0, 0)):
    """A floating label: BillboardGui (size = studs + size_px pixels, StudsOffset = offset in camera space: +Z toward
    the camera) on an invisible holder at pos (world). lines: (text, text colour, background, stroke, (x, y, w, h) box
    in label scale)."""
    billboards.append({"Name": name, "Pos": [round(v, 3) for v in pos], "Size": [round(v, 3) for v in size],
                       "SizePx": [int(v) for v in size_px], "Offset": [round(v, 3) for v in offset],
                       "MaxDistance": max_distance, "Group": group,
                       "Lines": [{"Text": t, "Color": hexrgb(c), "Bg": hexrgb(bg), "Stroke": hexrgb(st), "Box": [round(v, 3) for v in box]}
                                 for t, c, bg, st, box in lines]})


# ---------------------------------------------------------------- terrain: the floating island
# top: grass discs (one voxel row, top exactly at TOP), a dirt row under them
for cx_, cz_, r_ in TOP_DISCS:
    cyl(cx_, -2, cz_, 4, r_, "Grass")
for cx_, cz_, r_ in TOP_DISCS:
    cyl(cx_, -6, cz_, 4, r_ - 0.6, "Ground")


def cone_r(d):
    return 55.0 * (1 - (d / 68.0) ** 1.35)


def cone_c(d):
    """Centre of the cone layer at depth d: it meanders a little, so the underside is not a flower pot."""
    return 3.0 * math.sin(d / 9.0), -2.0 + 2.5 * math.cos(d / 11.0)


DEPTH_MATS = [(11, "Ground"), (23, "Sandstone"), (31, "Limestone"), (999, "Rock")]


def depth_mat(d):
    for lim, mat in DEPTH_MATS:
        if d < lim:
            return mat
    return "Rock"


for d in range(8, 65, 4):
    ccx, ccz = cone_c(d)
    cyl(round(ccx, 2), -d - 2, round(ccz, 2), 4, round(cone_r(d), 2), depth_mat(d))
rnd = random.Random(4242)
WATERFALL_TH = math.radians(-36.0)                    # compass angle of the waterfall (north-west rim)
PIER_TH = math.radians(PIER_ANG)
for k in range(40):
    th = k * math.tau / 40 + rnd.uniform(-0.07, 0.07)
    if abs(math.atan2(math.sin(th - WATERFALL_TH), math.cos(th - WATERFALL_TH))) < 0.2:
        continue                                      # keep the waterfall's drop clear
    rb = rnd.uniform(7.0, 13.0)
    d = rnd.uniform(rb + 5.0, 50.0)                   # the lump's top stays under the grass and dirt rows
    rb *= (1 - d / 95)
    ccx, ccz = cone_c(d)
    rr = cone_r(d) - rb * 0.45
    ball(ccx + rr * math.sin(th), -d, ccz + rr * math.cos(th), round(rb, 2), depth_mat(d))
# small rocky lumps right under the rim, so the dirt band is not one smooth cylinder
for k in range(26):
    th = (k + rnd.uniform(-0.3, 0.3)) * math.tau / 26
    if abs(math.atan2(math.sin(th - WATERFALL_TH), math.cos(th - WATERFALL_TH))) < 0.18:
        continue
    rb = rnd.uniform(3.6, 5.2)
    d = rb + 5.2
    rr = min(rho(th), cone_r(d) + 4.0) - rb * 0.55
    ball(rr * math.sin(th), -d, rr * math.cos(th), round(rb, 2), "Ground" if k % 3 else "Sandstone")
# under the lobes: a little dirt below the grass shelf (the ball top stays under the dirt row)
for cx_, cz_, r_ in TOP_DISCS[1:]:
    rb = r_ * 0.55
    ball(cx_ * 0.9, -7.5 - rb, cz_ * 0.9, rb, "Ground")
# hanging rock spikes: chains of shrinking balls under the cone, leaning out a little
for sa, sr, d0, r0, n in ((0, 0.0, 60, 7.0, 6), (40, 0.55, 46, 5.8, 5), (150, 0.6, 42, 5.5, 5), (215, 0.5, 50, 6.2, 5),
                          (285, 0.6, 44, 5.0, 4), (95, 0.7, 34, 4.4, 4), (330, 0.65, 38, 4.6, 4)):
    ccx, ccz = cone_c(d0)
    a_ = math.radians(sa)
    bx, bz = ccx + sr * cone_r(d0) * math.sin(a_), ccz + sr * cone_r(d0) * math.cos(a_)
    y = -d0
    for j in range(n):
        rr = r0 * (1 - j / (n + 0.4))
        ball(bx + j * 0.5 * math.sin(a_), y, bz + j * 0.5 * math.cos(a_), round(rr, 2), depth_mat(d0 + j * 4) if j < 2 else "Rock")
        y -= rr * 1.15
# flush grass variety and the paths are painted later (after the plaza layout)

# floating islets round the island (terrain; a tree or flowers on each)
ISLETS = [(-80.0, -16.0, 14.0, 7.5), (76.0, -24.0, -12.0, 8.5), (40.0, -30.0, -82.0, 6.5), (-46.0, -40.0, -74.0, 5.5),
          (68.0, -13.0, 44.0, 6.0), (-66.0, -26.0, 50.0, 5.0)]
for ix, iy, iz, ir in ISLETS:
    cyl(ix, iy - 2, iz, 4, ir, "Grass")
    cyl(ix, iy - 6, iz, 4, ir - 0.8, "Ground")
    for j in range(4):
        rr = ir * (0.85 - j * 0.19)
        ball(ix + j * 0.4, iy - 8 - j * rr * 0.9, iz, round(rr, 2), ["Ground", "Sandstone", "Limestone", "Rock"][j])

# ---------------------------------------------------------------- hall
Fw = W(F[0], 0, F[1])
put("skystage", F[0], F[1], 0, ly=0.0)
put("skybackdrop", F[0], F[1], 0, ly=0.0)
put("skytiers", F[0], F[1], 0, ly=0.0)
put("skybunting", F[0], F[1], 0, ly=0.0)
put("skycrest", F[0], F[1] - 13.9, 0, ly=36.8, attrs={"Spin": 35, "SpinAxis": "Y"})
put("skypedestal", F[0], F[1] + PED_Z, 0, ly=STAGE_H)
SEAT_C = (sum(hall_pt(bench_r(t), d)[0] for t, d in NPC_SEATS) / 6, sum(hall_pt(bench_r(t), d)[1] for t, d in NPC_SEATS) / 6)
SPOT_YAW = yaw_to(F[0] + SPOT_X, F[1] + SPOT_Z, *SEAT_C)          # the rostrum looks at the bidders
_lx, _lz = rot_y(0.0, -3.95, SPOT_YAW)
put("skylectern", F[0] + SPOT_X + _lx, F[1] + SPOT_Z + _lz, SPOT_YAW + 180, ly=STAGE_H)
put("skyrostrum", F[0] + SPOT_X, F[1] + SPOT_Z, SPOT_YAW, ly=STAGE_H)
for (tx, tz) in SPOT_TOWERS:
    put("skyspot", tx, tz, yaw_to(tx, tz, PED_WORLD_L[0], PED_WORLD_L[2]), ly=0.0, r=1.6)
# party balloons on the grass just past the ends of the seat tiers and beside the stage. Nobody sits or walks in
# beyond the tier ends, so they stay out of every player's view of the stage (they used to stand on the entrance
# rope posts, right between the camera and the stage for anyone in the back row or the aisle: the balloons are
# non-colliding, so Roblox's Popper camera does not move in front of them; checked by the W3 harness sightlines)
BUNCH_ENDS = [hall_pt(TIER_R0 + TIER_D * TIERS - 1.5, sd * (TIER_SPAN + 6.0)) for sd in (-1, 1)]
for k, sd in enumerate((-1, 1)):
    put("skybunch%d" % k, BUNCH_ENDS[k][0], BUNCH_ENDS[k][1], sd * 20, ly=0.0, attrs={"Sway": 5}, r=1.0)
    put("skybunch%d" % (1 - k), F[0] + sd * 20.6, F[1] - 11.2, sd * 40, ly=0.0, attrs={"Sway": 5}, r=1.0)

# named hall anchors
lot_c = W(F[0], STAGE_H + PED_TOP + CUSHION[1] / 2, F[1] + PED_Z)
anchor("LotStage", "LotStage", CUSHION, (lot_c[0], lot_c[1], lot_c[2], 0, 180, 0), RED, "Fabric")
spot_c = W(F[0] + SPOT_X, STAGE_H + 0.25, F[1] + SPOT_Z)
anchor("AuctioneerSpot", "AuctioneerSpot", (4.4, 0.5, 4.4), (spot_c[0], spot_c[1], spot_c[2], 0, SPOT_YAW, 0), WOOD_D, "Wood")
Rb, bc = board_frame()
_be = euler(Rb)
bw_ = W(F[0] + bc[0], bc[1], F[1] + bc[2])
anchor("Board", "Board", BOARD_SIZE, (bw_[0], bw_[1], bw_[2], _be[0], _be[1], _be[2]), "#1b2246", "SmoothPlastic")
seat_pts = []
for n_, (ti, deg) in enumerate(NPC_SEATS, 1):
    rb = bench_r(ti)
    x, z = hall_pt(rb, deg)
    y = tier_top(ti) + BENCH_H + 0.15
    wx_, wy_, wz_ = W(x, y, z)
    yaw = yaw_to(x, z, F[0], F[1] + PED_Z)
    anchor("Seat%d" % n_, "Seat%d" % n_, (3.2, 0.3, 1.6), (wx_, wy_, wz_, 0, yaw, 0), GOLD, "Fabric", parent="BidderSeats")
    seat_pts.append((x, z, y))

# hall zone: stage, pedestal, rostrum, seats and the board, with a little room round them
_hx = max(TIER_R0 + TIER_D * TIERS, 0) * math.sin(math.radians(TIER_SPAN)) + 3.0
_hx = max(_hx, STAGE_W / 2 + 4.5, abs(SPOT_TOWERS[0][0]) + 1.5)
_hz0 = F[1] - STAGE_D - 2.0
_hz1 = F[1] + TIER_R0 + TIER_D * TIERS + 4.6          # + the carpet and rope posts at the entrance
HALL = (-_hx, _hx, _hz0, _hz1, -1.0, 31.0)          # island-local box
hz_c = W(0.0, (HALL[4] + HALL[5]) / 2, (HALL[2] + HALL[3]) / 2)
anchor("HallZone", "HallZone", (HALL[1] - HALL[0], HALL[5] - HALL[4], HALL[3] - HALL[2]), (hz_c[0], hz_c[1], hz_c[2], 0, 0, 0),
       "#ffffff", "SmoothPlastic", tr=1.0, collide=False, cast=False)

# title sign on the crest, facing the audience (Back face = +Z)
sign(*W(0, 29.0, F[1] - 13.2), 0, (14.0, 2.6, 0.45), RED, "SKY AUCTION", "🔨 SKY AUCTION 🔨", text="#fff2c4", material="SmoothPlastic", ppu=30)

# spotlights: a SpotLight and a light-beam per tower (lens -> the lot)
for (tx, tz) in SPOT_TOWERS:
    yaw = yaw_to(tx, tz, PED_WORLD_L[0], PED_WORLD_L[2])
    lx, lz = rot_y(SPOT_LENS[0], SPOT_LENS[2], yaw)
    p = W(tx + lx, SPOT_LENS[1], tz + lz)
    tgt = W(*_lot_target)
    lights.append({"Kind": "Spot", "Pos": [round(v, 3) for v in p], "Target": [round(v, 3) for v in tgt], "Color": hexrgb("#fff1d0"),
                   "Range": 48, "Brightness": 3.5, "Angle": 32, "Group": "Island"})
    beams.append({"From": [round(v, 3) for v in p], "To": [round(v, 3) for v in W(_lot_target[0], STAGE_H + 0.2, _lot_target[2])],
                  "Color": hexrgb("#fff3c8"), "Width0": 1.5, "Width1": 7.0, "T0": 0.72, "T1": 0.9})
lights.append({"Kind": "Point", "Pos": [round(v, 3) for v in W(F[0], STAGE_H + PED_TOP + 6.0, F[1] + PED_Z + 2.0)], "Target": False,
               "Color": hexrgb("#ffd890"), "Range": 14, "Brightness": 1.4, "Angle": 0, "Group": "Island"})
emitters.append({"Kind": "sparkle", "Pos": [round(v, 3) for v in W(F[0], STAGE_H + PED_TOP + 0.9, F[1] + PED_Z)], "Group": "Island"})
for x, z, _y in seat_pts:
    footprints.append((x, z, 1.8))

# ---------------------------------------------------------------- pier, arrival, return balloon
put("skypier", 0, 0, PIER_ANG, ly=0.0)
put("skyrail", 0, 0, 0, ly=0.0)
put("skyroots", 0, 0, 0, ly=0.0)
DECK_I = pier_to_island(*DECK_C)                     # the round deck's centre, island-local
put("skyballoon1", DECK_I[0], DECK_I[1], PIER_ANG, ly=DECK_TOP, attrs={"Sway": 1.5})
bk = W(DECK_I[0], DECK_TOP + 1.5, DECK_I[1])
anchor("IslandBasket", "Basket", (4.4, 3.0, 4.4), (bk[0], bk[1], bk[2], 0, PIER_ANG, 0), "#c8964f", "WoodPlanks")
prompts.append({"Anchor": "IslandBasket", "Name": "TravelPrompt", "ActionText": "Fly back to the village", "ObjectText": "🎈 Balloon",
                "Hold": 0.5, "Distance": 12, "Destination": "Village"})
lights.append({"Kind": "Point", "Pos": [round(v, 3) for v in W(DECK_I[0], DECK_TOP + 8.9, DECK_I[1])], "Target": False,
               "Color": hexrgb("#ffb050"), "Range": 10, "Brightness": 1.2, "Angle": 0, "Group": "Island"})
emitters.append({"Kind": "burner", "Pos": [round(v, 3) for v in W(DECK_I[0], DECK_TOP + 9.2, DECK_I[1])], "Group": "Island"})
# arrival: where the pier meets the plaza, 20 studs from the basket (its prompt does not pop up on landing, and the
# camera behind the player stays clear of the balloon), looking at the stage
SPAWN_L = pier_to_island(0.0, 44.4)
sp = W(SPAWN_L[0], floor_y(*SPAWN_L), SPAWN_L[1])
SPAWN = (sp[0], sp[1], sp[2], round(yaw_to(SPAWN_L[0], SPAWN_L[1], F[0], F[1] - 8.0), 2))
anchor("Spawn", "Spawn", (1, 1, 1), (sp[0], sp[1] + 0.5, sp[2], 0, SPAWN[3], 0), "#ffffff", "SmoothPlastic", tr=1.0, collide=False, cast=False)
_ax, _az = pier_to_island(0.0, 46.0)
sign(*W(_ax, 7.6, _az), PIER_ANG, (8.4, 1.9, 0.4), NAVY, "🎈 BALLOON TO THE VILLAGE", "WELCOME TO THE SKY AUCTION!", text="#ffe9a8", material="SmoothPlastic")

# ---------------------------------------------------------------- plaza layout and paths (decor keeps off them)
FOUNTAIN = (0.0, 29.0)
PLAZA_R = 12.5
STALLS = [(0, -15.5, 38.5), (1, 28.0, 27.5), (2, -18.5, 19.5), (3, -29.0, 30.5)]
STALL_TEXT = {0: "🎈 Balloons", 1: "🍋 Lemonade", 2: "🍦 Ice Cream", 3: "🧸 Toys"}
CONSIGN = (19.5, 18.0)
WATERFALL_R = rho(WATERFALL_TH)
_ws = (math.sin(WATERFALL_TH), math.cos(WATERFALL_TH))
_spring_r = WATERFALL_R - RAIL_IN - 4.6
_sx, _sz = _spring_r * _ws[0], _spring_r * _ws[1]
RING_R, RING_SPAN = 35.0, 72.0           # garden path round the hall (radius from F, compass span either side of south)
_ring = []
for k in range(17):
    a_ = math.radians(RING_SPAN + k * (360 - 2 * RING_SPAN) / 16)
    _ring.append((F[0] + RING_R * math.sin(a_), F[1] + RING_R * math.cos(a_)))
_pa, _pb = pier_to_island(0.0, 47.0), pier_to_island(0.0, 40.0)
_pdir = (FOUNTAIN[0] - _pb[0], FOUNTAIN[1] - _pb[1])
_pl = math.hypot(*_pdir)
_pc = (FOUNTAIN[0] - _pdir[0] / _pl * (PLAZA_R - 1.0), FOUNTAIN[1] - _pdir[1] / _pl * (PLAZA_R - 1.0))
PATHS = [([_pa, _pb, _pc], 3.6),
         ([(0.0, 18.0), (0.0, F[1] + TIER_R0 + TIER_D * TIERS)], 3.4),
         ([(9.0, 22.5), (CONSIGN[0] - 2.0, CONSIGN[1] + 1.5)], 2.8),
         ([(-9.0, 22.5), (STALLS[2][1] + 2.0, STALLS[2][2] + 0.5), (STALLS[3][1] + 2.5, STALLS[3][2])], 2.4),
         ([(-9.5, 35.5), (-12.5, 36.5)], 2.2),
         ([(24.0, 24.5), (STALLS[1][1] - 2.0, STALLS[1][2] - 1.0)], 2.2),
         (_ring, 2.2), ([(_sx * 0.6, _sz * 0.6), (_sx, _sz)], 2.0),
         ([(-20.0, 26.0), (_sx * 0.6, _sz * 0.6)], 2.0)]
for sd in (-1, 1):
    ax_, az_ = hall_pt(TIER_R0 + TIER_D * TIERS + 1.0, sd * AISLE_S)
    PATHS.append(([(sd * 8.5, 21.0), (ax_, az_)], 2.6))
    PATHS.append(([_ring[0 if sd > 0 else -1], (sd * 25.0, 13.5)], 2.2))


def seg_d(px, pz, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dz * dz
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (pz - a[1]) * dz) / L2)) if L2 else 0.0
    return math.hypot(px - a[0] - dx * t, pz - a[1] - dz * t)


def path_gap(x, z):
    """Distance from (x, z) to the nearest path / plaza edge (negative = on it)."""
    best = math.hypot(x - FOUNTAIN[0], z - FOUNTAIN[1]) - PLAZA_R
    for pts, r in PATHS:
        for a_, b_ in zip(pts, pts[1:]):
            best = min(best, seg_d(x, z, a_, b_) - r)
    return best


def hall_gap(x, z):
    """Distance from (x, z) to the hall structures (seat tiers, stage, backdrop, spotlight towers)."""
    rx, rz = x - F[0], z - F[1]
    r = math.hypot(rx, rz)
    th = math.degrees(math.atan2(rx, rz))
    gaps = []
    if abs(th) <= TIER_SPAN:
        gaps.append(r - (TIER_R0 + TIER_D * TIERS))
    else:
        ex, ez = hall_pt(TIER_R0 + TIER_D * TIERS, math.copysign(TIER_SPAN, th))
        gaps.append(math.hypot(x - ex, z - ez) - 0.5)
    bx0, bx1, bz0, bz1 = -21.0, 21.0, F[1] - STAGE_D - 2.0, F[1] + 9.8
    dx_ = max(bx0 - x, 0, x - bx1)
    dz_ = max(bz0 - z, 0, z - bz1)
    gaps.append(math.hypot(dx_, dz_) if (dx_ or dz_) else -1.0)
    for tx, tz in SPOT_TOWERS:
        gaps.append(math.hypot(x - tx, z - tz) - 1.8)
    return min(gaps)


def free_spot(x, z, r, gap_path=0.6, tries=40):
    """The nearest spot to (x, z) (spiral search) for a prop of footprint r: inside the rail with room to spare,
    off paths, the plaza and the hall, clear of earlier props."""
    for k in range(tries):
        a_ = k * 2.39996
        d = 0.0 if k == 0 else 0.9 * math.sqrt(k)
        px, pz = x + d * math.cos(a_), z + d * math.sin(a_)
        if not in_poly(px, pz, RAIL) or poly_dist(px, pz, RAIL) < r + 0.8:
            continue
        if path_gap(px, pz) < r + gap_path or hall_gap(px, pz) < r + 0.6:
            continue
        if any(math.hypot(px - fx, pz - fz) < r + fr + 0.4 for fx, fz, fr in footprints):
            continue
        return px, pz
    return None


moved = []


def put_free(t, x, z, yaw, scale, r, **kw):
    spot = free_spot(x, z, r)
    if spot is None:
        moved.append("%s at (%.0f, %.0f) dropped (no room)" % (t, x, z))
        return False
    if math.hypot(spot[0] - x, spot[1] - z) > 0.05:
        moved.append("%s (%.0f, %.0f) -> (%.1f, %.1f)" % (t, x, z, spot[0], spot[1]))
    put(t, spot[0], spot[1], yaw, scale, r=r, **kw)
    return True


# ---------------------------------------------------------------- plaza: fountain, stalls, consign desk, benches, lamps
put("fountain0", FOUNTAIN[0], FOUNTAIN[1], 0, r=5.6)
for k, a_ in enumerate((45, 135, 225, 315)):
    bx, bz = FOUNTAIN[0] + 9.3 * math.sin(math.radians(a_)), FOUNTAIN[1] + 9.3 * math.cos(math.radians(a_))
    put("bench0", bx, bz, yaw_to(bx, bz, *FOUNTAIN), r=2.4)
for v, sx, sz in STALLS:
    yaw = yaw_front_to(sx, sz, *FOUNTAIN)
    put("skystall%d" % v, sx, sz, yaw, r=4.4)
    tx_, tz_ = rot_y(0, -3.3, yaw)
    sign(*W(sx + tx_, 7.25, sz + tz_), yaw + 180, (4.6, 1.1, 0.3), WHITE, STALL_TEXT[v], "", text=["#ff4f8f", "#e0a800", "#2fb37a", "#2f8fe8"][v],
         material="SmoothPlastic", ppu=40)
# consign booth: east of the plaza by the hall entrance, facing the fountain
cyaw = yaw_front_to(CONSIGN[0], CONSIGN[1], *FOUNTAIN)
put("skyconsign", CONSIGN[0], CONSIGN[1], cyaw, r=5.8)
_gx, _gz = rot_y(-2.2, -2.5, cyaw)
put("skygavel", CONSIGN[0] + _gx, CONSIGN[1] + _gz, cyaw, ly=7.55, attrs={"Sway": 5})
dx_, dz_ = rot_y(0, -1.2, cyaw)
dc = W(CONSIGN[0] + dx_, 1.4, CONSIGN[1] + dz_)
anchor("ConsignDesk", "ConsignDesk", (8.4, 2.8, 2.4), (dc[0], dc[1], dc[2], 0, cyaw, 0), "#9a5a2e", "WoodPlanks")
prompts.append({"Anchor": "ConsignDesk", "Name": "ConsignPrompt", "ActionText": "Sell a brainrot", "ObjectText": "🔨 Sell Yours",
                "Hold": 0, "Distance": 10, "Destination": False})
sx_, sz_ = rot_y(0, -3.83, cyaw)
sign(*W(CONSIGN[0] + sx_, 4.7, CONSIGN[1] + sz_), cyaw + 180, (7.6, 2.0, 0.3), RED, "🔨 SELL YOURS", "", text="#fff2c4", material="SmoothPlastic")
# lamps along the paths and round the plaza (they stand at the path edge)
_lp = [pier_to_island(sd * 6.2, 41.5) for sd in (-1, 1)]
LAMPS = [(_lp[0][0], _lp[0][1], 1), (_lp[1][0], _lp[1][1], 1), (-4.7, 15.5, 0), (4.7, 15.5, 0), (-13.6, 33.0, 0),
         (13.0, 21.5, 0), (-35.5, 14.0, 1), (36.0, 12.0, 1), (-26.0, -40.5, 0), (26.0, -40.5, 0)]
for lx_, lz_, v in LAMPS:
    put("skylamp%d" % v, lx_, lz_, yaw_to(lx_, lz_, 0, 0) if v else 0, r=0.9)
# bunting round the north half of the plaza: poles at the plaza edge, strings high over the paths
_poles = []
for k, ang in enumerate((-15.0, 15.0, 100.0, 262.0)):
    a_ = math.radians(ang)
    px, pz = FOUNTAIN[0] + (PLAZA_R + 1.3) * math.sin(a_), FOUNTAIN[1] + (PLAZA_R + 1.3) * math.cos(a_)
    _poles.append((px, pz))
    put("buntpole0", px, pz, 0, r=0.8)
    put("pennant%d" % k, px, pz, ang + 90, ly=10.0, attrs={"Sway": 6})
_pb2 = M()
for i, j in ((3, 0), (0, 1), (1, 2)):
    (ax, az), (bx, bz) = _poles[i], _poles[j]
    bunting(_pb2, (ax - FOUNTAIN[0], 8.9, az - FOUNTAIN[1]), (bx - FOUNTAIN[0], 8.9, bz - FOUNTAIN[1]), 1.4, seed=i * 3, gap=1.5)
T["skyplazabunting"] = _pb2
put("skyplazabunting", FOUNTAIN[0], FOUNTAIN[1], 0)
# waterfall: a spring basin inside the north-west rail, its spout over the rim, the sheet falling into a cloud
_wyaw = yaw_front_to(_sx, _sz, _sx + _ws[0], _sz + _ws[1])
put("skyspring", _sx, _sz, _wyaw, r=3.4)
WF_H = 54.0
T["skywaterfall"] = t_waterfall(WF_H)
_lip = _spring_r + 7.7 + 0.4
put("skywaterfall", _lip * _ws[0], _lip * _ws[1], _wyaw, ly=0.8)
emitters.append({"Kind": "mist", "Pos": [round(v, 3) for v in W((_lip + 0.4) * _ws[0], 0.8 - WF_H + 2, (_lip + 0.4) * _ws[1])], "Group": "Island"})

# ---------------------------------------------------------------- gardens, trees, flowers (nudged to free spots)
TREES = [("giantblossom0", -32.0, -36.0, 1.15), ("giantblossom0", 32.0, -37.0, 1.1), ("blossom0", -12.0, -43.0, 1.2),
         ("blossom1", 11.0, -37.5, 1.2), ("roundoak1", -1.0, -38.5, 1.15), ("roundoak0", -43.0, -13.0, 1.25),
         ("blossom1", -45.0, 3.0, 1.2), ("fruittree0", -40.0, 19.0, 1.2), ("roundoak2", 43.0, -15.0, 1.2),
         ("blossom0", 45.0, 2.0, 1.25), ("fruittree1", 38.0, 22.0, 1.15), ("roundoak1", 31.0, 34.0, 1.1),
         ("roundoak0", -46.0, -27.0, 1.0), ("blossom0", 46.0, -29.0, 1.0)]
rnd = random.Random(515)
for t, x, z, s in TREES:
    put_free(t, x, z, rnd.uniform(0, 360), s, 2.6)
FLOWERS = [(-41.0, 30.0), (41.0, 29.0), (26.0, 30.0), (-44.0, -4.0), (44.0, -6.0), (-37.0, -23.0),
           (37.0, -25.0), (-21.0, -44.0), (21.0, -44.0), (0.0, -41.0), (-48.0, 13.0), (48.0, 12.0), (8.5, 45.5),
           (-8.5, 45.5), (-24.0, 6.0), (26.0, 6.0), (-40.0, 10.0), (40.0, 9.0), (-6.0, -38.0), (6.0, -38.0)]
for k, (x, z) in enumerate(FLOWERS):
    put_free("posy%d" % (k % 6), x, z, rnd.uniform(0, 360), rnd.uniform(1.0, 1.25), 1.4)
_tp = [pier_to_island(sd * 6.4, 45.5) for sd in (-1, 1)]
for k, (x, z) in enumerate((_tp[0], _tp[1])):
    put_free("tub%d" % (k % 4), x, z, 0, 1.0, 1.2)
for k, (x, z) in enumerate(((-47.0, -18.0), (47.0, -20.0), (-38.0, 36.0), (35.0, 39.0), (-29.0, -45.0), (29.0, -46.0))):
    put_free(["bush1", "bush3"][k % 2], x, z, rnd.uniform(0, 360), 1.2, 1.6)

# trees and flowers on the islets
for (ix, iy, iz, ir), (t, s) in zip(ISLETS, (("blossom0", 1.0), ("roundoak2", 1.05), ("fruittree0", 0.95), ("posy3", 1.3),
                                              ("blossom1", 0.9), ("roundoak0", 0.85))):
    put(t, ix, iz, rnd.uniform(0, 360), s, ly=iy)
    put("posy%d" % (int(ir) % 6), ix + ir * 0.45, iz - ir * 0.3, rnd.uniform(0, 360), 1.1, ly=iy)

# ---------------------------------------------------------------- terrain paint on the top: patches, plaza, paths


def path(pts, r, step=2.0, mat="Cobblestone"):
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, math.ceil(L / step))
        for k in range(n + 1):
            t = k / n
            cyl(ax + (bx - ax) * t, -2, az + (bz - az) * t, 4, r, mat)


# leafy patches first, the stone paint goes over them
rnd = random.Random(616)
for _ in range(14):
    for _try in range(30):
        x, z = rnd.uniform(-48, 48), rnd.uniform(-52, 46)
        rr = rnd.uniform(4.0, 7.5)
        if on_top(x, z, rr + 3) and path_gap(x, z) > rr + 1 and hall_gap(x, z) > rr:
            cyl(x, -2, z, 4, rr, "LeafyGrass")
            break
cyl(FOUNTAIN[0], -2, FOUNTAIN[1], 4, PLAZA_R, "Cobblestone")
cyl(F[0], -2, F[1], 4, TIER_R0 - 0.2, "Cobblestone")          # orchestra floor in front of the stage
for pts, r in PATHS:
    path(pts, r)

# ---------------------------------------------------------------- clouds: under, round and above the island
rnd = random.Random(808)
CLOUDS = []
for k in range(5):                                      # under the island: it floats on a cloud bank
    a_ = k * math.tau / 5 + rnd.uniform(-0.25, 0.25)
    rr = rnd.uniform(16, 34)
    CLOUDS.append((rr * math.sin(a_), rnd.uniform(-84, -74), rr * math.cos(a_) - 4, rnd.uniform(1.7, 2.2)))
for k in range(10):                                     # round the rim, well below the walkable top
    a_ = k * math.tau / 10 + rnd.uniform(-0.18, 0.18)
    if abs(math.atan2(math.sin(a_ - WATERFALL_TH), math.cos(a_ - WATERFALL_TH))) < 0.3:
        a_ += 0.45                                      # leave the waterfall in view
    rr = rnd.uniform(68, 86)
    CLOUDS.append((rr * math.sin(a_), rnd.uniform(-38, -20), rr * math.cos(a_) - 4, rnd.uniform(0.95, 1.35)))
for k in range(4):                                      # high above
    a_ = k * math.tau / 4 + 0.4
    rr = rnd.uniform(80, 110)
    CLOUDS.append((rr * math.sin(a_), rnd.uniform(40, 62), rr * math.cos(a_), rnd.uniform(0.9, 1.2)))
CLOUDS.append((_lip * _ws[0] - 2, 0.8 - WF_H - 3, _lip * _ws[1] + 2, 1.35))     # where the waterfall disappears
for k, (x, y, z, s) in enumerate(CLOUDS):
    put("cloud%d" % (k % 4), x, z, rnd.uniform(0, 360), s, ly=y, group="Sky")

# ---------------------------------------------------------------- life markers on the island
life.append(["Birds"] + [round(v, 2) for v in W(0, 30, -6)] + [46, 4])
life.append(["Butterflies"] + [round(v, 2) for v in W(-40, 2, 28)] + [10, 3])
life.append(["Butterflies"] + [round(v, 2) for v in W(38, 2, -18)] + [10, 3])
life.append(["Butterflies"] + [round(v, 2) for v in W(0, 2, -44)] + [9, 2])

# ---------------------------------------------------------------------------------------------------- village station
ST_R = 7.0                       # station footprint radius on the ground (deck 6.2, sign post 6.5, front step 7.1)


def village_props():
    out = []
    for pl in dw.place:
        if pl[3] > 20 or abs(pl[1]) > 175 or pl[0].startswith("cloud"):
            continue
        pts = []
        for cen, half, xz, coll in dw.prop_parts(pl):
            if cen[1] - half[1] > 9:
                continue            # canopy tops / pennants overhead do not take ground room
            pts += xz
        if pts:
            x, z, r = dw._mec(pts)
            out.append((pl[0], x, z, r))
    return out


VPROPS = village_props()
SPAWN_PAD = (dw.SPAWN[0], dw.SPAWN[1], 5.0)              # 10 x 10 SpawnLocation


def station_clearance(x, z, rad):
    c = {}
    c["square"] = math.hypot(x - dw.SQUARE[0], z - dw.SQUARE[1]) - dw.SQUARE[2] - rad
    c["lane"] = dw.lane_dist(x, z) - 4.0 - rad
    c["spawn pad"] = math.hypot(max(abs(x - SPAWN_PAD[0]) - SPAWN_PAD[2], 0), max(abs(z - SPAWN_PAD[1]) - SPAWN_PAD[2], 0)) - rad
    c["arch approach"] = (abs(x) - 6.0 - rad) if z > -14 else 99.0
    c["farm / gate"] = 99.0 if not dw.in_farm(x, z, rad + 2.0) else -1.0
    c["water"] = 99.0 if not dw.in_water(x, z, rad) else -1.0
    near = min(VPROPS, key=lambda p: math.hypot(x - p[1], z - p[2]) - p[3])
    c["prop"] = math.hypot(x - near[1], z - near[2]) - near[3] - rad
    c["nearest prop"] = near[0]
    c["walls"] = min(dw.RANCH_X - abs(x), z - dw.BASE_Z[0], dw.BASE_Z[1] - z) - rad
    return c


def pick_station():
    best = None
    for xi in range(-140, 141):
        for zi in range(-140, 17):
            x, z = xi * 0.5, zi * 0.5
            if math.hypot(x - SPAWN_PAD[0], z - SPAWN_PAD[1]) > 28:
                continue
            c = station_clearance(x, z, ST_R)
            if min(c["square"], c["lane"] - 1.0, c["spawn pad"] - 2.0, c["arch approach"] - 1.0, c["farm / gate"], c["water"],
                   c["prop"] - 0.8, c["walls"] - 2.0) < 0:
                continue
            score = min(c["prop"], c["square"], c["lane"] / 2) - 0.05 * math.hypot(x - SPAWN_PAD[0], z - SPAWN_PAD[1])
            if best is None or score > best[0]:
                best = (score, x, z, c)
    assert best, "no free spot for the balloon station near the square"
    return best


_score, STX, STZ, ST_CLEAR = pick_station()
ST_YAW = yaw_front_to(STX, STZ, dw.SQUARE[0], dw.SQUARE[1] + 10.0)      # deck front (steps, sign) toward the square
put_world("skystation", STX, 0.0, STZ, ST_YAW)
put_world("skyballoon0", STX, 0.8, STZ, ST_YAW, attrs={"Sway": 1.5})
anchor("StationBasket", "Basket", (4.4, 3.0, 4.4), (STX, 0.8 + 1.5, STZ, 0, ST_YAW, 0), "#c8964f", "WoodPlanks", parent="BalloonStation")
prompts.append({"Anchor": "StationBasket", "Name": "TravelPrompt", "ActionText": "Fly to Sky Auction", "ObjectText": "🎈 Balloon",
                "Hold": 0.5, "Distance": 12, "Destination": "SkyAuction"})
lights.append({"Kind": "Point", "Pos": [round(STX, 3), 0.8 + 8.9, round(STZ, 3)], "Target": False, "Color": hexrgb("#ffb050"),
               "Range": 10, "Brightness": 1.2, "Angle": 0, "Group": "Station"})
emitters.append({"Kind": "burner", "Pos": [round(STX, 3), 0.8 + 9.2, round(STZ, 3)], "Group": "Station"})
_sgx, _sgz = rot_y(STATION_SIGN[0], STATION_SIGN[1] + 0.33, ST_YAW)
sign(STX + _sgx, 4.75, STZ + _sgz, ST_YAW + 180, (5.2, 1.6, 0.35), "#ff5d8f", "🎈 Sky Auction", "🎈 Sky Auction", text="#ffffff",
     group="Station", material="SmoothPlastic")
sign(STX + _sgx, 3.45, STZ + _sgz, ST_YAW + 180, (4.6, 0.9, 0.3), "#fff3dc", "Bid on rare brainrots!", "Bid on rare brainrots!",
     text="#c8325a", group="Station", material="SmoothPlastic", ppu=40)
# a big floating "SKY AUCTION" label on the balloon: the post sign (5.2 x 1.6) is tiny next to the zone arches
# (24 x 5) and reads only from close by. The label hangs across the balloon's waist (the lower lobe), pushed 9 studs
# toward the camera (StudsOffset Z, camera space) so it floats in front of the whole envelope: a pitched camera also
# lifts the label (Z sin pitch) and tilts its top back, and the pixel part makes it taller far away, so with 6 studs
# the top of "SKY AUCTION" went inside the upper lobe (radius 6.6) at the default 15 deg pitch; 9 studs keeps both
# lines clear up to 20 deg (W3 harness ray test). That low it stays in the default camera's picture (15 deg down)
# from the spawn pad and the square once you face the station (a label over the crown at y 28+ is above the picture
# from there; y 12.3 keeps its top edge under 34 deg from the spawn pad). Its size is studs + pixels, so it still
# reads from the far ranch lanes. Close by, the post sign takes over.
BB_SIZE, BB_SIZE_PX = (11.0, 3.0), (90, 24)
BB_POS, BB_OFFSET = (STX, 0.8 + 11.5, STZ), (0.0, 0.0, 9.0)
billboard("SkyAuctionBillboard", BB_POS, BB_SIZE, BB_OFFSET, [
    ("🎈 SKY AUCTION", "#ffffff", "#ff5d8f", "#7a1838", (0.0, 0.0, 1.0, 0.64)),
    ("Bid on rare brainrots!", "#c8325a", "#fff3dc", "#fff3dc", (0.12, 0.68, 0.76, 0.32)),
], group="Station", size_px=BB_SIZE_PX)
_tx, _tz = rot_y(0.0, -4.5, ST_YAW)
put_world("tub0", STX + _tx, 0.8, STZ + _tz, 0)
_bx, _bz = rot_y(3.43, 3.43, ST_YAW)                 # party balloons on the front-right mooring post
put_world("skybunch2", STX + _bx, 0.8 + 3.4, STZ + _bz, ST_YAW, attrs={"Sway": 5})


def pick_station_spawn():
    """Arrival spot beside the station, on open grass toward the square, clear of props, lanes kept walkable."""
    best = None
    for k in range(72):
        a = math.radians(k * 5)
        for rr in (9.5, 10.5, 11.5, 12.5, 13.5):
            x, z = STX + rr * math.sin(a), STZ + rr * math.cos(a)
            near = min(VPROPS, key=lambda p: math.hypot(x - p[1], z - p[2]) - p[3])
            pc = math.hypot(x - near[1], z - near[2]) - near[3]
            if pc < 2.2 or dw.in_farm(x, z, 3) or dw.in_water(x, z, 2) or dw.lane_dist(x, z) < 4.5:
                continue
            if math.hypot(x - dw.SQUARE[0], z - dw.SQUARE[1]) < dw.SQUARE[2] + 2 or abs(x) < 8.5 and z > -14:
                continue
            if not (-dw.RANCH_X + 6 < x < dw.RANCH_X - 6 and dw.BASE_Z[0] + 6 < z < dw.BASE_Z[1] - 6):
                continue
            score = min(pc, 4.0) + min(rr, 12.6) * 0.6 - 0.08 * math.hypot(x - SPAWN_PAD[0], z - SPAWN_PAD[1])
            if best is None or score > best[0]:
                best = (score, x, z, pc, rr)
    assert best, "no arrival spot beside the station"
    return best


_s, SSX, SSZ, SS_PROP, SS_R = pick_station_spawn()
STATION_SPAWN = (SSX, 0.0, SSZ, yaw_to(SSX, SSZ, dw.SQUARE[0], dw.SQUARE[1]))
anchor("StationSpawn", "StationSpawn", (1, 1, 1), (SSX, 0.5, SSZ, 0, STATION_SPAWN[3], 0), "#ffffff", "SmoothPlastic",
       parent="BalloonStation", tr=1.0, collide=False, cast=False)

# light holders are made by AuctionWorld from `lights`; one Fx anchor at the island centre holds beam / emitter
# attachments


# ---------------------------------------------------------------------------------------------------- checks / emit
def tparts(name):
    if name in T:
        return T[name].parts
    return dw.TEMPLATES[name].parts


def part_world_points(pl):
    """Approximate world outline points (x, y, z) of every part of a placement (box corners etc., yaw + scale)."""
    name, x0, y0, z0, yaw, sc = pl[:6]
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    out = []
    for p in tparts(name):
        R = dw._part_rot(p)
        hx, hy, hz = (v / 2 for v in p["s"])
        for cx_ in (-hx, hx):
            for cy_ in (-hy, hy):
                for cz_ in (-hz, hz):
                    v = mv(R, (cx_, cy_, cz_))
                    px, py, pz = p["p"][0] + v[0], p["p"][1] + v[1], p["p"][2] + v[2]
                    out.append((x0 + sc * (px * c + pz * s), y0 + sc * py, z0 + sc * (-px * s + pz * c)))
    return out


def checks():
    notes, bad = [], []
    # rail polygon: simple, counter-clockwise or clockwise consistently, every vertex on solid floor
    n = len(RAIL)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if seg_hit(RAIL[i], RAIL[(i + 1) % n], RAIL[j], RAIL[(j + 1) % n]):
                bad.append("rail polygon self-intersects at edges %d / %d" % (i, j))
    for (x, z) in RAIL:
        if not (on_top(x, z, 1.2) or on_deck(x, z, 0.2)):
            bad.append("rail vertex (%.1f, %.1f) not on solid floor" % (x, z))
    longest = max(math.hypot(RAIL[(i + 1) % n][0] - RAIL[i][0], RAIL[(i + 1) % n][1] - RAIL[i][1]) for i in range(n))
    notes.append("rail polygon: %d vertices, longest edge %.1f, area %.0f" % (n, longest, abs(poly_area(RAIL))))
    # floor everywhere inside the rail (a 1-stud grid)
    holes = 0
    for xi in range(-70, 71):
        for zi in range(-70, 80):
            if in_poly(xi, zi, RAIL) and not (on_top(xi, zi, 0.3) or on_deck(xi, zi, 0.0)):
                holes += 1
    if holes:
        bad.append("%d grid points inside the rail have no floor" % holes)
    # things that must stand inside the rail
    must = {"Spawn": SPAWN_L, "fountain": FOUNTAIN, "consign": CONSIGN, "basket": DECK_I}
    for nm, (x, z) in must.items():
        if not in_poly(x, z, RAIL):
            bad.append(nm + " outside the rail")
    sx, sz = SPAWN_L
    notes.append("island spawn: floor %.2f, %.1f studs inside the rail, %.1f from the return basket"
                 % (floor_y(sx, sz), poly_dist(sx, sz, RAIL), math.hypot(sx - DECK_I[0], sz - DECK_I[1])))
    for x0, x1, z0, z1, *_ in (HALL,):
        for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            if not in_poly(x, z, RAIL):
                bad.append("hall zone corner (%.1f, %.1f) outside the rail" % (x, z))
    # props on the top keep inside the rail
    for pl in place:
        if pl[7] != "Island" or pl[0] in ("skyrail", "skyroots", "skypier", "skywaterfall", "skyspring") or abs(pl[2] - TOP) > 2:
            continue
        lx, lz = pl[1] - CX, pl[3] - CZ
        if not in_poly(lx, lz, RAIL):
            bad.append("%s at (%.1f, %.1f) outside the rail" % (pl[0], lx, lz))
    # NPC seats apart and the auctioneer clear of the widest spinning lot
    for i in range(len(seat_pts)):
        for j in range(i + 1, len(seat_pts)):
            d = math.hypot(seat_pts[i][0] - seat_pts[j][0], seat_pts[i][1] - seat_pts[j][1])
            if d < 4.8:
                bad.append("NPC seats %d and %d only %.1f apart" % (i + 1, j + 1, d))
    # the tier-end balloon bunches: clear of the tiers and the spotlight towers, off the paths, inside the rail
    for bx, bz in BUNCH_ENDS:
        if hall_gap(bx, bz) < 1.5 or path_gap(bx, bz) < 1.5 or not in_poly(bx, bz, RAIL) or poly_dist(bx, bz, RAIL) < 3.0:
            bad.append("tier-end balloon bunch at (%.1f, %.1f) too close to the hall / a path / the rail" % (bx, bz))
    dspot = math.hypot(SPOT_X, SPOT_Z - PED_Z)
    notes.append("auctioneer %.1f studs from the lot (Bonkfather half width 3.65 + widest Mega sweep ~7.9 = 11.6)" % dspot)
    if dspot < 11.6:
        bad.append("auctioneer too close to the lot")
    # island placement
    dist = math.hypot(CX - 0, CZ - (-100))
    notes.append("island centre (%.0f, %.0f, %.0f): %.0f studs from (0, -100); south wall at z = %d" % (CX, TOP, CZ, dist, dw.BASE_Z[0] - 1))
    if dist < 350:
        bad.append("island closer than 350 studs to (0, -100)")
    # station
    c = ST_CLEAR
    notes.append("station at (%.1f, %.1f) yaw %.0f: clearances (beyond its %.1f footprint) %s"
                 % (STX, STZ, ST_YAW % 360, ST_R, ", ".join("%s %s" % (k, ("%.1f" % v) if isinstance(v, float) else v) for k, v in c.items())))
    notes.append("station arrival at (%.1f, %.1f): %.1f from the nearest prop, %.1f from the basket, lane %.1f, square rim %.1f"
                 % (SSX, SSZ, SS_PROP, SS_R, dw.lane_dist(SSX, SSZ) - 4,
                    math.hypot(SSX - dw.SQUARE[0], SSZ - dw.SQUARE[1]) - dw.SQUARE[2]))
    return notes, bad


def lua(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"')
    if isinstance(v, (int, float)):
        return fmt(v)
    if isinstance(v, dict):
        return "{ %s }" % ", ".join("%s = %s" % (k, lua(x)) for k, x in v.items())
    return "{ %s }" % ", ".join(lua(x) for x in v)


def template_json(name):
    parts = tparts(name)
    fx = T[name].fx if name in T else dw.TEMPLATES[name].fx
    return {"fx": list(fx), "parts": [dict(p) for p in parts], "size": None}


def bounds():
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for pl in place:
        if pl[7] != "Island":
            continue
        for p in part_world_points(pl):
            for i in range(3):
                lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
    for op in terrain:
        if op[0] == "cyl":
            pts = [(op[1] - op[5], op[2] - op[4] / 2, op[3] - op[5]), (op[1] + op[5], op[2] + op[4] / 2, op[3] + op[5])]
        else:
            pts = [(op[1] - op[4], op[2] - op[4], op[3] - op[4]), (op[1] + op[4], op[2] + op[4], op[3] + op[4])]
        if abs(op[3] - CZ) > 200:
            continue
        for p in pts:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], p[i])
    return lo, hi


def main():
    notes, bad = checks()
    for line in moved:
        print("decor nudged:", line)
    for line in notes:
        print(line)
    assert not bad, "layout problems:\n  " + "\n  ".join(bad)
    used = sorted({p[0] for p in place})
    missing = [n for n in used if n not in T and n not in dw.TEMPLATES]
    assert not missing, "unknown templates %s" % missing
    lo, hi = bounds()
    margin = 6.0
    BOUNDS = {"Min": [round(lo[0] - margin, 1), round(lo[1] - margin, 1), round(lo[2] - margin, 1)],
              "Max": [round(hi[0] + margin, 1), round(hi[1] + margin, 1), round(hi[2] + margin, 1)]}
    walls = []
    for a, b, fy in rail_edges():
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx_, nz_ = (b[1] - a[1]) / L, -(b[0] - a[0]) / L          # right-hand normal
        if in_poly(mx + nx_ * 0.5, mz + nz_ * 0.5, RAIL):
            nx_, nz_ = -nx_, -nz_                                  # point it outward
        yaw = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
        wx, wy, wz = W(mx + nx_ * 0.9, 18.0, mz + nz_ * 0.9)
        walls.append([round(wx, 3), round(wy, 3), round(wz, 3), round(L + 2.4, 3), 44.0, 1.2, round(yaw, 3)])
    rail_world = [[round(CX + x, 3), round(CZ + z, 3)] for x, z in RAIL]
    assert sum(1 for l in lights) <= LIGHT_BUDGET, "too many lights"

    tdata = {n: template_json(n) for n in used}
    lines = ["-- AUTO-GENERATED by tools/design_auction.py. Do not edit by hand.",
             "-- Sky Auction island + village balloon station (docs/SPEC_v4.md section 4), built by AuctionWorld.luau.",
             "-- World coordinates. CFrames are { x, y, z, rxDeg, ryDeg, rzDeg } = CFrame.new(x, y, z) * CFrame.Angles(rx, ry, rz).",
             "local A = {}", "",
             "A.Center = " + lua([CX, TOP, CZ]),
             "-- arrival on the island (feet level, yaw deg: 0 looks toward -Z = the hall) and in the village",
             "A.Spawn = " + lua([round(v, 3) for v in SPAWN]),
             "A.StationSpawn = " + lua([round(v, 3) for v in STATION_SPAWN]),
             "-- island volume for the fall rescue (terrain, props, islets; clouds left out)",
             "A.Bounds = " + lua(BOUNDS), "",
             "-- { \"cyl\", cx, cy, cz, h, r, mat } | { \"ball\", cx, cy, cz, r, mat }", "A.Terrain = {"]
    for op in terrain:
        lines.append("\t%s," % lua(op))
    lines += ["}", "", "-- part: { kind, sx, sy, sz, px, py, pz, rx, ry, rz, r, g, b, material, flags, transparency }",
              "-- flags: 8 = always collides, 4 = never collides (else WorldBuilder's template-name rules; sky* names never collide)",
              "A.Templates = {"]
    for k in used:
        d = tdata[k]
        lines.append("\t%s = { Fx = { %s }, Parts = {" % (k, ", ".join('"%s"' % f for f in d["fx"])))
        for p in d["parts"]:
            vals = [fmt(v) for v in p["s"] + p["p"] + p["r"]] + [str(c) for c in p["c"]]
            lines.append('\t\t{ "%s", %s, "%s", %d, %s },' % (p["t"], ", ".join(vals), p["m"], p.get("flags", 0), fmt(p["tr"])))
        lines.append("\t} },")
    lines += ["}", "", "-- { template, x, y, z, yawDeg, scale, attrs | false, group }  group: Island | Station | Sky",
              "A.Place = {"]
    for pl in place:
        lines.append("\t%s," % lua(pl))
    lines += ["}", "", "-- named functional parts; Parent: \"\" = SkyAuction itself, else the child Model / Folder of that name",
              "A.Anchors = {"]
    for a in anchors:
        lines.append("\t%s," % lua(a))
    lines += ["}", "", "A.Prompts = {"]
    for p in prompts:
        lines.append("\t%s," % lua(p))
    lines += ["}", "", "-- invisible walls along the rail: { x, y, z, sx, sy, sz, yawDeg }", "A.Walls = {"]
    for w in walls:
        lines.append("\t%s," % lua(w))
    lines += ["}", "", "-- the rail polygon (world x, z), closed", "A.Rail = {"]
    for p in rail_world:
        lines.append("\t%s," % lua(p))
    lines += ["}", "", "-- text boards: Front / Back = text on the -Z / +Z face (\"\" = none)", "A.Signs = {"]
    for s in signs:
        lines.append("\t%s," % lua(s))
    lines += ["}", "", "A.Lights = {"]
    for l in lights:
        lines.append("\t%s," % lua(l))
    lines += ["}", "", "A.Beams = {"]
    for b in beams:
        lines.append("\t%s," % lua(b))
    lines += ["}", "", "A.Emitters = {"]
    for e in emitters:
        lines.append("\t%s," % lua(e))
    lines += ["}", "", "-- floating labels: a BillboardGui (Size studs + SizePx pixels, StudsOffset = Offset) on an invisible holder at Pos;",
              "-- Lines: TextLabels with a rounded background, Box = { x, y, w, h } in the label's scale",
              "A.Billboards = {"]
    for b in billboards:
        lines.append("\t%s," % lua(b))
    lines += ["}", "", "-- extra ambient life markers for map.Life: { kind, x, y, z, radius, count }", "A.Life = {"]
    for lf in life:
        lines.append("\t%s," % lua(lf))
    lines += ["}", "", "return A", ""]
    with open(os.path.join(ROOT, "src", "server", "AuctionData.luau"), "w") as f:
        f.write("\n".join(lines))
    with open(os.path.join(ROOT, "tools", "preview", "auction.json"), "w") as f:
        json.dump({"center": [CX, TOP, CZ], "top": TOP, "F": F, "spawn": SPAWN, "stationSpawn": STATION_SPAWN, "bounds": BOUNDS,
                   "terrain": terrain, "templates": tdata, "place": place, "anchors": anchors, "prompts": prompts,
                   "walls": walls, "rail": rail_world, "signs": signs, "lights": lights, "beams": beams, "emitters": emitters,
                   "billboards": billboards, "life": life, "terrainColors": dw.TERRAIN_COLORS, "station": [STX, STZ, ST_YAW], "hall": HALL}, f)
    npart = lambda pl: len(tparts(pl[0]))  # noqa: E731
    by_group = {}
    for pl in place:
        by_group[pl[7]] = by_group.get(pl[7], 0) + npart(pl)
    fixed = len(anchors) + len(walls) + len(signs) + len(lights) + len(billboards) + 1     # + the Fx anchor
    total = sum(by_group.values()) + fixed
    print("terrain ops %d, placements %d, templates %d (own %d)" % (len(terrain), len(place), len(used), sum(1 for n in used if n in T)))
    big = sorted(((len(tparts(n)), n) for n in used), reverse=True)[:8]
    print("biggest templates:", ", ".join("%s %d" % (n, c) for c, n in big))
    print("parts: %s + anchors/walls/signs/light holders %d = %d (budget %d); lights %d (budget %d)"
          % (", ".join("%s %d" % kv for kv in sorted(by_group.items())), fixed, total, PART_BUDGET, len(lights), LIGHT_BUDGET))
    print("bounds", BOUNDS)
    assert total <= PART_BUDGET, "over the part budget"


if __name__ == "__main__":
    main()
