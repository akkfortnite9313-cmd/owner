# Lasso a Brainrot - v3 spec (evolution, catch behaviors, Frosty Peaks, index, animations)

Game: Roblox, Luau, built with Rojo (`default.project.json`). Nobody can run Roblox Studio here, so code must be
written carefully against the real Roblox API. Syntax check: `luau-compile --null <file>` (binary path is given in
your task). Build check: `~/.cargo/bin/rojo build default.project.json -o /tmp/x.rbxlx`.

Already done (do not redo): `src/shared/Config.luau` has the new creatures, `Config.Behaviors`, `Config.Evolution`,
`Config.IndexRewards`, zone 4 "Frosty Peaks". `src/shared/CreatureBuilder.luau` supports
`Builder.Build(def, mutation, stage)` (stage 2 = Mega model, scaled by `Config.Evolution.MegaScale`),
`Builder.DisplayName(def, mutation, stage)`, `Builder.AddTag(model, def, mutation, incomePerSec, stage)`.
Blink eyelid parts have attribute `Lid = true` (Transparency 1) and `LidTransparency` (their normal transparency).
Built models carry attributes `CreatureId, Stage (1|2), Behavior, Mutation, Height`.

## File ownership (one owner per file - never edit a file you do not own)
| Owner | Files |
|---|---|
| S1 Creatures | `src/server/Creatures.luau` |
| S2 Progress | `src/server/Ranch.luau`, `src/server/DataService.luau`, `src/server/Main.server.luau` |
| W World | `src/server/WorldBuilder.luau`, `tools/design_world.py`, `src/server/WorldData.luau` (generated), `tools/preview/world.js` |
| C1 Client | `src/client/Main.client.luau` (+ new client modules `src/client/Effects.luau` etc. if wanted) |
| C2 UI | `src/client/Hud.luau`, `src/first/Loading.client.luau` |
| Creature artists | `tools/creatures/<Id>.py` (one file each) |
Shared read-only for everyone: `Config.luau`, `CreatureBuilder.luau`, `Util.luau`, `kit.py`, this spec.
If you believe a read-only file needs a change, do NOT edit it: describe the change in your final report.

## Remotes (created by S2 in Main.server.luau inside `ReplicatedStorage.Remotes`)
Existing RemoteEvents: ThrowLasso, TugStart, TugResult, TugEnd, Release, BuyUpgrade, Rebirth, Notify, Popup, Caught, ClientReady.
New:
| Name | Type | Direction / payload |
|---|---|---|
| `Evolve` | RemoteEvent | C->S `(slot: number)` - request evolving the brainrot in that ranch slot (the ProximityPrompt also works without it) |
| `Evolved` | RemoteEvent | S->all clients `(plotIndex: number, slot: number, creatureId: string, mutation: string, ownerUserId: number)` |
| `Dodged` | RemoteEvent | S->thrower `(uid: string)` - the brainrot dodged the lasso |
| `ThrowRejected` | RemoteEvent | S->thrower `(uid: string)` - the server refused that ThrowLasso (fired on every refusal except throttled spam: no plot, carrying, too far, zone Power, already roped, tug not doable, unknown uid, ...); the client drops its local lasso-loop projectile |
| `Yank` | RemoteEvent | not used (yanks are simulated on the client, see Heavy) - do not create |
| `GetIndex` | RemoteFunction | C->S `()` returns `{ Found = {[id]=true}, Mega = {[id]=true}, Claimed = {[zoneId]=true} }` (zone ids as numbers) |
| `ClaimIndex` | RemoteEvent | C->S `(zoneId: number)` - claim the zone reward if every creature of that zone is in `Found` |
`Caught` stays S->C `(creatureId, mutation)` fired to the catcher when the brainrot is deposited on the ranch.

### Throw refusals (S1 server, C1 client mirror)
- Server (`Creatures` onThrow) checks, in order: throttle (< 0.15 s since the last throw: dropped silently, no
  ThrowRejected), thrower already tugging, no profile, no plot, unknown uid / own carried brainrot, carrying, no
  character, range, then per state: wander -> zone Power, doability, dodge; carried -> steal already under way,
  steal cooldown, carrier safe at home, doability; anything else (being tugged) -> "already lassoing". Every
  refusal fires `ThrowRejected(uid)`; a toast says why only where there is something to tell.
