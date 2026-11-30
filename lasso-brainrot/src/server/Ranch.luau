-- Player ranches: plot ownership, brainrots on pads, income, selling.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local Ranch = {}
local ctx: any

local plotOf: { [Player]: any } = {}

local function setSign(plot: any, text: string)
	for _, sg in plot.Sign:GetChildren() do
		if sg:IsA("SurfaceGui") then
			(sg:FindFirstChild("Label") :: TextLabel).Text = text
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

function Ranch.Init(context: any)
	ctx = context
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

-- Income of one ranch entry for this player (with all multipliers).
function Ranch.EntryIncome(player: Player, entry: any): number
	local def = Config.CreatureById[entry.Id]
	if not def then
		return 0
	end
	return def.Income * Config.MutationMult(entry.Mut) * ctx.IncomeMult(player)
end

function Ranch.Income(player: Player): number
	local profile = ctx.Data.Get(player)
	if not profile then
		return 0
	end
	local total = 0
	for _, entry in profile.Data.Ranch do
		total += Ranch.EntryIncome(player, entry)
	end
	return total
end

function Ranch.SellPrice(entry: any): number
	local def = Config.CreatureById[entry.Id]
	if not def then
		return 0
	end
	return math.floor(def.Income * Config.MutationMult(entry.Mut) * Config.SellMultiplier)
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

function Ranch.Sell(player: Player, slot: number)
	local profile = ctx.Data.Get(player)
	if not profile then
		return
	end
	local entry = profile.Data.Ranch[slot]
	if not entry then
		return
	end
	local price = Ranch.SellPrice(entry)
	table.remove(profile.Data.Ranch, slot)
	ctx.AddCash(player, price)
	local def = Config.CreatureById[entry.Id]
	ctx.Notify(player, "Sold " .. Builder.DisplayName(def, entry.Mut) .. " for " .. Util.Money(price), "money")
	Ranch.Rebuild(player)
	ctx.Sync(player)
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

	for i, pad in plot.Pads do
		Ranch.StylePad(pad, i <= data.Slots)
	end

	for i, entry in data.Ranch do
		local def = Config.CreatureById[entry.Id]
		local pad = plot.Pads[i]
		if def and pad then
			local model = Builder.Build(def, entry.Mut)
			local root = model.PrimaryPart :: BasePart
			local pos = pad.Position + Vector3.new(0, root.Size.Y / 2 + 0.2, 0)
			-- face +Z (towards the front of the ranch)
			model:PivotTo(CFrame.new(pos) * CFrame.Angles(0, math.pi, 0))
			Builder.AddTag(model, def, entry.Mut, Ranch.EntryIncome(player, entry))

			local prompt = Instance.new("ProximityPrompt")
			prompt.ActionText = "Sell " .. Util.Money(Ranch.SellPrice(entry))
			prompt.ObjectText = Builder.DisplayName(def, entry.Mut)
			prompt.HoldDuration = 0.6
			prompt.MaxActivationDistance = 9
			prompt.RequiresLineOfSight = false
			prompt.KeyboardKeyCode = Enum.KeyCode.F
			prompt.Parent = root
			local slot = i
			prompt.Triggered:Connect(function(who: Player)
				if who == player then
					Ranch.Sell(player, slot)
				end
			end)
			model.Parent = plot.CreatureFolder
		end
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
	table.insert(data.Ranch, { Id = creatureId, Mut = mutation })
	data.Index[creatureId] = true
	data.TotalCaught += 1
	Ranch.Rebuild(player)
	return true
end

return Ranch
