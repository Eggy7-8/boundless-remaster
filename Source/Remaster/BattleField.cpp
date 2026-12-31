// The field of a battle: weather, screens and what is strewn on the ground; and what goes into a hit. The numbers come from the ROM's own code: notes/helpers/abilities/README.md
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
enum { Normal, Fighting, Flying, Poison, Ground, Rock, Bug, Ghost, Steel, Fire, Water, Grass, Electric, Psychic, Ice, Dragon, Dark, Fairy };
const TCHAR* const SideWords[] = { TEXT("reflect"), TEXT("light_screen"), TEXT("aurora"), TEXT("mist"), TEXT("safeguard"), TEXT("tailwind"), TEXT("lucky"), TEXT("rainbow"), TEXT("fire_sea"), TEXT("swamp") }; // as FBattle::ESide
constexpr int HEAT_ROCK = 284, DAMP_ROCK = 285, SMOOTH_ROCK = 283, ICY_ROCK = 282, LIGHT_CLAY = 269;
}

ECombatWeather FBattle::Weather()
{
	for (int Who : All()) if (!Down(Who) && Any(Who, { TEXT("Cloud Nine"), TEXT("Air Lock"), TEXT("Canopy") })) return ECombatWeather::Clear;
	return Sky;
}

bool FBattle::SetWeather(ECombatWeather What, int Long) // 0: for good
{
	if (Sky == What && (Long || !SkyTurns)) return false;
	const ECombatWeather Was = Sky; Sky = What; SkyTurns = Long; Shows.Add({ EShow::Weather, 0, (int)What });
	Say(Dex.Said[FString::Printf(TEXT("%s%d"), What == ECombatWeather::Clear ? TEXT("clear") : TEXT("sky"), int(What == ECombatWeather::Clear ? Was : What))]); return true;
}

bool FBattle::Grounded(int Who)
{
	if (Rooms[Heavy] || Vol[Who].bRooted || Vol[Who].bFelled || Holds(Who, 278)) return true; // the last: Iron Ball
	return !Vol[Who].Floats && (!KindsType(Who, Flying) && !Guards(Who, { TEXT("Levitate"), TEXT("Eelevate") }) && !HoldsNamed(Who, TEXT("Air Balloon")) && !Vol[Who].Rise);
}

bool FBattle::Falls(int Who)
{
	FVolatile& B = Vol[Who]; const bool bAir = Away(Who) == EAway::Air, bWas = bAir || B.Rise || B.Floats; B.Rise = B.Floats = 0;
	if (bAir) { B.Locked = 0; B.bReady = false; Pending[Who] = 0; Drop(Who); Shows.Add({ EShow::Hide, Who, 0 }); } // its move is lost
	return bWas;
}

FBattle::ELand FBattle::LandOf(int Number) { return Number == No::ElectricTerrain ? ELand::Electric : Number == No::GrassyTerrain ? ELand::Grassy : Number == No::MistyTerrain ? ELand::Misty : ELand::Psychic; }

bool FBattle::SetLand(ELand What, int Who)
{
	if (Land == What) return false; const ELand Was = Land; Land = What; LandTurns = HoldsNamed(Who, TEXT("Terrain Extender")) ? 8 : 5;
	Say(Dex.Said[FString::Printf(TEXT("%s%d"), What == ELand::None ? TEXT("no_land") : TEXT("land"), int(What == ELand::None ? Was : What))]); for (int W : All()) if (!Down(W)) { Blend(W); Tends(W); } return true;
}

void FBattle::Blend(int Who) // Mimicry
{
	const int Of[] = { -1, Electric, Grass, Fairy, Psychic }; const int To = Of[(int)Land]; int (&T)[2] = Vol[Who].Types; if (!Has(Who, TEXT("Mimicry")) || T[0] == To) return;
	T[0] = T[1] = To; Tell(Who); Both(TEXT("type"), Who, Dex.Types[To < 0 ? Types(Who)[0] : To]);
}

bool FBattle::LandKeeps(int Who, EStatus S) { return ((Land == ELand::Misty && S != EStatus::Well) || (Land == ELand::Electric && S == EStatus::Asleep)) && Stands(Who); }

bool FBattle::LayWeb(int Who) { if (Sides[Who].bWeb) return false; Sides[Who].bWeb = true; Both(TEXT("web"), Who); return true; }
bool FBattle::LayRocks(int Who) { if (Sides[Who].bRocks) return false; Sides[Who].bRocks = true; Both(TEXT("rocks"), Who); return true; }
bool FBattle::LaySpikes(int Who) { if (Sides[Who].Spikes > 2) return false; Sides[Who].Spikes++; Both(TEXT("spikes"), Who); return true; }
bool FBattle::LayPoison(int Who) { if (Sides[Who].PoisonSpikes > 1) return false; Sides[Who].PoisonSpikes++; Both(TEXT("poison_spikes"), Who); return true; }

void FBattle::ClearSide(int Who, bool bHazards, bool bScreens)
{
	FSideField& S = Sides[Who];
	if (bScreens) for (int i : { Reflect, LightScreen, AuroraVeil, Mist, Safeguard }) if (S.Time[i]) { S.Time[i] = 0; Both(*(FString(TEXT("no_")) + SideWords[i]), Who); }
	if (!bHazards) return;
	if (S.Spikes) Both(TEXT("no_spikes"), Who); if (S.PoisonSpikes) Both(TEXT("no_poison_spikes"), Who); if (S.bRocks) Both(TEXT("no_rocks"), Who); if (S.bWeb) Both(TEXT("no_web"), Who);
	S.Spikes = S.PoisonSpikes = 0; S.bRocks = S.bWeb = false;
}

// ---- moves that do something of their own ----

