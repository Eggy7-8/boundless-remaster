// Moves that shield, lock, or do their work later. What is said comes from the ROM; which move a substitute or a shield lets through is in its moves' flags
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
constexpr int CONTACT = 1, SHIELDED = 8, SOUND = 0x100, FLIES = 0x200, HEALS = 0x1000, PSYCHIC = 13, FLYING = 2;
bool IsShield(int Guard) { return Guard && Guard != No::Endure && Guard != No::MagicCoat && Guard != No::Snatch; }
}

FSaid FBattle::Barred(int Who, int Number, bool bNow)
{
	const FMove& V = Dex.Moves[Number]; const FVolatile& B = Vol[Who]; const auto No = [&](const TCHAR* Words) { return Told(Words, Who, V.Name); }; if (Number == No::Struggle) return {};
	if (B.Disabled == Number) return No(TEXT("disable_bars"));
	if (B.Unhealed && V.Flags & HEALS) return No(TEXT("heal_bars"));
	if (B.Choked && V.Flags & SOUND) return No(TEXT("chop_bars"));
	if (B.Taunted && !V.Category && V.Effect != Fx::MeFirst) return No(TEXT("taunt_bars"));
	for (int W : Foes(Who)) if (Vol[W].bSeals && Known(W, Number)) return No(TEXT("seal_bars"));
	if (Rooms[Heavy] && V.Flags & FLIES) return No(TEXT("gravity_bars"));
	if (Number == No::Belch && !Ate.Contains(Key(Who))) return No(TEXT("belch_bars"));
	if (bNow) return {};
	if (B.Encored && B.Encored != Number) return Told(TEXT("only"), Who, Dex.Moves[B.Encored].Name);
	if (const int Only = Choice(Who); Only && Only != Number && Known(Who, Only)) return Told(TEXT("only"), Who, Dex.Moves[Only].Name);
	if (Holds(Who, 813) && !V.Category) return { TEXT("The effects of the Assault Vest prevent\nstatus moves from being used!") };
	if (B.bTormented && B.Last == Number) return No(TEXT("torment_bars"));
	if ((Number == No::GigatonHammer || Number == No::BloodMoon) && B.Last == Number) return No(TEXT("twice_bars"));
	return {};
}

bool FBattle::Shuts(int Who, const FMove& V)
{
	const int Foe = Facing(Who), With = Mate(Foe); const bool bWith = With >= 0 && !IsShield(Vol[Foe].Guard) && (Vol[With].Guard == No::WideGuard || Vol[With].Guard == No::QuickGuard); int& G = Vol[bWith ? With : Foe].Guard; if (!IsShield(G)) return false; const bool bTouch = V.Flags & CONTACT;
	if (V.Effect == Fx::Feint || V.Effect == Fx::FuryDrop || V.Effect == Fx::Vanish) { G = 0; Both(V.Number == No::Feint ? TEXT("feinted") : TEXT("broke"), Foe); return false; }
	if (!(V.Flags & SHIELDED) || (bTouch && Any(Who, { TEXT("Unseen Fist"), TEXT("One Blow"), TEXT("Rapid Flow") }))) return false;
	if (G == No::WideGuard ? V.Target != 4 && V.Target != 5 : G == No::QuickGuard ? Urgency(Who, V.Number) < 10 : (G == No::KingsShield || G == No::Obstruct) && !V.Category) return false;
	Both(G == No::WideGuard ? TEXT("wide_saves") : G == No::QuickGuard ? TEXT("quick_saves") : TEXT("guards"), Foe); if (!bTouch) return true;
	if (G == No::KingsShield) Change(Who, ATTACK, -1, true, true);
	if (G == No::Obstruct) Change(Who, DEFENSE, -2, true, true);
	if (G == No::SpikyShield) Aches(Who, 8, TEXT("was_hurt"));
	if (G == No::BanefulBunker) Afflict(Who, (int)EStatus::Poisoned, Foe);
	return true;
}

