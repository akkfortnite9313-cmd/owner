-- Client-only visual effects (nothing here replicates):
--   blinking eyelids, ranch idle bob/sway, growth bars, floating cash, Tired/Fleeing markers,
--   fireworks (Caught / Evolved), dodge feedback, heavy-tug yank feedback and the lasso throw.
-- v4: ranch-upgrade fireworks, Rainbow paint / podium hue cycling, the "🔨 AUCTION" tag on listed ranch
--   brainrots, and the Sky Auction stage (gavel bangs, NPC paddles, confetti).
-- Phones must stay smooth: one 5 Hz scan does all distance culling, one Heartbeat loop only
-- touches the models the scan marked as near, every Instance is pooled/reused and nothing
-- calls Instance.new inside a per-frame loop.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local Effects = {}

local player = Players.LocalPlayer

----------------------------------------------------------------------
-- Tuning (visual only; game balance lives in Config)
----------------------------------------------------------------------
-- phones/tablets (touch, no keyboard) get a lighter ranch idle budget
local IS_TOUCH = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

local SCAN_INTERVAL = 0.2 -- seconds between distance-culling scans
local BLINK_DIST = 120
local BLINK_TIME = 0.12
local IDLE_DIST = 150
-- Every idle step moves a whole ~100-part welded model, and 8 ranches x 20 slots can all sit within
-- IDLE_DIST of the ranch row, so only the nearest IDLE_MAX models animate (the rest rest on their pads).
local IDLE_MAX = if IS_TOUCH then 14 else 30
local IDLE_KEEP_BONUS = 8 -- studs of hysteresis so models at the cut-off don't flicker in and out
local IDLE_FULL_RATE_DIST = 40 -- closer: animate every frame (30 Hz on touch devices)
local IDLE_MID_DIST = 90 -- closer: ~20 Hz; further (up to IDLE_DIST): ~10 Hz
local IDLE_NEAR_STEP = if IS_TOUCH then 1 / 30 else 0
local IDLE_MID_STEP = 0.05
local IDLE_FAR_STEP = 0.1
local BAR_DIST = 80
-- Legendary+ and Mega brainrots carry a PointLight and 1-4 ParticleEmitters on their Root, and a late-game
-- ranch row can hold well over a hundred of them: only nearby ones emit, only the nearest few glow
-- (a moving light, e.g. on a bobbing ranch model, is costly for the voxel lighting phones use).
local EMIT_DIST = if IS_TOUCH then 60 else 80
local LIGHT_DIST = 70
local LIGHT_MAX = if IS_TOUCH then 6 else 12
local LIGHT_KEEP_BONUS = 6 -- studs of hysteresis at the light cut-offs (rank and LIGHT_DIST)
local EMIT_KEEP_BONUS = 6 -- studs of hysteresis at EMIT_DIST (a bobbing ranch model must not flicker there)
local MARKER_DIST = 120
local CASH_EVERY = 2.5
local CASH_DIST = 140
local CASH_POOL = 4
local FX_DIST = 260 -- other players' evolve fireworks are shown this close
local FX_RIGS = 3
local DODGE_TOAST_EVERY = 3
local DODGE_SOUND_EVERY = 0.25
local THROW_TIME = 0.18 -- lasso loop flight time
local SETTLE_TIME = 0.22 -- loop slides over the target (or drops on a miss)
local RING_SEGMENTS = 10
-- v4
local RAINBOW_DIST = 160 -- Rainbow paint / podiums cycle only this close to the camera
local RAINBOW_STEP = if IS_TOUCH then 0.15 else 0.1 -- seconds between colour steps (<= 10 Hz; phones ~7 Hz)
local RAINBOW_SPEED = 0.12 -- hue turns per second
local LISTED_DIST = 140 -- "🔨 AUCTION" tags on listed ranch brainrots this close
local STAGE_DIST = 220 -- gavel / paddles / stage confetti only this close
local RESEARCH_EVERY = 2 -- seconds between searches for Sky Auction parts that are not there yet
local BANG_TIME = 0.3 -- one gavel bang
local PADDLE_UP = 1.8 -- seconds an NPC paddle stays raised

local GOLD = Color3.fromRGB(255, 210, 60)
local WHITE = Color3.new(1, 1, 1)
local INK = Color3.fromRGB(20, 18, 31)
local BAR_GREEN = Color3.fromRGB(80, 220, 100)
local BAR_GOLD = Color3.fromRGB(255, 200, 50)
local CONFETTI_COLORS = {
	Color3.fromRGB(255, 80, 160),
	Color3.fromRGB(255, 225, 60),
	Color3.fromRGB(70, 210, 255),
	Color3.fromRGB(110, 255, 110),
}
local FIREWORK_COLORS = {
	Color3.fromRGB(255, 90, 90),
	Color3.fromRGB(255, 220, 70),
	Color3.fromRGB(90, 200, 255),
	Color3.fromRGB(190, 110, 255),
	Color3.fromRGB(110, 255, 140),
}

-- built-in sounds that ship with Roblox (a missing one only logs a warning)
local SND_PING = "rbxasset://sounds/electronicpingshort.wav"
local SND_SWOOSH = "rbxasset://sounds/swoosh.wav"
local SND_VICTORY = "rbxasset://sounds/victory.wav"
local SND_BUTTON = "rbxasset://sounds/button.wav"

local kp = NumberSequenceKeypoint.new
local SIN = math.sin
local ABS = math.abs
local RAD = math.rad

----------------------------------------------------------------------
-- State
----------------------------------------------------------------------
local ui: any = nil
local creaturesFolder: Instance? = nil
local map: Instance? = nil
local playerGui: Instance? = nil
local fxFolder: Folder? = nil
local started = false

type Bar = { Gui: BillboardGui, Fill: Frame, Text: TextLabel, Gold: boolean }
type Tag = { Gui: BillboardGui, Tween: Tween }
type Marker = { Gui: BillboardGui, Label: TextLabel, Tween: Tween }

type Rec = {
	Model: Model,
	Root: BasePart?,
	Ranch: boolean,
	Alive: boolean,
	Index: number,
	HalfY: number,
	Dist: number,
	Conns: { RBXScriptConnection },
	-- blink
	Lids: { BasePart },
	LidT: { number },
	CanBlink: boolean,
	Blinking: boolean,
	BlinkEnd: number,
	NextBlink: number,
	Doubled: boolean,
	-- ranch idle
	Origin: CFrame?,
	Feet: CFrame?,
	Idle: boolean,
	IdleAcc: number,
	Phase: number,
	Speed: number,
	BobAmp: number,
	SwayAmp: number,
	-- ranch growth
	Stage: number,
	ReadyAt: number,
	GrowTotal: number,
	OwnerId: number,
	Ready: boolean, -- server flag (Evolve prompt enabled)
	ReadyNow: boolean, -- Stage 1 and grown by server time (set every scan)
	SortKey: number,
	Bar: Bar?,
	BarSec: number,
	-- glow culling (PointLights / ParticleEmitters on the Root)
	Lights: { Light },
	Emitters: { ParticleEmitter },
	EmitOn: boolean,
	LightOn: boolean,
	WantLight: boolean,
	LightKey: number,
	-- wild
	Uid: string?,
	Tired: boolean,
	Fleeing: boolean,
	Marker: Marker?,
	MarkerKind: string,
	-- auction
	Listed: boolean,
	Tag: Tag?,
}

local recs: { Rec } = {}
local recOf: { [Instance]: Rec } = {}
local wildByUid: { [string]: Rec } = {}
local active: { Rec } = {}
local activeN = 0
local idleCand: { Rec } = {} -- reused every scan
local lightCand: { Rec } = {} -- reused every scan
local watchedFolders: { [Instance]: boolean } = {}

local barPool: { Bar } = {}
local markerPool: { Marker } = {}
local tagPool: { Tag } = {}

----------------------------------------------------------------------
-- Small helpers
----------------------------------------------------------------------
local function callUi(name: string, ...: any)
	local f = ui and ui[name]
	if type(f) == "function" then
		local ok, err = pcall(f, ...)
		if not ok then
			warn("[Effects] ui." .. name .. " failed: " .. tostring(err))
		end
	end
end

-- wraps a per-frame function: a few errors are tolerated (warned once), then it switches itself off
-- instead of spamming the log every frame
local function guard(name: string, fn: (...any) -> ()): (...any) -> ()
	local errors = 0
	return function(...)
		if errors >= 5 then
			return
		end
		local ok, err = pcall(fn, ...)
		if not ok then
			errors += 1
			if errors == 1 then
				warn("[Effects] " .. name .. " error: " .. tostring(err))
			elseif errors >= 5 then
				warn("[Effects] " .. name .. " stopped after repeated errors: " .. tostring(err))
			end
		end
	end
end

local function randRange(a: number, b: number): number
	return a + math.random() * (b - a)
end

local function hrp(): BasePart?
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function cameraPos(): Vector3?
	local cam = workspace.CurrentCamera
	return cam and cam.CFrame.Position
end

local function newSound(id: string, volume: number, speed: number?, parent: Instance?): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.PlaybackSpeed = speed or 1
	s.Parent = parent or SoundService
	return s
end

-- 2D (non-positional) sounds for the local player's own feedback
local sndThrow = newSound(SND_SWOOSH, 0.45, 1.15)
local sndDodge = newSound(SND_SWOOSH, 0.6, 1.6)
local sndYank = newSound(SND_SWOOSH, 0.7, 0.6)
local sndYankClick = newSound(SND_BUTTON, 0.4, 0.7)
local sndFanfare = newSound(SND_VICTORY, 0.55, 1)
local sndPing = newSound(SND_PING, 0.6, 1)
local sndPingHigh = newSound(SND_PING, 0.5, 1.5)

