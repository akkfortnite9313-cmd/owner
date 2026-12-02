-- Loading screen: a LocalScript in ReplicatedFirst, so it runs before the rest of the game has
-- replicated. It only uses services (no shared modules). It covers the screen until the game has
-- loaded and the server has built the world (workspace attribute "WorldReady"), stays at least
-- MIN_TIME seconds, gives up waiting after MAX_TIME, then fades out and destroys itself.
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local MIN_TIME = 2.5
local MAX_TIME = 25
local SKIP_AFTER = 9 -- a small SKIP button appears if loading takes this long
local TIP_EVERY = 3.4

local FONT = Enum.Font.FredokaOne
local WHITE = Color3.new(1, 1, 1)
local INK = Color3.fromRGB(27, 27, 43)
local ROPE = Color3.fromRGB(222, 168, 96)
local ROPE_DARK = Color3.fromRGB(150, 96, 46)

local TIPS = {
	"Fast brainrots run away - chase them until they're tired! 💦",
	"Heavy brainrots pull back on the rope. Tap FAST! 🏋️",
	"Dodgy brainrots hop aside - throw when they're tired 💨",
	"Brainrots on your ranch grow up and MEGA EVOLVE ✨",
	"Find every brainrot in a zone to claim its INDEX reward 📖",
	"Upgrade Lasso Power to open new zones 💪",
	"Gold, Diamond and Rainbow brainrots earn way more 🌈",
	"Lasso brainrots off players running home to steal them 🦹",
	"Rebirth to earn more cash forever ♻️",
	"Your ranch keeps earning while you're away 💰",
}
local DECOR = { "🦆", "🐸", "🍞", "🦈", "🐢", "🦙", "🌵", "🦖", "🐧", "🍕" }
local DECOR_POS = {
	{ 0.08, 0.16 }, { 0.92, 0.14 }, { 0.14, 0.5 }, { 0.87, 0.47 }, { 0.07, 0.84 },
	{ 0.93, 0.82 }, { 0.3, 0.08 }, { 0.7, 0.07 }, { 0.23, 0.9 }, { 0.78, 0.91 },
}

----------------------------------------------------------------------
-- helpers
----------------------------------------------------------------------
local kp = NumberSequenceKeypoint.new

local function corner(parent: Instance, radius: UDim)
	local c = Instance.new("UICorner")
	c.CornerRadius = radius
	c.Parent = parent
end

local function stroke(parent: Instance, thickness: number, contextual: boolean?): UIStroke
	local s = Instance.new("UIStroke")
	s.Thickness = thickness
	s.Color = INK
	s.ApplyStrokeMode = contextual and Enum.ApplyStrokeMode.Contextual or Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

local function text(parent: Instance, str: string, size: UDim2, pos: UDim2, strokeThickness: number): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.AnchorPoint = Vector2.new(0.5, 0)
	l.Size = size
	l.Position = pos
	l.Font = FONT
	l.TextScaled = true
	l.Text = str
	l.TextColor3 = WHITE
	if strokeThickness > 0 then
		stroke(l, strokeThickness, true)
	end
	l.Parent = parent
	return l
end

local function tween(obj: Instance, info: TweenInfo, props: { [string]: any }): Tween
	local t = TweenService:Create(obj, info, props)
	t:Play()
	return t
end

----------------------------------------------------------------------
-- build
----------------------------------------------------------------------
local player = Players.LocalPlayer
while not player do
	task.wait()
	player = Players.LocalPlayer
end
local playerGui = player:WaitForChild("PlayerGui")

local gui = Instance.new("ScreenGui")
gui.Name = "LoadingScreen"
gui.IgnoreGuiInset = true
gui.DisplayOrder = 1000
gui.ResetOnSpawn = false
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

local bg = Instance.new("Frame")
bg.Name = "Background"
bg.Size = UDim2.fromScale(1, 1)
bg.BackgroundColor3 = WHITE
bg.BorderSizePixel = 0
bg.Active = true -- swallow clicks while loading
bg.Parent = gui
local bgGrad = Instance.new("UIGradient")
bgGrad.Rotation = 90
bgGrad.Color = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(70, 160, 255)),
	ColorSequenceKeypoint.new(0.55, Color3.fromRGB(150, 96, 236)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 120, 150)),
})
bgGrad.Parent = bg

