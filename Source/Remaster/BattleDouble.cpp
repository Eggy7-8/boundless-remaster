// Two against two: who stands where, the orders of a turn, whom a move goes at, and what only partners do for each other. The places: 0 and 2 on the player's side, 1 and 3 on the other
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
constexpr int STRUGGLE = 165, PLAIN = 16, SMOKE_BALL = 228, WATER = 10, GRASS = 11, FIRE = 9, ELECTRIC = 12;
bool IsPledge(int Effect) { return Effect == Fx::WaterPledge || Effect == Fx::FirePledge || Effect == Fx::GrassPledge; }
}

FBattle::FBattle(const FDex& D, TArray<FMon>& P, const FTwo& T, int Seed, ECombatWeather Outside) : Wild(T.A), Trainer(T.Trainer), Dex(D), Party(P), Luck(Seed)
{
	bDouble = true; Trainer2 = T.Trainer2; Partner = T.Partner; Wild2 = T.B; for (bool& bSeen : bFaintSeen) bSeen = true; // nobody stands anywhere yet
	const auto Brings = [&](TArray<FMon>& To, int Who, int From) { if (!Who) return; To = D.Team(Who, &To != &Helpers); for (int i = 0; i < To.Num(); i++) To[i].Tag = From + i; }; Brings(Others, Trainer, 0); Brings(Others2, Trainer2, 10); Brings(Helpers, Partner, 0);
	const auto Joint = [&](const TCHAR* Words, const TArray<FString>& Names, auto Do) { const TArray<FShow> Was = MoveTemp(Shows); Shows.Reset(); Do(); Shows.RemoveAll([](const FShow& S) { return S.What == EShow::Say; }); const TArray<FShow> Came = MoveTemp(Shows); Shows = Was; Say(Dex.Said[Words], Names); Shows.Append(Came); }; // one message for both
	TArray<int> Can; for (int i = 0; i < Party.Num(); i++) if (Party[i].Now > 0) Can.Add(i); Active = Can.Num() ? Can[0] : 0; const bool bTwo = !Partner && Can.Num() > 1;
	if (!Trainer)
	{
		bFaintSeen[1] = bFaintSeen[3] = false; Wild2.Tag = 1; Shows.Add({ EShow::Come, 1, 0, 0, {}, Wild }); Shows.Add({ EShow::Come, 3, 0, 0, {}, Wild2 }); Say(Dex.Said[TEXT("appeared_two")], { Dex.Name(Wild), Dex.Name(Wild2) });
	}
	else
	{
		const FTrainer& A = Boss(1); const FTrainer& B = Boss(3); Say(Dex.Said[Trainer2 ? TEXT("challenged_two") : TEXT("challenged")], { A.Kind, A.Name, B.Kind, B.Name });
		if (Trainer2 || Others.Num() < 2) { Next(true, 1); if (Rest(3).Num()) Next(true, 3); }
		else Joint(TEXT("sent_two"), { A.Kind, A.Name, Dex.Name(Others[0]), Dex.Name(Others[1]) }, [&] { Next(true, 1); Next(true, 3); });
	}
	if (Partner) Next(true, 2);
	if (bTwo) Joint(TEXT("go_two"), { Dex.Name(Party[Can[0]]), Dex.Name(Party[Can[1]]) }, [&] { Enter(Can[0]); Enter(Can[1], false, 2); }); else Enter(Active);
	Open(Outside);
}

FBattle::FSpots FBattle::Paced() // the fastest first, then the places where nobody stands
{
	FSpots R, None; for (int W : All()) (Down(W) ? None : R).Add(W); int Paces[4] = {}; for (int W : R) Paces[W] = Pace(W) * (Rooms[Twisted] ? -1 : 1);
	R.Sort([&](int A, int B) { return Paces[A] != Paces[B] ? Paces[A] > Paces[B] : A < B; }); R.Append(None); return R;
}

// ---- a turn ----