bool FBattle::Fails(int Who, const FMove& V) // of what Special does, and of attacks that need something
{
	const int Foe = Facing(Who); const FMon& M = Mon(Who); const FVolatile& Mine = Vol[Who]; const FVolatile& Its = Vol[Foe]; const auto Up = [&](ESide S) { return Sides[Who].Time[S] > 0; };
	const auto Worst = [&](int Side, std::initializer_list<int> Stats, int At) { for (int S : Stats) if (Stage[Side][S] != At) return false; return true; };
	switch (V.Effect)
	{
	case Fx::FollowMe: return Mate(Who) < 0;
	case Fx::HelpingHand: return Mate(Who) < 0 || !Pending[Foe] || Its.bHelped;
	case Fx::AfterYou: case Fx::Quash: return !Queue.Contains(Foe);
	case Fx::AllySwitch: return Mate(Who) < 0 || (Who & 1 ? Trainer2 : Partner) > 0;
	case Fx::RainDance: return Sky == ECombatWeather::Rain;
	case Fx::SunnyDay: return Sky == ECombatWeather::Sun;
	case Fx::Sandstorm: return Sky == ECombatWeather::Sand;
	case Fx::Hail: return Sky == ECombatWeather::Hail;
	case Fx::Reflect: return V.Number == No::AuroraVeil ? Up(AuroraVeil) || Weather() != ECombatWeather::Hail : Up(Reflect);
	case Fx::LightScreen: return Up(LightScreen);
	case Fx::Mist: return Up(Mist);
	case Fx::Safeguard: return Up(Safeguard);
	case Fx::Tailwind: return Up(Tailwind);
	case Fx::LuckyChant: return Up(LuckyChant);
	case Fx::Spikes: return Sides[Foe].Spikes > 2;
	case Fx::ToxicSpikes: return Sides[Foe].PoisonSpikes > 1;
	case Fx::Rocks: return V.Number == No::StickyWeb ? Sides[Foe].bWeb : Sides[Foe].bRocks;
	case Fx::WeatherHeal: return Sated(Who);
	case Fx::Rest: return Sated(Who) || Sleeps(Who) || StopsStatus(Who, EStatus::Asleep);
	case Fx::BellyDrum:
		return V.Number == No::NoRetreat ? Mine.bStays : M.Now <= Dex.Most(M) / (V.Number == No::ClangorousSoul ? 3 : 2) || (V.Number == No::BellyDrum ? Stage[Who][ATTACK] > 5 : V.Number == No::FilletAway ? Worst(Who, { ATTACK, SPATTACK, SPEED }, 6) : Worst(Who, { ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED }, 6));
	case Fx::ShellSmash: return Worst(Who, { ATTACK, SPATTACK, SPEED }, 6) && Worst(Who, { DEFENSE, SPDEFENSE }, -6);
	case Fx::Refresh: return M.Status != EStatus::Burned && M.Status != EStatus::Poisoned && M.Status != EStatus::Paralyzed;
	case Fx::HealPulse: return Sated(Foe);
	case Fx::Nightmare: return !Sleeps(Foe) || Its.bNightmare;
	case Fx::Curse: return KindsType(Who, Ghost) ? Its.bCursed : Worst(Who, { ATTACK, DEFENSE }, 6) && Stage[Who][SPEED] == -6;
	case Fx::Ingrain: return Mine.bRooted;
	case Fx::AquaRing: return Mine.bRinged;
	case Fx::MagnetRise: return Mine.Rise || Mine.bRooted;
	case Fx::Attract: return !Loves(Foe, true);
	case Fx::Trap: return Its.bHeld || KindsType(Foe, Ghost);
	case Fx::Soak: return Types(Foe)[0] == Water && Types(Foe)[1] == Water;
	case Fx::ReflectType: return Types(Who)[0] == Types(Foe)[0] && Types(Who)[1] == Types(Foe)[1];
	case Fx::GastroAcid: return !Ability(Foe) || Fast(Dex.Abilities[Ability(Foe)]);
	case Fx::WorrySeed: return Any(Foe, { TEXT("Insomnia"), TEXT("Truant") }) || Fast(Dex.Abilities[Ability(Foe)]);
	case Fx::SimpleBeam: return Any(Foe, { TEXT("Simple"), TEXT("Truant") }) || Fast(Dex.Abilities[Ability(Foe)]);
	case Fx::Entrainment: return Ability(Who) == Ability(Foe) || Has(Foe, TEXT("Truant")) || Has(Who, TEXT("Trace")) || Fast(Dex.Abilities[Ability(Foe)]) || Fast(Dex.Abilities[Ability(Who)]);
	case Fx::RolePlay: return Ability(Who) == Ability(Foe) || Any(Foe, { TEXT("Trace"), TEXT("Wonder Guard") }) || Fast(Dex.Abilities[Ability(Foe)]) || Fast(Dex.Abilities[Ability(Who)]);
	case Fx::SkillSwap: return Has(Who, TEXT("Wonder Guard")) || Has(Foe, TEXT("Wonder Guard")) || Fast(Dex.Abilities[Ability(Foe)]) || Fast(Dex.Abilities[Ability(Who)]);
	// attacks
	case Fx::DreamEater: return !Sleeps(Foe);
	case Fx::Snore: return !Sleeps(Who);
	case Fx::FakeOut: return Mine.Acts > 1;
	case Fx::SuckerPunch: return !Pending[Foe] || !Dex.Moves[Pending[Foe]].Category;
	case Fx::Synchronoise: return !KindsType(Foe, Types(Who)[0]) && !KindsType(Foe, Types(Who)[1]);
	}
	switch (V.Number)
	{
	case No::FirstImpression: return Mine.Acts > 1;
	case No::Captivate: return M.Gender > 1 || Mon(Foe).Gender > 1 || M.Gender == Mon(Foe).Gender || Guards(Foe, { TEXT("Oblivious") });
	case No::Poltergeist: return !Mon(Foe).Item;
	case No::JungleHealing: return Full(Who) && M.Status == EStatus::Well && (Mate(Who) < 0 || (Full(Who ^ 2) && Mon(Who ^ 2).Status == EStatus::Well));
	}
	return Refuses(Who, V);
}

