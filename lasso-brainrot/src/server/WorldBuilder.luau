-- Builds the map: terrain, decoration (from WorldData, designed in tools/design_world.py),
-- ranch plots, zone arches, gates, signpost, ambient particle volumes, lighting.
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local WorldData = require(script.Parent.WorldData)

local WorldBuilder = {}

local PLOT_SIZE = 50
local PLOT_X = { -90, -30, 30, 90 }
local PLOT_ROWS = { -40, -110 }
local SLOT_COLS = { -15, -7.5, 0, 7.5, 15 }
local SLOT_ROWS = { 16, 7, -2, -11 }
local MAX_SLOTS = 20
local PLOT_TOP = 0.6 -- plot lawn is raised a little above the terrain

-- props that players bump into (by template name prefix): their big non-ellipsoid parts collide
local SOLID = {
	fence = true, barn = true, rock = true, sandrock = true, darkrock = true, icerock = true, log = true, cactus = true,
	lamp = true, candylamp = true, oak = true, pine = true, snowpine = true, blossom = true, palm = true, deadtree = true,
	igloo = true, well = true, windmill = true, scarecrow = true, haybale = true, wagon = true, bridge = true,
	railfence = true, obsidian = true, icespike = true, snowman = true,
}
-- ellipsoid parts of these collide too (as boxes, so only for roundish lumps)
local SOLID_ROUND = { rock = true, sandrock = true, darkrock = true, icerock = true, snowman = true }
-- every part of these collides (thin poles, rails, bridge deck and ramps). Not candylamp: its hook and
-- lantern hang over the path edge at head height, so only its (big) pole collides.
local ALL_SOLID = { fence = true, barn = true, lamp = true, bridge = true, well = true, railfence = true }

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

local function part(props: { [string]: any }, parent: Instance): BasePart
	local p = Instance.new(props.Class or "Part") :: BasePart
	props.Class = nil
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in props do
		(p :: any)[k] = v
	end
	p.Parent = parent
	return p
end

local function textOn(p: BasePart, face: Enum.NormalId, text: string, color: Color3?, ppu: number?): TextLabel
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = ppu or 25
	sg.LightInfluence = 0
	sg.Parent = p
	local l = Instance.new("TextLabel")
	l.Name = "Label"
	l.Size = UDim2.fromScale(1, 1)
	l.BackgroundTransparency = 1
	l.Font = Enum.Font.FredokaOne
	l.TextScaled = true
	l.TextColor3 = color or Color3.new(1, 1, 1)
	l.TextStrokeTransparency = 0
	l.TextStrokeColor3 = Color3.fromRGB(40, 25, 15)
	l.Text = text
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0.04, 0)
	pad.PaddingRight = UDim.new(0.04, 0)
	pad.PaddingTop = UDim.new(0.1, 0)
	pad.PaddingBottom = UDim.new(0.1, 0)
	pad.Parent = l
	l.Parent = sg
	return l
end

----------------------------------------------------------------------
-- Lighting (Lighting.Technology = Future is set in default.project.json)
----------------------------------------------------------------------
local function setupLighting()
	Lighting.ClockTime = 14.5
	Lighting.GeographicLatitude = 35
	Lighting.Brightness = 3
	Lighting.Ambient = Color3.fromRGB(70, 70, 85)
	Lighting.OutdoorAmbient = Color3.fromRGB(140, 140, 155)
	Lighting.EnvironmentDiffuseScale = 1
	Lighting.EnvironmentSpecularScale = 1
	Lighting.ShadowSoftness = 0.25
	Lighting.GlobalShadows = true
	Lighting.ExposureCompensation = 0.1

	local sky = Instance.new("Sky")
	sky.SunAngularSize = 14
	sky.Parent = Lighting
	local atm = Instance.new("Atmosphere")
	atm.Density = 0.3
	atm.Offset = 0.25
	atm.Color = Color3.fromRGB(199, 222, 255)
	atm.Decay = Color3.fromRGB(110, 140, 205)
	atm.Glare = 0.3
	atm.Haze = 1.4
	atm.Parent = Lighting
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Name = "GameColor"
	cc.Saturation = 0.18
	cc.Contrast = 0.08
	cc.Parent = Lighting
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.5
	bloom.Size = 24
	bloom.Threshold = 1.6
	bloom.Parent = Lighting
	local rays = Instance.new("SunRaysEffect")
	rays.Intensity = 0.06
	rays.Spread = 0.6
	rays.Parent = Lighting

	local clouds = Instance.new("Clouds")
	clouds.Cover = 0.55
	clouds.Density = 0.65
	clouds.Color = Color3.fromRGB(255, 255, 255)
	clouds.Parent = workspace.Terrain
