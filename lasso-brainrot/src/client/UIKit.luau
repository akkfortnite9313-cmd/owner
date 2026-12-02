-- Shared look for every client panel (Hud, RANCH, TRAVEL, Sky Auction): chunky cartoon buttons with a
-- vertical gradient, a dark outline and a drop shadow, FredokaOne text with an INK outline, pop-in panels.
-- Plus the small plumbing the panels share: remotes that never block the UI, a RemoteFunction call with a
-- timeout, and a few pooled 2D sounds.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local UIKit = {}

UIKit.FONT = Enum.Font.FredokaOne
UIKit.WHITE = Color3.new(1, 1, 1)
UIKit.INK = Color3.fromRGB(27, 27, 43)
UIKit.GOLD = Color3.fromRGB(255, 210, 60)

UIKit.C = {
	green = Color3.fromRGB(47, 174, 70),
	orange = Color3.fromRGB(255, 138, 28),
	purple = Color3.fromRGB(154, 63, 224),
	blue = Color3.fromRGB(47, 143, 232),
	red = Color3.fromRGB(226, 64, 64),
	grey = Color3.fromRGB(130, 130, 140),
	teal = Color3.fromRGB(28, 184, 168),
	pink = Color3.fromRGB(240, 84, 160),
	brown = Color3.fromRGB(176, 110, 60),
	panel = Color3.fromRGB(255, 246, 228),
	panelDark = Color3.fromRGB(255, 226, 178),
	well = Color3.fromRGB(236, 204, 156),
	textDark = Color3.fromRGB(90, 90, 110),
	textBrown = Color3.fromRGB(122, 84, 52),
	cash = Color3.fromRGB(60, 190, 80),
}

UIKit.KIND_COLORS = {
	info = UIKit.C.blue,
	good = UIKit.C.green,
	error = UIKit.C.red,
	money = UIKit.C.green,
	rare = UIKit.C.purple,
}

-- phones/tablets (touch, no keyboard): cheaper animation budgets
UIKit.IS_TOUCH = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

local FONT, WHITE, INK = UIKit.FONT, UIKit.WHITE, UIKit.INK
local C = UIKit.C

function UIKit.corner(parent: Instance, r: number?): UICorner
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r or 14)
	c.Parent = parent
	return c
end

function UIKit.stroke(parent: Instance, thickness: number?, mode: Enum.ApplyStrokeMode?): UIStroke
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 3
	s.Color = INK
	s.ApplyStrokeMode = mode or Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

-- vertical gradient from a lighter tint to the base colour
function UIKit.gradient(parent: GuiObject, color: Color3)
	local g = parent:FindFirstChild("Grad") :: UIGradient?
	if not g then
		local ng = Instance.new("UIGradient")
		ng.Name = "Grad"
		ng.Rotation = 90
		ng.Parent = parent
		g = ng
	end
	(g :: UIGradient).Color = ColorSequence.new(color:Lerp(WHITE, 0.32), color)
	parent.BackgroundColor3 = WHITE
end

function UIKit.label(parent: Instance, text: string, size: UDim2, pos: UDim2?, color: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = size
	l.Position = pos or UDim2.new()
	l.Font = FONT
	l.TextScaled = true
	l.Text = text
	l.TextColor3 = color or WHITE
	UIKit.stroke(l, 2.5, Enum.ApplyStrokeMode.Contextual)
	l.Parent = parent
	return l
end

-- A UIGradient tints everything its parent draws, text included, so white text on a gradient button would
-- come out button-coloured with only its outline showing. Gradient buttons, pills and dots therefore draw
-- their text in a child label (a gradient never reaches children); the parent's own Text / TextColor3 stay
-- the source of truth (code keeps setting b.Text) and are copied over, the parent's own text is invisible.
local function mirrorText(src: TextLabel | TextButton, strokeThickness: number): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = "Text"
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(1, 1)
	l.Font = FONT
	l.TextScaled = true
	l.Text = src.Text
	l.TextColor3 = src.TextColor3
	l.ZIndex = src.ZIndex
	UIKit.stroke(l, strokeThickness, Enum.ApplyStrokeMode.Contextual)
	l.Parent = src
	src.TextTransparency = 1
	src:GetPropertyChangedSignal("Text"):Connect(function()
		l.Text = src.Text
	end)
	src:GetPropertyChangedSignal("TextColor3"):Connect(function()
		l.TextColor3 = src.TextColor3
	end)
	return l
end
UIKit.mirrorText = mirrorText

-- A "3D" button: container + shadow + gradient button. Returns the TextButton.
function UIKit.button(parent: Instance, text: string, color: Color3, size: UDim2, pos: UDim2?, radius: number?): TextButton
	local holder = Instance.new("Frame")
	holder.Name = text .. "Holder"
	holder.BackgroundTransparency = 1
	holder.Size = size
	holder.Position = pos or UDim2.new()
	holder.Parent = parent

	local shadow = Instance.new("Frame")
	shadow.Name = "Shadow"
	shadow.Size = UDim2.fromScale(1, 1)
	shadow.Position = UDim2.fromOffset(0, 5)
	shadow.BackgroundColor3 = INK
	UIKit.corner(shadow, radius)
	shadow.Parent = holder

	local b = Instance.new("TextButton")
	b.Name = "Button"
	b.Size = UDim2.fromScale(1, 1)
	b.AutoButtonColor = false
	b.Font = FONT
	b.TextScaled = true
	b.Text = text
	b.TextColor3 = WHITE
	UIKit.gradient(b, color)
	UIKit.corner(b, radius)
	UIKit.stroke(b, 3)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.14, 0)
	pad.PaddingBottom = UDim.new(0.14, 0)
	pad.PaddingLeft = UDim.new(0.08, 0)
	pad.PaddingRight = UDim.new(0.08, 0)
	pad.Parent = b
	mirrorText(b, 2.5)
	b.Parent = holder

	-- press feedback: sink into the shadow
	b.MouseButton1Down:Connect(function()
		b.Position = UDim2.fromOffset(0, 4)
	end)
	local function up()
		b.Position = UDim2.fromOffset(0, 0)
	end
	b.MouseButton1Up:Connect(up)
	b.MouseLeave:Connect(up)
	return b
