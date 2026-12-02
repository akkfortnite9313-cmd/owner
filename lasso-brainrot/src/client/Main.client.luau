-- Client: input, lasso targeting, tug-of-war minigame, gates, UI updates.
-- Visual effects (blink, ranch idle, growth bars, fireworks, lasso throw...) live in Effects.luau.
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Hud = require(script.Parent.Hud)

local player = Players.LocalPlayer
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local creaturesFolder = workspace:WaitForChild("Creatures")
local map = workspace:WaitForChild("Map")

local ui = Hud.Build()

-- Calls an optional Hud function (Hud may not have every function yet); never throws.
local function callUi(name: string, ...: any)
	local f = ui[name]
	if type(f) == "function" then
		local ok, err = pcall(f, ...)
		if not ok then
			warn("[Client] ui." .. name .. " failed: " .. tostring(err))
		end
	end
end

-- Effects are optional: a broken effect must never break catching brainrots.
local Effects: any = nil
do
	local ok, mod = pcall(function()
		return require(script.Parent:WaitForChild("Effects", 10) :: ModuleScript)
	end)
	if ok and type(mod) == "table" then
		Effects = mod
		local initOk, err = pcall(mod.Init, ui, { CreaturesFolder = creaturesFolder, Map = map })
		if not initOk then
			warn("[Client] effects init failed: " .. tostring(err))
		end
	else
		warn("[Client] effects unavailable: " .. tostring(mod))
	end
end

local function fx(name: string, ...: any)
	local f = Effects and Effects[name]
	if type(f) == "function" then
		local ok, err = pcall(f, ...)
		if not ok then
			warn("[Client] effect " .. name .. " failed: " .. tostring(err))
		end
	end
end

----------------------------------------------------------------------
-- Sounds (built-in Roblox sounds, no upload needed)
----------------------------------------------------------------------
local function sound(id: string, volume: number): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.Parent = SoundService
	return s
end
local sndCatch = sound("rbxasset://sounds/electronicpingshort.wav", 0.6)
local sndTap = sound("rbxasset://sounds/clickfast.wav", 0.35)

----------------------------------------------------------------------
-- Helpers
----------------------------------------------------------------------
local function hrp(): BasePart?
	local char = player.Character
	return char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- Throws (and the green highlight) go up to myRange() + 4. The server accepts up to range + 10
-- (Creatures THROW_RANGE_SLACK): the extra studs absorb replication lag on a target moving away.
local function myRange(): number
	return Config.RangeStuds(player:GetAttribute("Range") or 1)
end

local function isCarrying(): boolean
	local c = player:GetAttribute("Carrying")
	return c ~= nil and c ~= ""
end

