-- TRAVEL menu and the balloon flight overlay (docs/SPEC_v4.md section 6).
-- The menu fires the Travel remote ("SkyAuction" | "Ranch"); the server answers with TravelFx(destination,
-- seconds) and moves the character 0.9 s later, while this overlay covers the screen: a sky gradient, clouds
-- streaming past and a hot-air balloon rising, then it fades out.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local UIKit = require(script.Parent:WaitForChild("UIKit", 10) :: ModuleScript)

local player = Players.LocalPlayer

local TravelUI = {}

local WHITE, INK = UIKit.WHITE, UIKit.INK
local C = UIKit.C
local label, button, corner, stroke, ink = UIKit.label, UIKit.button, UIKit.corner, UIKit.stroke, UIKit.ink

local FADE_IN = 0.22
local FADE_OUT = 0.35
local CLOUDS = 7
local SKY_COLOR = Color3.fromRGB(150, 110, 240)
local RANCH_COLOR = Color3.fromRGB(70, 180, 80)

local DEST_TEXT = {
	SkyAuction = "Flying to the Sky Auction...",
	Ranch = "Flying home to your ranch...",
	Village = "Flying back to the village...",
}

local function isCarrying(): boolean
	local c = player:GetAttribute("Carrying")
	return c ~= nil and c ~= ""
end

----------------------------------------------------------------------
-- Flight overlay (built on first use; one ScreenGui above the HUD)
----------------------------------------------------------------------
type Fade = { Obj: Instance, Prop: string, Base: number }

