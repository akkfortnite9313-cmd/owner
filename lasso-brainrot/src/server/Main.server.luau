-- Server entry point: wires everything together.
local Lighting = game:GetService("Lighting")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local DataService = require(script.Parent.DataService)
local WorldBuilder = require(script.Parent.WorldBuilder)
local Ranch = require(script.Parent.Ranch)
local Creatures = require(script.Parent.Creatures)

----------------------------------------------------------------------
-- Remotes
----------------------------------------------------------------------
local remotesFolder = Instance.new("Folder")
remotesFolder.Name = "Remotes"
local Remotes = {}
for _, name in {
	"ThrowLasso", -- C->S uid
	"TugStart", -- S->C info
	"TugResult", -- C->S success
	"TugEnd", -- S->C success, reason
	"Release", -- C->S
	"BuyUpgrade", -- C->S name
	"Rebirth", -- C->S
	"Notify", -- S->C text, kind
	"Popup", -- S->C title, body
	"Caught", -- S->C creatureId, mutation
	"ClientReady", -- C->S
} do
	local r = Instance.new("RemoteEvent")
	r.Name = name
	r.Parent = remotesFolder
	Remotes[name] = r
end
remotesFolder.Parent = ReplicatedStorage

----------------------------------------------------------------------
-- Shared context passed to modules
----------------------------------------------------------------------
local ctx: any = {
	Remotes = Remotes,
	Data = DataService,
}

local goldenUntil = 0
local readyPlayers: { [Player]: boolean } = {}
local pendingPopups: { [Player]: { { string } } } = {}

function ctx.IsGolden(): boolean
	return os.time() < goldenUntil
end

function ctx.IncomeMult(player: Player): number
	local profile = DataService.Get(player)
	local m = profile and Config.RebirthMult(profile.Data.Rebirths) or 1
	if player:GetAttribute("DoubleCash") then
		m *= 2
	end
	return m
end

function ctx.Notify(player: Player, text: string, kind: string?)
	Remotes.Notify:FireClient(player, text, kind or "info")
end

function ctx.NotifyAll(text: string, kind: string?)
	Remotes.Notify:FireAllClients(text, kind or "info")
end

function ctx.Popup(player: Player, title: string, body: string)
	if readyPlayers[player] then
		Remotes.Popup:FireClient(player, title, body)
	else
		pendingPopups[player] = pendingPopups[player] or {}
		table.insert(pendingPopups[player], { title, body })
	end
end

function ctx.AddCash(player: Player, amount: number)
	local profile = DataService.Get(player)
	if profile then
		profile.Data.Cash += amount
	end
end

-- Pushes data to player attributes (the client UI reads these).
function ctx.Sync(player: Player)
	local profile = DataService.Get(player)
	if not profile then
		return
	end
	local d = profile.Data
	player:SetAttribute("Cash", d.Cash)
	player:SetAttribute("Power", d.Power)
	player:SetAttribute("Range", d.Range)
	player:SetAttribute("Slots", d.Slots)
	player:SetAttribute("Rebirths", d.Rebirths)
	player:SetAttribute("RanchCount", #d.Ranch)
	player:SetAttribute("Income", Ranch.Income(player))
	player:SetAttribute("LuckUntil", d.LuckUntil)
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		(ls:FindFirstChild("Cash") :: StringValue).Value = Util.Money(d.Cash);
		(ls:FindFirstChild("Rebirths") :: IntValue).Value = d.Rebirths
	end
end

ctx.World = WorldBuilder.Build()
Ranch.Init(ctx)
ctx.Ranch = Ranch
Creatures.Init(ctx)
ctx.Creatures = Creatures

----------------------------------------------------------------------
-- Game passes
----------------------------------------------------------------------
local function checkPasses(player: Player)
	for name, id in Config.GamePasses do
		if id ~= 0 then
			local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, id)
			if ok and owns then
				player:SetAttribute(name, true)
			end
		end
	end
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
	if not purchased then
		return
	end
	for name, id in Config.GamePasses do
		if id == passId then
			player:SetAttribute(name, true)
			ctx.Notify(player, "Thanks for your purchase!", "good")
			Ranch.Rebuild(player)
			ctx.Sync(player)
		end
	end