bool FBattle::Refuses(int Who, const FMove& V)
{
	const int Foe = Facing(Who); const FVolatile& Mine = Vol[Who]; const FVolatile& Its = Vol[Foe]; const auto Veiled = [&](bool bToo = false) { return Guards(Foe, { TEXT("Aroma Veil") }) || Beside(Foe, { TEXT("Aroma Veil") }, true) || (bToo && Guards(Foe, { TEXT("Oblivious") })); };
	const FMon& M = Mon(Who); if (Rooms[Heavy] && V.Flags & FLIES) return true;
	switch (V.Effect)
	{
	case Fx::Gravity: return Rooms[Heavy] > 0;
	case Fx::Conversion: case Fx::Conversion2: return !Guises(Who, V).Num();
	case Fx::Camouflage: return Types(Who)[0] == Around()[1] && Types(Who)[1] == Around()[1];
	case Fx::Stockpile: return Mine.Stock > 2;
	case Fx::SpitUp: return !Mine.Stock;
	case Fx::Swallow: return !Mine.Stock || Sated(Who);
	case Fx::MiracleEye: return Its.bMiracle;
	case Fx::Acupressure: for (int S = ATTACK; S <= EVASION; S++) if (Stage[Who][S] < 6) return false; return true;
	case Fx::PsychoShift: return M.Status == EStatus::Well || !CanAfflict(Foe, M.Status, Who);
	case Fx::LastResort: { const FSlots All = Slots(Who); return All.Num() < 2 || !Known(Who, V.Number) || All.ContainsByPredicate([&](const FSlot* S) { return S->Move != V.Number && !Mine.Did.Contains(S->Move); }); }
	case Fx::Telekinesis: { const FString& N = Kind(Foe).Name; return Its.Floats || Its.bRooted || Its.bFelled || N == TEXT("Diglett") || N == TEXT("Dugtrio") || N == TEXT("Sandygast") || N == TEXT("Palossand"); }
	case Fx::Terrain: return V.Number != No::MagicRoom && Land == LandOf(V.Number);
	case Fx::Trick: return (!M.Item && !Mon(Foe).Item) || Stuck(Who) || Stuck(Foe);
	case Fx::Bestow: return !M.Item || Mon(Foe).Item || Stuck(Who);
	case Fx::Recycle: return M.Item || !Spent.Contains(Key(Who));
	case Fx::Fling: return !Item(Who) || Stuck(Who) || !Dex.Goods[M.Item].Weight;
	case Fx::NaturalGift: return !Item(Who) || Dex.Goods[M.Item].Pocket != 3 || !Dex.Goods[M.Item].Gift;
	case Fx::Guard: case Fx::Endure: case Fx::WideGuard: case Fx::QuickGuard: return bLast;
	case Fx::Substitute: return Mine.Doll || Mon(Who).Now <= Part(Who, 4);
	case Fx::Disable: return Its.Disabled || Veiled() || !Spited(Foe);
	case Fx::Encore: { const int Not[] = { 102, 118, 119, 144, 165, 166, 214, 227, 267, 274, 382, 383 }; return Its.Encored || Veiled() || OneOf(Its.Last, Not) || !Spited(Foe); }
	case Fx::Taunt: return Its.Taunted || Veiled(true);
	case Fx::Torment: return Its.bTormented || Veiled();
	case Fx::HealBlock: return Its.Unhealed || Veiled();
	case Fx::Embargo: return Its.Embargoed > 0;
	case Fx::Imprison: return Mine.bSeals;
	case Fx::LockOn: return Mine.Sure > 0 && By(Who, ByAim, Foe);
	case Fx::Perish: for (int W : All(Who)) if (!Down(W) && !Vol[W].Perish && !(W == Who ? Has(W, TEXT("Soundproof")) : Guards(W, { TEXT("Soundproof") }))) return false; return true;
	case Fx::Wish: return Spots[Who].WishIn > 0;
	case Fx::Delayed: return Spots[Foe].HitIn > 0;
	case Fx::Phaze: return !Drags(Foe, true);
	case Fx::Transform: return !Becomes(Who, true);
	case Fx::Mimic: { const int Not[] = { 0, 102, 118, 144, 165, 166, 448 }; return Mine.Shape || Mine.MimicAt >= 0 || OneOf(Its.Last, Not) || Known(Who, Its.Last) || !Known(Who, V.Number); }
	case Fx::Sketch: { const int Not[] = { 0, 165, 166, 448 }; return Mine.Shape || OneOf(Its.Last, Not) || Known(Who, Its.Last) || !Known(Who, V.Number); }
	case Fx::SleepTalk: return !Sleeps(Who);
	case Fx::Escape: return Trainer || !Lone() || Trapped(Who);
	case Fx::BatonPass: case Fx::HealingWish: case Fx::LunarDance: return !Reserve(Who).Num();
	}
	if (V.Number == No::StrengthSap) return Stage[Foe][ATTACK] == -6;
	const int I = Mine.Shape ? Mine.Shape : M.Index; return (V.Number == No::HyperspaceFury && I != 1544) || (V.Number == No::AuraWheel && I != 890 && I != 1466); // Hoopa Unbound, Morpeko
}

