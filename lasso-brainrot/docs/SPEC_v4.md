# Lasso a Brainrot - v4 spec: ranch upgrades, paint, decor, Sky Auction, travel

Builds on `docs/SPEC_v3.md` (systems, remotes, data rules) and `docs/MAP_v4.md` (map, plots, Life markers).
Nobody can run Roblox Studio here: write code carefully against the real Roblox API. Checks:
`/tmp/claude-0/-home-user-owner/58a688c9-e731-5e4f-a0b5-d2d93dfebb2d/scratchpad/luau/luau-compile --null <file>`,
`~/.cargo/bin/rojo build default.project.json -o <scratchpad>/x.rbxlx`, plus the mock harnesses in the scratchpad.
UI text is English. The game must work on phones (touch, small screens) and PC.

Balance numbers live in `src/shared/Config.luau` (already added, read-only for everyone): `Config.RanchTrackOrder`,
`Config.RanchTracks` (Fence / Barn / Pads / Garden, 5 levels each, level 1 = free start), `Config.DecorSlotsMax`,
`Config.RanchLevel(levels)`, `Config.Paints` / `Config.PaintById`, `Config.Decor` / `Config.DecorById`
(`Order` = index), `Config.ComfortBonus(comfort)`, `Config.Auction`, `Config.AuctionMinNext(bid)`, `Config.Travel`.
If you believe Config needs a change, do NOT edit it: describe it in your final report.

## 0. File ownership (one owner per file; never edit a file you do not own)
| Owner | Files |
|---|---|
| S2 Progress | `src/server/DataService.luau`, `src/server/Main.server.luau`, `src/server/Ranch.luau`, new `src/server/RanchUpgrades.luau` |
| W2 Ranch look | new `tools/design_ranch.py`, new `src/server/RanchData.luau` (generated), new `src/server/RanchStyle.luau`, new `tools/preview/ranchup.js`, `tools/preview/ranch.json` (generated) |
| S3 Auction | new `src/server/Auction.luau`, new `src/server/Travel.luau` |
| W3 Sky island | new `tools/design_auction.py`, new `src/server/AuctionData.luau` (generated), new `src/server/AuctionWorld.luau`, new `tools/preview/auction.js`, `tools/preview/auction.json` (generated) |
| C Client | `src/client/Hud.luau`, `src/client/Main.client.luau`, `src/client/Effects.luau`, new client modules/LocalScripts (e.g. `src/client/UIKit.luau`, `src/client/RanchPanel.luau`, `src/client/AuctionPanel.luau`) |
Read-only for everyone: `Config.luau`, `CreatureBuilder.luau`, `Util.luau`, `WorldBuilder.luau`, `WorldData.luau`,
`Creatures.luau`, `Ambience.client.luau`, `tools/design_world.py`, `tools/preview/{world,scenes,prims,index}.*`, both specs.
The main session already added to `WorldBuilder.luau` (use, don't edit):
- `WorldBuilder.BuildTemplate(name, data) -> Model` (template format below), `WorldBuilder.PlaceProp(template, parent,
  cf, scale, attrs?) -> Model`, `WorldBuilder.Part(props, parent)`, `WorldBuilder.TextOn(part, face, text, color?, ppu?)`,
  `WorldBuilder.Hex("#rrggbb")`, `WorldBuilder.PlotSize` (50), `WorldBuilder.PlotTop` (0.6), and after `Build()`
  `WorldBuilder.Templates` (name -> built world template Model, e.g. `oak0`, `lamp0`, `cloud0`; clone, never parent).
- Template part flags: SOLID 8, GHOST 4, and new PAINT 16 / PAINT2 32 -> the part gets attribute `Paint = 1` (main
  colour) / `Paint = 2` (trim colour). Template data: `{ Parts = { {kind "B"|"C"|"E"|"W", sx, sy, sz, x, y, z, rx, ry,
  rz (deg), r, g, b, MaterialName, flags, transparency}, ... }, Fx = { "glow"|"lava"|"fountain"|"geyser"|"steam" } }`
  (same as `WorldData.Templates`; the template origin is the model pivot; parts collide by the name-prefix rules in
  `buildTemplate` unless flagged; `CanQuery = false`, `CanTouch = false`).
- Plot table (from `ctx.World.Plots[i]`) now also has `Podiums` (the 20 marble base cylinders, named `Podium1..20`,
  index = pad index), `Variant`, `Accent` (Color3, the farm colour = paint "Classic" main), `Top` (0.6 lawn top).
  Default plot props carry attribute `RanchPart = "Fence" | "Barn" | "Yard"` (fence = `picket*`/`picketpost*`,
  barn = `farmbarn*`).
- Preview plug-ins: in `tools/preview/scenes.js`, modes starting with `ranchup`/`decor` load `./ranchup.js`, modes
  starting with `auction`/`station` load `./auction.js`; each exports `async buildScene(mode, ctx, params)`.
  `world.js` exports `buildMap, prop, plots, terrain, mood, avatar, hud, box, vcyl, textSprite, softenWhites, D2R`.
  Render: `cd tools/preview && NODE_PATH=/opt/node22/lib/node_modules node shot.js out.png "mode=..." 1600 900 1`.

## 1. Data (S2, DataService)
New top-level fields in `DataService.Default()` (all DataStore-safe: string keys only):
```
RanchUp = { Fence = 1, Barn = 1, Pads = 1, Garden = 1 },
Paint = "Classic",
PaintOwned = {},   -- [paintId] = true   ("Classic" always counts as owned)
DecorOwned = {},   -- [decorId] = true
Decor = {},        -- [tostring(slot)] = decorId, slots "1".."10"
AuctionWins = 0, AuctionSales = 0,
Unknown = {},      -- what a newer update added (kept, never played; see below)
```
`reconcile`: RanchUp keeps only the 4 track keys, each an integer clamped to 1..#Levels (missing -> 1; higher levels and unknown tracks are kept in
`Unknown.RanchUp`);
PaintOwned / DecorOwned keep only known ids (`Config.PaintById` / `Config.DecorById`); Paint must be a known id that is
owned (or "Classic") else "Classic"; Decor keeps keys "1".."10" whose value is an owned known decor id, an item in
at most one slot (first slot by number wins). Ranch entries may carry a transient `Listed = true` (auction, never
stored: a save writes a copy of each entry with `Listed` removed). A ranch entry, in play or kept, also keeps up to 16
short scalar fields a newer build added (Id/Mut/Stage/ReadyAt/Reb/Listed do not count); this build never reads them.
`Rebirths` loads as a whole number >= 0. `Ranch` and `Unknown.Ranch` are read in numeric key order, so a null hole or
an object with numeric string keys (a hand edit) loses nothing. Keys that are not strings are removed from the top
level of a save. Upgrades, paint and decor survive rebirth
(Rebirth does not touch these fields).