end

function UIKit.paint(b: GuiObject, color: Color3)
	UIKit.gradient(b, color)
end

function UIKit.tween(obj: Instance, info: TweenInfo, props: { [string]: any }): Tween
	local t = TweenService:Create(obj, info, props)
	t:Play()
	return t
end

function UIKit.panel(parent: Instance, size: UDim2, title: string, accent: Color3): Frame
	local f = Instance.new("Frame")
	f.Size = size
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(0.5, 0.5)
	f.BackgroundColor3 = C.panel
	f.Visible = false
	f.Active = true -- a tap on the panel never reaches the world (it would throw the lasso)
	UIKit.corner(f, 22)
	UIKit.stroke(f, 4)
	f.Parent = parent
	local g = Instance.new("UIGradient")
	g.Rotation = 90
	g.Color = ColorSequence.new(C.panel, C.panelDark)
	g.Parent = f

	local header = Instance.new("Frame")
	header.Name = "Header"
	header.Size = UDim2.new(1, 0, 0, 56)
	header.BackgroundColor3 = accent
	UIKit.corner(header, 22)
	UIKit.gradient(header, accent)
	header.Parent = f
	local fill = Instance.new("Frame") -- squares off the header's bottom corners
	fill.BorderSizePixel = 0
	fill.Size = UDim2.new(1, 0, 0, 22)
	fill.Position = UDim2.new(0, 0, 1, -22)
	fill.BackgroundColor3 = accent
	fill.Parent = header
	local title_ = UIKit.label(header, title, UDim2.new(1, -90, 0, 40), UDim2.new(0, 20, 0, 8))
	title_.Name = "Title"
	title_.TextXAlignment = Enum.TextXAlignment.Left

	local close = UIKit.button(f, "X", C.red, UDim2.fromOffset(44, 44), UDim2.new(1, -56, 0, 6), 12)
	close.MouseButton1Click:Connect(function()
		f.Visible = false
	end)
	return f
end

function UIKit.popIn(f: GuiObject)
	local scale = f:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	scale.Parent = f
	scale.Scale = 0.85
	TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

-- small pill-shaped badge (Mega, NEW!, ...)
function UIKit.pill(parent: Instance, text: string, color: Color3, size: UDim2, pos: UDim2, anchor: Vector2?): TextLabel
	local l = Instance.new("TextLabel")
	l.AnchorPoint = anchor or Vector2.zero
	l.Position = pos
	l.Size = size
	l.Font = FONT
	l.TextScaled = true
	l.Text = text
	l.TextColor3 = WHITE
	l.ZIndex = 4
	UIKit.gradient(l, color)
	UIKit.corner(l, 8)
	UIKit.stroke(l, 2)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0, 2)
	pad.PaddingBottom = UDim.new(0, 2)
	pad.PaddingLeft = UDim.new(0, 4)
	pad.PaddingRight = UDim.new(0, 4)
	pad.Parent = l
	mirrorText(l, 1.5)
	l.Parent = parent
	return l
end

