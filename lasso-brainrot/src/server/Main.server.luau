-- Server entry point: wires everything together.
local Lighting = game:GetService("Lighting")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local DataService = require(script.Parent.DataService)
local WorldBuilder = require(script.Parent.WorldBuilder)
local Ranch = require(script.Parent.Ranch)
local RanchUpgrades = require(script.Parent.RanchUpgrades)
local Creatures = require(script.Parent.Creatures)

-- Optional features (Sky Auction, travel) live in modules that may be missing or broken: each one is required
-- and started in a pcall, so one broken feature never stops the game (saving, income, catching).
local function optional(name: string): any?
	local inst = script.Parent:FindFirstChild(name)
	if not inst then
		warn("[Main] " .. name .. " is missing: that feature is off")
		return nil
	end
	local ok, mod = pcall(require, inst)
	if not ok or type(mod) ~= "table" then
		warn("[Main] " .. name .. " failed to load: " .. tostring(mod))
		return nil
	end
	return mod
end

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
	"Evolve", -- C->S slot
	"Evolved", -- S->all plotIndex, slot, creatureId, mutation, ownerUserId
	"Dodged", -- S->C uid
	"ThrowRejected", -- S->C uid: the server refused this ThrowLasso (the client drops its lasso-loop effect)
	"ClaimIndex", -- C->S zoneId
	"RanchUpgrade", -- C->S track: buy the next level of Fence / Barn / Pads / Garden
	"RanchPaint", -- C->S paintId: buy (if not owned) and apply a paint
	"RanchBuyDecor", -- C->S decorId: buy a decoration (owned forever)
	"RanchPlaceDecor", -- C->S slot, decorId: place an owned decoration ("" clears the spot)
	"RanchUpgraded", -- S->all plotIndex, kind (track / "Paint" / "Decor"), value, ownerUserId
	"AuctionState", -- S->all state
	"AuctionBid", -- C->S lotId, amount
	"AuctionConsign", -- C->S slot
	"Travel", -- C->S destination ("SkyAuction" | "Ranch" | "Village")
	"TravelFx", -- S->C destination, seconds
} do
	local r = Instance.new("RemoteEvent")
	r.Name = name
	r.Parent = remotesFolder
	Remotes[name] = r
end
for _, name in {
	"GetIndex", -- C->S () -> { Found = {[id]=true}, Mega = {[id]=true}, Claimed = {[zoneId]=bool} }
	"GetRanch", -- C->S () -> RanchUpgrades.GetRanch (levels, paint, decor, totals)
	"GetAuction", -- C->S () -> auction state
} do
	local r = Instance.new("RemoteFunction")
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

-- Sum of IncomeBonus of every claimed index zone (e.g. 0.2 = +20% income).
local function indexBonusOf(data: any): number
	local claimed = data and data.IndexClaimed
	if type(claimed) ~= "table" then
		return 0
	end
	local bonus = 0
	for zoneId, reward in Config.IndexRewards do
		if claimed[tostring(zoneId)] then
			bonus += reward.IncomeBonus or 0
		end
	end
	return math.floor(bonus * 1000 + 0.5) / 1000 -- 0.1 + 0.1 + 0.1 -> 0.3, not 0.30000000000000004
end

function ctx.IndexBonus(player: Player): number
	local profile = DataService.Get(player)
	return profile and indexBonusOf(profile.Data) or 0
end

function ctx.IncomeMult(player: Player): number
	local profile = DataService.Get(player)
	local m = profile and Config.RebirthMult(profile.Data.Rebirths) or 1
	if profile then
		m *= 1 + indexBonusOf(profile.Data)
		m *= 1 + RanchUpgrades.IncomeBonus(profile.Data) -- fence + garden comfort
	end
	if player:GetAttribute("DoubleCash") then
		m *= 2
	end
	return m
end

function ctx.Notify(player: Player, text: string, kind: string?)
	if player.Parent then -- FireClient on a player who already left is useless at best
		Remotes.Notify:FireClient(player, text, kind or "info")
	end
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
	player:SetAttribute("IndexBonus", indexBonusOf(d))
	RanchUpgrades.SyncAttributes(player, d) -- RanchLevel, RanchBonus, Comfort, RanchRev
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		(ls:FindFirstChild("Cash") :: StringValue).Value = Util.Money(d.Cash);
		(ls:FindFirstChild("Rebirths") :: IntValue).Value = d.Rebirths
	end
