-- Player ranches: plot ownership, brainrots on pads, income, selling, evolution.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local Ranch = {}
local ctx: any

local plotOf: { [Player]: any } = {}

-- Evolve prompts that are still waiting for their ReadyAt (checked every few seconds).
type Waiting = { Prompt: ProximityPrompt, Model: Model, ReadyAt: number, Name: string }
local waiting: { [Player]: { Waiting } } = {}

local EVOLVE_CHECK_EVERY = 2

local function setSign(plot: any, text: string)
	local sign = plot.Sign
	if not sign then
		return
	end
	for _, sg in sign:GetChildren() do
		if sg:IsA("SurfaceGui") then
			local label = sg:FindFirstChild("Label")
			if label and label:IsA("TextLabel") then
				label.Text = text
			end
		end
	end
end

-- unlocked slots glow mint green, locked ones are plain grey
function Ranch.StylePad(pad: BasePart, unlocked: boolean)
	if unlocked then
		pad.Color = Color3.fromRGB(110, 255, 170)
		pad.Material = Enum.Material.Neon
		pad.Transparency = 0.25
	else
		pad.Color = Color3.fromRGB(150, 150, 158)
		pad.Material = Enum.Material.SmoothPlastic
		pad.Transparency = 0
	end
end

-- Seconds a brainrot needs on the ranch before it can evolve.
function Ranch.GrowTime(def: any): number
	local t = def and Config.Evolution.TimeByRarity[def.Rarity]
	return t or 600
end

local function stageOf(entry: any): number
	return entry.Stage == 2 and 2 or 1
end

-- Cheap periodic check: turns on "Evolve!" prompts once their brainrot is grown.
local function evolveCheckLoop()
	while true do
		task.wait(EVOLVE_CHECK_EVERY)
		local now = os.time()
		for player, list in waiting do
			for i = #list, 1, -1 do
				local w = list[i]
				if not w.Prompt.Parent then
					table.remove(list, i) -- model was rebuilt/destroyed
				elseif now >= w.ReadyAt then
					w.Prompt.Enabled = true
					w.Model:SetAttribute("Ready", true)
					local root = w.Model.PrimaryPart
					if root then
						root:SetAttribute("Ready", true)
					end
					table.remove(list, i)
					if player.Parent then
						ctx.Notify(player, "✨ " .. w.Name .. " is ready to evolve! Hold R next to it.", "rare")
					end
				end
			end
			if #list == 0 then
				waiting[player] = nil
			end
		end
	end
end

function Ranch.Init(context: any)
	ctx = context
	task.spawn(evolveCheckLoop)
end

function Ranch.GetPlot(player: Player)
	return plotOf[player]
end

function Ranch.AssignPlot(player: Player)
	for _, plot in ctx.World.Plots do
		if plot.Owner == nil then
			plot.Owner = player
			plotOf[player] = plot
			setSign(plot, player.DisplayName .. "'s Ranch")
			player:SetAttribute("PlotIndex", plot.Index)
			return plot
		end
	end
	return nil
end

function Ranch.ReleasePlot(player: Player)
	waiting[player] = nil
	local plot = plotOf[player]
	if not plot then
		return
	end
	plot.CreatureFolder:ClearAllChildren()
	for _, pad in plot.Pads do
		Ranch.StylePad(pad, false)
	end
	setSign(plot, "Empty Ranch")
	plot.Owner = nil
	plotOf[player] = nil
end

-- Income per second of one ranch entry for this player (with all multipliers).
function Ranch.EntryIncome(player: Player, entry: any): number
	local def = Config.CreatureById[entry.Id]
	if not def then
		return 0
	end
	local mega = stageOf(entry) == 2 and Config.Evolution.MegaIncomeMult or 1
	return def.Income * Config.MutationMult(entry.Mut) * mega * ctx.IncomeMult(player)
end

function Ranch.Income(player: Player): number
	local profile = ctx.Data.Get(player)
	if not profile then
		return 0
	end
	local mult = ctx.IncomeMult(player)
	local total = 0
	for _, entry in profile.Data.Ranch do
		local def = Config.CreatureById[entry.Id]
		if def then
			local mega = stageOf(entry) == 2 and Config.Evolution.MegaIncomeMult or 1
			total += def.Income * Config.MutationMult(entry.Mut) * mega * mult
		end
	end
	return total
end

