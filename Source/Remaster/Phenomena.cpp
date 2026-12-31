// Who lives in the grass, and what stirs there: the ROM's climbing chance of a wild Pokemon, and rustling grass, dust clouds, rippling water and flying shadows (its overlay 36)
#include "RemasterGame.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterStir, Log, All);

namespace
{
constexpr float TILE = 100, BEAT = 0.15f; constexpr int STIR_STEPS = 20, STIR_CHANCE = 10, REACH = 5; constexpr int LEAF = 4, SHADE = 7, RING = 8; // the kinds of spark in Weather.cpp
}

// ---- the rules ----

bool ARemasterGame::FClimb::Step(int Setting, FRandomStream& Luck) // a step where some live; Setting: the "rate" of the zone's table, which is a line of the ROM's own table (overlay 36, 0x50c94)
{
	static constexpr int By[12][4] = { { 3, 1, 13, 2 }, { 3, 1, 19, 2 }, { 2, 3, 13, 3 }, { 2, 2, 19, 2 }, { 5, 1, 31, 2 }, { 5, 1, 31, 2 }, { 2, 18, 7, 8 }, { 2, 9, 7, 4 }, { 2, 3, 13, 3 }, { 1, 12, 7, 3 }, { 1, 9, 7, 3 }, { 2, 3, 13, 3 } }; // how much it climbs, every how many steps, up to, after how many
	if (Setting <= 0) return false;
	const int (&B)[4] = By[Setting <= 12 ? Setting - 1 : 0]; if (++Steps <= B[3]) return false;
	if (++Block >= B[1]) { Block = 0; Chance = FMath::Min(Chance + B[0], B[2]); }
	return Luck.RandHelper(100) <= Chance;
}

bool ARemasterGame::Rustle() // a step where wild Pokemon live
{
	if (RepelsAll() || !Story.Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) return false;
	const TCHAR On = Ground(Hero.At); const int Kind = bSurfing ? (On == '~' ? 1 : -1) : On == ':' ? 3 : On == '"' || On == ',' ? 0 : -1, Type = Kind < 0 ? 0 : Kind == 1 ? 3 : On == ',' ? 2 : 1;
	if (Type != Lure.Type) { Lure = {}; Lure.Type = Type; } // onto other ground: from the start
	const FDex::FGrass* W = Type ? (Kind == 1 ? Dex.SurfWild : Kind == 3 ? Dex.DarkWild : Dex.Wild).Find(Zone) : nullptr; if (!W || !Lure.Step(W->Pool().Rate, Luck)) return false;
	FMon Wild = Dex.Meet(Luck, Zone, Kind); if (Story.RepelSteps && !RepelAllows(Wild)) return false;
	Encounter(MoveTemp(Wild), Kind, Kind == 3 && SendsTwo() && Luck.RandHelper(100) < 40); return true; // two of 40 in 100 in dark grass
}

void ARemasterGame::Encounter(FMon&& Wild, int Kind, bool bTwo) // Kind: as FDex::Meet has it; beside a partner there are always two
{
	Lure = {}; Met = MoveTemp(Wild); bMet = true; WildKind = Kind == 1 || Kind == 5; Ally = WildKind ? 0 : Alongside();
	if (Ally || bTwo) { Met2 = Dex.Meet(Luck, Zone, Kind); bPaired = true; } Seek();
}

TCHAR ARemasterGame::Stirs(FIntPoint T) const // what can show there: " grass, ',' a dust cloud, ~ water, . a shadow on a bridge; 0: nothing
{
	const TCHAR On = Ground(T); if (bSurfing) return On == '~' && Dex.Rippling.Contains(Zone) ? On : 0; // shortcut: ripples only while surfing; when a rod can be cast into them (the ROM's rippling_fishing table)
	return Dex.Shaking.Contains(Zone) && (On == '"' || On == ',' || (On == '.' && !Dex.Wild.Contains(Zone))) ? On : 0; // a zone with this table alone is a bridge
}

