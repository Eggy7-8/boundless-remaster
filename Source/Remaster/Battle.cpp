#include "Battle.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattle, Log, All);
using FList = TArray<TSharedPtr<FJsonValue>>;

namespace
{
constexpr int STRUGGLE = 165, PLAIN = 16;
void Ints(const FList& From, int* To, int N) { for (int i = 0; i < N; i++) To[i] = From[i]->AsNumber(); }
TArray<int> Row(const FList& From) { TArray<int> R; for (const auto& V : From) R.Add(V->AsNumber()); return R; }
TArray<FString> Words(const FList& From) { TArray<FString> R; for (const auto& V : From) R.Add(V->AsString()); return R; }
TArray<FSaid> Pair(const FList& From) { TArray<FSaid> R; for (const auto& V : From) R.Add(Words(V->AsArray())); return R; }
}

bool FDex::Load(const FString& Path)
{
	FString Text; TSharedPtr<FJsonObject> D; if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) return false;
	for (const auto& V : D->GetArrayField(TEXT("pokemon")))
	{
		FKind& K = Kinds.AddDefaulted_GetRef(); if (V->IsNull()) continue;
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); }; K.Name = O->GetStringField(TEXT("name"));
		Ints(O->GetArrayField(TEXT("stats")), K.Stats, 6); Ints(O->GetArrayField(TEXT("evs")), K.Evs, 6); Ints(O->GetArrayField(TEXT("types")), K.Types, 2); Ints(O->GetArrayField(TEXT("abilities")), K.Abilities, 3); Ints(O->GetArrayField(TEXT("held")), K.Held, 3);
		K.Catch = N(TEXT("catch")); K.Exp = N(TEXT("exp")); K.Growth = N(TEXT("growth")); K.Gender = N(TEXT("gender"));
		for (const auto& L : O->GetArrayField(TEXT("learns"))) K.Learns.Add({ (int)L->AsArray()[0]->AsNumber(), (int)L->AsArray()[1]->AsNumber() });
	}
	for (const auto& V : D->GetArrayField(TEXT("moves")))
	{
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); };
		FMove& M = Moves.Add_GetRef({ O->GetStringField(TEXT("name")), N(TEXT("type")), N(TEXT("quality")), N(TEXT("category")), N(TEXT("power")), N(TEXT("accuracy")), N(TEXT("pp")), N(TEXT("priority")), N(TEXT("condition")), N(TEXT("chance")),
			N(TEXT("crit_stage")), N(TEXT("flinch")), N(TEXT("drain")), N(TEXT("heal")), N(TEXT("target")), N(TEXT("min_hits")), N(TEXT("max_hits")), N(TEXT("flags")) });
		for (const auto& S : O->GetArrayField(TEXT("stats"))) { int C[3]; Ints(S->AsArray(), C, 3); M.Changes.Add({ C[0], C[1], C[2] }); }
	}
	for (const auto& V : D->GetArrayField(TEXT("growth"))) Growth.Add(Row(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("chart"))) Chart.Add(Row(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("grass"))) { int G[3]; Ints(V->AsArray(), G, 3); Grass.Add({ G[0], G[1], G[2] }); }
	Types = Words(D->GetArrayField(TEXT("types"))); Abilities = Words(D->GetArrayField(TEXT("abilities"))); Items = Words(D->GetArrayField(TEXT("items"))); Starters = Row(D->GetArrayField(TEXT("starters")));
	for (const auto& V : D->GetArrayField(TEXT("goods"))) { const auto& G = V->AsArray(); const auto N = [&](int i) { return (int)G[i]->AsNumber(); }; Goods.Add({ N(0), N(1), N(2), N(3), N(4), N(5), N(6) }); }
	const auto Texts = [&](const TCHAR* Field, TArray<FString>& Out) { for (const auto& V : D->GetArrayField(Field)) Out.Add(V->AsString()); };
	Texts(TEXT("itemsaid"), ItemSaid); Texts(TEXT("movesaid"), MoveSaid); Texts(TEXT("abilitysaid"), AbilitySaid); Texts(TEXT("natures"), Natures);
	for (const auto& P : D->GetObjectField(TEXT("places"))->Values) Places.Add(FCString::Atoi(*FString(P.Key)), P.Value->AsString());
	for (const auto& P : D->GetObjectField(TEXT("said"))->Values) Said.Add(FString(P.Key), Words(P.Value->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("both"))->Values) Both.Add(FString(P.Key), Pair(P.Value->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("stats"))->Values) for (const auto& V : P.Value->AsArray()) Stats.FindOrAdd(FString(P.Key)).Add(Pair(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("used"))) Used.Add(Pair(V->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("pictures"))->Values) for (const auto& V : P.Value->AsArray()) 
	{
		const auto& O = V->AsObject(); FPicture& Q = Pictures.FindOrAdd(FCString::Atoi(*FString(P.Key))).AddDefaulted_GetRef(); int B[4]; Ints(O->GetArrayField(TEXT("box")), B, 4); Q.Box = FIntRect(B[0], B[1], B[2], B[3]);
		Ints(O->GetArrayField(TEXT("size")), B, 2); Q.Size = { B[0], B[1] }; Q.Frames = O->GetIntegerField(TEXT("frames")); const TArray<int> S = Row(O->GetArrayField(TEXT("steps"))); Q.Long = 0;
		for (int i = 0; i + 1 < S.Num(); i += 2) { Q.Steps.Add({ S[i], S[i + 1] }); Q.Long += S[i + 1]; }
	}
	return true;
}

