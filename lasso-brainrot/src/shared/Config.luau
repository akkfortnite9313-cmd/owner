-- All game balance lives here. Change numbers here to tune the game.
local Config = {}

Config.GameName = "Lasso a Brainrot"

----------------------------------------------------------------------
-- Rarities
----------------------------------------------------------------------
Config.RarityOrder = { "Common", "Rare", "Epic", "Legendary", "Mythic", "Secret" }

Config.Rarities = {
	Common = { Order = 1, Color = Color3.fromRGB(210, 210, 210), Toughness = 1, Speed = 6 },
	Rare = { Order = 2, Color = Color3.fromRGB(80, 160, 255), Toughness = 1.8, Speed = 7 },
	Epic = { Order = 3, Color = Color3.fromRGB(185, 95, 255), Toughness = 3, Speed = 8 },
	Legendary = { Order = 4, Color = Color3.fromRGB(255, 190, 40), Toughness = 5, Speed = 9 },
	Mythic = { Order = 5, Color = Color3.fromRGB(255, 70, 120), Toughness = 8, Speed = 10 },
	Secret = { Order = 6, Color = Color3.fromRGB(255, 255, 255), Toughness = 12, Speed = 11 },
}

----------------------------------------------------------------------
-- Mutations (rolled when a brainrot spawns; multiply income)
----------------------------------------------------------------------
Config.Mutations = {
	-- checked top to bottom
	{ Name = "Rainbow", Mult = 8, Chance = 0.005, Color = Color3.fromRGB(255, 90, 200) },
	{ Name = "Diamond", Mult = 4, Chance = 0.02, Color = Color3.fromRGB(120, 230, 255) },
	{ Name = "Gold", Mult = 2, Chance = 0.08, Color = Color3.fromRGB(255, 200, 40) },
}
Config.MutationByName = {}
for _, m in Config.Mutations do
	Config.MutationByName[m.Name] = m
end

function Config.RollMutation(luck: number): string
	for _, m in Config.Mutations do
		if math.random() < m.Chance * luck then
			return m.Name
		end
	end
	return "Normal"
end

function Config.MutationMult(name: string?): number
	local m = name and Config.MutationByName[name]
	return m and m.Mult or 1
end

----------------------------------------------------------------------
-- Brainrots
-- Shape: blob | quad | bird | tall
-- Accessories: tophat, sunglasses, crown, sombrero, toast, horns, halo, cone, fin, propeller
----------------------------------------------------------------------
local function rgb(r, g, b)
	return Color3.fromRGB(r, g, b)
end