local function play(s: Sound, speed: number?)
	if speed then
		s.PlaybackSpeed = speed
	end
	s.TimePosition = 0
	s:Play()
end

local function fxPart(name: string): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Massless = true
	p.Transparency = 1
	p.Size = Vector3.new(0.2, 0.2, 0.2)
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	return p
end

local function newLabel(parent: Instance, text: string): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(1, 1)
	l.Font = Enum.Font.FredokaOne
	l.TextScaled = true
	l.Text = text
	l.TextColor3 = WHITE
	l.TextStrokeColor3 = INK
	l.TextStrokeTransparency = 0
	l.Parent = parent
	return l
end

local function newBillboard(name: string): BillboardGui
	local g = Instance.new("BillboardGui")
	g.Name = name
	g.ResetOnSpawn = false
	g.LightInfluence = 0
	g.AlwaysOnTop = true
	g.Enabled = false
	return g
end

----------------------------------------------------------------------
-- Growth bars (pooled BillboardGuis in PlayerGui, adorned to the ranch model's Root)
----------------------------------------------------------------------
local function paintBar(bar: Bar, gold: boolean)
	if bar.Gold == gold then
		return
	end
	bar.Gold = gold
	bar.Fill.BackgroundColor3 = gold and BAR_GOLD or BAR_GREEN
end

local function newBar(): Bar
	local g = newBillboard("GrowBar")
	-- studs-sized like the name tag above it, so both shrink together with distance
	g.Size = UDim2.new(3.8, 0, 0.62, 0)
	g.MaxDistance = BAR_DIST + 20

	local bg = Instance.new("Frame")
	bg.Name = "Back"
	bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = INK
	bg.BackgroundTransparency = 0.2
	bg.BorderSizePixel = 0
	bg.Parent = g
	local c1 = Instance.new("UICorner")
	c1.CornerRadius = UDim.new(0.5, 0)
	c1.Parent = bg
	local st = Instance.new("UIStroke")
	st.Thickness = 1.5
	st.Color = Color3.fromRGB(255, 255, 255)
	st.Transparency = 0.5
	st.Parent = bg

	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(0, 1)
	fill.BackgroundColor3 = BAR_GREEN
	fill.BorderSizePixel = 0
	fill.ZIndex = 1
	fill.Parent = bg
	local c2 = Instance.new("UICorner")
	c2.CornerRadius = UDim.new(0.5, 0)
	c2.Parent = fill
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90
	grad.Color = ColorSequence.new(Color3.fromRGB(255, 255, 255), Color3.fromRGB(170, 170, 170))
	grad.Parent = fill

	local text = newLabel(bg, "")
	text.ZIndex = 2
	text.Size = UDim2.new(1, -6, 1, -2)
	text.Position = UDim2.fromOffset(3, 1)

	g.Parent = playerGui
	return { Gui = g, Fill = fill, Text = text, Gold = false }
end

local function acquireBar(): Bar
	local n = #barPool
	if n > 0 then
		local b = barPool[n]
		barPool[n] = nil
		return b
	end
	return newBar()
end

local function releaseBar(rec: Rec)
	local bar = rec.Bar
	if bar then
		rec.Bar = nil
		bar.Gui.Enabled = false
		bar.Gui.Adornee = nil
		table.insert(barPool, bar)
	end
end

local function holdHint(): string
	if UserInputService.KeyboardEnabled then
		return "Hold R"
	elseif UserInputService.GamepadEnabled then
		return "Hold Y"
	end
	return "Hold Evolve"
end

local function updateBar(rec: Rec, serverNow: number)
	local root = rec.Root
	if not root then
		return
	end
	local bar = rec.Bar
	if not bar then
		bar = acquireBar()
		rec.Bar = bar
		rec.BarSec = math.huge
		-- just under the name tag (tag bottom sits at HalfY + 0.3)
		bar.Gui.StudsOffset = Vector3.new(0, rec.HalfY - 0.1, 0)
		bar.Gui.Adornee = root
		bar.Gui.Enabled = true
	end
	local remaining = rec.ReadyAt - serverNow
	local ready = rec.ReadyNow
	local sec = if ready then -1 else math.ceil(remaining)
	if sec == rec.BarSec then
		return
	end
	rec.BarSec = sec
	if ready then
		bar.Fill.Size = UDim2.fromScale(1, 1)
		paintBar(bar, true)
		-- the key hint only once the server has enabled the Evolve prompt (its check runs every ~2 s)
		bar.Text.Text = if rec.OwnerId == player.UserId and rec.Ready then "✨ READY! " .. holdHint() else "✨ READY!"
	else
		local total = math.max(rec.GrowTotal, 1)
		bar.Fill.Size = UDim2.fromScale(math.clamp(1 - remaining / total, 0.04, 1), 1)
		paintBar(bar, false)
		bar.Text.Text = "⏳ " .. Util.Time(sec)
	end
end

----------------------------------------------------------------------
-- Tired / Fleeing markers (pooled)
----------------------------------------------------------------------
local function newMarker(): Marker
	local g = newBillboard("BehaviorMarker")
	g.Size = UDim2.new(1.3, 18, 1.3, 18)
	g.MaxDistance = MARKER_DIST + 20
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromScale(1, 1)
	holder.Parent = g
	local l = newLabel(holder, "💦")
	l.TextStrokeTransparency = 1
	local tween = TweenService:Create(
		l,
		TweenInfo.new(0.4, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Position = UDim2.fromScale(0, -0.22) }
	)
	g.Parent = playerGui
	return { Gui = g, Label = l, Tween = tween }
end

local function releaseMarker(rec: Rec)
	local m = rec.Marker
	if m then
		rec.Marker = nil
		rec.MarkerKind = ""
		m.Tween:Pause()
		m.Gui.Enabled = false
		m.Gui.Adornee = nil
		table.insert(markerPool, m)
	end
end

local function setMarker(rec: Rec, kind: string)
	local root = rec.Root
	if not root then
		return
	end
	if rec.Marker and rec.MarkerKind == kind then
		return
	end
	local m = rec.Marker
	if not m then
		local n = #markerPool
		if n > 0 then
			m = markerPool[n]
			markerPool[n] = nil
		else
			m = newMarker()
		end
		rec.Marker = m
	end
	local marker = m :: Marker
	rec.MarkerKind = kind
	marker.Label.Text = if kind == "tired" then "💦" else "💨"
	-- above the name tag (tag top sits at HalfY + 2.9)
	marker.Gui.StudsOffset = Vector3.new(0, rec.HalfY + 3.7, 0)
	marker.Gui.Adornee = root
	marker.Gui.Enabled = true
	marker.Tween:Play()
end

local function refreshMarker(rec: Rec)
	if rec.Ranch or not rec.Alive then
		return
	end
	local kind = if rec.Tired then "tired" elseif rec.Fleeing then "flee" else ""
	if kind ~= "" and rec.Dist < MARKER_DIST then
		setMarker(rec, kind)
	elseif rec.Marker then
		releaseMarker(rec)
	end
end

----------------------------------------------------------------------
-- "🔨 AUCTION" tag over listed ranch brainrots (pooled)
----------------------------------------------------------------------
local function newTag(): Tag
	local g = newBillboard("AuctionTag")
	g.Size = UDim2.new(3.6, 24, 0.9, 8)
	g.MaxDistance = LISTED_DIST + 20
	local holder = Instance.new("Frame")
	holder.Name = "Pill"
	holder.Size = UDim2.fromScale(1, 1)
	holder.BackgroundColor3 = WHITE
	holder.BorderSizePixel = 0
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0.5, 0)
	c.Parent = holder
	local grad = Instance.new("UIGradient")
	grad.Rotation = 90
	grad.Color = ColorSequence.new(Color3.fromRGB(255, 120, 136), Color3.fromRGB(206, 52, 76))
	grad.Parent = holder
	local st = Instance.new("UIStroke")
	st.Thickness = 2
	st.Color = INK
	st.Parent = holder
	holder.Parent = g
	local l = newLabel(holder, "🔨 AUCTION")
	l.Size = UDim2.new(1, -8, 1, -4)
	l.Position = UDim2.fromOffset(4, 2)
	local tween = TweenService:Create(
		holder,
		TweenInfo.new(0.5, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Position = UDim2.fromScale(0, -0.18) }
	)
	g.Parent = playerGui
	return { Gui = g, Tween = tween }
end

local function releaseTag(rec: Rec)
	local t = rec.Tag
	if t then
		rec.Tag = nil
		t.Tween:Pause()
		t.Gui.Enabled = false
		t.Gui.Adornee = nil
		table.insert(tagPool, t)
	end
end

local function showTag(rec: Rec)
	local root = rec.Root
	if not root or rec.Tag then
		return
	end
	local n = #tagPool
	local t: Tag
	if n > 0 then
		t = tagPool[n]
		tagPool[n] = nil
	else
		t = newTag()
	end
	rec.Tag = t
	-- above the name tag (its top sits at HalfY + 2.9)
	t.Gui.StudsOffset = Vector3.new(0, rec.HalfY + 3.7, 0)
	t.Gui.Adornee = root
	t.Gui.Enabled = true
	t.Tween:Play()
end

----------------------------------------------------------------------
-- Blink
----------------------------------------------------------------------
local function setLids(rec: Rec, closed: boolean)
	local lids, lidT = rec.Lids, rec.LidT
	for i = 1, #lids do
		lids[i].Transparency = if closed then lidT[i] else 1
	end
end

local function startBlink(rec: Rec, now: number)
	setLids(rec, true)
	rec.Blinking = true
	rec.BlinkEnd = now + BLINK_TIME
end

