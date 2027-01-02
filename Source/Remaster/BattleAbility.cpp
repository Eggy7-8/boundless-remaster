// What Abilities do in a battle, sorted by when they do it. Their numbers come from the ROM's own code: notes/helpers/abilities/README.md
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
enum { Normal, Fighting, Flying, Poison, Ground, Rock, Bug, Ghost, Steel, Fire, Water, Grass, Electric, Psychic, Ice, Dragon, Dark, Fairy };
constexpr int CONTACT = 1, PUNCH = 0x80, SOUND = 0x100, SHED_SHELL = 295;
const int Jaws[] = { 44, 158, 242, 305, 422, 423, 424, 706, 755 }, Pulses[] = { 352, 396, 399, 406, 505, 618 }, Winds[] = { 16, 18, 59, 177, 196, 201, 239, 257, 314, 366, 542, 572, 584, 831 }, Powders[] = { 77, 78, 79, 147, 178, 476, 600 },
	Balls[] = { 121, 140, 188, 190, 192, 247, 296, 301, 311, 331, 350, 360, 396, 402, 411, 412, 426, 439, 443, 486, 491, 545, 780, 903 },
	Slices[] = { 15, 75, 163, 210, 314, 332, 348, 400, 403, 404, 427, 440, 533, 534, 548, 669, 781, 830, 845, 860, 869, 875, 891, 895, 910, 911 },
	Heals[] = { 71, 72, 105, 135, 138, 141, 156, 202, 208, 234, 235, 236, 256, 273, 303, 355, 361, 409, 456, 461, 505, 532, 570, 577, 613, 659, 668, 791, 816, 891, 902 },
	KeepType[] = { 165, 237, 311, 363, 449, 546, 686, 718, 783, 805 };
}

bool FBattle::Fast(const FString& Name) // it can neither be taken, copied nor changed
{
	for (const TCHAR* N : { TEXT("--"), TEXT("Multitype"), TEXT("RKS System"), TEXT("Stance Change"), TEXT("Schooling"), TEXT("Comatose"), TEXT("Shields Down"), TEXT("Disguise"), TEXT("Battle Bond"), TEXT("Power Construct"), TEXT("Zen Mode"), TEXT("Ice Face"), TEXT("Gulp Missile"), TEXT("As One"), TEXT("Zero to Hero"),
		TEXT("Tera Shift"), TEXT("Tera Shell"), TEXT("Teraform Zero"), TEXT("Illusion"), TEXT("Imposter"), TEXT("Forecast"), TEXT("Flower Gift") }) if (Name == N) return true;
	return false;
}

// ---- coming in ----

void FBattle::Arrive(int Who)
{
	FSideField& S = Sides[Who]; FSpot& At = Spots[Who]; FMon& M = Mon(Who);
	if (At.Gift && (!Full(Who) || M.Status != EStatus::Well)) { Both(At.Gift == 461 ? TEXT("moonlight") : TEXT("wish_came"), Who); Restore(Who, Dex.Most(M)); if (M.Status != EStatus::Well) Ill(Who, EStatus::Well); if (At.Gift == 461) for (FSlot& X : M.Moves) X.PP = Dex.Moves[X.Move].PP; At.Gift = 0; }
	if (S.Spikes && Grounded(Who)) Aches(Who, 10 - 2 * S.Spikes, TEXT("spiked"));
	if (S.PoisonSpikes && Grounded(Who) && !Down(Who))
	{
		if (KindsType(Who, Poison)) { S.PoisonSpikes = 0; Both(TEXT("no_poison_spikes"), Who); }
		else if (!Sides[Who].Time[Safeguard]) Afflict(Who, (int)EStatus::Poisoned, -1, S.PoisonSpikes > 1);
	}
	if (S.bRocks && !Down(Who) && !Has(Who, TEXT("Magic Guard"))) { Both(TEXT("stoned"), Who); Hurt(Who, FMath::Max(1, Dex.Most(M) * Dex.Against(Rock, Types(Who), false) / 128)); if (!Down(Who)) Eat(Who); }
	if (S.bWeb && Grounded(Who) && !Down(Who)) { Both(TEXT("webbed"), Who); Change(Who, SPEED, -1, true, true); }
	if (!Down(Who)) { Wakes(Who); if (bDouble) Company(Who); Eat(Who); for (int W : All()) Tends(W); }
}

