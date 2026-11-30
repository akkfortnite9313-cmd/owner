-- Builds all on-screen UI in code. Main.client uses the functions returned here.
-- Style: chunky cartoon buttons with a vertical gradient, dark outline and a drop shadow.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local player = Players.LocalPlayer

local Hud = {}

local FONT = Enum.Font.FredokaOne
local WHITE = Color3.new(1, 1, 1)
local INK = Color3.fromRGB(27, 27, 43)

local C = {
	green = Color3.fromRGB(47, 174, 70),
	orange = Color3.fromRGB(255, 138, 28),
	purple = Color3.fromRGB(154, 63, 224),
	blue = Color3.fromRGB(47, 143, 232),
	red = Color3.fromRGB(226, 64, 64),
	grey = Color3.fromRGB(130, 130, 140),
	panel = Color3.fromRGB(255, 246, 228),
	panelDark = Color3.fromRGB(255, 226, 178),
}

local KIND_COLORS = {
	info = C.blue,
	good = C.green,
	error = C.red,
	money = C.green,
	rare = C.purple,
}

local function corner(parent: Instance, r: number?)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r or 14)
	c.Parent = parent
	return c
end

local function stroke(parent: Instance, thickness: number?, mode: Enum.ApplyStrokeMode?)
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 3
	s.Color = INK
	s.ApplyStrokeMode = mode or Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

-- vertical gradient from a lighter tint to the base colour
local function gradient(parent: GuiObject, color: Color3)
	local g = parent:FindFirstChild("Grad") :: UIGradient?
	if not g then
		local ng = Instance.new("UIGradient")
		ng.Name = "Grad"
		ng.Rotation = 90
		ng.Parent = parent
		g = ng
	end
	(g :: UIGradient).Color = ColorSequence.new(color:Lerp(WHITE, 0.32), color)
	parent.BackgroundColor3 = WHITE
end

local function label(parent: Instance, text: string, size: UDim2, pos: UDim2?, color: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = size
	l.Position = pos or UDim2.new()
	l.Font = FONT
	l.TextScaled = true
	l.Text = text
	l.TextColor3 = color or WHITE
	stroke(l, 2.5, Enum.ApplyStrokeMode.Contextual)
	l.Parent = parent
	return l
end

-- A "3D" button: container + shadow + gradient button. Returns the TextButton.
local function button(parent: Instance, text: string, color: Color3, size: UDim2, pos: UDim2?, radius: number?): TextButton
	local holder = Instance.new("Frame")
	holder.Name = text .. "Holder"
	holder.BackgroundTransparency = 1
	holder.Size = size
	holder.Position = pos or UDim2.new()
	holder.Parent = parent

	local shadow = Instance.new("Frame")
	shadow.Name = "Shadow"
	shadow.Size = UDim2.fromScale(1, 1)
	shadow.Position = UDim2.fromOffset(0, 5)
	shadow.BackgroundColor3 = INK
	corner(shadow, radius)
	shadow.Parent = holder

	local b = Instance.new("TextButton")
	b.Name = "Button"
	b.Size = UDim2.fromScale(1, 1)
	b.AutoButtonColor = false
	b.Font = FONT
	b.TextScaled = true
	b.Text = text
	b.TextColor3 = WHITE
	gradient(b, color)
	corner(b, radius)
	stroke(b, 3)
	stroke(b, 2.5, Enum.ApplyStrokeMode.Contextual)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.14, 0)
	pad.PaddingBottom = UDim.new(0.14, 0)
	pad.PaddingLeft = UDim.new(0.08, 0)
	pad.PaddingRight = UDim.new(0.08, 0)
	pad.Parent = b
	b.Parent = holder

	-- press feedback: sink into the shadow
	b.MouseButton1Down:Connect(function()
		b.Position = UDim2.fromOffset(0, 4)
	end)
	local function up()
		b.Position = UDim2.fromOffset(0, 0)
	end
	b.MouseButton1Up:Connect(up)
	b.MouseLeave:Connect(up)
	return b
end

local function paint(b: GuiObject, color: Color3)
	gradient(b, color)
end

