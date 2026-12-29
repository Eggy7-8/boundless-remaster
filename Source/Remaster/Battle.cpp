#include "Battle.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattle, Log, All);
using FList = TArray<TSharedPtr<FJsonValue>>;

namespace
{
constexpr int STRUGGLE = 165, PLAIN = 16, CONFUSION = 6, BINDING = 8, SOUND = 256;
constexpr int PERSIM = 156, LUM = 157, SMOKE_BALL = 228, FOCUS_SASH = 275, GRIP_CLAW = 286, SHED_SHELL = 295, BIG_ROOT = 296, BINDING_BAND = 544;
enum { CrashOnMiss = 45, FocusEnergy = 47, LeechSeed = 84, Splash = 85, Flail = 99, Spite = 100, HealBell = 102, Foresight = 113, RapidSpin = 129,
	HelpingHand = 176, Yawn = 187, WeightPower = 196, MudSport = 201, WaterSport = 210, Copycat = 242, ElectroBall = 293 };
int WeightPowerAt(int Weight) { return Weight < 100 ? 20 : Weight < 250 ? 40 : Weight < 500 ? 60 : Weight < 1000 ? 80 : Weight < 2000 ? 100 : 120; }
int FlailPowerAt(int Now, int Most) { const int X = 48 * Now / Most; return X < 2 ? 200 : X < 5 ? 150 : X < 10 ? 100 : X < 17 ? 80 : X < 33 ? 40 : 20; }
int SportBit(int Effect) { return Effect == MudSport ? 1 : Effect == WaterSport ? 2 : 0; }
int BallPowerAt(int Faster, int Slower) { const int X = Faster / FMath::Max(1, Slower); return X >= 4 ? 150 : X == 3 ? 120 : X == 2 ? 80 : X == 1 ? 60 : 40; }
void Ints(const FList& From, int* To, int N) { for (int i = 0; i < N; i++) To[i] = From[i]->AsNumber(); }
TArray<int> Row(const FList& From) { TArray<int> R; for (const auto& V : From) R.Add(V->AsNumber()); return R; }
TArray<FString> Words(const FList& From) { TArray<FString> R; for (const auto& V : From) R.Add(V->AsString()); return R; }
TArray<FSaid> Pair(const FList& From) { TArray<FSaid> R; for (const auto& V : From) R.Add(Words(V->AsArray())); return R; }
}

bool FDex::Load(const FString& Path)
{
	FString Text; TSharedPtr<FJsonObject> D; if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) return false;
	if (!D->GetObjectField(TEXT("both"))->HasField(TEXT("bind0")) || !D->GetObjectField(TEXT("said"))->HasField(TEXT("evolved"))) { UE_LOG(LogBattle, Error, TEXT("Regenerate battle.json with convert/battle.py")); return false; }
	for (const auto& V : D->GetArrayField(TEXT("pokemon")))
	{
		FKind& K = Kinds.AddDefaulted_GetRef(); if (V->IsNull()) continue;
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); }; K.Name = O->GetStringField(TEXT("name"));
		Ints(O->GetArrayField(TEXT("stats")), K.Stats, 6); Ints(O->GetArrayField(TEXT("evs")), K.Evs, 6); Ints(O->GetArrayField(TEXT("types")), K.Types, 2); Ints(O->GetArrayField(TEXT("abilities")), K.Abilities, 3); Ints(O->GetArrayField(TEXT("held")), K.Held, 3);
		K.Catch = N(TEXT("catch")); K.Exp = N(TEXT("exp")); K.Growth = N(TEXT("growth")); K.Gender = N(TEXT("gender")); K.Weight = N(TEXT("weight")); K.Friend = N(TEXT("friend"));
		for (const auto& E : O->GetArrayField(TEXT("evolves"))) { int By[3]; Ints(E->AsArray(), By, 3); K.Evolves.Add({ By[0], By[1], By[2] }); }
		for (const auto& L : O->GetArrayField(TEXT("learns"))) K.Learns.Add({ (int)L->AsArray()[0]->AsNumber(), (int)L->AsArray()[1]->AsNumber() });
	}
	for (const auto& V : D->GetArrayField(TEXT("moves")))
	{
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); };
		FMove& M = Moves.Add_GetRef({ O->GetStringField(TEXT("name")), N(TEXT("type")), N(TEXT("quality")), N(TEXT("category")), N(TEXT("power")), N(TEXT("accuracy")), N(TEXT("pp")), N(TEXT("priority")), N(TEXT("condition")), N(TEXT("chance")),
			N(TEXT("crit_stage")), N(TEXT("flinch")), N(TEXT("drain")), N(TEXT("heal")), N(TEXT("target")), N(TEXT("min_hits")), N(TEXT("max_hits")), N(TEXT("flags")), N(TEXT("effect")), N(TEXT("min_turns")), N(TEXT("max_turns")) });
		for (const auto& S : O->GetArrayField(TEXT("stats"))) { int C[3]; Ints(S->AsArray(), C, 3); M.Changes.Add({ C[0], C[1], C[2] }); }
	}
	for (const auto& V : D->GetArrayField(TEXT("trainers")))
	{
		FTrainer& T = Trainers.AddDefaulted_GetRef(); if (V->IsNull()) continue;
		const auto& O = V->AsObject(); T.Name = O->GetStringField(TEXT("name")); T.Kind = O->GetStringField(TEXT("kind")); T.Look = O->GetIntegerField(TEXT("look")); T.AI = O->GetIntegerField(TEXT("ai")); T.Money = O->GetIntegerField(TEXT("money")); T.Act = O->GetIntegerField(TEXT("act")); T.Gift = O->GetIntegerField(TEXT("gift"));
		for (const auto& M : O->GetArrayField(TEXT("team"))) T.Team.Add(Row(M->AsArray()));
	}
	for (const auto& P : D->GetObjectField(TEXT("speech"))->Values) for (const auto& Q : P.Value->AsObject()->Values) Speech.FindOrAdd(FCString::Atoi(*FString(P.Key))).Add(FCString::Atoi(*FString(Q.Key)), Words(Q.Value->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("growth"))) Growth.Add(Row(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("chart"))) Chart.Add(Row(V->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("wild"))->Values)
	{
		FGrass& W = Wild.Add(FCString::Atoi(*FString(P.Key))); W.Rate = P.Value->AsObject()->GetIntegerField(TEXT("rate"));
		for (const auto& V : P.Value->AsObject()->GetArrayField(TEXT("slots"))) { int G[3]; Ints(V->AsArray(), G, 3); W.Slots.Add({ G[0], G[1], G[2] }); }
	}
	Types = Words(D->GetArrayField(TEXT("types"))); Abilities = Words(D->GetArrayField(TEXT("abilities"))); Items = Words(D->GetArrayField(TEXT("items"))); Starters = Row(D->GetArrayField(TEXT("starters")));
	for (const auto& V : D->GetArrayField(TEXT("goods"))) { const auto& G = V->AsArray(); const auto N = [&](int i) { return (int)G[i]->AsNumber(); }; Goods.Add({ N(0), N(1), N(2), N(3), N(4), N(5), N(6) }); }
	const auto Texts = [&](const TCHAR* Field, TArray<FString>& Out) { for (const auto& V : D->GetArrayField(Field)) Out.Add(V->AsString()); };
	Texts(TEXT("itemsaid"), ItemSaid); Texts(TEXT("movesaid"), MoveSaid); Texts(TEXT("abilitysaid"), AbilitySaid); Texts(TEXT("natures"), Natures);
	for (const auto& P : D->GetObjectField(TEXT("places"))->Values) Places.Add(FCString::Atoi(*FString(P.Key)), P.Value->AsString());
	for (const auto& P : D->GetObjectField(TEXT("said"))->Values) Said.Add(FString(P.Key), Words(P.Value->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("both"))->Values) Both.Add(FString(P.Key), Pair(P.Value->AsArray()));
	for (const auto& P : D->GetObjectField(TEXT("stats"))->Values) for (const auto& V : P.Value->AsArray()) Stats.FindOrAdd(FString(P.Key)).Add(Pair(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("used"))) Used.Add(Pair(V->AsArray()));
	const auto Read = [](const TSharedPtr<FJsonObject>& O, FPicture& Q)
	{
		 int B[4]; Ints(O->GetArrayField(TEXT("box")), B, 4); Q.Box = FIntRect(B[0], B[1], B[2], B[3]);
		Ints(O->GetArrayField(TEXT("size")), B, 2); Q.Size = { B[0], B[1] }; Q.Frames = O->GetIntegerField(TEXT("frames")); const TArray<int> S = Row(O->GetArrayField(TEXT("steps"))); Q.Long = 0;
		for (int i = 0; i + 1 < S.Num(); i += 2) { Q.Steps.Add({ S[i], S[i + 1] }); Q.Long += S[i + 1]; }
	};
	for (const auto& P : D->GetObjectField(TEXT("pictures"))->Values) for (const auto& V : P.Value->AsArray()) Read(V->AsObject(), Pictures.FindOrAdd(FCString::Atoi(*FString(P.Key))).AddDefaulted_GetRef());
	for (const auto& P : D->GetObjectField(TEXT("faces"))->Values) Read(P.Value->AsObject(), Faces.FindOrAdd(FCString::Atoi(*FString(P.Key))).AddDefaulted_GetRef());
	return true;
}