bool FBattle::Works(int Who, const FMove& V)
{
	const int Foe = Facing(Who), Late = Vol[Foe].bMoved; FVolatile& Mine = Vol[Who]; FVolatile& Its = Vol[Foe]; // Late: a turn that the foe has already had does not count
	const auto Room = [&](ERoom R, const TCHAR* On, const TCHAR* Off) { Rooms[R] = Rooms[R] ? 0 : 5; Say(Dex.Said[Rooms[R] ? On : Off]); return true; };
	switch (V.Effect)
	{
	case Fx::Conversion: case Fx::Conversion2: case Fx::Camouflage: { const TArray<int> Can = V.Effect == Fx::Camouflage ? TArray<int>{ Around()[1] } : Guises(Who, V); const int To = Can[Below(Can.Num())]; Mine.Types[0] = Mine.Types[1] = To; Both(TEXT("type"), Who, Dex.Types[To]); return true; }
	case Fx::Stockpile:
	{
		Mine.Stock++; Both(TEXT("stocked"), Who, FString::FromInt(Mine.Stock)); const int Of[] = { DEFENSE, SPDEFENSE };
		for (int i : { 0, 1 }) { const int Was = Stage[Who][Of[i]]; Change(Who, Of[i], 1, false, true); Mine.Stocked[i] += Stage[Who][Of[i]] - Was; } return true;
	}
	case Fx::Swallow: Restore(Who, Mine.Stock > 2 ? Dex.Most(Mon(Who)) : Part(Who, Mine.Stock > 1 ? 2 : 4)); Both(TEXT("restored"), Who); Unstock(Who); return true;
	case Fx::MiracleEye: Its.bMiracle = true; Both(TEXT("identified"), Foe); return true;
	case Fx::Acupressure: { TArray<int> Can; for (int S = ATTACK; S <= EVASION; S++) if (Stage[Who][S] < 6) Can.Add(S); Change(Who, Can[Below(Can.Num())], 2, false, true); return true; }
	case Fx::PsychoShift: { const EStatus S = Mon(Who).Status; Afflict(Foe, (int)S, Who, Mine.Toxic > 0); Ill(Who, EStatus::Well); Both(TEXT("normal"), Who); return true; }
	case Fx::PowerTrick: { const int A = Base(Who, ATTACK, true), B = Base(Who, DEFENSE, true); Mine.Stats[ATTACK] = B; Mine.Stats[DEFENSE] = A; Both(TEXT("turned_trick"), Who); return true; }
	case Fx::GuardSplit: case Fx::PowerSplit:
		for (int S : { V.Effect == Fx::GuardSplit ? DEFENSE : ATTACK, V.Effect == Fx::GuardSplit ? SPDEFENSE : SPATTACK }) Mine.Stats[S] = Its.Stats[S] = FMath::Max(1, (Base(Who, S, true) + Base(Foe, S, true)) / 2);
		Both(V.Effect == Fx::GuardSplit ? TEXT("guard_split") : TEXT("power_split"), Who); return true;
	case Fx::Telekinesis: Its.Floats = 3; Both(TEXT("hurled"), Foe); return true;
	case Fx::Curl: Mine.bCurled = true; return false;
	case Fx::Roost:
		if (KindsType(Who, FLYING) && !Sated(Who)) { const int A = Types(Who)[0], B = Types(Who)[1], To = A != FLYING ? A : B != FLYING ? B : 0; Mine.Under[0] = Mine.Types[0]; Mine.Under[1] = Mine.Types[1]; Mine.Types[0] = Mine.Types[1] = To; Mine.bPerched = true; }
		return false;
	case Fx::Gravity: Rooms[Heavy] = 5; Say(Dex.Said[TEXT("gravity")]); for (int W : All(Who)) if (Falls(W) && !Down(W)) Both(TEXT("gravity_down"), W); return true;
	case Fx::TrickRoom: if (Rooms[Twisted]) return Room(Twisted, TEXT("untwisted"), TEXT("untwisted")); Rooms[Twisted] = 5; Both(TEXT("twisted"), Who); return true;
	case Fx::WonderRoom: return Room(Wondrous, TEXT("wonder"), TEXT("no_wonder"));
	case Fx::Terrain: if (V.Number != No::MagicRoom) return SetLand(LandOf(V.Number), Who); return Room(Magical, TEXT("magic"), TEXT("no_magic"));
	case Fx::Trick:
	{
		if (Mon(Foe).Item && !CanTake(Foe)) { Tell(Foe); Both(TEXT("not_stolen"), Foe); return true; }
		const int A = Mon(Who).Item, B = Mon(Foe).Item; Lose(Who); Lose(Foe); if (B) Gets(Who, B); if (A) Gets(Foe, A); Both(TEXT("exchanged"), Who);
		for (int W : { Who, Foe }) if (Mon(W).Item) Both(TEXT("obtained"), W, Dex.Items[Mon(W).Item]); Eat(Foe); return true;
	}
	case Fx::Bestow: { const int A = Mon(Who).Item; Lose(Who); Gets(Foe, A); Duo(TEXT("received"), Foe, Dex.Items[A]); Eat(Foe); return true; }
	case Fx::Recycle: Gets(Who, Spent[Key(Who)], true); Both(TEXT("found"), Who, Dex.Items[Mon(Who).Item]); return true;
	case Fx::Guard: case Fx::Endure: case Fx::WideGuard: case Fx::QuickGuard:
		if (Below(1 << FMath::Min(8, Mine.Row))) { Mine.Row = 0; Say(Dex.Said[TEXT("failed")]); return true; }
		Mine.Row++; Mine.Guard = V.Number; Both(V.Effect == Fx::Endure ? TEXT("braced") : V.Effect == Fx::WideGuard ? TEXT("wide") : V.Effect == Fx::QuickGuard ? TEXT("quick") : TEXT("guarded"), Who); return true;
	case Fx::MagicCoat: Mine.Guard = V.Number; Both(TEXT("coat"), Who); return true;
	case Fx::Snatch: Mine.Guard = V.Number; Both(TEXT("snatches"), Who); return true;
	case Fx::Substitute: Mine.Doll = Part(Who, 4); Hurt(Who, Mine.Doll); Unbind(Who, false); Both(TEXT("doll"), Who); return true;
	case Fx::Disable: Its.Disabled = Its.Last; Its.DisabledFor = 4 + Late; Both(TEXT("disabled"), Foe, Dex.Moves[Its.Last].Name); return true;
	case Fx::Encore: Its.Encored = Its.Last; Its.EncoredFor = 3 + Late; Both(TEXT("encored"), Foe); return true;
	case Fx::Taunt: Its.Taunted = 3 + Late; Both(TEXT("taunted"), Foe); return true;
	case Fx::Torment: Its.bTormented = true; Both(TEXT("torment"), Foe); return true;
	case Fx::HealBlock: Its.Unhealed = 5; Both(TEXT("unhealed"), Foe); return true;
	case Fx::Embargo: Its.Embargoed = 5; Both(TEXT("embargo"), Foe); return true;
	case Fx::Imprison: Mine.bSeals = true; Both(TEXT("seals"), Who); return true;
	case Fx::DestinyBond: Mine.bBond = true; Both(TEXT("bond"), Who); return true;
	case Fx::Grudge: Mine.bGrudge = true; Both(TEXT("grudge"), Who); return true;
	case Fx::LockOn: Mine.Sure = 2; Mine.Bond[ByAim] = Foe; Duo(TEXT("aims"), Who); return true;
	case Fx::Perish: for (int W : All(Who)) if (!Vol[W].Perish && !Down(W) && !(W == Who ? Has(W, TEXT("Soundproof")) : Guards(W, { TEXT("Soundproof") }))) Vol[W].Perish = 4; Say(Dex.Said[TEXT("perish")]); return true;
	case Fx::Wish: { FSpot& S = Spots[Who]; S.WishIn = 2; S.WishBy = FMath::Max(1, Dex.Most(Mon(Who)) / 2); S.Wisher = Dex.Name(Mon(Who)); return true; }
	case Fx::Phaze: Drags(Foe); return true;
	case Fx::Transform: Becomes(Who); return true;
	case Fx::Mimic: Mine.MimicAt = Slots(Who).IndexOfByKey(Known(Who, V.Number)); Mine.Mimic = { Its.Last, FMath::Min(5, Dex.Moves[Its.Last].PP) }; Both(TEXT("learned"), Who, Dex.Moves[Its.Last].Name); return true;
	case Fx::Sketch: *Known(Who, V.Number) = { Its.Last, Dex.Moves[Its.Last].PP }; Both(TEXT("sketched"), Who, Dex.Moves[Its.Last].Name); return true;
	case Fx::Escape: Ends(EEnd::Away); Both(TEXT("fled"), Who); return true;
	case Fx::BatonPass: Pivots(Who, true); return true;
	case Fx::HealingWish: case Fx::LunarDance: Spots[Who].Gift = V.Number; Hurt(Who, Mon(Who).Now); return true;
	}
	if (V.Number == No::ShoreUp && Weather() == ECombatWeather::Sand && !Sated(Who)) { Restore(Who, Scale(Dex.Most(Mon(Who)), 2732)); Both(TEXT("restored"), Who); return true; }
	if (V.Number != No::StrengthSap) return false;
	int By = FDex::Staged(Base(Foe, ATTACK), Stage[Foe][ATTACK]); if (Holds(Who, 296)) By = Scale(By, 5324); Change(Foe, ATTACK, -1, true, true); // Big Root
	if (Has(Foe, TEXT("Liquid Ooze"))) { if (!Has(Who, TEXT("Magic Guard"))) { Tell(Foe); Both(TEXT("ooze"), Who); Hurt(Who, By); } }
	else if (!Sated(Who)) { Restore(Who, By); Both(TEXT("drained"), Foe); }
	return true;
}