- Range: the client throws (and highlights green) only within `Config.RangeStuds(Range) + 4`; the server accepts up
  to `RangeStuds + 10` (`THROW_RANGE_SLACK`): the extra 6 studs absorb replication lag on a receding target (carrier,
  fleeing brainrot), so a throw the client showed as in range is not refused as "Too far!". Checked once on arrival;
  the rope snaps at `Range * Config.Tug.BreakDistanceMult`.
- No plot: the "No free ranch on this server" toast only goes to a player queued for a plot (player attribute
  `WaitingForPlot = true`, set by S2 while every plot is taken, cleared when a freed plot is handed over); a
  player who is still joining is refused silently.
- Client mirror (`Main.client` throwBlocker, same order as the server where it can see it; carrying and no plot
  can't both be true): carrying, no plot
  (player attribute `PlotIndex` is nil while the player has no ranch), already roped (the server parents the rope
  Beam named `LassoRope` to the creature Root for the whole tug or steal), zone Power, doability (`canWinTug` is a
  hand copy of `Creatures.tugParams`, incl. heavy GainMult/DecayMult and the yank drain - change both together).
  When it predicts a refusal it still sends ThrowLasso (the server toasts why) but plays no lasso loop.

## Data (S2, DataService)
Ranch entries become `{ Id = string, Mut = string, Stage = 1|2, ReadyAt = unix seconds }`.
- On deposit: `Stage = 1`, `ReadyAt = os.time() + Config.Evolution.TimeByRarity[rarity]`.
- Migration in reconcile/load: any entry missing `Stage` gets `Stage = 1`; missing `ReadyAt` gets `os.time() + time`.
- New top-level fields: `MegaIndex = {}` ([id] = true once you evolved one), `IndexClaimed = {}` (keys are zone ids
  stored as **strings** in the DataStore, e.g. `["1"] = true`, because DataStores reject mixed key tables; convert
  to numbers when returning from GetIndex).
- Growth keeps running while offline (ReadyAt is absolute time).
- Session lock: top-level `Lock = { Job = game.JobId, Id = <session GUID>, Time = unix seconds }`, written by
  every load and save (all writes are UpdateAsync) and cleared by the leave save. A write only goes through while
  the stored `Lock.Id` is the session's own; otherwise that server stops saving the profile and kicks the player.
  A load waits while another live server holds a fresh lock (< 300 s old; retries every 4 s, takes it over after
  ~24 s). A rejoin on the same server waits up to 30 s for that server's own leave save.
- `LastOnline` is moved to now by saves only after the join's offline earnings were paid (profile flag `Started`,
  not stored), so a save during the join (early leave, autosave, receipt) never erases the time away.

## Evolution (S2: Ranch + Main)
- Income of an entry: `def.Income * MutationMult * (Stage == 2 and Config.Evolution.MegaIncomeMult or 1) * ctx.IncomeMult(player)`.
- Sell price: `def.Income * MutationMult * SellMultiplier * (Stage == 2 and MegaSellMult or 1)`.
- Ranch models are built with `Builder.Build(def, entry.Mut, entry.Stage)` and tagged with stage.
- Each ranch model root gets attributes: `Slot`, `OwnerId` (UserId), `Stage`, `ReadyAt`, `GrowTotal`
  (= TimeByRarity[rarity]), `Income` (per second). Clients use them to draw growth bars (C1).
- Stage-1 models get a second ProximityPrompt "Evolve!" (`KeyboardKeyCode = Enum.KeyCode.R`, HoldDuration 0.8,
  `Enabled` only when `os.time() >= ReadyAt` - S2 flips it on with a cheap periodic check, e.g. every 2 s per owned
  ranch, no per-second rebuilds). Sell prompt keeps key F. Only the owner may trigger.
- Evolve: validate owner, slot, stage 1, time reached -> `Stage = 2`, `MegaIndex[id] = true`, rebuild ranch,
  `Remotes.Evolved:FireAllClients(plotIndex, slot, id, mut, player.UserId)`, notify the owner, `ctx.Sync`.