-- round "!" / "✓" notification dot
function UIKit.dot(parent: Instance, text: string, color: Color3, size: number, pos: UDim2): TextLabel
	local d = Instance.new("TextLabel")
	d.Name = "Dot"
	d.AnchorPoint = Vector2.new(0.5, 0.5)
	d.Position = pos
	d.Size = UDim2.fromOffset(size, size)
	d.Font = FONT
	d.TextScaled = true
	d.Text = text
	d.TextColor3 = WHITE
	d.ZIndex = 5
	d.Visible = false
	UIKit.gradient(d, color)
	local round = Instance.new("UICorner")
	round.CornerRadius = UDim.new(0.5, 0) -- stays round while the size pulses
	round.Parent = d
	UIKit.stroke(d, 2.5)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.12, 0)
	pad.PaddingBottom = UDim.new(0.12, 0)
	pad.Parent = d
	mirrorText(d, 1.5)
	d.Parent = parent
	return d
end

-- thinner outline for small text (the default 2.5 px stroke eats tiny letters on phones)
function UIKit.thin(l: TextLabel, thickness: number?): TextLabel
	local s = l:FindFirstChildOfClass("UIStroke")
	if s then
		s.Thickness = thickness or 1.6
	end
	return l
end

-- dark text on the cream panels: no outline (an INK outline on INK-ish text only blurs it)
function UIKit.ink(l: TextLabel, color: Color3?): TextLabel
	local s = l:FindFirstChildOfClass("UIStroke")
	if s then
		s.Enabled = false
	end
	l.TextColor3 = color or C.textDark
	return l
end

-- white rounded card with a thin INK border (rows, tiles)
function UIKit.card(parent: Instance, size: UDim2, pos: UDim2?, color: Color3?): Frame
	local f = Instance.new("Frame")
	f.Size = size
	f.Position = pos or UDim2.new()
	f.BackgroundColor3 = color or WHITE
	UIKit.corner(f, 14)
	UIKit.stroke(f, 2.5)
	f.Parent = parent
	return f
end

-- the recessed tan area panels put their content in
function UIKit.well(parent: Instance, size: UDim2, pos: UDim2): Frame
	local w = Instance.new("Frame")
	w.Name = "Well"
	w.Position = pos
	w.Size = size
	w.BackgroundColor3 = C.well
	w.BackgroundTransparency = 0.45
	UIKit.corner(w, 16)
	local s = UIKit.stroke(w, 2)
	s.Transparency = 0.6
	w.Parent = parent
	return w
end

-- vertical scrolling list/grid area (styled like the index pages)
function UIKit.scroller(parent: Instance, name: string): ScrollingFrame
	local sf = Instance.new("ScrollingFrame")
	sf.Name = name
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
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0, 8)
	pad.PaddingBottom = UDim.new(0, 10)
	pad.PaddingLeft = UDim.new(0, 8)
	pad.PaddingRight = UDim.new(0, 14)
	pad.Parent = sf
	sf.Parent = parent
	return sf
end

