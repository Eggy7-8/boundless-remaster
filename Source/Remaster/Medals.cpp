// Black 2's Medals: what is counted, who has earned which, Mr. Medal's commands and the Medal Box. What each asks for is read from the ROM by convert/medals.py into extracted/game/medals.json.
// shortcut: of what is asked for beyond a plain count, only what this game has: boxes, a type's Pokemon, catches in a day, boulders, all of a sort; the others when their places are made.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterMedal, Log, All);

struct FMedals
{
	struct FMedal { FString Name, Said; int What, Goal, Look, Special, Hint, Rank; int Sort() const { return FMath::Min(Look / 5, 4); } }; // Look: its picture, five to a sort; Hint: 1 given at the start, 2 by rank, 3 once met
	TArray<FMedal> All; TArray<FString> Ranks; TMap<FString, FString> Words; TMap<int, TArray<int>> Catch; TArray<int> Sorts[5];
};

namespace
{
enum { M_NONE, M_HINTED /* to be told by Mr. Medal */, M_HINT, M_EARNED /* to be given by him */, M_OWNED }; // the lowest three bits of a Medal; from the fifth on the day
constexpr int COLUMNS = 7, LINES = 4, HINT_LOOK = 27, TOP_RANK = 4, GOALS[] = { 50, 100, 150, 200, 201 }, DAY = 0xF000, DAY_CATCHES = 0xF001, DAY_EXP = 26; // DAY and DAY_CATCHES are counts of our own
constexpr int BRIDGES[] = { 2493, 2494, 2495 }, TOWNS[] = { 2488, 2491, 2489, 2469, 2476, 2486, 2470, 2477, 2478, 2471, 2479, 2492, 2485, 2482, 2481, 2490, 2530, 2483, 2480, 2475, 2474, 2473, 2472, 2484 }; // what the scripts set there, from the ROM's table at 0x21e66bc
const TCHAR* const SORTS[] = { TEXT("Adventure"), TEXT("Battle"), TEXT("Entertainment"), TEXT("Challenge"), TEXT("Special") };
constexpr int FLAGGED[][2] = { { 96, 2477 }, { 91, 2475 }, { 121, 2477 }, { 122, 2477 }, { 123, 2477 }, { 117, 2477 }, { 129, 2477 }, { 132, 2476 }, { 167, 2477 }, { 168, 2477 }, { 172, 2477 }, { 146, 2465 }, { 148, 2466 }, { 150, 2465 }, { 150, 2466 }, { 173, 2477 }, { 131, 2477 } }; // a hint comes with this flag
FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }
int Today() { return int(FDateTime::Now().GetTicks() / ETimespan::TicksPerDay); }
int State(const FStory& S, int Medal) { return S.Medals.FindRef(Medal) & 7; }
void Become(FStory& S, int Medal, int To) { S.Medals.Add(Medal, To | Today() << 4); }
}

// ---- the rules ----

void ARemasterGame::LoadMedals(const FObj& D)
{
	Medals = MakeShared<FMedals>(); for (const auto& P : D->GetObjectField(TEXT("words"))->Values) Medals->Words.Add(FString(P.Key), P.Value->AsString()); for (const auto& V : D->GetArrayField(TEXT("ranks"))) Medals->Ranks.Add(V->AsString());
	for (const auto& V : D->GetArrayField(TEXT("medals"))) { const auto& M = V->AsArray(); const auto N = [&](int i) { return (int)M[i]->AsNumber(); }; Medals->Sorts[FMath::Min(N(4) / 5, 4)].Add(Medals->All.Add({ M[0]->AsString(), M[1]->AsString(), N(2), N(3), N(4), N(5), N(6), N(7) })); }
	for (const auto& P : D->GetObjectField(TEXT("catch"))->Values) for (const auto& V : P.Value->AsArray()) Medals->Catch.FindOrAdd(FCString::Atoi(*FString(P.Key))).Add((int)V->AsNumber());
}