local function endBlink(rec: Rec, now: number)
	setLids(rec, false)
	rec.Blinking = false
	if not rec.Doubled and math.random() < 0.15 then
		rec.Doubled = true -- quick double blink now and then
		rec.NextBlink = now + 0.16
	else
		rec.Doubled = false
		rec.NextBlink = now + randRange(2.5, 6)
	end
end

----------------------------------------------------------------------
-- Creature registry (wild + ranch models)
----------------------------------------------------------------------
-- the server never touches these after building the model, so a local Enabled change sticks
local function addGlow(rec: Rec, inst: Instance)
	if inst:IsA("ParticleEmitter") then
		table.insert(rec.Emitters, inst)
		if not rec.EmitOn then
			inst.Enabled = false
		end
	elseif inst:IsA("Light") then
		table.insert(rec.Lights, inst)
		if not rec.LightOn then
			inst.Enabled = false
		end
	end
end

local function setEmit(rec: Rec, on: boolean)
	rec.EmitOn = on
	for _, e in rec.Emitters do
		e.Enabled = on
	end
end

local function setLight(rec: Rec, on: boolean)
	rec.LightOn = on
	for _, l in rec.Lights do
		l.Enabled = on
	end
end

local function findRoot(rec: Rec)
	if rec.Root then
		return
	end
	local model = rec.Model
	local root = model.PrimaryPart or model:FindFirstChild("Root")
	if root and root:IsA("BasePart") then
		rec.Root = root
		rec.HalfY = root.Size.Y / 2
		for _, c in root:GetChildren() do
			addGlow(rec, c)
		end
		table.insert(
			rec.Conns,
			root.ChildAdded:Connect(function(c)
				if rec.Alive then
					addGlow(rec, c)
				end
			end)
		)
		if rec.Ranch then
			-- the server never moves ranch models, so this is the pivot to restore
			local origin = root.CFrame
			rec.Origin = origin
			rec.Feet = origin * CFrame.new(0, -rec.HalfY, 0)
			rec.BobAmp = math.clamp(rec.HalfY * 0.08, 0.05, 0.3)
		end
	end
end

local function addLid(rec: Rec, inst: Instance)
	if inst:IsA("BasePart") and inst:GetAttribute("Lid") == true then
		table.insert(rec.Lids, inst)
		table.insert(rec.LidT, tonumber(inst:GetAttribute("LidTransparency")) or 0)
	end
end

local function register(model: Instance, ranch: boolean)
	if not model:IsA("Model") or recOf[model] then
		return
	end
	local rec: Rec = {
		Model = model,
		Root = nil,
		Ranch = ranch,
		Alive = true,
		Index = 0,
		HalfY = 1,
		Dist = math.huge,
		Conns = {},
		Lids = {},
		LidT = {},
		CanBlink = false,
		Blinking = false,
		BlinkEnd = 0,
		NextBlink = os.clock() + randRange(0.5, 6),
		Doubled = false,
		Origin = nil,
		Feet = nil,
		Idle = false,
		IdleAcc = math.random() * IDLE_FAR_STEP, -- spread far updates over different frames
		Phase = math.random() * 20,
		Speed = randRange(0.8, 1.2),
		BobAmp = 0.1,
		SwayAmp = RAD(randRange(2, 3.5)),
		Stage = 1,
		ReadyAt = 0,
		GrowTotal = 0,
		OwnerId = 0,
		Ready = false,
		ReadyNow = false,
		SortKey = math.huge,
		Bar = nil,
		BarSec = math.huge,
		Lights = {},
		Emitters = {},
		EmitOn = true, -- as built by the server
		LightOn = true,
		WantLight = false,
		LightKey = math.huge,
		Uid = nil,
		Tired = false,
		Fleeing = false,
		Marker = nil,
		MarkerKind = "",
		Listed = false,
		Tag = nil,
	}
	recOf[model] = rec
	table.insert(recs, rec)
	rec.Index = #recs

	findRoot(rec)
	for _, c in model:GetChildren() do
		addLid(rec, c)
	end
	-- parts that replicate after the model itself
	table.insert(
		rec.Conns,
		model.ChildAdded:Connect(function(c)
			if rec.Alive then
				findRoot(rec)
				addLid(rec, c)
			end
		end)
	)

	if ranch then
		local function readRanch()
			rec.Stage = tonumber(model:GetAttribute("Stage")) or 1
			rec.ReadyAt = tonumber(model:GetAttribute("ReadyAt")) or 0
			rec.GrowTotal = tonumber(model:GetAttribute("GrowTotal")) or 0
			rec.OwnerId = tonumber(model:GetAttribute("OwnerId")) or 0
			rec.Ready = model:GetAttribute("Ready") == true
			rec.Listed = model:GetAttribute("Listed") == true
			rec.BarSec = math.huge -- redraw on the next scan
		end
		readRanch()
		-- the server sets these before parenting today; listening keeps bars right if that ever changes
		table.insert(
			rec.Conns,
			model.AttributeChanged:Connect(function(name: string)
				if
					name == "Ready"
					or name == "ReadyAt"
					or name == "Stage"
					or name == "GrowTotal"
					or name == "OwnerId"
					or name == "Listed"
				then
					readRanch()
				end
			end)
		)
	else
		local uid = model:GetAttribute("Uid")
		if type(uid) == "string" then
			rec.Uid = uid
			wildByUid[uid] = rec
		end
		rec.Tired = model:GetAttribute("Tired") == true
		rec.Fleeing = model:GetAttribute("Fleeing") == true
		local function onFlags()
			rec.Tired = model:GetAttribute("Tired") == true
			rec.Fleeing = model:GetAttribute("Fleeing") == true
			refreshMarker(rec)
		end
		table.insert(rec.Conns, model:GetAttributeChangedSignal("Tired"):Connect(onFlags))
		table.insert(rec.Conns, model:GetAttributeChangedSignal("Fleeing"):Connect(onFlags))
	end
end

local function unregister(model: Instance)
	local rec = recOf[model]
	if not rec then
		return
	end
	recOf[model] = nil
	rec.Alive = false
	for _, c in rec.Conns do
		c:Disconnect()
	end
	table.clear(rec.Conns)
	if rec.Blinking then
		setLids(rec, false)
		rec.Blinking = false
	end
	releaseBar(rec)
	releaseMarker(rec)
	releaseTag(rec)
	-- hand the glow back as the server built it: a model that comes back (re-parented) is registered
	-- again with EmitOn/LightOn = true and would otherwise stay dark forever
	if not rec.EmitOn then
		setEmit(rec, true)
	end
	if not rec.LightOn then
		setLight(rec, true)
	end
	if rec.Uid and wildByUid[rec.Uid] == rec then
		wildByUid[rec.Uid] = nil
	end
	-- swap-remove from the array
	local i = rec.Index
	local lastIndex = #recs
	local last = recs[lastIndex]
	if recs[i] == rec then
		recs[i] = last
		last.Index = i
		recs[lastIndex] = nil
	end
end

local function watchFolder(folder: Instance, ranch: boolean)
	if watchedFolders[folder] then
		return
	end
	watchedFolders[folder] = true
	folder.ChildAdded:Connect(function(c)
		register(c, ranch)
	end)
	folder.ChildRemoved:Connect(unregister)
	for _, c in folder:GetChildren() do
		register(c, ranch)
	end
end

-- Calls fn(child) once `parent` has a child with this name (now or whenever it replicates); no timeout,
-- because the server builds the map over many frames.
local function whenChild(parent: Instance, name: string, fn: (Instance) -> ())
	local existing = parent:FindFirstChild(name)
	if existing then
		fn(existing)
		return
	end
	local conn: RBXScriptConnection? = nil
	conn = parent.ChildAdded:Connect(function(c)
		if c.Name == name and conn then
			conn:Disconnect()
			conn = nil
			fn(c)
		end
	end)
end

local watchRainbowPlot: (Instance) -> () = function(_plot: Instance) end -- set below (v4 rainbow)

local function watchPlot(plot: Instance)
	whenChild(plot, "Brainrots", function(folder)
		watchFolder(folder, true)
	end)
	watchRainbowPlot(plot)
end

----------------------------------------------------------------------
-- Scan (5 Hz): distance culling, growth bars, markers, idle restore
----------------------------------------------------------------------
local function byKey(a: Rec, b: Rec): boolean
	return a.SortKey < b.SortKey
end

local function byLightKey(a: Rec, b: Rec): boolean
	return a.LightKey < b.LightKey
end

local function stopIdle(rec: Rec)
	if rec.Idle then
		rec.Idle = false
		local root, origin = rec.Root, rec.Origin
		if root and origin then
			root.CFrame = origin -- back to the server pivot
		end
	end
end

