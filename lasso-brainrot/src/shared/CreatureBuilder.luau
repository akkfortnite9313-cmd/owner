-- Builds brainrot models out of simple parts, so the game needs no uploaded assets.
-- Every model: Model with PrimaryPart "Root" (invisible hitbox). All other parts are
-- welded to Root, so moving Root.CFrame moves the whole brainrot.
-- Models face -Z (their LookVector).

local Config = require(script.Parent.Config)
local Util = require(script.Parent.Util)

local Builder = {}

local VERTICAL = CFrame.Angles(0, 0, math.rad(90)) -- turns a cylinder's X axis upright

-- Per-shape layout (scale 1). Root size, where the head top is, where the face is.
local SHAPES = {
	blob = { Root = Vector3.new(4, 4, 4), HeadTop = Vector3.new(0, 2, 0), Face = Vector3.new(0, 0.6, -1.9), HeadWidth = 3.2 },
	quad = { Root = Vector3.new(3.2, 5, 6.5), HeadTop = Vector3.new(0, 2.5, -2.6), Face = Vector3.new(0, 1.7, -3.75), HeadWidth = 2.4 },
	bird = { Root = Vector3.new(4, 5.5, 4), HeadTop = Vector3.new(0, 2.9, -0.8), Face = Vector3.new(0, 2.2, -1.8), HeadWidth = 2 },
	tall = { Root = Vector3.new(3, 6, 3), HeadTop = Vector3.new(0, 3, 0), Face = Vector3.new(0, 2, -1.2), HeadWidth = 2.4 },
}

local function newPart(class: string?): BasePart
	local p = Instance.new(class or "Part") :: BasePart
	p.Anchored = false
	p.CanCollide = false
	p.CanTouch = false
	p.Massless = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	return p
end

type Ctx = {
	Model: Model,
	Root: BasePart,
	S: number,
	Def: any,
}

-- Adds a part at a local offset (scaled) relative to the root.
local function add(ctx: Ctx, props: { [string]: any }, offset: CFrame, paint: boolean?): BasePart
	local p = newPart(props.Class)
	props.Class = nil
	if props.Shape then
		(p :: Part).Shape = props.Shape
		props.Shape = nil
	end
	for k, v in props do
		(p :: any)[k] = v
	end
	p.Size = p.Size * ctx.S
	p.CFrame = ctx.Root.CFrame * (CFrame.new(offset.Position * ctx.S) * offset.Rotation)
	if paint then
		p:SetAttribute("Paint", true)
		if ctx.Def.Material then
			p.Material = Enum.Material[ctx.Def.Material]
		end
		if ctx.Def.Transparency then
			p.Transparency = ctx.Def.Transparency
		end
	end
	local w = Instance.new("WeldConstraint")
	w.Part0 = ctx.Root
	w.Part1 = p
	w.Parent = p
	p.Parent = ctx.Model
	return p
end

local function ball(ctx: Ctx, d: number, color: Color3, pos: Vector3, paint: boolean?)
	return add(ctx, { Shape = Enum.PartType.Ball, Size = Vector3.new(d, d, d), Color = color }, CFrame.new(pos), paint)
end

local function block(ctx: Ctx, size: Vector3, color: Color3, cf: CFrame, paint: boolean?)
	return add(ctx, { Size = size, Color = color }, cf, paint)
end

local function cyl(ctx: Ctx, height: number, d: number, color: Color3, pos: Vector3, paint: boolean?)
	return add(ctx, { Shape = Enum.PartType.Cylinder, Size = Vector3.new(height, d, d), Color = color }, CFrame.new(pos) * VERTICAL, paint)
end