// ---- the last ones ----

const int (&FBattle::Around())[3] // shortcut: no puddles, snow or ice underfoot, as no battle is fought on them yet; when one is
{
	static const int All[][3] = { { 161, 0, (int)EStatus::Paralyzed }, { 89, 4, -ACCURACY }, { 157, 5, 0 }, { 402, 11, (int)EStatus::Asleep }, { 56, 10, -ATTACK }, { 426, 4, -SPEED }, { 59, 14, (int)EStatus::Frozen }, { 58, 14, (int)EStatus::Frozen },
		{ 85, 12, (int)EStatus::Paralyzed }, { 412, 11, (int)EStatus::Asleep }, { 585, 17, -SPATTACK }, { 94, 13, -SPEED } }; // as EPlace, then as ELand; the last: a status, a stat that falls, 0: flinching
	return All[Land != ELand::None ? OnIce + (int)Land : Place];
}

TArray<int> FBattle::Guises(int Who, const FMove& V)
{
	TArray<int> R; const int Last = Vol[Facing(Who)].Last; if (V.Effect == Fx::Conversion) { for (const FSlot* S : Slots(Who)) if (S->Move != V.Number && !KindsType(Who, Dex.Moves[S->Move].Type)) R.AddUnique(Dex.Moves[S->Move].Type); return R; }
	if (Last) for (int T = 0; T < Dex.Types.Num(); T++) if (Dex.Chart[Dex.Moves[Last].Type][T] < 4 && !KindsType(Who, T)) R.Add(T); return R;
}

