-- Ranch upgrades (Fence / Barn / Pads / Garden), paint and decor: the numbers they give, the four RANCH
-- remotes, GetRanch, the ranch attributes, and the look handed to RanchStyle. See docs/SPEC_v4.md section 2.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local RanchUpgrades = {}
local ctx: any

local SAVE_SOON_COST = 100000 -- purchases this big are stored at once instead of waiting for the autosave

-- Remote spam guard (token bucket per player): bursts of quick taps go through, a flood is dropped. Every
-- accepted request may rebuild ranch pieces that replicate to everyone, so the rate is kept modest.
local BURST = 6
local REFILL = 4 -- requests per second
type Bucket = { Tokens: number, At: number }
local buckets: { [Player]: Bucket } = {}

-- last look handed to RanchStyle per plot (a string key), so unchanged looks are not applied again
local lastKey: { [any]: string } = {}

----------------------------------------------------------------------
-- RanchStyle (written by another owner): required lazily and protected, so a missing or broken module only
-- costs the ranch looks, never the game
----------------------------------------------------------------------
local style: any = nil -- the module table, or false once it failed to load
local function getStyle(): any
	if style ~= nil then
		return style or nil
	end
	local inst = script.Parent:FindFirstChild("RanchStyle")
	if not inst then
		return nil -- not there (yet): looked up again next time, a FindFirstChild is cheap
	end
	local ok, mod = pcall(require, inst)
	if ok and type(mod) == "table" then
		style = mod
	else
		style = false
		warn("[RanchUpgrades] RanchStyle failed to load: " .. tostring(mod))
	end
	return style or nil
end

----------------------------------------------------------------------
-- Numbers
----------------------------------------------------------------------
local function trackLevel(data: any, track: string): number
	local up = type(data) == "table" and data.RanchUp
	local lv = type(up) == "table" and up[track]
	local max = #Config.RanchTracks[track].Levels
	if type(lv) ~= "number" or lv ~= lv then
		return 1
	end
	return math.clamp(math.floor(lv), 1, max)
end

local function levelInfo(data: any, track: string): any
	return Config.RanchTracks[track].Levels[trackLevel(data, track)]
end

-- 0.05 + 0.015 -> 0.065, not 0.065000000000000002
local function round4(x: number): number
	return math.floor(x * 10000 + 0.5) / 10000
end

function RanchUpgrades.Levels(data: any): { [string]: number }
	local out = {}
	for _, track in Config.RanchTrackOrder do
		out[track] = trackLevel(data, track)
	end
	return out
end

function RanchUpgrades.RanchLevel(data: any): number
	return Config.RanchLevel(RanchUpgrades.Levels(data))
end

-- Unlocked decor spots (Garden level).
function RanchUpgrades.DecorSlots(data: any): number
	local n = tonumber(levelInfo(data, "Garden").DecorSlots) or 0
	return math.clamp(math.floor(n), 0, Config.DecorSlotsMax)
end

-- The decor id placed in that spot if it is valid (known, owned, not already in an earlier spot), else nil.
local function placedIn(data: any, slot: number, seen: { [string]: boolean }?): string?
	local decor = type(data) == "table" and data.Decor
	local owned = type(data) == "table" and data.DecorOwned
	local id = type(decor) == "table" and decor[tostring(slot)]
	if type(id) ~= "string" or not Config.DecorById[id] then
		return nil
	end
	if type(owned) == "table" and not owned[id] then
		return nil
	end
	if seen then
		if seen[id] then
			return nil
		end
		seen[id] = true
	end
	return id
end

-- Sum of Comfort of the decor in the unlocked spots.
function RanchUpgrades.Comfort(data: any): number
	local sum = 0
	local seen = {}
	for slot = 1, RanchUpgrades.DecorSlots(data) do
		local id = placedIn(data, slot, seen)
		if id then
			sum += Config.DecorById[id].Comfort or 0
		end
	end
	return sum
end

-- Extra ranch income as a fraction (0.15 = +15%): fence bonus + comfort bonus.
function RanchUpgrades.IncomeBonus(data: any): number
	local fence = tonumber(levelInfo(data, "Fence").Bonus) or 0
	return round4(fence + Config.ComfortBonus(RanchUpgrades.Comfort(data)))
