-- Sky Auction (server, docs/SPEC_v4.md section 5): house and player lots on the island stage, NPC bidders,
-- player bids and consignments, settlement, the stage visuals and the AuctionState payload.
-- Every bit of money math lives here; clients only display the state they are sent. One task.wait loop drives
-- the phases (break -> lot -> settle -> break); it never runs without ctx.SkyAuction.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local Builder = require(ReplicatedStorage.Shared.CreatureBuilder)

local A = Config.Auction

local Auction = {}
local ctx: any
local info: any = nil -- ctx.SkyAuction; nil = the auction stays idle

local TICK = 0.1 -- seconds between loop steps (NPC delays and lot ends need no finer timing)
local HALL_MARGIN = 6 -- studs around HallZone that still count as "in the hall"
local DESK_RANGE = 12 -- studs from the ConsignDesk that allow consigning outside the hall
local REROLLS = 3 -- house lots too pricey for everyone present are re-rolled up to this many times
local REROLL_CASH_MULT = 3 -- "too pricey": opening bid > this x the richest present player's cash
local LOT_SPIN = 25 -- deg/s, Ambience turns the lot model
local LOT_MAX_HEIGHT = 8 -- studs: a taller lot is scaled down so it never hides the Board's text from the seats
local AUCTIONEER_ID = "Bonkfather"
local ANNOUNCE_ORDER = Config.Rarities.Legendary.Order -- Legendary+ sales are announced to everyone

type Npc = {
	Seat: number, -- seat index 1..6 on the stage (0 = no seat model)
	Name: string,
	Max: number, -- never bids above this (server only)
	LastBid: number, -- 0 = has not bid on this lot yet
	NextAt: number?, -- os.clock() when it raises (it is "thinking"); nil = not planning to
}

type BidRec = {
	Amount: number,
	Player: Player?, -- exactly one of Player / Npc
	Npc: Npc?,
}

type Lot = {
	Id: number,
	Def: any,
	CreatureId: string,
	Mut: string,
	Stage: number,
	Income: number, -- base income per second (mutation and Mega included, no player bonuses)
	Value: number, -- server only
	Seller: Player?, -- nil = the house
	SellerName: string,
	SellerUserId: number,
	Entry: any?, -- the seller's ranch entry table (player lots)
	Open: number, -- the opening bid
	Bid: number, -- the opening bid until HasBids, then the top bid
	HasBids: boolean,
	MaxBid: number?, -- player lots: no bid goes above this (nil = no cap; see bidCap)
	Top: Player?,
	TopNpc: Npc?,
	TopName: string,
	TopUserId: number,
	History: { BidRec }, -- every standing bid, oldest first (the last one is the top bid)
	Barred: { [number]: boolean }, -- UserIds whose top bid was taken off (could not pay at the end, left or
	-- rebirthed): no more bids from them on this lot, so each account can stretch a lot this way only once
	Npcs: { Npc },
	EndsAt: number, -- os.clock()
	Model: Model?,
	Done: boolean, -- settled or cancelled (a lot resolves exactly once)
}

type Consignment = {
	Seller: Player,
	Entry: any,
	CreatureId: string,
	Mut: string,
	Stage: number,
	SellerName: string,
	SellerUserId: number,
}

local phase = "idle" -- "idle" | "break" | "lot"
local lot: Lot? = nil
local breakEndsAt = 0
local lastLotId = 0
local queue: { Consignment } = {}
local lastBidAt: { [Player]: number } = {}

-- stage furniture found once at Init
local seatList: { { Index: number, Part: BasePart } } = {}
local bidderNames: { string } = {}
local deskPoints: { Vector3 } = {}
local stagePoint: Vector3? = nil -- where the lots stand (bidders face it)

-- creature pools per rarity for house lots
local byRarity: { [string]: { any } } = {}
for _, def in Config.Creatures do
	byRarity[def.Rarity] = byRarity[def.Rarity] or {}
	table.insert(byRarity[def.Rarity], def)
end

----------------------------------------------------------------------
-- Small helpers
----------------------------------------------------------------------
local function finite(v: any): boolean
	return typeof(v) == "number" and v == v and v > -math.huge and v < math.huge
end

local function randIn(range: { number }): number
	return range[1] + math.random() * (range[2] - range[1])
end

local function shuffle(t: { any })
	for i = #t, 2, -1 do
		local j = math.random(1, i)
		t[i], t[j] = t[j], t[i]
	end
end

local function dataOf(player: Player?): any
	local profile = player and ctx.Data.Get(player)
	return profile and profile.Data
end

-- still on this server with a loaded profile
local function present(player: Player?): boolean
	return player ~= nil and player.Parent ~= nil and dataOf(player) ~= nil
end

local function stageOf(entry: any): number
	return if entry.Stage == 2 then 2 else 1
end

local function notify(player: Player?, text: string, kind: string)
	if player and player.Parent then
		ctx.Notify(player, text, kind)
	end
end

local function sync(player: Player)
	local ok, err = pcall(ctx.Sync, player)
	if not ok then
		warn("[Auction] sync error: " .. tostring(err))
	end
end

local function saveSoon(player: Player)
	if ctx.Data.Save then
		task.spawn(ctx.Data.Save, player)
	end
end

local function rootOf(player: Player): BasePart?
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hrp or not hrp:IsA("BasePart") then
		return nil
	end
	local hum = char:FindFirstChildOfClass("Humanoid")
	if hum and hum.Health <= 0 then
		return nil
	end
	return hrp
end

local function isPart(v: any): boolean
	return typeof(v) == "Instance" and v:IsA("BasePart")
end

local function insideBox(part: BasePart, pos: Vector3, margin: number): boolean
	local rel = part.CFrame:PointToObjectSpace(pos)
	local half = part.Size * 0.5
	return math.abs(rel.X) <= half.X + margin and math.abs(rel.Y) <= half.Y + margin and math.abs(rel.Z) <= half.Z + margin
end

local function inHall(player: Player): boolean
	local hrp = rootOf(player)
	local zone = info and info.HallZone
	return hrp ~= nil and isPart(zone) and insideBox(zone, hrp.Position, HALL_MARGIN)