end

----------------------------------------------------------------------
-- Terrain
----------------------------------------------------------------------
local function buildTerrain()
	local terrain = workspace.Terrain
	for mat, color in WorldData.TerrainColors do
		local ok = pcall(function()
			terrain:SetMaterialColor(Enum.Material[mat], hex(color))
		end)
		if not ok then
			warn("[World] cannot color terrain material " .. mat)
		end
	end
	local failed, firstErr = 0, nil
	for i, op in WorldData.Terrain do
		if i % 150 == 0 then
			task.wait() -- the mountains are many small fills: don't stall the server
		end
		-- one bad op must not stop the rest of the map (plots, gates) from being built
		local ok, err = pcall(function()
			local kind = op[1]
			if kind == "block" then
				terrain:FillBlock(CFrame.new(op[2], op[3], op[4]), Vector3.new(op[5], op[6], op[7]), Enum.Material[op[8]])
			elseif kind == "ball" then
				terrain:FillBall(Vector3.new(op[2], op[3], op[4]), op[5], Enum.Material[op[6]])
			elseif kind == "cyl" then
				terrain:FillCylinder(CFrame.new(op[2], op[3], op[4]), op[5], op[6], Enum.Material[op[7]])
			end
		end)
		if not ok then
			failed += 1
			firstErr = firstErr or err
		end
	end
	if failed > 0 then
		warn("[World] " .. failed .. " terrain ops failed, first: " .. tostring(firstErr))
	end
end

----------------------------------------------------------------------
-- Decoration props
----------------------------------------------------------------------
local function buildTemplate(name: string, data: any): Model
	local model = Instance.new("Model")
	model.Name = name
	local prefix = name:match("^(%a+)") or name
	local solid = SOLID[prefix] == true
	local isCloud = prefix == "cloud"
	local neonPart: BasePart? = nil
	for _, p in data.Parts do
		local kind = p[1]
		local inst: BasePart
		if kind == "W" then
			inst = Instance.new("WedgePart")
		else
			inst = Instance.new("Part")
			if kind == "C" then
				(inst :: Part).Shape = Enum.PartType.Cylinder
			end
		end
		inst.Anchored = true
		inst.TopSurface = Enum.SurfaceType.Smooth
		inst.BottomSurface = Enum.SurfaceType.Smooth
		inst.Size = Vector3.new(p[2], p[3], p[4])
		inst.CFrame = CFrame.new(p[5], p[6], p[7]) * CFrame.Angles(math.rad(p[8]), math.rad(p[9]), math.rad(p[10]))
		inst.Color = Color3.fromRGB(p[11], p[12], p[13])
		inst.Material = Enum.Material[p[14]]
		inst.Transparency = p[16]
		-- leaves/flowers don't block players, trunks/fences/rocks do
		local big = inst.Size.X > 2.5 or inst.Size.Y > 2.5
		inst.CanCollide = solid and (kind ~= "E" or SOLID_ROUND[prefix] == true) and big
		if ALL_SOLID[prefix] then
			inst.CanCollide = true
		end
		inst.CanQuery = false
		inst.CanTouch = false
		-- fully transparent parts are collision helpers (e.g. inside the igloo dome)
		inst.CastShadow = not isCloud and p[14] ~= "Neon" and p[16] < 0.99
		if kind == "E" then
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = inst
		end
		if p[14] == "Neon" and not neonPart then
			neonPart = inst
		end
		inst.Parent = model
	end
	for _, fx in data.Fx do
		if fx == "lamp" and neonPart then
			local l = Instance.new("PointLight")
			l.Color = Color3.fromRGB(255, 214, 150)
			l.Range = 24
			l.Brightness = 1.4
			l.Shadows = false
			l.Parent = neonPart
		elseif fx == "lava" and neonPart then
			local l = Instance.new("PointLight")
			l.Color = Color3.fromRGB(255, 120, 30)
			l.Range = 18
			l.Brightness = 2
			l.Parent = neonPart
			local e = Instance.new("ParticleEmitter")
			e.Rate = 6
			e.Lifetime = NumberRange.new(1, 2)
			e.Speed = NumberRange.new(1, 3)
			e.Acceleration = Vector3.new(0, 4, 0)
			e.LightEmission = 1
			e.Size = NumberSequence.new(0.6, 0)
			e.Color = ColorSequence.new(Color3.fromRGB(255, 200, 60), Color3.fromRGB(255, 60, 10))
			e.Parent = neonPart
		elseif fx == "geyser" and neonPart then
			local l = Instance.new("PointLight")
			l.Color = Color3.fromRGB(255, 110, 30)
			l.Range = 16
			l.Brightness = 2
			l.Parent = neonPart
			local e = Instance.new("ParticleEmitter")
			e.Rate = 10
			e.Lifetime = NumberRange.new(1.2, 2)
			e.Speed = NumberRange.new(9, 14)
			e.SpreadAngle = Vector2.new(14, 14)
			e.Acceleration = Vector3.new(0, -14, 0)
			e.LightEmission = 1
			e.Size = NumberSequence.new(0.5, 0.1)
			e.Color = ColorSequence.new(Color3.fromRGB(255, 220, 80), Color3.fromRGB(255, 70, 15))
			e.Parent = neonPart
		end
	end
	model.WorldPivot = CFrame.new()
	return model
