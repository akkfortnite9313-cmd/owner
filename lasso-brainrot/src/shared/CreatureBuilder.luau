-- Builds brainrot models from the part data in CreatureModels.luau
-- (designed in tools/design_creatures.py), so the game needs no uploaded assets.
-- Every model: Model with PrimaryPart "Root" (invisible hitbox). All other parts are
-- welded to Root, so moving Root.CFrame moves the whole brainrot.
-- Models face -Z (their LookVector).

local Config = require(script.Parent.Config)
local Util = require(script.Parent.Util)
local Models = require(script.Parent.CreatureModels)

local Builder = {}

local function newPart(kind: string): BasePart
	local p: BasePart
	if kind == "W" then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
		if kind == "C" then
			(p :: Part).Shape = Enum.PartType.Cylinder
		end
	end
	p.Anchored = false
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false -- only the Root hitbox is clickable
	p.Massless = true
	p.CastShadow = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if kind == "E" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = p
	end
	return p
end

local function mutationLook(p: BasePart, mutation: string, color: Color3)
	p.Color = color
	if mutation == "Gold" then
		p.Material = Enum.Material.Foil
		p.Reflectance = 0.15
	elseif mutation == "Diamond" then
		p.Material = Enum.Material.Glass
		p.Transparency = 0.2
		p.Reflectance = 0.2
	elseif mutation == "Rainbow" then
		p.Material = Enum.Material.Neon
	end
end

local function particles(parent: Instance, color: ColorSequence, rate: number, size: number)
	local fx = Instance.new("ParticleEmitter")
	fx.Rate = rate
	fx.Lifetime = NumberRange.new(0.8, 1.6)
	fx.Speed = NumberRange.new(0.5, 2.5)
	fx.SpreadAngle = Vector2.new(180, 180)
	fx.LightEmission = 1
	fx.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size), NumberSequenceKeypoint.new(1, 0) })
	fx.Transparency = NumberSequence.new(0.1, 1)
	fx.Color = color
	fx.Parent = parent
	return fx
end

local RAINBOW = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 60, 60)),
	ColorSequenceKeypoint.new(0.33, Color3.fromRGB(255, 240, 60)),
	ColorSequenceKeypoint.new(0.66, Color3.fromRGB(60, 255, 120)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(80, 120, 255)),
})

-- def: entry from Config.Creatures. mutation: "Normal" | "Gold" | "Diamond" | "Rainbow"
function Builder.Build(def: any, mutation: string?): Model
	local data = Models[def.Id]
	assert(data, "No model data for " .. tostring(def.Id))
	local s = def.Scale or 1
	local mut = mutation and Config.MutationByName[mutation]

	local model = Instance.new("Model")
	model.Name = def.Name

	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.new(data.Size[1], data.Size[2], data.Size[3]) * s
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanTouch = false
	root.CanQuery = true -- big invisible hitbox = easy to click
	root.Massless = true
	root.CFrame = CFrame.new()
	root.Parent = model
	model.PrimaryPart = root

	for _, p in data.Parts do
		local part = newPart(p[1])
		part.Size = Vector3.new(p[2], p[3], p[4]) * s
		part.CFrame = CFrame.new(p[5] * s, p[6] * s, p[7] * s) * CFrame.Angles(math.rad(p[8]), math.rad(p[9]), math.rad(p[10]))
		part.Color = Color3.fromRGB(p[11], p[12], p[13])
		part.Material = Enum.Material[p[14]]
		part.Transparency = p[16]
		if p[14] == "Neon" or p[16] > 0.5 then
			part.CastShadow = false
		end
		if p[15] == 1 then
			part:SetAttribute("Paint", true)
			if mut then
				mutationLook(part, mutation :: string, mut.Color)
			end
		end
		local w = Instance.new("WeldConstraint")
		w.Part0 = root
		w.Part1 = part
		w.Parent = part
		part.Parent = model
	end

	-- effects
	local rarity = Config.Rarities[def.Rarity]
	if rarity.Order >= 4 then
		local light = Instance.new("PointLight")
		light.Color = rarity.Color
		light.Range = 12 * s
		light.Brightness = 1.2
		light.Shadows = false
		light.Parent = root
	end
	for _, fx in data.Fx do
		if fx == "sparkle" then
			particles(root, ColorSequence.new(rarity.Color, Color3.new(1, 1, 1)), 10, 0.45 * s)
		elseif fx == "fire" then
			local f = particles(root, ColorSequence.new(Color3.fromRGB(255, 200, 60), Color3.fromRGB(255, 60, 10)), 18, 0.6 * s)
			f.Acceleration = Vector3.new(0, 6, 0)
			f.SpreadAngle = Vector2.new(40, 40)
			f.EmissionDirection = Enum.NormalId.Top
		elseif fx == "disco" then
			particles(root, RAINBOW, 14, 0.35 * s)
		end
	end
	if mut then
		local seq = mutation == "Rainbow" and RAINBOW or ColorSequence.new(mut.Color, Color3.new(1, 1, 1))
		particles(root, seq, mutation == "Gold" and 5 or 12, 0.4 * s)
	end

	model:SetAttribute("CreatureId", def.Id)
	model:SetAttribute("Mutation", mutation or "Normal")
	model:SetAttribute("Height", root.Size.Y)
	return model