void ARemasterGame::Count(int What, int By) { int& N = Story.Records.FindOrAdd(What); N = int(FMath::Min<int64>(int64(N) + By, 999999999)); }

void ARemasterGame::CountCatch(bool bFished)
{
	if (bFished) Count(8); CountToday(DAY_CATCHES, 10029, 1);
}

void ARemasterGame::CountToday(int What, int Record, int By) // and the most of a day
{
	auto& R = Story.Records; if (R.FindRef(DAY) != Today()) { R.Add(DAY, Today()); R.Add(DAY_CATCHES, 0); R.Add(DAY_EXP, 0); }
	Count(What, By); int& Best = R.FindOrAdd(Record); Best = FMath::Max(Best, R.FindRef(What));
}

bool ARemasterGame::MedalEarned(int Medal) const
{
	const FMedals::FMedal& M = Medals->All[Medal]; const int What = M.What;
	if (What == 10028) return Story.Stored.Num() >= M.Goal;
	const auto Set = [&](int First, int Num) { int N = 0; for (int i = 0; i < Num; i++) N += Story.Flags.Contains(First + i); return N >= M.Goal; }; const auto Been = [&](TArrayView<const int> In) { int N = 0; for (const int F : In) N += Story.Flags.Contains(F); return N >= M.Goal; };
	switch (What) { case 10007: return Set(2660, 18); case 10033: return Set(2640, 20); case 10038: return Set(2678, 10); case 10044: return Been(BRIDGES); case 10045: return Been(TOWNS); default: break; } // Trainer Tips, Hidden Grottoes, trains
	if (What == 10035) { const auto Shiny = [](const FMon& Mon) { return Mon.bShiny && !Mon.IsEgg(); }; for (const auto& P : Story.Stored) if (Shiny(P.Value)) return true; return Story.Party.ContainsByPredicate(Shiny); }
	if (const TArray<int>* Kinds = Medals->Catch.Find(Medal)) return !Kinds->ContainsByPredicate([&](int K) { return !Story.Caught.Contains(K); });
	if (What == 10046 || What == 10070 || What == 10100 || What == 10119) { int N = 0; for (const int Other : Medals->Sorts[M.Sort()]) N += Other != Medal && State(Story, Other) >= M_EARNED; return N >= M.Goal; } // all others of its sort
	return M.Goal > 0 && Story.Records.FindRef(What) >= M.Goal;
}

void ARemasterGame::CheckMedals() // as the hack does it on the way into a Pokemon Center: who is earned, then which hints there are
{
	if (!Medals) return;
	const auto& All = Medals->All; const auto Hint = [&](int Medal) { if (State(Story, Medal) == M_NONE) Become(Story, Medal, M_HINTED); };
	for (int i = 0; i < All.Num(); i++) if (State(Story, i) < M_EARNED && MedalEarned(i)) { Become(Story, i, M_EARNED); UE_LOG(LogRemasterMedal, Display, TEXT("earned: %s"), *All[i].Name); }
	const auto Upto = [&](int Rank) { for (int i = 0; i < All.Num(); i++) if (All[i].Hint == 2 && All[i].Rank <= Rank) Hint(i); };
	for (int Rank = 5; Rank >= 0; Rank--)
	{
		int Num = 0, Got = 0; for (int i = 0; i < All.Num(); i++) if (All[i].Rank == Rank && (All[i].Hint == 1 || All[i].Hint == 2)) { Num++; Got += State(Story, i) >= M_EARNED; }
		if (Num && Got >= (Num + 1) / 2) { Upto(Rank + 1); break; }
	}
	int Best = -1; for (int i = 0; i < All.Num(); i++) if (All[i].Hint == 2 && State(Story, i) >= M_EARNED) Best = FMath::Max(Best, All[i].Rank); Upto(Best);
	for (const auto& P : FLAGGED) if (Story.Flags.Contains(P[1])) Hint(P[0]);
}