local function scan()
	local camPos = cameraPos()
	if not camPos then
		return
	end
	local serverNow = workspace:GetServerTimeNow()
	local now = os.clock()
	local nCand = 0
	local nLight = 0
	for i = 1, #recs do
		local rec = recs[i]
		local root = rec.Root
		if not root then
			continue
		end
		local d = (root.Position - camPos).Magnitude
		rec.Dist = d

		local emit = d < (if rec.EmitOn then EMIT_DIST + EMIT_KEEP_BONUS else EMIT_DIST)
		if emit ~= rec.EmitOn then
			setEmit(rec, emit)
		end
		rec.WantLight = false
		if #rec.Lights > 0 and d < (if rec.LightOn then LIGHT_DIST + LIGHT_KEEP_BONUS else LIGHT_DIST) then
			nLight += 1
			lightCand[nLight] = rec
			rec.LightKey = if rec.LightOn then d - LIGHT_KEEP_BONUS else d
		end

		local blink = d < BLINK_DIST and #rec.Lids > 0
		if not blink and rec.Blinking then
			endBlink(rec, now)
		end
		rec.CanBlink = blink

		if rec.Ranch then
			rec.ReadyNow = rec.Stage == 1 and (rec.Ready or serverNow >= rec.ReadyAt)
			if d < IDLE_DIST and rec.Feet ~= nil then
				nCand += 1
				idleCand[nCand] = rec
				rec.SortKey = if rec.Idle then d - IDLE_KEEP_BONUS else d
			else
				stopIdle(rec)
			end
			if d < BAR_DIST and rec.Stage == 1 and rec.GrowTotal > 0 then
				updateBar(rec, serverNow)
			elseif rec.Bar then
				releaseBar(rec)
			end
			if rec.Listed and d < LISTED_DIST then
				showTag(rec)
			elseif rec.Tag then
				releaseTag(rec)
			end
		else
			refreshMarker(rec)
		end
	end

	-- ranch idle: only the nearest IDLE_MAX candidates animate
	for i = nCand + 1, #idleCand do
		idleCand[i] = nil
	end
	if nCand > IDLE_MAX then
		table.sort(idleCand, byKey)
	end
	for i = 1, nCand do
		local rec = idleCand[i]
		if i <= IDLE_MAX then
			rec.Idle = true
		else
			stopIdle(rec)
		end
	end

	-- glow: only the nearest LIGHT_MAX lights stay on
	for i = nLight + 1, #lightCand do
		lightCand[i] = nil
	end
	if nLight > LIGHT_MAX then
		table.sort(lightCand, byLightKey)
	end
	for i = 1, math.min(nLight, LIGHT_MAX) do
		lightCand[i].WantLight = true
	end

	-- per-frame work list: models that blink or idle
	local n = 0
	for i = 1, #recs do
		local rec = recs[i]
		if rec.WantLight ~= rec.LightOn and #rec.Lights > 0 then
			setLight(rec, rec.WantLight)
		end
		if rec.Root and (rec.CanBlink or rec.Idle) then
			n += 1
			active[n] = rec
		end
	end
	for i = n + 1, activeN do
		active[i] = nil
	end
	activeN = n
end

----------------------------------------------------------------------
-- Per-frame (Heartbeat): blink timers + ranch idle animation, near models only
----------------------------------------------------------------------
local function frame(dt: number)
	local now = os.clock()
	for i = 1, activeN do
		local rec = active[i]
		if not rec.Alive then
			continue
		end
		if rec.CanBlink then
			if rec.Blinking then
				if now >= rec.BlinkEnd then
					endBlink(rec, now)
				end
			elseif now >= rec.NextBlink then
				startBlink(rec, now)
			end
		end
		if rec.Idle then
			rec.IdleAcc += dt
			local d = rec.Dist
			local step = if d < IDLE_FULL_RATE_DIST
				then IDLE_NEAR_STEP
				elseif d < IDLE_MID_DIST then IDLE_MID_STEP
				else IDLE_FAR_STEP
			if rec.IdleAcc >= step then
				rec.IdleAcc = 0
				local root = rec.Root
				local feet = rec.Feet
				if root and feet then
					local t = now * rec.Speed + rec.Phase
					local bob, roll, yaw
					if rec.ReadyNow then
						-- ready to evolve: excited little hops
						bob = ABS(SIN(t * 5)) * rec.BobAmp * 2.2
						roll = SIN(t * 5) * rec.SwayAmp * 1.4
						yaw = SIN(t * 1.3) * 0.12
					else
						-- calm breathing bob + gentle sway and a slow look around
						bob = (0.5 + 0.5 * SIN(t * 2.2)) * rec.BobAmp
						roll = SIN(t * 1.1) * rec.SwayAmp
						yaw = SIN(t * 0.45) * 0.14
					end
					local rot = CFrame.fromOrientation(0, yaw, roll)
					-- pivot around the feet so it sways instead of sliding
					root.CFrame = feet * (rot + rot.UpVector * (rec.HalfY + bob))
				end
			end
		end
	end
end

----------------------------------------------------------------------
-- Floating "+$X" over a random brainrot on your own ranch
----------------------------------------------------------------------
type CashFloat = { Gui: BillboardGui, Label: TextLabel, Token: number, T1: Tween?, T2: Tween? }
local cashPool: { CashFloat } = {}
local cashNext = 1

local function newCash(): CashFloat
	local g = newBillboard("FloatCash")
	g.Size = UDim2.new(3, 40, 1, 14)
	g.MaxDistance = CASH_DIST + 20
	local l = newLabel(g, "")
	l.TextColor3 = Color3.fromRGB(110, 255, 120)
	l.TextStrokeColor3 = Color3.fromRGB(10, 60, 20)
	g.Parent = playerGui
	return { Gui = g, Label = l, Token = 0, T1 = nil, T2 = nil }
end

local function floatCash()
	local idx = player:GetAttribute("PlotIndex")
	local plots = map and map:FindFirstChild("Plots")
	if idx == nil or not plots then
		return
	end
	local plot = plots:FindFirstChild("Plot" .. tostring(idx))
	local folder = plot and plot:FindFirstChild("Brainrots")
	if not folder then
		return
	end
	local camPos = cameraPos()
	if not camPos then
		return
	end
	-- uniform random pick without building a list
	local pick: BasePart? = nil
	local pickIncome = 0
	local count = 0
	for _, m in folder:GetChildren() do
		if m:IsA("Model") then
			local income = tonumber(m:GetAttribute("Income")) or 0
			local root = m.PrimaryPart
			if income > 0 and root and (root.Position - camPos).Magnitude < CASH_DIST then
				count += 1
				if math.random(1, count) == 1 then
					pick, pickIncome = root, income
				end
			end
		end
	end
	if not pick then
		return
	end
	local root = pick :: BasePart
	local entry = cashPool[cashNext]
	if not entry then
		entry = newCash()
		cashPool[cashNext] = entry
	end
	cashNext = cashNext % CASH_POOL + 1
	if entry.T1 then
		(entry.T1 :: Tween):Cancel()
	end
	if entry.T2 then
		(entry.T2 :: Tween):Cancel()
	end
	entry.Token += 1
	local token = entry.Token
	local h = root.Size.Y / 2
	local x = randRange(-0.8, 0.8)
	entry.Label.Text = "+" .. Util.Money(pickIncome * 2.5)
	entry.Label.TextTransparency = 0
	entry.Label.TextStrokeTransparency = 0
	entry.Gui.StudsOffset = Vector3.new(x, h + 3.4, 0)
	entry.Gui.Adornee = root
	entry.Gui.Enabled = true
	local t1 = TweenService:Create(
		entry.Gui,
		TweenInfo.new(1.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ StudsOffset = Vector3.new(x, h + 7, 0) }
	)
	local t2 = TweenService:Create(
		entry.Label,
		TweenInfo.new(0.7, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.9),
		{ TextTransparency = 1, TextStrokeTransparency = 1 }
	)
	entry.T1, entry.T2 = t1, t2
	t2.Completed:Once(function()
		if entry.Token == token then
			entry.Gui.Enabled = false
			entry.Gui.Adornee = nil
		end
	end)
	t1:Play()
	t2:Play()
end

----------------------------------------------------------------------
-- Fireworks: pooled rigs of ParticleEmitters fired with :Emit()
----------------------------------------------------------------------
type Aerial = { Att: Attachment, Emitter: ParticleEmitter }
type Rig = {
	Part: Part,
	Confetti: { ParticleEmitter },
	Sparkle: ParticleEmitter,
	Launch: ParticleEmitter,
	Aerial: { Aerial },
	Pop: Sound,
	Fanfare: Sound,
}
local rigs: { Rig } = {}
local rigNext = 1

local function emitter(parent: Instance): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.Rate = 0
	e.LightInfluence = 0
	e.Parent = parent
	return e
end

local function newRig(): Rig
	local p = fxPart("FireworkRig")
	local base = Instance.new("Attachment")
	base.Name = "Base"
	base.Parent = p

	local confetti = {}
	for i, c in CONFETTI_COLORS do
		local e = emitter(base)
		e.Color = ColorSequence.new(c)
		e.LightEmission = 0.3
		e.Lifetime = NumberRange.new(1.6, 2.6)
		e.Speed = NumberRange.new(16, 30)
		e.SpreadAngle = Vector2.new(38, 38)
		e.EmissionDirection = Enum.NormalId.Top
		e.Acceleration = Vector3.new(0, -26, 0)
		e.Drag = 2.2
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = NumberRange.new(-320, 320)
		e.Size = NumberSequence.new({ kp(0, 0.5), kp(1, 0.35) })
		e.Transparency = NumberSequence.new({ kp(0, 0), kp(0.8, 0), kp(1, 1) })
		confetti[i] = e
	end

	local sparkle = emitter(base)
	sparkle.LightEmission = 1
	sparkle.Lifetime = NumberRange.new(0.5, 1.1)
	sparkle.Speed = NumberRange.new(6, 16)
	sparkle.SpreadAngle = Vector2.new(180, 180)
	sparkle.Drag = 3
	sparkle.Size = NumberSequence.new({ kp(0, 1.1), kp(1, 0) })
	sparkle.Transparency = NumberSequence.new(0, 1)

	-- streaks shooting up before the aerial bursts
	local launch = emitter(base)
	launch.LightEmission = 1
	launch.Color = ColorSequence.new(Color3.fromRGB(255, 240, 180))
	launch.Lifetime = NumberRange.new(0.3, 0.45)
	launch.Speed = NumberRange.new(30, 42)
	launch.SpreadAngle = Vector2.new(18, 18)
	launch.EmissionDirection = Enum.NormalId.Top
	launch.Size = NumberSequence.new({ kp(0, 0.45), kp(1, 0.1) })
	launch.Transparency = NumberSequence.new(0, 0.6)

	local aerial = {}
	for i = 1, 3 do
		local a = Instance.new("Attachment")
		a.Name = "Aerial" .. i
		a.Parent = p
		local e = emitter(a)
		e.LightEmission = 1
		e.Lifetime = NumberRange.new(0.8, 1.4)
		e.Speed = NumberRange.new(12, 20)
		e.SpreadAngle = Vector2.new(180, 180)
		e.Drag = 3.5
		e.Acceleration = Vector3.new(0, -7, 0)
		e.Size = NumberSequence.new({ kp(0, 0.6), kp(1, 0) })
		e.Transparency = NumberSequence.new({ kp(0, 0), kp(0.7, 0.2), kp(1, 1) })
		aerial[i] = { Att = a, Emitter = e }
	end

	-- positional sounds (other players hear evolutions next to them)
	local pop = newSound(SND_PING, 0.5, 1.4, p)
	pop.RollOffMaxDistance = FX_DIST
	local fanfare = newSound(SND_VICTORY, 0.4, 1.1, p)
	fanfare.RollOffMaxDistance = FX_DIST

	p.Parent = fxFolder
	return {
		Part = p,
		Confetti = confetti,
		Sparkle = sparkle,
		Launch = launch,
		Aerial = aerial,
		Pop = pop,
		Fanfare = fanfare,
	}