bool ARemasterGame::StirUp() // somewhere in one half of the 11 by 11 tiles around the player
{
	const int Half = Luck.RandHelper(4); TArray<FIntPoint> Fit;
	for (int Y = Half == 2 ? 0 : -REACH; Y <= (Half == 3 ? 0 : REACH); Y++) for (int X = Half == 0 ? 0 : -REACH; X <= (Half == 1 ? 0 : REACH); X++)
		if (const FIntPoint T = Hero.At + FIntPoint(X, Y); T != Hero.At && Stirs(T) && !People.ContainsByPredicate([&](const FFigure& F) { return F.At == T; })) Fit.Add(T);
	if (!Fit.Num()) return false;
	Stir = {}; Stir.At = Fit[Luck.RandHelper(Fit.Num())]; Stir.Kind = Stirs(Stir.At); Stir.bOn = true;
	UE_LOG(LogRemasterStir, Display, TEXT("something stirs at %d,%d (%c), the player at %d,%d"), Stir.At.X, Stir.At.Y, Stir.Kind, Hero.At.X, Hero.At.Y); return true;
}

int ARemasterGame::StirItem(TCHAR Kind, int Zone, FRandomStream& Luck) // what lies there instead of a Pokemon; 0: one is there
{
	if ((Kind != ',' && Kind != '.') || Luck.RandHelper(100) < (Kind == ',' ? 40 : 20)) return 0;
	const int Roll = Luck.RandHelper(1000); static constexpr int Stones[] = { 80, 81, 82, 83, 84, 85, 107, 108, 109, 110 };
	if (Kind == '.') return Roll < 900 ? 565 + Luck.RandHelper(6) : 571; // the wings, or a Pretty Wing
	if (Zone >= 503 && Zone <= 505) return 72 + Luck.RandHelper(4); // Relic Passage: shards
	return Roll < 100 ? Stones[Luck.RandHelper(10)] : Roll < 950 ? 548 + Luck.RandHelper(17) : 229; // a stone, a gem or an Everstone
}

bool ARemasterGame::StirStep()
{
	if (Stir.bOn)
	{
		if (Hero.At == Stir.At)
		{
			if (!Story.Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) return false;
			Stir.bOn = false; Count(112); Stir.Item = StirItem(Stir.Kind, Zone, Luck); if (Stir.Item) { UE_LOG(LogRemasterStir, Display, TEXT("item %d lay there"), Stir.Item); return Begin(10133); }
			const int Kind = Stir.Kind == '~' ? 5 : 4; Encounter(Dex.Meet(Luck, Zone, Kind), Kind, false); return true;
		}
		if (!Stirs(Stir.At) || People.ContainsByPredicate([&](const FFigure& F) { return F.At == Stir.At; })) Stir.bOn = false; // someone walked in, or the player left the water
		return false;
	}
	if (!Story.Badges.Contains(0) || Nav.bOn || ++StirSteps < STIR_STEPS) return false;
	if (Luck.RandHelper(100) >= STIR_CHANCE || StirUp()) StirSteps = 0; return false;
}

// ---- how it looks and sounds ----

void ARemasterGame::TickStir(float Seconds)
{
	if (!Stir.bOn || Runner.On() || Staging || bMenu || OnShow != EScreen::None) return;
	const FVector At = Base + FVector(Bent(FVector2D(Stir.At) + 0.5), Height(Stir.At) + 0.03f) * TILE; Stir.Time += Seconds;
	if (Stir.Kind == '"') // the plant itself is thrown to and fro, then rests
	{
		const float Past = FMath::Fmod(Stir.Time, 8 * BEAT), Hard = FMath::Max(0.f, 1 - Past / 0.85f); PressGrass[2] = { At + FVector(FMath::Sin(Past * 30) * 45, 12, 0), 0.40f, 2.6f * Hard };
	}
	if ((Stir.Beat -= Seconds) > 0) return;
	const int N = Stir.Beats++ % 8; Stir.Beat = BEAT; auto& L = WeatherLuck;
	const auto Any = [&](float A, float B) -> float { return L.FRandRange(A, B); };
	if (!N) // the ROM's sound for each, softer from farther away
	{
		static constexpr float Loud[] = { 1, 1, 0.71f, 0.71f, 0.47f, 0.31f }; const FIntPoint D = Stir.At - Hero.At; const int Away = FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y));
		Speaker->Play(Stir.Kind == '"' ? 1749 : Stir.Kind == '~' ? 1750 : Stir.Kind == '.' ? 1751 : 1752, false, 0, Away < 6 ? Loud[Away] : 0.2f);
	}
	if (Sparks.Num() > 140) return;
	if (Stir.Kind == '"')
	{
		if (N < 5) for (int i = 0; i < 5; i++) { const float Life = Any(0.45f, 0.75f); Sparks.Add({ At + FVector(Any(-34, 34), Any(-20, 20), Any(35, 60)), FVector(Any(-110, 110), Any(-20, 20), Any(110, 230)), Life, Life, 13, 260, FLinearColor(0.30f, 0.52f, 0.07f), LEAF }); }
	}
	else if (Stir.Kind == '~')
	{
		if (N % 4 == 0) Sparks.Add({ At, FVector::ZeroVector, 1.1f, 1.1f, 80, 0, FLinearColor(0.80f, 0.93f, 0.97f, 0.95f), RING });
		if (N < 5) for (int i = 0; i < 2; i++) Sparks.Add({ At + FVector(Any(-25, 25), Any(-15, 15), 4), FVector(Any(-45, 45), 0, Any(70, 130)), 0.45f, 0.45f, 7, 260, FLinearColor(0.75f, 0.90f, 0.95f, 0.9f), 0 });
	}
	else if (Stir.Kind == ',') for (int i = 0; i < (N < 6 ? 3 : 0); i++) { const float Life = Any(0.5f, 0.8f); Sparks.Add({ At + FVector(Any(-34, 34), Any(-18, 18), Any(4, 14)), FVector(Any(-90, 90), 0, Any(110, 290)), Life, Life, Any(20, 34), 0, FLinearColor(0.50f, 0.38f, 0.23f), 1 }); }
	else if (!N) Sparks.Add({ At + FVector(-95, 0, 0), FVector(330, 0, 0), 1.1f, 1.1f, 100, 0, FLinearColor(0, 0, 0, 0.55f), SHADE }); // a bird's shadow glides over the tile
}