end

function Builder.DisplayName(def: any, mutation: string?): string
	if mutation and mutation ~= "Normal" then
		return mutation .. " " .. def.Name
	end
	return def.Name
end

-- Floating name tag above a brainrot.
function Builder.AddTag(model: Model, def: any, mutation: string?, incomePerSec: number)
	local root = model.PrimaryPart :: BasePart
	local rarity = Config.Rarities[def.Rarity]

	local gui = Instance.new("BillboardGui")
	gui.Name = "Tag"
	gui.Size = UDim2.new(8, 0, 2.6, 0)
	gui.StudsOffset = Vector3.new(0, root.Size.Y / 2 + 1.6, 0)
	gui.MaxDistance = 110
	gui.LightInfluence = 0
	gui.Adornee = root
	gui.Parent = root

	local layout = Instance.new("UIListLayout")
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = gui
	local order = 0

	local function line(text: string, color: Color3, heightScale: number)
		local l = Instance.new("TextLabel")
		l.BackgroundTransparency = 1
		l.Size = UDim2.new(1, 0, heightScale, 0)
		l.Font = Enum.Font.FredokaOne
		l.TextScaled = true
		l.Text = text
		l.TextColor3 = color
		l.TextStrokeTransparency = 0
		l.TextStrokeColor3 = Color3.fromRGB(15, 15, 25)
		order += 1
		l.LayoutOrder = order
		l.Parent = gui
		return l
	end

	local mut = mutation and Config.MutationByName[mutation]
	local small = mut and 0.23 or 0.3
	if mut then
		line(mutation :: string, mut.Color, 0.22)
	end
	line(def.Name, Color3.fromRGB(255, 255, 255), mut and 0.32 or 0.4)
	local r = line(def.Rarity, rarity.Color, small)
	if def.Rarity == "Secret" then
		r.TextStrokeColor3 = Color3.fromRGB(200, 0, 0)
		local grad = Instance.new("UIGradient")
		grad.Color = ColorSequence.new(Color3.fromRGB(255, 255, 255), Color3.fromRGB(255, 80, 80))
		grad.Parent = r
	elseif def.Rarity == "Mythic" then
		local grad = Instance.new("UIGradient")
		grad.Color = ColorSequence.new(Color3.fromRGB(255, 90, 160), Color3.fromRGB(150, 110, 255))
		grad.Parent = r
	end
	line(Util.Money(incomePerSec) .. "/s", Color3.fromRGB(90, 255, 110), small)
end

return Builder
