// What two residents of the day care do: how likely an Egg is, and what is in it. After Black 2's own code with what Boundless changes in it; the numbers are in extracted/game/eggs.json (convert/eggs.py).
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterBreed, Log, All);

namespace
{
enum { DITTO = 132, UNKNOWN_GROUP = 15, EVERSTONE = 229, LIGHT_BALL = 236, DESTINY_KNOT = 280, OVAL_CHARM = 631, MIRROR_HERB = 824, VOLT_TACKLE = 344, PICHU = 172, BASCULIN = 550, NEW_FRIEND = 120 };
bool Knows(const FMon& M, int Move) { return M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == Move; }); }
void Teach(const FDex& Dex, FMon& M, int Move) // the oldest one makes room
{
	if (Move <= 0 || !Dex.Moves.IsValidIndex(Move) || Knows(M, Move)) return;
	if (M.Moves.Num() >= 4) M.Moves.RemoveAt(0);
	M.Moves.Add({ Move, Dex.Moves[Move].PP });
}
TArray<int> Whole(const TArray<TSharedPtr<FJsonValue>>& From) { TArray<int> R; for (const auto& V : From) R.Add((int)V->AsNumber()); return R; }
}

const FBreeding& Breeding()
{
	static const FBreeding All = []
	{
		FBreeding B; FString Text; TSharedPtr<FJsonObject> D;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("../extracted/game/eggs.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D) || !D) { UE_LOG(LogRemasterBreed, Error, TEXT("extracted/game/eggs.json is missing: run convert/eggs.py")); return B; }
		const auto Each = [&](const TCHAR* Key, TFunctionRef<void(int, const TSharedPtr<FJsonValue>&)> Do) { for (const auto& P : D->GetObjectField(Key)->Values) Do(FCString::Atoi(*FString(P.Key)), P.Value); };
		Each(TEXT("kinds"), [&](int I, const auto& V) { const auto N = Whole(V->AsArray()); B.Kinds.Add(I, { N[0], N[1], { N[2], N[3] }, N[4] }); });
		Each(TEXT("forms"), [&](int I, const auto& V) { B.Forms.Add(I, (int)V->AsNumber()); });
		Each(TEXT("child"), [&](int I, const auto& V) { const auto N = Whole(V->AsArray()); B.Child.Add(I, { N[0], N[1] }); });
		Each(TEXT("rows"), [&](int I, const auto& V) { const auto& A = V->AsArray(); B.Rows.Add(I, { (int)A[0]->AsNumber(), (int)A[1]->AsNumber(), Whole(A[2]->AsArray()) }); });
		Each(TEXT("machines"), [&](int I, const auto& V) { B.Machines.Add(I, Whole(V->AsArray())); });
		for (const auto& V : D->GetArrayField(TEXT("passed"))) B.Passed.Add(Whole(V->AsArray()));
		for (const auto& V : D->GetArrayField(TEXT("incense"))) B.Incense.Add(Whole(V->AsArray()));
		B.Power = Whole(D->GetArrayField(TEXT("power")));
		for (const auto& P : D->GetObjectField(TEXT("words"))->Values) { FSaid& S = B.Words.Add(FString(P.Key)); for (const auto& V : P.Value->AsArray()) S.Add(V->AsString()); }
		return B;
	}();
	return All;
}

const FBreeding::FEggKind& FBreeding::Kind(int Index) const { static const FEggKind None = { 0, 0, { UNKNOWN_GROUP, UNKNOWN_GROUP }, 20 }; const FEggKind* K = Kinds.Find(Index); return K ? *K : None; }
FString FBreeding::Word(const TCHAR* Key) const { const FSaid* S = Words.Find(Key); return S && S->Num() ? (*S)[0] : FString(); }
const TCHAR* FBreeding::Watch(int Steps) { const int Cycles = FMath::DivideAndRoundUp(Steps, CYCLE); return Cycles <= 5 ? TEXT("soon") : Cycles <= 10 ? TEXT("near") : Cycles <= 40 ? TEXT("far") : TEXT("long"); }

int FStory::CareChance() const // of 100, for each time it is asked
{
	if (!Care.Resident[0].IsSet() || !Care.Resident[1].IsSet()) return 0;
	const FMon &A = *Care.Resident[0], &B = *Care.Resident[1]; const auto &K = Breeding().Kind(A.Index), &L = Breeding().Kind(B.Index);
	if (K.Groups[0] == UNKNOWN_GROUP || L.Groups[0] == UNKNOWN_GROUP || (K.Species == DITTO && L.Species == DITTO)) return 0;
	if (K.Species != DITTO && L.Species != DITTO && (A.Gender == B.Gender || A.Gender == 2 || B.Gender == 2 || (K.Groups[0] != L.Groups[0] && K.Groups[0] != L.Groups[1] && K.Groups[1] != L.Groups[0] && K.Groups[1] != L.Groups[1]))) return 0;
	const bool bCharm = Bag.FindRef(OVAL_CHARM) > 0; // shortcut: everyone is the player's own; 70 and 50, or 88 and 80, when Pokemon can come from another Trainer
	return K.Species == L.Species ? (bCharm ? 80 : 50) : bCharm ? 40 : 20;
}

void FStory::Court(FRandomStream& Luck) // a step. The original asks at every 17th, for a sixteenth of the chance
{
	Care.Walked += 16; if (Care.Walked <= 256) return;
	Care.Walked = 0; if (!Care.Seed && Luck.RandHelper(1600) < CareChance()) Care.Seed = Luck.RandRange(1, MAX_int32 - 1);
}

FMon FStory::Bred(const FDex& Dex) const // the same one until it is taken
{
	const FBreeding& B = Breeding(); FRandomStream Luck(Care.Seed); const FMon *P[2] = { &*Care.Resident[0], &*Care.Resident[1] }; const auto Species = [&](const FMon* M) { return B.Kind(M->Index).Species; };
	if (P[0]->Gender == 1) Swap(P[0], P[1]); if (P[1]->Gender == 0) Swap(P[0], P[1]); if (Species(P[0]) == DITTO && P[1]->Gender == 2) Swap(P[0], P[1]); // father, mother; a Ditto stands in for the one that is missing
	const bool bDitto = Species(P[1]) == DITTO; const FMon& Mother = bDitto ? *P[0] : *P[1]; const int Of = Species(&Mother), OfForm = B.Kind(Mother.Index).Form;
	const auto Holds = [&](int Item) { return P[0]->Item == Item || P[1]->Item == Item; };

	const FBreeding::FRow* Row = B.Rows.Find(Mother.Index); const FIntPoint* Known = B.Child.Find(Of); int Child = Row ? Row->Species : Known ? Known->X : Of, Form = 0;
	if (Of == 29 || (Of >= 32 && Of <= 34)) Child = Luck.RandHelper(2) ? 32 : 29; // Nidoran; Volbeat and Illumise; Phione
	if (Of == 313 || Of == 314) Child = 313 + Luck.RandHelper(2);
	if (Of == 490) Child = 489;
	for (const auto& I : B.Incense) if (I[0] == Child && !Holds(I[1])) { Child = I[2]; break; }
	if (Of == 422 || Of == 423 || Of == 412 || Of == 413 || Of == BASCULIN) Form = OfForm; // Shellos, Burmy
	// Boundless: a regional form is only passed on with an Everstone, by either
	const auto RowOf = [&](int S, int F) { return F ? B.Rows.Find(B.At(S, F)) : nullptr; }; const auto BaseOf = [&](int S) { for (const auto& R : B.Rows) if (B.Kind(R.Key).Species == S) return R.Value.Species; return 0; };
	if (BaseOf(Child))
	{
		if (Child != BASCULIN && RowOf(Child, Form)) Form = 0;
		for (int i = 1; i >= 0; i--) if (P[i]->Item == EVERSTONE && BaseOf(Species(P[i])) == Child)
		{
			const int F = B.Kind(P[i]->Index).Form; if (!F) break;
			if (const auto* R = RowOf(Species(P[i]), F)) { Form = R->Form; break; }
		}
	}
	if (Known && Known->Y && Known->X == Child) Form = Known->Y; // those only one form evolves into: Obstagoon, Clodsire, Perrserker
	for (const auto& R : B.Passed) if (R[0] == Of && R[1] == Child) { if (!R[3] || Mother.Item == EVERSTONE) Form = OfForm <= R[2] ? OfForm : 0; break; }

	int Index = B.At(Child, Form); if (!Dex.Kinds.IsValidIndex(Index) || Dex.Kinds[Index].Name.IsEmpty()) Index = Child;
	FMon M = Dex.Make(Index, 1, Luck);
	if (P[0]->Item == EVERSTONE || P[1]->Item == EVERSTONE) M.Nature = P[P[0]->Item != EVERSTONE || (P[1]->Item == EVERSTONE && Luck.RandHelper(2))]->Nature;
	const int (&Mine)[3] = Dex.Kinds[Index].Abilities, (&Hers)[3] = Dex.Kinds[Mother.Index].Abilities; const int Roll = Luck.RandHelper(100);
	const int Was = Hers[2] && Hers[2] != Hers[0] && Mother.Ability == Hers[2] ? 2 : Hers[1] && Hers[1] != Hers[0] && Mother.Ability == Hers[1], Slot = Was == 2 ? (Roll < 20 ? 0 : Roll < 40 ? 1 : 2) : (Roll < 80) == (Was == 0) ? 0 : 1;
	M.Ability = Mine[Slot] ? Mine[Slot] : Mine[0];
	// IVs: one stat by a Power item, others by luck until three are inherited; five with a Destiny Knot
	int Got = 0; bool Has[6] = {}; const auto Inherit = [&](int S, int From) { if (!Has[S]) { Has[S] = true; Got++; M.IV[S] = P[From]->IV[S]; } };
	const int Power[2] = { B.Power.Find(P[0]->Item), B.Power.Find(P[1]->Item) }; if (Power[0] >= 0 || Power[1] >= 0) { const int From = Power[0] < 0 || (Power[1] >= 0 && Luck.RandHelper(2)); Inherit(Power[From], From); }
	for (const int Goal = Holds(DESTINY_KNOT) ? 5 : 3; Got < Goal; ) { const int S = Luck.RandHelper(6); Inherit(S, Luck.RandHelper(2)); }

	const auto* Own = B.Rows.Find(Index); const auto From = [&](const FMon& Q, const TArray<int>& List) { for (const FSlot& S : Q.Moves) if (List.Contains(S.Move)) Teach(Dex, M, S.Move); };
	const auto Both = [&] { for (const auto& L : Dex.Kinds[Index].Learns) if (Knows(*P[0], L.Key) && Knows(*P[1], L.Key)) Teach(Dex, M, L.Key); };
	if (Own)
	{
		if (!bDitto && Species(P[0]) != DITTO) Both();
		for (int i = 0; i < 2; i++) if (Species(P[i]) != DITTO) From(*P[i], Own->Moves);
	}
	else
	{
		if (Dex.Eggs.IsValidIndex(Child)) { From(*P[0], Dex.Eggs[Child]); if (!bDitto) From(*P[1], Dex.Eggs[Child]); }
		Both(); if (const auto* T = B.Machines.Find(Index)) From(*P[0], *T);
	}
	if (Child == PICHU && Holds(LIGHT_BALL)) Teach(Dex, M, VOLT_TACKLE);
	M.bShiny = Luck.RandHelper(8192) < (Bag.FindRef(SHINY_CHARM) > 0 ? 3 : 1);
	return M;
}

void FStory::Brood(const FDex& Dex, FMon M, int From)
{
	Dex.Heal(M); M.Now = 0; M.Friend = NEW_FRIEND; M.From = From; M.Incubation = FMath::Max(1, Breeding().Kind(M.Index).Cycles) * FBreeding::CYCLE; Party.Add(M);
}

bool FStory::TakeEgg(const FDex& Dex)
{
	if (!Care.Seed || !Care.Resident[0].IsSet() || !Care.Resident[1].IsSet() || Party.Num() >= 6) return false;
	Brood(Dex, Bred(Dex), 1); Care.Seed = Care.Walked = 0; return true;
}

int FStory::CareLevel(const FDex& Dex, int Slot) const // what it would be now
{
	if (Slot < 0 || Slot > 1 || !Care.Resident[Slot].IsSet()) return 1;
	const FMon& M = *Care.Resident[Slot]; const auto& Needs = Dex.Growth[Dex.Kinds[M.Index].Growth]; int Level = M.Level;
	while (Level < 100 && int64(M.Exp) + Care.Earned[Slot] >= Needs[Level + 1]) Level++;
	return Level;
}

void FStory::CareLessons(const FDex& Dex, int Slot, int Before) // what it picked up there, and Boundless's Mirror Herb: its holder takes an Egg move from the other, if it has room
{
	FMon& M = *Care.Resident[Slot]; for (const auto& L : Dex.Kinds[M.Index].Learns) if (L.Value > Before && L.Value <= M.Level) Teach(Dex, M, L.Key);
	const auto Copy = [&](FMon& To, const FMon& Of)
	{
		if (To.Item != MIRROR_HERB) return; const auto* Row = Breeding().Rows.Find(To.Index); const int Kind = Breeding().Kind(To.Index).Species; if (!Row && !Dex.Eggs.IsValidIndex(Kind)) return;
		for (const FSlot& S : Of.Moves) if (To.Moves.Num() < 4 && (Row ? Row->Moves : Dex.Eggs[Kind]).Contains(S.Move)) Teach(Dex, To, S.Move);
	};
	if (auto& Other = Care.Resident[1 - Slot]; Other.IsSet()) { Copy(M, *Other); Copy(*Other, M); }
}

bool FRunner::DayCare(int Op, const int* A) // the day care's own commands
{
	FStory& S = Game.Story; const FDex& Dex = Game.Dex; const auto In = [&](int Slot) { return Slot >= 0 && Slot < 2 && S.Care.Resident[Slot].IsSet() ? &*S.Care.Resident[Slot] : nullptr; };
	switch (Op)
	{
	case 235: Var(A[0]) = S.Care.Seed != 0; return true;
	case 236: if (S.TakeEgg(Dex)) UE_LOG(LogRemasterBreed, Display, TEXT("an Egg with %s inside"), *Dex.Kinds[S.Party.Last().Index].Name); return true;
	case 237: S.Care.Seed = S.Care.Walked = 0; return true;
	case 238: Var(A[0]) = S.Care.Resident[0].IsSet() + S.Care.Resident[1].IsSet(); return true;
	case 239: Var(A[0]) = S.CareChance(); return true;
	case 240: if (S.DepositCare(A[0]) < 0) UE_LOG(LogRemasterBreed, Warning, TEXT("number %d of the party cannot stay in the day care"), A[0]); return true;
	case 241: S.WithdrawCare(A[0], Dex); return true;
	case 242: Var(A[0]) = In(A[1]) ? In(A[1])->Index : 0; return true;
	case 243: case 255: Var(A[0]) = 0; return true; // forms have numbers of their own here
	case 244: Var(A[0]) = S.CareLevel(Dex, A[1]); return true;
	case 245: Var(A[0]) = In(A[1]) ? S.CareLevel(Dex, A[1]) - In(A[1])->Level : 0; return true;
	case 246: Var(A[0]) = In(A[1]) ? 100 * (S.CareLevel(Dex, A[1]) - In(A[1])->Level + 1) : 0; return true;
	case 247: Var(A[0]) = 0xFF; if (bNow) return true; Answer = A[0]; Game.Picking = 1; Game.Cursor = 0; Game.Turn(EScreen::Party); Wait = EWait::Member; return true;
	case 248: Var(A[0]) = In(A[1]) ? In(A[1])->Gender : 2; return true;
	case 574: { const FMon* M = In(A[2]); const int Kind = M ? Breeding().Kind(M->Index).Species : 0; Var(A[0]) = !M || A[1] || M->Gender > 1 || ((Kind == 29 || Kind == 32) && M->Nick.IsEmpty()) ? 0 : 1 + M->Gender; return true; } // 1, 2: its name needs the sign; Nidoran's has it already
	case 64: Game.bPurse = true; return true;
	case 65: Game.bPurse = false; return true;
	case 66: return true; // it always shows what is there
	case 85: case 91: Words.Add(A[0], In(A[1]) ? Op == 91 ? Dex.Name(*In(A[1])) : Dex.Kinds[In(A[1])->Index].Name : FString()); return true;
	case 258: Var(A[0]) = S.Party.IsValidIndex(A[1]) && S.Party[A[1]].IsEgg(); return true;
	case 262: Var(A[0]) = Game.Hatches.Num() ? Game.Hatches[0] : 0; if (!bNow) Game.Hatch(); return true;
	case 271: // what it is, its form
	{
		Var(A[0]) = 0; const int Index = Breeding().At(A[1], A[2]); if (S.Party.Num() >= 6 || !Dex.Kinds.IsValidIndex(Index) || Dex.Kinds[Index].Name.IsEmpty()) return true;
		S.Brood(Dex, Dex.Make(Index, 1, Game.Luck), 2); Var(A[0]) = 1; return true;
	}
	default: return false;
	}
}

void ARemasterHUD::DrawPurse(const ARemasterGame& G, int S) // the player's money, while a script shows it
{
	if (!G.bPurse || G.OnShow != EScreen::None) return;
	const FString Has = FString::Printf(TEXT("$%d"), G.Story.Money); const float Y = 8 * S; const int W = 90;
	Slant(8 * S, Y, W * S, 22, S, 6, FLinearColor(0.02f, 0.02f, 0.025f, 0.9f)); Write(Has, (8 + W - 10 - Wide(Has)) * S, Y + 3 * S, S, 99, 1, true);
}

void ARemasterGame::CheckBreeding()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { if (Got != Want) { Wrong++; UE_LOG(LogRemasterBreed, Error, TEXT("check: %s is %d, not %d"), What, Got, Want); } };
	const FBreeding& B = Breeding(); FRandomStream Random(29); FStory S; const auto Put = [&](int I, int First, int Second) { FMon M = Dex.Make(First, 30, Random); M.Gender = Second; S.Care.Resident[I] = M; };
	const auto Pair = [&](int A, int SexA, int C, int SexC) { Put(0, A, SexA); Put(1, C, SexC); S.Care.Seed = Random.RandRange(1, 99999999); };
	const auto Kind = [&] { return S.Bred(Dex).Index; };
	Pair(504, 0, 504, 1); Is(TEXT("two of a kind"), S.CareChance(), 50); S.Bag.Add(OVAL_CHARM, 1); Is(TEXT("with the Oval Charm"), S.CareChance(), 80); S.Bag.Reset();
	Pair(504, 0, 504, 0); Is(TEXT("two males"), S.CareChance(), 0); Pair(504, 0, 506, 1); Is(TEXT("one Egg group"), S.CareChance(), 20); Pair(504, 0, 519, 1); Is(TEXT("no Egg group in common"), S.CareChance(), 0);
	Pair(DITTO, 2, 25, 0); Is(TEXT("with Ditto"), S.CareChance(), 20); Is(TEXT("Ditto and Pikachu"), Kind(), PICHU); Pair(DITTO, 2, DITTO, 2); Is(TEXT("two Ditto"), S.CareChance(), 0); Pair(DITTO, 2, 174, 1); Is(TEXT("a baby"), S.CareChance(), 0); Pair(DITTO, 2, 81, 2); Is(TEXT("without a sex, with Ditto"), S.CareChance(), 20); Is(TEXT("Magnemite"), Kind(), 81);
	Pair(498, 0, 505, 1); Is(TEXT("the mother's kind"), Kind(), 504); Pair(505, 1, 498, 0); Is(TEXT("in whatever order"), Kind(), 504);
	Pair(183, 0, 184, 1); Is(TEXT("Marill without its incense"), Kind(), 183); S.Care.Resident[0]->Item = 254; Is(TEXT("Azurill with it"), Kind(), 298);
	Pair(34, 0, DITTO, 2); int Seen = 0; for (int i = 1; i < 60; i++) { S.Care.Seed = i * 977; Seen |= Kind() == 29 ? 1 : Kind() == 32 ? 2 : 4; } Is(TEXT("both Nidoran"), Seen, 3);
	Pair(490, 2, DITTO, 2); Is(TEXT("Phione"), Kind(), 489);
	const int Alola = B.At(19, 1), Old = B.At(20, 1); Pair(19, 0, Old, 1); Is(TEXT("a regional form without an Everstone"), Kind(), 19); S.Care.Resident[1]->Item = EVERSTONE; Is(TEXT("and with one"), Kind(), Alola);
	Pair(DITTO, 2, Dex.Kinds.IndexOfByPredicate([](const FKind& K) { return K.Name == TEXT("Obstagoon"); }), 1); Is(TEXT("Obstagoon's Zigzagoon"), Kind(), B.At(263, 1));
	Pair(504, 0, 504, 1); FMon &Dad = *S.Care.Resident[0], &Mum = *S.Care.Resident[1]; for (int i = 0; i < 6; i++) { Dad.IV[i] = 40; Mum.IV[i] = 50; } Dad.Nature = 3; Mum.Nature = 7; // numbers no luck gives
	const auto Taken = [&](const FMon& M) { int N = 0; for (int V : M.IV) N += V >= 40; return N; };
	int Three = 0, Five = 0, Speed = 0, Mild = 0, Hidden = 0; Mum.Ability = Dex.Kinds[504].Abilities[2];
	for (int i = 1; i <= 1000; i++)
	{
		S.Care.Seed = i * 7919; Dad.Item = Mum.Item = 0; Three += Taken(S.Bred(Dex)) == 3; Hidden += S.Bred(Dex).Ability == Mum.Ability; Dad.Item = DESTINY_KNOT; Five += Taken(S.Bred(Dex)) == 5;
		Dad.Item = B.Power[SPEED]; Mum.Item = EVERSTONE; const FMon M = S.Bred(Dex); Speed += M.IV[SPEED] == 40 && Taken(M) == 3; Mild += M.Nature == 7;
	}
	Is(TEXT("three stats inherited"), Three, 1000); Is(TEXT("five with a Destiny Knot"), Five, 1000); Is(TEXT("the Power item's stat"), Speed, 1000); Is(TEXT("the Everstone's nature"), Mild, 1000); Is(TEXT("a Hidden Ability in about 60 of 100"), Hidden > 550 && Hidden < 650, 1);
	Dad.Item = Mum.Item = 0; const TArray<int> List = Dex.Eggs[504]; Dad.Moves = { { List[0], 5 } }; Mum.Moves = { { List[1], 5 } }; FMon Young = S.Bred(Dex); Is(TEXT("an Egg move of the father's"), Knows(Young, List[0]), 1); Is(TEXT("one of the mother's, as Boundless has it"), Knows(Young, List[1]), 1);
	const int Late = Dex.Kinds[504].Learns.Last().Key; Dad.Moves = Mum.Moves = { { Late, 5 } }; Is(TEXT("a move both know"), Knows(S.Bred(Dex), Late), 1); Mum.Moves.Reset(); Is(TEXT("one only one knows"), Knows(S.Bred(Dex), Late), 0);
	int Disc = 0; for (const int Move : B.Machines[504]) if (!List.Contains(Move) && !Dex.Kinds[504].Learns.ContainsByPredicate([&](const auto& L) { return L.Key == Move; })) { Disc = Move; break; } Dad.Moves = { { Disc, 5 } }; Is(TEXT("a TM move of the father's"), Disc && Knows(S.Bred(Dex), Disc), 1); Swap(Dad.Moves, Mum.Moves); Is(TEXT("not of the mother's"), Knows(S.Bred(Dex), Disc), 0);
	Pair(25, 0, 25, 1); S.Care.Resident[1]->Item = LIGHT_BALL; Is(TEXT("Volt Tackle"), Knows(S.Bred(Dex), VOLT_TACKLE), 1);
	// nobody hatches as something evolved, but for those that need an incense
	int Hatched = 0; for (const auto& K : B.Kinds) if (Dex.Kinds.IsValidIndex(K.Key) && Dex.Kinds[K.Key].Name.Len() && K.Value.Groups[0] != UNKNOWN_GROUP && K.Value.Species != DITTO && Dex.Kinds[K.Key].Name[0] != 0x2015) { Put(0, K.Key, 1); Put(1, DITTO, 2); S.Care.Seed = K.Key; const FMon M = S.Bred(Dex); Hatched++; if (!Dex.Kinds.IsValidIndex(M.Index) || Dex.Kinds[M.Index].Name.IsEmpty() || !M.Moves.Num() || (Dex.Kinds.ContainsByPredicate([&](const FKind& O) { return O.Evolves.ContainsByPredicate([&](const auto& E) { return E.To == M.Index; }); }) && !B.Incense.ContainsByPredicate([&](const auto& I) { return I[2] == M.Index; }))) { Wrong++; UE_LOG(LogRemasterBreed, Error, TEXT("check: %s hatches %s"), *Dex.Kinds[K.Key].Name, *Dex.Kinds[M.Index].Name); } }
	// the walk: about one Egg in 1600 / 50 rolls of 17 steps
	Pair(504, 0, 504, 1); S.Care.Seed = 0; S.Party = { Dex.Make(498, 10, Random) }; int Eggs = 0; for (int i = 0; i < 1700000; i++) { S.Court(Random); if (S.Care.Seed) { Eggs++; S.Care.Seed = 0; } } Is(TEXT("Eggs in 1,700,000 steps, near 3,125"), Eggs > 2900 && Eggs < 3350, 1);
	S.Care.Seed = 5; const FMon Due = S.Bred(Dex); Is(TEXT("taken"), S.TakeEgg(Dex) && S.Party.Last().IsEgg() && S.Party.Last().Index == Due.Index && S.Party.Last().Nature == Due.Nature && !S.Care.Seed, 1); Is(TEXT("its steps"), S.Party.Last().Incubation, B.Kind(504).Cycles * 257);
	const auto& Needs = Dex.Growth[Dex.Kinds[504].Growth]; FMon& Pupil = *S.Care.Resident[0]; Pupil = Dex.Make(504, 10, Random); Pupil.Moves.SetNum(1); Pupil.Item = MIRROR_HERB; S.Care.Resident[1]->Moves = { { Dex.Eggs[504][0], 5 } }; S.Care.Earned[0] = Needs[13] - Needs[10]; int New = 0; for (const auto& L : Dex.Kinds[504].Learns) New += L.Value > 10 && L.Value <= 13;
	Is(TEXT("its level by now"), S.CareLevel(Dex, 0), 13); Is(TEXT("withdrawn"), S.WithdrawCare(0, Dex), 1); const FMon& Back = S.Party.Last(); Is(TEXT("level 13"), Back.Level, 13); Is(TEXT("what it learned, and by the Mirror Herb"), Back.Moves.Num(), FMath::Min(4, 1 + New + 1)); Is(TEXT("the other moves up"), S.Care.Resident[0].IsSet() && !S.Care.Resident[1].IsSet(), 1);
	Is(TEXT("words"), B.Word(TEXT("name")) == TEXT("Egg") && B.Word(FBreeding::Watch(5 * 257)).Contains(TEXT("soon")) && B.Word(FBreeding::Watch(5 * 257 + 1)).Contains(TEXT("close")) && B.Word(FBreeding::Watch(41 * 257)).Contains(TEXT("long time")), 1);
	UE_LOG(LogRemasterBreed, Display, TEXT("breeding check, %d kinds: %d wrong"), Hatched, Wrong);
}