function Ranch.SellPrice(entry: any): number
	local def = Config.CreatureById[entry.Id]
	if not def then
		return 0
	end
	local mega = stageOf(entry) == 2 and Config.Evolution.MegaSellMult or 1
	return math.floor(def.Income * Config.MutationMult(entry.Mut) * Config.SellMultiplier * mega)
end

function Ranch.IsInOwnPlot(player: Player): boolean
	local plot = plotOf[player]
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not plot or not hrp then
		return false
	end
	local d = hrp.Position - plot.Center
	local half = plot.Size / 2
	return math.abs(d.X) <= half and math.abs(d.Z) <= half and d.Y < 20
end

-- expected: the entry table the prompt was built for (guards against stale prompts)
function Ranch.Sell(player: Player, slot: number, expected: any?)
	local profile = ctx.Data.Get(player)
	if not profile then
		return
	end
	local entry = profile.Data.Ranch[slot]
	if not entry or (expected ~= nil and entry ~= expected) then
		return
	end
	local price = Ranch.SellPrice(entry)
	table.remove(profile.Data.Ranch, slot)
	ctx.AddCash(player, price)
	local def = Config.CreatureById[entry.Id]
	local name = def and Builder.DisplayName(def, entry.Mut, stageOf(entry)) or tostring(entry.Id)
	ctx.Notify(player, "Sold " .. name .. " for " .. Util.Money(price), "money")
	Ranch.Rebuild(player)
	ctx.Sync(player)
end

-- Checks everything needed to evolve; returns the entry + def, or nil + reason.
function Ranch.CanEvolve(player: Player, slot: any): (any, any, string?)
	if typeof(slot) ~= "number" or slot ~= slot or slot % 1 ~= 0 then
		return nil, nil, "bad slot"
	end
	local profile = ctx.Data.Get(player)
	if not profile or not plotOf[player] then
		return nil, nil, "no ranch"
	end
	local entry = profile.Data.Ranch[slot]
	if type(entry) ~= "table" then
		return nil, nil, "empty slot"
	end
	local def = Config.CreatureById[entry.Id]
	if not def then
		return nil, nil, "unknown brainrot"
	end
	if stageOf(entry) ~= 1 then
		return nil, nil, "It is already Mega!"
	end
	local readyAt = tonumber(entry.ReadyAt) or 0
	if os.time() < readyAt then
		return nil, nil, "Not grown yet! " .. Util.Time(readyAt - os.time()) .. " left."
	end
	return entry, def, nil
end

-- Evolves the brainrot in that slot into its Mega form. Returns true on success.
function Ranch.Evolve(player: Player, slot: any, expected: any?): boolean
	local entry, def, reason = Ranch.CanEvolve(player, slot)
	if not entry then
		-- only explain "real" problems, ignore junk requests
		if reason and (reason:find("Mega") or reason:find("grown")) then
			ctx.Notify(player, reason, "error")
		end
		return false
	end
	if expected ~= nil and entry ~= expected then
		return false
	end
	local profile = ctx.Data.Get(player)
	local plot = plotOf[player]
	if not profile or not plot then
		return false
	end
	entry.Stage = 2
	profile.Data.MegaIndex[entry.Id] = true
	Ranch.Rebuild(player)
	ctx.Remotes.Evolved:FireAllClients(plot.Index, slot, entry.Id, entry.Mut, player.UserId)
	local name = Builder.DisplayName(def, entry.Mut, 2)
	ctx.Notify(
		player,
		"MEGA EVOLUTION! " .. name .. " now earns " .. Util.Money(Ranch.EntryIncome(player, entry)) .. "/s!",
		"rare"
	)
	if Config.Rarities[def.Rarity] and Config.Rarities[def.Rarity].Order >= 5 then
		ctx.NotifyAll(player.DisplayName .. " evolved a " .. name .. "!", "rare")
	end
	ctx.Sync(player)
	return true
end

local function setRanchAttributes(inst: Instance, slot: number, ownerId: number, entry: any, growTotal: number, income: number)
	inst:SetAttribute("Slot", slot)
	inst:SetAttribute("OwnerId", ownerId)
	inst:SetAttribute("Stage", stageOf(entry))
	inst:SetAttribute("ReadyAt", tonumber(entry.ReadyAt) or 0)
	inst:SetAttribute("GrowTotal", growTotal)
	inst:SetAttribute("Income", income)
