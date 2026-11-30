-- Builds the whole map from code: ranch plots, wild zones, gates, decorations, lighting.
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local WorldBuilder = {}

local PLOT_SIZE = 50
local PLOT_X = { -90, -30, 30, 90 }
local PLOT_ROWS = { -40, -110 }
local SLOT_COLS = { -16, -8, 0, 8, 16 }
local SLOT_ROWS = { 13, 4.5, -4, -12.5 }
local MAX_SLOTS = 20

local rng = Random.new(1337) -- fixed seed = same map every server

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

local function surfaceText(p: BasePart, face: Enum.NormalId, text: string, color: Color3?): TextLabel
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 20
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
	l.Text = text
	l.Parent = sg
	return l
end

local function setupLighting()
	Lighting.ClockTime = 14
	Lighting.Brightness = 2.5
	Lighting.Ambient = Color3.fromRGB(110, 110, 120)
	Lighting.OutdoorAmbient = Color3.fromRGB(150, 150, 160)
	Lighting.GlobalShadows = true
	local atm = Instance.new("Atmosphere")
	atm.Density = 0.28
	atm.Haze = 1
	atm.Color = Color3.fromRGB(200, 220, 255)
	atm.Decay = Color3.fromRGB(120, 140, 200)
	atm.Parent = Lighting
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Name = "GameColor"
	cc.Saturation = 0.2
	cc.Contrast = 0.05
	cc.Parent = Lighting
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.6
	bloom.Size = 30
	bloom.Threshold = 1.5
	bloom.Parent = Lighting
end

local function tree(parent: Instance, pos: Vector3)
	local h = rng:NextNumber(6, 10)
	part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(h, 1.6, 1.6), CFrame = CFrame.new(pos + Vector3.new(0, h / 2, 0)) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(110, 75, 45), Material = Enum.Material.Wood }, parent)
	local d = rng:NextNumber(6, 9)
	part({ Shape = Enum.PartType.Ball, Size = Vector3.new(d, d, d), Position = pos + Vector3.new(0, h + d * 0.3, 0), Color = Color3.fromRGB(70, rng:NextInteger(150, 190), 70), Material = Enum.Material.Grass }, parent)
end

local function cactus(parent: Instance, pos: Vector3)
	local h = rng:NextNumber(5, 9)
	local green = Color3.fromRGB(60, 150, 70)
	part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(h, 1.8, 1.8), CFrame = CFrame.new(pos + Vector3.new(0, h / 2, 0)) * CFrame.Angles(0, 0, math.rad(90)), Color = green }, parent)
	part({ Shape = Enum.PartType.Cylinder, Size = Vector3.new(2.5, 1.2, 1.2), CFrame = CFrame.new(pos + Vector3.new(1.3, h * 0.6, 0)) * CFrame.Angles(0, 0, math.rad(90)), Color = green }, parent)
end

local function rock(parent: Instance, pos: Vector3, color: Color3)
	local s = rng:NextNumber(2, 5)
	part({ Size = Vector3.new(s, s * 0.7, s * 1.2), CFrame = CFrame.new(pos + Vector3.new(0, s * 0.3, 0)) * CFrame.Angles(rng:NextNumber(-0.3, 0.3), rng:NextNumber(0, 6.28), rng:NextNumber(-0.3, 0.3)), Color = color, Material = Enum.Material.Slate }, parent)
end