int ARemasterGame::MedalNumber(int Which) const // for the scripts
{
	int N[8] = {}; if (Medals) for (int i = 0; i < Medals->All.Num(); i++) { const int At = State(Story, i); N[At]++; N[5] += !At && Medals->All[i].Hint; }
	switch (Which) { case 0: return N[M_HINTED]; case 1: return N[M_HINT]; case 2: return N[M_EARNED]; case 3: return N[M_OWNED]; case 4: return GOALS[Story.MedalRank]; case 5: return N[5]; case 6: return 255 - N[M_OWNED]; default: return Story.MedalRank; }
}

bool FRunner::Medal(int Op, const int* A) // false: none of theirs
{
	FStory& S = Game.Story; const FMedals* M = Game.Medals.Get(); const auto Known = [&](int i) { return M && M->All.IsValidIndex(i); };
	switch (Op)
	{
	case 0x227: Game.Count(A[0], A[1]); return true;
	case 0x228: Var(A[1]) = S.Records.FindRef(A[0]); return true;
	case 0x26C: if (Known(A[1])) Words.Add(A[0], M->All[A[1]].Name); return true;
	case 0x26D: if (M && M->Ranks.IsValidIndex(A[1])) Words.Add(A[0], M->Ranks[A[1]]); return true;
	case 0x26E: Var(A[1]) = Game.MedalNumber(A[0]); return true;
	case 0x271: if (Known(A[0])) { Become(S, A[0], A[1] ? M_OWNED : M_HINT); UE_LOG(LogRemasterMedal, Display, TEXT("%s: %s"), A[1] ? TEXT("given") : TEXT("a hint"), *M->All[A[0]].Name); } return true;
	case 0x272: Var(A[0]) = Var(A[1]) = 0; // is Mr. Medal here now, and which of the people is he
	{
		int Who = -1; for (const TSharedPtr<FJsonValue>& V : Game.Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Game.Zone))->GetArrayField(TEXT("people"))) if (V->AsObject()->GetIntegerField(TEXT("script")) == 10638) Who = V->AsObject()->GetIntegerField(TEXT("id"));
		Var(A[0]) = Who >= 0 && Game.Who(Who); Var(A[1]) = Who & 0xFFFF; return true;
	}
	case 0x273: if (Known(A[0]) && State(S, A[0]) < M_EARNED) Become(S, A[0], M_EARNED); return true;
	case 0x29E: Var(A[1]) = Known(A[0]) ? MEDAL_FX + M->All[A[0]].Look : 0; return true;
	case 0x29F: if (Known(A[0]) && !State(S, A[0])) Become(S, A[0], M_HINTED); return true;
	case 0x2A0: Var(A[0]) = Known(A[1]) && State(S, A[1]) == M_OWNED; return true;
	case 0x2A1: { int Best = 0; float Most = -1; if (M) for (int i = 0; i < 5; i++) { int N = 0; for (const int k : M->Sorts[i]) N += State(S, k) == M_OWNED; if (const float Part = float(N) / M->Sorts[i].Num(); Part > Most) { Most = Part; Best = i; } } Var(A[0]) = Best; return true; }
	case 0x2E1: if (M) for (int i = 0; i < M->All.Num(); i++) if (M->All[i].Hint == 1 && !State(S, i)) Become(S, i, M_HINT); return true;
	case 1000: // the hack's own two
		if (A[0] == 1000) Game.CheckMedals(); else if (A[0] == 1003) S.MedalRank = FMath::Min(S.MedalRank + 1, TOP_RANK);
		else if (M) for (int i = 0; i < M->All.Num(); i++) if (State(S, i) == M_HINTED) Become(S, i, M_HINT); return true;
	case 1001: Var(A[0]) = 0; if (M) for (int i = 0; i < M->All.Num(); i++) if (State(S, i) == M_EARNED) { Var(A[0]) = 1; Var(A[1]) = i; break; } return true;
	default: return false;
	}
}

// ---- the Medal Box ----

void ARemasterGame::OpenMedals() { if (!Medals) return; bMenu = false; MedalAt = 0; Turn(EScreen::Medals); }

