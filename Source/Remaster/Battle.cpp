#include "Battle.h"
#include "BattleEffects.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattle, Log, All);
int SeasonNow();
using FList = TArray<TSharedPtr<FJsonValue>>;

namespace
{
constexpr int STRUGGLE = 165, PLAIN = 16, CONFUSION = 6, BINDING = 8, THAWS = 0x400, BOUNCES = 0x10;
constexpr int PERSIM = 156, LUM = 157, SMOKE_BALL = 228, FOCUS_SASH = 275, GRIP_CLAW = 286, SHED_SHELL = 295, BIG_ROOT = 296, BINDING_BAND = 544, CUSTAP = 45; // the last: what the Berry does
int WeightPowerAt(int Weight) { return Weight < 100 ? 20 : Weight < 250 ? 40 : Weight < 500 ? 60 : Weight < 1000 ? 80 : Weight < 2000 ? 100 : 120; }
int HeavyPowerAt(int Own, int Its) { const int X = Own / FMath::Max(1, Its); return X >= 5 ? 120 : X == 4 ? 100 : X == 3 ? 80 : X == 2 ? 60 : 40; }
int FlailPowerAt(int Now, int Most) { const int X = 48 * Now / Most; return X < 2 ? 200 : X < 5 ? 150 : X < 10 ? 100 : X < 17 ? 80 : X < 33 ? 40 : 20; }
int SportBit(int Effect) { return Effect == Fx::MudSport ? 1 : Effect == Fx::WaterSport ? 2 : 0; }
int BallPowerAt(int Faster, int Slower) { const int X = Faster / FMath::Max(1, Slower); return X >= 4 ? 150 : X == 3 ? 120 : X == 2 ? 80 : X == 1 ? 60 : 40; }
void Ints(const FList& From, int* To, int N) { for (int i = 0; i < N; i++) To[i] = From[i]->AsNumber(); }
TArray<int> Row(const FList& From) { TArray<int> R; for (const auto& V : From) R.Add(V->AsNumber()); return R; }
TArray<FString> Words(const FList& From) { TArray<FString> R; for (const auto& V : From) R.Add(V->AsString()); return R; }
TArray<FSaid> Pair(const FList& From) { TArray<FSaid> R; for (const auto& V : From) R.Add(Words(V->AsArray())); return R; }
}