end

ctx.World = WorldBuilder.Build()
-- the Sky Auction island + village balloon station (nil if that module is missing or broken: the auction
-- then stays idle and travel to it is refused)
do
	local AuctionWorld = optional("AuctionWorld")
	if AuctionWorld and type(AuctionWorld.Build) == "function" then
		local ok, info = pcall(AuctionWorld.Build, ctx.World.Map)
		if ok and type(info) == "table" then
			ctx.SkyAuction = info
		else
			warn("[Main] AuctionWorld.Build failed: " .. tostring(info))
		end
	end
end
-- the loading screen (ReplicatedFirst) waits for this
workspace:SetAttribute("WorldReady", true)
Ranch.Init(ctx)
ctx.Ranch = Ranch
ctx.RanchUp = RanchUpgrades
do
	local ok, err = pcall(RanchUpgrades.Init, ctx)
	if not ok then
		warn("[Main] RanchUpgrades.Init failed: " .. tostring(err))
	end
end
ctx.Creatures = Creatures
-- a creature bug must not take saving, income and purchases down with it
do
	local ok, err = pcall(Creatures.Init, ctx)
	if not ok then
		warn("[Main] Creatures.Init failed: " .. tostring(err))
	end
end

-- Until the Auction module answers, GetAuction says "idle" (an InvokeServer without a handler would hang).
Remotes.GetAuction.OnServerInvoke = function()
	return { Phase = "idle", Queue = {} }
end
-- Sky Auction and travel: ctx.Auction / ctx.Travel are only set while their module started fine.
local function startOptional(name: string): any?
	local mod = optional(name)
	if not mod or type(mod.Init) ~= "function" then
		return nil
	end
	ctx[name] = mod
	local ok, err = pcall(mod.Init, ctx)
	if not ok then
		warn("[Main] " .. name .. ".Init failed: " .. tostring(err))
		ctx[name] = nil
		return nil
	end
	return mod
end
if not startOptional("Auction") then
	local function off(player: Player)
		ctx.Notify(player, "The Sky Auction is closed right now.", "error")
	end
	Remotes.AuctionBid.OnServerEvent:Connect(off)
	Remotes.AuctionConsign.OnServerEvent:Connect(off)
end
if not startOptional("Travel") then
	Remotes.Travel.OnServerEvent:Connect(function(player: Player)
		ctx.Notify(player, "The balloon isn't flying right now.", "error")
	end)
end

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

-- Grants a developer product once per PurchaseId (remembered in the save), and only reports
-- PurchaseGranted after the save holds it, so a failed save means Roblox retries instead of the
-- player losing what they paid for, and a retry never grants twice.
MarketplaceService.ProcessReceipt = function(info)
	local player = Players:GetPlayerByUserId(info.PlayerId)
	local profile = player and DataService.Get(player)
	if not player or not profile then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local d = profile.Data
	local purchaseId = tostring(info.PurchaseId)
	if not d.Receipts[purchaseId] then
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
		d.Receipts[purchaseId] = os.time()
		DataService.TrimReceipts(d.Receipts)
		ctx.Sync(player)
	end
	if not profile.CanSave then
		-- nothing can be stored: grant for testing in Studio, otherwise let Roblox retry next session
		return RunService:IsStudio() and Enum.ProductPurchaseDecision.PurchaseGranted
			or Enum.ProductPurchaseDecision.NotProcessedYet
	end
	if DataService.Save(player) then
		return Enum.ProductPurchaseDecision.PurchaseGranted
	end
	return Enum.ProductPurchaseDecision.NotProcessedYet
end

----------------------------------------------------------------------
-- Players
----------------------------------------------------------------------
-- Teleports the character to its ranch spawn (or the shared spawn when the player has no plot).
local function sendHome(player: Player)
	local char = player.Character
	if not char or not char.Parent then
		return
	end
	local plot = Ranch.GetPlot(player)
	local target: CFrame? = plot and plot.SpawnCFrame or nil
	if not target then
		local sp = ctx.World and ctx.World.Map and ctx.World.Map:FindFirstChildOfClass("SpawnLocation")
		target = sp and (sp.CFrame + Vector3.new(0, 4, 0)) or nil
	end
	if target then
		char:PivotTo(target)
	end