-- Big goofy googly eyes: the main "meme" look.
local function eyes(ctx: Ctx, face: Vector3, spread: number, size: number)
	local white = Color3.fromRGB(255, 255, 255)
	local black = Color3.fromRGB(15, 15, 15)
	for _, side in { -1, 1 } do
		local pos = face + Vector3.new(side * spread, 0, 0)
		ball(ctx, size, white, pos)
		-- pupils look slightly in random directions = derpy
		local jx = (math.random() - 0.5) * size * 0.3
		local jy = (math.random() - 0.5) * size * 0.3
		ball(ctx, size * 0.45, black, pos + Vector3.new(jx, jy, -size * 0.38))
	end
end

local function buildBody(ctx: Ctx, shape: string)
	local c, a = ctx.Def.Color, ctx.Def.Accent
	local black = Color3.fromRGB(20, 20, 20)
	if shape == "blob" then
		ball(ctx, 4, c, Vector3.new(0, 0, 0), true)
		ball(ctx, 1.3, a, Vector3.new(-1.1, -1.75, -0.4), true)
		ball(ctx, 1.3, a, Vector3.new(1.1, -1.75, -0.4), true)
		block(ctx, Vector3.new(1.3, 0.25, 0.3), black, CFrame.new(0, -0.5, -1.9))
		eyes(ctx, Vector3.new(0, 0.6, -1.65), 0.75, 1.25)
	elseif shape == "quad" then
		block(ctx, Vector3.new(3, 2.2, 4.4), c, CFrame.new(0, 0.2, 0), true)
		for _, x in { -1, 1 } do
			for _, z in { -1.5, 1.5 } do
				block(ctx, Vector3.new(0.8, 1.6, 0.8), a, CFrame.new(x * 1.05, -1.6, z), true)
			end
		end
		block(ctx, Vector3.new(2.4, 2.2, 2.2), c, CFrame.new(0, 1.4, -2.6), true)
		block(ctx, Vector3.new(1.6, 0.9, 0.6), a, CFrame.new(0, 0.8, -3.75), true) -- snout
		block(ctx, Vector3.new(0.4, 0.4, 1.4), a, CFrame.new(0, 0.9, 2.6) * CFrame.Angles(math.rad(-30), 0, 0), true) -- tail
		eyes(ctx, Vector3.new(0, 1.9, -3.6), 0.6, 0.9)
	elseif shape == "bird" then
		ball(ctx, 3.2, c, Vector3.new(0, 0.2, 0), true)
		ball(ctx, 2.1, c, Vector3.new(0, 1.9, -0.8), true)
		block(ctx, Vector3.new(0.9, 0.5, 1.1), a, CFrame.new(0, 1.7, -2.1))
		for _, x in { -1, 1 } do
			block(ctx, Vector3.new(0.4, 1.6, 2.2), c, CFrame.new(x * 1.6, 0.3, 0.1) * CFrame.Angles(0, 0, math.rad(x * 15)), true)
			block(ctx, Vector3.new(0.25, 1.3, 0.25), a, CFrame.new(x * 0.6, -1.85, 0))
			block(ctx, Vector3.new(0.7, 0.2, 0.9), a, CFrame.new(x * 0.6, -2.5, -0.2))
		end
		eyes(ctx, Vector3.new(0, 2.25, -1.6), 0.45, 0.75)
	elseif shape == "tall" then
		cyl(ctx, 4, 2.6, c, Vector3.new(0, -1, 0), true)
		ball(ctx, 2.6, c, Vector3.new(0, 1.6, 0), true)
		for _, x in { -1, 1 } do
			block(ctx, Vector3.new(0.6, 2, 0.6), a, CFrame.new(x * 1.6, -0.6, 0) * CFrame.Angles(0, 0, math.rad(x * -25)), true)
		end
		block(ctx, Vector3.new(1, 0.25, 0.3), black, CFrame.new(0, 1.1, -1.25))
		eyes(ctx, Vector3.new(0, 1.9, -1.05), 0.55, 0.85)
	end
end

