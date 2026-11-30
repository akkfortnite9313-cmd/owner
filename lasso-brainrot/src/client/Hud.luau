-- Builds all on-screen UI in code. Main.client uses the functions returned here.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config)
local Util = require(ReplicatedStorage.Shared.Util)

local player = Players.LocalPlayer

local Hud = {}

local FONT = Enum.Font.FredokaOne
local WHITE = Color3.new(1, 1, 1)
local DARK = Color3.fromRGB(30, 30, 45)

local KIND_COLORS = {
	info = Color3.fromRGB(70, 130, 255),
	good = Color3.fromRGB(60, 200, 90),
	error = Color3.fromRGB(235, 70, 70),
	money = Color3.fromRGB(60, 190, 80),
	rare = Color3.fromRGB(200, 90, 255),
}

local function corner(parent: Instance, r: number?)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r or 12)
	c.Parent = parent
end

local function stroke(parent: Instance, thickness: number?, color: Color3?)
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 3
	s.Color = color or DARK
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = parent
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
	local ts = Instance.new("UIStroke")
	ts.Thickness = 2
	ts.Color = DARK
	ts.Parent = l
	l.Parent = parent
	return l
end

local function button(parent: Instance, text: string, color: Color3, size: UDim2, pos: UDim2?): TextButton
	local b = Instance.new("TextButton")
	b.Size = size
	b.Position = pos or UDim2.new()
	b.BackgroundColor3 = color
	b.AutoButtonColor = true
	b.Font = FONT
	b.TextScaled = true
	b.Text = text
	b.TextColor3 = WHITE
	corner(b)
	stroke(b)
	local ts = Instance.new("UIStroke")
	ts.Thickness = 2
	ts.Color = DARK
	ts.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	ts.Parent = b
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.12, 0)
	pad.PaddingBottom = UDim.new(0.12, 0)
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.Parent = b
	b.Parent = parent
	return b
end