// ---- one Pokemon ----

int FDex::Stat(const FMon& M, int S) const
{
	const int X = (2 * Kinds[M.Index].Stats[S] + M.IV[S] + M.EV[S] / 4) * M.Level / 100; if (S == HP) return X + M.Level + 10;
	const int Order[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }; const bool bUp = Order[M.Nature / 5] == S, bDown = Order[M.Nature % 5] == S;
	return (X + 5) * (bUp == bDown ? 100 : bUp ? 110 : 90) / 100;
}

static FSaid WithNames(FSaid Pages, const TArray<FString>& Names)
{
	for (FString& Page : Pages) for (int i = 0; i < Names.Num(); i++) Page.ReplaceInline(*FString::Printf(TEXT("{w%d}"), i), *Names[i]);
	return Pages;
}

void FDex::Heal(FMon& M) const { M.Now = Most(M); M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; for (FSlot& S : M.Moves) S.PP = Moves[S.Move].PP; }

FSaid FDex::Use(int Item, FMon& M, TArray<int>* Lessons) const
{
	if (!Goods.IsValidIndex(Item) || Item == 887) return {};
	if (Item == 50)
	{
		if (!Lessons || M.Level >= 100) return {};
		M.Exp = Growth[Kinds[M.Index].Growth][M.Level + 1]; return Grow(M, *Lessons);
	}
	const FGood& G = Goods[Item]; if ((G.Pocket != 1 && G.Pocket != 3) || (G.bRevive && !G.Heal) || (M.Now <= 0) != (G.bRevive != 0)) return {};
	const int Full = Most(M), Was = M.Now, By = G.Heal == 255 ? Full : G.Heal == 254 ? Full / 2 : G.Heal == 253 ? Full / 4 : G.Heal; const int Bits[] = { 0, 0x10, 1, 8, 4, 2 }; // of the statuses, as the items number them
	const bool bCured = G.bRevive || (G.Cure & Bits[(int)M.Status]); if (By) M.Now = FMath::Min(Full, Was + FMath::Max(1, By)); if (bCured) { M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; }
	if (G.bRevive) return { Name(M) + TEXT(" recovered\nfrom fainting!") };
	if (M.Now > Was) return { FString::Printf(TEXT("%s's HP was restored\nby %d point(s)."), *Name(M), M.Now - Was) };
	if (bCured) return { Name(M) + TEXT(" is healthy again!") };
	TArray<FSlot*> Low; for (FSlot& S : M.Moves) if (G.PP && S.PP < Moves[S.Move].PP) Low.Add(&S);
	if (!Low.Num()) return {};
	if (!G.bAll) { FSlot* Least = Low[0]; for (FSlot* S : Low) if (S->PP < Least->PP) Least = S; Low = { Least }; } // shortcut: the emptiest move, where the game asks which; when Ethers are common enough to matter
	for (FSlot* S : Low) S->PP = FMath::Min(Moves[S->Move].PP, S->PP + G.PP);
	return { Name(M) + TEXT("'s PP was restored.") };
}

int FDex::XStat(int Item)
{
	const int Stats[] = { ATTACK, DEFENSE, SPEED, ACCURACY, SPATTACK, SPDEFENSE };
	return Item >= 57 && Item <= 62 ? Stats[Item - 57] : INDEX_NONE;
}

bool FDex::BattleItem(int Item) const
{
	if (Item <= 0 || !Goods.IsValidIndex(Item) || Item == 50 || Item == 887) return false;
	const FGood& G = Goods[Item];
	return XStat(Item) != INDEX_NONE || Item == PERSIM || Item == LUM || ((G.Pocket == 1 || G.Pocket == 3) && (G.Heal || G.PP || (G.Cure & 63)));
}

FMon FDex::Make(int Index, int Level, FRandomStream& Luck) const
{
	const FKind& K = Kinds[Index]; FMon M; M.Index = Index; M.Level = Level; M.Exp = Growth[K.Growth][Level]; M.Nature = Luck.RandHelper(25); M.Ability = K.Abilities[Luck.RandHelper(2)];
	for (int& V : M.IV) V = Luck.RandHelper(32);
	M.Gender = K.Gender == 255 ? 2 : K.Gender == 254 ? 1 : K.Gender == 0 ? 0 : Luck.RandHelper(256) < K.Gender;
	for (const auto& L : K.Learns) if (L.Value <= Level && !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == L.Key; })) { if (M.Moves.Num() == 4) M.Moves.RemoveAt(0); M.Moves.Add({ L.Key, 0 }); }
	Heal(M); return M;
}

FMon FDex::Meet(FRandomStream& Luck, int Zone) const
{
	const TArray<FMeet>& Grass = Wild[Wild.Contains(Zone) ? Zone : 437].Slots;
	const int Odds[] = { 20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1 }; int Roll = Luck.RandHelper(100), i = 0; while (Roll >= Odds[i]) Roll -= Odds[i++];
	FMon M = Make(Grass[i].Index, Luck.RandRange(Grass[i].Low, Grass[i].High), Luck);
	const int (&H)[3] = Kinds[M.Index].Held; Roll = Luck.RandHelper(100); M.Item = H[0] && H[0] == H[1] ? H[0] : Roll < 50 ? H[0] : Roll < 55 ? H[1] : 0; return M;
}

TArray<FMon> FDex::Team(int Trainer) const
{
	TArray<FMon> R; FRandomStream Luck(Trainer); // the same ones every time
	for (const TArray<int>& T : Trainers[Trainer].Team)
	{
		FMon& M = R.Add_GetRef(Make(T[0], T[1], Luck)); const FKind& K = Kinds[T[0]]; for (int& V : M.IV) V = T[2];
		if (T[3] && M.Gender < 2) M.Gender = T[3] - 1;
		M.Ability = K.Abilities[FMath::Clamp(T[4] - 1, 0, 2)]; M.Item = T[5]; if (T.Num() > 6) { M.Moves.Reset(); for (int i = 6; i < T.Num(); i++) M.Moves.Add({ T[i], 0 }); }
		Heal(M);
	}
	return R;
}

bool FDex::Shown(int Trainer) const { return Trainers.IsValidIndex(Trainer) && Trainers[Trainer].Team.Num() && !Trainers[Trainer].Team.ContainsByPredicate([&](const TArray<int>& T) { return !Pictures.Contains(T[0]); }); }

int FDex::Against(int Type, const FMon& M, bool bSeen) const
{
	const int (&T)[2] = Kinds[M.Index].Types; const auto By = [&](int Def) { return bSeen && Def == 7 && (Type == 0 || Type == 1) ? 4 : Chart[Type][Def]; }; // Ghost against Normal or Fighting
	return By(T[0]) * (T[0] == T[1] ? 4 : By(T[1]));
}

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

FBattle::FBattle(const FDex& D, TArray<FMon>& P, int WithTrainer, int Seed) : Trainer(WithTrainer), Others(D.Team(WithTrainer)), Dex(D), Party(P), Luck(Seed)
{
	Active = FMath::Max(0, Party.IndexOfByPredicate([](const FMon& M) { return M.Now > 0; }));
	const FTrainer& T = Dex.Trainers[Trainer]; Say(Dex.Said[TEXT("challenged")], { T.Kind, T.Name }); Next(); Enter(Active);
}

void FBattle::Next() // the trainer's next one comes
{
	const FTrainer& T = Dex.Trainers[Trainer]; Wild = Others[0]; Others.RemoveAt(0); Clear(1); Turns = 0; Fought = { Active };
	Say(Dex.Said[TEXT("sent")], { T.Kind, T.Name, Dex.Name(Wild) }); Shows.Add({ EShow::Come, 1, 0, 0, {}, Wild });
}

void FBattle::Say(const FSaid& What, const TArray<FString>& Names)
{
	Shows.Add({ EShow::Say, 0, 0, 0, WithNames(What, Names) });
}

void FBattle::Enter(int To)
{
	Clear(0); Active = To; Fought.Add(To); Say(Dex.Said[TEXT("go")], { Dex.Name(Mon(0)) }); Shows.Add({ EShow::Come, 0, To, 0, {}, Mon(0) });
}

void FBattle::Clear(int Who)
{
	Vol[Who] = {}; Unbind(!Who, false); FMemory::Memzero(Stage[Who]); bFlinched[Who] = bLight[Who] = false;
}