void FBattle::Unstock(int Who)
{
	FVolatile& B = Vol[Who]; if (!B.Stock || Down(Who)) return; Stage[Who][DEFENSE] = FMath::Max(-6, Stage[Who][DEFENSE] - B.Stocked[0]); Stage[Who][SPDEFENSE] = FMath::Max(-6, Stage[Who][SPDEFENSE] - B.Stocked[1]);
	B.Stock = B.Stocked[0] = B.Stocked[1] = 0; Both(TEXT("unstocked"), Who);
}

void FBattle::Lands(int Who) { if (Grounded(Who)) return; Falls(Who); Vol[Who].bFelled = true; Both(TEXT("straight_down"), Who); }

void FBattle::Lifts(int Who, const FMove& V)
{
	const int Foe = Facing(Who); if (Down(Foe) || Vol[Foe].Doll || Weight(Foe) >= 2000 || Rooms[Heavy]) return Say(Dex.Said[TEXT("failed")]);
	if (Away(Foe) != EAway::Here && !Reaches(Who, V)) return Dodges(Foe); if (Shuts(Who, V)) return;
	if (const int Chance = Aim(Who, V); Chance <= 100 && Below(100) >= Chance) return Dodges(Foe);
	Duo(TEXT("sky_drop"), Who); Vol[Who].Locked = V.Number; Vol[Who].bReady = true; Vol[Foe].bLifted = true; Vol[Foe].Bond[ByLift] = Who; Vol[Foe].Locked = 0; Pending[Foe] = 0; Shows.Add({ EShow::Hide, Who, 1 }); Shows.Add({ EShow::Hide, Foe, 1 });
}

void FBattle::Frees(int Who) { if (!Vol[Who].bLifted) return; Vol[Who].bLifted = false; if (Down(Who)) return; Shows.Add({ EShow::Hide, Who, 0 }); Both(TEXT("sky_free"), Who); }

void FBattle::Follows(int Who, const FMove& V, bool bReached) // what else a hit does; bReached: the foe stands, and no substitute took it
{
	const int Foe = Facing(Who); FVolatile& B = Vol[Who]; FVolatile& T = Vol[Foe]; if (V.Effect == Fx::SkyDrop) Frees(Foe);
	if (V.Effect == Fx::Uproar && !B.Roar) { B.Roar = 3; Both(TEXT("uproar"), Who); for (int W : All(Who)) if (Mon(W).Status == EStatus::Asleep && !Down(W)) { Ill(W, EStatus::Well); Both(TEXT("uproar_woke"), W); } }
	switch (V.Number)
	{
	case No::PayDay: if (!(Who & 1)) Coins += 5 * Mon(Who).Level; Say(Dex.Said[TEXT("coins")]); break;
	case No::PlasmaFists: bIons = true; Say(Dex.Said[TEXT("ions")]); break;
	case No::ScaleShot: Change(Who, DEFENSE, -1, false, true); Change(Who, SPEED, 1, false, true); break;
	case No::GlaiveRush: B.bExposed = true; break;
	case No::RelicSong: if (int& I = Mon(Who).Index; !B.Shape && (I == 648 || I == 702)) { I = I == 648 ? 702 : 648; Shows.Add({ EShow::Shape, Who, Dex.Pictures.Contains(I) ? I : 648 }); Both(TEXT("new_look"), Who); } break; // shortcut: Meloetta's picture stays the same; when the game has one of it
	}
	if (!bReached) return;
	switch (V.Number)
	{
	case No::SmackDown: case No::ThousandArrows: Lands(Foe); break;
	case No::SaltCure: if (!T.bSalted) { T.bSalted = true; Both(TEXT("salted"), Foe); } break;
	case No::SyrupBomb: if (!T.Syrup) { T.Syrup = 3; Both(TEXT("syrup"), Foe); } break;
	case No::EerieSpell: if (FSlot* S = Spited(Foe)) { const int By = FMath::Min(3, S->PP); S->PP -= By; Say(Dex.Both[TEXT("spite")][Side(Foe)], { Dex.Name(Mon(Foe)), Dex.Moves[S->Move].Name, FString::FromInt(By) }); } break;
	case No::SecretPower:
	{
		const int Does = Around()[2]; if (V.bPlain || Guards(Foe, { TEXT("Shield Dust") }) || Below(100) >= 30) break;
		if (Does > 0) Afflict(Foe, Does, Who); else if (Does) Change(Foe, -Does, -1, true, false); else bFlinched[Foe] = true; break;
	}
	}
}