end

-- Offline earnings from the Barn level: (share of income, cap in seconds).
function RanchUpgrades.Offline(data: any): (number, number)
	local lv = levelInfo(data, "Barn")
	local rate = tonumber(lv.OfflineRate) or Config.OfflineRate
	local hours = tonumber(lv.OfflineHours)
	return rate, if hours then math.floor(hours * 3600) else Config.OfflineCapSeconds
end

-- x the evolution time, from the Pads level (1 = normal, 0.6 = 40% faster).
function RanchUpgrades.GrowMult(data: any): number
	local m = tonumber(levelInfo(data, "Pads").GrowMult) or 1
	return if m > 0 then m else 1
end

----------------------------------------------------------------------
-- Look (RanchStyle)
----------------------------------------------------------------------
local function stageOf(entry: any): number
	return entry.Stage == 2 and 2 or 1
end

-- The ranch's highest-income entry (base income: the player's multipliers are the same for every entry);
-- ties keep the lower slot.
local function bestEntry(data: any): any
	local best, bestIncome = nil, -1
	local ranch = type(data) == "table" and data.Ranch
	if type(ranch) ~= "table" then
		return nil
	end
	for _, entry in ranch do
		local def = type(entry) == "table" and Config.CreatureById[entry.Id]
		if def then
			local mega = stageOf(entry) == 2 and Config.Evolution.MegaIncomeMult or 1
			local income = def.Income * Config.MutationMult(entry.Mut) * mega
			if income > bestIncome then
				best, bestIncome = entry, income
			end
		end
	end
	return best
end

-- look = { Fence, Barn, Pads, Garden, Paint, Decor = {[1..10] = decorId or nil} (unlocked spots only),
-- StatueId = creatureId?, StatueStage = 1|2, StatueMut = string }
function RanchUpgrades.Look(data: any): any
	local lv = RanchUpgrades.Levels(data)
	local decor = {}
	local seen = {}
	for slot = 1, RanchUpgrades.DecorSlots(data) do
		decor[slot] = placedIn(data, slot, seen)
	end
	local paint = type(data) == "table" and data.Paint
	if type(paint) ~= "string" or not Config.PaintById[paint] then
		paint = "Classic"
	end
	local look = {
		Fence = lv.Fence,
		Barn = lv.Barn,
		Pads = lv.Pads,
		Garden = lv.Garden,
		Paint = paint,
		Decor = decor,
		StatueStage = 1,
		StatueMut = "Normal",
	}
	local best = bestEntry(data)
	if best then
		look.StatueId = best.Id
		look.StatueStage = stageOf(best)
		look.StatueMut = if type(best.Mut) == "string" then best.Mut else "Normal"
	end
	return look
end

-- A string that changes whenever RanchStyle would draw something different. The statue fields only count
-- while a Statue is placed, so a new best brainrot does not re-apply a ranch without one.
local function lookKey(look: any): string
	local parts = { look.Fence, look.Barn, look.Pads, look.Garden, look.Paint }
	local statue = false
	for slot = 1, Config.DecorSlotsMax do
		local id = look.Decor[slot]
		table.insert(parts, id or "-")
		if id == "Statue" then
			statue = true
		end
	end
	if statue then
		table.insert(parts, look.StatueId or "?")
		table.insert(parts, look.StatueStage)
		table.insert(parts, look.StatueMut)
	end
	return table.concat(parts, "|")
end

-- Hands the player's current look to RanchStyle if it changed since the last time (force: apply anyway).
-- Returns true when RanchStyle.Apply was called.
function RanchUpgrades.ApplyLook(player: Player, force: boolean?): boolean
	local plot = ctx and ctx.Ranch and ctx.Ranch.GetPlot(player)
	local profile = ctx and ctx.Data.Get(player)
	if not plot or not profile then
		return false
	end
	local look = RanchUpgrades.Look(profile.Data)
	local key = lookKey(look)
	if not force and lastKey[plot] == key then
		return false
	end
	local mod = getStyle()
	if not mod or type(mod.Apply) ~= "function" then
		return false -- no RanchStyle: nothing recorded, so a module that shows up later still gets the look
	end
	-- recorded even when Apply fails: retrying the same broken look on every rebuild would only spam warnings
	lastKey[plot] = key
	local ok, err = pcall(mod.Apply, plot, look)
	if not ok then
		warn("[RanchUpgrades] RanchStyle.Apply failed on plot " .. tostring(plot.Index) .. ": " .. tostring(err))
	end
	return true
