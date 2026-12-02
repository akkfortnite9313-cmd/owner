-- Builds all on-screen UI in code. Main.client uses the functions returned here.
-- Style: chunky cartoon buttons with a vertical gradient, dark outline and a drop shadow.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local player = Players.LocalPlayer

local Hud = {}

local UIKit = require(script.Parent:WaitForChild("UIKit", 10) :: ModuleScript)

local FONT = UIKit.FONT
local WHITE = UIKit.WHITE
local INK = UIKit.INK
local GOLD = UIKit.GOLD
local C = UIKit.C
local KIND_COLORS = UIKit.KIND_COLORS

local kp = NumberSequenceKeypoint.new

local corner = UIKit.corner
local stroke = UIKit.stroke
local gradient = UIKit.gradient
local label = UIKit.label
local button = UIKit.button
local paint = UIKit.paint
local tween = UIKit.tween
local panel = UIKit.panel
local popIn = UIKit.popIn
local pill = UIKit.pill
local dot = UIKit.dot
local thin = UIKit.thin

-- v4 panels live in their own modules; a broken one must never take the HUD down with it
local function optionalModule(name: string): any
	local ms = script.Parent:FindFirstChild(name) or script.Parent:WaitForChild(name, 2)
	if not (ms and ms:IsA("ModuleScript")) then
		warn("[Hud] " .. name .. " module missing")
		return nil
	end
	local ok, mod = pcall(require, ms)
	if ok and type(mod) == "table" and type(mod.Build) == "function" then
		return mod
	end
	warn("[Hud] " .. name .. " unavailable: " .. tostring(mod))
	return nil
end

----------------------------------------------------------------------
-- Brainrot Index (collection book)
----------------------------------------------------------------------
local ZONE_LOOK = {
	[1] = { Icon = "🌼", Short = "Meadow", Tab = Color3.fromRGB(76, 186, 72), Top = Color3.fromRGB(222, 248, 208), Bottom = Color3.fromRGB(146, 212, 120) },
	[2] = { Icon = "🌵", Short = "Desert", Tab = Color3.fromRGB(232, 156, 48), Top = Color3.fromRGB(255, 242, 206), Bottom = Color3.fromRGB(240, 192, 112) },
	[3] = { Icon = "🌋", Short = "Volcano", Tab = Color3.fromRGB(204, 62, 120), Top = Color3.fromRGB(255, 176, 120), Bottom = Color3.fromRGB(132, 56, 150) },
	[4] = { Icon = "❄️", Short = "Frosty", Tab = Color3.fromRGB(64, 164, 236), Top = Color3.fromRGB(240, 250, 255), Bottom = Color3.fromRGB(160, 208, 246) },
}

local function zoneLook(zone: any): any
	local l = ZONE_LOOK[zone.Id]
	if l then
		return l
	end
	local col = typeof(zone.Color) == "Color3" and zone.Color or C.blue
	return { Icon = "🗺️", Short = tostring(zone.Name), Tab = col, Top = col:Lerp(WHITE, 0.6), Bottom = col }
end

local function zoneById(zoneId: number): any
	for _, z in Config.Zones do
		if z.Id == zoneId then
			return z
		end
	end
	return nil
end

-- creatures per zone, sorted by rarity then income
local ZONE_CREATURES: { [number]: { any } } = {}
for _, def in Config.Creatures do
	local list = ZONE_CREATURES[def.Zone]
	if not list then
		list = {}
		ZONE_CREATURES[def.Zone] = list
	end
	table.insert(list, def)
end
for _, list in ZONE_CREATURES do
	table.sort(list, function(a, b)
		local ra, rb = Config.Rarities[a.Rarity], Config.Rarities[b.Rarity]
		local oa, ob = ra and ra.Order or 0, rb and rb.Order or 0
		if oa ~= ob then
			return oa < ob
		end
		return (a.Income or 0) < (b.Income or 0)
	end)
end

-- Remotes are created by the server; never block the HUD on them.
local getRemote = UIKit.getRemote

-- CreatureBuilder pulls in the big model table: load it the first time the index opens.
local builderMod: any = nil
local builderFailed = false
local function getBuilder(): any
	if builderMod or builderFailed then
		return builderMod
	end
	local shared = ReplicatedStorage:FindFirstChild("Shared")
	local ms = shared and shared:FindFirstChild("CreatureBuilder")
	if not (ms and ms:IsA("ModuleScript")) then
		return nil -- not replicated yet: try again next time instead of giving up for the session
	end
	local ok, mod = pcall(require, ms)
	if ok and type(mod) == "table" and type(mod.Build) == "function" then
		builderMod = mod
	else
		builderFailed = true
		warn("[Hud] CreatureBuilder unavailable: " .. tostring(mod))
	end
	return builderMod
end

-- Index data comes from the save: the server answers GetIndex with an empty book until the profile
-- is loaded, and it sets the IndexBonus attribute (ctx.Sync) once it is. Wait for that first.
local function waitForSave(timeout: number): boolean
	local t0 = os.clock()
	while player:GetAttribute("IndexBonus") == nil do
		if os.clock() - t0 >= timeout then
			return false
		end
		task.wait(0.25)
	end
	return true
end

-- GetIndex result -> { Found = {[id]=true}, Mega = {[id]=true}, Claimed = {[zoneId:number]=true} }
local function normalizeIndex(raw: any): any
	if type(raw) ~= "table" then
		return nil
	end
	local out = { Found = {}, Mega = {}, Claimed = {} }
	if type(raw.Found) == "table" then
		for id, v in raw.Found do
			if v then
				out.Found[tostring(id)] = true
			end
		end
	end
	if type(raw.Mega) == "table" then
		for id, v in raw.Mega do
			if v then
				out.Mega[tostring(id)] = true
			end
		end
	end
	if type(raw.Claimed) == "table" then
		-- the server may send a dense bool array or a {[zoneId]=true} map (number or string keys)
		for z, v in raw.Claimed do
			local n = tonumber(z)
			if v == true and n then
				out.Claimed[n] = true
			end
		end
	end
	return out
end

local FETCH_TIMEOUT = 12 -- seconds to wait for GetIndex
local CARD_W, CARD_H, VP_H = 142, 168, 104
local FOV = 30
local TAN_V = math.tan(math.rad(FOV / 2))
local TAN_H = TAN_V * ((CARD_W - 12) / VP_H)
local ELEV = math.rad(11)
local COS_E, SIN_E = math.cos(ELEV), math.sin(ELEV)
local SPIN_SPEED = 0.65 -- radians per second
local LIGHT_CAM = Vector3.new(0.55, -1, -0.8) -- light comes from the viewer's upper left
local VP_AMBIENT = Color3.fromRGB(165, 165, 178)
local VP_LIGHT = Color3.fromRGB(255, 250, 240)
local SILHOUETTE = Color3.fromRGB(20, 16, 32)
local warnedModel: { [string]: boolean } = {}
local BLACK = Color3.new(0, 0, 0)
local MEGA_TEXT = Color3.fromRGB(255, 226, 100)