end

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

local started: { [Player]: boolean } = {}
local waitingForPlot: { [Player]: boolean } = {} -- joined while all plots were taken

-- A plot was freed: hand it to a player who joined while the server was full.
local function givePlotToWaiting()
	for _, p in Players:GetPlayers() do
		if waitingForPlot[p] then
			if not DataService.Get(p) then
				waitingForPlot[p] = nil
			else
				local plot = Ranch.AssignPlot(p)
				if not plot then
					return -- still none free
				end
				waitingForPlot[p] = nil
				p:SetAttribute("WaitingForPlot", nil)
				Ranch.Rebuild(p)
				ctx.Sync(p)
				ctx.Notify(p, "A ranch is free now and it's yours! Follow the YOUR RANCH marker.", "good")
				return
			end
		end
	end
end

local function onPlayerAdded(player: Player)
	if started[player] then
		return -- PlayerAdded and the startup loop can both see the same player
	end
	started[player] = true
	local profile = DataService.Load(player)
	if not player.Parent then
		DataService.Save(player, true)
		return
	end
	if not profile.CanSave and not RunService:IsStudio() then
		-- Their real save could not be read. Playing on would show an empty ranch (looks like a wipe) and
		-- throw away everything earned this session, so ask them to come back instead.
		DataService.Save(player, true) -- forgets the profile (nothing is written)
		player:Kick("We couldn't load your save because Roblox data servers are busy. Your progress is safe, please rejoin in a moment!")
		return
	end
	local d = profile.Data

	-- sanity clamp (a safety net: DataService already loads every level within Start..Max of this build and
	-- keeps a higher one from a newer update in data.Unknown.Upgrades, so this changes nothing on a normal load)
	for name, u in Config.Upgrades do
		d[name] = math.clamp(math.floor(tonumber(d[name]) or u.Start), u.Start, u.Max)
	end
	-- brainrots this build knows that wait in data.Unknown.Ranch for a free slot (the ranch was full when the save
	-- loaded; DataService puts them back on a later join with a free slot): say so, or they look lost
	local waiting = 0
	local unknown = if type(d.Unknown) == "table" then d.Unknown else {}
	if type(unknown.Ranch) == "table" then
		for _, e in unknown.Ranch do
			-- (one with a Stage above 2, which this build lacks, waits for an updated server, not for a slot)
			if type(e) == "table" and Config.CreatureById[e.Id] and not (type(e.Stage) == "number" and e.Stage > 2) then
				waiting += 1
			end
		end
	end
	-- a Slots level above this build's Max is kept in data.Unknown.Upgrades: the ranch is bigger on an updated
	-- server, and they come back there without selling anything
	local moreSlots = type(unknown.Upgrades) == "table" and type(unknown.Upgrades.Slots) == "table"
	if waiting > 0 and moreSlots then
		local one = waiting == 1
		ctx.Popup(player, if one then "Brainrot waiting" else "Brainrots waiting",
			waiting .. " of your brainrots " .. (if one then "is" else "are") .. " safe but not shown: this server runs an older version with"
				.. " fewer ranch slots. Join a new server to get " .. (if one then "it" else "them") .. " back!")
	elseif waiting == 1 then
		ctx.Popup(player, "Brainrot waiting", "1 of your brainrots is waiting for a free ranch slot. Free up a slot and rejoin to get it back!")
	elseif waiting > 1 then
		ctx.Popup(player, "Brainrots waiting", waiting .. " of your brainrots are waiting for a free ranch slot. Free up slots and rejoin to get them back!")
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

	checkPasses(player) -- yields (UserOwnsGamePassAsync)
	if not player.Parent or DataService.Get(player) ~= profile then
		return -- left meanwhile: PlayerRemoving already saved; don't claim a plot for them
	end
	local plot = Ranch.AssignPlot(player)
	if not plot then
		waitingForPlot[player] = true -- gets the next plot that frees up (see PlayerRemoving)
		player:SetAttribute("WaitingForPlot", true) -- Creatures: "server full" vs. still joining
		ctx.Popup(
			player,
			"Server full",
			"Every ranch on this server is taken. You'll get one as soon as someone leaves, or join another server!"
		)
	end
	Ranch.Rebuild(player)

	-- offline earnings (share and cap from the Barn level)
	local income = Ranch.Income(player)
	if d.LastOnline > 0 and income > 0 then
		local rate, cap = RanchUpgrades.Offline(d)
		local away = math.clamp(os.time() - d.LastOnline, 0, cap)
		-- rounded, not floored: 12 h x 70% must pay 30240, not 30239.999...
		local earned = math.floor(away * income * rate + 0.5)
		if earned > 0 and away > 60 then
			d.Cash += earned
			ctx.Popup(player, "Welcome back!", "Your brainrots earned " .. Util.Money(earned) .. " while you were away (" .. Util.Time(away) .. ").")
		end
	end
	-- from now on saves move LastOnline to now (a save before this point kept the loaded value, so the
	-- time away read above was never overwritten by a write during the join)
	profile.Started = true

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
	readyPlayers[player] = nil
	pendingPopups[player] = nil
	started[player] = nil
	waitingForPlot[player] = nil
	pcall(Creatures.CleanupPlayer, player)
	-- their lot / top bid goes before the plot (the auction unlists the entry on the ranch it still knows)
	if ctx.Auction then
		local ok, err = pcall(ctx.Auction.CleanupPlayer, player)
		if not ok then
			warn("[Main] Auction.CleanupPlayer failed: " .. tostring(err))
		end
	end
	if ctx.Travel and type(ctx.Travel.CleanupPlayer) == "function" then
		pcall(ctx.Travel.CleanupPlayer, player)
	end
	RanchUpgrades.CleanupPlayer(player)
	local hadPlot = Ranch.GetPlot(player) ~= nil
	Ranch.ReleasePlot(player)
	if hadPlot then
		local ok, err = pcall(givePlotToWaiting)
		if not ok then
			warn("[Main] plot hand-over failed: " .. tostring(err))
		end
	end
	DataService.Save(player, true)