end

local function nearDesk(player: Player): boolean
	local hrp = rootOf(player)
	if not hrp then
		return false
	end
	for _, p in deskPoints do
		if (hrp.Position - p).Magnitude <= DESK_RANGE then
			return true
		end
	end
	return false
end

-- standing on (or just above) the island: used to find who could pay for a house lot
local function onIsland(pos: Vector3): boolean
	local b = info and info.Bounds
	if type(b) == "table" and typeof(b.Min) == "Vector3" and typeof(b.Max) == "Vector3" then
		local m = 20
		return pos.X >= b.Min.X - m and pos.X <= b.Max.X + m and pos.Z >= b.Min.Z - m and pos.Z <= b.Max.Z + m
			and pos.Y >= b.Min.Y - m and pos.Y <= b.Max.Y + 60
	end
	local zone = info and info.HallZone
	return isPart(zone) and insideBox(zone, pos, 40)
end

local function entryOwned(player: Player?, entry: any): boolean
	local d = dataOf(player)
	return d ~= nil and type(entry) == "table" and table.find(d.Ranch, entry) ~= nil
end

local function unlist(player: Player?, entry: any)
	if type(entry) ~= "table" then
		return
	end
	if player and ctx.Ranch.SetListed then
		local ok, err = pcall(ctx.Ranch.SetListed, player, entry, false)
		if ok then
			return
		end
		warn("[Auction] SetListed error: " .. tostring(err))
	end
	entry.Listed = nil
end

----------------------------------------------------------------------
-- Prices (all integers: bids, openings and NPC maxes)
----------------------------------------------------------------------
local function baseIncome(def: any, mut: string, stage: number): number
	return def.Income * Config.MutationMult(mut) * (if stage == 2 then Config.Evolution.MegaIncomeMult else 1)
end

local function quickSell(def: any, mut: string, stage: number): number
	local entry = { Id = def.Id, Mut = mut, Stage = stage }
	if ctx.Ranch and ctx.Ranch.SellPrice then
		return ctx.Ranch.SellPrice(entry)
	end
	local mega = if stage == 2 then Config.Evolution.MegaSellMult else 1
	return math.floor(def.Income * Config.MutationMult(mut) * Config.SellMultiplier * mega)
end

-- rounds up to a "nice" price: two significant digits ($137 -> $140, $12,345 -> $13,000), $5 steps below $100
local function niceCeil(x: number): number
	if not (x > 10) then
		return 10
	end
	local step = math.max(5, 10 ^ (math.floor(math.log10(x)) - 1))
	return math.ceil(x / step - 1e-9) * step
end

local function openingBid(def: any, mut: string, stage: number, value: number): number
	return niceCeil(math.max(value * A.OpenFrac, quickSell(def, mut, stage) * 1.5))
end

local function minNext(l: Lot): number
	return if l.HasBids then Config.AuctionMinNext(l.Bid) else l.Bid
end

-- The least a player can ever pay to win a house lot of this kind. Its opening is never lower than the first
-- term, and every house lot has an NPC whose max is >= NpcMax[1] x HouseValue[1] x income, which keeps raising
-- while it can afford the next bid (a lot never ends while an NPC still wants to raise), so a winning player
-- bid b always has AuctionMinNext(b) > that max.
local function houseFloor(def: any, mut: string, stage: number): number
	local income = baseIncome(def, mut, stage)
	local open = math.ceil(math.max(income * A.HouseValue[1] * A.OpenFrac, quickSell(def, mut, stage) * 1.5))
	local m = math.floor(A.NpcMax[1] * A.HouseValue[1] * income * 0.999999)
	local b = math.max(0, math.floor(m / (1 + A.MinRaise)) - 12)
	for _ = 1, 100000 do -- ~12 steps with the real Config; the cap only guards against a broken one
		if Config.AuctionMinNext(b) > m then
			break
		end
		b += 1
	end
	return math.max(open, b)
end

-- NPC bidders on a player's lot never go above this, so a seller's payout (bid minus the fee) always stays
-- below what the same brainrot costs at a house lot: buying from the house and reselling never pays.
local function playerLotCap(def: any, mut: string, stage: number): number
	local keep = math.max(1 - A.HouseFee, 0.01)
	return math.max(0, math.floor((houseFloor(def, mut, stage) - 1) / keep))
end

local function payoutOf(price: number): number
	return math.max(0, math.floor(price * (1 - A.HouseFee)))
end

-- The highest bid a PLAYER lot accepts: one raise above the most any NPC could ever bid on a player lot of this
-- brainrot (the top of NpcMax x the top of PlayerValue x its income: player lots are valued in PlayerValue), so a
-- player can always beat every NPC. Without a cap a second account could move any amount of cash to the seller
-- by overbidding; with it, an alt pays at most about what the NPCs could have paid. House lots need no cap: an
-- overbid there only costs the bidder.
local function bidCap(income: number, open: number): number
	local valueTop = math.max(A.PlayerValue[1], A.PlayerValue[2])
	local npcTop = math.max(A.NpcMax[1], A.NpcMax[2]) * valueTop * income
	return math.max(open, Config.AuctionMinNext(math.ceil(npcTop)))
end

----------------------------------------------------------------------
-- State payload (plain values only: strings, finite numbers, booleans, dense arrays, string-keyed tables)
----------------------------------------------------------------------
local function serverNow(): number
	local ok, t = pcall(function()
		return workspace:GetServerTimeNow()
	end)
	return if ok and finite(t) then t else os.time()
end

local function queueState(): { any }
	local out = {}
	for i, c in queue do
		out[i] = {
			CreatureId = c.CreatureId,
			Mut = c.Mut,
			Stage = c.Stage,
			Seller = c.SellerName,
			SellerUserId = c.SellerUserId,
		}
	end
	return out
end