void FBattle::Wakes(int Who)
{
	const int Foe = Facing(Who); FVolatile& B = Vol[Who]; const FMon& T = Mon(Foe);
	const struct { const TCHAR* Name; ECombatWeather What; int Rock; } Skies[] = { { TEXT("Drizzle"), ECombatWeather::Rain, 285 }, { TEXT("Drought"), ECombatWeather::Sun, 284 }, { TEXT("Orichalcum Pulse"), ECombatWeather::Sun, 284 }, { TEXT("Sand Stream"), ECombatWeather::Sand, 283 }, { TEXT("Quicksand"), ECombatWeather::Sand, 283 }, { TEXT("Snow Warning"), ECombatWeather::Hail, 282 } };
	for (const auto& S : Skies) if (Has(Who, S.Name) && Sky != S.What) { Tell(Who); SetWeather(S.What, Holds(Who, S.Rock) ? 8 : 5); }
	const struct { const TCHAR* Name; ELand What; } Lands[] = { { TEXT("Electric Surge"), ELand::Electric }, { TEXT("Hadron Engine"), ELand::Electric }, { TEXT("Grassy Surge"), ELand::Grassy }, { TEXT("Canopy"), ELand::Grassy }, { TEXT("Misty Surge"), ELand::Misty }, { TEXT("Psychic Surge"), ELand::Psychic } };
	for (const auto& S : Lands) if (Has(Who, S.Name) && Land != S.What) { Tell(Who); SetLand(S.What, Who); }
	if (Land != ELand::None) Blend(Who);
	const struct { const TCHAR* Name; const TCHAR* Words; } Boasts[] = { { TEXT("Mold Breaker"), TEXT("breaks_mold") }, { TEXT("Teravolt"), TEXT("bursting") }, { TEXT("Turboblaze"), TEXT("blazing") }, { TEXT("Pressure"), TEXT("pressure") } };
	for (const auto& S : Boasts) if (Has(Who, S.Name)) { Tell(Who); Both(S.Words, Who); }
	if (Any(Who, { TEXT("Cloud Nine"), TEXT("Air Lock") })) { Tell(Who); Say(Dex.Said[TEXT("no_sky")]); }
	if (Any(Who, { TEXT("Unnerve"), TEXT("As One") })) { Tell(Who); Both(TEXT("nervous"), Foe); }
	if (Has(Who, TEXT("Slow Start"))) { B.Slow = 5; Tell(Who); Both(TEXT("slow"), Who); }
	if (Has(Who, TEXT("Screen Cleaner"))) { Tell(Who); for (int W : { Who, Who ^ 1 }) for (ESide S : { Reflect, LightScreen, AuroraVeil }) if (Sides[W].Time[S]) { Sides[W].Time[S] = 0; Both(S == Reflect ? TEXT("no_reflect") : S == LightScreen ? TEXT("no_light_screen") : TEXT("no_aurora"), W); } }
	const auto First = [&] { bool bWas = false; Once.Add(Key(Who), &bWas); if (!bWas) Tell(Who); return !bWas; };
	if (Has(Who, TEXT("Intrepid Sword")) && First()) Change(Who, ATTACK, 1, false, true);
	if (Has(Who, TEXT("Dauntless Shield")) && First()) Change(Who, DEFENSE, 1, false, true);
	if (Down(Foe)) return; const auto Each = [&](auto Do) { for (int W : Foes(Who)) { TGuardValue<int> Faces(Pair, Who * 4 + W); Do(W); } };
	if (Has(Who, TEXT("Supersweet Syrup")) && First()) Each([&](int W) { Change(W, EVASION, -1, true, true); });
	if (Has(Who, TEXT("Intimidate"))) { Tell(Who); Each([&](int Its) { if (Vol[Its].Doll) Both(TEXT("unaffected"), Its); else if (Has(Its, TEXT("Guard Dog"))) { Tell(Its); Change(Its, ATTACK, 1, false, true); } else Change(Its, ATTACK, -1, true, true); }); }
	if (Has(Who, TEXT("Download"))) { Tell(Who); Change(Who, FDex::Staged(Base(Foe, DEFENSE), Stage[Foe][DEFENSE]) < FDex::Staged(Base(Foe, SPDEFENSE), Stage[Foe][SPDEFENSE]) ? ATTACK : SPATTACK, 1, false, true); }
	if (Has(Who, TEXT("Frisk"))) Each([&](int W) { if (Mon(W).Item) { Tell(Who); Both(TEXT("frisked"), Who, Dex.Items[Mon(W).Item]); } });
	if (Has(Who, TEXT("Anticipation")) && Foes(Who).ContainsByPredicate([&](int Its) { return Mon(Its).Moves.ContainsByPredicate([&](const FSlot& S) { const FMove& V = Dex.Moves[S.Move]; return V.Category && (V.Effect == Fx::OneHit || Dex.Against(V.Type, Types(Who), false) > 16); }); })) { Tell(Who); Both(TEXT("shudders"), Who); }
	if (Has(Who, TEXT("Forewarn")))
	{
		int Best = 0; for (const FSlot& S : T.Moves) if (Dex.Moves[S.Move].Power > (Best ? Dex.Moves[Best].Power : 0)) Best = S.Move;
		if (Best) { Tell(Who); Both(TEXT("alerted"), Foe, Dex.Moves[Best].Name); }
	}
	if (Has(Who, TEXT("Imposter")) && Becomes(Who, true)) { Tell(Who); Becomes(Who); }
	if (Has(Who, TEXT("Trace")) && !Has(Foe, TEXT("Trace")) && !Fast(Dex.Abilities[Ability(Foe)])) { Tell(Who); B.Ability = Ability(Foe); Both(TEXT("traced"), Foe, Dex.Abilities[B.Ability]); Wakes(Who); }
}

