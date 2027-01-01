// Journeys between the games of one save: who may go where, what comes along, and the check that nothing is lost or doubled. The rules: notes/regions/travel/README.md.
#include "RemasterGame.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterRegions, Log, All);

namespace
{
constexpr int MOST = 999, RICHEST = MAX_int32 / 2; // as in Shop.cpp
bool Champion(const FStory& S) { return S.Flags.Contains(CLEARED); }
bool Fights(const FStory& S) { return S.Party.ContainsByPredicate([](const FMon& M) { return !M.IsEgg() && M.Now > 0; }); }
bool Opens(const TArray<uint8>& Bytes, FSaved& Out, const FObj& Data, const FDex& Dex) { return GameOf(Bytes) && Unpack(Bytes, Out, Data, Dex, false); }

// Everything that may never become more or less by travelling
struct FLedger
{
	TMap<int, int64> Goods; TArray<uint32> Mons; int64 Money = 0;
	void Add(const FStory& S)
	{
		const auto One = [&](const FMon& M)
		{
			uint32 H = HashCombine(GetTypeHash(M.Index), GetTypeHash(M.Exp)); for (const int V : M.IV) H = HashCombine(H, V); for (const int V : M.EV) H = HashCombine(H, V); for (const FSlot& V : M.Moves) H = HashCombine(H, V.Move);
			for (const int V : { M.Nature, M.Ability, M.Item, M.Gender, M.Ball, M.Incubation, int(M.bShiny), M.Home ? M.Home : S.Game }) H = HashCombine(H, V); Mons.Add(HashCombine(H, GetTypeHash(M.Nick)));
		};
		for (const FMon& M : S.Party) One(M); for (const auto& P : S.Stored) One(P.Value); for (const auto& R : S.Care.Resident) if (R.IsSet()) One(R.GetValue());
		for (const auto& P : S.Bag) if (P.Value) Goods.FindOrAdd(P.Key) += P.Value; Money += S.Money;
	}
	bool operator==(FLedger& O) { Mons.Sort(); O.Mons.Sort(); return Money == O.Money && Mons == O.Mons && Goods.OrderIndependentCompareEqual(O.Goods); }
};
void Tally(FLedger& L, const FStory& S, const FObj& Data, const FDex& Dex) // a broken one counts for nothing: nobody touches it
{
	L.Add(S); for (const TArray<uint8>& P : S.Parked) { FSaved G; if (Opens(P, G, Data, Dex)) L.Add(G.Story); }
}
}

// Things, TMs that are missing, and money, as far as there is room; the rest stays where it was. HMs and key items belong to a region's story
void Pool(const FDex& Dex, FStory& To, FStory& From)
{
	for (auto It = From.Bag.CreateIterator(); It; ++It)
	{
		const int Item = It.Key(), Pocket = Dex.Goods.IsValidIndex(Item) ? Dex.Goods[Item].Pocket : 4; if (Pocket == 4 || (Item >= 420 && Item <= 425)) continue;
		const int Has = To.Bag.FindRef(Item), Moves = Pocket == 2 && Has ? 0 : FMath::Min(It.Value(), MOST - Has); if (Moves <= 0) continue;
		To.Bag.FindOrAdd(Item) += Moves; if (!(It.Value() -= Moves)) It.RemoveCurrent();
	}
	const int Cash = FMath::Min(From.Money, RICHEST - To.Money); To.Money += Cash; From.Money -= Cash;
}