local function buildState(event: any?): any
	local state: any = {
		Phase = phase,
		LotId = if phase == "idle" then 0 else lastLotId,
		Queue = queueState(),
		Event = event,
	}
	local now = os.clock()
	local l = lot
	if phase == "lot" and l then
		state.CreatureId = l.CreatureId
		state.Mut = l.Mut
		state.Stage = l.Stage
		state.Rarity = l.Def.Rarity
		state.Income = l.Income
		state.Seller = l.SellerName
		state.SellerUserId = l.SellerUserId
		state.Bid = l.Bid
		state.HasBids = l.HasBids
		state.MinNext = minNext(l)
		state.MaxBid = l.MaxBid -- player lots only: bids above it are lowered to it
		state.TopName = l.TopName
		state.TopUserId = l.TopUserId
		state.TopSeat = if l.TopNpc then l.TopNpc.Seat else 0
		state.EndsAt = serverNow() + math.max(0, l.EndsAt - now)
		-- UserIds whose bids this lot refuses (see Lot.Barred), sorted; left out while there are none
		local barred = {}
		for userId in l.Barred do
			table.insert(barred, userId)
		end
		if #barred > 0 then
			table.sort(barred)
			state.Barred = barred
		end
	elseif phase == "break" then
		state.BreakEndsAt = serverNow() + math.max(0, breakEndsAt - now)
	end
	return state
end

-- Fired on every change (new lot, bid, settle, queue change), never on a timer.
local function broadcast(event: any?)
	local remote = ctx.Remotes and ctx.Remotes.AuctionState
	if remote then
		remote:FireAllClients(buildState(event))
	end
end

----------------------------------------------------------------------
-- Stage visuals (cosmetic: a failure here never stops the auction)
----------------------------------------------------------------------
local function quiet(model: Instance)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
		end
	end
end

local function flatLook(from: Vector3, to: Vector3, fallback: Vector3): CFrame
	local d = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if d.Magnitude < 0.05 then
		d = Vector3.new(fallback.X, 0, fallback.Z)
		if d.Magnitude < 0.05 then
			d = Vector3.new(0, 0, -1)
		end
	end
	return CFrame.lookAt(from, from + d.Unit)
end

-- world point on top of a part (parts are assumed upright)
local function topOf(part: BasePart): Vector3
	return (part.CFrame * CFrame.new(0, part.Size.Y / 2, 0)).Position
end

-- average seat position (the auctioneer and the lot face the bidders); fallback when there are no seats
local function seatsCentre(fallback: Vector3): Vector3
	if #seatList == 0 then
		return fallback
	end
	local sum = Vector3.new(0, 0, 0)
	for _, s in seatList do
		sum += s.Part.Position
	end
	return sum / #seatList
end

local function nameTag(adornee: BasePart, text: string, color: Color3, height: number): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "NameTag"
	gui.Size = UDim2.new(6, 0, 1.1, 0)
	gui.StudsOffset = Vector3.new(0, height, 0)
	gui.MaxDistance = 90
	gui.LightInfluence = 0
	gui.Adornee = adornee
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = color
	label.TextStrokeTransparency = 0
	label.TextStrokeColor3 = Color3.fromRGB(20, 18, 30)
	label.Parent = gui
	gui.Parent = adornee
	return gui
end

local function decoPart(name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material, cylinder: boolean?): Part
	local p = Instance.new("Part")
	p.Name = name
	if cylinder then
		p.Shape = Enum.PartType.Cylinder
	end
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	return p
end