-- a row of equal tab buttons (one colour per key); the selected one "rises" and the others fade to grey.
function UIKit.tabRow(parent: Instance, keys: { string }, texts: { [string]: string }, colors: { [string]: Color3 }, pos: UDim2, size: UDim2): any
	local row = Instance.new("Frame")
	row.Name = "Tabs"
	row.BackgroundTransparency = 1
	row.Position = pos
	row.Size = size
	row.Parent = parent
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Padding = UDim.new(0, 8)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.Parent = row
	local n = math.max(#keys, 1)
	local tabs = {}
	for i, key in keys do
		local b = UIKit.button(row, texts[key] or key, colors[key] or C.blue, UDim2.new(1 / n, -8 * (n - 1) / n, 1, -6), nil, 12)
		local holder = b.Parent :: Frame
		holder.Name = key .. "Tab"
		holder.LayoutOrder = i
		tabs[key] = { Button = b, Holder = holder }
	end
	return {
		Row = row,
		Tabs = tabs,
		Select = function(selected: string)
			for key, t in tabs do
				local sel = key == selected
				local color = colors[key] or C.blue
				UIKit.paint(t.Button, sel and color or color:Lerp(C.grey, 0.6))
				t.Button.TextColor3 = sel and WHITE or Color3.fromRGB(228, 228, 234)
				t.Holder.Size = UDim2.new(1 / n, -8 * (n - 1) / n, 1, sel and -2 or -8)
			end
		end,
	}
end

----------------------------------------------------------------------
-- Remotes: created by the server; never block the HUD on them.
----------------------------------------------------------------------
local remotesFolder: Instance? = nil
function UIKit.getRemote(name: string, className: string, timeout: number?): Instance?
	if not (remotesFolder and remotesFolder.Parent) then
		remotesFolder = ReplicatedStorage:FindFirstChild("Remotes") or ReplicatedStorage:WaitForChild("Remotes", timeout or 10)
	end
	local folder = remotesFolder
	if not folder then
		return nil
	end
	local r = folder:FindFirstChild(name) or folder:WaitForChild(name, timeout or 10)
	if r and r:IsA(className) then
		return r
	end
	return nil
end

-- FireServer on a RemoteEvent that may not exist yet. Returns true when it was sent. Yields at most a short
-- while for a missing remote, so call it from a button handler (each runs in its own thread).
function UIKit.fire(name: string, ...: any): boolean
	local r = UIKit.getRemote(name, "RemoteEvent", 3)
	if not r then
		warn("[UI] remote " .. name .. " missing")
		return false
	end
	local args = table.pack(...)
	local ok, err = pcall(function()
		(r :: RemoteEvent):FireServer(table.unpack(args, 1, args.n))
	end)
	if not ok then
		warn("[UI] " .. name .. " failed: " .. tostring(err))
	end
	return ok
end

-- InvokeServer with a timeout: a server without an OnServerInvoke (its script broke) never answers, and
-- a panel must never hang on "Loading...". Returns (ok, result).
function UIKit.invoke(name: string, timeout: number): (boolean, any)
	local rf = UIKit.getRemote(name, "RemoteFunction", math.min(timeout, 10))
	if not rf then
		return false, "missing"
	end
	local done = false
	local okResult, result = false, nil
	task.spawn(function()
		local ok, res = pcall(function()
			return (rf :: RemoteFunction):InvokeServer()
		end)
		okResult, result = ok, res
		done = true
	end)
	local t0 = os.clock()
	while not done do
		if os.clock() - t0 > timeout then
			return false, "timeout"
		end
		task.wait(0.05)
	end
	return okResult, result
end

----------------------------------------------------------------------
-- Formatting helpers
----------------------------------------------------------------------
-- finite number or the fallback (remote payloads are untrusted: nil, strings, NaN, inf)
function UIKit.num(v: any, fallback: number): number
	local n = tonumber(v)
	if n == nil or n ~= n or n == math.huge or n == -math.huge then
		return fallback
	end
	return n
end

function UIKit.pct(x: number): string
	return tostring(math.floor(x * 100 + 0.5)) .. "%"
end

-- "0:07" style countdown (whole seconds, rounded up so 0:00 only shows at the very end)
function UIKit.clock(seconds: number): string
	local s = math.max(0, math.ceil(seconds - 1e-6))
	return string.format("%d:%02d", math.floor(s / 60), s % 60)
end

----------------------------------------------------------------------
-- Screen helpers
----------------------------------------------------------------------
-- height of the Roblox top bar in pixels (the HUD's ScreenGui starts below it)
function UIKit.guiInsetY(): number
	local ok, y = pcall(function()
		local topLeft = game:GetService("GuiService"):GetGuiInset()
		return topLeft.Y
	end)
	if ok and type(y) == "number" and y >= 0 and y < 200 then
		return y
	end
	return 58
end

-- The rect (screen pixels, top bar included) of Roblox's touch jump button, as the default PlayerModule
-- places it: 70 px at (W-95, H-90) when the touch area's shorter side is 500 px or less, else 120 px at
-- (W-170, H-210). The touch area is the screen below the top bar.
function UIKit.jumpRect(vw: number, vh: number, insetY: number): { x: number, y: number, w: number, h: number }
	if math.min(vw, vh - insetY) <= 500 then
		return { x = vw - 95, y = vh - 90, w = 70, h = 70 }
	end
	return { x = vw - 170, y = vh - 210, w = 120, h = 120 }
end

----------------------------------------------------------------------
-- 2D sounds (built-in Roblox sounds already used by the game; a missing one only logs a warning)
----------------------------------------------------------------------
UIKit.SND_PING = "rbxasset://sounds/electronicpingshort.wav"
UIKit.SND_CLICK = "rbxasset://sounds/clickfast.wav"
UIKit.SND_SWOOSH = "rbxasset://sounds/swoosh.wav"
UIKit.SND_VICTORY = "rbxasset://sounds/victory.wav"
UIKit.SND_BUTTON = "rbxasset://sounds/button.wav"

local sounds: { [string]: Sound } = {}
function UIKit.play(id: string, volume: number?, speed: number?)
	local key = id .. "|" .. tostring(volume or 0.5)
	local s = sounds[key]
	if not s then
		local ns = Instance.new("Sound")
		ns.SoundId = id
		ns.Volume = volume or 0.5
		ns.Parent = SoundService
		sounds[key] = ns
		s = ns
	end
	local snd = s :: Sound
	snd.PlaybackSpeed = speed or 1
	snd.TimePosition = 0
	snd:Play()
end

return UIKit