end)

game:BindToClose(function()
	local threads = 0
	-- Save(player, true) takes the profile out of All() at once, so calling this again only picks up
	-- profiles whose load finished meanwhile (their lock must be freed too)
	local function releaseAll()
		for player in DataService.All() do
			threads += 1
			task.spawn(function()
				DataService.Save(player, true)
				threads -= 1
			end)
		end
	end
	releaseAll()
	local t0 = os.clock()
	while (threads > 0 or DataService.Pending() > 0) and os.clock() - t0 < 25 do
		task.wait(0.2)
		releaseAll()
	end
end)

Remotes.ClientReady.OnServerEvent:Connect(function(player)
	if readyPlayers[player] then
		return
	end
	readyPlayers[player] = true
	-- wait a moment so the UI is fully built
	task.delay(1, function()
		local list = pendingPopups[player]
		pendingPopups[player] = nil
		if not list or not player.Parent then
			return
		end
		for _, p in list do
			Remotes.Popup:FireClient(player, p[1], p[2])
		end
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
	-- a lot on the auction is taken back before its entry is wiped (ranch upgrades, paint and decor stay)
	if ctx.Auction then
		local ok, err = pcall(ctx.Auction.CancelPlayerLots, player)
		if not ok then
			warn("[Main] Auction.CancelPlayerLots failed: " .. tostring(err))
		end
	end
	d.Rebirths += 1
	d.Cash = 0
	d.Power = Config.Upgrades.Power.Start
	d.Range = Config.Upgrades.Range.Start
	d.Slots = Config.Upgrades.Slots.Start
	d.Ranch = {} -- Index, MegaIndex, IndexClaimed and the ranch upgrades / paint / decor are kept forever
	Ranch.Rebuild(player)
	-- Power is back to the start, so every zone gate closes again for them (the gates span the whole map):
	-- bring them home instead of leaving them locked inside a zone they can no longer catch in.
	sendHome(player)
	ctx.Sync(player)
	ctx.NotifyAll(player.DisplayName .. " rebirthed! (Rebirth " .. d.Rebirths .. ")", "rare")
	ctx.Notify(player, "Income is now x" .. Config.RebirthMult(d.Rebirths) .. " forever!", "good")
	task.spawn(DataService.Save, player)
end)

----------------------------------------------------------------------
-- Evolution
----------------------------------------------------------------------
Remotes.Evolve.OnServerEvent:Connect(function(player, slot)
	if typeof(slot) ~= "number" then
		return
	end
	Ranch.Evolve(player, slot)
end)

----------------------------------------------------------------------
-- Collection index
----------------------------------------------------------------------
local function zoneById(zoneId: number)
	for _, z in Config.Zones do
		if z.Id == zoneId then
			return z
		end
	end
	return nil
end

-- creatures of a zone: total and how many this player has found
local function zoneProgress(data: any, zoneId: number): (number, number)
	local total, found = 0, 0
	for _, def in Config.Creatures do
		if def.Zone == zoneId then
			total += 1
			if data.Index[def.Id] then
				found += 1
			end
		end
	end
	return found, total
end

Remotes.GetIndex.OnServerInvoke = function(player: Player)
	local result = { Found = {}, Mega = {}, Claimed = {} }
	local profile = DataService.Get(player)
	local d = profile and profile.Data
	-- Claimed is a dense array (zone 1..n -> true/false) so it survives remote serialization with number keys
	local maxZone = 0
	for zoneId in Config.IndexRewards do
		if type(zoneId) == "number" and zoneId > maxZone then
			maxZone = zoneId
		end
	end
	for zoneId = 1, maxZone do
		result.Claimed[zoneId] = d ~= nil and d.IndexClaimed[tostring(zoneId)] == true
	end
	if d then
		for id, v in d.Index do
			if v and type(id) == "string" then
				result.Found[id] = true
			end
		end
		for id, v in d.MegaIndex do
			if v and type(id) == "string" then
				result.Mega[id] = true
			end
		end
	end
	return result
end

Remotes.ClaimIndex.OnServerEvent:Connect(function(player, zoneId)
	if typeof(zoneId) ~= "number" or zoneId ~= zoneId or zoneId % 1 ~= 0 then
		return
	end
	local reward = Config.IndexRewards[zoneId]
	local zone = zoneById(zoneId)
	local profile = DataService.Get(player)
	if not reward or not profile then
		return
	end
	local d = profile.Data
	local key = tostring(zoneId)
	local zoneName = zone and zone.Name or ("Zone " .. key)
	if d.IndexClaimed[key] then
		ctx.Notify(player, zoneName .. " reward already claimed!", "info")
		return
	end
	local found, total = zoneProgress(d, zoneId)
	if total == 0 then
		return
	end
	if found < total then
		ctx.Notify(player, "Find every brainrot in " .. zoneName .. " first! (" .. found .. "/" .. total .. ")", "error")
		return
	end
	d.IndexClaimed[key] = true
	d.Cash += reward.Cash
	ctx.Notify(
		player,
		zoneName .. " index complete! +" .. Util.Money(reward.Cash) .. " and +" .. math.floor((reward.IncomeBonus or 0) * 100 + 0.5) .. "% income forever!",
		"rare"
	)
	Ranch.Rebuild(player) -- name tags show the new income
	ctx.Sync(player)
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
				-- per player, so one broken profile can't stop everyone's income
				local ok, err = pcall(function()
					profile.Data.Cash += Ranch.Income(player)
					ctx.Sync(player)
				end)
				if not ok then
					warn("[Main] income tick error for " .. player.Name .. ": " .. tostring(err))
				end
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
	local cc = Lighting:FindFirstChild("GameColor")
	local function tint(color: Color3)
		if cc and cc:IsA("ColorCorrectionEffect") then
			TweenService:Create(cc, TweenInfo.new(2), { TintColor = color }):Play()
		end
	end
	while true do
		task.wait(Config.GoldenHour.Interval)
		goldenUntil = os.time() + Config.GoldenHour.Duration
		workspace:SetAttribute("GoldenUntil", goldenUntil)
		ctx.NotifyAll("GOLDEN HOUR! Rare brainrots and mutations x" .. Config.GoldenHour.Luck .. " for " .. Config.GoldenHour.Duration .. "s!", "rare")
		tint(Color3.fromRGB(255, 225, 160))
		task.wait(Config.GoldenHour.Duration)
		tint(Color3.fromRGB(255, 255, 255))
	end
end)

print("[" .. Config.GameName .. "] server ready")