bool FBattle::Special(int Who, const FMove& V) // false: the plain rules of Execute go on
{
	const int Foe = Facing(Who); FMon& M = Mon(Who); FVolatile& Mine = Vol[Who]; FVolatile& Its = Vol[Foe];
	const auto Raise = [&](std::initializer_list<int> Stats, int By) { for (int S : Stats) Change(Who, S, By, false, true); return true; };
	const auto Sky5 = [&](ECombatWeather W, int Rock) { return SetWeather(W, Holds(Who, Rock) ? 8 : 5); };
	const auto Screen = [&](ESide S) { Sides[Who].Time[S] = S == Tailwind ? 4 : S <= AuroraVeil && Holds(Who, LIGHT_CLAY) ? 8 : 5; Both(SideWords[S], Who); if (S == Tailwind && Has(Who, TEXT("Wind Rider"))) { Tell(Who); Change(Who, ATTACK, 1, false, true); } if (S == Tailwind && Has(Who, TEXT("Wind Power"))) { Mine.bCharged = true; Both(TEXT("charging"), Who); } return true; };
	const auto Swap = [&](std::initializer_list<int> Stats, const TCHAR* Words) { for (int S : Stats) ::Swap(Stage[Who][S], Stage[Foe][S]); Both(Words, Who); return true; };
	switch (V.Effect)
	{
	case Fx::RainDance: return Sky5(ECombatWeather::Rain, DAMP_ROCK);
	case Fx::SunnyDay: return Sky5(ECombatWeather::Sun, HEAT_ROCK);
	case Fx::Sandstorm: return Sky5(ECombatWeather::Sand, SMOOTH_ROCK);
	case Fx::Hail: return Sky5(ECombatWeather::Hail, ICY_ROCK);
	case Fx::Reflect: return Screen(V.Number == No::AuroraVeil ? AuroraVeil : Reflect);
	case Fx::LightScreen: return Screen(LightScreen);
	case Fx::Mist: return Screen(Mist);
	case Fx::Safeguard: return Screen(Safeguard);
	case Fx::Tailwind: return Screen(Tailwind);
	case Fx::LuckyChant: return Screen(LuckyChant);
	case Fx::Spikes: return LaySpikes(Foe);
	case Fx::ToxicSpikes: return LayPoison(Foe);
	case Fx::Rocks: return V.Number == No::StickyWeb ? LayWeb(Foe) : LayRocks(Foe);
	case Fx::Defog: Change(Foe, EVASION, -1, true, true); ClearSide(Foe, true, true); return true; // the other side only, as in this ROM
	case Fx::Haze: FMemory::Memzero(Stage); Say(Dex.Said[TEXT("haze")]); return true;
	case Fx::WeatherHeal:
	{
		const ECombatWeather W = Weather(); Restore(Who, Scale(Dex.Most(M), W == ECombatWeather::Sun ? 2732 : W == ECombatWeather::Clear ? 2048 : 1024)); Both(TEXT("restored"), Who); return true;
	}
	case Fx::Rest: Ill(Who, EStatus::Asleep); M.Sleep = M.SleepFirst = 3; Restore(Who, Dex.Most(M)); Both(TEXT("slept"), Who); return true;
	case Fx::BellyDrum:
		if (V.Number == No::NoRetreat) { Mine.bStays = true; Change(Who, 8, 1, false, true); Both(TEXT("trapped_self"), Who); return true; }
		Hurt(Who, Part(Who, V.Number == No::ClangorousSoul ? 3 : 2));
		if (V.Number == No::BellyDrum) { Stage[Who][ATTACK] = 6; Shows.Add({ EShow::Stat, Who, 1 }); Both(TEXT("drum"), Who); }
		else if (V.Number == No::ClangorousSoul) Change(Who, 8, 1, false, true); else Raise({ ATTACK, SPATTACK, SPEED }, 2);
		Eat(Who); return true;
	case Fx::ShellSmash: Raise({ DEFENSE, SPDEFENSE }, -1); return Raise({ ATTACK, SPATTACK, SPEED }, 2);
	case Fx::Refresh: Ill(Who, EStatus::Well); Both(TEXT("normal"), Who); return true;
	case Fx::HealPulse: Restore(Foe, Scale(Dex.Most(Mon(Foe)), Has(Who, TEXT("Mega Launcher")) ? 3072 : 2048)); Both(TEXT("restored"), Foe); return true;
	case Fx::Nightmare: Its.bNightmare = true; Both(TEXT("nightmare"), Foe); return true;
	case Fx::Curse:
		if (!KindsType(Who, Ghost)) { Change(Who, SPEED, -1, false, true); return Raise({ ATTACK, DEFENSE }, 1); }
		Its.bCursed = true; Say(Dex.Both[TEXT("cursed")][Side(Foe)], { Dex.Name(M), Dex.Name(Mon(Foe)) }); Hurt(Who, Part(Who, 2)); if (!Down(Who)) Eat(Who); return true;
	case Fx::Ingrain: Mine.bRooted = true; Both(TEXT("roots"), Who); return true;
	case Fx::AquaRing: Mine.bRinged = true; Both(TEXT("ringed"), Who); return true;
	case Fx::MagnetRise: Mine.Rise = 5; Both(TEXT("rises"), Who); return true;
	case Fx::Attract: return Loves(Foe);
	case Fx::Trap: Its.bHeld = true; Its.Bond[ByHold] = Who; Both(TEXT("no_escape"), Foe); return true;
	case Fx::Charge: Mine.bCharged = true; Both(TEXT("charging"), Who); return Raise({ SPDEFENSE }, 1);
	case Fx::Minimize: Mine.bSmall = true; return false;
	case Fx::Autotomize: if (Stage[Who][SPEED] < 6) { Raise({ SPEED }, 2); Mine.bNimble = true; Both(TEXT("nimble"), Who); return true; } return false;
	case Fx::Memento:
	{
		const bool bShot = V.Number == No::PartingShot; int Sum = 0; for (int S : { ATTACK, SPATTACK }) { const int Was = Stage[Foe][S]; Change(Foe, S, bShot ? -1 : -2, true, true); Sum += Was != Stage[Foe][S]; }
		if (!bShot) Hurt(Who, M.Now); else if (Sum || Has(Foe, TEXT("Mirror Armor"))) Pivots(Who); return true;
	}
	case Fx::PainSplit:
	{
		const int Half = (M.Now + Mon(Foe).Now) / 2; for (int W : { Who, Foe }) { Mon(W).Now = FMath::Clamp(Half, 1, Dex.Most(Mon(W))); Shows.Add({ EShow::Hp, W, Mon(W).Now }); }
		Say(Dex.Said[TEXT("pain")]); return true;
	}
	case Fx::PsychUp: FMemory::Memcpy(Stage[Who], Stage[Foe], sizeof(Stage[Who])); Mine.bFocused = Its.bFocused; Both(TEXT("copied"), Who, Dex.Name(Mon(Foe))); return true;
	case Fx::HeartSwap: return Swap({ ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED, ACCURACY, EVASION }, TEXT("swap_all"));
	case Fx::PowerSwap: return Swap({ ATTACK, SPATTACK }, TEXT("swap_attack"));
	case Fx::GuardSwap: return Swap({ DEFENSE, SPDEFENSE }, TEXT("swap_defense"));
	case Fx::Soak: Its.Types[0] = Its.Types[1] = Water; Both(TEXT("type"), Foe, Dex.Types[Water]); return true;
	case Fx::ReflectType: { const int A = Types(Foe)[0], B = Types(Foe)[1]; Mine.Types[0] = A; Mine.Types[1] = B; Say(Dex.Both[TEXT("same_type")][Side(Foe)], { Dex.Name(M), Dex.Name(Mon(Foe)) }); return true; }
	case Fx::GastroAcid: Its.Ability = 0; Its.bFlashFire = false; Both(TEXT("no_ability"), Foe); return true;
	case Fx::WorrySeed: Takes(Foe, Dex.Abilities.IndexOfByKey(TEXT("Insomnia"))); return true;
	case Fx::SimpleBeam: Takes(Foe, Dex.Abilities.IndexOfByKey(TEXT("Simple"))); return true;
	case Fx::Entrainment: Takes(Foe, Ability(Who)); return true;
	case Fx::RolePlay: Takes(Who, Ability(Foe)); return true;
	case Fx::SkillSwap: { const int A = Ability(Who), B = Ability(Foe); Both(TEXT("swapped"), Who); Mine.Ability = B; Its.Ability = A; Wakes(Who); Wakes(Foe); return true; }
	}
	if (V.Number == No::TidyUp) { ClearSide(0, true, false); ClearSide(1, true, false); }
	if (V.Number != No::JungleHealing) return Works(Who, V);
	for (int W : { Who, Mate(Who) }) if (W >= 0) { Restore(W, Part(W, 4)); if (Mon(W).Status != EStatus::Well) Ill(W, EStatus::Well); Both(TEXT("restored"), W); } return true;
}