end

local scaleWarned = false
local function placeProp(template: Model, parent: Instance, cf: CFrame, scale: number)
	local m = template:Clone()
	if math.abs(scale - 1) > 0.01 then
		local ok, err = pcall(m.ScaleTo, m, scale)
		if not ok and not scaleWarned then
			scaleWarned = true
			warn("[World] Model:ScaleTo failed, props stay unscaled: " .. tostring(err))
		end
	end
	m:PivotTo(cf)
	m.Parent = parent
	return m
end

----------------------------------------------------------------------
-- Zone arches
----------------------------------------------------------------------
local function arch(parent: Instance, z: number, title: string, color: Color3)
	local wood = Color3.fromRGB(122, 80, 48)
	for _, x in { -14, 14 } do
		part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(17, 2.2, 2.2), CFrame = CFrame.new(x, 8.5, z) * CFrame.Angles(0, 0, math.rad(90)), Color = wood, Material = Enum.Material.Wood }, parent)
		part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(1.2, 3, 3), CFrame = CFrame.new(x, 0.6, z) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(140, 140, 150), Material = Enum.Material.Cobblestone }, parent)
		local lantern = part({ Size = Vector3.new(1, 1.3, 1), Position = Vector3.new(x, 13.5, z - 1.6), Color = Color3.fromRGB(255, 214, 140), Material = Enum.Material.Neon }, parent)
		local l = Instance.new("PointLight")
		l.Color = Color3.fromRGB(255, 214, 150)
		l.Range = 18
		l.Parent = lantern
	end
	part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(32, 1.8, 1.8), CFrame = CFrame.new(0, 17, z), Color = wood, Material = Enum.Material.Wood }, parent)
	local board = part({ Name = "ZoneSign", Size = Vector3.new(24, 5, 0.6), Position = Vector3.new(0, 14.2, z), Color = color, Material = Enum.Material.WoodPlanks }, parent)
	part({ Size = Vector3.new(25, 5.8, 0.4), Position = Vector3.new(0, 14.2, z + 0.1), Color = Color3.fromRGB(70, 45, 28), Material = Enum.Material.Wood }, parent)
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
		textOn(board, face, title, Color3.fromRGB(255, 240, 200))
	end
	for _, x in { -6, 6 } do
		part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(2.6, 0.12, 0.12), CFrame = CFrame.new(x, 16.1, z) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(60, 50, 40) }, parent)
	end
end