Config.Creatures = {
	-- Zone 1: Meme Meadow
	{ Id = "Bonkus", Name = "Bonkus", Rarity = "Common", Zone = 1, Income = 1, Shape = "blob", Color = rgb(255, 220, 60), Accent = rgb(255, 150, 40), Scale = 0.9, Accessories = {} },
	{ Id = "PebblePete", Name = "Pebble Pete", Rarity = "Common", Zone = 1, Income = 2, Shape = "blob", Color = rgb(150, 150, 160), Accent = rgb(90, 90, 100), Scale = 0.8, Accessories = { "tophat" } },
	{ Id = "SirQuackers", Name = "Sir Quackers", Rarity = "Common", Zone = 1, Income = 2, Shape = "bird", Color = rgb(250, 250, 250), Accent = rgb(255, 150, 30), Scale = 0.8, Accessories = { "cone" } },
	{ Id = "NoodleMoo", Name = "Noodle Moo", Rarity = "Common", Zone = 1, Income = 3, Shape = "quad", Color = rgb(245, 245, 245), Accent = rgb(40, 40, 40), Scale = 0.9, Accessories = { "horns" } },
	{ Id = "Toastoad", Name = "Toastoad", Rarity = "Rare", Zone = 1, Income = 9, Shape = "blob", Color = rgb(90, 200, 90), Accent = rgb(40, 130, 50), Scale = 1, Accessories = { "toast" } },
	{ Id = "WobblePug", Name = "Wobble Pug", Rarity = "Rare", Zone = 1, Income = 12, Shape = "quad", Color = rgb(220, 180, 120), Accent = rgb(90, 60, 40), Scale = 0.85, Accessories = { "propeller" } },

	-- Zone 2: Desert of Drip
	{ Id = "Cactoni", Name = "Cactoni Spikolini", Rarity = "Rare", Zone = 2, Income = 14, Shape = "tall", Color = rgb(60, 170, 80), Accent = rgb(255, 120, 170), Scale = 1, Accessories = { "sombrero" } },
	{ Id = "Sharkwich", Name = "Sharkwich", Rarity = "Rare", Zone = 2, Income = 16, Shape = "blob", Color = rgb(90, 140, 220), Accent = rgb(230, 230, 240), Scale = 1, Accessories = { "fin" } },
	{ Id = "LlamaDrama", Name = "Llama Drama", Rarity = "Epic", Zone = 2, Income = 45, Shape = "quad", Color = rgb(250, 235, 200), Accent = rgb(200, 150, 100), Scale = 1.1, Accessories = { "sunglasses" } },
	{ Id = "BurritoBandito", Name = "Burrito Bandito", Rarity = "Epic", Zone = 2, Income = 55, Shape = "tall", Color = rgb(235, 170, 80), Accent = rgb(200, 60, 40), Scale = 1.05, Accessories = { "sombrero", "sunglasses" } },
	{ Id = "Chonkadillo", Name = "Chonkadillo", Rarity = "Epic", Zone = 2, Income = 70, Shape = "blob", Color = rgb(150, 110, 80), Accent = rgb(100, 70, 50), Scale = 1.25, Accessories = { "propeller" } },
	{ Id = "PharaohPigeon", Name = "Pharaoh Pigeon", Rarity = "Legendary", Zone = 2, Income = 280, Shape = "bird", Color = rgb(120, 120, 140), Accent = rgb(255, 200, 40), Scale = 1.2, Accessories = { "crown" } },

	-- Zone 3: Neon Volcano
	{ Id = "GummyGolem", Name = "Gummy Golem", Rarity = "Epic", Zone = 3, Income = 85, Shape = "tall", Color = rgb(255, 90, 160), Accent = rgb(255, 200, 230), Scale = 1.2, Accessories = { "horns" }, Material = "Glass", Transparency = 0.25 },
	{ Id = "DiscoDino", Name = "Disco Dino", Rarity = "Legendary", Zone = 3, Income = 350, Shape = "quad", Color = rgb(150, 70, 230), Accent = rgb(60, 255, 200), Scale = 1.3, Accessories = { "sunglasses" } },
	{ Id = "LavaLobster", Name = "Lava Lobster", Rarity = "Legendary", Zone = 3, Income = 420, Shape = "blob", Color = rgb(230, 60, 40), Accent = rgb(255, 170, 40), Scale = 1.2, Accessories = { "horns", "sunglasses" } },
	{ Id = "CosmicCapybara", Name = "Cosmic Capybara", Rarity = "Mythic", Zone = 3, Income = 2000, Shape = "quad", Color = rgb(40, 40, 110), Accent = rgb(140, 220, 255), Scale = 1.4, Accessories = { "halo" }, Glow = true },
	{ Id = "Bonkfather", Name = "The Bonkfather", Rarity = "Secret", Zone = 3, Income = 12000, Shape = "blob", Color = rgb(25, 25, 25), Accent = rgb(200, 20, 30), Scale = 1.7, Accessories = { "tophat", "sunglasses" }, Glow = true },
}

Config.CreatureById = {}
for _, c in Config.Creatures do
	Config.CreatureById[c.Id] = c
end

----------------------------------------------------------------------
-- Zones (wild areas). Z ranges are laid out in a row going +Z from the ranches.
----------------------------------------------------------------------
Config.Zones = {
	{
		Id = 1, Name = "Meme Meadow", ZMin = 10, ZMax = 190, Requirement = 1, MaxCreatures = 18,
		Color = rgb(110, 200, 90), Material = "Grass",
		Weights = { Common = 82, Rare = 18 },
	},
	{
		Id = 2, Name = "Desert of Drip", ZMin = 190, ZMax = 370, Requirement = 10, MaxCreatures = 14,
		Color = rgb(235, 205, 130), Material = "Sand",
		Weights = { Rare = 55, Epic = 38, Legendary = 7 },
	},
	{
		Id = 3, Name = "Neon Volcano", ZMin = 370, ZMax = 550, Requirement = 25, MaxCreatures = 12,
		Color = rgb(60, 40, 80), Material = "Slate",
		Weights = { Epic = 48, Legendary = 37, Mythic = 13, Secret = 2 },
	},
}
Config.MapHalfWidth = 120 -- X goes from -120 to 120