- `Remotes.Evolve` (C->S slot) does the same validation (lets the UI offer a button).

## Index (S2 server side, C2 UI)
- `Found[id]` = existing `data.Index[id]`. `Mega[id]` = `data.MegaIndex[id]`.
- Claim zone z: every `Config.Creatures` entry with `Zone == z` must be found; not claimed yet -> add
  `Config.IndexRewards[z].Cash`, mark claimed, notify, Sync.
- `ctx.IncomeMult(player)` multiplies by `1 + sum(IncomeBonus of claimed zones)`.
- Player attribute `IndexBonus` (number, e.g. 0.2) is synced so the UI can show it.

## Catch behaviors (S1 server, C1 + C2 client)
Read `Config.Behaviors` and `def.Behavior`. Wild model attributes S1 maintains: `Uid, Zone, Behavior, Tired (bool)`.
- **flee**: while wandering, if any living player's HumanoidRootPart is within `Radius`, run directly away from the
  closest one at `min(rarity speed * SpeedMult, MaxSpeed)` (stay inside the zone bounds; slide along the edge) for
  up to `RunTime`; then set `Tired = true` for `TiredTime` (stands still, panting wobble). It does not flee while
  tired, tugged or carried. Lassoing works any time if in range.
- **heavy**: walks at `SpeedMult`. Tug: `gain *= GainMult`, `decay *= DecayMult`. Send `Behavior = "heavy"`,
  `YankEvery = {min,max}`, `YankAmount` in the TugStart info; the client subtracts `YankAmount` from progress at
  random intervals and calls `ui.Yank()`. Server anti-cheat: keep the existing minimum-time check (yanks only make the
  real time longer, so the bound stays valid).
- **dodge**: on ThrowLasso for a wandering creature that is not `Tired`: with probability `Chance` it dodges - S1
  makes it hop sideways `HopDistance` studs (short arc over ~0.35 s, stays in zone), fires `Remotes.Dodged` to the
  thrower and does NOT start a tug. After `DodgesUntilTired` dodges (counted per creature) it becomes `Tired` for
  `TiredTime`; throws at a tired creature always land. Stealing from a carrier is never dodged.
- **normal**: as today.
- TugStart info gets `Behavior` (string) for every tug. Steals: `Behavior = "normal"` (no yanks).
- Wander animation (server, cheap): waddle roll `sin(t*speed)*~6 deg`, small hop; fleeing = faster hop + forward lean.
- **Decor avoidance (S1, NoWander)**: wild brainrots never walk into solid decor, pools or tall walk-through props.
  Contract: `WorldData.NoWander = { { x, z, r }, ... }` (world space, r = footprint radius with no padding; generated
  by `tools/design_world.py`, see `docs/MAP_v4.md` section 19). Creatures requires `script.Parent.WorldData` in a pcall
  once at load. If it is missing or malformed, it behaves exactly as before; malformed entries are skipped. The discs are
  binned into a 16-stud grid, so a test reads one cell. Each disc is listed in every cell its r + 5 reaches (5 = the
  largest pad, 3, plus the longest flee step, 2). Each creature keeps a pad = half its narrower hitbox side, clamped
  to 1.5..3, and its centre stays out of r + pad.
  - Spawn spots and wander targets: up to 12 random tries for a free spot. A spawn spot must also be roomy: a clear
    straight walk of 24 studs (sampled every stud) inside the zone bounds in one of 16 evenly spaced directions
    (random start angle). A free spot in an enclosed pocket (overlapping discs, alone or with the zone edge, close
    it off) never has one; if no try is roomy, the first free one is used. For a target, a clear straight path
    (sampled every 3 studs) is preferred; the first 6 tries are anywhere in the zone, then 6 spots 2-24 studs
    away (these may lie in the 8-stud edge strip, which is how a creature gets out of a pocket between decor and
    the zone edge). Next best is the longest clear start (>= 4 studs) of a blocked path, then any free spot.
  - Wander step: if the next step is blocked, the creature does not move. It picks a new target and pauses 0.3 s.
  - Flee: `slide` drops the zone-edge components, then the inward component along the normal of every disc the next
    step would enter, and repeats this until nothing changes (at most 4 passes). The creature slides round the disc
    at full speed. A near-zero remainder counts as cornered, like a zone corner: it stays put and tires after
    `RunTime`. That happens when it flees dead centre at a disc, or into a wedge between discs or between a disc and
    the edge (still changing after 4 passes). The slid step is checked once more before it is taken.
  - Dodge hop: the hop's path and landing must be clear. If not, it tries the other side, then half a hop on this
    side, then on the other side. If all are blocked, it hops on the spot; that still counts as a dodge.
  - A creature already inside a disc can always leave it: only steps that end in a new disc, or go deeper into one
    it is in, are refused. After 8 refused wander steps in a row it may also cross discs it is already in, never
    new ones, until it is out of all of them. This only helps a creature that stands inside discs, not one in a
    free pocket that discs close off: that is the watchdog's job.
  - Watchdog (a free pocket a creature still ends up in: the spawn fallback, or a flee step / hop across a thin
    overlap of two discs). Every 3 s a wandering creature checks whether it stands somewhere roomy (the spawn test).
    If it has not for 18 s, it is boxed in; time spent tugged, hopping, tired or fleeing does not count. If no player
    is within NEAR_DIST (Tier 2), it moves to a roomy spawn spot in its zone. Otherwise it walks, crossing discs as
    before NoWander, to the nearest roomy free spot found 2-48 studs away (24 tries; if none, any roomy spot in the
    zone). Once it gets there it is back to normal; a tug, hop, tiredness or fleeing ends that walk. None of this
    runs without NoWander discs.
  - Cost per frame: one grid-cell read per moving creature (two when fleeing), with no allocations, plus one
    roomy check (at most 16 x 24 one-stud samples, usually one 24-sample walk) per wandering creature every 3 s.
    Replication tiers, tug, carry, throw range and golden hour are unchanged.