local function crystal(parent: Instance, pos: Vector3)
	local h = rng:NextNumber(4, 10)
	local colors = { Color3.fromRGB(255, 60, 200), Color3.fromRGB(60, 220, 255), Color3.fromRGB(255, 140, 40) }
	part({ Size = Vector3.new(1.5, h, 1.5), CFrame = CFrame.new(pos + Vector3.new(0, h / 2 - 0.5, 0)) * CFrame.Angles(rng:NextNumber(-0.4, 0.4), rng:NextNumber(0, 6.28), rng:NextNumber(-0.4, 0.4)), Color = colors[rng:NextInteger(1, #colors)], Material = Enum.Material.Neon, CanCollide = false }, parent)
end

local function decorate(zone: any, parent: Instance)
	local w = Config.MapHalfWidth
	local count = 28
	for _ = 1, count do
		-- keep decorations near the edges so the middle stays open for catching
		local x = rng:NextNumber(-w + 4, w - 4)
		if math.abs(x) < 40 then
			x = (x < 0 and -1 or 1) * rng:NextNumber(40, w - 4)
		end
		local z = rng:NextNumber(zone.ZMin + 8, zone.ZMax - 8)
		local pos = Vector3.new(x, 0, z)
		if zone.Id == 1 then
			if rng:NextNumber() < 0.6 then
				tree(parent, pos)
			else
				rock(parent, pos, Color3.fromRGB(140, 140, 150))
			end
		elseif zone.Id == 2 then
			if rng:NextNumber() < 0.6 then
				cactus(parent, pos)
			else
				rock(parent, pos, Color3.fromRGB(200, 150, 90))
			end
		else
			if rng:NextNumber() < 0.6 then
				crystal(parent, pos)
			else
				rock(parent, pos, Color3.fromRGB(40, 30, 50))
			end
		end
	end
	if zone.Id == 3 then
		-- glowing lava rivers
		for i = 1, 3 do
			local z = zone.ZMin + i * (zone.ZMax - zone.ZMin) / 4
			part({ Size = Vector3.new(Config.MapHalfWidth * 2, 0.2, 3), Position = Vector3.new(0, 0.05, z), Color = Color3.fromRGB(255, 90, 20), Material = Enum.Material.Neon, CanCollide = false }, parent)
		end
	end
end

function WorldBuilder.Build()
	setupLighting()

	local map = Instance.new("Folder")
	map.Name = "Map"
	map.Parent = workspace

	local creatures = Instance.new("Folder")
	creatures.Name = "Creatures"
	creatures.Parent = workspace

	local w = Config.MapHalfWidth
	local baseZMin, baseZMax = -150, 10

	-- Ranch area floor
	part({ Name = "BaseFloor", Size = Vector3.new(w * 2 + 20, 2, baseZMax - baseZMin), Position = Vector3.new(0, -1, (baseZMin + baseZMax) / 2), Color = Color3.fromRGB(130, 210, 110), Material = Enum.Material.Grass }, map)

	-- Spawn (players are moved to their ranch right after spawning)
	local spawn = Instance.new("SpawnLocation")
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.Position = Vector3.new(0, 0.5, -75)
	spawn.Duration = 0
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Parent = map

	-- Zones
	local zonesFolder = Instance.new("Folder")
	zonesFolder.Name = "Zones"
	zonesFolder.Parent = map
	local gates = Instance.new("Folder")
	gates.Name = "Gates"
	gates.Parent = map
	local deco = Instance.new("Folder")
	deco.Name = "Decorations"
	deco.Parent = map

	local zones = {}
	for _, z in Config.Zones do
		local len = z.ZMax - z.ZMin
		local floor = part({
			Name = "Zone" .. z.Id,
			Size = Vector3.new(w * 2 + 20, 2, len),
			Position = Vector3.new(0, -1, (z.ZMin + z.ZMax) / 2),
			Color = z.Color,
			Material = Enum.Material[z.Material],
		}, zonesFolder)
		floor:SetAttribute("ZoneId", z.Id)

		-- Entrance arch with the zone name
		local signPos = Vector3.new(0, 16, z.ZMin + 1)
		part({ Size = Vector3.new(2, 18, 2), Position = Vector3.new(-22, 9, z.ZMin + 1), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood }, deco)
		part({ Size = Vector3.new(2, 18, 2), Position = Vector3.new(22, 9, z.ZMin + 1), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood }, deco)
		local sign = part({ Size = Vector3.new(46, 5, 1), Position = signPos, Color = Color3.fromRGB(60, 40, 30), Material = Enum.Material.Wood }, deco)
		local zoneTitle = z.Name .. (z.Requirement > 1 and ("  (Power " .. z.Requirement .. ")") or "")
		surfaceText(sign, Enum.NormalId.Front, zoneTitle, Color3.fromRGB(255, 230, 120))
		surfaceText(sign, Enum.NormalId.Back, zoneTitle, Color3.fromRGB(255, 230, 120))

		if z.Requirement > 1 then
			local gate = part({
				Name = "Gate" .. z.Id,
				Size = Vector3.new(w * 2, 40, 1),
				Position = Vector3.new(0, 20, z.ZMin),
				Color = Color3.fromRGB(255, 60, 60),
				Material = Enum.Material.ForceField,
				Transparency = 0.3,
				CanCollide = true,
			}, gates)
			gate:SetAttribute("Requirement", z.Requirement)
			local text = "LOCKED - Lasso Power " .. z.Requirement .. " needed"
			for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
				local sg = Instance.new("SurfaceGui")
				sg.Face = face
				sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
				sg.PixelsPerStud = 10
				sg.LightInfluence = 0
				sg.Parent = gate
				local l = Instance.new("TextLabel")
				l.Name = "Label"
				l.Size = UDim2.new(1, 0, 0, 60)
				l.Position = UDim2.new(0, 0, 0, 40)
				l.BackgroundTransparency = 1
				l.Font = Enum.Font.FredokaOne
				l.TextScaled = true
				l.TextColor3 = Color3.new(1, 1, 1)
				l.TextStrokeTransparency = 0
				l.Text = text
				l.Parent = sg
			end
		end

		decorate(z, deco)
		table.insert(zones, z)
	end

	-- Invisible walls around everything
	local zMax = Config.Zones[#Config.Zones].ZMax
	local walls = Instance.new("Folder")
	walls.Name = "Walls"
	walls.Parent = map
	local totalLen = zMax - baseZMin
	local midZ = (zMax + baseZMin) / 2
	for _, x in { -w - 1, w + 1 } do
		part({ Size = Vector3.new(2, 80, totalLen), Position = Vector3.new(x, 40, midZ), Transparency = 1 }, walls)
	end
	for _, z in { baseZMin - 1, zMax + 1 } do
		part({ Size = Vector3.new(w * 2 + 4, 80, 2), Position = Vector3.new(0, 40, z), Transparency = 1 }, walls)
	end

	-- Ranch plots
	local plotsFolder = Instance.new("Folder")
	plotsFolder.Name = "Plots"
	plotsFolder.Parent = map
	local plots = {}
	local index = 0
	for _, rz in PLOT_ROWS do
		for _, rx in PLOT_X do
			index += 1
			local center = Vector3.new(rx, 0, rz)
			local folder = Instance.new("Model")
			folder.Name = "Plot" .. index
			folder.Parent = plotsFolder

			local base = part({
				Name = "Base",
				Size = Vector3.new(PLOT_SIZE, 0.4, PLOT_SIZE),
				Position = center + Vector3.new(0, 0.2, 0),
				Color = Color3.fromRGB(190, 150, 100),
				Material = Enum.Material.WoodPlanks,
			}, folder)

			-- fence posts on the corners + back rail
			local fenceColor = Color3.fromRGB(240, 240, 240)
			for _, cx in { -1, 1 } do
				for _, cz in { -1, 1 } do
					part({ Size = Vector3.new(1.2, 5, 1.2), Position = center + Vector3.new(cx * 24.4, 2.5, cz * 24.4), Color = fenceColor }, folder)
				end
			end
			part({ Size = Vector3.new(PLOT_SIZE, 1, 0.6), Position = center + Vector3.new(0, 3, -24.4), Color = fenceColor }, folder)
			part({ Size = Vector3.new(0.6, 1, PLOT_SIZE), Position = center + Vector3.new(-24.4, 3, 0), Color = fenceColor }, folder)
			part({ Size = Vector3.new(0.6, 1, PLOT_SIZE), Position = center + Vector3.new(24.4, 3, 0), Color = fenceColor }, folder)

			-- owner sign (front edge, facing +Z towards the wild)
			local signPost = part({ Size = Vector3.new(1, 8, 1), Position = center + Vector3.new(-14, 4, 24.4), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood }, folder)
			local sign = part({ Name = "Sign", Size = Vector3.new(18, 4, 0.6), Position = signPost.Position + Vector3.new(9, 3, 0), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood }, folder)
			surfaceText(sign, Enum.NormalId.Back, "Empty Ranch", Color3.fromRGB(255, 240, 200))
			surfaceText(sign, Enum.NormalId.Front, "Empty Ranch", Color3.fromRGB(255, 240, 200))

			-- slot pads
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
					local pad = part({
						Name = "Pad" .. n,
						Size = Vector3.new(6, 0.3, 6),
						Position = center + Vector3.new(sx, 0.5, sz - 2),
						Color = Color3.fromRGB(120, 120, 120),
						Material = Enum.Material.SmoothPlastic,
						Transparency = 0.6,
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
				SpawnCFrame = CFrame.lookAt(center + Vector3.new(0, 4, 18), center + Vector3.new(0, 4, 60)),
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