void FBattle::Takes(int Who, int NewAbility)
{
	FVolatile& B = Vol[Who]; B.Ability = NewAbility; B.bFlashFire = B.bLoafs = false; B.Slow = 0;
	if (Has(Who, TEXT("Mummy"))) Both(TEXT("mummy"), Who); else Both(TEXT("acquired"), Who, Dex.Abilities[NewAbility]);
	const EStatus S = Mon(Who).Status; if (S != EStatus::Well && !LandKeeps(Who, S) && StopsStatus(Who, S) && !Any(Who, { TEXT("Leaf Guard"), TEXT("Flower Veil") })) { Ill(Who, EStatus::Well); Both(TEXT("normal"), Who); }
	Wakes(Who);
}

bool FBattle::Trapped(int Who)
{
	if (Vol[Who].bLifted) return true; if (KindsType(Who, Ghost) || Holds(Who, SHED_SHELL)) return false;
	const FVolatile& B = Vol[Who]; if (B.Bound || B.bHeld || B.bStays || B.bRooted) return true;
	for (int Foe : Foes(Who)) if (!Down(Foe) && ((Has(Foe, TEXT("Shadow Tag")) && !Has(Who, TEXT("Shadow Tag"))) || (Any(Foe, { TEXT("Arena Trap"), TEXT("Quicksand") }) && Grounded(Who)) || (Has(Foe, TEXT("Magnet Pull")) && KindsType(Who, Steel)))) return true;
	return false;
}

// ---- a move, before it hits ----

FMove FBattle::Shaped(int Who, int Number) // the move as this one uses it now
{
	FMove V = Dex.Moves[Number]; const int Sorts[] = { Normal, Fire, Water, Rock, Ice };
	if (V.Effect == Fx::WeatherBall) V.Type = Sorts[(int)Weather()];
	if (V.Effect == Fx::HiddenPower) { const int* I = Mon(Who).IV; int Bits = 0, i = 0; for (int S : { HP, ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }) Bits |= (I[S] & 1) << i++; V.Type = 1 + Bits * 15 / 63; }
	if (V.Effect == Fx::Magnitude) { const int R = Below(100), Upto[] = { 5, 15, 35, 65, 85, 95, 100 }; int i = 0; while (R >= Upto[i]) i++; V.Power = i > 5 ? 150 : 10 + 20 * i; }
	if (const int T = HeldType(Who, Number); T >= 0) V.Type = T;
	if (V.Effect == Fx::NaturalGift && Mon(Who).Item && Dex.Goods[Mon(Who).Item].Gift) V.Type = Dex.Goods[Mon(Who).Item].Sort;
	if (Number == No::RevelationDance) V.Type = Types(Who)[0];
	if (V.Effect == Fx::Curse && !KindsType(Who, Ghost)) V.Target = 7;
	const auto Now = [&](int W, int S) { return FDex::Staged(Base(W, S), Stage[W][S]); };
	if (V.Effect == Fx::Present) { const int R = Below(100); V.Power = R < 40 ? 40 : R < 70 ? 80 : R < 80 ? 120 : 0; } // 0: it heals
	if (Number == No::PhotonGeyser && Now(Who, ATTACK) > Now(Who, SPATTACK)) V.Category = 1;
	if (Number == No::ShellSideArm && int64(Now(Who, ATTACK)) * Now(Facing(Who), SPDEFENSE) > int64(Now(Who, SPATTACK)) * Now(Facing(Who), DEFENSE)) { V.Category = 1; V.Flags |= CONTACT; }
	if (Number == No::AuraWheel && Mon(Who).Index == 1466) V.Type = Dark; // Hangry Mode
	if (Number == No::RagingBull && Kind(Who).Name == TEXT("Tauros")) V.Type = Kind(Who).Types[1];
	if (Has(Who, TEXT("Normalize")) && !OneOf(Number, KeepType)) V.Type = Normal;
	else if (V.Type == Normal && V.Category && !OneOf(Number, KeepType))
	{
		const struct { const TCHAR* Name; int Type; } Skins[] = { { TEXT("Galvanize"), Electric }, { TEXT("Refrigerate"), Ice }, { TEXT("Pixilate"), Fairy }, { TEXT("Aerilate"), Flying }, { TEXT("Dragonize"), Dragon } };
		for (const auto& S : Skins) if (Has(Who, S.Name)) { V.Type = S.Type; V.bTurned = true; }
	}
	if (V.Flags & SOUND && Has(Who, TEXT("Liquid Voice"))) V.Type = Water;
	if (bIons && V.Type == Normal) V.Type = Electric;
	if (Has(Who, TEXT("Long Reach"))) V.Flags &= ~CONTACT;
	if (!V.Category) return V;
	const bool bRaises = V.Quality == 7 && V.Changes.Num() && !V.Changes.ContainsByPredicate([](const FMove::FChange& C) { return C.Stages < 0; });
	if (Has(Who, TEXT("Sheer Force")) && (V.Flinch || (V.Quality == 4 && V.Condition != 8) || V.Quality == 6 || bRaises || Number == No::SecretPower))
	{
		V.bPlain = true; V.Flinch = 0; if (V.Condition != 8) V.Quality = V.Condition = V.Chance = 0; V.Changes.Reset();
	}
	if (V.Category && (Has(Who, TEXT("Stench")) || Holds(Who, 221) || Holds(Who, 327)) && !V.Flinch && !V.bPlain) V.Flinch = 10;
	for (bool bTwice : { Has(Who, TEXT("Serene Grace")), Sides[Who].Time[Rainbow] > 0 }) if (bTwice) { V.Chance *= 2; V.Flinch *= 2; for (auto& C : V.Changes) C.Chance *= 2; }
	return V;
}

