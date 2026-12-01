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
```
`reconcile`: RanchUp keeps only the 4 track keys, each an integer clamped to 1..#Levels (missing -> 1);
PaintOwned / DecorOwned keep only known ids (`Config.PaintById` / `Config.DecorById`); Paint must be a known id that is
owned (or "Classic") else "Classic"; Decor keeps keys "1".."10" whose value is an owned known decor id, an item in
at most one slot (first slot by number wins). Ranch entries may carry a transient `Listed = true` (auction, never
stored: reconcile already rebuilds entries with only Id/Mut/Stage/ReadyAt). Upgrades, paint and decor survive
rebirth (Rebirth does not touch these fields).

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
  (disco ball, UFO, arcade lights) so Ambience animates them; Fx "glow"/"fountain" where it helps (few lights!).
- Part budget per plot (on top of the hidden defaults): fence <= 220 parts, barn <= 260, garden <= 160, podium trims
  <= 120 (all 20), each decor item <= 45. Small bits `CastShadow = false` (BuildTemplate already does < 1.5 studs).
- `RanchStyle.Apply(plot, look)`: builds the look into `plot.Model.Upgrades` (a Folder), incremental (keep pieces whose
  inputs did not change: compare with the last applied look of that plot); hides the default `RanchPart` Fence/Barn
  props while the plot is owned (parent them to a hidden folder in ServerStorage, keep a reference) - the level-1
  fence/barn are rebuilt from RanchData so paint can colour them; recolours `Paint = 1/2` parts (Classic = `plot.Accent`
  main + cream trim `rgb(255, 246, 230)`; paint `Material` / `TrimNeon` honoured; Rainbow -> attribute `Rainbow = true`
  on `plot.Model.Upgrades`, the client cycles it); restyles `plot.Podiums` from `Config.RanchTracks.Pads.Levels[lv].Podium`
  (+ trims); sets `plot.Base` colour/material by Garden level; places decor in `RanchData.DecorSlots[i]`; the Statue
  item = a pedestal + `Builder.Build(def, mut, stage)` of `look.StatueId`, every part gold (`rgb(255, 200, 60)`,
  Metal, no Neon, transparency kept), scaled to fit 4.5 studs tall (if no StatueId: an empty pedestal with a "?" plaque).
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
  gate), with a sign "🎈 Sky Auction".
- `AuctionWorld.Build(map) -> info`: builds everything under `map.SkyAuction` (Model) plus the station under
  `map.SkyAuction` too (or `map.BalloonStation`); returns `{ Folder, Spawn = CFrame (arrival on the island, facing the
  hall), StationSpawn = CFrame (arrival in the village next to the station), HallZone = BasePart, LotStage = BasePart,
  AuctioneerSpot = BasePart, Seats = { BasePart x6 } (NPC bidders), Board = BasePart, Bounds = { Min = Vector3, Max =
  Vector3 } (island volume for the fall rescue) }`. Named instances (the client finds them by name under
  `workspace.Map.SkyAuction`): `Spawn`, `HallZone` (invisible box, CanCollide/CanQuery/CanTouch false, covering the
  amphitheatre), `LotStage` (the pedestal top: lots stand on its top centre), `AuctioneerSpot`, `BidderSeats/Seat1..6`
  (each facing the stage), `Board` (a flat part facing the audience, ~24 x 10, for a SurfaceGui), `ConsignDesk` (with a
  ProximityPrompt named `ConsignPrompt`, ActionText "Sell a brainrot", HoldDuration 0), and two travel prompts: a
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
  `HallZone` (+6 studs margin), not the seller, amount >= MinNext, amount <= cash, a free ranch slot
  (`Ranch.FreeSlots > 0`), `BidCooldown`. Accepted -> top bidder, broadcast; the previous top player gets
  `ctx.Notify(..., "error")` "Outbid! ...". Cash is only taken at the end.
- Settle: player on top -> re-check (still here, cash >= bid, free slot) -> take cash, `Ranch.Deposit(player, id, mut,
  stage)`, `data.AuctionWins += 1`, save soon; if the re-check fails the best NPC wins at its last bid. Player lot ->
  the seller (if still here and the entry is still theirs) gets `floor(price * (1 - HouseFee))`, the entry is removed
  with `Ranch.RemoveEntry`, `AuctionSales += 1`; nobody bid (rare) -> lot returned (`SetListed(false)`). Legendary+
  sales announce to everyone (`ctx.NotifyAll`).
- Consign: `AuctionConsign(slot)` C->S: valid slot entry, not listed, queue not full, no other lot of this player
  queued or on stage, player in the hall or near the ConsignDesk (12 studs). -> `Ranch.SetListed(true)`, queued.
- `Auction.CleanupPlayer(player)` (left) and `Auction.CancelPlayerLots(player)` (rebirth): cancel their queued/active
  lot (unlist, entry stays), drop them as top bidder (the price stays; NPCs may raise again).
- Stage visuals (server): the lot model (`Builder.Build(def, mut, stage)` + `Builder.AddTag`) on `LotStage`, with
  attribute `Spin = 25` (Ambience turns it), destroyed after the lot; an auctioneer (e.g. `Bonkfather` stage 1, Gold
  mutation) at `AuctioneerSpot` facing the seats, holding a `Gavel` part (a Model named `Gavel` with a pivot at the
  handle end); NPC bidders = small Common brainrots on `Seat1..6` with a BillboardGui name and a `Paddle` part.
- State (`AuctionState` S->all, and `GetAuction` RemoteFunction `() -> state`): `{ Phase = "lot"|"break"|"idle", LotId,
  CreatureId, Mut, Stage, Rarity, Income (base income, per second), Value? (not sent), Seller = "House"|DisplayName,
  SellerUserId (0 = house), Bid, HasBids, MinNext, TopName, TopUserId (0 = NPC/none), TopSeat (NPC seat 1..6 or 0),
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