bool FDex::Load(const FString& Path)
{
	FString Text; TSharedPtr<FJsonObject> D; if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) return false;
	if (!D->GetObjectField(TEXT("both"))->HasField(TEXT("waits")) || !D->GetObjectField(TEXT("said"))->HasField(TEXT("no_aim")) || !D->GetObjectField(TEXT("said"))->HasField(TEXT("evolved"))) { UE_LOG(LogBattle, Error, TEXT("Regenerate battle.json with convert/battle.py")); return false; }
	for (const auto& V : D->GetArrayField(TEXT("pokemon")))
	{
		FKind& K = Kinds.AddDefaulted_GetRef(); if (V->IsNull()) continue;
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); }; K.Name = O->GetStringField(TEXT("name"));
		Ints(O->GetArrayField(TEXT("stats")), K.Stats, 6); Ints(O->GetArrayField(TEXT("evs")), K.Evs, 6); Ints(O->GetArrayField(TEXT("types")), K.Types, 2); Ints(O->GetArrayField(TEXT("abilities")), K.Abilities, 3); Ints(O->GetArrayField(TEXT("held")), K.Held, 3);
		K.Catch = N(TEXT("catch")); K.Exp = N(TEXT("exp")); K.Growth = N(TEXT("growth")); K.Gender = N(TEXT("gender")); K.Weight = N(TEXT("weight")); K.Friend = N(TEXT("friend")); K.Form = N(TEXT("form"));
		for (const auto& E : O->GetArrayField(TEXT("evolves"))) { int By[3]; Ints(E->AsArray(), By, 3); K.Evolves.Add({ By[0], By[1], By[2] }); }
		for (const auto& L : O->GetArrayField(TEXT("learns"))) K.Learns.Add({ (int)L->AsArray()[0]->AsNumber(), (int)L->AsArray()[1]->AsNumber() });
	}
	for (const auto& V : D->GetArrayField(TEXT("moves")))
	{
		const auto& O = V->AsObject(); const auto N = [&](const TCHAR* Key) { return O->GetIntegerField(Key); };
		FMove& M = Moves.Add_GetRef({ O->GetStringField(TEXT("name")), N(TEXT("type")), N(TEXT("quality")), N(TEXT("category")), N(TEXT("power")), N(TEXT("accuracy")), N(TEXT("pp")), N(TEXT("priority")), N(TEXT("condition")), N(TEXT("chance")),
			N(TEXT("crit_stage")), N(TEXT("flinch")), N(TEXT("drain")), N(TEXT("heal")), N(TEXT("target")), N(TEXT("min_hits")), N(TEXT("max_hits")), N(TEXT("flags")), N(TEXT("effect")), N(TEXT("min_turns")), N(TEXT("max_turns")) });
		M.Number = Moves.Num() - 1; for (const auto& S : O->GetArrayField(TEXT("stats"))) { int C[3]; Ints(S->AsArray(), C, 3); M.Changes.Add({ C[0], C[1], C[2] }); }
	}
	for (const auto& V : D->GetArrayField(TEXT("trainers")))
	{
		FTrainer& T = Trainers.AddDefaulted_GetRef(); if (V->IsNull()) continue;
		const auto& O = V->AsObject(); T.Name = O->GetStringField(TEXT("name")); T.Kind = O->GetStringField(TEXT("kind")); T.Look = O->GetIntegerField(TEXT("look")); T.AI = O->GetIntegerField(TEXT("ai")); T.Money = O->GetIntegerField(TEXT("money")); T.Act = O->GetIntegerField(TEXT("act")); T.Gift = O->GetIntegerField(TEXT("gift")); T.bTwo = O->GetBoolField(TEXT("two"));
		for (const auto& M : O->GetArrayField(TEXT("team"))) T.Team.Add(Row(M->AsArray()));
	}
	for (const auto& P : D->GetObjectField(TEXT("speech"))->Values) for (const auto& Q : P.Value->AsObject()->Values) Speech.FindOrAdd(FCString::Atoi(*FString(P.Key))).Add(FCString::Atoi(*FString(Q.Key)), Words(Q.Value->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("growth"))) Growth.Add(Row(V->AsArray()));
	for (const auto& V : D->GetArrayField(TEXT("chart"))) Chart.Add(Row(V->AsArray()));
	const auto ReadPools = [&](const TCHAR* Key, TMap<int, FGrass>& Out)
	{
		const TSharedPtr<FJsonObject>* Obj = nullptr; if (!D->TryGetObjectField(Key, Obj)) return;
		for (const auto& P : (*Obj)->Values)
		{
			FGrass& W = Out.Add(FCString::Atoi(*FString(P.Key)));
			for (const auto& B : P.Value->AsArray()) { auto& Pool = W.Seasons.AddDefaulted_GetRef(); Pool.Rate = B->AsObject()->GetIntegerField(TEXT("rate")); for (const auto& V : B->AsObject()->GetArrayField(TEXT("slots"))) { int G[3]; Ints(V->AsArray(), G, 3); Pool.Slots.Add({ G[0], G[1], G[2] }); } }
		}
	};
	ReadPools(TEXT("wild"), Wild); ReadPools(TEXT("surf"), SurfWild); ReadPools(TEXT("fishing"), FishWild); ReadPools(TEXT("dark"), DarkWild); ReadPools(TEXT("shaking"), Shaking); ReadPools(TEXT("rippling"), Rippling);
	Types = Words(D->GetArrayField(TEXT("types"))); Abilities = Words(D->GetArrayField(TEXT("abilities"))); Items = Words(D->GetArrayField(TEXT("items"))); Starters = Row(D->GetArrayField(TEXT("starters")));
	for (const auto& V : D->GetArrayField(TEXT("goods"))) { const auto& G = V->AsArray(); const auto N = [&](int i) { return (int)G[i]->AsNumber(); }; Goods.Add({ N(0), N(1), N(2), N(3), N(4), N(5), N(6), N(7), N(8), N(9), N(10), N(11) }); }
	const auto Texts = [&](const TCHAR* Field, TArray<FString>& Out) { for (const auto& V : D->GetArrayField(Field)) Out.Add(V->AsString()); };
	Texts(TEXT("itemsaid"), ItemSaid); Texts(TEXT("movesaid"), MoveSaid); Texts(TEXT("abilitysaid"), AbilitySaid); Texts(TEXT("natures"), Natures);
	{ const auto& O = D->GetObjectField(TEXT("own")); for (const auto& P : O->GetObjectField(TEXT("shift"))->Values) Shifts.Add(FCString::Atoi(*FString(P.Key)), (int)P.Value->AsNumber()); for (const auto& P : O->GetObjectField(TEXT("mints"))->Values) Mints.Add(FCString::Atoi(*FString(P.Key)), P.Value->AsString()); for (const auto& V : O->GetArrayField(TEXT("eggs"))) Eggs.Add(Row(V->AsArray())); StatNames = Words(O->GetArrayField(TEXT("stats"))); }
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
	const TArray<TSharedPtr<FJsonValue>>* Names; if (D->TryGetArrayField(TEXT("cup"), Names)) for (const auto& V : *Names) CupNames.Add(V->AsString());
	for (const auto& P : D->GetObjectField(TEXT("faces"))->Values) Read(P.Value->AsObject(), Faces.FindOrAdd(FCString::Atoi(*FString(P.Key))).AddDefaulted_GetRef());
	FString Own; TSharedPtr<FJsonObject> O; if (FFileHelper::LoadFileToString(Own, *(FPaths::GetPath(Path) / TEXT("../game/backs.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Own), O) && O) for (const auto& P : O->Values) // the avatars' own throws, by title.py
	{ const int Key = P.Value->AsObject()->GetIntegerField(TEXT("key")); Throws.Add(FString(P.Key), Key); Read(P.Value->AsObject(), Faces.FindOrAdd(Key).AddDefaulted_GetRef()); }
	FString Inks; TSharedPtr<FJsonObject> B; if (FFileHelper::LoadFileToString(Inks, *(FPaths::GetPath(Path) / TEXT("../game/balls.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Inks), B) && B) for (const auto& P : B->Values)
	{ const auto& Two = P.Value->AsArray(); BallInks.Add(FCString::Atoi(*FString(P.Key)), { FLinearColor(FColor::FromHex(Two[0]->AsString())), FLinearColor(FColor::FromHex(Two[1]->AsString())) }); }
	const TSharedPtr<FJsonObject>* SeasonObj = nullptr;
	if (D->TryGetObjectField(TEXT("seasons"), SeasonObj)) for (const auto& P : (*SeasonObj)->Values) { TArray<FString>& List = SeasonMats.Add(FString(P.Key)); for (const auto& V : P.Value->AsArray()) List.Add(V->AsString()); }
	if (const TArray<TSharedPtr<FJsonValue>>* ArenaList = nullptr; D->TryGetArrayField(TEXT("arenas"), ArenaList)) Arenas = Row(*ArenaList);
	ReadMegas(); return true;
}

// ---- one Pokemon ----

int FDex::Stat(const FMon& M, int S, int Form) const
{
	const int X = (2 * Kinds[Form && S != HP ? Form : M.Index].Stats[S] + M.IV[S] + M.EV[S] / 4) * M.Level / 100; if (S == HP) return X + M.Level + 10;
	const int Order[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }; const bool bUp = Order[M.Nature / 5] == S, bDown = Order[M.Nature % 5] == S;
	return (X + 5) * (bUp == bDown ? 100 : bUp ? 110 : 90) / 100;
}

static FSaid WithNames(FSaid Pages, const TArray<FString>& Names)
{
	for (FString& Page : Pages) for (int i = 0; i < Names.Num(); i++) Page.ReplaceInline(*FString::Printf(TEXT("{w%d}"), i), *Names[i]);
	return Pages;
}

void FDex::Heal(FMon& M) const { if (M.IsEgg()) return; M.Now = Most(M); M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; for (FSlot& S : M.Moves) S.PP = Moves[S.Move].PP; }

FSaid FDex::Use(int Item, FMon& M, TArray<int>* Lessons) const
{
	if (M.IsEgg() || !Goods.IsValidIndex(Item)) return {};
	if (Item == 50 || Item == 887)
	{
		if (!Lessons || M.Level >= Cap) return {};
		M.Exp = Growth[Kinds[M.Index].Growth][M.Level + 1]; return Grow(M, *Lessons);
	}
	if (Lessons) if (const FSaid Did = Special(Item, M); Did.Num()) return Did;
	return Recovery(Goods[Item], M);
}

FSaid FDex::Recovery(const FGood& G, FMon& M) const
{
	if (M.IsEgg() || (G.Pocket != 1 && G.Pocket != 3) || (G.bRevive && !G.Heal) || (M.Now <= 0) != (G.bRevive != 0)) return {};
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

const FDex::FGrass::FPool& FDex::FGrass::Pool() const { return Seasons[Seasons.Num() == 4 ? SeasonNow() : 0]; }

int FDex::Odds(int Kind, int Slot)
{
	static const int Grass[] = { 20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1 }, Surf[] = { 60, 30, 5, 4, 1 }, Fish[] = { 40, 40, 15, 4, 1 };
	const TArrayView<const int> All = Kind == 1 || Kind == 5 ? MakeArrayView(Surf) : Kind == 2 ? MakeArrayView(Fish) : MakeArrayView(Grass); return All.IsValidIndex(Slot) ? All[Slot] : 0;
}

FMon FDex::Meet(FRandomStream& Luck, int Zone, int Kind) const
{
	const TMap<int, FGrass>& Table = Kind == 1 ? SurfWild : Kind == 2 ? FishWild : Kind == 3 && DarkWild.Contains(Zone) ? DarkWild : Kind == 4 ? Shaking : Kind == 5 ? Rippling : Wild;
	const TArray<FMeet>& Slots = (Table.Contains(Zone) ? Table[Zone] : Wild[437]).Pool().Slots;
	int Roll = Luck.RandHelper(100), i = 0; while (i + 1 < Slots.Num() && Roll >= Odds(Kind, i)) Roll -= Odds(Kind, i++);
	FMon M = Make(Slots[i].Index, Luck.RandRange(Slots[i].Low, Slots[i].High), Luck);
	const int (&H)[3] = Kinds[M.Index].Held; Roll = Luck.RandHelper(100); M.Item = H[0] && H[0] == H[1] ? H[0] : Roll < 50 ? H[0] : Roll < 55 ? H[1] : 0; M.bShiny = Shines(Luck); return M;
}

TArray<FMon> FDex::Team(int Trainer, bool bFoe) const
{
	TArray<FMon> R; FRandomStream Luck(Trainer); // the same ones every time
	for (const TArray<int>& T : Trainers[Trainer].Team)
	{
		FMon& M = R.Add_GetRef(Make(T[0], FMath::Clamp(T[1] + (bFoe ? Shift : 0), 1, 100), Luck)); const FKind& K = Kinds[T[0]]; for (int& V : M.IV) V = T[2];
		if (T[3] && M.Gender < 2) M.Gender = T[3] - 1;
		M.Ability = K.Abilities[FMath::Clamp(T[4] - 1, 0, 2)]; M.Item = T[5]; if (T.Num() > 6) { M.Moves.Reset(); for (int i = 6; i < T.Num(); i++) M.Moves.Add({ T[i], 0 }); }
		Heal(M);
	}
	return R;
}

bool FDex::Shown(int Trainer) const { return Trainers.IsValidIndex(Trainer) && Faces.Contains(Trainers[Trainer].Look) && Trainers[Trainer].Team.Num() && !Trainers[Trainer].Team.ContainsByPredicate([&](const TArray<int>& T) { return !Pictures.Contains(T[0]); }); }

int FDex::Against(int Type, const int (&T)[2], bool bSeen) const
{
	const auto By = [&](int Def) { return bSeen && Def == 7 && (Type == 0 || Type == 1) ? 4 : Chart[Type][Def]; }; // Ghost against Normal or Fighting
	return By(T[0]) * (T[0] == T[1] ? 4 : By(T[1]));
}

// ---- the sums: notes/chatgpt/battle-rules.md has where they come from ----

int FDex::Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned, int Weather, int Stab, int Final, int Spread)
{
	int64 D = int64(2 * Level / 5 + 2) * Power * Attack / FMath::Max(1, Defense) / 50 + 2; D = (D * Spread + 2047) / 4096;
	D = (D * Weather + 2047) / 4096; if (bCritical) D += D / 2;
	D = D * (100 - Roll) / 100; if (bOwnType) D = (D * Stab + 2047) / 4096;
	D = D * Effect / PLAIN; if (!Effect) return 0;
	if (bBurned) D /= 2;
	return FMath::Max<int64>(1, (D * Final + 2047) / 4096);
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

FBattle::FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed, ECombatWeather Outside) : Wild(W), Dex(D), Party(P), Luck(Seed)
{
	Active = FMath::Max(0, Party.IndexOfByPredicate([](const FMon& M) { return M.Now > 0; }));
	Shows.Add({ EShow::Come, 1, 0, 0, {}, Wild }); Say(Dex.Said[TEXT("appeared")], { Dex.Name(Wild) }); Enter(Active); Open(Outside);
}

FBattle::FBattle(const FDex& D, TArray<FMon>& P, int WithTrainer, int Seed, ECombatWeather Outside) : Trainer(WithTrainer), Others(D.Team(WithTrainer)), Dex(D), Party(P), Luck(Seed)
{
	Active = FMath::Max(0, Party.IndexOfByPredicate([](const FMon& M) { return M.Now > 0; }));
	for (int i = 0; i < Others.Num(); i++) Others[i].Tag = i;
	const FTrainer& T = Dex.Trainers[Trainer]; Say(Dex.Said[TEXT("challenged")], { T.Kind, T.Name }); Next(true); Enter(Active); Open(Outside);
}

void FBattle::Open(ECombatWeather Outside)
{
	for (const FMon& M : Party) Owns.Add(M.Item); Brought = Owns;
	if (Outside != ECombatWeather::Clear) SetWeather(Outside, 0);
	if (bDouble) { for (int W : Paced()) if (!Down(W)) Arrive(W); PushField(); return; }
	const int First = Pace(0) < Pace(1); Arrive(First); Arrive(!First); PushField();
}

void FBattle::Begin() // a turn
{
	Shows.Reset(); FieldSnaps.Reset(); for (int Who : All()) { FVolatile& B = Vol[Who]; B.bFresh = B.bMoved = false; B.Took = B.TookBy = B.Guard = Pending[Who] = B.Joined = 0; B.bRose = B.bSank = B.bCenter = B.bHelped = B.bChorus = false; B.TookFrom = -1; } for (int S : { 0, 1 }) Sides[S].Grief = FMath::Max(0, Sides[S].Grief - 1); bLast = true; bIons = false; Latest = 0;
}

void FBattle::Next(bool bOpening, int Who) // the trainer's next one comes
{
	const FTrainer& T = Boss(Who); TArray<FMon>& Its = Rest(Who); FMon& M = Mon(Who); const int To = Its.IndexOfByPredicate([](const FMon& X) { return X.Now > 0; }); M = Its[FMath::Max(0, To)]; Its.RemoveAt(FMath::Max(0, To)); Clear(Who); bFaintSeen[Who] = false; Turns = 0; Meets(Who);
	Say(Dex.Said[TEXT("sent")], { T.Kind, T.Name, Dex.Name(M) }); Shows.Add({ EShow::Come, Who, 0, MegaForm(Who), {}, M });
	if (!bOpening && !bDouble) { Arrive(1); Fallen(); Settle(); }
}

void FBattle::Say(const FSaid& What, const TArray<FString>& Names)
{
	PushField();
	Shows.Add({ EShow::Say, 0, 0, 0, WithNames(What, Names) });
}

FSaid FBattle::Told(const TCHAR* What, int Who, const FString& Second) { return WithNames(Dex.Both[What][Side(Who)], { Dex.Name(Mon(Who)), Second }); }

void FBattle::Enter(int To, bool bDragged, int Who)
{
	Been.Add(Who ? Active2 : Active); Been.Add(To); Clear(Who); (Who ? Active2 : Active) = To; bFaintSeen[Who] = false; Vol[Who].Toxic = Toxic.Contains(To); for (TSet<int>& F : Fought) F.Add(To); if (!bDragged) Say(Dex.Said[TEXT("go")], { Dex.Name(Mon(Who)) }); Shows.Add({ EShow::Come, Who, To, MegaForm(Who), {}, Mon(Who) });
}

void FBattle::Clear(int Who)
{
	if (const int Held = Carries(Who); Held >= 0) Frees(Held); if (Vol[Who].bLifted) { const int Above = bDouble ? Vol[Who].Bond[ByLift] : Who ^ 1; Vol[Above].Locked = 0; Vol[Above].bReady = false; Shows.Add({ EShow::Hide, Above, 0 }); } Vol[Who] = {};
	for (int W : All(Who)) if (W != Who) { if (By(W, ByBind, Who)) Unbind(W, false); if (By(W, ByLove, Who)) Vol[W].bLoves = false; if (By(W, ByHold, Who)) Vol[W].bHeld = false; } FMemory::Memzero(Stage[Who]); bFlinched[Who] = bLight[Who] = false; PushField();
}

void FBattle::Hurt(int Who, int By) { FMon& M = Mon(Who); if (bDemo && Who) By = FMath::Min(By, M.Now - 1); M.Now = FMath::Max(0, M.Now - By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Restore(int Who, int By) { FMon& M = Mon(Who); M.Now = FMath::Min(Dex.Most(M), M.Now + By); Shows.Add({ EShow::Hp, Who, M.Now }); }
void FBattle::Ill(int Who, EStatus S) { FMon& M = Mon(Who); M.Status = S; Toxic.Remove(Key(Who)); Vol[Who].Toxic = 0; if (S != EStatus::Asleep) M.Sleep = M.SleepFirst = 0; Shows.Add({ EShow::Status, Who, (int)S }); PushField(); }

int FBattle::Pace(int Who)
{
	const EStatus S = Mon(Who).Status; const ECombatWeather W = Weather(); const bool bQuick = S != EStatus::Well && Has(Who, TEXT("Quick Feet")); int V = FDex::Staged(Base(Who, SPEED), Stage[Who][SPEED]);
	if (bLight[Who]) V *= 2; if (Sides[Who].Time[Tailwind]) V *= 2; if (Vol[Who].Slow) V /= 2; if (Sides[Who].Time[Swamp]) V /= 4; if (Land == ELand::Electric && Has(Who, TEXT("Surge Surfer"))) V *= 2;
	if ((W == ECombatWeather::Rain && Any(Who, { TEXT("Swift Swim"), TEXT("Rapid Flow") })) || (W == ECombatWeather::Sun && Has(Who, TEXT("Chlorophyll"))) || (W == ECombatWeather::Sand && Has(Who, TEXT("Sand Rush"))) || (W == ECombatWeather::Hail && Has(Who, TEXT("Slush Rush")))) V *= 2;
	const int I = Item(Who); if (I == 287) V = V * 3 / 2; else if (I == 278 || I == 215 || (I >= 289 && I <= 294)) V /= 2; else if (HeldBy(Who, 274, { TEXT("Ditto") }) && !Vol[Who].Shape) V *= 2; // Choice Scarf; Iron Ball and what trains; Quick Powder
	return bQuick ? V * 3 / 2 : S == EStatus::Paralyzed ? V / 2 : V;
}

int FBattle::Power(int Who, const FMove& V)
{
	const FMon& M = Mon(Who); const FMon& T = Mon(Facing(Who)); const int Most = Dex.Most(M), Its = Dex.Most(T);
	switch (V.Effect)
	{
	case Fx::WeightPower: return WeightPowerAt(Weight(Facing(Who)));
	case Fx::Heavy: return HeavyPowerAt(Weight(Who), Weight(Facing(Who)));
	case Fx::Flail: return FlailPowerAt(M.Now, Most);
	case Fx::ElectroBall: return BallPowerAt(Pace(Who), Pace(Facing(Who)));
	case Fx::Gyro: return FMath::Min(150, 25 * Pace(Facing(Who)) / FMath::Max(1, Pace(Who)) + 1);
	case Fx::TargetHP: return FMath::Max(1, (V.Number == No::HardPress ? 100 : 120) * T.Now / Its);
	case Fx::Roll: return V.Power << (Vol[Who].Streak % 5 + Vol[Who].bCurled);
	case Fx::SpitUp: return FMath::Max(1, 100 * Vol[Who].Stock);
	case Fx::Echo: return V.Power * FMath::Clamp(Echoes, 1, 5);
	case Fx::HighHP: return FMath::Max(1, 150 * M.Now / Most);
	case Fx::TrumpCard: { const FSlot* S = Known(Who, V.Number); const int Left[] = { 200, 80, 60, 50 }; return S && S->PP < 4 ? Left[S->PP] : 40; }
	case Fx::StoredPower: return 20 + 20 * Raised(Who);
	case Fx::Punishment: return FMath::Min(200, 60 + 20 * Raised(Facing(Who)));
	case Fx::HiddenPower: return 60;
	case Fx::Fling: case Fx::NaturalGift: { const FDex::FGood& G = Dex.Goods[Thrown ? Thrown : M.Item]; return FMath::Max(1, V.Effect == Fx::Fling ? G.Weight : G.Gift); }
	case Fx::Return: return FMath::Max(1, Dex.Fond(M) * 10 / 25);
	case Fx::Frustration: return FMath::Max(1, (255 - Dex.Fond(M)) * 10 / 25);
	case Fx::FuryCutter: return V.Power << FMath::Min(2, Vol[Who].Streak);
	case Fx::Round: return V.Power * (Vol[Who].bChorus ? 2 : 1);
	default: return V.Number == No::RageFist ? 50 + 50 * FMath::Min(6, Beaten.FindRef(Key(Who))) : V.Number == No::LastRespects ? 50 + 50 * Faints(Who) : V.Power;
	}
}

int FBattle::Critical(int Who, const FMove& V)
{
	const int In[] = { 24, 8, 2, 1 }; return In[FMath::Clamp(V.CritStage + (Vol[Who].bFocused ? 2 : 0) + Any(Who, { TEXT("Super Luck"), TEXT("Deadeye") }) + (Holds(Who, 232) || Holds(Who, 326)) + 2 * (HeldBy(Who, 259, { TEXT("Farfetch'd") }) || HeldBy(Who, 256, { TEXT("Chansey") })), 0, 3)];
}

int FBattle::Picks(int Who)
{
	const FSlots Its = Slots(Who);
	TArray<int> Can; for (int i = 0; i < Its.Num(); i++) if (Its[i]->PP > 0 && !Barred(Who, Its[i]->Move).Num()) Can.Add(i);
	if ((Trainer || !(Who & 1)) && Can.Num())
	{
		TArray<int> Worths; for (int i : Can) Worths.Add(Worth(Its[i]->Move, Who)); const int Best = FMath::Max(Worths);
		for (int i = Can.Num() - 1; i >= 0; i--) if (Worths[i] < Best) Can.RemoveAt(i);
	}
	return Can.Num() ? Can[Below(Can.Num())] : -1;
}

// The ROM's trainers add up points for each move: notes/chatgpt/trainer-ai.md. shortcut: their bits 0, 1 and 4, not the expert's (2) nor the rare ones; when Gym Leaders come. They don't switch or use items either
int FBattle::Worth(int Move, int Who)
{
	const int Foe = Facing(Who); const FMon& T = Mon(Foe); const FMon& M = Mon(Who); const int AI = Boss(Who).AI | (Dex.bHard ? 0x107 : 0); int R = Made(Dex.Moves[Move]) ? 100 : 80;
	if (Dex.Moves[Move].Effect == Fx::Copycat)
	{
		if (!Copyable(LastMove)) return 90; // the other one may still go first
		Move = LastMove; // the copied move uses Copycat's place in the turn
	}
	const FMove Used = Shaped(Who, Move);
	TGuardValue<int> Moving(Mover, Who);
	TGuardValue<bool> Piercing(bPierces, Pierces(Who, Used));
	TGuardValue<int> Acting(Vol[Who].Acts, Vol[Who].Acts + 1);
	constexpr int Ineffective = -1;
	if (Used.AtFoe() && Blocks(Who, Used, true)) return Ineffective;
	if ((Used.AtFoe() || Used.Target == 11) && Used.Flags & BOUNCES && Guards(Foe, { TEXT("Magic Bounce") })) return Ineffective;
	if (Used.Effect != Fx::SuckerPunch && Fails(Who, Used)) return Ineffective;
	if ((Used.Category || Used.Effect == Fx::Paralyze) && !HitType(Who, Used)) return Ineffective;
	if (Used.Category > 0)
	{
		const auto Guess = [&](const FMove& V)
		{
			if (!V.Category || !Made(V)) return 0;
			TGuardValue<bool> PiercingGuess(bPierces, Pierces(Who, V));
			if (V.AtFoe() && Blocks(Who, V, true)) return 0;
			const int E = HitType(Who, V), Set = V.Effect == Fx::OneHit ? 0 : Fixed(Who, V), P = Power(Who, V); return !E ? 0 : Set >= 0 ? Set : Blow(Who, V, Scale(P, Might(Who, V, P)), false, 8, E);
		};
		const int Mine = Guess(Used); int Best = 0; for (const FSlot* S : Slots(Who)) if (S->PP > 0) Best = FMath::Max(Best, Guess(Shaped(Who, S->Move)));
		if (AI & 1 && Used.Effect != Fx::SuckerPunch && Used.Effect != Fx::Counter && Used.Effect != Fx::MirrorCoat && Used.Effect != Fx::MetalBurst && !Fixed(Who, Used)) R -= 10;
		if (AI & 2) R += Mine >= T.Now ? (Used.Priority > 0 ? 6 : 4) : Mine < Best ? -1 : 0;
		if (AI & 16 && !Turns) R++;
		return R;
	}
	if (Used.Quality == 1)
	{
		if (Used.Condition == CONFUSION && !CanConfuse(Foe)) return Ineffective;
		if (Used.Condition > int(EStatus::Well) && Used.Condition <= int(EStatus::Poisoned) && !CanAfflict(Foe, EStatus(Used.Condition), Who)) return Ineffective;
	}
	if (Used.Quality == 3 && Used.OnSelf() && Full(Who)) return Ineffective;
	if (Used.Effect == Fx::Splash || (!bDouble && Used.Effect == Fx::HelpingHand)) return Ineffective;
	if (Used.Quality == 2 && Used.Changes.Num())
	{
		const int Target = Used.OnSelf() ? Who : Foe, Sign = Guards(Target, { TEXT("Contrary") }) ? -1 : 1;
		if (!Used.Changes.ContainsByPredicate([&](const FMove::FChange& C)
		{
			const int Direction = FMath::Sign(C.Stages) * Sign;
			if (!Direction) return false;
			if (C.Stat <= EVASION) return Stage[Target][C.Stat] * Direction < 6;
			for (int Stat = ATTACK; Stat <= SPEED; ++Stat) if (Stage[Target][Stat] * Direction < 6) return true;
			return false;
		})) return Ineffective;
	}
	switch (Used.Effect)
	{
	case Fx::FocusEnergy:
		if (Vol[Who].bFocused) return Ineffective;
		if (AI & 1 && !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.PP > 0 && Dex.Moves[S.Move].Category > 0 && Made(Dex.Moves[S.Move]); })) R -= 10;
		break;
	case Fx::LeechSeed: if (Vol[Foe].bSeeded || KindsType(Foe, 11)) return Ineffective; break;
	case Fx::Yawn: if (!CanYawn(Foe)) return Ineffective; break;
	case Fx::Foresight:
		if (Vol[Foe].bSeen) return Ineffective;
		if (AI & 1 && !KindsType(Foe, 7) && Stage[Foe][EVASION] <= 0) R -= 10;
		break;
	case Fx::Spite: if (!Spited(Foe)) return Ineffective; break;
	case Fx::HealBell: if (M.Status == EStatus::Well && !Rest(Who).ContainsByPredicate([](const FMon& X) { return X.Status != EStatus::Well; })) return Ineffective; break;
	case Fx::MudSport: case Fx::WaterSport: if (Sports() & SportBit(Used.Effect)) return Ineffective; break;
	}
	if (AI & 16) for (int Of : { 2, 4 }) if (T.Now * Of <= Dex.Most(T) && Below(2)) R++;
	return R;
}

bool FBattle::Made(const FMove& V)
{
	const bool bPlain = V.Quality == 0 || V.Quality == 4 || (V.Quality >= 6 && V.Quality <= 8);
	const int Charged[] = { Fx::WindUp, Fx::SkyAttack, Fx::WindUpBoost, Fx::Solar, Fx::Geomancy, Fx::FreezeShock, Fx::IceBurn, Fx::Fly, Fx::Bounce, Fx::Dig, Fx::Dive, Fx::Vanish, Fx::SkyDrop }, Own[] = { Fx::FocusEnergy, Fx::Splash, Fx::Copycat, Fx::HelpingHand, Fx::LeechSeed, Fx::Yawn, Fx::Foresight, Fx::Spite, Fx::HealBell, Fx::MudSport, Fx::WaterSport,
		Fx::RainDance, Fx::SunnyDay, Fx::Sandstorm, Fx::Hail, Fx::Reflect, Fx::LightScreen, Fx::Mist, Fx::Safeguard, Fx::Tailwind, Fx::LuckyChant, Fx::Spikes, Fx::ToxicSpikes, Fx::Rocks, Fx::Defog, Fx::Haze, Fx::WeatherHeal, Fx::Rest, Fx::BellyDrum, Fx::ShellSmash, Fx::Refresh, Fx::HealPulse, Fx::Nightmare, Fx::Curse,
		Fx::Ingrain, Fx::AquaRing, Fx::MagnetRise, Fx::Attract, Fx::Trap, Fx::Charge, Fx::Memento, Fx::PainSplit, Fx::PsychUp, Fx::HeartSwap, Fx::PowerSwap, Fx::GuardSwap, Fx::Soak, Fx::ReflectType, Fx::GastroAcid, Fx::WorrySeed, Fx::SimpleBeam, Fx::Entrainment, Fx::RolePlay, Fx::SkillSwap,
		Fx::Substitute, Fx::Disable, Fx::Encore, Fx::LockOn, Fx::DestinyBond, Fx::Guard, Fx::Perish, Fx::Endure, Fx::Torment, Fx::Taunt, Fx::Wish, Fx::MagicCoat, Fx::Imprison, Fx::Grudge, Fx::Snatch, Fx::Embargo, Fx::HealBlock, Fx::WideGuard, Fx::QuickGuard, Fx::Phaze, Fx::Escape, Fx::BatonPass, Fx::HealingWish, Fx::LunarDance,
		Fx::MirrorMove, Fx::Transform, Fx::Mimic, Fx::Metronome, Fx::Sketch, Fx::SleepTalk, Fx::Assist, Fx::MeFirst, Fx::Trick, Fx::Recycle, Fx::Bestow, Fx::Gravity, Fx::TrickRoom, Fx::WonderRoom, Fx::Terrain, Fx::Conversion, Fx::Conversion2, Fx::Stockpile, Fx::NaturePower, Fx::Camouflage, Fx::MiracleEye, Fx::Acupressure, Fx::PsychoShift, Fx::PowerTrick, Fx::GuardSplit, Fx::PowerSplit, Fx::Telekinesis, Fx::FollowMe, Fx::AfterYou, Fx::AllySwitch, Fx::Quash },
		Hits[] = { Fx::WeightPower, Fx::Flail, Fx::ElectroBall, Fx::Heavy, Fx::Gyro, Fx::TargetHP, Fx::HighHP, Fx::TrumpCard, Fx::StoredPower, Fx::Punishment, Fx::HiddenPower, Fx::Return, Fx::Frustration, Fx::Fixed20, Fx::Fixed40, Fx::ByLevel, Fx::Psywave, Fx::Halve, Fx::Endeavor, Fx::FinalGambit, Fx::Counter, Fx::MirrorCoat, Fx::MetalBurst, Fx::OneHit, Fx::Magnitude, Fx::Delayed, Fx::Bide, Fx::Fling, Fx::NaturalGift, Fx::Present, Fx::BeatUp, Fx::SpitUp, Fx::Chatter, Fx::SmackDown };
	if (V.Flags & 2 && !OneOf(V.Effect, Charged)) return false;
	if (V.Number == No::Struggle) return true;
	if (V.Category > 0)
		return OneOf(V.Effect, Hits) || (bPlain && V.Power >= 2 && (V.Condition <= 5 || (V.Quality == 4 && (V.Condition == CONFUSION || V.Condition == BINDING) && V.Chance > 0) || V.Number == No::DireClaw || V.Effect == Fx::AnyStatus));
	if (OneOf(V.Effect, Own) || V.Number == No::JungleHealing || V.Number == No::StrengthSap) return true;
	if (V.Condition == CONFUSION) return V.Quality == 1 || V.Quality == 5;
	return V.Condition <= 5 && V.Quality >= 1 && V.Quality <= 3;
}

int FBattle::Blow(int Who, const FMove& V, int Power, bool bCritical, int Roll, int Effect)
{
	const ECombatWeather W = Weather(); const bool bWet = V.Type == 10, bSun = W == ECombatWeather::Sun, bOwn = V.Number != STRUGGLE && KindsType(Who, V.Type);
	const int Wet = (bWet || V.Type == 9) && (bSun || W == ECombatWeather::Rain) ? (bWet != bSun || V.Number == No::HydroSteam ? 6144 : 2048) : 4096;
	return FDex::Damage(Mon(Who).Level, Power, Attack(Who, V, bCritical), Guard(Who, V, bCritical), bCritical, Roll, bOwn, Effect,
		V.Category == 1 && Mon(Who).Status == EStatus::Burned && V.Effect != Fx::Facade && !Has(Who, TEXT("Guts")), Wet, Has(Who, TEXT("Adaptability")) ? 8192 : 6144, Final(Who, V, bCritical, Effect), bSpread ? 3072 : 4096);
}

int FBattle::Hurry(int Who)
{
	const int P = Urgency(Who, Pending[Who]); if (Holds(Who, 279) || Holds(Who, 316)) return P - 2; // Lagging Tail, Full Incense
	if (Pending[Who] && Holds(Who, 217) && !Below(5)) { Both(TEXT("hurries"), Who, Dex.Items[217]); return P + 5; } if (P >= 10 || Berry(Who) != CUSTAP || Mon(Who).Now * (Has(Who, TEXT("Gluttony")) ? 2 : 4) > Dex.Most(Mon(Who))) return P;
	Both(TEXT("hurries"), Who, Dex.Items[Item(Who)]); Spend(Who); Eaten(Who); return P + 5;
}

void FBattle::Fight(int Slot, bool bMega)
{
	if (End != EEnd::No || bMustSwitch || bOffers) return;
	Begin(); bLast = false; const int His = Picks(); Megas(2 | int(bMega)); const auto Move = [&](int Who, int S) { return Vol[Who].bRest || Vol[Who].bLifted ? 0 : Vol[Who].Locked ? Vol[Who].Locked : S < 0 ? STRUGGLE : Slots(Who)[S]->Move; };
	Pending[0] = Move(0, Slot); Pending[1] = Move(1, His);
	const int Mine = Hurry(0), Its = Hurry(1), A = Pace(0), B = Pace(1); const int First = Mine != Its ? Mine < Its : A != B ? (A < B) != (Rooms[Twisted] > 0) : Below(2);
	for (int Who : { First, int(!First) }) if (Dex.Moves[Pending[Who]].Effect == Fx::FocusPunch && Mon(Who).Status != EStatus::Asleep && Mon(Who).Status != EStatus::Frozen) Both(TEXT("focus"), Who);
	NextUp = !First; NextSlot = First ? Slot : His; Use(First, First ? His : Slot); Resume();
}

void FBattle::Use(int Who, int Slot)
{
	FMon& M = Mon(Who); FVolatile& B = Vol[Who]; ON_SCOPE_EXIT { Vol[Who].bMoved = true; }; Pending[Who] = 0; if (B.bLifted) return; const int To = Chosen[Who]; TGuardValue<int> Faces(Pair, Who * 4 + (To >= 0 && To != Who && !Down(To) ? To : !Down(Who ^ 1) || !bDouble ? Who ^ 1 : Who ^ 3)); B.Acts++; B.bExposed = false; bool bWell = false;
	ON_SCOPE_EXIT { Vol[Who].bFlopped = !bWell; if (const int Held = Carries(Who); Held >= 0 && !Vol[Who].bReady) Frees(Held); };
	const int Biding = B.Biding; B.Biding = 0; if (Away(Who) != EAway::Here) Shows.Add({ EShow::Hide, Who, 0 });
	const int Locked = B.Locked, Rage = B.Rage, Streak = B.Streak; const bool bReady = B.bReady; B.Locked = B.Rage = B.Streak = 0; B.bReady = B.bBond = B.bGrudge = B.bRages = false; // whatever keeps it from moving ends these
	if (B.bRest) { B.bRest = false; bWell = true; return Both(TEXT("recharges"), Who); }
	if (!Locked && B.Encored) Slot = Slots(Who).IndexOfByPredicate([&](const FSlot* S) { return S->Move == B.Encored; }); // also when it had chosen another
	const int Number = Locked ? Locked : Slot < 0 ? STRUGGLE : Slots(Who)[Slot]->Move;
	if (M.Status == EStatus::Asleep)
	{
		M.Sleep -= Has(Who, TEXT("Early Bird")) ? 2 : 1; if (M.Sleep <= 0) { Ill(Who, EStatus::Well); Both(TEXT("woke"), Who); }
		else { Both(TEXT("sleeping"), Who); if (Dex.Moves[Number].Effect != Fx::Snore && Dex.Moves[Number].Effect != Fx::SleepTalk) return; }
	}
	if (M.Status == EStatus::Frozen)
	{
		const bool bMelts = Dex.Moves[Number].Flags & THAWS; if (!bMelts && Below(5)) return Both(TEXT("ice"), Who);
		Ill(Who, EStatus::Well); Both(bMelts ? TEXT("melted") : TEXT("thawed"), Who, Dex.Moves[Number].Name);
	}
	if (Has(Who, TEXT("Truant"))) { B.bLoafs = !B.bLoafs; if (!B.bLoafs) { Tell(Who); return Both(TEXT("loafs"), Who); } }
	if (bFlinched[Who] && !Has(Who, TEXT("Inner Focus"))) { Both(TEXT("flinched"), Who); if (Has(Who, TEXT("Steadfast"))) { Tell(Who); Change(Who, SPEED, 1, false, true); } return; }
	if (Dex.Moves[Number].Effect == Fx::FocusPunch && B.Took) return Both(TEXT("lost_focus"), Who);
	if (const FSaid No = Barred(Who, Number, true); No.Num()) return Say(No);
	if (B.Confused)
	{
		if (!--B.Confused) Both(TEXT("snapped"), Who);
		else
		{
			Both(TEXT("confusion"), Who);
			if (Below(100) < 33)
			{
				Say(Dex.Said[TEXT("selfhit")]); Shows.Add({ EShow::Hit, Who, PLAIN });
				int By = FDex::Damage(M.Level, 40, FDex::Staged(Base(Who, ATTACK), Stage[Who][ATTACK]), FDex::Staged(Base(Who, DEFENSE), Stage[Who][DEFENSE]), false, Below(16), false, PLAIN, false);
				const bool bSturdy = By >= M.Now && M.Now == Dex.Most(M) && Has(Who, TEXT("Sturdy"));
				const bool bSash = !bSturdy && By >= M.Now && M.Now == Dex.Most(M) && Holds(Who, FOCUS_SASH);
				Hurt(Who, bSturdy || bSash ? M.Now - 1 : By);
				if (bSturdy) Both(TEXT("endured"), Who);
				if (bSash) { Both(TEXT("hung_on"), Who, Dex.Items[M.Item]); Spend(Who); }
				if (M.Now > 0) Eat(Who); return;
			}
		}
	}
	if (B.bLoves) { Both(TEXT("loves"), Who, Dex.Name(Mon(bDouble ? B.Bond[ByLove] : Who ^ 1))); if (Below(2)) return Both(TEXT("love_stops"), Who); }
	if (M.Status == EStatus::Paralyzed && Below(4) == 0) return Both(TEXT("numb"), Who);
	if (Slot >= 0 && !Locked) { int& PP = Slots(Who)[Slot]->PP; if (PP == 0) return Say(Dex.Said[TEXT("empty")]); int By = 1; if (const FMove& V = Dex.Moves[Number]; V.AtFoe()) for (int W : Foes(Who)) By += (!bDouble || V.Target == 4 || V.Target == 5 || W == Facing(Who)) && Has(W, TEXT("Pressure")); PP = FMath::Max(0, PP - By); if (!Choice(Who)) B.Choice = Number; }
	B.Rage = Rage; B.bReady = bReady; B.Biding = Biding; if (Number == B.Last) B.Streak = Streak; B.Last = Number; B.Did.AddUnique(Number); if (Dex.Moves[Number].Effect != Fx::Guard && Dex.Moves[Number].Effect != Fx::Endure && Dex.Moves[Number].Effect != Fx::WideGuard && Dex.Moves[Number].Effect != Fx::QuickGuard) B.Row = 0; const bool bKeen = B.bKeen; const int At = Shows.Num(); const FSaid Flops[] = { Dex.Said[TEXT("failed")], Told(TEXT("avoided"), Facing(Who)), Told(TEXT("unaffected"), Facing(Who)) }; Execute(Who, Number);
	bWell = true; for (int i = At; i < Shows.Num(); i++) for (const FSaid& F : Flops) if (Shows[i].What == EShow::Say && Shows[i].Pages == F) bWell = false;
	 if (bKeen) Vol[Who].bKeen = false; Eat(Who); for (int W : All(Who)) Tends(W);
}

bool FBattle::Copyable(int Number) const
{
	if (!Number || !Made(Dex.Moves[Number])) return false; // only effects this battle can execute
	// The Generation V exclusions are move IDs; in this generation Roar and Whirlwind can be copied.
	for (int N : { 68, 102, 118, 119, 144, 165, 166, 168, 182, 194, 197, 203, 214, 243, 264, 266, 270, 271, 274, 289, 343, 364, 382, 383, 415, 448, 476, 509, 516, 525 }) if (Number == N) return false;
	return true;
}

void FBattle::Execute(int Who, int Number, bool bBounced)
{
	const int Previous = LastMove; LastMove = Number;
	FMon& M = Mon(Who); FVolatile& B = Vol[Who]; FMove V = Shaped(Who, Number); const ECombatWeather W = Weather(); FSpots To = Aims(Who, V); const int Foe = To[0]; TGuardValue<int> Faces(Pair, Who * 4 + Foe);
	TGuardValue<int> Moving(Mover, Who); TGuardValue<bool> Piercing(bPierces, Pierces(Who, V));
	if (!bBounced) Say(Dex.Used[Number][Side(Who)], { Dex.Name(M) }); if (bDrawn) { bDrawn = false; Tell(Foe); Both(TEXT("took_attack"), Foe); }
	if (Number == No::DragonDarts && To.Num() > 1) V.MinHits = V.MaxHits = 1;
	if (!Made(V)) return Say({ TEXT("(This move is not made yet.)") });
	const auto Fail = [&] { Say(Dex.Said[TEXT("failed")]); };
	if (V.Flags & 0x20 && !bBounced) for (int Its : All(Who)) if (Its != Who && !Down(Its) && Vol[Its].Guard == No::Snatch) { TGuardValue<int> Snatches(Pair, Its * 4 + Who); Vol[Its].Guard = 0; Duo(TEXT("snatched"), Its); return Execute(Its, Number, true); }
	if (bDouble && Joins(Who, V)) return;
	TGuardValue<int> Before(Prior, Latest); Latest = Number; if (V.Effect == Fx::Echo && !bEchoed) { bEchoed = true; Echoes++; }
	const bool bReady = B.bReady; B.bReady = false; if (V.Effect == Fx::SkyDrop && !bReady) return Lifts(Who, V);
	if (V.Flags & 2 && !bReady)
	{
		const struct { int Move; const TCHAR* Words; } Gathers[] = { { 13, TEXT("whirlwind") }, { 76, TEXT("took_light") }, { 669, TEXT("took_light") }, { 130, TEXT("tucked") }, { 143, TEXT("harsh_light") }, { 553, TEXT("freezing_light") }, { 554, TEXT("freezing_air") }, { 601, TEXT("power") }, { No::MeteorBeam, TEXT("space") }, { No::ElectroShot, TEXT("electricity") },
			{ 19, TEXT("flew") }, { 91, TEXT("burrowed") }, { 291, TEXT("dived") }, { 340, TEXT("sprang") }, { 467, TEXT("vanished") }, { 566, TEXT("vanished") } };
		for (const auto& G : Gathers) if (G.Move == Number) Both(G.Words, Who);
		if (V.Effect == Fx::WindUpBoost) Change(Who, Number == 130 ? DEFENSE : SPATTACK, 1, false, true);
		if (!(V.Effect == Fx::Solar && W == ECombatWeather::Sun) && !(Number == No::ElectroShot && W == ECombatWeather::Rain))
		{
			if (!HoldsNamed(Who, TEXT("Power Herb"))) { B.Locked = Number; B.bReady = true; if (Away(Who) != EAway::Here) Shows.Add({ EShow::Hide, Who, 1 }); return; }
			Both(TEXT("charged"), Who, Dex.Items[M.Item]); Spend(Who);
		}
	}
	if (V.Effect == Fx::Bide)
	{
		if (!B.Biding) { B.Biding = 3; B.Stored = 0; }
		if (--B.Biding) { B.Locked = Number; return Both(TEXT("stores"), Who); }
		Both(TEXT("unleashes"), Who); V.Target = 0;
	}
	if (Any(Who, { TEXT("Protean"), TEXT("Libero") }) && !B.bShifted && Number != STRUGGLE && (Types(Who)[0] != V.Type || Types(Who)[1] != V.Type)) { B.bShifted = true; B.Types[0] = B.Types[1] = V.Type; Tell(Who); Both(TEXT("type"), Who, Dex.Types[V.Type]); }
	const bool bBursts = V.Effect == Fx::Explode; if (bBursts || Number == No::MindBlown) for (int Its : All(Who)) if (Its == Who ? Has(Its, TEXT("Damp")) : (!bDouble || !Down(Its)) && Guards(Its, { TEXT("Damp") })) { Tell(Its); return Both(TEXT("cannot_use"), Who, V.Name); }
	if (Down(Foe) && V.AtFoe()) return Fail();
	if (To.Num() > 1) To.RemoveAll([&](int Its) { TGuardValue<int> Now(Pair, Who * 4 + Its); return Fails(Who, V); }); else if (Fails(Who, V)) return Fail();
	if (!To.Num()) return Fail();
	TGuardValue<int> Throws(Thrown, V.Effect == Fx::Fling || V.Effect == Fx::NaturalGift ? M.Item : 0); if (Thrown) { if (V.Effect == Fx::Fling) Both(TEXT("flung"), Who, Dex.Items[Thrown]); Spend(Who); }
	Shows.Add({ EShow::Act, Who, V.Type, V.Category }); Shows.Last().Move = Number;
	if (Number == No::FickleBeam && Below(100) < 30) { V.Power *= 2; Both(TEXT("all_out"), Who); }
	ON_SCOPE_EXIT { if (V.Effect == Fx::SpitUp) Unstock(Who); if (!Down(Who) && (bBursts || V.Effect == Fx::FinalGambit)) Hurt(Who, M.Now); else if (!Down(Who) && (Number == No::MindBlown || Number == No::SteelBeam || Number == No::Chloroblast) && !Has(Who, TEXT("Magic Guard"))) { Hurt(Who, (Dex.Most(M) + 1) / 2); if (!Down(Who)) Eat(Who); } };
	if (V.Effect == Fx::Delayed) { FSpot& S = Spots[Foe]; S.HitIn = 3; S.HitMove = Number; S.HitKey = Key(Who); S.Seer = M; if (const int Form = MegaForm(Who)) S.Seer.Index = Form; return Both(Number == No::DoomDesire ? TEXT("doom") : TEXT("foresaw"), Who); }
	TGuardValue<bool> Spreads(bSpread, To.Num() > 1 && Number != No::DragonDarts), More(bMore, false); TGuardValue<int> Gems(Jewel, 0), Lands(Landed, 0);
	for (int i = 0; i < To.Num() && (!i || !Down(Who)); i++) { bMore = i + 1 < To.Num(); TGuardValue<int> Now(Pair, Who * 4 + To[i]); Reach(Who, V, Number, Previous, bBounced); }
	if (To.Num() > 1) Pays(Who, V); // the last of them may have dodged
	if (B.Joined && bDouble) Joined(Who, V);
}

void FBattle::Reach(int Who, const FMove& V, int Number, int Previous, bool bBounced) // the move at one of those it is aimed at
{
	const int Foe = Facing(Who); FMon& M = Mon(Who); FVolatile& B = Vol[Who]; const ECombatWeather W = Weather(); const auto Fail = [&] { Say(Dex.Said[TEXT("failed")]); };
	if (V.AtFoe() || V.Target == 11)
	{
		const int Back = V.Flags & BOUNCES && !bBounced && bDouble && V.Target == 11 && !(Vol[Foe].Guard == No::MagicCoat || Guards(Foe, { TEXT("Magic Bounce") })) && Mate(Foe) >= 0 ? Mate(Foe) : Foe; // what is strewn on the ground can be thrown back by either
		if (V.AtFoe() && Away(Foe) != EAway::Here && !Reaches(Who, V)) { Dodges(Foe); B.Streak = 0; if (V.Effect == Fx::Crash) Crash(Who); return; }
		if (V.AtFoe() && Shuts(Who, V)) { B.Streak = 0; if (V.Effect == Fx::Crash) Crash(Who); return; }
		if (V.Flags & BOUNCES && !bBounced && Vol[Back].Guard == No::MagicCoat) { TGuardValue<int> Returns(Chosen[Back], Who); Both(TEXT("coat_back"), Back, V.Name); return Execute(Back, Number, true); }
		if (V.Flags & BOUNCES && !bBounced && Guards(Back, { TEXT("Magic Bounce") })) { TGuardValue<int> Returns(Chosen[Back], Who); Tell(Back); Both(TEXT("bounced"), Who, V.Name); return Execute(Back, Number, true); }
		if (V.AtFoe() && Blocks(Who, V)) { if (V.Effect == Fx::Crash) Crash(Who); return; }
		if (V.AtFoe() && !V.Category && Covers(Who, V)) return Fail();
		const int Chance = Aim(Who, V); if (V.AtFoe() && V.Effect != Fx::OneHit && Chance <= 100 && Below(100) >= Chance) { Dodges(Foe); B.Streak = 0; if (V.Effect == Fx::Crash) Crash(Who); return; }
	}
	if (V.Category > 0) return Strike(Who, V, Number);
	if (Together(Who, V) || Special(Who, V)) return;
	switch (V.Effect)
	{
	case Fx::Splash: Note(Who, 73); return Say(Dex.Said[TEXT("nothing")]);
	case Fx::Copycat: if (!Copyable(Previous)) return Fail(); return Execute(Who, Previous);
	case Fx::Metronome: case Fx::MirrorMove: case Fx::SleepTalk: case Fx::Assist: case Fx::MeFirst:
	{
		const int Next = Called(Who, V); if (!Next) return Fail(); if (V.Effect == Fx::Metronome) Say(Dex.Said[TEXT("waggles")], { Dex.Moves[Next].Name });
		TGuardValue<bool> Ahead(bAhead, V.Effect == Fx::MeFirst); return Execute(Who, Next);
	}
	case Fx::NaturePower: { const int Next = Around()[0]; Say(Dex.Said[TEXT("turned_into")], { Dex.Moves[Next].Name }); return Execute(Who, Next); }
	case Fx::FocusEnergy: if (B.bFocused) return Fail(); B.bFocused = true; return Both(TEXT("focus"), Who);
	case Fx::LeechSeed:
		if (KindsType(Foe, 11)) return Both(TEXT("unaffected"), Foe);
		if (Vol[Foe].bSeeded) return Fail();
		Vol[Foe].bSeeded = true; Vol[Foe].Bond[BySeed] = Who; return Both(TEXT("seeded"), Foe);
	case Fx::Foresight:
		if (Vol[Foe].bSeen) return Fail();
		Vol[Foe].bSeen = true; return Both(TEXT("identified"), Foe);
	case Fx::Yawn:
		if (!CanYawn(Foe)) return Fail();
		Vol[Foe].Drowsy = V.MaxTurns; return Both(TEXT("drowsy"), Foe);
	case Fx::Spite:
		if (FSlot* S = Spited(Foe))
		{
			const int By = FMath::Min(4, S->PP); S->PP -= By;
			Say(Dex.Both[TEXT("spite")][Side(Foe)], { Dex.Name(Mon(Foe)), Dex.Moves[S->Move].Name, FString::FromInt(By) });
			return Eat(Foe);
		}
		return Fail();
	case Fx::HealBell:
	{
		Say(Dex.Said[Number == 312 ? TEXT("aroma") : TEXT("bell")]); const auto Cure = [&](FMon& P, bool bActive)
		{
			if (P.Status == EStatus::Well) return;
			const TCHAR* Words[] = { TEXT(""), TEXT("cured_numb"), TEXT("woke"), TEXT("thawed"), TEXT("cured_burn"), TEXT("cured_poison") };
			const EStatus Was = P.Status; P.Sleep = P.SleepFirst = 0; if (bActive) Ill(Who, EStatus::Well); else P.Status = EStatus::Well;
			Say(Dex.Both[Words[(int)Was]][Side(Who)], { Dex.Name(P) });
		};
		Cure(M, true); for (FMon& P : Rest(Who)) if (&P != &M) Cure(P, false); if (const int With = Mate(Who); With >= 0) { if (Member(With) < 0) Cure(Mon(With), false); Ill(With, EStatus::Well); } if (!Who && !bDouble) Toxic.Reset(); if (bDouble && Member(Who) >= 0) for (int i = 0; i < Party.Num(); i++) Toxic.Remove(i); return; // only the player's can be badly poisoned and wait
	}
	case Fx::MudSport: case Fx::WaterSport:
		if (Sports() & SportBit(V.Effect)) return Fail();
		B.Sports |= SportBit(V.Effect); return Say(Dex.Said[V.Effect == Fx::MudSport ? TEXT("mud_sport") : TEXT("water_sport")]);
	}
	if (V.Quality == 1)
	{
		if (V.Condition == CONFUSION) Confuse(Foe, V, true);
		else if (V.Effect == Fx::Paralyze && !HitType(Who, V)) Both(TEXT("unaffected"), Foe);
		else if (!Afflict(Foe, V.Condition, Who, V.MinTurns == 15)) { if (LandKeeps(Foe, EStatus(V.Condition))) Both(Land == ELand::Misty ? TEXT("misty_safe") : TEXT("electric_safe"), Foe); else if (V.Condition == (int)EStatus::Asleep && Roars()) Both(TEXT("uproar_keeps"), Foe); else Fail(); }
		return;
	}
	if (const int With = V.Number == No::LifeDew ? Mate(Who) : -1; With >= 0 && !Sated(With)) { Restore(With, FMath::Max(1, Part(With, 4))); Both(TEXT("restored"), With); if (Sated(Who)) return; }
	if (V.Quality == 3) { if (Sated(Who)) return Fail(); Restore(Who, FMath::Max(1, Dex.Most(M) * V.Heal / 100)); return Both(TEXT("restored"), Who); }
	for (const auto& C : V.Changes) Change(V.OnSelf() ? Who : Foe, C.Stat, C.Stages * (V.Effect == Fx::Growth && W == ECombatWeather::Sun ? 2 : 1), !V.OnSelf(), true);
	if (V.Quality == 5 && V.Condition == CONFUSION) Confuse(Foe, V, true);
}

void FBattle::Crash(int Who)
{
	Both(TEXT("crash"), Who); if (Has(Who, TEXT("Magic Guard"))) return;
	Hurt(Who, FMath::Max(1, Dex.Most(Mon(Who)) / 2)); if (Mon(Who).Now > 0) Eat(Who);
}

void FBattle::Strike(int Who, const FMove& V, int Number)
{
	FMon& M = Mon(Who); const int Foe = Facing(Who); FMon& T = Mon(Foe); FVolatile& B = Vol[Who]; const bool bStruggle = Number == STRUGGLE; FSideField& Its = Sides[Foe];
	if (bStruggle) Note(Who, 74); const int Sort = bStruggle ? PLAIN : HitType(Who, V); if (!Sort || (V.Effect == Fx::OneHit && (Guards(Foe, { TEXT("Sturdy") }) || (Number == No::SheerCold && KindsType(Foe, 14))))) { Note(Who, 75); Both(TEXT("unaffected"), Foe); B.Streak = 0; if (V.Effect == Fx::Crash) Crash(Who); return; }
	if (V.Effect == Fx::Present && !V.Power) { if (Sated(Foe)) return Say(Dex.Said[TEXT("failed")]); Restore(Foe, Part(Foe, 4)); return Both(TEXT("restored"), Foe); }
	TArray<int> Gang; if (V.Effect == Fx::BeatUp) { Gang = { M.Index }; for (int i : Reserve(Who)) { const FMon& X = Rest(Who)[i]; if (X.Status == EStatus::Well) Gang.Add(X.Index); } }
	if (Number == No::SpectralThief && Raised(Foe)) { for (int S = ATTACK; S <= EVASION; S++) if (int& Up = Stage[Foe][S]; Up > 0) { Stage[Who][S] = FMath::Min(6, Stage[Who][S] + Up); Up = 0; } Shows.Add({ EShow::Stat, Who, 1 }); Both(TEXT("stole_stages"), Who); }
	const int Set = Fixed(Who, V), Effect = Set < 0 ? Sort : PLAIN; if (!Set || (V.Effect == Fx::OneHit && T.Level > M.Level)) return Say(Dex.Said[TEXT("failed")]);
	if (V.Effect == Fx::OneHit && Below(100) >= Aim(Who, V)) return Dodges(Foe);
	if (V.Effect == Fx::BrickBreak) for (ESide S : { Reflect, LightScreen, AuroraVeil }) if (Its.Time[S]) { Its.Time[S] = 0; Both(S == Reflect ? TEXT("no_reflect") : S == LightScreen ? TEXT("no_light_screen") : TEXT("no_aurora"), Foe); }
	if (V.Effect == Fx::Magnitude) Say(Dex.Said[FString::Printf(TEXT("magnitude%d"), V.Power > 110 ? 10 : 4 + V.Power / 20)]);
	if (Set < 0 && !bStruggle) Shines(Who, V);
	const int Solo[] = { Fx::OneHit, Fx::Fling, Fx::Explode, Fx::FinalGambit, Fx::Roll, Fx::Endeavor, Fx::Fly, Fx::Bounce, Fx::Dig, Fx::Dive, Fx::Vanish, Fx::SkyDrop, Fx::Solar, Fx::WindUp, Fx::WindUpBoost, Fx::SkyAttack, Fx::FreezeShock, Fx::IceBurn };
	const bool bBond = V.MaxHits < 2 && !bSpread && !Gang.Num() && !OneOf(V.Effect, Solo) && V.Number != No::MindBlown && Has(Who, TEXT("Parental Bond"));
	const int Began = T.Now; const int Many = Below(100), Times = bBond ? 2 : Gang.Num() ? Gang.Num() : V.MaxHits < 2 ? 1 : V.MinHits == V.MaxHits || Has(Who, TEXT("Skill Link")) ? V.MaxHits : Many < 35 ? 2 : Many < 70 ? 3 : Many < 85 ? 4 : 5; int Hits = 0, All = 0; bool bOnDoll = false;
	const bool bSafe = Sides[Foe].Time[LuckyChant] || Guards(Foe, { TEXT("Battle Armor"), TEXT("Shell Armor") }), bCruel = T.Status == EStatus::Poisoned && Has(Who, TEXT("Merciless")); const EStatus Was = T.Status;
	while (Hits < Times && T.Now > 0 && M.Now > 0)
	{
		if (Hits && (V.Effect == Fx::TripleKick || Number == No::PopulationBomb) && !Has(Who, TEXT("Skill Link")) && Below(100) >= Aim(Who, V)) break; // each of its kicks can miss
		const int Base = (Gang.Num() ? 5 + Dex.Kinds[Gang[Hits]].Stats[ATTACK] / 10 : Power(Who, V)) * (V.Effect == Fx::TripleKick ? Hits + 1 : 1); const bool bCritical = Set < 0 && !bSafe && (bCruel || Below(Critical(Who, V)) == 0);
		int By = Set > 0 ? Set : Blow(Who, V, FMath::Max(1, Scale(Base, Might(Who, V, Base))), bCritical, Below(16), Effect); if (bBond && Hits && Set < 0) By = FMath::Max(1, By / 4); bOnDoll = Covers(Who, V); const bool bSoft = Set < 0 && !bOnDoll && Softens(Foe, V, Effect);
		if (bOnDoll)
		{
			int& Doll = Vol[Foe].Doll; By = FMath::Min(By, Doll); Doll -= By; Hits++; All += By; Shows.Add({ EShow::Hit, Foe, Effect, int(bCritical) }); if (bCritical) Say(Dex.Said[TEXT("critical")]);
			Both(Doll ? TEXT("doll_hit") : TEXT("doll_gone"), Foe); continue;
		}
		By = FMath::Min(By, T.Now); const int Before = T.Now;
		const bool bBraced = Vol[Foe].Guard == No::Endure && By == T.Now, bSturdy = Guards(Foe, { TEXT("Sturdy") }) && !bBraced, bEndured = bBraced || (bSturdy && By == T.Now && T.Now == Dex.Most(T));
		if (By == T.Now && (V.Effect == Fx::Spare || bBraced)) By--;
		else if (By == T.Now && T.Now == Dex.Most(T) && (bSturdy || Holds(Foe, FOCUS_SASH)))
		{
			By--; if (!bSturdy) { Both(TEXT("hung_on"), Foe, Dex.Items[T.Item]); Spend(Foe); }
		}
		else if (By == T.Now && Holds(Foe, 230) && !Below(10)) { By--; Both(TEXT("hung_on"), Foe, Dex.Items[T.Item]); } // Focus Band
		Hits++; All += By; Shows.Add({ EShow::Hit, Foe, Effect, int(bCritical) }); Hurt(Foe, By); if (bCritical) Say(Dex.Said[TEXT("critical")]);
		Beaten.FindOrAdd(Key(Foe))++; Vol[Foe].Took = By; Vol[Foe].Stored += By; Vol[Foe].TookBy = V.Category; Vol[Foe].TookFrom = Who; if (bEndured) { if (bSturdy) Tell(Foe); Both(TEXT("endured"), Foe); }
		if (bSoft) { Both(TEXT("weakened"), Foe, Dex.Items[T.Item]); Spend(Foe); Eaten(Foe); }
		if (By > 0) { Struck(Who, V, Before, bCritical); Relish(Who, V, Effect); }
		if (By > 0 && T.Now > 0 && Vol[Foe].bRages && Stage[Foe][ATTACK] < 6) { Both(TEXT("rages"), Foe); Change(Foe, ATTACK, 1, false, true); }
		if (T.Now > 0) Eat(Foe);
	}
	B.bCharged &= V.Type != 12; B.Streak++; if (V.Effect == Fx::Roll && B.Streak % 5) B.Locked = Number;
	if (V.Effect == Fx::OneHit) Say(Dex.Said[TEXT("one_hit")]); else if (Effect != PLAIN) { Say(Dex.Said[Effect > PLAIN ? TEXT("strong") : TEXT("weak")]); if (Effect > PLAIN) Note(Who, 47); }
	if (V.MaxHits > 1 || bBond) Say(Dex.Said[TEXT("hits")], { FString::FromInt(Hits) });
	if (V.Drain > 0 && M.Now > 0)
	{
		int By = FMath::Max(1, All * V.Drain / 100); if (Holds(Who, BIG_ROOT)) By = Scale(By, 5324);
		if (Has(Foe, TEXT("Liquid Ooze"))) { if (!Has(Who, TEXT("Magic Guard"))) { Tell(Foe); Both(TEXT("ooze"), Who); Hurt(Who, By); if (M.Now > 0) Eat(Who); } }
		else if (!Sated(Who)) { Restore(Who, By); Both(TEXT("drained"), Foe); }
	}
	if (M.Now > 0 && V.Effect == Fx::RapidSpin || M.Now > 0 && Number == No::MortalSpin)
	{
		if (B.Bound) { Both(TEXT("blew_away"), Who, Dex.Moves[B.Binder].Name); Unbind(Who, false); }
		if (B.bSeeded) { Both(TEXT("blew_away"), Who, Dex.Moves[73].Name); B.bSeeded = false; }
		ClearSide(Who, true, false);
	}
	const bool bReached = T.Now > 0 && !bOnDoll; // a substitute keeps everything else away
	if (bReached && V.Quality == 4 && V.Condition == BINDING) Bind(Foe, Number);
	const auto Lucky = [&](int Chance) { for (int i = (bBond && V.Effect != Fx::SecretPower) || Number == No::Twineedle || Number == No::DoubleIronBash ? Hits : 1; i > 0; i--) if (Below(100) < Chance) return true; return false; }; // with each hit
	if (bReached && !Guards(Foe, { TEXT("Shield Dust") }))
	{
		if ((V.Quality == 4 || V.Quality == 8) && V.Condition && V.Condition != BINDING && (Number != No::BurningJealousy || Vol[Foe].bRose) && Lucky(V.Chance))
		{
			const int Three[] = { (int)EStatus::Paralyzed, V.Number == No::DireClaw ? (int)EStatus::Poisoned : (int)EStatus::Burned, V.Number == No::DireClaw ? (int)EStatus::Asleep : (int)EStatus::Frozen };
			if (V.Condition == CONFUSION) Confuse(Foe, V, false);
			else Afflict(Foe, V.Effect == Fx::AnyStatus || V.Number == No::DireClaw ? Three[Below(3)] : V.Condition, Who, V.MinTurns == 15);
		}
		if (V.Quality == 6) for (int i = bBond ? Hits : 1; i > 0; i--) for (const auto& C : V.Changes) if (Below(100) < C.Chance) Change(Foe, C.Stat, C.Stages, true, false);
		if (Lucky(V.Flinch)) bFlinched[Foe] = true;
		if (Number == No::ThroatChop && !Vol[Foe].Choked) Vol[Foe].Choked = 2;
	}
	if (bReached)
	{
		if (V.Effect == Fx::ClearSmog) { FMemory::Memzero(Stage[Foe]); Both(TEXT("no_changes"), Foe); }
		if ((Number == No::ThousandWaves || Number == No::SpiritShackle) && !Vol[Foe].bHeld && !KindsType(Foe, 7)) { Vol[Foe].bHeld = true; Vol[Foe].Bond[ByHold] = Who; Both(TEXT("no_escape"), Foe); }
		if (Was == T.Status && ((V.Effect == Fx::WakeUpSlap && Was == EStatus::Asleep) || (V.Effect == Fx::SmellingSalt && Was == EStatus::Paralyzed) || (Number == No::SparklingAria && Was == EStatus::Burned) || (Was == EStatus::Frozen && (V.Type == 9 || V.Flags & THAWS))))
		{
			const TCHAR* Words[] = { TEXT(""), TEXT("cured_numb"), TEXT("woke"), TEXT("thawed"), TEXT("cured_burn") }; Ill(Foe, EStatus::Well); Both(Words[(int)Was], Foe);
		}
	}
	if (All > 0 && !bOnDoll && M.Now > 0) Loots(Who, V);
	if (All > 0 && M.Now > 0) Follows(Who, V, bReached); if (const int With = V.Number == No::FlameBurst && All > 0 ? Mate(Foe) : -1; With >= 0) Aches(With, 16, TEXT("flames"));
	if (Number == No::IceSpinner && M.Now > 0) SetLand(ELand::None, Who);
	if (Number == No::StoneAxe) LayRocks(Foe); if (Number == No::CeaselessEdge) LaySpikes(Foe);
	if (M.Now > 0)
	{
		if (V.Quality == 7 && !bMore) for (int i = bBond ? Hits : 1; i > 0; i--) for (const auto& C : V.Changes) if (!C.Chance || Below(100) < C.Chance) Change(Who, C.Stat, C.Stages, false, false);
		if (T.Now <= 0) { if (Number == No::FellStinger) Change(Who, ATTACK, 3, false, true); Felled(Who); }
		if (T.Now <= 0 && Vol[Foe].bGrudge) if (FSlot* S = Known(Who, B.Last)) { S->PP = 0; Both(TEXT("grudge_took"), Who, Dex.Moves[S->Move].Name); }
		if (T.Now <= 0 && Vol[Foe].bBond) { Both(TEXT("bond_took"), Foe); Hurt(Who, M.Now); return; }
		if (bStruggle || (V.Drain < 0 && !Any(Who, { TEXT("Rock Head"), TEXT("Magic Guard") }))) { Hurt(Who, FMath::Max(1, bStruggle ? (Dex.Most(M) + 2) / 4 : All * -V.Drain / 100)); Both(TEXT("recoil"), Who); if (M.Now > 0) Eat(Who); }
		B.bRest = V.Flags & 4;
	}
	Landed += All; if (!bMore && V.Effect != Fx::Explode && V.Effect != Fx::FinalGambit) Pays(Who, V);
	if (V.Effect == Fx::Rampage && M.Now > 0)
	{
		if (!B.Rage) B.Rage = 2 + Below(2);
		if (--B.Rage) B.Locked = Number; else Confuse(Who, Dex.Moves[109], false, TEXT("tired"));
	}
	B.bRages = V.Effect == Fx::Rage;
	if (bReached && !V.bPlain && Began * 2 > Dex.Most(T) && T.Now * 2 <= Dex.Most(T) && Any(Foe, { TEXT("Wimp Out"), TEXT("Emergency Exit") }) && (Reserve(Foe).Num() || (Foe & 1 && !Trainer && Lone()))) { Tell(Foe); Pivots(Foe); }
	else if (V.Effect == Fx::Pivot && M.Now > 0 && All > 0) Pivots(Who);
	else if (V.Effect == Fx::Drag && bReached && M.Now > 0) Drags(Foe);
}

bool FBattle::CanConfuse(int Who) { return !Vol[Who].Confused && !Guards(Who, { TEXT("Own Tempo") }) && !Shielded(Who) && !(Land == ELand::Misty && Stands(Who)); }

bool FBattle::Confuse(int Who, const FMove& V, bool bDirect, const TCHAR* Words)
{
	if (!CanConfuse(Who))
	{
		if (bDirect) Both(Vol[Who].Confused ? TEXT("already_confused") : TEXT("no_confusion"), Who);
		return false;
	}
	Vol[Who].Confused = Luck.RandRange(V.MinTurns, V.MaxTurns); Both(Words, Who);
	Eat(Who);
	return true;
}

bool FBattle::CanYawn(int Who) { return !Vol[Who].Drowsy && Mon(Who).Status == EStatus::Well && !StopsStatus(Who, EStatus::Asleep) && !Shielded(Who); }

FSlot* FBattle::Spited(int Who) { FSlot* S = Known(Who, Vol[Who].Last); return S && S->PP > 0 ? S : nullptr; }

void FBattle::Bind(int Who, int Number)
{
	FVolatile& B = Vol[Who]; if (B.Bound) return;
	const FMove& V = Dex.Moves[Number]; B.Bond[ByBind] = Facing(Who); B.Bound = Holds(Facing(Who), GRIP_CLAW) ? 8 : Luck.RandRange(V.MinTurns, V.MaxTurns);
	B.Binder = Number; B.BindPart = Holds(Facing(Who), BINDING_BAND) ? 8 : 16;
	const FString Which = FString::Printf(TEXT("bind%d"), Number);
	const TArray<FString> Names = { Dex.Name(Mon(Who)), Dex.Name(Mon(Facing(Who))) };
	if (!(Who & 1) && Trainer) if (const FSaid* Words = Dex.Said.Find(Which)) return Say(*Words, Names);
	const TArray<FSaid>* Words = Dex.Both.Find(Which);
	Say((Words ? *Words : Dex.Both[TEXT("bind0")])[Side(Who)], Names);
}

void FBattle::Unbind(int Who, bool bSay)
{
	FVolatile& B = Vol[Who]; if (B.Binder && bSay) Both(TEXT("bind_free"), Who, Dex.Moves[B.Binder].Name);
	B.Bound = B.Binder = 0;
}

bool FBattle::CanAfflict(int Who, EStatus S, int From)
{
	const FMon& M = Mon(Who);
	if (M.Status != EStatus::Well || M.Now <= 0 || S == EStatus::Well) return false;
	if (S == EStatus::Burned ? KindsType(Who, 9) : S == EStatus::Frozen ? KindsType(Who, 14) : S == EStatus::Paralyzed ? KindsType(Who, 12) : S == EStatus::Poisoned && (KindsType(Who, 3) || KindsType(Who, 8)) && !(From >= 0 && From != Who && Has(From, TEXT("Corrosion")))) return false;
	return !StopsStatus(Who, S) && !(From >= 0 && From != Who && Sides[Who].Time[Safeguard] && !Has(From, TEXT("Infiltrator")));
}

bool FBattle::Afflict(int Who, int Condition, int From, bool bBadly)
{
	FMon& M = Mon(Who); const EStatus S = EStatus(Condition);
	if (!CanAfflict(Who, S, From)) return false;
	const TCHAR* Names[] = { TEXT(""), TEXT("paralyzed"), TEXT("asleep"), TEXT("frozen"), TEXT("burned"), TEXT("poisoned") }; Ill(Who, S);
	if (S == EStatus::Asleep) M.Sleep = M.SleepFirst = Luck.RandRange(2, 4);
	if (S == EStatus::Poisoned && bBadly) { Toxic.Add(Key(Who)); Vol[Who].Toxic = 1; }
	Both(S == EStatus::Poisoned && bBadly ? TEXT("badly") : Names[Condition], Who);
	if (From >= 0 && From != Who && Has(Who, TEXT("Synchronize")) && S != EStatus::Asleep && S != EStatus::Frozen) Proves(Who, [&] { return Afflict(From, Condition, -1, bBadly); });
	Eat(Who);
	return true;
}

void FBattle::Change(int Who, int Stat, int By, bool bByOther, bool bSay)
{
	if (Stat > EVASION) { for (int S = ATTACK; S <= SPEED; S++) Change(Who, S, By, bByOther, bSay); return; } // 8: all five, as AncientPower does
	int& V = Stage[Who][Stat]; const FString& Name = Dex.Name(Mon(Who)); if (Mon(Who).Now <= 0) return;
	if (Guards(Who, { TEXT("Contrary") })) By = -By;
	if (Guards(Who, { TEXT("Simple") })) By *= 2;
	if (By < 0 && !bByOther && Has(Who, TEXT("Soul Engine"))) { if (bSay) { Tell(Who); Both(TEXT("kept"), Who); } return; }
	if (By < 0 && bByOther)
	{
		if (Sides[Who].Time[Mist] && !Has(Facing(Who), TEXT("Infiltrator"))) { if (bSay) Both(TEXT("kept"), Who); return; }
		if (Guards(Who, { TEXT("Clear Body"), TEXT("White Smoke") }) || Has(Who, TEXT("Full Metal Body")) || (KindsType(Who, 11) && (Guards(Who, { TEXT("Flower Veil") }) || Beside(Who, { TEXT("Flower Veil") }, true)))) { if (bSay) { Tell(Who); Both(TEXT("kept"), Who); } return; }
		if (Guards(Who, { TEXT("Mirror Armor") })) { if (V > -6) { Tell(Who); Change(Facing(Who), Stat, By, false, bSay); } return; }
		const struct { int Stat; std::initializer_list<const TCHAR*> Names; const TCHAR* Words; } Keeps[] = { { ATTACK, { TEXT("Hyper Cutter") }, TEXT("kept1") }, { DEFENSE, { TEXT("Big Pecks") }, TEXT("kept2") }, { ACCURACY, { TEXT("Keen Eye"), TEXT("Mind's Eye") }, TEXT("kept6") } };
		for (const auto& K : Keeps) if (K.Stat == Stat && Guards(Who, K.Names)) { if (bSay) Both(K.Words, Who); return; }
	}
	const int To = FMath::Clamp(V + By, -6, 6), Moved = FMath::Abs(To - V); if (!Moved) { if (bSay) Say(Dex.Stats[By > 0 ? TEXT("top") : TEXT("bottom")][Stat - 1][Side(Who)], { Name }); return; }
	V = To; (By > 0 ? Vol[Who].bRose : Vol[Who].bSank) = true; Shows.Add({ EShow::Stat, Who, By > 0 }); Say(Dex.Stats[FString::Printf(TEXT("%s%d"), By > 0 ? TEXT("up") : TEXT("down"), FMath::Min(Moved, 3))][Stat - 1][Side(Who)], { Name });
	if (By < 0 && bByOther) for (int Up : { Has(Who, TEXT("Defiant")) ? ATTACK : 0, Has(Who, TEXT("Competitive")) ? SPATTACK : 0 }) if (Up && Stage[Who][Up] < 6) { Tell(Who); Change(Who, Up, 2, false, true); }
}

bool FBattle::Fallen()
{
	const bool bReward = Wild.Now <= 0 && !bFaintSeen[1], bSecond = bDouble && Wild2.Now <= 0 && !bFaintSeen[3];
	for (int Who : bDouble ? FSpots{ 1, 3, 0, 2 } : FSpots{ 1, 0 }) if (Mon(Who).Now <= 0 && !bFaintSeen[Who])
	{
		bFaintSeen[Who] = true; Fell[Who & 1]++; const int Had = Ability(Who); Sides[Who].Grief = 2; if (Member(Who) >= 0) { const bool bFar = Mon(Facing(Who)).Level >= Mon(Who).Level + 30; Dex.Befriend(Mon(Who), bFar ? -5 : -1, bFar ? -5 : -1, bFar ? -10 : -1); } Shows.Add({ EShow::Faint, Who }); Both(TEXT("fainted"), Who); if (MegaForm(Who)) MegaAs[Who & 1] = 0; Clear(Who);
		for (int W : All(Who)) if (W != Who && !Down(W) && Any(W, { TEXT("Soul-Heart"), TEXT("Soul Engine") }) && Stage[W][SPATTACK] < 6) { Tell(W); Change(W, SPATTACK, 1, false, true); }
		if (const int With = Mate(Who); With >= 0 && Any(With, { TEXT("Receiver"), TEXT("Power of Alchemy") }) && !Fast(Dex.Abilities[Had]) && Dex.Abilities[Had] != TEXT("Wonder Guard")) { Tell(With); Takes(With, Had); }
	}
	if (bReward) Reward(1); if (bSecond) Reward(3);
	return Down(0) || Down(1);
}

bool FBattle::Over() { if (bDouble) return (Down(0) && Down(2) && !Reserve(0).Num() && !Reserve(2).Num()) || (Down(1) && Down(3) && !Reserve(1).Num() && !Reserve(3).Num()); return !Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }) || (Down(1) && !Others.Num()); }

void FBattle::Finish() { if (!Over()) After(); PushField(); Settle(); }

void FBattle::Settle()
{
	if (bDouble) return SettleTwo();
	if (End != EEnd::No || (!Down(0) && !Down(1))) return;
	bFlinched[0] = bFlinched[1] = false;
	if (Wild.Now <= 0 && !Others.Num() && Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }))
	{
		Ends(EEnd::Won); if (!Trainer) return;
		const FTrainer& T = Dex.Trainers[Trainer]; Say(Dex.Said[TEXT("defeated")], { T.Kind, T.Name }); Shows.Add({ EShow::Beaten, 1 });
		if (const auto* S = Dex.Speech.Find(Trainer)) if (const FSaid* Words = S->Find(1)) { const int First = Shows.Num(); Say(*Words); for (int j=First; j<Shows.Num(); ++j) Shows[j].B = -1; }
		return;
	}
	if (Mon(0).Now > 0) // only the trainer's fell
	{
		if (bSet || !Party.ContainsByPredicate([&](const FMon& M) { return M.Now > 0 && &M != &Mon(0); })) return Next();
		const FTrainer& T = Dex.Trainers[Trainer]; bOffers = true; return Say({ Dex.Said[TEXT("next")][0] }, { T.Kind, T.Name, Dex.Name(Others[0]) });
	}
	if (!Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) { Ends(EEnd::Lost); Say(Dex.Said[TEXT("out")], { Dex.Player }); if (Trainer) Say(Dex.Said[TEXT("lostto")], { Dex.Trainers[Trainer].Kind, Dex.Trainers[Trainer].Name }); }
	else bMustSwitch = true;
}

void FBattle::Reward(int From)
{
	const FMon& Its = Mon(From); TArray<int> Who; for (int i : Fought[From >> 1]) if (Party[i].Now > 0) Who.Add(i);
	const int Pool = Dex.Kinds[Its.Index].Exp * Its.Level / 5 * (Trainer ? 3 : 2) / 2; TArray<int> Shares; for (int i = 0; i < Party.Num(); i++) if (Party[i].Now > 0 && !Party[i].IsEgg() && Party[i].Item == 216) Shares.Add(i); // Exp. Share: half of it goes to those that hold one
	const int Half = Shares.Num() ? Pool / 2 : Pool; for (int i = 0; i < Party.Num(); i++) if (const bool bFought = Who.Contains(i), bShares = Shares.Contains(i); bFought || bShares) Gain(i, FDex::Award(FMath::Max(1, (bFought ? Half / Who.Num() : 0) + (bShares ? Half / Shares.Num() : 0)), Its.Level, Party[i].Level), From);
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
	return WithNames(Said[TEXT("grew")], { Name(M), FString::FromInt(M.Level) });
}

void FBattle::Gain(int For, int Exp, int From)
{
	const int At = For == Active ? 0 : For == Member(2) ? 2 : -1; FMon& M = Party[For]; const FKind& K = Dex.Kinds[M.Index]; const TArray<int>& Needs = Dex.Growth[K.Growth]; if (M.Level >= Dex.Cap) return; if (M.Item == 231) Exp = Exp * 3 / 2; Exp = FMath::Min(Exp, Needs[Dex.Cap] - M.Exp);
	int Sum = 0; for (int V : M.EV) Sum += V;
	for (int i = 0; i < 6; i++) { const int Trains[] = { 294, 289, 290, 291, 292, 293 }; const int By = FMath::Min3((Dex.Kinds[Mon(From).Index].Evs[i] + (M.Item == Trains[i] ? 4 : 0)) * (M.Item == 215 ? 2 : 1), 255 - M.EV[i], 510 - Sum); M.EV[i] += By; Sum += By; }
	M.Now = FMath::Min(M.Now, Dex.Most(M)); M.Exp = FMath::Min(M.Exp + Exp, Needs[100]); Tally.FindOrAdd(26) += Exp; Say(Dex.Said[TEXT("exp")], { Dex.Name(M), FString::FromInt(Exp) });
	while (M.Level < 100 && M.Exp >= Needs[M.Level + 1])
	{
		TArray<int> Lessons; const FSaid Pages = Dex.Grow(M, Lessons); if (At >= 0) { Shows.Add({ EShow::Exp, At, Needs[M.Level] }); Shows.Add({ EShow::Level, At, M.Level, 0, {}, M }); }
		Say(Pages);
		for (int Move : Lessons) Shows.Add({ EShow::Learn, 0, For, Move });
	}
	if (At >= 0) Shows.Add({ EShow::Exp, At, M.Exp });
}

bool FBattle::UseItem(int Item, int For, int& Left)
{
	if (Left <= 0 || End != EEnd::No || bMustSwitch || bOffers || !Treat(Item, For, true)) return false;
	Left--; Begin(); Treat(Item, For, false); const int Slot = Picks(); Megas(2); Use(1, Slot); Resume(); return true;
}

bool FBattle::Treat(int Item, int For, bool bAsks) // bAsks: only whether it would do anything
{
	if (!Party.IsValidIndex(For) || !Dex.BattleItem(Item)) return false; const int At = For == Active ? 0 : For == Member(2) ? 2 : -1; if (At >= 0 && Vol[At].Embargoed) return false;
	FMon Copy = Party[For]; FMon& M = bAsks ? Copy : Party[For]; const int Was = M.Now, Stat = Dex.XStat(Item); const EStatus Status = M.Status;
	const bool bCuresConfusion = At >= 0 && Vol[At].Confused > 0 && (Item == PERSIM || Item == LUM || (Dex.Goods[Item].Cure & 32));
	if (Stat != INDEX_NONE && (At < 0 || M.Now <= 0 || Stage[At][Stat] >= 6)) return false;
	const FSaid Did = Stat == INDEX_NONE ? Dex.Use(Item, M) : FSaid();
	if (Stat == INDEX_NONE && Did.IsEmpty() && !bCuresConfusion) return false; if (bAsks) return true;
	if (M.Status != EStatus::Poisoned) { Toxic.Remove(For); if (At >= 0) Vol[At].Toxic = 0; }
	Say({ FString::Printf(TEXT("%s used %s."), *Dex.Player, *Dex.Items[Item]) });
	if (Did.Num()) Say(Did);
	if (At >= 0)
	{
		if (M.Now != Was) Shows.Add({ EShow::Hp, At, M.Now });
		if (M.Status != Status) Shows.Add({ EShow::Status, At, (int)M.Status });
		if (bCuresConfusion) { Vol[At].Confused = 0; Say({ Dex.Name(M) + TEXT(" recovered from confusion.") }); }
		if (Stat != INDEX_NONE) Change(At, Stat, 1, false, true);
	}
	return true;
}

void FBattle::Throw(int Ball)
{
	Shows.Reset(); if (Trainer) return Say(Dex.Said[TEXT("blocked")]); if (!Lone()) return Say(Dex.Said[TEXT("no_aim")]); Begin(); if (Toss(Ball)) return; Use(1, Picks()); Resume();
}

int FBattle::Rate(int Ball) const // as Black 2 has it. shortcut: the Balls made of Apricorns are plain ones; when the game's own code for them is read
{
	const FKind& K = Dex.Kinds[Wild.Index]; const auto Is = [&](const TCHAR* Type) { return Dex.Types[K.Types[0]].Equals(Type, ESearchCase::IgnoreCase) || Dex.Types[K.Types[1]].Equals(Type, ESearchCase::IgnoreCase); };
	switch (Ball)
	{
	case 1: return 255 * 4096;
	case 2: return 8192;
	case 3: case 5: case 499: return 6144;
	case 6: return Is(TEXT("Water")) || Is(TEXT("Bug")) ? 12288 : 4096;
	case 7: return Place == OnWater ? 14336 : 4096;
	case 8: return FMath::Max(4096, (41 - Wild.Level) * 4096 / 10);
	case 9: return Owned && Owned->Contains(Wild.Index) ? 12288 : 4096;
	case 10: return FMath::Min(16384, 4096 + Turns * 1229);
	case 13: return bNight || Place == InCave ? 14336 : 4096;
	case 15: return Turns ? 4096 : 20480;
	default: return 4096;
	}
}

bool FBattle::Toss(int Ball) // whether it holds
{
	const int At = bDouble && Down(1) ? 3 : 1; if (At == 3) ::Swap(Wild, Wild2); // so that Wild is the one that is caught
	const FString& Name = Dex.Items[Ball]; if (bDemo) { Say(Dex.Said[TEXT("demo_tip")]); Say(Dex.Said[TEXT("demo_throw")]); } else Say({ FString::Printf(TEXT("%s threw a %s!"), *Dex.Player, *Name) });
	const int Hold = bDemo || Name == TEXT("Master Ball") ? 65536 : FDex::Hold(Dex.Most(Wild), Wild.Now, Dex.Kinds[Wild.Index].Catch, Rate(Ball), Wild.Status);
	int Good = 0; while (Good < 3 && Below(65536) < Hold) Good++;
	if (At == 3 && Good < 3) ::Swap(Wild, Wild2); Shows.Add({ EShow::Ball, At, Good, Good == 3, {}, {}, Ball });
	if (Good == 3) { Wild.Ball = Ball; if (Ball == 14) { Wild.Now = Dex.Most(Wild); Wild.Status = EStatus::Well; Wild.Sleep = Wild.SleepFirst = 0; } if (Ball == 497) Wild.Friend = 200; Ends(EEnd::Caught); Shows.Add({ EShow::Caught, At }); Say(Dex.Said[TEXT("caught")], { Dex.Name(Wild) }); return true; }
	Say(Dex.Said[FString::Printf(TEXT("shake%d"), Good)]); return false;
}

void FBattle::Switch(int To)
{
	if (To >= 0 && (!Party.IsValidIndex(To) || Party[To].IsEgg())) return;
	Shows.Reset(); if (To >= 0 && !bMustSwitch && !bOffers && Trapped(0)) return Both(TEXT("cannot_switch"), 0);
	if (bPivot) { bMustSwitch = bPivot = false; Trade(Asks, To, bPasses); return Resume(); }
	if (bDouble) { if (!bMustSwitch) return; bMustSwitch = false; Enter(To, false, Asks); Fresh.Add(Asks); return SettleTwo(); }
	const bool bFell = bMustSwitch, bOffered = bOffers; bMustSwitch = bOffers = false; if (To < 0) return Next();
	if (!bFell)
	{
		if (!bOffered) { Begin(); NextUp = 1; NextSlot = Picks(); }
		Say(Dex.Said[TEXT("back")], { Dex.Name(Mon(0)) }); if (!bOffered) { Hunted(0); if (Fallen()) { NextUp = -1; return Finish(); } }
		Leave(0);
	}
	Enter(To); Arrive(0); if (!bFell && !bOffered) { if (NextUp == 1 && !Down(0)) Megas(2); return Resume(); } Fallen();
	if (Down(0)) return Settle(); if (Down(1)) Next();
}

void FBattle::Run()
{
	Shows.Reset(); if (Trainer) return Say(Dex.Said[TEXT("norun")]); if (bDouble) return Turn({ FOrder::Flee }, {});
	if (Holds(0, SMOKE_BALL) || Has(0, TEXT("Run Away"))) { Ends(EEnd::Away); return Say(Dex.Said[TEXT("away")]); }
	if (Trapped(0)) return Say(Dex.Said[TEXT("noescape")]); Begin();
	const int A = Dex.Stat(Mon(0), SPEED, MegaForm(0)), B = FMath::Max(1, Dex.Stat(Wild, SPEED, MegaForm(1))); Tries++;
	if (A >= B || Below(256) < A * 128 / B + 30 * Tries) { Ends(EEnd::Away); return Say(Dex.Said[TEXT("away")]); }
	Say(Dex.Said[TEXT("stuck")]); Use(1, Picks()); Resume();
}

// ---- checks ----

bool FDex::Check() const
{
	int Bad = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { if (Got != Want) { Bad++; UE_LOG(LogBattle, Error, TEXT("check %s: %d, not %d"), What, Got, Want); } };
	FMon M; M.Level = 50; M.Index = Kinds.IndexOfByPredicate([](const FKind& K) { for (int S : K.Stats) if (S != 100) return false; return true; }); // Mew: 100 in everything
	for (int i = 0; i < 6; i++) { M.IV[i] = 31; M.EV[i] = 252; }
	M.Nature = 1; Bad += FBattle::CheckField(*this, M) + FBattle::CheckMoves(*this, M) + FBattle::CheckDouble(*this, M); Is(TEXT("HP"), Stat(M, HP), 207); Is(TEXT("raised"), Stat(M, ATTACK), 167); Is(TEXT("lowered"), Stat(M, DEFENSE), 136); Is(TEXT("plain"), Stat(M, SPEED), 152);
	Is(TEXT("stage"), Staged(101, -2), 50); Is(TEXT("accuracy"), Staged(95, -2, 3), 57); Is(TEXT("damage"), Damage(50, 80, 120, 100, false, 15, true, 16, false), 55); Is(TEXT("critical burned"), Damage(50, 80, 120, 100, true, 15, true, 32, true), 84);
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
		B.Switch(1); Is(TEXT("Focus Energy and switching"), Odds == 2 && bRepeated && B.Critical(0, Moves[33]) == 24, 1);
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
		P.Now = 0; Uses(TEXT("Inf. Rare Candy in battle"), 887, false, 0); Is(TEXT("Inf. Rare Candy leaves level"), P.Level, 50);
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
		B.Throw(1); Is(TEXT("caught event follows the ball"), B.End == FBattle::EEnd::Caught && B.Shows.Num() == 4 && B.Shows[0].What == EShow::Say && B.Shows[1].What == EShow::Ball && B.Shows[2].What == EShow::Caught && B.Shows[3].What == EShow::Say, 1); Is(TEXT("the Ball that was thrown is shown and kept"), B.Shows[1].Move == 1 && B.Wild.Ball == 1, 1);
		{ const int Was = B.Turns, There = B.Place; TSet<int> Mine; B.Turns = 0; B.Place = FBattle::InGrass; Is(TEXT("a Quick Ball at once, a plain Dusk Ball by day"), B.Rate(15) == 20480 && B.Rate(13) == 4096 && B.Rate(9) == 4096, 1); B.Turns = 5; B.bNight = true; Mine.Add(B.Wild.Index); B.Owned = &Mine; Is(TEXT("later, at night, of a known kind"), B.Rate(15) == 4096 && B.Rate(10) == 4096 + 5 * 1229 && B.Rate(13) == 14336 && B.Rate(9) == 12288, 1); B.Turns = Was; B.Place = There; B.bNight = false; B.Owned = nullptr; }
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
		FBattle B(*this, Party, Who, Round); B.bSet = Round % 2 == 1; int Turn = 0, Came = 0; const auto Look = [&] { for (const FShow& S : B.Shows) { Came += S.What == EShow::Come && S.Who; for (const FString& P : S.Pages) if (P.Contains(TEXT("{w")) || P.Contains(TEXT("wild "), ESearchCase::CaseSensitive) || P.IsEmpty()) { Bad++; UE_LOG(LogBattle, Error, TEXT("check: message %s"), *P); } } }; Look();
		while (B.End == FBattle::EEnd::No && ++Turn < 900)
		{
			if (B.bSet && B.bOffers) Is(TEXT("no offer in the style SET"), 1, 0);
			const int Other = Party.IndexOfByPredicate([&](const FMon& P) { return P.Now > 0 && &P != &B.Mon(0); }); TArray<int> Can; for (int i = 0; i < B.Mon(0).Moves.Num(); i++) if (B.Mon(0).Moves[i].PP > 0) Can.Add(i);
			if (B.bMustSwitch) B.Switch(Other); else if (B.bOffers) B.Switch(Luck.RandHelper(2) ? Other : -1); else if (Other >= 0 && Luck.RandHelper(12) == 0) B.Switch(Other); else B.Fight(Can.Num() ? Can[Luck.RandHelper(Can.Num())] : -1);
			Look();
		}
		Beat[B.End == FBattle::EEnd::Won]++; if (B.End == FBattle::EEnd::No) Is(TEXT("a trainer's battle ends"), 0, 1);
		if (B.End == FBattle::EEnd::Won) Is(TEXT("all of the trainer's came"), Came >= Trainers[Who].Team.Num(), 1);
	}
	UE_LOG(LogBattle, Display, TEXT("against trainers: won %d, lost %d"), Beat[1], Beat[0]);
	Is(TEXT("battles without an end"), Ends[0], 0); Is(TEXT("kinds met"), Met.Num(), 12); Is(TEXT("moves not made"), Skipped, 0);
	UE_LOG(LogBattle, Display, TEXT("checks: %d wrong; battles won %d, lost %d, got away %d, caught %d, %d turns"), Bad, Ends[1], Ends[2], Ends[3], Ends[4], Turns);
	return !Bad;
}
