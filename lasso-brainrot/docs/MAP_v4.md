# Lasso a Brainrot - map v4: "Horseshoe Village" ranch layout

Layout judge's final spec for the ranch area. It answers the player's request: farms scattered at different
angles instead of in a ruler-straight grid, plus a lively, detailed village. The world agents build to it:
`tools/design_world.py` -> `src/server/WorldData.luau` and `tools/preview/world.json`,
`src/server/WorldBuilder.luau`, `tools/preview/world.js`. Contracts C1-C4 from the workflow brief stay binding;
this file only says where things go.

Sketch (top-down; +Z, the meadow, is up; +X is drawn on the LEFT, the way Roblox looks from above):
`/tmp/claude-0/-home-user-owner/58a688c9-e731-5e4f-a0b5-d2d93dfebb2d/scratchpad/MAP-judge/sketch.png`
Check script: `python3 judge.py` in that folder. It writes `layout.json` there, with every lane sampled after
smoothing. The scratch folder can be wiped, so everything needed to build is also copied into section 13 below.

---------------------------------------------------------------------------------------------------------------

## 1. The idea in one paragraph

A cobbled **Village Square** with a fountain sits right inside the Meme Meadow arch, the one spot every
catch-and-carry trip passes. The 8 farms stand in a loose **horseshoe** around it, open toward the meadow:
- two inner farms with their gates on the square;
- two corner farms by the meadow border;
- four farms in an outer ring around a **courtyard** with a duck pond.

Every farm is turned to its own angle and its gate faces the square. A kid who spawns at their farm
(SpawnCFrame looks out of the gate) therefore sees the square and the meadow arch ahead, never behind them.
All eight owner signs can be seen from the square.

The paths work like this:
- Three dirt **spoke lanes** (West, Middle, East) fan out from the square through the gaps between farms.
- Two courtyard links close the loops.
- A **farm loop** runs behind the barns.

The backcountry behind the loop holds a windmill hill, a brook with a watermill and a bridge, a mill pond,
a chicken farmyard, a pumpkin patch with a scarecrow, an orchard, a bee meadow and a clover field.

## 2. Why this layout (judge's comparison)

Fairness is measured the way kids move. Ranch.IsInOwnPlot counts you as home as soon as you step onto your
50x50 lawn from any side. The fences are 2.6-stud pickets and jump height is the default 7.2 studs. The meadow
edge (z = 10, |x| <= 120) is open. So players beeline from wherever they caught the brainrot. **Meadow trip**
= average straight-line distance from a 10-stud grid over Meme Meadow (|x| <= 110, z 15..185) to the nearest
point of the lawn.