-- A gavel whose pivot is the handle end (the client swings it about the pivot's X axis to bang): the handle
-- points along the frame's look direction, the head stands upright at its far end.
local function buildGavel(frame: CFrame, parent: Instance): Model
	local gavel = Instance.new("Model")
	gavel.Name = "Gavel"
	local wood = Color3.fromRGB(122, 72, 38)
	local dark = Color3.fromRGB(84, 46, 24)
	local gold = Color3.fromRGB(255, 200, 60)
	local turnX = CFrame.Angles(0, math.pi / 2, 0) -- cylinder axis (local X) onto -Z
	local upright = CFrame.Angles(0, 0, math.pi / 2) -- cylinder axis onto +Y
	decoPart("Handle", Vector3.new(1.7, 0.22, 0.22), frame * CFrame.new(0, 0, -0.85) * turnX, wood, Enum.Material.Wood, true).Parent = gavel
	decoPart("Head", Vector3.new(1, 0.56, 0.56), frame * CFrame.new(0, 0, -1.78) * upright, dark, Enum.Material.Wood, true).Parent = gavel
	for _, dy in { -0.3, 0.3 } do
		decoPart("Band", Vector3.new(0.1, 0.6, 0.6), frame * CFrame.new(0, dy, -1.78) * upright, gold, Enum.Material.Metal, true).Parent = gavel
	end
	gavel.WorldPivot = frame
	gavel.Parent = parent
	return gavel
end

local function buildDisplay(def: any, mut: string, stage: number): Model?
	local ok, model = pcall(Builder.Build, def, mut, stage)
	if not ok or typeof(model) ~= "Instance" or not (model :: Model).PrimaryPart then
		warn("[Auction] could not build " .. tostring(def and def.Id) .. ": " .. tostring(model))
		return nil
	end
	quiet(model)
	return model
end

local function buildAuctioneer(folder: Instance)
	local spot = info.AuctioneerSpot
	if not isPart(spot) then
		return
	end
	local def = Config.CreatureById[AUCTIONEER_ID] or byRarity.Secret and byRarity.Secret[1] or Config.Creatures[1]
	local model = buildDisplay(def, "Gold", 1)
	if not model then
		return
	end
	-- the island has its own few lights; the auctioneer keeps the gold sparkles but drops its PointLight
	for _, d in model:GetDescendants() do
		if d:IsA("PointLight") then
			d:Destroy()
		end
	end
	model.Name = "Auctioneer"
	local root = model.PrimaryPart :: BasePart
	local h = root.Size.Y
	local pos = topOf(spot) + Vector3.new(0, h / 2 + 0.05, 0)
	local cf = flatLook(pos, seatsCentre(pos + spot.CFrame.LookVector), spot.CFrame.LookVector)
	model:PivotTo(cf)
	nameTag(root, "🔨 The Auctioneer", Color3.fromRGB(255, 214, 90), h / 2 + 1.4)
	model.Parent = folder
	-- held at its right side, pointing at the audience
	local frame = cf * CFrame.new(root.Size.X / 2 + 0.35, h * 0.08, -root.Size.Z * 0.25)
	buildGavel(frame, folder)
end

local function buildBidder(slot: { Index: number, Part: BasePart }, name: string)
	local commons = byRarity.Common or Config.Creatures
	local def = commons[math.random(1, #commons)]
	local model = buildDisplay(def, "Normal", 1)
	if not model then
		return
	end
	pcall(function()
		model:ScaleTo(0.8) -- "small" bidders, so the lot stays the star
	end)
	model.Name = "Bidder"
	model:SetAttribute("Seat", slot.Index)
	local seat = slot.Part
	local root = model.PrimaryPart :: BasePart
	local half = root.Size * 0.5
	local pos = topOf(seat) + Vector3.new(0, half.Y + 0.05, 0)
	local cf = flatLook(pos, stagePoint or (pos + seat.CFrame.LookVector), seat.CFrame.LookVector)
	model:PivotTo(cf)
	nameTag(root, name, Color3.fromRGB(255, 240, 200), half.Y + 1.1)
	-- the paddle rests low at its right side; the client raises it when this seat bids (TopSeat)
	local paddle = decoPart("Paddle", Vector3.new(1.3, 1.6, 0.18), cf * CFrame.new(half.X + 0.7, -half.Y * 0.2, -0.2), Color3.fromRGB(255, 248, 236), Enum.Material.SmoothPlastic)
	paddle:SetAttribute("Seat", slot.Index)
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
		local sg = Instance.new("SurfaceGui")
		sg.Face = face
		sg.LightInfluence = 0
		local label = Instance.new("TextLabel")
		label.BackgroundTransparency = 1
		label.Size = UDim2.fromScale(1, 1)
		label.Font = Enum.Font.FredokaOne
		label.TextScaled = true
		label.Text = tostring(slot.Index)
		label.TextColor3 = Color3.fromRGB(200, 40, 50)
		label.Parent = sg
		sg.Parent = paddle
	end
	paddle.Parent = model
	model.Parent = seat
end

local function buildStage()
	local folder = info.Folder
	if typeof(folder) ~= "Instance" then
		return
	end
	local ok, err = pcall(buildAuctioneer, folder)
	if not ok then
		warn("[Auction] auctioneer error: " .. tostring(err))
	end
	for i, slot in seatList do
		local ok2, err2 = pcall(buildBidder, slot, bidderNames[i] or "Bidder")
		if not ok2 then
			warn("[Auction] bidder error: " .. tostring(err2))
		end
	end
end

-- The lot spins (Ambience moves every part of a Spin model each frame). CreatureBuilder welds every part to the
-- Root, and writing the CFrame of one welded part moves its whole assembly, so a welded lot would cost ~N x N
-- part moves per frame. Unwelded, anchored parts cost N, and nothing else ever moves the lot.
local function freeze(model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("WeldConstraint") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
		end
	end
end

local function buildLotModel(l: Lot)
	local stage = info and info.LotStage
	local folder = info and info.Folder
	if not isPart(stage) or typeof(folder) ~= "Instance" then
		return
	end
	local model = buildDisplay(l.Def, l.Mut, l.Stage)
	if not model then
		return
	end
	local root = model.PrimaryPart :: BasePart
	-- Tall lots (Megas reach 13 studs) are shown at LOT_MAX_HEIGHT, so the Board behind the stage stays readable
	-- from the seats. No name tag either: it would float right over the Board's text, and the Board and the
	-- lot card in the auction panel already show the name, rarity, mutation and income.
	if root.Size.Y > LOT_MAX_HEIGHT then
		local okScale, scaleErr = pcall(function()
			model:ScaleTo(LOT_MAX_HEIGHT / root.Size.Y)
		end)
		if not okScale then
			warn("[Auction] could not scale the lot: " .. tostring(scaleErr))
		end
	end
	freeze(model)
	model.Name = "AuctionLot"
	model:SetAttribute("LotId", l.Id)
	model:SetAttribute("Spin", LOT_SPIN) -- set before parenting: Ambience reads it when the model appears
	local pos = topOf(stage) + Vector3.new(0, root.Size.Y / 2 + 0.1, 0)
	model:PivotTo(flatLook(pos, seatsCentre(pos + stage.CFrame.LookVector), stage.CFrame.LookVector))
	model.Parent = folder
	l.Model = model
end

local function destroyLotModel(l: Lot)
	local model = l.Model
	l.Model = nil
	if model then
		model:Destroy()
	end
end

----------------------------------------------------------------------
-- Lots
----------------------------------------------------------------------
local function rollRarity(): string
	local total = 0
	for _, r in Config.RarityOrder do
		if byRarity[r] then
			total += math.max(0, tonumber(A.RarityWeights[r]) or 0)
		end
	end
	local x = math.random() * total
	for _, r in Config.RarityOrder do
		if byRarity[r] then
			x -= math.max(0, tonumber(A.RarityWeights[r]) or 0)
			if x < 0 then
				return r
			end
		end
	end
	return Config.Creatures[1].Rarity
end

type Spec = { Def: any, Mut: string, Stage: number, Value: number, Open: number }

local function houseSpec(): Spec
	local pool = byRarity[rollRarity()] or Config.Creatures
	local def = pool[math.random(1, #pool)]
	local mut = Config.RollMutation(A.MutationLuck)
	local stage = if math.random() < A.MegaChance then 2 else 1
	local value = baseIncome(def, mut, stage) * randIn(A.HouseValue)
	return { Def = def, Mut = mut, Stage = stage, Value = value, Open = openingBid(def, mut, stage, value) }
end

-- The richest cash of the players on the island (or on the server, if nobody is up there); nil = no players.
local function richestCash(): number?
	local onIsle: number?, anyone: number? = nil, nil
	for _, p in Players:GetPlayers() do
		local d = dataOf(p)
		local cash = d and tonumber(d.Cash)
		if cash and finite(cash) then
			anyone = math.max(anyone or 0, cash)
			local hrp = rootOf(p)
			if hrp and onIsland(hrp.Position) then
				onIsle = math.max(onIsle or 0, cash)
			end
		end
	end
	return onIsle or anyone
end

-- A house lot that someone present could afford: re-rolled while its opening is beyond REROLL_CASH_MULT x the
-- richest present player's cash; if every try is, the cheapest one is kept.
local function pickHouseSpec(): Spec
	local richest = richestCash()
	local best = houseSpec()
	if not richest then
		return best
	end
	for _ = 1, REROLLS do
		if best.Open <= richest * REROLL_CASH_MULT then
			break
		end
		local s = houseSpec()
		if s.Open < best.Open then
			best = s
		end
	end
	return best
end

local function consignmentValid(c: Consignment): boolean
	return present(c.Seller)
		and entryOwned(c.Seller, c.Entry)
		and c.Entry.Listed == true
		and c.Entry.Id == c.CreatureId
		and Config.CreatureById[c.CreatureId] ~= nil
end

local function makeNpcs(value: number, cap: number?): { Npc }
	local slots = math.max(#seatList, A.NpcCount[2], 1)
	local order = {}
	for i = 1, slots do
		order[i] = i
	end
	shuffle(order)
	local count = math.clamp(math.random(A.NpcCount[1], A.NpcCount[2]), 1, slots)
	local npcs: { Npc } = {}
	for i = 1, count do
		local k = order[i]
		local max = math.floor(randIn(A.NpcMax) * value)
		if cap then
			max = math.min(max, cap)
		end
		npcs[i] = {
			Seat = if seatList[k] then seatList[k].Index else 0,
			Name = bidderNames[(k - 1) % math.max(#bidderNames, 1) + 1] or "Bidder",
			Max = max,
			LastBid = 0,
			NextAt = nil,
		}
	end
	return npcs
end

local function startLot()
	local seller: Player? = nil
	local entry: any = nil
	local spec: Spec? = nil
	-- player lots first, in order; a stale one (seller gone, entry gone) is dropped
	while #queue > 0 and not spec do
		local c = table.remove(queue, 1) :: Consignment
		if consignmentValid(c) then
			local def = Config.CreatureById[c.CreatureId]
			local value = baseIncome(def, c.Mut, c.Stage) * randIn(A.PlayerValue)
			spec = { Def = def, Mut = c.Mut, Stage = c.Stage, Value = value, Open = openingBid(def, c.Mut, c.Stage, value) }
			seller, entry = c.Seller, c.Entry
		else
			unlist(if present(c.Seller) then c.Seller else nil, c.Entry)
		end
	end
	local s = spec or pickHouseSpec()
	local cap = if seller then playerLotCap(s.Def, s.Mut, s.Stage) else nil
	local income = baseIncome(s.Def, s.Mut, s.Stage)
	lastLotId += 1
	local l: Lot = {
		Id = lastLotId,
		Def = s.Def,
		CreatureId = s.Def.Id,
		Mut = s.Mut,
		Stage = s.Stage,
		Income = income,
		Value = s.Value,
		Seller = seller,
		SellerName = if seller then seller.DisplayName else "House",
		SellerUserId = if seller then seller.UserId else 0,
		Entry = entry,
		Open = s.Open,
		Bid = s.Open,
		HasBids = false,
		MaxBid = if seller then bidCap(income, s.Open) else nil,
		Top = nil,
		TopNpc = nil,
		TopName = "",
		TopUserId = 0,
		History = {},
		Barred = {},
		Npcs = makeNpcs(s.Value, cap),
		EndsAt = os.clock() + A.LotSeconds,
		Model = nil,
		Done = false,
	}
	lot = l
	phase = "lot"
	local ok, err = pcall(buildLotModel, l)
	if not ok then
		warn("[Auction] lot model error: " .. tostring(err))
	end
	broadcast({ Kind = "new", Name = l.SellerName, CreatureId = l.CreatureId })
end

local function lotName(l: Lot): string
	return Builder.DisplayName(l.Def, l.Mut, l.Stage)
end

-- A new top bid (player or NPC). Cash is only taken when the lot settles.
local function applyBid(l: Lot, amount: number, player: Player?, npc: Npc?)
	local prevTop = l.Top
	table.insert(l.History, { Amount = amount, Player = player, Npc = npc })
	l.Bid = amount
	l.HasBids = true
	l.Top = player
	l.TopNpc = npc
	if npc then
		npc.LastBid = amount
		npc.NextAt = nil
		l.TopName = npc.Name
		l.TopUserId = 0
	elseif player then
		l.TopName = player.DisplayName
		l.TopUserId = player.UserId
	end
	local now = os.clock()
	if l.EndsAt - now < A.SnipeSeconds then
		l.EndsAt = now + A.SnipeSeconds -- anti-snipe: everyone gets time to answer a late bid
	end
	if prevTop and prevTop ~= player then
		notify(prevTop, "Outbid! " .. l.TopName .. " bid " .. Util.Money(amount) .. " on " .. lotName(l) .. ".", "error")
	end
	broadcast({ Kind = "bid", Name = l.TopName, Price = amount, WinnerUserId = l.TopUserId })
end

-- NPCs that are not on top and can afford the next bid raise after thinking for NpcDelay. force = the lot is
-- over: the first NPC that still wants to raise bids right away (the anti-snipe rule then extends the lot).
local function npcStep(l: Lot, now: number, force: boolean): boolean
	local need = minNext(l)
	local pick: Npc? = nil
	for _, npc in l.Npcs do
		if npc ~= l.TopNpc and need <= npc.Max then
			if npc.NextAt == nil then
				npc.NextAt = now + randIn(A.NpcDelay)
			end
			local at = npc.NextAt :: number
			if (force or now >= at) and (pick == nil or at < (pick.NextAt :: number)) then
				pick = npc
			end
		else
			npc.NextAt = nil
		end
	end
	if pick then
		applyBid(l, need, nil, pick)
		return true
	end
	return false
end

local function bestNpc(l: Lot): Npc?
	local best: Npc? = nil
	for _, npc in l.Npcs do
		if npc.LastBid > 0 and (best == nil or npc.LastBid > best.LastBid) then
			best = npc
		end
	end
	return best
end

-- the winner must still be here, afford the bid and have room on the ranch
local function canPay(player: Player, price: number): boolean
	local d = dataOf(player)
	return d ~= nil
		and player.Parent ~= nil
		and ctx.Ranch.GetPlot(player) ~= nil
		and ctx.Ranch.FreeSlots(player) > 0
		and (tonumber(d.Cash) or 0) >= price
end

-- Takes all of a player's bids off a lot (they left, rebirthed or could not pay at the end). If they were on
-- top, their price does not stay: the latest bid still standing (an NPC's, or one of a player who is still here)
-- is the top again, or the lot goes back to its opening. So a jump bid nobody pays for can never scare the NPCs
-- off and leave a player's lot unsold or cheap. A top bidder whose bids are undone is barred from this lot (a
-- rejoin is a new Player with the same UserId): every undo of the top gives the lot SnipeSeconds more, so
-- accounts that bid, leave and rejoin could otherwise keep one lot open for ever. Returns true when the top bid
-- changed.
local function undoBids(l: Lot, player: Player): boolean
	local kept: { BidRec } = {}
	for _, b in l.History do
		if b.Player ~= player then
			table.insert(kept, b)
		end
	end
	l.History = kept
	if l.Top ~= player then
		return false
	end
	l.Barred[player.UserId] = true
	-- bids of players who are gone or barred never come back as the top
	while #kept > 0 do
		local b = kept[#kept]
		local p = b.Player
		if b.Npc or (p and present(p) and not l.Barred[p.UserId]) then
			break
		end
		table.remove(kept)
	end
	local b = kept[#kept]
	if b then
		l.Bid = b.Amount
		l.HasBids = true
		l.Top = b.Player
		l.TopNpc = b.Npc
		l.TopName = if b.Npc then b.Npc.Name else (b.Player :: Player).DisplayName
		l.TopUserId = if b.Player then b.Player.UserId else 0
	else
		l.Bid = l.Open
		l.HasBids = false
		l.Top = nil
		l.TopNpc = nil
		l.TopName = ""
		l.TopUserId = 0
	end
	for _, npc in l.Npcs do
		npc.NextAt = nil -- think again about the new price
	end
	-- everyone (NPCs included) gets time to answer the lower price
	local now = os.clock()
	if l.EndsAt - now < A.SnipeSeconds then
		l.EndsAt = now + A.SnipeSeconds
	end
	if l.Top then
		notify(l.Top, "👑 You're the top bidder on " .. lotName(l) .. " again!", "good")
	end
	return true
end

local function cancelEvent(l: Lot): any
	return { Kind = "cancel", Name = l.SellerName, CreatureId = l.CreatureId }
end

local function announce(l: Lot, text: string)
	local rarity = Config.Rarities[l.Def.Rarity]
	if rarity and rarity.Order >= ANNOUNCE_ORDER and ctx.NotifyAll then
		ctx.NotifyAll(text, "rare")
	end
end

-- Moves the money and the brainrot for a finished lot; returns the Event for the broadcast.
local function resolve(l: Lot): any
	local seller = l.Seller
	local name = lotName(l)
	if seller and not (present(seller) and entryOwned(seller, l.Entry)) then
		unlist(if present(seller) then seller else nil, l.Entry)
		notify(l.Top, "The lot was called off.", "info")
		return cancelEvent(l)
	end

	-- the top player if they can still pay, else the best NPC at its last bid
	local winner: Player? = nil
	local npcWinner: Npc? = nil
	local price = 0
	local top = l.Top
	if top and l.HasBids then
		if canPay(top, l.Bid) then
			winner, price = top, l.Bid
		else
			notify(top, "You couldn't pay for " .. name .. " (cash or ranch space), so it went to the next bidder.", "error")
		end
	end
	if not winner then
		npcWinner = bestNpc(l)
		price = if npcWinner then npcWinner.LastBid else 0
	end
	if not winner and not npcWinner then
		if seller then
			unlist(seller, l.Entry)
			notify(seller, "Your " .. name .. " didn't sell, so it's back on your ranch.", "info")
		end
		return { Kind = "unsold", CreatureId = l.CreatureId }
	end

	-- the seller's brainrot leaves their ranch first (by identity), so it can never end up in two places.
	-- Success is judged by the data, not the hook's result: a hook that errors after removing still removed.
	if seller then
		local ok, err = pcall(ctx.Ranch.RemoveEntry, seller, l.Entry)
		if not ok then
			warn("[Auction] RemoveEntry error: " .. tostring(err))
		end
		if entryOwned(seller, l.Entry) then
			unlist(seller, l.Entry)
			notify(winner, "The lot was called off.", "info")
			return cancelEvent(l)
		end
	end

	if winner then
		local d = dataOf(winner)
		local before = #d.Ranch
		d.Cash -= price
		local ok, err = pcall(ctx.Ranch.Deposit, winner, l.CreatureId, l.Mut, l.Stage)
		if not ok then
			warn("[Auction] Deposit error: " .. tostring(err))
		end
		if #d.Ranch <= before then
			-- unreachable after canPay; undo instead of losing anything (the seller gets their brainrot back)
			d.Cash += price
			if seller then
				local okBack, gave = pcall(ctx.Ranch.Deposit, seller, l.CreatureId, l.Mut, l.Stage)
				if not (okBack and gave) then
					ctx.AddCash(seller, payoutOf(price))
				end
			end
			warn("[Auction] deposit failed for lot " .. l.Id)
			return cancelEvent(l)
		end
		d.AuctionWins = (tonumber(d.AuctionWins) or 0) + 1
		notify(winner, "🔨 You won " .. name .. " for " .. Util.Money(price) .. "! It's on your ranch now.", "good")
		sync(winner)
		saveSoon(winner)
	end

	if seller then
		local payout = payoutOf(price)
		local sd = dataOf(seller)
		sd.Cash += payout
		sd.AuctionSales = (tonumber(sd.AuctionSales) or 0) + 1
		notify(
			seller,
			"🔨 Your " .. name .. " sold for " .. Util.Money(price) .. "! You got " .. Util.Money(payout)
				.. " (" .. math.floor(A.HouseFee * 100 + 0.5) .. "% auction fee).",
			"money"
		)
		sync(seller)
		saveSoon(seller)
	end

	-- big sales are news (NPC-only house sales are not, or they would spam everyone every few minutes)
	if winner then
		announce(l, "🔨 " .. winner.DisplayName .. " won " .. name .. " for " .. Util.Money(price) .. " at the Sky Auction!")
	elseif seller then
		announce(l, "🔨 " .. l.SellerName .. "'s " .. name .. " sold for " .. Util.Money(price) .. " at the Sky Auction!")
	end

	return {
		Kind = "sold",
		Name = if winner then winner.DisplayName else (npcWinner :: Npc).Name,
		Price = price,
		WinnerUserId = if winner then winner.UserId else 0,
		CreatureId = l.CreatureId,
	}
end

local function toBreak()
	lot = nil
	phase = "break"
	breakEndsAt = os.clock() + A.BreakSeconds
end

local function settle(l: Lot)
	if l.Done then
		return
	end
	l.Done = true -- before any money moves: an error below can never make it settle twice
	toBreak()
	local ok, event = pcall(resolve, l)
	if not ok then
		warn("[Auction] settle error on lot " .. l.Id .. ": " .. tostring(event))
		if l.Seller and entryOwned(l.Seller, l.Entry) then
			unlist(l.Seller, l.Entry)
		end
		event = cancelEvent(l)
	end
	destroyLotModel(l)
	broadcast(event)
end

local function cancelLot(l: Lot)
	if l.Done then
		return
	end
	l.Done = true
	toBreak()
	unlist(if present(l.Seller) then l.Seller else nil, l.Entry)
	notify(l.Top, "The lot was called off.", "info")
	destroyLotModel(l)
	broadcast(cancelEvent(l))
end

local function tick()
	local now = os.clock()
	if phase == "break" then
		if now >= breakEndsAt then
			startLot()
		end
	elseif phase == "lot" then
		local l = lot
		if not l then
			toBreak()
			return
		end
		npcStep(l, now, false)
		if now >= l.EndsAt then
			-- the top player must be able to pay when the lot ends; if not, their bids are undone (no more bids
			-- from them on this lot) and the lot runs on, so the others can bid again at the lower price
			local top = l.Top
			if top and not canPay(top, l.Bid) then
				l.Barred[top.UserId] = true
				undoBids(l, top)
				notify(top, "You couldn't pay for " .. lotName(l) .. " (cash or ranch space), so your bid was cancelled.", "error")
				broadcast(nil)
			end
			-- a lot never ends while an NPC still wants to raise (it bids now and the lot runs on)
			if now >= l.EndsAt and not npcStep(l, now, true) then
				settle(l)
			end
		end
	end
end

-- Unlists ranch entries still marked Listed that no queued or on-stage lot holds (e.g. a consignment popped
-- from the queue right before an error), so nothing stays unsellable until a rejoin.
local function sweepListed()
	local held: { [any]: boolean } = {}
	for _, c in queue do
		held[c.Entry] = true
	end
	if lot and lot.Entry then
		held[lot.Entry] = true
	end
	for _, p in Players:GetPlayers() do
		local d = dataOf(p)
		if d and type(d.Ranch) == "table" then
			for _, e in d.Ranch do
				if type(e) == "table" and e.Listed and not held[e] then
					unlist(p, e)
				end
			end
		end
	end
end

-- after an unexpected error: drop the current lot cleanly and wait a full break before the next one
local function recover()
	local l = lot
	if l and not l.Done then
		local ok, err = pcall(cancelLot, l)
		if not ok then
			warn("[Auction] recover error: " .. tostring(err))
		end
	end
	toBreak()
	local ok, err = pcall(function()
		sweepListed()
		broadcast(nil)
	end)
	if not ok then
		warn("[Auction] recover error: " .. tostring(err))
	end
end

local function loop()
	while true do
		task.wait(TICK)
		local ok, err = pcall(tick)
		if not ok then
			warn("[Auction] tick error: " .. tostring(err))
			recover()
		end
	end
end

----------------------------------------------------------------------
-- Remotes
----------------------------------------------------------------------
local function closed(player: Player)
	notify(player, "The Sky Auction is closed right now.", "error")
end

local function hasLot(player: Player): boolean
	if lot and lot.Seller == player then
		return true
	end
	for _, c in queue do
		if c.Seller == player then
			return true
		end
	end
	return false
end

local function onBid(player: Player, lotId: any, amount: any)
	if not finite(lotId) or not finite(amount) then
		return -- junk
	end
	if not info then
		closed(player)
		return
	end
	local d = dataOf(player)
	if not d then
		return
	end
	local now = os.clock()
	local last = lastBidAt[player]
	if last and now - last < A.BidCooldown then
		return -- spam: dropped silently
	end
	lastBidAt[player] = now
	local l = lot
	if phase ~= "lot" or not l or lotId ~= l.Id or now >= l.EndsAt then
		notify(player, "That lot is over! Wait for the next one.", "info")
		return
	end
	if not inHall(player) then
		notify(player, "Walk into the auction hall to bid!", "error")
		return
	end
	if l.Seller == player then
		notify(player, "You can't bid on your own brainrot!", "error")
		return
	end
	if l.Top == player then
		notify(player, "You're already the top bidder!", "info")
		return
	end
	if l.Barred[player.UserId] then
		notify(player, "Your top bid on this lot was cancelled, so you can't bid on it again.", "error")
		return
	end
	local bid = math.floor(amount)
	local need = minNext(l)
	if bid < need then
		notify(player, "Bid at least " .. Util.Money(need) .. "!", "error")
		return
	end
	local cap = l.MaxBid
	local lowered = false
	if cap and bid > cap then
		if need > cap then
			notify(player, "This lot is at its top price! Nobody can bid higher.", "info")
			return
		end
		bid = cap -- never more than the most this brainrot can go for
		lowered = true
	end
	if bid > (tonumber(d.Cash) or 0) then
		notify(player, "Not enough cash for a " .. Util.Money(bid) .. " bid!", "error")
		return
	end
	if not ctx.Ranch.GetPlot(player) then
		notify(player, "You need a ranch to bid!", "error")
		return
	end
	if ctx.Ranch.FreeSlots(player) <= 0 then
		notify(player, "Your ranch is full! Free a slot to bid.", "error")
		return
	end
	applyBid(l, bid, player, nil)
	if lowered then
		notify(player, "Your bid was lowered to " .. Util.Money(bid) .. ", the most this lot can go for.", "info")
	end
end

local function onConsign(player: Player, slot: any)
	if not finite(slot) or slot % 1 ~= 0 then
		return -- junk
	end
	if not info or not ctx.Ranch.SetListed or not ctx.Ranch.RemoveEntry then
		closed(player)
		return
	end
	local d = dataOf(player)
	if not d then
		return
	end
	local entry = d.Ranch[slot]
	if type(entry) ~= "table" then
		notify(player, "That ranch slot is empty!", "error")
		return
	end
	local def = Config.CreatureById[entry.Id]
	if not def then
		return
	end
	if entry.Listed then
		notify(player, "It's already up for auction!", "error")
		return
	end
	if #queue >= A.QueueMax then
		notify(player, "The auction queue is full! Try again in a minute.", "error")
		return
	end
	if hasLot(player) then
		notify(player, "You already have a brainrot in the auction! Wait until it's sold.", "error")
		return
	end
	if not inHall(player) and not nearDesk(player) then
		notify(player, "Go to the consign desk at the Sky Auction first!", "error")
		return
	end
	local mut = if type(entry.Mut) == "string" then entry.Mut else "Normal"
	local stage = stageOf(entry)
	local ok, err = pcall(ctx.Ranch.SetListed, player, entry, true)
	if not ok then
		warn("[Auction] SetListed error: " .. tostring(err))
	end
	if entry.Listed ~= true then
		entry.Listed = true -- the hook must have set it; never queue an entry that can still be sold
	end
	table.insert(queue, {
		Seller = player,
		Entry = entry,
		CreatureId = entry.Id,
		Mut = mut,
		Stage = stage,
		SellerName = player.DisplayName,
		SellerUserId = player.UserId,
	})
	local ahead = #queue - 1 + (if phase == "lot" then 1 else 0)
	notify(
		player,
		"🔨 " .. Builder.DisplayName(def, mut, stage) .. " is up for auction! "
			.. (if ahead == 0 then "It's next on stage." else ahead .. " lot" .. (if ahead == 1 then "" else "s") .. " before it."),
		"good"
	)
	broadcast(nil)
end

----------------------------------------------------------------------
-- Public API
----------------------------------------------------------------------
-- Takes back this player's queued / on-stage lot (the entry stays on their ranch, unlisted) and takes their bids
-- off the current lot (if they were on top, the latest bid still standing is the top again, or the opening; the
-- lot runs at least SnipeSeconds more and they can't bid on it again). Rebirth calls this before the ranch is wiped.
function Auction.CancelPlayerLots(player: Player)
	local changed = false
	for i = #queue, 1, -1 do
		local c = queue[i]
		if c.Seller == player then
			table.remove(queue, i)
			unlist(player, c.Entry)
			changed = true
		end
	end
	local l = lot
	if l and not l.Done then
		if l.Seller == player then
			cancelLot(l) -- broadcasts (with the queue as it is now)
			return
		elseif undoBids(l, player) then
			changed = true
		end
	end
	if changed then
		broadcast(nil)
	end
end

-- The player is leaving (Main calls this before their plot is released).
function Auction.CleanupPlayer(player: Player)
	lastBidAt[player] = nil
	Auction.CancelPlayerLots(player)
end

function Auction.GetState(): any
	return buildState(nil)
end

function Auction.Init(context: any)
	ctx = context
	info = if type(ctx.SkyAuction) == "table" then ctx.SkyAuction else nil
	local remotes = ctx.Remotes or {}
	if remotes.AuctionBid then
		remotes.AuctionBid.OnServerEvent:Connect(function(player: Player, lotId: any, amount: any)
			onBid(player, lotId, amount)
		end)
	end
	if remotes.AuctionConsign then
		remotes.AuctionConsign.OnServerEvent:Connect(function(player: Player, slot: any)
			onConsign(player, slot)
		end)
	end
	if remotes.GetAuction then
		remotes.GetAuction.OnServerInvoke = function()
			return buildState(nil)
		end
	end
	if not info then
		phase = "idle" -- no island: nothing runs, bids and consignments are refused politely
		return
	end

	bidderNames = table.clone(A.NpcNames)
	shuffle(bidderNames)
	-- stage furniture (a malformed island only costs the visuals / the desk shortcut, never the auction)
	local found, findErr = pcall(function()
		if type(info.Seats) == "table" then
			for i, seat in info.Seats do
				if isPart(seat) then
					local n = tonumber(string.match(seat.Name, "^Seat(%d+)$")) or i
					table.insert(seatList, { Index = n, Part = seat })
				end
			end
		end
		if isPart(info.LotStage) then
			stagePoint = topOf(info.LotStage)
		elseif isPart(info.AuctioneerSpot) then
			stagePoint = info.AuctioneerSpot.Position
		end
		local folder = info.Folder
		if typeof(folder) == "Instance" then
			local desk = folder:FindFirstChild("ConsignDesk", true)
			if desk and desk:IsA("BasePart") then
				table.insert(deskPoints, desk.Position)
			elseif desk and desk:IsA("Model") then
				table.insert(deskPoints, desk:GetPivot().Position)
			end
			local prompt = folder:FindFirstChild("ConsignPrompt", true)
			local holder = prompt and prompt.Parent
			if holder and holder:IsA("BasePart") then
				table.insert(deskPoints, holder.Position)
			end
		end
	end)
	if not found then
		warn("[Auction] island setup error: " .. tostring(findErr))
	end
	local ok, err = pcall(buildStage)
	if not ok then
		warn("[Auction] stage error: " .. tostring(err))
	end

	phase = "break"
	breakEndsAt = os.clock() + A.BreakSeconds
	task.spawn(loop)
end

return Auction