// ---- the check ----

void ARemasterGame::CheckStir()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, double Got, double Low, double High) { if (Got < Low || Got > High) { Wrong++; UE_LOG(LogRemasterStir, Error, TEXT("%s: %.2f, not %.2f to %.2f"), What, Got, Low, High); } };
	FRandomStream With(7); const auto Up = [&](int Setting, int Steps) { FClimb C; for (int i = 0; i < Steps; i++) C.Step(Setting, With); return C.Chance; };
	Is(TEXT("setting 1 after 2 steps"), Up(1, 2), 0, 0); Is(TEXT("after 3"), Up(1, 3), 3, 3); Is(TEXT("after 20"), Up(1, 20), 13, 13); Is(TEXT("setting 7 after 25"), Up(7, 25), 0, 0); Is(TEXT("after 26"), Up(7, 26), 2, 2); Is(TEXT("setting 10 after 200"), Up(10, 200), 7, 7);
	double Long = 0; for (int i = 0; i < 4000; i++) { FClimb C; while (!C.Step(1, With)) Long += 1 / 4000.; } Is(TEXT("steps on Route 19 until one comes"), Long, 8, 12);
	int Early = 0; for (int i = 0; i < 1000; i++) { FClimb C; Early += C.Step(1, With) || C.Step(1, With); } Is(TEXT("in the first two steps"), Early, 0, 0);
	int None[2] = {}, Odd = 0; for (int i = 0; i < 4000; i++) for (int k = 0; k < 2; k++) { const int I = StirItem(k ? '.' : ',', 333, With); None[k] += !I; Odd += I && !(Dex.Items.IsValidIndex(I) && Dex.Items[I].Len()); }
	Is(TEXT("a Pokemon in a dust cloud"), None[0] / 40., 37, 43); Is(TEXT("under a shadow"), None[1] / 40., 17, 23); Is(TEXT("items without a name"), Odd, 0, 0); Is(TEXT("grass has no items"), StirItem('"', 437, With), 0, 0);
	for (const auto& Z : Dex.Shaking) Is(TEXT("slots of rustling grass"), Z.Value.Pool().Slots.Num(), 12, 12); for (const auto& Z : Dex.Rippling) Is(TEXT("slots of rippling water"), Z.Value.Pool().Slots.Num(), 5, 5);
	const FDex::FGrass* In = Dex.Shaking.Find(253); int Strange = !In; for (int i = 0; In && i < 200; i++) { const int Who = Dex.Meet(With, 253, 4).Index; Strange += !In->Pool().Slots.ContainsByPredicate([&](const FDex::FMeet& M) { return M.Index == Who; }); } Is(TEXT("others than the table's"), Strange, 0, 0);
	UE_LOG(LogRemasterStir, Display, TEXT("stir check: %d wrong"), Wrong);
}
