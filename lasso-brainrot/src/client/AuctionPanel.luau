-- Sky Auction UI (docs/SPEC_v4.md section 6): the side panel shown inside workspace.Map.SkyAuction.HallZone
-- (or while pinned), the "SELL YOURS" consign list (also opened by the ConsignPrompt), and the client-made
-- SurfaceGui on the stage Board. State arrives with AuctionState (S->all, every change) and GetAuction (on
-- first need). Countdowns use workspace:GetServerTimeNow(), so a wrong phone clock can't skew them.
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local UIKit = require(script.Parent:WaitForChild("UIKit", 10) :: ModuleScript)

local player = Players.LocalPlayer

local AuctionPanel = {}

local WHITE, INK, GOLD = UIKit.WHITE, UIKit.INK, UIKit.GOLD
local C = UIKit.C
local corner, stroke, gradient, label, button, paint = UIKit.corner, UIKit.stroke, UIKit.gradient, UIKit.label, UIKit.button, UIKit.paint
local thin, ink, card, pill = UIKit.thin, UIKit.ink, UIKit.card, UIKit.pill
local num = UIKit.num

local A = Config.Auction

local ACCENT = Color3.fromRGB(206, 52, 76) -- auction-house crimson
local CLOCK_BLUE = Color3.fromRGB(60, 120, 220)
local CLOCK_RED = Color3.fromRGB(230, 60, 60)
local MONEY = Color3.fromRGB(60, 190, 80)
local TICK = 0.1 -- loop step while something is on screen
local IDLE_TICK = 0.25 -- loop step otherwise (hall check)
-- the server counts 6 studs around HallZone as "in the hall": enter at 1 and leave at 4, so whenever this
-- panel lets you bid, the server agrees
local HALL_ENTER_MARGIN = 1
local HALL_EXIT_MARGIN = 4
local DESK_RANGE = 11 -- the server lets you consign within 12 studs of the ConsignDesk / its prompt
local BOARD_DIST = 320 -- the board text updates only this close to the camera
local FETCH_TIMEOUT = 8
local FETCH_RETRY = 10
local BID_PENDING = 1.2 -- seconds the bid buttons wait for the server's answer
local RESEARCH_EVERY = 2 -- seconds between searches for island parts that are not there yet
local PLUS_FRACTION = 1.25 -- the "+25%" button
local FAR_FROM_HALL = 250 -- farther than this from HallZone = not on the island: bidding needs a balloon trip
-- side panel heights: the full layout, and a compact one for touch screens where the full panel would reach
-- Roblox's touch jump button (no queue row; SELL moves into the header)
local FULL_H = 462
local COMPACT_H = 322
local COLLAPSED_H = 98
local PANEL_W = 340
local PANEL_RIGHT = 14 -- gap to the screen's right edge
local PANEL_TOP = 8

local PHASES = { lot = true, ["break"] = true, idle = true }
local EVENTS = { new = true, bid = true, sold = true, unsold = true, cancel = true }

----------------------------------------------------------------------
-- State helpers
----------------------------------------------------------------------
local function baseIncome(def: any, mut: string, stage: number): number
	return (def.Income or 0) * Config.MutationMult(mut) * (if stage == 2 then Config.Evolution.MegaIncomeMult or 1 else 1)
end

local function displayName(def: any?, mut: string?, stage: number?): string
	if not def then
		return "Mystery Brainrot"
	end
	local name = def.Name
	if stage == 2 then
		name = "Mega " .. name
	end
	if mut and mut ~= "Normal" then
		return mut .. " " .. name
	end
	return name
end

local function rarityColor(rarity: string?): Color3
	local r = rarity and Config.Rarities[rarity]
	return r and r.Color or WHITE
end