**Version skew.** Whatever a newer update added that this build does not know is kept, not dropped (after a publish,
Roblox keeps old servers running and players still reach them). Reconcile moves it to `Unknown`:
- ranch entries whose `Id` is not in `Config.CreatureById`, entries beyond this build's `Slots`, and known creatures
  with a whole `Stage` >= 3 (a stage this build lacks) go to `Unknown.Ranch` as `{Id, Mut, Stage, ReadyAt, Reb}` plus
  up to 16 newer fields; Stage keeps any whole value >= 1. They take no slot, get no model,
  earn nothing and get no Index entry. After every load `#Ranch <= Slots`;
- unknown PaintOwned / DecorOwned ids go to `Unknown.PaintOwned` / `Unknown.DecorOwned`;
- RanchUp levels above a track's top, and tracks this build lacks, go to `Unknown.RanchUp`;
- Power / Range / Slots above this build's `Config.Upgrades` Max are played at Max and the true level is kept in
  `Unknown.Upgrades[name] = {Level, Reb}` (an upgrade this build lacks is carried over; levels capped at 10000);
- parts of `Unknown` this build does not know (a newer build keeps more kinds of things there) are carried over as
  they are.
Each load puts back what the build knows: a kept creature returns to the ranch when there is a free slot (else it
waits; the join shows a "Brainrot(s) waiting" popup: free a slot and rejoin, or, when a bigger Slots level is kept
in `Unknown.Upgrades`, "safe but not shown: this server runs an older version ... Join a new server"; creatures
waiting for a newer stage are not counted), ids return to the owned sets, a track
takes the higher stored level, an upgrade takes the higher of the live and the kept level (clamped to that build's
Max, still kept while above it). `Reb` = the rebirth count when it was kept (never above Rebirths); a later rebirth
drops a kept creature or upgrade level (rebirth wipes the ranch and resets the upgrades). `Unknown.Ranch` holds at
most 500 entries (a warn names how many were dropped past that); the other lists and carried parts at most 40; ids at
most 60 characters. Upgrade levels leave `DataService.Load` already within Start..Max (Main's join clamp is a safety
net). The paint in
use and the decor placement of an unknown item still fall back (Classic, empty spot). A renamed creature still needs
an old->new id map, or it waits in `Unknown` for ever. A creature sold at auction on an old server reaches the winner
as a fresh entry (`Ranch.Deposit`), so its newer fields are lost there. Future updates should prefer new ids or new
short fields over new values of an existing field (on this build a Stage above 2 on a known creature waits in
`Unknown.Ranch`; any other unknown value of an existing field is reset).

## 2. Ranch upgrades (S2: RanchUpgrades.luau + Ranch.luau + Main)
- `RanchUpgrades.Init(ctx)`; `ctx.RanchUp = RanchUpgrades`.
- `RanchUpgrades.Levels(data) -> {Fence, Barn, Pads, Garden}`; `RanchUpgrades.Comfort(data) -> number` (sum of Comfort
  of the decor items placed in the first `DecorSlots(Garden level)` slots); `RanchUpgrades.IncomeBonus(data) ->
  number` = `Fence.Levels[lv].Bonus + Config.ComfortBonus(comfort)`; `RanchUpgrades.Offline(data) -> (rate, capSeconds)`
  from the Barn level; `RanchUpgrades.GrowMult(data)` from the Pads level.
