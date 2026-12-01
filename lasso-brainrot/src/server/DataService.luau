-- Loads and saves player progress with DataStoreService.
-- In Studio, saving only works if "Enable Studio Access to API Services" is on
-- (Game Settings -> Security). Without it the game still runs, it just won't save.
local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)

local DataService = {}

local STORE_NAME = "LassoBrainrot_v1"

local store: DataStore? = nil
do
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = result
	else
		warn("[Data] DataStore unavailable: " .. tostring(result))
	end
end

export type Profile = { Data: any, CanSave: boolean }
local profiles: { [Player]: Profile } = {}
local inFlight = 0 -- saves still running (BindToClose waits for these)

function DataService.Default()
	return {
		Cash = 0,
		Power = 1,
		Range = 1,
		Slots = 6,
		Rebirths = 0,
		Ranch = {}, -- array of { Id = "Bonkus", Mut = "Normal", Stage = 1|2, ReadyAt = unix seconds }
		Index = {}, -- [creatureId] = true (ever caught)
		MegaIndex = {}, -- [creatureId] = true (ever evolved to Mega)
		IndexClaimed = {}, -- [tostring(zoneId)] = true (string keys: DataStores reject mixed key tables)
		TotalCaught = 0,
		LastOnline = 0,
		DailyDay = 0,
		DailyStreak = 0,
		LuckUntil = 0,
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

local function reconcile(data: any)
	for k, v in DataService.Default() do
		if data[k] == nil or type(data[k]) ~= type(v) then
			data[k] = v
		end
	end

	data.Index = stringSet(data.Index)
	data.MegaIndex = stringSet(data.MegaIndex)
	-- zone keys are always stored as strings ("1", "2", ...)
	data.IndexClaimed = stringSet(data.IndexClaimed)

	-- ranch entries: add Stage / ReadyAt to old saves, drop broken entries
	local now = os.time()
	local ranch = {}
	for _, e in ipairs(data.Ranch) do
		if type(e) == "table" and type(e.Id) == "string" then
			if type(e.Mut) ~= "string" then
				e.Mut = "Normal"
			end
			if e.Stage ~= 1 and e.Stage ~= 2 then
				e.Stage = 1
			end
			if type(e.ReadyAt) ~= "number" or e.ReadyAt ~= e.ReadyAt then
				e.ReadyAt = now + DataService.GrowTime(e.Id)
			end
			data.Index[e.Id] = true
			if e.Stage == 2 then
				data.MegaIndex[e.Id] = true
			end
			table.insert(ranch, { Id = e.Id, Mut = e.Mut, Stage = e.Stage, ReadyAt = e.ReadyAt })
		end
	end
	data.Ranch = ranch
end

local function key(player: Player): string
	return "u_" .. player.UserId
end

function DataService.Load(player: Player): Profile
	local data, success = nil, false
	if store then
		for attempt = 1, 3 do
			local ok, result = pcall(function()
				return (store :: DataStore):GetAsync(key(player))
			end)
			if ok then
				data, success = result, true
				break
			end
			warn(string.format("[Data] Load failed for %s (try %d): %s", player.Name, attempt, tostring(result)))
			task.wait(1.5)
		end
	end
	if type(data) ~= "table" then
		data = DataService.Default()
	end
	reconcile(data)
	-- if loading failed, never save (would wipe their real progress)
	local profile = { Data = data, CanSave = success }
	if not success and RunService:IsStudio() then
		warn("[Data] Not saving in Studio. Turn on Game Settings -> Security -> Enable Studio Access to API Services to test saving.")
	end
	profiles[player] = profile
	return profile
end

function DataService.Get(player: Player): Profile?
	return profiles[player]
end

function DataService.Save(player: Player, release: boolean?)
	local profile = profiles[player]
	if not profile then
		return
	end
	if release then
		profiles[player] = nil
	end
	if not profile.CanSave or not store then
		return
	end
	profile.Data.LastOnline = os.time()
	inFlight += 1
	for attempt = 1, 3 do
		local ok, err = pcall(function()
			(store :: DataStore):SetAsync(key(player), profile.Data, { player.UserId })
		end)
		if ok then
			break
		end
		warn(string.format("[Data] Save failed for %s (try %d): %s", player.Name, attempt, tostring(err)))
		task.wait(2)
	end
	inFlight -= 1
end

function DataService.Pending(): number
	return inFlight
end

function DataService.All(): { [Player]: Profile }
	return profiles
end

return DataService
