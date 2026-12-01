-- Wild brainrots: spawning, wandering, catch behaviors (flee / heavy / dodge),
-- lasso tug-of-war, carrying home and stealing.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local Creatures = {}
local ctx: any

local BEH = Config.Behaviors

-- tuning that is not gameplay balance (balance lives in Config)
local SCAN_INTERVAL = 0.1 -- seconds between player-proximity scans (flee + culling)
-- Every Root.CFrame write replicates to every client (StreamingEnabled is off), and each client then moves
-- ~100 welded parts. So writes are rate-limited by the distance to the closest living player. That tier
-- is shared by every client (not per client), so even tier 0 is capped below the frame rate; only a
-- tugged brainrot is written every frame (its thrower watches it struggle up close).
local FULL_DIST = 80 -- a living player this close: CFrame written at FULL_INTERVAL
local NEAR_DIST = 220 -- a living player this close: CFrame written at MID_INTERVAL
local FULL_INTERVAL = 1 / 30 -- seconds between CFrame writes for close creatures
local MID_INTERVAL = 1 / 20 -- seconds between CFrame writes for mid-distance creatures
local FAR_INTERVAL = 0.3 -- seconds between CFrame writes for far creatures
local DEPOSIT_RETRY = 2 -- seconds before retrying a deposit that errored
local BOUNDS_MARGIN = 8 -- studs kept between a creature and its zone edge
local FLEE_CALM_MULT = 1.6 -- a fleeing creature calms down once the closest player is Radius * this away
local FLEE_REGEN_TIME = 8 -- seconds of calm to refill a flee creature's full RunTime stamina
local HOP_TIME = 0.35 -- dodge hop duration
local HOP_HEIGHT = 2.4 -- dodge hop arc height
local THROW_COOLDOWN = 0.15 -- per-player ThrowLasso throttle (the client waits 0.3 s, so jitter never trips it)
-- ThrowLasso is accepted up to Lasso Range + this. The client only throws within range + 4; the extra 6 studs
-- absorb replication lag (the server sees a receding target - carrier, fleeing brainrot - further away than
-- the thrower's screen did). Checked once on arrival; the rope snaps at Range * BreakDistanceMult (>= 44.8).
local THROW_RANGE_SLACK = 10
-- NoWander avoidance (WorldData.NoWander: { x, z, r } discs around solid / walk-through decor, docs/MAP_v4.md s19)
local NW_CELL = 16 -- grid cell size (studs); a disc is listed in every cell its r + NW_PAD_MAX + NW_STEP reaches
local NW_STEP = 2 -- longest single move (flee MaxSpeed 19 x the 0.1 s dt cap): a flee step reads its start cell only
local NW_PAD_MIN = 1.5 -- a creature's pad = half its narrower hitbox side, clamped to these
local NW_PAD_MAX = 3
local NW_TRIES = 12 -- random points tried for a free spawn spot / wander target
local NW_SAMPLE = 3 -- a wander target's straight path is sampled every this many studs
local NW_MIN_LEG = 4 -- shortest clear part of a blocked path that is still worth walking to
local NW_NEAR = 24 -- the last half of a target's tries are spots 2..NW_NEAR studs away (a way round what is in front)
local NW_LOOSE_AFTER = 8 -- wander steps refused in a row before a creature inside discs may cross them to get out
-- room to wander: a clear straight walk of NW_ROOM studs (sampled every NW_ROOM_SAMPLE) in one of NW_ROOM_DIRS evenly
-- spaced directions. A spot in an enclosed pocket of discs (alone or with the zone edge) never has one.
local NW_ROOM = 24
local NW_ROOM_DIRS = 16
local NW_ROOM_SAMPLE = 1
-- watchdog: a wandering creature checks every NW_WATCH_EVERY seconds whether it stands somewhere roomy; none for
-- NW_WATCH_TIME seconds = boxed in
local NW_WATCH_EVERY = 3
local NW_WATCH_TIME = 18

local RAD = math.rad
local SIN = math.sin
local ABS = math.abs

local ROPE_COLORS = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(250, 214, 130)),
	ColorSequenceKeypoint.new(0.2, Color3.fromRGB(196, 128, 58)),
	ColorSequenceKeypoint.new(0.4, Color3.fromRGB(250, 214, 130)),
	ColorSequenceKeypoint.new(0.6, Color3.fromRGB(196, 128, 58)),
	ColorSequenceKeypoint.new(0.8, Color3.fromRGB(250, 214, 130)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(196, 128, 58)),
})

type Hop = {
	From: Vector3,
	To: Vector3,
	T0: number,
	Dur: number,
	FaceYaw: number,
	RollSign: number,
	Tire: boolean,
}

type Rec = {
	Uid: string,
	Def: any,
	Mut: string,
	Model: Model,
	Root: BasePart,
	Zone: any,
	Behavior: string, -- "normal" | "flee" | "heavy" | "dodge"
	State: string, -- "wander" | "tug" | "carried"
	Pos: Vector3, -- centre of the hitbox at rest (Y = HalfY)
	HalfY: number,
	Pad: number, -- horizontal half-size kept clear of NoWander discs
	NwStuck: number, -- wander steps refused by NoWander in a row
	NwSince: number, -- watchdog: last time it stood somewhere roomy, or was not plain wandering (os.clock)
	NwCheckAt: number, -- watchdog: time of its next roomy check
	NwGhost: boolean, -- watchdog: walking out of a pocket, may cross discs until it reaches its target
	Target: Vector3,
	PauseUntil: number,
	TugBy: Player?,
	Carrier: Player?,
	Weld: WeldConstraint?,
	StealCooldownUntil: number,
	-- zone bounds (with margin)
	BX0: number,
	BX1: number,
	BZ0: number,
	BZ1: number,
	-- movement / animation
	WalkSpeed: number,
	StepFreq: number,
	HopH: number,
	RollAmp: number,
	FleeSpeed: number,
	FleeFreq: number,
	Phase: number,
	Yaw: number,
	YawOff: number,
	Lean: number,
	TugYaw: number,
	Tier: number, -- 0 = a player within FULL_DIST, 1 = within NEAR_DIST, 2 = nobody near
	WritePhase: number, -- fixed random time offset of this creature's CFrame writes (0..FAR_INTERVAL)
	WriteSlot: number, -- write interval it last wrote in
	-- behaviors
	Tired: boolean,
	TiredUntil: number,
	Fleeing: boolean,
	FleeX: number,
	FleeZ: number,
	RunLeft: number,
	Dodges: number,
	Hop: Hop?,
}

type Tug = {
	Rec: Rec,
	Start: number,
	Gain: number,
	Decay: number,
	IsSteal: boolean,
	Range: number,
	Beam: Beam,
	Att0: Attachment,
	Att1: Attachment,
}

local wild: { [string]: Rec } = {}
local zoneCount: { [number]: number } = {}
local tugs: { [Player]: Tug } = {}
local carrying: { [Player]: Rec } = {}
local fullWarned: { [Player]: number } = {}
local lastThrow: { [Player]: number } = {}
local depositRetryAt: { [Player]: number } = {}
local badDefs: { [string]: boolean } = {} -- creature ids whose model failed to build

-- reused every scan (no per-frame allocations of tables)
local threatPos: { Vector3 } = {}
local threatN = 0
local scanAcc = 0

local function hrpOf(player: Player): BasePart?
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if hrp and hum and hum.Health > 0 and hrp:IsA("BasePart") then
		return hrp
	end
	return nil
end