| layout | ranch area | meadow trip avg | spread | worst spawn view vs arch | notes |
|---|---|---|---|---|---|
| today (4x2 grid) | x +-120, z -150..10 | 168 | -24% / +23% | 77 deg | the ruler grid the player dislikes |
| candidate "plaza village" | x +-150, z -340..10 | 250 | -34% / +47% | 149 deg | Plot7 trip 367 (over twice today's worst); spawn 160 studs from the arch; 3 gates face away from the meadow |
| candidate "rolling countryside" | x +-150, z -255..10 | 207 | -31% / +31% | 169 deg | lane-walk fairness bought by turning P1/P7/P8 away from the arch (P8 spawns facing the woods); P3/P6 share a column |
| **final "horseshoe village"** | **x +-170, z -240..10** | **186** | **-24% / +23%** | **32 deg** | as fair as today's grid, farms scattered and angled |

What the final layout takes from each candidate:
- **Rolling countryside:** the engine and checks (rotated-rectangle overlap, lane graph, bridges, flat
  margins), the brook with a bridge and watermill, back-strip barns with per-farm yard props, and the soft
  hills spilling over the walls.
- **Plaza village:** the cobbled plaza with a fountain as the hub, the colour themes so each farm reads as
  different, the weather vane on the signpost, pinwheel flower beds, the big swaying oak, the bee meadow, the
  veggie patch with a scarecrow, and the windmill plus chicken farmyard corner.

The ranch is 40 studs wider than both candidates (walls at x = +-171). That room is what lets 8 angled farms
sit in a fair, smile-shaped band instead of a deep three-tier stack. Terrain is unaffected: the grass floor
block is already 640 studs wide.

## 3. Conventions

- World axes as in Roblox. The meadow arch is at (0, 10) and the zones lie toward +Z.
- **Yaw (C1):** `CFrame = CFrame.new(x, 0, z) * CFrame.Angles(0, math.rad(yawDegrees), 0)`. Plot-local +Z is
  the front (gate, owner Sign) and points to world `(sin yaw, cos yaw)`. Local -Z is the back (barn strip).
  Plot-local (lx, lz) maps to world `(x + lx*cos(yaw) + lz*sin(yaw), z - lx*sin(yaw) + lz*cos(yaw))`.
- Standing at the gate looking into the plot (facing local -Z), local +X is on your right.
- **Footprint** used by every check, in plot-local space: x -25..25, z -37..25. That is the 50x50 lawn plus a
  12-stud barn strip behind it (lz -37..-25). The gate apron (sign at lz 26.2, lane centre at lz 31) is kept
  clear.

## 4. Ranch area, walls, ground

- **Ranch area: x -170..170, z -240..10.** In design_world.py, `BASE_Z = (-240, 10)`.
- **Walls** (WorldBuilder, invisible, as today):
  - x = +-171 for z -241..10;
  - a south wall at z = -241 spanning x -171..171;
  - shoulder walls at z = 10 (or 11) for 121 <= |x| <= 171, which close the ranch where it is wider than the
    meadow;
  - the meadow and zone side walls stay at x = +-121, but now start at z = 10;
  - replace the hard-coded `baseZMin = -150` in WorldBuilder.
- **The meadow edge stays open** for |x| <= 120 (no hedge or wall across it). Decorate it with a low flower
  strip and a few bushes with CanCollide = false.
- **Flat ground (C1):** the whole ranch floor is the existing y = 0 grass block. Every non-flat thing keeps at
  least 6 studs from every footprint: hills, ponds, the brook (at least 8 from the water edge) and the windmill
  hill. Lanes are flat Ground terrain with the top at y = 0.
- **Outside hills:**
  - For z < 10, call `outside_x(..., wall = 171)` so they never bulge inside.
  - Move the trees that stood outside the wall at |x| 126..150 for z < 10 to |x| >= 178.
  - The "behind the ranches" hill row at `BASE_Z[0] - 55` lands at z ~ -295, outside.
  - Suggested extra ring, used in the sketch: balls of r ~36 at (x, -282) for x = -220..220 step 55, and at
    (+-210, z) for z = -240..0 step 48.
- **Inner soft hills**, terrain balls with ground radius as listed. They keep the flat margin and may spill
  over the walls:
  - Windmill Hill (16, -230) r 12, with the windmill on top;
  - (-140, -240) r 14;
  - (124, -240) r 14;
  - (166, -42) r 10, a knoll behind Plot2's barn.
- **Remove the old ranch content:**
  - the x = 0 Ground strip for z < 10 (keep the meadow part, z 10..190);
  - the cross paths at z = -75 and z = -8;
  - the tree row at `BASE_Z[0] + 6`;
  - the lamps at x = 6.5 for z < 10;
  - the random ranch flowers and tulip rows;
  - the old WINDMILL (150, -75), WELL (-24, 1) and SIGNPOST (11, 1.5) constants and their hay;
  - `free_near_plot` / `PLOT_X` / `PLOT_Z` (use the plot list below).

## 5. The 8 plots (WorldData.Plots, C1)

Index order is the order Ranch hands plots out, shortest meadow trip first. Plot1 is also the nearest to the
spawn. Emit exactly this list, `{x, z, yawDegrees, variant}`:

```lua
W.Plots = {
	{ -43.0, -54.0, 47, "red" },     -- Plot1 Square Farm West
	{ 104.5, -35.5, -72, "sky" },    -- Plot2 Meadow Corner Farm
	{ -121.5, -27.5, 82, "sunny" },  -- Plot3 Oak Corner Farm
	{ 40.0, -71.0, -42, "berry" },   -- Plot4 Square Farm East
	{ -114.0, -102.0, 62, "mint" },  -- Plot5 Willow Farm
	{ 116.0, -118.0, -16, "peach" }, -- Plot6 Orchard Farm
	{ -51.0, -144.0, 31, "grape" },  -- Plot7 Pond Farm
	{ 18.0, -151.0, 19, "cream" },   -- Plot8 Windmill Farm
}
```

In world.json: `"plots": [{"x": -43, "z": -54, "yaw": 47, "variant": "red"}, ...]`, same order.
WorldBuilder and world.js both read this list. The hand-mirrored grid goes away.

| # | name | gate point (plot-local 0,31) | gate faces | meadow trip | lane walk arch -> gate | walk spawn -> gate | spawn view off arch |
|---|---|---|---|---|---|---|---|
| 1 | Square Farm West | (-20.3, -32.9) | the square (NE) | 142 | 56 | 34 | 22 deg |
| 2 | Meadow Corner Farm | (75.0, -25.9) | west, toward the square | 150 | 108 | 86 | 8 deg |
| 3 | Oak Corner Farm | (-90.8, -23.2) | east, toward the oak green and square | 154 | 124 | 102 | 12 deg |
| 4 | Square Farm East | (19.3, -48.0) | the square (NW) | 156 | 69 | 47 | 24 deg |
| 5 | Willow Farm | (-86.6, -87.4) | the West Lane (ENE) | 207 | 172 | 150 | 20 deg |
| 6 | Orchard Farm | (107.5, -88.2) | the Plot6 lane (NNW) | 226 | 164 | 142 | 32 deg |
| 7 | Pond Farm | (-35.0, -117.4) | the courtyard pond (NE) | 227 | 173 | 151 | 16 deg |
| 8 | Windmill Farm | (28.1, -121.7) | the courtyard (NNE) | 229 | 168 | 146 | 31 deg |

Plot construction (functionally as today, transformed by the plot CFrame):
- **Base, curb, Pads (5x4, Pad1..Pad20), Sign at lz 26.2 and fences on 3 sides.** Everything is placed in
  plot-local space through `plot.CFrame`.
- **Attribute Yaw** (number, radians) goes on each Plot Model and each Pad. Plot table fields follow C1.
- **SpawnCFrame** stands just outside the gate on the lane and faces away from the plot. LookVector is local
  -Z, so use ZVector for "out of the gate":
  `local p = plot.CFrame:PointToWorldSpace(Vector3.new(0, 4, 31)); SpawnCFrame = CFrame.lookAt(p, p + plot.CFrame.ZVector)`.
- **Barn strip.** Move the barn out of the lawn into the back strip (lz -37..-25): the barn on the variant's
  side, the yard props on the other side (section 9). The old `barn0` entry at (-16.5, -19.5) inside the lawn
  goes. The lawn then holds only the pads, fences and sign.
- **Lawn height.** The lawn sits on y = 0 ground and the Base keeps its 0.6 raise as today.

## 6. Village Square, spawn, signpost

- **Square:** a Cobblestone terrain disc, centre (0, -24), radius 18, top at y = 0, plus a 1-stud part curb
  ring (gaps at the lane mouths).
- **Arch approach:** a 12-wide cobbled strip from the arch (0, 10) to the square's north rim (0, -6).
- **Fountain:** centre (0, -24), radius 5. A round basin with a 2-tier spout, water parts with CanCollide false
  on the water. Keep it under ~7 studs tall so it never hides the arch from the spawn.
- **Spawn pad:** the SpawnLocation (10x10) at (0, 0.5, -12), facing +Z, so a new player looks straight through
  the arch into the meadow.
- **Zone signpost:** (-18, 0, -1), yaw 0. The zone arrows point +Z and the "Ranches" back arrow points -Z.
  Put a **weather vane** on top (Spin 12, axis Y).
- **Lane mouths on the rim**, compass angle a, where a point is (18 sin a, -24 + 18 cos a):

  | angle | mouth |
  |---|---|
  | 0 | arch approach |
  | 92 | East Lane |
  | 138 | drive to Plot4 |
  | 180 | Middle Lane |
  | 246 | drive to Plot1 |
  | 295 | West Lane |

  Keep each mouth clear for 5 studs either side of its centreline (6 for the 12-wide arch approach).
- **Bunting poles:** 4 poles (Sway 6) at radius 17, compass 40 / 112 / 213 / 325, at
  (10.9, -11.0), (15.8, -30.4), (-9.3, -38.3) and (-9.8, -10.1). Each is at least 3 studs from every lane edge
  and from the spawn pad. Bunting flags strung pole to pole at ~11 studs, with CanCollide false. Flower tubs at
  the foot of each pole and 2 benches facing the fountain between the poles.
- **Optional, helps kids:** a tiny fingerpost at each lane mouth showing the farm colours or numbers it leads
  to. West = 3, 5, 7. Middle = 7, 8. East = 2, 6.

## 7. Paths (dirt lanes, 8 wide, Ground terrain, top at y = 0)

**Smoothing.** Each lane is the control polyline below, smoothed by Chaikin corner cutting, 3 iterations,
endpoints kept:

```python
def chaikin(pts, iters=3):
    for _ in range(iters):
        out = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            q = (0.75*a[0] + 0.25*b[0], 0.75*a[1] + 0.25*b[1]); r = (0.25*a[0] + 0.75*b[0], 0.25*a[1] + 0.75*b[1])
            if i > 0: out.append(q)
            if i < len(pts) - 2: out.append(r)
        out.append(pts[-1]); pts = out
    return pts
```

After smoothing, a lane end that stops within 8 studs of another lane gets one extra point on that lane, so the
junction closes.

**Stamping.** Stamp the smoothed polyline with FillCylinder discs (radius 4, height 4, centre y = -2) every 2-3
studs, or with FillBlock segments, using Ground material. The arch approach and the square ring are Cobblestone
(part of the square), not dirt.

| lane | control points (x, z) | what it does |
|---|---|---|
| arch | (0,10) (0,-6) (0,-12) | cobbled approach into the square |
| square_ring | circle r 12 around (0,-24), points every 15 deg | walkable cobbles around the fountain (walk graph only) |
| west | (-11.3,-19.9) (-26,-10) (-44,-10) (-58,-22) (-74,-38) (-84,-48) (-91,-55) (-94.5,-63) (-97.0,-68.0) (-92.3,-76.9) (-86.6,-87.5) (-81.0,-98.0) (-78.2,-103.3) | square -> past Plot1's gate corner -> along Plot1's side -> gap between Plot3, Plot1 and Plot5 -> across Plot5's front |
| sw_leg | (-71,-104) (-71,-110) (-72.8,-116) (-78,-122) (-84.4,-128) (-90.8,-134) (-97,-140) (-103.4,-146) (-109.6,-152) (-113,-160) (-113,-172) (-109,-194) | corridor between Plot5 and Plot7 -> **Mill Bridge** over the brook -> farm loop |
| east | (11.8,-21.9) (28,-22.5) (47.5,-29.5) (58,-42.5) (68.35,-55.8) (78,-66.6) (88,-77.6) (99.5,-90.5) | square -> past Plot4's gate corner -> gap between Plot2 and Plot4 -> joins the Plot6 lane |
| p6front | (78.6,-96.5) (88.2,-93.7) (99.5,-90.5) (107.5,-88.2) (119.0,-84.9) (128.6,-82.1) (138.2,-79.4) (152,-84) (157,-110) (157,-148) | across Plot6's front -> along the east wall -> farm loop |
| middle | (0,-36) (-1.5,-50) (-2,-62) (-4,-80) (-8,-98) | square -> straight between the two inner farms -> courtyard fork |
| court_w | (-8,-98) (-14,-112) (-16.2,-128.8) (-24.7,-123.6) (-35.0,-117.4) (-45.3,-111.3) (-53.9,-106.1) (-64.2,-99.9) (-72,-103) | courtyard -> across Plot7's front -> West Lane (west loop) |
| court_e | (-8,-98) (-4.1,-110.6) (7.3,-114.5) (16.7,-117.8) (28.1,-121.7) (39.4,-125.6) (48.9,-128.9) (58,-116) (70,-106) (78.6,-96.5) | courtyard -> across Plot8's front -> Plot6 lane (east loop) |
| drive1 | (-11.0,-28.9) (-20.3,-32.9) | square -> Plot1 gate |
| drive4 | (8.5,-32.5) (19.3,-48.0) | square -> Plot4 gate |
| drive2 | (52.75,-36) (75.0,-25.9) | East Lane -> Plot2 gate |
| drive3 | (-62,-26) (-90.8,-23.2) | West Lane -> Plot3 gate |
| loop | (-109,-194) (-74,-204) (-30,-209) (20,-209) (66,-199) (104,-183) (136,-171) (157,-148) | farm loop behind the back ring |

- **Mill Bridge:** where sw_leg crosses the brook, at (-113.0, -167.3), yaw 177.8. The `bridge0` template runs
  along its local Z. The crossing angle is 59 deg.
- **Loops:**
  - west: square -> West Lane -> court_w -> courtyard -> Middle Lane -> square;
  - east: square -> East Lane -> Plot6 lane -> court_e -> courtyard -> Middle Lane -> square;
  - back: farm loop <-> sw_leg / Plot6 lane.
- Every gate lies on a lane that runs across the farm's front, or on a drive that leaves the gate straight out.
- **Small decor along lanes:** flowers, little lamps (at most every 30 studs), stepping stones, bushes. Keep it
  at least 1 stud off the lane edge and at least 2 off any lawn, with CanCollide/CanQuery/CanTouch false.

## 8. Water and landmarks

**Brook.** Water 5 wide, surface about y -0.6, sand banks. Control points (Chaikin x3 like the lanes):
(-176,-150) (-160,-151) (-146,-154) (-133,-158) (-120,-163.5) (-108,-170) (-98,-175.5) (-90,-180). It comes in
under the west wall, passes the watermill and the Mill Bridge, and ends in the Mill Pond. The water edge stays
at least 8 from every footprint.

All landmarks below keep at least 3 studs from every footprint (water at least 6), at least 1 from lane edges,
and stay clear of each other and of the gate aprons.

| landmark | centre (x, z) | radius | notes |
|---|---|---|---|
| Village Pond | (-27, -93) | 8 | courtyard pond. Water surface ~y -0.6; lily pads, reeds, a little duck house; sand rim inside r 10.5 |
| Mill Pond | (-90, -181) | 8 | end of the brook, same build |
| Watermill | (-131, -167) | 5 | hut on the brook's south bank. **Wheel** hangs over the water, pivot at its axle; Spin 40, axis X, with X along the axle (perpendicular to the flow) |
| Big Oak | (-76, -8) | 7 | big round oak on the green between the square and Plot3; Sway 2; canopy ~9-12 high |
| Flower bed E | (55, -12) | 5 | flowers + 2 pinwheels (Spin 120, axis Z) |
| Flower bed W | (-48, 3) | 4 | flowers + 2 pinwheels (Spin 120, axis Z) |
| Hay & cart | (36, 2) | 4 | hay bales and a wooden cart by the meadow border |
| Windmill | (16, -230) | 7 | on Windmill Hill, faces north (yaw 0) so the blades are seen from the village. **Blades are their own Model pivoted at the hub; Spin 30, axis Z** |
| Chicken farmyard | (-68, -224) | 10 | coop, little fence, well, feed sacks |
| Haystacks | (-32, -228) | 5 | round haystacks |
| Pumpkin patch | (66, -223) | 12 | rows of big glossy pumpkins and leaves |
| Scarecrow | (84, -212) | 1.5 | Sway 3; holds a pinwheel (Spin 90, axis Z) |
| Orchard | (140, -206) | 14 | ~8 apple/peach/blossom trees in jittered rows; 3 of them Sway 1.5 |
| Bee meadow | (106, -214) | 6 | 3-4 striped hives + flowers |
| Clover field | (-140, -204) | 12 | low clover and little flowers |
| Picnic | (-42, -100) | 3 | checkered blanket + basket by the Village Pond |
| Sunflower patch | (68, -168) | 8 | tall sunflowers inside the loop |

**Hedgerows** (polylines, ~3 wide, ~3 tall, may collide):
- (-152,-62) (-142,-66) (-130,-68), between Plot3's and Plot5's barns;
- (84,-128) (88,-148) (94,-168), along Plot6's west side.

**Tree clumps** (x, z, radius): (-160,2,6), (160,2,6), (-16.8,-150,4) (the courtyard tree, Sway 2),
(-158,-128,5), (45,-175,5), (60,-150,4), (-104,-226,5), (-8,-232,4), (92,-232,4). Trunks may collide;
canopies must not (see section 11).

## 9. Per-plot variants (every farm different)

`variant` is a colour theme. The world agent maps it to barn wall and roof colours, fence trim, the sign frame
colour and the yard props in the back strip (lz -37..-25). "Barn side" is which half of the back strip holds
the barn: L = plot-local -X, R = +X. The yard props take the other half.

| plot | variant | barn | roof / trim | barn side | yard props (other half of the back strip) | spin / sway |
|---|---|---|---|---|---|---|
| 1 Square Farm West | red | classic red (206,52,56) | white | L | tall white silo + sunflower row along the outside of the fence | silo weather vane Spin 15 Y |
| 2 Meadow Corner Farm | sky | sky blue (80,160,235) | white | R | 3 beehives + blue flower bed | 2 pinwheels Spin 120 Z |
| 3 Oak Corner Farm | sunny | sunny yellow (250,205,60) | red-orange | L | round haystacks + hay cart | barn-roof flag Sway 4 |
| 4 Square Farm East | berry | candy pink (240,110,170) | white | R | veggie garden (carrots, cabbages) + mini scarecrow | scarecrow Sway 3 |
| 5 Willow Farm | mint | mint green (90,205,150) | white | R | chicken coop + flower bed | - |
| 6 Orchard Farm | peach | peach orange (250,150,80) | brown | L | 3 small fruit trees + haystacks | 1 fruit tree Sway 1.5 |
| 7 Pond Farm | grape | grape purple (150,90,210) | golden yellow | R | pumpkin patch + silo | silo weather vane Spin 15 Y |
| 8 Windmill Farm | cream | cream white (250,240,220) | red | L | chicken coop + veggie garden | - |

Keep every plot's lawn identical (pads, fences, sign). The variety lives in the barn strip, the fence trim and
the sign frame colour.

## 10. Life markers (WorldData.Life, C2) - ranch area

Format `{kind, x, y, z, radius, count}`, world coordinates. Ducks and Fish y = the pond water surface (set it to
the surface height actually built). Ground kinds have y = 0. Total: 24 markers, 74 critters. At most 58 have
their marker within 140 studs of any one spot, under the C4 PC cap of 60; the life agent halves the counts on
touch devices.

| kind | x | y | z | radius | count | where |
|---|---|---|---|---|---|---|
| Ducks | -27 | -0.6 | -93 | 5 | 3 | Village Pond |
| Fish | -27 | -0.6 | -93 | 5 | 2 | Village Pond |
| Ducks | -90 | -0.6 | -181 | 5 | 2 | Mill Pond |
| Fish | -90 | -0.6 | -181 | 5 | 1 | Mill Pond |
| Fireflies | -27 | 2 | -93 | 14 | 5 | over the Village Pond |
| Fireflies | -90 | 2 | -181 | 14 | 4 | over the Mill Pond |
| Butterflies | 55 | 2 | -12 | 8 | 3 | Flower bed E |
| Butterflies | -48 | 2 | 3 | 8 | 3 | Flower bed W |
| Butterflies | 0 | 2 | -2 | 22 | 3 | square / arch approach |
| Butterflies | -140 | 2 | -204 | 14 | 3 | Clover field |
| Butterflies | 66 | 2 | -223 | 14 | 2 | Pumpkin patch |
| Butterflies | 68 | 2 | -168 | 10 | 2 | Sunflower patch |
| Bees | 106 | 2 | -214 | 8 | 4 | Bee meadow |
| Bees | 140 | 3 | -206 | 14 | 3 | Orchard |
| Bees | 130.3 | 2 | -56.5 | 5 | 4 | Plot2 (sky) beehives |
| Birds | 0 | 46 | -100 | 70 | 5 | flock circling high over the village |
| Birds | 16 | 38 | -230 | 30 | 3 | around the windmill |
| Chickens | -68 | 0 | -224 | 8 | 4 | Chicken farmyard |
| Chickens | -147.0 | 0 | -106.0 | 4 | 3 | Plot5 (mint) coop, inside its barn strip |
| Chickens | 19.3 | 0 | -184.2 | 4 | 3 | Plot8 (cream) coop, inside its barn strip |
| Bunnies | -140 | 0 | -204 | 11 | 3 | Clover field |
| Bunnies | -76 | 0 | -12 | 6 | 2 | under the Big Oak |
| Leaves | -76 | 9 | -8 | 7 | 4 | Big Oak canopy |
| Leaves | 140 | 6 | -206 | 14 | 3 | Orchard canopies |

Ground critters never walk into a lawn or into water. The two yard-chicken circles stay inside their farm's
barn strip, off the lawn. The desert, volcano and snow kinds belong to zones 2-4, not the ranch.

## 11. Spinning / swaying props (C3) and camera friendliness

Spin props (number attribute `Spin`, deg/s, plus `SpinAxis` in the model's own pivot space):

| prop | position | Spin | SpinAxis |
|---|---|---|---|
| Windmill blades | (16, -230) | 30 | Z |
| Watermill wheel | (-131, -167) | 40 | X |
| Signpost weather vane | (-18, -1) | 12 | Y |
| Pinwheels, both flower beds | (55, -12), (-48, 3) | 120 | Z |
| Scarecrow pinwheel | (84, -212) | 90 | Z |
| Silo vanes on red and grape | (Plot1, Plot7) | 15 | Y |
| Pinwheels on sky | (Plot2) | 120 | Z |

Sway props (number attribute `Sway`, amplitude in degrees):

| prop | position | Sway |
|---|---|---|
| Big Oak | (-76, -8) | 2 |
| Courtyard tree | (-16.8, -150) | 2 |
| 3 orchard trees | around (140, -206) | 1.5 |
| Scarecrow | (84, -212) | 3 |
| 4 square bunting poles | section 6 | 6 |
| Sunny barn flag | (Plot3) | 4 |
| Berry scarecrow | (Plot4) | 3 |
| Peach fruit tree | (Plot6) | 1.5 |

Build each with a sensible pivot: blade hub, wheel axle, vane pin, trunk base, pole base.

**Phone camera.** Roblox's camera pops in only for opaque parts with CanCollide = true. So give everything above
head height near lanes, the square and the lawns CanCollide = false: canopies, bunting, flags, sunflower heads,
signs' decorative tops. Keep canopies at least 3 studs horizontally off lane edges and lawns. Nothing taller
than the fountain stands between the spawn pad and the arch.

## 12. Performance (C4)

- **Parts budget:** total map parts (excluding creatures) <= 17000; the README quotes ~11,700 today. Suggested
  ranch share: about 2500-3500 new parts (8 barn strips ~120 each, landmarks, clumps, lane-side decor).
  - **v4 update (supersedes the 17000 cap):** v4 adds the Sky Auction island and ranch upgrades.
    - At boot the map is 17,871 parts: 15,976 world plus 1,895 island and village balloon station.
    - Each maxed ranch adds about 572 parts. With 8 maxed ranches the map reaches about 22,445, plus about 3,100
      creature parts.
    - This is accepted. The new hard ceiling is 23,000 map parts, excluding creatures.
    - Before adding anything big, trim first: island clouds and islets, or level 4-5 garden and trim parts.
    - See `docs/SPEC_v4.md` §8.
- **Part settings:**
  - everything is anchored;
  - parts smaller than ~1.5 studs get CastShadow = false;
  - small decor gets CanCollide/CanQuery/CanTouch = false;
  - no MeshParts or unions.
- **Terrain is free in parts.** Lanes, the square, ponds, the brook and hills are terrain.

## 13. All data in one block (copy of design.py, for the generator)

```json
{
 "area": {"x_min":-170.0,"x_max":170.0,"z_min":-240.0,"z_max":10.0},
 "square": {"x":0,"z":-24,"r":18},
 "fountain": {"x":0,"z":-24,"r":5},
 "spawn": {"x":0.0,"z":-12.0,"size":10,"facing":"+Z"},
 "signpost": {"x":-18.0,"z":-1.0,"yaw":0.0},
 "plots": [[-43.0,-54.0,47.0,"red"],[104.5,-35.5,-72.0,"sky"],[-121.5,-27.5,82.0,"sunny"],[40.0,-71.0,-42.0,"berry"],[-114.0,-102.0,62.0,"mint"],[116.0,-118.0,-16.0,"peach"],[-51.0,-144.0,31.0,"grape"],[18.0,-151.0,19.0,"cream"]],
 "laneWidth": 8.0,
 "laneControl": {"arch":[[0.0,10.0],[0.0,-6.0],[0.0,-12.0]],"square_ring":[[0.0,-12.0],[3.11,-12.41],[6.0,-13.61],[8.49,-15.51],[10.39,-18.0],[11.59,-20.89],[12.0,-24.0],[11.59,-27.11],[10.39,-30.0],[8.49,-32.49],[6.0,-34.39],[3.11,-35.59],[0.0,-36.0],[-3.11,-35.59],[-6.0,-34.39],[-8.49,-32.49],[-10.39,-30.0],[-11.59,-27.11],[-12.0,-24.0],[-11.59,-20.89],[-10.39,-18.0],[-8.49,-15.51],[-6.0,-13.61],[-3.11,-12.41],[-0.0,-12.0]],"west":[[-11.28,-19.9],[-26.0,-10.0],[-44.0,-10.0],[-58.0,-22.0],[-74.0,-38.0],[-84.0,-48.0],[-91.0,-55.0],[-94.5,-63.0],[-96.96,-68.02],[-92.26,-76.85],[-86.63,-87.45],[-80.99,-98.04],[-78.18,-103.34]],"sw_leg":[[-71.0,-104.0],[-71.0,-110.0],[-72.8,-116.0],[-78.0,-122.0],[-84.4,-128.0],[-90.8,-134.0],[-97.0,-140.0],[-103.4,-146.0],[-109.6,-152.0],[-113.0,-160.0],[-113.0,-172.0],[-109.0,-194.0]],"east":[[11.82,-21.92],[28.0,-22.5],[47.5,-29.5],[58.0,-42.5],[68.35,-55.8],[78.0,-66.6],[88.0,-77.6],[99.5,-90.5]],"p6front":[[78.62,-96.47],[88.23,-93.71],[99.48,-90.49],[107.46,-88.2],[118.99,-84.89],[128.6,-82.14],[138.22,-79.38],[152.0,-84.0],[157.0,-110.0],[157.0,-148.0]],"middle":[[0.0,-36.0],[-1.5,-50.0],[-2.0,-62.0],[-4.0,-80.0],[-8.0,-98.0]],"court_w":[[-8.0,-98.0],[-14.0,-112.0],[-16.18,-128.76],[-24.75,-123.61],[-35.03,-117.43],[-45.32,-111.25],[-53.89,-106.1],[-64.18,-99.92],[-72.0,-103.0]],"court_e":[[-8.0,-98.0],[-4.06,-110.62],[7.29,-114.53],[16.75,-117.78],[28.09,-121.69],[39.44,-125.6],[48.89,-128.85],[58.0,-116.0],[70.0,-106.0],[78.62,-96.47]],"drive1":[[-10.98,-28.88],[-20.33,-32.86]],"drive4":[[8.49,-32.49],[19.26,-47.96]],"drive2":[[52.75,-36.0],[75.02,-25.92]],"drive3":[[-62.0,-26.0],[-90.8,-23.19]],"loop":[[-109.0,-194.0],[-74.0,-204.0],[-30.0,-209.0],[20.0,-209.0],[66.0,-199.0],[104.0,-183.0],[136.0,-171.0],[157.0,-148.0]]},
 "creek": {"width":5.0,"control":[[-176,-150],[-160,-151],[-146,-154],[-133,-158],[-120,-163.5],[-108,-170],[-98,-175.5],[-90,-180]]},
 "bridges": [{"lane":"sw_leg","x":-113.0,"z":-167.3,"yaw":177.8}],
 "hills": [[16,-230,12],[-140,-240,14],[124,-240,14],[166,-42,10]],
 "landmarks": [["Village Pond","pond",-27,-93,8],["Mill Pond","pond",-90,-181,8],["Watermill","mill",-131,-167,5],["Big Oak","oak",-76,-8,7],["Flower bed E","flowers",55,-12,5],["Flower bed W","flowers",-48,3,4],["Hay & cart","hay",36,2,4],["Windmill","windmill",16,-230,7],["Chicken farmyard","coop",-68,-224,10],["Haystacks","hay",-32,-228,5],["Pumpkin patch","pumpkins",66,-223,12],["Scarecrow","scarecrow",84,-212,1.5],["Orchard","orchard",140,-206,14],["Bee meadow","beehives",106,-214,6],["Clover field","flowerfield",-140,-204,12],["Picnic","picnic",-42,-100,3],["Sunflower patch","flowers",68,-168,8]],
 "hedges": [[[-152,-62],[-142,-66],[-130,-68]],[[84,-128],[88,-148],[94,-168]]],
 "clumps": [[-160,2,6],[160,2,6],[-16.8,-150,4],[-158,-128,5],[45,-175,5],[60,-150,4],[-104,-226,5],[-8,-232,4],[92,-232,4]],
 "spinSway": [["Windmill blades",16,-230,"Spin",30,"Z"],["Watermill wheel",-131,-167,"Spin",40,"X"],["Signpost weather vane",-18,-1,"Spin",12,"Y"],["Pinwheels bed E",55,-12,"Spin",120,"Z"],["Pinwheels bed W",-48,3,"Spin",120,"Z"],["Scarecrow",84,-212,"Sway",3,""],["Scarecrow pinwheel",84,-212,"Spin",90,"Z"],["Big Oak",-76,-8,"Sway",2,""],["Courtyard tree",-16.8,-150,"Sway",2,""],["Orchard trees (3 of them)",140,-206,"Sway",1.5,""],["Square bunting poles (4)",0,-24,"Sway",6,""]],
 "life": [["Ducks",-27,-0.6,-93,5,3],["Fish",-27,-0.6,-93,5,2],["Ducks",-90,-0.6,-181,5,2],["Fish",-90,-0.6,-181,5,1],["Fireflies",-27,2,-93,14,5],["Fireflies",-90,2,-181,14,4],["Butterflies",55,2,-12,8,3],["Butterflies",-48,2,3,8,3],["Butterflies",0,2,-2,22,3],["Butterflies",-140,2,-204,14,3],["Butterflies",66,2,-223,14,2],["Bees",106,2,-214,8,4],["Bees",140,3,-206,14,3],["Birds",0,46,-100,70,5],["Birds",16,38,-230,30,3],["Chickens",-68,0,-224,8,4],["Bunnies",-140,0,-204,11,3],["Bunnies",-76,0,-12,6,2],["Leaves",-76,9,-8,7,4],["Leaves",140,6,-206,14,3],["Butterflies",68,2,-168,10,2],["Chickens",-147.0,0,-106.0,4,3],["Chickens",19.3,0,-184.2,4,3],["Bees",130.3,2,-56.5,5,4]]
}
```

## 14. Checks (judge.py, final run: RESULT: ALL CHECKS PASS)

**Plots, walls and lanes:**
- Exactly 8 plots. Footprints never overlap; the smallest gaps are P2-P4 12.5, P7-P8 12.9, P1-P3 13.1 and
  P1-P7 13.8 (at least 10 required).
- Walls: the closest footprint corner is 8.4 studs from a wall (at least 8 required).
- Lanes: every lane edge is at least 1.5 from every foreign footprint; the tightest are 1.9 by Plot1 at the
  Middle and West Lanes. Gates sit 2.0 behind their own lane edge by design.
- Lanes stay inside the walls, and the square is 8.9 from the nearest footprint.
- Every gate is on its lane, either across the front or as a straight drive. Every gate connects to the arch
  and to the spawn.

**Fairness:**
- Meadow trip (straight line):

  | plot | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 |
  |---|---|---|---|---|---|---|---|---|
  | trip | 142 | 150 | 154 | 156 | 207 | 226 | 227 | 229 |

  Average 186, spread -24% / +23% (+-25% allowed). Index order follows the trip, and Plot1 is the nearest to
  the spawn (walk 34).
- Lane detour (lane walk from the arch / straight line to the gate): 1.13..1.32 (at most 1.5). Following the
  paths never costs much more than walking straight.
- For information, the lane-only trip (average meadow -> arch 114 + lane walk) spreads -30% / +18%. It is not
  binding: kids beeline over the open meadow edge and hop the low fences.

**Orientation and variety:**
- Spawn view vs the direction to the arch: 8..32 deg for all 8 farms (at most 45).
- Yaws 47, -72, 82, -42, 62, -16, 31, 19: none within 4 deg of a multiple of 90. The smallest difference
  between any two is 12 deg.
- No shared rows or columns: centres differ by at least 7.5 in x and 7.0 in z.
- All 8 variants differ.

**Decor:**
- The spawn pad lies on the square, 2.0 from the fountain rim. The signpost is 8.6 off the nearest lane edge.
- Water stays at least 6 from every footprint: Village Pond 6.4, Mill Pond 6.8, brook at least 8.
- Hills keep a 6-stud flat margin. There is one bridge, at a 59 deg crossing.
- Landmarks, hedges and tree clumps are clear of plots, gates, lanes, the square and each other.

**Life:**
- Every kind is from the C2 list and every marker is inside the walls. Ducks and Fish sit inside a pond, ground
  kinds stay off lawns and water, Leaves are under trees, and Birds fly at y >= 30.
- At most 58 critters are within 140 studs of any spot.

## 15. Notes for the integrator

- **Ranch.luau:** nothing beyond the planned change. Creatures on pads use `CFrame.Angles(0, plot.Yaw + math.pi, 0)`
  so they face out of the gate, toward the square. `IsInOwnPlot` tests `plot.CFrame:PointToObjectSpace`, which
  is already the case in the current Ranch.luau.
- **Main.server.luau:** it already teleports to `plot.SpawnCFrame` (section 5).
- **Config.luau:** no change. `Config.MapHalfWidth` (120) stays the meadow/zone half width; the ranch's +-170
  lives only in WorldBuilder and design_world.py.

## 16. As built (world agent, round 1: the ranch village)

Everything above is implemented in `tools/design_world.py` (section "v4"), `src/server/WorldBuilder.luau` and
`tools/preview/world.js`. Regenerate with `python3 tools/design_world.py`; it prints the part budget.

**New WorldData fields** (the same data is in `tools/preview/world.json`):

| field | format | read by |
|---|---|---|
| `W.Plots` | `{ x, z, yawDeg, variant }` x 8, Plot index order | WorldBuilder `buildPlot`, world.js `plots()` |
| `W.PlotProps` | `{ [variant] = { { template, lx, ly, lz, yawDeg, scale, attrs? }, ... } }`, plot-local | same |
| `W.PlotColors` | `{ [variant] = "#rrggbb" }` (sign frame) | same |
| `W.Life` | `{ kind, x, y, z, radius, count }` (contract C2) | WorldBuilder `buildLife` -> `workspace.Map.Life` |
| `W.Ranch` | `{ XMin, XMax, ZMin, ZMax, Spawn = { x, y, z } }` | walls and the SpawnLocation |
| `W.Water` | `{ Color, Transparency, Reflectance, WaveSize, WaveSpeed }` | `Terrain.Water*` |
| `W.Place[i][7]` | optional `{ Spin = deg/s, SpinAxis = "X"/"Y"/"Z" }` or `{ Sway = deg }` (contract C3) | `placeProp` sets them as attributes |
| terrain `"path"` | `{ "path", r, topY, depth, mat, { x1, z1, x2, z2, ... } }`: discs every ~2 studs | `stampPath` |
| terrain `"rblock"` | `{ "rblock", cx, cy, cz, sx, sy, sz, yawDeg, mat }` (farmyard dirt) | `buildTerrain` |
| part flags | 15th part field: `8` = always collides, `4` = never collides | `buildTemplate` |

**Generator structure.** The zone props still come from the shared `rnd` / `r2` generators. The removed v1-v3
ranch code still draws the same random numbers (`_burn_old_ranch_draws` and the tulip loops), so every meadow,
desert, volcano and Frosty Peaks prop keeps its exact place: the zone `place` entries are identical to before.
The village uses its own generator `r4` and collects its props in `village`. These are added to `place` *after*
the outside-the-walls ground pass, because they carry their own heights (water level, hub heights, hill tops).
`open_ground(x, z, r)` tells whether a spot is free: inside the ranch walls, off lanes, lawns, gate aprons, water,
the square and hills, and clear of other village props. Use it for any later village decor.

**What stands where.**
- Square: Cobblestone disc, a low curb ring with gaps at the lane mouths, the fountain (water droplet
  ParticleEmitter, fx `"fountain"`), the spawn compass rose, 4 bunting poles with swaying pennants, bunting on
  three chords (none over the spawn -> arch view), flower tubs and 2 benches.
- Farms: barn (gable / gambrel / cupola style, x1.15) on its side of the barn strip, on a dirt farmyard. The fence
  is white, pastel or rustic rail by variant, and the posts carry accent caps. Yard props follow section 9.
- Water: the Village Pond (lily pads, reeds, duck house, dock), the brook (sand banks, carved bed, water at
  y -0.6), the Mill Pond, the watermill hut with a spinning wheel, and the Mill Bridge.
- Backcountry: the windmill on its hill (sails are their own Spin model), the chicken farmyard (coop inside a
  rail-fence arc, well and trough outside), haystacks, the pumpkin patch with a scarecrow and pinwheel, the
  orchard (3 Sway trees), the bee meadow, the clover field, 3 fenced wheat fields, 9 groves and 12 flower meadows.
- Ground variety: 46 LeafyGrass terrain patches (free in parts). The lanes, square and water paint over them.
- Lane decor: lamps on the spokes about every 30-44 studs, plus flowers, bushes, stepping stones, mushrooms
  and rocks along every lane. The meadow edge has a low flower and bush strip with no collision.

**Counts (strict mock harness):** ranch area 4,701 parts (plots 1,750 + village props 2,951), whole map 12,374
parts, warnings 0. That leaves about 4,600 parts under the 17,000 cap for the zone pass.

**Preview modes:** `ranch` (Plot1 from its gate), `village` (over the square from the meadow), `square` (the spawn
view), `backcountry` (from the south-east), `overview` (re-framed for the longer map).

## 17. As built (world agent, round 2: zone detail)

All four zones were redone in the "v5" section at the end of `tools/design_world.py` (templates, then layout). The
ranch village and all terrain before the v5 section are unchanged: the old zone prop loops still draw the same `rnd`
numbers (`_burn`), so the trees beside the ranch walls and the clouds keep their places, and the village data is
byte-identical to round 1. Zone props use their own generator `r5`.

**Rules the layout follows** (checked by a placement audit):
- Creature wander areas (`|x| <= 110`, `ZMin + 12 .. ZMax - 12`) keep flat ground at y = 0. Inside them there is only
  ground-flush terrain (patches, brook, oasis, lava blotches, ice) and walk-through decor (flowers, tufts, shards,
  pebbles, small mushrooms: every part flagged GHOST). Trees, cacti and rocks inside are sparse: about one colliding
  prop per 500-620 square studs per zone (lamps included).
- Big decor stands in the edge band (`|x|` 100..119) and beyond the walls (the ground pass stands it on the hills).
- Nothing on the path (`|x| < 7.5`), around the arches (`|x| < 42`, first 8 studs of a zone) or in water / lava / on
  the frozen pond, except the intended pieces (bridges, dock, lily pads, rowboat, duck house, ice holes, fishing hut,
  skating marks).
- Only the edge band carries PointLights (`glow` fx); backdrop crystals beyond the walls use light-free variants.

**New data**
| field | format |
|---|---|
| `world.json zoneLayerStart` | first terrain op of the v5 pass (the preview ranks those flat layers by material) |
| fx `"glow"` | PointLight in the colour of the template's first Neon part (big crystals, giant mushrooms, aurora ice) |
| fx `"steam"` | rising white puffs (ParticleEmitter, smoke texture) on the vent's unrotated Neon throat |
| terrain colours | `Salt` (desert wind ripples), `Limestone` (mesa stripes), `Asphalt` (volcano ash patches); `Mud` is now tilled soil |

**Meme Meadow** (3,690 parts): the Lily Pond (-74, 133) with a brook across the whole zone (water at y -0.6, round-1
recipe) and a wooden footbridge on the path at z 140.6; six flower fields in colour bands (one is a rainbow) on
tilled soil; mixed groves along both edges (round oak, birch, golden birch, blossom, fruit trees, oak, pine) and
13 small groves in the open; a giant blossom tree (west edge) and a big oak (east edge), both Sway; beehives and
skeps, sunflowers, three fairy rings, picnic with a parasol and a spinning pinwheel, scarecrows, haybales, logs,
stumps, posy meadows, grass tufts, LeafyGrass patches; a forest beyond the walls.

**Desert of Drip** (2,020 parts): the oasis (-106, 300) with two pools, palms (3 Sway), reeds and lily pads; the
Temple of Drip ruins on the east edge (colonnade with a lintel, broken and toppled columns, walls, obelisk, pots) and
a second ruin site on the west edge; two mini pyramids; a half-buried giant skeleton; a windpump whose fan spins
(Spin 70, Z); the broken wagon; two cacti in shades and a gold chain by the path; nine cactus gardens and scattered
saguaros (some flowering), barrel cacti, prickly pears, desert flowers, dry grass, hoodoos, rocks; wind ripples
(Salt terrain, groups of three); striped mesas with a talus skirt, dunes and a natural rock arch beyond the walls.

**Neon Volcano** (1,670 parts): six bubbling lava pools (light and sparks), nine steam vents, glowing CrackedLava
blotches in ash rings, purple ash patches; big glowing crystal clusters, giant glowing mushrooms, obsidian spikes,
basalt column clusters and ash trees (lilac crowns with glowing embers) along the edges; small crystals, glowing
mushrooms, crystal shards and ember pebbles everywhere; eight "glowing gardens"; two floating gems spinning above
pedestals beside the bridge (Spin 40, Y); basalt organ-pipe clumps beyond the west wall.

**Frosty Peaks** (2,444 parts): the frozen pond with skating marks (figure eight, spiral, heart), two ice-fishing
holes and a fishing hut; an igloo village (the big igloo plus two small ones) with presents, sled, snowballs and
skis; a decorated Christmas tree; candy canes at the arch and along the edges plus the candy-cane lamps; seven
snowmen; snowy pines thick along the edges and in five groves (a few Sway); aurora-coloured crystals (glowing along
the edges), cyan crystals, icy shards, rocks, drifts, glacier patches; two ice arches and pines beyond the walls.

**Life markers in the zones** (41 markers, 116 critters; at most 58 critters within 140 studs of any zone spot):
meadow Butterflies x4, Bees, Bunnies x2, Birds, Leaves x2, Ducks + Fish on the Lily Pond; desert Tumbleweed x2,
Lizards x3, Birds (vultures), Butterflies at the oasis; volcano LavaBubbles x6 (pools and the river), Embers x4,
Fireflies x2 by the giant mushrooms; Frosty Penguins x2 (pond, igloos), Snowbirds x2, Fish x2 (ice-fishing holes),
SnowPuffs x4 (pine groves).

**Counts (strict mock harness):** 14,816 map parts (ranch 4,702, zones 9,824, clouds 144), warnings 0. Zone
PointLights: meadow 8, desert 9, volcano 32, Frosty 20.

**Preview:** world.js draws the `glow` / `steam` fx, calls `addCritters` from critters.js, ranks flat terrain layers
by material, leaves out brook discs beyond the walls, and the overview uses a larger near plane.

## 18. As built (world agent, round 3: polish after the art + perf review)

Everything older still stands where it was: the new decor uses its own generator `r6` and is placed after the older
passes, so no village or zone prop moved (checked by diffing `world.json`; only the removed or moved items listed
below changed). Regenerate with `python3 tools/design_world.py`. It now also **asserts** that every walker disc
(Chickens, Bunnies, Lizards, Penguins, Snowbirds) lies on dry terrain within 2.5 of its marker height and off the
lawns. The check uses an ordered terrain column sampler, so Air carves count. It also asserts the oasis palm spacing,
and prints the critter density.

**Arches (WorldBuilder `arch()`, world.js `arches()`)**
- The dark rim is centred on the board. Before, it shared the board's +Z face plane, which caused the z-fight stripes.
- The Front face (-Z, seen on the way in) keeps the title. The Back face (+Z, seen from inside the zone) points the way
  back: "🏠 Ranches", then "⬅ Meme Meadow", "⬅ Desert of Drip", "⬅ Neon Volcano" (`Config.Zones[i-1].Name`).
- Posts and beam are a light tint of the zone colour (38% toward white). Each post has 2 cream band rings and the beam
  has 2 more (no collision, no shadow). The feet are warm sandstone. The lanterns stay, without a PointLight.

**Farms (WorldBuilder `buildPlot`, world.js `plots()`)**
- The owner sign is an over-the-gate ranch arch: posts 0.8 x 13.2 (12.6 + PLOT_TOP), centred at y 6.6. They stand at
  plot-local z 26.2, past the lawn and curb, on the terrain (top y 0), so they reach from the ground to the crossbeam
  (they used to start at the lawn top and hang 0.6 in the air). Board and frame are centred at y 10.6 + PLOT_TOP, so the
  board bottom is about 9.4. A 21-stud crossbeam in the farm colour sits on top. The frame is centred on the board and
  0.3 thick, so both text faces stand out by 0.1 (the inner "Empty Ranch" face used to be hidden). The board, frame and
  beam don't collide, so there is no camera pop-in. The `Sign` part keeps its name, size and SurfaceGuis.
- Curbs are warm stone (214, 190, 150). Pads start warm stone (222, 214, 196) until `Ranch.StylePad` styles them
  (integrator request: same colour in its locked branch).
- Gate aprons are a Ground `rblock` 9 x 6 at plot-local (0, 28), flush, so every drive reaches the curb.
- The peach barn is (255, 172, 112) with a cream roof and white trim; the grape barn is (176, 126, 236). Every barn
  back has an X-braced door in a trim frame and corner trim.

**Village**
- Cobblestone terrain is now warm sandstone `#dcb98e`, and the square curb is cream.
- The Mill Bridge is `woodbridge0` (warm planks) instead of the volcano's basalt `bridge0`.
- Brook spring just inside the west wall: a stone culvert arch (`culvert0`, dark tunnel behind it) set into a grassy
  bank (terrain ball beyond the wall), mossy sandstone rocks (Sandstone balls with LeafyGrass caps), reeds, a mossy log
  and a mushroom.
- Backdrop hills: the outer ring is jittered (r 24-46, x/z +-12, y -8..-20) and 2 of the 9 back-row hills are dropped.
  4 knolls (r 14-20) sit a little closer in, each with 2-4 trees. `outside_x` / `outside_z` keep every hill beyond
  the walls.
- `scarecrow1` no longer sways (its pinwheel is a separate Spin model). The Big Oak bunnies moved to (-82, -15) r 4:
  5.2 studs off the trunk and 1.0 off the West Lane edge.

**Zones**
- **Feathered seams.** At z 190, 370 and 550, 24 ground-flush discs per seam (r 3-9) of the neighbour's ground reach up
  to 10 studs across in both directions, for |x| 16..124, early in the op list so later terrain paints over them. They
  come with walk-through transition decor: dry grass on the last meadow strip; tufts and flowers on the first sand; ash
  flecks (Asphalt) and dark ember pebbles into the sand; frost patches (Glacier), ice shards and snowballs on the last
  basalt strip.
- **Volcano blotches.** The 14 legacy CrackedLava blocks are irregular blobs: a main disc plus 1-2 lobes along the
  block's long side, in an Asphalt ash ring. The same `rnd` numbers are drawn.
- **Frosty.** `Rock` is icy lavender-blue `#aebfe3`. The entrance (|x| 12..40, z 558..590) gets snow drifts, snowball
  piles, ice shards, a mini snowman (`minisnowman0`, walk-through) and a penguin-crossing sign (`pengsign0`) facing the
  arch. Skate marks are 36 thin strokes (scaled about 0.3 wide), colour (215, 235, 255), transparency 0.3. The spiral
  is gone.
- **Desert oasis.** The 6th palm moved to the NE of the small pool. Every palm keeps at least 6.5 studs from the others.
- **Spiky props on hills.** Spikes, crystals, ice spikes, basalt and hoodoos beyond the walls sink 0.5 + 0.6 x 2.5 x
  scale x slope (at most 2.0 extra), so their downhill edge no longer floats.

**Zone water** (meadow brook + Lily Pond, desert oasis: inside the creature wander rectangles)
- The surface is at y -0.2, so brainrots walking at y 0 no longer hover 0.6 over it. Lily pads, rowboat, duck house and
  the Ducks/Fish markers moved up with it.
- An invisible, always-colliding **wading floor** (`wadefloor0`: 24 slabs along the brook inside the walls plus a Lily
  Pond disc; `wadefloor1`: the two oasis pools) has its top at y -1.4. A kid chasing a brainrot wades instead of
  dropping in and swimming. The character root stays above the water, and the Ambience ground probes only hit terrain.
- Why not a terrain bed at -1.4? Terrain voxels are 4 studs tall. Water and sand inside the same voxel render only when
  shorelines are on, and an rbxlx built by Rojo may not have them. Without shorelines the brook would show as a dry
  sand trough. The terrain bed therefore stays a whole water voxel (-4..0).
- Two more crossings: stepping stones (`steppers0/1`, collide) at x 60 and x -44. Their tops are at 0.15 and they rest
  on the wading floor.
- The meadow Bunnies marker moved off the brook to (62, 0, 132): dry and flat everywhere in its disc.

**Life markers**
- Ice-hole Fish: radius 1.7, y 0.23. Leaps start within 1.1 and land within 1.45 of the centre, inside the 1.5 water
  disc and above its glass.
- SnowPuffs: one marker per snow pine (2 pines in each of 3 groves, Count 2, plus one edge pine, Count 1). Each sits
  on the trunk at the third tier's snow cap ((h + 4.7) x scale, where h = 2.2 + 0.8 v) with radius 1.6 x scale, so the
  puffs start on a branch.
- 68 markers, 192 critters. At most 58 critters are within 140 studs of any spot, at the ranch (-40, -110).

**Performance (C4)**
- fx `lamp` no longer adds a PointLight. The arch lanterns lost theirs too, and only half the giant mushroom and aurora
  crystal colours keep the `glow` light. That leaves 23 PointLights on the map, down from about 100.
- A round ellipsoid (sx = sy = sz) is built as a `Ball` part without a SpecialMesh: 3,049 of them, so about 3,000
  fewer SpecialMesh instances. Map descendants went from 26,358 to 24,239, even with the new decor.
- `lamp` is out of `ALL_SOLID`. Only its pole and base collide, through SOLID flags in `t_lamp`.

**Preview (world.js)**
- Flat terrain layers get a small level from real shape overlaps in op order: one above any earlier overlapping layer
  of another material, the same as one of its own material. Max level 7. Each level adds polygon-offset units and slope
  factor. This replaces the per-material ranks, so lanes, cobbles, patches and water stack the way the game paints them.
- Arch and plot mirrors follow WorldBuilder. The `lamp` fx draws no light. Preview Rock is `#9cadd2`. Sign text uses
  round stroke joins (no spikes on M/W).

**Counts (strict mock harness):** 15,390 map parts (ranch 4,917 = decorations 3,119 + plots 1,798; zones 10,156; clouds
144), 24,239 descendants, 23 PointLights, warnings 0, problems 0. Zone decoration parts: meadow 3,774, desert 2,097,
volcano 1,745, Frosty 2,540.

## 19. Wild brainrot avoidance discs (WorldData.NoWander)

Contract for `Creatures.luau` (generated by `tools/design_world.py` `no_wander()`, also in `tools/preview/world.json` as
`"noWander"`):

```lua
WorldData.NoWander = { { x, z, r }, ... }   -- world space; sorted by z, then x
```

- **Numbers.** Rounded to 0.1. r is rounded up so the disc still covers the footprint after the centre is rounded.
- **Wander rectangles.** One per `Config.Zones` entry: x in +-(MapHalfWidth - 8) = +-112, z in ZMin + 8 .. ZMax - 8. These
  are `Creatures.luau` BX0 / BX1 / BZ0 / BZ1 (BOUNDS_MARGIN 8), the widest of its bounds. `randomPointIn` (+-110,
  ZMin + 12 .. ZMax - 12) lies inside them. Only discs that come within 3 studs of a rectangle are listed (`NW_PAD`,
  Creatures' largest pad `NW_PAD_MAX`: a creature centred on the edge reaches that far past it). Ranch and village
  props (z < 10) are not part of it.
- **r** is the horizontal footprint radius, with no padding. It is the smallest disc around the prop's parts whose
  bottom is below 6 studs (`NW_CLEAR`, about a brainrot's height), from the real part shapes x scale x yaw. Overhead
  parts don't count: high canopy, the colonnade lintel, the windpump fan. An elongated footprint (at least 4 long and
  1.8 x its width) is cut into up to 5 slabs along its long axis, one disc each. This covers fallen columns, logs, ruin
  walls, prickly pears, saguaro arms, the sunflower row and the scarecrow. A disc that lies inside another is dropped,
  for example a floating gem over its pedestal.
- **Included.** Every zone prop whose disc or bounding box comes within `NW_PAD` of a wander rectangle and that
  matches one of:
  1. It has a colliding part under WorldBuilder's rules (`SOLID` / `SOLID_ROUND` / `ALL_SOLID`, size, part flags). The
     generator mirrors these rules as `WB_*`. Examples: trees, saguaros, rocks, lamps, candy canes, columns, ruin walls,
     obelisk, pyramid, broken wagon, windpump, igloos with their tunnel, snowmen, fishing hut, xmas tree, big crystals,
     obsidian, basalt, giant mushrooms, pedestals, hay bales, scarecrow, mascots, penguin sign.
     Walk-on props are left out: `bridge0`, `woodbridge0`, `steppers*`, `dock0`, `wadefloor*`.
  2. Its name is in `NW_ALWAYS`. These don't collide, but no brainrot should walk through them: steam vents, geysers,
     lava pools, ice-fishing holes, the picnic, beehives (`hive`, `skep`), barrel cacti, prickly pears.
  3. It is any other walk-through prop at least 3 studs tall (`NW_TALL`) with a footprint r of 1 or more, so a
     brainrot would vanish into it: small, aurora and ice crystals, big shard clusters, sunflowers, the parasol, the
     ribcage and skull, skis, the mini snowman.
- **Standing water.** Lily Pond (-74, 133) r 9 and the oasis pools (-106, 300) r 10 and (-96, 309) r 6.5 use their
  water radius. The volcano lava pools come from their `lavapool0` props (r 4 x scale).
- **Not included.**
  - The meadow brook and the lava river: they cross the whole zone and must stay crossable.
  - Bridges, stepping stones and wading floors.
  - The frozen pond, which is solid Ice terrain (only its ice holes are discs).
  - Ground patches, lava blotches and flat decals (skate marks, lily pads, pebbles, tufts, flowers, snow drifts).

| Zone | Discs | From | Free (4-stud grid) |
|---|---|---|---|
| 1 Meme Meadow | 103 | 85 props + Lily Pond | 94.6% |
| 2 Desert of Drip | 210 | 143 props (prickly pears and saguaros split) + 2 oasis pools | 94.7% |
| 3 Neon Volcano | 129 | 131 props (2 gem discs dropped inside their pedestals) | 91.0% |
| 4 Frosty Peaks | 132 | 131 props | 91.1% |

574 discs in total. Checks:
- The generator asserts r > 0 and prints the per-zone counts and free fractions.
- The MAP-world harness checks that `NoWander` is a sorted list of `{ x, z, r > 0 }`. For every colliding decoration
  Model whose bounding box comes within 3 studs of a wander rectangle (the box uses parts with bottom < 6; walk-on
  props are exempt) it checks that the box centre is within r + 1 of a disc centre, and that the footprint itself is
  covered: every outline point of those parts (box corners, 16-point cylinder rims, ellipsoid samples) within 3 studs
  of a rectangle lies inside a disc (0.05 tolerance). It also checks that every rectangle stays more than 60% free on
  a 4-stud grid.

Also in this pass: `pine0`'s trunk (only 2 long, below WorldBuilder's 2.5 size rule) is flagged SOLID in `t_pine`, so
every tree trunk collides. The harness checks that every placed tree has a colliding part, and that the plot sign arch
posts stand on y 0 and meet the crossbeam.