----------------------------------------------------------------------
-- Signpost near the ranch exit: one arrow board per zone (pointing +Z) and one back to the ranches.
-- Mirrored by hand in tools/preview/world.js.
----------------------------------------------------------------------
local function signpost(parent: Instance, origin: CFrame, entries: { { text: string, color: Color3, back: boolean? } })
	local wood = Color3.fromRGB(122, 80, 48)
	local function at(x: number, y: number, z: number, rx: number?, ry: number?, rz: number?): CFrame
		return origin * CFrame.new(x, y, z) * CFrame.Angles(math.rad(rx or 0), math.rad(ry or 0), math.rad(rz or 0))
	end
	local top = 2.2 + #entries * 1.3
	part({ Name = "SignpostPole", Shape = Enum.PartType.Cylinder, Size = Vector3.new(top + 0.6, 0.7, 0.7), CFrame = at(0, (top + 0.6) / 2, 0, 0, 0, 90), Color = wood, Material = Enum.Material.Wood }, parent)
	part({ Size = Vector3.new(1, 0.5, 1), CFrame = at(0, top + 0.85, 0, 0, 45, 0), Color = Color3.fromRGB(90, 58, 34), Material = Enum.Material.Wood }, parent)
	for i, entry in entries do
		local y = top - 0.4 - (i - 1) * 1.3
		local dir = entry.back and -1 or 1
		local board = part({ Name = "SignBoard", Size = Vector3.new(0.3, 1.1, 5.6), CFrame = at(-0.55, y, dir * 2.1), Color = entry.color, Material = Enum.Material.WoodPlanks }, parent)
		-- arrow tip: two wedges (sloped faces meet at the point)
		local tipZ = dir * (2.1 + 2.8 + 0.4)
		local wedgeProps = { Class = "WedgePart", Size = Vector3.new(0.3, 0.55, 0.8), Color = entry.color, Material = Enum.Material.WoodPlanks }
		local upper = table.clone(wedgeProps)
		upper.CFrame = entry.back and at(-0.55, y + 0.275, tipZ) or at(-0.55, y + 0.275, tipZ, 0, 180, 0)
		part(upper, parent)
		local lower = table.clone(wedgeProps)
		lower.CFrame = entry.back and at(-0.55, y - 0.275, tipZ, 0, 0, 180) or at(-0.55, y - 0.275, tipZ, 180, 0, 0)
		part(lower, parent)
		for _, face in { Enum.NormalId.Left, Enum.NormalId.Right } do
			textOn(board, face, entry.text, Color3.fromRGB(255, 248, 225), 50)
		end
	end
end

----------------------------------------------------------------------
-- Ambient particles: big invisible, non-colliding, non-queryable parts covering each zone
-- (butterflies in the meadow, sand dust in the desert, embers + lava haze in the volcano zone,
-- falling snow in Frosty Peaks, the volcano plume).
-- Rates are modest for phones; Roblox also scales particle counts down on low graphics quality.
----------------------------------------------------------------------
-- built-in particle texture that ships with every Roblox client (the default Smoke puff)
local SOFT_TEXTURE = "rbxasset://textures/particles/smoke_main.dds"