- `ctx.IncomeMult(player)` gets one more factor `(1 + RanchUpgrades.IncomeBonus(data))`.
- Offline earnings (Main) use `RanchUpgrades.Offline(data)` instead of `Config.OfflineRate` / `OfflineCapSeconds`.
- Growth: `Ranch.GrowTime(def, player?)` = `TimeByRarity[rarity] * GrowMult` of that player (GrowTotal attribute and new
  deposits use it). On a Pads upgrade every Stage-1 entry still growing gets `ReadyAt = now + ceil((ReadyAt - now) *
  newMult / oldMult)`. `Ranch.Rebuild` must refresh `ReadyAt` / `GrowTotal` attributes and the evolve-wait list when
  only those changed (no model rebuild).
- Remotes (C->S): `RanchUpgrade(track)` buys the next level of a track; `RanchPaint(paintId)` buys (if not owned) and
  applies a paint; `RanchBuyDecor(decorId)` buys an item (owned forever, once); `RanchPlaceDecor(slot: number,
  decorId: string)` places an owned item in an unlocked slot (moving it out of any other slot), `decorId = ""` clears
  the slot. Validate types, ids, ownership, unlocked slot (`slot <= DecorSlots`), cash; on refusal `ctx.Notify(...,
  "error")` with a reason. Success: deduct cash, update data, apply the look, `ctx.Notify(..., "good")`, `ctx.Sync`,
  `Remotes.RanchUpgraded:FireAllClients(plotIndex, kind, value, ownerUserId)` (kind = track name / "Paint" /
  "Decor"; value = new level / paint id / decor id), save soon (`task.spawn(ctx.Data.Save, player)` for purchases >=
  100000, else leave it to the autosave).
- `GetRanch` (RemoteFunction, C->S `()`) returns `{ Levels = {Fence=,Barn=,Pads=,Garden=}, Paint = id, PaintOwned =
  {[id]=true} (incl. Classic), DecorOwned = {[id]=true}, Decor = { [1..DecorSlotsMax] = decorId or false } (dense
  array), Slots = unlocked slot count, Comfort = n, IncomeBonus = x, OfflineRate = r, OfflineHours = h, GrowMult = g,
  RanchLevel = n }`.
- Player attributes (synced by `ctx.Sync`): `RanchLevel`, `RanchBonus` (income bonus fraction), `Comfort`, `RanchRev`
  (number, +1 on every upgrade/paint/decor change so the UI refetches `GetRanch`).
- Look: whenever the plot is assigned or the look changes, call `RanchStyle.Apply(plot, look)` (pcall, warn on error);
  on `Ranch.ReleasePlot` call `RanchStyle.Reset(plot)`. `look = { Fence, Barn, Pads, Garden, Paint, Decor = {[1..10] =
  decorId or nil} (only unlocked slots), StatueId = creatureId?, StatueStage = 1|2, StatueMut = string }`. The statue
  shows the ranch's highest-income entry; re-apply when the best entry changes (deposit / sell / evolve / auction).
- Pads: `Ranch.StylePad(pad, unlocked, padsLevel?)` uses `Config.RanchTracks.Pads.Levels[lv].Glow` for unlocked tops
  (Neon, 0.25 transparency as now); locked stays warm stone. Podium bases belong to RanchStyle.
- Sign: `<DisplayName>'s Ranch  ⭐<RanchLevel>` (just `<DisplayName>'s Ranch` at level 1).
- Auction hooks in Ranch (for S3): `Ranch.SetListed(player, entry, listed: boolean)` sets/clears `entry.Listed`,
  disables/enables that brainrot's Sell and Evolve prompts and sets attribute `Listed` on its model + root;
  `Ranch.Sell` / `Ranch.Evolve` refuse a listed entry ("It's up for auction!"). `Ranch.RemoveEntry(player, entry) ->
  boolean` swap-removes that exact entry table (found by identity), rebuilds, syncs. `Ranch.Deposit(player, id, mut,
  stage?)`: `stage == 2` deposits a Mega (`Stage = 2`, `ReadyAt = now`, `MegaIndex[id] = true`). `Ranch.FreeSlots(player)
  -> number`.
- Main also: creates every remote below; `pcall(require, ...)` + `pcall(Init)` for RanchStyle-free modules that may be
  missing (`AuctionWorld`, `Auction`, `Travel`) so one broken feature never stops the game; calls
  `AuctionWorld.Build(ctx.World.Map)` right after `WorldBuilder.Build()` and stores the result as `ctx.SkyAuction`;
  `Auction.Init(ctx)` and `Travel.Init(ctx)` after `Creatures.Init`; sets `ctx.Auction`, `ctx.Travel`; on
  PlayerRemoving `pcall(ctx.Auction.CleanupPlayer, player)` before the plot is released; on Rebirth
  `pcall(ctx.Auction.CancelPlayerLots, player)` before the ranch is wiped.

