-- Player ranches: plot ownership, brainrots on pads, income, selling, evolution, auction hooks.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local Ranch = {}
local ctx: any

local plotOf: { [Player]: any } = {}

-- What is currently built on each player's pads (slot -> record), so Rebuild only redoes changed slots.
type Built = {
	Model: Model,
	Entry: any, -- the ranch data entry this model was built for
	Id: string,
	Mut: string,
	Stage: number,
	Income: number,
	Sell: ProximityPrompt,
	Evolve: ProximityPrompt?,
	ReadyAt: number,
	GrowTotal: number,
	Grown: boolean, -- its ReadyAt was reached (prompt handled), so the evolve check skips it
	Name: string,
}
local built: { [Player]: { [number]: Built } } = {}

-- Built records whose evolve prompt still waits for its ReadyAt (checked every few seconds).
local waiting: { [Player]: { Built } } = {}

local EVOLVE_CHECK_EVERY = 2
local AUCTION_REFUSAL = "It's up for auction!"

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

-- The player's data, if loaded.
local function dataOf(player: Player?): any
	local profile = player and ctx and ctx.Data.Get(player)
	return profile and profile.Data
end

-- RanchUpgrades (ctx.RanchUp) may be missing in a broken build: the ranch then works at level 1.
local function upgrades(): any
	return ctx and ctx.RanchUp
end

-- "<name>'s Ranch  ⭐<level>" (no star at level 1)
local function signText(player: Player): string
	local up = upgrades()
	local data = dataOf(player)
	local level = if up and data then up.RanchLevel(data) else 1
	local text = player.DisplayName .. "'s Ranch"
	if level > 1 then
		text ..= "  ⭐" .. level
	end
	return text
end

