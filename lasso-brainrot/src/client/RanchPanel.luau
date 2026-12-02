-- RANCH panel (docs/SPEC_v4.md section 6): Upgrades / Paint / Decor tabs.
-- Data comes from the GetRanch RemoteFunction (pcall + timeout) and is refetched whenever the server bumps the
-- player attribute RanchRev (every upgrade / paint / decor change). Buttons fire RanchUpgrade, RanchPaint,
-- RanchBuyDecor and RanchPlaceDecor; the server checks everything again and toasts the reason on a refusal.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)
local UIKit = require(script.Parent:WaitForChild("UIKit", 10) :: ModuleScript)

local player = Players.LocalPlayer

local RanchPanel = {}

local WHITE, INK, GOLD = UIKit.WHITE, UIKit.INK, UIKit.GOLD
local C = UIKit.C
local corner, stroke, gradient, label, button, paint = UIKit.corner, UIKit.stroke, UIKit.gradient, UIKit.label, UIKit.button, UIKit.paint
local thin, ink, card, pill, dot = UIKit.thin, UIKit.ink, UIKit.card, UIKit.pill, UIKit.dot
local num, pct = UIKit.num, UIKit.pct

local FETCH_TIMEOUT = 10 -- seconds to wait for GetRanch
local PENDING_TIMEOUT = 3 -- a tapped button shows "..." until the refetch, at most this long
local CONFIRM_COST = 1000000 -- purchases this big need a second tap ("SURE?")
local CONFIRM_TIME = 3
local BUY_MEMORY = 15 -- seconds a purchase is remembered for the RanchUpgraded fireworks text
local MAX_SLOTS = Config.DecorSlotsMax
local TRACKS = Config.RanchTrackOrder

local CLASSIC_MAIN = Color3.fromRGB(220, 52, 59) -- each farm has its own; this stands in on the swatch
local CREAM = Color3.fromRGB(255, 246, 230)
local TITLE_ORANGE = Color3.fromRGB(255, 150, 40)
local NEXT_GREEN = Color3.fromRGB(46, 160, 70)
local COMFORT_PINK = Color3.fromRGB(236, 80, 150)
local LOCKED = Color3.fromRGB(150, 140, 160)
local BUY_RED = Color3.fromRGB(214, 70, 70)

local TAB_COLORS = { Upgrades = C.green, Paint = C.pink, Decor = C.orange }
local TAB_TEXT = { Upgrades = "⬆️ UPGRADES", Paint = "🎨 PAINT", Decor = "🌷 DECOR" }

local RAINBOW = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 70, 70)),
	ColorSequenceKeypoint.new(0.2, Color3.fromRGB(255, 190, 40)),
	ColorSequenceKeypoint.new(0.4, Color3.fromRGB(90, 230, 80)),
	ColorSequenceKeypoint.new(0.6, Color3.fromRGB(50, 170, 255)),
	ColorSequenceKeypoint.new(0.8, Color3.fromRGB(170, 90, 255)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 70, 170)),
})

----------------------------------------------------------------------
-- Data
----------------------------------------------------------------------
local function levelsOf(track: string): { any }
	return Config.RanchTracks[track].Levels
end