// From the running game to another one of the same save, all on copies. Fresh: how the other begins, if it is not in the save yet. What comes back in Run is running afterwards
bool Depart(FSaved& Run, int To, bool bBring, const FSaved* Fresh, const FObj& Data, const FDex& Dex, FString& Why)
{
	FLedger Before, After; Tally(Before, Run.Story, Data, Dex); const auto No = [&](const TCHAR* What) { Why = What; return false; };
	const int Items = Dex.Items.Num(); FSaved A = Run, B; A.Story.Settle(); TArray<TArray<uint8>> Parked = MoveTemp(A.Story.Parked); A.Story.Parked.Reset();
	const int Place = Parked.IndexOfByPredicate([&](const TArray<uint8>& P) { return GameOf(P) == To; });
	if (Place >= 0) { if (!Opens(Parked[Place], B, Data, Dex)) return No(TEXT("This journey cannot be opened now.")); Parked.RemoveAt(Place); }
	else if (Fresh) { B = *Fresh; FLedger Start; Start.Add(B.Story); Before.Mons.Append(Start.Mons); Before.Money += Start.Money; for (const auto& P : Start.Goods) Before.Goods.FindOrAdd(P.Key) += P.Value; }
	else return No(TEXT("There is no such journey."));
	if (B.Story.Parked.Num() || A.Story.Game == To) return No(TEXT("This journey cannot be opened now."));

	if (Champion(B.Story)) // otherwise nothing goes in
	{
		const auto Take = [&](FStory& From) // their team comes along; the one that waited goes to the boxes here
		{
			FStory& S = B.Story; if (S.Stored.Num() + S.Party.Num() > BOXES * BOX_SIZE) return false;
			for (FMon& M : S.Party) { if (!M.IsEgg()) Dex.Heal(M); S.Stored.Add(S.FreePlace(), M); }
			S.Party = MoveTemp(From.Party); From.Party.Reset(); for (FMon& M : S.Party) if (!M.IsEgg()) { Dex.Heal(M); S.Own(M.Index); } return true;
		};
		if (Champion(A.Story) && (bBring || !Fights(B.Story)) && !Take(A.Story)) return No(TEXT("There is no room for both teams there. Please make room in a box."));
		for (int i = Parked.Num() - 1; i >= 0; i--) // the one left last first
		{
			FSaved G; if (!Opens(Parked[i], G, Data, Dex) || !Champion(G.Story)) continue;
			if (!Fights(B.Story) && Fights(G.Story) && !Take(G.Story)) return No(TEXT("There is no room for both teams there. Please make room in a box."));
			Pool(Dex, B.Story, G.Story); Parked[i] = Pack(G, Items);
		}
		if (Champion(A.Story)) Pool(Dex, B.Story, A.Story);
		if (!Fights(B.Story)) return No(TEXT("No Pokemon that can fight would be with you there."));
	}
	Parked.Add(Pack(A, Items)); B.Story.Parked = MoveTemp(Parked);

	// what was written must open again and hold the same as before
	FSaved Again; const TArray<uint8> Bytes = Pack(B, Items); if (!Unpack(Bytes, Again, Data, Dex, false)) return No(TEXT("The journey could not be written down. Nothing has changed."));
	Tally(After, Again.Story, Data, Dex); if (!(Before == After)) { UE_LOG(LogRemasterRegions, Error, TEXT("a journey would lose or double something: %d Pokemon before, %d after"), Before.Mons.Num(), After.Mons.Num()); return No(TEXT("The journey could not be written down. Nothing has changed.")); }
	Again.bVisit = B.bVisit; Run = MoveTemp(Again); return true;
}

// One Pokemon between the running game and the box of another with access: its place there and here, either one or both taken. Here may be PARTY + n
bool Across(FStory& S, int Index, int There, int Here, const FObj& Data, const FDex& Dex)
{
	FSaved G; if (!Champion(S) || !S.Parked.IsValidIndex(Index) || There < 0 || There >= BOXES * BOX_SIZE || !Opens(S.Parked[Index], G, Data, Dex) || !Champion(G.Story)) return false;
	FStory New = S; New.Settle(); const FMon* Theirs = G.Story.At(There); const FMon* Ours = New.At(Here); if (!Theirs && !Ours) return false;
	const auto Rest = [&](FMon M) { if (!M.IsEgg()) Dex.Heal(M); return M; }; const TOptional<FMon> In = Theirs ? Rest(*Theirs) : TOptional<FMon>(), Out = Ours ? Rest(*Ours) : TOptional<FMon>();
	if (Here >= PARTY) { const int I = Here - PARTY; if (Out && In) New.Party[I] = *In; else if (Out) New.Party.RemoveAt(I); else if (New.Party.Num() < 6) New.Party.Add(*In); else return false; }
	else if (Here < 0 || Here >= BOXES * BOX_SIZE) return false; else if (In) New.Stored.Add(Here, *In); else New.Stored.Remove(Here);
	if (!Fights(New)) return false; if (Out) G.Story.Stored.Add(There, *Out); else G.Story.Stored.Remove(There);
	if (In && !In->IsEgg()) New.Own(In->Index); if (Out && !Out->IsEgg()) G.Story.Own(Out->Index);
	New.Parked[Index] = Pack(G, Dex.Items.Num()); FLedger Before, After; Tally(Before, S, Data, Dex); Tally(After, New, Data, Dex); if (!(Before == After)) return false;
	S = MoveTemp(New); return true;
}