// ---- what goes into a hit ----

int FBattle::Weight(int Who)
{
	int W = Kind(Who).Weight; if (Vol[Who].bNimble) W = FMath::Max(1, W - 1000);
	return Guards(Who, { TEXT("Heavy Metal") }) ? W * 2 : Guards(Who, { TEXT("Light Metal") }) ? FMath::Max(1, W / 2) : W;
}

int FBattle::Faints(int Who) // how many of its side have fallen
{
	if (bDouble) return Fell[Who & 1]; if (Who) return Trainer ? Dex.Trainers[Trainer].Team.Num() - Others.Num() - 1 : 0;
	int N = 0; for (const FMon& M : Party) N += M.Now <= 0; return N;
}

int FBattle::Raised(int Who) { int N = 0; for (int S = ATTACK; S <= EVASION; S++) N += FMath::Max(0, Stage[Who][S]); return N; }

int FBattle::Fixed(int Who, const FMove& V) // damage that no stat changes; -1: none such, 0: the move fails
{
	const FMon& M = Mon(Who); const FMon& T = Mon(Facing(Who)); const FVolatile& Mine = Vol[Who];
	switch (V.Effect)
	{
	case Fx::Fixed20: return 20;
	case Fx::Fixed40: return 40;
	case Fx::ByLevel: return M.Level;
	case Fx::Psywave: return FMath::Max(1, M.Level * (50 + Below(101)) / 100);
	case Fx::Halve: return FMath::Max(1, T.Now / 2);
	case Fx::Endeavor: return FMath::Max(0, T.Now - M.Now);
	case Fx::FinalGambit: return M.Now;
	case Fx::Bide: return Mine.Stored * 2;
	case Fx::Counter: return Mine.TookBy == 1 ? Mine.Took * 2 : 0;
	case Fx::MirrorCoat: return Mine.TookBy == 2 ? Mine.Took * 2 : 0;
	case Fx::MetalBurst: return Mine.Took * 3 / 2;
	case Fx::OneHit: return T.Now;
	default: return -1;
	}
}