end

-- Redraws all brainrots and pads on the player's plot.
function Ranch.Rebuild(player: Player)
	local plot = plotOf[player]
	local profile = ctx.Data.Get(player)
	if not plot or not profile then
		return
	end
	local data = profile.Data
	plot.CreatureFolder:ClearAllChildren()
	waiting[player] = nil

	for i, pad in plot.Pads do
		Ranch.StylePad(pad, i <= data.Slots)
	end

	local now = os.time()
	local pending: { Waiting } = {}
	for i, entry in data.Ranch do
		local def = Config.CreatureById[entry.Id]
		local pad = plot.Pads[i]
		if def and pad then
			local stage = stageOf(entry)
			local ok, model = pcall(Builder.Build, def, entry.Mut, stage)
			if not ok then
				warn("[Ranch] could not build " .. tostring(entry.Id) .. ": " .. tostring(model))
				continue
			end
			local root = model.PrimaryPart :: BasePart
			local pos = pad.Position + Vector3.new(0, root.Size.Y / 2 + 0.2, 0)
			-- face +Z (towards the front of the ranch)
			model:PivotTo(CFrame.new(pos) * CFrame.Angles(0, math.pi, 0))
			local income = Ranch.EntryIncome(player, entry)
			Builder.AddTag(model, def, entry.Mut, income, stage)

			-- attributes for client growth bars / floating cash
			local growTotal = Ranch.GrowTime(def)
			local ready = stage == 1 and now >= (tonumber(entry.ReadyAt) or 0)
			setRanchAttributes(model, i, player.UserId, entry, growTotal, income)
			setRanchAttributes(root, i, player.UserId, entry, growTotal, income)
			model:SetAttribute("Ready", ready)
			root:SetAttribute("Ready", ready)

			local displayName = Builder.DisplayName(def, entry.Mut, stage)
			local slot = i
			local thisEntry = entry

			local sell = Instance.new("ProximityPrompt")
			sell.Name = "SellPrompt"
			sell.ActionText = "Sell " .. Util.Money(Ranch.SellPrice(entry))
			sell.ObjectText = displayName
			sell.HoldDuration = 0.6
			sell.MaxActivationDistance = 9
			sell.RequiresLineOfSight = false
			sell.KeyboardKeyCode = Enum.KeyCode.F
			sell.Parent = root
			sell.Triggered:Connect(function(who: Player)
				if who == player then
					Ranch.Sell(player, slot, thisEntry)
				end
			end)

			if stage == 1 then
				local evolve = Instance.new("ProximityPrompt")
				evolve.Name = "EvolvePrompt"
				evolve.ActionText = "Evolve!"
				evolve.ObjectText = displayName
				evolve.HoldDuration = 0.8
				evolve.MaxActivationDistance = 9
				evolve.RequiresLineOfSight = false
				evolve.KeyboardKeyCode = Enum.KeyCode.R
				evolve.GamepadKeyCode = Enum.KeyCode.ButtonY
				evolve.UIOffset = Vector2.new(0, -80) -- sit above the Sell prompt
				evolve.Enabled = ready
				evolve.Parent = root
				evolve.Triggered:Connect(function(who: Player)
					if who == player then
						Ranch.Evolve(player, slot, thisEntry)
					end
				end)
				if not ready then
					table.insert(pending, {
						Prompt = evolve,
						Model = model,
						ReadyAt = tonumber(entry.ReadyAt) or 0,
						Name = displayName,
					})
				end
			end

			model.Parent = plot.CreatureFolder
		end
	end
	if #pending > 0 then
		waiting[player] = pending
	end
end

-- Adds a caught brainrot. Returns false if the ranch is full.
function Ranch.Deposit(player: Player, creatureId: string, mutation: string): boolean
	local profile = ctx.Data.Get(player)
	if not profile or not plotOf[player] then
		return false
	end
	local data = profile.Data
	if #data.Ranch >= data.Slots then
		return false
	end
	local def = Config.CreatureById[creatureId]
	table.insert(data.Ranch, {
		Id = creatureId,
		Mut = mutation or "Normal",
		Stage = 1,
		ReadyAt = os.time() + Ranch.GrowTime(def),
	})
	data.Index[creatureId] = true
	data.TotalCaught += 1
	Ranch.Rebuild(player)
	return true
end

return Ranch
