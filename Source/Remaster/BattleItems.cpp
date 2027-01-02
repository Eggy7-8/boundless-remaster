// What Pokemon hold in a battle: Berries, and moves that throw, take, swap or use up an item. What each item does when held or thrown comes from the ROM's item data
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
enum { Normal, Fighting, Flying, Poison, Ground, Rock, Bug, Ghost, Steel, Fire, Water, Grass, Electric, Psychic, Ice, Dragon, Dark, Fairy };
enum { FIGY = 14, IAPAPA = 18, OCCA, CHILAN = 35, LIECHI, APICOT = 40, LANSAT, STARF, ENIGMA, MICLE, CUSTAP, JABOCA, ROWAP }; // as the item data numbers what they do
constexpr int CONTACT = 1, BERRIES = 3;
const int Sorts[] = { Fire, Water, Electric, Grass, Ice, Fighting, Poison, Ground, Flying, Psychic, Bug, Rock, Ghost, Dragon, Dark, Steel }; // the order of the plates, and of the Berries that weaken an attack
const int ByNature[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE };
}

bool FBattle::Stuck(int Who) // it belongs to this one, and stays
{
	const int I = Mon(Who).Item; const auto In = [&](int A, int B) { return I >= A && I <= B; }; const bool bPlate = In(298, 313) || I == 798;
	return In(137, 148) || In(534, 535) || In(731, 742) || In(774, 779) || Dex.MegaStone(Mon(Who)) || (bPlate && Has(Who, TEXT("Multitype"))) || (In(781, 797) && Has(Who, TEXT("RKS System"))) || (I == 112 && Dex.Kinds[Mon(Who).Index].Name == TEXT("Giratina")) || (In(116, 119) && Dex.Kinds[Mon(Who).Index].Name == TEXT("Genesect")); // mail, orbs, Mega Stones, masks
}

bool FBattle::CanTake(int Who) { return Mon(Who).Item && !Stuck(Who) && (Down(Who) || !Guards(Who, { TEXT("Sticky Hold") })); }

void FBattle::Lose(int Who, bool bForGood)
{
	int& I = Mon(Who).Item; if (const int At = Member(Who); bForGood && Owns.IsValidIndex(At) && Owns[At] == I) Owns[At] = 0;
	I = 0; bLight[Who] = Has(Who, TEXT("Unburden"));
}

void FBattle::Spend(int Who)
{
	Spent.Add(Key(Who), Mon(Who).Item); Lose(Who, true); if (!Beside(Who, { TEXT("Symbiosis") }) || !CanTake(Who ^ 2)) return;
	const int I = Mon(Who ^ 2).Item; TGuardValue<int> Gives(Pair, Who * 4 + (Who ^ 2)); Tell(Who ^ 2); Lose(Who ^ 2); Gets(Who, I); Duo(TEXT("received"), Who, Dex.Items[I]);
}

void FBattle::Gets(int Who, int What, bool bBack) // bBack: what it had used
{
	Mon(Who).Item = What; bLight[Who] = false; if (!bBack) return;
	Spent.Remove(Key(Who)); if (const int At = Member(Who); Brought.IsValidIndex(At) && Brought[At] == What) Owns[At] = What;
}

void FBattle::Return() // what was only taken comes back; what a wild one had may be kept
{
	if (Wild.Index == 702) Wild.Index = 648; // Meloetta's other look
	for (int i = 0; i < Owns.Num(); i++)
	{
		FMon& M = Party[i]; if (M.Index == 702) M.Index = 648; if (!Trainer && M.Item) continue;
		if (End == EEnd::Caught && Owns[i] && Wild.Item == Owns[i]) Wild.Item = 0; // it had taken it
		M.Item = Owns[i];
	}
}

int FBattle::HeldType(int Who, int Number) // of a move that goes by what is held; -1: its own
{
	const int I = Item(Who);
	if (Number == No::Judgment) return I == 798 ? Fairy : I >= 298 && I <= 313 ? Sorts[I - 298] : -1;
	if (Number == No::TechnoBlast) { const int Drives[] = { Water, Electric, Fire, Ice }; return I >= 116 && I <= 119 ? Drives[I - 116] : -1; }
	return Number == No::MultiAttack && I >= 781 && I <= 797 ? Fighting + I - 781 : -1;
}

// ---- Berries ----

void FBattle::Eat(int Who) { const int I = Item(Who); if (!Down(Who) && Dex.Goods.IsValidIndex(I) && Dex.Goods[I].Pocket == BERRIES && !Nervous(Who)) Taste(Who, I, false); }

void FBattle::Eaten(int Who) { Ate.Add(Key(Who)); if (Has(Who, TEXT("Cheek Pouch")) && !Down(Who) && !Sated(Who)) Restore(Who, Part(Who, 3)); }