int FBattle::Urgency(int Who, int Number) // ten for each step of priority
{
	const FMove& V = Dex.Moves[Number]; int P = V.Priority; const bool bStatus = !V.Category;
	if (bStatus && Has(Who, TEXT("Prankster"))) P++;
	if (V.Type == Flying && Full(Who) && Has(Who, TEXT("Gale Wings"))) P++;
	if (OneOf(Number, Heals) && Has(Who, TEXT("Triage"))) P += 3;
	if (Number == No::GrassyGlide && Land == ELand::Grassy && Stands(Who)) P++;
	return P * 10 - (Has(Who, TEXT("Stall")) || (bStatus && Has(Who, TEXT("Mycelium Might"))));
}

bool FBattle::Pierces(int Who, const FMove& V)
{
	const int Number = V.Number;
	return Any(Who, { TEXT("Mold Breaker"), TEXT("Teravolt"), TEXT("Turboblaze") }) || (!V.Category && Has(Who, TEXT("Mycelium Might"))) || Number == No::SunsteelStrike || Number == No::MoongeistBeam || Number == No::PhotonGeyser;
}

bool FBattle::Blocks(int Who, const FMove& V, bool bPreview) // whether the foe's Ability, type or thing keeps the move from it
{
	const int Foe = Facing(Who), N = V.Number; if (N == No::Struggle) return false;
	if (((Foe ^ Who) & 1) == 0 && V.Category && Guards(Foe, { TEXT("Telepathy") })) { if (!bPreview) { Tell(Foe); Both(TEXT("avoids_ally"), Foe); } return true; }
	const auto No = [&](bool bTells) { if (!bPreview) { if (bTells) Tell(Foe); Both(TEXT("unaffected"), Foe); } return true; };
	if (!V.Category && KindsType(Foe, Dark) && Has(Who, TEXT("Prankster")) && (Foe ^ Who) & 1) return No(false);
	const std::initializer_list<const TCHAR*> Calm = { TEXT("Dazzling"), TEXT("Queenly Majesty"), TEXT("Armor Tail") };
	if (Urgency(Who, N) >= 10 && (Guards(Foe, Calm) || Beside(Foe, Calm, true))) { if (!bPreview) { Tell(Guards(Foe, Calm) ? Foe : Foe ^ 2); Both(TEXT("cannot_use"), Who, V.Name); } return true; }
	if (Land == ELand::Psychic && Urgency(Who, N) >= 10 && Stands(Foe)) { if (!bPreview) Both(TEXT("psychic_safe"), Foe); return true; }
	if (OneOf(N, Powders) && (KindsType(Foe, Grass) || HoldsNamed(Foe, TEXT("Safety Goggles")))) return No(false);
	if (V.Category == 0 && Guards(Foe, { TEXT("Good as Gold") })) return No(true);
	if ((V.Flags & SOUND && Guards(Foe, { TEXT("Soundproof") })) || (OneOf(N, ::Balls) && Guards(Foe, { TEXT("Bulletproof") })) || (OneOf(N, Powders) && Guards(Foe, { TEXT("Overcoat") }))) return No(true);
	if (OneOf(N, Winds) && Guards(Foe, { TEXT("Wind Rider") })) { if (!bPreview) { Tell(Foe); Change(Foe, ATTACK, 1, false, true); } return true; }
	const struct { const TCHAR* Name; int Type, Stat, By; } Drinks[] = { { TEXT("Volt Absorb"), Electric }, { TEXT("Thunder Fist"), Electric }, { TEXT("Water Absorb"), Water }, { TEXT("Dry Skin"), Water }, { TEXT("Earth Eater"), Ground }, { TEXT("Motor Drive"), Electric, SPEED, 1 }, { TEXT("Lightningrod"), Electric, SPATTACK, 1 },
		{ TEXT("Storm Drain"), Water, SPATTACK, 1 }, { TEXT("Storm Commander"), Water, SPATTACK, 1 }, { TEXT("Sap Sipper"), Grass, ATTACK, 1 }, { TEXT("Well-Baked Body"), Fire, DEFENSE, 2 }, { TEXT("Boiler"), Water, SPEED, 6 }, { TEXT("Flash Fire"), Fire, -1 }, { TEXT("Molten Core"), Fire, -1 }, { TEXT("Molten Core"), Ground, -1 } };
	for (const auto& D : Drinks) if (V.Type == D.Type && Guards(Foe, { D.Name }))
	{
		if (bPreview) return true;
		if (D.Stat < 0 ? Vol[Foe].bFlashFire : D.Stat ? Stage[Foe][D.Stat] > 5 : Sated(Foe)) return No(true);
		Tell(Foe); if (D.Stat > 0) Change(Foe, D.Stat, D.By, false, true); else if (D.Stat) { Vol[Foe].bFlashFire = true; Both(TEXT("fire_up"), Foe); } else { Restore(Foe, Part(Foe, 4)); Both(TEXT("restored"), Foe); }
		return true;
	}
	return false;
}