void FBattle::Hurt(int Who, int By) { FMon& M = Mon(Who); if (bDemo && Who) By = FMath::Min(By, M.Now - 1); M.Now = FMath::Max(0, M.Now - By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Restore(int Who, int By) { FMon& M = Mon(Who); M.Now = FMath::Min(Dex.Most(M), M.Now + By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Ill(int Who, EStatus S) { FMon& M = Mon(Who); M.Status = S; if (S != EStatus::Asleep) M.Sleep = M.SleepFirst = 0; Shows.Add({ EShow::Status, Who, (int)S }); }

int FBattle::Pace(int Who)
{
	int V = FDex::Staged(Dex.Stat(Mon(Who), SPEED), Stage[Who][SPEED]); if (bLight[Who]) V *= 2;
	return Mon(Who).Status == EStatus::Paralyzed ? V / 4 : V;
}

int FBattle::Power(int Who, const FMove& V)
{
	switch (V.Effect)
	{
	case WeightPower: return WeightPowerAt(Dex.Kinds[Mon(!Who).Index].Weight);
	case Flail: return FlailPowerAt(Mon(Who).Now, Dex.Most(Mon(Who)));
	case ElectroBall: return BallPowerAt(Pace(Who), Pace(!Who));
	default: return V.Power;
	}
}

int FBattle::Critical(int Who, const FMove& V)
{
	const int In[] = { 16, 8, 4, 3, 2 }; return In[FMath::Clamp(V.CritStage + (Vol[Who].bFocused ? 2 : 0), 0, 4)];
}

int FBattle::Picks()
{
	TArray<int> Can; for (int i = 0; i < Wild.Moves.Num(); i++) if (Wild.Moves[i].PP > 0) Can.Add(i);
	if (Trainer && Can.Num())
	{
		TArray<int> Worths; for (int i : Can) Worths.Add(Worth(Wild.Moves[i].Move)); const int Best = FMath::Max(Worths);
		for (int i = Can.Num() - 1; i >= 0; i--) if (Worths[i] < Best) Can.RemoveAt(i);
	}
	return Can.Num() ? Can[Below(Can.Num())] : -1;
}

// The ROM's trainers add up points for each move: notes/chatgpt/trainer-ai.md. shortcut: their bits 0, 1 and 4, not the expert's (2) nor the rare ones; when Gym Leaders come. They don't switch or use items either
int FBattle::Worth(int Move)
{
	const FMove& V = Dex.Moves[Move]; const FMon& T = Mon(0); const int AI = Dex.Trainers[Trainer].AI; int R = Made(V) ? 100 : 80;
	if (V.Effect == Copycat)
	{
		if (!Copyable(LastMove)) return 90; // the other one may still go first
		Move = LastMove; // the copied move uses Copycat's place in the turn
	}
	const FMove& Used = Dex.Moves[Move];
	if (Used.Category > 0)
	{
		const auto Guess = [&](const FMove& M) { return M.Category > 0 && Made(M) ? Blow(1, M, Power(1, M), Dex.Stat(Wild, M.Category == 1 ? ATTACK : SPATTACK), false, 8, Dex.Kinds[Wild.Index].Types[0] == M.Type || Dex.Kinds[Wild.Index].Types[1] == M.Type, Dex.Against(M.Type, T, Vol[0].bSeen)) : 0; };
		const int Mine = Guess(Used); int Best = 0; for (const FSlot& S : Wild.Moves) if (S.PP > 0) Best = FMath::Max(Best, Guess(Dex.Moves[S.Move]));
		if (AI & 1 && !Dex.Against(Used.Type, T, Vol[0].bSeen)) R -= 10;
		if (AI & 2) R += Mine >= T.Now ? (V.Priority > 0 ? 6 : 4) : Mine < Best ? -1 : 0;
		if (AI & 16 && !Turns) R++;
		return R;
	}
	if (AI & 1)
	{
		if ((Used.Condition == CONFUSION && !CanConfuse(0)) || (Used.Quality == 1 && Used.Condition <= 5 && T.Status != EStatus::Well)) R -= 10;
		if (Used.Quality == 3 && Wild.Now == Dex.Most(Wild)) R -= 10;
		if (Used.Quality == 2 && Used.Changes.Num() && !Used.Changes.ContainsByPredicate([&](const FMove::FChange& C) { return C.Stat > EVASION || Stage[Used.OnSelf()][C.Stat] * FMath::Sign(C.Stages) < 6; })) R -= 10;
		switch (Used.Effect)
		{
		case FocusEnergy: if (Vol[1].bFocused || !Wild.Moves.ContainsByPredicate([&](const FSlot& S) { return S.PP > 0 && Dex.Moves[S.Move].Category > 0 && Made(Dex.Moves[S.Move]); })) R -= 10; break;
		case LeechSeed: if (Vol[0].bSeeded || KindsType(0, 11)) R -= 10; break;
		case Yawn: if (!CanYawn(0)) R -= 10; break;
		case Foresight: if (Vol[0].bSeen || (!KindsType(0, 7) && Stage[0][EVASION] <= 0)) R -= 10; break;
		case Spite: if (!Spited(0)) R -= 10; break;
		case HealBell: if (Wild.Status == EStatus::Well && !Others.ContainsByPredicate([](const FMon& M) { return M.Status != EStatus::Well; })) R -= 10; break;
		case MudSport: case WaterSport: if ((Vol[0].Sports | Vol[1].Sports) & SportBit(Used.Effect)) R -= 10; break;
		}
	}
	if (Used.Effect == Splash || Used.Effect == HelpingHand) R -= 15;
	if (AI & 16) for (int Part : { 2, 4 }) if (T.Now * Part <= Dex.Most(T) && Below(2)) R++;
	return R;
}

bool FBattle::Made(const FMove& V)
{
	const bool bPlain = V.Quality == 0 || V.Quality == 4 || (V.Quality >= 6 && V.Quality <= 8);
	if (V.Flags & 6) return false;
	if (V.Category > 0)
		return bPlain && (V.Power >= 2 || V.Effect == WeightPower || V.Effect == Flail || V.Effect == ElectroBall)
			&& (V.Condition <= 5 || (V.Quality == 4 && (V.Condition == CONFUSION || V.Condition == BINDING) && V.Chance > 0));
	switch (V.Effect)
	{
	case FocusEnergy: case Splash: case Copycat: case HelpingHand: case LeechSeed: case Yawn: case Foresight: case Spite: case HealBell: case MudSport: case WaterSport: return true;
	}
	if (V.Condition == CONFUSION) return V.Quality == 1 || V.Quality == 5;
	return V.Condition <= 5 && V.Quality >= 1 && V.Quality <= 3;
}

int FBattle::Blow(int Who, const FMove& V, int Power, int Strength, bool bCritical, int Roll, bool bOwn, int Effect)
{
	const int A = V.Category == 1 ? ATTACK : SPATTACK, D = A + 1, Up = Stage[Who][A], Guard = Stage[!Who][D];
	const int Sport = V.Type == 9 ? WaterSport : V.Type == 12 ? MudSport : 0;
	if ((Vol[0].Sports | Vol[1].Sports) & SportBit(Sport)) Power = FMath::Max(1, (Power * 1352 + 2047) / 4096);
	return FDex::Damage(Mon(Who).Level, Power, FDex::Staged(Strength, bCritical ? FMath::Max(0, Up) : Up), FDex::Staged(Dex.Stat(Mon(!Who), D), bCritical ? FMath::Min(0, Guard) : Guard), bCritical, Roll, bOwn, Effect, A == ATTACK && Mon(Who).Status == EStatus::Burned);
}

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
	if (Vol[Who].Confused)
	{
		if (!--Vol[Who].Confused) Both(TEXT("snapped"), Who);
		else
		{
			Both(TEXT("confusion"), Who);
			if (!Below(2))
			{
				Say(Dex.Said[TEXT("selfhit")]); Shows.Add({ EShow::Hit, Who, PLAIN });
				int By = FDex::Damage(M.Level, 40, FDex::Staged(Dex.Stat(M, ATTACK), Stage[Who][ATTACK]), FDex::Staged(Dex.Stat(M, DEFENSE), Stage[Who][DEFENSE]), false, Below(16), false, PLAIN, false);
				const bool bSturdy = By >= M.Now && M.Now == Dex.Most(M) && Has(Who, TEXT("Sturdy"));
				const bool bSash = !bSturdy && By >= M.Now && M.Now == Dex.Most(M) && Holds(Who, FOCUS_SASH);
				Hurt(Who, bSturdy || bSash ? M.Now - 1 : By);
				if (bSturdy) Both(TEXT("endured"), Who);
				if (bSash) { Both(TEXT("hung_on"), Who, Dex.Items[M.Item]); M.Item = 0; bLight[Who] = Has(Who, TEXT("Unburden")); }
				if (M.Now > 0) Eat(Who); return;
			}
		}
	}
	if (M.Status == EStatus::Paralyzed && Below(4) == 0) return Both(TEXT("numb"), Who);
	const int Number = Slot < 0 ? STRUGGLE : M.Moves[Slot].Move;
	if (Slot >= 0) { if (M.Moves[Slot].PP == 0) return Say(Dex.Said[TEXT("empty")]); M.Moves[Slot].PP--; }
	Vol[Who].Last = Number; Execute(Who, Number);
}

bool FBattle::Copyable(int Number) const
{
	if (!Number || !Made(Dex.Moves[Number])) return false; // only effects this battle can execute
	// The Generation V exclusions are move IDs; in this generation Roar and Whirlwind can be copied.
	for (int No : { 68, 102, 118, 119, 144, 165, 166, 168, 182, 194, 197, 203, 214, 243, 264, 266, 270, 271, 274, 289, 343, 364, 382, 383, 415, 448, 476, 509, 516, 525 }) if (Number == No) return false;
	return true;
}

void FBattle::Execute(int Who, int Number)
{
	const int Foe = !Who, Previous = LastMove; LastMove = Number;
	FMon& M = Mon(Who); const FMove& V = Dex.Moves[Number];
	Say(Dex.Used[Number][Side(Who)], { Dex.Name(M) });
	if (!Made(V)) return Say({ TEXT("(This move is not made yet.)") });
	Shows.Add({ EShow::Act, Who, V.Type, V.Category }); Shows.Last().Move = Number;
	if (!V.OnSelf() && V.Accuracy <= 100)
	{
		const int Guard = Stage[Foe][EVASION], By = FMath::Clamp(Stage[Who][ACCURACY] - (Vol[Foe].bSeen ? FMath::Min(0, Guard) : Guard), -6, 6);
		if (Below(100) >= FMath::Min(100, FDex::Staged(V.Accuracy, By, 3))) { Both(TEXT("avoided"), Foe); if (V.Effect == CrashOnMiss) Crash(Who); return; }
	}
	if (!V.OnSelf() && (V.Flags & SOUND) && Has(Foe, TEXT("Soundproof")) && !Broken(Foe)) return Both(TEXT("unaffected"), Foe);
	if (V.Category > 0) return Strike(Who, V, Number);
	const auto Fail = [&] { Say(Dex.Said[TEXT("failed")]); };
	switch (V.Effect)
	{
	case Splash: return Say(Dex.Said[TEXT("nothing")]);
	case HelpingHand: return Fail(); // singles have no adjacent ally
	case Copycat: if (!Copyable(Previous)) return Fail(); return Execute(Who, Previous);
	case FocusEnergy: if (Vol[Who].bFocused) return Fail(); Vol[Who].bFocused = true; return Both(TEXT("focus"), Who);
	case LeechSeed:
		if (KindsType(Foe, 11)) return Both(TEXT("unaffected"), Foe);
		if (Vol[Foe].bSeeded) return Fail();
		Vol[Foe].bSeeded = true; return Both(TEXT("seeded"), Foe);
	case Foresight:
		if (Vol[Foe].bSeen) return Fail();
		Vol[Foe].bSeen = true; return Both(TEXT("identified"), Foe);
	case Yawn:
		if (!CanYawn(Foe)) return Fail();
		Vol[Foe].Drowsy = V.MaxTurns; return Both(TEXT("drowsy"), Foe);
	case Spite:
		if (FSlot* S = Spited(Foe))
		{
			const int By = FMath::Min(4, S->PP); S->PP -= By;
			return Say(Dex.Both[TEXT("spite")][Side(Foe)], { Dex.Name(Mon(Foe)), Dex.Moves[S->Move].Name, FString::FromInt(By) });
		}
		return Fail();
	case HealBell:
	{
		Say(Dex.Said[TEXT("bell")]); const auto Cure = [&](FMon& P, bool bActive)
		{
			if (P.Status == EStatus::Well) return;
			const TCHAR* Words[] = { TEXT(""), TEXT("cured_numb"), TEXT("woke"), TEXT("thawed"), TEXT("cured_burn"), TEXT("cured_poison") };
			const EStatus Was = P.Status; P.Sleep = P.SleepFirst = 0; if (bActive) Ill(Who, EStatus::Well); else P.Status = EStatus::Well;
			Say(Dex.Both[Words[(int)Was]][Side(Who)], { Dex.Name(P) });
		};
		Cure(M, true); for (FMon& P : Who ? Others : Party) if (&P != &M) Cure(P, false); return;
	}
	case MudSport: case WaterSport:
		if ((Vol[0].Sports | Vol[1].Sports) & SportBit(V.Effect)) return Fail();
		Vol[Who].Sports |= SportBit(V.Effect); return Say(Dex.Said[V.Effect == MudSport ? TEXT("mud_sport") : TEXT("water_sport")]);
	}
	if (V.Quality == 1)
	{
		if (V.Condition == CONFUSION) Confuse(Foe, V, true);
		else if (!Afflict(Foe, V.Condition, true, Broken(Foe))) Fail();
		return;
	}
	if (V.Quality == 3) { if (M.Now == Dex.Most(M)) return Fail(); Restore(Who, FMath::Max(1, Dex.Most(M) * V.Heal / 100)); return Both(TEXT("restored"), Who); }
	for (const auto& C : V.Changes) Change(V.OnSelf() ? Who : Foe, C.Stat, C.Stages, !V.OnSelf(), true);
	if (V.Quality == 5 && V.Condition == CONFUSION) Confuse(Foe, V, true);
}

void FBattle::Crash(int Who)
{
	Both(TEXT("crash"), Who); if (Has(Who, TEXT("Magic Guard"))) return;
	Hurt(Who, FMath::Max(1, Dex.Most(Mon(Who)) / 2)); if (Mon(Who).Now > 0) Eat(Who);
}

void FBattle::Strike(int Who, const FMove& V, int Number)
{
	FMon& M = Mon(Who); const int Foe = !Who; FMon& T = Mon(Foe); const bool bStruggle = Number == STRUGGLE; const FString Type = Dex.Types[V.Type];
	const int Effect = bStruggle ? PLAIN : Dex.Against(V.Type, T, Vol[Foe].bSeen || Has(Who, TEXT("Scrappy"))); if (!Effect) { Both(TEXT("unaffected"), Foe); if (V.Effect == CrashOnMiss) Crash(Who); return; }
	if (Type == TEXT("Water") && Has(Foe, TEXT("Water Absorb")) && !Broken(Foe))
	{
		if (T.Now == Dex.Most(T)) return Both(TEXT("unaffected"), Foe);
		Restore(Foe, FMath::Max(1, Dex.Most(T) / 4)); return Both(TEXT("restored"), Foe);
	}
	const int A = V.Category == 1 ? ATTACK : SPATTACK; const int Many[] = { 2, 2, 3, 3, 4, 5 }; int Times = V.MaxHits < 2 ? 1 : V.MinHits == V.MaxHits ? V.MaxHits : Many[Below(6)], Hits = 0, All = 0;
	const int Might = Power(Who, V); const TCHAR* Pinch[][2] = { { TEXT("Overgrow"), TEXT("Grass") }, { TEXT("Blaze"), TEXT("Fire") }, { TEXT("Torrent"), TEXT("Water") } };
	int Strength = Dex.Stat(M, A); for (const auto& P : Pinch) if (Has(Who, P[0]) && Type == P[1] && M.Now * 3 <= Dex.Most(M)) Strength = (Strength * 6144 + 2047) / 4096;
	const int (&Own)[2] = Dex.Kinds[M.Index].Types; const bool bOwn = !bStruggle && (Own[0] == V.Type || Own[1] == V.Type);
	while (Hits < Times && T.Now > 0 && M.Now > 0)
	{
		const bool bCritical = (Broken(Foe) || (!Has(Foe, TEXT("Battle Armor")) && !Has(Foe, TEXT("Shell Armor")))) && Below(Critical(Who, V)) == 0;
		const int By = FMath::Min(T.Now, Blow(Who, V, Might, Strength, bCritical, Below(16), bOwn, Effect));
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
	if (M.Now > 0 && V.Effect == RapidSpin)
	{
		if (Vol[Who].Bound) { Both(TEXT("blew_away"), Who, Dex.Moves[Vol[Who].Binder].Name); Unbind(Who, false); }
		if (Vol[Who].bSeeded) { Both(TEXT("blew_away"), Who, Dex.Moves[73].Name); Vol[Who].bSeeded = false; }
	}
	if (T.Now > 0 && V.Quality == 4 && V.Condition == BINDING) Bind(Foe, Number);
	if (T.Now > 0 && (Broken(Foe) || !Has(Foe, TEXT("Shield Dust"))))
	{
		if (V.Quality == 4 && V.Condition != BINDING && Below(100) < V.Chance * (Has(Who, TEXT("Serene Grace")) && V.Condition == CONFUSION ? 2 : 1))
		{
			if (V.Condition == CONFUSION) Confuse(Foe, V, false);
			else Afflict(Foe, V.Condition, true, Broken(Foe));
		}
		if (V.Quality == 6) for (const auto& C : V.Changes) if (Below(100) < C.Chance) Change(Foe, C.Stat, C.Stages, true, false);
		if (Below(100) < V.Flinch) bFlinched[Foe] = true;
	}
	if (V.Quality == 7) for (const auto& C : V.Changes) if (!C.Chance || Below(100) < C.Chance) Change(Who, C.Stat, C.Stages, false, false);
	if (V.Drain < 0 || bStruggle) { Hurt(Who, FMath::Max(1, bStruggle ? (Dex.Most(M) + 2) / 4 : All * -V.Drain / 100)); Both(TEXT("recoil"), Who); if (M.Now > 0) Eat(Who); }
}

bool FBattle::CanConfuse(int Who) { return !Vol[Who].Confused && (Broken(Who) || !Has(Who, TEXT("Own Tempo"))); }

bool FBattle::Confuse(int Who, const FMove& V, bool bDirect)
{
	if (!CanConfuse(Who))
	{
		if (bDirect) Both(Vol[Who].Confused ? TEXT("already_confused") : TEXT("no_confusion"), Who);
		return false;
	}
	Vol[Who].Confused = Luck.RandRange(V.MinTurns, V.MaxTurns); Both(TEXT("confused"), Who);
	if (Holds(Who, PERSIM) || Holds(Who, LUM))
	{
		Both(TEXT("snapped_berry"), Who, Dex.Items[Mon(Who).Item]); Mon(Who).Item = 0; Vol[Who].Confused = 0; bLight[Who] = Has(Who, TEXT("Unburden"));
	}
	return true;
}

bool FBattle::CanYawn(int Who)
{
	return !Vol[Who].Drowsy && Mon(Who).Status == EStatus::Well && (Broken(Who) || (!Has(Who, TEXT("Insomnia")) && !Has(Who, TEXT("Vital Spirit"))));
}

FSlot* FBattle::Spited(int Who) { return Mon(Who).Moves.FindByPredicate([&](const FSlot& S) { return S.Move == Vol[Who].Last && S.PP > 0; }); }

void FBattle::Bind(int Who, int Number)
{
	FVolatile& B = Vol[Who]; if (B.Bound) return;
	const FMove& V = Dex.Moves[Number]; B.Bound = Holds(!Who, GRIP_CLAW) ? 8 : Luck.RandRange(V.MinTurns, V.MaxTurns);
	B.Binder = Number; B.BindPart = Holds(!Who, BINDING_BAND) ? 8 : 16;
	const FString Key = FString::Printf(TEXT("bind%d"), Number);
	const TArray<FString> Names = { Dex.Name(Mon(Who)), Dex.Name(Mon(!Who)) };
	if (!Who && Trainer) if (const FSaid* Words = Dex.Said.Find(Key)) return Say(*Words, Names);
	const TArray<FSaid>* Words = Dex.Both.Find(Key);
	Say((Words ? *Words : Dex.Both[TEXT("bind0")])[Side(Who)], Names);
}

void FBattle::Unbind(int Who, bool bSay)
{
	FVolatile& B = Vol[Who]; if (B.Binder && bSay) Both(TEXT("bind_free"), Who, Dex.Moves[B.Binder].Name);
	B.Bound = B.Binder = 0;
}

bool FBattle::Afflict(int Who, int Condition, bool bSay, bool bIgnoreAbility)
{
	FMon& M = Mon(Who); const EStatus S = (EStatus)Condition; const auto Is = [&](const TCHAR* Type) { for (int T : Dex.Kinds[M.Index].Types) if (Dex.Types[T] == Type) return true; return false; };
	if (M.Status != EStatus::Well || M.Now <= 0 || S == EStatus::Well) return false;
	if (S == EStatus::Burned ? Is(TEXT("Fire")) : S == EStatus::Frozen ? Is(TEXT("Ice")) : S == EStatus::Poisoned && (Is(TEXT("Poison")) || Is(TEXT("Steel")))) return false;
	if (!bIgnoreAbility && ((S == EStatus::Paralyzed && Has(Who, TEXT("Limber"))) || (S == EStatus::Asleep && (Has(Who, TEXT("Vital Spirit")) || Has(Who, TEXT("Insomnia")))))) return false;
	if (S == EStatus::Asleep) M.Sleep = M.SleepFirst = Luck.RandRange(2, 4);
	const TCHAR* Names[] = { TEXT(""), TEXT("paralyzed"), TEXT("asleep"), TEXT("frozen"), TEXT("burned"), TEXT("poisoned") }; Ill(Who, S); Both(Names[Condition], Who); return true;
}

void FBattle::Change(int Who, int Stat, int By, bool bByOther, bool bSay)
{
	if (Stat > EVASION) { for (int S = ATTACK; S <= SPEED; S++) Change(Who, S, By, bByOther, bSay); return; } // 8: all five, as AncientPower does
	int& V = Stage[Who][Stat]; const FString& Name = Dex.Name(Mon(Who)); if (Mon(Who).Now <= 0) return;
	if (By < 0 && bByOther && !Broken(Who) && ((Stat == ACCURACY && Has(Who, TEXT("Keen Eye"))) || (Stat == DEFENSE && Has(Who, TEXT("Big Pecks"))))) { if (bSay) Both(Stat == ACCURACY ? TEXT("kept6") : TEXT("kept2"), Who); return; }
	const int To = FMath::Clamp(V + By, -6, 6), Moved = FMath::Abs(To - V); if (!Moved) { if (bSay) Say(Dex.Stats[By > 0 ? TEXT("top") : TEXT("bottom")][Stat - 1][Side(Who)], { Name }); return; }
	V = To; Shows.Add({ EShow::Stat, Who, By > 0 }); Say(Dex.Stats[FString::Printf(TEXT("%s%d"), By > 0 ? TEXT("up") : TEXT("down"), FMath::Min(Moved, 3))][Stat - 1][Side(Who)], { Name });
}

void FBattle::Eat(int Who)
{
	FMon& M = Mon(Who); if (Dex.Items[M.Item] != TEXT("Oran Berry") || M.Now * 2 > Dex.Most(M)) return;
	Both(TEXT("berry"), Who, Dex.Items[M.Item]); M.Item = 0; Restore(Who, 10 + (Has(Who, TEXT("Cheek Pouch")) ? Dex.Most(M) / 3 : 0)); bLight[Who] = Has(Who, TEXT("Unburden"));
}

bool FBattle::Fallen()
{
	for (int Who : { 1, 0 }) if (Mon(Who).Now <= 0) { if (!Who) { const bool bFar = Wild.Level >= Mon(0).Level + 30; Dex.Befriend(Mon(0), bFar ? -5 : -1, bFar ? -5 : -1, bFar ? -10 : -1); } Shows.Add({ EShow::Faint, Who }); Both(TEXT("fainted"), Who); }
	if (Wild.Now > 0 && Mon(0).Now > 0) return false;
	for (int Who : { 0, 1 }) if (Mon(Who).Now <= 0) Clear(Who);
	bFlinched[0] = bFlinched[1] = false; if (Wild.Now <= 0) Reward();
	if (Wild.Now <= 0 && !Others.Num() && Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }))
	{
		End = EEnd::Won; if (!Trainer) return true;
		const FTrainer& T = Dex.Trainers[Trainer]; Say(Dex.Said[TEXT("defeated")], { T.Kind, T.Name }); Shows.Add({ EShow::Beaten, 1 });
		if (const auto* S = Dex.Speech.Find(Trainer)) if (const FSaid* Words = S->Find(1)) Say(*Words);
		return true;
	}
	if (Mon(0).Now > 0) // only the trainer's fell
	{
		if (!Party.ContainsByPredicate([&](const FMon& M) { return M.Now > 0 && &M != &Mon(0); })) { Next(); return true; }
		const FTrainer& T = Dex.Trainers[Trainer]; bOffers = true; Say({ Dex.Said[TEXT("next")][0] }, { T.Kind, T.Name, Dex.Name(Others[0]) }); return true;
	}
	if (!Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) { End = EEnd::Lost; Say(Dex.Said[TEXT("out")], { Dex.Player }); if (Trainer) Say(Dex.Said[TEXT("lostto")], { Dex.Trainers[Trainer].Kind, Dex.Trainers[Trainer].Name }); }
	else bMustSwitch = true;
	return true;
}

void FBattle::After()
{
	const int First = Pace(0) < Pace(1);
	const int Order[] = { First, 1 - First };
	for (int Who : Order)
	{
		FMon& M = Mon(Who); FMon& Other = Mon(!Who);
		if (Vol[Who].bSeeded && !Has(Who, TEXT("Magic Guard")))
		{
			const int By = FMath::Min(M.Now, FMath::Max(1, Dex.Most(M) / 8)); Both(TEXT("seed_hurt"), Who); Hurt(Who, By);
			if (Has(Who, TEXT("Liquid Ooze"))) { if (!Has(!Who, TEXT("Magic Guard"))) { Both(TEXT("ooze"), !Who); Hurt(!Who, By); } }
			else if (Other.Now < Dex.Most(Other)) Restore(!Who, Holds(!Who, BIG_ROOT) ? (By * 5324 + 2047) / 4096 : By);
			if (M.Now > 0) Eat(Who); if (Other.Now > 0) Eat(!Who);
			if (Fallen()) return;
		}
	}
	for (int Who : Order)
	{
		FMon& M = Mon(Who);
		if (M.Status == EStatus::Burned || M.Status == EStatus::Poisoned)
		{
			Both(M.Status == EStatus::Burned ? TEXT("burn") : TEXT("hurt"), Who); Hurt(Who, FMath::Max(1, Dex.Most(M) / 8)); if (M.Now > 0) Eat(Who);
			if (Fallen()) return;
		}
	}
	for (int Who : Order)
	{
		FVolatile& B = Vol[Who]; FMon& M = Mon(Who);
		if (!B.Bound) continue;
		if (!--B.Bound) Unbind(Who, true);
		else if (!Has(Who, TEXT("Magic Guard")))
		{
			Both(TEXT("bind_hurt"), Who, Dex.Moves[B.Binder].Name); Hurt(Who, FMath::Max(1, Dex.Most(M) / B.BindPart)); if (M.Now > 0) Eat(Who);
			if (Fallen()) return;
		}
	}
	for (int Who : Order) if (Vol[Who].Drowsy && !--Vol[Who].Drowsy) Afflict(Who, (int)EStatus::Asleep, true);
	bFlinched[0] = bFlinched[1] = false; Turns++;
}

void FBattle::Reward()
{
	TArray<int> Who; for (int i : Fought) if (Party[i].Now > 0) Who.Add(i);
	const int Pool = Dex.Kinds[Wild.Index].Exp * Wild.Level / 5 * (Trainer ? 3 : 2) / 2; for (int i : Who) Gain(i, FDex::Award(FMath::Max(1, Pool / Who.Num()), Wild.Level, Party[i].Level));
}

bool FDex::KeepsMove(int Move)
{
	return Move == 15 || Move == 19 || Move == 57 || Move == 70 || Move == 127 || Move == 291;
}

FSaid FDex::Learn(FMon& M, int Move, int Forget) const
{
	if (Move <= 0 || !Moves.IsValidIndex(Move) || M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == Move; })) return {};
	if (M.Moves.Num() < 4 && Forget == INDEX_NONE) M.Moves.Add({ Move, Moves[Move].PP });
	else if (M.Moves.Num() == 4 && M.Moves.IsValidIndex(Forget) && !KeepsMove(M.Moves[Forget].Move)) M.Moves[Forget] = { Move, Moves[Move].PP };
	else return {};
	return WithNames(Both[TEXT("learned")][0], { Name(M), Moves[Move].Name });
}