local function panel(parent: Instance, size: UDim2, title: string, accent: Color3): Frame
	local f = Instance.new("Frame")
	f.Size = size
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(0.5, 0.5)
	f.BackgroundColor3 = C.panel
	f.Visible = false
	corner(f, 22)
	stroke(f, 4)
	f.Parent = parent
	local g = Instance.new("UIGradient")
	g.Rotation = 90
	g.Color = ColorSequence.new(C.panel, C.panelDark)
	g.Parent = f

	local header = Instance.new("Frame")
	header.Name = "Header"
	header.Size = UDim2.new(1, 0, 0, 56)
	header.BackgroundColor3 = accent
	corner(header, 22)
	gradient(header, accent)
	header.Parent = f
	local fill = Instance.new("Frame") -- squares off the header's bottom corners
	fill.BorderSizePixel = 0
	fill.Size = UDim2.new(1, 0, 0, 22)
	fill.Position = UDim2.new(0, 0, 1, -22)
	fill.BackgroundColor3 = accent
	fill.Parent = header
	local title_ = label(header, title, UDim2.new(1, -90, 0, 40), UDim2.new(0, 20, 0, 8))
	title_.Name = "Title"
	title_.TextXAlignment = Enum.TextXAlignment.Left

	local close = button(f, "X", C.red, UDim2.fromOffset(44, 44), UDim2.new(1, -56, 0, 6), 12)
	close.MouseButton1Click:Connect(function()
		f.Visible = false
	end)
	return f
end

local function popIn(f: GuiObject)
	local scale = f:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	scale.Parent = f
	scale.Scale = 0.85
	TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

----------------------------------------------------------------------