int FBattle::Boost(int Who, const FMove& V)
{
	const int Foe = Facing(Who), F = V.Flags; const FMon& M = Mon(Who); const FMon& T = Mon(Foe); const ECombatWeather W = Weather(); const auto Sum = [&](int At) { int N = 0; const int Form = MegaForm(At); for (int S : Dex.Kinds[Form ? Form : Mon(At).Index].Stats) N += S; return N; };
	const bool bRecoil = (V.Drain < 0 && V.Number != No::Struggle) || V.Effect == Fx::Crash; const int Fallen[] = { 4096, 4506, 4915, 5325, 5734, 6144 }; FFactor R;
	const auto If = [&](bool bIf, int By, std::initializer_list<const TCHAR*> Names) { if (bIf && Any(Who, Names)) R.Mul(By); };
	If(M.Gender < 2 && T.Gender < 2, M.Gender == T.Gender ? 5120 : 3072, { TEXT("Rivalry") });
	If(bDouble ? !Queue.Num() : !Pending[Foe], 5325, { TEXT("Analytic") }); if (Vol[Who].bHelped) R.Mul(6144);
	const int With = Mate(Who); if (With >= 0 && ((V.Category == 2 && Has(With, TEXT("Battery"))) || Has(With, TEXT("Power Spot")))) R.Mul(5325); if (With >= 0 && V.Type == Steel && Has(With, TEXT("Steely Spirit"))) R.Mul(6144);
	If(W == ECombatWeather::Sand && (V.Type == Rock || V.Type == Ground || V.Type == Steel), 5325, { TEXT("Sand Force") });
	If(V.Category == 1 && M.Status == EStatus::Poisoned, 6144, { TEXT("Toxic Boost") }); If(V.Category == 2 && M.Status == EStatus::Burned, 6144, { TEXT("Flare Boost") });
	If(bRecoil, 4915, { TEXT("Reckless") }); If(F & PUNCH, 4915, { TEXT("Iron Fist"), TEXT("Thunder Fist") }); If(V.bPlain, 5325, { TEXT("Sheer Force") });
	If(OneOf(V.Number, Jaws), 6144, { TEXT("Strong Jaw") }); If(OneOf(V.Number, Pulses), 6144, { TEXT("Mega Launcher") }); If(OneOf(V.Number, Slices), 6144, { TEXT("Sharpness") });
	If(F & CONTACT, 5325, { TEXT("Tough Claws"), TEXT("One Blow") }); If(F & SOUND, 5325, { TEXT("Punk Rock"), TEXT("Stun Shock") });
	If(true, Fallen[FMath::Min(5, Faints(Who))], { TEXT("Supreme Overlord") }); If(V.Type == Steel, 6144, { TEXT("Steely Spirit") });
	If(Sum(Foe) > Sum(Who), 5325, { TEXT("Underdog") }); If(W == ECombatWeather::Rain && (V.Type == Water || V.Type == Dragon), 5325, { TEXT("Storm Commander") });
	if (V.bTurned) R.Mul(4915);
	if (V.Type == Fire && Guards(Foe, { TEXT("Heatproof") })) R.Mul(2048);
	if (V.Type == Fire && Guards(Foe, { TEXT("Dry Skin") })) R.Mul(5120);
	return R.By;
}

