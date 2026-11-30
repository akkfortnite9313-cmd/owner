-- Builds the map: terrain, decoration (from WorldData, designed in tools/design_world.py),
-- ranch plots, zone arches, gates, lighting.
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

-- props that players bump into
local SOLID = { fence = true, barn = true, rock = true, sandrock = true, darkrock = true, log = true, cactus = true, lamp = true, oak = true, pine = true, blossom = true, palm = true, deadtree = true }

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
	for _, op in WorldData.Terrain do
		local kind = op[1]
		if kind == "block" then
			terrain:FillBlock(CFrame.new(op[2], op[3], op[4]), Vector3.new(op[5], op[6], op[7]), Enum.Material[op[8]])
		elseif kind == "ball" then
			terrain:FillBall(Vector3.new(op[2], op[3], op[4]), op[5], Enum.Material[op[6]])
		elseif kind == "cyl" then
			terrain:FillCylinder(CFrame.new(op[2], op[3], op[4]), op[5], op[6], Enum.Material[op[7]])
		end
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
		inst.CanCollide = solid and (kind ~= "E" or prefix == "rock" or prefix == "sandrock" or prefix == "darkrock") and big
		if prefix == "fence" or prefix == "barn" or prefix == "lamp" then
			inst.CanCollide = true
		end
		inst.CanQuery = false
		inst.CanTouch = false
		inst.CastShadow = not isCloud and p[14] ~= "Neon"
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
		end
	end
	model.WorldPivot = CFrame.new()
	return model
end

local function placeProp(template: Model, parent: Instance, cf: CFrame, scale: number)
	local m = template:Clone()
	if math.abs(scale - 1) > 0.01 then
		m:ScaleTo(scale)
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
-- Build
----------------------------------------------------------------------
function WorldBuilder.Build()
	setupLighting()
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
		templates[name] = buildTemplate(name, data)
	end
	for i, pl in WorldData.Place do
		local t = templates[pl[1]]
		if t then
			placeProp(t, deco, CFrame.new(pl[2], pl[3], pl[4]) * CFrame.Angles(0, math.rad(pl[5]), 0), pl[6])
		end
		if i % 60 == 0 then
			task.wait() -- don't freeze the server while building
		end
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
	local archColors = { Color3.fromRGB(90, 170, 70), Color3.fromRGB(215, 150, 70), Color3.fromRGB(150, 60, 200) }
	for _, z in Config.Zones do
		local title = z.Name .. (z.Requirement > 1 and ("  -  Power " .. z.Requirement) or "")
		arch(arches, z.ZMin, title, archColors[z.Id] or archColors[1])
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