-- slowly turning sun rays behind the title
local RAY_COUNT = 9
local rays: { Frame } = {}
local rayBase: { number } = {}
for i = 1, RAY_COUNT do
	local r = Instance.new("Frame")
	r.Name = "Ray"
	r.AnchorPoint = Vector2.new(0.5, 0.5)
	r.Position = UDim2.fromScale(0.5, 0.4)
	r.Size = UDim2.new(0, 120, 2.6, 0)
	r.BackgroundColor3 = WHITE
	r.BackgroundTransparency = 0.86
	r.BorderSizePixel = 0
	rayBase[i] = (i - 1) * (180 / RAY_COUNT)
	r.Rotation = rayBase[i]
	local g = Instance.new("UIGradient")
	g.Rotation = 90
	g.Transparency = NumberSequence.new({ kp(0, 1), kp(0.5, 0), kp(1, 1) })
	g.Parent = r
	r.Parent = bg
	rays[i] = r
end

-- floating brainrot-ish emojis
local loops: { Tween } = {}
for i, p in DECOR_POS do
	local d = Instance.new("TextLabel")
	d.Name = "Decor"
	d.BackgroundTransparency = 1
	d.AnchorPoint = Vector2.new(0.5, 0.5)
	d.Position = UDim2.fromScale(p[1], p[2])
	d.Size = UDim2.fromOffset(64, 64)
	d.Font = FONT
	d.TextScaled = true
	d.Text = DECOR[(i - 1) % #DECOR + 1]
	d.TextTransparency = 0.15
	d.Rotation = (i % 2 == 0) and -10 or 10
	d.Parent = bg
	local period = 1.1 + (i % 4) * 0.23
	table.insert(loops, tween(d, TweenInfo.new(period, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), {
		Position = UDim2.new(p[1], 0, p[2], -14),
		Rotation = -d.Rotation,
	}))
end

-- centre: title + spinning lasso + status
local content = Instance.new("Frame")
content.Name = "Content"
content.BackgroundTransparency = 1
content.AnchorPoint = Vector2.new(0.5, 0.5)
content.Position = UDim2.fromScale(0.5, 0.44)
content.Size = UDim2.fromOffset(760, 420)
content.Parent = bg
local contentScale = Instance.new("UIScale")
contentScale.Parent = content

local titleTop = text(content, "LASSO A", UDim2.fromOffset(420, 70), UDim2.new(0.5, 0, 0, 0), 5)
titleTop.Name = "TitleTop"
local titleTopScale = Instance.new("UIScale")
titleTopScale.Scale = 0
titleTopScale.Parent = titleTop

local title = text(content, "BRAINROT!", UDim2.fromOffset(740, 130), UDim2.new(0.5, 0, 0, 58), 7)
title.Name = "Title"
local titleGrad = Instance.new("UIGradient")
titleGrad.Rotation = 90
titleGrad.Color = ColorSequence.new(Color3.fromRGB(255, 246, 130), Color3.fromRGB(255, 150, 40))
titleGrad.Parent = title
local titleScale = Instance.new("UIScale")
titleScale.Scale = 0
titleScale.Parent = title

local RING = 104
local ring = Instance.new("Frame")
ring.Name = "Lasso"
ring.AnchorPoint = Vector2.new(0.5, 0)
ring.Position = UDim2.new(0.5, 0, 0, 214)
ring.Size = UDim2.fromOffset(RING, RING)
ring.BackgroundTransparency = 1
ring.Parent = content
corner(ring, UDim.new(0.5, 0))
local ringStroke = stroke(ring, 10)
ringStroke.Color = WHITE
local ringGrad = Instance.new("UIGradient")
ringGrad.Color = ColorSequence.new(ROPE, ROPE_DARK)
ringGrad.Transparency = NumberSequence.new({ kp(0, 0), kp(0.45, 0.05), kp(1, 0.92) })
ringGrad.Parent = ringStroke
local knot = Instance.new("Frame")
knot.Name = "Knot"
knot.AnchorPoint = Vector2.new(0.5, 0.5)
knot.Size = UDim2.fromOffset(24, 24)
knot.BackgroundColor3 = ROPE_DARK
knot.ZIndex = 3
corner(knot, UDim.new(0.5, 0))
stroke(knot, 2.5)
knot.Parent = ring
local hat = text(ring, "🤠", UDim2.fromOffset(58, 58), UDim2.new(0.5, 0, 0.5, -29), 0)
hat.Name = "Hat"
local KNOT_R = RING / 2 + 5 -- the stroke is drawn outside the frame edge
table.insert(loops, tween(hat, TweenInfo.new(0.55, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), {
	Position = UDim2.new(0.5, 0, 0.5, -35),
}))

local status = text(content, "Loading...", UDim2.fromOffset(520, 40), UDim2.new(0.5, 0, 0, 346), 3)
status.Name = "Status"
status.TextColor3 = Color3.fromRGB(255, 240, 190)

-- bottom: tip + progress bar
local bottom = Instance.new("Frame")
bottom.Name = "Bottom"
bottom.BackgroundTransparency = 1
bottom.AnchorPoint = Vector2.new(0.5, 1)
bottom.Position = UDim2.new(0.5, 0, 1, -34)
bottom.Size = UDim2.fromOffset(620, 92)
bottom.Parent = bg
local bottomScale = Instance.new("UIScale")
bottomScale.Parent = bottom

local tip = text(bottom, "", UDim2.new(1, 0, 0, 32), UDim2.new(0.5, 0, 0, 0), 2.5)
tip.Name = "Tip"
local tipStroke = tip:FindFirstChildOfClass("UIStroke") :: UIStroke

local barBg = Instance.new("Frame")
barBg.Name = "Bar"
barBg.AnchorPoint = Vector2.new(0.5, 0)
barBg.Position = UDim2.new(0.5, 0, 0, 46)
barBg.Size = UDim2.new(1, -40, 0, 32)
barBg.BackgroundColor3 = Color3.fromRGB(34, 26, 58)
barBg.BackgroundTransparency = 0.15
corner(barBg, UDim.new(0, 16))
stroke(barBg, 3)
barBg.Parent = bottom
local fill = Instance.new("Frame")
fill.Name = "Fill"
fill.Size = UDim2.fromScale(0, 1)
fill.BackgroundColor3 = WHITE
corner(fill, UDim.new(0, 16))
local fillGrad = Instance.new("UIGradient")
fillGrad.Rotation = 90
fillGrad.Color = ColorSequence.new(Color3.fromRGB(150, 245, 110), Color3.fromRGB(56, 186, 66))
fillGrad.Parent = fill
fill.Parent = barBg
local shine = Instance.new("Frame")
shine.Name = "Shine"
shine.Position = UDim2.new(0, 6, 0, 4)
shine.Size = UDim2.new(1, -12, 0.3, 0)
shine.BackgroundColor3 = WHITE
shine.BackgroundTransparency = 0.6
shine.BorderSizePixel = 0
corner(shine, UDim.new(0, 6))
shine.Parent = fill
local pct = text(barBg, "0%", UDim2.new(1, 0, 1, -6), UDim2.new(0.5, 0, 0, 3), 2.5)
pct.Name = "Percent"
pct.ZIndex = 3

local skip = Instance.new("TextButton")
skip.Name = "Skip"
skip.AnchorPoint = Vector2.new(1, 1)
skip.Position = UDim2.new(1, -26, 1, -24) -- clear of rounded phone corners
skip.Size = UDim2.fromOffset(110, 40)
skip.BackgroundColor3 = Color3.fromRGB(40, 32, 70)
skip.BackgroundTransparency = 0.25
skip.AutoButtonColor = true
skip.Font = FONT
skip.TextScaled = true
skip.Text = "SKIP ▶"
skip.TextColor3 = WHITE
skip.Visible = false
corner(skip, UDim.new(0, 12))
stroke(skip, 2.5)
local skipPad = Instance.new("UIPadding")
skipPad.PaddingTop = UDim.new(0, 7)
skipPad.PaddingBottom = UDim.new(0, 7)
skipPad.Parent = skip
skip.Parent = bg

-- phones: shrink the fixed-size groups to fit the screen
local function rescale()
	local size = gui.AbsoluteSize
	if size.X <= 0 or size.Y <= 0 then
		return
	end
	local s = math.clamp(math.min(size.Y / 720, size.X / 800), 0.42, 1.25)
	contentScale.Scale = s
	bottomScale.Scale = s
	skip.Size = UDim2.fromOffset(math.floor(110 * math.max(s, 0.7)), math.floor(40 * math.max(s, 0.7)))
end
gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(rescale)

gui.Parent = playerGui
rescale()
-- our screen is up: now hide Roblox's default one
pcall(function()
	ReplicatedFirst:RemoveDefaultLoadingScreen()
end)

----------------------------------------------------------------------
-- animation + waiting
----------------------------------------------------------------------
-- title pops in, then idles with a gentle wobble
tween(titleTopScale, TweenInfo.new(0.45, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
task.delay(0.12, function()
	if not title.Parent then
		return
	end
	tween(titleScale, TweenInfo.new(0.55, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
	title.Rotation = -3
	table.insert(loops, tween(title, TweenInfo.new(1.1, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), {
		Rotation = 3,
	}))
	table.insert(loops, tween(titleTop, TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), {
		Position = UDim2.new(0.5, 0, 0, 6),
	}))
end)

local finished = false
local conn: RBXScriptConnection? = nil

local tipIndex = math.random(1, #TIPS)
tip.Text = "💡 " .. TIPS[tipIndex]
local function nextTip()
	tipIndex = tipIndex % #TIPS + 1
	local info = TweenInfo.new(0.22)
	tween(tip, info, { TextTransparency = 1 })
	tween(tipStroke, info, { Transparency = 1 })
	task.wait(0.24)
	-- the fade-out may have started meanwhile: never bring the tip back on top of it
	if finished or not tip.Parent then
		return
	end
	tip.Text = "💡 " .. TIPS[tipIndex]
	tween(tip, info, { TextTransparency = 0 })
	tween(tipStroke, info, { Transparency = 0 })
end

local skipped = false
skip.Activated:Connect(function()
	skipped = true
end)

local t0 = os.clock()
local shown = 0
local tipAt = TIP_EVERY
local lastStatus = ""
local lastPct = -1

local function fadeOut()
	local info = TweenInfo.new(0.55, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	for _, t in loops do
		t:Cancel()
	end
	for _, d in gui:GetDescendants() do
		if d:IsA("TextLabel") or d:IsA("TextButton") then
			tween(d, info, { TextTransparency = 1, BackgroundTransparency = 1 })
		elseif d:IsA("Frame") then
			tween(d, info, { BackgroundTransparency = 1 })
		elseif d:IsA("UIStroke") then
			tween(d, info, { Transparency = 1 })
		end
	end
	tween(contentScale, info, { Scale = contentScale.Scale * 1.12 })
	tween(content, info, { Position = UDim2.fromScale(0.5, 0.4) })
end

local function finish()
	if finished then
		return
	end
	finished = true
	status.Text = "Let's go! 🤠"
	skip.Visible = false
	task.spawn(function()
		titleScale.Scale = 1
		tween(titleScale, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, true), { Scale = 1.1 })
		task.wait(0.32)
		fadeOut()
		task.wait(0.6)
		if conn then
			conn:Disconnect()
			conn = nil
		end
		gui:Destroy()
	end)
end

conn = RunService.RenderStepped:Connect(function(dt)
	local elapsed = os.clock() - t0

	-- spinning lasso: the gradient's opaque end and the knot travel together
	local a = elapsed * 5.2
	ringGrad.Rotation = math.deg(a) % 360
	knot.Position = UDim2.new(0.5, -math.cos(a) * KNOT_R, 0.5, -math.sin(a) * KNOT_R)
	for i, r in rays do
		r.Rotation = rayBase[i] + elapsed * 7
	end

	if finished then
		return
	end

	local loaded = game:IsLoaded()
	local worldReady = workspace:GetAttribute("WorldReady") == true
	local ready = loaded and worldReady
	local timedOut = elapsed >= MAX_TIME

	local target
	if ready then
		target = 1
	elseif loaded then
		target = 0.6 + 0.32 * (1 - math.exp(-elapsed / 5))
	else
		target = 0.55 * (1 - math.exp(-elapsed / 3))
	end
	if skipped or timedOut then
		target = 1
	else
		target = math.min(target, elapsed / MIN_TIME) -- never race to 100% in the first instant
	end
	shown += (target - shown) * math.min(1, dt * 7)
	if target >= 1 and shown > 0.985 then
		shown = 1
	end
	fill.Size = UDim2.fromScale(shown, 1)
	local p = math.floor(shown * 100 + 0.5)
	if p ~= lastPct then
		lastPct = p
		pct.Text = p .. "%"
	end

	local s = ready and "Ready!" or (loaded and "Building the world..." or "Loading brainrots...")
	if s ~= lastStatus then
		lastStatus = s
		status.Text = s
	end

	if elapsed >= tipAt then
		tipAt += TIP_EVERY
		task.spawn(nextTip)
	end
	if elapsed >= SKIP_AFTER and not skip.Visible then
		skip.Visible = true
	end

	if skipped or timedOut or (ready and elapsed >= MIN_TIME and shown >= 1) then
		finish()
	end
end)

-- Failsafe: if the frame loop above ever errors (it would then error every frame and never call
-- finish), the player must still not be locked behind the loading screen.
task.delay(MAX_TIME + 2, function()
	if not finished and gui.Parent then
		warn("[Loading] frame loop stalled; closing the loading screen")
		pcall(finish)
	end
end)
task.delay(MAX_TIME + 5, function()
	if gui.Parent then
		if conn then
			conn:Disconnect()
			conn = nil
		end
		gui:Destroy()
	end
end)