// ---- after a hit ----

bool FBattle::StopsStatus(int Who, EStatus S)
{
	const bool bSun = Weather() == ECombatWeather::Sun;
	if (LandKeeps(Who, S) || (S == EStatus::Asleep && Roars()) || Has(Who, TEXT("Comatose")) || Guards(Who, { TEXT("Purifying Salt") }) || (bSun && Guards(Who, { TEXT("Leaf Guard") })) || (KindsType(Who, Grass) && (Guards(Who, { TEXT("Flower Veil") }) || Beside(Who, { TEXT("Flower Veil") }, true)))) return true;
	switch (S)
	{
	case EStatus::Paralyzed: return Guards(Who, { TEXT("Limber") });
	case EStatus::Asleep: return Guards(Who, { TEXT("Insomnia"), TEXT("Vital Spirit"), TEXT("Sweet Veil") }) || Beside(Who, { TEXT("Sweet Veil") }, true);
	case EStatus::Frozen: return bSun || Guards(Who, { TEXT("Magma Armor") });
	case EStatus::Burned: return Guards(Who, { TEXT("Water Veil"), TEXT("Water Bubble"), TEXT("Thermal Exchange") });
	case EStatus::Poisoned: return Guards(Who, { TEXT("Immunity"), TEXT("Pastel Veil") }) || Beside(Who, { TEXT("Pastel Veil") }, true);
	default: return false;
	}
}

bool FBattle::Loves(int Who, bool bCan)
{
	const int A = Mon(Who).Gender, B = Mon(Facing(Who)).Gender; if (A > 1 || B > 1 || A == B || Vol[Who].bLoves || Guards(Who, { TEXT("Oblivious"), TEXT("Aroma Veil") }) || Beside(Who, { TEXT("Aroma Veil") }, true)) return false;
	if (!bCan) { Vol[Who].bLoves = true; Vol[Who].Bond[ByLove] = Facing(Who); Both(TEXT("in_love"), Who); } return true;
}

void FBattle::Touched(int Who) // it has touched the foe
{
	const int Foe = Facing(Who); const auto Gives = [&](EStatus S) { Proves(Foe, [&] { return Afflict(Who, (int)S, Foe); }); };
	if (Any(Foe, { TEXT("Rough Skin"), TEXT("Iron Barbs") })) Proves(Foe, [&] { return Aches(Who, 8, TEXT("was_hurt")); });
	if (Down(Foe) && Has(Foe, TEXT("Aftermath")) && !Has(Who, TEXT("Damp"))) Proves(Foe, [&] { return Aches(Who, 4, TEXT("was_hurt")); });
	if (Holds(Foe, 540) && !Down(Who) && !Has(Who, TEXT("Magic Guard"))) { Duo(TEXT("hurt_by"), Who, Dex.Items[540]); Hurt(Who, Part(Who, 6)); if (!Down(Who)) Eat(Who); } // Rocky Helmet
	if (Down(Who)) return;
	const struct { const TCHAR* Name; EStatus S; } Gifts[] = { { TEXT("Static"), EStatus::Paralyzed }, { TEXT("Poison Point"), EStatus::Poisoned }, { TEXT("Flame Body"), EStatus::Burned } };
	for (const auto& G : Gifts) if (Has(Foe, G.Name) && Below(100) < 30) Gives(G.S);
	if (Has(Foe, TEXT("Effect Spore")) && !HoldsNamed(Who, TEXT("Safety Goggles")) && !KindsType(Who, Grass) && !Has(Who, TEXT("Overcoat"))) { const int R = Below(100); if (R < 30) Gives(R > 20 ? EStatus::Poisoned : R > 10 ? EStatus::Paralyzed : EStatus::Asleep); }
	if (Has(Foe, TEXT("Cute Charm")) && !Down(Foe) && Below(100) < 30) Proves(Foe, [&] { return Loves(Who); });
	if (Any(Foe, { TEXT("Gooey"), TEXT("Tangling Hair") })) { Tell(Foe); Change(Who, SPEED, -1, true, true); }
	if (Any(Foe, { TEXT("Mummy"), TEXT("Lingering Aroma") }) && Ability(Who) != Ability(Foe) && !Fast(Dex.Abilities[Ability(Who)])) { Tell(Foe); Takes(Who, Ability(Foe)); }
	else if (Has(Foe, TEXT("Wandering Spirit")) && !Down(Foe) && !Fast(Dex.Abilities[Ability(Who)]) && !Any(Who, { TEXT("Wonder Guard"), TEXT("Wandering Spirit") })) { const int A = Ability(Who), B = Ability(Foe); Tell(Foe); Both(TEXT("swapped"), Foe); Vol[Who].Ability = B; Vol[Foe].Ability = A; Wakes(Foe); }
}