local function humanoidOf(player: Player): Humanoid?
	local char = player.Character
	return char and char:FindFirstChildOfClass("Humanoid")
end

----------------------------------------------------------------------
-- NoWander discs: wild brainrots never walk into solid decor, pools or tall walk-through props.
-- Binned once into a coarse grid, so a lookup only reads the discs of one cell (no scans, no allocations).
----------------------------------------------------------------------
local nwGrid: { [number]: { number } } = {} -- cell key -> flat { x, z, r, x, z, r, ... }
local nwCount = 0

local function nwKey(x: number, z: number): number
	return math.floor(z / NW_CELL) * 4096 + math.floor(x / NW_CELL) + 2048
end

do
	local ok, data = pcall(function()
		return require(script.Parent.WorldData)
	end)
	local list = ok and type(data) == "table" and data.NoWander
	if type(list) == "table" then
		for _, d in list do
			local x, z, r = nil, nil, nil
			if type(d) == "table" then
				x, z, r = d[1], d[2], d[3]
			end
			-- (bounds also reject NaN / inf, which would make the cell loops below misbehave)
			if type(x) == "number" and type(z) == "number" and type(r) == "number" and r > 0 and r < 100
				and math.abs(x) < 1e5 and math.abs(z) < 1e5
			then
				nwCount += 1
				local reach = r + NW_PAD_MAX + NW_STEP
				for cz = math.floor((z - reach) / NW_CELL), math.floor((z + reach) / NW_CELL) do
					for cx = math.floor((x - reach) / NW_CELL), math.floor((x + reach) / NW_CELL) do
						local key = cz * 4096 + cx + 2048
						local cell = nwGrid[key]
						if not cell then
							cell = {}
							nwGrid[key] = cell
						end
						table.insert(cell, x)
						table.insert(cell, z)
						table.insert(cell, r)
					end
				end
			end
		end
	end
end

-- a creature centred at (x, z) with horizontal half-size pad (<= NW_PAD_MAX) overlaps a disc
local function blocked(x: number, z: number, pad: number): boolean
	local cell = nwGrid[nwKey(x, z)]
	if not cell then
		return false
	end
	for i = 1, #cell, 3 do
		local dx, dz, rr = x - cell[i], z - cell[i + 1], cell[i + 2] + pad
		if dx * dx + dz * dz < rr * rr then
			return true
		end
	end
	return false
end

-- a step from (x0, z0) to (x1, z1) ends inside a disc it was not in, or goes deeper into one it is in
-- (a creature that somehow stands in a disc can walk out of it). loose: only entering a new disc counts (the way
-- out of a pocket where every direction is deeper into one of several overlapping discs)
local function moveBlocked(x0: number, z0: number, x1: number, z1: number, pad: number, loose: boolean?): boolean
	local cell = nwGrid[nwKey(x1, z1)]
	if not cell then
		return false
	end
	for i = 1, #cell, 3 do
		local cx, cz, rr = cell[i], cell[i + 1], cell[i + 2] + pad
		local rr2 = rr * rr
		local ax, az = x1 - cx, z1 - cz
		local d1 = ax * ax + az * az
		if d1 < rr2 then
			local bx, bz = x0 - cx, z0 - cz
			local d0 = bx * bx + bz * bz
			if d0 >= rr2 or (d1 < d0 and not loose) then
				return true
			end
		end
	end
	return false
end

-- walks the straight line (x0, z0) -> (x1, z1) in NW_SAMPLE-stud (or `sample`-stud) samples: true if it stays clear,
-- else false and the last clear sample (where that walk has to stop)
local function walkClear(x0: number, z0: number, x1: number, z1: number, pad: number, sample: number?): (boolean, number, number)
	local dx, dz = x1 - x0, z1 - z0
	local n = math.max(1, math.ceil(math.sqrt(dx * dx + dz * dz) / (sample or NW_SAMPLE)))
	local px, pz = x0, z0
	for i = 1, n do
		local qx, qz = x0 + dx * i / n, z0 + dz * i / n
		if moveBlocked(px, pz, qx, qz, pad) then
			return false, px, pz
		end
		px, pz = qx, qz
	end
	return true, x1, z1
end

-- (x, z) has room to wander: a clear NW_ROOM-stud straight walk inside the zone bounds in one of NW_ROOM_DIRS
-- directions (random start angle)
local function roomy(zone: any, x: number, z: number, pad: number): boolean
	local bw = Config.MapHalfWidth - BOUNDS_MARGIN
	local a0 = math.random() * 2 * math.pi
	for k = 0, NW_ROOM_DIRS - 1 do
		local a = a0 + k * 2 * math.pi / NW_ROOM_DIRS
		local tx, tz = x + math.cos(a) * NW_ROOM, z + math.sin(a) * NW_ROOM
		if math.abs(tx) <= bw and tz >= zone.ZMin + BOUNDS_MARGIN and tz <= zone.ZMax - BOUNDS_MARGIN
			and walkClear(x, z, tx, tz, pad, NW_ROOM_SAMPLE)
		then
			return true
		end
	end
	return false
end

-- Random spot in the zone. With a pad (and discs loaded) it avoids the NoWander discs. Without `from` it is a spawn
-- spot: free and roomy (never in an enclosed pocket), else the first free one. With `from` it is a wander
-- target: preferably one whose straight path is clear (half the tries anywhere in the zone, then nearby spots that
-- may also lie in the BOUNDS_MARGIN strip: the way out of a pocket between decor and the zone edge), else the
-- longest clear start of a blocked path (the creature walks up to the obstacle, pauses and turns away), else any
-- free spot. If every try is inside a disc it is a plain random spot.
local function randomPointIn(zone: any, pad: number?, from: Vector3?): Vector3
	local w = Config.MapHalfWidth - 10
	if nwCount == 0 or pad == nil then
		return Vector3.new(math.random() * 2 * w - w, 0, zone.ZMin + 12 + math.random() * (zone.ZMax - zone.ZMin - 24))
	end
	local x, z = 0, 0
	local freeX, freeZ, hasFree = 0, 0, false
	local legX, legZ, legLen2 = 0, 0, NW_MIN_LEG * NW_MIN_LEG
	local hasLeg = false
	for i = 1, NW_TRIES do
		if from and i > NW_TRIES / 2 then
			local a, r = math.random() * 2 * math.pi, 2 + math.random() * (NW_NEAR - 2)
			local bw = Config.MapHalfWidth - BOUNDS_MARGIN
			x = math.clamp(from.X + math.cos(a) * r, -bw, bw)
			z = math.clamp(from.Z + math.sin(a) * r, zone.ZMin + BOUNDS_MARGIN, zone.ZMax - BOUNDS_MARGIN)
			local ox, oz = x - from.X, z - from.Z
			if ox * ox + oz * oz < 4 then
				continue -- clamped back by the zone edge to right next to it
			end
		else
			x, z = math.random() * 2 * w - w, zone.ZMin + 12 + math.random() * (zone.ZMax - zone.ZMin - 24)
		end
		if not blocked(x, z, pad) then
			if not from then
				if roomy(zone, x, z, pad) then
					return Vector3.new(x, 0, z)
				end
			else
				local clear, sx, sz = walkClear(from.X, from.Z, x, z, pad)
				if clear then
					return Vector3.new(x, 0, z)
				end
				local lx, lz = sx - from.X, sz - from.Z
				if lx * lx + lz * lz > legLen2 then
					legX, legZ, legLen2, hasLeg = sx, sz, lx * lx + lz * lz, true
				end
			end
			if not hasFree then
				freeX, freeZ, hasFree = x, z, true
			end
		end
	end
	if hasLeg then
		return Vector3.new(legX, 0, legZ)
	elseif hasFree then
		return Vector3.new(freeX, 0, freeZ)
	end
	return Vector3.new(x, 0, z)