TArray<int, TInlineAllocator<4>> FBattle::Targets(int Who, int Slot)
{
	if (Slot < 0) return {}; const FMove& V = Dex.Moves[Slots(Who)[Slot]->Move]; FSpots R; const int With = Mate(Who);
	if (V.Target == 1) R.Add(Who); else if (V.Target == 0 || V.Target == 3 || (V.Effect == Fx::Curse && KindsType(Who, 7))) R = Foes(Who); else return {};
	if (With >= 0) R.Add(With); if (R.Num() < 2) R.Reset(); return R;
}

void FBattle::Turn(const FOrder& First, const FOrder& Then)
{
	if (End != EEnd::No || bMustSwitch) return; Shows.Reset(); Plan[0] = First; if (!Partner) Plan[2] = Then; FSpots Mine; for (int W : { 0, 2 }) if (Member(W) >= 0 && !Down(W)) Mine.Add(W);
	int Flees = -1, Sure = -1; for (int W : Mine) { if (Plan[W].What == FOrder::Flee) Flees = W; if (Holds(W, SMOKE_BALL) || Has(W, TEXT("Run Away"))) Sure = W; }
	if (Flees >= 0 && Sure < 0) for (int W : Mine) if (Trapped(W)) return Say(Dex.Said[TEXT("noescape")]);
	Begin(); bLast = false; for (int W : Mine) if (Goes(W)) Plan[W] = { FOrder::Move, -1, Chosen[W] };
	Queue.Reset(); for (int W : All()) if (!Down(W)) { Queue.Add(W); Pending[W] = STRUGGLE; } // so that Helping Hand finds somebody to help
	for (int W : All()) if (!Down(W) && !Mine.Contains(W)) Decide(W);
	FMemory::Memzero(Pending);
	if (Flees >= 0)
	{
		int Its = 1; for (int W : Foes(0)) Its = FMath::Max(Its, Dex.Stat(Mon(W), SPEED, MegaForm(W))); const int Own = Dex.Stat(Mon(Flees), SPEED, MegaForm(Flees)); Tries++;
		if (Sure >= 0 || Own >= Its || Below(256) < Own * 128 / Its + 30 * Tries) { Ends(EEnd::Away); return Say(Dex.Said[TEXT("away")]); }
		Say(Dex.Said[TEXT("stuck")]); for (int W : Mine) Plan[W] = {};
	}
	Queue.Reset(); for (int W : All()) if (!Down(W) && Plan[W].What == FOrder::Move)
	{
		const int Slot = Plan[W].A; Queue.Add(W); Chosen[W] = Plan[W].B; Pending[W] = Vol[W].bRest || Vol[W].bLifted ? 0 : Vol[W].Locked ? Vol[W].Locked : Slot < 0 ? STRUGGLE : Slots(W)[Slot]->Move;
	}
	for (int W : Paced()) if (const int To = Plan[W].A; Plan[W].What == FOrder::Change && Member(W) >= 0 && !Down(W) && Reserve(W).Contains(To))
	{
		Say(Dex.Said[TEXT("back")], { Dex.Name(Mon(W)) }); Hunted(W); if (Down(W)) { Fallen(); continue; }
		Leave(W); Enter(To, false, W); Arrive(W); Fallen();
	}
	for (int W : Mine)
	{
		if (Plan[W].What == FOrder::Good && !Treat(Plan[W].A, Plan[W].B, false)) Say(Dex.Said[TEXT("no_effect")]);
		if (Plan[W].What == FOrder::Ball && !Trainer && Lone() && !Over() && Toss(Plan[W].A)) return;
	}
	int MegaMask = 0; for (int W : Queue) if (Member(W) < 0 || Plan[W].bMega) MegaMask |= 1 << W; Megas(MegaMask);
	int By[4], Tie[4]; for (int W : Queue) { By[W] = Hurry(W); Tie[W] = Below(65536); } const FSpots Order = Paced();
	int Paces[4] = {}; for (int W : Queue) Paces[W] = Pace(W) * (Rooms[Twisted] ? -1 : 1);
	Queue.Sort([&](int A, int B) { return By[A] != By[B] ? By[A] > By[B] : Paces[A] != Paces[B] ? Paces[A] > Paces[B] : Tie[A] < Tie[B]; });
	for (int W : Queue) if (Dex.Moves[Pending[W]].Effect == Fx::FocusPunch && Mon(W).Status != EStatus::Asleep && Mon(W).Status != EStatus::Frozen) Both(TEXT("focus"), W);
	Resume();
}

