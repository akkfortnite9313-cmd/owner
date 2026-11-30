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
-- Brainrots. Their 3D models are designed in tools/design_creatures.py
-- (generated into CreatureModels.luau). Scale makes rarer ones bigger.
----------------------------------------------------------------------
local function rgb(r, g, b)
	return Color3.fromRGB(r, g, b)
end

Config.Creatures = {
	-- Behavior: how it acts when you try to catch it (see Config.Behaviors)
	-- Zone 1: Meme Meadow
	{ Id = "Bonkus", Name = "Bonkus", Rarity = "Common", Zone = 1, Income = 1, Scale = 1, Behavior = "normal" },
	{ Id = "PebblePete", Name = "Pebble Pete", Rarity = "Common", Zone = 1, Income = 2, Scale = 1, Behavior = "heavy" },
	{ Id = "SirQuackers", Name = "Sir Quackers", Rarity = "Common", Zone = 1, Income = 2, Scale = 1, Behavior = "flee" },
	{ Id = "Snailcopter", Name = "Snailcopter", Rarity = "Common", Zone = 1, Income = 2, Scale = 1, Behavior = "normal" },
	{ Id = "NoodleMoo", Name = "Noodle Moo", Rarity = "Common", Zone = 1, Income = 3, Scale = 1, Behavior = "heavy" },
	{ Id = "Toastoad", Name = "Toastoad", Rarity = "Rare", Zone = 1, Income = 9, Scale = 1.05, Behavior = "dodge" },
	{ Id = "Breadcat", Name = "Breadcat", Rarity = "Rare", Zone = 1, Income = 10, Scale = 1.05, Behavior = "dodge" },
	{ Id = "WobblePug", Name = "Wobble Pug", Rarity = "Rare", Zone = 1, Income = 12, Scale = 1.05, Behavior = "flee" },

	-- Zone 2: Desert of Drip
	{ Id = "Cactoni", Name = "Cactoni Spikolini", Rarity = "Rare", Zone = 2, Income = 14, Scale = 1.05, Behavior = "normal" },
	{ Id = "Sharkwich", Name = "Sharkwich", Rarity = "Rare", Zone = 2, Income = 16, Scale = 1.05, Behavior = "flee" },
	{ Id = "BobbaTurtle", Name = "Bobba Turtle", Rarity = "Rare", Zone = 2, Income = 18, Scale = 1.05, Behavior = "heavy" },
	{ Id = "LlamaDrama", Name = "Llama Drama", Rarity = "Epic", Zone = 2, Income = 45, Scale = 1.12, Behavior = "dodge" },
	{ Id = "BurritoBandito", Name = "Burrito Bandito", Rarity = "Epic", Zone = 2, Income = 55, Scale = 1.12, Behavior = "flee" },
	{ Id = "Camelamp", Name = "Camelamp", Rarity = "Epic", Zone = 2, Income = 60, Scale = 1.12, Behavior = "flee" },
	{ Id = "Chonkadillo", Name = "Chonkadillo", Rarity = "Epic", Zone = 2, Income = 70, Scale = 1.12, Behavior = "heavy" },
	{ Id = "PharaohPigeon", Name = "Pharaoh Pigeon", Rarity = "Legendary", Zone = 2, Income = 280, Scale = 1.2, Behavior = "dodge" },

	-- Zone 3: Neon Volcano
	{ Id = "GummyGolem", Name = "Gummy Golem", Rarity = "Epic", Zone = 3, Income = 85, Scale = 1.12, Behavior = "heavy" },
	{ Id = "DiscoDino", Name = "Disco Dino", Rarity = "Legendary", Zone = 3, Income = 350, Scale = 1.2, Behavior = "dodge" },
	{ Id = "LavaLobster", Name = "Lava Lobster", Rarity = "Legendary", Zone = 3, Income = 420, Scale = 1.2, Behavior = "heavy" },
	{ Id = "ToasterPhoenix", Name = "Toaster Phoenix", Rarity = "Legendary", Zone = 3, Income = 450, Scale = 1.2, Behavior = "flee" },
	{ Id = "CosmicCapybara", Name = "Cosmic Capybara", Rarity = "Mythic", Zone = 3, Income = 2000, Scale = 1.3, Behavior = "normal" },
	{ Id = "Bonkfather", Name = "The Bonkfather", Rarity = "Secret", Zone = 3, Income = 12000, Scale = 1.45, Behavior = "heavy" },

	-- Zone 4: Frosty Peaks
	{ Id = "PancakePenguin", Name = "Pancake Penguin", Rarity = "Epic", Zone = 4, Income = 120, Scale = 1.12, Behavior = "flee" },
	{ Id = "YetiSpaghetti", Name = "Yeti Spaghetti", Rarity = "Epic", Zone = 4, Income = 140, Scale = 1.12, Behavior = "heavy" },
	{ Id = "FrostieNarwhal", Name = "Frostie Narwhal", Rarity = "Legendary", Zone = 4, Income = 800, Scale = 1.2, Behavior = "dodge" },
	{ Id = "SnowglobeOwl", Name = "Snowglobe Owl", Rarity = "Legendary", Zone = 4, Income = 900, Scale = 1.2, Behavior = "dodge" },
	{ Id = "PolarPizzaBear", Name = "Polar Pizza Bear", Rarity = "Legendary", Zone = 4, Income = 1000, Scale = 1.2, Behavior = "heavy" },
	{ Id = "AuroraAxolotl", Name = "Aurora Axolotl", Rarity = "Mythic", Zone = 4, Income = 6000, Scale = 1.3, Behavior = "dodge" },
	{ Id = "Popsiclezilla", Name = "Popsiclezilla", Rarity = "Secret", Zone = 4, Income = 40000, Scale = 1.45, Behavior = "heavy" },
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
	{
		Id = 4, Name = "Frosty Peaks", ZMin = 550, ZMax = 730, Requirement = 45, MaxCreatures = 12,
		Color = rgb(225, 240, 255), Material = "Snow",
		Weights = { Epic = 40, Legendary = 40, Mythic = 16, Secret = 4 },
	},
}
Config.MapHalfWidth = 120 -- X goes from -120 to 120