end

-- model faces -Z: yaw that makes its LookVector point along (dx, dz)
local function yawOf(dx: number, dz: number): number
	return math.atan2(-dx, -dz)
end

-- move angle a toward b (shortest way) by fraction k
local function turn(a: number, b: number, k: number): number
	local diff = (b - a + math.pi) % (2 * math.pi) - math.pi
	return a + diff * math.min(1, k)
end

local function clampXZ(rec: Rec, x: number, z: number): (number, number)
	return math.clamp(x, rec.BX0, rec.BX1), math.clamp(z, rec.BZ0, rec.BZ1)
end

-- NoWander watchdog: a wandering creature boxed in by discs (an enclosed free pocket, alone or with the zone edge,
-- that it spawned in or reached with a flee step / hop across a thin overlap). Nobody near (Tier 2): it moves to a
-- roomy spot in its zone. Else its walk may cross discs, as before NoWander, to the nearest roomy free spot of
-- 2 x NW_TRIES tries 2..2 x NW_NEAR studs away (any roomy spot in the zone if none), and it is back to normal once it
-- gets there.
local function nwUnstick(rec: Rec, now: number)
	rec.NwStuck = 0
	if rec.Tier == 2 then
		local spot = randomPointIn(rec.Zone, rec.Pad)
		rec.Pos = Vector3.new(spot.X, rec.HalfY, spot.Z)
		rec.Target = randomPointIn(rec.Zone, rec.Pad, rec.Pos)
		rec.NwGhost = false
	else
		local px, pz = rec.Pos.X, rec.Pos.Z
		local best, bestD2 = nil, math.huge
		for _ = 1, 2 * NW_TRIES do
			local a, r = math.random() * 2 * math.pi, 2 + math.random() * (2 * NW_NEAR - 2)
			local x, z = clampXZ(rec, px + math.cos(a) * r, pz + math.sin(a) * r)
			local d2 = (x - px) * (x - px) + (z - pz) * (z - pz)
			if d2 < bestD2 and not blocked(x, z, rec.Pad) and roomy(rec.Zone, x, z, rec.Pad) then
				best, bestD2 = Vector3.new(x, 0, z), d2
			end
		end
		rec.Target = best or randomPointIn(rec.Zone, rec.Pad)
		rec.NwGhost = true
	end
	rec.NwSince, rec.NwCheckAt = now, now + NW_WATCH_EVERY
	rec.PauseUntil = now
end

local function behaviorOf(def: any): string
	local b = def.Behavior
	if type(b) == "string" and BEH[b] ~= nil then
		return b
	end
	return "normal"
end

local function setFleeing(rec: Rec, value: boolean)
	if rec.Fleeing ~= value then
		rec.Fleeing = value
		rec.Model:SetAttribute("Fleeing", value)
	end
end

local function setTiredFlag(rec: Rec, value: boolean)
	if rec.Tired ~= value then
		rec.Tired = value
		rec.Model:SetAttribute("Tired", value)
	end
end

local function becomeTired(rec: Rec, duration: number, now: number)
	setFleeing(rec, false)
	rec.TiredUntil = now + duration
	setTiredFlag(rec, true)
end

local function endTired(rec: Rec, now: number)
	setTiredFlag(rec, false)
	if rec.Behavior == "flee" then
		rec.RunLeft = BEH.flee.RunTime
	end
	rec.Dodges = 0
	rec.PauseUntil = now + 0.3
	rec.Target = randomPointIn(rec.Zone, rec.Pad, rec.Pos)
end

-- attributes every wild model carries (clients read them)
local function applyAttributes(model: Model, rec: Rec)
	model:SetAttribute("Uid", rec.Uid)
	model:SetAttribute("Zone", rec.Zone.Id)
	model:SetAttribute("Behavior", rec.Behavior)
	model:SetAttribute("Tired", rec.Tired)
	model:SetAttribute("Fleeing", rec.Fleeing)
end

local function tryBuild(def: any, mut: string): Model?
	local ok, model = pcall(Builder.Build, def, mut, 1)
	if ok and typeof(model) == "Instance" and model:IsA("Model") and model.PrimaryPart then
		return model
	end
	if not badDefs[def.Id] then
		badDefs[def.Id] = true
		warn("[Creatures] could not build " .. tostring(def.Id) .. ": " .. tostring(model))
	end
	if ok and typeof(model) == "Instance" then
		model:Destroy()
	end
	return nil
end