// Each pair of move and target gets its points as in singles. shortcut: of the tag strategy only what a move does to its own partner; when Gym Leaders fight in pairs
void FBattle::Decide(int Who)
{
	FOrder& O = Plan[Who]; const FSpots Its = Foes(Who); const int With = Mate(Who); const bool bThinks = Trainer || !(Who & 1); O = { FOrder::Move, -1, Its.Num() ? Its[Below(Its.Num())] : -1 };
	if (Vol[Who].Locked || Vol[Who].bRest || Vol[Who].bLifted) { O.B = Chosen[Who]; return; } if (!Its.Num()) return;
	TArray<TPair<int, int>> Best; int Top = MIN_int32; const FSlots Own = Slots(Who);
	for (int i = 0; i < Own.Num(); i++) if (Own[i]->PP > 0 && !Barred(Who, Own[i]->Move).Num())
	{
		const FMove& V = Dex.Moves[Own[i]->Move]; const bool bAll = V.Target == 4 || V.Target == 5; FSpots To = Its; if (V.Target == 2 || V.Effect == Fx::HealPulse) To = { Who ^ 2 }; else if (!V.AtFoe()) To = { Its[0] };
		if (!bThinks) { Best.Add({ i, To[Below(To.Num())] }); continue; }
		int Sum = MIN_int32;
		for (int W : To)
		{
			TGuardValue<int> Faces(Pair, Who * 4 + W); const int R = Down(W) ? -1 : Worth(Own[i]->Move, Who); if (bAll) { Sum = FMath::Max(Sum, R) + (Sum >= 100 && R >= 100); continue; }
			if (R > Top) { Top = R; Best.Reset(); } if (R == Top) Best.Add({ i, W });
		}
		if (!bAll) continue;
		if (V.Target == 4 && With >= 0) { TGuardValue<int> Faces(Pair, Who * 4 + With); TGuardValue<int> Moving(Mover, Who); const FMove Used = Shaped(Who, Own[i]->Move); if (const int E = HitType(Who, Used); E && !Blocks(Who, Used, true)) Sum -= E > PLAIN || Used.Effect == Fx::Explode ? 10 : 3; }
		if (Sum > Top) { Top = Sum; Best.Reset(); } if (Sum == Top) Best.Add({ i, Its[0] });
	}
	if (Best.Num()) { const auto& P = Best[Below(Best.Num())]; O.A = P.Key; O.B = P.Value; }
}