local function buildAccessory(ctx: Ctx, name: string, top: Vector3, face: Vector3, w: number)
	local black = Color3.fromRGB(20, 20, 20)
	local gold = Color3.fromRGB(255, 200, 40)
	if name == "tophat" then
		cyl(ctx, 0.2, w * 0.95, black, top + Vector3.new(0, 0.1, 0))
		cyl(ctx, 1.6, w * 0.6, black, top + Vector3.new(0, 0.95, 0))
		cyl(ctx, 0.3, w * 0.62, Color3.fromRGB(200, 30, 40), top + Vector3.new(0, 0.35, 0))
	elseif name == "sunglasses" then
		for _, side in { -1, 1 } do
			block(ctx, Vector3.new(w * 0.36, w * 0.2, 0.15), black, CFrame.new(face + Vector3.new(side * w * 0.22, 0, -0.45)))
		end
		block(ctx, Vector3.new(w * 0.15, 0.1, 0.1), black, CFrame.new(face + Vector3.new(0, 0.05, -0.45)))
	elseif name == "crown" then
		local ring = cyl(ctx, 0.6, w * 0.65, gold, top + Vector3.new(0, 0.3, 0))
		ring.Material = Enum.Material.Metal
		for i = 0, 3 do
			local ang = i * math.pi / 2
			local p = block(ctx, Vector3.new(0.3, 0.6, 0.3), gold, CFrame.new(top + Vector3.new(math.cos(ang) * w * 0.25, 0.85, math.sin(ang) * w * 0.25)))
			p.Material = Enum.Material.Metal
		end
	elseif name == "sombrero" then
		local tan = Color3.fromRGB(220, 180, 90)
		cyl(ctx, 0.2, w * 1.8, tan, top + Vector3.new(0, 0.1, 0))
		cyl(ctx, 1.2, w * 0.55, tan, top + Vector3.new(0, 0.75, 0))
		cyl(ctx, 0.25, w * 0.57, Color3.fromRGB(200, 40, 40), top + Vector3.new(0, 0.3, 0))
	elseif name == "toast" then
		block(ctx, Vector3.new(w * 0.85, 0.45, w * 0.85), Color3.fromRGB(160, 100, 50), CFrame.new(top + Vector3.new(0, 0.2, 0)))
		block(ctx, Vector3.new(w * 0.7, 0.5, w * 0.7), Color3.fromRGB(240, 200, 130), CFrame.new(top + Vector3.new(0, 0.22, 0)))
	elseif name == "horns" then
		for _, side in { -1, 1 } do
			block(ctx, Vector3.new(0.35, 1.2, 0.35), Color3.fromRGB(245, 240, 220), CFrame.new(top + Vector3.new(side * w * 0.3, 0.45, 0)) * CFrame.Angles(0, 0, math.rad(side * -25)))
		end
	elseif name == "halo" then
		local h = cyl(ctx, 0.15, w * 0.95, Color3.fromRGB(255, 240, 120), top + Vector3.new(0, 1, 0))
		h.Material = Enum.Material.Neon
	elseif name == "cone" then
		local pink = Color3.fromRGB(255, 110, 180)
		cyl(ctx, 0.5, w * 0.5, pink, top + Vector3.new(0, 0.25, 0))
		cyl(ctx, 0.5, w * 0.33, Color3.fromRGB(110, 200, 255), top + Vector3.new(0, 0.75, 0))
		cyl(ctx, 0.5, w * 0.16, pink, top + Vector3.new(0, 1.25, 0))
		ball(ctx, 0.4, Color3.fromRGB(255, 240, 80), top + Vector3.new(0, 1.6, 0))
	elseif name == "fin" then
		add(ctx, { Class = "WedgePart", Size = Vector3.new(0.4, 1.6, 2), Color = ctx.Def.Color }, CFrame.new(top + Vector3.new(0, 0.6, 0.4)), true)
	elseif name == "propeller" then
		local blue = Color3.fromRGB(60, 120, 255)
		cyl(ctx, 0.5, w * 0.75, blue, top + Vector3.new(0, 0.15, 0))
		cyl(ctx, 0.5, 0.15, black, top + Vector3.new(0, 0.6, 0))
		block(ctx, Vector3.new(w * 1.1, 0.1, 0.35), Color3.fromRGB(255, 60, 60), CFrame.new(top + Vector3.new(0, 0.85, 0)))
	end