----------------------------------------------------------------------
-- Upgrades
----------------------------------------------------------------------
Config.UpgradeOrder = { "Power", "Range", "Slots" }
Config.Upgrades = {
	Power = { Display = "Lasso Power", Desc = "Pull stronger brainrots faster", Start = 1, Max = 100, BaseCost = 25, Growth = 1.28 },
	Range = { Display = "Lasso Range", Desc = "Throw your lasso further", Start = 1, Max = 20, BaseCost = 40, Growth = 1.55 },
	Slots = { Display = "Ranch Slots", Desc = "Keep more brainrots at home", Start = 6, Max = 20, BaseCost = 150, Growth = 1.8 },
}

function Config.UpgradeCost(name: string, level: number): number
	local u = Config.Upgrades[name]
	return math.floor(u.BaseCost * u.Growth ^ (level - u.Start))
end

function Config.RangeStuds(level: number): number
	return 28 + (level - 1) * 4
end

function Config.PowerMult(level: number, superLasso: boolean?): number
	local m = 1 + (level - 1) * 0.15
	if superLasso then
		m *= 1.5
	end
	return m
end

----------------------------------------------------------------------
-- Rebirth
----------------------------------------------------------------------
function Config.RebirthCost(rebirths: number): number
	return math.floor(50000 * 3 ^ rebirths)
end

function Config.RebirthMult(rebirths: number): number
	return 1 + 0.5 * rebirths
end

----------------------------------------------------------------------
-- Lasso tug-of-war
----------------------------------------------------------------------
Config.Tug = {
	StartProgress = 25,
	BaseGain = 8, -- progress per tap at power 1 vs a Common
	BaseDecay = 10, -- progress lost per second vs a Common
	MinGain = 1.5,
	MaxGain = 25,
	MaxTapsPerSecond = 12, -- anti-cheat limit
	HumanTapsPerSecond = 6, -- used to tell the player "too strong"
	Timeout = 25,
	StealToughnessMult = 0.6, -- stealing from a running player is easier
	BreakDistanceMult = 1.6, -- walk this far (x range) and the rope snaps
}

function Config.TugParams(powerMult: number, rarity: string, isSteal: boolean): (number, number)
	local tough = Config.Rarities[rarity].Toughness
	if isSteal then
		tough *= Config.Tug.StealToughnessMult
	end
	local gain = math.clamp(Config.Tug.BaseGain * powerMult / tough, Config.Tug.MinGain, Config.Tug.MaxGain)
	local decay = Config.Tug.BaseDecay * math.sqrt(tough)
	return gain, decay
end

-- Is this tug doable by a normal human tapping?
function Config.TugDoable(gain: number, decay: number): boolean
	return gain * Config.Tug.HumanTapsPerSecond - decay >= 3
end

----------------------------------------------------------------------
-- Economy / misc
----------------------------------------------------------------------
Config.SellMultiplier = 20 -- sell price = income per second * this
Config.OfflineRate = 0.5 -- earn 50% of income while offline
Config.OfflineCapSeconds = 8 * 3600
Config.WalkSpeed = 22
Config.CarrySpeed = 17
Config.StealCooldown = 4

Config.GoldenHour = { Interval = 600, Duration = 90, Luck = 3 }

Config.LuckBoostSeconds = 15 * 60
Config.LuckBoostMult = 3

----------------------------------------------------------------------
-- Monetization. Create these on create.roblox.com and paste the IDs.
-- 0 = disabled (button hidden).
----------------------------------------------------------------------
Config.GamePasses = {
	DoubleCash = 0, -- 2x cash forever
	SuperLasso = 0, -- +50% lasso power forever
}
Config.Products = {
	LuckBoost = 0, -- 15 min of 3x mutation luck on catches
	CashPack = 0, -- instant cash (10 minutes of income, min 5,000)
}

return Config