// ---- calling and copying ----

int FBattle::Called(int Who, const FMove& V)
{
	// shortcut: the lists of what cannot be called are the ones of the games since the sixth generation; when Boundless's own are found
	const int Lone[] = { 68, 165, 166, 168, 182, 194, 197, 203, 214, 243, 264, 266, 267, 270, 271, 274, 289, 343, 364, 382, 383, 415, 469, 476, 495, 501, 511, 516, 546, 547, 548, 555, 588, 596, 601, 661, 668, 792 }, Drowsy[] = { 117, 118, 119, 253, 264, 274, 382, 383, 448, 562 };
	const auto May = [&](int N) { return N && N != V.Number && (bDouble || Dex.Moves[N].Effect != Fx::AllySwitch) && Made(Dex.Moves[N]) && !Dex.Moves[N].Name.StartsWith(TEXT("-")) && !Dex.Moves[N].Name.IsEmpty(); }; const auto Free = [&](int N) { return May(N) && Copyable(N) && !OneOf(N, Lone); };
	const int Foe = Facing(Who), Its = Pending[Foe]; TArray<int> Can;
	switch (V.Effect)
	{
	case Fx::Metronome: for (int N = 1; N < Dex.Moves.Num(); N++) if (Free(N)) Can.Add(N); break;
	case Fx::MirrorMove: if (May(Vol[Foe].Last) && Dex.Moves[Vol[Foe].Last].Flags & 0x40) Can.Add(Vol[Foe].Last); break;
	case Fx::SleepTalk: for (const FSlot* S : Slots(Who)) if (May(S->Move) && !(Dex.Moves[S->Move].Flags & 2) && !OneOf(S->Move, Drowsy)) Can.Add(S->Move); break;
	case Fx::Assist: for (const FMon& M : Rest(Who)) if (&M != &Mon(Who)) for (const FSlot& S : M.Moves) if (Free(S.Move) && !(Dex.Moves[S.Move].Flags & 2)) Can.Add(S.Move); break;
	case Fx::MeFirst: if (May(Its) && Dex.Moves[Its].Category && Copyable(Its) && Dex.Moves[Its].Effect != Fx::MetalBurst && Its != 562) Can.Add(Its); break;
	}
	return Can.Num() ? Can[Below(Can.Num())] : 0;
}

bool FBattle::Becomes(int Who, bool bPreview)
{
	const int Foe = Facing(Who); FVolatile& B = Vol[Who]; FVolatile& T = Vol[Foe]; if (Down(Foe) || B.Shape || T.Shape || T.Doll) return false; if (bPreview) return true;
	B.Shape = KindIndex(Foe); B.Types[0] = Types(Foe)[0]; B.Types[1] = Types(Foe)[1]; B.Ability = Ability(Foe); B.bFocused = T.bFocused; B.MimicAt = -1; B.Disabled = 0;
	for (int S = ATTACK; S <= SPEED; S++) B.Stats[S] = Base(Foe, S, true); FMemory::Memcpy(Stage[Who], Stage[Foe], sizeof(Stage[Who]));
	B.Moves.Reset(); for (const FSlot* S : Slots(Foe)) B.Moves.Add({ S->Move, FMath::Min(5, Dex.Moves[S->Move].PP) });
	Shows.Add({ EShow::Shape, Who, B.Shape, Mon(Foe).Index }); Duo(TEXT("transforms"), Who); return true;
}

// ---- hiding, and coming and going in the middle of a turn ----

FBattle::EAway FBattle::Away(int Who)
{
	using enum EAway; if (Vol[Who].bLifted) return Air; if (!Vol[Who].bReady) return Here;
	switch (Dex.Moves[Vol[Who].Locked].Effect) { case Fx::Fly: case Fx::Bounce: case Fx::SkyDrop: return Air; case Fx::Dig: return Ground; case Fx::Dive: return Water; case Fx::Vanish: return Gone; default: return Here; }
}

bool FBattle::Reaches(int Who, const FMove& V)
{
	using enum EAway; const int Foe = Facing(Who), N = V.Number, E = V.Effect; if ((Vol[Who].Sure && By(Who, ByAim, Foe)) || Has(Who, TEXT("No Guard")) || Has(Foe, TEXT("No Guard")) || (N == 92 && KindsType(Who, 3)) || Vol[Foe].bLifted) return true;
	switch (Away(Foe))
	{
	case Air: return E == Fx::Gust || E == Fx::Twister || E == Fx::Thunder || E == Fx::Hurricane || E == Fx::SkyUppercut || N == No::SmackDown || N == No::ThousandArrows;
	case Ground: return E == Fx::Quake || E == Fx::Magnitude || N == No::Fissure;
	case Water: return E == Fx::Surf || N == No::Whirlpool;
	default: return Away(Foe) == Here;
	}
}

