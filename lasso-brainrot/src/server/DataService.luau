-- Loads and saves player progress with DataStoreService.
-- In Studio, saving only works if "Enable Studio Access to API Services" is on
-- (Game Settings -> Security). Without it the game still runs, it just won't save.
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)

local DataService = {}

local STORE_NAME = "LassoBrainrot_v1"

local store: DataStore? = nil
-- retried on every load while it is missing, so one failure at server start can't disable saving for good
local function getStore(): DataStore?
	if store then
		return store
	end
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = result
	else
		warn("[Data] DataStore unavailable: " .. tostring(result))
	end
	return store
end
getStore()

-- Saving: a write for this profile is running. SaveAgain: someone asked for another save meanwhile.
-- SessionId: this session's id in the stored Lock. Releasing: the player left (the next write frees the
-- lock). Released: nothing of this profile is pending any more. Lost: another session took the save over.
-- Freed: a release write (Lock cleared) has landed, so this session wrote its last save.
-- Started: Main paid this join's offline earnings; only from then on do saves move LastOnline to now (an
-- earlier save - early leave, autosave or receipt during the join - keeps the loaded value, so the time away
-- is still paid, now or on the next join). Lives on the profile only, never stored.
export type Profile = {
	Data: any,
	CanSave: boolean,
	SessionId: string,
	UserId: number,
	Saving: boolean?,
	SaveAgain: boolean?,
	LastSaveOk: boolean?,
	Releasing: boolean?,
	Released: boolean?,
	Lost: boolean?,
	Freed: boolean?,
	Started: boolean?,
}
local profiles: { [Player]: Profile } = {}
local inFlight = 0 -- saves still running (BindToClose waits for these)
-- loads still running: one may still take the lock (its write may land even if the server closes), so
-- BindToClose waits for these too and then releases what they loaded
local loading = 0
local MAX_RECEIPTS = 50 -- remembered developer-product purchase ids (stops double grants)

