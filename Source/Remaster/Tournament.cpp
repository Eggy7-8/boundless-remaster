// The Pokemon World Tournament: the commands its scripts have to themselves. shortcut: only the one the story asks for, Driftveil's; when the big ones open after the Champion
#include "RemasterGame.h"
#include "Staging.h"
#include "Engine/Canvas.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterCup, Log, All);

constexpr int DRIFTVEIL = 11, ENTRY = 3, POINTS = 0x7F10; // POINTS: Battle Points, among the variables, where the ROM has none

struct FCup
{
	int Round = 0, Which = 0, Category = 0, Style = 0, Result = 0, Standing = 0; bool bPicks = false; TArray<int> Picks; TArray<FString> Others; // Round: 0 to 1 at the desk, 2 to 4 are battles, 5: won; Others: the four who are not met
	int Foe(const ARemasterGame& G) const { return Round <= 2 ? 824 + FMath::Clamp(G.Story.Vars.FindRef(0x4030), 0, 2) : G.Dex.Trainers.Num() - (Round == 3 ? 2 : 1); } // battle.py puts Cheren and Colress last
	int Looks() const { static const int All[] = { 291, 223, 250 }; return All[FMath::Clamp(Round - 2, 0, 2)]; }
};

// The board with the eight who take part; who is out is grey
struct FBoardShow : FStaging
{
	TArray<FString> Who; int Round; FBoardShow(ARemasterGame& Game, TArray<FString> Names, int At) : FStaging(Game), Who(MoveTemp(Names)), Round(At) {}
	virtual bool Tick(float Seconds) override { Time += Seconds; return Time < 0.5f || !(G.Confirm() || G.Cancel()); }
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float Seconds) override {}
	virtual void Draw(ARemasterHUD& On, int S) override
	{
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY, In = FMath::Clamp(Time / 0.3f, 0.f, 1.f), Bw = 88 * S, Bh = 22 * S, Mid = W / 2, Top = H / 2 - 86 * S; const FLinearColor Gold(0.9f, 0.55f, 0.08f, In), Dull(0.12f, 0.16f, 0.24f, In);
		On.DrawRect(FLinearColor(0.004f, 0.01f, 0.03f, 0.94f * In), 0, 0, W, H); On.DrawRect(Gold, Mid - 150 * S, Top - 12 * S, 300 * S, S);
		const FString Title = TEXT("Driftveil Tournament"); On.Write(Title, Mid - Title.Len() * 3 * S, Top - 30 * S, S, 999, In, true);
		// slots 0 to 3 stand on the left from above, 4 to 7 on the right; 0 plays 1, then the winner of 2 and 3, and on the other side the same
		const auto Lives = [&](int i, int R) { return R < 1 || (i % 2 == 0 && (R < 2 || i % 4 == 0)); };
		for (int i = 0; i < 8; i++)
		{
			const bool bRight = i > 3, bIn = Lives(i, Round); const float X = bRight ? Mid + 150 * S - Bw : Mid - 150 * S, Y = Top + i % 4 * 42 * S + 8 * S, Side = bRight ? -1 : 1, Edge = bRight ? X : X + Bw;
			On.DrawRect(FLinearColor(bIn ? 0.05f : 0.015f, bIn ? 0.11f : 0.02f, bIn ? 0.26f : 0.03f, In), X, Y, Bw, Bh); On.DrawRect(i == 0 ? Gold : FLinearColor(0.2f, 0.45f, 0.8f, bIn ? In : 0.3f * In), bRight ? X + Bw - 3 * S : X, Y, 3 * S, Bh);
			On.Write(Who[i], X + 10 * S, Y + 4 * S, S, 999, In * (bIn ? 1 : 0.4f), true);
			// the way on: out, to the middle of the pair, and once more
			const auto Line = [&](float X0, float Y0, float X1, float Y1, bool bLit) { On.DrawRect(bLit ? Gold : Dull, FMath::Min(X0, X1), FMath::Min(Y0, Y1), FMath::Abs(X1 - X0) + 2 * S, FMath::Abs(Y1 - Y0) + 2 * S); };
			const float Y1 = Y + Bh / 2, Pair = Top + (i % 4 / 2 * 84 + 21 + 19) * S, All = Top + (42 + 40) * S, A = Edge + Side * 16 * S, B = Edge + Side * 34 * S, C = Mid; const bool bWon = Round >= 1 && Lives(i, 1), bTwice = Round >= 2 && Lives(i, 2);
			Line(Edge, Y1, A, Y1, bWon); Line(A, Y1, A, Pair, bWon); if (i % 2 == 0) { Line(A, Pair, B, Pair, bTwice); Line(B, Pair, B, All, bTwice); } if (i % 4 == 0) Line(B, All, C, All, false);
		}
	}
};

