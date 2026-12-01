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

-- What is currently built on each player's pads (slot -> record), so Rebuild only redoes changed slots.
type Built = {
	Model: Model,
	Entry: any, -- the ranch data entry this model was built for
	Id: string,
	Mut: string,
	Stage: number,
	Income: number,
	Evolve: ProximityPrompt?,
	ReadyAt: number,
	Name: string,
}
local built: { [Player]: { [number]: Built } } = {}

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

-- unlocked slots glow mint green, locked ones are warm stone (matches WorldBuilder's pad colour)
function Ranch.StylePad(pad: BasePart, unlocked: boolean)
	if unlocked then
		pad.Color = Color3.fromRGB(110, 255, 170)
		pad.Material = Enum.Material.Neon
		pad.Transparency = 0.25
	else
		pad.Color = Color3.fromRGB(222, 214, 196)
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
local function evolveCheck()
	local now = os.time()
	for player, list in waiting do
		for i = #list, 1, -1 do
			local w = list[i]
			if not w.Prompt.Parent then
				table.remove(list, i) -- model was rebuilt/destroyed
			elseif now >= w.ReadyAt then
				table.remove(list, i)
				w.Prompt.Enabled = true
				w.Model:SetAttribute("Ready", true)
				local root = w.Model.PrimaryPart
				if root then
					root:SetAttribute("Ready", true)
				end
				if player.Parent then
					ctx.Notify(player, "✨ " .. w.Name .. " is ready to MEGA EVOLVE! Go to it on your ranch.", "rare")
				end
			end
		end
		if #list == 0 then
			waiting[player] = nil
		end
	end
end

local function evolveCheckLoop()
	while true do
		task.wait(EVOLVE_CHECK_EVERY)
		local ok, err = pcall(evolveCheck)
		if not ok then
			warn("[Ranch] evolve check error: " .. tostring(err))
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
	if plotOf[player] then
		return plotOf[player] -- already has one
	end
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
	built[player] = nil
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
	-- plot-local space, so rotated plots (plot.CFrame carries the yaw) are tested correctly
	local frame: CFrame = plot.CFrame or CFrame.new(plot.Center)
	local d = frame:PointToObjectSpace(hrp.Position)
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
	-- Swap-remove: the last brainrot moves into the freed slot. table.remove would shift every later
	-- entry down one slot, and Rebuild would then re-create all of their models (up to 19 at ~100+
	-- parts each, replicated to everyone) instead of just the one that moved.
	local ranch = profile.Data.Ranch
	local last = #ranch
	ranch[slot] = ranch[last]
	ranch[last] = nil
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
	local evolved = ctx.Remotes.Evolved
	if evolved then
		evolved:FireAllClients(plot.Index, slot, entry.Id, entry.Mut, player.UserId)
	end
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
	-- a Mega can take hours to grow: store it now instead of waiting for the autosave
	task.spawn(ctx.Data.Save, player)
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

-- Stand-in when a brainrot's model can't be built (e.g. its model data is missing), so the slot
-- still shows something and can be sold or evolved instead of being stuck forever.
local function placeholderModel(def: any, mutation: string, stage: number): Model
	local model = Instance.new("Model")
	model.Name = def.Name
	local s = (def.Scale or 1) * (stage == 2 and Config.Evolution.MegaScale or 1)
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.new(3, 3, 3) * s
	root.Anchored = true
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = true
	root.Material = Enum.Material.Neon
	root.Transparency = 0.35
	local rarity = Config.Rarities[def.Rarity]
	root.Color = rarity and rarity.Color or Color3.new(1, 1, 1)
	root.Parent = model
	model.PrimaryPart = root
	model:SetAttribute("CreatureId", def.Id)
	model:SetAttribute("Stage", stage)
	model:SetAttribute("Behavior", def.Behavior or "normal")
	model:SetAttribute("Mutation", mutation)
	model:SetAttribute("Height", root.Size.Y)
	return model
end

local function newPrompt(name: string, action: string, objectText: string, hold: number, key: Enum.KeyCode, parent: Instance): ProximityPrompt
	local p = Instance.new("ProximityPrompt")
	p.Name = name
	p.ActionText = action
	p.ObjectText = objectText
	p.HoldDuration = hold
	p.MaxActivationDistance = 9
	p.RequiresLineOfSight = false
	p.KeyboardKeyCode = key
	p.Parent = parent
	return p
end

-- Builds one ranch brainrot on its pad (model, tag, attributes, prompts) and returns its record.
local function buildEntry(player: Player, plot: any, slot: number, entry: any, def: any, pad: BasePart, now: number): Built
	local stage = stageOf(entry)
	local mut = entry.Mut or "Normal"
	local ok, model = pcall(Builder.Build, def, mut, stage)
	if not ok or typeof(model) ~= "Instance" or not (model :: Model).PrimaryPart then
		warn("[Ranch] could not build " .. tostring(entry.Id) .. ": " .. tostring(model))
		model = placeholderModel(def, mut, stage)
	end
	local root = model.PrimaryPart :: BasePart
	local pos = pad.Position + Vector3.new(0, root.Size.Y / 2 + 0.2, 0)
	-- face the plot's local +Z (towards the front/entrance of the ranch; models face -Z when unrotated)
	model:PivotTo(CFrame.new(pos) * CFrame.Angles(0, (plot.Yaw or 0) + math.pi, 0))
	local income = Ranch.EntryIncome(player, entry)
	local tagOk, tagErr = pcall(Builder.AddTag, model, def, mut, income, stage)
	if not tagOk then
		warn("[Ranch] could not tag " .. tostring(entry.Id) .. ": " .. tostring(tagErr))
	end

	-- attributes for client growth bars / floating cash (on the Model and on its Root)
	local growTotal = Ranch.GrowTime(def)
	local readyAt = tonumber(entry.ReadyAt) or 0
	local ready = stage == 1 and now >= readyAt
	setRanchAttributes(model, slot, player.UserId, entry, growTotal, income)
	setRanchAttributes(root, slot, player.UserId, entry, growTotal, income)
	model:SetAttribute("Ready", ready)
	root:SetAttribute("Ready", ready)

	local displayName = Builder.DisplayName(def, mut, stage)

	-- prompts replicate to everyone; only the owner may use them
	local function notOwner(who: Player)
		ctx.Notify(who, "That's " .. player.DisplayName .. "'s brainrot!", "error")
	end

	local sell = newPrompt("SellPrompt", "Sell " .. Util.Money(Ranch.SellPrice(entry)), displayName, 0.6, Enum.KeyCode.F, root)
	sell.Triggered:Connect(function(who: Player)
		if who == player then
			Ranch.Sell(player, slot, entry)
		else
			notOwner(who)
		end
	end)

	local evolve: ProximityPrompt? = nil
	if stage == 1 then
		local p = newPrompt("EvolvePrompt", "Evolve!", displayName, 0.8, Enum.KeyCode.R, root)
		p.GamepadKeyCode = Enum.KeyCode.ButtonY
		-- 80 px apart from the Sell prompt (prompts are 72 px tall) so the two never overlap
		p.UIOffset = Vector2.new(0, -80)
		-- With the default OnePerButton, touch screens may show only one prompt per brainrot (both sit
		-- on the same Root), hiding Evolve on phones. Evolving is free and always good, so AlwaysShow is
		-- safe: R near several ready brainrots evolves one of them (the stale-entry guard handles the rest).
		p.Exclusivity = Enum.ProximityPromptExclusivity.AlwaysShow
		p.Enabled = ready
		p.Triggered:Connect(function(who: Player)
			if who == player then
				Ranch.Evolve(player, slot, entry)
			else
				notOwner(who)
			end
		end)
		evolve = p
	end

	model.Parent = plot.CreatureFolder
	return {
		Model = model,
		Entry = entry,
		Id = entry.Id,
		Mut = mut,
		Stage = stage,
		Income = income,
		Evolve = evolve,
		ReadyAt = readyAt,
		Name = displayName,
	}
end

-- Only the multipliers changed (index bonus, rebirth, Double Cash): update the numbers in place.
local function refreshIncome(b: Built, def: any, income: number)
	b.Income = income
	b.Model:SetAttribute("Income", income)
	local root = b.Model.PrimaryPart
	if root then
		root:SetAttribute("Income", income)
		local tag = root:FindFirstChild("Tag")
		if tag then
			tag:Destroy()
		end
		local ok, err = pcall(Builder.AddTag, b.Model, def, b.Mut, income, b.Stage)
		if not ok then
			warn("[Ranch] could not tag " .. tostring(b.Id) .. ": " .. tostring(err))
		end
	end
end

-- Brings the player's plot in sync with their data: pad colours, and one brainrot per ranch entry.
-- Incremental: a model whose entry is unchanged and still in the same slot is kept (only its income/tag
-- is refreshed when the multipliers changed), so a catch, sale (swap-remove: one slot) or evolution only
-- rebuilds the slots that really changed instead of re-creating and re-replicating every model (~100+
-- parts each) on the ranch.
function Ranch.Rebuild(player: Player)
	local plot = plotOf[player]
	local profile = ctx.Data.Get(player)
	if not plot or not profile then
		return
	end
	local data = profile.Data
	local folder = plot.CreatureFolder
	local old = built[player] or {}

	for i, pad in plot.Pads do
		Ranch.StylePad(pad, i <= data.Slots)
	end

	local now = os.time()
	local fresh: { [number]: Built } = {}
	local keep: { [Instance]: boolean } = {}
	for i, pad in plot.Pads do
		local entry = data.Ranch[i]
		local def = entry and Config.CreatureById[entry.Id]
		local b = old[i]
		if b then
			local same = def ~= nil
				and b.Entry == entry
				and b.Id == entry.Id
				and b.Mut == (entry.Mut or "Normal")
				and b.Stage == stageOf(entry)
				and b.Model.Parent == folder
			if not same then
				b = nil
			end
		end
		if def then
			if b then
				local ok, err = pcall(function()
					local income = Ranch.EntryIncome(player, entry)
					if income ~= b.Income then
						refreshIncome(b :: Built, def, income)
					end
				end)
				if not ok then
					warn("[Ranch] refresh error in slot " .. i .. ": " .. tostring(err))
				end
			else
				-- one broken brainrot must not stop the rest of the ranch from being drawn
				local ok, result = pcall(buildEntry, player, plot, i, entry, def, pad, now)
				if ok then
					b = result
				else
					warn("[Ranch] rebuild error in slot " .. i .. ": " .. tostring(result))
				end
			end
		end
		if b then
			fresh[i] = b
			keep[b.Model] = true
		end
	end
	-- remove everything else (sold / shifted / evolved entries, strays)
	for _, child in folder:GetChildren() do
		if not keep[child] then
			child:Destroy()
		end
	end
	built[player] = fresh

	-- Evolve prompts still waiting for their brainrot to grow
	local pending: { Waiting } = {}
	for _, b in fresh do
		local prompt = b.Evolve
		if prompt and not prompt.Enabled then
			table.insert(pending, { Prompt = prompt, Model = b.Model, ReadyAt = b.ReadyAt, Name = b.Name })
		end
	end
	waiting[player] = if #pending > 0 then pending else nil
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