int FBattle::Might(int Who, const FMove& V, int Power) // what the move's power is multiplied by, 4096 being one
{
	const int Foe = Facing(Who); FFactor F; F.Mul(Boost(Who, V)); F.Mul(Arms(Who, V)); const FMon& M = Mon(Who); const FMon& T = Mon(Foe); const EStatus S = T.Status; const ECombatWeather W = Weather();
	const auto Twice = [&](bool bIf) { if (bIf) F.Mul(8192); };
	if (Power <= 60 && Has(Who, TEXT("Technician"))) F.Mul(6144);
	if ((V.Type == Electric && Land == ELand::Electric) || (V.Type == Grass && Land == ELand::Grassy) || (V.Type == Psychic && Land == ELand::Psychic)) if (Stands(Who)) F.Mul(5325);
	if (((V.Type == Dragon && Land == ELand::Misty) || (Land == ELand::Grassy && (V.Effect == Fx::Quake || V.Effect == Fx::Magnitude || V.Number == No::Bulldoze))) && Stands(Foe)) F.Mul(2048);
	if ((V.Number == No::Psyblade && Land == ELand::Electric) || (V.Effect == Fx::KnockOff && CanTake(Foe))) F.Mul(6144);
	Twice(V.Type == Electric && Vol[Who].bCharged); if (bAhead) F.Mul(6144);
	if (Sports() & (V.Type == Fire ? 2 : V.Type == Electric ? 1 : 0)) F.Mul(1352);
	switch (V.Effect)
	{
	case Fx::Solar: if (W != ECombatWeather::Clear && W != ECombatWeather::Sun) F.Mul(2048); break;
	case Fx::WeatherBall: Twice(W != ECombatWeather::Clear); break;
	case Fx::Facade: Twice(M.Status == EStatus::Burned || M.Status == EStatus::Poisoned || M.Status == EStatus::Paralyzed); break;
	case Fx::Venoshock: Twice(S == EStatus::Poisoned); break;
	case Fx::Hex: Twice(S != EStatus::Well || Sleeps(Foe)); break;
	case Fx::Brine: Twice(T.Now * 2 <= Dex.Most(T)); break;
	case Fx::Acrobatics: Twice(!M.Item); break;
	case Fx::Payback: Twice(Vol[Foe].bMoved); break;
	case Fx::Assurance: Twice(Vol[Foe].Took > 0); break;
	case Fx::Revenge: Twice(Vol[Who].Took > 0); break;
	case Fx::Gust: case Fx::Twister: Twice(Away(Foe) == EAway::Air); break;
	case Fx::Quake: case Fx::Magnitude: Twice(Away(Foe) == EAway::Ground); break;
	case Fx::Surf: Twice(Away(Foe) == EAway::Water); break;
	case Fx::Pursuit: Twice(bHunts); break;
	case Fx::Retaliate: Twice(Sides[Who].Grief == 1); break;
	case Fx::WakeUpSlap: Twice(Sleeps(Foe)); break;
	case Fx::SmellingSalt: Twice(S == EStatus::Paralyzed); break;
	}
	switch (V.Number)
	{
	case No::FusionFlare: Twice(Prior == No::FusionBolt); break;
	case No::FusionBolt: Twice(Prior == No::FusionFlare); break;
	case No::StompingTantrum: case No::TemperFlare: Twice(Vol[Who].bFlopped); break;
	case No::LashOut: Twice(Vol[Who].bSank); break;
	case No::Whirlpool: Twice(Away(Foe) == EAway::Water); break;
	case No::BarbBarrage: Twice(S == EStatus::Poisoned); break;
	case No::InfernalParade: Twice(S != EStatus::Well || Sleeps(Foe)); break;
	case No::BoltBeak: case No::FishiousRend: Twice(!Vol[Foe].bMoved); break;
	}
	return F.By;
}

int FBattle::Attack(int Who, const FMove& V, bool bCritical)
{
	const int Foe = Facing(Who), From = V.Effect == Fx::FoulPlay ? Foe : Who, S = V.Number == No::BodyPress ? DEFENSE : V.Category == 1 ? ATTACK : SPATTACK; const FMon& M = Mon(Who); const bool bBody = V.Category == 1;
	int Up = Guards(Foe, { TEXT("Unaware") }) ? 0 : Stage[From][S]; if (bCritical) Up = FMath::Max(0, Up);
	FFactor F; const auto If = [&](bool bIf, std::initializer_list<const TCHAR*> Names, int By) { if (bIf && Any(Who, Names)) F.Mul(By); };
	const struct { const TCHAR* Name; int Type, By; bool bPinch; } Kinds[] = { { TEXT("Overgrow"), Grass, 6144, true }, { TEXT("Blaze"), Fire, 6144, true }, { TEXT("Torrent"), Water, 6144, true }, { TEXT("Swarm"), Bug, 6144, true }, { TEXT("Steelworker"), Steel, 6144 }, { TEXT("Rocky Payload"), Rock, 6144 },
		{ TEXT("Dragon's Maw"), Dragon, 6144 }, { TEXT("Transistor"), Electric, 5325 }, { TEXT("Fire Mane"), Fire, 6144 }, { TEXT("Water Bubble"), Water, 8192 } };
	for (const auto& K : Kinds) if (V.Type == K.Type && (!K.bPinch || M.Now * 3 <= Dex.Most(M)) && Has(Who, K.Name)) F.Mul(K.By);
	If(bBody, { TEXT("Huge Power"), TEXT("Pure Power") }, 8192); If(bBody, { TEXT("Hustle") }, 6144); If(bBody && M.Status != EStatus::Well, { TEXT("Guts") }, 6144); If(bBody && Vol[Who].Slow, { TEXT("Slow Start") }, 2048);
	If(!bBody && Weather() == ECombatWeather::Sun, { TEXT("Solar Power") }, 6144); If(bBody && Weather() == ECombatWeather::Sun, { TEXT("Orichalcum Pulse") }, 5461); If(!bBody && Land == ELand::Electric, { TEXT("Hadron Engine") }, 5461);
	If(!bBody && Beside(Who, { TEXT("Plus"), TEXT("Minus") }), { TEXT("Plus"), TEXT("Minus") }, 6144); If(M.Now * 2 <= Dex.Most(M), { TEXT("Defeatist") }, 2048); If(V.Type == Fire && Vol[Who].bFlashFire, { TEXT("Flash Fire"), TEXT("Molten Core") }, 6144); If(Vol[Foe].bFresh, { TEXT("Stakeout") }, 8192);
	if (Holds(Who, bBody ? 220 : 297)) F.Mul(6144); // Choice Band, Choice Specs
	if (HeldBy(Who, 236, { TEXT("Pikachu") }) || (bBody ? HeldBy(Who, 258, { TEXT("Cubone"), TEXT("Marowak") }) : HeldBy(Who, 226, { TEXT("Clamperl") }))) F.Mul(8192);
	if (!bBody && HeldBy(Who, 225, { TEXT("Latias"), TEXT("Latios") })) F.Mul(6144);
	if ((V.Type == Fire || V.Type == Ice) && Guards(Foe, { TEXT("Thick Fat") })) F.Mul(2048);
	if (V.Type == Fire && Guards(Foe, { TEXT("Water Bubble") })) F.Mul(2048);
	if (V.Type == Ghost && Guards(Foe, { TEXT("Purifying Salt") })) F.Mul(2048);
	return Scale(FDex::Staged(Base(From, S), Up), F.By);
}