## 3. Ranch look (W2: design_ranch.py -> RanchData.luau, RanchStyle.luau)
- `tools/design_ranch.py` (deterministic, like design_world.py) writes `src/server/RanchData.luau` (`return { Templates
  = {...}, Fence = {[1..5] = placements}, Barn = {...}, Garden = {...}, Pads = {...} (podium trims, per pad),
  DecorSlots = { {x, z, yaw}, ... x10 }, Decor = { [decorId] = template name }, ... }`) and `tools/preview/ranch.json`.
  Placements are plot-local `{template, x, y, z, yawDeg, scale, attrs?}` (same frame as WorldBuilder.buildPlot: lawn top
  y = 0.6, +Z = gate side, fence line at +-24.6, barn/backyard behind z = -25).
- Plot layout to respect (plot-local): lawn x,z in +-25; pads at x in {-15,-7.5,0,7.5,15}, z in {16,7,-2,-11}, r 2.8
  (podium); the gate gap: front edge z = +25 between x = -9 and 9 must stay open (sign-arch posts at x = +-9, z = 26.2);
  backyard yard props (silo, hives, coop, ...) behind z = -26 stay (RanchPart "Yard"), so the barn stays in its spot
  (~x +-12.5, z -31) and footprint (the barn may grow upward/backward, never into other yard props or outside z >= -40).
  10 decor slots in free lawn strips (e.g. back strip z ~ -19 at x -18/-6/6/18, side strips x ~ +-21 at z ~ -5/7,
  front corners x ~ +-19, z ~ 21.5), each item fitting a 5 x 5 footprint (back strip up to 8 x 6), never on a pad,
  path to the gate, or fence.