void ARemasterGame::PlayMedals(int Along, int Across, int Side)
{
	if (Cancel()) return Turn(EScreen::None);
	if (Side) { MedalSort = (MedalSort + Side + 5) % 5; MedalAt = 0; Wipe = 0.5f; return; }
	const int Num = Medals->Sorts[MedalSort].Num(); MedalAt = FMath::Clamp(MedalAt + Across, 0, Num - 1);
	if (Along) if (const int To = MedalAt + Along * COLUMNS; To >= 0 && To / COLUMNS <= (Num - 1) / COLUMNS) MedalAt = FMath::Min(To, Num - 1);
}

void ARemasterHUD::DrawMedals(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = GetWorld()->GetTimeSeconds(), In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe)); const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, A); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Shade = Ink(TEXT("000000"), 0.5f);
	const FMedals& B = *G.Medals; const TArray<int>& L = B.Sorts[G.MedalSort]; const auto Look = [&](int Medal) { const int At = State(G.Story, Medal); return At == M_OWNED ? B.All[Medal].Look : At == M_HINT || At == M_EARNED ? HINT_LOOK : -1; };
	const auto Medal = [&](int Which, float Px, float Py, int Big, float Light = 1) { Picture(TEXT("medals"), TEXT("ui"), FIntRect(Which * 32, 0, Which * 32 + 32, 32), Px, Py, Big, Light); };
	DrawTech(S, X0, Y0, 0, FString(), G.Named(TEXT("{btn:L}{btn:R} Sort   {btn:B} Back"))); DrawRect(Ink(TEXT("101317")), X(12), Y(4), 20 * S, 20 * S);
	Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(MEDAL_ITEM % 32 * 32, MEDAL_ITEM / 32 * 32), X(5), Y(1), S); Put(G.Dex.Items[MEDAL_ITEM], 35, 6);
	Ends(FString::Printf(TEXT("%s   %d / %d"), *B.Ranks[G.Story.MedalRank], G.MedalNumber(3), GOALS[G.Story.MedalRank]), 468, 6);

	// the chosen one, large before the turning ring
	const int Which = L[G.MedalAt], Shown = Look(Which); const bool bOwned = State(G.Story, Which) == M_OWNED; const FMedals::FMedal& M = B.All[Which];
	for (int i = 0; i < 160; i++) { const float Long = (176 - i / 8) * S; DrawRect(Ink(TEXT("12181C"), 0.92f), X(8), Y(36 + i), Long, S); DrawRect(Deep, X(8) + Long, Y(36 + i), 2 * S, S); } DrawRect(Aqua, X(8), Y(36), 3 * S, 160 * S);
	for (int i = 0; i < 36; i++) { const float A = i * PI / 18 + T * 0.15f; DrawRect(Ink(TEXT("5CCFC9"), i % 3 ? 0.18f : 0.5f), X(91 + 52 * FMath::Cos(A)), Y(92 + FMath::RoundToFloat(52 * FMath::Sin(A))), (i % 3 ? 2 : 4) * S, (i % 3 ? 2 : 4) * S); }
	if (Shown < 0) Write(TEXT("?"), X(91) - 15 * S, Y(58), 5 * S, 1, 0.35f, true); else Medal(Shown, X(43), Y(44 + FMath::RoundToFloat(FMath::Sin(T * 2) * 2)), 3 * S);
	Slant(X(12), Y(153), 158 * S, 19, S, 7, Lit); DrawRect(Aqua, X(12), Y(172), 158 * S, S); Put(Shown < 0 ? FString(TEXT("-----")) : Fit(M.Name, 146), 24, 154);
	if (bOwned) { const FDateTime Day(int64(G.Story.Medals.FindRef(Which) >> 4) * ETimespan::TicksPerDay); Put(B.Words[TEXT("date")], 18, 176, 0.7f); Ends(FString::Printf(TEXT("%d/%d/%d"), Day.GetMonth(), Day.GetDay(), Day.GetYear()), 162, 176); }
	else if (Shown >= 0) Put(B.Words[TEXT("hint")], 18, 176, 0.7f);

	// what it is for, in two lines
	Shape(X(12), Y(203), 456, 35, S, FIntVector4(0, 8, 0, 8), Ink(TEXT("12181C"), 0.92f)); DrawRect(Deep, X(12), Y(203), 448 * S, S);
	if (Shown >= 0) { FString Line; int Row = 0; TArray<FString> Words; M.Said.ParseIntoArray(Words, TEXT(" ")); for (const FString& W : Words) { if (Wide(Line + TEXT(" ") + W) > 434) { Put(Line, 22, 205 + 15 * Row++); Line.Reset(); } Line += (Line.IsEmpty() ? TEXT("") : TEXT(" ")) + W; } Put(Line, 22, 205 + 15 * Row); }

	// all of one sort, each in its bay
	int Own = 0; for (const int i : L) Own += State(G.Story, i) == M_OWNED; Slant(X(200), Y(36), 262 * S, 17, S, 7, Sheet); DrawRect(Deep, X(200), Y(53), 262 * S, S); Put(SORTS[G.MedalSort], 212, 37); Ends(FString::Printf(TEXT("%d/%d"), Own, L.Num()), 398, 37, 0.85f);
	for (int i = 0; i < 5; i++) { const bool bOn = i == G.MedalSort; DrawRect(bOn ? Aqua : Deep, X(410 + i * 9), Y(bOn ? 42 : 44), 6 * S, (bOn ? 6 : 3) * S); }
	const int Rows = (L.Num() + COLUMNS - 1) / COLUMNS, Top = FMath::Clamp(G.MedalAt / COLUMNS - 1, 0, FMath::Max(0, Rows - LINES));
	for (int i = Top * COLUMNS; i < FMath::Min(L.Num(), (Top + LINES) * COLUMNS); i++)
	{
		const int k = i - Top * COLUMNS, Here = Look(L[i]); const bool bOn = i == G.MedalAt; const float Px = 200 + k % COLUMNS * 37 + (1 - In) * (20 + k * 2), Py = 57 + k / COLUMNS * 36;
		Shape(X(Px + 2), Y(Py + 2), 35, 33, S, FIntVector4(5, 2, 5, 2), Shade); Panel(X(Px), Y(Py), 35, 33, S, FIntVector4(5, 2, 5, 2), bOn ? Lit : Sheet, bOn ? Aqua : Deep);
		if (Here >= 0) Medal(Here, X(Px + 2), Y(Py + 1), S); else { const FString No = FString::Printf(TEXT("%03d"), i + 1); Put(No, Px + 18 - Wide(No) / 2, Py + 8, bOn ? 0.8f : 0.28f); }
	}
	if (Rows > LINES) { DrawRect(Sheet, X(465), Y(57), 3 * S, 141 * S); DrawRect(Aqua, X(465), Y(57 + 141.f * Top / Rows), 3 * S, 141.f * LINES / Rows * S); }
}