int FBattle::Guard(int Who, const FMove& V, bool bCritical)
{
	const int Foe = Facing(Who), S = V.Category == 1 || V.Effect == Fx::Psyshock ? DEFENSE : SPDEFENSE;
	int Up = V.Effect == Fx::ChipAway || Has(Who, TEXT("Unaware")) ? 0 : Stage[Foe][S]; if (bCritical) Up = FMath::Min(0, Up); FFactor F;
	if (S == SPDEFENSE && KindsType(Foe, Rock) && Weather() == ECombatWeather::Sand) F.Mul(6144);
	if (V.Category == 1 && Mon(Foe).Status != EStatus::Well && Guards(Foe, { TEXT("Marvel Scale") })) F.Mul(6144);
	if (V.Category == 1 && Guards(Foe, { TEXT("Fur Coat") })) F.Mul(8192);
	if (V.Category == 1 && Land == ELand::Grassy && Guards(Foe, { TEXT("Grass Pelt") })) F.Mul(6144);
	if ((Holds(Foe, 538) && Dex.Kinds[Mon(Foe).Index].Evolves.Num()) || (S == SPDEFENSE && (Holds(Foe, 813) || HeldBy(Foe, 225, { TEXT("Latias"), TEXT("Latios") })))) F.Mul(6144); // Eviolite, Assault Vest
	if (S == DEFENSE ? HeldBy(Foe, 257, { TEXT("Ditto") }) && !Vol[Foe].Shape : HeldBy(Foe, 227, { TEXT("Clamperl") })) F.Mul(8192);
	return Scale(FDex::Staged(Base(Foe, S), Up), F.By);
}

int FBattle::Final(int Who, const FMove& V, bool bCritical, int Effect)
{
	const int Foe = Facing(Who); FFactor F; const FSideField& S = Sides[Foe]; const bool bTouch = V.Flags & 1;
	if (!bCritical && !Has(Who, TEXT("Infiltrator")) && (S.Time[V.Category == 1 ? Reflect : LightScreen] || S.Time[AuroraVeil])) F.Mul(bDouble ? 2703 : 2048); if (Beside(Foe, { TEXT("Friend Guard") }, true)) F.Mul(3072);
	if (Effect < 16 && Has(Who, TEXT("Tinted Lens"))) F.Mul(8192);
	if (Effect > 16 && Has(Who, TEXT("Neuroforce"))) F.Mul(5120);
	if (bCritical && Any(Who, { TEXT("Sniper"), TEXT("Deadeye") })) F.Mul(6144);
	if (V.Effect == Fx::Stomp && Vol[Foe].bSmall) F.Mul(8192);
	if (Effect > 16 && (V.Number == No::CollisionCourse || V.Number == No::ElectroDrift)) F.Mul(5461);
	if (Full(Foe) && (Has(Foe, TEXT("Shadow Shield")) || Guards(Foe, { TEXT("Multiscale") }))) F.Mul(2048);
	if (Effect > 16 && (Has(Foe, TEXT("Prism Armor")) || Guards(Foe, { TEXT("Filter"), TEXT("Solid Rock") }))) F.Mul(3072);
	if (V.Category == 2 && Guards(Foe, { TEXT("Ice Scales") })) F.Mul(2048);
	if (V.Flags & 256 && Guards(Foe, { TEXT("Punk Rock"), TEXT("Stun Shock") })) F.Mul(2048);
	if (bTouch && Guards(Foe, { TEXT("Fluffy"), TEXT("Aura Guard") })) F.Mul(2048);
	if (V.Type == Fire && Guards(Foe, { TEXT("Fluffy") })) F.Mul(8192);
	if (Vol[Foe].bExposed) F.Mul(8192);
	if (Holds(Who, 270)) F.Mul(5324); if (Effect > 16 && Holds(Who, 268)) F.Mul(4915); if (Holds(Who, 277)) F.Mul(4096 + 819 * FMath::Min(5, Vol[Who].Streak)); // Life Orb, Expert Belt, Metronome
	if (Softens(Foe, V, Effect)) F.Mul(Has(Foe, TEXT("Ripen")) ? 1024 : 2048);
	return F.By;
}

