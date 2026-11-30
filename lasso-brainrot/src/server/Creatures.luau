-- Wild brainrots: spawning, wandering, lasso tug-of-war, carrying home and stealing.
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local Creatures = {}
local ctx: any

type Rec = {
	Uid: string,
	Def: any,
	Mut: string,
	Model: Model,
	Root: BasePart,
	Zone: any,
	State: string, -- "wander" | "tug" | "carried"
	Pos: Vector3,
	Target: Vector3,
	PauseUntil: number,
	TugBy: Player?,
	Carrier: Player?,
	Weld: WeldConstraint?,
	StealCooldownUntil: number,
	BaseCF: CFrame?,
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

local function hrpOf(player: Player): BasePart?
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if hrp and hum and hum.Health > 0 then
		return hrp :: BasePart
	end
	return nil
end

local function humanoidOf(player: Player): Humanoid?
	local char = player.Character
	return char and char:FindFirstChildOfClass("Humanoid")
end

local function randomPointIn(zone: any): Vector3
	local w = Config.MapHalfWidth - 10
	return Vector3.new(math.random() * 2 * w - w, 0, zone.ZMin + 12 + math.random() * (zone.ZMax - zone.ZMin - 24))
end

local function groundY(rec: Rec): number
	return rec.Root.Size.Y / 2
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
		if def.Zone == zone.Id and def.Rarity == chosen then
			table.insert(options, def)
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
	local model = Builder.Build(def, mut)
	local root = model.PrimaryPart :: BasePart
	local uid = HttpService:GenerateGUID(false)
	model:SetAttribute("Uid", uid)
	model:SetAttribute("Zone", zone.Id)
	Builder.AddTag(model, def, mut, def.Income * Config.MutationMult(mut))

	local pos = randomPointIn(zone)
	pos = Vector3.new(pos.X, root.Size.Y / 2, pos.Z)
	model:PivotTo(CFrame.new(pos))
	model.Parent = ctx.World.CreaturesFolder

	local rec: Rec = {
		Uid = uid,
		Def = def,
		Mut = mut,
		Model = model,
		Root = root,
		Zone = zone,
		State = "wander",
		Pos = pos,
		Target = randomPointIn(zone),
		PauseUntil = 0,
		TugBy = nil,
		Carrier = nil,
		Weld = nil,
		StealCooldownUntil = 0,
		BaseCF = nil,
	}
	wild[uid] = rec
	zoneCount[zone.Id] = (zoneCount[zone.Id] or 0) + 1

	local order = Config.Rarities[def.Rarity].Order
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
	if not hand then
		return nil
	end
	local att = Instance.new("Attachment")
	att.Name = "LassoAttachment"
	att.Parent = hand
	return att
end

local function makeRope(att0: Attachment, att1: Attachment, parent: Instance): Beam
	local beam = Instance.new("Beam")
	beam.Attachment0 = att0
	beam.Attachment1 = att1
	beam.Width0 = 0.3
	beam.Width1 = 0.3
	beam.Segments = 12
	beam.CurveSize0 = 2
	beam.CurveSize1 = -2
	beam.FaceCamera = true
	beam.LightInfluence = 0.5
	beam.Color = ColorSequence.new(Color3.fromRGB(205, 160, 90))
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
	ctx.Remotes.TugEnd:FireClient(player, success, reason or "")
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

local function startTug(player: Player, rec: Rec, isSteal: boolean, range: number)
	local profile = ctx.Data.Get(player)
	local powerMult = Config.PowerMult(profile.Data.Power, player:GetAttribute("SuperLasso") == true)
	local gain, decay = Config.TugParams(powerMult, rec.Def.Rarity, isSteal)
	if not Config.TugDoable(gain, decay) then
		ctx.Notify(player, "Too strong! Upgrade your Lasso Power.", "error")
		return
	end
	local att0 = handAttachment(player)
	if not att0 then
		return
	end
	local att1 = Instance.new("Attachment")
	att1.Parent = rec.Root
	local beam = makeRope(att0, att1, rec.Root)

	rec.TugBy = player
	if not isSteal then
		rec.State = "tug"
		rec.BaseCF = rec.Root.CFrame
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
	ctx.Remotes.TugStart:FireClient(player, {
		Uid = rec.Uid,
		Name = Builder.DisplayName(rec.Def, rec.Mut),
		Rarity = rec.Def.Rarity,
		Gain = gain,
		Decay = decay,
		Start = Config.Tug.StartProgress,
		Timeout = Config.Tug.Timeout,
		IsSteal = isSteal,
	})
	if isSteal and rec.Carrier then
		ctx.Notify(rec.Carrier, player.DisplayName .. " is stealing your " .. rec.Def.Name .. "! RUN HOME!", "error")
	end
end

-- a carrier standing on their own ranch can't be robbed
local function isSafe(player: Player): boolean
	return ctx.Ranch.IsInOwnPlot(player)
end

local function onThrow(player: Player, uid: any)
	if typeof(uid) ~= "string" then
		return
	end
	if tugs[player] then
		return
	end
	local profile = ctx.Data.Get(player)
	if not profile then
		return
	end
	local rec = wild[uid]
	if not rec then
		return
	end
	if rec.Carrier == player then
		return
	end
	if carrying[player] then
		ctx.Notify(player, "Bring your brainrot home first!", "error")
		return
	end
	local hrp = hrpOf(player)
	if not hrp then
		return
	end
	local range = Config.RangeStuds(profile.Data.Range)
	if (rec.Root.Position - hrp.Position).Magnitude > range + 4 then
		ctx.Notify(player, "Too far! Get closer or upgrade Lasso Range.", "error")
		return
	end

	if rec.State == "wander" then
		if profile.Data.Power < rec.Zone.Requirement then
			ctx.Notify(player, "You need Lasso Power " .. rec.Zone.Requirement .. " here.", "error")
			return
		end
		startTug(player, rec, false, range)
	elseif rec.State == "carried" then
		if rec.TugBy then
			ctx.Notify(player, "Someone is already stealing it!", "error")
			return
		end
		if os.clock() < rec.StealCooldownUntil then
			ctx.Notify(player, "It was just stolen, wait a moment!", "error")
			return
		end
		if rec.Carrier and isSafe(rec.Carrier) then
			return
		end
		startTug(player, rec, true, range)
	else
		ctx.Notify(player, "Someone is already lassoing that one!", "error")
	end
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
		-- personal luck boost can upgrade a normal brainrot on catch
		if rec.Mut == "Normal" and (player:GetAttribute("LuckUntil") or 0) > os.time() then
			local m = Config.RollMutation(Config.LuckBoostMult)
			if m ~= "Normal" then
				rec.Mut = m
				ctx.Notify(player, "LUCKY! It turned " .. m .. "!", "rare")
				local newModel = Builder.Build(rec.Def, m)
				newModel:SetAttribute("Uid", rec.Uid)
				Builder.AddTag(newModel, rec.Def, m, rec.Def.Income * Config.MutationMult(m))
				local root = newModel.PrimaryPart :: BasePart
				newModel:PivotTo(rec.Root.CFrame)
				newModel.Parent = ctx.World.CreaturesFolder
				rec.Model:Destroy()
				rec.Model = newModel
				rec.Root = root
			end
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
end

function Creatures.IsCarrying(player: Player): boolean
	return carrying[player] ~= nil
end

----------------------------------------------------------------------
-- Loops
----------------------------------------------------------------------
local function wanderStep(dt: number)
	local now = os.clock()
	for _, rec in wild do
		if rec.State == "wander" then
			local flat = Vector3.new(rec.Target.X - rec.Pos.X, 0, rec.Target.Z - rec.Pos.Z)
			local dist = flat.Magnitude
			local y = groundY(rec)
			if now < rec.PauseUntil then
				-- idle: little bounce
				rec.Root.CFrame = CFrame.new(rec.Pos.X, y + math.abs(math.sin(now * 4)) * 0.3, rec.Pos.Z) * rec.Root.CFrame.Rotation
			elseif dist < 1 then
				rec.Target = randomPointIn(rec.Zone)
				rec.PauseUntil = now + math.random() * 2.5
			else
				local speed = Config.Rarities[rec.Def.Rarity].Speed
				local step = flat.Unit * math.min(dist, speed * dt)
				rec.Pos = Vector3.new(rec.Pos.X + step.X, y, rec.Pos.Z + step.Z)
				local hop = math.abs(math.sin(now * speed * 0.9)) * 0.6
				local pos = Vector3.new(rec.Pos.X, y + hop, rec.Pos.Z)
				rec.Root.CFrame = CFrame.lookAt(pos, pos + flat.Unit)
			end
		elseif rec.State == "tug" and rec.BaseCF then
			-- struggle animation
			rec.Root.CFrame = rec.BaseCF * CFrame.Angles(0, math.sin(now * 25) * 0.25, math.sin(now * 17) * 0.1)
		end
	end
end

local function checkLoop()
	-- tug timeouts / rope snapping
	for player, tug in tugs do
		local hrp = hrpOf(player)
		local rec = tug.Rec
		local tooLong = os.clock() - tug.Start > Config.Tug.Timeout + 2
		local gone = wild[rec.Uid] == nil
		local far = hrp == nil or (rec.Root.Position - hrp.Position).Magnitude > tug.Range * Config.Tug.BreakDistanceMult
		if gone then
			endTug(player, false, "It's gone!")
		elseif tooLong then
			endTug(player, false, "Too slow, it broke free!")
		elseif far then
			endTug(player, false, "The rope snapped! Too far.")
		elseif tug.IsSteal and rec.Carrier and isSafe(rec.Carrier) then
			endTug(player, false, "They made it home!")
		end
	end
	-- deposits
	for player, rec in carrying do
		if ctx.Ranch.IsInOwnPlot(player) then
			if ctx.Ranch.Deposit(player, rec.Def.Id, rec.Mut) then
				local name = Builder.DisplayName(rec.Def, rec.Mut)
				local income = rec.Def.Income * Config.MutationMult(rec.Mut) * ctx.IncomeMult(player)
				if rec.TugBy then
					endTug(rec.TugBy, false, "They made it home!")
				end
				clearCarry(player)
				wild[rec.Uid] = nil
				rec.Model:Destroy()
				ctx.Notify(player, name .. " joined your ranch! +" .. Util.Money(income) .. "/s", "good")
				ctx.Remotes.Caught:FireClient(player, rec.Def.Id, rec.Mut)
				ctx.Sync(player)
			else
				local last = fullWarned[player] or 0
				if os.clock() - last > 4 then
					fullWarned[player] = os.clock()
					ctx.Notify(player, "Ranch full! Sell a brainrot (hold F) or buy more slots.", "error")
				end
			end
		end
	end
end

local function spawnLoop()
	while true do
		for _, zone in ctx.World.Zones do
			if (zoneCount[zone.Id] or 0) < zone.MaxCreatures then
				spawnOne(zone)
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

	-- fill zones quickly at start
	for _, zone in ctx.World.Zones do
		for _ = 1, math.floor(zone.MaxCreatures * 0.7) do
			spawnOne(zone)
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
end

return Creatures