FSaid FDex::Grow(FMon& M, TArray<int>& Lessons) const
{
	const FKind& K = Kinds[M.Index]; const int Before = Most(M); M.Level++; M.Now += Most(M) - Before; Befriend(M, 5, 4, 3);
	for (const auto& L : K.Learns) if (L.Value == M.Level) Lessons.Add(L.Key);
	return WithNames(Said[TEXT("grew")], { K.Name, FString::FromInt(M.Level) });
}

void FBattle::Gain(int Member, int Exp)
{
	FMon& M = Party[Member]; const FKind& K = Dex.Kinds[M.Index]; const TArray<int>& Needs = Dex.Growth[K.Growth]; if (M.Level >= 100) return;
	int Sum = 0; for (int V : M.EV) Sum += V;
	for (int i = 0; i < 6; i++) { const int By = FMath::Min3(Dex.Kinds[Wild.Index].Evs[i], 255 - M.EV[i], 510 - Sum); M.EV[i] += By; Sum += By; }
	M.Now = FMath::Min(M.Now, Dex.Most(M)); M.Exp = FMath::Min(M.Exp + Exp, Needs[100]); Say(Dex.Said[TEXT("exp")], { K.Name, FString::FromInt(Exp) });
	while (M.Level < 100 && M.Exp >= Needs[M.Level + 1])
	{
		TArray<int> Lessons; const FSaid Pages = Dex.Grow(M, Lessons); if (Member == Active) { Shows.Add({ EShow::Exp, 0, Needs[M.Level] }); Shows.Add({ EShow::Level, 0, M.Level, 0, {}, M }); }
		Say(Pages);
		for (int Move : Lessons) Shows.Add({ EShow::Learn, 0, Member, Move });
	}
	if (Member == Active) Shows.Add({ EShow::Exp, 0, M.Exp });
}