local function emitter(parent: Instance, props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	for k, v in props do
		local ok = pcall(function()
			(e :: any)[k] = v
		end)
		if not ok then
			warn("[World] ParticleEmitter." .. k .. " could not be set")
		end
	end
	e.Parent = parent
	return e
end

local function seq(points: { { number } }): NumberSequence
	local kps = {}
	for _, pt in points do
		table.insert(kps, NumberSequenceKeypoint.new(pt[1], pt[2], pt[3] or 0))
	end
	return NumberSequence.new(kps)
end

local function flapSequence(): NumberSequence
	-- squash back and forth over the lifetime (max 20 keypoints) so the sprite flutters like wings
	local kps = {}
	for i = 0, 19 do
		table.insert(kps, NumberSequenceKeypoint.new(i / 19, (i % 2 == 0) and 1.4 or -0.4))
	end
	return NumberSequence.new(kps)
end

local function buildAmbientVolume(parent: Instance, a: { any })
	local kind = a[1] :: string
	local rate = a[8] :: number
	local vol = part({
		Name = "Ambient_" .. kind,
		Size = Vector3.new(a[5], a[6], a[7]),
		Position = Vector3.new(a[2], a[3], a[4]),
		Transparency = 1,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		CastShadow = false,
	}, parent)
	local fade = seq({ { 0, 1 }, { 0.12, 0.1 }, { 0.82, 0.1 }, { 1, 1 } })
	-- emit from anywhere inside the box (the default, set explicitly; guarded in case an enum is missing)
	local volumeShape: { [string]: any } = {}
	pcall(function()
		volumeShape.Shape = Enum.ParticleEmitterShape.Box
		volumeShape.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	end)
	local function withShape(props: { [string]: any }): { [string]: any }
		for k, v in volumeShape do
			props[k] = v
		end
		return props
	end

	if kind == "snow" then
		emitter(vol, withShape({
			-- the soft round puff that ships with the client reads as a flake (the default sparkle is a star)
			Texture = SOFT_TEXTURE,
			Rate = rate,
			Lifetime = NumberRange.new(7, 9),
			Speed = NumberRange.new(3, 4.5),
			EmissionDirection = Enum.NormalId.Bottom,
			SpreadAngle = Vector2.new(12, 12),
			Acceleration = Vector3.new(0.5, -0.2, 0.25),
			Size = seq({ { 0, 0.5, 0.15 }, { 1, 0.5, 0.15 } }),
			Transparency = seq({ { 0, 1 }, { 0.06, 0.05 }, { 0.9, 0.1 }, { 1, 1 } }),
			Color = ColorSequence.new(Color3.fromRGB(255, 255, 255)),
			LightEmission = 0.35,
			LightInfluence = 0.4,
			Rotation = NumberRange.new(0, 360),
			RotSpeed = NumberRange.new(-50, 50),
		}))
	elseif kind == "dust" then
		-- desert: sand motes drifting across the dunes
		emitter(vol, withShape({
			Texture = SOFT_TEXTURE,
			Rate = rate,
			Lifetime = NumberRange.new(5, 8),
			Speed = NumberRange.new(2, 4),
			EmissionDirection = Enum.NormalId.Right,
			SpreadAngle = Vector2.new(25, 10),
			Acceleration = Vector3.new(0.4, 0.15, 0),
			Size = seq({ { 0, 0.35, 0.15 }, { 1, 0.9, 0.3 } }),
			Transparency = seq({ { 0, 1 }, { 0.2, 0.55 }, { 0.8, 0.65 }, { 1, 1 } }),
			Color = ColorSequence.new(Color3.fromRGB(240, 214, 160)),
			LightEmission = 0,
			LightInfluence = 1,
			Rotation = NumberRange.new(0, 360),
			RotSpeed = NumberRange.new(-20, 20),
		}))
	elseif kind == "haze" then
		-- faint warm puffs rising off the lava river: a cheap stand-in for heat shimmer
		emitter(vol, withShape({
			Texture = SOFT_TEXTURE,
			Rate = rate,
			Lifetime = NumberRange.new(2.5, 4),
			Speed = NumberRange.new(1, 2),
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(15, 15),
			Acceleration = Vector3.new(0, 0.8, 0),
			Size = seq({ { 0, 2.5, 0.5 }, { 1, 7 } }),
			Transparency = seq({ { 0, 1 }, { 0.25, 0.9 }, { 1, 1 } }),
			Color = ColorSequence.new(Color3.fromRGB(255, 160, 90)),
			LightEmission = 0.25,
			LightInfluence = 0.3,
			Rotation = NumberRange.new(0, 360),
			RotSpeed = NumberRange.new(-15, 15),
		}))
	elseif kind == "butterflies" then
		local colors = { Color3.fromRGB(255, 120, 195), Color3.fromRGB(255, 214, 70), Color3.fromRGB(125, 195, 255) }
		for _, c in colors do
			emitter(vol, withShape({
				Rate = rate / #colors,
				Lifetime = NumberRange.new(5, 7),
				Speed = NumberRange.new(1.2, 2.6),
				EmissionDirection = Enum.NormalId.Top,
				SpreadAngle = Vector2.new(180, 180),
				Acceleration = Vector3.new(0, 0.12, 0),
				Size = seq({ { 0, 0.6, 0.12 }, { 1, 0.6, 0.12 } }),
				Squash = flapSequence(),
				Transparency = fade,
				Color = ColorSequence.new(c),
				LightEmission = 0.25,
				LightInfluence = 0.8,
				Rotation = NumberRange.new(-25, 25),
				RotSpeed = NumberRange.new(-35, 35),
			}))
		end
	elseif kind == "embers" then
		emitter(vol, withShape({
			Rate = rate,
			Lifetime = NumberRange.new(2.5, 4.5),
			Speed = NumberRange.new(1.5, 4),
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(30, 30),
			Acceleration = Vector3.new(0.6, 1.4, 0),
			Size = seq({ { 0, 0.34, 0.1 }, { 1, 0 } }),
			Transparency = seq({ { 0, 0.1 }, { 0.75, 0.3 }, { 1, 1 } }),
			Color = ColorSequence.new(Color3.fromRGB(255, 220, 90), Color3.fromRGB(255, 70, 20)),
			LightEmission = 1,
			LightInfluence = 0,
			RotSpeed = NumberRange.new(-90, 90),
		}))
	elseif kind == "plume" then
		-- volcano crater: smoke column, fire glow and lava sparks
		local smoke = Instance.new("Smoke")
		smoke.Color = Color3.fromRGB(72, 64, 78)
		smoke.Opacity = 0.22
		smoke.RiseVelocity = 14
		smoke.Size = 30
		smoke.Parent = vol
		local fire = Instance.new("Fire")
		fire.Size = 24
		fire.Heat = 18
		fire.Color = Color3.fromRGB(255, 110, 30)
		fire.SecondaryColor = Color3.fromRGB(255, 205, 70)
		fire.Parent = vol
		local light = Instance.new("PointLight")
		light.Color = Color3.fromRGB(255, 120, 40)
		light.Range = 60
		light.Brightness = 3
		light.Shadows = false
		light.Parent = vol
		emitter(vol, {
			Rate = 10 * rate,
			Lifetime = NumberRange.new(2.5, 3.5),
			Speed = NumberRange.new(18, 30),
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(24, 24),
			Acceleration = Vector3.new(0, -16, 0),
			Size = seq({ { 0, 1.3, 0.3 }, { 1, 0.3 } }),
			Color = ColorSequence.new(Color3.fromRGB(255, 220, 90), Color3.fromRGB(255, 60, 15)),
			LightEmission = 1,
			LightInfluence = 0,
		})
	end
end

local function buildAmbient(map: Instance)
	local folder = Instance.new("Folder")
	folder.Name = "Ambient"
	folder.Parent = map
	for _, a in WorldData.Ambient or {} do
		local ok, err = pcall(buildAmbientVolume, folder, a)
		if not ok then
			warn("[World] ambient " .. tostring(a[1]) .. " failed: " .. tostring(err))
		end
	end
end

----------------------------------------------------------------------
-- Build
----------------------------------------------------------------------
function WorldBuilder.Build()
	-- Cosmetic steps are guarded: a failure there only warns, so the functional pieces below
	-- (plots, pads, signs, gates, walls) are always built.
	local okLight, errLight = pcall(setupLighting)
	if not okLight then
		warn("[World] lighting setup failed: " .. tostring(errLight))
	end
	buildTerrain()

	local map = Instance.new("Folder")
	map.Name = "Map"
	map.Parent = workspace

	local creatures = Instance.new("Folder")
	creatures.Name = "Creatures"
	creatures.Parent = workspace

	-- decoration
	local deco = Instance.new("Folder")
	deco.Name = "Decorations"
	deco.Parent = map
	local templates: { [string]: Model } = {}
	for name, data in WorldData.Templates do
		local ok, res = pcall(buildTemplate, name, data)
		if ok then
			templates[name] = res
		else
			warn("[World] template " .. name .. " failed: " .. tostring(res))
		end
	end
	local placeFailed = 0
	for i, pl in WorldData.Place do
		local t = templates[pl[1]]
		if t then
			local ok = pcall(placeProp, t, deco, CFrame.new(pl[2], pl[3], pl[4]) * CFrame.Angles(0, math.rad(pl[5]), 0), pl[6])
			if not ok then
				placeFailed += 1
			end
		end
		if i % 60 == 0 then
			task.wait() -- don't freeze the server while building
		end
	end
	if placeFailed > 0 then
		warn("[World] " .. placeFailed .. " decoration props failed to place")
	end

	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.Position = Vector3.new(0, 0.5, -75)
	spawn.Duration = 0
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Parent = map

	-- zone arches + gates
	local gates = Instance.new("Folder")
	gates.Name = "Gates"
	gates.Parent = map
	local arches = Instance.new("Folder")
	arches.Name = "Arches"
	arches.Parent = map
	local w = Config.MapHalfWidth
	local zones = {}
	local archColors = { Color3.fromRGB(90, 170, 70), Color3.fromRGB(215, 150, 70), Color3.fromRGB(150, 60, 200), Color3.fromRGB(95, 175, 230) }
	for _, z in Config.Zones do
		local title = z.Name .. (z.Requirement > 1 and ("  -  Power " .. z.Requirement) or "")
		-- decorative: a failure here must never skip the gate below
		local okArch, errArch = pcall(arch, arches, z.ZMin, title, archColors[z.Id] or archColors[1])
		if not okArch then
			warn("[World] arch for zone " .. tostring(z.Id) .. " failed: " .. tostring(errArch))
		end
		if z.Requirement > 1 then
			local gate = part({
				Name = "Gate" .. z.Id,
				Size = Vector3.new(w * 2, 40, 1),
				Position = Vector3.new(0, 20, z.ZMin - 2),
				Color = Color3.fromRGB(255, 60, 60),
				Material = Enum.Material.ForceField,
				Transparency = 0.3,
				CanCollide = true,
				CastShadow = false,
			}, gates)
			gate:SetAttribute("Requirement", z.Requirement)
			for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
				local sg = Instance.new("SurfaceGui")
				sg.Face = face
				sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
				sg.PixelsPerStud = 10
				sg.LightInfluence = 0
				sg.Parent = gate
				local l = Instance.new("TextLabel")
				l.Name = "Label"
				l.Size = UDim2.new(0.5, 0, 0, 60)
				l.Position = UDim2.new(0.25, 0, 0, 90)
				l.BackgroundTransparency = 1
				l.Font = Enum.Font.FredokaOne
				l.TextScaled = true
				l.TextColor3 = Color3.new(1, 1, 1)
				l.TextStrokeTransparency = 0
				l.Text = "LOCKED - Lasso Power " .. z.Requirement .. " needed"
				l.Parent = sg
			end
		end
		table.insert(zones, z)
	end

	-- signpost(s) near the ranch exit pointing to every zone
	local signs = Instance.new("Folder")
	signs.Name = "Signposts"
	signs.Parent = map
	for _, sp in WorldData.Signposts or {} do
		local entries = {}
		for _, z in Config.Zones do
			table.insert(entries, { text = z.Name, color = archColors[z.Id] or archColors[1] })
		end
		table.insert(entries, { text = "Ranches", color = Color3.fromRGB(200, 70, 60), back = true })
		local ok, err = pcall(signpost, signs, CFrame.new(sp[1], sp[2], sp[3]) * CFrame.Angles(0, math.rad(sp[4]), 0), entries)
		if not ok then
			warn("[World] signpost failed: " .. tostring(err))
		end
	end

	-- ambient particles (butterflies, dust, embers, haze, snow, volcano plume)
	buildAmbient(map)

	-- invisible walls
	local zMax = Config.Zones[#Config.Zones].ZMax
	local baseZMin = -150
	local walls = Instance.new("Folder")
	walls.Name = "Walls"
	walls.Parent = map
	local totalLen = zMax - baseZMin
	local midZ = (zMax + baseZMin) / 2
	for _, x in { -w - 1, w + 1 } do
		part({ Size = Vector3.new(2, 120, totalLen), Position = Vector3.new(x, 50, midZ), Transparency = 1, CastShadow = false }, walls)
	end
	for _, z in { baseZMin - 1, zMax + 1 } do
		part({ Size = Vector3.new(w * 2 + 4, 120, 2), Position = Vector3.new(0, 50, z), Transparency = 1, CastShadow = false }, walls)
	end

	-- ranch plots
	local plotsFolder = Instance.new("Folder")
	plotsFolder.Name = "Plots"
	plotsFolder.Parent = map
	local plots = {}
	local index = 0
	local stone = Color3.fromRGB(165, 165, 175)
	for _, rz in PLOT_ROWS do
		for _, rx in PLOT_X do
			index += 1
			local center = Vector3.new(rx, 0, rz)
			local folder = Instance.new("Model")
			folder.Name = "Plot" .. index
			folder.Parent = plotsFolder

			local base = part({
				Name = "Base",
				Size = Vector3.new(PLOT_SIZE, 1.2, PLOT_SIZE),
				Position = center,
				Color = Color3.fromRGB(128, 214, 92),
				Material = Enum.Material.Grass,
			}, folder)
			-- stone curb
			for _, e in { { 0, 1 }, { 0, -1 }, { 1, 0 }, { -1, 0 } } do
				local alongX = e[1] == 0
				part({
					Size = alongX and Vector3.new(PLOT_SIZE + 1, 1.5, 1) or Vector3.new(1, 1.5, PLOT_SIZE + 1),
					Position = center + Vector3.new(e[1] * (PLOT_SIZE / 2), 0.15, e[2] * (PLOT_SIZE / 2)),
					Color = stone,
					Material = Enum.Material.Cobblestone,
				}, folder)
			end
			-- decoration: fences + barn
			for _, pl in WorldData.PlotProps do
				local t = templates[pl[1]]
				if t then
					placeProp(t, folder, CFrame.new(center + Vector3.new(pl[2], pl[3], pl[4])) * CFrame.Angles(0, math.rad(pl[5]), 0), pl[6])
				end
			end

			-- owner sign at the front edge, facing the path (+Z)
			local wood = Color3.fromRGB(122, 80, 48)
			for _, sx in { -9, 9 } do
				part({ Size = Vector3.new(0.8, 7, 0.8), Position = center + Vector3.new(sx, 3.5 + PLOT_TOP, 26.2), Color = wood, Material = Enum.Material.Wood }, folder)
			end
			local sign = part({ Name = "Sign", Size = Vector3.new(19, 3.6, 0.5), Position = center + Vector3.new(0, 6 + PLOT_TOP, 26.2), Color = Color3.fromRGB(240, 205, 140), Material = Enum.Material.WoodPlanks }, folder)
			part({ Size = Vector3.new(19.6, 4.2, 0.3), Position = center + Vector3.new(0, 6 + PLOT_TOP, 26.0), Color = Color3.fromRGB(110, 70, 40), Material = Enum.Material.Wood }, folder)
			textOn(sign, Enum.NormalId.Back, "Empty Ranch", Color3.fromRGB(255, 250, 235))
			textOn(sign, Enum.NormalId.Front, "Empty Ranch", Color3.fromRGB(255, 250, 235))

			-- slot podiums
			local pads = {}
			local padsFolder = Instance.new("Folder")
			padsFolder.Name = "Pads"
			padsFolder.Parent = folder
			local n = 0
			for _, sz in SLOT_ROWS do
				for _, sx in SLOT_COLS do
					n += 1
					if n > MAX_SLOTS then
						break
					end
					local pos = center + Vector3.new(sx, PLOT_TOP, sz)
					part({
						Shape = Enum.PartType.Cylinder,
						Size = Vector3.new(0.7, 5.6, 5.6),
						CFrame = CFrame.new(pos + Vector3.new(0, 0.35, 0)) * CFrame.Angles(0, 0, math.rad(90)),
						Color = Color3.fromRGB(235, 232, 225),
						Material = Enum.Material.Marble,
					}, padsFolder)
					local pad = part({
						Name = "Pad" .. n,
						Shape = Enum.PartType.Cylinder,
						Size = Vector3.new(0.16, 4.8, 4.8),
						CFrame = CFrame.new(pos + Vector3.new(0, 0.74, 0)) * CFrame.Angles(0, 0, math.rad(90)),
						Color = Color3.fromRGB(150, 150, 150),
						Material = Enum.Material.SmoothPlastic,
						CanCollide = false,
					}, padsFolder)
					table.insert(pads, pad)
				end
			end

			local creatureFolder = Instance.new("Folder")
			creatureFolder.Name = "Brainrots"
			creatureFolder.Parent = folder

			table.insert(plots, {
				Index = index,
				Center = center,
				Size = PLOT_SIZE,
				Model = folder,
				Base = base,
				Sign = sign,
				Pads = pads,
				CreatureFolder = creatureFolder,
				SpawnCFrame = CFrame.lookAt(center + Vector3.new(0, 4, 20), center + Vector3.new(0, 4, 60)),
				Owner = nil,
			})
		end
	end

	return {
		Map = map,
		CreaturesFolder = creatures,
		Zones = zones,
		Plots = plots,
	}
end

return WorldBuilder