local function makeCard(parent: Instance, def: any, order: number, look: any): any
	local rarity = Config.Rarities[def.Rarity]
	local rcol = rarity and rarity.Color or WHITE

	local frame = Instance.new("Frame")
	frame.Name = tostring(def.Id)
	frame.LayoutOrder = order
	corner(frame, 14)
	stroke(frame, 2.5)
	gradient(frame, C.grey)

	local back = Instance.new("Frame")
	back.Name = "Back"
	back.Position = UDim2.fromOffset(6, 6)
	back.Size = UDim2.new(1, -12, 0, VP_H)
	back.BorderSizePixel = 0
	back.BackgroundColor3 = WHITE
	corner(back, 10)
	local bg = Instance.new("UIGradient")
	bg.Rotation = 90
	bg.Color = ColorSequence.new(look.Top, look.Bottom)
	bg.Parent = back
	local bs = stroke(back, 2)
	bs.Transparency = 0.55
	back.Parent = frame

	-- soft floor shadow under the model
	local floor = Instance.new("Frame")
	floor.Name = "Floor"
	floor.AnchorPoint = Vector2.new(0.5, 0.5)
	floor.Position = UDim2.new(0.5, 0, 1, -14)
	floor.Size = UDim2.new(0.62, 0, 0, 14)
	floor.BackgroundColor3 = INK
	floor.BackgroundTransparency = 0.82
	floor.BorderSizePixel = 0
	corner(floor, 7)
	floor.Parent = back

	local vf = Instance.new("ViewportFrame")
	vf.Name = "View"
	vf.BackgroundTransparency = 1
	vf.Position = back.Position
	vf.Size = back.Size
	vf.ZIndex = 2
	vf.Ambient = VP_AMBIENT
	vf.LightColor = VP_LIGHT
	vf.LightDirection = Vector3.new(-1, -1, -1)
	vf.Parent = frame
	local cam = Instance.new("Camera")
	cam.FieldOfView = FOV
	cam.Parent = vf
	vf.CurrentCamera = cam

	local fallback = label(frame, "❔", UDim2.fromOffset(60, 60), UDim2.new(0.5, -30, 0, 6 + VP_H / 2 - 30))
	fallback.ZIndex = 3
	fallback.Visible = false

	local behavior = Config.Behaviors[def.Behavior or "normal"]
	local icon = behavior and behavior.Icon or ""
	local behaviorBadge = dot(frame, icon, WHITE, 28, UDim2.fromOffset(22, 22))
	behaviorBadge.Name = "Behavior"
	behaviorBadge.TextColor3 = WHITE
	gradient(behaviorBadge, Color3.fromRGB(255, 250, 235))

	local megaBadge = pill(frame, "⭐ MEGA", Color3.fromRGB(255, 176, 30), UDim2.fromOffset(62, 22), UDim2.new(1, -9, 0, 9), Vector2.new(1, 0))
	megaBadge.Name = "Mega"
	megaBadge.Visible = false

	local newBadge = pill(frame, "NEW!", C.red, UDim2.fromOffset(48, 22), UDim2.fromOffset(9, VP_H - 18))
	newBadge.Name = "New"
	newBadge.Rotation = -8
	newBadge.Visible = false

	local name = thin(label(frame, "???", UDim2.new(1, -14, 0, 24), UDim2.fromOffset(7, VP_H + 10)), 2)
	name.Name = "CardName"
	name.ZIndex = 3

	local rarityLabel = thin(label(frame, tostring(def.Rarity), UDim2.new(0.55, -8, 0, 20), UDim2.fromOffset(8, VP_H + 36), rcol))
	rarityLabel.Name = "Rarity"
	rarityLabel.TextXAlignment = Enum.TextXAlignment.Left
	rarityLabel.ZIndex = 3
	if def.Rarity == "Secret" then
		local g = Instance.new("UIGradient")
		g.Color = ColorSequence.new(WHITE, Color3.fromRGB(255, 80, 80))
		g.Parent = rarityLabel
	elseif def.Rarity == "Mythic" then
		local g = Instance.new("UIGradient")
		g.Color = ColorSequence.new(Color3.fromRGB(255, 90, 160), Color3.fromRGB(150, 110, 255))
		g.Parent = rarityLabel
	end

	local income = thin(label(frame, "", UDim2.new(0.45, -8, 0, 20), UDim2.new(0.55, 0, 0, VP_H + 36), Color3.fromRGB(90, 230, 110)))
	income.Name = "Income"
	income.TextXAlignment = Enum.TextXAlignment.Right
	income.ZIndex = 3

	local hit = Instance.new("TextButton")
	hit.Name = "Hit"
	hit.BackgroundTransparency = 1
	hit.Size = UDim2.fromScale(1, 1)
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.ZIndex = 6
	hit.Parent = frame

	frame.Parent = parent
	return {
		Def = def,
		Frame = frame,
		Back = back,
		BackGrad = bg,
		Look = look,
		Vf = vf,
		Cam = cam,
		Fallback = fallback,
		BehaviorBadge = behaviorBadge,
		Icon = icon,
		MegaBadge = megaBadge,
		NewBadge = newBadge,
		Name = name,
		Income = income,
		Hit = hit,
		Model = nil :: Model?,
		Center = Vector3.zero,
		Dist = 10,
		Stage = 1,
		Found = false,
	}
end

local function aimCard(card: any, angle: number)
	local d = card.Dist
	local center = card.Center
	local pos = center + Vector3.new(math.sin(angle) * d * COS_E, d * SIN_E, -math.cos(angle) * d * COS_E)
	local cf = CFrame.lookAt(pos, center)
	card.Cam.CFrame = cf
	card.Vf.LightDirection = cf:VectorToWorldSpace(LIGHT_CAM)
end

-- (Re)builds the 3D model inside a card. Returns false when the model is missing.
local function fillModel(card: any, stage: number, angle: number): boolean
	if card.Model then
		card.Model:Destroy()
		card.Model = nil
	end
	card.Stage = stage
	local builder = getBuilder()
	local model: Model? = nil
	if builder then
		local ok, m = pcall(builder.Build, card.Def, "Normal", stage)
		if ok and typeof(m) == "Instance" and m:IsA("Model") then
			model = m
		elseif not ok and not warnedModel[tostring(card.Def.Id)] then
			warnedModel[tostring(card.Def.Id)] = true -- e.g. model not designed yet: card shows a "?"
			warn("[Hud] index model for " .. tostring(card.Def.Id) .. " failed: " .. tostring(m))
		end
	end
	if not model then
		card.Fallback.Visible = true
		return false
	end
	card.Fallback.Visible = false
	-- a ViewportFrame renders parts only: drop what it cannot show
	for _, d in model:GetDescendants() do
		if d:IsA("ParticleEmitter") or d:IsA("Light") or d:IsA("WeldConstraint") or d:IsA("BillboardGui") then
			d:Destroy()
		end
	end
	local root = model.PrimaryPart
	local size = root and root.Size or model:GetExtentsSize()
	card.Center = root and root.Position or model:GetPivot().Position
	local rXZ = math.sqrt(size.X * size.X + size.Z * size.Z) * 0.5
	local dV = (size.Y * 0.5) / TAN_V + rXZ * 0.5
	local dH = rXZ / TAN_H + rXZ * 0.5
	card.Dist = math.max(dV, dH, 2) * 1.06
	model.Parent = card.Vf
	card.Model = model
	aimCard(card, angle)
	return true
end