local function buildOverlay(playerGui: Instance): any
	local screen = Instance.new("ScreenGui")
	screen.Name = "TravelFx"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true -- covers the top bar too
	screen.DisplayOrder = 20
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.Enabled = false

	local fades: { Fade } = {}
	local function fadeable(obj: Instance, prop: string, base: number)
		table.insert(fades, { Obj = obj, Prop = prop, Base = base })
	end

	local sky = Instance.new("Frame")
	sky.Name = "Sky"
	sky.Size = UDim2.fromScale(1, 1)
	sky.BorderSizePixel = 0
	sky.BackgroundColor3 = WHITE
	local sg = Instance.new("UIGradient")
	sg.Rotation = 90
	sg.Color = ColorSequence.new(Color3.fromRGB(70, 140, 250), Color3.fromRGB(196, 236, 255))
	sg.Parent = sky
	sky.Parent = screen
	fadeable(sky, "BackgroundTransparency", 0)

	local sun = Instance.new("Frame")
	sun.Name = "Sun"
	sun.AnchorPoint = Vector2.new(0.5, 0.5)
	sun.Position = UDim2.fromScale(0.82, 0.18)
	sun.Size = UDim2.fromScale(0.16, 0.16)
	sun.BackgroundColor3 = Color3.fromRGB(255, 240, 150)
	local sunC = Instance.new("UICorner")
	sunC.CornerRadius = UDim.new(0.5, 0)
	sunC.Parent = sun
	local sunAspect = Instance.new("UIAspectRatioConstraint")
	sunAspect.AspectRatio = 1
	sunAspect.Parent = sun
	sun.Parent = sky
	fadeable(sun, "BackgroundTransparency", 0.15)

	-- clouds: three puffs each, streaming downwards (we are rising)
	local clouds = {}
	for i = 1, CLOUDS do
		local cl = Instance.new("Frame")
		cl.Name = "Cloud" .. i
		cl.AnchorPoint = Vector2.new(0.5, 0.5)
		cl.BackgroundTransparency = 1
		cl.Size = UDim2.fromScale(0.22, 0.1)
		cl.ZIndex = 2
		cl.Parent = sky
		local puffs = { { 0, 0.3, 0.5, 0.7 }, { 0.25, 0, 0.5, 1 }, { 0.55, 0.25, 0.45, 0.75 } }
		local base = if i % 2 == 0 then 0.25 else 0.08
		for _, pf in puffs do
			local p = Instance.new("Frame")
			p.Name = "Puff"
			p.Position = UDim2.fromScale(pf[1], pf[2])
			p.Size = UDim2.fromScale(pf[3], pf[4])
			p.BackgroundColor3 = WHITE
			p.BorderSizePixel = 0
			p.ZIndex = 2
			local pc = Instance.new("UICorner")
			pc.CornerRadius = UDim.new(0.5, 0)
			pc.Parent = p
			p.Parent = cl
			fadeable(p, "BackgroundTransparency", base)
		end
		clouds[i] = cl
	end

	-- the balloon: striped envelope, skirt, ropes, basket
	local balloon = Instance.new("Frame")
	balloon.Name = "Balloon"
	balloon.AnchorPoint = Vector2.new(0.5, 0.5)
	balloon.BackgroundTransparency = 1
	balloon.Position = UDim2.fromScale(0.5, 1.2)
	balloon.Size = UDim2.fromOffset(170, 260)
	balloon.ZIndex = 3
	balloon.Parent = sky
	local env = Instance.new("Frame")
	env.Name = "Envelope"
	env.Size = UDim2.fromOffset(170, 180)
	env.BackgroundColor3 = WHITE
	env.ZIndex = 3
	local ec = Instance.new("UICorner")
	ec.CornerRadius = UDim.new(0.5, 0)
	ec.Parent = env
	local es = stroke(env, 4)
	local stripes = Instance.new("UIGradient")
	local red, cream = Color3.fromRGB(232, 60, 70), Color3.fromRGB(255, 244, 222)
	stripes.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, red),
		ColorSequenceKeypoint.new(0.199, red),
		ColorSequenceKeypoint.new(0.2, cream),
		ColorSequenceKeypoint.new(0.399, cream),
		ColorSequenceKeypoint.new(0.4, red),
		ColorSequenceKeypoint.new(0.599, red),
		ColorSequenceKeypoint.new(0.6, cream),
		ColorSequenceKeypoint.new(0.799, cream),
		ColorSequenceKeypoint.new(0.8, red),
		ColorSequenceKeypoint.new(1, red),
	})
	stripes.Parent = env
	env.Parent = balloon
	fadeable(env, "BackgroundTransparency", 0)
	fadeable(es, "Transparency", 0)
	local skirt = Instance.new("Frame")
	skirt.Name = "Skirt"
	skirt.AnchorPoint = Vector2.new(0.5, 0)
	skirt.Position = UDim2.fromOffset(85, 170)
	skirt.Size = UDim2.fromOffset(64, 20)
	skirt.BackgroundColor3 = Color3.fromRGB(190, 40, 52)
	skirt.ZIndex = 4
	corner(skirt, 6)
	local ss = stroke(skirt, 3)
	skirt.Parent = balloon
	fadeable(skirt, "BackgroundTransparency", 0)
	fadeable(ss, "Transparency", 0)
	for _, side in { -1, 1 } do
		local rope = Instance.new("Frame")
		rope.Name = "Rope"
		rope.AnchorPoint = Vector2.new(0.5, 0)
		rope.Position = UDim2.fromOffset(85 + side * 24, 188)
		rope.Size = UDim2.fromOffset(4, 36)
		rope.Rotation = -side * 6
		rope.BackgroundColor3 = INK
		rope.BorderSizePixel = 0
		rope.ZIndex = 3
		rope.Parent = balloon
		fadeable(rope, "BackgroundTransparency", 0)
	end
	local basket = Instance.new("Frame")
	basket.Name = "Basket"
	basket.AnchorPoint = Vector2.new(0.5, 0)
	basket.Position = UDim2.fromOffset(85, 220)
	basket.Size = UDim2.fromOffset(60, 38)
	basket.BackgroundColor3 = C.brown
	basket.ZIndex = 4
	corner(basket, 8)
	local bs = stroke(basket, 3)
	basket.Parent = balloon
	fadeable(basket, "BackgroundTransparency", 0)
	fadeable(bs, "Transparency", 0)

	local text = Instance.new("TextLabel")
	text.Name = "Text"
	text.AnchorPoint = Vector2.new(0.5, 0.5)
	text.Position = UDim2.fromScale(0.5, 0.16)
	text.Size = UDim2.fromScale(0.8, 0.11)
	text.BackgroundTransparency = 1
	text.Font = UIKit.FONT
	text.TextScaled = true
	text.TextColor3 = WHITE
	text.ZIndex = 5
	text.Text = ""
	local ts = stroke(text, 5, Enum.ApplyStrokeMode.Contextual)
	local tsz = Instance.new("UITextSizeConstraint")
	tsz.MaxTextSize = 64
	tsz.Parent = text
	text.Parent = sky
	fadeable(text, "TextTransparency", 0)
	fadeable(ts, "Transparency", 0)

	-- offsets (the balloon) shrink on small screens like the HUD does
	local uiScale = Instance.new("UIScale")
	uiScale.Parent = screen

	screen.Parent = playerGui
	return { Screen = screen, Fades = fades, Clouds = clouds, Balloon = balloon, Text = text, Scale = uiScale }