bool FBattle::UseItem(int Item, int Member, int& Left)
{
	if (Left <= 0 || End != EEnd::No || bMustSwitch || bOffers || !Party.IsValidIndex(Member) || !Dex.BattleItem(Item)) return false;
	FMon& M = Party[Member]; const int Was = M.Now, Stat = Dex.XStat(Item); const EStatus Status = M.Status;
	const bool bConfused = Member == Active && Vol[0].Confused > 0;
	const bool bCuresConfusion = bConfused && (Item == PERSIM || Item == LUM || (Dex.Goods[Item].Cure & 32));
	if (Stat != INDEX_NONE && (Member != Active || M.Now <= 0 || Stage[0][Stat] >= 6)) return false;
	const FSaid Did = Stat == INDEX_NONE ? Dex.Use(Item, M) : FSaid();
	if (Stat == INDEX_NONE && Did.IsEmpty() && !bCuresConfusion) return false;
	Left--; Shows.Reset(); Say({ FString::Printf(TEXT("%s used %s."), *Dex.Player, *Dex.Items[Item]) });
	if (Did.Num()) Say(Did);
	if (Member == Active)
	{
		if (M.Now != Was) Shows.Add({ EShow::Hp, 0, M.Now });
		if (M.Status != Status) Shows.Add({ EShow::Status, 0, (int)M.Status });
		if (bCuresConfusion) { Vol[0].Confused = 0; Say({ Dex.Name(M) + TEXT(" recovered from confusion.") }); }
		if (Stat != INDEX_NONE) Change(0, Stat, 1, false, true);
	}
	Use(1, Picks()); if (!Fallen()) After();
	return true;
}