-- GetRanch result -> a complete, validated table (anything missing or malformed falls back to what Config
-- says for those levels), or nil when there is nothing usable at all.
local function normalize(raw: any): any?
	if type(raw) ~= "table" then
		return nil
	end
	local out: any = {}
	local levels = {}
	local rl = if type(raw.Levels) == "table" then raw.Levels else {}
	for _, t in TRACKS do
		levels[t] = math.clamp(math.floor(num(rl[t], 1)), 1, #levelsOf(t))
	end
	out.Levels = levels
	local paintId = raw.Paint
	out.Paint = if type(paintId) == "string" and Config.PaintById[paintId] then paintId else "Classic"
	out.PaintOwned = { Classic = true }
	if type(raw.PaintOwned) == "table" then
		for id, v in raw.PaintOwned do
			if v == true and type(id) == "string" and Config.PaintById[id] then
				out.PaintOwned[id] = true
			end
		end
	end
	out.PaintOwned[out.Paint] = true -- whatever is on the ranch is owned
	out.DecorOwned = {}
	if type(raw.DecorOwned) == "table" then
		for id, v in raw.DecorOwned do
			if v == true and type(id) == "string" and Config.DecorById[id] then
				out.DecorOwned[id] = true
			end
		end
	end
	-- Decor: a dense array (false = empty) or a {["1"] = id} map; one of each item (first spot wins)
	local decor = table.create(MAX_SLOTS, false)
	if type(raw.Decor) == "table" then
		for k, v in raw.Decor do
			local slot = tonumber(k)
			if slot and slot % 1 == 0 and slot >= 1 and slot <= MAX_SLOTS and type(v) == "string" and Config.DecorById[v] then
				decor[slot] = v
			end
		end
	end
	local seen = {}
	for i = 1, MAX_SLOTS do
		local id = decor[i]
		if id then
			if seen[id] then
				decor[i] = false
			else
				seen[id] = true
				out.DecorOwned[id] = true
			end
		end
	end
	out.Decor = decor
	local garden = levelsOf("Garden")[levels.Garden]
	out.Slots = math.clamp(math.floor(num(raw.Slots, garden.DecorSlots or 0)), 0, MAX_SLOTS)
	local comfort = 0
	for i = 1, out.Slots do
		local id = decor[i]
		if id then
			comfort += Config.DecorById[id].Comfort or 0
		end
	end
	out.Comfort = math.max(0, num(raw.Comfort, comfort))
	local fence = levelsOf("Fence")[levels.Fence]
	out.IncomeBonus = math.max(0, num(raw.IncomeBonus, (fence.Bonus or 0) + Config.ComfortBonus(out.Comfort)))
	local barn = levelsOf("Barn")[levels.Barn]
	out.OfflineRate = math.max(0, num(raw.OfflineRate, barn.OfflineRate or Config.OfflineRate))
	out.OfflineHours = math.max(0, num(raw.OfflineHours, barn.OfflineHours or Config.OfflineCapSeconds / 3600))
	local pads = levelsOf("Pads")[levels.Pads]
	out.GrowMult = math.max(0, num(raw.GrowMult, pads.GrowMult or 1))
	out.RanchLevel = math.max(1, math.floor(num(raw.RanchLevel, Config.RanchLevel(levels))))
	return out
end
RanchPanel.Normalize = normalize

-- what a track level gives, in a few words
local function effectText(track: string, lv: any): string
	if track == "Fence" then
		return "+" .. pct(lv.Bonus or 0) .. " ranch income"
	elseif track == "Barn" then
		return pct(lv.OfflineRate or 0) .. " offline · " .. tostring(lv.OfflineHours or 0) .. "h"
	elseif track == "Pads" then
		local g = lv.GrowMult or 1
		return if g < 1 then pct(1 - g) .. " faster growth" else "normal growth"
	elseif track == "Garden" then
		return tostring(lv.DecorSlots or 0) .. " decor spots"
	end
	return ""
end
RanchPanel.EffectText = effectText

-- what buying the next level adds, in a few words ("+5% more income"; the summary line shows the totals)
local function gainText(track: string, cur: any, nxt: any): string
	if track == "Fence" then
		return "+" .. pct((nxt.Bonus or 0) - (cur.Bonus or 0)) .. " more income"
	elseif track == "Barn" then
		local dr = (nxt.OfflineRate or 0) - (cur.OfflineRate or 0)
		local dh = (nxt.OfflineHours or 0) - (cur.OfflineHours or 0)
		local parts = {}
		if dr > 1e-9 then
			table.insert(parts, "+" .. pct(dr) .. " offline")
		end
		if dh > 1e-9 then
			table.insert(parts, "+" .. tostring(math.floor(dh * 10 + 0.5) / 10) .. "h" .. (if dr > 1e-9 then "" else " offline"))
		end
		return if #parts > 0 then table.concat(parts, " · ") else effectText(track, nxt)
	elseif track == "Pads" then
		local d = (cur.GrowMult or 1) - (nxt.GrowMult or 1)
		return if d > 1e-9 then "+" .. pct(d) .. " faster growth" else effectText(track, nxt)
	elseif track == "Garden" then
		local d = (nxt.DecorSlots or 0) - (cur.DecorSlots or 0)
		return if d > 0 then "+" .. tostring(d) .. " decor spot" .. (if d == 1 then "" else "s") else effectText(track, nxt)
	end
	return effectText(track, nxt)
end
RanchPanel.GainText = gainText

-- first Garden level that unlocks this decor spot
local function gardenLevelFor(slot: number): number
	for i, lv in levelsOf("Garden") do
		if (lv.DecorSlots or 0) >= slot then
			return i
		end
	end
	return #levelsOf("Garden")
end

local function cash(): number
	return num(player:GetAttribute("Cash"), 0)
end

----------------------------------------------------------------------
-- Build
----------------------------------------------------------------------
-- hooks: Toast(text, kind), MenuButton (TextButton, gets an "!" dot when an upgrade is affordable)
function RanchPanel.Build(gui: ScreenGui, hooks: any): any
	local f = UIKit.panel(gui, UDim2.fromOffset(680, 480), "🏠 MY RANCH", C.green)
	f.Name = "RanchPanel"
	local header = f:FindFirstChild("Header") :: Frame
	local title = header:FindFirstChild("Title") :: TextLabel
	title.Size = UDim2.new(1, -230, 0, 40)
	local levelPill = pill(header, "⭐ Lv 1", Color3.fromRGB(255, 176, 30), UDim2.fromOffset(120, 34), UDim2.new(1, -68, 0.5, 0), Vector2.new(1, 0.5))
	levelPill.Name = "Level"
	-- short (phone) screens: the centred panel covers the HUD's cash box, so the header shows the cash too
	local cashPill = pill(header, "", C.green, UDim2.fromOffset(140, 34), UDim2.new(1, -196, 0.5, 0), Vector2.new(1, 0.5))
	cashPill.Name = "Cash"
	cashPill.Visible = false

	local tabs = UIKit.tabRow(f, { "Upgrades", "Paint", "Decor" }, TAB_TEXT, TAB_COLORS, UDim2.fromOffset(16, 64), UDim2.new(1, -32, 0, 46))
	local well = UIKit.well(f, UDim2.new(1, -32, 1, -134), UDim2.fromOffset(16, 118))
	local status = label(well, "Loading...", UDim2.new(1, -40, 0, 34), UDim2.new(0, 20, 0.5, -17), C.green)
	status.Name = "Status"
	status.ZIndex = 5

	local menuDot = nil
	if hooks.MenuButton and hooks.MenuButton.Parent then
		menuDot = dot(hooks.MenuButton.Parent, "!", C.red, 28, UDim2.new(1, -4, 0, 4))
	end

	----------------------------------------------------------------------
	-- state
	----------------------------------------------------------------------
	local data: any = nil
	local currentTab = "Upgrades"
	local selectedSlot: number? = nil
	local pending: { [string]: number } = {} -- button key -> os.clock() when tapped
	local confirm: { key: string, at: number }? = nil
	local recentBuys: { [string]: number } = {}
	local stale = true
	local fetching = false
	local fetchAgain = false
	local lastHint = -math.huge
	local btnState: { [Instance]: string } = {} -- last text|colour written, so refreshes write nothing new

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

	local function setBtn(b: TextButton, text: string, color: Color3)
		local key = text .. "|" .. tostring(color)
		if btnState[b] == key then
			return
		end
		btnState[b] = key
		b.Text = text
		paint(b, color)
	end

	local function isPending(key: string): boolean
		local t = pending[key]
		return t ~= nil and os.clock() - t < PENDING_TIMEOUT
	end

	----------------------------------------------------------------------
	-- Upgrades page
	----------------------------------------------------------------------
	local upPage = Instance.new("Frame")
	upPage.Name = "UpgradesPage"
	upPage.BackgroundTransparency = 1
	upPage.Size = UDim2.fromScale(1, 1)
	upPage.Parent = well

	local summary = card(upPage, UDim2.new(1, -16, 0, 40), UDim2.fromOffset(8, 8))
	summary.Name = "Summary"
	local sumLabels = {}
	for i, key in { "Income", "Offline", "Grow", "Comfort" } do
		local l = ink(label(summary, "", UDim2.new(0.25, -8, 1, -12), UDim2.new((i - 1) * 0.25, 4, 0, 6)))
		l.Name = key
		sumLabels[key] = l
	end
	sumLabels.Income.TextColor3 = NEXT_GREEN
	sumLabels.Comfort.TextColor3 = COMFORT_PINK

	local rowList = Instance.new("Frame")
	rowList.Name = "Tracks"
	rowList.BackgroundTransparency = 1
	rowList.Position = UDim2.fromOffset(8, 56)
	rowList.Size = UDim2.new(1, -16, 1, -62)
	rowList.Parent = upPage
	local rl = Instance.new("UIListLayout")
	rl.Padding = UDim.new(0, 8)
	rl.SortOrder = Enum.SortOrder.LayoutOrder
	rl.Parent = rowList

	local trackRows: { [string]: any } = {}
	for i, track in TRACKS do
		local info = Config.RanchTracks[track]
		local row = card(rowList, UDim2.new(1, 0, 0.25, -6))
		row.Name = track
		row.LayoutOrder = i
		local iconBg = Instance.new("Frame")
		iconBg.Name = "IconBg"
		iconBg.AnchorPoint = Vector2.new(0, 0.5)
		iconBg.Position = UDim2.new(0, 8, 0.5, 0)
		iconBg.Size = UDim2.fromOffset(46, 46)
		gradient(iconBg, Color3.fromRGB(255, 236, 196))
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(0.5, 0)
		round.Parent = iconBg
		stroke(iconBg, 2)
		iconBg.Parent = row
		local icon = label(iconBg, info.Icon or "", UDim2.new(1, -10, 1, -10), UDim2.fromOffset(5, 5))
		icon.Name = "Icon"
		local name = thin(label(row, info.Display, UDim2.new(0.22, 0, 0.46, 0), UDim2.new(0, 62, 0.06, 0), TITLE_ORANGE), 2)
		name.Name = "Title"
		name.TextXAlignment = Enum.TextXAlignment.Left
		-- level pips next to the title
		local pips = Instance.new("Frame")
		pips.Name = "Pips"
		pips.BackgroundTransparency = 1
		pips.Position = UDim2.new(0.22, 66, 0.14, 0)
		pips.Size = UDim2.new(0.16, 0, 0.3, 0)
		pips.Parent = row
		local pl = Instance.new("UIListLayout")
		pl.FillDirection = Enum.FillDirection.Horizontal
		pl.Padding = UDim.new(0, 3)
		pl.VerticalAlignment = Enum.VerticalAlignment.Center
		pl.SortOrder = Enum.SortOrder.LayoutOrder
		pl.Parent = pips
		local pipList = {}
		for p = 1, #info.Levels do
			local pip = Instance.new("Frame")
			pip.Name = "Pip" .. p
			pip.LayoutOrder = p
			pip.Size = UDim2.fromOffset(12, 12)
			pip.BackgroundColor3 = LOCKED
			local pc = Instance.new("UICorner")
			pc.CornerRadius = UDim.new(0.5, 0)
			pc.Parent = pip
			stroke(pip, 1.5)
			pip.Parent = pips
			pipList[p] = pip
		end
		local current = ink(label(row, "", UDim2.new(0.43, -66, 0.36, 0), UDim2.new(0, 62, 0.56, 0)))
		current.Name = "Current"
		current.TextXAlignment = Enum.TextXAlignment.Left
		local nextName = ink(label(row, "", UDim2.new(0.29, 0, 0.4, 0), UDim2.new(0.465, 0, 0.08, 0)), C.textBrown)
		nextName.Name = "Next"
		nextName.TextXAlignment = Enum.TextXAlignment.Left
		local nextFx = ink(label(row, "", UDim2.new(0.29, 0, 0.36, 0), UDim2.new(0.465, 0, 0.54, 0)), NEXT_GREEN)
		nextFx.Name = "NextEffect"
		nextFx.TextXAlignment = Enum.TextXAlignment.Left
		local buy = button(row, "...", C.green, UDim2.new(0.22, 0, 1, -18), UDim2.new(0.765, 0, 0, 6), 12)
		;(buy.Parent :: Frame).Name = "BuyHolder"
		trackRows[track] = { Row = row, Current = current, Next = nextName, NextFx = nextFx, Buy = buy, Pips = pipList }
	end

	----------------------------------------------------------------------
	-- Paint page
	----------------------------------------------------------------------
	local paintInfo = ink(label(well, "🎨 Colours your barn, fence & sign. Just for looks!", UDim2.new(1, -24, 0, 22), UDim2.fromOffset(12, 6)), C.textBrown)
	paintInfo.Name = "PaintInfo"
	paintInfo.Visible = false
	local paintPage = UIKit.scroller(well, "PaintPage")
	paintPage.Position = UDim2.fromOffset(0, 30)
	paintPage.Size = UDim2.new(1, 0, 1, -30)
	local pg = Instance.new("UIGridLayout")
	pg.CellSize = UDim2.fromOffset(112, 128)
	pg.CellPadding = UDim2.fromOffset(10, 10)
	pg.FillDirectionMaxCells = 5
	pg.HorizontalAlignment = Enum.HorizontalAlignment.Center
	pg.SortOrder = Enum.SortOrder.LayoutOrder
	pg.Parent = paintPage

	local swatches: { [string]: any } = {}
	local rainbowGrads: { UIGradient } = {}
	for i, p in Config.Paints do
		local sw = card(paintPage, UDim2.fromOffset(112, 128))
		sw.Name = p.Id
		sw.LayoutOrder = i
		local swStroke = sw:FindFirstChildOfClass("UIStroke") :: UIStroke
		local ring = Instance.new("Frame")
		ring.Name = "Ring"
		ring.AnchorPoint = Vector2.new(0.5, 0)
		ring.Position = UDim2.new(0.5, 0, 0, 8)
		ring.Size = UDim2.fromOffset(62, 62)
		ring.BackgroundColor3 = p.Trim or CREAM
		local rc = Instance.new("UICorner")
		rc.CornerRadius = UDim.new(0.5, 0)
		rc.Parent = ring
		stroke(ring, 2.5)
		ring.Parent = sw
		local inner = Instance.new("Frame")
		inner.Name = "Main"
		inner.AnchorPoint = Vector2.new(0.5, 0.5)
		inner.Position = UDim2.fromScale(0.5, 0.5)
		inner.Size = UDim2.fromScale(0.72, 0.72)
		inner.BackgroundColor3 = p.Main or CLASSIC_MAIN
		local ic = Instance.new("UICorner")
		ic.CornerRadius = UDim.new(0.5, 0)
		ic.Parent = inner
		inner.Parent = ring
		local shine = Instance.new("UIGradient")
		shine.Rotation = 90
		if p.Rainbow then
			shine.Color = RAINBOW
			shine.Rotation = 0
			table.insert(rainbowGrads, shine)
		elseif p.Material == "Metal" then
			shine.Color = ColorSequence.new(WHITE, Color3.fromRGB(190, 150, 60))
		else
			shine.Color = ColorSequence.new(WHITE, Color3.fromRGB(205, 205, 205))
		end
		shine.Parent = inner
		if p.TrimNeon then
			local glow = stroke(ring, 3)
			glow.Color = p.Trim or WHITE
			glow.Transparency = 0.2
		end
		local nm = thin(label(sw, p.Name, UDim2.new(1, -10, 0, 20), UDim2.fromOffset(5, 74)), 1.8)
		nm.Name = "PaintName"
		local price = button(sw, "", C.green, UDim2.new(1, -16, 0, 26), UDim2.fromOffset(8, 96), 9)
		;(price.Parent :: Frame).Name = "PriceHolder"
		local check = dot(sw, "✓", C.green, 26, UDim2.new(1, -8, 0, 8))
		check.Name = "Check"
		local hit = Instance.new("TextButton")
		hit.Name = "Hit"
		hit.BackgroundTransparency = 1
		hit.Size = UDim2.new(1, 0, 0, 92)
		hit.Text = ""
		hit.ZIndex = 6
		hit.Parent = sw
		swatches[p.Id] = { Frame = sw, Stroke = swStroke, Price = price, Check = check, Hit = hit, Paint = p }
	end

	----------------------------------------------------------------------
	-- Decor page
	----------------------------------------------------------------------
	local decorPage = Instance.new("Frame")
	decorPage.Name = "DecorPage"
	decorPage.BackgroundTransparency = 1
	decorPage.Size = UDim2.fromScale(1, 1)
	decorPage.Parent = well

	local strip = card(decorPage, UDim2.new(1, -16, 0, 86), UDim2.fromOffset(8, 8))
	strip.Name = "Spots"
	local spotsTitle = ink(label(strip, "🌷 Garden spots", UDim2.new(0.45, -12, 0, 20), UDim2.fromOffset(12, 4)), C.textBrown)
	spotsTitle.Name = "SpotsTitle"
	spotsTitle.TextXAlignment = Enum.TextXAlignment.Left
	local comfortLabel = ink(label(strip, "", UDim2.new(0.55, -12, 0, 20), UDim2.new(0.45, 0, 0, 4)), COMFORT_PINK)
	comfortLabel.Name = "Comfort"
	comfortLabel.TextXAlignment = Enum.TextXAlignment.Right
	local tileRow = Instance.new("Frame")
	tileRow.Name = "Tiles"
	tileRow.BackgroundTransparency = 1
	tileRow.Position = UDim2.fromOffset(8, 28)
	tileRow.Size = UDim2.new(1, -16, 0, 52)
	tileRow.Parent = strip
	local tl = Instance.new("UIListLayout")
	tl.FillDirection = Enum.FillDirection.Horizontal
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.Padding = UDim.new(0, 8)
	tl.SortOrder = Enum.SortOrder.LayoutOrder
	tl.Parent = tileRow

	local tiles: { any } = {}
	for slot = 1, MAX_SLOTS do
		local t = Instance.new("TextButton")
		t.Name = "Spot" .. slot
		t.LayoutOrder = slot
		t.Size = UDim2.fromOffset(52, 52)
		t.AutoButtonColor = false
		t.Text = ""
		t.Font = UIKit.FONT
		t.TextScaled = true
		t.TextColor3 = WHITE
		corner(t, 12)
		local ts = stroke(t, 2.5)
		t.Parent = tileRow
		local icon = label(t, "", UDim2.new(1, -10, 1, -10), UDim2.fromOffset(5, 5))
		icon.Name = "Icon"
		local num_ = thin(label(t, tostring(slot), UDim2.fromOffset(18, 16), UDim2.fromOffset(2, 1), WHITE), 1.4)
		num_.Name = "Num"
		num_.ZIndex = 3
		-- ✖ (take the item out): shown on the picked spot only, so a tap meant to pick a spot never empties it.
		-- It sits on the tile's outer corner (tile x 36..60, y -9..15 of 52x52), away from the centre, so a tap
		-- meant to un-pick the spot never empties it either; it stays inside the 8-unit gap to the next tile
		local clear = Instance.new("TextButton")
		clear.Name = "Clear"
		clear.AnchorPoint = Vector2.new(0.5, 0.5)
		clear.Position = UDim2.new(1, -4, 0, 3)
		clear.Size = UDim2.fromOffset(24, 24)
		clear.Text = "✖"
		clear.Font = UIKit.FONT
		clear.TextScaled = true
		clear.TextColor3 = WHITE
		clear.AutoButtonColor = false
		clear.ZIndex = 4
		clear.Visible = false
		gradient(clear, C.red)
		local cc = Instance.new("UICorner")
		cc.CornerRadius = UDim.new(0.5, 0)
		cc.Parent = clear
		stroke(clear, 2)
		local cp = Instance.new("UIPadding")
		cp.PaddingTop = UDim.new(0.18, 0)
		cp.PaddingBottom = UDim.new(0.18, 0)
		cp.Parent = clear
		UIKit.mirrorText(clear, 1.5) -- the red gradient would tint the ✖ itself
		clear.Parent = t
		-- a bigger invisible hit area around the ✖ (on a phone the ✖ itself is ~14 px). It grows up and left only
		-- (tile x 33..60, y -12..15; its inner corner is 13 units from the centre): the middle of the tile stays a
		-- plain pick / un-pick tap
		local clearHit = Instance.new("TextButton")
		clearHit.Name = "ClearHit"
		clearHit.AnchorPoint = Vector2.new(1, 0)
		clearHit.Position = UDim2.new(1, 8, 0, -12)
		clearHit.Size = UDim2.fromOffset(27, 27)
		clearHit.BackgroundTransparency = 1
		clearHit.Text = ""
		clearHit.ZIndex = 6
		clearHit.Visible = false
		clearHit.Parent = t
		tiles[slot] = { Button = t, Stroke = ts, Icon = icon, Clear = clear, ClearHit = clearHit }
	end

	local decorHint = ink(label(decorPage, "", UDim2.new(1, -24, 0, 22), UDim2.fromOffset(12, 100)), C.textBrown)
	decorHint.Name = "Hint"
	-- picked spot with an item in it: a big "take it out" button on the hint line
	local takeOut = button(decorPage, "✖ TAKE OUT", C.red, UDim2.fromOffset(150, 32), UDim2.new(1, -12, 0, 96), 10)
	local takeOutHolder = takeOut.Parent :: Frame
	takeOutHolder.Name = "TakeOutHolder"
	takeOutHolder.AnchorPoint = Vector2.new(1, 0)
	takeOutHolder.Visible = false

	local itemsHolder = Instance.new("Frame")
	itemsHolder.Name = "ItemsHolder"
	itemsHolder.BackgroundTransparency = 1
	itemsHolder.Position = UDim2.fromOffset(0, 134)
	itemsHolder.Size = UDim2.new(1, 0, 1, -134)
	itemsHolder.Parent = decorPage
	local itemsPage = UIKit.scroller(itemsHolder, "Items")
	local ig = Instance.new("UIGridLayout")
	ig.CellSize = UDim2.fromOffset(144, 120)
	ig.CellPadding = UDim2.fromOffset(8, 8)
	ig.FillDirectionMaxCells = 4
	ig.HorizontalAlignment = Enum.HorizontalAlignment.Center
	ig.SortOrder = Enum.SortOrder.LayoutOrder
	ig.Parent = itemsPage

	local items: { [string]: any } = {}
	for i, d in Config.Decor do
		local it = card(itemsPage, UDim2.fromOffset(144, 120))
		it.Name = d.Id
		it.LayoutOrder = i
		local icon = label(it, d.Icon or "", UDim2.fromOffset(38, 38), UDim2.new(0.5, -19, 0, 3))
		icon.Name = "Icon"
		local nm = thin(label(it, d.Name, UDim2.new(1, -10, 0, 19), UDim2.fromOffset(5, 42)), 1.8)
		nm.Name = "ItemName"
		local cf = ink(label(it, "💖 +" .. tostring(d.Comfort or 0) .. " comfort", UDim2.new(1, -10, 0, 15), UDim2.fromOffset(5, 62)), COMFORT_PINK)
		cf.Name = "ComfortText"
		local b = button(it, "", C.green, UDim2.new(1, -16, 0, 32), UDim2.fromOffset(8, 80), 9)
		;(b.Parent :: Frame).Name = "ActionHolder"
		-- the whole card above the button is a tap target too (like the paint swatches)
		local hit = Instance.new("TextButton")
		hit.Name = "Hit"
		hit.BackgroundTransparency = 1
		hit.Size = UDim2.new(1, 0, 0, 78)
		hit.Text = ""
		hit.ZIndex = 6
		hit.Parent = it
		items[d.Id] = { Frame = it, Button = b, Hit = hit, Def = d }
	end

	local pages = { Upgrades = upPage, Paint = paintPage, Decor = decorPage }

	----------------------------------------------------------------------
	-- refresh
	----------------------------------------------------------------------
	local function slotOf(id: string): number?
		if not data then
			return nil
		end
		for i = 1, MAX_SLOTS do
			if data.Decor[i] == id then
				return i
			end
		end
		return nil
	end

	local function firstEmpty(): number?
		if not data then
			return nil
		end
		for i = 1, data.Slots do
			if not data.Decor[i] then
				return i
			end
		end
		return nil
	end

	local function priceColor(cost: number, money: number): Color3
		return if money >= cost then C.green else BUY_RED
	end

	local function confirmText(key: string, cost: number): string?
		local cf = confirm
		if cf and cf.key == key and os.clock() - cf.at < CONFIRM_TIME then
			return "SURE? " .. Util.Money(cost)
		end
		return nil
	end

	local function refreshUpgrades(money: number)
		if not data then
			return
		end
		sumLabels.Income.Text = "📈 +" .. pct(data.IncomeBonus) .. " income"
		sumLabels.Offline.Text = "🌙 " .. pct(data.OfflineRate) .. " · " .. tostring(math.floor(data.OfflineHours * 10 + 0.5) / 10) .. "h offline"
		sumLabels.Grow.Text = if data.GrowMult < 1 then "🌱 " .. pct(1 - data.GrowMult) .. " faster" else "🌱 normal growth"
		sumLabels.Comfort.Text = "💖 Comfort " .. tostring(math.floor(data.Comfort))
		for _, track in TRACKS do
			local r = trackRows[track]
			local levels = levelsOf(track)
			local lv = data.Levels[track]
			local cur = levels[lv]
			r.Current.Text = "Lv " .. lv .. ": " .. tostring(cur.Name)
			for p, pip in r.Pips do
				local on = p <= lv
				pip.BackgroundColor3 = if on then GOLD else LOCKED
			end
			local nxt = levels[lv + 1]
			if not nxt then
				r.Next.Text = "MAXED OUT! ✨"
				r.NextFx.Text = effectText(track, cur)
				setBtn(r.Buy, "MAX", C.grey)
			else
				local cost = nxt.Cost or 0
				r.Next.Text = "➜ " .. tostring(nxt.Name)
				r.NextFx.Text = gainText(track, cur, nxt)
				local key = "up:" .. track
				if isPending(key) then
					setBtn(r.Buy, "...", C.grey)
				else
					local sure = confirmText(key, cost)
					if sure then
						setBtn(r.Buy, sure, C.orange)
					else
						setBtn(r.Buy, Util.Money(cost), priceColor(cost, money))
					end
				end
			end
		end
	end

	local function refreshPaint(money: number)
		if not data then
			return
		end
		for id, sw in swatches do
			local p = sw.Paint
			local selected = data.Paint == id
			local owned = data.PaintOwned[id] == true
			sw.Stroke.Color = if selected then Color3.fromRGB(255, 190, 30) else INK
			sw.Stroke.Thickness = if selected then 4.5 else 2.5
			sw.Check.Visible = owned
			paint(sw.Check, if selected then Color3.fromRGB(255, 176, 30) else C.green)
			local key = "paint:" .. id
			if isPending(key) then
				setBtn(sw.Price, "...", C.grey)
			elseif selected then
				setBtn(sw.Price, "ON ✓", Color3.fromRGB(255, 176, 30))
			elseif owned then
				setBtn(sw.Price, "USE", C.blue)
			else
				local cost = p.Cost or 0
				local sure = confirmText(key, cost)
				if sure then
					setBtn(sw.Price, sure, C.orange)
				else
					setBtn(sw.Price, Util.Money(cost), priceColor(cost, money))
				end
			end
		end
	end

	local function refreshDecor(money: number)
		if not data then
			return
		end
		local placedCount = 0
		for i = 1, data.Slots do
			if data.Decor[i] then
				placedCount += 1
			end
		end
		spotsTitle.Text = "🌷 Garden spots " .. placedCount .. "/" .. data.Slots
		local bonus = Config.ComfortBonus(data.Comfort)
		comfortLabel.Text = "💖 Comfort " .. tostring(math.floor(data.Comfort)) .. " → +" .. pct(bonus) .. " income"
		if selectedSlot and selectedSlot > data.Slots then
			selectedSlot = nil
		end
		for slot, t in tiles do
			local id = data.Decor[slot]
			local unlocked = slot <= data.Slots
			local def = id and Config.DecorById[id]
			if not unlocked then
				gradient(t.Button, LOCKED)
				t.Icon.Text = "🔒"
				t.Clear.Visible = false
			elseif def then
				gradient(t.Button, Color3.fromRGB(255, 214, 140))
				t.Icon.Text = def.Icon or "?"
				t.Clear.Visible = selectedSlot == slot
			else
				gradient(t.Button, Color3.fromRGB(196, 232, 170))
				t.Icon.Text = "+"
				t.Clear.Visible = false
			end
			local sel = selectedSlot == slot
			t.Stroke.Color = if sel then Color3.fromRGB(255, 190, 30) else INK
			t.Stroke.Thickness = if sel then 4.5 else 2.5
			t.ClearHit.Visible = t.Clear.Visible
		end
		local pickedId = selectedSlot and data.Decor[selectedSlot]
		local pickedDef = pickedId and Config.DecorById[pickedId]
		takeOutHolder.Visible = pickedDef ~= nil
		decorHint.Size = if pickedDef then UDim2.new(1, -180, 0, 22) else UDim2.new(1, -24, 0, 22)
		if pickedDef then
			decorHint.Text = "Spot " .. selectedSlot .. ": " .. (pickedDef.Icon or "") .. " " .. pickedDef.Name .. ". Tap an item to swap it!"
		elseif selectedSlot then
			decorHint.Text = "Spot " .. selectedSlot .. " picked: tap an item to put it there!"
		elseif data.Slots == 0 then
			decorHint.Text = "Upgrade your Garden to get decor spots!"
		else
			decorHint.Text = "Tap a spot, then an item to place it ✨"
		end
		for id, it in items do
			local d = it.Def
			local owned = data.DecorOwned[id] == true
			local placed = slotOf(id)
			local key = "decor:" .. id
			if isPending(key) then
				setBtn(it.Button, "...", C.grey)
			elseif not owned then
				local cost = d.Cost or 0
				local sure = confirmText(key, cost)
				if sure then
					setBtn(it.Button, sure, C.orange)
				else
					setBtn(it.Button, "BUY " .. Util.Money(cost), priceColor(cost, money))
				end
			elseif placed then
				if selectedSlot and selectedSlot ~= placed then
					setBtn(it.Button, "MOVE → " .. selectedSlot, C.blue)
				else
					setBtn(it.Button, "PLACED #" .. placed, C.teal)
				end
			else
				setBtn(it.Button, if selectedSlot then "PLACE → " .. selectedSlot else "PLACE", C.blue)
			end
		end
	end

	local function updateDot()
		if not menuDot then
			return
		end
		local show = false
		if data then
			local money = cash()
			for _, track in TRACKS do
				local nxt = levelsOf(track)[data.Levels[track] + 1]
				if nxt and money >= (nxt.Cost or 0) then
					show = true
					break
				end
			end
		end
		if menuDot.Visible ~= show then
			menuDot.Visible = show
		end
	end

	local function refresh()
		updateDot()
		-- runs on every Cash tick: write nothing that did not change
		local lvText = "⭐ Lv " .. tostring(if data then data.RanchLevel else math.floor(num(player:GetAttribute("RanchLevel"), 1)))
		if levelPill.Text ~= lvText then
			levelPill.Text = lvText
		end
		if not f.Visible then
			return
		end
		local money = cash()
		status.Visible = data == nil
		for key, page in pages do
			page.Visible = data ~= nil and key == currentTab
		end
		paintInfo.Visible = paintPage.Visible
		if cashPill.Visible then
			local ct = "💰 " .. Util.Money(money)
			if cashPill.Text ~= ct then
				cashPill.Text = ct
			end
		end
		if currentTab == "Upgrades" then
			refreshUpgrades(money)
		elseif currentTab == "Paint" then
			refreshPaint(money)
		else
			refreshDecor(money)
		end
	end

	----------------------------------------------------------------------
	-- data fetch
	----------------------------------------------------------------------
	local function fetch()
		if fetching then
			fetchAgain = true -- RanchRev moved while a fetch was in flight: one more after it
			return
		end
		fetching = true
		local ok, res = UIKit.invoke("GetRanch", FETCH_TIMEOUT)
		fetching = false
		local fresh = if ok then normalize(res) else nil
		if fresh then
			data = fresh
			stale = false
			table.clear(pending)
		elseif not ok then
			warn("[RanchPanel] GetRanch failed: " .. tostring(res))
		end
		if not data and f.Visible then
			status.Text = "Couldn't load your ranch. Close it and try again!"
		end
		refresh()
		if fetchAgain then
			fetchAgain = false
			task.spawn(fetch)
		end
	end

	----------------------------------------------------------------------
	-- actions
	----------------------------------------------------------------------
	local function send(key: string, remote: string, ...: any)
		pending[key] = os.clock()
		confirm = nil
		refresh()
		local args = table.pack(...)
		task.spawn(function()
			local sent = UIKit.fire(remote, table.unpack(args, 1, args.n))
			if not sent then
				pending[key] = nil
				hint("Couldn't reach the server. Try again!", "error")
				refresh()
				return
			end
			-- no RanchRev bump (the server refused and toasted why): clear the "..." after a while
			task.delay(PENDING_TIMEOUT + 0.1, function()
				if pending[key] and os.clock() - pending[key] >= PENDING_TIMEOUT then
					pending[key] = nil
					refresh()
				end
			end)
		end)
	end

	local clearSpot: (slot: number) -> ()

	-- true when this purchase may go ahead now (asks for a second tap on big ones)
	local function confirmed(key: string, cost: number): boolean
		if cost < CONFIRM_COST then
			return true
		end
		local cf = confirm
		if cf and cf.key == key and os.clock() - cf.at < CONFIRM_TIME then
			confirm = nil
			return true
		end
		confirm = { key = key, at = os.clock() }
		refresh()
		task.delay(CONFIRM_TIME + 0.05, refresh)
		return false
	end

	local function needMore(cost: number): boolean
		local money = cash()
		if money < cost then
			hint("Not enough cash! You need " .. Util.Money(cost - money) .. " more.", "error")
			return true
		end
		return false
	end

	local function remember(kind: string, value: string)
		recentBuys[kind .. ":" .. value] = os.clock()
	end

	for _, track in TRACKS do
		trackRows[track].Buy.MouseButton1Click:Connect(function()
			if not data then
				return
			end
			local key = "up:" .. track
			if isPending(key) then
				return
			end
			local nxt = levelsOf(track)[data.Levels[track] + 1]
			if not nxt then
				hint(Config.RanchTracks[track].Display .. " is already maxed! ✨", "info")
				return
			end
			local cost = nxt.Cost or 0
			if needMore(cost) or not confirmed(key, cost) then
				return
			end
			remember(track, tostring(data.Levels[track] + 1))
			send(key, "RanchUpgrade", track)
		end)
	end

	local function onPaint(id: string)
		if not data then
			return
		end
		local key = "paint:" .. id
		if isPending(key) then
			return
		end
		if data.Paint == id then
			hint("Your ranch is already " .. Config.PaintById[id].Name .. "!", "info")
			return
		end
		if not data.PaintOwned[id] then
			local cost = Config.PaintById[id].Cost or 0
			if needMore(cost) or not confirmed(key, cost) then
				return
			end
			remember("Paint", id)
		end
		send(key, "RanchPaint", id)
	end
	for id, sw in swatches do
		sw.Hit.MouseButton1Click:Connect(function()
			onPaint(id)
		end)
		sw.Price.MouseButton1Click:Connect(function()
			onPaint(id)
		end)
	end

	-- empties a garden spot (the item stays owned)
	clearSpot = function(slot: number)
		if not data or not data.Decor[slot] then
			return
		end
		local key = "decor:" .. tostring(data.Decor[slot])
		if isPending(key) then
			return
		end
		if selectedSlot == slot then
			selectedSlot = nil
		end
		send(key, "RanchPlaceDecor", slot, "")
	end

	for slot, t in tiles do
		t.Button.MouseButton1Click:Connect(function()
			if not data then
				return
			end
			if slot > data.Slots then
				hint("Upgrade your Garden to Lv " .. gardenLevelFor(slot) .. " to unlock this spot!", "info")
				return
			end
			selectedSlot = if selectedSlot == slot then nil else slot
			refresh()
		end)
		t.Clear.MouseButton1Click:Connect(function()
			clearSpot(slot)
		end)
		t.ClearHit.MouseButton1Click:Connect(function()
			clearSpot(slot)
		end)
	end
	takeOut.MouseButton1Click:Connect(function()
		if selectedSlot then
			clearSpot(selectedSlot)
		end
	end)

	for id, it in items do
		local function onItem()
			if not data then
				return
			end
			local key = "decor:" .. id
			if isPending(key) then
				return
			end
			if not data.DecorOwned[id] then
				local cost = it.Def.Cost or 0
				if needMore(cost) or not confirmed(key, cost) then
					return
				end
				remember("Decor", id)
				send(key, "RanchBuyDecor", id)
				return
			end
			local placed = slotOf(id)
			local target = selectedSlot
			if placed and (target == nil or target == placed) then
				selectedSlot = placed -- show where it is
				hint("It's in spot " .. placed .. ". Tap ✖ TAKE OUT to take it out.", "info")
				refresh()
				return
			end
			target = target or firstEmpty()
			if not target then
				hint("Every spot is full! Tap a spot to swap its decor.", "info")
				return
			end
			selectedSlot = nil
			send(key, "RanchPlaceDecor", target, id)
		end
		it.Button.MouseButton1Click:Connect(onItem)
		it.Hit.MouseButton1Click:Connect(onItem)
	end

	----------------------------------------------------------------------
	-- tabs, open / close, live updates
	----------------------------------------------------------------------
	local rainbowConn: RBXScriptConnection? = nil
	local rainbowAcc = 0
	local function setRainbow(on: boolean)
		if on and not rainbowConn then
			rainbowConn = RunService.RenderStepped:Connect(function(dt: number)
				rainbowAcc += dt
				if rainbowAcc < 1 / 30 then
					return
				end
				local step = rainbowAcc
				rainbowAcc = 0
				for _, g in rainbowGrads do
					g.Rotation = (g.Rotation + step * 120) % 360
				end
			end)
		elseif not on and rainbowConn then
			rainbowConn:Disconnect()
			rainbowConn = nil
		end
	end

	local function selectTab(key: string)
		currentTab = key
		tabs.Select(key)
		if key ~= "Decor" then
			selectedSlot = nil
		end
		setRainbow(f.Visible and key == "Paint")
		refresh()
	end
	for key, t in tabs.Tabs do
		t.Button.MouseButton1Click:Connect(function()
			if currentTab ~= key then
				selectTab(key)
			end
		end)
	end

	f:GetPropertyChangedSignal("Visible"):Connect(function()
		if f.Visible then
			if not data then
				status.Text = "Loading..."
			end
			selectTab(currentTab)
			task.spawn(fetch)
		else
			selectedSlot = nil
			confirm = nil
			setRainbow(false)
		end
	end)

	player:GetAttributeChangedSignal("RanchRev"):Connect(function()
		stale = true
		if f.Visible or menuDot then
			task.spawn(fetch) -- the panel (or its menu dot) shows this data
		end
	end)
	player:GetAttributeChangedSignal("Cash"):Connect(refresh)
	player:GetAttributeChangedSignal("RanchLevel"):Connect(refresh)

	-- first fetch in the background once the save is loaded (RanchRev is synced with it), for the menu dot
	task.spawn(function()
		local t0 = os.clock()
		while player:GetAttribute("RanchRev") == nil and os.clock() - t0 < 90 do
			task.wait(0.5)
		end
		task.wait(1.5)
		if not data then
			fetch()
		end
	end)

	tabs.Select(currentTab)
	refresh()

	return {
		Panel = f,
		Refresh = refresh,
		-- Hud: short (phone) screens show the cash in the header (the panel covers the HUD's cash box)
		SetShort = function(on: boolean)
			if cashPill.Visible == on then
				return
			end
			cashPill.Visible = on
			title.Size = if on then UDim2.new(1, -370, 0, 40) else UDim2.new(1, -230, 0, 40)
			if on then
				cashPill.Text = "💰 " .. Util.Money(cash())
			end
		end,
		IsStale = function(): boolean
			return stale
		end,
		-- Was this RanchUpgraded (kind, value) a purchase made from this panel just now? (fireworks text)
		WasPurchase = function(kind: any, value: any): boolean
			local key = tostring(kind) .. ":" .. tostring(value)
			local t = recentBuys[key]
			recentBuys[key] = nil
			return t ~= nil and os.clock() - t < BUY_MEMORY
		end,
		GetData = function(): any
			return data
		end,
	}
end

return RanchPanel