end

local function nextRig(): Rig
	local rig = rigs[rigNext]
	if not rig then
		rig = newRig()
		rigs[rigNext] = rig
	end
	rigNext = rigNext % FX_RIGS + 1
	return rig
end

-- pos: ground point of the burst. big: extra aerial bursts. positional: play 3D sounds at the rig
function Effects.Burst(pos: Vector3, color: Color3?, big: boolean?, positional: boolean?)
	if not started then
		return
	end
	local rig = nextRig()
	local col = color or GOLD
	rig.Part.CFrame = CFrame.new(pos)
	local amount = if big then 24 else 14
	local nAerial = if big then 3 else 2
	rig.Sparkle.Color = ColorSequence.new(WHITE, col)
	-- emit on the next frame, once the pooled rig's emitters have picked up its new position
	-- (otherwise a reused rig can spray its first particles where the previous burst was)
	RunService.Heartbeat:Once(function()
		for _, e in rig.Confetti do
			e:Emit(amount)
		end
		rig.Sparkle:Emit(if big then 45 else 28)
		rig.Launch:Emit(nAerial * 2)
	end)
	if positional then
		rig.Fanfare.TimePosition = 0
		rig.Fanfare:Play()
	end
	for i = 1, nAerial do
		local a = rig.Aerial[i]
		a.Att.Position = Vector3.new(randRange(-7, 7), randRange(9, if big then 17 else 13), randRange(-7, 7))
		local c = if i == 1 then col else FIREWORK_COLORS[math.random(1, #FIREWORK_COLORS)]
		a.Emitter.Color = ColorSequence.new(c, WHITE)
		task.delay(0.25 + (i - 1) * 0.22, function()
			a.Emitter:Emit(if big then 60 else 40)
			if positional then
				rig.Pop.PlaybackSpeed = randRange(1.2, 1.8)
				rig.Pop.TimePosition = 0
				rig.Pop:Play()
			else
				play(sndPingHigh, randRange(1.3, 1.9))
			end
		end)
	end
end

----------------------------------------------------------------------
-- Dodge puff (one pooled emitter)
----------------------------------------------------------------------
local puffPart: Part? = nil
local puffEmitter: ParticleEmitter? = nil

local function puffAt(pos: Vector3)
	if not puffPart then
		local p = fxPart("DodgePuff")
		local e = emitter(p)
		e.Color = ColorSequence.new(Color3.fromRGB(235, 245, 255))
		e.LightEmission = 0.2
		e.Lifetime = NumberRange.new(0.35, 0.6)
		e.Speed = NumberRange.new(4, 9)
		e.SpreadAngle = Vector2.new(180, 40)
		e.Drag = 5
		e.Size = NumberSequence.new({ kp(0, 0.8), kp(1, 1.8) })
		e.Transparency = NumberSequence.new({ kp(0, 0.2), kp(1, 1) })
		p.Parent = fxFolder
		puffPart, puffEmitter = p, e
	end
	(puffPart :: Part).CFrame = CFrame.new(pos)
	local e = puffEmitter :: ParticleEmitter
	RunService.Heartbeat:Once(function()
		e:Emit(14)
	end)
end

----------------------------------------------------------------------
-- Lasso throw: a neon loop (pooled ring of segments) + trail + rope flies hand -> target
----------------------------------------------------------------------
type Ring = {
	Model: Model,
	Core: Part,
	Segs: { Part },
	Offsets: { CFrame },
	Cos: { number },
	Sin: { number },
	Tangent: { CFrame },
	Trail: Trail,
	Rope: Beam,
}
local ring: Ring? = nil
local handAtt: Attachment? = nil
local throwConn: RBXScriptConnection? = nil
local th = {
	Active = false,
	T0 = 0,
	From = Vector3.zero,
	Dest = Vector3.zero,
	Target = nil :: BasePart?,
	Uid = "",
	Missed = false,
	HalfY = 1,
	Arc = 1,
}

local function buildRing(): Ring
	local model = Instance.new("Model")
	model.Name = "LassoThrow"
	local core = fxPart("Core")
	core.Parent = model
	local a0 = Instance.new("Attachment")
	a0.Position = Vector3.new(0, 0.22, 0)
	a0.Parent = core
	local a1 = Instance.new("Attachment")
	a1.Position = Vector3.new(0, -0.22, 0)
	a1.Parent = core
	local center = Instance.new("Attachment")
	center.Parent = core

	local trail = Instance.new("Trail")
	trail.Attachment0 = a0
	trail.Attachment1 = a1
	trail.Lifetime = 0.2
	trail.MinLength = 0.05
	trail.FaceCamera = true
	trail.LightEmission = 0.7
	trail.Color = ColorSequence.new(Color3.fromRGB(255, 236, 150), Color3.fromRGB(255, 150, 60))
	trail.Transparency = NumberSequence.new(0.15, 1)
	trail.WidthScale = NumberSequence.new(1, 0.2)
	trail.Enabled = false
	trail.Parent = core

	local rope = Instance.new("Beam")
	rope.Attachment1 = center
	rope.Width0 = 0.18
	rope.Width1 = 0.18
	rope.Segments = 10
	rope.CurveSize0 = 1.2
	rope.CurveSize1 = -1.2
	rope.FaceCamera = true
	rope.LightEmission = 0.3
	rope.Color = ColorSequence.new(Color3.fromRGB(250, 214, 130), Color3.fromRGB(196, 128, 58))
	rope.Transparency = NumberSequence.new(0)
	rope.Enabled = false
	rope.Parent = core

	local segs, cosT, sinT, tangent, offsets = {}, {}, {}, {}, {}
	for i = 1, RING_SEGMENTS do
		local a = (i - 1) / RING_SEGMENTS * 2 * math.pi
		cosT[i], sinT[i] = math.cos(a), math.sin(a)
		-- segment's long (Z) axis along the circle's tangent
		tangent[i] = CFrame.lookAt(Vector3.zero, Vector3.new(-math.sin(a), 0, math.cos(a)))
		offsets[i] = CFrame.identity
		local s = fxPart("Loop")
		s.Transparency = 0
		s.Material = Enum.Material.Neon
		s.Color = Color3.fromRGB(255, 205, 90)
		s.Parent = model
		segs[i] = s
	end
	return {
		Model = model,
		Core = core,
		Segs = segs,
		Offsets = offsets,
		Cos = cosT,
		Sin = sinT,
		Tangent = tangent,
		Trail = trail,
		Rope = rope,
	}
end

local function handAttachment(): Attachment?
	local char = player.Character
	if not char then
		return nil
	end
	local att = handAtt
	if att and att.Parent and att:IsDescendantOf(char) then
		return att
	end
	local hand = char:FindFirstChild("RightHand") or char:FindFirstChild("Right Arm") or char:FindFirstChild("HumanoidRootPart")
	if not hand or not hand:IsA("BasePart") then
		return nil
	end
	local a = Instance.new("Attachment")
	a.Name = "LassoFxAttachment"
	a.Parent = hand
	handAtt = a
	return a
end

local function placeRing(r: Ring, cf: CFrame)
	r.Core.CFrame = cf
	local segs, offsets = r.Segs, r.Offsets
	for i = 1, RING_SEGMENTS do
		segs[i].CFrame = cf * offsets[i]
	end
end

local function hideRing()
	th.Active = false
	th.Target = nil
	if throwConn then
		throwConn:Disconnect()
		throwConn = nil
	end
	local r = ring
	if r then
		r.Trail.Enabled = false
		r.Rope.Enabled = false
		r.Model.Parent = nil
	end
end

local function stepThrow()
	local r = ring
	if not r or not th.Active then
		hideRing()
		return
	end
	local t = os.clock() - th.T0
	local target = th.Target
	if not th.Missed and target and target.Parent then
		th.Dest = target.Position -- follow the (moving) brainrot
	end
	local top = th.HalfY + 0.4
	local pos, tilt
	if t < THROW_TIME then
		local a = t / THROW_TIME
		pos = th.From:Lerp(th.Dest + Vector3.new(0, top, 0), a) + Vector3.new(0, SIN(a * math.pi) * th.Arc, 0)
		tilt = 0.45
	else
		local b = (t - THROW_TIME) / SETTLE_TIME
		if b >= 1 then
			hideRing()
			return
		end
		if th.Missed then
			-- it dodged: the loop falls onto the empty spot
			pos = th.Dest + Vector3.new(0, top - b * b * (top + th.HalfY), 0)
		else
			-- slide down over the body
			pos = th.Dest + Vector3.new(0, top * (1 - b), 0)
		end
		tilt = 0.1
	end
	placeRing(r, CFrame.new(pos) * CFrame.fromOrientation(tilt, t * 28, 0))
end

-- Called right after ThrowLasso is fired.
function Effects.Throw(model: Model)
	if not started then
		return
	end
	local root = model.PrimaryPart
	local att = handAttachment()
	if not root or not att then
		return
	end
	local r = ring
	if not r then
		r = buildRing()
		ring = r
	end
	local rr = r :: Ring
	-- loop radius fits the brainrot's hitbox
	local radius = math.clamp(math.max(root.Size.X, root.Size.Z) * 0.5 + 0.35, 1.1, 4)
	local segLen = 2 * radius * math.sin(math.pi / RING_SEGMENTS) + 0.2
	for i = 1, RING_SEGMENTS do
		rr.Offsets[i] = CFrame.new(rr.Cos[i] * radius, 0, rr.Sin[i] * radius) * rr.Tangent[i]
		rr.Segs[i].Size = Vector3.new(0.24, 0.24, segLen)
	end
	local uid = model:GetAttribute("Uid")
	th.Uid = if type(uid) == "string" then uid else ""
	th.Target = root
	th.Missed = false
	th.HalfY = root.Size.Y / 2
	th.From = att.WorldPosition
	th.Dest = root.Position
	th.Arc = math.clamp((th.Dest - th.From).Magnitude * 0.1, 0.8, 4)
	th.T0 = os.clock()
	th.Active = true

	placeRing(rr, CFrame.new(th.From))
	rr.Rope.Attachment0 = att
	rr.Model.Parent = fxFolder
	rr.Trail:Clear()
	rr.Trail.Enabled = true
	rr.Rope.Enabled = true
	play(sndThrow, randRange(1.05, 1.25))
	-- fresh connection per throw: an error in one flight hides the loop and never blocks the next throws
	if throwConn then
		throwConn:Disconnect()
	end
	throwConn = RunService.RenderStepped:Connect(function()
		local ok, err = pcall(stepThrow)
		if not ok then
			warn("[Effects] throw error: " .. tostring(err))
			hideRing()
		end
	end)
end

----------------------------------------------------------------------
-- Remote reactions (Main.client connects the remotes and calls these)
----------------------------------------------------------------------
function Effects.Caught(creatureId: any, mutation: any)
	local def = type(creatureId) == "string" and Config.CreatureById[creatureId] or nil
	local rarity = def and Config.Rarities[def.Rarity]
	local color = rarity and rarity.Color or GOLD
	local mut = type(mutation) == "string" and Config.MutationByName[mutation] or nil
	local root = hrp()
	if root then
		Effects.Burst(root.Position - Vector3.new(0, 2.5, 0), mut and mut.Color or color, rarity ~= nil and rarity.Order >= 4, false)
	end
	play(sndPing, 1)
	play(sndFanfare, 1)
	callUi("BigAnnounce", "CAUGHT!", color)
end

function Effects.Evolved(plotIndex: any, slot: any, creatureId: any, mutation: any, ownerUserId: any)
	if typeof(plotIndex) ~= "number" or typeof(slot) ~= "number" then
		return
	end
	local mine = ownerUserId == player.UserId
	local plots = map and map:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. tostring(plotIndex))
	local pads = plot and plot:FindFirstChild("Pads")
	local pad = pads and pads:FindFirstChild("Pad" .. tostring(slot))
	if pad and pad:IsA("BasePart") then
		local camPos = cameraPos()
		if mine or (camPos and (pad.Position - camPos).Magnitude < FX_DIST) then
			Effects.Burst(pad.Position + Vector3.new(0, 0.4, 0), GOLD, true, not mine)
		end
	end
	if mine then
		play(sndFanfare, 1.12)
		play(sndPing, 0.8)
		callUi("BigAnnounce", "MEGA EVOLUTION!", GOLD)
	end
end

local lastDodgeToast = -math.huge
local lastDodgeSound = -math.huge
function Effects.Dodged(uid: any)
	local now = os.clock()
	if now - lastDodgeToast >= DODGE_TOAST_EVERY then
		lastDodgeToast = now
		callUi("Toast", "It dodged! Wait until it's tired 💦", "error")
	end
	if now - lastDodgeSound >= DODGE_SOUND_EVERY then
		lastDodgeSound = now
		play(sndDodge, randRange(1.5, 1.8))
	end
	if type(uid) ~= "string" then
		return
	end
	if th.Active and th.Uid == uid then
		th.Missed = true
	end
	local rec = wildByUid[uid]
	local root = rec and rec.Root
	if root then
		puffAt(root.Position)
	end
end

-- The server refused the throw (someone else is pulling it, out of range, ...): the loop drops onto the
-- spot instead of sliding down over the brainrot.
function Effects.ThrowRejected(uid: any)
	if type(uid) == "string" and th.Active and th.Uid == uid then
		th.Missed = true
	end
end

-- heavy brainrot yanked the rope (the HUD flash comes from ui.Yank)
function Effects.Yank()
	play(sndYank, randRange(0.55, 0.7))
	play(sndYankClick, 0.7)
end

----------------------------------------------------------------------
-- v4 helpers
----------------------------------------------------------------------
-- asks the HUD something (nil when it has no such function or it fails)
local function uiAsk(name: string, ...: any): any
	local f = ui and ui[name]
	if type(f) == "function" then
		local ok, res = pcall(f, ...)
		if ok then
			return res
		end
	end
	return nil
end

-- BasePart.Color is stored as 8-bit channels, so a colour written locally reads back rounded
local function nearColor(a: Color3, b: Color3): boolean
	return ABS(a.R - b.R) < 0.008 and ABS(a.G - b.G) < 0.008 and ABS(a.B - b.B) < 0.008
end

local function plotOf(plotIndex: number): Instance?
	local plots = map and map:FindFirstChild("Plots")
	return plots and plots:FindFirstChild("Plot" .. tostring(plotIndex))
end

----------------------------------------------------------------------
-- Rainbow paint (parts with attribute Paint under an Upgrades folder whose Rainbow = true) and Rainbow
-- podium glow (pads with attribute Rainbow = true): one loop, <= 10 Hz, only plots near the camera.
-- The server never recolours these parts while Rainbow stays on, so local colour writes stick; when it goes
-- off, every part we coloured that the server has not repainted meanwhile gets its server colour back.
----------------------------------------------------------------------
type RainbowSet = {
	Parts: { BasePart },
	Offsets: { number },
	Roles: { number },
	Orig: { [BasePart]: Color3 },
	Last: { [BasePart]: Color3 },
}
type RainbowPlot = {
	Plot: Instance,
	Base: BasePart?,
	Folder: Instance?,
	On: boolean,
	Dirty: boolean,
	Paint: RainbowSet,
	PadsDirty: boolean,
	Pads: RainbowSet,
	Conns: { RBXScriptConnection },
	PadConns: { RBXScriptConnection },
}
local rainbowPlots: { RainbowPlot } = {}
local rainbowOf: { [Instance]: RainbowPlot } = {}

local function newSet(): RainbowSet
	return { Parts = {}, Offsets = {}, Roles = {}, Orig = {}, Last = {} }
end

-- give every part we coloured its server colour back (unless the server has repainted it since)
local function restoreSet(set: RainbowSet)
	for part, orig in set.Orig do
		local last = set.Last[part]
		if part.Parent and last and nearColor(part.Color, last) then
			part.Color = orig
		end
	end
	table.clear(set.Parts)
	table.clear(set.Offsets)
	table.clear(set.Roles)
	table.clear(set.Orig)
	table.clear(set.Last)
end

local function addToSet(set: RainbowSet, part: BasePart, role: number)
	table.insert(set.Parts, part)
	local pos = part.Position
	table.insert(set.Offsets, (pos.X + pos.Z) * 0.008) -- a slow wave across the ranch
	table.insert(set.Roles, role)
	if set.Orig[part] == nil then
		set.Orig[part] = part.Color
	end
end

-- The gate sign's frame and crossbeam (WorldBuilder.buildPlot) are direct children of the plot model, not under
-- Upgrades, but RanchStyle paints them with the main colour too: found by their size, as RanchStyle does
-- (or by a Paint attribute, should the server ever tag them).
local SIGN_FRAME = Vector3.new(19.8, 4.4, 0.3)
local SIGN_BEAM = Vector3.new(21, 0.6, 0.9)
local function nearSize(a: Vector3, b: Vector3): boolean
	return ABS(a.X - b.X) < 0.01 and ABS(a.Y - b.Y) < 0.01 and ABS(a.Z - b.Z) < 0.01
end

-- (re)collects the paint parts, keeping the server colours of parts already known
local function collectPaint(rp: RainbowPlot)
	rp.Dirty = false
	local set = rp.Paint
	local keepOrig, keepLast = set.Orig, set.Last
	set.Parts, set.Offsets, set.Roles = {}, {}, {}
	set.Orig, set.Last = {}, {}
	local folder = rp.Folder
	if not folder then
		return
	end
	local function add(d: BasePart, role: number)
		if keepOrig[d] then
			set.Orig[d] = keepOrig[d]
			set.Last[d] = keepLast[d]
		end
		addToSet(set, d, role)
	end
	for _, d in folder:GetDescendants() do
		if d:IsA("BasePart") then
			local role = d:GetAttribute("Paint")
			if role == 1 or role == 2 then
				add(d, role)
			end
		end
	end
	for _, d in rp.Plot:GetChildren() do
		if d:IsA("BasePart") then
			local role = d:GetAttribute("Paint")
			if role == 1 or role == 2 then
				add(d, role)
			elseif nearSize(d.Size, SIGN_FRAME) or nearSize(d.Size, SIGN_BEAM) then
				add(d, 1)
			end
		end
	end
end

local function collectPads(rp: RainbowPlot)
	rp.PadsDirty = false
	local set = rp.Pads
	local pads = rp.Plot:FindFirstChild("Pads")
	local keepOrig, keepLast = set.Orig, set.Last
	local wanted: { [BasePart]: boolean } = {}
	set.Parts, set.Offsets, set.Roles = {}, {}, {}
	set.Orig, set.Last = {}, {}
	if pads then
		for _, pad in pads:GetChildren() do
			if pad:IsA("BasePart") and pad:GetAttribute("Rainbow") == true then
				wanted[pad] = true
				if keepOrig[pad] then
					set.Orig[pad] = keepOrig[pad]
					set.Last[pad] = keepLast[pad]
				end
				addToSet(set, pad, 1)
			end
		end
	end
	-- pads that stopped being Rainbow: their server colour back
	for pad, orig in keepOrig do
		if not wanted[pad] then
			local last = keepLast[pad]
			if pad.Parent and last and nearColor(pad.Color, last) then
				pad.Color = orig
			end
		end
	end
end

local function setRainbowFolder(rp: RainbowPlot, folder: Instance?)
	for _, c in rp.Conns do
		c:Disconnect()
	end
	table.clear(rp.Conns)
	if rp.On then
		restoreSet(rp.Paint)
	end
	rp.Folder = folder
	rp.On = false
	rp.Dirty = true
	if not folder then
		return
	end
	local function readOn()
		local on = folder:GetAttribute("Rainbow") == true
		if on == rp.On then
			return
		end
		rp.On = on
		rp.Dirty = true
		if not on then
			restoreSet(rp.Paint)
		end
	end
	table.insert(rp.Conns, folder:GetAttributeChangedSignal("Rainbow"):Connect(readOn))
	local function dirty()
		rp.Dirty = true
	end
	table.insert(rp.Conns, folder.DescendantAdded:Connect(dirty))
	table.insert(rp.Conns, folder.DescendantRemoving:Connect(dirty))
	readOn()
end

local function watchPads(rp: RainbowPlot, pads: Instance)
	local function hook(pad: Instance)
		if pad:IsA("BasePart") then
			table.insert(rp.PadConns, pad:GetAttributeChangedSignal("Rainbow"):Connect(function()
				rp.PadsDirty = true
			end))
		end
	end
	for _, pad in pads:GetChildren() do
		hook(pad)
	end
	table.insert(rp.PadConns, pads.ChildAdded:Connect(function(c)
		hook(c)
		rp.PadsDirty = true
	end))
	rp.PadsDirty = true
end

local function watchRainbow(plot: Instance)
	if rainbowOf[plot] then
		return
	end
	local rp: RainbowPlot = {
		Plot = plot,
		Base = nil,
		Folder = nil,
		On = false,
		Dirty = true,
		Paint = newSet(),
		PadsDirty = true,
		Pads = newSet(),
		Conns = {},
		PadConns = {},
	}
	rainbowOf[plot] = rp
	table.insert(rainbowPlots, rp)
	setRainbowFolder(rp, plot:FindFirstChild("Upgrades"))
	plot.ChildAdded:Connect(function(c)
		if c.Name == "Upgrades" then
			setRainbowFolder(rp, c)
		elseif c.Name == "Pads" then
			watchPads(rp, c)
		end
	end)
	plot.ChildRemoved:Connect(function(c)
		if c == rp.Folder then
			setRainbowFolder(rp, plot:FindFirstChild("Upgrades"))
		end
	end)
	local pads = plot:FindFirstChild("Pads")
	if pads then
		watchPads(rp, pads)
	end
end

watchRainbowPlot = watchRainbow

local function stepSet(set: RainbowSet, t: number, padGlow: boolean)
	local parts, offsets, roles, last = set.Parts, set.Offsets, set.Roles, set.Last
	for i = 1, #parts do
		local part = parts[i]
		if part.Parent then
			local h = (t * RAINBOW_SPEED + offsets[i]) % 1
			local c
			if padGlow then
				c = Color3.fromHSV(h, 0.55, 1)
			elseif roles[i] == 1 then
				c = Color3.fromHSV(h, 0.72, 1)
			else
				c = Color3.fromHSV((h + 0.5) % 1, 0.22, 1) -- trims: soft pastel of the opposite hue
			end
			part.Color = c
			last[part] = c
		end
	end
end

local function rainbowStep()
	local camPos = cameraPos()
	if not camPos then
		return
	end
	local t = os.clock()
	for _, rp in rainbowPlots do
		if rp.PadsDirty then
			collectPads(rp)
		end
		local pads = #rp.Pads.Parts > 0
		if not rp.On and not pads then
			continue
		end
		local base = rp.Base
		if not (base and base.Parent) then
			local b = rp.Plot:FindFirstChild("Base")
			base = if b and b:IsA("BasePart") then b else nil
			rp.Base = base
		end
		if not base or (base.Position - camPos).Magnitude > RAINBOW_DIST then
			continue
		end
		if rp.On then
			if rp.Dirty then
				collectPaint(rp)
			end
			stepSet(rp.Paint, t, false)
		end
		if pads then
			stepSet(rp.Pads, t, true)
		end
	end
end

----------------------------------------------------------------------
-- RanchUpgraded: fireworks at the plot (big ones + an announcement for the owner)
----------------------------------------------------------------------
local TRACK_COLORS = {
	Fence = Color3.fromRGB(255, 160, 60),
	Barn = Color3.fromRGB(240, 80, 70),
	Pads = Color3.fromRGB(255, 210, 60),
	Garden = Color3.fromRGB(255, 120, 190),
}

function Effects.RanchUpgraded(plotIndex: any, kind: any, value: any, ownerUserId: any)
	if typeof(plotIndex) ~= "number" or type(kind) ~= "string" then
		return
	end
	if kind == "Decor" and (value == "" or value == nil) then
		return -- a garden spot was cleared: nothing to celebrate
	end
	local mine = ownerUserId == player.UserId
	local track = Config.RanchTracks[kind] ~= nil
	local purchase = track or (mine and uiAsk("WasRanchPurchase", kind, value) == true)
	local color = TRACK_COLORS[kind] or GOLD
	if kind == "Paint" then
		local p = type(value) == "string" and Config.PaintById[value]
		color = if p and p.Main and not p.Rainbow then p.Main else GOLD
	elseif kind == "Decor" then
		color = Color3.fromRGB(255, 120, 190)
	end
	local plot = plotOf(plotIndex)
	local base = plot and plot:FindFirstChild("Base")
	if base and base:IsA("BasePart") then
		local top = base.Position + Vector3.new(0, base.Size.Y / 2 + 0.3, 0)
		local camPos = cameraPos()
		if mine or (camPos and (top - camPos).Magnitude < FX_DIST) then
			Effects.Burst(top, color, mine and purchase, not mine)
			if mine and track then
				-- a second volley over the barn side of the plot
				task.delay(0.45, function()
					local cf = base.CFrame
					Effects.Burst((cf * CFrame.new(0, 0, -18)).Position + Vector3.new(0, base.Size.Y / 2, 0), FIREWORK_COLORS[math.random(1, #FIREWORK_COLORS)], true, false)
				end)
			end
		end
	end
	if not mine then
		return
	end
	if track then
		play(sndFanfare, 1.05)
		callUi("BigAnnounce", "RANCH UPGRADED!", GOLD)
	elseif purchase then
		play(sndFanfare, 1.15)
		callUi("BigAnnounce", if kind == "Paint" then "FRESH PAINT!" else "NEW DECOR!", color)
	else
		play(sndPingHigh, 1.4) -- re-painted with an owned paint / moved a decoration
	end
end

----------------------------------------------------------------------
-- Sky Auction stage: gavel bangs (bids / sold), NPC paddle raised at TopSeat, confetti on SOLD
----------------------------------------------------------------------
local stageFound: { [string]: Instance } = {}
local stageSearch: { [string]: number } = {}
local function stagePart(name: string, className: string): Instance?
	local inst = stageFound[name]
	if inst and inst.Parent and inst:IsDescendantOf(workspace) then
		return inst
	end
	stageFound[name] = nil
	local now = os.clock()
	if now - (stageSearch[name] or -math.huge) < RESEARCH_EVERY then
		return nil
	end
	stageSearch[name] = now
	local sky = map and map:FindFirstChild("SkyAuction")
	local found = sky and sky:FindFirstChild(name, true)
	if found and found:IsA(className) then
		stageFound[name] = found
		return found
	end
	return nil
end

local function stageTop(): Vector3?
	local stage = stagePart("LotStage", "BasePart") :: BasePart?
	if stage then
		return stage.Position + Vector3.new(0, stage.Size.Y / 2, 0)
	end
	local spot = stagePart("AuctioneerSpot", "BasePart") :: BasePart?
	return spot and spot.Position
end

local function stageNear(): boolean
	local top = stageTop()
	local camPos = cameraPos()
	return top ~= nil and camPos ~= nil and (top - camPos).Magnitude < STAGE_DIST
end

-- gavel: rotate the Gavel model about its pivot (the handle end); the server never moves it again
local gavelBase: { [Instance]: CFrame } = {}
local gavelConn: RBXScriptConnection? = nil
local gavelLeft = 0
local gavelT0 = 0
local sndKnock = newSound(SND_BUTTON, 0.55, 0.55)
local sndKnock2 = newSound("rbxasset://sounds/clickfast.wav", 0.5, 0.7)

local function bangAngle(u: number): number
	-- up fast, slam down just past level, settle
	if u < 0.3 then
		local k = u / 0.3
		return 0.95 * (1 - (1 - k) * (1 - k))
	elseif u < 0.5 then
		local k = (u - 0.3) / 0.2
		return 0.95 + (-0.14 - 0.95) * k * k
	end
	local k = (u - 0.5) / 0.5
	return -0.14 * (1 - k)
end

local function bangGavel(times: number)
	local gavel = stagePart("Gavel", "Model") :: Model?
	if not gavel then
		return
	end
	if not gavelBase[gavel] then
		gavelBase[gavel] = gavel:GetPivot()
	end
	if gavelConn then
		gavelLeft = math.min(gavelLeft + times, 4) -- a burst of bids just keeps it banging
		return
	end
	gavelLeft = times
	gavelT0 = os.clock()
	local lastIdx = -1
	gavelConn = RunService.RenderStepped:Connect(function()
		local ok, err = pcall(function()
			local base = gavelBase[gavel]
			local t = os.clock() - gavelT0
			local idx = math.floor(t / BANG_TIME)
			if idx >= gavelLeft or not gavel.Parent then
				if gavel.Parent and base then
					gavel:PivotTo(base)
				end
				if gavelConn then
					gavelConn:Disconnect()
					gavelConn = nil
				end
				return
			end
			local u = (t - idx * BANG_TIME) / BANG_TIME
			if idx ~= lastIdx and u >= 0.5 then
				lastIdx = idx
				play(sndKnock, randRange(0.5, 0.6))
				play(sndKnock2, 0.7)
			end
			gavel:PivotTo(base * CFrame.Angles(bangAngle(u), 0, 0))
		end)
		if not ok then
			warn("[Effects] gavel error: " .. tostring(err))
			if gavelConn then
				gavelConn:Disconnect()
				gavelConn = nil
			end
		end
	end)
end

-- paddles: the Bidder model on SeatN holds a part "Paddle" (attribute Seat = N); raised with a tween
local paddleBase: { [BasePart]: CFrame } = {}
local paddleBySeat: { [number]: BasePart } = {}
local paddleSearch = -math.huge
local raised: BasePart? = nil
local raiseToken = 0

local function findPaddle(seat: number): BasePart?
	local p = paddleBySeat[seat]
	if p and p.Parent and p:IsDescendantOf(workspace) then
		return p
	end
	local now = os.clock()
	if now - paddleSearch < RESEARCH_EVERY then
		return nil
	end
	paddleSearch = now
	table.clear(paddleBySeat)
	local sky = map and map:FindFirstChild("SkyAuction")
	if not sky then
		return nil
	end
	for _, d in sky:GetDescendants() do
		if d.Name == "Paddle" and d:IsA("BasePart") then
			local n = tonumber(d:GetAttribute("Seat"))
			if n then
				paddleBySeat[n] = d
			end
		end
	end
	return paddleBySeat[seat]
end

local function lowerPaddle()
	local p = raised
	raised = nil
	if p and p.Parent and paddleBase[p] then
		TweenService:Create(p, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = paddleBase[p] }):Play()
	end
end

-- the NPC shouts as its paddle goes up: one pooled speech bubble over the raised paddle
local SHOUTS = { "MINE!", "Ooh shiny!", "Take my money!", "Skibidi bid!", "Gimme gimme!", "$" }
local SHOUT_TIME = 1.6
local shoutGui: BillboardGui? = nil
local shoutLabel: TextLabel? = nil
local shoutScale: UIScale? = nil
local shoutToken = 0
local function shout(p: BasePart, price: number?)
	if not playerGui then
		return
	end
	if not shoutGui then
		local g = newBillboard("BidShout")
		g.Size = UDim2.fromScale(7, 1.6) -- studs
		g.StudsOffset = Vector3.new(0, 3, 0)
		g.MaxDistance = 90
		local bubble = Instance.new("Frame")
		bubble.Name = "Bubble"
		bubble.AnchorPoint = Vector2.new(0.5, 0.5)
		bubble.Position = UDim2.fromScale(0.5, 0.5)
		bubble.Size = UDim2.fromScale(1, 1)
		bubble.BackgroundColor3 = WHITE
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.new(0.45, 0)
		c.Parent = bubble
		local st = Instance.new("UIStroke")
		st.Thickness = 2.5
		st.Color = INK
		st.Parent = bubble
		local sc = Instance.new("UIScale")
		sc.Parent = bubble
		bubble.Parent = g
		local l = newLabel(bubble, "")
		l.Size = UDim2.new(1, -12, 1, -6)
		l.Position = UDim2.fromOffset(6, 3)
		l.TextColor3 = INK
		l.TextStrokeTransparency = 1
		g.Parent = playerGui
		shoutGui, shoutLabel, shoutScale = g, l, sc
	end
	local g, l, sc = shoutGui :: BillboardGui, shoutLabel :: TextLabel, shoutScale :: UIScale
	local line = SHOUTS[math.random(1, #SHOUTS)]
	if line == "$" then
		line = if price and price > 0 then Util.Money(price) .. "!" else "MINE!"
	end
	l.Text = line
	g.Adornee = p
	g.Enabled = true
	sc.Scale = 0.4
	TweenService:Create(sc, TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	shoutToken += 1
	local my = shoutToken
	task.delay(SHOUT_TIME, function()
		if my == shoutToken then
			g.Enabled = false
			g.Adornee = nil
		end
	end)
end

local function raisePaddle(seat: number, price: number?)
	local p = findPaddle(seat)
	if not p then
		return
	end
	if raised ~= p then
		lowerPaddle()
	end
	if not paddleBase[p] then
		paddleBase[p] = p.CFrame
	end
	raised = p
	raiseToken += 1
	local my = raiseToken
	local up = paddleBase[p] * CFrame.new(0, 2.4, 0) * CFrame.Angles(0, 0, RAD(-12))
	TweenService:Create(p, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { CFrame = up }):Play()
	shout(p, price)
	task.delay(PADDLE_UP, function()
		if my == raiseToken and raised == p then
			lowerPaddle()
		end
	end)
end

function Effects.AuctionState(state: any)
	if not started or type(state) ~= "table" then
		return
	end
	local ev = state.Event
	local kind = if type(ev) == "table" and type(ev.Kind) == "string" then ev.Kind else nil
	if not kind then
		return
	end
	local winner = kind == "sold" and type(ev.WinnerUserId) == "number" and ev.WinnerUserId ~= 0 and ev.WinnerUserId == player.UserId
	if winner then
		-- confetti for the winner, wherever they watch from
		local root = hrp()
		if root then
			Effects.Burst(root.Position - Vector3.new(0, 2.5, 0), GOLD, true, false)
		end
		play(sndFanfare, 1)
	end
	if not stageNear() then
		return
	end
	if kind == "bid" then
		bangGavel(1)
		local seat = tonumber(state.TopSeat) or 0
		if seat > 0 and (tonumber(state.TopUserId) or 0) == 0 then
			raisePaddle(seat, tonumber(state.Bid))
		else
			lowerPaddle()
		end
	elseif kind == "sold" then
		bangGavel(3) -- going once, going twice, SOLD!
		lowerPaddle()
		local top = stageTop()
		if top then
			task.delay(BANG_TIME * 2.5, function()
				Effects.Burst(top, GOLD, true, true)
			end)
		end
	elseif kind == "new" then
		bangGavel(1)
		lowerPaddle()
		local top = stageTop()
		if top then
			Effects.Burst(top, WHITE, false, true)
		end
	else -- unsold / cancel
		lowerPaddle()
	end
end

----------------------------------------------------------------------
-- Init
----------------------------------------------------------------------
-- context: { CreaturesFolder = Instance, Map = Instance }
function Effects.Init(hud: any, context: any)
	if started then
		return
	end
	ui = hud
	creaturesFolder = context and context.CreaturesFolder or workspace:WaitForChild("Creatures")
	map = context and context.Map or workspace:WaitForChild("Map")
	playerGui = player:WaitForChild("PlayerGui")

	local folder = Instance.new("Folder")
	folder.Name = "ClientEffects"
	folder.Parent = workspace
	fxFolder = folder
	started = true

	-- wild brainrots
	watchFolder(creaturesFolder :: Instance, false)
	-- ranch brainrots: workspace.Map.Plots.PlotN.Brainrots (the server builds Plots last; no timeout)
	whenChild(map :: Instance, "Plots", function(plots)
		plots.ChildAdded:Connect(watchPlot)
		for _, plot in plots:GetChildren() do
			watchPlot(plot)
		end
	end)

	RunService.Heartbeat:Connect(guard("ambient", frame))

	task.spawn(function()
		local errors = 0
		while true do
			task.wait(SCAN_INTERVAL)
			local ok, err = pcall(scan)
			if not ok then
				errors += 1
				if errors <= 3 then
					warn("[Effects] scan error: " .. tostring(err))
				end
			end
		end
	end)

	task.spawn(function()
		local errors = 0
		while true do
			task.wait(RAINBOW_STEP)
			local ok, err = pcall(rainbowStep)
			if not ok then
				errors += 1
				if errors <= 3 then
					warn("[Effects] rainbow error: " .. tostring(err))
				end
			end
		end
	end)

	task.spawn(function()
		local errors = 0
		while true do
			task.wait(CASH_EVERY)
			local ok, err = pcall(floatCash)
			if not ok then
				errors += 1
				if errors <= 3 then
					warn("[Effects] floating cash error: " .. tostring(err))
				end
			end
		end
	end)
end

return Effects