void FBattle::Throw(int Ball)
{
	Shows.Reset(); if (Trainer) return Say(Dex.Said[TEXT("blocked")]); const FString& Name = Dex.Items[Ball]; if (bDemo) { Say(Dex.Said[TEXT("demo_tip")]); Say(Dex.Said[TEXT("demo_throw")]); } else Say({ FString::Printf(TEXT("%s threw a %s!"), *Dex.Player, *Name) });
	const int Hold = bDemo || Name == TEXT("Master Ball") ? 65536 : FDex::Hold(Dex.Most(Wild), Wild.Now, Dex.Kinds[Wild.Index].Catch, Name == TEXT("Ultra Ball") ? 8192 : Name == TEXT("Great Ball") ? 6144 : 4096, Wild.Status);
	int Good = 0; while (Good < 3 && Below(65536) < Hold) Good++;
	Shows.Add({ EShow::Ball, 1, Good, Good == 3 });
	if (Good == 3) { End = EEnd::Caught; Shows.Add({ EShow::Caught }); return Say(Dex.Said[TEXT("caught")], { Dex.Name(Wild) }); }
	Say(Dex.Said[FString::Printf(TEXT("shake%d"), Good)]); Use(1, Picks()); if (!Fallen()) After();
}

void FBattle::Switch(int To)
{
	Shows.Reset(); if (To >= 0 && Vol[0].Bound && !bMustSwitch && !bOffers && !Holds(0, SHED_SHELL)) return Both(TEXT("cannot_switch"), 0);
	const bool bFell = bMustSwitch, bOffered = bOffers; bMustSwitch = bOffers = false; if (To < 0) return Next();
	if (!bFell) { Say(Dex.Said[TEXT("back")], { Dex.Name(Mon(0)) }); Shows.Add({ EShow::Leave, 0 }); if (Has(0, TEXT("Natural Cure"))) { Mon(0).Status = EStatus::Well; Mon(0).Sleep = Mon(0).SleepFirst = 0; } }
	if (Mon(0).Status == EStatus::Asleep) Mon(0).Sleep = Mon(0).SleepFirst;
	Enter(To); if (Wild.Now <= 0) return Next();
	if (!bFell && !bOffered) { Use(1, Picks()); if (!Fallen()) After(); }
}