FBattle::FSpots FBattle::Aims(int Who, const FMove& V)
{
	if (!bDouble) return { Who ^ 1 };
	FSpots Its = Foes(Who); const int With = Mate(Who); if (V.Target == 2) return { Who ^ 2 };
	if (V.Target == 4 || V.Target == 5 || (V.Number == No::DragonDarts && Its.Num() > 1)) { if (V.Target == 4 && With >= 0) Its.Add(With); if (!Its.Num()) Its.Add(Who ^ 1); return Its; }
	int To = Chosen[Who]; if (V.Target == 1) return { To == With && With >= 0 ? With : Who ^ 1 };
	if ((V.Target == 13 || V.Effect == Fx::Bide) && Vol[Who].TookFrom >= 0) return { Vol[Who].TookFrom };
	if (To < 0 || To == Who || V.Target == 9 || (Down(To) && (To ^ Who) & 1) || (!V.AtFoe() && !((To ^ Who) & 1))) To = Its.Num() ? Its[Its.Num() > 1 && V.AtFoe() ? Below(Its.Num()) : 0] : Who ^ 1;
	if (!V.AtFoe() || !((To ^ Who) & 1) || V.Number == No::SnipeShot || Any(Who, { TEXT("Propeller Tail"), TEXT("Stalwart") })) return { To };
	if (Vol[To].bCenter) return { To }; const bool bBlind = KindsType(Who, GRASS) || Has(Who, TEXT("Overcoat")) || HoldsNamed(Who, TEXT("Safety Goggles"));
	for (int W : Its) if (Vol[W].bCenter && !(Vol[W].Last == No::RagePowder && bBlind)) return { W };
	const auto Draws = [&](int W) { return !Pierces(Who, V) && ((V.Type == ELECTRIC && Has(W, TEXT("Lightningrod"))) || (V.Type == WATER && Any(W, { TEXT("Storm Drain"), TEXT("Storm Commander") }))); };
	if (With >= 0) Its.Add(With); if (!Draws(To)) for (int W : Its) if (Draws(W)) { bDrawn = true; return { W }; }
	return { To };
}

// ---- partners ----

bool FBattle::Together(int Who, const FMove& V)
{
	const int Its = Facing(Who); FVolatile& B = Vol[Its];
	switch (V.Effect)
	{
	case Fx::FollowMe: Vol[Who].bCenter = true; Both(TEXT("center"), Who); return true;
	case Fx::HelpingHand: B.bHelped = true; Both(TEXT("helps"), Who, Dex.Name(Mon(Its))); return true;
	case Fx::AfterYou: Queue.Remove(Its); Queue.Insert(Its, 0); Both(TEXT("kind_offer"), Its); return true;
	case Fx::Quash: Queue.Remove(Its); Queue.Add(Its); Both(TEXT("postponed"), Its); return true;
	case Fx::AllySwitch: Swaps = Who; return true; // once its move is over
	case Fx::Acupressure:
	{
		if (Its != Mate(Who)) return false; TArray<int> Can; for (int S = ATTACK; S <= EVASION; S++) if (Stage[Its][S] < 6) Can.Add(S);
		if (Can.Num() && !B.Doll) Change(Its, Can[Below(Can.Num())], 2, false, true); else Say(Dex.Said[TEXT("failed")]); return true;
	}
	default: return false;
	}
}

bool FBattle::Joins(int Who, FMove& V) // true: it waits for its partner's Pledge
{
	const int With = Mate(Who); FVolatile& B = Vol[Who]; const bool bWaits = With >= 0 && Queue.Contains(With) && Pending[With]; const auto First = [&] { Queue.Remove(With); Queue.Insert(With, 0); };
	if (V.Effect == Fx::Round && bWaits && Dex.Moves[Pending[With]].Effect == Fx::Round) { Vol[With].bChorus = true; First(); }
	if (!IsPledge(V.Effect)) return false;
	if (B.Joined)
	{
		const int Sum = B.Joined + V.Effect; Say(Dex.Said[TEXT("joined")]); V.Power = 150; V.Type = Sum == Fx::WaterPledge + Fx::FirePledge ? WATER : Sum == Fx::FirePledge + Fx::GrassPledge ? FIRE : GRASS; return false;
	}
	const int Its = bWaits ? Dex.Moves[Pending[With]].Effect : 0; if (!IsPledge(Its) || Its == V.Effect) return false;
	TGuardValue<int> Faces(Pair, Who * 4 + With); Duo(TEXT("waits"), Who); Vol[With].Joined = V.Effect; First(); return true;
}

void FBattle::Joined(int Who, const FMove& V) // what the two Pledges leave behind
{
	const int Foe = Facing(Who); if (Vol[Foe].TookFrom != Who) return;
	const ESide S = V.Type == WATER ? Rainbow : V.Type == FIRE ? FireSea : Swamp; const int On = S == Rainbow ? Who : Foe; if (Sides[On].Time[S]) return;
	Sides[On].Time[S] = 4; Both(S == Rainbow ? TEXT("rainbow") : S == FireSea ? TEXT("fire_sea") : TEXT("swamp"), On);
}