local function buildIndex(gui: ScreenGui, indexBtn: TextButton, hooks: any): any
	local f = panel(gui, UDim2.fromOffset(660, 480), "📖 BRAINROT INDEX", C.teal)
	f.Name = "IndexPanel"

	-- info row: total progress + income bonus from claimed zones
	local totalLabel = label(f, "", UDim2.new(0.5, -24, 0, 26), UDim2.fromOffset(22, 64), C.teal)
	totalLabel.TextXAlignment = Enum.TextXAlignment.Left
	local bonusLabel = label(f, "", UDim2.new(0.5, -24, 0, 26), UDim2.new(0.5, 2, 0, 64), Color3.fromRGB(60, 190, 80))
	bonusLabel.TextXAlignment = Enum.TextXAlignment.Right

	-- zone tabs
	local tabRow = Instance.new("Frame")
	tabRow.Name = "Tabs"
	tabRow.BackgroundTransparency = 1
	tabRow.Position = UDim2.fromOffset(16, 98)
	tabRow.Size = UDim2.new(1, -32, 0, 46)
	tabRow.Parent = f
	local tabLayout = Instance.new("UIListLayout")
	tabLayout.FillDirection = Enum.FillDirection.Horizontal
	tabLayout.Padding = UDim.new(0, 8)
	tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
	tabLayout.VerticalAlignment = Enum.VerticalAlignment.Bottom -- the selected tab "rises"
	tabLayout.Parent = tabRow
	local tabs: { [number]: any } = {}
	local tabOrder: { number } = {}
	local zoneCount = math.max(#Config.Zones, 1)
	for i, zone in Config.Zones do
		local look = zoneLook(zone)
		local b = button(
			tabRow,
			look.Icon .. " " .. look.Short,
			look.Tab,
			UDim2.new(1 / zoneCount, -8 * (zoneCount - 1) / zoneCount, 1, -6),
			nil,
			12
		)
		local holder = b.Parent :: Frame
		holder.LayoutOrder = i
		local badge = dot(holder, "!", C.red, 22, UDim2.new(1, -4, 0, 3))
		tabs[zone.Id] = { Button = b, Holder = holder, Badge = badge, Look = look, Zone = zone }
		table.insert(tabOrder, zone.Id)
	end

	-- card area
	local well = Instance.new("Frame")
	well.Name = "Well"
	well.Position = UDim2.fromOffset(16, 154)
	well.Size = UDim2.new(1, -32, 1, -154 - 88)
	well.BackgroundColor3 = Color3.fromRGB(236, 204, 156)
	well.BackgroundTransparency = 0.45
	corner(well, 16)
	local ws = stroke(well, 2)
	ws.Transparency = 0.6
	well.Parent = f
	local status = label(well, "Loading...", UDim2.new(1, -40, 0, 34), UDim2.new(0, 20, 0.5, -17), C.teal)
	status.Name = "Status"
	status.ZIndex = 3

	-- footer: progress, reward, claim
	local footer = Instance.new("Frame")
	footer.Name = "Footer"
	footer.Position = UDim2.new(0, 16, 1, -80)
	footer.Size = UDim2.new(1, -32, 0, 66)
	footer.BackgroundColor3 = WHITE
	corner(footer, 14)
	stroke(footer, 2.5)
	footer.Parent = f
	local progLabel = label(footer, "", UDim2.new(0.32, -14, 0, 24), UDim2.fromOffset(14, 7), C.teal)
	progLabel.TextXAlignment = Enum.TextXAlignment.Left
	local progBg = Instance.new("Frame")
	progBg.Position = UDim2.fromOffset(14, 37)
	progBg.Size = UDim2.new(0.32, -14, 0, 18)
	progBg.BackgroundColor3 = Color3.fromRGB(46, 42, 70)
	corner(progBg, 9)
	stroke(progBg, 2)
	progBg.Parent = footer
	local progFill = Instance.new("Frame")
	progFill.Size = UDim2.fromScale(0, 1)
	corner(progFill, 9)
	gradient(progFill, Color3.fromRGB(80, 220, 100))
	progFill.Parent = progBg
	local rewardTitle = thin(label(footer, "🎁 ZONE REWARD", UDim2.new(0.36, -8, 0, 20), UDim2.new(0.34, 0, 0, 7), C.orange), 2)
	rewardTitle.TextXAlignment = Enum.TextXAlignment.Left
	local rewardLabel = thin(label(footer, "", UDim2.new(0.36, -8, 0, 26), UDim2.new(0.34, 0, 0, 31), Color3.fromRGB(96, 92, 120)), 2)
	rewardLabel.TextXAlignment = Enum.TextXAlignment.Left
	local claimBtn = button(footer, "CLAIM!", C.green, UDim2.fromOffset(150, 46), nil, 14)
	local claimHolder = claimBtn.Parent :: Frame
	claimHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	claimHolder.Position = UDim2.new(1, -88, 0.5, -3)
	local CLAIM_SIZE = claimHolder.Size

	-- notification dot on the INDEX menu button
	local menuDot = dot(indexBtn.Parent :: Frame, "!", C.red, 28, UDim2.new(1, -4, 0, 4))

	----------------------------------------------------------------------
	-- state
	----------------------------------------------------------------------
	local data: any = nil -- normalized GetIndex result (cached between opens)
	local session = 0 -- bumps on every open/close; stale async work checks it
	local loaded = false
	local currentTab = tabOrder[1] or 1
	local pages: { [number]: any } = {}
	local cards: { [string]: any } = {}
	local newSeen: { [string]: boolean } = {}
	local claimPending: { [number]: boolean } = {}
	local spinConn: RBXScriptConnection? = nil
	local spinAngle = -0.55
	local spinAcc = 0
	-- phones: 30 Hz rotation is plenty for a slow turntable and halves viewport re-renders
	local spinStep = (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) and (1 / 30) or 0
	local claimTween: Tween? = nil
	local claimPulsing = false
	local dotTween: Tween? = nil
	local lastHint = -math.huge

	local function zoneStatus(zoneId: number): (number, number, boolean, boolean)
		local list = ZONE_CREATURES[zoneId] or {}
		local found = 0
		if data then
			for _, def in list do
				if data.Found[def.Id] then
					found += 1
				end
			end
		end
		local total = #list
		local claimed = data ~= nil and data.Claimed[zoneId] == true
		local claimable = data ~= nil and total > 0 and found >= total and not claimed and Config.IndexRewards[zoneId] ~= nil
		return found, total, claimed, claimable
	end

	local function hint(text: string, kind: string?)
		local now = os.clock()
		if now - lastHint < 1.2 then
			return
		end
		lastHint = now
		if hooks.Toast then
			hooks.Toast(text, kind)
		end
	end

	local function refreshBonus()
		local bonus = tonumber(player:GetAttribute("IndexBonus")) or 0
		bonusLabel.Text = "📈 Index bonus: +" .. math.floor(bonus * 100 + 0.5) .. "% income"
	end

	local function updateHeader()
		local found = 0
		if data then
			for _, def in Config.Creatures do
				if data.Found[def.Id] then
					found += 1
				end
			end
		end
		totalLabel.Text = "📖 " .. found .. "/" .. #Config.Creatures .. " discovered"
		refreshBonus()
	end

	local function updateTabs()
		for zoneId, t in tabs do
			local _, _, claimed, claimable = zoneStatus(zoneId)
			if claimable then
				t.Badge.Text = "!"
				paint(t.Badge, C.red)
				t.Badge.Visible = true
			elseif claimed then
				t.Badge.Text = "✓"
				paint(t.Badge, C.green)
				t.Badge.Visible = true
			else
				t.Badge.Visible = false
			end
		end
	end

	local function updateDot()
		local show = false
		if data then
			for zoneId in tabs do
				local _, _, _, claimable = zoneStatus(zoneId)
				if claimable then
					show = true
					break
				end
			end
		end
		if not f.Visible and next(newSeen) ~= nil then
			show = true
		end
		if show == menuDot.Visible then
			return
		end
		menuDot.Visible = show
		if dotTween then
			dotTween:Cancel()
			dotTween = nil
		end
		menuDot.Size = UDim2.fromOffset(28, 28)
		if show then
			dotTween = tween(
				menuDot,
				TweenInfo.new(0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
				{ Size = UDim2.fromOffset(34, 34) }
			)
		end
	end

	local function setClaimPulse(on: boolean)
		if on == claimPulsing then
			return -- refreshes must not restart (and re-create) the looping tween
		end
		claimPulsing = on
		if claimTween then
			claimTween:Cancel()
			claimTween = nil
		end
		claimHolder.Size = CLAIM_SIZE
		if on then
			claimTween = tween(
				claimHolder,
				TweenInfo.new(0.5, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
				{ Size = UDim2.fromOffset(162, 50) }
			)
		end
	end

	local function updateFooter()
		local found, total, claimed, claimable = zoneStatus(currentTab)
		local reward = Config.IndexRewards[currentTab]
		progLabel.Text = (loaded or data) and (found .. "/" .. total .. " found") or "?/" .. total .. " found"
		progFill.Size = UDim2.fromScale(total > 0 and math.clamp(found / total, 0, 1) or 0, 1)
		paint(progFill, found >= total and total > 0 and Color3.fromRGB(255, 200, 50) or Color3.fromRGB(80, 220, 100))
		if reward then
			local pct = math.floor((reward.IncomeBonus or 0) * 100 + 0.5)
			rewardLabel.Text = Util.Money(reward.Cash or 0) .. (pct > 0 and ("  +  " .. pct .. "% income") or "")
		else
			rewardLabel.Text = "-"
		end
		if claimPending[currentTab] then
			claimBtn.Text = "..."
			paint(claimBtn, C.grey)
			setClaimPulse(false)
		elseif claimed then
			claimBtn.Text = "CLAIMED ✓"
			paint(claimBtn, C.grey)
			setClaimPulse(false)
		elseif claimable then
			claimBtn.Text = "CLAIM!"
			paint(claimBtn, C.green)
			setClaimPulse(f.Visible)
		else
			claimBtn.Text = "🔒 " .. math.max(total - found, 0) .. " left"
			paint(claimBtn, Color3.fromRGB(150, 140, 160))
			setClaimPulse(false)
		end
	end

	local function applyCard(card: any)
		local def = card.Def
		local id = def.Id
		local found = data ~= nil and data.Found[id] == true
		local mega = data ~= nil and data.Mega[id] == true
		card.Found = found
		local vf = card.Vf
		if found then
			local rarity = Config.Rarities[def.Rarity]
			local rcol = rarity and rarity.Color or WHITE
			vf.ImageColor3 = WHITE
			vf.Ambient = VP_AMBIENT
			vf.LightColor = VP_LIGHT
			gradient(card.Frame, rcol:Lerp(WHITE, 0.45))
			card.BackGrad.Color = ColorSequence.new(card.Look.Top, card.Look.Bottom)
			local isMega = card.Stage == 2
			card.Name.Text = (isMega and "⭐ Mega " or "") .. tostring(def.Name)
			card.Name.TextColor3 = isMega and MEGA_TEXT or WHITE
			local inc = (def.Income or 0) * (isMega and (Config.Evolution.MegaIncomeMult or 1) or 1)
			card.Income.Text = Util.Money(inc) .. "/s"
			card.BehaviorBadge.Visible = card.Icon ~= ""
		else
			vf.ImageColor3 = SILHOUETTE
			vf.Ambient = BLACK
			vf.LightColor = BLACK
			gradient(card.Frame, Color3.fromRGB(104, 98, 128))
			card.BackGrad.Color = ColorSequence.new(card.Look.Top:Lerp(WHITE, 0.25), card.Look.Bottom:Lerp(C.grey, 0.35))
			card.Name.Text = "???"
			card.Name.TextColor3 = Color3.fromRGB(205, 205, 215)
			card.Income.Text = "$?/s"
			card.BehaviorBadge.Visible = false
		end
		card.MegaBadge.Visible = found and mega
		if found and mega then
			paint(card.MegaBadge, card.Stage == 2 and Color3.fromRGB(255, 120, 40) or Color3.fromRGB(255, 176, 30))
		end
		card.NewBadge.Visible = found and newSeen[id] == true
	end

	local function refreshAll()
		for _, card in cards do
			applyCard(card)
		end
		updateHeader()
		updateTabs()
		updateFooter()
		updateDot()
	end

	local function onCardClick(card: any)
		local def = card.Def
		if not card.Found then
			local zone = zoneById(def.Zone)
			hint("Catch it in " .. (zone and zone.Name or "the wild") .. " to discover it!", "info")
			return
		end
		if data and data.Mega[def.Id] then
			fillModel(card, card.Stage == 2 and 1 or 2, spinAngle)
			applyCard(card)
		else
			hint("Evolve " .. tostring(def.Name) .. " on your ranch to unlock its MEGA form ✨", "info")
		end
	end

	local function stepSpin(dt: number)
		spinAcc += dt
		if spinAcc < spinStep then
			return
		end
		spinAngle = (spinAngle + spinAcc * SPIN_SPEED) % (2 * math.pi)
		spinAcc = 0
		local page = pages[currentTab]
		if not page then
			return
		end
		local sf = page.Frame
		local top = sf.AbsolutePosition.Y
		local bottom = top + sf.AbsoluteSize.Y
		for _, card in page.List do
			if card.Model then
				-- only cards scrolled into view
				local y = card.Frame.AbsolutePosition.Y
				if y < bottom and y + card.Frame.AbsoluteSize.Y > top then
					aimCard(card, spinAngle)
				end
			end
		end
	end

	local function buildTab(zoneId: number)
		if pages[zoneId] then
			return
		end
		local zone = zoneById(zoneId)
		local look = (tabs[zoneId] and tabs[zoneId].Look) or (zone and zoneLook(zone)) or ZONE_LOOK[1]
		local sf = Instance.new("ScrollingFrame")
		sf.Name = "Page" .. zoneId
		sf.BackgroundTransparency = 1
		sf.BorderSizePixel = 0
		sf.Size = UDim2.fromScale(1, 1)
		sf.CanvasSize = UDim2.new()
		sf.AutomaticCanvasSize = Enum.AutomaticSize.Y
		sf.ScrollingDirection = Enum.ScrollingDirection.Y
		sf.ScrollBarThickness = 8
		sf.ScrollBarImageColor3 = INK
		sf.ScrollBarImageTransparency = 0.35
		sf.ElasticBehavior = Enum.ElasticBehavior.WhenScrollable
		sf.ZIndex = 2
		local pad = Instance.new("UIPadding")
		pad.PaddingTop = UDim.new(0, 9)
		pad.PaddingBottom = UDim.new(0, 12)
		pad.PaddingLeft = UDim.new(0, 8)
		pad.PaddingRight = UDim.new(0, 14)
		pad.Parent = sf
		local grid = Instance.new("UIGridLayout")
		grid.CellSize = UDim2.fromOffset(CARD_W, CARD_H)
		grid.CellPadding = UDim2.fromOffset(10, 10)
		grid.FillDirectionMaxCells = 4
		grid.HorizontalAlignment = Enum.HorizontalAlignment.Center
		grid.SortOrder = Enum.SortOrder.LayoutOrder
		grid.Parent = sf
		sf.Parent = well

		local page = { Frame = sf, List = {} :: { any } }
		pages[zoneId] = page
		for i, def in ZONE_CREATURES[zoneId] or {} do
			local card = makeCard(sf, def, i, look)
			table.insert(page.List, card)
			cards[def.Id] = card
			applyCard(card)
			card.Hit.MouseButton1Click:Connect(function()
				onCardClick(card)
			end)
		end

		-- 3D models: one per frame so opening a tab never hitches on phones
		local my = session
		task.spawn(function()
			for _, card in page.List do
				if my ~= session or not card.Frame.Parent then
					return
				end
				if not card.Model then
					fillModel(card, 1, spinAngle)
					applyCard(card)
				end
				task.wait()
			end
		end)
	end

	local function showStatus()
		if not loaded then
			return
		end
		local list = ZONE_CREATURES[currentTab]
		if not list or #list == 0 then
			status.Text = "No brainrots here yet!"
			status.Visible = true
		else
			status.Visible = false
		end
	end

	local function selectTab(zoneId: number)
		currentTab = zoneId
		for zid, t in tabs do
			local sel = zid == zoneId
			paint(t.Button, sel and t.Look.Tab or t.Look.Tab:Lerp(C.grey, 0.6))
			t.Button.TextColor3 = sel and WHITE or Color3.fromRGB(228, 228, 234)
			t.Holder.Size = UDim2.new(1 / zoneCount, -8 * (zoneCount - 1) / zoneCount, 1, sel and -2 or -8)
		end
		if loaded then
			buildTab(zoneId)
		end
		for zid, page in pages do
			page.Frame.Visible = zid == zoneId
		end
		showStatus()
		updateFooter()
	end

	for zoneId, t in tabs do
		t.Button.MouseButton1Click:Connect(function()
			if currentTab ~= zoneId then
				selectTab(zoneId)
			end
		end)
	end

	local function fetchIndex(): any
		local rf = getRemote("GetIndex", "RemoteFunction")
		if not rf then
			warn("[Hud] GetIndex remote missing")
			return nil
		end
		-- InvokeServer never returns if the server has no OnServerInvoke (e.g. its script broke):
		-- give up after a while so the panel and the CLAIM button can never hang on "..."
		local done = false
		local result: any = nil
		task.spawn(function()
			local ok, res = pcall(function()
				return (rf :: RemoteFunction):InvokeServer()
			end)
			if ok then
				result = normalizeIndex(res)
			else
				warn("[Hud] GetIndex failed: " .. tostring(res))
			end
			done = true
		end)
		local t0 = os.clock()
		while not done do
			if os.clock() - t0 > FETCH_TIMEOUT then
				warn("[Hud] GetIndex timed out")
				return nil
			end
			task.wait(0.05)
		end
		return result
	end

	local function refetchQuiet()
		local fresh = fetchIndex()
		if fresh then
			data = fresh
			refreshAll()
		end
	end

	local function openIndex()
		session += 1
		local my = session
		loaded = false
		status.Text = "Loading..."
		status.Visible = true
		updateHeader()
		updateTabs()
		selectTab(currentTab)
		task.spawn(function()
			waitForSave(10)
			if my ~= session then
				return
			end
			local fresh = fetchIndex()
			if my ~= session then
				return
			end
			if fresh then
				data = fresh
			elseif not data then
				status.Text = "Couldn't load the index. Close it and try again!"
				return
			end
			loaded = true
			getBuilder()
			if my ~= session then
				return
			end
			refreshAll()
			selectTab(currentTab)
			if not spinConn then
				spinConn = RunService.RenderStepped:Connect(stepSpin)
			end
		end)
	end

	local function closeIndex()
		session += 1
		loaded = false
		if spinConn then
			spinConn:Disconnect()
			spinConn = nil
		end
		for _, page in pages do
			page.Frame:Destroy() -- destroys cards, viewports, models and their connections
		end
		table.clear(pages)
		table.clear(cards)
		table.clear(newSeen)
		setClaimPulse(false)
		updateDot()
	end

	f:GetPropertyChangedSignal("Visible"):Connect(function()
		if f.Visible then
			openIndex()
		else
			closeIndex()
		end
	end)

	claimBtn.MouseButton1Click:Connect(function()
		local zoneId = currentTab
		if claimPending[zoneId] then
			return
		end
		if not loaded or not data then
			return -- still loading: zoneStatus would wrongly say "find N more"
		end
		local found, total, claimed, claimable = zoneStatus(zoneId)
		local zone = zoneById(zoneId)
		local zoneName = zone and zone.Name or "this zone"
		if claimed then
			hint(zoneName .. " reward already claimed!", "info")
			return
		end
		if not claimable then
			hint("Find " .. math.max(total - found, 0) .. " more brainrot(s) in " .. zoneName .. " first!", "error")
			return
		end
		claimPending[zoneId] = true
		updateFooter()
		task.spawn(function()
			local remote = getRemote("ClaimIndex", "RemoteEvent")
			local sent = false
			if remote then
				sent = pcall(function()
					(remote :: RemoteEvent):FireServer(zoneId)
				end)
			end
			if sent then
				task.wait(0.8)
			end
			local fresh = fetchIndex()
			claimPending[zoneId] = nil
			if fresh then
				data = fresh
			end
			if data and data.Claimed[zoneId] then
				if hooks.Announce then
					hooks.Announce("ZONE COMPLETE!", GOLD)
				end
			elseif not sent then
				hint("Couldn't claim right now. Try again!", "error")
			end
			refreshAll()
		end)
	end)

	-- live updates: new discoveries and Mega forms, so the dot and open panel stay right
	local function onCaught(creatureId: any)
		if type(creatureId) ~= "string" or not Config.CreatureById[creatureId] then
			return
		end
		if not data then
			task.spawn(refetchQuiet)
			return
		end
		if not data.Found[creatureId] then
			data.Found[creatureId] = true
			newSeen[creatureId] = true
		end
		refreshAll()
	end

	task.spawn(function()
		local caught = getRemote("Caught", "RemoteEvent")
		if caught then
			(caught :: RemoteEvent).OnClientEvent:Connect(onCaught)
		end
	end)
	task.spawn(function()
		local evolved = getRemote("Evolved", "RemoteEvent")
		if evolved then
			(evolved :: RemoteEvent).OnClientEvent:Connect(function(_plotIndex, _slot, creatureId, _mutation, ownerUserId)
				if ownerUserId ~= player.UserId or type(creatureId) ~= "string" then
					return
				end
				if data then
					data.Mega[creatureId] = true
					refreshAll()
				end
			end)
		end
	end)
	-- first fetch in the background (once the save is loaded) so the menu dot can show claimable rewards
	task.spawn(function()
		waitForSave(90)
		task.wait(1)
		if not data then
			refetchQuiet()
		end
	end)

	updateHeader()
	updateTabs()
	selectTab(currentTab)

	return {
		Panel = f,
		RefreshBonus = refreshBonus,
	}
end

----------------------------------------------------------------------
-- Big centre announcement ("CAUGHT!", "MEGA EVOLUTION!")
----------------------------------------------------------------------
local function buildAnnounce(gui: ScreenGui): (string, Color3?) -> ()
	local BASE_POS = UDim2.fromScale(0.5, 0.34)
	local RAYS = 8

	local holder = Instance.new("Frame")
	holder.Name = "Announce"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = BASE_POS
	holder.Size = UDim2.fromOffset(660, 130)
	holder.ZIndex = 20
	holder.Visible = false
	holder.Parent = gui

	local rays: { Frame } = {}
	for i = 1, RAYS do
		local r = Instance.new("Frame")
		r.Name = "Ray"
		r.AnchorPoint = Vector2.new(0.5, 0.5)
		r.Position = UDim2.fromScale(0.5, 0.5)
		r.Size = UDim2.fromOffset(38, 440)
		r.BorderSizePixel = 0
		r.BackgroundColor3 = WHITE
		r.BackgroundTransparency = 1
		r.Rotation = (i - 1) * (180 / RAYS)
		r.ZIndex = 1
		local g = Instance.new("UIGradient")
		g.Rotation = 90
		g.Transparency = NumberSequence.new({ kp(0, 1), kp(0.5, 0.15), kp(1, 1) })
		g.Parent = r
		r.Parent = holder
		rays[i] = r
	end

	local text = Instance.new("TextLabel")
	text.Name = "Text"
	text.BackgroundTransparency = 1
	text.AnchorPoint = Vector2.new(0.5, 0.5)
	text.Position = UDim2.fromScale(0.5, 0.5)
	text.Size = UDim2.fromScale(1, 1)
	text.Font = FONT
	text.TextScaled = true
	text.TextColor3 = WHITE
	text.ZIndex = 3
	text.Parent = holder
	local textStroke = stroke(text, 5, Enum.ApplyStrokeMode.Contextual)
	local textGrad = Instance.new("UIGradient")
	textGrad.Rotation = 90
	textGrad.Parent = text
	local textScale = Instance.new("UIScale")
	textScale.Parent = text

	local queue: { { any } } = {}
	local running = false

	local function playOne(msg: string, color: Color3)
		text.Text = msg
		textGrad.Color = ColorSequence.new(color:Lerp(WHITE, 0.6), color)
		text.TextTransparency = 0
		textStroke.Transparency = 0
		text.Rotation = -10
		textScale.Scale = 0.2
		holder.Position = BASE_POS
		holder.Visible = true
		local rayColor = color:Lerp(WHITE, 0.35)
		for i, r in rays do
			local rot = (i - 1) * (180 / RAYS)
			r.BackgroundColor3 = rayColor
			r.BackgroundTransparency = 1
			r.Rotation = rot
			tween(r, TweenInfo.new(0.25), { BackgroundTransparency = 0.5 })
			tween(r, TweenInfo.new(1.6, Enum.EasingStyle.Linear), { Rotation = rot + 55 })
		end
		local back = Enum.EasingStyle.Back
		local sine = Enum.EasingStyle.Sine
		local out = Enum.EasingDirection.Out
		local inOut = Enum.EasingDirection.InOut
		tween(textScale, TweenInfo.new(0.3, back, out), { Scale = 1 })
		tween(text, TweenInfo.new(0.3, back, out), { Rotation = 5 })
		task.wait(0.3)
		-- wobble
		tween(text, TweenInfo.new(0.16, sine, inOut), { Rotation = -3.5 })
		task.wait(0.16)
		tween(text, TweenInfo.new(0.14, sine, inOut), { Rotation = 2 })
		task.wait(0.14)
		tween(text, TweenInfo.new(0.14, sine, inOut), { Rotation = 0 })
		tween(textScale, TweenInfo.new(0.5, sine, inOut), { Scale = 1.07 })
		task.wait(0.5)
		-- fade out upwards
		local fade = TweenInfo.new(0.38, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		tween(text, fade, { TextTransparency = 1 })
		tween(textStroke, fade, { Transparency = 1 })
		tween(textScale, fade, { Scale = 1.3 })
		tween(holder, fade, { Position = BASE_POS + UDim2.fromOffset(0, -24) })
		for _, r in rays do
			tween(r, fade, { BackgroundTransparency = 1 })
		end
		task.wait(0.4)
		holder.Visible = false
	end

	local function runQueue()
		running = true
		while #queue > 0 do
			local item = table.remove(queue, 1) :: { any }
			local ok, err = pcall(playOne, item[1], item[2])
			if not ok then
				warn("[Hud] announce failed: " .. tostring(err))
				holder.Visible = false
			end
		end
		running = false
	end

	return function(msg: string, color: Color3?)
		if type(msg) ~= "string" or msg == "" then
			return
		end
		if #queue >= 2 then
			return -- never let a burst of events stack up a long backlog
		end
		table.insert(queue, { msg, typeof(color) == "Color3" and color or GOLD })
		if not running then
			task.spawn(runQueue)
		end
	end
end

----------------------------------------------------------------------

function Hud.Build()
	local gui = Instance.new("ScreenGui")
	gui.Name = "LassoHud"
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = player:WaitForChild("PlayerGui")

	-- Cash (top center)
	local CASH_SIZE = UDim2.fromOffset(250, 70)
	local cashBox = Instance.new("Frame")
	cashBox.AnchorPoint = Vector2.new(0.5, 0)
	cashBox.Position = UDim2.new(0.5, 0, 0, 10)
	cashBox.Size = CASH_SIZE
	cashBox.BackgroundTransparency = 1
	cashBox.Parent = gui
	local cashShadow = Instance.new("Frame")
	cashShadow.Size = UDim2.fromScale(1, 1)
	cashShadow.Position = UDim2.fromOffset(0, 5)
	cashShadow.BackgroundColor3 = INK
	corner(cashShadow, 18)
	cashShadow.Parent = cashBox
	local cashBg = Instance.new("Frame")
	cashBg.Size = UDim2.fromScale(1, 1)
	gradient(cashBg, C.green)
	corner(cashBg, 18)
	stroke(cashBg, 3)
	cashBg.Parent = cashBox
	local cashLabel = label(cashBg, "$0", UDim2.new(1, -16, 0.6, 0), UDim2.new(0, 8, 0, 4))
	local incomeLabel = label(cashBg, "+$0/s", UDim2.new(1, -16, 0.32, 0), UDim2.new(0, 8, 0.6, 0), Color3.fromRGB(230, 255, 230))

	-- Event banner (golden hour / luck)
	local banner = label(gui, "", UDim2.fromOffset(380, 30), UDim2.new(0.5, -190, 0, 88), Color3.fromRGB(255, 225, 100))
	banner.Visible = false

	-- Left menu: one column, or two on short (phone) screens (see layoutMenu below)
	local MENU_W, MENU_H, MENU_GAP_X, MENU_GAP_Y = 132, 54, 10, 12
	local menu = Instance.new("Frame")
	menu.Name = "Menu"
	menu.BackgroundTransparency = 1
	menu.AnchorPoint = Vector2.new(0, 0.5)
	menu.Position = UDim2.new(0, 12, 0.47, 0)
	menu.Size = UDim2.fromOffset(MENU_W, 4 * MENU_H + 3 * MENU_GAP_Y)
	menu.Parent = gui
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.fromOffset(MENU_W, MENU_H)
	grid.CellPadding = UDim2.fromOffset(MENU_GAP_X, MENU_GAP_Y)
	grid.FillDirection = Enum.FillDirection.Vertical
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = menu
	local shopBtn = button(menu, "🛒 SHOP", C.orange, UDim2.fromOffset(MENU_W, MENU_H))
	local ranchBtn = button(menu, "🏠 RANCH", C.green, UDim2.fromOffset(MENU_W, MENU_H))
	local indexBtn = button(menu, "📖 INDEX", C.teal, UDim2.fromOffset(MENU_W, MENU_H))
	local travelBtn = button(menu, "🎈 TRAVEL", C.pink, UDim2.fromOffset(MENU_W, MENU_H))
	local rebirthBtn = button(menu, "♻️ REBIRTH", C.purple, UDim2.fromOffset(MENU_W, MENU_H))
	local storeBtn = button(menu, "💎 STORE", C.blue, UDim2.fromOffset(MENU_W, MENU_H))
	for i, b in { shopBtn, ranchBtn, indexBtn, travelBtn, rebirthBtn, storeBtn } do
		(b.Parent :: Frame).LayoutOrder = i
	end
	local anyPaid = false
	for _, id in Config.GamePasses do
		if id ~= 0 then
			anyPaid = true
		end
	end
	for _, id in Config.Products do
		if id ~= 0 then
			anyPaid = true
		end
	end
	;(storeBtn.Parent :: Frame).Visible = anyPaid

	-- Big round action button (bottom right): LASSO / PULL
	-- (holder is centre-anchored so the idle pulse grows evenly around the middle)
	local ACTION_SIZE = UDim2.fromOffset(150, 150)
	local actionBtn = button(gui, "🤠 LASSO", C.orange, ACTION_SIZE, UDim2.new(1, -97, 1, -270), 75)
	local actionHolder = actionBtn.Parent :: Frame
	actionHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	-- right-anchored so it never runs off the screen edge (it used to stick out 18 px)
	local actionHint = label(gui, "", UDim2.fromOffset(220, 24), UDim2.new(1, -8, 1, -378), WHITE)
	actionHint.AnchorPoint = Vector2.new(1, 0)
	local pingRing = Instance.new("Frame")
	pingRing.Name = "Ping"
	pingRing.AnchorPoint = Vector2.new(0.5, 0.5)
	pingRing.Position = UDim2.fromScale(0.5, 0.5)
	pingRing.Size = UDim2.fromScale(1, 1)
	pingRing.BackgroundTransparency = 1
	pingRing.ZIndex = 0
	pingRing.Visible = false
	corner(pingRing, 999)
	local pingStroke = stroke(pingRing, 5)
	pingStroke.Color = Color3.fromRGB(255, 236, 150)
	pingStroke.Transparency = 1
	pingRing.Parent = actionHolder

	-- Carry bar
	local carryFrame = Instance.new("Frame")
	carryFrame.AnchorPoint = Vector2.new(0.5, 1)
	carryFrame.Position = UDim2.new(0.5, 0, 1, -22)
	carryFrame.Size = UDim2.fromOffset(440, 58)
	carryFrame.Visible = false
	gradient(carryFrame, Color3.fromRGB(52, 48, 84))
	corner(carryFrame, 16)
	stroke(carryFrame, 3)
	carryFrame.Parent = gui
	local carryLabel = label(carryFrame, "", UDim2.new(0.66, -10, 1, -14), UDim2.new(0, 12, 0, 7))
	local releaseBtn = button(carryFrame, "Release", C.red, UDim2.new(0.3, 0, 1, -18), UDim2.new(0.68, 0, 0, 6), 12)

	-- Tug minigame
	local TUG_POS = UDim2.new(0.5, 0, 0, 122)
	local TUG_HINT = "TAP! TAP! TAP!"
	local TUG_HINT_COLOR = Color3.fromRGB(255, 227, 107)
	local HEAVY_HINT = "🏋️ HEAVY! It pulls back!"
	local HEAVY_COLOR = Color3.fromRGB(255, 150, 60)
	local tug = Instance.new("Frame")
	tug.AnchorPoint = Vector2.new(0.5, 0)
	tug.Position = TUG_POS
	tug.Size = UDim2.fromOffset(460, 118)
	tug.Visible = false
	gradient(tug, Color3.fromRGB(40, 36, 66))
	corner(tug, 18)
	stroke(tug, 3)
	tug.Parent = gui
	local tugName = label(tug, "", UDim2.new(1, -24, 0, 30), UDim2.new(0, 12, 0, 8))
	local barBg = Instance.new("Frame")
	barBg.Position = UDim2.new(0, 16, 0, 46)
	barBg.Size = UDim2.new(1, -32, 0, 28)
	barBg.BackgroundColor3 = Color3.fromRGB(20, 18, 31)
	corner(barBg, 14)
	local barStroke = stroke(barBg, 2)
	barBg.Parent = tug
	local barFill = Instance.new("Frame")
	barFill.Size = UDim2.fromScale(0.25, 1)
	corner(barFill, 14)
	gradient(barFill, Color3.fromRGB(80, 220, 100))
	barFill.Parent = barBg
	local tugHint = label(tug, TUG_HINT, UDim2.new(1, -24, 0, 28), UDim2.new(0, 12, 0, 80), TUG_HINT_COLOR)
	local yankFlash = Instance.new("Frame")
	yankFlash.Name = "YankFlash"
	yankFlash.Size = UDim2.fromScale(1, 1)
	yankFlash.BackgroundColor3 = Color3.fromRGB(255, 40, 40)
	yankFlash.BackgroundTransparency = 1
	yankFlash.BorderSizePixel = 0
	yankFlash.ZIndex = 5
	corner(yankFlash, 18)
	yankFlash.Parent = tug

	-- Toasts (above panels so index/shop messages stay readable)
	local toasts = Instance.new("Frame")
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(0.5, 1)
	toasts.Position = UDim2.new(0.5, 0, 1, -96)
	toasts.Size = UDim2.fromOffset(540, 260)
	toasts.ZIndex = 6
	toasts.Parent = gui
	local tl = Instance.new("UIListLayout")
	tl.Padding = UDim.new(0, 8)
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.VerticalAlignment = Enum.VerticalAlignment.Bottom
	tl.SortOrder = Enum.SortOrder.LayoutOrder
	tl.Parent = toasts

	-- Shop panel
	local shop = panel(gui, UDim2.fromOffset(540, 390), "🛒 SHOP", C.orange)
	local shopRows = {}
	local icons = { Power = "💪", Range = "🎯", Slots = "🏡" }
	for i, name in Config.UpgradeOrder do
		local u = Config.Upgrades[name]
		local row = Instance.new("Frame")
		row.Position = UDim2.new(0, 16, 0, 70 + (i - 1) * 104)
		row.Size = UDim2.new(1, -32, 0, 92)
		row.BackgroundColor3 = WHITE
		corner(row, 14)
		stroke(row, 2.5)
		row.Parent = shop
		local icon = label(row, icons[name] or "", UDim2.fromOffset(60, 60), UDim2.new(0, 10, 0.5, -30))
		icon.Name = "Icon"
		local title = label(row, u.Display, UDim2.new(0.5, -10, 0.42, 0), UDim2.new(0, 78, 0, 8), Color3.fromRGB(255, 150, 40))
		title.TextXAlignment = Enum.TextXAlignment.Left
		local info = label(row, "", UDim2.new(0.5, -10, 0.34, 0), UDim2.new(0, 78, 0.52, 0), Color3.fromRGB(90, 90, 110))
		info.TextXAlignment = Enum.TextXAlignment.Left
		local buy = button(row, "Buy", C.green, UDim2.new(0.32, 0, 0, 58), UDim2.new(0.66, 0, 0.5, -31))
		shopRows[name] = { Info = info, Buy = buy }
	end

	-- Rebirth panel
	local rebirth = panel(gui, UDim2.fromOffset(480, 330), "♻️ REBIRTH", C.purple)
	local rebirthInfo = label(rebirth, "", UDim2.new(1, -40, 0, 150), UDim2.new(0, 20, 0, 72), Color3.fromRGB(70, 50, 100))
	rebirthInfo.TextWrapped = true
	local rebirthGo = button(rebirth, "REBIRTH", C.purple, UDim2.new(0.5, 0, 0, 60), UDim2.new(0.25, 0, 1, -82))

	-- Store panel (Robux)
	local store = panel(gui, UDim2.fromOffset(460, 350), "💎 STORE", C.blue)
	local storeList = Instance.new("Frame")
	storeList.BackgroundTransparency = 1
	storeList.Position = UDim2.new(0, 22, 0, 74)
	storeList.Size = UDim2.new(1, -44, 1, -90)
	storeList.Parent = store
	local sl = Instance.new("UIListLayout")
	sl.Padding = UDim.new(0, 12)
	sl.Parent = storeList
	local storeItems = {
		{ Kind = "Pass", Key = "DoubleCash", Text = "💰 2x Cash (forever)", Color = C.green },
		{ Kind = "Pass", Key = "SuperLasso", Text = "💪 Super Lasso +50%", Color = C.orange },
		{ Kind = "Product", Key = "LuckBoost", Text = "🍀 Luck Boost 15 min", Color = C.purple },
		{ Kind = "Product", Key = "CashPack", Text = "💵 Cash Pack", Color = C.blue },
	}
	local storeButtons = {}
	for _, item in storeItems do
		local id = item.Kind == "Pass" and Config.GamePasses[item.Key] or Config.Products[item.Key]
		if id ~= 0 then
			local b = button(storeList, item.Text, item.Color, UDim2.new(1, 0, 0, 52))
			table.insert(storeButtons, { Button = b, Kind = item.Kind, Id = id, Key = item.Key })
		end
	end

	-- Index panel (collection book)
	local hooks: any = {}
	local index = buildIndex(gui, indexBtn, hooks)
	local indexPanel = index.Panel :: Frame

	-- v4 panels (each optional: a missing or broken module only loses its own button)
	local actionVisible = true
	hooks.MenuButton = ranchBtn
	hooks.Map = workspace:FindFirstChild("Map")
	hooks.SetActionVisible = function(on: boolean)
		actionVisible = on
	end
	local function buildOptional(name: string): any
		local mod = optionalModule(name)
		if not mod then
			return nil
		end
		local ok, res = pcall(mod.Build, gui, hooks)
		if ok and type(res) == "table" and typeof(res.Panel) == "Instance" then
			return res
		end
		warn("[Hud] " .. name .. ".Build failed: " .. tostring(res))
		return nil
	end
	local ranch = buildOptional("RanchPanel")
	hooks.MenuButton = nil
	local auction = buildOptional("AuctionPanel")
	hooks.AuctionSummary = function(): string?
		return auction and auction.Summary()
	end
	hooks.WatchAuction = function()
		if auction then
			auction.Pin(true)
		end
	end
	local travel = buildOptional("TravelUI")
	-- the auction panel's FLY THERE (watching from the village) takes the balloon with TRAVEL's own checks.
	-- Set only when TRAVEL built: without it FLY THERE falls back to a hint instead of doing nothing
	if travel and travel.Go then
		hooks.FlyTo = function(destination: string)
			travel.Go(destination)
		end
	end
	;(ranchBtn.Parent :: Frame).Visible = ranch ~= nil
	;(travelBtn.Parent :: Frame).Visible = travel ~= nil

	-- "LIVE" on the TRAVEL button while a juicy lot is up and the player is not on the island
	local liveBadge = UIKit.pill(travelBtn.Parent, "LIVE", Color3.fromRGB(232, 48, 64), UDim2.fromOffset(50, 24), UDim2.new(1, 4, 0, -6), Vector2.new(1, 0))
	liveBadge.Name = "Live"
	liveBadge.ZIndex = 6
	liveBadge.Visible = false
	local liveScale = Instance.new("UIScale")
	liveScale.Parent = liveBadge
	local livePulse: Tween? = nil
	local JUICY = { Legendary = true, Mythic = true, Secret = true }
	local function updateLive()
		local s = auction and auction.GetState()
		local show = false
		if travel and s and s.Phase == "lot" and auction.IsFar() then
			local left = s.EndsAt - workspace:GetServerTimeNow()
			show = left > 0 and (JUICY[s.Rarity] == true or s.Stage == 2 or not auction.HasVisited())
		end
		if show == liveBadge.Visible then
			return
		end
		liveBadge.Visible = show
		if livePulse then
			livePulse:Cancel()
			livePulse = nil
		end
		liveScale.Scale = 1
		if show then
			livePulse = tween(liveScale, TweenInfo.new(0.5, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Scale = 1.18 })
		end
	end
	hooks.OnAuctionChanged = updateLive
	local ranchPanel: Frame? = ranch and ranch.Panel
	local travelPanel: Frame? = travel and travel.Panel
	local sellPanel: Frame? = auction and auction.SellPanel

	-- Popup
	local popup = panel(gui, UDim2.fromOffset(460, 300), "", C.green)
	local popupTitle = (popup:FindFirstChild("Header") :: Frame):FindFirstChild("Title") :: TextLabel
	local popupBody = label(popup, "", UDim2.new(1, -40, 0, 130), UDim2.new(0, 20, 0, 72), Color3.fromRGB(60, 60, 80))
	popupBody.TextWrapped = true
	local popupOk = button(popup, "OK!", C.green, UDim2.new(0.4, 0, 0, 56), UDim2.new(0.3, 0, 1, -76))
	local popupQueue = {}
	local function showNextPopup()
		if popup.Visible or #popupQueue == 0 then
			return
		end
		local p = table.remove(popupQueue, 1)
		popupTitle.Text = p[1]
		popupBody.Text = p[2]
		popup.Visible = true
		popIn(popup)
	end
	popupOk.MouseButton1Click:Connect(function()
		popup.Visible = false
	end)
	popup:GetPropertyChangedSignal("Visible"):Connect(function()
		if not popup.Visible then
			task.defer(showNextPopup)
		end
	end)

	-- centre panels: one at a time (the Sky Auction side panel steps aside while one is open)
	local centre: { Frame } = { shop, rebirth, store, indexPanel }
	for _, extra in { ranchPanel, travelPanel, sellPanel } do
		if extra then
			table.insert(centre, extra)
		end
	end
	local function only(f: Frame)
		for _, other in centre do
			if other ~= f then
				other.Visible = false
			end
		end
		f.Visible = not f.Visible
		if f.Visible then
			popIn(f)
		end
	end
	local function anyCentreOpen(): boolean
		for _, f in centre do
			if f.Visible then
				return true
			end
		end
		return false
	end
	for _, f in centre do
		f:GetPropertyChangedSignal("Visible"):Connect(function()
			if auction then
				auction.SetSuppressed(anyCentreOpen())
			end
		end)
	end
	hooks.ShowModal = function(f: Frame)
		if not f.Visible then
			only(f)
		end
	end
	if travelPanel then -- no TRAVEL menu: no hook, so the auction panel falls back to a hint
		hooks.OpenTravel = function()
			if travelPanel and not travelPanel.Visible then
				only(travelPanel)
			end
		end
	end
	shopBtn.MouseButton1Click:Connect(function()
		only(shop)
	end)
	indexBtn.MouseButton1Click:Connect(function()
		only(indexPanel)
	end)
	rebirthBtn.MouseButton1Click:Connect(function()
		only(rebirth)
	end)
	storeBtn.MouseButton1Click:Connect(function()
		only(store)
	end)
	ranchBtn.MouseButton1Click:Connect(function()
		if ranchPanel then
			only(ranchPanel)
		end
	end)
	travelBtn.MouseButton1Click:Connect(function()
		if travelPanel then
			only(travelPanel)
		end
	end)

	-- Big announcements sit above everything else
	local announce = buildAnnounce(gui)

	----------------------------------------------------------------------
	-- API
	----------------------------------------------------------------------
	local api = {
		Gui = gui,
		ActionButton = actionBtn,
		ReleaseButton = releaseBtn,
		ShopRows = shopRows,
		RebirthButton = rebirthGo,
		StoreButtons = storeButtons,
		IndexButton = indexBtn,
		RanchButton = ranchBtn,
		TravelButton = travelBtn,
		Menu = menu,
		RanchPanel = ranchPanel,
		TravelPanel = travelPanel,
		AuctionPanel = auction and auction.Panel,
		SellPanel = sellPanel,
	}

	-- cash box "bump" when money comes in (bigger for sales/rewards than for the income tick)
	local lastCash: number? = nil
	local function cashPop(big: boolean)
		cashBox.Size = CASH_SIZE
		tween(
			cashBox,
			TweenInfo.new(big and 0.12 or 0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, true),
			{ Size = big and UDim2.fromOffset(274, 77) or UDim2.fromOffset(256, 72) }
		)
	end

	function api.Refresh()
		local cash = player:GetAttribute("Cash") or 0
		local income = player:GetAttribute("Income") or 0
		cashLabel.Text = "💰 " .. Util.Money(cash)
		incomeLabel.Text = "+" .. Util.Money(income) .. "/s"
		if lastCash and cash > lastCash then
			cashPop(cash - lastCash > math.max(income * 2, 1))
		end
		lastCash = cash
		for name, row in shopRows do
			local u = Config.Upgrades[name]
			local lvl = player:GetAttribute(name) or u.Start
			local effect
			if name == "Power" then
				effect = "Lv " .. lvl .. "  ·  x" .. string.format("%.2f", Config.PowerMult(lvl)) .. " pull"
			elseif name == "Range" then
				effect = "Lv " .. lvl .. "  ·  " .. Config.RangeStuds(lvl) .. " studs"
			else
				effect = (player:GetAttribute("RanchCount") or 0) .. " / " .. lvl .. " slots used"
			end
			row.Info.Text = effect
			if lvl >= u.Max then
				row.Buy.Text = "MAX"
				paint(row.Buy, C.grey)
			else
				local cost = Config.UpgradeCost(name, lvl)
				row.Buy.Text = Util.Money(cost)
				paint(row.Buy, cash >= cost and C.green or C.red)
			end
		end
		local reb = player:GetAttribute("Rebirths") or 0
		local cost = Config.RebirthCost(reb)
		rebirthInfo.Text = string.format(
			"Rebirths: %d\nCost: %s\nIncome x%s → x%s forever!\n(resets cash, upgrades and ranch)",
			reb, Util.Money(cost), tostring(Config.RebirthMult(reb)), tostring(Config.RebirthMult(reb + 1))
		)
		paint(rebirthGo, cash >= cost and C.purple or C.grey)
		index.RefreshBonus()
	end

	function api.SetBanner(text: string?)
		banner.Visible = text ~= nil and text ~= ""
		banner.Text = text or ""
	end

	function api.SetCarry(name: string?)
		if name and name ~= "" then
			carryLabel.Text = "🏃 " .. name .. " - run home!"
			carryFrame.Visible = true
		else
			carryFrame.Visible = false
		end
	end

	-- idle pulse + "ping" ring on the action button: "lasso" = a target is in range, "pull" = tugging
	local pulseMode = "none"
	local pulseTweens: { Tween } = {}
	local function setPulse(mode: string)
		if mode == pulseMode then
			return
		end
		pulseMode = mode
		for _, t in pulseTweens do
			t:Cancel()
		end
		table.clear(pulseTweens)
		actionHolder.Size = ACTION_SIZE
		pingRing.Visible = false
		pingRing.Size = UDim2.fromScale(1, 1)
		pingStroke.Transparency = 1
		if mode == "none" then
			return
		end
		local period = mode == "pull" and 0.3 or 0.65
		local grow = mode == "pull" and 8 or 10
		table.insert(pulseTweens, tween(
			actionHolder,
			TweenInfo.new(period, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
			{ Size = UDim2.fromOffset(150 + grow, 150 + grow) }
		))
		pingRing.Visible = true
		pingStroke.Transparency = 0.1
		local ringInfo = TweenInfo.new(period * 1.7, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, -1, false)
		table.insert(pulseTweens, tween(pingRing, ringInfo, { Size = UDim2.fromScale(1.5, 1.5) }))
		table.insert(pulseTweens, tween(pingStroke, ringInfo, { Transparency = 1 }))
	end

	-- Main.client calls this every frame: only touch instances when something changed, and
	-- allocate nothing (no string building) on the unchanged path.
	local lastActionText: string? = nil
	local lastActionColor: Color3? = nil
	local lastIsPull = false
	local lastHint: string? = nil
	-- pulse: optional; when nil it is inferred (in-range hint mentions "Tap", or the button says PULL)
	function api.SetAction(text: string, color: Color3, hint: string?, pulse: boolean?)
		if text ~= lastActionText then
			lastActionText = text
			lastIsPull = string.find(tostring(text), "PULL", 1, true) ~= nil
			actionBtn.Text = tostring(text)
		end
		if color ~= lastActionColor and typeof(color) == "Color3" then
			lastActionColor = color
			paint(actionBtn, color)
		end
		local h = hint or ""
		if h ~= lastHint then
			lastHint = h
			actionHint.Text = h
		end
		local isPull = lastIsPull
		local on = pulse
		if on == nil then
			on = isPull or string.find(h, "Tap", 1, true) ~= nil
		end
		setPulse(on and (isPull and "pull" or "lasso") or "none")
	end

	local tugHeavy = false
	local yankToken = 0
	local function resetTugFx()
		yankToken += 1
		tug.Position = TUG_POS
		tug.Rotation = 0
		yankFlash.BackgroundTransparency = 1
		barStroke.Color = INK
		tugHint.Text = tugHeavy and HEAVY_HINT or TUG_HINT
		tugHint.TextColor3 = tugHeavy and HEAVY_COLOR or TUG_HINT_COLOR
	end

	function api.ShowTug(info: any)
		local r = Config.Rarities[info.Rarity]
		tugName.Text = (info.IsSteal and "🦹 STEALING " or "🤠 ") .. tostring(info.Name) .. "  [" .. tostring(info.Rarity) .. "]"
		tugName.TextColor3 = r and r.Color or WHITE
		tugHeavy = info.Behavior == "heavy" and not info.IsSteal
		resetTugFx()
		tug.Visible = true
		popIn(tug)
	end

	local lastBand = ""
	function api.UpdateTug(progress: number)
		barFill.Size = UDim2.fromScale(math.clamp(progress / 100, 0, 1), 1)
		local band = progress > 70 and "g" or (progress > 35 and "y" or "r")
		if band ~= lastBand then
			lastBand = band
			paint(barFill, band == "g" and Color3.fromRGB(80, 220, 100) or (band == "y" and Color3.fromRGB(255, 190, 40) or Color3.fromRGB(235, 70, 70)))
		end
	end

	function api.PunchTug()
		tugHint.Rotation = math.random(-6, 6)
		tug.Size = UDim2.fromOffset(476, 122)
		TweenService:Create(tug, TweenInfo.new(0.08), { Size = UDim2.fromOffset(460, 118) }):Play()
	end

	-- heavy brainrot yanked the rope: red flash + shake
	function api.Yank()
		if not tug.Visible then
			return
		end
		yankToken += 1
		local my = yankToken
		yankFlash.BackgroundTransparency = 0.35
		tween(yankFlash, TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 })
		barStroke.Color = Color3.fromRGB(255, 60, 60)
		tugHint.Text = "💥 YANK! TAP FASTER!"
		tugHint.TextColor3 = Color3.fromRGB(255, 90, 90)
		task.spawn(function()
			local steps = 8
			for i = 1, steps do
				if my ~= yankToken or not tug.Visible then
					return
				end
				local k = 1 - (i - 1) / steps
				tug.Position = TUG_POS + UDim2.fromOffset((math.random() * 2 - 1) * 11 * k, (math.random() * 2 - 1) * 5 * k)
				tug.Rotation = (math.random() * 2 - 1) * 2.2 * k
				task.wait(0.03)
			end
			if my ~= yankToken then
				return
			end
			tug.Position = TUG_POS
			tug.Rotation = 0
			barStroke.Color = INK
			task.wait(0.45)
			if my == yankToken then
				tugHint.Text = tugHeavy and HEAVY_HINT or TUG_HINT
				tugHint.TextColor3 = tugHeavy and HEAVY_COLOR or TUG_HINT_COLOR
			end
		end)
	end

	function api.HideTug()
		tug.Visible = false
		tugHeavy = false
		resetTugFx()
	end

	local toastOrder = 0
	function api.Toast(text: string, kind: string?)
		toastOrder += 1
		local f = Instance.new("Frame")
		f.Size = UDim2.fromOffset(520, 42)
		f.LayoutOrder = toastOrder
		gradient(f, KIND_COLORS[kind or "info"] or KIND_COLORS.info)
		corner(f, 12)
		stroke(f, 3)
		label(f, tostring(text), UDim2.new(1, -20, 1, -10), UDim2.new(0, 10, 0, 5))
		f.Parent = toasts
		popIn(f)
		local items = {}
		for _, c in toasts:GetChildren() do
			if c:IsA("Frame") then
				table.insert(items, c)
			end
		end
		if #items > 4 then
			table.sort(items, function(a, b)
				return a.LayoutOrder < b.LayoutOrder
			end)
			items[1]:Destroy()
		end
		task.delay(3.5, function()
			if f.Parent then
				f:Destroy()
			end
		end)
	end

	function api.Popup(title: string, body: string)
		table.insert(popupQueue, { title, body })
		showNextPopup()
	end

	function api.BigAnnounce(text: string, color: Color3?)
		announce(text, color)
	end

	function api.OpenIndex()
		if not indexPanel.Visible then
			only(indexPanel)
		end
	end

	function api.OpenRanch()
		if ranchPanel and not ranchPanel.Visible then
			only(ranchPanel)
		end
	end

	function api.OpenTravel()
		if travelPanel and not travelPanel.Visible then
			only(travelPanel)
		end
	end

	function api.OpenSell()
		if auction then
			auction.OpenSell()
		end
	end

	-- Effects asks this when a RanchUpgraded for the local player arrives: was it bought from the panel?
	function api.WasRanchPurchase(kind: any, value: any): boolean
		return ranch ~= nil and ranch.WasPurchase(kind, value)
	end

	-- the Sky Auction hall hides the LASSO button (no wild brainrots up there)
	function api.SetActionVisible(on: boolean)
		actionHolder.Visible = on
		actionHint.Visible = on
	end
	hooks.SetActionVisible = function(on: boolean)
		actionVisible = on
		api.SetActionVisible(on)
	end
	api.SetActionVisible(actionVisible)

	hooks.Toast = api.Toast
	hooks.Announce = api.BigAnnounce

	-- The menu as one column, or two on short screens: a phone in landscape (e.g. 800 x 360) has room for
	-- about 330 px of GUI below the top bar, and one column of six buttons would run into the thumbstick.
	local function layoutMenu(viewportY: number, uiScale: number)
		local n = 0
		for _, c in menu:GetChildren() do
			if c:IsA("GuiObject") and c.Visible then
				n += 1
			end
		end
		n = math.max(n, 1)
		local units = viewportY / math.max(uiScale, 0.01) -- screen height in GUI units
		local oneColH = n * MENU_H + (n - 1) * MENU_GAP_Y
		local cols = if viewportY < 560 or units * 0.47 + oneColH / 2 > units * 0.78 then 2 else 1
		local rows = math.ceil(n / cols)
		grid.FillDirectionMaxCells = rows
		menu.Size = UDim2.fromOffset(cols * MENU_W + (cols - 1) * MENU_GAP_X, rows * MENU_H + (rows - 1) * MENU_GAP_Y)
	end

	-- scale everything down on small (phone) screens
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function rescale()
		local cam = workspace.CurrentCamera
		local y = cam and cam.ViewportSize.Y or 0
		local x = cam and cam.ViewportSize.X or 0
		if y <= 1 then
			y = 720 -- camera not ready yet
		end
		if x <= 1 then
			x = 1280
		end
		local s = math.clamp(y / 720, 0.6, 1.2)
		scale.Scale = s
		layoutMenu(y, s)
		local inset = UIKit.guiInsetY()
		-- touch screens: the LASSO button's bottom edge stays above Roblox's jump button (on tablets the jump
		-- button is 120 px at H-210, where the button's usual spot would touch it)
		local lassoY = 270
		if UserInputService.TouchEnabled then
			local j = UIKit.jumpRect(x, y, inset)
			lassoY = math.max(270, math.ceil((y - j.y + 8) / s + 75))
		end
		actionHolder.Position = UDim2.new(1, -97, 1, -lassoY)
		actionHint.Position = UDim2.new(1, -8, 1, -lassoY - 108)
		if auction and auction.Relayout then
			local ok, err = pcall(auction.Relayout, x, y, s, inset)
			if not ok then
				warn("[Hud] auction relayout failed: " .. tostring(err))
			end
		end
		if ranch and ranch.SetShort then
			pcall(ranch.SetShort, y < 560)
		end
	end
	-- CurrentCamera can be nil for a moment or get replaced: never index it blindly (an error
	-- here would abort Hud.Build and leave the whole client without UI)
	local camConn: RBXScriptConnection? = nil
	local function bindCamera()
		if camConn then
			camConn:Disconnect()
			camConn = nil
		end
		local cam = workspace.CurrentCamera
		if cam then
			camConn = cam:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)
		end
		rescale()
	end
	bindCamera()
	workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(bindCamera)

	-- load the big creature model table now, while the loading screen still covers the game,
	-- so the first INDEX open does not hitch
	task.spawn(function()
		if not game:IsLoaded() then
			game.Loaded:Wait()
		end
		task.wait(0.5)
		getBuilder()
	end)

	return api
end

return Hud