int FBattle::Aim(int Who, const FMove& V) // of 100; 101 never misses
{
	const int Foe = Facing(Who); const ECombatWeather W = Weather(); const bool bStorm = V.Effect == Fx::Thunder || V.Effect == Fx::Hurricane, bBlind = V.Effect == Fx::ChipAway || Any(Who, { TEXT("Unaware"), TEXT("Mind's Eye") });
	if (V.Accuracy > 100 || Has(Who, TEXT("No Guard")) || Has(Foe, TEXT("No Guard")) || (V.Effect == Fx::Stomp && Vol[Foe].bSmall) || (bStorm && W == ECombatWeather::Rain) || (V.Effect == Fx::Blizzard && W == ECombatWeather::Hail) || (V.Number == 92 && KindsType(Who, Poison)) || (Vol[Who].Sure && By(Who, ByAim, Foe)) || bHunts || Vol[Foe].bExposed || (Vol[Foe].Floats && V.Effect != Fx::OneHit)) return 101;
	if (V.Effect == Fx::OneHit) return V.Accuracy + Mon(Who).Level - Mon(Foe).Level;
	int At = bStorm && W == ECombatWeather::Sun ? 50 : V.Accuracy; if (!V.Category && At > 50 && Guards(Foe, { TEXT("Wonder Skin") })) At = 50;
	int Dodge = bBlind ? 0 : Stage[Foe][EVASION]; if (Vol[Foe].bSeen || Vol[Foe].bMiracle) Dodge = FMath::Min(0, Dodge);
	FFactor F; if (Has(Who, TEXT("Compoundeyes"))) F.Mul(5325); if (Has(Who, TEXT("Victory Star"))) F.Mul(4506); if (Beside(Who, { TEXT("Victory Star") })) F.Mul(4506); if (V.Category == 1 && Has(Who, TEXT("Hustle"))) F.Mul(3277);
	if ((W == ECombatWeather::Sand && Guards(Foe, { TEXT("Sand Veil") })) || (W == ECombatWeather::Hail && Guards(Foe, { TEXT("Snow Cloak") }))) F.Mul(3277);
	if (Vol[Foe].Confused && Guards(Foe, { TEXT("Tangled Feet") })) F.Mul(2048); if (Rooms[Heavy]) F.Mul(6840); if (Vol[Who].bKeen) F.Mul(4915); if (Holds(Who, 265)) F.Mul(4505); if (Holds(Who, 276) && Vol[Foe].bMoved) F.Mul(4915); if (Holds(Foe, 213) || Holds(Foe, 255)) F.Mul(3686);
	return FMath::Min(100, Scale(FDex::Staged(At, FMath::Clamp((Guards(Foe, { TEXT("Unaware") }) ? 0 : Stage[Who][ACCURACY]) - Dodge, -6, 6), 3), F.By));
}

int FBattle::HitType(int Who, const FMove& V) // how well it works, 16 is plain, 0 not at all
{
	const int Foe = Facing(Who); const bool bArrows = V.Number == No::ThousandArrows; if (V.Type == Ground && !bArrows && !Grounded(Foe)) return 0;
	int E = Dex.Against(V.Type, Types(Foe), Vol[Foe].bSeen || Any(Who, { TEXT("Scrappy"), TEXT("Mind's Eye") }));
	if (V.Number == No::ThousandArrows && KindsType(Foe, Flying) && !Grounded(Foe)) E = 16;
	else if (const int Bare = V.Type == Ground ? Flying : V.Type == Psychic && Vol[Foe].bMiracle ? Dark : -1; Bare >= 0 && KindsType(Foe, Bare)) { const int (&T)[2] = Types(Foe); const auto By = [&](int Def) { return Def == Bare ? 4 : Dex.Chart[V.Type][Def]; }; E = By(T[0]) * (T[0] == T[1] ? 4 : By(T[1])); } // on the ground, or seen by a Miracle Eye
	if (V.Effect == Fx::SkyDrop && KindsType(Foe, Flying)) return 0;
	if (V.Number == No::FreezeDry && KindsType(Foe, Water)) E *= 4; // Ice on Water doubles where it would halve
	return V.Category && E <= 16 && Guards(Foe, { TEXT("Wonder Guard") }) ? 0 : E;
}

// ---- the end of a turn ----

bool FBattle::Aches(int Who, int N, const TCHAR* Words, const FString& Second)
{
	if (Down(Who) || Has(Who, TEXT("Magic Guard"))) return false;
	Both(Words, Who, Second); Hurt(Who, Part(Who, N)); if (!Down(Who)) Eat(Who); return true;
}