- Tiers (fence / barn / garden / podium trims), all colourable by paint via PAINT/PAINT2 flags:
  Fence 1 picket (like today's picketN) / 2 flower fence (planter boxes) / 3 stone wall with lanterns / 4 wrought iron
  with gold tips / 5 glowing crystal fence. Barn 1 little barn (like farmbarnN) / 2 big barn with loft + hay door /
  3 farmhouse with porch and chimney / 4 manor with towers / 5 golden castle-barn with flags. Garden 1 plain lawn /
  2 flower borders / 3 stone paths and border stones / 4 hedges and topiary / 5 royal garden (gold trim, flower arches).
  Pads trims: 1 none / 2 wood rim / 3 gold rim / 4 diamond gems / 5 rainbow ring. Garden level also sets the lawn
  (`plot.Base`) colour/material. Decor items (15, Config.Decor) as templates; Spin/Sway attributes for moving bits
  (disco ball, UFO, arcade lights) so Ambience animates them; Fx "fountain"/"steam" where it helps. Light budget: the only
  PointLight a ranch adds is the Campfire's Fx "lava" (at most 1 per ranch, 8 on the map); no Fx "glow" in ranch templates.
- Part budget per plot (on top of the hidden defaults): fence <= 220 parts, barn <= 260, garden <= 160, podium trims
  <= 120 (all 20), each decor item <= 45. Small bits `CastShadow = false` (BuildTemplate already does < 1.5 studs).
- `RanchStyle.Apply(plot, look)`: builds the look into `plot.Model.Upgrades` (a Folder), incremental (keep pieces whose
  inputs did not change: compare with the last applied look of that plot); hides the default `RanchPart` Fence/Barn
  props while the plot is owned (parent them to a hidden folder in ServerStorage, keep a reference) - the level-1
  fence/barn are rebuilt from RanchData so paint can colour them; recolours `Paint = 1/2` parts (Classic = `plot.Accent`
  main + cream trim `rgb(255, 246, 230)`; paint `Material` / `TrimNeon` honoured; Rainbow -> attribute `Rainbow = true`
  on `plot.Model.Upgrades`, the client cycles it); restyles `plot.Podiums` from `Config.RanchTracks.Pads.Levels[lv].Podium`
  (+ trims); sets `plot.Base` colour/material by Garden level; places decor in `RanchData.DecorSlots[i]`; the Statue
  item = a pedestal + `Builder.Build(def, "Normal", stage)` of `look.StatueId` (the mutation only names the plaque, so a
  Diamond brainrot's statue is not see-through), every part gold (`rgb(255, 200, 60)`, Metal, no Neon, the creature's
  own designed transparency kept), scaled to fit 4.5 studs tall (if no StatueId: an empty pedestal with a "?" plaque).
  Decor and upgrades never collide where players walk in front of pads (decor may collide only inside its footprint).
- `RanchStyle.Reset(plot)`: destroys `Upgrades`, restores the default props, podiums (marble), lawn and sign frame.
- Preview: `tools/preview/ranchup.js`: `mode=ranchup&fence=1..5&barn=..&pads=..&garden=..&paint=<id>&decor=<id,id,...|all>`
  (one plot, the same camera as `mode=ranch`), `mode=decor` (all 15 items in a row with labels).

## 4. Sky Auction world (W3: design_auction.py -> AuctionData.luau, AuctionWorld.luau)
- A floating sky island far from the village (outside the invisible walls; e.g. centre around y 150, >= 350 studs from
  (0, -100)), visible as a distant goal from the village if that is pretty. Island top flat-ish, ~120 x 120 studs or
  so: an open-air **auction amphitheatre** (stage with a red carpet, auctioneer podium, the lot pedestal, curved seat
  rows for NPC bidders and players, a big board above the stage, spotlights/bunting), a **balloon dock** (arrival +
  return balloon), a **consign desk** ("Sell yours" stall), decorative market stalls, lamps, flowers, trees, a little
  fountain, clouds around and under the island, hanging rocks/roots under it. Railings or invisible walls all round
  so nobody falls off by accident. Part budget <= 2600 (whole island + village station). Few PointLights (<= 6).
- **Balloon station** in the village: a hot-air balloon tethered on a little dock near the square / spawn (pick a free
  spot from `tools/preview/world.json` placements; not on a path, not blocking the square, the spawn pad or a plot
  gate), with a sign "🎈 Sky Auction" and a floating label (`AuctionData.Billboards`, built as the invisible part
  `SkyAuctionBillboard` with a BillboardGui `Label`, TextLabels `Line1`/`Line2`, MaxDistance 300, at y 12.3 by the balloon, pushed 9 studs toward the camera with
  `StudsOffset` Z so the balloon's upper lobe does not clip it at the default 15° camera pitch).
- `AuctionWorld.Build(map) -> info`: builds everything under `map.SkyAuction` (Model) plus the station under
  `map.SkyAuction` too (or `map.BalloonStation`); returns `{ Folder, Spawn = CFrame (arrival on the island, facing the
  hall), StationSpawn = CFrame (arrival in the village next to the station), HallZone = BasePart, LotStage = BasePart,
  AuctioneerSpot = BasePart, Seats = { BasePart x6 } (NPC bidders), Board = BasePart, Bounds = { Min = Vector3, Max =
  Vector3 } (island volume for the fall rescue) }`. Named instances (the client finds them by name under
  `workspace.Map.SkyAuction`): `Spawn`, `HallZone` (invisible box, CanCollide/CanQuery/CanTouch false, covering the
  amphitheatre), `LotStage` (the pedestal top: lots stand on its top centre), `AuctioneerSpot`, `BidderSeats/Seat1..6`
  (each facing the stage), `Board` (a flat part facing the audience, ~24 x 10, for a SurfaceGui), `ConsignDesk` (with a
  ProximityPrompt named `ConsignPrompt`, ActionText "Sell a brainrot", ObjectText "🔨 Sell Yours", HoldDuration 0), and two travel prompts: a
  `ProximityPrompt` named `TravelPrompt` with attribute `Destination = "SkyAuction"` at the village balloon and one with
  `Destination = "Village"` at the island's return balloon (ActionText "Fly to Sky Auction" / "Fly back to the village",
  ObjectText "🎈 Balloon", HoldDuration 0.5, MaxActivationDistance 12, RequiresLineOfSight false).
- Life: optional extra `Life` markers (Birds, Butterflies) added to `map.Life` (attributes Kind / Radius / Count, see
  MAP_v4 C2) - Ambience picks up late markers.
- Preview `tools/preview/auction.js`: `mode=auction` (island overview), `mode=auctionhall` (a player's view of the
  stage with a lot and NPC bidders), `mode=station` (the village balloon station).

## 5. Auction + travel server (S3: Auction.luau, Travel.luau)
- Uses `ctx.SkyAuction` (may be nil: then the auction stays idle and travel to it is refused politely).
- Lots: house lots (random creature by `Config.Auction.RarityWeights`, mutation `Config.RollMutation(MutationLuck)`,
  Mega with `MegaChance`) and player lots (queue, `QueueMax`, one per player). Value = base income (`def.Income *
  MutationMult * (Mega and MegaIncomeMult or 1)`) x random in `HouseValue` / `PlayerValue`. Opening bid =
  `max(Value * OpenFrac, quick-sell price * 1.5)` (quick-sell = `Ranch.SellPrice` formula), rounded to a nice number.
  NPC bidders (`NpcCount`, names from `NpcNames`, a seat each): each has a max in `NpcMax` x Value; an NPC that is not
  on top and can afford `Config.AuctionMinNext(bid)` raises after `NpcDelay`. House lots far beyond what anyone on the
  island could pay (opening > 3 x the richest present player's cash) are re-rolled (<= 3 tries) so lots stay relevant.
- Lot flow: break (`BreakSeconds`) -> lot (`LotSeconds`, a bid with < `SnipeSeconds` left sets the end to now +
  SnipeSeconds) -> settle -> break. The loop always runs (cheap); NPC-only lots just sell to an NPC.
- Bids: `AuctionBid(lotId, amount)` C->S. Valid when: lot phase, lotId matches, the player's HumanoidRootPart is inside
  `HallZone` (+6 studs margin), not the seller, not barred from this lot, amount >= MinNext, amount <= cash, a free ranch
  slot (`Ranch.FreeSlots > 0`), `BidCooldown`. Accepted -> top bidder, broadcast; the previous top player gets
  `ctx.Notify(..., "error")` "Outbid! ...". Cash is only taken at the end. Every lot keeps `History` (all standing bids).
  Player lots have `MaxBid = max(opening, Config.AuctionMinNext(ceil(max(NpcMax) x max(PlayerValue) x Income)))`: one
  raise above the most an NPC can bid on a player lot (player lots are valued in PlayerValue), about 218 s of base
  income. A higher bid is lowered to MaxBid (toast); when MinNext > MaxBid bids are refused ("This lot is at its top
  price!"). House lots have no cap.
- Lot end: before settling, the top player is re-checked (still here, cash >= bid, free slot, a plot). If that fails,
  their bids are removed, they are barred from this lot (by UserId, see below), the latest standing bid (an NPC's or a present
  player's) becomes the top again (or the opening, HasBids = false), and the lot runs SnipeSeconds more.
- Settle: player on top -> take cash, `Ranch.Deposit(player, id, mut, stage)`, `data.AuctionWins += 1`, save soon. Player lot ->
  the seller (if still here and the entry is still theirs) gets `floor(price * (1 - HouseFee))`, the entry is removed
  with `Ranch.RemoveEntry`, `AuctionSales += 1`; nobody bid (rare) -> lot returned (`SetListed(false)`). Legendary+
  sales announce to everyone (`ctx.NotifyAll`).
- Consign: `AuctionConsign(slot)` C->S: valid slot entry, not listed, queue not full, no other lot of this player
  queued or on stage, player in the hall or near the ConsignDesk (12 studs). -> `Ranch.SetListed(true)`, queued.
- `Auction.CleanupPlayer(player)` (left) and `Auction.CancelPlayerLots(player)` (rebirth): cancel their queued/active
  lot (unlist, entry stays) and remove all their bids. If they were on top, the previous standing bid is the top again
  (that player is told "You're the top bidder on X again!") or the lot goes back to its opening, and the lot runs at
  least SnipeSeconds more. Clients must not assume the bid only rises (it can drop with Event = nil).
- Bars: whenever the top bidder's bids are taken off (could not pay at the end, left, or rebirthed), that UserId is
  barred from this lot. A rejoin is a new Player with the same UserId and cannot bid on it again, so each account can
  stretch a lot by SnipeSeconds this way only once. Refusal toast: "Your top bid on this lot was cancelled, so you
  can't bid on it again." A bidder who leaves while not on top is not barred.
- Stage visuals (server): the lot model (`Builder.Build(def, mut, stage)`, no name tag: the Board and the lot card show
  it) on `LotStage`, shown at most 8 studs tall (`Model:ScaleTo(8 / height)` in a pcall), its WeldConstraints destroyed
  and every part anchored (so Ambience's spin moves N parts, not N assemblies), with attribute `Spin = 25`, destroyed
  after the lot; an auctioneer (e.g. `Bonkfather` stage 1, Gold
  mutation) at `AuctioneerSpot` facing the seats, holding a `Gavel` part (a Model named `Gavel` with a pivot at the
  handle end); NPC bidders = small Common brainrots on `Seat1..6` with a BillboardGui name and a `Paddle` part.
- State (`AuctionState` S->all, and `GetAuction` RemoteFunction `() -> state`): `{ Phase = "lot"|"break"|"idle", LotId,
  CreatureId, Mut, Stage, Rarity, Income (base income, per second), Value? (not sent), Seller = "House"|DisplayName,
  SellerUserId (0 = house), Bid, HasBids, MinNext, MaxBid? (player lots only, >= Bid), TopName, TopUserId (0 = NPC/none),
  TopSeat (NPC seat 1..6 or 0), Barred? (sorted list of the UserIds this lot refuses; lot phase only, left out while
  nobody is barred),
  EndsAt / BreakEndsAt (workspace:GetServerTimeNow() based), Queue = { {CreatureId, Mut, Stage, Seller}, ... },
  Event = nil | { Kind = "new"|"bid"|"sold"|"unsold"|"cancel", Name?, Price?, WinnerUserId?, CreatureId? } }`.
  Fire on every change (new lot, bid, settle, queue change), never on a timer.
- Travel: `Travel.Init(ctx)` connects every ProximityPrompt named `TravelPrompt` under `ctx.SkyAuction.Folder` (and its
  station) and `Travel(destination)` C->S (`"SkyAuction"` | `"Ranch"` | `"Village"`). Refuse while carrying a
  brainrot (player attribute `Carrying`), within `Config.Travel.Cooldown`, or with no character. Else
  `pcall(ctx.Creatures.CleanupPlayer, player)` (ends tugs), `TravelFx:FireClient(player, destination,
  Config.Travel.FlySeconds)`, after 0.9 s `PivotTo` the destination (`ctx.SkyAuction.Spawn`, `StationSpawn`, or the
  player's `plot.SpawnCFrame`; "Ranch" without a plot -> StationSpawn). Fall rescue: every 1 s a player inside the
  island Bounds' x/z range whose root is > 40 studs below `Bounds.Min.Y` is moved back to `Spawn`.

## 6. Client (C)
- Left menu gets `🏠 RANCH` and `🎈 TRAVEL`; the menu must fit phones (e.g. a UIScale from the viewport height, or two
  columns below ~520 px height). Keep SHOP/INDEX/REBIRTH/STORE behaviour.
- RANCH panel (tabs): **Upgrades** (Ranch Level, totals: income bonus %, offline %/hours, grow speed; a card per track
  with icon, current level name, next level name + what it gives, cost, BUY / MAX), **Paint** (swatches, owned tick,
  price, selected outline; Rainbow animated), **Decor** (unlocked slot row: tap a slot then an owned item to place,
  ✖ to clear; item list with icon, name, comfort, price, BUY / Owned / Placed). Data from `GetRanch` (pcall), refetched
  when attribute `RanchRev` changes; buttons fire the remotes; affordable prices green, others red.
- TRAVEL menu: "🎈 Sky Auction" and "🏠 My Ranch" -> `Travel` remote. `TravelFx(destination, seconds)`: full-screen
  sky overlay (gradient, drifting clouds, a balloon rising, "Flying to Sky Auction..."), fades out at the end.
- Auction panel: shown while the local character is inside `workspace.Map.SkyAuction.HallZone` (or the panel is
  pinned open); lot card (name, rarity colour, mutation, MEGA badge, income/s, seller), current bid + top bidder,
  countdown (from `EndsAt` with `workspace:GetServerTimeNow()`), `BID $MinNext` and `+25%` buttons (disabled with a
  reason: not enough cash / ranch full / you are the seller), outbid flash, queue preview, "🔨 SELL YOURS" -> list of
  your ranch brainrots with quick-sell price and auction estimate (`PlayerValue` range x income) -> `AuctionConsign`.
  Also opened by the `ConsignPrompt` (ProximityPromptService.PromptTriggered on the client). `SOLD!` / "YOU WON!" big
  announcements (`ui.BigAnnounce`) and confetti for the winner.
- Board: a client-made SurfaceGui on `SkyAuction.Board` (lot name, current bid, top bidder, countdown, "NEXT LOT IN
  0:05" in breaks).
- Effects: gavel bang on bids/sold (rotate the `Gavel` model locally), NPC `Paddle` raise at `TopSeat` on NPC bids,
  confetti at the stage on sold, `RanchUpgraded` burst at the plot (fireworks for the owner + "RANCH UPGRADED!" /
  "NEW DECOR!"), Rainbow paint: parts with attribute `Paint` under a `Upgrades` folder with attribute `Rainbow = true`
  cycle hue at <= 10 Hz within 160 studs; Rainbow podium glow the same for pads of a Pads level 5 ranch (pads carry
  attribute `Rainbow = true`, set by S2 in StylePad). Listed ranch brainrots (attribute `Listed`) show a "🔨 AUCTION"
  billboard.
- Performance as before: one loop per feature, distance culling, no per-frame Instance.new.

## 7. Remotes (S2 creates them in Main)
RemoteEvents: `RanchUpgrade` (C->S track), `RanchPaint` (C->S paintId), `RanchBuyDecor` (C->S decorId),
`RanchPlaceDecor` (C->S slot, decorId), `RanchUpgraded` (S->all plotIndex, kind, value, ownerUserId), `AuctionState`
(S->all state), `AuctionBid` (C->S lotId, amount), `AuctionConsign` (C->S slot), `Travel` (C->S destination),
`TravelFx` (S->C destination, seconds). RemoteFunctions: `GetRanch`, `GetAuction`.

## 8. After the v4 review (what changed from the plan above)
An independent review (integration, Roblox engine, economy and exploits, visuals and UX) found 30 issues, none critical.
A second independent review of those repairs found 10 more (2 major: unknown save data was deleted on an older server,
and tapping a picked decor spot emptied it), and a third review of the second round's repairs found 6 more (1 critical:
a 40-entry cap could still drop kept creatures after a few server hops). A fourth check of the save code found 7
edge cases for future updates and hand-edited saves (newer per-creature fields and stages, fractional Rebirths, holey
or object-shaped lists, an array-shaped save, the popup text when an update added slots), all fixed. The sections above are already updated; the rest of the changes are
listed here.
- **Economy retune (Config):**
  - Top tiers are a long-term goal: L4/L5 costs Fence 15M/20B, Barn 30M/50B, Podiums 20M/30B, Garden 10M/10B. Decor
    Trophy 25M, Rainbow Arch 150M, Statue 2B, Crystal Tree 20B, UFO 150B. Paints Royal Gold 50M, Neon Night 1B,
    Rainbow 25B. The economy model has L5 arriving on day 4-17.
  - Barn offline: 50%/8h, 55%/10h, 60%/12h, 65%/14h, 75%/16h. At most a 12 h-equivalent, so playing longer still pays.
  - Comfort: +0.67% per point (`ComfortBonusPerPoint = 0.0066667`); the 10 best items reach the +50% cap.
  - House lots are worth 600-1500 s of base income; Secret RarityWeight is 1.
  - Royal Gold is a smooth gold with a glowing trim, no Metal (Metal read as brown).
- **Auction fairness:** bid history, bars, and MaxBid on player lots (section 5). Defaulting can no longer wreck
  someone's sale. An alt's overbid is lowered to MaxBid, one raise above what NPCs could pay for that brainrot, so an
  alt-to-main round trip moves about as much as a normal NPC sale (~50-150 s of the brainrot's income), not ~1,500 s.
  A top bidder who leaves or rebirths can stretch a lot only once (barred on it by UserId).
- **Version skew (data):** creatures, paints, decor, ranch levels, tracks and upgrade levels from a newer update are
  kept in `data.Unknown` on a server running this build and come back on a newer one (section 1); nothing a player
  owns is deleted. A third review hardened this (own 500 cap for kept creatures, entries beyond Slots kept instead of
  earning while invisible, newer per-creature fields kept, a join popup for creatures waiting for a slot).
- **Island:** a floating "🎈 SKY AUCTION / Bid on rare brainrots!" label on the village balloon (y 12.3, StudsOffset
  Z 9, so the balloon's upper lobe does not clip "SKY AUCTION" at the default 15° camera pitch). The hall's party
  balloons stand past the ends of the seat tiers, so no seat or aisle camera sees them in front of the stage.
- **Client:**
  - On touch screens where the full Sky Auction panel would reach the jump button (`UIKit.jumpRect`), the panel uses a
    compact layout: no UP NEXT row, SELL in the header. The LASSO button is lifted clear of the jump button on tablets.
  - Where even the compact panel would reach the jump button (under ~350 px tall, e.g. 568x320), the panel opens folded
    each time it appears and folds if the screen turns that small while it is open; a tap unfolds it. A fold made this
    way is undone on a bigger screen; a fold the player made is kept.
  - Without TravelUI (it failed to build) Hud sets no `FlyTo` / `OpenTravel` hooks, and FLY THERE shows a hint toast.
  - A pinned auction panel away from the island offers "🎈 FLY THERE" (`TravelUI.Go("SkyAuction")`).
  - TRAVEL shows a pulsing LIVE badge during Legendary+, Mega or first-visit lots while the player is off the island.
  - Decor ✖ shows only on the picked spot, with a "✖ TAKE OUT" button; decor cards are fully tappable; text >= 9 px at
    800x360. The ✖ (24 units) and its 27-unit hit area sit on the spot's outer corner, clear of the tile centre, so
    tapping a picked spot again un-picks it.
  - Cash pills in the RANCH and SELL headers below 560 px height.
  - Upgrade cards show the gain ("+5% more income").
  - The SELL estimate shows what the seller receives after the fee.
  - A "Top bidder left!" guard line if a state ever has HasBids true and TopName "" (the current server never sends
    one: `Auction.undoBids` restores the latest standing bid or reopens the lot).
  - BID and +25% respect MaxBid ("Top price reached!").
  - NPC bidders shout from one reused speech bubble.
  - Rainbow paint also cycles the gate sign frame and crossbeam, found by size like RanchStyle does.
  - While the local player's UserId is in `state.Barred`: BID and +25% are grey with "Bid cancelled - no more bids on
    this lot" (before FLY THERE, top price, cash and ranch-full reasons); losing the top to the bar flashes "BID
    CANCELLED" (red, no swoosh) instead of "OUTBID!"; a reopened lot says "No bids yet" without "be the first!"; TRAVEL
    shows no LIVE badge or "🔴 LIVE" line for that lot (`IsFar()` is false and `Summary()` nil while barred). The next
    lot clears it.
  - New client APIs: `UIKit.guiInsetY`, `UIKit.jumpRect`, `TravelUI.Go`, `AuctionPanel.Relayout/IsCompact/IsFar/IsBarred/HasVisited`
    (`BidBlock` returns `(reason, kind)`), `RanchPanel.SetShort/GainText`, Hud hooks `FlyTo`, `OpenTravel`,
    `OnAuctionChanged`.
- **Whole-map budget** (StreamingEnabled is off, so every client loads all of it):
  - 17,871 map parts at boot (world 15,976 + island 1,895). Each maxed ranch adds about 572, so 8 maxed ranches give
    about 22,445, plus about 3,100 creature parts.
  - This is accepted for v4 and supersedes MAP_v4 §12's 17,000 cap. Treat 23,000 map parts (excluding creatures) as
    the new hard ceiling.
  - Before adding more, trim first: island cloud and islet parts, or garden and trim parts at levels 4-5.
- **Deferred (ideas, not defects):**
  - A paint preview on your own ranch before buying.
  - A UIScale floor for very small phones (needs every panel's grid redone).
  - A "🎈 Sky Auction" arrow on the spawn signpost (the station is about 72° left of the spawn's facing).
