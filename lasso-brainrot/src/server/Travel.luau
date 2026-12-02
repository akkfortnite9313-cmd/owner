-- Balloon travel (docs/SPEC_v4.md section 5): the village station, the Sky Auction island and the player's own
-- ranch, by ProximityPrompts named TravelPrompt (attribute Destination) or the Travel remote (TRAVEL menu).
-- Also the island's fall rescue: a player who drops off the island is caught and put back on it.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local Travel = {}
local ctx: any
local info: any = nil -- ctx.SkyAuction (nil: only "Ranch" / "Village" trips work)

local MOVE_DELAY = 0.9 -- the client's flight overlay covers the jump (Config.Travel.FlySeconds)
local ARRIVE_LIFT = 3 -- studs above an arrival CFrame (a CFrame at ground level must not put feet in the floor)
local ARRIVE_JITTER = 1.5 -- studs of random spread so a group doesn't land inside each other
local NOTIFY_GAP = 1.5 -- seconds between refusal toasts per player (prompt / remote spam)
local RESCUE_EVERY = 0.5 -- seconds; a fall from the island to the kill height takes only ~2.5 s
local RESCUE_DROP = 40 -- studs below the island's lowest point that count as "fell off"
local RESCUE_MEMORY = 15 -- only players who stood on the island this recently are pulled back up

local DESTINATIONS = { SkyAuction = true, Ranch = true, Village = true }

local lastTrip: { [Player]: number } = {}
local lastRefusal: { [Player]: number } = {}
local onIslandAt: { [Player]: number } = {}
local hooked: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local function refuse(player: Player, text: string)
	local now = os.clock()
	local last = lastRefusal[player]
	if last and now - last < NOTIFY_GAP then
		return
	end
	lastRefusal[player] = now
	ctx.Notify(player, text, "error")
end

local function asCFrame(v: any): CFrame?
	if typeof(v) == "CFrame" then
		return v
	elseif typeof(v) == "Instance" and v:IsA("BasePart") then
		return v.CFrame
	end
	return nil
end

-- an arrival point lifted to standing height, with a little random spread
local function arrival(v: any, jitter: boolean): CFrame?
	local cf = asCFrame(v)
	if not cf then
		return nil
	end
	local dx, dz = 0, 0
	if jitter then
		dx = (math.random() * 2 - 1) * ARRIVE_JITTER
		dz = (math.random() * 2 - 1) * ARRIVE_JITTER
	end
	return cf + Vector3.new(dx, ARRIVE_LIFT, dz)
end

local function rootOf(char: Model?): (BasePart?, Humanoid?)
	if not char or not char.Parent then
		return nil, nil
	end
	local hrp = char:FindFirstChild("HumanoidRootPart")
	local hum = char:FindFirstChildOfClass("Humanoid")
	if not hrp or not hrp:IsA("BasePart") or (hum and hum.Health <= 0) then
		return nil, nil
	end
	return hrp, hum
end

local function isCarrying(player: Player): boolean
	local carrying = player:GetAttribute("Carrying")
	if type(carrying) == "string" and carrying ~= "" then
		return true
	end
	local creatures = ctx.Creatures
	if creatures and type(creatures.IsCarrying) == "function" then
		local ok, yes = pcall(creatures.IsCarrying, player)
		return ok and yes == true
	end
	return false
end

-- the village end of the balloon line (or the village spawn pad without an island)
local function villageArrival(): CFrame?
	local station = info and arrival(info.StationSpawn, true)
	if station then
		return station
	end
	local map = ctx.World and ctx.World.Map
	local pad = map and map:FindFirstChildOfClass("SpawnLocation")
	return if pad then pad.CFrame + Vector3.new(0, 4, 0) else nil
end

local function targetFor(player: Player, destination: string): CFrame?
	if destination == "SkyAuction" then
		return info and arrival(info.Spawn, true)
	elseif destination == "Ranch" then
		local plot = ctx.Ranch and ctx.Ranch.GetPlot(player)
		local spawn = plot and asCFrame(plot.SpawnCFrame)
		if spawn then
			return spawn
		end
	end
	return villageArrival()
end

-- a seated character is welded to its seat: free it first, or the seat would be dragged along / block the move
local function unseat(hum: Humanoid?)
	if not hum then
		return
	end
	local seat = hum.SeatPart
	if seat then
		local weld = seat:FindFirstChild("SeatWeld")
		if weld then
			weld:Destroy()
		end
		hum.Sit = false
	end
end

local function moveTo(char: Model, hrp: BasePart, hum: Humanoid?, target: CFrame)
	unseat(hum)
	char:PivotTo(target)
	hrp.AssemblyLinearVelocity = Vector3.zero
end

local function arrive(player: Player, char: Model, destination: string)
	if not player.Parent or player.Character ~= char then
		return -- left or respawned during the flight
	end
	local hrp, hum = rootOf(char)
	if not hrp then
		return
	end
	if isCarrying(player) then
		return -- grabbed something mid-flight: no free ride home with it
	end
	local target = targetFor(player, destination)
	if not target then
		return
	end
	moveTo(char, hrp, hum, target)
	if destination == "SkyAuction" then
		onIslandAt[player] = os.clock()
	end