void FRunner::Cup(int What, const int* A)
{
	auto& C = Game.Cup; const auto Set = [&](int V) { Var(A[0]) = V; };
	if (What == 1000) { C = MakeShared<FCup>(); return; }
	if (What == 1002) return Set(C.IsValid());
	if (What == 1006) { Var(A[1]) = A[0] == DRIFTVEIL; return; }
	if (What == 1007) { Var(A[1]) = 0; return; }
	if (!C) { if (What == 1023) { Var(A[0]) = Var(A[1]) = Var(A[2]) = 0; } return; }
	const FTrainer& Foe = Game.Dex.Trainers[C->Foe(Game)]; const auto Names = [&] { Words.Add(0, Foe.Name); Words.Add(1, Foe.Name); };
	const auto Line = [&](int Which) { if (bNow) return; if (const auto* T = Game.Dex.Speech.Find(C->Foe(Game))) if (const FSaid* All = T->Find(10 + Which)) { FSaid Said = *All; for (FString& S : Said) S.ReplaceInline(TEXT("{w1}"), *Foe.Name); Game.Say(Said); Wait = EWait::Message; UE_LOG(LogRemasterCup, Display, TEXT("%s: %s"), *Foe.Name, *Said[0].Replace(TEXT("\n"), TEXT(" "))); } };
	switch (What)
	{
	case 1001: C.Reset(); Game.Lent.Reset(); return;
	case 1003: C->Round = A[0]; return; case 1004: return Set(C->Round);
	case 1009: C->Style = A[0]; return; case 1010: return Set(C->Style);
	case 1011: C->Which = A[0]; return; case 1012: return Set(C->Which);
	case 1015: C->Category = A[0]; return; case 1016: return Set(C->Category);
	case 1005: // who takes part: the four who are only on the board are drawn
		C->Others.Reset(); while (C->Others.Num() < 4 && Game.Dex.CupNames.Num() > 4) C->Others.AddUnique(Game.Dex.CupNames[Game.Luck.RandHelper(Game.Dex.CupNames.Num())]); return;
	case 1008: case 1014: case 1018: case 1022: case 1025: case 1048: break;
	case 1019: return Set(C->Standing);
	case 1020: Game.Story.Vars.FindOrAdd(POINTS)++; return Set(1);
	case 1023: Var(A[0]) = Var(A[1]) = Var(A[2]) = 0; return;
	case 1024: return Set(ENTRY);
	case 1040: return Set(C->Looks());
	case 1041: return Line(A[0] ? A[0] : C->Round - 2);        // 0: before the battle, other words in each round
	case 1043: return Line(7);
	case 1042: // the player's own three as they were chosen, healthy; nothing that happens to them stays
	{
		if (bNow) return; const int By = C->Foe(Game); Game.Lent.Reset(); Game.LentBag.Reset(); for (int i : C->Picks) if (Game.Story.Party.IsValidIndex(i)) { Game.Lent.Add(Game.Story.Party[i]); Game.Dex.Heal(Game.Lent.Last()); }
		if (C->Round > 2) // the first of their choice for certain, two of the others
		{
			TArray<TArray<int>>& Team = Game.Dex.Trainers[By].Team; if (!Game.Dex.CupPools.Contains(By)) Game.Dex.CupPools.Add(By, Team);
			TArray<TArray<int>> Pool = Game.Dex.CupPools[By]; Team = { Pool[0] }; Pool.RemoveAt(0); while (Team.Num() < ENTRY && Pool.Num()) { const int i = Game.Luck.RandHelper(Pool.Num()); Team.Add(Pool[i]); Pool.RemoveAt(i); }
		}
		static const int Tunes[] = { 1262, TUNE_LEADER, 1254 }; Game.CupTune = Tunes[FMath::Clamp(C->Round - 2, 0, 2)];
		Game.Foe = By; Game.Foe2 = Game.Ally = 0; C->Result = A[0]; C->bPicks = false; Game.Seek(); Wait = EWait::Cup; return;
	}
	case 1044: Words.Add(A[0], TEXT("Driftveil Tournament")); return;
	case 1045: Words.Add(A[0], Foe.Name); return;
	case 1046: return Set(0);                                    // 2 would be back out: asked with the Pokemon below
	case 1047:
	{
		if (bNow) return; const auto& T = Game.Dex.Trainers; const int N = T.Num(); TArray<FString> Who = { Game.Story.Name, T[824].Name, T[N - 2].Name, C->Others.IsValidIndex(0) ? C->Others[0] : FString(), T[N - 1].Name }; for (int i = 1; i < 4; i++) Who.Add(C->Others.IsValidIndex(i) ? C->Others[i] : FString());
		Game.Staging = MakeUnique<FBoardShow>(Game, Who, FMath::Min(A[0], 2)); Wait = EWait::Film; return;
	}
	default: return;                                             // shortcut: the hall's lights, faces on its screen and the crowd's noise are left out; when the hall is made like the ROM's
	}
	if (What != 1048) return Set(0);
	if (bNow) return; C->Result = A[0]; C->bPicks = true; C->Picks.Reset(); Wait = EWait::Cup; CupReady();
}