// ---- one Pokemon ----

int FDex::Stat(const FMon& M, int S) const
{
	const int X = (2 * Kinds[M.Index].Stats[S] + M.IV[S] + M.EV[S] / 4) * M.Level / 100; if (S == HP) return X + M.Level + 10;
	const int Order[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }; const bool bUp = Order[M.Nature / 5] == S, bDown = Order[M.Nature % 5] == S;
	return (X + 5) * (bUp == bDown ? 100 : bUp ? 110 : 90) / 100;
}

void FDex::Heal(FMon& M) const { M.Now = Most(M); M.Status = EStatus::Well; M.Sleep = 0; for (FSlot& S : M.Moves) S.PP = Moves[S.Move].PP; }

FString FDex::Use(int Item, FMon& M) const
{
	if (!Goods.IsValidIndex(Item)) return FString();
	const FGood& G = Goods[Item]; if ((M.Now <= 0) != (G.bRevive != 0)) return FString();
	const int Full = Most(M), Was = M.Now, By = G.Heal == 255 ? Full : G.Heal == 254 ? Full / 2 : G.Heal == 253 ? Full / 4 : G.Heal; const int Bits[] = { 0, 0x10, 1, 8, 4, 2 }; // of the statuses, as the items number them
	const bool bCured = G.bRevive || (G.Cure & Bits[(int)M.Status]); if (By) M.Now = FMath::Min(Full, Was + FMath::Max(1, By)); if (bCured) { M.Status = EStatus::Well; M.Sleep = 0; }
	if (G.bRevive) return Name(M) + TEXT(" recovered\nfrom fainting!");
	if (M.Now > Was) return FString::Printf(TEXT("%s's HP was restored\nby %d point(s)."), *Name(M), M.Now - Was);
	if (bCured) return Name(M) + TEXT(" is healthy again!");
	TArray<FSlot*> Low; for (FSlot& S : M.Moves) if (G.PP && S.PP < Moves[S.Move].PP) Low.Add(&S);
	if (!Low.Num()) return FString();
	if (!G.bAll) { FSlot* Least = Low[0]; for (FSlot* S : Low) if (S->PP < Least->PP) Least = S; Low = { Least }; } // shortcut: the emptiest move, where the game asks which; when Ethers are common enough to matter
	for (FSlot* S : Low) S->PP = FMath::Min(Moves[S->Move].PP, S->PP + G.PP);
	return Name(M) + TEXT("'s PP was restored.");
}

FMon FDex::Make(int Index, int Level, FRandomStream& Luck) const
{
	const FKind& K = Kinds[Index]; FMon M; M.Index = Index; M.Level = Level; M.Exp = Growth[K.Growth][Level]; M.Nature = Luck.RandHelper(25); M.Ability = K.Abilities[Luck.RandHelper(2)];
	for (int& V : M.IV) V = Luck.RandHelper(32);
	M.Gender = K.Gender == 255 ? 2 : K.Gender == 254 ? 1 : K.Gender == 0 ? 0 : Luck.RandHelper(256) < K.Gender;
	for (const auto& L : K.Learns) if (L.Value <= Level && !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == L.Key; })) { if (M.Moves.Num() == 4) M.Moves.RemoveAt(0); M.Moves.Add({ L.Key, 0 }); }
	Heal(M); return M;
}