end

local function applyMutation(model: Model, mutation: string?)
	if not mutation or mutation == "Normal" then
		return
	end
	local m = Config.MutationByName[mutation]
	if not m then
		return
	end
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") and p:GetAttribute("Paint") then
			p.Color = m.Color
			if mutation == "Gold" then
				p.Material = Enum.Material.Foil
			elseif mutation == "Diamond" then
				p.Material = Enum.Material.Glass
				p.Transparency = 0.15
			elseif mutation == "Rainbow" then
				p.Material = Enum.Material.Neon
			end
		end
	end
	local root = model.PrimaryPart :: BasePart
	local fx = Instance.new("ParticleEmitter")
	fx.Rate = mutation == "Gold" and 4 or 10
	fx.Lifetime = NumberRange.new(0.8, 1.4)
	fx.Speed = NumberRange.new(1, 3)
	fx.SpreadAngle = Vector2.new(180, 180)
	fx.LightEmission = 1
	fx.Size = NumberSequence.new(0.35, 0)
	if mutation == "Rainbow" then
		fx.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 60, 60)),
			ColorSequenceKeypoint.new(0.33, Color3.fromRGB(255, 240, 60)),
			ColorSequenceKeypoint.new(0.66, Color3.fromRGB(60, 255, 120)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(80, 120, 255)),
		})
	else
		fx.Color = ColorSequence.new(m.Color)
	end
	fx.Parent = root
end

-- def: entry from Config.Creatures. mutation: "Normal" | "Gold" | ...
function Builder.Build(def: any, mutation: string?): Model
	local shape = SHAPES[def.Shape] or SHAPES.blob
	local s = def.Scale or 1

	local model = Instance.new("Model")
	model.Name = def.Name

	local root = newPart() :: BasePart
	root.Name = "Root"
	root.Size = shape.Root * s
	root.Transparency = 1
	root.Anchored = true
	root.CanQuery = true -- big invisible hitbox = easy to click
	root.CFrame = CFrame.new()
	root.Parent = model
	model.PrimaryPart = root

	local ctx: Ctx = { Model = model, Root = root, S = s, Def = def }
	buildBody(ctx, def.Shape)
	for _, acc in def.Accessories or {} do
		buildAccessory(ctx, acc, shape.HeadTop, shape.Face, shape.HeadWidth)
	end

	local rarity = Config.Rarities[def.Rarity]
	if def.Glow or rarity.Order >= 4 then
		local light = Instance.new("PointLight")
		light.Color = rarity.Color
		light.Range = 10 * s
		light.Brightness = 1.5
		light.Parent = root
	end
	if def.Glow then
		local fx = Instance.new("ParticleEmitter")
		fx.Rate = 12
		fx.Lifetime = NumberRange.new(1, 2)
		fx.Speed = NumberRange.new(0.5, 2)
		fx.SpreadAngle = Vector2.new(180, 180)
		fx.LightEmission = 1
		fx.Size = NumberSequence.new(0.5, 0)
		fx.Color = ColorSequence.new(def.Accent)
		fx.Parent = root
	end

	applyMutation(model, mutation)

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
	gui.StudsOffset = Vector3.new(0, root.Size.Y / 2 + 1.8, 0)
	gui.MaxDistance = 140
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
		l.TextStrokeTransparency = 0.2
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
		r.TextStrokeColor3 = Color3.fromRGB(255, 0, 0)
	end
	line(Util.Money(incomePerSec) .. "/s", Color3.fromRGB(90, 255, 110), small)
end

return Builder