-- A carried brainrot is welded above its carrier's head: the server parents that WeldConstraint to the
-- Root (the model's own welds live on the body parts). FindFirstChildOfClass allocates nothing, so
-- this is safe to call per frame.
local function carryWeldOf(model: Model): WeldConstraint?
	local root = model.PrimaryPart
	local w = root and root:FindFirstChildOfClass("WeldConstraint")
	return w
end

local function isMine(model: Model): boolean
	local char = player.Character
	local w = carryWeldOf(model)
	local p0 = w and w.Part0
	return char ~= nil and p0 ~= nil and p0:IsDescendantOf(char)
end

local function zoneRequirement(model: Model): number
	-- stealing from a carrier ignores the zone's Power requirement (same as the server)
	if carryWeldOf(model) then
		return 0
	end
	local zoneId = model:GetAttribute("Zone")
	local zone = type(zoneId) == "number" and Config.Zones[zoneId] or nil
	return zone and zone.Requirement or 0
end

local function canCatchZone(model: Model): boolean
	return (player:GetAttribute("Power") or 1) >= zoneRequirement(model)
end

-- Someone (maybe you) has a rope on it: the server parents the rope Beam "LassoRope" to the Root for
-- the whole tug or steal attempt. FindFirstChild allocates nothing, so this is fine per frame.
local function isRoped(model: Model): boolean
	local root = model.PrimaryPart
	return root ~= nil and root:FindFirstChild("LassoRope") ~= nil
end

-- Same doability test as the server (Creatures.tugParams): a tug no human can win is refused there.
local function canWinTug(model: Model): boolean
	local id = model:GetAttribute("CreatureId")
	local def = if type(id) == "string" then Config.CreatureById[id] else nil
	if not def or not Config.Rarities[def.Rarity] then
		return true -- unknown: let the server decide
	end
	local isSteal = carryWeldOf(model) ~= nil
	local power = tonumber(player:GetAttribute("Power")) or 1
	local gain, decay = Config.TugParams(Config.PowerMult(power, player:GetAttribute("SuperLasso") == true), def.Rarity, isSteal)
	local yankDrain = 0
	local hc = Config.Behaviors.heavy
	if not isSteal and def.Behavior == "heavy" and hc then
		gain *= hc.GainMult
		decay *= hc.DecayMult
		local every = (hc.YankEvery[1] + hc.YankEvery[2]) / 2
		if every > 0 then
			yankDrain = hc.YankAmount / every
		end
	end
	return Config.TugDoable(gain, decay + yankDrain)
end

-- Why the server would refuse a throw at this brainrot right now (nil = it should land). Mirrors the
-- server's checks that the client can see; for the rest the server answers with ThrowRejected.
local function throwBlocker(model: Model): string?
	if isCarrying() then
		return "Bring it home first"
	end
	if player:GetAttribute("PlotIndex") == nil then
		return "Waiting for a free ranch" -- the server refuses throws without one (nowhere to bring it)
	end
	-- roped before zone Power: the server answers "already lassoing" for a tugged one whatever your Power
	if isRoped(model) then
		return "Someone is already lassoing it!"
	end
	if not canCatchZone(model) then
		return "Need Lasso Power " .. zoneRequirement(model)
	end
	if not canWinTug(model) then
		return "Too strong! Upgrade Lasso Power"
	end
	return nil
end

-- Wild brainrot list, refreshed only when the folder changes (no per-frame GetChildren allocation).
local wildList: { Instance } = {}
local wildDirty = true
creaturesFolder.ChildAdded:Connect(function()
	wildDirty = true
end)
creaturesFolder.ChildRemoved:Connect(function()
	wildDirty = true
end)
local function wildModels(): { Instance }
	if wildDirty then
		wildDirty = false
		wildList = creaturesFolder:GetChildren()
	end
	return wildList
end

-- Toasts for repeated button presses ("too far", "nothing in range") at most this often.
local lastHintToast = -math.huge
local function hintToast(text: string, kind: string)
	local now = os.clock()
	if now - lastHintToast < 1.2 then
		return
	end
	lastHintToast = now
	ui.Toast(text, kind)
end

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Include
rayParams.FilterDescendantsInstances = { creaturesFolder }

local function creatureAtScreen(pos: Vector2, fromViewport: boolean): Model?
	local cam = workspace.CurrentCamera
	local ray = fromViewport and cam:ViewportPointToRay(pos.X, pos.Y) or cam:ScreenPointToRay(pos.X, pos.Y)
	local origin = ray.Origin
	-- skip through your own carried brainrot (it sits above your head)
	for _ = 1, 3 do
		local result = workspace:Raycast(origin, ray.Direction * 600, rayParams)
		if not result then
			return nil
		end
		local model = Util.FindCreatureModel(result.Instance, creaturesFolder)
		if not (model and isMine(model)) then
			return model
		end
		origin = result.Position + ray.Direction * 0.1
	end
	return nil
end

-- Closest brainrot (used by the LASSO button and E key); skips your own carried one
local function nearestCreature(): (Model?, number)
	local root = hrp()
	if not root then
		return nil, math.huge
	end
	local myPos = root.Position
	local carrying = isCarrying()
	local best, bestDist = nil, math.huge
	for _, inst in wildModels() do
		if inst:IsA("Model") then
			local model = inst :: Model
			local pp = model.PrimaryPart
			if pp and not (carrying and isMine(model)) then
				local d = (pp.Position - myPos).Magnitude
				if d < bestDist then
					best, bestDist = model, d
				end
			end
		end
	end
	return best, bestDist
end

----------------------------------------------------------------------
-- Tug minigame
----------------------------------------------------------------------
-- the server silently drops throws closer than 0.15 s apart (on arrival): 0.3 s here leaves room for jitter
local THROW_COOLDOWN = 0.3
local YANK_FLOOR = 3 -- a yank alone never drops progress below this (decay still can)
local TUG_END_WAIT = 5 -- safety net: forget a finished tug if TugEnd never arrives

local tug: any = nil
local lastTap = 0
local lastThrow = 0

local function randRange(a: number, b: number): number
	return a + math.random() * (b - a)
end

local function throwAt(model: Model?)
	if tug or not model then
		return
	end
	local root = hrp()
	if not root or not model.PrimaryPart then
		return
	end
	local dist = (model.PrimaryPart.Position - root.Position).Magnitude
	if dist > myRange() + 4 then
		hintToast("Too far! Get closer (range " .. myRange() .. ").", "error")
		return
	end
	local now = os.clock()
	if now - lastThrow < THROW_COOLDOWN then
		return
	end
	lastThrow = now
	Remotes.ThrowLasso:FireServer(model:GetAttribute("Uid"))
	-- local lasso-loop projectile, skipped when the server will refuse the throw anyway (it still gets
	-- the throw and toasts why). If it refuses for a reason we can't see, ThrowRejected drops the loop.
	if throwBlocker(model) == nil then
		fx("Throw", model)
	end
end

local function tap()
	if not tug or tug.Done then
		return
	end
	local now = os.clock()
	if now - lastTap < 1 / Config.Tug.MaxTapsPerSecond then
		return
	end
	lastTap = now
	tug.Progress += tug.Gain
	sndTap:Play()
	ui.PunchTug()
end

local function finishTug(success: boolean)
	if not tug or tug.Done then
		return
	end
	tug.Done = true
	tug.DoneAt = os.clock()
	Remotes.TugResult:FireServer(success)
end

Remotes.TugStart.OnClientEvent:Connect(function(info)
	if type(info) ~= "table" then
		return
	end
	local now = os.clock()
	tug = {
		Progress = tonumber(info.Start) or Config.Tug.StartProgress,
		Gain = tonumber(info.Gain) or 0,
		Decay = tonumber(info.Decay) or 0,
		Timeout = tonumber(info.Timeout) or Config.Tug.Timeout,
		T0 = now,
		Done = false,
		DoneAt = 0,
		NextYank = nil,
	}
	-- heavy brainrots yank the rope back at random intervals (simulated here, see SPEC "heavy")
	if info.Behavior == "heavy" and type(info.YankEvery) == "table" and tonumber(info.YankAmount) then
		local lo = tonumber(info.YankEvery[1]) or 2.5
		local hi = math.max(tonumber(info.YankEvery[2]) or lo, lo)
		if lo > 0 then
			tug.YankMin = lo
			tug.YankMax = hi
			tug.YankAmount = tonumber(info.YankAmount)
			tug.NextYank = now + randRange(lo, hi)
		end
	end
	ui.ShowTug(info)
	ui.UpdateTug(tug.Progress)
end)

Remotes.TugEnd.OnClientEvent:Connect(function(success, reason)
	tug = nil
	ui.HideTug()
	if success then
		sndCatch:Play()
	elseif reason and reason ~= "" then
		ui.Toast(reason, "error")
	end
end)

RunService.RenderStepped:Connect(function(dt)
	if tug and tug.Done and os.clock() - tug.DoneAt > TUG_END_WAIT then
		-- the server always answers TugResult with TugEnd; never stay stuck in PULL mode if it didn't
		tug = nil
		ui.HideTug()
	end
	if tug and not tug.Done then
		local now = os.clock()
		tug.Progress -= tug.Decay * dt
		if tug.NextYank and now >= tug.NextYank then
			local p = tug.Progress
			tug.Progress = math.max(p - tug.YankAmount, math.min(p, YANK_FLOOR))
			tug.NextYank = now + randRange(tug.YankMin, tug.YankMax)
			callUi("Yank")
			fx("Yank")
		end
		ui.UpdateTug(tug.Progress)
		local elapsed = now - tug.T0
		if tug.Progress >= 100 then
			finishTug(true)
		elseif (tug.Progress <= 0 and elapsed > 0.5) or elapsed > tug.Timeout then
			finishTug(false)
		end
	end
end)

----------------------------------------------------------------------
-- Input
----------------------------------------------------------------------
local function primaryAction()
	if tug then
		tap()
	else
		local model, dist = nearestCreature()
		if model and dist <= myRange() + 4 then
			throwAt(model)
		else
			hintToast("No brainrot in range. Walk closer!", "info")
		end
	end
end

ui.ActionButton.MouseButton1Down:Connect(primaryAction)

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		if tug then
			tap()
		else
			local model = creatureAtScreen(UserInputService:GetMouseLocation(), true)
			if model then
				throwAt(model)
			end
		end
	elseif input.KeyCode == Enum.KeyCode.E or input.KeyCode == Enum.KeyCode.ButtonR2 then
		primaryAction()
	end
end)