FMon FDex::Meet(FRandomStream& Luck) const
{
	const int Odds[] = { 20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1 }; int Roll = Luck.RandHelper(100), i = 0; while (Roll >= Odds[i]) Roll -= Odds[i++];
	FMon M = Make(Grass[i].Index, Luck.RandRange(Grass[i].Low, Grass[i].High), Luck);
	const int (&H)[3] = Kinds[M.Index].Held; Roll = Luck.RandHelper(100); M.Item = H[0] && H[0] == H[1] ? H[0] : Roll < 50 ? H[0] : Roll < 55 ? H[1] : 0; return M;
}

int FDex::Against(int Type, const FMon& M) const { const int (&T)[2] = Kinds[M.Index].Types; return Chart[Type][T[0]] * (T[0] == T[1] ? 4 : Chart[Type][T[1]]); }

// ---- the sums: notes/chatgpt/battle-rules.md has where they come from ----

int FDex::Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned)
{
	int64 D = int64(2 * Level / 5 + 2) * Power * Attack / FMath::Max(1, Defense) / 50 + 2;
	if (bCritical) D *= 2;
	D = D * (100 - Roll) / 100; if (bOwnType) D = (D * 6144 + 2047) / 4096;
	D = D * Effect / PLAIN; if (!Effect) return 0;
	if (bBurned) D /= 2;
	return FMath::Max<int64>(1, D);
}

int FDex::Award(int Pool, int Loser, int Winner)
{
	const auto Q = [](int64 N) { return int64(N * N * (FMath::FloorToDouble(FMath::Sqrt(double(N)) * 4096 + 0.5) / 4096)); };
	return int64(Pool) * Q(2 * Loser + 10) / Q(Loser + Winner + 10) + 1;
}

int FDex::Hold(int Most, int Now, int Catch, int Ball, EStatus Status) // Ball: 4096 is a plain one
{
	int64 X = int64(3 * Most - 2 * Now) * Catch * Ball / (3 * Most); X = X * (Status == EStatus::Well ? 10 : Status == EStatus::Asleep || Status == EStatus::Frozen ? 25 : 15) / 10;
	return X >= 255 * 4096 ? 65536 : int(65536 / FMath::Sqrt(FMath::Sqrt(255. * 4096 / FMath::Max<int64>(X, 1))));
}

// ---- a battle ----

FBattle::FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed) : Wild(W), Dex(D), Party(P), Luck(Seed)
{
	Active = FMath::Max(0, Party.IndexOfByPredicate([](const FMon& M) { return M.Now > 0; }));
	Shows.Add({ EShow::Come, 1, 0, 0, {}, Wild }); Say(Dex.Said[TEXT("appeared")], { Dex.Name(Wild) }); Enter(Active);
}

void FBattle::Say(const FSaid& What, const TArray<FString>& Names)
{
	FShow& S = Shows.Add_GetRef({ EShow::Say }); S.Pages = What; for (FString& Page : S.Pages) for (int i = 0; i < Names.Num(); i++) Page.ReplaceInline(*FString::Printf(TEXT("{w%d}"), i), *Names[i]);
}

void FBattle::Enter(int To)
{
	Active = To; Fought.Add(To); FMemory::Memzero(Stage[0]); bFlinched[0] = bLight[0] = false; Say(Dex.Said[TEXT("go")], { Dex.Name(Mon(0)) }); Shows.Add({ EShow::Come, 0, To, 0, {}, Mon(0) });
}