void FBattle::After()
{
	FSpots Order; if (bDouble) Order = Paced(); else { const int First = (Pace(0) < Pace(1)) != (Rooms[Twisted] > 0); Order = { First, First ^ 1 }; }
	if (SkyTurns && !--SkyTurns) SetWeather(ECombatWeather::Clear, 0);
	const ECombatWeather W = Weather(); const auto In = [&](ECombatWeather What) { return W == What; }; const bool bSand = In(ECombatWeather::Sand), bHail = In(ECombatWeather::Hail), bSun = In(ECombatWeather::Sun), bRain = In(ECombatWeather::Rain);
	if (bSand || bHail) Say(Dex.Said[bSand ? TEXT("rages") : TEXT("crashes")]);
	const auto Gains = [&](int Who, int N) { if (Down(Who) || Sated(Who)) return; Tell(Who); Restore(Who, Part(Who, N)); Both(TEXT("restored"), Who); };
	for (int Who : Order)
	{
		if (Down(Who)) continue;
		const bool bSafe = Away(Who) == EAway::Ground || Away(Who) == EAway::Water || Any(Who, { TEXT("Overcoat") }) || HoldsNamed(Who, TEXT("Safety Goggles"));
		if (bSand && !bSafe && !KindsType(Who, Ground) && !KindsType(Who, Rock) && !KindsType(Who, Steel) && !Any(Who, { TEXT("Sand Veil"), TEXT("Sand Rush"), TEXT("Sand Force") })) Aches(Who, 16, TEXT("sand_hurt"));
		if (bHail && !bSafe && !KindsType(Who, Ice) && !Any(Who, { TEXT("Snow Cloak"), TEXT("Ice Body") })) Aches(Who, 16, TEXT("hail_hurt"));
		if (bSun && Any(Who, { TEXT("Solar Power"), TEXT("Dry Skin") })) { Tell(Who); Aches(Who, 8, TEXT("hurts")); }
		if (bRain && Has(Who, TEXT("Dry Skin"))) Gains(Who, 8);
		if ((bRain && Has(Who, TEXT("Rain Dish"))) || (bHail && Has(Who, TEXT("Ice Body")))) Gains(Who, 16);
		if (Fallen() && Over()) return;
	}
	if (bDouble) for (int Who : Order) if (Sides[Who].Time[FireSea] && !KindsType(Who, Fire)) { Aches(Who, 8, TEXT("sea_hurt")); if (Fallen() && Over()) return; }
	for (int Who : Order) { Comes(Who); if (Fallen() && Over()) return; }
	for (int Who : Order) if (!Down(Who) && Mon(Who).Status != EStatus::Well && ((bRain && Has(Who, TEXT("Hydration"))) || (Has(Who, TEXT("Shed Skin")) && Below(100) < 33))) { Tell(Who); Ill(Who, EStatus::Well); Both(TEXT("normal"), Who); }
	for (int Who : Order)
	{
		if (Land == ELand::Grassy && !Down(Who) && !Sated(Who) && Stands(Who)) { Restore(Who, Part(Who, 16)); Both(TEXT("restored"), Who); }
		if (!Down(Who)) if (const int I = Item(Who); I == 234 || I == 281) // Leftovers, Black Sludge
		{
			if (I == 281 && !KindsType(Who, Poison)) { Aches(Who, 8, TEXT("was_hurt")); if (Fallen() && Over()) return; }
			else if (!Sated(Who)) { Both(TEXT("berry"), Who, Dex.Items[I]); Restore(Who, Part(Who, 16)); }
		}
		if (Vol[Who].bRinged && !Down(Who) && !Sated(Who)) { Both(TEXT("ring"), Who); Restore(Who, Part(Who, 16)); }
		if (Vol[Who].bRooted && !Down(Who) && !Sated(Who)) { Both(TEXT("root"), Who); Restore(Who, Part(Who, 16)); }
	}
	for (int Who : Order)
	{
		FMon& M = Mon(Who); const int To = bDouble ? Vol[Who].Bond[BySeed] : Who ^ 1; FMon& Other = Mon(To); if (!Vol[Who].bSeeded || Down(Who) || Down(To) || Has(Who, TEXT("Magic Guard"))) continue;
		const int By = FMath::Min(M.Now, Part(Who, 8)); Both(TEXT("seed_hurt"), Who); Hurt(Who, By);
		if (Has(Who, TEXT("Liquid Ooze"))) { if (!Has(To, TEXT("Magic Guard"))) { Both(TEXT("ooze"), To); Hurt(To, By); } }
		else if (!Sated(To)) Restore(To, Holds(To, 296) ? Scale(By, 5324) : By); // Big Root
		if (M.Now > 0) Eat(Who); if (Other.Now > 0) Eat(To);
		if (Fallen() && Over()) return;
	}
	for (int Who : Order)
	{
		FMon& M = Mon(Who); if (Down(Who)) continue;
		if (M.Status == EStatus::Poisoned && Has(Who, TEXT("Poison Heal"))) Gains(Who, 8);
		else if ((M.Status == EStatus::Burned || M.Status == EStatus::Poisoned) && !Has(Who, TEXT("Magic Guard")))
		{
			int By = Dex.Most(M) / (M.Status == EStatus::Burned ? 16 : 8);
			if (Vol[Who].Toxic) By = Dex.Most(M) * Vol[Who].Toxic / 16;
			if (M.Status == EStatus::Burned && Has(Who, TEXT("Heatproof"))) By /= 2;
			Both(M.Status == EStatus::Burned ? TEXT("burn") : TEXT("hurt"), Who); Hurt(Who, FMath::Max(1, By)); if (M.Now > 0) Eat(Who);
		}
		if (Vol[Who].Toxic) Vol[Who].Toxic = FMath::Min(15, Vol[Who].Toxic + 1);
		Vol[Who].bNightmare &= Sleeps(Who); if (Vol[Who].bNightmare) Aches(Who, 4, TEXT("nightmare_hurt"));
		if (Vol[Who].bCursed) Aches(Who, 4, TEXT("curse"));
		if (Fallen() && Over()) return;
	}
	for (int Who : Order)
	{
		FVolatile& B = Vol[Who]; if (!B.Bound || Down(Who)) continue;
		if (!--B.Bound) Unbind(Who, true); else Aches(Who, B.BindPart, TEXT("bind_hurt"), Dex.Moves[B.Binder].Name);
		if (Fallen() && Over()) return;
	}
	for (int Who : { 0, 1 }) for (int i = 0; i < SideCount; i++) if (Sides[Who].Time[i] && !--Sides[Who].Time[i]) Both(*(FString(TEXT("no_")) + SideWords[i]), Who);
	for (int Who : Order)
	{
		if (Down(Who)) continue;
		if (Vol[Who].Drowsy && !--Vol[Who].Drowsy) Afflict(Who, (int)EStatus::Asleep);
		if (Vol[Who].Rise && !--Vol[Who].Rise) Both(TEXT("falls"), Who);
		Expire(Who); if (Down(Who)) { if (Fallen() && Over()) return; continue; }
		Close(Who); Lasts(Who); if (Fallen() && Over()) return;
	}
	if (Land != ELand::None && !--LandTurns) SetLand(ELand::None, 0);
	const TCHAR* const Over[] = { TEXT("untwisted"), TEXT("no_wonder"), TEXT("no_magic"), TEXT("no_gravity") }; for (int R = 0; R < RoomCount; R++) if (Rooms[R] && !--Rooms[R]) Say(Dex.Said[Over[R]]);
	if (!bEchoed) Echoes = 0; bEchoed = false;
	FMemory::Memzero(bFlinched); Turns++;
}