end

----------------------------------------------------------------------
-- Build
----------------------------------------------------------------------
-- hooks: Toast(text, kind), AuctionSummary() -> string? (live lot line), WatchAuction() (pins the auction panel)
function TravelUI.Build(gui: ScreenGui, hooks: any): any
	local f = UIKit.panel(gui, UDim2.fromOffset(460, 372), "🎈 TRAVEL", C.pink)
	f.Name = "TravelPanel"

	local function option(text: string, sub: string, color: Color3, y: number, h: number): (TextButton, TextLabel)
		local b = button(f, "", color, UDim2.new(1, -40, 0, h), UDim2.fromOffset(20, y), 16)
		local holder = b.Parent :: Frame
		holder.Name = text .. "Holder"
		local main = label(b, text, UDim2.fromScale(1, 0.6), UDim2.new())
		main.Name = "Main"
		local subl = UIKit.thin(label(b, sub, UDim2.fromScale(1, 0.36), UDim2.fromScale(0, 0.64), Color3.fromRGB(255, 250, 225)), 1.8)
		subl.Name = "Sub"
		return b, subl
	end

	local skyBtn, skySub = option("🎈 Sky Auction", "Bid on rare brainrots!", SKY_COLOR, 70, 86)
	local homeBtn, _homeSub = option("🏠 My Ranch", "Fly home to your brainrots", RANCH_COLOR, 168, 86)
	local watchBtn = button(f, "🔨 Watch the auction", C.orange, UDim2.new(1, -40, 0, 44), UDim2.fromOffset(20, 266), 12)
	;(watchBtn.Parent :: Frame).Name = "WatchHolder"
	local tip = ink(label(f, "Tip: hop into the 🎈 balloon at the village square!", UDim2.new(1, -40, 0, 22), UDim2.fromOffset(20, 326)), C.textBrown)
	tip.Name = "Tip"

	local lastTrip = -math.huge
	local lastHint = -math.huge
	local function hint(text: string, kind: string)
		local now = os.clock()
		if now - lastHint < 1 then
			return
		end
		lastHint = now
		if hooks.Toast then
			hooks.Toast(text, kind)
		end
	end

	local function go(destination: string)
		if isCarrying() then
			hint("Bring your brainrot home first! 🏃", "error")
			return
		end
		local wait = (Config.Travel.Cooldown or 4) - (os.clock() - lastTrip)
		if wait > 0 then
			hint("The balloon is getting ready... " .. math.ceil(wait) .. "s", "info")
			return
		end
		lastTrip = os.clock()
		f.Visible = false
		task.spawn(UIKit.fire, "Travel", destination)
	end

	skyBtn.MouseButton1Click:Connect(function()
		go("SkyAuction")
	end)
	homeBtn.MouseButton1Click:Connect(function()
		go("Ranch")
	end)
	watchBtn.MouseButton1Click:Connect(function()
		f.Visible = false
		if hooks.WatchAuction then
			hooks.WatchAuction()
		end
	end)

	f:GetPropertyChangedSignal("Visible"):Connect(function()
		if not f.Visible then
			return
		end
		local live = hooks.AuctionSummary and hooks.AuctionSummary()
		skySub.Text = if type(live) == "string" and live ~= "" then live else "Bid on rare brainrots!"
	end)

	----------------------------------------------------------------------
	-- flight overlay
	----------------------------------------------------------------------
	local overlay: any = nil
	local token = 0
	local fadeConn: RBXScriptConnection? = nil
	local motion: { Tween } = {}

	local function applyFade(a: number)
		for _, fd in overlay.Fades do
			(fd.Obj :: any)[fd.Prop] = 1 - (1 - fd.Base) * a
		end
	end

	-- one RenderStepped connection, only while a fade runs (~0.6 s per trip)
	local function fadeTo(target: number, duration: number, done: (() -> ())?)
		if fadeConn then
			fadeConn:Disconnect()
			fadeConn = nil
		end
		local from = if target > 0.5 then 0 else 1
		local t0 = os.clock()
		applyFade(from)
		fadeConn = RunService.RenderStepped:Connect(function()
			local k = math.clamp((os.clock() - t0) / duration, 0, 1)
			applyFade(from + (target - from) * k)
			if k >= 1 then
				if fadeConn then
					fadeConn:Disconnect()
					fadeConn = nil
				end
				if done then
					done()
				end
			end
		end)
	end

	local function stopMotion()
		for _, t in motion do
			t:Cancel()
		end
		table.clear(motion)
	end

	local function flight(destination: any, seconds: any)
		local secs = math.clamp(UIKit.num(seconds, Config.Travel.FlySeconds or 1.6), 0.6, 6)
		if not overlay then
			local pg = gui.Parent or player:FindFirstChildOfClass("PlayerGui")
			if not pg then
				return
			end
			overlay = buildOverlay(pg)
		end
		token += 1
		local my = token
		stopMotion()
		overlay.Text.Text = DEST_TEXT[destination] or "Flying..."
		local cam = workspace.CurrentCamera
		local vy = if cam then cam.ViewportSize.Y else 720
		overlay.Scale.Scale = math.clamp((if vy > 1 then vy else 720) / 720, 0.5, 1.2)
		overlay.Screen.Enabled = true
		fadeTo(1, FADE_IN, nil)
		-- clouds stream down past the rising balloon
		for _, cl in overlay.Clouds do
			local x = math.random() * 1.1 - 0.05
			local y = math.random() * 1.1 - 0.2
			cl.Position = UDim2.fromScale(x, y)
			table.insert(motion, UIKit.tween(cl, TweenInfo.new(secs, Enum.EasingStyle.Linear), { Position = UDim2.fromScale(x, y + 0.8 + math.random() * 0.6) }))
		end
		local balloon = overlay.Balloon :: Frame
		balloon.Position = UDim2.fromScale(0.5, 1.25)
		balloon.Rotation = -4
		table.insert(motion, UIKit.tween(balloon, TweenInfo.new(secs * 0.8, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromScale(0.5, 0.56) }))
		table.insert(motion, UIKit.tween(balloon, TweenInfo.new(0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Rotation = 4 }))
		UIKit.play(UIKit.SND_SWOOSH, 0.6, 0.75)
		task.delay(math.max(secs - FADE_OUT, FADE_IN), function()
			if my ~= token then
				return
			end
			fadeTo(0, FADE_OUT, function()
				if my == token then
					overlay.Screen.Enabled = false
					stopMotion()
				end
			end)
		end)
	end

	task.spawn(function()
		local r = UIKit.getRemote("TravelFx", "RemoteEvent", 30)
		if r then
			(r :: RemoteEvent).OnClientEvent:Connect(function(destination, seconds)
				local ok, err = pcall(flight, destination, seconds)
				if not ok then
					warn("[TravelUI] flight overlay failed: " .. tostring(err))
					if overlay then
						overlay.Screen.Enabled = false
					end
				end
			end)
		end
	end)

	return {
		Panel = f,
		Flight = flight,
		-- a trip with the menu's own checks (carrying, cooldown); the auction panel's FLY THERE uses it
		Go = go,
		IsFlying = function(): boolean
			return overlay ~= nil and overlay.Screen.Enabled
		end,
	}
end

return TravelUI