TArray<int> FBattle::Reserve(int Who)
{
	TArray<int> R; const TArray<FMon>& Its = Rest(Who); const bool bOwn = &Its == &Party; for (int i = 0; i < Its.Num(); i++) if (Its[i].Now > 0 && !(bOwn && (i == Active || i == Member(2)))) R.Add(i); return R;
}

void FBattle::Leave(int Who)
{
	FMon& M = Mon(Who); Shows.Add({ EShow::Leave, Who }); if (M.Index == 702) M.Index = 648;
	if (Has(Who, TEXT("Natural Cure"))) { M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; Toxic.Remove(Key(Who)); }
	if (Has(Who, TEXT("Regenerator"))) M.Now = FMath::Min(Dex.Most(M), M.Now + Dex.Most(M) / 3);
	if (M.Status == EStatus::Asleep) M.Sleep = M.SleepFirst;
}

void FBattle::Trade(int Who, int To, bool bPass, bool bDragged)
{
	const FVolatile Was = Vol[Who]; int Stages[8]; FMemory::Memcpy(Stages, Stage[Who], sizeof(Stages)); Drop(Who);
	if (Member(Who) >= 0) Enter(To, bDragged, Who);
	else
	{
		FMon& M = Mon(Who); ::Swap(M, Rest(Who)[To]); Clear(Who); Vol[Who].Toxic = Toxic.Contains(Key(Who)); bFaintSeen[Who] = false; Meets(Who); const FTrainer& T = Boss(Who);
		if (!bDragged) Say(Dex.Said[TEXT("sent")], { T.Kind, T.Name, Dex.Name(M) }); Shows.Add({ EShow::Come, Who, 0, MegaForm(Who), {}, M });
	}
	if (bDragged) Both(TEXT("dragged"), Who);
	if (bPass)
	{
		FVolatile& B = Vol[Who]; FMemory::Memcpy(Stage[Who], Stages, sizeof(Stages)); if (!Was.Ability) B.Ability = 0;
		B.Confused = Was.Confused; B.Doll = Was.Doll; B.Perish = Was.Perish; B.Rise = Was.Rise; B.Sure = Was.Sure; B.Embargoed = Was.Embargoed; B.Unhealed = Was.Unhealed;
		B.bFocused = Was.bFocused; B.bSeeded = Was.bSeeded; B.bRooted = Was.bRooted; B.bRinged = Was.bRinged; B.bCursed = Was.bCursed; B.bHeld = Was.bHeld; FMemory::Memcpy(B.Bond, Was.Bond, sizeof(B.Bond));
	}
	Arrive(Who);
}

void FBattle::Hunted(int Who) // Pursuit, by a foe that has not moved yet
{
	for (int Foe : Foes(Who))
	{
		const int At = bDouble ? Plan[Foe].A : NextSlot; if (Down(Who) || (bDouble ? !Queue.Contains(Foe) || Chosen[Foe] != Who : NextUp != Foe) || At < 0 || Vol[Foe].Locked || Vol[Foe].bRest || Dex.Moves[Slots(Foe)[At]->Move].Effect != Fx::Pursuit) continue;
		if (Member(Foe) < 0 || (bDouble && Plan[Foe].bMega)) Megas(1 << Foe); Drop(Foe); TGuardValue<bool> Hunts(bHunts, true); Use(Foe, At);
	}
}

void FBattle::Pivots(int Who, bool bPass)
{
	if (End != EEnd::No || Over() || Down(Who)) return;
	if (Who & 1 && !Trainer) { if (Mover >= 0 && Mover != Who && Lone()) { Ends(EEnd::Away); Both(TEXT("fled"), Who); } return; } // a wild one that is frightened away; its own U-turn only hits
	const TArray<int> Can = Reserve(Who); if (!Can.Num()) return;
	if (!bPass) Hunted(Who); if (Down(Who) || Over()) return;
	Say(Dex.Both[TEXT("went_back")][Side(Who)], { Dex.Name(Mon(Who)), Member(Who) < 0 ? Boss(Who).Name : Dex.Player }); Leave(Who); Drop(Who);
	if (Member(Who) < 0) return Trade(Who, Can[Below(Can.Num())], bPass);
	bPivot = true; Asks = Who; bPasses = bPass;
}

bool FBattle::Drags(int Who, bool bPreview)
{
	const bool bHolds = Guards(Who, { TEXT("Suction Cups"), TEXT("Guard Dog") }); const TArray<int> Can = Reserve(Who);
	if (Down(Who) || !(Trainer || Lone()) || (Trainer ? !Can.Num() : Mon(Who).Level > Mon(Facing(Who)).Level)) return false; if (bPreview) return true;
	if (bHolds || Vol[Who].bRooted) { if (bHolds) Tell(Who); Both(bHolds ? TEXT("anchors") : TEXT("root_holds"), Who); return true; }
	if (!Trainer) { Ends(EEnd::Away); Both(TEXT("fled"), Who); return true; }
	Leave(Who); Trade(Who, Can[Below(Can.Num())], false, true); return true;
}