function DataService.Default()
	return {
		Cash = 0,
		Power = 1,
		Range = 1,
		Slots = 6,
		Rebirths = 0,
		Ranch = {}, -- array of { Id = "Bonkus", Mut = "Normal", Stage = 1|2, ReadyAt = unix seconds } (+ a newer build's own fields)
		Index = {}, -- [creatureId] = true (ever caught)
		MegaIndex = {}, -- [creatureId] = true (ever evolved to Mega)
		IndexClaimed = {}, -- [tostring(zoneId)] = true (string keys: DataStores reject mixed key tables)
		Receipts = {}, -- [PurchaseId] = unix time it was granted (last MAX_RECEIPTS only)
		TotalCaught = 0,
		LastOnline = 0,
		DailyDay = 0,
		DailyStreak = 0,
		LuckUntil = 0,
		-- ranch upgrades, paint and decor (docs/SPEC_v4.md): bought with cash, kept through rebirths
		RanchUp = { Fence = 1, Barn = 1, Pads = 1, Garden = 1 }, -- [track] = level (1 = the free start)
		Paint = "Classic",
		PaintOwned = {}, -- [paintId] = true ("Classic" always counts as owned and is never stored)
		DecorOwned = {}, -- [decorId] = true
		Decor = {}, -- [tostring(slot)] = decorId, slots "1".."10" (string keys: DataStores reject mixed tables)
		AuctionWins = 0,
		AuctionSales = 0,
		-- What a newer update added that this build doesn't know (players can still land on a server running an
		-- older build after an update). Kept out of play and saved as it is, so nothing is lost; a server that
		-- knows it puts it back. Ranch = creature entries ({Id, Mut, Stage, ReadyAt, Reb} plus a newer build's own
		-- fields; also creatures this build knows that wait for a free slot), PaintOwned and
		-- DecorOwned = [id] = true, RanchUp = [track] = level (a track this build lacks, or a level above its top),
		-- Upgrades = [Power|Range|Slots] = {Level, Reb} (a level above this build's Max). Parts a newer build
		-- added to Unknown are carried over as they are.
		Unknown = {},
	}
end

-- Seconds a brainrot of this kind needs on the ranch before it can evolve.
function DataService.GrowTime(creatureId: string): number
	local def = Config.CreatureById[creatureId]
	local t = def and Config.Evolution.TimeByRarity[def.Rarity]
	return t or 600
end

-- copies only [string] = true pairs (drops junk keys/values)
local function stringSet(t: any): { [string]: boolean }
	local out = {}
	if type(t) == "table" then
		for k, v in t do
			if v and (type(k) == "string" or type(k) == "number") then
				out[tostring(k)] = true
			end
		end
	end
	return out
end

local function finite(n: any): boolean
	return type(n) == "number" and n == n and n ~= math.huge and n ~= -math.huge
end

-- a whole number in lo..hi (fallback for junk: wrong type, NaN, inf)
local function clampInt(n: any, lo: number, hi: number, fallback: number): number
	if not finite(n) then
		return fallback
	end
	return math.clamp(math.floor(n), lo, hi)
end

-- data.Unknown: at most this many entries per list, ids at most this long (junk in a corrupt save can't grow it)
local UNKNOWN_MAX = 40
local ID_MAX_LEN = 60
-- data.Unknown.Ranch: every kept entry is a real brainrot, and a few hops between old and new servers with a full
-- 20-slot ranch already keep more than 40, so it has its own cap; it only bounds junk in a corrupt save (~1.1 MB at
-- most, with 16 long newer fields on every entry: well under the 4 MB a key can hold)
local RANCH_KEEP_MAX = 500
local ENTRY_FIELDS_MAX = 16 -- newer fields copied from a ranch entry (a newer build's own short per-creature fields)
local MAX_STAGE = 2 -- the stages this build plays: 1 and 2 (Mega)

-- an id a newer update could have added (a short non-empty string)
local function idLike(id: any): boolean
	return type(id) == "string" and #id > 0 and #id <= ID_MAX_LEN
end

-- ranch entry fields this build sets itself (and the transient auction flag): never copied as a newer field
local ENTRY_OWN = { Id = true, Mut = true, Stage = true, ReadyAt = true, Reb = true, Listed = true }

-- A newer build's own per-creature fields on a ranch entry (a level, a nickname, a flag): short scalars only, at
-- most ENTRY_FIELDS_MAX. This build never reads them, but keeps them on the entry, in play or kept, so a visit to an
-- older server loses nothing.
local function entryExtras(e: any): { [string]: any }
	local out, n = {}, 0
	for f, v in e do
		if n >= ENTRY_FIELDS_MAX then
			break
		end
		if idLike(f) and not ENTRY_OWN[f] and (type(v) == "boolean" or finite(v) or idLike(v)) then
			out[f] = v
			n += 1
		end
	end
	return out
end

-- A list stored as an array, with null holes (a nil gap), or as an object with numeric string keys ({"1": ..}; a
-- hand edit can leave either): its values in index order, nothing after a hole lost.
local function listOf(t: any): { any }
	local keys = {}
	if type(t) == "table" then
		for k in t do
			local n = tonumber(k)
			if n and n == n then
				table.insert(keys, { n, k })
			end
		end
	end
	table.sort(keys, function(a, b)
		if a[1] ~= b[1] then
			return a[1] < b[1]
		end
		return type(a[2]) < type(b[2]) -- 1 before "1"
	end)
	local out = table.create(#keys)
	for _, nk in keys do
		table.insert(out, t[nk[2]])
	end
	return out
end

-- [id] = true pairs of all the given sets: ids this build knows are returned first, the others second (capped).
-- Non-string keys, overlong ids and non-true values are dropped.
local function splitSet(sets: { any }, known: { [string]: any }): ({ [string]: boolean }, { [string]: boolean })
	local out, kept, n = {}, {}, 0
	for _, t in sets do
		if type(t) == "table" then
			for k, v in t do
				if v == true and idLike(k) then
					if known[k] ~= nil then
						out[k] = true
					elseif not kept[k] and n < UNKNOWN_MAX then
						kept[k] = true
						n += 1
					end
				end
			end
		end
	end
	return out, kept
end

-- Ranch upgrades, paint and decor: only known ids, owned items, sane levels (docs/SPEC_v4.md section 1).
-- What a newer update added (a paint or decor id, a track or a level this build lacks) is moved to `unknown`
-- (the new data.Unknown) instead of being dropped, and what this build knows comes back from `oldUnknown`.
local function reconcileRanchLook(data: any, oldUnknown: any, unknown: any)
	local raw = data.RanchUp
	local rawKept = if type(oldUnknown.RanchUp) == "table" then oldUnknown.RanchUp else {}
	local levels = {} -- [track] = the highest whole level stored for it (data.RanchUp or data.Unknown.RanchUp)
	for _, t in { raw, rawKept } do
		for track, lv in t do
			if idLike(track) and finite(lv) then
				levels[track] = math.max(levels[track] or 1, math.floor(lv))
			end
		end
	end
	local up, upKept, n = {}, {}, 0
	for _, track in Config.RanchTrackOrder do
		local top = #Config.RanchTracks[track].Levels
		up[track] = clampInt(levels[track], 1, top, 1)
		if (levels[track] or 1) > top then
			upKept[track] = math.min(levels[track], 1000)
			n += 1
		end
	end
	for track, lv in levels do
		if not Config.RanchTracks[track] and lv >= 2 and n < UNKNOWN_MAX then
			upKept[track] = math.min(lv, 1000)
			n += 1
		end
	end
	data.RanchUp = up
	unknown.RanchUp = upKept

	local paints
	paints, unknown.PaintOwned = splitSet({ data.PaintOwned, oldUnknown.PaintOwned }, Config.PaintById)
	paints.Classic = nil -- always owned, never stored
	data.PaintOwned = paints
	local paint = data.Paint
	if not Config.PaintById[paint] or (paint ~= "Classic" and not paints[paint]) then
		data.Paint = "Classic"
	end

	local owned
	owned, unknown.DecorOwned = splitSet({ data.DecorOwned, oldUnknown.DecorOwned }, Config.DecorById)
	data.DecorOwned = owned
	local old = data.Decor
	local decor, placed = {}, {}
	for slot = 1, Config.DecorSlotsMax do
		local key = tostring(slot)
		local id = old[key]
		if type(id) ~= "string" or not owned[id] then
			id = old[slot] -- a number key (never written by the game) still counts as its slot
		end
		-- one of each item at a time: the first slot by number keeps it
		if type(id) == "string" and owned[id] and not placed[id] then
			decor[key] = id
			placed[id] = true
		end
	end
	data.Decor = decor

	data.AuctionWins = clampInt(data.AuctionWins, 0, math.huge, 0)
	data.AuctionSales = clampInt(data.AuctionSales, 0, math.huge, 0)
end

-- Lasso Power, Lasso Range and Ranch Slots: a whole level in Start..Max of THIS build (a plot has only Max
-- pads, and Power and Range drive formulas). A higher level (a newer update raised a Max) is played at Max and
-- the true level is kept in unknown.Upgrades[name] = {Level, Reb}; a load by a build whose Max allows more puts
-- back the higher of the live and the kept level (still kept while it is above that build's Max too).
-- Reb = the rebirth count it was kept at: a rebirth since then reset the level to Start, so it is dropped.
local LEVEL_KEEP_MAX = 10000 -- a kept level is at most this (junk in a corrupt save stays a sane number)
local function reconcileUpgrades(data: any, oldUnknown: any, unknown: any)
	local rawKept = if type(oldUnknown.Upgrades) == "table" then oldUnknown.Upgrades else {}
	local kept, n = {}, 0
	for name, u in Config.Upgrades do
		local level = if finite(data[name]) then math.floor(data[name]) else u.Start
		local k = rawKept[name]
		if type(k) == "table" and finite(k.Level) and finite(k.Reb) and k.Reb >= data.Rebirths then
			level = math.max(level, math.floor(k.Level))
		end
		data[name] = math.clamp(level, u.Start, u.Max)
		if level > u.Max then
			kept[name] = { Level = math.min(level, LEVEL_KEEP_MAX), Reb = data.Rebirths }
			n += 1
		end
	end
	-- an upgrade this build lacks: kept as it is (the build that knows it applies its own rebirth rule)
	for name, k in rawKept do
		if idLike(name) and not Config.Upgrades[name] and type(k) == "table" and finite(k.Level) and k.Level >= 1
			and finite(k.Reb) and n < UNKNOWN_MAX
		then
			kept[name] = {
				Level = math.min(math.floor(k.Level), LEVEL_KEEP_MAX),
				Reb = math.min(math.max(math.floor(k.Reb), 0), data.Rebirths),
			}
			n += 1
		end
	end
	unknown.Upgrades = kept
end

-- Keeps only the newest MAX_RECEIPTS purchase ids ({[purchaseId] = unix time}).
function DataService.TrimReceipts(receipts: { [string]: number })
	local list = {}
	for id, t in receipts do
		table.insert(list, { id, t })
	end
	if #list <= MAX_RECEIPTS then
		return
	end
	table.sort(list, function(a, b)
		return a[2] > b[2]
	end)
	for i = MAX_RECEIPTS + 1, #list do
		receipts[list[i][1]] = nil
	end
end

local function reconcile(data: any)
	-- a save stored as an array (never written by the game): its number keys next to the fields below would make a
	-- mixed table that every write refuses, the load's own write-back included
	for k in data do
		if type(k) ~= "string" then
			data[k] = nil
		end
	end
	for k, v in DataService.Default() do
		-- wrong type, NaN or inf (a broken number would spread into every sum and could fail the save)
		if data[k] == nil or type(data[k]) ~= type(v) or (type(v) == "number" and not finite(data[k])) then
			data[k] = v
		end
	end
	-- a whole count: kept creatures and upgrade levels compare their Reb tag with it (a fractional count would drop
	-- them on the next load)
	data.Rebirths = clampInt(data.Rebirths, 0, math.huge, 0)

	data.Index = stringSet(data.Index)
	data.MegaIndex = stringSet(data.MegaIndex)
	-- zone keys are always stored as strings ("1", "2", ...)
	data.IndexClaimed = stringSet(data.IndexClaimed)

	local receipts = {}
	for id, t in data.Receipts do
		if (type(id) == "string" or type(id) == "number") and finite(t) then
			receipts[tostring(id)] = t
		end
	end
	DataService.TrimReceipts(receipts)
	data.Receipts = receipts

	-- a part of data.Unknown a newer build added (it keeps more kinds of things there) is carried over as it is;
	-- the parts this build knows (Ranch, PaintOwned, DecorOwned, RanchUp, Upgrades) are rebuilt below
	local oldUnknown = data.Unknown
	local unknown, extra = {}, 0
	for part, v in oldUnknown do
		if idLike(part) and extra < UNKNOWN_MAX then
			unknown[part] = v
			extra += 1
		end
	end
	-- upgrade levels first: data.Slots must be this build's real slot count before kept creatures come back
	reconcileUpgrades(data, oldUnknown, unknown)

	-- ranch entries: add Stage / ReadyAt to old saves, drop broken entries. An entry whose creature this build
	-- doesn't know (added by a newer update, or renamed) could never get a model or a Sell prompt, so it would
	-- block a ranch slot forever: it goes to data.Unknown.Ranch instead (no slot, never shown, saved) and comes
	-- back on the first load by a build that knows it and has a free slot for it. So does an entry beyond this
	-- build's Slots (no pad would show it), and one with a Stage this build lacks (resetting it would lose it for
	-- good). Reb = the rebirth count it was kept at: a rebirth since then wiped it with the rest of the ranch. Every
	-- entry keeps a newer build's own short fields (entryExtras).
	local now = os.time()
	local ranch, kept, dropped = {}, {}, 0
	local function keep(e: any, reb: number)
		if #kept >= RANCH_KEEP_MAX then
			dropped += 1
			return
		end
		-- kept as it is: fields a newer build added to its entries and a Stage this build lacks survive; the build
		-- that knows the creature cleans the entry when it comes back
		local k = entryExtras(e)
		k.Id = e.Id
		k.Mut = if idLike(e.Mut) then e.Mut else "Normal"
		k.Stage = if finite(e.Stage) and e.Stage >= 1 then math.floor(e.Stage) else 1
		k.ReadyAt = if finite(e.ReadyAt) then math.floor(e.ReadyAt) else now
		k.Reb = reb
		table.insert(kept, k)
	end
	local function add(e: any, wasKept: boolean)
		if type(e) ~= "table" or not idLike(e.Id) then
			return
		end
		local reb = data.Rebirths
		if wasKept and finite(e.Reb) then
			if e.Reb < data.Rebirths then
				return -- rebirthed since it was kept
			end
			reb = math.min(math.floor(e.Reb), data.Rebirths) -- a tag above Rebirths would outlive the next rebirth
		end
		-- unknown here, or no slot for it on this build (a newer build had more Slots, or a kept creature comes
		-- back to a full ranch): it waits in data.Unknown.Ranch for a free slot at a later load
		if not Config.CreatureById[e.Id] or #ranch >= data.Slots then
			keep(e, reb)
			return
		end
		-- a Stage this build lacks (a newer update added it): it waits for a build that knows that stage
		if finite(e.Stage) and e.Stage >= MAX_STAGE + 1 then
			keep(e, reb)
			return
		end
		if type(e.Mut) ~= "string" then
			e.Mut = "Normal"
		end
		if e.Stage ~= 1 and e.Stage ~= 2 then
			e.Stage = 1
		end
		local grow = DataService.GrowTime(e.Id)
		if not finite(e.ReadyAt) then
			e.ReadyAt = now + grow
		else
			-- never longer than a full grow from now (grow times were lowered, or a bad clock)
			e.ReadyAt = math.min(math.floor(e.ReadyAt), now + grow)
		end
		data.Index[e.Id] = true
		if e.Stage == 2 then
			data.MegaIndex[e.Id] = true
		end
		local entry = entryExtras(e)
		entry.Id, entry.Mut, entry.Stage, entry.ReadyAt = e.Id, e.Mut, e.Stage, e.ReadyAt
		table.insert(ranch, entry)
	end
	for _, e in listOf(data.Ranch) do
		add(e, false)
	end
	for _, e in listOf(oldUnknown.Ranch) do
		add(e, true)
	end
	data.Ranch = ranch
	unknown.Ranch = kept
	if dropped > 0 then
		warn(string.format("[Data] data.Unknown.Ranch is full (%d): %d kept brainrots were dropped", RANCH_KEEP_MAX, dropped))
	end

	reconcileRanchLook(data, oldUnknown, unknown)
	data.Unknown = unknown
end

-- What a write stores. A ranch entry up for auction carries a transient Listed flag (docs/SPEC_v4.md): the
-- copy written leaves it out (every other field of the entry is stored), the live data keeps it.
local function storable(d: any): any
	local listed = false
	for _, e in d.Ranch do
		if type(e) == "table" and e.Listed ~= nil then
			listed = true
			break
		end
	end
	if not listed then
		return d
	end
	local copy = table.clone(d)
	local ranch = table.create(#d.Ranch)
	for i, e in d.Ranch do
		local c = table.clone(e)
		c.Listed = nil
		ranch[i] = c
	end
	copy.Ranch = ranch
	return copy
end

local function key(player: Player): string
	return "u_" .. player.UserId
end

-- Session lock: every write is an UpdateAsync that only goes through while the stored Lock is this
-- session's own, so a server that lost the save (the player rejoined elsewhere) can never overwrite newer
-- progress with its old copy. A new session waits for the previous one to release the lock (its leave
-- save clears it), so a quick rejoin never loads data older than the last session's final save.
local LOCK_EXPIRE = 300 -- seconds: a lock this old belongs to a dead server (live ones refresh it on every save)
local LOCK_RETRY = 4 -- seconds between tries while another server holds the lock
local LOCK_TRIES = 6 -- after this many tries (~24 s) the lock is taken over anyway (that server is stuck)
local SAME_SERVER_WAIT = 30 -- seconds a rejoin waits for this server's own leave save of that user

-- userId -> profiles of that user on this server that are loaded or still writing their leave save
local busy: { [number]: number } = {}

local function lockIsForeign(lock: any, sessionId: string): boolean
	if type(lock) ~= "table" or lock.Id == sessionId then
		return false
	end
	-- same server: the earlier session of this user is gone (Load waited for its leave save)
	if lock.Job == game.JobId then
		return false
	end
	return finite(lock.Time) and os.time() - lock.Time < LOCK_EXPIRE
end

function DataService.Load(player: Player): Profile
	local userId = player.UserId
	loading += 1
	-- a rejoin on this server: let the previous session's leave save land first
	local t0 = os.clock()
	while (busy[userId] or 0) > 0 and player.Parent and os.clock() - t0 < SAME_SERVER_WAIT do
		task.wait(0.25)
	end
	busy[userId] = (busy[userId] or 0) + 1

	local sessionId = HttpService:GenerateGUID(false)
	local userIds = if userId > 0 then { userId } else nil
	local data, success = nil, false
	if getStore() then
		local errors, lockedTries = 0, 0
		while player.Parent do
			local force = lockedTries >= LOCK_TRIES
			local locked, loaded = false, nil
			local ok, err = pcall(function()
				(store :: DataStore):UpdateAsync(key(player), function(old)
					-- may run more than once (write conflicts): only the last run counts
					locked, loaded = false, nil
					local current = if type(old) == "table" then old else nil
					if not force and current and lockIsForeign(current.Lock, sessionId) then
						locked = true
						return nil -- cancel: another live server still has this save open
					end
					local d = current or DataService.Default()
					-- write it back cleaned up: a raw old save may hold keys the DataStore refuses to store
					-- again (e.g. mixed tables), and a refused write would fail every load of this player
					reconcile(d)
					d.Lock = { Job = game.JobId, Id = sessionId, Time = os.time() }
					loaded = d
					return d, userIds
				end)
			end)
			if ok and loaded then
				if force then
					warn("[Data] Took over a stuck session lock for " .. player.Name)
				end
				data, success = loaded, true
				break
			elseif ok and locked then
				lockedTries += 1
				task.wait(LOCK_RETRY)
			else
				errors += 1
				warn(string.format("[Data] Load failed for %s (try %d): %s", player.Name, errors, tostring(err)))
				if errors >= 3 then
					break -- out of tries (CanSave stays false)
				end
				task.wait(1.5)
			end
		end
	end
	if type(data) ~= "table" then
		data = DataService.Default()
	end
	reconcile(data)
	-- if loading failed, never save (would wipe their real progress)
	local profile: Profile = { Data = data, CanSave = success, SessionId = sessionId, UserId = userId }
	if not success and RunService:IsStudio() then
		warn("[Data] Not saving in Studio. Turn on Game Settings -> Security -> Enable Studio Access to API Services to test saving.")
	end
	profiles[player] = profile
	loading -= 1
	return profile
end

function DataService.Get(player: Player): Profile?
	return profiles[player]
end

-- One write (with retries) of the profile's current data. Returns true when it was stored.
-- The write is refused when the stored lock is no longer this session's (the save was taken over).
local function writeProfile(player: Player, profile: Profile): boolean
	-- the userIds list (GDPR tagging) only takes real accounts; Studio test players have ids <= 0
	local userIds = if profile.UserId > 0 then { profile.UserId } else nil
	for attempt = 1, 3 do
		local lost, freed = false, false
		local ok, err = pcall(function()
			(store :: DataStore):UpdateAsync(key(player), function(old)
				lost, freed = false, false
				local lock = if type(old) == "table" then old.Lock else nil
				if type(lock) ~= "table" or lock.Id ~= profile.SessionId then
					lost = true
					return nil -- cancel: never overwrite a save another session owns
				end
				local d = profile.Data
				if profile.Started then
					d.LastOnline = os.time()
				end
				-- the leave save frees the lock, so the next session can load right away
				d.Lock = if profile.Releasing then nil else { Job = game.JobId, Id = profile.SessionId, Time = os.time() }
				freed = profile.Releasing == true
				return storable(d), userIds
			end)
		end)
		if ok then
			if lost then
				profile.CanSave = false
				profile.Lost = true
				warn("[Data] " .. player.Name .. "'s save was opened by another session; this server stops saving it.")
				return false
			end
			if freed then
				profile.Freed = true
			end
			return true
		end
		warn(string.format("[Data] Save failed for %s (try %d): %s", player.Name, attempt, tostring(err)))
		if attempt < 3 then
			task.wait(2)
		end
	end
	return false
end

-- The profile is gone from this server for good (left and saved, or never saveable).
local function finishRelease(profile: Profile)
	if profile.Released then
		return
	end
	profile.Released = true
	local n = (busy[profile.UserId] or 1) - 1
	busy[profile.UserId] = if n > 0 then n else nil
end

-- Saves the player's data (yields). release = they are leaving: forget the profile and free the lock.
-- Only one write per player runs at a time: a save asked for meanwhile makes the running one write
-- again with the newest data (in order, and fewer writes to the same key). Returns true if stored.
function DataService.Save(player: Player, release: boolean?): boolean
	local profile = profiles[player]
	if not profile then
		return false
	end
	if release then
		profiles[player] = nil
		profile.Releasing = true
	end
	if not profile.CanSave or not store then
		if release then
			finishRelease(profile)
		end
		if profile.Lost and not release and player.Parent then
			player:Kick("Your game was opened on another server. Please rejoin!")
		end
		return false
	end
	local ok = false
	if profile.Saving then
		profile.SaveAgain = true
		local t0 = os.clock()
		while profile.Saving and os.clock() - t0 < 60 do
			task.wait(0.1)
		end
		ok = profile.LastSaveOk == true and not profile.Saving
	else
		profile.Saving = true
		inFlight += 1
		repeat
			profile.SaveAgain = false
			local done, result = pcall(writeProfile, player, profile)
			ok = done and result == true
		-- once the lock is freed the session is over: another write would find no lock and look "lost"
		-- (a player who leaves while an autosave waits for its value: that autosave already wrote the release)
		until not profile.SaveAgain or profile.Lost or profile.Freed
		profile.LastSaveOk = ok
		profile.Saving = false
		inFlight -= 1
	end
	-- whichever call finishes the last write of a leaving player frees its same-server rejoin wait
	if profile.Releasing and not profile.Saving then
		finishRelease(profile)
	end
	if profile.Lost and not release and player.Parent then
		player:Kick("Your game was opened on another server. Please rejoin!")
	end
	return ok
end

-- Saves and loads still running.
function DataService.Pending(): number
	return inFlight + loading
end

function DataService.All(): { [Player]: Profile }
	return profiles
end

return DataService