bool FBattle::Taste(int Who, int What, bool bForced) // its own when it needs it, or another's at once
{
	FMon& M = Mon(Who); FVolatile& B = Vol[Who]; FDex::FGood G = Dex.Goods[What]; const FString& Name = Dex.Items[What]; const int Most = Dex.Most(M), Twice = Has(Who, TEXT("Ripen")) ? 2 : 1;
	const bool bHalf = bForced || M.Now * 2 <= Most, bPinch = bForced || M.Now * (Has(Who, TEXT("Gluttony")) ? 2 : 4) <= Most; const auto Gone = [&] { if (!bForced) Spend(Who); }; const auto Done = [&] { Eaten(Who); return true; };
	const auto Lift = [&](int Stat, int By)
	{
		Gone(); int& S = Stage[Who][Stat]; if (Guards(Who, { TEXT("Contrary") })) return Change(Who, Stat, By, false, true);
		By = FMath::Min(6 - S, By * (Guards(Who, { TEXT("Simple") }) ? 2 : 1)); S += By; Shows.Add({ EShow::Stat, Who, 1 }); Both(*FString::Printf(TEXT("berry%d_%d"), FMath::Min(By, 2), Stat), Who, Name);
	};
	if (G.Hold >= FIGY && G.Hold <= IAPAPA)
	{
		const int Hates[] = { ATTACK, SPATTACK, SPEED, SPDEFENSE, DEFENSE }; if (!bHalf || Sated(Who)) return bForced && Done();
		if (!bForced) Both(TEXT("berry"), Who, Name); Gone(); Restore(Who, Part(Who, 8) * Twice); if (bForced) Both(TEXT("restored"), Who);
		if (M.Nature / 5 != M.Nature % 5 && ByNature[M.Nature % 5] == Hates[G.Hold - FIGY] && !B.Confused) Confuse(Who, Dex.Moves[109], false);
		return Done();
	}
	if (G.Hold >= LIECHI && G.Hold <= APICOT) { const int Stat = ByNature[G.Hold - LIECHI]; if (!bPinch || Stage[Who][Stat] > 5) return bForced && Done(); Lift(Stat, Twice); return Done(); }
	if (G.Hold == LANSAT) { if (!bPinch || B.bFocused) return bForced && Done(); B.bFocused = true; Gone(); Both(TEXT("pumped"), Who, Name); return Done(); }
	if (G.Hold == STARF)
	{
		TArray<int> Can; for (int S = ATTACK; S <= SPEED; S++) if (Stage[Who][S] < 6) Can.Add(S); if (!bPinch || !Can.Num()) return bForced && Done();
		Lift(Can[Below(Can.Num())], 2 * Twice); return Done();
	}
	if (G.Hold == MICLE) { if (!bPinch || B.bKeen) return bForced && Done(); B.bKeen = true; Gone(); Both(TEXT("keen"), Who, Name); return Done(); }
	if (G.Hold == ENIGMA) { if (!bForced) return false; if (!Sated(Who)) { Restore(Who, Part(Who, 4) * Twice); Both(TEXT("restored"), Who); } return Done(); }

	if (!bHalf || B.Unhealed) G.Heal = 0;
	if (G.PP && !bForced && !M.Moves.ContainsByPredicate([](const FSlot& Slot) { return Slot.PP == 0; })) G.PP = 0;
	const bool bClears = B.Confused && (G.Cure & 32); FMon Result = M; const FSaid Did = G.Heal || G.PP || G.Cure ? Dex.Recovery(G, Result) : FSaid(); if (Did.IsEmpty() && !bClears) return bForced && Done();
	const int By = Result.Now - M.Now; const bool bCured = Result.Status != M.Status;
	if (!bForced) { if (bClears || By) Both(bClears ? TEXT("snapped_berry") : TEXT("berry"), Who, Name); else Say({ FString::Printf(TEXT("%s used its %s."), *Dex.Name(M), *Name) }); }
	else if (bClears || By) Both(bClears ? TEXT("snapped") : TEXT("restored"), Who);
	Gone(); if (bClears) B.Confused = 0;
	if (bCured) { Ill(Who, Result.Status); Both(TEXT("normal"), Who); }
	if (G.PP && !bCured && !By) { M.Moves = MoveTemp(Result.Moves); Say(Did); }
	if (By && !Full(Who)) Restore(Who, By * Twice);
	return Done();
}

bool FBattle::Softens(int Who, const FMove& V, int Effect)
{
	const int H = Berry(Who); if (H < OCCA || H > CHILAN || V.Number == No::Struggle || Covers(Facing(Who), V)) return false;
	return H == CHILAN ? V.Type == Normal : Effect > 16 && V.Type == Sorts[H - OCCA];
}