// ---- the running game ----

const FGameKind* ARemasterGame::Newest(int Region) const // the game of a region that counts: the running one, else its last part
{
	const FGameKind* Best = KindOf(Story.Game); if (Best->Region == Region) return Best; Best = nullptr;
	for (const TArray<uint8>& P : Story.Parked)
	{
		int Game = GameOf(P); if (!Game && P.Num() >= 16) FMemory::Memcpy(&Game, P.GetData() + 12, 4); // broken, but perhaps it still says what it was
		if (const FGameKind* K = KindOf(Game); K && K->Region == Region && (!Best || K->Part > Best->Part)) Best = K;
	}
	return Best;
}

EAccess ARemasterGame::Access(int Region) const
{
	const auto Made = [](const FGameKind& K) { return FPaths::FileExists(FPaths::ProjectDir() / TEXT("extracted") / K.Folder / TEXT("game.json")); };
	const FGameKind* K = Newest(Region); if (!K) { K = FirstOf(Region); return K && Made(*K) ? EAccess::New : EAccess::NotMade; }
	if (K->Game == Story.Game) return Champion(Story) ? EAccess::Open : EAccess::Going;
	const TArray<uint8>* P = Story.Parked.FindByPredicate([&](const TArray<uint8>& Q) { return GameOf(Q) == K->Game; }); FSaved G;
	return !P || !Made(*K) || !Opens(*P, G, Data, Dex) ? EAccess::Broken : Champion(G.Story) ? EAccess::Open : EAccess::Going;
}

// Why not, in words for the player; empty: done. The caller has the picture dark
FString ARemasterGame::Travel(int Region, bool bBring)
{
	const FString Later = TEXT("Finish what you are doing first."); if (Fight || Story.Friend.bOn || !Fights(Story) || Hatches.Num() || KindOf(Story.Game)->Region == Region) return Later;
	const EAccess State = Access(Region); if (State == EAccess::NotMade || State == EAccess::Broken) return TEXT("There is no ship to this region now.");
	const FGameKind* To = State == EAccess::New ? FirstOf(Region) : Newest(Region); const int From = Story.Game;
	FSaved Run = Snapshot(), Fresh; FString Why; const FStory Was = Story;
	if (!ReadGame(To->Game)) return TEXT("The files of this region are missing.");
	if (State == EAccess::New)
	{
		Story = FStory(); Story.Game = To->Game; Story.Name = Was.Name; Story.Id = Was.Id; Story.Difficulty = Was.Difficulty; Story.Began = FDateTime::Now().GetTicks(); AtOnce(9600);
		Story.RestZone = Info.Rest.Zone; Story.RestAt = Info.Rest.At; Fresh.Story = Story; Fresh.Zone = Info.Start.Zone; Fresh.At = Info.Start.At; Fresh.Facing = SOUTH; Story = Was;
	}
	FSaved Checked; if (!Depart(Run, To->Game, bBring, State == EAccess::New ? &Fresh : nullptr, Data, Dex, Why) || !Unpack(Pack(Run, Dex.Items.Num()), Checked, Data, Dex))
	{
		ReadGame(From); return Why.IsEmpty() ? FString(TEXT("This journey cannot be opened now.")) : Why;
	}
	bRiding = bSurfing = bRepelExpired = false; Story = Run.Story; Played = Run.Played; TickVersion(); OwnRules();
	Load(Run.Zone, Run.At, Run.Facing, State == EAccess::New ? nullptr : &Run); if (State == EAccess::New && Info.Begin) Begin(Info.Begin);
	UE_LOG(LogRemasterRegions, Display, TEXT("from %s to %s, %s: %d in the party, %d games wait"), KindOf(From)->Name, To->Name, State == EAccess::New ? TEXT("a new journey") : State == EAccess::Open ? TEXT("with access") : TEXT("where it was left"), Story.Party.Num(), Story.Parked.Num());
	return FString();
}