- Rope Beam: brighter, slightly glowing (LightEmission ~0.4, two-tone ColorSequence, Width 0.35).

## Client effects (C1, Main.client and optional new modules)
- **Blink**: every 2.5-6 s (random per model) for creature models within 120 studs (wild in `workspace.Creatures`,
  ranch in `workspace.Map.Plots.*.Brainrots`), set parts with attribute `Lid` to `LidTransparency` for 0.12 s, then back to 1.
- **Ranch idle**: ranch models within 150 studs bob/sway locally (server never moves them, so local CFrame edits
  stick). Store each model's original pivot on first sight; restore when far.
- **Growth bar**: for ranch models (attributes `ReadyAt, GrowTotal, Stage, OwnerId`) within 80 studs show a small
  BillboardGui under the name tag: "⏳ m:ss" progress bar, or "✨ READY! Hold R" when ready (Stage 1 only).
- **Floating cash**: every ~2.5 s pick a random brainrot on the local player's own plot and float "+$X" (X = its
  `Income` x 2.5) upward and fade.
- **Fireworks**: on `Caught` burst confetti + sparkles at the character, play a sound, call
  `ui.BigAnnounce("CAUGHT!", rarityColor)`. On `Evolved` burst at the pad
  (`workspace.Map.Plots["Plot"..plotIndex].Pads["Pad"..slot]`) for everyone nearby; if `ownerUserId` is the local
  player also `ui.BigAnnounce("MEGA EVOLUTION!", gold)`.
- **Tired / behavior marker**: wild model with `Tired == true` shows a 💦 billboard; `Behavior == "flee"` models that
  are currently fleeing (attribute `Fleeing == true`, set by S1) show 💨.
- **Dodged**: toast "It dodged! Wait until it's tired 💦" (once per 3 s max) and a quick sound.
- **Heavy tug**: client tug sim applies yanks (see above).
- **Lasso throw**: when firing ThrowLasso, a quick local lasso-loop projectile (a neon ring part + trail) flies from the
  hand to the target in ~0.18 s.
- Sounds: only built-in `rbxasset://sounds/...` files that ship with Roblox (e.g. electronicpingshort.wav,
  clickfast.wav, swoosh.wav, button.wav, victory.wav? - only use ones you are confident exist; a missing sound just
  logs a warning, never crashes).
- Performance: one RenderStepped/Heartbeat loop per feature at most, distance culling, reuse instances, no per-frame
  Instance.new.