function Hud.Build()
	local gui = Instance.new("ScreenGui")
	gui.Name = "LassoHud"
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = player:WaitForChild("PlayerGui")

	-- Cash (top center)
	local cashBox = Instance.new("Frame")
	cashBox.AnchorPoint = Vector2.new(0.5, 0)
	cashBox.Position = UDim2.new(0.5, 0, 0, 10)
	cashBox.Size = UDim2.fromOffset(250, 70)
	cashBox.BackgroundTransparency = 1
	cashBox.Parent = gui
	local cashShadow = Instance.new("Frame")
	cashShadow.Size = UDim2.fromScale(1, 1)
	cashShadow.Position = UDim2.fromOffset(0, 5)
	cashShadow.BackgroundColor3 = INK
	corner(cashShadow, 18)
	cashShadow.Parent = cashBox
	local cashBg = Instance.new("Frame")
	cashBg.Size = UDim2.fromScale(1, 1)
	gradient(cashBg, C.green)
	corner(cashBg, 18)
	stroke(cashBg, 3)
	cashBg.Parent = cashBox
	local cashLabel = label(cashBg, "$0", UDim2.new(1, -16, 0.6, 0), UDim2.new(0, 8, 0, 4))
	local incomeLabel = label(cashBg, "+$0/s", UDim2.new(1, -16, 0.32, 0), UDim2.new(0, 8, 0.6, 0), Color3.fromRGB(230, 255, 230))

	-- Event banner (golden hour / luck)
	local banner = label(gui, "", UDim2.fromOffset(380, 30), UDim2.new(0.5, -190, 0, 88), Color3.fromRGB(255, 225, 100))
	banner.Visible = false

	-- Left menu
	local menu = Instance.new("Frame")
	menu.BackgroundTransparency = 1
	menu.AnchorPoint = Vector2.new(0, 0.5)
	menu.Position = UDim2.new(0, 12, 0.5, 0)
	menu.Size = UDim2.fromOffset(132, 210)
	menu.Parent = gui
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, 14)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = menu
	local shopBtn = button(menu, "🛒 SHOP", C.orange, UDim2.fromOffset(132, 54))
	local rebirthBtn = button(menu, "♻️ REBIRTH", C.purple, UDim2.fromOffset(132, 54))
	local storeBtn = button(menu, "💎 STORE", C.blue, UDim2.fromOffset(132, 54))
	;(shopBtn.Parent :: Frame).LayoutOrder = 1
	;(rebirthBtn.Parent :: Frame).LayoutOrder = 2
	;(storeBtn.Parent :: Frame).LayoutOrder = 3
	local anyPaid = false
	for _, id in Config.GamePasses do
		if id ~= 0 then
			anyPaid = true
		end
	end
	for _, id in Config.Products do
		if id ~= 0 then
			anyPaid = true
		end
	end
	;(storeBtn.Parent :: Frame).Visible = anyPaid

	-- Big round action button (bottom right): LASSO / PULL
	local actionBtn = button(gui, "🤠 LASSO", C.orange, UDim2.fromOffset(150, 150), UDim2.new(1, -172, 1, -345), 75)
	local actionHint = label(gui, "", UDim2.fromOffset(230, 24), UDim2.new(1, -212, 1, -378), WHITE)

	-- Carry bar
	local carryFrame = Instance.new("Frame")
	carryFrame.AnchorPoint = Vector2.new(0.5, 1)
	carryFrame.Position = UDim2.new(0.5, 0, 1, -22)
	carryFrame.Size = UDim2.fromOffset(440, 58)
	carryFrame.Visible = false
	gradient(carryFrame, Color3.fromRGB(52, 48, 84))
	corner(carryFrame, 16)
	stroke(carryFrame, 3)
	carryFrame.Parent = gui
	local carryLabel = label(carryFrame, "", UDim2.new(0.66, -10, 1, -14), UDim2.new(0, 12, 0, 7))
	local releaseBtn = button(carryFrame, "Release", C.red, UDim2.new(0.3, 0, 1, -18), UDim2.new(0.68, 0, 0, 6), 12)

	-- Tug minigame
	local tug = Instance.new("Frame")
	tug.AnchorPoint = Vector2.new(0.5, 0)
	tug.Position = UDim2.new(0.5, 0, 0, 122)
	tug.Size = UDim2.fromOffset(460, 118)
	tug.Visible = false
	gradient(tug, Color3.fromRGB(40, 36, 66))
	corner(tug, 18)
	stroke(tug, 3)
	tug.Parent = gui
	local tugName = label(tug, "", UDim2.new(1, -24, 0, 30), UDim2.new(0, 12, 0, 8))
	local barBg = Instance.new("Frame")
	barBg.Position = UDim2.new(0, 16, 0, 46)
	barBg.Size = UDim2.new(1, -32, 0, 28)
	barBg.BackgroundColor3 = Color3.fromRGB(20, 18, 31)
	corner(barBg, 14)
	stroke(barBg, 2)
	barBg.Parent = tug
	local barFill = Instance.new("Frame")
	barFill.Size = UDim2.fromScale(0.25, 1)
	corner(barFill, 14)
	gradient(barFill, Color3.fromRGB(80, 220, 100))
	barFill.Parent = barBg
	local tugHint = label(tug, "TAP! TAP! TAP!", UDim2.new(1, -24, 0, 28), UDim2.new(0, 12, 0, 80), Color3.fromRGB(255, 227, 107))

	-- Toasts
	local toasts = Instance.new("Frame")
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(0.5, 1)
	toasts.Position = UDim2.new(0.5, 0, 1, -96)
	toasts.Size = UDim2.fromOffset(540, 260)
	toasts.Parent = gui
	local tl = Instance.new("UIListLayout")
	tl.Padding = UDim.new(0, 8)
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.VerticalAlignment = Enum.VerticalAlignment.Bottom
	tl.SortOrder = Enum.SortOrder.LayoutOrder
	tl.Parent = toasts

	-- Shop panel
	local shop = panel(gui, UDim2.fromOffset(540, 390), "🛒 SHOP", C.orange)
	local shopRows = {}
	local icons = { Power = "💪", Range = "🎯", Slots = "🏡" }
	for i, name in Config.UpgradeOrder do
		local u = Config.Upgrades[name]
		local row = Instance.new("Frame")
		row.Position = UDim2.new(0, 16, 0, 70 + (i - 1) * 104)
		row.Size = UDim2.new(1, -32, 0, 92)
		row.BackgroundColor3 = WHITE
		corner(row, 14)
		stroke(row, 2.5)
		row.Parent = shop
		local icon = label(row, icons[name] or "", UDim2.fromOffset(60, 60), UDim2.new(0, 10, 0.5, -30))
		icon.Name = "Icon"
		local title = label(row, u.Display, UDim2.new(0.5, -10, 0.42, 0), UDim2.new(0, 78, 0, 8), Color3.fromRGB(255, 150, 40))
		title.TextXAlignment = Enum.TextXAlignment.Left
		local info = label(row, "", UDim2.new(0.5, -10, 0.34, 0), UDim2.new(0, 78, 0.52, 0), Color3.fromRGB(90, 90, 110))
		info.TextXAlignment = Enum.TextXAlignment.Left
		local buy = button(row, "Buy", C.green, UDim2.new(0.32, 0, 0, 58), UDim2.new(0.66, 0, 0.5, -31))
		shopRows[name] = { Info = info, Buy = buy }
	end

	-- Rebirth panel
	local rebirth = panel(gui, UDim2.fromOffset(480, 330), "♻️ REBIRTH", C.purple)
	local rebirthInfo = label(rebirth, "", UDim2.new(1, -40, 0, 150), UDim2.new(0, 20, 0, 72), Color3.fromRGB(70, 50, 100))
	rebirthInfo.TextWrapped = true
	local rebirthGo = button(rebirth, "REBIRTH", C.purple, UDim2.new(0.5, 0, 0, 60), UDim2.new(0.25, 0, 1, -82))

	-- Store panel (Robux)
	local store = panel(gui, UDim2.fromOffset(460, 350), "💎 STORE", C.blue)
	local storeList = Instance.new("Frame")
	storeList.BackgroundTransparency = 1
	storeList.Position = UDim2.new(0, 22, 0, 74)
	storeList.Size = UDim2.new(1, -44, 1, -90)
	storeList.Parent = store
	local sl = Instance.new("UIListLayout")
	sl.Padding = UDim.new(0, 12)
	sl.Parent = storeList
	local storeItems = {
		{ Kind = "Pass", Key = "DoubleCash", Text = "💰 2x Cash (forever)", Color = C.green },
		{ Kind = "Pass", Key = "SuperLasso", Text = "💪 Super Lasso +50%", Color = C.orange },
		{ Kind = "Product", Key = "LuckBoost", Text = "🍀 Luck Boost 15 min", Color = C.purple },
		{ Kind = "Product", Key = "CashPack", Text = "💵 Cash Pack", Color = C.blue },
	}
	local storeButtons = {}
	for _, item in storeItems do
		local id = item.Kind == "Pass" and Config.GamePasses[item.Key] or Config.Products[item.Key]
		if id ~= 0 then
			local b = button(storeList, item.Text, item.Color, UDim2.new(1, 0, 0, 52))
			table.insert(storeButtons, { Button = b, Kind = item.Kind, Id = id, Key = item.Key })
		end
	end

	-- Popup
	local popup = panel(gui, UDim2.fromOffset(460, 300), "", C.green)
	local popupTitle = (popup:FindFirstChild("Header") :: Frame):FindFirstChild("Title") :: TextLabel
	local popupBody = label(popup, "", UDim2.new(1, -40, 0, 130), UDim2.new(0, 20, 0, 72), Color3.fromRGB(60, 60, 80))
	popupBody.TextWrapped = true
	local popupOk = button(popup, "OK!", C.green, UDim2.new(0.4, 0, 0, 56), UDim2.new(0.3, 0, 1, -76))
	local popupQueue = {}
	local function showNextPopup()
		if popup.Visible or #popupQueue == 0 then
			return
		end
		local p = table.remove(popupQueue, 1)
		popupTitle.Text = p[1]
		popupBody.Text = p[2]
		popup.Visible = true
		popIn(popup)
	end
	popupOk.MouseButton1Click:Connect(function()
		popup.Visible = false
	end)
	popup:GetPropertyChangedSignal("Visible"):Connect(function()
		if not popup.Visible then
			task.defer(showNextPopup)
		end
	end)

	local function only(f: Frame)
		for _, other in { shop, rebirth, store } do
			if other ~= f then
				other.Visible = false
			end
		end
		f.Visible = not f.Visible
		if f.Visible then
			popIn(f)
		end
	end
	shopBtn.MouseButton1Click:Connect(function()
		only(shop)
	end)
	rebirthBtn.MouseButton1Click:Connect(function()
		only(rebirth)
	end)
	storeBtn.MouseButton1Click:Connect(function()
		only(store)
	end)

	----------------------------------------------------------------------
	-- API
	----------------------------------------------------------------------
	local api = {
		Gui = gui,
		ActionButton = actionBtn,
		ReleaseButton = releaseBtn,
		ShopRows = shopRows,
		RebirthButton = rebirthGo,
		StoreButtons = storeButtons,
	}

	function api.Refresh()
		local cash = player:GetAttribute("Cash") or 0
		cashLabel.Text = "💰 " .. Util.Money(cash)
		incomeLabel.Text = "+" .. Util.Money(player:GetAttribute("Income") or 0) .. "/s"
		for name, row in shopRows do
			local u = Config.Upgrades[name]
			local lvl = player:GetAttribute(name) or u.Start
			local effect
			if name == "Power" then
				effect = "Lv " .. lvl .. "  ·  x" .. string.format("%.2f", Config.PowerMult(lvl)) .. " pull"
			elseif name == "Range" then
				effect = "Lv " .. lvl .. "  ·  " .. Config.RangeStuds(lvl) .. " studs"
			else
				effect = (player:GetAttribute("RanchCount") or 0) .. " / " .. lvl .. " slots used"
			end
			row.Info.Text = effect
			if lvl >= u.Max then
				row.Buy.Text = "MAX"
				paint(row.Buy, C.grey)
			else
				local cost = Config.UpgradeCost(name, lvl)
				row.Buy.Text = Util.Money(cost)
				paint(row.Buy, cash >= cost and C.green or C.red)
			end
		end
		local reb = player:GetAttribute("Rebirths") or 0
		local cost = Config.RebirthCost(reb)
		rebirthInfo.Text = string.format(
			"Rebirths: %d\nCost: %s\nIncome x%s → x%s forever!\n(resets cash, upgrades and ranch)",
			reb, Util.Money(cost), tostring(Config.RebirthMult(reb)), tostring(Config.RebirthMult(reb + 1))
		)
		paint(rebirthGo, cash >= cost and C.purple or C.grey)
	end

	function api.SetBanner(text: string?)
		banner.Visible = text ~= nil and text ~= ""
		banner.Text = text or ""
	end

	function api.SetCarry(name: string?)
		if name and name ~= "" then
			carryLabel.Text = "🏃 " .. name .. " - run home!"
			carryFrame.Visible = true
		else
			carryFrame.Visible = false
		end
	end

	local lastAction = ""
	function api.SetAction(text: string, color: Color3, hint: string?)
		local key = text .. tostring(color)
		if key ~= lastAction then
			lastAction = key
			actionBtn.Text = text
			paint(actionBtn, color)
		end
		actionHint.Text = hint or ""
	end

	function api.ShowTug(info: any)
		local r = Config.Rarities[info.Rarity]
		tugName.Text = (info.IsSteal and "🦹 STEALING " or "🤠 ") .. info.Name .. "  [" .. info.Rarity .. "]"
		tugName.TextColor3 = r and r.Color or WHITE
		tug.Visible = true
		popIn(tug)
	end

	local lastBand = ""
	function api.UpdateTug(progress: number)
		barFill.Size = UDim2.fromScale(math.clamp(progress / 100, 0, 1), 1)
		local band = progress > 70 and "g" or (progress > 35 and "y" or "r")
		if band ~= lastBand then
			lastBand = band
			paint(barFill, band == "g" and Color3.fromRGB(80, 220, 100) or (band == "y" and Color3.fromRGB(255, 190, 40) or Color3.fromRGB(235, 70, 70)))
		end
	end

	function api.PunchTug()
		tugHint.Rotation = math.random(-6, 6)
		tug.Size = UDim2.fromOffset(476, 122)
		TweenService:Create(tug, TweenInfo.new(0.08), { Size = UDim2.fromOffset(460, 118) }):Play()
	end

	function api.HideTug()
		tug.Visible = false
	end

	local toastOrder = 0
	function api.Toast(text: string, kind: string?)
		toastOrder += 1
		local f = Instance.new("Frame")
		f.Size = UDim2.fromOffset(520, 42)
		f.LayoutOrder = toastOrder
		gradient(f, KIND_COLORS[kind or "info"] or KIND_COLORS.info)
		corner(f, 12)
		stroke(f, 3)
		label(f, text, UDim2.new(1, -20, 1, -10), UDim2.new(0, 10, 0, 5))
		f.Parent = toasts
		popIn(f)
		local items = {}
		for _, c in toasts:GetChildren() do
			if c:IsA("Frame") then
				table.insert(items, c)
			end
		end
		if #items > 4 then
			table.sort(items, function(a, b)
				return a.LayoutOrder < b.LayoutOrder
			end)
			items[1]:Destroy()
		end
		task.delay(3.5, function()
			if f.Parent then
				f:Destroy()
			end
		end)
	end

	function api.Popup(title: string, body: string)
		table.insert(popupQueue, { title, body })
		showNextPopup()
	end

	-- scale everything down on small (phone) screens
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function rescale()
		local cam = workspace.CurrentCamera
		local y = cam and cam.ViewportSize.Y or 720
		scale.Scale = math.clamp(y / 720, 0.6, 1.2)
	end
	rescale()
	workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)

	return api
end

return Hud