void FBattle::Company(int Who)
{
	const int With = Mate(Who); if (With < 0) return;
	if (Has(Who, TEXT("Hospitality")) && !Sated(With)) { Tell(Who); Restore(With, Part(With, 4)); Both(TEXT("restored"), With); }
	if (Has(Who, TEXT("Curious Medicine"))) { Tell(Who); FMemory::Memzero(Stage[With]); Both(TEXT("no_changes"), With); }
	bool bAny = false; for (int S : Stage[With]) bAny |= S != 0;
	if (Has(Who, TEXT("Costar")) && bAny) { Tell(Who); FMemory::Memcpy(Stage[Who], Stage[With], sizeof(Stage[Who])); Both(TEXT("copied"), Who, Dex.Name(Mon(With))); }
}

void FBattle::SwapPlaces(int Who)
{
	const int A = Who, B = Who ^ 2; if (Down(A) || Down(B)) return; const auto Other = [&](int& W) { if (W == A || W == B) W ^= 2; };
	Both(TEXT("switched"), A, Dex.Name(Mon(B))); Shows.Add({ EShow::Places, A });
	::Swap(Vol[A], Vol[B]); for (int S = 0; S < 8; S++) ::Swap(Stage[A][S], Stage[B][S]); ::Swap(bFlinched[A], bFlinched[B]); ::Swap(bLight[A], bLight[B]); ::Swap(Pending[A], Pending[B]); ::Swap(Plan[A], Plan[B]); ::Swap(Chosen[A], Chosen[B]);
	if (A & 1) { ::Swap(Wild, Wild2); ::Swap(Fought[0], Fought[1]); } else ::Swap(Active, Active2);
	for (FVolatile& V : Vol) for (int& W : V.Bond) Other(W); for (int& W : Queue) Other(W); PushField();
}

// ---- who fell, and who comes ----

void FBattle::SettleTwo()
{
	if (End != EEnd::No) return; FMemory::Memzero(bFlinched);
	if (Over())
	{
		if (Down(0) && Down(2) && !Reserve(0).Num() && !Reserve(2).Num())
		{
			Ends(EEnd::Lost); Say(Dex.Said[TEXT("out")], { Dex.Player }); if (Trainer) { const FTrainer& T = Boss(1); if (Trainer2) Say(Dex.Said[TEXT("lostto_two")], { T.Name, Boss(3).Name }); else Say(Dex.Said[TEXT("lostto")], { T.Kind, T.Name }); } return;
		}
		Ends(EEnd::Won); if (!Trainer) return; const FTrainer& A = Boss(1); const FTrainer& B = Boss(3); Say(Dex.Said[Trainer2 ? TEXT("defeated_two") : TEXT("defeated")], { A.Kind, A.Name, B.Kind, B.Name });
		for (int W : { 1, 3 }) if (const int T = W == 1 ? Trainer : Trainer2) { Shows.Add({ EShow::Beaten, W }); if (const auto* S = Dex.Speech.Find(T)) if (const FSaid* Words = S->Find(1)) { const int First = Shows.Num(); Say(*Words); for (int j=First; j<Shows.Num(); ++j) Shows[j].B = -W; } }
		return;
	}
	for (int W : { 0, 2 }) if (Down(W) && !(W && Partner) && Reserve(W).Num()) { Asks = W; bMustSwitch = true; return; }
	for (int W : { 2, 1, 3 }) if (Down(W) && (W != 2 || Partner) && Reserve(W).Num()) { Next(false, W); Fresh.Add(W); }
	if (!Fresh.Num()) return; const TArray<int> Came = MoveTemp(Fresh); Fresh.Reset();
	for (int W : Paced()) if (Came.Contains(W) && !Down(W)) Arrive(W);
	Fallen(); SettleTwo();
}