end

-- Starts a trip; returns true if the balloon took off.
function Travel.Go(player: Player, destination: any): boolean
	if typeof(destination) ~= "string" or not DESTINATIONS[destination] then
		return false -- junk
	end
	if destination == "SkyAuction" and not (info and asCFrame(info.Spawn)) then
		refuse(player, "The balloon to the Sky Auction isn't flying right now.")
		return false
	end
	if isCarrying(player) then
		refuse(player, "Bring your brainrot home before you fly!")
		return false
	end
	local now = os.clock()
	local last = lastTrip[player]
	if last and now - last < Config.Travel.Cooldown then
		refuse(player, "The balloon is still landing... try again in " .. math.ceil(Config.Travel.Cooldown - (now - last)) .. "s.")
		return false
	end
	local char = player.Character
	local hrp = rootOf(char)
	if not hrp or not char then
		return false -- no character (respawning)
	end
	lastTrip[player] = now
	local creatures = ctx.Creatures
	if creatures and type(creatures.CleanupPlayer) == "function" then
		pcall(creatures.CleanupPlayer, player) -- ends a tug in progress
	end
	local fx = ctx.Remotes and ctx.Remotes.TravelFx
	if fx then
		fx:FireClient(player, destination, Config.Travel.FlySeconds)
	end
	task.delay(MOVE_DELAY, function()
		local ok, err = pcall(arrive, player, char, destination)
		if not ok then
			warn("[Travel] arrive error: " .. tostring(err))
		end
	end)
	return true
end

local function hookPrompt(inst: Instance)
	if hooked[inst] or not inst:IsA("ProximityPrompt") or inst.Name ~= "TravelPrompt" then
		return
	end
	hooked[inst] = true
	local prompt = inst :: ProximityPrompt
	prompt.Triggered:Connect(function(player: Player)
		Travel.Go(player, prompt:GetAttribute("Destination"))
	end)
end

local function hookTree(root: any)
	if typeof(root) ~= "Instance" then
		return
	end
	for _, d in root:GetDescendants() do
		hookPrompt(d)
	end
	root.DescendantAdded:Connect(hookPrompt)
end

-- Fall rescue: a player inside the island's x/z range, more than RESCUE_DROP studs below its lowest point, who
-- stood on the island a moment ago, is put back at the arrival spot.
local function rescueStep()
	local b = info and info.Bounds
	local spawn = info and info.Spawn
	if type(b) ~= "table" or typeof(b.Min) ~= "Vector3" or typeof(b.Max) ~= "Vector3" or not asCFrame(spawn) then
		return
	end
	local lo, hi = b.Min, b.Max
	local now = os.clock()
	for _, player in Players:GetPlayers() do
		local char = player.Character
		local hrp, hum = rootOf(char)
		if hrp and char then
			local pos = hrp.Position
			if pos.X >= lo.X and pos.X <= hi.X and pos.Z >= lo.Z and pos.Z <= hi.Z then
				if pos.Y >= lo.Y - 2 and pos.Y <= hi.Y + 60 then
					onIslandAt[player] = now
				elseif pos.Y < lo.Y - RESCUE_DROP then
					local seen = onIslandAt[player]
					local target = arrival(spawn, false)
					if seen and now - seen <= RESCUE_MEMORY and target then
						moveTo(char, hrp, hum, target)
						onIslandAt[player] = now
						ctx.Notify(player, "🎈 Caught you! Careful near the edge.", "info")
					end
				end
			end
		end
	end
end

local function rescueLoop()
	while true do
		task.wait(RESCUE_EVERY)
		local ok, err = pcall(rescueStep)
		if not ok then
			warn("[Travel] rescue error: " .. tostring(err))
		end
	end
end

function Travel.CleanupPlayer(player: Player)
	lastTrip[player] = nil
	lastRefusal[player] = nil
	onIslandAt[player] = nil
end

function Travel.Init(context: any)
	ctx = context
	info = if type(ctx.SkyAuction) == "table" then ctx.SkyAuction else nil
	local remote = ctx.Remotes and ctx.Remotes.Travel
	if remote then
		remote.OnServerEvent:Connect(function(player: Player, destination: any)
			Travel.Go(player, destination)
		end)
	end
	if info then
		hookTree(info.Folder)
		if info.Station ~= info.Folder then
			hookTree(info.Station)
		end
	end
	-- the station may also be its own model beside the island (docs/SPEC_v4.md section 4)
	local map = ctx.World and ctx.World.Map
	local station = map and map:FindFirstChild("BalloonStation")
	if station and (not info or station ~= info.Folder) then
		hookTree(station)
	end
	if info and type(info.Bounds) == "table" then
		task.spawn(rescueLoop)
	end
end

return Travel