-- AuctionState / GetAuction payload -> a complete, validated table (nil if unusable)
local function normalize(raw: any): any?
	if type(raw) ~= "table" then
		return nil
	end
	local s: any = {}
	s.Phase = if type(raw.Phase) == "string" and PHASES[raw.Phase] then raw.Phase else "idle"
	s.LotId = num(raw.LotId, 0)
	local def = if type(raw.CreatureId) == "string" then Config.CreatureById[raw.CreatureId] else nil
	s.Def = def
	s.CreatureId = def and def.Id or nil
	s.Mut = if type(raw.Mut) == "string" and (raw.Mut == "Normal" or Config.MutationByName[raw.Mut]) then raw.Mut else "Normal"
	s.Stage = if num(raw.Stage, 1) == 2 then 2 else 1
	local rarity = def and def.Rarity or raw.Rarity
	s.Rarity = if type(rarity) == "string" and Config.Rarities[rarity] then rarity else "Common"
	s.Income = math.max(0, num(raw.Income, if def then baseIncome(def, s.Mut, s.Stage) else 0))
	s.Seller = if type(raw.Seller) == "string" and raw.Seller ~= "" then raw.Seller else "House"
	s.SellerUserId = num(raw.SellerUserId, 0)
	s.Bid = math.max(0, num(raw.Bid, 0))
	s.HasBids = raw.HasBids == true
	s.MinNext = math.max(0, math.ceil(num(raw.MinNext, if s.HasBids then Config.AuctionMinNext(s.Bid) else s.Bid)))
	-- player lots only: the most this lot can go for (the server lowers higher bids to it)
	local maxBid = num(raw.MaxBid, 0)
	s.MaxBid = if maxBid > 0 then maxBid else nil
	s.TopName = if type(raw.TopName) == "string" then raw.TopName else ""
	s.TopUserId = num(raw.TopUserId, 0)
	s.TopSeat = math.clamp(math.floor(num(raw.TopSeat, 0)), 0, 64)
	-- UserIds this lot refuses: their top bid on it was cancelled (Auction.undoBids). The server sends the list only
	-- during a lot and only while it has someone in it; a new lot starts empty
	s.Barred = {}
	if type(raw.Barred) == "table" then
		for i = 1, math.min(#raw.Barred, 64) do
			local id = raw.Barred[i]
			if type(id) == "number" then
				table.insert(s.Barred, id)
			end
		end
	end
	s.EndsAt = num(raw.EndsAt, 0)
	s.BreakEndsAt = num(raw.BreakEndsAt, 0)
	s.Queue = {}
	if type(raw.Queue) == "table" then
		for i = 1, math.min(#raw.Queue, 10) do
			local q = raw.Queue[i]
			if type(q) == "table" then
				local qd = if type(q.CreatureId) == "string" then Config.CreatureById[q.CreatureId] else nil
				table.insert(s.Queue, {
					Def = qd,
					Mut = if type(q.Mut) == "string" then q.Mut else "Normal",
					Stage = if num(q.Stage, 1) == 2 then 2 else 1,
					Seller = if type(q.Seller) == "string" then q.Seller else "?",
					SellerUserId = num(q.SellerUserId, 0),
				})
			end
		end
	end
	local ev = raw.Event
	if type(ev) == "table" and type(ev.Kind) == "string" and EVENTS[ev.Kind] then
		s.Event = {
			Kind = ev.Kind,
			Name = if type(ev.Name) == "string" then ev.Name else "",
			Price = math.max(0, num(ev.Price, 0)),
			WinnerUserId = num(ev.WinnerUserId, 0),
			CreatureId = if type(ev.CreatureId) == "string" then ev.CreatureId else nil,
		}
	end
	return s
end
AuctionPanel.Normalize = normalize

local function plusAmount(s: any): number
	local p = math.max(s.MinNext, math.ceil(s.Bid * PLUS_FRACTION))
	if s.MaxBid then
		p = math.min(p, s.MaxBid)
	end
	return p
end
AuctionPanel.PlusAmount = plusAmount

-- seconds left on the lot (or break), by the server clock
local function remaining(s: any): number
	local now = workspace:GetServerTimeNow()
	if s.Phase == "lot" then
		return math.max(0, s.EndsAt - now)
	elseif s.Phase == "break" then
		return math.max(0, s.BreakEndsAt - now)
	end
	return 0
end
AuctionPanel.Remaining = remaining

local function cash(): number
	return num(player:GetAttribute("Cash"), 0)
end

-- true when this lot refuses the local player's bids (state.Barred: their top bid on it was cancelled)
local function isBarred(s: any?): boolean
	return s ~= nil and type(s.Barred) == "table" and table.find(s.Barred, player.UserId) ~= nil
end

local function ranchFull(): boolean
	local count = num(player:GetAttribute("RanchCount"), 0)
	local slots = num(player:GetAttribute("Slots"), Config.Upgrades.Slots.Start)
	return count >= slots
end

-- Why the local player can't bid on this lot right now (nil = they can). Mirrors the server's checks it can see.
-- The second result is "fly" when the reason is that the player is not even on the island (`far`): the panel
-- then offers a balloon trip instead of a bid.
local function bidBlock(s: any?, inHall: boolean, far: boolean?): (string?, string?)
	if not s or s.Phase ~= "lot" then
		return "Wait for the next lot"
	end
	if s.SellerUserId ~= 0 and s.SellerUserId == player.UserId then
		return "It's your lot! Watch it sell 👀"
	end
	if s.TopUserId ~= 0 and s.TopUserId == player.UserId then
		return "You're the top bidder! 👑"
	end
	if isBarred(s) then
		-- the server refuses every bid from them until the next lot (short: one line on an 800x360 phone)
		return "Bid cancelled - no more bids on this lot"
	end
	if s.MaxBid and s.MinNext > s.MaxBid then
		return "Top price reached! Nobody can bid higher"
	end
	if remaining(s) <= 0 then
		return "Closing..."
	end
	if not inHall then
		if far then
			return "Fly to the Sky Auction to bid! 🎈", "fly"
		end
		return "Walk into the hall to bid", nil
	end
	if player:GetAttribute("PlotIndex") == nil then
		return "You need a ranch to bid"
	end
	if ranchFull() then
		return "Your ranch is full! Free a slot"
	end
	if cash() < s.MinNext then
		return "Not enough cash (need " .. Util.Money(s.MinNext) .. ")"
	end
	return nil
end
AuctionPanel.BidBlock = bidBlock

----------------------------------------------------------------------
-- Build
----------------------------------------------------------------------
-- hooks: Toast, Announce, SetActionVisible(bool), ShowModal(frame), Map (workspace.Map)
function AuctionPanel.Build(gui: ScreenGui, hooks: any): any
	local map: Instance? = hooks.Map

	----------------------------------------------------------------------
	-- side panel
	----------------------------------------------------------------------
	local EXPANDED = UDim2.fromOffset(PANEL_W, FULL_H)
	local EXPANDED_COMPACT = UDim2.fromOffset(PANEL_W, COMPACT_H)
	local COLLAPSED = UDim2.fromOffset(PANEL_W, COLLAPSED_H)
	local side = Instance.new("Frame")
	side.Name = "AuctionPanel"
	-- top-right: collapsed, it sits clear above the LASSO button
	side.AnchorPoint = Vector2.new(1, 0)
	side.Position = UDim2.new(1, -PANEL_RIGHT, 0, PANEL_TOP)
	side.Size = EXPANDED
	side.BackgroundColor3 = C.panel
	side.Visible = false
	side.Active = true -- taps on the panel stay on the panel
	corner(side, 22)
	stroke(side, 4)
	local sg = Instance.new("UIGradient")
	sg.Rotation = 90
	sg.Color = ColorSequence.new(C.panel, C.panelDark)
	sg.Parent = side
	side.Parent = gui

	local header = Instance.new("Frame")
	header.Name = "Header"
	header.Size = UDim2.new(1, 0, 0, 52)
	corner(header, 22)
	gradient(header, ACCENT)
	header.Parent = side
	local hfill = Instance.new("Frame") -- squares off the header's bottom corners
	hfill.BorderSizePixel = 0
	hfill.Size = UDim2.new(1, 0, 0, 22)
	hfill.Position = UDim2.new(0, 0, 1, -22)
	hfill.BackgroundColor3 = ACCENT
	hfill.Parent = header
	local title = label(header, "🔨 SKY AUCTION", UDim2.new(1, -112, 0, 34), UDim2.fromOffset(16, 9))
	title.Name = "Title"
	title.TextXAlignment = Enum.TextXAlignment.Left
	local pinBtn = button(side, "📌", C.grey, UDim2.fromOffset(38, 38), UDim2.new(1, -94, 0, 6), 10)
	;(pinBtn.Parent :: Frame).Name = "PinHolder"
	local foldBtn = button(side, "▾", C.blue, UDim2.fromOffset(38, 38), UDim2.new(1, -50, 0, 6), 10)
	;(foldBtn.Parent :: Frame).Name = "FoldHolder"
	-- compact layout only: SELL lives in the header (the full layout has a wide button at the bottom)
	local sellMini = button(side, "SELL", C.orange, UDim2.fromOffset(76, 38), UDim2.new(1, -176, 0, 6), 10)
	;(sellMini.Parent :: Frame).Name = "SellMiniHolder"
	;(sellMini.Parent :: Frame).Visible = false

	-- collapsed line: lot + bid + clock
	local mini = ink(label(side, "", UDim2.new(1, -24, 0, 30), UDim2.fromOffset(12, 60)), C.textBrown)
	mini.Name = "Mini"
	mini.Visible = false

	local body = Instance.new("Frame")
	body.Name = "Body"
	body.BackgroundTransparency = 1
	body.Position = UDim2.fromOffset(0, 52)
	body.Size = UDim2.new(1, 0, 1, -52)
	body.Parent = side

	-- lot card
	local lotCard = card(body, UDim2.new(1, -20, 0, 132), UDim2.fromOffset(10, 8))
	lotCard.Name = "Lot"
	local stripe = Instance.new("Frame")
	stripe.Name = "Stripe"
	stripe.Size = UDim2.new(0, 10, 1, -16)
	stripe.Position = UDim2.fromOffset(8, 8)
	stripe.BorderSizePixel = 0
	corner(stripe, 5)
	stripe.Parent = lotCard
	local lotName = thin(label(lotCard, "", UDim2.new(1, -116, 0, 30), UDim2.fromOffset(26, 8)), 2.2)
	lotName.Name = "LotName"
	lotName.TextXAlignment = Enum.TextXAlignment.Left
	local megaBadge = pill(lotCard, "⭐ MEGA", Color3.fromRGB(255, 150, 30), UDim2.fromOffset(76, 26), UDim2.new(1, -8, 0, 9), Vector2.new(1, 0))
	megaBadge.Name = "Mega"
	megaBadge.Visible = false
	local lotInfo = ink(label(lotCard, "", UDim2.new(1, -36, 0, 20), UDim2.fromOffset(26, 42)))
	lotInfo.Name = "Info"
	lotInfo.TextXAlignment = Enum.TextXAlignment.Left
	local lotIncome = thin(label(lotCard, "", UDim2.new(1, -36, 0, 26), UDim2.fromOffset(26, 66), MONEY), 2)
	lotIncome.Name = "Income"
	lotIncome.TextXAlignment = Enum.TextXAlignment.Left
	local lotSeller = ink(label(lotCard, "", UDim2.new(1, -36, 0, 20), UDim2.fromOffset(26, 98)), C.textBrown)
	lotSeller.Name = "Seller"
	lotSeller.TextXAlignment = Enum.TextXAlignment.Left
	local lotScale = Instance.new("UIScale")
	lotScale.Parent = lotCard

	-- bid box + countdown
	local bidBox = card(body, UDim2.new(1, -20, 0, 76), UDim2.fromOffset(10, 148))
	bidBox.Name = "BidBox"
	local bidTitle = ink(label(bidBox, "CURRENT BID", UDim2.new(1, -120, 0, 16), UDim2.fromOffset(12, 6)), C.textBrown)
	bidTitle.Name = "BidTitle"
	bidTitle.TextXAlignment = Enum.TextXAlignment.Left
	local bidAmount = thin(label(bidBox, "", UDim2.new(1, -120, 0, 30), UDim2.fromOffset(12, 22), MONEY), 2.2)
	bidAmount.Name = "Amount"
	bidAmount.TextXAlignment = Enum.TextXAlignment.Left
	local bidScale = Instance.new("UIScale")
	bidScale.Parent = bidAmount
	local topLine = ink(label(bidBox, "", UDim2.new(1, -120, 0, 18), UDim2.fromOffset(12, 53)))
	topLine.Name = "Top"
	topLine.TextXAlignment = Enum.TextXAlignment.Left
	local clockBox = Instance.new("Frame")
	clockBox.Name = "Clock"
	clockBox.AnchorPoint = Vector2.new(1, 0.5)
	clockBox.Position = UDim2.new(1, -10, 0.5, 0)
	clockBox.Size = UDim2.fromOffset(92, 56)
	gradient(clockBox, CLOCK_BLUE)
	corner(clockBox, 14)
	stroke(clockBox, 3)
	clockBox.Parent = bidBox
	local clockText = label(clockBox, "0:00", UDim2.new(1, -12, 1, -12), UDim2.fromOffset(6, 6))
	clockText.Name = "Time"
	local clockScale = Instance.new("UIScale")
	clockScale.Parent = clockBox

	-- bid buttons + reason
	local bidBtn = button(body, "BID", C.green, UDim2.new(0.5, -15, 0, 52), UDim2.fromOffset(10, 232), 14)
	;(bidBtn.Parent :: Frame).Name = "BidHolder"
	local plusBtn = button(body, "+25%", C.orange, UDim2.new(0.5, -15, 0, 52), UDim2.new(0.5, 5, 0, 232), 14)
	;(plusBtn.Parent :: Frame).Name = "PlusHolder"
	local reason = ink(label(body, "", UDim2.new(1, -24, 0, 18), UDim2.fromOffset(12, 292)), C.red)
	reason.Name = "Reason"

	-- queue preview
	local queueRow = Instance.new("Frame")
	queueRow.Name = "Queue"
	queueRow.BackgroundTransparency = 1
	queueRow.Position = UDim2.fromOffset(10, 312)
	queueRow.Size = UDim2.new(1, -20, 0, 46)
	queueRow.Parent = body
	local queueTitle = ink(label(queueRow, "UP NEXT", UDim2.new(1, -4, 0, 15), UDim2.fromOffset(2, 0)), C.textBrown)
	queueTitle.Name = "QueueTitle"
	queueTitle.TextXAlignment = Enum.TextXAlignment.Left
	local chips = Instance.new("Frame")
	chips.Name = "Chips"
	chips.BackgroundTransparency = 1
	chips.Position = UDim2.fromOffset(0, 17)
	chips.Size = UDim2.new(1, 0, 0, 28)
	chips.Parent = queueRow
	local cl = Instance.new("UIListLayout")
	cl.FillDirection = Enum.FillDirection.Horizontal
	cl.Padding = UDim.new(0, 4)
	cl.VerticalAlignment = Enum.VerticalAlignment.Center
	cl.SortOrder = Enum.SortOrder.LayoutOrder
	cl.Parent = chips
	local chipList: { TextLabel } = {}
	for i = 1, A.QueueMax do
		local chip = pill(chips, "", C.grey, UDim2.new(1 / A.QueueMax, -4, 1, 0), UDim2.new(), nil)
		chip.Name = "Chip" .. i
		chip.LayoutOrder = i
		chip.Visible = false
		chipList[i] = chip
	end
	local queueEmpty = ink(label(chips, "A surprise from the house!", UDim2.new(1, 0, 0.8, 0), UDim2.new()), C.textDark)
	queueEmpty.Name = "Empty"
	queueEmpty.LayoutOrder = 99

	local sellBtn = button(body, "🔨 SELL YOURS", C.orange, UDim2.new(1, -20, 0, 42), UDim2.fromOffset(10, 362), 14)
	;(sellBtn.Parent :: Frame).Name = "SellHolder"

	-- outbid / on-top flash over the whole panel
	local flash = Instance.new("Frame")
	flash.Name = "Flash"
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundColor3 = CLOCK_RED
	flash.BackgroundTransparency = 1
	flash.BorderSizePixel = 0
	flash.ZIndex = 8
	corner(flash, 22)
	flash.Parent = side
	local flashText = label(side, "", UDim2.new(1, -40, 0, 54), UDim2.new(0, 20, 0.5, -27))
	flashText.Name = "FlashText"
	flashText.ZIndex = 9
	flashText.Visible = false
	local flashScale = Instance.new("UIScale")
	flashScale.Parent = flashText

	-- full / compact geometry of the expanded panel: {Size, Position} per element (nil = keep)
	local bidHolder, plusHolder = bidBtn.Parent :: Frame, plusBtn.Parent :: Frame
	local GEO = {
		full = {
			{ lotCard, UDim2.new(1, -20, 0, 132), UDim2.fromOffset(10, 8) },
			{ lotName, UDim2.new(1, -116, 0, 30), UDim2.fromOffset(26, 8) },
			{ megaBadge, UDim2.fromOffset(76, 26), UDim2.new(1, -8, 0, 9) },
			{ lotInfo, UDim2.new(1, -36, 0, 20), UDim2.fromOffset(26, 42) },
			{ lotIncome, UDim2.new(1, -36, 0, 26), UDim2.fromOffset(26, 66) },
			{ lotSeller, UDim2.new(1, -36, 0, 20), UDim2.fromOffset(26, 98) },
			{ bidBox, UDim2.new(1, -20, 0, 76), UDim2.fromOffset(10, 148) },
			{ bidTitle, UDim2.new(1, -120, 0, 16), UDim2.fromOffset(12, 6) },
			{ bidAmount, UDim2.new(1, -120, 0, 30), UDim2.fromOffset(12, 22) },
			{ topLine, UDim2.new(1, -120, 0, 18), UDim2.fromOffset(12, 53) },
			{ clockBox, UDim2.fromOffset(92, 56), nil },
			{ bidHolder, UDim2.new(0.5, -15, 0, 52), UDim2.fromOffset(10, 232) },
			{ plusHolder, UDim2.new(0.5, -15, 0, 52), UDim2.new(0.5, 5, 0, 232) },
			{ reason, UDim2.new(1, -24, 0, 18), UDim2.fromOffset(12, 292) },
			{ title, UDim2.new(1, -112, 0, 34), nil },
		},
		compact = {
			{ lotCard, UDim2.new(1, -20, 0, 100), UDim2.fromOffset(10, 6) },
			{ lotName, UDim2.new(1, -116, 0, 28), UDim2.fromOffset(26, 6) },
			{ megaBadge, UDim2.fromOffset(76, 24), UDim2.new(1, -8, 0, 8) },
			{ lotInfo, UDim2.new(1, -36, 0, 18), UDim2.fromOffset(26, 36) },
			{ lotIncome, UDim2.new(1, -36, 0, 22), UDim2.fromOffset(26, 55) },
			{ lotSeller, UDim2.new(1, -36, 0, 17), UDim2.fromOffset(26, 78) },
			{ bidBox, UDim2.new(1, -20, 0, 70), UDim2.fromOffset(10, 112) },
			{ bidTitle, UDim2.new(1, -120, 0, 15), UDim2.fromOffset(12, 5) },
			{ bidAmount, UDim2.new(1, -120, 0, 28), UDim2.fromOffset(12, 20) },
			{ topLine, UDim2.new(1, -120, 0, 17), UDim2.fromOffset(12, 49) },
			{ clockBox, UDim2.fromOffset(92, 52), nil },
			{ bidHolder, UDim2.new(0.5, -15, 0, 48), UDim2.fromOffset(10, 188) },
			{ plusHolder, UDim2.new(0.5, -15, 0, 48), UDim2.new(0.5, 5, 0, 188) },
			{ reason, UDim2.new(1, -24, 0, 18), UDim2.fromOffset(12, 244) },
			{ title, UDim2.new(1, -194, 0, 34), nil },
		},
	}
	local compact = false
	local function applyGeometry()
		for _, g in (if compact then GEO.compact else GEO.full) do
			local obj = g[1] :: GuiObject
			obj.Size = g[2]
			if g[3] then
				obj.Position = g[3]
			end
		end
		queueRow.Visible = not compact
		;(sellBtn.Parent :: Frame).Visible = not compact
		;(sellMini.Parent :: Frame).Visible = compact
		title.Text = if compact then "🔨 AUCTION" else "🔨 SKY AUCTION"
	end

	----------------------------------------------------------------------
	-- SELL YOURS list (centre modal)
	----------------------------------------------------------------------
	local sell = UIKit.panel(gui, UDim2.fromOffset(600, 440), "🔨 SELL A BRAINROT", C.orange)
	sell.Name = "SellPanel"
	-- short (phone) screens: the centred panel covers the HUD's cash box, so the header shows the cash
	local sellHeader = sell:FindFirstChild("Header") :: Frame
	local sellTitle = sellHeader:FindFirstChild("Title") :: TextLabel
	local sellCash = pill(sellHeader, "", C.green, UDim2.fromOffset(140, 34), UDim2.new(1, -68, 0.5, 0), Vector2.new(1, 0.5))
	sellCash.Name = "Cash"
	sellCash.Visible = false
	local sellInfo = ink(label(sell, "The best bid wins! The house keeps " .. math.floor(A.HouseFee * 100 + 0.5) .. "%.", UDim2.new(1, -170, 0, 22), UDim2.fromOffset(20, 66)), C.textBrown)
	sellInfo.Name = "Info"
	sellInfo.TextXAlignment = Enum.TextXAlignment.Left
	local queuePill = pill(sell, "Queue 0/" .. A.QueueMax, C.purple, UDim2.fromOffset(130, 28), UDim2.new(1, -20, 0, 63), Vector2.new(1, 0))
	queuePill.Name = "QueuePill"
	local sellWell = UIKit.well(sell, UDim2.new(1, -32, 1, -116), UDim2.fromOffset(16, 100))
	local sellList = UIKit.scroller(sellWell, "List")
	local sl = Instance.new("UIListLayout")
	sl.Padding = UDim.new(0, 8)
	sl.SortOrder = Enum.SortOrder.LayoutOrder
	sl.Parent = sellList
	local sellEmpty = label(sellWell, "No brainrots on your ranch yet! Catch some first 🤠", UDim2.new(1, -40, 0, 30), UDim2.new(0, 20, 0.5, -15), C.orange)
	sellEmpty.Name = "Empty"
	sellEmpty.ZIndex = 3
	sellEmpty.Visible = false

	----------------------------------------------------------------------
	-- state
	----------------------------------------------------------------------
	local state: any = nil
	local lastLot: any = nil -- the last lot seen (break states carry no lot info; "sold" needs it)
	-- the last lot's result, shown in the bid box during a break: a big line (price) and a small one (who)
	local resultBig, resultSmall = "", ""
	local pinned = false
	local collapsed = false
	local tight = false -- touch screen too short even for the compact panel: it opens folded (Relayout)
	local autoFolded = false -- folded by that rule, not by the player: unfolds again on a bigger screen
	local suppressed = false
	local inHall = false
	local shown = false
	local pendingBid = -math.huge
	local lastFetch = -math.huge
	local fetchOk = false
	local lastClockSec = -1
	local lastHint = -math.huge
	local flashToken = 0
	local lastFar: boolean? = nil
	local visited = false -- been on the island this session (the TRAVEL badge stops nagging)

	local function hint(text: string, kind: string?)
		local now = os.clock()
		if now - lastHint < 1 then
			return
		end
		lastHint = now
		if hooks.Toast then
			hooks.Toast(text, kind or "info")
		end
	end

	local function setText(l: TextLabel, text: string)
		if l.Text ~= text then
			l.Text = text
		end
	end

	-- tells the HUD that the lot or the player's whereabouts changed (TRAVEL's LIVE badge)
	local function notifyHud()
		if hooks.OnAuctionChanged then
			local ok, err = pcall(hooks.OnAuctionChanged)
			if not ok then
				warn("[AuctionPanel] OnAuctionChanged failed: " .. tostring(err))
			end
		end
	end

	----------------------------------------------------------------------
	-- island parts (found by name under workspace.Map.SkyAuction, cached)
	----------------------------------------------------------------------
	local found: { [string]: Instance } = {}
	local lastSearch: { [string]: number } = {}
	local function island(): Instance?
		local m = map or workspace:FindFirstChild("Map")
		map = m
		return m and m:FindFirstChild("SkyAuction")
	end
	local function part(name: string): BasePart?
		local p = found[name]
		if p and p.Parent and p:IsDescendantOf(workspace) then
			return p :: BasePart
		end
		found[name] = nil
		local now = os.clock()
		if now - (lastSearch[name] or -math.huge) < RESEARCH_EVERY then
			return nil
		end
		lastSearch[name] = now
		local sky = island()
		local inst = sky and sky:FindFirstChild(name, true)
		if inst and inst:IsA("Model") then
			inst = inst.PrimaryPart or inst:FindFirstChildWhichIsA("BasePart", true)
		end
		if inst and inst:IsA("BasePart") then
			found[name] = inst
			return inst
		end
		return nil
	end

	local function hrp(): BasePart?
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root else nil
	end

	local function checkHall(): boolean
		local zone = part("HallZone")
		local root = hrp()
		if not zone or not root then
			return false
		end
		local p = zone.CFrame:PointToObjectSpace(root.Position)
		local half = zone.Size * 0.5
		local m = if inHall then HALL_EXIT_MARGIN else HALL_ENTER_MARGIN
		return math.abs(p.X) <= half.X + m and math.abs(p.Y) <= half.Y + m and math.abs(p.Z) <= half.Z + m
	end

	local function nearDesk(): boolean
		local root = hrp()
		if not root then
			return false
		end
		local desk = part("ConsignDesk")
		if desk and (desk.Position - root.Position).Magnitude <= DESK_RANGE then
			return true
		end
		local prompt = found.ConsignPrompt
		if not (prompt and prompt.Parent) then
			local sky = island()
			prompt = sky and sky:FindFirstChild("ConsignPrompt", true)
			found.ConsignPrompt = prompt
		end
		local holder = prompt and prompt.Parent
		return holder ~= nil and holder:IsA("BasePart") and (holder.Position - root.Position).Magnitude <= DESK_RANGE
	end

	-- not on the island at all (watching a pinned panel from the village): "walk into the hall" can't help
	local function isFar(): boolean
		local root = hrp()
		if not root then
			return false -- respawning: keep the hall wording for that moment
		end
		local zone = part("HallZone")
		return zone == nil or (zone.Position - root.Position).Magnitude > FAR_FROM_HALL
	end

	----------------------------------------------------------------------
	-- board SurfaceGui (client-made on SkyAuction.Board)
	----------------------------------------------------------------------
	local board: any = nil
	local function faceToward(p: BasePart, target: Vector3): Enum.NormalId
		-- the board is flat: pick its thinnest axis, then the side of it that looks at the audience
		local s = p.Size
		local cf = p.CFrame
		local axis, faces
		if s.Z <= s.X and s.Z <= s.Y then
			axis, faces = cf.LookVector, { Enum.NormalId.Front, Enum.NormalId.Back }
		elseif s.X <= s.Y then
			axis, faces = -cf.RightVector, { Enum.NormalId.Left, Enum.NormalId.Right }
		else
			axis, faces = cf.UpVector, { Enum.NormalId.Top, Enum.NormalId.Bottom }
		end
		local d = target - p.Position
		return if axis:Dot(d) >= 0 then faces[1] else faces[2]
	end

	local function audiencePoint(boardPart: BasePart): Vector3
		local zone = part("HallZone")
		local sky = island()
		local seats = sky and sky:FindFirstChild("BidderSeats", true)
		if seats then
			local sum, n = Vector3.zero, 0
			for _, s in seats:GetChildren() do
				if s:IsA("BasePart") then
					sum += s.Position
					n += 1
				end
			end
			if n > 0 then
				return sum / n
			end
		end
		if zone then
			return zone.Position
		end
		return boardPart.Position + boardPart.CFrame.LookVector * 10
	end

	local function buildBoard(boardPart: BasePart)
		local sgui = Instance.new("SurfaceGui")
		sgui.Name = "AuctionBoard"
		sgui.ResetOnSpawn = false
		sgui.Adornee = boardPart
		sgui.Face = faceToward(boardPart, audiencePoint(boardPart))
		sgui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		sgui.PixelsPerStud = 32
		sgui.LightInfluence = 0
		sgui.Brightness = 1.4
		sgui.MaxDistance = BOARD_DIST + 80
		local bg = Instance.new("Frame")
		bg.Name = "Back"
		bg.Size = UDim2.fromScale(1, 1)
		bg.BorderSizePixel = 0
		bg.BackgroundColor3 = WHITE
		local bgg = Instance.new("UIGradient")
		bgg.Rotation = 90
		bgg.Color = ColorSequence.new(Color3.fromRGB(46, 36, 86), Color3.fromRGB(22, 18, 44))
		bgg.Parent = bg
		local bs = Instance.new("UIStroke")
		bs.Thickness = 10
		bs.Color = GOLD
		bs.Parent = bg
		bg.Parent = sgui
		local function bl(name: string, x: number, y: number, w: number, h: number, color: Color3): TextLabel
			local l = label(bg, "", UDim2.fromScale(w, h), UDim2.fromScale(x, y), color)
			l.Name = name
			local st = l:FindFirstChildOfClass("UIStroke")
			if st then
				st.Thickness = 4
			end
			return l
		end
		local b = {
			Gui = sgui,
			Part = boardPart,
			Title = bl("Title", 0.04, 0.05, 0.92, 0.17, GOLD),
			Name = bl("LotName", 0.04, 0.25, 0.64, 0.24, WHITE),
			Bid = bl("Bid", 0.04, 0.52, 0.64, 0.22, MONEY),
			Top = bl("Top", 0.04, 0.76, 0.64, 0.16, Color3.fromRGB(255, 236, 190)),
			Clock = bl("Clock", 0.7, 0.3, 0.26, 0.46, WHITE),
			ClockSub = bl("ClockSub", 0.7, 0.76, 0.26, 0.14, Color3.fromRGB(200, 200, 230)),
		}
		b.Title.Text = "🔨 SKY AUCTION"
		sgui.Parent = gui.Parent or player:FindFirstChildOfClass("PlayerGui")
		board = b
	end

	local function boardNear(): boolean
		if not board or not board.Part.Parent then
			return false
		end
		local cam = workspace.CurrentCamera
		return cam ~= nil and (cam.CFrame.Position - board.Part.Position).Magnitude < BOARD_DIST
	end

	local function updateBoard(full: boolean)
		local b = board
		if not b then
			return
		end
		local s = state
		if not s or s.Phase == "idle" then
			setText(b.Name, "Closed for now")
			b.Name.TextColor3 = WHITE
			setText(b.Bid, "")
			setText(b.Top, "")
			setText(b.Clock, "--")
			setText(b.ClockSub, "")
			return
		end
		local left = remaining(s)
		if s.Phase == "lot" then
			if full then
				setText(b.Name, displayName(s.Def, s.Mut, s.Stage))
				b.Name.TextColor3 = rarityColor(s.Rarity)
				setText(b.Bid, (if s.HasBids then "BID " else "OPENING ") .. Util.Money(s.Bid))
				setText(b.Top, if s.TopName ~= "" then "👑 " .. s.TopName elseif s.HasBids then "Top bidder left" else "No bids yet!")
				setText(b.ClockSub, "LEFT")
			end
			setText(b.Clock, UIKit.clock(left))
			b.Clock.TextColor3 = if left <= A.SnipeSeconds then Color3.fromRGB(255, 110, 110) else WHITE
		else
			if full then
				setText(b.Name, "NEXT LOT IN")
				b.Name.TextColor3 = WHITE
				setText(b.Bid, if string.sub(resultBig, 1, 1) == "$" then "SOLD " .. resultBig else resultBig)
				local q = s.Queue[1]
				setText(b.Top, if q then "Up next: " .. displayName(q.Def, q.Mut, q.Stage) else "Up next: a house surprise!")
				setText(b.ClockSub, "BREAK")
			end
			setText(b.Clock, UIKit.clock(left))
			b.Clock.TextColor3 = WHITE
		end
	end

	----------------------------------------------------------------------
	-- panel rendering
	----------------------------------------------------------------------
	local function myLotQueued(): boolean
		local s = state
		if not s then
			return false
		end
		if s.Phase == "lot" and s.SellerUserId == player.UserId and s.SellerUserId ~= 0 then
			return true
		end
		for _, q in s.Queue do
			if q.SellerUserId == player.UserId and q.SellerUserId ~= 0 then
				return true
			end
		end
		return false
	end

	local function renderButtons()
		local s = state
		local block, kind = bidBlock(s, inHall, isFar())
		local pend = os.clock() - pendingBid < BID_PENDING
		if not s or s.Phase ~= "lot" then
			bidBtn.Parent.Visible = false
			plusBtn.Parent.Visible = false
			setText(reason, if s and s.Phase == "break" then "☕ Next lot coming up!" else "")
			reason.TextColor3 = C.textBrown
			return
		end
		bidBtn.Parent.Visible = true
		plusBtn.Parent.Visible = true
		local plus = plusAmount(s)
		setText(bidBtn, if pend then "..." else "BID " .. Util.Money(s.MinNext))
		setText(plusBtn, if pend then "..." else "+25% " .. Util.Money(plus))
		local top = s.TopUserId ~= 0 and s.TopUserId == player.UserId
		if pend then
			paint(bidBtn, C.grey)
			paint(plusBtn, C.grey)
			setText(reason, "")
		elseif kind == "fly" then
			-- watching from the village: the button becomes the way there
			setText(bidBtn, "🎈 FLY THERE")
			paint(bidBtn, C.blue)
			paint(plusBtn, C.grey)
			setText(reason, block :: string)
			reason.TextColor3 = C.blue
		elseif block then
			paint(bidBtn, if top then Color3.fromRGB(240, 176, 40) else C.grey)
			paint(plusBtn, C.grey)
			setText(reason, block)
			reason.TextColor3 = if top then Color3.fromRGB(200, 130, 20) else C.red
		else
			paint(bidBtn, C.green)
			local plusOk = cash() >= plus
			paint(plusBtn, if plusOk then C.orange else C.grey)
			setText(reason, if plusOk then "" else "+25% needs " .. Util.Money(plus))
			reason.TextColor3 = C.red
		end
	end

	local function renderQueue()
		local s = state
		local q = s and s.Queue or {}
		for i, chip in chipList do
			local e = q[i]
			if e then
				chip.Visible = true
				-- chips are small on phones: keep the name short (the board and the lot card show it in full)
				local name = if e.Def then e.Def.Name else "?"
				local limit = if e.Stage == 2 then 8 else 10
				local len = utf8.len(name)
				if len and len > limit then
					local cut = string.sub(name, 1, (utf8.offset(name, limit + 1) or (limit + 1)) - 1)
					name = string.gsub(cut, "%s+$", "") .. "…"
				end
				setText(chip, if e.Stage == 2 then "⭐" .. name else name)
				paint(chip, rarityColor(e.Def and e.Def.Rarity):Lerp(INK, 0.15))
			else
				chip.Visible = false
			end
		end
		queueEmpty.Visible = #q == 0
	end

	local function renderClock()
		local s = state
		if not s or s.Phase == "idle" then
			setText(clockText, "--")
			return
		end
		local left = remaining(s)
		setText(clockText, UIKit.clock(left))
		local sec = math.ceil(left - 1e-6)
		local hurry = s.Phase == "lot" and left <= A.SnipeSeconds
		if sec ~= lastClockSec then
			lastClockSec = sec
			paint(clockBox, if hurry then CLOCK_RED elseif s.Phase == "lot" then CLOCK_BLUE else C.teal)
			if hurry and sec > 0 and sec <= 5 and shown then
				clockScale.Scale = 1.18
				UIKit.tween(clockScale, TweenInfo.new(0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1 })
				UIKit.play(UIKit.SND_CLICK, 0.3, 1.5)
			end
		end
		if collapsed then
			if s.Phase == "lot" then
				-- one short line (phones): the creature's own name, ⭐ for a Mega (the mutation is on the board)
				local nm = if s.Def then s.Def.Name else "Mystery Brainrot"
				setText(mini, (if s.Stage == 2 then "⭐" else "") .. nm .. " · " .. Util.Money(s.Bid) .. " · " .. UIKit.clock(left))
			else
				setText(mini, "☕ Next lot in " .. UIKit.clock(left))
			end
		end
	end

	local function render()
		local s = state
		if not s or s.Phase == "idle" then
			stripe.BackgroundColor3 = C.grey
			setText(lotName, if s then "Auction closed" else "Loading...")
			lotName.TextColor3 = WHITE
			setText(lotInfo, if s then "The auctioneer is on a break. Check back soon!" else "")
			setText(lotIncome, "")
			setText(lotSeller, "")
			megaBadge.Visible = false
			setText(bidTitle, "")
			setText(bidAmount, "")
			setText(topLine, "")
		elseif s.Phase == "lot" then
			local rc = rarityColor(s.Rarity)
			stripe.BackgroundColor3 = rc
			-- just the creature: the mutation is on the info line and Mega has its badge (phones need the room)
			setText(lotName, if s.Def then s.Def.Name else "Mystery Brainrot")
			lotName.TextColor3 = rc
			local mut = Config.MutationByName[s.Mut]
			setText(lotInfo, s.Rarity .. (if mut then " · " .. s.Mut .. " x" .. tostring(mut.Mult) else ""))
			setText(lotIncome, "💰 " .. Util.Money(s.Income) .. "/s")
			if s.SellerUserId ~= 0 and s.SellerUserId == player.UserId then
				setText(lotSeller, "👤 Your lot! Watch it sell")
			elseif s.SellerUserId ~= 0 then
				setText(lotSeller, "👤 Sold by " .. s.Seller)
			else
				setText(lotSeller, "🏛️ From the house")
			end
			megaBadge.Visible = s.Stage == 2
			setText(bidTitle, if s.HasBids then "CURRENT BID" else "OPENING BID")
			setText(bidAmount, Util.Money(s.Bid))
			if s.TopUserId ~= 0 and s.TopUserId == player.UserId then
				setText(topLine, "👑 YOU are on top!")
				topLine.TextColor3 = Color3.fromRGB(210, 140, 20)
			elseif s.TopName ~= "" then
				setText(topLine, "👑 " .. s.TopName)
				topLine.TextColor3 = C.textDark
			elseif s.HasBids then
				-- guard only: when the top bidder leaves or rebirths, the server (Auction.undoBids) gives the top back
				-- to the latest bid still standing or reopens the lot (HasBids false), so it never sends a bid with no name
				setText(topLine, "Top bidder left!")
				topLine.TextColor3 = C.textDark
			else
				-- no "be the first!" for a player this lot refuses (their bid was the one cancelled)
				setText(topLine, if isBarred(s) then "No bids yet" else "No bids yet - be the first!")
				topLine.TextColor3 = C.textDark
			end
		else -- break
			stripe.BackgroundColor3 = C.teal
			setText(lotName, "☕ Break time")
			lotName.TextColor3 = WHITE
			setText(lotInfo, "The next lot is coming up!")
			local q = s.Queue[1]
			setText(lotIncome, if q then "Next: " .. displayName(q.Def, q.Mut, q.Stage) else "Next: a house surprise!")
			setText(lotSeller, if q then "👤 Sold by " .. q.Seller else "")
			megaBadge.Visible = false
			setText(bidTitle, "LAST LOT")
			setText(bidAmount, if resultBig ~= "" then resultBig else "-")
			setText(topLine, resultSmall)
			topLine.TextColor3 = C.textDark
		end
		renderButtons()
		renderQueue()
		renderClock()
		local qn = if s then #s.Queue else 0
		setText(queuePill, "Queue " .. qn .. "/" .. A.QueueMax)
	end

	local function flashPanel(text: string, color: Color3)
		flashToken += 1
		local my = flashToken
		flash.BackgroundColor3 = color
		flash.BackgroundTransparency = 0.35
		UIKit.tween(flash, TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 })
		flashText.Text = text
		flashText.TextColor3 = WHITE
		flashText.Visible = true
		flashText.Rotation = -8
		flashScale.Scale = 0.4
		UIKit.tween(flashScale, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
		UIKit.tween(flashText, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Rotation = 3 })
		task.delay(1.1, function()
			if my == flashToken then
				flashText.Visible = false
			end
		end)
	end

	local function bump(scale: UIScale, amount: number)
		scale.Scale = amount
		UIKit.tween(scale, TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
	end

	----------------------------------------------------------------------
	-- visibility
	----------------------------------------------------------------------
	-- No wild brainrots in the hall, and the expanded panel covers the LASSO button's corner: hide it then.
	local lastActionVisible = true
	local function syncAction()
		local want = not (inHall or (shown and not collapsed))
		if want ~= lastActionVisible then
			lastActionVisible = want
			if hooks.SetActionVisible then
				hooks.SetActionVisible(want)
			end
		end
	end

	local function applyLayout()
		body.Visible = not collapsed
		mini.Visible = collapsed
		side.Size = if collapsed then COLLAPSED elseif compact then EXPANDED_COMPACT else EXPANDED
		foldBtn.Text = if collapsed then "▴" else "▾"
		paint(pinBtn, if pinned then Color3.fromRGB(240, 176, 40) else C.grey)
		syncAction()
	end

	local fetchState: () -> ()
	local function updateShown()
		local want = (inHall or pinned) and not suppressed
		if want == shown then
			return
		end
		shown = want
		if want and tight and not collapsed then
			collapsed = true -- opens folded where even the compact panel would sit on the jump button
			autoFolded = true
			applyLayout()
		end
		side.Visible = want
		syncAction()
		if want then
			UIKit.popIn(side)
			lastClockSec = -1
			render()
			if not state or not fetchOk then
				task.spawn(fetchState)
			end
		end
	end

	local function setHall(now: boolean)
		if now == inHall then
			return
		end
		inHall = now
		updateShown()
		syncAction()
		if shown then
			renderButtons()
		end
	end

	----------------------------------------------------------------------
	-- state updates
	----------------------------------------------------------------------
	local function onEvent(ev: any, prev: any?, s: any)
		local me = player.UserId
		local lot = lastLot
		local lotName_ = if lot then displayName(lot.Def, lot.Mut, lot.Stage) else "the lot"
		if ev.Kind == "sold" then
			local mine = lot ~= nil and lot.SellerUserId ~= 0 and lot.SellerUserId == me
			resultBig = Util.Money(ev.Price)
			if ev.WinnerUserId ~= 0 and ev.WinnerUserId == me then
				resultSmall = "🎉 YOU won " .. lotName_ .. "!"
				if hooks.Announce then
					hooks.Announce("YOU WON!", GOLD)
				end
				UIKit.play(UIKit.SND_VICTORY, 0.6, 1)
			elseif mine then
				resultSmall = "💰 Your " .. lotName_ .. " sold!"
				if hooks.Announce then
					hooks.Announce("SOLD!", MONEY)
				end
				UIKit.play(UIKit.SND_VICTORY, 0.5, 1.1)
			else
				resultSmall = "🔨 Sold to " .. (if ev.Name ~= "" then ev.Name else "a bidder")
				if shown and hooks.Announce then
					hooks.Announce("SOLD!", if lot then rarityColor(lot.Rarity) else GOLD)
				end
			end
		elseif ev.Kind == "unsold" then
			resultBig, resultSmall = "No bids", lotName_ .. " goes back"
		elseif ev.Kind == "cancel" then
			resultBig, resultSmall = "Cancelled", "The seller's lot was taken off"
			if shown then
				hint("The seller's lot was cancelled.", "info")
			end
		elseif ev.Kind == "new" then
			if shown then
				bump(lotScale, 0.9)
				UIKit.play(UIKit.SND_PING, 0.45, 1.2)
			end
		elseif ev.Kind == "bid" then
			if shown then
				bump(bidScale, 1.25)
				UIKit.play(UIKit.SND_BUTTON, 0.35, 1.3)
			end
		end
	end

	local function onState(raw: any)
		local s = normalize(raw)
		if not s then
			return
		end
		local prev = state
		state = s
		local me = player.UserId
		if s.Phase == "lot" then
			if not lastLot or lastLot.LotId ~= s.LotId then
				resultBig, resultSmall = "", ""
			end
		end
		if s.Event then
			onEvent(s.Event, prev, s)
		end
		-- outbid / on top (works with or without an Event)
		if prev and prev.Phase == "lot" and s.Phase == "lot" and prev.LotId == s.LotId and shown then
			if prev.TopUserId == me and me ~= 0 and s.TopUserId ~= me then
				if isBarred(s) then
					-- the server took the top bid off (couldn't pay at the end, or a rebirth): nobody outbid them
					flashPanel("BID CANCELLED", CLOCK_RED)
				else
					flashPanel("OUTBID!", CLOCK_RED)
					UIKit.play(UIKit.SND_SWOOSH, 0.6, 0.7)
				end
			elseif prev.TopUserId ~= me and s.TopUserId == me then
				flashPanel("YOU'RE ON TOP! 👑", Color3.fromRGB(240, 176, 40))
			end
		end
		if s.Phase == "lot" then
			lastLot = s
		end
		pendingBid = -math.huge
		lastClockSec = -1
		if shown then
			render()
		end
		updateBoard(true)
		notifyHud()
	end

	fetchState = function()
		local now = os.clock()
		if now - lastFetch < 1 then
			return
		end
		lastFetch = now
		local ok, res = UIKit.invoke("GetAuction", FETCH_TIMEOUT)
		if ok and type(res) == "table" then
			fetchOk = true
			if type(res) == "table" then
				res.Event = nil -- an old event replayed would re-announce it
			end
			onState(res)
		else
			warn("[AuctionPanel] GetAuction failed: " .. tostring(res))
			if shown then
				render()
			end
		end
	end

	----------------------------------------------------------------------
	-- actions
	----------------------------------------------------------------------
	local function flyThere()
		if hooks.FlyTo then
			hooks.FlyTo("SkyAuction") -- TRAVEL's own checks (carrying, cooldown) apply
		elseif hooks.OpenTravel then
			hooks.OpenTravel()
		else
			hint("Fly to the Sky Auction to bid! 🎈", "info")
		end
	end

	local function bid(plus: boolean)
		local s = state
		if os.clock() - pendingBid < BID_PENDING then
			return
		end
		local block, kind = bidBlock(s, inHall, isFar())
		if kind == "fly" and not plus then
			flyThere()
			return
		end
		if block then
			hint(block, if kind == "fly" then "info" else "error")
			return
		end
		local amount = if plus then plusAmount(s) else s.MinNext
		if cash() < amount then
			hint("Not enough cash for a " .. Util.Money(amount) .. " bid!", "error")
			return
		end
		pendingBid = os.clock()
		renderButtons()
		task.spawn(UIKit.fire, "AuctionBid", s.LotId, amount)
		task.delay(BID_PENDING + 0.05, function()
			if shown then
				renderButtons()
			end
		end)
	end
	bidBtn.MouseButton1Click:Connect(function()
		bid(false)
	end)
	plusBtn.MouseButton1Click:Connect(function()
		bid(true)
	end)

	pinBtn.MouseButton1Click:Connect(function()
		pinned = not pinned
		applyLayout()
		updateShown()
		if pinned then
			hint("📌 Pinned: the auction stays on screen.", "info")
		end
	end)
	foldBtn.MouseButton1Click:Connect(function()
		collapsed = not collapsed
		autoFolded = false
		applyLayout()
		lastClockSec = -1
		render()
	end)

	----------------------------------------------------------------------
	-- SELL YOURS
	----------------------------------------------------------------------
	local rows: { Instance } = {}

	local function myEntries(): { any }
		local out = {}
		local idx = player:GetAttribute("PlotIndex")
		local m = map or workspace:FindFirstChild("Map")
		local plots = m and m:FindFirstChild("Plots")
		local plot = plots and idx ~= nil and plots:FindFirstChild("Plot" .. tostring(idx))
		local folder = plot and plot:FindFirstChild("Brainrots")
		if not folder then
			return out
		end
		for _, model in folder:GetChildren() do
			if model:IsA("Model") then
				local id = model:GetAttribute("CreatureId")
				local def = if type(id) == "string" then Config.CreatureById[id] else nil
				local slot = tonumber(model:GetAttribute("Slot"))
				local owner = tonumber(model:GetAttribute("OwnerId"))
				if def and slot and (owner == nil or owner == player.UserId) then
					local mut = model:GetAttribute("Mutation")
					mut = if type(mut) == "string" and Config.MutationByName[mut] then mut else "Normal"
					local stage = if tonumber(model:GetAttribute("Stage")) == 2 then 2 else 1
					local base = baseIncome(def, mut, stage)
					table.insert(out, {
						Def = def,
						Mut = mut,
						Stage = stage,
						Slot = slot,
						Listed = model:GetAttribute("Listed") == true,
						Quick = math.floor((def.Income or 0) * Config.MutationMult(mut) * Config.SellMultiplier * (if stage == 2 then Config.Evolution.MegaSellMult or 1 else 1)),
						-- what the seller receives: the lot's value range x the NPC stop points, minus the house fee
						-- (lowest: the cheapest value x the lowest NPC stop, with a little slack; highest: the top value)
						EstLo = math.floor(base * A.PlayerValue[1] * A.NpcMax[1] * (1 - A.HouseFee) * 0.95),
						EstHi = math.floor(base * A.PlayerValue[2] * (1 - A.HouseFee)),
					})
				end
			end
		end
		table.sort(out, function(a, b)
			if a.EstHi ~= b.EstHi then
				return a.EstHi > b.EstHi
			end
			return a.Slot < b.Slot
		end)
		return out
	end

	-- why this entry can't be consigned now: short button text + toast text (nil = it can)
	local function consignBlock(e: any): (string?, string?)
		if e.Listed then
			return "LISTED ✓", "It's already up for auction!"
		end
		if myLotQueued() then
			return "1 AT A TIME", "You already have a brainrot in the auction! Wait until it's sold."
		end
		if state and #state.Queue >= A.QueueMax then
			return "QUEUE FULL", "The auction queue is full! Try again in a minute."
		end
		if not inHall and not nearDesk() then
			return "GO TO BOOTH", "Walk to the 🔨 SELL YOURS booth on the Sky Auction island first!"
		end
		return nil, nil
	end

	local function buildRows()
		for _, r in rows do
			r:Destroy()
		end
		table.clear(rows)
		local list = myEntries()
		sellEmpty.Visible = #list == 0
		local qn = if state then #state.Queue else 0
		setText(queuePill, "Queue " .. qn .. "/" .. A.QueueMax)
		for i, e in list do
			local row = card(sellList, UDim2.new(1, 0, 0, 66))
			row.Name = "Slot" .. e.Slot
			row.LayoutOrder = i
			local st = Instance.new("Frame")
			st.Name = "Stripe"
			st.Size = UDim2.new(0, 8, 1, -14)
			st.Position = UDim2.fromOffset(7, 7)
			st.BorderSizePixel = 0
			st.BackgroundColor3 = rarityColor(e.Def.Rarity)
			corner(st, 4)
			st.Parent = row
			local nm = thin(label(row, displayName(e.Def, e.Mut, e.Stage), UDim2.new(0.7, -24, 0, 26), UDim2.fromOffset(22, 6), rarityColor(e.Def.Rarity)), 2)
			nm.Name = "EntryName"
			nm.TextXAlignment = Enum.TextXAlignment.Left
			local sub = ink(label(row, "Sell now " .. Util.Money(e.Quick) .. " · Auction pays ~" .. Util.Money(e.EstLo) .. "-" .. Util.Money(e.EstHi), UDim2.new(0.7, -24, 0, 20), UDim2.fromOffset(22, 36)))
			sub.Name = "Prices"
			sub.TextXAlignment = Enum.TextXAlignment.Left
			local short, why = consignBlock(e)
			local b = button(row, short or "🔨 AUCTION", if short then C.grey else C.orange, UDim2.new(0.28, -12, 0, 46), UDim2.new(0.72, 0, 0, 7), 12)
			;(b.Parent :: Frame).Name = "ConsignHolder"
			b.MouseButton1Click:Connect(function()
				local s2, why2 = consignBlock(e)
				if s2 then
					hint(why2 or why or "Can't sell that right now.", "error")
					return
				end
				sell.Visible = false
				task.spawn(UIKit.fire, "AuctionConsign", e.Slot)
			end)
			table.insert(rows, row)
		end
	end

	local function openSell()
		if hooks.ShowModal then
			hooks.ShowModal(sell)
		else
			sell.Visible = true
			UIKit.popIn(sell)
		end
	end
	sell:GetPropertyChangedSignal("Visible"):Connect(function()
		if sell.Visible then
			buildRows()
		else
			for _, r in rows do
				r:Destroy()
			end
			table.clear(rows)
		end
	end)
	sellBtn.MouseButton1Click:Connect(openSell)
	sellMini.MouseButton1Click:Connect(openSell)

	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player?)
		if (who == nil or who == player) and prompt.Name == "ConsignPrompt" then
			openSell()
		end
	end)

	----------------------------------------------------------------------
	-- loop: hall check, countdowns, board
	----------------------------------------------------------------------
	task.spawn(function()
		local errors = 0
		local hallAcc = 0
		while true do
			local step = if shown or boardNear() then TICK else IDLE_TICK
			task.wait(step)
			local ok, err = pcall(function()
				hallAcc += step
				if hallAcc >= IDLE_TICK - 1e-6 then
					hallAcc = 0
					setHall(checkHall())
					local far = isFar()
					if not far and hrp() then
						visited = true
					end
					if far ~= lastFar then
						lastFar = far
						if shown then
							renderButtons() -- arrived by balloon: FLY THERE becomes BID
						end
						notifyHud()
					end
					if not board then
						local bp = part("Board")
						if bp then
							buildBoard(bp)
							updateBoard(true)
						end
					end
					-- first state for whoever can see the auction (later ones arrive with AuctionState)
					if (shown or boardNear()) and not fetchOk and os.clock() - lastFetch > FETCH_RETRY then
						task.spawn(fetchState)
					end
				end
				if shown then
					renderClock()
				end
				if boardNear() then
					updateBoard(false)
				end
			end)
			if not ok then
				errors += 1
				if errors <= 3 then
					warn("[AuctionPanel] loop error: " .. tostring(err))
				end
			end
		end
	end)

	task.spawn(function()
		local r = UIKit.getRemote("AuctionState", "RemoteEvent", 30)
		if r then
			(r :: RemoteEvent).OnClientEvent:Connect(function(raw)
				local ok, err = pcall(onState, raw)
				if not ok then
					warn("[AuctionPanel] state error: " .. tostring(err))
				end
			end)
		end
	end)

	local function updateSellCash()
		if sellCash.Visible then
			setText(sellCash, "💰 " .. Util.Money(cash()))
		end
	end
	player:GetAttributeChangedSignal("Cash"):Connect(updateSellCash)

	-- true when the expanded panel (panelH units tall) would reach Roblox's touch jump button
	local function reachesJump(vw: number, vh: number, scale: number, insetY: number, panelH: number): boolean
		local j = UIKit.jumpRect(vw, vh, insetY)
		local left = vw - (PANEL_RIGHT + PANEL_W) * scale
		local right = vw - PANEL_RIGHT * scale
		local top = insetY + PANEL_TOP * scale
		local bottom = insetY + (PANEL_TOP + panelH) * scale
		return left < j.x + j.w and right > j.x and top < j.y + j.h and bottom > j.y - 4
	end
	-- touch screens where the full panel would reach Roblox's jump button get the compact layout
	local function wantCompact(vw: number, vh: number, scale: number, insetY: number): boolean
		return UserInputService.TouchEnabled and reachesJump(vw, vh, scale, insetY, FULL_H)
	end

	-- everything the bid buttons' reasons depend on
	for _, attr in { "Cash", "RanchCount", "Slots", "PlotIndex" } do
		player:GetAttributeChangedSignal(attr):Connect(function()
			if shown then
				renderButtons()
			end
		end)
	end

	applyGeometry()
	applyLayout()
	render()

	return {
		Panel = side,
		SellPanel = sell,
		OpenSell = openSell,
		OnState = onState,
		SetSuppressed = function(on: boolean)
			suppressed = on
			updateShown()
		end,
		Pin = function(on: boolean)
			pinned = on
			applyLayout()
			updateShown()
		end,
		IsInHall = function(): boolean
			return inHall
		end,
		GetState = function(): any
			return state
		end,
		GetBoard = function(): any
			return board
		end,
		-- Hud calls this on every viewport change: compact layout on touch screens where the full panel would
		-- reach the jump button, and the header cash pill on the SELL list on short screens
		Relayout = function(vw: number, vh: number, scale: number, insetY: number)
			local want = wantCompact(vw, vh, scale, insetY)
			if want ~= compact then
				compact = want
				applyGeometry()
				applyLayout()
				lastClockSec = -1
				render()
			end
			-- 4-inch phones (under ~350 px tall): even the compact panel reaches the jump button, so it opens folded
			local nowTight = want and reachesJump(vw, vh, scale, insetY, COMPACT_H)
			if nowTight ~= tight then
				tight = nowTight
				-- fold an open panel now; unfold one this rule folded once the screen is big enough again
				local flip = if tight then shown and not collapsed else autoFolded and collapsed
				if flip then
					collapsed = tight
					autoFolded = tight
					applyLayout()
					lastClockSec = -1
					render()
				end
			end
			local short = vh < 560
			if sellCash.Visible ~= short then
				sellCash.Visible = short
				sellTitle.Size = if short then UDim2.new(1, -230, 0, 40) else UDim2.new(1, -90, 0, 40)
				updateSellCash()
			end
		end,
		IsCompact = function(): boolean
			return compact
		end,
		-- TRAVEL's LIVE badge: not on the island, so bidding needs a balloon trip. False while this lot refuses the
		-- local player's bids (state.Barred), so the badge never invites them over to bid on it
		IsFar = function(): boolean
			return isFar() and not isBarred(state)
		end,
		-- this lot refuses the local player's bids (their top bid on it was cancelled); a new lot clears it
		IsBarred = function(): boolean
			return isBarred(state)
		end,
		HasVisited = function(): boolean
			return visited
		end,
		-- one line for the TRAVEL menu ("LIVE: Legendary Disco Dino"); none for a lot that refuses the local
		-- player's bids (the menu then shows its general line)
		Summary = function(): string?
			local s = state
			if s and s.Phase == "lot" and not isBarred(s) then
				return "🔴 LIVE: " .. displayName(s.Def, s.Mut, s.Stage)
			end
			return nil
		end,
	}
end

return AuctionPanel