end)

MarketplaceService.ProcessReceipt = function(info)
	local player = Players:GetPlayerByUserId(info.PlayerId)
	local profile = player and DataService.Get(player)
	if not player or not profile then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local d = profile.Data
	if info.ProductId == Config.Products.LuckBoost and info.ProductId ~= 0 then
		d.LuckUntil = math.max(os.time(), d.LuckUntil) + Config.LuckBoostSeconds
		ctx.Notify(player, "Luck Boost active! Catches can turn Gold, Diamond or Rainbow.", "rare")
	elseif info.ProductId == Config.Products.CashPack and info.ProductId ~= 0 then
		local amount = math.max(5000, math.floor(Ranch.Income(player) * 600))
		d.Cash += amount
		ctx.Notify(player, "+" .. Util.Money(amount) .. "!", "money")
	else
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	ctx.Sync(player)
	task.spawn(DataService.Save, player)
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

----------------------------------------------------------------------
-- Players
----------------------------------------------------------------------
local function onCharacter(player: Player, char: Model)
	local hum = char:WaitForChild("Humanoid", 10) :: Humanoid?
	local hrp = char:WaitForChild("HumanoidRootPart", 10) :: BasePart?
	if not hum or not hrp then
		return
	end
	hum.WalkSpeed = Config.WalkSpeed
	local plot = Ranch.GetPlot(player)
	if plot then
		task.defer(function()
			char:PivotTo(plot.SpawnCFrame)
		end)
	end
	hum.Died:Connect(function()
		Creatures.CleanupPlayer(player)
	end)
end