UserInputService.TouchTapInWorld:Connect(function(pos, processed)
	if processed then
		return
	end
	if tug then
		tap()
	else
		local model = creatureAtScreen(pos, false)
		if model then
			throwAt(model)
		end
	end
end)

ui.ReleaseButton.MouseButton1Click:Connect(function()
	Remotes.Release:FireServer()
end)

for name, row in ui.ShopRows do
	row.Buy.MouseButton1Click:Connect(function()
		Remotes.BuyUpgrade:FireServer(name)
	end)
end

ui.RebirthButton.MouseButton1Click:Connect(function()
	Remotes.Rebirth:FireServer()
end)

for _, item in ui.StoreButtons do
	item.Button.MouseButton1Click:Connect(function()
		local ok, err = pcall(function()
			if item.Kind == "Pass" then
				if player:GetAttribute(item.Key) then
					ui.Toast("You already own this!", "info")
				else
					MarketplaceService:PromptGamePassPurchase(player, item.Id)
				end
			else
				MarketplaceService:PromptProductPurchase(player, item.Id)
			end
		end)
		if not ok then
			warn("[Client] purchase prompt failed: " .. tostring(err))
			ui.Toast("The store is not available right now.", "error")
		end
	end)
end

----------------------------------------------------------------------
-- Target highlight (shows what you'll catch)
----------------------------------------------------------------------
local highlight = Instance.new("Highlight")
highlight.FillTransparency = 0.75
highlight.OutlineTransparency = 0
highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
highlight.Parent = workspace

local mouseIsPrimary = UserInputService.MouseEnabled and not UserInputService.TouchEnabled

local COLOR_PULL = Color3.fromRGB(60, 200, 90)
local COLOR_CARRY = Color3.fromRGB(140, 140, 140)
local COLOR_READY = Color3.fromRGB(255, 120, 40)
local COLOR_IDLE = Color3.fromRGB(180, 110, 70)
local COLOR_OK = Color3.fromRGB(80, 255, 100)
local COLOR_BAD = Color3.fromRGB(255, 70, 70)

local function withinRange(model: Model, root: BasePart?): boolean
	local pp = model.PrimaryPart
	return root ~= nil and pp ~= nil and (pp.Position - root.Position).Magnitude <= myRange() + 4
end

RunService.RenderStepped:Connect(function()
	if tug then
		highlight.Adornee = nil
		-- 4th argument: pulse the button (C2 Hud.SetAction)
		ui.SetAction("💪 PULL!", COLOR_PULL, "", true)
		return
	end
	local root = hrp()
	-- mouse hover wins when it is in range; otherwise the nearest brainrot in range (what LASSO/E throws at)
	local hover: Model? = nil
	if mouseIsPrimary then
		hover = creatureAtScreen(UserInputService:GetMouseLocation(), true)
	end
	local target: Model? = nil
	local inRange = false
	if hover and withinRange(hover, root) then
		target, inRange = hover, true
	else
		local nearest, dist = nearestCreature()
		if nearest and dist <= myRange() + 4 then
			target, inRange = nearest, true
		else
			target = hover -- out of range: shown red
		end
	end
	highlight.Adornee = target
	local blocker: string? = nil
	if target then
		blocker = if inRange then throwBlocker(target) else "Too far"
		local c = if blocker == nil then COLOR_OK else COLOR_BAD
		highlight.OutlineColor = c
		highlight.FillColor = c
	end
	if isCarrying() then
		ui.SetAction("🤠 LASSO", COLOR_CARRY, "Bring it home first", false)
	elseif target and inRange then
		if blocker == nil then
			ui.SetAction("🤠 LASSO", COLOR_READY, "Tap LASSO, click it or press E", true)
		else
			ui.SetAction("🤠 LASSO", COLOR_CARRY, blocker, false)
		end
	else
		ui.SetAction("🤠 LASSO", COLOR_IDLE, "Walk up to a brainrot", false)
	end
end)

----------------------------------------------------------------------
-- Gates: open locally once you have enough Power
----------------------------------------------------------------------
local function refreshGates()
	local power = player:GetAttribute("Power") or 1
	local gates = map:FindFirstChild("Gates")
	if not gates then
		return
	end
	for _, gate in gates:GetChildren() do
		if gate:IsA("BasePart") then
			local req = gate:GetAttribute("Requirement") or 1
			local open = power >= req
			gate.CanCollide = not open
			gate.Transparency = open and 0.85 or 0.3
			gate.Color = open and Color3.fromRGB(80, 255, 120) or Color3.fromRGB(255, 60, 60)
			for _, sg in gate:GetChildren() do
				local l = sg:FindFirstChild("Label")
				if l and l:IsA("TextLabel") then
					l.Text = open and "UNLOCKED" or ("LOCKED - Lasso Power " .. req .. " needed")
				end
			end
		end
	end
end

----------------------------------------------------------------------
-- "YOUR RANCH" marker
----------------------------------------------------------------------
local ranchMarker: BillboardGui? = nil

local function ranchMarkerText(): string
	return isCarrying() and "BRING IT HERE!" or "YOUR RANCH"
end

local function refreshMarker()
	local idx = player:GetAttribute("PlotIndex")
	if not idx then
		return
	end
	local plot = map:WaitForChild("Plots"):WaitForChild("Plot" .. idx, 10)
	local base = plot and plot:WaitForChild("Base", 10)
	if not base then
		return
	end
	if not ranchMarker or not ranchMarker.Parent then
		local g = Instance.new("BillboardGui")
		g.Name = "RanchMarker"
		g.ResetOnSpawn = false -- survive respawns (it lives directly in PlayerGui)
		g.Size = UDim2.fromOffset(200, 50)
		g.StudsOffset = Vector3.new(0, 14, 0)
		g.AlwaysOnTop = true
		g.LightInfluence = 0
		local l = Instance.new("TextLabel")
		l.Size = UDim2.fromScale(1, 1)
		l.BackgroundTransparency = 1
		l.Font = Enum.Font.FredokaOne
		l.TextScaled = true
		l.TextColor3 = Color3.fromRGB(255, 230, 80)
		l.TextStrokeTransparency = 0
		l.Text = ranchMarkerText()
		l.Parent = g
		g.Parent = player:WaitForChild("PlayerGui")
		ranchMarker = g
	end
	(ranchMarker :: BillboardGui).Adornee = base
end

----------------------------------------------------------------------
-- Attribute listeners
----------------------------------------------------------------------
player:GetAttributeChangedSignal("Power"):Connect(refreshGates)
player:GetAttributeChangedSignal("PlotIndex"):Connect(function()
	task.spawn(refreshMarker)
end)
-- The gates are built after the map folder appears: never block the rest of this script on them.
task.spawn(function()
	local gates = map:FindFirstChild("Gates") or map:WaitForChild("Gates")
	local pending = false
	gates.ChildAdded:Connect(function()
		-- a gate's attribute and labels can arrive just after the part itself
		if not pending then
			pending = true
			task.delay(0.3, function()
				pending = false
				refreshGates()
			end)
		end
	end)
	refreshGates()
end)
player:GetAttributeChangedSignal("Carrying"):Connect(function()
	ui.SetCarry(player:GetAttribute("Carrying"))
	if ranchMarker then
		local l = ranchMarker:FindFirstChildOfClass("TextLabel")
		if l then
			l.Text = ranchMarkerText()
		end
	end
end)
for _, attr in { "Cash", "Income", "Power", "Range", "Slots", "Rebirths", "RanchCount", "IndexBonus" } do
	player:GetAttributeChangedSignal(attr):Connect(ui.Refresh)
end

----------------------------------------------------------------------
-- Remotes
----------------------------------------------------------------------
Remotes.Notify.OnClientEvent:Connect(function(text, kind)
	ui.Toast(text, kind)
end)
Remotes.Popup.OnClientEvent:Connect(function(title, body)
	ui.Popup(title, body)
end)
Remotes.Caught.OnClientEvent:Connect(function(creatureId, mutation)
	if Effects then
		fx("Caught", creatureId, mutation)
	else
		sndCatch:Play()
	end
end)

-- remotes added in v3: connect if the server has them
local function onRemote(name: string, handler: (...any) -> ())
	task.spawn(function()
		local r = Remotes:FindFirstChild(name) or Remotes:WaitForChild(name, 15)
		if r and r:IsA("RemoteEvent") then
			r.OnClientEvent:Connect(handler)
		else
			warn("[Client] remote " .. name .. " missing")
		end
	end)
end
onRemote("Evolved", function(plotIndex, slot, creatureId, mutation, ownerUserId)
	fx("Evolved", plotIndex, slot, creatureId, mutation, ownerUserId)
end)
onRemote("ThrowRejected", function(uid)
	fx("ThrowRejected", uid)
end)
-- v4: ranch upgrade fireworks and the Sky Auction stage (the panels in Hud listen for their own data)
onRemote("RanchUpgraded", function(plotIndex, kind, value, ownerUserId)
	fx("RanchUpgraded", plotIndex, kind, value, ownerUserId)
end)
onRemote("AuctionState", function(state)
	fx("AuctionState", state)
end)
onRemote("Dodged", function(uid)
	if Effects then
		fx("Dodged", uid)
	else
		ui.Toast("It dodged! Wait until it's tired 💦", "error")
	end
end)

-- banner: golden hour + luck boost timers (server clock, so a wrong phone clock can't skew it)
task.spawn(function()
	while true do
		local now = workspace:GetServerTimeNow()
		local parts = {}
		local golden = workspace:GetAttribute("GoldenUntil") or 0
		if golden > now then
			table.insert(parts, "GOLDEN HOUR " .. Util.Time(golden - now))
		end
		local luck = player:GetAttribute("LuckUntil") or 0
		if luck > now then
			table.insert(parts, "LUCK BOOST " .. Util.Time(luck - now))
		end
		ui.SetBanner(table.concat(parts, "   |   "))
		task.wait(0.5)
	end
end)

refreshGates()
task.spawn(refreshMarker)
ui.Refresh()
ui.SetCarry(player:GetAttribute("Carrying"))
Remotes.ClientReady:FireServer()