end

-- The plot was released: back to the default look.
function RanchUpgrades.ResetLook(plot: any)
	lastKey[plot] = nil
	local mod = getStyle()
	if mod and type(mod.Reset) == "function" then
		local ok, err = pcall(mod.Reset, plot)
		if not ok then
			warn("[RanchUpgrades] RanchStyle.Reset failed on plot " .. tostring(plot and plot.Index) .. ": " .. tostring(err))
		end
	end
end

----------------------------------------------------------------------
-- Client data
----------------------------------------------------------------------
-- GetRanch: everything the RANCH panel shows. Decor is a dense array (false = empty) so it survives the
-- remote with number keys.
function RanchUpgrades.GetRanch(player: Player): any
	local profile = ctx and ctx.Data.Get(player)
	local data = if profile then profile.Data else ctx.Data.Default()
	local paintOwned = { Classic = true }
	if type(data.PaintOwned) == "table" then
		for id, v in data.PaintOwned do
			if v == true and type(id) == "string" and Config.PaintById[id] then
				paintOwned[id] = true
			end
		end
	end
	local decorOwned = {}
	if type(data.DecorOwned) == "table" then
		for id, v in data.DecorOwned do
			if v == true and type(id) == "string" and Config.DecorById[id] then
				decorOwned[id] = true
			end
		end
	end
	local decor = table.create(Config.DecorSlotsMax, false)
	for slot = 1, Config.DecorSlotsMax do
		decor[slot] = placedIn(data, slot) or false
	end
	local rate, cap = RanchUpgrades.Offline(data)
	local look = RanchUpgrades.Look(data)
	return {
		Levels = RanchUpgrades.Levels(data),
		Paint = look.Paint,
		PaintOwned = paintOwned,
		DecorOwned = decorOwned,
		Decor = decor,
		Slots = RanchUpgrades.DecorSlots(data),
		Comfort = RanchUpgrades.Comfort(data),
		IncomeBonus = RanchUpgrades.IncomeBonus(data),
		OfflineRate = rate,
		OfflineHours = cap / 3600,
		GrowMult = RanchUpgrades.GrowMult(data),
		RanchLevel = RanchUpgrades.RanchLevel(data),
	}
end

-- Player attributes for the UI (called by ctx.Sync). RanchRev only starts here; Bump moves it.
function RanchUpgrades.SyncAttributes(player: Player, data: any)
	player:SetAttribute("RanchLevel", RanchUpgrades.RanchLevel(data))
	player:SetAttribute("RanchBonus", RanchUpgrades.IncomeBonus(data))
	player:SetAttribute("Comfort", RanchUpgrades.Comfort(data))
	if type(player:GetAttribute("RanchRev")) ~= "number" then
		player:SetAttribute("RanchRev", 0)
	end
end

-- Something on the RANCH panel changed: the client refetches GetRanch.
local function bump(player: Player)
	local rev = player:GetAttribute("RanchRev")
	player:SetAttribute("RanchRev", (if type(rev) == "number" then rev else 0) + 1)
end

function RanchUpgrades.CleanupPlayer(player: Player)
	buckets[player] = nil
end

----------------------------------------------------------------------
-- Remotes
----------------------------------------------------------------------
local function allow(player: Player): boolean
	local now = os.clock()
	local b = buckets[player]
	if not b then
		b = { Tokens = BURST, At = now }
		buckets[player] = b
	end
	b.Tokens = math.min(BURST, b.Tokens + (now - b.At) * REFILL)
	b.At = now
	if b.Tokens < 1 then
		return false
	end
	b.Tokens -= 1
	return true
end

local function refuse(player: Player, text: string)
	ctx.Notify(player, text, "error")
end