## UI (C2)
- `ui.BigAnnounce(text: string, color: Color3?)` - big centre text that pops in, wobbles, fades (~1.6 s), queues.
- `ui.Yank()` - flash the tug bar red and shake it.
- `ui.ShowTug(info)` - if `info.Behavior == "heavy"` show "🏋️ HEAVY! It pulls back!" hint; otherwise existing text.
- **Index** button "📖 INDEX" in the left menu (above or below SHOP). Panel with 4 zone tabs; each tab a grid of
  cards: ViewportFrame with the 3D model (`Builder.Build(def, "Normal", 1)` cloned into a WorldModel/viewport, camera
  framed on it, slowly rotating), name, rarity colour, income, behavior icon; undiscovered = black silhouette + "???".
  Second small badge if the Mega form was found. Footer per tab: progress "7/8 found", reward text, CLAIM button
  (enabled when complete and not claimed; fires `ClaimIndex`). Data via `Remotes.GetIndex:InvokeServer()` (wrap in
  pcall) each time the panel opens. Build viewports lazily per tab; destroy on close.
- Show `IndexBonus` somewhere (e.g. "Index bonus: +20% income" in the index panel).
- **Loading screen** (`src/first/Loading.client.luau`, a LocalScript in ReplicatedFirst):
  `ReplicatedFirst:RemoveDefaultLoadingScreen()`; full-screen gradient background, big "LASSO A BRAINROT" title
  (FredokaOne, stroke, bounce), animated spinning lasso ring, tips that rotate ("Fast brainrots run away - chase them!",
  ...), a progress bar; waits for `game:IsLoaded()` and `workspace:GetAttribute("WorldReady") == true` (S2 sets it
  after the world is built) with a 25 s safety timeout and at least 2.5 s on screen; then fades out and destroys itself.
  Must not require modules that may not be replicated yet; if it shows a creature, wait for
  `ReplicatedStorage:WaitForChild("Shared")` with a timeout.

## World (W)
> Superseded for the ranch layout, decor and ambient life by `docs/MAP_v4.md`: the 8 plots now come from
> `WorldData.Plots` (rotated, around a village square; contract C1 adds `plot.CFrame`/`plot.Yaw`), decor from
> `WorldData` props, and client critters from `workspace.Map.Life` markers (`src/client/Ambience.client.luau`).
> The zone-4 notes below are kept for history.
- Zone 4 **Frosty Peaks** (Config: ZMin 550, ZMax 730, Requirement 45): Snow/Glacier/Ice terrain, snowy pines, ice
  crystals (Neon cyan/white), snowmen, an igloo, frozen pond (Ice terrain, flat at y=0 so creatures still walk), candy-cane
  lamps, ice mountains behind the zone. The volcano backdrop currently sits at z = 650 - move it beside zone 3 (outside
  the walls, e.g. x = +230) so it does not block zone 4.
- Arch + gate for zone 4 come from the existing loop over `Config.Zones` (add a 4th arch colour). Invisible walls
  already use the last zone's ZMax.
- More detail everywhere, within budget (the whole map should stay under ~14k parts): flowers along paths, fence
  details, a windmill or well near the ranch row, signposts, bridges/stones on paths, butterflies (meadow), heat
  shimmer/embers (volcano), falling snow (zone 4). Ambient particles: ParticleEmitters on large invisible,
  non-collidable, CanQuery=false parts covering each zone, modest Rate (mobile).
- Keep functional pieces exactly as they are (plots, pads, signs, gates and their attribute/name contracts).
- Update `tools/preview/world.js` so the preview renders zone 4 too, and add a `mode=frosty` scene mirroring the
  desert/volcano scenes with zone-4 creatures.

## Server context (`ctx`) used across modules
Existing: `ctx.Remotes, ctx.Data, ctx.World, ctx.Ranch, ctx.Creatures, ctx.IsGolden(), ctx.IncomeMult(player),
ctx.Notify(player, text, kind), ctx.NotifyAll(text, kind), ctx.Popup(player, title, body), ctx.AddCash(player, n),
ctx.Sync(player)`. `ctx.Ranch.Deposit(player, creatureId, mutation) -> boolean` keeps its signature.