bool FRunner::CupReady() // after a battle; and between the questions who takes part
{
	auto& C = *Game.Cup;
	if (!C.bPicks) { if (Game.Fight || Game.Turning) return false; Game.CupTune = 0; Var(C.Result) = Game.bWon; UE_LOG(LogRemasterCup, Display, TEXT("round %d %s, %d standing"), C.Round - 1, Game.bWon ? TEXT("won") : TEXT("lost"), C.Standing); return true; }
	if (Game.Rows.Num()) return false;
	const auto& Party = Game.Story.Party; int Whole = 0; for (const FMon& M : Party) Whole += !M.IsEgg(); const int Most = FMath::Min(ENTRY, Whole);
	if (Game.bCupAsked)
	{
		Game.bCupAsked = false;
		if (Game.Chosen >= 0) C.Picks.AddUnique(Game.Chosen); else if (C.Picks.Num()) C.Picks.Pop(); else { Game.bHold = false; Game.Pages.Reset(); Var(C.Result) = 0; return true; }
		if (C.Picks.Num() == Most) { Game.bHold = false; Game.Pages.Reset(); Var(C.Result) = 1; return true; }
	}
	TArray<FString> Rows; TArray<int> Values; for (int i = 0; i < Party.Num(); i++) if (!C.Picks.Contains(i) && !Party[i].IsEgg()) { Rows.Add(FString::Printf(TEXT("%s  Lv. %d"), *Game.Dex.Name(Party[i]), Party[i].Level)); Values.Add(i); }
	Rows.Add(TEXT("Back")); Values.Add(-1); Game.Say({ FString::Printf(TEXT("Which Pok\u00E9mon will take part?\nNo. %d of %d"), C.Picks.Num() + 1, Most) }); Game.bHold = true; Game.Ask(Rows, Values, 0, -1); Game.bCupAsked = true; return false;
}

void ARemasterGame::CountCup() { if (Cup) { Cup->Standing = 0; for (const FMon& M : Lent) Cup->Standing += M.Now > 0; } } // before what was lent is gone