local function panel(parent: Instance, size: UDim2, title: string): (Frame, TextButton)
	local f = Instance.new("Frame")
	f.Size = size
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(0.5, 0.5)
	f.BackgroundColor3 = Color3.fromRGB(255, 245, 225)
	f.Visible = false
	corner(f, 18)
	stroke(f, 4)
	f.Parent = parent
	label(f, title, UDim2.new(1, -80, 0, 44), UDim2.new(0, 16, 0, 8), Color3.fromRGB(255, 170, 40)).TextXAlignment = Enum.TextXAlignment.Left
	local close = button(f, "X", Color3.fromRGB(235, 70, 70), UDim2.fromOffset(44, 44), UDim2.new(1, -54, 0, 8))
	close.MouseButton1Click:Connect(function()
		f.Visible = false
	end)
	return f, close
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
	cashBox.Position = UDim2.new(0.5, 0, 0, 8)
	cashBox.Size = UDim2.fromOffset(240, 66)
	cashBox.BackgroundColor3 = Color3.fromRGB(60, 190, 80)
	corner(cashBox, 16)
	stroke(cashBox, 4)
	cashBox.Parent = gui
	local cashLabel = label(cashBox, "$0", UDim2.new(1, -16, 0.62, 0), UDim2.new(0, 8, 0, 2))
	local incomeLabel = label(cashBox, "+$0/s", UDim2.new(1, -16, 0.36, 0), UDim2.new(0, 8, 0.6, 0), Color3.fromRGB(230, 255, 230))

	-- Event banner (golden hour / luck)
	local banner = label(gui, "", UDim2.fromOffset(360, 30), UDim2.new(0.5, -180, 0, 80), Color3.fromRGB(255, 220, 90))
	banner.Visible = false

	-- Left menu buttons
	local menu = Instance.new("Frame")
	menu.BackgroundTransparency = 1
	menu.AnchorPoint = Vector2.new(0, 0.5)
	menu.Position = UDim2.new(0, 10, 0.5, 0)
	menu.Size = UDim2.fromOffset(120, 200)
	menu.Parent = gui
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, 10)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = menu
	local shopBtn = button(menu, "SHOP", Color3.fromRGB(255, 160, 40), UDim2.fromOffset(120, 54))
	local rebirthBtn = button(menu, "REBIRTH", Color3.fromRGB(190, 80, 255), UDim2.fromOffset(120, 54))
	local storeBtn = button(menu, "STORE", Color3.fromRGB(60, 160, 255), UDim2.fromOffset(120, 54))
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
	shopBtn.LayoutOrder, rebirthBtn.LayoutOrder, storeBtn.LayoutOrder = 1, 2, 3
	storeBtn.Visible = anyPaid

	-- Big action button (bottom right): LASSO / PULL
	local actionBtn = button(gui, "LASSO", Color3.fromRGB(255, 120, 40), UDim2.fromOffset(150, 150), UDim2.new(1, -170, 1, -340))
	local actionCorner = actionBtn:FindFirstChildOfClass("UICorner") :: UICorner
	actionCorner.CornerRadius = UDim.new(0.5, 0)
	local actionHint = label(gui, "", UDim2.fromOffset(220, 24), UDim2.new(1, -205, 1, -370), WHITE)

	-- Carry bar
	local carryFrame = Instance.new("Frame")
	carryFrame.AnchorPoint = Vector2.new(0.5, 1)
	carryFrame.Position = UDim2.new(0.5, 0, 1, -20)
	carryFrame.Size = UDim2.fromOffset(420, 56)
	carryFrame.BackgroundColor3 = Color3.fromRGB(40, 40, 60)
	carryFrame.BackgroundTransparency = 0.2
	carryFrame.Visible = false
	corner(carryFrame, 14)
	stroke(carryFrame, 3)
	carryFrame.Parent = gui
	local carryLabel = label(carryFrame, "", UDim2.new(0.68, -10, 1, -12), UDim2.new(0, 10, 0, 6))
	local releaseBtn = button(carryFrame, "Release", Color3.fromRGB(235, 70, 70), UDim2.new(0.3, 0, 1, -12), UDim2.new(0.7, -6, 0, 6))

	-- Tug minigame
	local tug = Instance.new("Frame")
	tug.AnchorPoint = Vector2.new(0.5, 0)
	tug.Position = UDim2.new(0.5, 0, 0, 120)
	tug.Size = UDim2.fromOffset(460, 120)
	tug.BackgroundColor3 = Color3.fromRGB(40, 40, 60)
	tug.BackgroundTransparency = 0.15
	tug.Visible = false
	corner(tug, 16)
	stroke(tug, 4)
	tug.Parent = gui
	local tugName = label(tug, "", UDim2.new(1, -20, 0, 32), UDim2.new(0, 10, 0, 6))
	local barBg = Instance.new("Frame")
	barBg.Position = UDim2.new(0, 14, 0, 44)
	barBg.Size = UDim2.new(1, -28, 0, 30)
	barBg.BackgroundColor3 = Color3.fromRGB(20, 20, 30)
	corner(barBg, 10)
	barBg.Parent = tug
	local barFill = Instance.new("Frame")
	barFill.Size = UDim2.fromScale(0.25, 1)
	barFill.BackgroundColor3 = Color3.fromRGB(80, 220, 100)
	corner(barFill, 10)
	barFill.Parent = barBg
	local tugHint = label(tug, "TAP / CLICK FAST!", UDim2.new(1, -20, 0, 30), UDim2.new(0, 10, 0, 82), Color3.fromRGB(255, 220, 90))

	-- Toasts
	local toasts = Instance.new("Frame")
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(0.5, 0)
	toasts.Position = UDim2.new(0.5, 0, 0, 250)
	toasts.Size = UDim2.fromOffset(520, 300)
	toasts.Parent = gui
	local tl = Instance.new("UIListLayout")
	tl.Padding = UDim.new(0, 6)
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.SortOrder = Enum.SortOrder.LayoutOrder
	tl.Parent = toasts

	-- Shop panel
	local shop = panel(gui, UDim2.fromOffset(540, 380), "SHOP")
	local shopRows = {}
	for i, name in Config.UpgradeOrder do
		local u = Config.Upgrades[name]
		local row = Instance.new("Frame")
		row.Position = UDim2.new(0, 14, 0, 60 + (i - 1) * 100)
		row.Size = UDim2.new(1, -28, 0, 90)
		row.BackgroundColor3 = Color3.fromRGB(255, 225, 180)
		corner(row, 12)
		stroke(row, 2)
		row.Parent = shop
		local title = label(row, u.Display, UDim2.new(0.62, 0, 0.4, 0), UDim2.new(0, 10, 0, 6), Color3.fromRGB(255, 140, 40))
		title.TextXAlignment = Enum.TextXAlignment.Left
		local info = label(row, "", UDim2.new(0.62, 0, 0.36, 0), UDim2.new(0, 10, 0.5, 0))
		info.TextXAlignment = Enum.TextXAlignment.Left
		local buy = button(row, "Buy", Color3.fromRGB(60, 190, 80), UDim2.new(0.33, 0, 0.75, 0), UDim2.new(0.65, 0, 0.125, 0))
		shopRows[name] = { Info = info, Buy = buy }
	end

	-- Rebirth panel
	local rebirth = panel(gui, UDim2.fromOffset(480, 320), "REBIRTH")
	local rebirthInfo = label(rebirth, "", UDim2.new(1, -40, 0.45, 0), UDim2.new(0, 20, 0, 70))
	rebirthInfo.TextWrapped = true
	local rebirthGo = button(rebirth, "REBIRTH", Color3.fromRGB(190, 80, 255), UDim2.new(0.5, 0, 0, 60), UDim2.new(0.25, 0, 1, -80))

	-- Store panel (Robux)
	local store = panel(gui, UDim2.fromOffset(460, 340), "STORE")
	local storeList = Instance.new("Frame")
	storeList.BackgroundTransparency = 1
	storeList.Position = UDim2.new(0, 20, 0, 64)
	storeList.Size = UDim2.new(1, -40, 1, -80)
	storeList.Parent = store
	local sl = Instance.new("UIListLayout")
	sl.Padding = UDim.new(0, 10)
	sl.Parent = storeList
	local storeItems = {
		{ Kind = "Pass", Key = "DoubleCash", Text = "2x Cash (forever)", Color = Color3.fromRGB(60, 190, 80) },
		{ Kind = "Pass", Key = "SuperLasso", Text = "Super Lasso +50% Power", Color = Color3.fromRGB(255, 140, 40) },
		{ Kind = "Product", Key = "LuckBoost", Text = "Luck Boost 15 min", Color = Color3.fromRGB(190, 80, 255) },
		{ Kind = "Product", Key = "CashPack", Text = "Cash Pack", Color = Color3.fromRGB(60, 160, 255) },
	}
	local storeButtons = {}
	for _, item in storeItems do
		local id = item.Kind == "Pass" and Config.GamePasses[item.Key] or Config.Products[item.Key]
		if id ~= 0 then
			local b = button(storeList, item.Text, item.Color, UDim2.new(1, 0, 0, 54))
			table.insert(storeButtons, { Button = b, Kind = item.Kind, Id = id, Key = item.Key })
		end
	end

	-- Popup
	local popup = panel(gui, UDim2.fromOffset(460, 300), "")
	local popupTitle = popup:FindFirstChildOfClass("TextLabel") :: TextLabel
	local popupBody = label(popup, "", UDim2.new(1, -40, 0.5, 0), UDim2.new(0, 20, 0, 64))
	popupBody.TextWrapped = true
	local popupOk = button(popup, "OK", Color3.fromRGB(60, 190, 80), UDim2.new(0.4, 0, 0, 56), UDim2.new(0.3, 0, 1, -72))
	local popupQueue = {}
	local function showNextPopup()
		if popup.Visible or #popupQueue == 0 then
			return
		end
		local p = table.remove(popupQueue, 1)
		popupTitle.Text = p[1]
		popupBody.Text = p[2]
		popup.Visible = true
	end
	popupOk.MouseButton1Click:Connect(function()
		popup.Visible = false
		task.defer(showNextPopup)
	end)
	popup:GetPropertyChangedSignal("Visible"):Connect(function()
		if not popup.Visible then
			task.defer(showNextPopup)
		end
	end)

	local function only(f: Frame)
		for _, other in { shop, rebirth, store, popup } do
			if other ~= f and other ~= popup then
				other.Visible = false
			end
		end
		f.Visible = not f.Visible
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
		cashLabel.Text = Util.Money(cash)
		incomeLabel.Text = "+" .. Util.Money(player:GetAttribute("Income") or 0) .. "/s"
		for name, row in shopRows do
			local u = Config.Upgrades[name]
			local lvl = player:GetAttribute(name) or u.Start
			local effect
			if name == "Power" then
				effect = "Lv " .. lvl .. "  (x" .. string.format("%.2f", Config.PowerMult(lvl)) .. " pull)"
			elseif name == "Range" then
				effect = "Lv " .. lvl .. "  (" .. Config.RangeStuds(lvl) .. " studs)"
			else
				effect = (player:GetAttribute("RanchCount") or 0) .. " / " .. lvl .. " slots used"
			end
			row.Info.Text = effect
			if lvl >= u.Max then
				row.Buy.Text = "MAX"
				row.Buy.BackgroundColor3 = Color3.fromRGB(140, 140, 140)
			else
				local cost = Config.UpgradeCost(name, lvl)
				row.Buy.Text = Util.Money(cost)
				row.Buy.BackgroundColor3 = cash >= cost and Color3.fromRGB(60, 190, 80) or Color3.fromRGB(170, 90, 90)
			end
		end
		local reb = player:GetAttribute("Rebirths") or 0
		local cost = Config.RebirthCost(reb)
		rebirthInfo.Text = string.format(
			"Rebirths: %d\nCost: %s\nReward: income x%s -> x%s forever\n(resets cash, upgrades and ranch)",
			reb, Util.Money(cost), tostring(Config.RebirthMult(reb)), tostring(Config.RebirthMult(reb + 1))
		)
		rebirthGo.BackgroundColor3 = cash >= cost and Color3.fromRGB(190, 80, 255) or Color3.fromRGB(140, 140, 140)
	end

	function api.SetBanner(text: string?)
		banner.Visible = text ~= nil and text ~= ""
		banner.Text = text or ""
	end

	function api.SetCarry(name: string?)
		if name and name ~= "" then
			carryLabel.Text = "Carrying " .. name .. " - run home!"
			carryFrame.Visible = true
		else
			carryFrame.Visible = false
		end
	end

	function api.SetAction(text: string, color: Color3, hint: string?)
		actionBtn.Text = text
		actionBtn.BackgroundColor3 = color
		actionHint.Text = hint or ""
	end

	function api.ShowTug(info: any)
		local r = Config.Rarities[info.Rarity]
		tugName.Text = (info.IsSteal and "STEALING " or "") .. info.Name .. "  [" .. info.Rarity .. "]"
		tugName.TextColor3 = r and r.Color or WHITE
		tug.Visible = true
	end

	function api.UpdateTug(progress: number)
		barFill.Size = UDim2.fromScale(math.clamp(progress / 100, 0, 1), 1)
		if progress > 70 then
			barFill.BackgroundColor3 = Color3.fromRGB(80, 220, 100)
		elseif progress > 35 then
			barFill.BackgroundColor3 = Color3.fromRGB(255, 200, 60)
		else
			barFill.BackgroundColor3 = Color3.fromRGB(235, 70, 70)
		end
	end

	function api.PunchTug()
		tugHint.Rotation = math.random(-6, 6)
		tug.Size = UDim2.fromOffset(475, 124)
		TweenService:Create(tug, TweenInfo.new(0.08), { Size = UDim2.fromOffset(460, 120) }):Play()
	end

	function api.HideTug()
		tug.Visible = false
	end

	local toastOrder = 0
	function api.Toast(text: string, kind: string?)
		toastOrder += 1
		local f = Instance.new("Frame")
		f.Size = UDim2.fromOffset(500, 40)
		f.BackgroundColor3 = KIND_COLORS[kind or "info"] or KIND_COLORS.info
		f.LayoutOrder = toastOrder
		corner(f, 10)
		stroke(f, 3)
		label(f, text, UDim2.new(1, -16, 1, -8), UDim2.new(0, 8, 0, 4))
		f.Parent = toasts
		local items = {}
		for _, c in toasts:GetChildren() do
			if c:IsA("Frame") then
				table.insert(items, c)
			end
		end
		if #items > 5 then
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

	-- scale down the fixed-size bits on small (phone) screens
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