void FBattle::Run()
{
	Shows.Reset(); if (Trainer) return Say(Dex.Said[TEXT("norun")]);
	if (Holds(0, SMOKE_BALL) || Has(0, TEXT("Run Away"))) { End = EEnd::Away; return Say(Dex.Said[TEXT("away")]); }
	if (Vol[0].Bound) return Say(Dex.Said[TEXT("noescape")]);
	const int A = Dex.Stat(Mon(0), SPEED), B = FMath::Max(1, Dex.Stat(Wild, SPEED)); Tries++;
	if (A >= B || Below(256) < A * 128 / B + 30 * Tries) { End = EEnd::Away; return Say(Dex.Said[TEXT("away")]); }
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

	Is(TEXT("weight bands"), WeightPowerAt(99) == 20 && WeightPowerAt(100) == 40 && WeightPowerAt(249) == 40 && WeightPowerAt(250) == 60
		&& WeightPowerAt(499) == 60 && WeightPowerAt(500) == 80 && WeightPowerAt(999) == 80 && WeightPowerAt(1000) == 100 && WeightPowerAt(1999) == 100 && WeightPowerAt(2000) == 120, 1);
	Is(TEXT("Flail and Reversal bands"), FlailPowerAt(1, 48) == 200 && FlailPowerAt(2, 48) == 150 && FlailPowerAt(5, 48) == 100
		&& FlailPowerAt(10, 48) == 80 && FlailPowerAt(17, 48) == 40 && FlailPowerAt(32, 48) == 40 && FlailPowerAt(33, 48) == 20, 1);
	Is(TEXT("Electro Ball bands"), BallPowerAt(99, 100) == 40 && BallPowerAt(100, 100) == 60 && BallPowerAt(200, 100) == 80
		&& BallPowerAt(300, 100) == 120 && BallPowerAt(400, 100) == 150, 1);
	{
		FMon A = M, W = M; Heal(A); Heal(W); A.Ability = W.Ability = A.Item = W.Item = 0; A.Moves = { { 383, 20 }, { 33, 35 } }; W.Moves = { { 33, 35 } };
		TArray<FMon> P = { A, A }; FBattle B(*this, P, W, 23);
		Is(TEXT("Low Kick and Grass Knot use the target's weight"), B.Power(0, Moves[67]) == 20 && B.Power(0, Moves[447]) == 20, 1);
		const auto SaidLast = [&](const TCHAR* Key) { return B.Shows.Last().Pages == Said[Key]; };
		B.Use(0, 0); const bool bNoCopy = SaidLast(TEXT("failed")) && P[0].Moves[0].PP == 19;
		B.Use(1, 0); const int Was = B.Wild.Now; B.Use(0, 0);
		Is(TEXT("Copycat uses last move and only its own PP"), bNoCopy && B.LastMove == 33 && B.Wild.Now < Was && P[0].Moves[0].PP == 18 && P[0].Moves[1].PP == 35 && !B.Copyable(165), 1);
		B.Execute(0, 150); Is(TEXT("Splash"), SaidLast(TEXT("nothing")), 1);
		B.Execute(0, 270); Is(TEXT("Helping Hand in singles"), SaidLast(TEXT("failed")), 1);
		B.Execute(0, 116); const int Odds = B.Critical(0, Moves[33]); B.Execute(0, 116); const bool bRepeated = SaidLast(TEXT("failed"));
		B.Switch(1); Is(TEXT("Focus Energy and switching"), Odds == 4 && bRepeated && B.Critical(0, Moves[33]) == 16, 1);
		B.Execute(1, 109); const int Duration = B.Vol[0].Confused; B.Switch(0);
		Is(TEXT("confusion duration and switching"), Duration >= 2 && Duration <= 5 && !B.Vol[0].Confused, 1);
		B.Bind(0, 35); const int Bound = B.Vol[0].Bound, HPBefore = B.Mon(0).Now; B.Switch(1); const bool bStayed = B.Active == 0; B.Run();
		const bool bBlocked = bStayed && B.End == FBattle::EEnd::No && SaidLast(TEXT("noescape")); B.After();
		const bool bTick = B.Mon(0).Now == HPBefore - Most(B.Mon(0)) / 16; B.Clear(1);
		Is(TEXT("binding ticks and blocks leaving until its source leaves"), Bound >= 5 && Bound <= 6 && bBlocked && bTick && !B.Vol[0].Bound, 1);
		B.Execute(0, 281); B.After(); const bool bDrowsy = B.Wild.Status == EStatus::Well; B.After();
		Is(TEXT("Yawn takes a turn"), bDrowsy && B.Wild.Status == EStatus::Asleep, 1);
		B.Ill(0, EStatus::Burned); P[1].Status = EStatus::Poisoned; B.Execute(0, 215);
		Is(TEXT("Heal Bell cures the party"), P[0].Status == EStatus::Well && P[1].Status == EStatus::Well, 1);
		B.Execute(0, 193); Is(TEXT("Foresight removes Ghost immunity"), B.Vol[1].bSeen && Against(0, FMon{ 92 }, B.Vol[1].bSeen) == PLAIN && !Against(0, FMon{ 92 }), 1);
		B.Vol[1].Last = 33; const int PP = B.Wild.Moves[0].PP; B.Execute(0, 180);
		Is(TEXT("Spite removes four PP"), B.Wild.Moves[0].PP == PP - 4, 1);
		B.Execute(0, 300); B.Execute(0, 346);
		const bool bSports = B.Vol[0].Sports == 3; B.Clear(0); Is(TEXT("both Sports and their lifetime"), bSports && !B.Vol[0].Sports, 1);
		B.Bind(0, 35); B.Strike(0, Moves[229], 229); Is(TEXT("Rapid Spin frees its user"), !B.Vol[0].Bound, 1);
		B.Wild.Now = Most(B.Wild); B.Mon(0).Now = 1; B.Execute(0, 73); B.After();
		Is(TEXT("Leech Seed drains one eighth"), B.Mon(0).Now == 1 + Most(B.Wild) / 8 && B.Wild.Now == Most(B.Wild) - Most(B.Wild) / 8, 1);
		B.Execute(0, 260); Is(TEXT("Flatter raises Special Attack and confuses"), B.Stage[1][SPATTACK] == 1 && B.Vol[1].Confused > 0, 1);
		B.Mon(0).Now = Most(B.Mon(0)); B.Crash(0); Is(TEXT("crash costs half maximum HP"), B.Mon(0).Now, Most(B.Mon(0)) - Most(B.Mon(0)) / 2);
	}
	{
		int SelfHits = 0, Pulses = 0;
		for (int Seed = 0; Seed < 64; Seed++)
		{
			FMon A = M, W = M; Heal(A); Heal(W); A.Ability = W.Ability = A.Item = W.Item = 0; A.Moves = { { 150, 10 } };
			TArray<FMon> P = { A }; FBattle B(*this, P, W, Seed); B.Vol[0].Confused = 3; B.Use(0, 0);
			if (P[0].Moves[0].PP == 10 && P[0].Now < A.Now) SelfHits++;
			B.Strike(0, Moves[352], 352); if (B.Vol[1].Confused) Pulses++;
		}
		Is(TEXT("confusion can block a move, and damage can cause confusion"), SelfHits > 0 && SelfHits < 64 && Pulses > 0 && Pulses < 64, 1);
	}

	{
		FMon P = M; P.Moves = { { 33, 3 }, { 45, 20 } }; P.Now = 207; const auto Uses = [&](const TCHAR* What, int Item, bool bWorks, int Now) { Is(What, Use(Item, P).Num() > 0, bWorks); Is(What, P.Now, Now); };
		Uses(TEXT("Potion when well"), 17, false, 207); P.Now = 157; Uses(TEXT("Potion"), 17, true, 177); Uses(TEXT("Max Potion"), 24, true, 207); P.Status = EStatus::Burned; Uses(TEXT("Antidote on a burn"), 18, false, 207); Uses(TEXT("Burn Heal"), 19, true, 207); Is(TEXT("burn"), (int)P.Status, 0);
		P.Now = 0; Uses(TEXT("Potion when fainted"), 17, false, 0); Uses(TEXT("Revive"), 28, true, 103); Uses(TEXT("Revive when well"), 28, false, 103); Uses(TEXT("Poke Ball"), 4, false, 103); Uses(TEXT("Ether"), 38, true, 103); Is(TEXT("Ether"), P.Moves[0].PP, 13); Is(TEXT("Ether on one"), P.Moves[1].PP, 20);
		P.Status = EStatus::Poisoned; Uses(TEXT("Poke Ball when poisoned"), 4, false, 103); Is(TEXT("Poke Ball leaves poison"), P.Status == EStatus::Poisoned, 1);
		P.Now = 0; Uses(TEXT("Inf. Rare Candy when fainted"), 887, false, 0); Is(TEXT("Inf. Rare Candy leaves level"), P.Level, 50);
		const TArray<int>& Needs = Growth[Kinds[P.Index].Growth]; P.Exp = Needs[50]; TArray<int> Lessons; const bool bGrew = Use(50, P, &Lessons).Num() > 0;
		Is(TEXT("Rare Candy levels up and restores the HP gained"), bGrew && P.Level == 51 && P.Exp == Needs[51] && P.Now == Most(P) - 207 && P.Status == EStatus::Poisoned, 1);
		P.Level = 100; P.Exp = Needs[100]; Is(TEXT("Rare Candy at level cap"), Use(50, P, &Lessons).Num(), 0);
	}
	{
		const FKind& K = Kinds[Starters[0]]; const auto* Next = K.Learns.FindByPredicate([](const auto& L) { return L.Key > 0 && L.Value > 1 && L.Value <= 100; });
		Is(TEXT("sample starter has a level-up move"), Next != nullptr, 1);
		if (Next)
		{
			FMon P; P.Index = Starters[0]; P.Level = Next->Value - 1; P.Exp = Growth[K.Growth][P.Level];
			for (int Move : { 15, 19, 57, 70, 33, 45, 150 }) if (Move != Next->Key && P.Moves.Num() < 4) P.Moves.Add({ Move, 1 });
			P.Moves.Last() = { Next->Key == 33 ? 45 : 33, 2 }; Heal(P); P.Moves[0].PP = 1; P.Moves.Last().PP = 2;
			TArray<FMon> Team = { P }; FBattle B(*this, Team, P, 23);
			TArray<int> Lessons; const FSaid Candy = Use(50, P, &Lessons);
			Is(TEXT("Candy queues the lesson and leaves four moves"), Candy.Num() && Lessons.Contains(Next->Key) && P.Moves.Num() == 4 && P.Moves.Last().PP == 2, 1);
			B.Gain(0, Growth[K.Growth][Next->Value] - Team[0].Exp);
			Is(TEXT("battle XP queues the same lesson for the same member"), B.Shows.ContainsByPredicate([&](const FShow& S) { return S.What == EShow::Learn && S.A == 0 && S.B == Next->Key; }), 1);
			Is(TEXT("full move list waits for a choice"), Learn(P, Next->Key).Num(), 0);
			const int HM = P.Moves[0].Move;
			Is(TEXT("HM cannot be replaced"), Learn(P, Next->Key, 0).Num() == 0 && P.Moves[0].Move == HM && P.Moves[0].PP == 1, 1);
			Is(TEXT("replacement starts at full PP and leaves other slots alone"), Learn(P, Next->Key, 3).Num() && P.Moves.Num() == 4 && P.Moves[3].Move == Next->Key && P.Moves[3].PP == Moves[Next->Key].PP && P.Moves[0].PP == 1, 1);
			Is(TEXT("known move cannot be learned twice"), Learn(P, Next->Key, 3).Num(), 0);
			P.Moves.RemoveAt(3); Is(TEXT("open slot learns automatically"), Learn(P, Next->Key).Num() && P.Moves.Num() == 4, 1);
		}
	}
	{
		FMon A = M; Heal(A); A.Ability = A.Item = 0; A.Moves = { { 150, 10 } };
		TArray<FMon> P = { A, A }; FBattle B(*this, P, A, 23); int Left = 4;
		Is(TEXT("no effect or field-only item spends nothing"), !B.UseItem(17, 0, Left) && !B.UseItem(50, 0, Left) && Left == 4 && B.Turns == 0 && B.Wild.Moves[0].PP == 10, 1);
		P[1].Now -= 50;
		Is(TEXT("medicine on reserve spends one item and one turn"), B.UseItem(17, 1, Left) && P[1].Now == Most(A) - 30 && P[0].Now == Most(A) && Left == 3 && B.Turns == 1 && B.Wild.Moves[0].PP == 9, 1);
		P[0].Now -= 20;
		Is(TEXT("active berry queues HP update"), B.UseItem(155, 0, Left) && P[0].Now == Most(A) - 10 && Left == 2 && B.Turns == 2 && B.Shows.ContainsByPredicate([](const FShow& S) { return S.What == EShow::Hp && S.Who == 0; }), 1);
		Is(TEXT("X item raises active stage"), B.UseItem(57, 0, Left) && B.Stage[0][ATTACK] == 1 && Left == 1 && B.Turns == 3, 1);
		B.Stage[0][ATTACK] = 6;
		Is(TEXT("X item at stage cap spends nothing"), !B.UseItem(57, 0, Left) && Left == 1 && B.Turns == 3, 1);
		B.Trainer = 1; B.Throw(4);
		Is(TEXT("trainer blocks throwing a ball"), B.Shows.Num() == 1 && B.Shows[0].What == EShow::Say && B.Shows[0].Pages == Said[TEXT("blocked")] && B.End == FBattle::EEnd::No && B.Turns == 3, 1);
	}
	{
		FMon A = M; Heal(A); A.Ability = A.Item = 0; A.Moves = { { 150, 10 } }; TArray<FMon> P = { A, A }; FBattle B(*this, P, A, 23);
		B.Afflict(0, (int)EStatus::Asleep, true); const int First = P[0].SleepFirst; B.Use(0, 0);
		const bool bSlept = First >= 2 && First <= 4 && P[0].Sleep == First - 1; B.Switch(1); B.Switch(0);
		Is(TEXT("switching restores the first sleep duration"), bSlept && P[0].Status == EStatus::Asleep && P[0].Sleep == First, 1);
		for (int i = 0; i < First; i++) B.Use(0, 0);
		Is(TEXT("waking clears both sleep counters"), P[0].Status == EStatus::Well && !P[0].Sleep && !P[0].SleepFirst, 1);
		B.Strike(0, Moves[STRUGGLE], STRUGGLE); Is(TEXT("Struggle rounds recoil up from 51.75"), P[0].Now, 155);
		B.Throw(1); Is(TEXT("caught event follows the ball"), B.End == FBattle::EEnd::Caught && B.Shows.Num() == 4 && B.Shows[0].What == EShow::Say && B.Shows[1].What == EShow::Ball && B.Shows[2].What == EShow::Caught && B.Shows[3].What == EShow::Say, 1);
	}
	{
		int Right = 0; for (int Seed = 0; Seed < 40; Seed++) // Bianca's lesson always ends the same way: hurt, never knocked out, caught
		{
			FRandomStream Draw(Seed); TArray<FMon> P = { Make(506, 5, Draw) }; FBattle B(*this, P, Make(509, 2, Draw), Seed); B.bDemo = true;
			B.Fight(P[0].Moves.IndexOfByPredicate([&](const FSlot& S) { return Moves[S.Move].Category != 0; }));
			const bool bStands = B.Wild.Now > 0 && B.End == FBattle::EEnd::No; B.Throw(4); Right += bStands && B.End == FBattle::EEnd::Caught && P.Num() == 1 && P[0].Now > 0;
		}
		Is(TEXT("catching lesson"), Right, 40);
	}
	{
		int Raised = 0; for (int Seed = 0; Seed < 40; Seed++) // AncientPower raises all five or none
		{
			FMon A = M, B = M; Heal(A); Heal(B); A.Ability = B.Ability = A.Item = B.Item = 0; A.Moves = { { 246, 5 } }; B.Moves = { { 33, 35 } }; TArray<FMon> P = { A }; FBattle T(*this, P, B, Seed); T.Fight(0);
			for (const FShow& S : T.Shows) Raised += S.What == EShow::Stat && S.Who == 0 && S.A == 1;
		}
		Is(TEXT("AncientPower"), Raised > 0 && Raised < 100 && Raised % 5 == 0, 1);
	}
	Is(TEXT("evolving"), CheckEvolving(), 1);
	FRandomStream Luck(1); int Ends[5] = {}, Beat[2] = {}, Turns = 0, Skipped = 0; TSet<int> Met;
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
			for (const FShow& S : B.Shows) if (S.What == EShow::Learn) Learn(Party[S.A], S.B);
			if (!B.Shows.Num()) Is(TEXT("a turn shows something"), 0, 1);
			for (const FShow& S : B.Shows) for (const FString& P : S.Pages) { Skipped += P.Contains(TEXT("not made yet")); if (P.Contains(TEXT("{w")) || P.IsEmpty()) { Bad++; UE_LOG(LogBattle, Error, TEXT("check: unfilled message %s"), *P); } }
			for (const FMon* P : { &B.Mon(0), &B.Wild }) { if (P->Now < 0 || P->Now > Most(*P)) Is(TEXT("HP within bounds"), P->Now, Most(*P)); for (const FSlot& S : P->Moves) if (S.PP < 0) Is(TEXT("PP"), S.PP, 0); }
		}
		Ends[(int)B.End]++; Turns += Turn;
	}
	for (int Round = 0; Round < 3000 && !Bad; Round++) // and against every trainer there are pictures for
	{
		int Who = 0; do Who = Luck.RandHelper(Trainers.Num()); while (!Shown(Who));
		TArray<FMon> Party; for (int i = Luck.RandRange(1, 4); i > 0; i--) Party.Add(Make(Starters[Luck.RandHelper(3)], Luck.RandRange(6, 14), Luck));
		FBattle B(*this, Party, Who, Round); int Turn = 0, Came = 0; const auto Look = [&] { for (const FShow& S : B.Shows) { Came += S.What == EShow::Come && S.Who; for (const FString& P : S.Pages) if (P.Contains(TEXT("{w")) || P.Contains(TEXT("wild "), ESearchCase::CaseSensitive) || P.IsEmpty()) { Bad++; UE_LOG(LogBattle, Error, TEXT("check: message %s"), *P); } } }; Look();
		while (B.End == FBattle::EEnd::No && ++Turn < 900)
		{
			const int Other = Party.IndexOfByPredicate([&](const FMon& P) { return P.Now > 0 && &P != &B.Mon(0); }); TArray<int> Can; for (int i = 0; i < B.Mon(0).Moves.Num(); i++) if (B.Mon(0).Moves[i].PP > 0) Can.Add(i);
			if (B.bMustSwitch) B.Switch(Other); else if (B.bOffers) B.Switch(Luck.RandHelper(2) ? Other : -1); else if (Other >= 0 && Luck.RandHelper(12) == 0) B.Switch(Other); else B.Fight(Can.Num() ? Can[Luck.RandHelper(Can.Num())] : -1);
			Look();
		}
		Beat[B.End == FBattle::EEnd::Won]++; if (B.End == FBattle::EEnd::No) Is(TEXT("a trainer's battle ends"), 0, 1);
		if (B.End == FBattle::EEnd::Won) Is(TEXT("all of the trainer's came"), Came, Trainers[Who].Team.Num());
	}
	UE_LOG(LogBattle, Display, TEXT("against trainers: won %d, lost %d"), Beat[1], Beat[0]);
	Is(TEXT("battles without an end"), Ends[0], 0); Is(TEXT("kinds met"), Met.Num(), 12); Is(TEXT("moves not made"), Skipped, 0);
	UE_LOG(LogBattle, Display, TEXT("checks: %d wrong; battles won %d, lost %d, got away %d, caught %d, %d turns"), Bad, Ends[1], Ends[2], Ends[3], Ends[4], Turns);
	return !Bad;
}
