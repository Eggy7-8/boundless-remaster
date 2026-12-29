// The ROM's effect numbers of moves, by what they do; Boundless's own moves mostly have none and go by their own number
#pragma once

namespace Fx
{
enum : int
{
	Explode = 7, DreamEater = 8, Haze = 25, Rampage = 27, Spare = 101, LightScreen = 35, AnyStatus = 36, Rest = 37, OneHit = 38, WindUp = 39, Halve = 40, Fixed40 = 41, Crash = 45, Mist = 46, FocusEnergy = 47,
	Reflect = 65, Paralyze = 67, SkyAttack = 75, Recharge = 80, LeechSeed = 84, Splash = 85, ByLevel = 87, Psywave = 88, Counter = 89, PainSplit = 91, Flail = 99, Spite = 100, HealBell = 102, TripleKick = 104, Trap = 106,
	Nightmare = 107, Minimize = 108, Curse = 109, Spikes = 112, Foresight = 113, Sandstorm = 115, FuryCutter = 119, Attract = 120, Safeguard = 124, Magnitude = 126, RapidSpin = 129, Fixed20 = 130, Return = 121, Frustration = 123, WeatherHeal = 132, HiddenPower = 135, RainDance = 136, SunnyDay = 137,
	BellyDrum = 142, PsychUp = 143, MirrorCoat = 144, WindUpBoost = 145, Stomp = 150, Solar = 151, Thunder = 152, FakeOut = 158, Hail = 164, Memento = 168, Facade = 169, SmellingSalt = 171, Charge = 174, HelpingHand = 176, RolePlay = 178, Ingrain = 181,
	Revenge = 185, BrickBreak = 186, Yawn = 187, Endeavor = 189, HighHP = 190, SkillSwap = 191, Refresh = 193, WeightPower = 196, MudSport = 201, WeatherBall = 203, WaterSport = 210, WakeUpSlap = 217, Gyro = 219, Brine = 221, Tailwind = 225,
	MetalBurst = 227, Payback = 230, Assurance = 231, TrumpCard = 235, TargetHP = 237, GastroAcid = 239, LuckyChant = 240, Copycat = 242, PowerSwap = 243, GuardSwap = 244, Punishment = 245, WorrySeed = 247, SuckerPunch = 248, ToxicSpikes = 249,
	HeartSwap = 250, AquaRing = 251, MagnetRise = 252, Defog = 258, Blizzard = 260, Rocks = 266, Psyshock = 282, Venoshock = 283, Autotomize = 284, Geomancy = 290, Heavy = 291, Synchronoise = 292, ElectroBall = 293, Soak = 294, FoulPlay = 297,
	SimpleBeam = 298, Entrainment = 299, ChipAway = 303, ClearSmog = 304, StoredPower = 305, ShellSmash = 308, HealPulse = 309, Hex = 310, Growth = 316, Acrobatics = 317, ReflectType = 318, FinalGambit = 320, FreezeShock = 331, IceBurn = 332, Hurricane = 337
};
}

namespace No
{
enum : int
{
	Struggle = 165, Captivate = 445, PartingShot = 575, TidyUp = 882, BellyDrum = 187, SheerCold = 329, SecretPower = 290, StickyWeb = 564, FellStinger = 565, FreezeDry = 573, ThousandWaves = 615, FirstImpression = 660, SpiritShackle = 662, SparklingAria = 664, RevelationDance = 686, AuroraVeil = 694,
	SunsteelStrike = 713, MoongeistBeam = 714, MindBlown = 720, PhotonGeyser = 722, NoRetreat = 748, BoltBeak = 754, FishiousRend = 755, ClangorousSoul = 775, BodyPress = 776, SteelBeam = 796, MeteorBeam = 800, Poltergeist = 809, JungleHealing = 816,
	DireClaw = 827, StoneAxe = 830, Chloroblast = 835, BarbBarrage = 839, InfernalParade = 844, CeaselessEdge = 845, LastRespects = 854, MortalSpin = 866, FilletAway = 868, CollisionCourse = 878, ElectroDrift = 879, MatchaGotcha = 902, ElectroShot = 905, HardPress = 912
};
}

inline int Scale(int64 Value, int Factor) { return (Value * Factor + 2047) / 4096; } // a sum times a factor, 4096 being one, as the ROM rounds it
struct FFactor { int By = 4096; void Mul(int F) { By = (int64(By) * F + 2048) >> 12; } }; // several of them
template<int N> bool OneOf(int What, const int (&List)[N]) { for (int V : List) if (V == What) return true; return false; }