void FBattle::Struck(int Who, const FMove& V, int Before, bool bCritical) // one hit of a move, on the foe
{
	const int Foe = Facing(Who), Now = Mon(Foe).Now, Most = Dex.Most(Mon(Foe)); const bool bTouch = V.Flags & CONTACT, bShut = Guards(Foe, { TEXT("Shield Dust") });
	if (!Down(Foe) && !bShut)
	{
		if (bTouch && Any(Who, { TEXT("Poison Touch"), TEXT("Stun Shock") }) && Below(100) < 30) Proves(Who, [&] { return Afflict(Foe, (int)EStatus::Poisoned, Who); });
		if (Has(Who, TEXT("Toxic Chain")) && Below(100) < 30) Proves(Who, [&] { return Afflict(Foe, (int)EStatus::Poisoned, Who, true); });
	}
	if (HoldsNamed(Foe, TEXT("Air Balloon"))) { Both(TEXT("popped"), Foe); Spend(Foe); }
	if (bTouch) Touched(Who);
	if (Has(Foe, TEXT("Cursed Body")) && !Down(Who) && !Vol[Who].Disabled && !Has(Who, TEXT("Aroma Veil")) && !Beside(Who, { TEXT("Aroma Veil") }) && Known(Who, V.Number) && Below(100) < 30) { Tell(Foe); Vol[Who].Disabled = V.Number; Vol[Who].DisabledFor = 4; Both(TEXT("disabled"), Who, V.Name); }
	if (Has(Foe, TEXT("Innards Out")) && !Now && !Has(Who, TEXT("Magic Guard")) && !Down(Who)) { Tell(Foe); Both(TEXT("was_hurt"), Who); Hurt(Who, Before); }
	if (!Down(Who))
	{
		if (Has(Foe, TEXT("Cotton Down"))) { Tell(Foe); for (int W : All(Foe)) if (W != Foe && !Down(W)) Change(W, SPEED, -1, true, true); }
		if (Has(Foe, TEXT("Spicy Spray"))) Proves(Foe, [&] { return Afflict(Who, (int)EStatus::Burned, Foe); });
	}
	if (Has(Foe, TEXT("Sand Spit"))) Proves(Foe, [&] { return SetWeather(ECombatWeather::Sand, Holds(Foe, 283) ? 8 : 5); });
	if (Has(Foe, TEXT("Seed Sower"))) Proves(Foe, [&] { return SetLand(ELand::Grassy, Foe); });
	if (V.Category == 1 && Has(Foe, TEXT("Toxic Debris"))) Proves(Foe, [&] { return LayPoison(Who); });
	if (Down(Foe)) return;
	const auto Up = [&](std::initializer_list<TPair<int, int>> By) { Tell(Foe); for (const auto& C : By) Change(Foe, C.Key, C.Value, false, true); };
	const auto Hit = [&](std::initializer_list<int> Sorts) { for (int S : Sorts) if (V.Type == S) return true; return false; };
	if (Has(Foe, TEXT("Justified")) && Hit({ Dark })) Up({ { ATTACK, 1 } });
	if (Has(Foe, TEXT("Rattled")) && Hit({ Bug, Ghost, Dark })) Up({ { SPEED, 1 } });
	if (Has(Foe, TEXT("Stamina"))) Up({ { DEFENSE, 1 } });
	if (Has(Foe, TEXT("Water Compaction")) && Hit({ Water })) Up({ { DEFENSE, 2 } });
	if (Any(Foe, { TEXT("Steam Engine"), TEXT("Boiler") }) && Hit({ Fire, Water })) Up({ { SPEED, 6 } });
	if (Has(Foe, TEXT("Thermal Exchange")) && Hit({ Fire })) Up({ { ATTACK, 1 } });
	if (Has(Foe, TEXT("Weak Armor")) && V.Category == 1) Up({ { DEFENSE, -1 }, { SPEED, 1 } });
	if (Has(Foe, TEXT("Anger Point")) && bCritical && Stage[Foe][ATTACK] < 6) { Tell(Foe); Stage[Foe][ATTACK] = 6; Shows.Add({ EShow::Stat, Foe, 1 }); Both(TEXT("maxed"), Foe); }
	const bool bHalf = Before * 2 > Most && Now * 2 <= Most && !V.bPlain;
	if (bHalf && Has(Foe, TEXT("Berserk"))) Up({ { SPATTACK, 1 } });
	if (bHalf && Has(Foe, TEXT("Anger Shell"))) Up({ { DEFENSE, -1 }, { SPDEFENSE, -1 }, { ATTACK, 1 }, { SPATTACK, 1 }, { SPEED, 1 } });
	if (Has(Foe, TEXT("Color Change")) && V.Number != No::Struggle && !KindsType(Foe, V.Type)) { Tell(Foe); Vol[Foe].Types[0] = Vol[Foe].Types[1] = V.Type; Both(TEXT("type"), Foe, Dex.Types[V.Type]); }
	if (Has(Foe, TEXT("Electromorphosis")) || (Has(Foe, TEXT("Wind Power")) && OneOf(V.Number, Winds))) { Tell(Foe); Vol[Foe].bCharged = true; Both(TEXT("charging"), Foe); }
}