-- Unlocked slots glow in the Pads level's colour (Neon), locked ones are warm stone (WorldBuilder's pad colour).
-- Pads level 5 also sets Rainbow = true on unlocked pads (the client cycles their hue).
function Ranch.StylePad(pad: BasePart, unlocked: boolean, padsLevel: number?)
	local levels = Config.RanchTracks.Pads.Levels
	local lv = levels[math.clamp(math.floor(tonumber(padsLevel) or 1), 1, #levels)]
	if unlocked then
		pad.Color = lv.Glow or Color3.fromRGB(110, 255, 170)
		pad.Material = Enum.Material.Neon
		pad.Transparency = 0.25
	else
		pad.Color = Color3.fromRGB(222, 214, 196)
		pad.Material = Enum.Material.SmoothPlastic
		pad.Transparency = 0
	end
	pad:SetAttribute("Rainbow", if unlocked and lv.Rainbow then true else nil)
end

-- Seconds a brainrot needs on the ranch before it can evolve (shortened by the player's Pads level).
function Ranch.GrowTime(def: any, player: Player?): number
	local t = def and Config.Evolution.TimeByRarity[def.Rarity] or 600
	local up = upgrades()
	local data = dataOf(player)
	if up and data then
		t = math.floor(t * up.GrowMult(data) + 0.5)
	end
	return t
end

local function stageOf(entry: any): number
	return entry.Stage == 2 and 2 or 1
end

local function setReady(model: Model, ready: boolean)
	model:SetAttribute("Ready", ready)
	local root = model.PrimaryPart
	if root then
		root:SetAttribute("Ready", ready)
	end
end

-- Cheap periodic check: turns on "Evolve!" prompts once their brainrot is grown.
local function evolveCheck()
	local now = os.time()
	for player, list in waiting do
		for i = #list, 1, -1 do
			local b = list[i]
			local prompt = b.Evolve
			if not prompt or not prompt.Parent then
				table.remove(list, i) -- model was rebuilt/destroyed
			elseif now >= b.ReadyAt then
				table.remove(list, i)
				b.Grown = true
				prompt.Enabled = not b.Entry.Listed -- a brainrot up for auction can't evolve
				setReady(b.Model, true)
				if player.Parent then
					ctx.Notify(player, "✨ " .. b.Name .. " is ready to MEGA EVOLVE! Go to it on your ranch.", "rare")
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
			setSign(plot, signText(player))
			player:SetAttribute("PlotIndex", plot.Index)
			local up = upgrades()
			if up then
				local ok, err = pcall(up.ApplyLook, player, true)
				if not ok then
					warn("[Ranch] look error: " .. tostring(err))
				end
			end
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
	local up = upgrades()
	if up then
		local ok, err = pcall(up.ResetLook, plot)
		if not ok then
			warn("[Ranch] look reset error: " .. tostring(err))
		end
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
	if entry.Listed then
		ctx.Notify(player, AUCTION_REFUSAL, "error")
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
	if entry.Listed then
		return nil, nil, AUCTION_REFUSAL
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
		if reason and (reason:find("Mega") or reason:find("grown") or reason == AUCTION_REFUSAL) then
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
	inst:SetAttribute("Listed", if entry.Listed then true else nil)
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
	local growTotal = Ranch.GrowTime(def, player)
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
	sell.Enabled = not entry.Listed -- up for auction: no selling or evolving until it is back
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
		p.Enabled = ready and not entry.Listed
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
		Sell = sell,
		Evolve = evolve,
		ReadyAt = readyAt,
		GrowTotal = growTotal,
		Grown = stage ~= 1 or ready,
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

-- Only the growth numbers changed (Pads upgrade): update the attributes in place, no model rebuild. A ReadyAt
-- moved into the future switches a grown brainrot back to growing.
local function refreshGrowth(b: Built, readyAt: number, growTotal: number, now: number)
	b.ReadyAt = readyAt
	b.GrowTotal = growTotal
	local root = b.Model.PrimaryPart
	for _, inst in { b.Model, root } do
		if inst then
			inst:SetAttribute("ReadyAt", readyAt)
			inst:SetAttribute("GrowTotal", growTotal)
		end
	end
	if b.Evolve and b.Grown and now < readyAt then
		b.Grown = false
		b.Evolve.Enabled = false
		setReady(b.Model, false)
	end
end

-- Brings the player's plot in sync with their data: pad colours, sign, one brainrot per ranch entry, the look.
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

	local up = upgrades()
	local padsLevel = if up then up.Levels(data).Pads else 1
	for i, pad in plot.Pads do
		Ranch.StylePad(pad, i <= data.Slots, padsLevel)
	end
	setSign(plot, signText(player))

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
					local readyAt = tonumber(entry.ReadyAt) or 0
					local growTotal = Ranch.GrowTime(def, player)
					if readyAt ~= b.ReadyAt or growTotal ~= b.GrowTotal then
						refreshGrowth(b :: Built, readyAt, growTotal, now)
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
	local pending: { Built } = {}
	for _, b in fresh do
		if b.Evolve and not b.Grown then
			table.insert(pending, b)
		end
	end
	waiting[player] = if #pending > 0 then pending else nil

	-- the look follows the data (the statue shows the best brainrot): applied only when it changed
	if up then
		local ok, err = pcall(up.ApplyLook, player)
		if not ok then
			warn("[Ranch] look refresh error: " .. tostring(err))
		end
	end
end

-- Pads upgrade: every Stage-1 brainrot still growing has its remaining time scaled by newMult / oldMult.
-- The caller rebuilds (attributes and the evolve-wait list follow ReadyAt).
function Ranch.RescaleGrowth(player: Player, oldMult: number, newMult: number)
	local data = dataOf(player)
	if not data or not (oldMult > 0) or not (newMult > 0) or oldMult == newMult then
		return
	end
	local now = os.time()
	for _, entry in data.Ranch do
		local readyAt = tonumber(entry.ReadyAt)
		if stageOf(entry) == 1 and readyAt and readyAt > now then
			entry.ReadyAt = now + math.ceil((readyAt - now) * newMult / oldMult)
		end
	end
end

-- Adds a brainrot (caught, or won at the auction). stage == 2 adds a Mega (already grown). Returns false if
-- the ranch is full (or the player has no ranch).
function Ranch.Deposit(player: Player, creatureId: string, mutation: string, stage: number?): boolean
	local profile = ctx.Data.Get(player)
	if not profile or not plotOf[player] then
		return false
	end
	local data = profile.Data
	if #data.Ranch >= data.Slots then
		return false
	end
	local def = Config.CreatureById[creatureId]
	if not def then
		return false
	end
	local mega = stage == 2
	table.insert(data.Ranch, {
		Id = creatureId,
		Mut = if type(mutation) == "string" then mutation else "Normal",
		Stage = if mega then 2 else 1,
		ReadyAt = if mega then os.time() else os.time() + Ranch.GrowTime(def, player),
	})
	data.Index[creatureId] = true
	if mega then
		data.MegaIndex[creatureId] = true
	end
	data.TotalCaught += 1
	Ranch.Rebuild(player)
	return true
end

-- Empty ranch slots (0 without a ranch: a deposit would fail).
function Ranch.FreeSlots(player: Player): number
	local data = dataOf(player)
	if not data or not plotOf[player] then
		return 0
	end
	return math.max(0, data.Slots - #data.Ranch)
end

-- The built record of that exact entry table, if it is on the pads.
local function builtOf(player: Player, entry: any): Built?
	for _, b in built[player] or {} do
		if b.Entry == entry then
			return b
		end
	end
	return nil
end

-- Auction hook: an entry up for auction can't be sold or evolved (prompts off, attribute Listed on its model
-- and root for the client's billboard). listed = false puts it back.
function Ranch.SetListed(player: Player, entry: any, listed: boolean)
	if type(entry) ~= "table" then
		return
	end
	entry.Listed = if listed then true else nil
	local b = builtOf(player, entry)
	if not b then
		return
	end
	b.Model:SetAttribute("Listed", entry.Listed)
	local root = b.Model.PrimaryPart
	if root then
		root:SetAttribute("Listed", entry.Listed)
	end
	if b.Sell then
		b.Sell.Enabled = not listed
	end
	if b.Evolve then
		b.Evolve.Enabled = not listed and b.Stage == 1 and os.time() >= b.ReadyAt
	end
end

-- Auction hook: removes that exact entry table (found by identity, so a swap-remove that moved it to another
-- slot meanwhile is fine) with a swap-remove like Sell. Returns false if it is not on the ranch any more.
function Ranch.RemoveEntry(player: Player, entry: any): boolean
	local data = dataOf(player)
	if not data or type(entry) ~= "table" then
		return false
	end
	local ranch = data.Ranch
	for i, e in ranch do
		if e == entry then
			local last = #ranch
			ranch[i] = ranch[last]
			ranch[last] = nil
			Ranch.Rebuild(player)
			ctx.Sync(player)
			return true
		end
	end
	return false
end

return Ranch