void FBattle::Resume()
{
	const bool bGone = Fallen(); if (End != EEnd::No) return;
	if (bPivot && !Over()) { bMustSwitch = true; return; }
	bPivot = false; if (bDouble) { if (Swaps >= 0) SwapPlaces(Swaps); Swaps = -1; if (Over() || !Queue.Num()) return Finish(); const int By = Queue[0]; Queue.RemoveAt(0); bLast = !Queue.Num(); if (!Down(By)) Use(By, Plan[By].A); return Resume(); }
	if (NextUp < 0) return Finish();
	const int Who = NextUp; NextUp = -1; bLast = true; if (!bGone) Use(Who, NextSlot); Resume();
}

// ---- at the end of a turn ----

void FBattle::Comes(int Who) // what was foreseen or wished for
{
	FSpot& S = Spots[Who]; int From = Facing(Who); for (int W : Foes(Who)) if (Key(W) == S.HitKey) From = W; TGuardValue<int> Faces(Pair, From * 4 + Who); FMon& T = Mon(Who);
	if (S.HitIn && !--S.HitIn && !Down(Who))
	{
		const FMove V = Dex.Moves[S.HitMove]; const bool bHere = !Down(From) && Key(From) == S.HitKey; TGuardValue<int> Moving(Mover, From);
		Both(TEXT("took_attack"), Who, V.Name); const int Effect = HitType(From, V);
		if (!Effect) Both(TEXT("unaffected"), Who); else if (Away(Who) != EAway::Here || Below(100) >= Aim(From, V)) Dodges(Who);
		else
		{
			const bool bCritical = Below(24) == 0 && !Sides[Who].Time[LuckyChant] && !Guards(Who, { TEXT("Battle Armor"), TEXT("Shell Armor") }); const int (&Own)[2] = Dex.Kinds[S.Seer.Index].Types; const int Roll = Below(16);
			int By = bHere ? Blow(From, V, FMath::Max(1, Scale(V.Power, Might(From, V, V.Power))), bCritical, Roll, Effect) // shortcut: once it has left, only its own stats and types count; when somebody misses its Ability
				: FDex::Damage(S.Seer.Level, V.Power, Dex.Stat(S.Seer, SPATTACK), Guard(From, V, bCritical), bCritical, Roll, Own[0] == V.Type || Own[1] == V.Type, Effect, false);
			Shows.Add({ EShow::Hit, Who, Effect, int(bCritical) });
			if (int& Doll = Vol[Who].Doll) { Doll = FMath::Max(0, Doll - By); Both(Doll ? TEXT("doll_hit") : TEXT("doll_gone"), Who); }
			else { const bool bSturdy = By >= T.Now && Full(Who) && Guards(Who, { TEXT("Sturdy") }); Hurt(Who, bSturdy ? T.Now - 1 : By); if (bSturdy) { Tell(Who); Both(TEXT("endured"), Who); } }
			if (bCritical) Say(Dex.Said[TEXT("critical")]); if (Effect != 16) Say(Dex.Said[Effect > 16 ? TEXT("strong") : TEXT("weak")]); if (Effect > 16) Note(Who, 47); if (!Down(Who)) Eat(Who);
		}
	}
	if (S.WishIn && !--S.WishIn && !Down(Who) && !Sated(Who)) { Say(Dex.Both[TEXT("wished")][Side(Who)], { S.Wisher }); Restore(Who, S.WishBy); }
}

void FBattle::Expire(int Who)
{
	FVolatile& B = Vol[Who]; const FSlot* Again = Known(Who, B.Encored);
	if (B.Encored && (!--B.EncoredFor || !Again || !Again->PP)) { B.Encored = 0; Both(TEXT("encore_over"), Who); }
	if (B.Disabled && !--B.DisabledFor) { B.Disabled = 0; Both(TEXT("disable_over"), Who); }
	const auto Ends = [&](int& Left, const TCHAR* Words) { if (Left && !--Left && Words) Both(Words, Who); };
	Ends(B.Taunted, TEXT("taunt_over")); Ends(B.Unhealed, TEXT("heal_over")); Ends(B.Embargoed, TEXT("embargo_over")); Ends(B.Choked, nullptr); Ends(B.Sure, nullptr); if (!B.Embargoed) Eat(Who);
	if (B.bSalted) Aches(Who, KindsType(Who, 10) || KindsType(Who, 8) ? 4 : 8, TEXT("salt_hurt")); if (Down(Who)) return;
	if (B.Syrup) { B.Syrup--; Change(Who, SPEED, -1, true, false); }
	Ends(B.Floats, TEXT("unhurled")); if (B.bPerched) { B.bPerched = false; B.Types[0] = B.Under[0]; B.Types[1] = B.Under[1]; }
	if (B.Roar) { B.Locked = --B.Roar ? 253 : 0; Both(B.Roar ? TEXT("uproars") : TEXT("calmed"), Who); }
	if (B.Perish) { Both(TEXT("count"), Who, FString::FromInt(--B.Perish)); if (!B.Perish) Hurt(Who, Mon(Who).Now); }
}