void FBattle::Felled(int Who) // its move made the foe faint
{
	const int A = Ability(Who); const auto Up = [&](int Stat) { if (Stage[Who][Stat] < 6) { Tell(Who); Change(Who, Stat, 1, false, true); } };
	if (Any(Who, { TEXT("Moxie"), TEXT("Chilling Neigh") }) || A == 266) Up(ATTACK); // both As Ones have the same name
	if (Has(Who, TEXT("Grim Neigh")) || A == 267) Up(SPATTACK);
	if (Any(Who, { TEXT("Beast Boost"), TEXT("Eelevate") })) { int Best = ATTACK; for (int S = DEFENSE; S <= SPEED; S++) if (Base(Who, S) > Base(Who, Best)) Best = S; Up(Best); }
}

// ---- the end of a turn ----

void FBattle::Close(int Who)
{
	FVolatile& B = Vol[Who]; for (int Foe : Foes(Who)) {
	if (Has(Who, TEXT("Bad Dreams")) && !Down(Foe) && Sleeps(Foe)) Proves(Who, [&] { return Aches(Foe, 8, TEXT("tormented")); });
	if (Has(Who, TEXT("Endless Nightmare")) && !Down(Foe)) Proves(Who, [&] { return Aches(Foe, Sleeps(Foe) ? 8 : 16, TEXT("tormented")); }); }
	if (const int With = Mate(Who); With >= 0 && Has(Who, TEXT("Healer")) && Mon(With).Status != EStatus::Well && Below(100) < 30) { Tell(Who); Ill(With, EStatus::Well); Both(TEXT("normal"), With); }
	if (Has(Who, TEXT("Speed Boost")) && !B.bFresh && Stage[Who][SPEED] < 6) { Tell(Who); Change(Who, SPEED, 1, false, true); }
	if (Has(Who, TEXT("Moody")))
	{
		TArray<int> Can[2]; for (int S = ATTACK; S <= EVASION; S++) { if (Stage[Who][S] < 6) Can[0].Add(S); if (Stage[Who][S] > -6) Can[1].Add(S); }
		const int Up = Can[0].Num() ? Can[0][Below(Can[0].Num())] : 0; Can[1].Remove(Up); const int Dn = Can[1].Num() ? Can[1][Below(Can[1].Num())] : 0;
		Tell(Who); if (Up) Change(Who, Up, 2, false, true); if (Dn) Change(Who, Dn, -1, false, true);
	}
	if (B.Slow && !--B.Slow) Both(TEXT("fast"), Who);
	if (const int* Last = Spent.Find(Key(Who)); Has(Who, TEXT("Harvest")) && Last && !Mon(Who).Item && Dex.Goods[*Last].Pocket == 3 && (Weather() == ECombatWeather::Sun || Below(2))) { Tell(Who); Gets(Who, *Last, true); Both(TEXT("harvested"), Who, Dex.Items[Mon(Who).Item]); Eat(Who); }
}