-- profile + plot of a player allowed to change their ranch, or nil (after telling them why)
local function owner(player: Player): (any, any)
	local profile = ctx.Data.Get(player)
	if not profile then
		return nil, nil
	end
	local plot = ctx.Ranch.GetPlot(player)
	if not plot then
		refuse(player, "You don't have a ranch yet!")
		return nil, nil
	end
	return profile, plot
end

local function canPay(player: Player, data: any, cost: number): boolean
	if data.Cash < cost then
		refuse(player, "Not enough cash! Need " .. Util.Money(cost))
		return false
	end
	return true
end

-- Everything after a successful change: redraw (pads, income tags, sign, look), tell the player, sync the UI,
-- show the burst to everyone, and store big purchases right away.
local function changed(player: Player, plot: any, kind: string, value: any, text: string, cost: number)
	bump(player)
	ctx.Ranch.Rebuild(player) -- pad glow, ReadyAt/GrowTotal, income tags, sign level
	RanchUpgrades.ApplyLook(player)
	ctx.Notify(player, text, "good")
	ctx.Sync(player)
	local remote = ctx.Remotes.RanchUpgraded
	if remote then
		remote:FireAllClients(plot.Index, kind, value, player.UserId)
	end
	if cost >= SAVE_SOON_COST then
		task.spawn(ctx.Data.Save, player)
	end
end

local function pct(x: number): string
	return tostring(math.floor(x * 100 + 0.5)) .. "%"
end

-- what a track level gives, for the success toast
local function effectText(track: string, lv: any): string
	if track == "Fence" then
		return "+" .. pct(lv.Bonus or 0) .. " ranch income"
	elseif track == "Barn" then
		return pct(lv.OfflineRate or 0) .. " offline income for " .. tostring(lv.OfflineHours or 0) .. "h"
	elseif track == "Pads" then
		return "brainrots grow " .. pct(1 - (lv.GrowMult or 1)) .. " faster"
	elseif track == "Garden" then
		return tostring(lv.DecorSlots or 0) .. " decor spots"
	end
	return ""
end

-- RanchUpgrade(track): buys the next level of a track.
function RanchUpgrades.Upgrade(player: Player, track: any)
	if typeof(track) ~= "string" or not Config.RanchTracks[track] then
		refuse(player, "That upgrade doesn't exist.")
		return
	end
	local profile, plot = owner(player)
	if not profile then
		return
	end
	local data = profile.Data
	local info = Config.RanchTracks[track]
	local lv = trackLevel(data, track)
	local nextLv = info.Levels[lv + 1]
	if not nextLv then
		refuse(player, info.Display .. " is already maxed!")
		return
	end
	local cost = nextLv.Cost or 0
	if not canPay(player, data, cost) then
		return
	end
	local oldGrow = RanchUpgrades.GrowMult(data)
	data.Cash -= cost
	data.RanchUp[track] = lv + 1
	if track == "Pads" then
		-- brainrots still growing finish sooner right away
		ctx.Ranch.RescaleGrowth(player, oldGrow, RanchUpgrades.GrowMult(data))
	end
	local text = (info.Icon or "") .. " " .. info.Display .. " upgraded to " .. nextLv.Name .. "! (" .. effectText(track, nextLv) .. ")"
	changed(player, plot, track, lv + 1, text, cost)
end

-- RanchPaint(paintId): buys the paint if it is not owned yet, then paints the ranch with it.
function RanchUpgrades.Paint(player: Player, paintId: any)
	local paint = typeof(paintId) == "string" and Config.PaintById[paintId]
	if not paint then
		refuse(player, "That paint doesn't exist.")
		return
	end
	local profile, plot = owner(player)
	if not profile then
		return
	end
	local data = profile.Data
	if data.Paint == paintId then
		refuse(player, "Your ranch is already " .. paint.Name .. "!")
		return
	end
	local cost = 0
	if paintId ~= "Classic" and not data.PaintOwned[paintId] then
		cost = paint.Cost or 0
		if not canPay(player, data, cost) then
			return
		end
		data.Cash -= cost
		data.PaintOwned[paintId] = true
	end
	data.Paint = paintId
	local text = if cost > 0
		then "🎨 Bought " .. paint.Name .. " paint for " .. Util.Money(cost) .. "!"
		else "🎨 Ranch painted " .. paint.Name .. "!"
	changed(player, plot, "Paint", paintId, text, cost)