local function onPlayerAdded(player: Player)
	local profile = DataService.Load(player)
	if not player.Parent then
		DataService.Save(player, true)
		return
	end
	local d = profile.Data

	-- sanity clamp
	for name, u in Config.Upgrades do
		d[name] = math.clamp(math.floor(tonumber(d[name]) or u.Start), u.Start, u.Max)
	end

	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local cash = Instance.new("StringValue")
	cash.Name = "Cash"
	cash.Parent = ls
	local reb = Instance.new("IntValue")
	reb.Name = "Rebirths"
	reb.Parent = ls
	ls.Parent = player

	checkPasses(player)
	local plot = Ranch.AssignPlot(player)
	if not plot then
		ctx.Popup(player, "Server full", "No free ranch on this server. Please join another server!")
	end
	Ranch.Rebuild(player)

	-- offline earnings
	local income = Ranch.Income(player)
	if d.LastOnline > 0 and income > 0 then
		local away = math.clamp(os.time() - d.LastOnline, 0, Config.OfflineCapSeconds)
		local earned = math.floor(away * income * Config.OfflineRate)
		if earned > 0 and away > 60 then
			d.Cash += earned
			ctx.Popup(player, "Welcome back!", "Your brainrots earned " .. Util.Money(earned) .. " while you were away (" .. Util.Time(away) .. ").")
		end
	end

	-- daily reward
	local today = math.floor(os.time() / 86400)
	if d.DailyDay ~= today then
		if d.DailyDay == today - 1 then
			d.DailyStreak = math.min(d.DailyStreak + 1, 7)
		else
			d.DailyStreak = 1
		end
		d.DailyDay = today
		local reward = math.max(100 * d.DailyStreak, math.floor(income * 120 * d.DailyStreak))
		d.Cash += reward
		ctx.Popup(player, "Daily Reward - Day " .. d.DailyStreak, "You got " .. Util.Money(reward) .. "! Come back tomorrow for more (streak up to 7 days).")
	end

	ctx.Sync(player)

	player.CharacterAdded:Connect(function(char)
		onCharacter(player, char)
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

Players.PlayerAdded:Connect(onPlayerAdded)
for _, p in Players:GetPlayers() do
	task.spawn(onPlayerAdded, p)
end

Players.PlayerRemoving:Connect(function(player)
	Creatures.CleanupPlayer(player)
	Ranch.ReleasePlot(player)
	DataService.Save(player, true)
	readyPlayers[player] = nil
	pendingPopups[player] = nil
end)

game:BindToClose(function()
	local threads = 0
	for player in DataService.All() do
		threads += 1
		task.spawn(function()
			DataService.Save(player, true)
			threads -= 1
		end)
	end
	local t0 = os.clock()
	while (threads > 0 or DataService.Pending() > 0) and os.clock() - t0 < 25 do
		task.wait(0.2)
	end
end)

Remotes.ClientReady.OnServerEvent:Connect(function(player)
	if readyPlayers[player] then
		return
	end
	readyPlayers[player] = true
	-- wait a moment so the UI is fully built
	task.delay(1, function()
		for _, p in pendingPopups[player] or {} do
			Remotes.Popup:FireClient(player, p[1], p[2])
		end
		pendingPopups[player] = nil
	end)
end)

----------------------------------------------------------------------
-- Shop / rebirth
----------------------------------------------------------------------
Remotes.BuyUpgrade.OnServerEvent:Connect(function(player, name)
	if typeof(name) ~= "string" or not Config.Upgrades[name] then
		return
	end
	local profile = DataService.Get(player)
	if not profile then
		return
	end
	local d = profile.Data
	local u = Config.Upgrades[name]
	if d[name] >= u.Max then
		ctx.Notify(player, u.Display .. " is maxed!", "info")
		return
	end
	local cost = Config.UpgradeCost(name, d[name])
	if d.Cash < cost then
		ctx.Notify(player, "Not enough cash! Need " .. Util.Money(cost), "error")
		return
	end
	d.Cash -= cost
	d[name] += 1
	if name == "Slots" then
		Ranch.Rebuild(player)
	end
	ctx.Sync(player)
	ctx.Notify(player, u.Display .. " upgraded to " .. d[name] .. "!", "good")
end)

Remotes.Rebirth.OnServerEvent:Connect(function(player)
	local profile = DataService.Get(player)
	if not profile then
		return
	end
	local d = profile.Data
	local cost = Config.RebirthCost(d.Rebirths)
	if d.Cash < cost then
		ctx.Notify(player, "You need " .. Util.Money(cost) .. " to rebirth.", "error")
		return
	end
	Creatures.CleanupPlayer(player)
	d.Rebirths += 1
	d.Cash = 0
	d.Power = Config.Upgrades.Power.Start
	d.Range = Config.Upgrades.Range.Start
	d.Slots = Config.Upgrades.Slots.Start
	d.Ranch = {}
	Ranch.Rebuild(player)
	ctx.Sync(player)
	ctx.NotifyAll(player.DisplayName .. " rebirthed! (Rebirth " .. d.Rebirths .. ")", "rare")
	ctx.Notify(player, "Income is now x" .. Config.RebirthMult(d.Rebirths) .. " forever!", "good")
	task.spawn(DataService.Save, player)
end)

----------------------------------------------------------------------
-- Income tick
----------------------------------------------------------------------
task.spawn(function()
	while true do
		task.wait(1)
		for player, profile in DataService.All() do
			if player.Parent then
				profile.Data.Cash += Ranch.Income(player)
				ctx.Sync(player)
			end
		end
	end
end)

-- Autosave
task.spawn(function()
	while true do
		task.wait(90)
		for player in DataService.All() do
			task.spawn(DataService.Save, player)
		end
	end
end)

----------------------------------------------------------------------
-- Golden Hour event: better spawns + mutations for everyone
----------------------------------------------------------------------
task.spawn(function()
	local cc = Lighting:FindFirstChild("GameColor") :: ColorCorrectionEffect
	while true do
		task.wait(Config.GoldenHour.Interval)
		goldenUntil = os.time() + Config.GoldenHour.Duration
		workspace:SetAttribute("GoldenUntil", goldenUntil)
		ctx.NotifyAll("GOLDEN HOUR! Rare brainrots and mutations x" .. Config.GoldenHour.Luck .. " for " .. Config.GoldenHour.Duration .. "s!", "rare")
		TweenService:Create(cc, TweenInfo.new(2), { TintColor = Color3.fromRGB(255, 225, 160) }):Play()
		task.wait(Config.GoldenHour.Duration)
		TweenService:Create(cc, TweenInfo.new(2), { TintColor = Color3.fromRGB(255, 255, 255) }):Play()
	end
end)

print("[" .. Config.GameName .. "] server ready")