----------------------------------------------------------------------
-- Catch behaviors (Config.Creatures[i].Behavior)
--   normal: wanders, standard tug
--   flee:   runs away when a player comes close, then gets tired and rests
--   heavy:  slow walker, but the tug is long and it yanks the rope back
--   dodge:  hops aside when lassoed unless it is tired (after dodging a few times)
----------------------------------------------------------------------
Config.Behaviors = {
	normal = { Icon = "", Hint = "" },
	flee = {
		Icon = "🏃", Hint = "Fast! Sneak up or chase it until it gets tired.",
		Radius = 22, -- a player this close makes it run
		SpeedMult = 2.4, -- x its normal walk speed while fleeing
		MaxSpeed = 19, -- never faster than this (players walk at 22, carry at 17)
		RunTime = 4, -- seconds of running before it gets tired
		TiredTime = 3.5, -- seconds it rests (catchable) before it can flee again
	},
	heavy = {
		Icon = "🏋️", Hint = "Heavy! Long tug and it pulls back.",
		SpeedMult = 0.7,
		GainMult = 0.75, -- progress per tap
		DecayMult = 0.85,
		YankEvery = { 2.2, 4 }, -- seconds between yanks (random in range)
		YankAmount = 12, -- progress lost per yank
	},
	dodge = {
		Icon = "💨", Hint = "Dodgy! Throw when it is tired (💦).",
		Chance = 0.65, -- chance to dodge a throw while not tired
		HopDistance = 7,
		DodgesUntilTired = 2,
		TiredTime = 3,
	},
}

----------------------------------------------------------------------
-- Evolution: brainrots on your ranch grow and can evolve into a Mega form
----------------------------------------------------------------------
Config.Evolution = {
	-- seconds on the ranch until it can evolve (keeps growing while you are offline)
	TimeByRarity = { Common = 300, Rare = 600, Epic = 1200, Legendary = 2400, Mythic = 4800, Secret = 9600 },
	MegaIncomeMult = 3,
	MegaScale = 1.25,
	MegaSellMult = 3,
}

----------------------------------------------------------------------
-- Collection index: discover every brainrot of a zone to claim a reward
----------------------------------------------------------------------
Config.IndexRewards = {
	[1] = { Cash = 1000, IncomeBonus = 0.1 },
	[2] = { Cash = 25000, IncomeBonus = 0.1 },
	[3] = { Cash = 500000, IncomeBonus = 0.1 },
	[4] = { Cash = 10000000, IncomeBonus = 0.1 },
}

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