end

-- first unlocked spot with nothing in it, or nil
local function freeSlot(data: any): number?
	for slot = 1, RanchUpgrades.DecorSlots(data) do
		if placedIn(data, slot) == nil then
			return slot
		end
	end
	return nil
end

-- RanchBuyDecor(decorId): buys an item (owned forever, once). It goes straight into the first free garden
-- spot if there is one, so the player sees what they bought.
function RanchUpgrades.BuyDecor(player: Player, decorId: any)
	local item = typeof(decorId) == "string" and Config.DecorById[decorId]
	if not item then
		refuse(player, "That decoration doesn't exist.")
		return
	end
	local profile, plot = owner(player)
	if not profile then
		return
	end
	local data = profile.Data
	if data.DecorOwned[decorId] then
		refuse(player, "You already own the " .. item.Name .. "!")
		return
	end
	local cost = item.Cost or 0
	if not canPay(player, data, cost) then
		return
	end
	data.Cash -= cost
	data.DecorOwned[decorId] = true
	local slot = freeSlot(data)
	local text = (item.Icon or "") .. " Bought the " .. item.Name .. "!"
	if slot then
		data.Decor[tostring(slot)] = decorId
		text ..= " It's in your garden."
	else
		text ..= " Clear a garden spot to place it."
	end
	changed(player, plot, "Decor", decorId, text, cost)
end

-- RanchPlaceDecor(slot, decorId): puts an owned item in an unlocked spot (moving it out of any other spot);
-- decorId "" clears the spot.
function RanchUpgrades.PlaceDecor(player: Player, slot: any, decorId: any)
	if typeof(slot) ~= "number" or slot ~= slot or slot % 1 ~= 0 or slot < 1 or slot > Config.DecorSlotsMax then
		refuse(player, "That garden spot doesn't exist.")
		return
	end
	if typeof(decorId) ~= "string" or (decorId ~= "" and not Config.DecorById[decorId]) then
		refuse(player, "That decoration doesn't exist.")
		return
	end
	local profile, plot = owner(player)
	if not profile then
		return
	end
	local data = profile.Data
	if slot > RanchUpgrades.DecorSlots(data) then
		refuse(player, "That garden spot is locked! Upgrade your Garden to unlock it.")
		return
	end
	local key = tostring(slot)
	local text
	if decorId == "" then
		if data.Decor[key] == nil then
			refuse(player, "That garden spot is already empty.")
			return
		end
		data.Decor[key] = nil
		text = "Garden spot cleared."
	else
		local item = Config.DecorById[decorId]
		if not data.DecorOwned[decorId] then
			refuse(player, "You don't own the " .. item.Name .. " yet!")
			return
		end
		if data.Decor[key] == decorId then
			refuse(player, "The " .. item.Name .. " is already there!")
			return
		end
		-- one of each item at a time: take it out of its old spot
		for k, id in data.Decor do
			if id == decorId then
				data.Decor[k] = nil
			end
		end
		data.Decor[key] = decorId
		text = (item.Icon or "") .. " Placed the " .. item.Name .. "!"
	end
	changed(player, plot, "Decor", decorId, text, 0)
end

function RanchUpgrades.Init(context: any)
	ctx = context
	local r = ctx.Remotes
	local function guarded(f: (Player, ...any) -> ())
		return function(player: Player, ...)
			if allow(player) then
				f(player, ...)
			end
		end
	end
	if r.RanchUpgrade then
		r.RanchUpgrade.OnServerEvent:Connect(guarded(RanchUpgrades.Upgrade))
	end
	if r.RanchPaint then
		r.RanchPaint.OnServerEvent:Connect(guarded(RanchUpgrades.Paint))
	end
	if r.RanchBuyDecor then
		r.RanchBuyDecor.OnServerEvent:Connect(guarded(RanchUpgrades.BuyDecor))
	end
	if r.RanchPlaceDecor then
		r.RanchPlaceDecor.OnServerEvent:Connect(guarded(RanchUpgrades.PlaceDecor))
	end
	if r.GetRanch then
		r.GetRanch.OnServerInvoke = function(player: Player)
			return RanchUpgrades.GetRanch(player)
		end
	end
end

return RanchUpgrades