// ---- with -TravelCheck ----

void ARemasterGame::CheckTravel()
{
	int Wrong = 0, Made = 0, Refused = 0, Moved = 0; const auto Is = [&](bool bRight, const TCHAR* What) { if (!bRight) { Wrong++; UE_LOG(LogRemasterRegions, Error, TEXT("travel: %s"), What); } };
	FRandomStream Dice(41); const int Games[] = { BLACK2, 250, 8, 3 }; TArray<int> Kinds; for (const auto& P : Dex.Pictures) if (Dex.Kinds.IsValidIndex(P.Key) && Dex.Kinds[P.Key].Name.Len()) Kinds.Add(P.Key); TArray<int> Goods; for (int i = 1; i < Dex.Goods.Num(); i++) if (Dex.Items[i].Len() && Dex.Goods[i].Pocket != 4) Goods.Add(i);
	const auto Catch = [&](FStory& S) { FMon M = Dex.Make(Kinds[Dice.RandHelper(Kinds.Num())], Dice.RandRange(2, 60), Dice); if (Dice.RandHelper(4) == 0) M.Nick = TEXT("Pal"); S.Keep(Dex, M); };
	const auto New = [&](int Game) { FSaved G; G.Zone = Data->GetObjectField(TEXT("scenes"))->HasField(TEXT("427")) ? 427 : 0; G.Story.Game = Game; G.Story.Name = TEXT("Test"); G.Story.Money = 3000; Catch(G.Story); return G; };
	FString Why; FSaved Run = New(BLACK2); Catch(Run.Story);
	for (int Step = 0; Step < 1000; Step++)
	{
		FStory& S = Run.Story; for (int i = Dice.RandHelper(3); i > 0; i--) Catch(S); if (Dice.RandHelper(2)) { const int Item = Goods[Dice.RandHelper(Goods.Num())]; int& N = S.Bag.FindOrAdd(Item); N = FMath::Min(MOST, N + Dice.RandRange(1, 700)); }
		if (!Dice.RandHelper(5)) S.Money = FMath::Min<int64>(RICHEST, int64(S.Money) + Dice.RandHelper(RICHEST)); if (!Dice.RandHelper(25)) S.Flags.Add(CLEARED); if (S.Stored.Num() > 200) for (auto It = S.Stored.CreateIterator(); It && S.Stored.Num() > 20; ++It) It.RemoveCurrent();
		if (S.Party.Num() > 1 && Dice.RandHelper(2)) S.Shift(Dex, PARTY + Dice.RandHelper(S.Party.Num()), S.FreePlace());
		FLedger Before, After; Tally(Before, S, Data, Dex);
		if (S.Parked.Num() && !Dice.RandHelper(3)) { const int There = Dice.RandHelper(40); if (Across(S, Dice.RandHelper(S.Parked.Num()), There, Dice.RandHelper(2) ? PARTY + Dice.RandHelper(6) : Dice.RandHelper(40), Data, Dex)) Moved++; }
		else
		{
			const int To = Games[Dice.RandHelper(4)]; if (To == S.Game) continue; const bool bKnown = S.Parked.ContainsByPredicate([&](const TArray<uint8>& P) { return GameOf(P) == To; }); FSaved Fresh; if (!bKnown) { Fresh = New(To); Before.Add(Fresh.Story); }
			TMap<int, TArray<uint8>> Sealed; for (const TArray<uint8>& P : S.Parked) { FSaved G; if (Opens(P, G, Data, Dex) && !Champion(G.Story)) Sealed.Add(GameOf(P), P); }
			const int From = S.Game; if (!Depart(Run, To, Dice.RandHelper(2) != 0, bKnown ? nullptr : &Fresh, Data, Dex, Why)) { Refused++; if (!bKnown) continue; } else { Made++; Is(S.Game == To && GameOf(S.Parked.Last()) == From, TEXT("the right one runs, and the other was left last")); }
			for (const TArray<uint8>& P : Run.Story.Parked) if (const TArray<uint8>* Was = Sealed.Find(GameOf(P))) Is(P == *Was, TEXT("a sealed game stays the same byte for byte"));
		}
		Tally(After, Run.Story, Data, Dex); Is(Before == After, TEXT("nothing lost, nothing doubled")); Is(Fights(Run.Story), TEXT("always one that can fight"));
	}
	Is(Made > 300 && Moved > 20, TEXT("enough journeys were made to mean something"));

	// one at a time
	const auto Full = [&](int Game, int Boxed, bool bChampion) { FSaved G = New(Game); for (int i = 0; i < Boxed; i++) G.Story.Stored.Add(i, G.Story.Party[0]); if (bChampion) G.Story.Flags.Add(CLEARED); return G; }; const int Items = Dex.Items.Num();
	for (const int Boxed : { 720, 719 }) { FSaved Here = Full(BLACK2, 0, true), There = Full(250, Boxed, true); Here.Story.Parked = { Pack(There, Items) }; const TArray<uint8> Was = Pack(Here, Items); const bool bWent = Depart(Here, 250, true, nullptr, Data, Dex, Why); Is(bWent == (Boxed == 719), TEXT("full boxes: refused, one free place: moved")); Is(bWent ? Here.Story.Stored.Num() == 720 && Here.Story.Party.Num() == 1 : Pack(Here, Items) == Was, TEXT("two teams: whole, or untouched")); }
	{ FSaved Here = Full(BLACK2, 0, true), There = Full(250, 0, false); Here.Story.Bag.Add(1, 5); const int Mine = Here.Story.Party[0].Exp; There.Story.Money = 7; Here.Story.Parked = { Pack(There, Items) }; Is(Depart(Here, 250, true, nullptr, Data, Dex, Why) && Here.Story.Money == 7 && !Here.Story.Bag.Num() && Here.Story.Party.Num() == 1, TEXT("nothing goes into a region without access")); Is(Depart(Here, BLACK2, true, nullptr, Data, Dex, Why) && Here.Story.Bag.FindRef(1) == 5 && Here.Story.Party[0].Exp == Mine, TEXT("and all is there on the way back")); }
	{ FSaved Here = Full(BLACK2, 0, true), There = Full(250, 0, true); Here.Story.Bag = { { 1, 999 }, { 420, 1 }, { 328, 1 } }; There.Story.Bag = { { 1, 990 }, { 328, 1 } }; There.Story.Money = RICHEST - 5; Here.Story.Parked = { Pack(There, Items) }; Is(Depart(Here, 250, true, nullptr, Data, Dex, Why) && Here.Story.Bag.FindRef(1) == 999 && Here.Story.Bag.FindRef(328) == 1 && !Here.Story.Bag.Contains(420) && Here.Story.Money == RICHEST, TEXT("limits: 999, the most money, one TM, no HM")); FSaved Left; Is(Opens(Here.Story.Parked[0], Left, Data, Dex) && Left.Story.Bag.FindRef(1) == 990 && Left.Story.Bag.FindRef(328) == 1 && Left.Story.Bag.FindRef(420) == 1 && Left.Story.Money == 2995 && !Left.Story.Party.Num(), TEXT("the rest stays behind")); }
	{ FSaved Here = Full(BLACK2, 0, true), There = Full(250, 0, true); Here.Story.Parked = { Pack(There, Items) }; Here.Story.Parked[0].Last() ^= 1; const TArray<uint8> Was = Here.Story.Parked[0]; Is(!Depart(Here, 250, true, nullptr, Data, Dex, Why) && Here.Story.Parked[0] == Was, TEXT("a broken journey is not begun anew")); Story = Here.Story; Is(Access(STANDIN) == EAccess::Broken && Access(UNOVA) == EAccess::Open && Access(JOHTO) == EAccess::NotMade, TEXT("the states on the map")); }
	UE_LOG(LogRemasterRegions, Display, TEXT("travel check: %d journeys, %d refused, %d moved between boxes, %d wrong"), Made, Refused, Moved, Wrong);
}