local function pickCreature(zone: any, luck: number)
	-- weighted rarity pick; luck boosts everything except the most common rarity in the zone
	local lowestOrder = math.huge
	for rarity in zone.Weights do
		lowestOrder = math.min(lowestOrder, Config.Rarities[rarity].Order)
	end
	local total = 0
	local weights = {}
	for rarity, w in zone.Weights do
		local adj = w
		if Config.Rarities[rarity].Order > lowestOrder then
			adj *= luck
		end
		weights[rarity] = adj
		total += adj
	end
	local roll = math.random() * total
	local chosen = nil
	for _, rarity in Config.RarityOrder do
		local w = weights[rarity]
		if w then
			roll -= w
			if roll <= 0 then
				chosen = rarity
				break
			end
		end
	end
	chosen = chosen or next(zone.Weights)
	local options = {}
	for _, def in Config.Creatures do
		if def.Zone == zone.Id and def.Rarity == chosen and not badDefs[def.Id] then
			table.insert(options, def)
		end
	end
	if #options == 0 then
		-- every creature of that rarity failed to build: fall back to any buildable one of the zone
		for _, def in Config.Creatures do
			if def.Zone == zone.Id and not badDefs[def.Id] then
				table.insert(options, def)
			end
		end
	end
	if #options == 0 then
		return nil
	end
	return options[math.random(1, #options)]
end

local function spawnOne(zone: any)
	local luck = ctx.IsGolden() and Config.GoldenHour.Luck or 1
	local def = pickCreature(zone, luck)
	if not def then
		return
	end
	local mut = Config.RollMutation(luck)
	local model = tryBuild(def, mut)
	if not model then
		return
	end
	local root = model.PrimaryPart :: BasePart
	local uid = HttpService:GenerateGUID(false)
	Builder.AddTag(model, def, mut, def.Income * Config.MutationMult(mut), 1)

	local behavior = behaviorOf(def)
	local rarity = Config.Rarities[def.Rarity]
	local walkSpeed = rarity.Speed
	local heavy = behavior == "heavy"
	if heavy then
		walkSpeed *= BEH.heavy.SpeedMult
	end
	local fleeSpeed = 0
	if behavior == "flee" then
		fleeSpeed = math.min(rarity.Speed * BEH.flee.SpeedMult, BEH.flee.MaxSpeed)
	end

	local halfY = root.Size.Y / 2
	local pad = math.clamp(math.min(root.Size.X, root.Size.Z) / 2, NW_PAD_MIN, NW_PAD_MAX)
	local spot = randomPointIn(zone, pad)
	local pos = Vector3.new(spot.X, halfY, spot.Z)
	local yaw = math.random() * 2 * math.pi
	model:PivotTo(CFrame.new(pos) * CFrame.fromOrientation(0, yaw, 0))

	local margin = BOUNDS_MARGIN
	local rec: Rec = {
		Uid = uid,
		Def = def,
		Mut = mut,
		Model = model,
		Root = root,
		Zone = zone,
		Behavior = behavior,
		State = "wander",
		Pos = pos,
		HalfY = halfY,
		Pad = pad,
		NwStuck = 0,
		NwSince = os.clock(),
		NwCheckAt = 0,
		NwGhost = false,
		Target = randomPointIn(zone, pad, pos),
		PauseUntil = 0,
		TugBy = nil,
		Carrier = nil,
		Weld = nil,
		StealCooldownUntil = 0,
		BX0 = -Config.MapHalfWidth + margin,
		BX1 = Config.MapHalfWidth - margin,
		BZ0 = zone.ZMin + margin,
		BZ1 = zone.ZMax - margin,
		WalkSpeed = walkSpeed,
		StepFreq = (heavy and 2.5 or 4) + walkSpeed * 0.5,
		HopH = heavy and 0.2 or 0.45,
		RollAmp = heavy and RAD(9) or RAD(6),
		FleeSpeed = fleeSpeed,
		FleeFreq = 6 + fleeSpeed * 0.5,
		Phase = math.random() * 10,
		Yaw = yaw,
		YawOff = 0,
		Lean = 0,
		TugYaw = yaw,
		Tier = 0,
		-- random phase over the longest interval (a multiple of the shorter ones): spreads the writes over frames
		WritePhase = math.random() * FAR_INTERVAL,
		WriteSlot = -1,
		Tired = false,
		TiredUntil = 0,
		Fleeing = false,
		FleeX = 0,
		FleeZ = 1,
		RunLeft = behavior == "flee" and BEH.flee.RunTime or 0,
		Dodges = 0,
		Hop = nil,
	}
	applyAttributes(model, rec)
	model.Parent = ctx.World.CreaturesFolder

	wild[uid] = rec
	zoneCount[zone.Id] = (zoneCount[zone.Id] or 0) + 1

	local order = rarity.Order
	if order >= 5 or mut == "Rainbow" or (order >= 4 and mut ~= "Normal") then
		ctx.NotifyAll("A " .. Builder.DisplayName(def, mut) .. " (" .. def.Rarity .. ") appeared in " .. zone.Name .. "!", "rare")
	end
end

local function removeRec(rec: Rec)
	if wild[rec.Uid] == nil then
		return
	end
	wild[rec.Uid] = nil
	if rec.State ~= "carried" then
		zoneCount[rec.Zone.Id] = math.max(0, (zoneCount[rec.Zone.Id] or 1) - 1)
	end
	rec.Model:Destroy()
end

----------------------------------------------------------------------
-- Tug of war
----------------------------------------------------------------------
local function handAttachment(player: Player): Attachment?
	local char = player.Character
	if not char then
		return nil
	end
	local hand = char:FindFirstChild("RightHand") or char:FindFirstChild("Right Arm") or char:FindFirstChild("HumanoidRootPart")
	if not hand or not hand:IsA("BasePart") then
		return nil
	end
	local att = Instance.new("Attachment")
	att.Name = "LassoAttachment"
	att.Parent = hand
	return att
end

local function makeRope(att0: Attachment, att1: Attachment, parent: Instance): Beam
	local beam = Instance.new("Beam")
	beam.Name = "LassoRope"
	beam.Attachment0 = att0
	beam.Attachment1 = att1
	beam.Width0 = 0.35
	beam.Width1 = 0.35
	beam.Segments = 16
	beam.CurveSize0 = 2
	beam.CurveSize1 = -2
	beam.FaceCamera = true
	beam.LightEmission = 0.4
	beam.LightInfluence = 0.25
	beam.Brightness = 1.3
	beam.Transparency = NumberSequence.new(0)
	beam.Color = ROPE_COLORS
	beam.Parent = parent
	return beam
end

local function endTug(player: Player, success: boolean, reason: string?)
	local tug = tugs[player]
	if not tug then
		return
	end
	tugs[player] = nil
	tug.Beam:Destroy()
	tug.Att0:Destroy()
	tug.Att1:Destroy()
	local rec = tug.Rec
	if rec.TugBy == player then
		rec.TugBy = nil
	end
	if not success and wild[rec.Uid] and rec.State == "tug" then
		rec.State = "wander"
		rec.PauseUntil = os.clock() + 0.5
	end
	if player.Parent then
		ctx.Remotes.TugEnd:FireClient(player, success, reason or "")
	end
end

local function attachTo(player: Player, rec: Rec)
	local hrp = hrpOf(player)
	if not hrp then
		return false
	end
	if rec.Weld then
		rec.Weld:Destroy()
		rec.Weld = nil
	end
	rec.Hop = nil
	setFleeing(rec, false)
	setTiredFlag(rec, false)
	local h = rec.Root.Size.Y
	rec.Root.Anchored = true
	rec.Root.CFrame = hrp.CFrame * CFrame.new(0, 2.6 + h / 2, 0)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = hrp
	weld.Part1 = rec.Root
	weld.Parent = rec.Root
	rec.Root.Anchored = false
	rec.Weld = weld
	rec.State = "carried"
	rec.Carrier = player
	carrying[player] = rec
	player:SetAttribute("Carrying", Builder.DisplayName(rec.Def, rec.Mut))
	local hum = humanoidOf(player)
	if hum then
		hum.WalkSpeed = Config.CarrySpeed
	end
	return true
end

local function clearCarry(player: Player)
	local rec = carrying[player]
	carrying[player] = nil
	player:SetAttribute("Carrying", "")
	local hum = humanoidOf(player)
	if hum and hum.Health > 0 then
		hum.WalkSpeed = Config.WalkSpeed
	end
	if rec then
		rec.Carrier = nil
	end
	return rec
end

-- gain / decay for this player vs this creature, and whether a human can win it
local function tugParams(player: Player, profile: any, rec: Rec, isSteal: boolean): (number, number, boolean)
	local powerMult = Config.PowerMult(profile.Data.Power, player:GetAttribute("SuperLasso") == true)
	local gain, decay = Config.TugParams(powerMult, rec.Def.Rarity, isSteal)
	local yankDrain = 0
	if not isSteal and rec.Behavior == "heavy" then
		local hc = BEH.heavy
		gain *= hc.GainMult
		decay *= hc.DecayMult
		-- yanks cost YankAmount every ~mean(YankEvery) seconds: count them when judging doability
		local every = (hc.YankEvery[1] + hc.YankEvery[2]) / 2
		if every > 0 then
			yankDrain = hc.YankAmount / every
		end
	end
	return gain, decay, Config.TugDoable(gain, decay + yankDrain)
end

local function startTug(player: Player, rec: Rec, isSteal: boolean, range: number, gain: number, decay: number)
	local hrp = hrpOf(player)
	local att0 = handAttachment(player)
	if not att0 or not hrp then
		if att0 then
			att0:Destroy()
		end
		return
	end
	local att1 = Instance.new("Attachment")
	att1.Name = "LassoAttachment"
	att1.Parent = rec.Root
	local beam = makeRope(att0, att1, rec.Root)

	rec.TugBy = player
	if not isSteal then
		rec.State = "tug"
		rec.Hop = nil
		setFleeing(rec, false)
		-- struggle facing away from the thrower
		local away = Vector3.new(rec.Pos.X - hrp.Position.X, 0, rec.Pos.Z - hrp.Position.Z)
		if away.Magnitude > 0.05 then
			rec.TugYaw = yawOf(away.X, away.Z)
		else
			rec.TugYaw = rec.Yaw
		end
	end
	tugs[player] = {
		Rec = rec,
		Start = os.clock(),
		Gain = gain,
		Decay = decay,
		IsSteal = isSteal,
		Range = range,
		Beam = beam,
		Att0 = att0,
		Att1 = att1,
	}
	local behavior = isSteal and "normal" or rec.Behavior
	local info: { [string]: any } = {
		Uid = rec.Uid,
		Name = Builder.DisplayName(rec.Def, rec.Mut),
		Rarity = rec.Def.Rarity,
		Gain = gain,
		Decay = decay,
		Start = Config.Tug.StartProgress,
		Timeout = Config.Tug.Timeout,
		IsSteal = isSteal,
		Behavior = behavior,
	}
	if behavior == "heavy" then
		local hc = BEH.heavy
		info.YankEvery = { hc.YankEvery[1], hc.YankEvery[2] }
		info.YankAmount = hc.YankAmount
	end
	ctx.Remotes.TugStart:FireClient(player, info)
	if isSteal and rec.Carrier then
		ctx.Notify(rec.Carrier, player.DisplayName .. " is stealing your " .. rec.Def.Name .. "! RUN HOME!", "error")
	end
end

-- a carrier standing on their own ranch can't be robbed
local function isSafe(player: Player): boolean
	return ctx.Ranch.IsInOwnPlot(player)
end

----------------------------------------------------------------------
-- Dodge
----------------------------------------------------------------------
local function fireDodged(player: Player, rec: Rec)
	local remote = ctx.Remotes.Dodged
	if remote then
		remote:FireClient(player, rec.Uid)
	else
		ctx.Notify(player, "It dodged! Wait until it's tired 💦", "error")
	end
end

-- hop sideways (relative to the thrower) HopDistance studs, staying inside the zone
local function startDodge(player: Player, rec: Rec, hrp: BasePart)
	local dc = BEH.dodge
	rec.Dodges += 1
	local tire = rec.Dodges >= dc.DodgesUntilTired
	if tire then
		rec.Dodges = 0
	end

	local ax, az = rec.Pos.X - hrp.Position.X, rec.Pos.Z - hrp.Position.Z
	local am = math.sqrt(ax * ax + az * az)
	if am < 0.05 then
		-- thrower is right on top of it: use the creature's own facing
		ax, az = -SIN(rec.Yaw), -math.cos(rec.Yaw)
		am = 1
	end
	ax, az = ax / am, az / am
	local px, pz = -az, ax -- perpendicular to the throw line
	local dist = dc.HopDistance
	local side = math.random() < 0.5 and 1 or -1

	local function dest(s: number, k: number): Vector3
		local x, z = clampXZ(rec, rec.Pos.X + px * s * dist * k, rec.Pos.Z + pz * s * dist * k)
		return Vector3.new(x, rec.HalfY, z)
	end
	local to = dest(side, 1)
	local got = (to - rec.Pos).Magnitude
	if got < dist * 0.6 then
		local alt = dest(-side, 1)
		local altGot = (alt - rec.Pos).Magnitude
		if altGot > got then
			to = alt
			side = -side
		end
	end
	-- never hop into or through a NoWander disc: the other side, then half a hop (this side, then the other), then
	-- a hop on the spot (still a dodge)
	if nwCount > 0 and not walkClear(rec.Pos.X, rec.Pos.Z, to.X, to.Z, rec.Pad) then
		local found = false
		for _, opt in { { -side, 1 }, { side, 0.5 }, { -side, 0.5 } } do
			local cand = dest(opt[1], opt[2])
			if walkClear(rec.Pos.X, rec.Pos.Z, cand.X, cand.Z, rec.Pad) then
				to, side, found = cand, opt[1], true
				break
			end
		end
		if not found then
			to = rec.Pos
		end
	end

	local faceYaw = yawOf(-ax, -az) -- look at the thrower while hopping
	-- creature's right vector at faceYaw is (cos, 0, -sin); lean into the hop
	local rightDot = px * side * math.cos(faceYaw) - pz * side * SIN(faceYaw)
	rec.Hop = {
		From = rec.Pos,
		To = to,
		T0 = os.clock(),
		Dur = HOP_TIME,
		FaceYaw = faceYaw,
		RollSign = rightDot >= 0 and -1 or 1,
		Tire = tire,
	}
	rec.PauseUntil = 0
	fireDodged(player, rec)
end

----------------------------------------------------------------------
-- Remote handlers
----------------------------------------------------------------------
-- The throw was refused: say why (if there is something to say) and tell the thrower's client, so its
-- local lasso-loop projectile drops instead of landing on the brainrot.
local function refuse(player: Player, uid: string, text: string?)
	if text then
		ctx.Notify(player, text, "error")
	end
	local remote = ctx.Remotes.ThrowRejected
	if remote and player.Parent then
		remote:FireClient(player, uid)
	end
end

local function onThrow(player: Player, uid: any)
	if typeof(uid) ~= "string" then
		return
	end
	local now = os.clock()
	if now - (lastThrow[player] or 0) < THROW_COOLDOWN then
		return -- spam: dropped silently (the client's own cooldown is twice as long)
	end
	lastThrow[player] = now
	if tugs[player] then
		refuse(player, uid, nil) -- already pulling one (its TugStart is still on the way)
		return
	end
	local profile = ctx.Data.Get(player)
	if not profile then
		refuse(player, uid, nil)
		return
	end
	if not ctx.Ranch.GetPlot(player) then
		-- no ranch (a catch could never be brought home). Only a player queued for one (server full, Main sets
		-- WaitingForPlot) hears why; one who is still joining gets their plot in a moment
		refuse(
			player,
			uid,
			if player:GetAttribute("WaitingForPlot") == true
				then "No free ranch on this server yet, so you can't keep brainrots here. Join another server!"
				else nil
		)
		return
	end
	local rec = wild[uid]
	if not rec or rec.Carrier == player then
		refuse(player, uid, nil)
		return
	end
	if carrying[player] then
		refuse(player, uid, "Bring your brainrot home first!")
		return
	end
	local hrp = hrpOf(player)
	if not hrp then
		refuse(player, uid, nil)
		return
	end
	local range = Config.RangeStuds(profile.Data.Range)
	if (rec.Root.Position - hrp.Position).Magnitude > range + THROW_RANGE_SLACK then
		refuse(player, uid, "Too far! Get closer or upgrade Lasso Range.")
		return
	end

	if rec.State == "wander" then
		if profile.Data.Power < rec.Zone.Requirement then
			refuse(player, uid, "You need Lasso Power " .. rec.Zone.Requirement .. " here.")
			return
		end
		local gain, decay, doable = tugParams(player, profile, rec, false)
		if not doable then
			refuse(player, uid, "Too strong! Upgrade your Lasso Power.")
			return
		end
		if rec.Behavior == "dodge" and not rec.Tired then
			if rec.Hop then
				-- still in the air from the last dodge
				fireDodged(player, rec)
				return
			end
			if math.random() < BEH.dodge.Chance then
				startDodge(player, rec, hrp)
				return
			end
		end
		-- tired dodgers, flee, heavy and normal brainrots: the throw always lands
		startTug(player, rec, false, range, gain, decay)
	elseif rec.State == "carried" then
		if rec.TugBy then
			refuse(player, uid, "Someone is already stealing it!")
			return
		end
		if os.clock() < rec.StealCooldownUntil then
			refuse(player, uid, "It was just stolen, wait a moment!")
			return
		end
		if rec.Carrier and isSafe(rec.Carrier) then
			refuse(player, uid, "Too late, they're safe on their ranch!")
			return
		end
		-- steals are never dodged and always use the normal tug
		local gain, decay, doable = tugParams(player, profile, rec, true)
		if not doable then
			refuse(player, uid, "Too strong! Upgrade your Lasso Power.")
			return
		end
		startTug(player, rec, true, range, gain, decay)
	else
		refuse(player, uid, "Someone is already lassoing that one!")
	end
end

-- Personal luck boost: re-roll a Normal brainrot's mutation on catch and swap in the new model.
-- The new model is fully prepared before anything on rec changes, so an error leaves the old one intact.
local function luckUpgrade(player: Player, rec: Rec)
	if rec.Mut ~= "Normal" or (tonumber(player:GetAttribute("LuckUntil")) or 0) <= os.time() then
		return
	end
	local m = Config.RollMutation(Config.LuckBoostMult)
	if m == "Normal" then
		return
	end
	local newModel = tryBuild(rec.Def, m)
	if not newModel then
		return
	end
	local ok, err = pcall(function()
		Builder.AddTag(newModel, rec.Def, m, rec.Def.Income * Config.MutationMult(m), 1)
		applyAttributes(newModel, rec)
		newModel:PivotTo(rec.Root.CFrame)
	end)
	if not ok then
		warn("[Creatures] luck mutation failed: " .. tostring(err))
		newModel:Destroy()
		return
	end
	local root = newModel.PrimaryPart :: BasePart
	newModel.Parent = ctx.World.CreaturesFolder
	rec.Model:Destroy()
	rec.Mut = m
	rec.Model = newModel
	rec.Root = root
	rec.HalfY = root.Size.Y / 2
	rec.Weld = nil -- the old weld (if any) died with the old model
	ctx.Notify(player, "LUCKY! It turned " .. m .. "!", "rare")
end

local function onTugResult(player: Player, success: any)
	local tug = tugs[player]
	if not tug then
		return
	end
	local rec = tug.Rec
	if success ~= true then
		endTug(player, false, "It broke free!")
		return
	end
	-- anti-cheat: was it physically possible to finish this fast?
	-- (heavy yanks only make the real time longer, so this bound stays valid)
	local maxRate = tug.Gain * Config.Tug.MaxTapsPerSecond - tug.Decay
	local needed = 100 - Config.Tug.StartProgress
	local elapsed = os.clock() - tug.Start
	if maxRate <= 0 or elapsed < (needed / maxRate) * 0.85 then
		endTug(player, false, "It broke free!")
		return
	end
	if not wild[rec.Uid] then
		endTug(player, false, "It's gone!")
		return
	end

	if tug.IsSteal then
		local victim = rec.Carrier
		if victim then
			clearCarry(victim)
			ctx.Notify(victim, player.DisplayName .. " stole your " .. Builder.DisplayName(rec.Def, rec.Mut) .. "!", "error")
		end
		endTug(player, true)
		if attachTo(player, rec) then
			rec.StealCooldownUntil = os.clock() + Config.StealCooldown
			ctx.Notify(player, "You stole " .. Builder.DisplayName(rec.Def, rec.Mut) .. "! Run home!", "good")
		else
			removeRec(rec)
		end
	else
		endTug(player, true)
		-- leaves the zone population
		zoneCount[rec.Zone.Id] = math.max(0, (zoneCount[rec.Zone.Id] or 1) - 1)
		rec.Hop = nil
		setFleeing(rec, false)
		setTiredFlag(rec, false)
		-- personal luck boost can upgrade a normal brainrot on catch (never blocks the catch itself)
		local okLuck, luckErr = pcall(luckUpgrade, player, rec)
		if not okLuck then
			warn("[Creatures] luck upgrade error: " .. tostring(luckErr))
		end
		rec.State = "carried"
		if attachTo(player, rec) then
			ctx.Notify(player, "Caught " .. Builder.DisplayName(rec.Def, rec.Mut) .. "! Bring it to your ranch!", "good")
		else
			-- player died at the last moment; don't double-decrement in removeRec
			wild[rec.Uid] = nil
			rec.Model:Destroy()
		end
	end
end

-- Drops whatever this player carries (death, leaving, rebirth, release button).
function Creatures.DropCarried(player: Player)
	local rec = clearCarry(player)
	if rec then
		if rec.TugBy then
			endTug(rec.TugBy, false, "It ran away!")
		end
		wild[rec.Uid] = nil
		rec.Model:Destroy()
	end
end

function Creatures.CleanupPlayer(player: Player)
	if tugs[player] then
		endTug(player, false, "")
	end
	Creatures.DropCarried(player)
	fullWarned[player] = nil
	lastThrow[player] = nil
	depositRetryAt[player] = nil
end

function Creatures.IsCarrying(player: Player): boolean
	return carrying[player] ~= nil
end

----------------------------------------------------------------------
-- Loops
----------------------------------------------------------------------

-- 10 Hz: where are the living players? -> flee decisions + distance culling
local function scan(now: number)
	threatN = 0
	for _, p in Players:GetPlayers() do
		local hrp = hrpOf(p)
		if hrp then
			threatN += 1
			threatPos[threatN] = hrp.Position
		end
	end
	local fc = BEH.flee
	local radius2 = fc.Radius * fc.Radius
	local calm = fc.Radius * FLEE_CALM_MULT
	local calm2 = calm * calm
	local full2 = FULL_DIST * FULL_DIST
	local near2 = NEAR_DIST * NEAR_DIST
	for _, rec in wild do
		if rec.State == "carried" then
			continue
		end
		local px, pz = rec.Pos.X, rec.Pos.Z
		local best, bx, bz = math.huge, 0, 0
		for i = 1, threatN do
			local tp = threatPos[i]
			local dx, dz = px - tp.X, pz - tp.Z
			local d2 = dx * dx + dz * dz
			if d2 < best then
				best, bx, bz = d2, dx, dz
			end
		end
		rec.Tier = if best < full2 then 0 elseif best < near2 then 1 else 2
		if rec.Behavior == "flee" and rec.State == "wander" and not rec.Tired then
			if best < (rec.Fleeing and calm2 or radius2) then
				-- run directly away from the closest player
				local m = math.sqrt(best)
				if m > 0.05 then
					rec.FleeX, rec.FleeZ = bx / m, bz / m
				else
					rec.FleeX, rec.FleeZ = -SIN(rec.Yaw), -math.cos(rec.Yaw)
				end
				if not rec.Fleeing then
					setFleeing(rec, true)
					rec.PauseUntil = 0
				end
			elseif rec.Fleeing then
				-- got away: calm down and wander somewhere new
				setFleeing(rec, false)
				rec.PauseUntil = now + 0.8
				rec.Target = randomPointIn(rec.Zone, rec.Pad, rec.Pos)
			end
		end
	end
end

-- direction (dx, dz) with the components that push out of the zone removed (slide along edges) and the inward
-- component along the normal of every disc the next `step` would enter (slide round it), repeated until neither
-- changes it; (0, 0) = cornered (nothing left, or still pushed around after 4 passes: wedged between discs / edge)
local function slide(rec: Rec, dx: number, dz: number, step: number): (number, number)
	local x, z = rec.Pos.X, rec.Pos.Z
	local cell = nwCount > 0 and nwGrid[nwKey(x, z)]
	local left = 1 -- how much of the step survives all the removals so far
	for _ = 1, 4 do
		if (dx < 0 and x <= rec.BX0 + 0.01) or (dx > 0 and x >= rec.BX1 - 0.01) then
			dx = 0
		end
		if (dz < 0 and z <= rec.BZ0 + 0.01) or (dz > 0 and z >= rec.BZ1 - 0.01) then
			dz = 0
		end
		local m = math.sqrt(dx * dx + dz * dz)
		left *= m
		if left < 0.05 then
			return 0, 0 -- cornered
		end
		dx, dz = dx / m, dz / m
		if not cell then
			return dx, dz
		end
		local slid = false
		for i = 1, #cell, 3 do
			local cx, cz, rr = cell[i], cell[i + 1], cell[i + 2] + rec.Pad
			local ax, az = x + dx * step - cx, z + dz * step - cz
			if ax * ax + az * az < rr * rr then
				-- the next point enters (or goes deeper into) this disc: drop the step's inward part along its normal
				local ox, oz = x - cx, z - cz
				local om = math.sqrt(ox * ox + oz * oz)
				if om > 1e-6 then
					ox, oz = ox / om, oz / om
					local dot = dx * ox + dz * oz
					if dot < -1e-6 then -- (a tangent's rounding noise is not a push)
						dx -= dot * ox
						dz -= dot * oz
						slid = true
					end
				end
			end
		end
		if not slid then
			return dx, dz
		end
	end
	return 0, 0 -- cornered in a wedge
end

-- One Heartbeat loop moves and animates every wild brainrot (Root.CFrame only;
-- every other part is welded to Root).
local function wanderStep(rawDt: number)
	local dt = math.min(rawDt, 0.1)
	local now = os.clock()
	scanAcc += dt
	if scanAcc >= SCAN_INTERVAL then
		scanAcc = 0
		scan(now)
	end

	for _, rec in wild do
		local state = rec.State
		if state == "carried" then
			continue
		end
		if rec.Tired and now >= rec.TiredUntil then
			endTired(rec, now)
		end

		local t = now + rec.Phase
		local hopY, pitch, roll, shake = 0, 0, 0, 0
		local lean, yawOffTarget = 0, 0
		if nwCount > 0 and (state == "tug" or rec.Hop or rec.Tired or rec.Fleeing) then
			rec.NwSince, rec.NwGhost = now, false -- the watchdog only times plain wandering
		end

		if state == "tug" then
			-- struggle against the rope, leaning away from the thrower
			local heavy = rec.Behavior == "heavy"
			local sp = heavy and 14 or 25
			rec.Yaw = turn(rec.Yaw, rec.TugYaw, dt * 10)
			shake = SIN(now * sp) * (heavy and 0.18 or 0.25)
			roll = SIN(now * sp * 0.7) * (heavy and 0.14 or 0.1)
			pitch = SIN(now * 13) * RAD(4)
			hopY = ABS(SIN(now * 11)) * 0.15
			lean = -RAD(14)
		elseif rec.Hop then
			local hop = rec.Hop :: Hop
			local a = (now - hop.T0) / hop.Dur
			if a >= 1 then
				rec.Pos = hop.To
				rec.Hop = nil
				rec.PauseUntil = now + 0.5
				if hop.Tire then
					becomeTired(rec, BEH.dodge.TiredTime, now)
				end
			else
				local e = 1 - (1 - a) * (1 - a) -- ease out
				rec.Pos = hop.From:Lerp(hop.To, e)
				local arc = SIN(a * math.pi)
				hopY = arc * HOP_HEIGHT
				roll = hop.RollSign * arc * RAD(28)
				rec.Yaw = turn(rec.Yaw, hop.FaceYaw, dt * 20)
			end
		elseif rec.Tired then
			-- panting: quick shallow breaths, droopy lean, woozy side wobble
			local pant = SIN(t * 10)
			hopY = ABS(pant) * 0.1
			pitch = pant * RAD(2.5)
			roll = SIN(t * 2.4) * RAD(6)
			lean = -RAD(10)
		elseif rec.Fleeing then
			local step = rec.FleeSpeed * dt
			local dx, dz = slide(rec, rec.FleeX, rec.FleeZ, step)
			if dx ~= 0 or dz ~= 0 then
				local nx, nz = clampXZ(rec, rec.Pos.X + dx * step, rec.Pos.Z + dz * step)
				-- (a wedge between discs / an edge can still block the slid step: then it stays put this frame)
				if nwCount == 0 or not moveBlocked(rec.Pos.X, rec.Pos.Z, nx, nz, rec.Pad) then
					rec.Pos = Vector3.new(nx, rec.HalfY, nz)
					rec.Yaw = turn(rec.Yaw, yawOf(dx, dz), dt * 14)
				end
			end
			local s = SIN(t * rec.FleeFreq)
			hopY = ABS(s) * 0.85
			roll = s * RAD(8)
			lean = -RAD(14)
			rec.RunLeft -= dt
			if rec.RunLeft <= 0 then
				rec.RunLeft = 0
				becomeTired(rec, BEH.flee.TiredTime, now)
			end
		else
			local walking = false
			if nwCount > 0 then
				if rec.NwGhost then
					rec.NwSince = now -- (walking straight out, through discs: never boxed in)
				elseif now >= rec.NwCheckAt then
					rec.NwCheckAt = now + NW_WATCH_EVERY
					if roomy(rec.Zone, rec.Pos.X, rec.Pos.Z, rec.Pad) then
						rec.NwSince = now
					elseif now - rec.NwSince > NW_WATCH_TIME then
						nwUnstick(rec, now) -- boxed in
					end
				end
			end
			if now >= rec.PauseUntil then
				local fx, fz = rec.Target.X - rec.Pos.X, rec.Target.Z - rec.Pos.Z
				local dist = math.sqrt(fx * fx + fz * fz)
				if dist < 1 then
					rec.NwGhost = false
					rec.Target = randomPointIn(rec.Zone, rec.Pad, rec.Pos)
					rec.PauseUntil = now + 0.3 + math.random() * 2.5
				else
					local ux, uz = fx / dist, fz / dist
					local stepLen = math.min(dist, rec.WalkSpeed * dt)
					local nx, nz = rec.Pos.X + ux * stepLen, rec.Pos.Z + uz * stepLen
					if nwCount > 0 and not rec.NwGhost and moveBlocked(rec.Pos.X, rec.Pos.Z, nx, nz, rec.Pad, rec.NwStuck >= NW_LOOSE_AFTER) then
						-- decor ahead: stop (never pushed through or out), pick another target and turn away
						rec.NwStuck += 1
						rec.Target = randomPointIn(rec.Zone, rec.Pad, rec.Pos)
						rec.PauseUntil = now + 0.3
					else
						if rec.NwStuck > 0 and not blocked(nx, nz, rec.Pad) then
							rec.NwStuck = 0 -- (stays loose until it is out of every disc)
						end
						walking = true
						rec.Pos = Vector3.new(nx, rec.HalfY, nz)
						rec.Yaw = turn(rec.Yaw, yawOf(ux, uz), dt * 8)
						-- waddle: hop every step, roll from foot to foot
						local s = SIN(t * rec.StepFreq)
						hopY = ABS(s) * rec.HopH
						roll = s * rec.RollAmp
						lean = -RAD(4)
					end
				end
			end
			if not walking then
				-- idle: slow breathing bob and a curious look around
				hopY = (0.5 + 0.5 * SIN(t * 2.4)) * 0.12
				roll = SIN(t * 1.2) * RAD(2.5)
				yawOffTarget = SIN(t * 0.7) * 0.35
			end
		end

		-- calm flee creatures slowly get their stamina back
		if rec.Behavior == "flee" and not rec.Fleeing and not rec.Tired then
			local full = BEH.flee.RunTime
			if rec.RunLeft < full then
				rec.RunLeft = math.min(full, rec.RunLeft + dt * full / FLEE_REGEN_TIME)
			end
		end

		-- smooth the slow pose parts so state changes never snap
		local k = math.min(1, dt * 6)
		rec.Lean += (lean - rec.Lean) * k
		rec.YawOff += (yawOffTarget - rec.YawOff) * k

		-- a struggling (tugged) brainrot animates every frame for its thrower; everything else is capped.
		-- Each creature writes once per interval of its own clock (now + WritePhase): the random phase is fixed,
		-- so the writes of different creatures stay on different frames in every tier and across tier changes
		-- (an accumulator reset on a tier change would line them all up on the same frame).
		local write = state == "tug"
		if not write then
			local tier = rec.Tier
			local interval = if tier == 0 then FULL_INTERVAL elseif tier == 1 then MID_INTERVAL else FAR_INTERVAL
			local slot = math.floor((now + rec.WritePhase) / interval) * 3 + tier
			if slot ~= rec.WriteSlot then
				rec.WriteSlot = slot
				write = true
			end
		end
		if write then
			-- pivot around the feet: yaw, then lean/pitch, then roll
			local rot = CFrame.fromOrientation(rec.Lean + pitch, rec.Yaw + rec.YawOff + shake, roll)
			rec.Root.CFrame = rot + (Vector3.new(rec.Pos.X, hopY, rec.Pos.Z) + rot.UpVector * rec.HalfY)
		end
	end
end

-- Ranch.Deposit inserts the entry first and rebuilds the ranch after. If it errors part-way we must not
-- keep the brainrot "carried", or the next tick would deposit it a second time.
local function safeDeposit(player: Player, rec: Rec): boolean?
	local profile = ctx.Data.Get(player)
	local ranch = profile and profile.Data and profile.Data.Ranch
	local before = type(ranch) == "table" and #ranch or 0
	local ok, result = pcall(ctx.Ranch.Deposit, player, rec.Def.Id, rec.Mut)
	if ok then
		return result == true
	end
	warn("[Creatures] deposit error: " .. tostring(result))
	if type(ranch) == "table" and #ranch > before then
		return true -- the entry made it into the save data; only the rebuild failed
	end
	return nil -- nothing changed: retry a bit later
end

local function finishDeposit(player: Player, rec: Rec)
	-- bookkeeping first, so a failing notification can never cause a double deposit
	if rec.TugBy then
		endTug(rec.TugBy, false, "They made it home!")
	end
	clearCarry(player)
	wild[rec.Uid] = nil
	rec.Model:Destroy()
	local ok, err = pcall(function()
		local name = Builder.DisplayName(rec.Def, rec.Mut)
		local income = rec.Def.Income * Config.MutationMult(rec.Mut) * ctx.IncomeMult(player)
		ctx.Notify(player, name .. " joined your ranch! +" .. Util.Money(income) .. "/s", "good")
		ctx.Remotes.Caught:FireClient(player, rec.Def.Id, rec.Mut)
		ctx.Sync(player)
	end)
	if not ok then
		warn("[Creatures] deposit feedback error: " .. tostring(err))
	end
end

local function checkLoop()
	local now = os.clock()
	-- tug timeouts / rope snapping
	for player, tug in tugs do
		local hrp = hrpOf(player)
		local rec = tug.Rec
		local tooLong = now - tug.Start > Config.Tug.Timeout + 2
		local gone = wild[rec.Uid] == nil
		local far = hrp == nil or (rec.Root.Position - hrp.Position).Magnitude > tug.Range * Config.Tug.BreakDistanceMult
		if gone then
			endTug(player, false, "It's gone!")
		elseif tooLong then
			endTug(player, false, "Too slow, it broke free!")
		elseif far or tug.Att0.Parent == nil then
			-- (Att0 loses its parent when the thrower's character is replaced)
			endTug(player, false, "The rope snapped! Too far.")
		elseif tug.IsSteal and rec.Carrier and isSafe(rec.Carrier) then
			endTug(player, false, "They made it home!")
		end
	end
	-- carriers whose character died or was replaced without a Died event (LoadCharacter, falling apart):
	-- the weld no longer holds the brainrot to their current HumanoidRootPart
	for player, rec in carrying do
		local hrp = hrpOf(player)
		local weld = rec.Weld
		if not hrp or not weld or weld.Part0 ~= hrp or rec.Root.Parent == nil then
			Creatures.DropCarried(player)
		end
	end
	-- deposits
	for player, rec in carrying do
		if now < (depositRetryAt[player] or 0) or not ctx.Ranch.IsInOwnPlot(player) then
			continue
		end
		local deposited = safeDeposit(player, rec)
		if deposited == true then
			depositRetryAt[player] = nil
			finishDeposit(player, rec)
		elseif deposited == nil then
			depositRetryAt[player] = now + DEPOSIT_RETRY
		else
			local last = fullWarned[player] or 0
			if now - last > 4 then
				fullWarned[player] = now
				ctx.Notify(player, "Ranch full! Sell a brainrot (hold F) or buy more slots.", "error")
			end
		end
	end
end

local function spawnLoop()
	while true do
		for _, zone in ctx.World.Zones do
			if (zoneCount[zone.Id] or 0) < zone.MaxCreatures then
				local ok, err = pcall(spawnOne, zone)
				if not ok then
					warn("[Creatures] spawn error in zone " .. tostring(zone.Id) .. ": " .. tostring(err))
				end
			end
		end
		task.wait(1.5)
	end
end

function Creatures.Init(context: any)
	ctx = context
	ctx.Remotes.ThrowLasso.OnServerEvent:Connect(onThrow)
	ctx.Remotes.TugResult.OnServerEvent:Connect(onTugResult)
	ctx.Remotes.Release.OnServerEvent:Connect(function(player: Player)
		if carrying[player] then
			Creatures.DropCarried(player)
			ctx.Notify(player, "You let it go.", "info")
		end
	end)

	-- fill zones quickly at start (zones come from the world, so new zones work automatically)
	for _, zone in ctx.World.Zones do
		for _ = 1, math.floor(zone.MaxCreatures * 0.7) do
			local ok, err = pcall(spawnOne, zone)
			if not ok then
				warn("[Creatures] initial spawn error in zone " .. tostring(zone.Id) .. ": " .. tostring(err))
			end
		end
	end

	RunService.Heartbeat:Connect(wanderStep)
	task.spawn(function()
		while true do
			task.wait(0.2)
			local ok, err = pcall(checkLoop)
			if not ok then
				warn("[Creatures] check loop error: " .. tostring(err))
			end
		end
	end)
	task.spawn(spawnLoop)

	Players.PlayerRemoving:Connect(function(player)
		Creatures.CleanupPlayer(player)
	end)
	-- a character can be replaced without dying (LoadCharacter): drop the carry and end the tug with it
	local function watchCharacter(player: Player)
		player.CharacterRemoving:Connect(function()
			Creatures.CleanupPlayer(player)
		end)
	end
	Players.PlayerAdded:Connect(watchCharacter)
	for _, p in Players:GetPlayers() do
		watchCharacter(p)
	end
end

return Creatures