void FBattle::Relish(int Who, const FMove& V, int Effect)
{
	const int Foe = Facing(Who), H = Berry(Foe), Twice = Has(Foe, TEXT("Ripen")) ? 2 : 1; const FString Name = Dex.Items[Mon(Foe).Item];
	if (H == ENIGMA && Effect > 16 && !Down(Foe) && !Sated(Foe)) { Both(TEXT("berry"), Foe, Name); Spend(Foe); Restore(Foe, Part(Foe, 4) * Twice); Eaten(Foe); }
	if (!Down(Foe)) // things that wait for such a hit
	{
		const int I = Item(Foe); const auto Up = [&](std::initializer_list<int> Stats, int By) { for (int S : Stats) if (Stage[Foe][S] < 6) { Works(Foe); Spend(Foe); for (int Its : Stats) Change(Foe, Its, By, false, true); return; } };
		if (I == 545 && V.Type == Water) Up({ SPATTACK }, 1); else if (I == 546 && V.Type == Electric) Up({ ATTACK }, 1); else if (I == 815 && Effect > 16) Up({ ATTACK, SPATTACK }, 2);
	}
	if (((H == JABOCA && V.Category == 1) || (H == ROWAP && V.Category == 2)) && !Down(Who) && !Has(Who, TEXT("Magic Guard"))) { Duo(TEXT("hurt_by"), Who, Name); Spend(Foe); Hurt(Who, Part(Who, 8) * Twice); Eaten(Foe); }
}

// ---- things that work while they are held ----

bool FBattle::HeldBy(int Who, int What, std::initializer_list<const TCHAR*> Kinds) { if (Holds(Who, What)) for (const TCHAR* K : Kinds) if (Dex.Kinds[Mon(Who).Index].Name == K) return true; return false; }

void FBattle::Works(int Who) { const TCHAR* Whose[] = { TEXT(""), TEXT("The wild "), TEXT("The foe's ") }; Say({ FString::Printf(TEXT("%s%s used\nits %s!"), Whose[Side(Who)], *Dex.Name(Mon(Who)), *Dex.Items[Mon(Who).Item]) }); }

int FBattle::Arms(int Who, const FMove& V) // what it adds to the power of a move, 4096 being nothing
{
	const int I = Item(Who); if (Jewel == V.Type + 1) return 6144;
	const struct { int Item, Type; } Lifts[] = { { 222, Bug }, { 233, Steel }, { 237, Ground }, { 238, Rock }, { 239, Grass }, { 240, Dark }, { 241, Fighting }, { 242, Electric }, { 243, Water }, { 244, Flying }, { 245, Poison }, { 246, Ice }, { 247, Ghost }, { 248, Psychic }, { 249, Fire }, { 250, Dragon }, { 251, Normal },
		{ 254, Water }, { 314, Psychic }, { 315, Rock }, { 317, Water }, { 318, Grass }, { 798, Fairy } };
	for (const auto& L : Lifts) if (I == L.Item && V.Type == L.Type) return 4915;
	if (I >= 298 && I <= 313 && V.Type == Sorts[I - 298]) return 4915;
	return (I == 266 && V.Category == 1) || (I == 267 && V.Category == 2) ? 4505 : 4096;
}

void FBattle::Shines(int Who, const FMove& V) // a Gem, used up by the first attack of its type
{
	const int I = Item(Who); if (Jewel || I < 548 || I > 564 || V.Type != (I == 564 ? int(Normal) : Sorts[I - 548])) return;
	Say({ FString::Printf(TEXT("The %s strengthened\n%s's power!"), *Dex.Items[I], *V.Name) }); Spend(Who); Jewel = V.Type + 1;
}

void FBattle::Pays(int Who, const FMove& V)
{
	const int By = Landed; Landed = 0; if (!By || Down(Who)) return;
	if (Holds(Who, 253) && !Sated(Who)) { Both(TEXT("berry"), Who, Dex.Items[253]); Restore(Who, FMath::Max(1, By / 8)); }
	if (!Holds(Who, 270) || V.bPlain || Has(Who, TEXT("Magic Guard"))) return;
	const TCHAR* Whose[] = { TEXT(""), TEXT("The wild "), TEXT("The foe's ") }; Say({ FString::Printf(TEXT("%s%s lost\nsome of its HP!"), Whose[Side(Who)], *Dex.Name(Mon(Who))) }); Hurt(Who, Part(Who, 10)); if (!Down(Who)) Eat(Who);
}