void FBattle::Hurt(int Who, int By) { FMon& M = Mon(Who); M.Now = FMath::Max(0, M.Now - By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Restore(int Who, int By) { FMon& M = Mon(Who); M.Now = FMath::Min(Dex.Most(M), M.Now + By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Ill(int Who, EStatus S) { Mon(Who).Status = S; Shows.Add({ EShow::Status, Who, (int)S }); }

int FBattle::Pace(int Who)
{
	int V = FDex::Staged(Dex.Stat(Mon(Who), SPEED), Stage[Who][SPEED]); if (bLight[Who]) V *= 2;
	return Mon(Who).Status == EStatus::Paralyzed ? V / 4 : V;
}

int FBattle::Picks() { TArray<int> Can; for (int i = 0; i < Wild.Moves.Num(); i++) if (Wild.Moves[i].PP > 0) Can.Add(i); return Can.Num() ? Can[Below(Can.Num())] : -1; }

void FBattle::Fight(int Slot)
{
	Shows.Reset(); const int His = Picks(); const auto Rank = [&](int Who, int S) { return S < 0 ? 0 : Dex.Moves[Mon(Who).Moves[S].Move].Priority; };
	const int Mine = Rank(0, Slot), Its = Rank(1, His), A = Pace(0), B = Pace(1); const int First = Mine != Its ? Mine < Its : A != B ? A < B : Below(2);
	Use(First, First ? His : Slot); if (Fallen()) return;
	Use(!First, First ? Slot : His); if (!Fallen()) After();
}

void FBattle::Use(int Who, int Slot)
{
	FMon& M = Mon(Who);
	if (M.Status == EStatus::Asleep)
	{
		M.Sleep -= Has(Who, TEXT("Early Bird")) ? 2 : 1; if (M.Sleep > 0) return Both(TEXT("sleeping"), Who);
		Ill(Who, EStatus::Well); Both(TEXT("woke"), Who);
	}
	if (M.Status == EStatus::Frozen) { if (Below(5)) return Both(TEXT("ice"), Who); Ill(Who, EStatus::Well); Both(TEXT("thawed"), Who); }
	if (bFlinched[Who]) return Both(TEXT("flinched"), Who);
	if (M.Status == EStatus::Paralyzed && Below(4) == 0) return Both(TEXT("numb"), Who);
	const int Number = Slot < 0 ? STRUGGLE : M.Moves[Slot].Move; const FMove& V = Dex.Moves[Number]; if (Slot >= 0) M.Moves[Slot].PP--;
	Say(Dex.Used[Number][Who], { Dex.Name(M) });
	// shortcut: only the kinds of moves that numbers describe; the others when trainers and later towns need them
	const bool bPlain = V.Quality == 0 || V.Quality == 4 || (V.Quality >= 6 && V.Quality <= 8), bStrikes = V.Category > 0;
	if (V.Condition > 5 || V.Condition < 0 || V.Flags & 6 || (bStrikes ? !bPlain || V.Power < 2 : V.Quality < 1 || V.Quality > 3)) return Say({ TEXT("(This move is not made yet.)") });
	Shows.Add({ EShow::Act, Who, V.Type, V.Category }); Shows.Last().Move = Number;
	if (!V.OnSelf() && V.Accuracy <= 100)
	{
		const int By = FMath::Clamp(Stage[Who][ACCURACY] - Stage[!Who][EVASION], -6, 6);
		if (Below(100) >= FMath::Min(100, FDex::Staged(V.Accuracy, By, 3))) return Both(TEXT("avoided"), !Who);
	}
	if (bStrikes) return Strike(Who, V);
	if (V.Quality == 1) { if (!Afflict(!Who, V.Condition, true)) Say(Dex.Said[TEXT("failed")]); return; }
	if (V.Quality == 3) { if (M.Now == Dex.Most(M)) return Say(Dex.Said[TEXT("failed")]); Restore(Who, FMath::Max(1, Dex.Most(M) * V.Heal / 100)); return Both(TEXT("restored"), Who); }
	for (const auto& C : V.Changes) Change(V.OnSelf() ? Who : !Who, C.Stat, C.Stages, !V.OnSelf(), true);
}

void FBattle::Strike(int Who, const FMove& V)
{
	FMon& M = Mon(Who); const int Foe = !Who; FMon& T = Mon(Foe); const bool bStruggle = &V == &Dex.Moves[STRUGGLE]; const FString Type = Dex.Types[V.Type];
	const int Effect = bStruggle ? PLAIN : Dex.Against(V.Type, T); if (!Effect) return Both(TEXT("unaffected"), Foe);
	if (Type == TEXT("Water") && Has(Foe, TEXT("Water Absorb")) && !Broken(Foe))
	{
		if (T.Now == Dex.Most(T)) return Both(TEXT("unaffected"), Foe);
		Restore(Foe, FMath::Max(1, Dex.Most(T) / 4)); return Both(TEXT("restored"), Foe);
	}
	const int A = V.Category == 1 ? ATTACK : SPATTACK, D = A + 1; const int Many[] = { 2, 2, 3, 3, 4, 5 }; int Times = V.MaxHits < 2 ? 1 : V.MinHits == V.MaxHits ? V.MaxHits : Many[Below(6)], Hits = 0, All = 0;
	int Power = V.Power; const TCHAR* Pinch[][2] = { { TEXT("Overgrow"), TEXT("Grass") }, { TEXT("Blaze"), TEXT("Fire") }, { TEXT("Torrent"), TEXT("Water") } };
	int Strength = Dex.Stat(M, A); for (const auto& P : Pinch) if (Has(Who, P[0]) && Type == P[1] && M.Now * 3 <= Dex.Most(M)) Strength = (Strength * 6144 + 2047) / 4096;
	const int (&Own)[2] = Dex.Kinds[M.Index].Types; const bool bOwn = !bStruggle && (Own[0] == V.Type || Own[1] == V.Type);
	while (Hits < Times && T.Now > 0 && M.Now > 0)
	{
		const int In[] = { 16, 8, 4, 3, 2 }; const bool bCritical = Below(In[FMath::Clamp(V.CritStage, 0, 4)]) == 0;
		const int Up = bCritical ? FMath::Max(0, Stage[Who][A]) : Stage[Who][A], Guard = bCritical ? FMath::Min(0, Stage[Foe][D]) : Stage[Foe][D];
		const int By = FMath::Min(T.Now, FDex::Damage(M.Level, Power, FDex::Staged(Strength, Up), FDex::Staged(Dex.Stat(T, D), Guard), bCritical, Below(16), bOwn, Effect, A == ATTACK && M.Status == EStatus::Burned));
		Hits++; All += By; Shows.Add({ EShow::Hit, Foe, Effect }); Hurt(Foe, By); if (bCritical) Say(Dex.Said[TEXT("critical")]);
		if (V.Flags & 1 && M.Status == EStatus::Well && M.Now > 0) // it was touched
		{
			if (Has(Foe, TEXT("Static")) && Below(10) < 3) Afflict(Who, (int)EStatus::Paralyzed, true);
			else if (Has(Foe, TEXT("Poison Point")) && Below(10) < 3) Afflict(Who, (int)EStatus::Poisoned, true);
		}
		if (T.Now > 0) Eat(Foe);
	}
	if (Effect != PLAIN) Say(Dex.Said[Effect > PLAIN ? TEXT("strong") : TEXT("weak")]);
	if (V.MaxHits > 1) Say(Dex.Said[TEXT("hits")], { FString::FromInt(Hits) });
	if (V.Drain > 0 && M.Now < Dex.Most(M)) { Restore(Who, FMath::Max(1, All * V.Drain / 100)); Both(TEXT("drained"), Foe); }
	if (T.Now > 0 && (Broken(Foe) || !Has(Foe, TEXT("Shield Dust"))))
	{
		if (V.Quality == 4 && Below(100) < V.Chance) Afflict(Foe, V.Condition, true);
		if (V.Quality == 6) for (const auto& C : V.Changes) if (Below(100) < C.Chance) Change(Foe, C.Stat, C.Stages, true, false);
		if (Below(100) < V.Flinch) bFlinched[Foe] = true;
	}
	if (V.Quality == 7) for (const auto& C : V.Changes) if (!C.Chance || Below(100) < C.Chance) Change(Who, C.Stat, C.Stages, false, false);
	if (V.Drain < 0 || bStruggle) { Hurt(Who, FMath::Max(1, bStruggle ? Dex.Most(M) / 4 : All * -V.Drain / 100)); Both(TEXT("recoil"), Who); if (M.Now > 0) Eat(Who); }
}

bool FBattle::Afflict(int Who, int Condition, bool bSay)
{
	FMon& M = Mon(Who); const EStatus S = (EStatus)Condition; const auto Is = [&](const TCHAR* Type) { for (int T : Dex.Kinds[M.Index].Types) if (Dex.Types[T] == Type) return true; return false; };
	if (M.Status != EStatus::Well || M.Now <= 0 || S == EStatus::Well) return false;
	if (S == EStatus::Burned ? Is(TEXT("Fire")) : S == EStatus::Frozen ? Is(TEXT("Ice")) : S == EStatus::Poisoned && (Is(TEXT("Poison")) || Is(TEXT("Steel")))) return false;
	if (!Broken(Who) && ((S == EStatus::Paralyzed && Has(Who, TEXT("Limber"))) || (S == EStatus::Asleep && Has(Who, TEXT("Vital Spirit"))))) return false;
	if (S == EStatus::Asleep) M.Sleep = Luck.RandRange(2, 4);
	const TCHAR* Names[] = { TEXT(""), TEXT("paralyzed"), TEXT("asleep"), TEXT("frozen"), TEXT("burned"), TEXT("poisoned") }; Ill(Who, S); Both(Names[Condition], Who); return true;
}

void FBattle::Change(int Who, int Stat, int By, bool bByOther, bool bSay)
{
	if (Stat > EVASION) { for (int S = ATTACK; S <= SPEED; S++) Change(Who, S, By, bByOther, bSay); return; } // 8: all five, as AncientPower does
	int& V = Stage[Who][Stat]; const FString& Name = Dex.Name(Mon(Who)); if (Mon(Who).Now <= 0) return;
	if (By < 0 && bByOther && !Broken(Who) && ((Stat == ACCURACY && Has(Who, TEXT("Keen Eye"))) || (Stat == DEFENSE && Has(Who, TEXT("Big Pecks"))))) { if (bSay) Both(Stat == ACCURACY ? TEXT("kept6") : TEXT("kept2"), Who); return; }
	const int To = FMath::Clamp(V + By, -6, 6), Moved = FMath::Abs(To - V); if (!Moved) { if (bSay) Say(Dex.Stats[By > 0 ? TEXT("top") : TEXT("bottom")][Stat - 1][Who], { Name }); return; }
	V = To; Shows.Add({ EShow::Stat, Who, By > 0 }); Say(Dex.Stats[FString::Printf(TEXT("%s%d"), By > 0 ? TEXT("up") : TEXT("down"), FMath::Min(Moved, 3))][Stat - 1][Who], { Name });
}

void FBattle::Eat(int Who)
{
	FMon& M = Mon(Who); if (Dex.Items[M.Item] != TEXT("Oran Berry") || M.Now * 2 > Dex.Most(M)) return;
	Both(TEXT("berry"), Who, Dex.Items[M.Item]); M.Item = 0; Restore(Who, 10 + (Has(Who, TEXT("Cheek Pouch")) ? Dex.Most(M) / 3 : 0)); bLight[Who] = Has(Who, TEXT("Unburden"));
}

bool FBattle::Fallen()
{
	for (int Who : { 1, 0 }) if (Mon(Who).Now <= 0) { Shows.Add({ EShow::Faint, Who }); Both(TEXT("fainted"), Who); }
	if (Wild.Now <= 0) { Reward(); End = EEnd::Won; }
	if (Mon(0).Now > 0) return Wild.Now <= 0;
	if (!Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) { End = EEnd::Lost; Say(Dex.Said[TEXT("lost")], { TEXT("Nate") }); }
	else if (End == EEnd::No) bMustSwitch = true;
	return true;
}

void FBattle::After()
{
	const int First = Pace(0) < Pace(1);
	for (int Who : { First, 1 - First })
	{
		FMon& M = Mon(Who); bFlinched[Who] = false; if (M.Status != EStatus::Burned && M.Status != EStatus::Poisoned) continue;
		Both(M.Status == EStatus::Burned ? TEXT("burn") : TEXT("hurt"), Who); Hurt(Who, FMath::Max(1, Dex.Most(M) / 8)); if (M.Now > 0) Eat(Who);
	}
	bFlinched[0] = bFlinched[1] = false; Fallen();
}

void FBattle::Reward()
{
	TArray<int> Who; for (int i : Fought) if (Party[i].Now > 0) Who.Add(i);
	const int Pool = Dex.Kinds[Wild.Index].Exp * Wild.Level / 5; for (int i : Who) Gain(i, FDex::Award(FMath::Max(1, Pool / Who.Num()), Wild.Level, Party[i].Level));
}

void FBattle::Gain(int Member, int Exp)
{
	FMon& M = Party[Member]; const FKind& K = Dex.Kinds[M.Index]; const TArray<int>& Needs = Dex.Growth[K.Growth]; if (M.Level >= 100) return;
	int Sum = 0; for (int V : M.EV) Sum += V;
	for (int i = 0; i < 6; i++) { const int By = FMath::Min3(Dex.Kinds[Wild.Index].Evs[i], 255 - M.EV[i], 510 - Sum); M.EV[i] += By; Sum += By; }
	M.Now = FMath::Min(M.Now, Dex.Most(M)); M.Exp = FMath::Min(M.Exp + Exp, Needs[100]); Say(Dex.Said[TEXT("exp")], { K.Name, FString::FromInt(Exp) });
	while (M.Level < 100 && M.Exp >= Needs[M.Level + 1])
	{
		const int Before = Dex.Most(M); M.Level++; M.Now += Dex.Most(M) - Before; if (Member == Active) { Shows.Add({ EShow::Exp, 0, Needs[M.Level] }); Shows.Add({ EShow::Level, 0, M.Level, 0, {}, M }); }
		Say(Dex.Said[TEXT("grew")], { K.Name, FString::FromInt(M.Level) });
		for (const auto& L : K.Learns) if (L.Value == M.Level && !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == L.Key; }))
		{
			// shortcut: a fifth move is not learned, until there is a screen to choose which one to forget
			if (M.Moves.Num() == 4) Say({ FString::Printf(TEXT("(%s can't learn %s yet:\nit knows four moves.)"), *K.Name, *Dex.Moves[L.Key].Name) });
			else { M.Moves.Add({ L.Key, Dex.Moves[L.Key].PP }); Say(Dex.Both[TEXT("learned")][0], { K.Name, Dex.Moves[L.Key].Name }); }
		}
	}
	if (Member == Active) Shows.Add({ EShow::Exp, 0, M.Exp });
}

void FBattle::Throw(int Ball)
{
	Shows.Reset(); const FString& Name = Dex.Items[Ball]; Say({ FString::Printf(TEXT("Nate threw a %s!"), *Name) });
	const int Hold = Name == TEXT("Master Ball") ? 65536 : FDex::Hold(Dex.Most(Wild), Wild.Now, Dex.Kinds[Wild.Index].Catch, Name == TEXT("Ultra Ball") ? 8192 : Name == TEXT("Great Ball") ? 6144 : 4096, Wild.Status);
	int Good = 0; while (Good < 3 && Below(65536) < Hold) Good++;
	Shows.Add({ EShow::Ball, 1, Good, Good == 3 });
	if (Good == 3) { End = EEnd::Caught; return Say(Dex.Said[TEXT("caught")], { Dex.Name(Wild) }); }
	Say(Dex.Said[FString::Printf(TEXT("shake%d"), Good)]); Use(1, Picks()); if (!Fallen()) After();
}

void FBattle::Switch(int To)
{
	Shows.Reset(); const bool bFell = bMustSwitch; bMustSwitch = false;
	if (!bFell) { Say(Dex.Said[TEXT("back")], { Dex.Name(Mon(0)) }); Shows.Add({ EShow::Leave, 0 }); if (Has(0, TEXT("Natural Cure"))) Mon(0).Status = EStatus::Well; }
	Enter(To); if (!bFell) { Use(1, Picks()); if (!Fallen()) After(); }
}

void FBattle::Run()
{
	Shows.Reset(); const int A = Dex.Stat(Mon(0), SPEED), B = FMath::Max(1, Dex.Stat(Wild, SPEED)); Tries++;
	if (Has(0, TEXT("Run Away")) || A >= B || Below(256) < A * 128 / B + 30 * Tries) { End = EEnd::Away; return Say(Dex.Said[TEXT("away")]); }
	Say(Dex.Said[TEXT("stuck")]); Use(1, Picks()); if (!Fallen()) After();
}

// ---- checks ----

bool FDex::Check() const
{
	int Bad = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { if (Got != Want) { Bad++; UE_LOG(LogBattle, Error, TEXT("check %s: %d, not %d"), What, Got, Want); } };
	FMon M; M.Level = 50; M.Index = Kinds.IndexOfByPredicate([](const FKind& K) { for (int S : K.Stats) if (S != 100) return false; return true; }); // Mew: 100 in everything
	for (int i = 0; i < 6; i++) { M.IV[i] = 31; M.EV[i] = 252; }
	M.Nature = 1; Is(TEXT("HP"), Stat(M, HP), 207); Is(TEXT("raised"), Stat(M, ATTACK), 167); Is(TEXT("lowered"), Stat(M, DEFENSE), 136); Is(TEXT("plain"), Stat(M, SPEED), 152);
	Is(TEXT("stage"), Staged(101, -2), 50); Is(TEXT("accuracy"), Staged(95, -2, 3), 57); Is(TEXT("damage"), Damage(50, 80, 120, 100, false, 15, true, 16, false), 55); Is(TEXT("critical burned"), Damage(50, 80, 120, 100, true, 15, true, 32, true), 111);
	Is(TEXT("least"), Damage(1, 1, 1, 999, false, 15, false, 4, true), 1); Is(TEXT("none"), Damage(50, 80, 120, 100, false, 0, true, 0, false), 0); Is(TEXT("exp"), Award(130, 13, 2), 324); Is(TEXT("hold"), Hold(32, 31, 45, 4096, EStatus::Well), 32768); Is(TEXT("sure hold"), Hold(20, 1, 255, 8192, EStatus::Asleep), 65536);
	const auto Type = [&](const TCHAR* N) { return Types.IndexOfByKey(N); }; Is(TEXT("Dragon on Fairy"), Chart[Type(TEXT("Dragon"))][Type(TEXT("Fairy"))], 0); Is(TEXT("Water on Fire"), Chart[Type(TEXT("Water"))][Type(TEXT("Fire"))], 8);

	{
		FMon P = M; P.Moves = { { 33, 3 }, { 45, 20 } }; P.Now = 207; const auto Uses = [&](const TCHAR* What, int Item, bool bWorks, int Now) { Is(What, Use(Item, P).Len() > 0, bWorks); Is(What, P.Now, Now); };
		Uses(TEXT("Potion when well"), 17, false, 207); P.Now = 157; Uses(TEXT("Potion"), 17, true, 177); Uses(TEXT("Max Potion"), 24, true, 207); P.Status = EStatus::Burned; Uses(TEXT("Antidote on a burn"), 18, false, 207); Uses(TEXT("Burn Heal"), 19, true, 207); Is(TEXT("burn"), (int)P.Status, 0);
		P.Now = 0; Uses(TEXT("Potion when fainted"), 17, false, 0); Uses(TEXT("Revive"), 28, true, 103); Uses(TEXT("Revive when well"), 28, false, 103); Uses(TEXT("Poke Ball"), 4, false, 103); Uses(TEXT("Ether"), 38, true, 103); Is(TEXT("Ether"), P.Moves[0].PP, 13); Is(TEXT("Ether on one"), P.Moves[1].PP, 20);
	}
	{
		int Raised = 0; for (int Seed = 0; Seed < 40; Seed++) // AncientPower raises all five or none
		{
			FMon A = M, B = M; Heal(A); Heal(B); A.Ability = B.Ability = A.Item = B.Item = 0; A.Moves = { { 246, 5 } }; B.Moves = { { 33, 35 } }; TArray<FMon> P = { A }; FBattle T(*this, P, B, Seed); T.Fight(0);
			for (const FShow& S : T.Shows) Raised += S.What == EShow::Stat && S.Who == 0 && S.A == 1;
		}
		Is(TEXT("AncientPower"), Raised > 0 && Raised < 100 && Raised % 5 == 0, 1);
	}
	FRandomStream Luck(1); int Ends[5] = {}, Turns = 0, Skipped = 0; TSet<int> Met;
	for (int Round = 0; Round < 5000 && !Bad; Round++)
	{
		TArray<FMon> Party; for (int i = Luck.RandRange(1, 3); i > 0; i--) Party.Add(Round % 4 ? Make(Starters[Luck.RandHelper(3)], 5, Luck) : Meet(Luck));
		FBattle B(*this, Party, Meet(Luck), Round); Met.Add(B.Wild.Index); int Turn = 0; const bool bOnlyFights = Round % 3 == 0;
		while (B.End == FBattle::EEnd::No && ++Turn < 600)
		{
			const int What = bOnlyFights ? 99 : Luck.RandHelper(100); const int Other = Party.IndexOfByPredicate([&](const FMon& P) { return P.Now > 0 && &P != &B.Mon(0); });
			if (B.bMustSwitch) B.Switch(Other);
			else if (What < 5) B.Throw(4); else if (What < 8) B.Run(); else if (What < 15 && Other >= 0) B.Switch(Other);
			else { TArray<int> Can; for (int i = 0; i < B.Mon(0).Moves.Num(); i++) if (B.Mon(0).Moves[i].PP > 0) Can.Add(i); B.Fight(Can.Num() ? Can[Luck.RandHelper(Can.Num())] : -1); }
			if (!B.Shows.Num()) Is(TEXT("a turn shows something"), 0, 1);
			for (const FShow& S : B.Shows) for (const FString& P : S.Pages) { Skipped += P.Contains(TEXT("not made yet")); if (P.Contains(TEXT("{w")) || P.IsEmpty()) { Bad++; UE_LOG(LogBattle, Error, TEXT("check: unfilled message %s"), *P); } }
			for (const FMon* P : { &B.Mon(0), &B.Wild }) { if (P->Now < 0 || P->Now > Most(*P)) Is(TEXT("HP within bounds"), P->Now, Most(*P)); for (const FSlot& S : P->Moves) if (S.PP < 0) Is(TEXT("PP"), S.PP, 0); }
		}
		Ends[(int)B.End]++; Turns += Turn;
	}
	Is(TEXT("battles without an end"), Ends[0], 0); Is(TEXT("kinds met"), Met.Num(), 12); Is(TEXT("moves not made"), Skipped, 0);
	UE_LOG(LogBattle, Display, TEXT("checks: %d wrong; battles won %d, lost %d, got away %d, caught %d, %d turns"), Bad, Ends[1], Ends[2], Ends[3], Ends[4], Turns);
	return !Bad;
}