void ARemasterHUD::DrawMedalGift(const ARemasterGame& G, int S) // held up while the game names it
{
	if (!G.MedalUp) return;
	const float T = GetWorld()->GetTimeSeconds(), Part = FMath::Clamp((T - G.MedalSince) / 0.35f, 0.f, 1.f), Up = 1 - FMath::Square(1 - Part), Cx = Canvas->SizeX / 2, Cy = Canvas->SizeY * 0.34f + (1 - Up) * 30 * S;
	for (int i = 0; i < 24; i++) { const float A = i * PI / 12 + T * 0.4f, R = (44 + (i % 2) * 8) * S * Up; DrawRect(Ink(i % 2 ? TEXT("5CCFC9") : TEXT("E8F4F2"), 0.75f * Part), Cx + FMath::Cos(A) * R - S, Cy + FMath::Sin(A) * R - S, 3 * S, 3 * S); }
	const int Big = 2 * S; Picture(TEXT("medals"), TEXT("ui"), FIntRect((G.MedalUp - 1) * 32, 0, G.MedalUp * 32, 32), Cx - 16 * Big, Cy - 16 * Big, Big);
}

// ---- the check ----

void ARemasterGame::CheckMedalRules()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { if (Got != Want) { Wrong++; UE_LOG(LogRemasterMedal, Error, TEXT("%s: %d, not %d"), What, Got, Want); } };
	if (!Medals) { UE_LOG(LogRemasterMedal, Error, TEXT("medals: no data; run convert/medals.py")); return; }
	const FStory Kept = Story; Story = FStory(); CheckMedals(); Is(TEXT("nothing at first"), MedalNumber(2) + MedalNumber(0), 0); Is(TEXT("to go"), MedalNumber(6), 255); int Sum = 0; for (const auto& L : Medals->Sorts) Sum += L.Num(); Is(TEXT("sorted"), Sum, 255);
	for (int i = 0; i < 4999; i++) Count(0); CheckMedals(); Is(TEXT("4999 steps"), State(Story, 7), M_NONE); Count(0); CheckMedals(); Is(TEXT("5000 steps"), State(Story, 7), M_EARNED); Is(TEXT("... only"), MedalNumber(2), 1);
	Become(Story, 7, M_OWNED); CheckMedals(); Is(TEXT("not twice"), State(Story, 7), M_OWNED); Is(TEXT("nor lost"), MedalNumber(3), 1);
	for (int i = 0; i < 30; i++) Story.Stored.Add(i, FMon()); for (int i = 0; i < 50; i++) CountCatch(i < 1); CheckMedals(); Is(TEXT("30 boxed"), State(Story, 46), M_EARNED); Is(TEXT("50 in a day"), State(Story, 50), M_EARNED); Is(TEXT("a fished one"), State(Story, 23), M_EARNED);
	Story.Records[DAY]--; CountCatch(false); Is(TEXT("a new day"), Story.Records[DAY_CATCHES], 1); Is(TEXT("the best day"), Story.Records[10029], 50);
	for (int i = 0; i < 4; i++) Story.Flags.Add(2660 + i); CheckMedals(); Is(TEXT("four signs"), State(Story, 16) >= M_EARNED, 0); Story.Flags.Add(2677); CheckMedals(); Is(TEXT("five signs"), State(Story, 16), M_EARNED);
	for (const int F : TOWNS) { CheckMedals(); Is(TEXT("not everywhere yet"), State(Story, 103) >= M_EARNED, 0); Story.Flags.Add(F); } CheckMedals(); Is(TEXT("every town"), State(Story, 103), M_EARNED); Is(TEXT("no bridge"), State(Story, 102) >= M_EARNED, 0);
	CountToday(DAY_EXP, 10051, 999999); CheckMedals(); Is(TEXT("a point too few"), State(Story, 128) >= M_EARNED, 0); CountToday(DAY_EXP, 10051, 1); Is(TEXT("no shiny one"), State(Story, 93) >= M_EARNED, 0); Story.Stored[3].bShiny = true; CheckMedals(); Is(TEXT("a million in a day"), State(Story, 128), M_EARNED); Is(TEXT("a shiny one"), State(Story, 93), M_EARNED);
	const TArray<int>& Ghosts = Medals->Catch.FindChecked(40); for (const int K : Ghosts) { CheckMedals(); Is(TEXT("some of a type"), State(Story, 40) == M_EARNED, 0); Story.Own(K); } CheckMedals(); Is(TEXT("all of a type"), State(Story, 40), M_EARNED);
	int Others = 0; for (int i = 0; i < 255; i++) if (Medals->All[i].Hint == 2 && Medals->All[i].Rank == 0) Others += State(Story, i) == M_NONE; Is(TEXT("a hint of the first rank left out"), MedalNumber(3) + MedalNumber(2) && Others > 0 && Medals->All[7].Hint == 2, 0);
	for (const int i : Medals->Sorts[3]) if (i != 254) Become(Story, i, M_OWNED); CheckMedals(); Is(TEXT("all challenges"), State(Story, 254), M_EARNED);
	Story = Kept; UE_LOG(LogRemasterMedal, Display, TEXT("medal check: %d wrong"), Wrong);
}