void FBattle::Tends(int Who)
{
	if (Down(Who)) return; const int I = Item(Who); FVolatile& B = Vol[Who];
	if (I == 214) { bool bLow = false; for (int S = ATTACK; S <= EVASION; S++) if (Stage[Who][S] < 0) { bLow = true; Stage[Who][S] = 0; } if (bLow) { Both(TEXT("status_back"), Who, Dex.Items[I]); Spend(Who); } }
	if (I == 219 && (B.bLoves || B.bTormented || B.Taunted || B.Encored || B.Disabled || B.Unhealed)) { B.bLoves = B.bTormented = false; B.Taunted = B.Encored = B.Disabled = B.Unhealed = 0; Both(TEXT("status_back"), Who, Dex.Items[I]); Spend(Who); }
	const struct { int Item; ELand What; int Stat; } Seeds[] = { { 819, ELand::Electric, DEFENSE }, { 820, ELand::Psychic, SPDEFENSE }, { 821, ELand::Misty, SPDEFENSE }, { 822, ELand::Grassy, DEFENSE } };
	for (const auto& S : Seeds) if (I == S.Item && Land == S.What && Stage[Who][S.Stat] < 6) { Works(Who); Spend(Who); return Change(Who, S.Stat, 1, false, true); }
}

void FBattle::Lasts(int Who)
{
	if (Down(Who)) return; const int I = Item(Who);
	if (I == 272) Afflict(Who, (int)EStatus::Poisoned, -1, true); else if (I == 273) Afflict(Who, (int)EStatus::Burned); else if (I == 288) Aches(Who, 8, TEXT("was_hurt"));
}

// ---- after a hit ----

void FBattle::Loots(int Who, const FMove& V)
{
	const int Foe = Facing(Who), It = Mon(Foe).Item; const bool bCan = CanTake(Foe), bBerry = It && Dex.Goods[It].Pocket == BERRIES; const FString& Name = Dex.Items[It];
	switch (V.Effect)
	{
	case Fx::KnockOff: if (bCan) { Duo(TEXT("knocked"), Who, Name); Lose(Foe); } break;
	case Fx::Steal: if (bCan && !Mon(Who).Item) { Duo(TEXT("stole"), Who, Name); Lose(Foe); Gets(Who, It); } else if (It && !bCan && !Mon(Who).Item) Both(TEXT("not_stolen"), Foe); break;
	case Fx::Pluck: if (bCan && bBerry) { Both(TEXT("ate_its"), Who, Name); Lose(Foe, true); Taste(Who, It, true); } break;
	case Fx::Incinerate: if (bCan && bBerry) { Both(TEXT("burnt"), Foe, Name); Lose(Foe, true); } break;
	case Fx::Fling:
		if (Down(Foe)) break;
		if (Dex.Goods[Thrown].Pocket == BERRIES) { Taste(Foe, Thrown, true); break; }
		if (Guards(Foe, { TEXT("Shield Dust") })) break;
		switch (Dex.Goods[Thrown].Thrown)
		{
		case 24: for (int S = ATTACK; S <= EVASION; S++) Stage[Foe][S] = FMath::Max(0, Stage[Foe][S]); Both(TEXT("status_back"), Foe, Dex.Items[Thrown]); break;
		case 25: { FVolatile& B = Vol[Foe]; B.bLoves = B.bTormented = false; B.Taunted = B.Encored = B.Disabled = B.Unhealed = 0; Both(TEXT("status_back"), Foe, Dex.Items[Thrown]); break; }
		case 26: bFlinched[Foe] = true; break;
		case 27: Afflict(Foe, (int)EStatus::Paralyzed, Who); break;
		case 28: case 29: Afflict(Foe, (int)EStatus::Poisoned, Who, Dex.Goods[Thrown].Thrown == 29); break;
		case 30: Afflict(Foe, (int)EStatus::Burned, Who); break;
		}
		break;
	}
	if (const int Up = Mon(Foe).Item; Up == 288 && V.Flags & CONTACT && !Mon(Who).Item && CanTake(Foe)) { Lose(Foe); Gets(Who, Up); } // the Sticky Barb sticks to it
	const auto Grabs = [&](int By) { const int I = Mon(Facing(By)).Item; Tell(By); Both(TEXT("took"), Facing(By), Dex.Items[I]); Lose(Facing(By)); Gets(By, I); };
	if (Has(Who, TEXT("Magician")) && V.Effect != Fx::Fling && !Mon(Who).Item && CanTake(Foe)) Grabs(Who);
	if (V.Flags & CONTACT && Has(Foe, TEXT("Pickpocket")) && !Down(Foe) && !Mon(Foe).Item && CanTake(Who)) Grabs(Foe);
	if (!Down(Foe)) Eat(Foe);
}
