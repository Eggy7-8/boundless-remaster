// Boundless's DexNav, as its code at 0x22138d0 in the ROM has it: who lives here, a search for one already seen, and the chain that makes the next one better. Where the ROM has each: notes/helpers/own/systems.md
#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterNav, Log, All);

namespace
{
constexpr float TILE = 100; const FIntPoint STEP[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
constexpr int ACROSS = 7, NAV_STEPS = 20, NEAR = 3, FAR = 9, MOST_SOUGHT = 999; // steps to walk there; how many of them the place is away
constexpr int CHANCES[6][6] = { { 0, 0, 10, 100, 0, 0 }, { 5, 10, 20, 50, 50, 0 }, { 10, 15, 30, 0, 100, 0 }, { 15, 20, 40, 0, 50, 50 }, { 20, 25, 50, 0, 0, 100 }, { 25, 30, 60, 0, 0, 50 } }; // of 100: Hidden Ability, held item, Egg move, then none, one or two perfect stats; three if none of these
FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }
constexpr int SHINES[] = { 0, 1, 2, 3, 4, 6 }; // more rolls for a shiny one, 1 in 4096 each, by the same six levels; from a chain of 50 on 4 more, from 100 on 12
int Tier(int Level) { return Level < 5 ? 0 : Level < 10 ? 1 : Level < 25 ? 2 : Level < 50 ? 3 : Level < 100 ? 4 : 5; }
int Bonus(int Chain) { return FMath::Min(Chain / 5, 10); }
}

// ---- the rules ----

TArray<const FDex::FMeet*> ARemasterGame::NavSlots(bool bWater) const // in the ROM's order: tall grass, dark grass, rustling grass; water, rippling water
{
	TArray<const FDex::FMeet*> R; const auto Add = [&](const TMap<int, FDex::FGrass>& Table) { if (const FDex::FGrass* G = Table.Find(Zone)) for (const FDex::FMeet& M : G->Pool().Slots) if (M.Index) R.Add(&M); };
	if (bWater) { Add(Dex.SurfWild); Add(Dex.Rippling); } else { Add(Dex.Wild); Add(Dex.DarkWild); Add(Dex.Shaking); }
	return R;
}

TArray<int> ARemasterGame::NavKinds(bool bWater) const { TArray<int> R; for (const FDex::FMeet* M : NavSlots(bWater)) R.AddUnique(M->Index); return R; }

FMon ARemasterGame::NavMeet(int Index, bool bWater, int& Stars)
{
	const int Chain = Story.ChainKind == Index ? Story.Chain + 1 : 1, (&Odds)[6] = CHANCES[Tier(FMath::Min(Story.Sought.FindRef(Index) + 1, MOST_SOUGHT))];
	int Low = 100, High = 1; for (const FDex::FMeet* S : NavSlots(bWater)) if (S->Index == Index) { Low = FMath::Min(Low, S->Low); High = FMath::Max(High, S->High); }
	const auto Lucky = [&](int Of100) { return Luck.RandHelper(100) < Of100; };
	FMon M = Dex.Make(Index, FMath::Min(100, Luck.RandRange(Low, High) + Bonus(Chain)), Luck); const FKind& K = Dex.Kinds[Index];
	M.bShiny = Luck.RandHelper(4096) < SHINES[Tier(FMath::Min(Story.Sought.FindRef(Index) + 1, MOST_SOUGHT))] + (Chain < 50 ? 0 : Chain < 100 ? 4 : 12) || Dex.Shines(Luck);
	if (K.Abilities[2] && Lucky(Odds[0])) M.Ability = K.Abilities[2];
	if (Lucky(Odds[1])) for (const int Item : K.Held) if (Item) { M.Item = Item; break; }
	if (Lucky(Odds[2])) if (const TArray<int> Eggs = Dex.EggMoves(Index); Eggs.Num()) if (const int Move = Eggs[Luck.RandHelper(Eggs.Num())]; !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == Move; }))
	{
		if (M.Moves.Num() < 4) M.Moves.AddDefaulted(); else Swap(M.Moves[0], M.Moves[3]);
		M.Moves.Last() = { Move, Dex.Moves[Move].PP };
	}
	int Roll = Luck.RandHelper(100); Stars = 0; while (Stars < 3 && Roll >= Odds[3 + Stars]) Roll -= Odds[3 + Stars++];
	for (int Left = Stars; Left > 0;) if (int& IV = M.IV[Luck.RandHelper(6)]; IV < 31) { IV = 31; Left--; }
	Dex.Heal(M); return M;
}

bool ARemasterGame::NavSeek(int Index, bool bWater) // a place for it that can be walked to; false: none near
{
	TMap<FIntPoint, int> Far = { { Hero.At, 0 } }; TArray<FIntPoint> Next = { Hero.At }, Fit;
	for (int i = 0; i < Next.Num(); i++)
	{
		const FIntPoint T = Next[i]; const int Away = Far[T]; const TCHAR On = Ground(T); if (Away >= NEAR && (bWater ? On == '~' : On == '"' || On == ':' || On == ',')) Fit.Add(T);
		if (Away < FAR) for (const FIntPoint& S : STEP) if (const FIntPoint To = T + S; !Far.Contains(To) && (bWater && bSurfing ? Ground(To) == '~' : !bSurfing && Free(To) && FMath::Abs(Height(To) - Height(T)) < 1.05f)) { Far.Add(To, Away + 1); Next.Add(To); }
	}
	if (!Fit.Num()) return false;
	OwnRules(); Nav = FNav(); Nav.Mon = NavMeet(Index, bWater, Nav.Stars); Nav.At = Fit[Luck.RandHelper(Fit.Num())]; Nav.Zone = Zone; Nav.Steps = NAV_STEPS; Nav.bWater = bWater; Nav.bOn = true; Speaker->Cry(Index);
	UE_LOG(LogRemasterNav, Display, TEXT("DexNav: %s, level %d, ability %s, %s, %d perfect, search level %d, chain %d; at %d,%d from %d,%d"), *Dex.Name(Nav.Mon), Nav.Mon.Level, *Dex.Abilities[Nav.Mon.Ability], *Dex.Moves[Nav.Mon.Moves.Last().Move].Name, Nav.Stars, Story.Sought.FindRef(Index), Story.Chain, Nav.At.X, Nav.At.Y, Hero.At.X, Hero.At.Y);
	return true;
}

void ARemasterGame::NavMeets() // the battle with it begins: it counts, however it ends
{
	const int Index = Nav.Mon.Index; int& Level = Story.Sought.FindOrAdd(Index); Level = FMath::Min(Level + 1, MOST_SOUGHT);
	Story.Chain = Story.ChainKind == Index ? FMath::Min(Story.Chain + 1, MOST_SOUGHT) : 1; Story.ChainKind = Index; Nav.bOn = false; Nav.bFight = true;
}

void ARemasterGame::NavEnds(bool bKept) { if (Nav.bFight && !bKept) Story.Chain = 0; Nav.bFight = false; } // lost or run from

bool ARemasterGame::NavStep()
{
	if (!Nav.bOn) return false;
	if (Nav.Zone == Zone && Hero.At == Nav.At && Story.Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) { NavMeets(); Met = Nav.Mon; bMet = true; WildKind = Nav.bWater ? 1 : 0; Seek(); return true; }
	if (Nav.Zone == Zone && --Nav.Steps > 0) return false;
	Nav.bOn = false; Story.Chain = 0; UE_LOG(LogRemasterNav, Display, TEXT("DexNav: it got away")); return Begin(10201);
}

void ARemasterGame::TickNav(float Seconds) // the grass or the water moves where it hides
{
	if (!Nav.bOn || Nav.Zone != Zone || Runner.On() || (Nav.Beat -= Seconds) > 0) return;
	Nav.Beat = 0.45f; Scatter(NavAt(), Nav.bWater ? Ink(TEXT("BFE6F0")) : Ink(TEXT("A9D66B")), 8, 80, 220);
}

FVector ARemasterGame::NavAt() const { return Base + FVector(Bent(FVector2D(Nav.At) + 0.5), Height(Nav.At) + 0.25f) * TILE; }

// ---- the screen ----

void ARemasterGame::OpenNav() { bMenu = false; NavPick = FMath::Clamp(NavPick, 0, FMath::Max(0, NavKinds(false).Num() + NavKinds(true).Num() - 1)); Turn(EScreen::Nav); } // the same one again

void ARemasterGame::PlayNav(int Along, int Across, int Side)
{
	const TArray<int> Kinds[] = { NavKinds(false), NavKinds(true) }; const int Num = Kinds[0].Num(), All = Num + Kinds[1].Num();
	if (Cancel()) return Turn(EScreen::None);
	if (Side && HasHabitats()) return OpenHabitats();
	if (!All) return;
	if (Across) NavPick = (NavPick + Across + All) % All;
	if (Along)
	{
		const bool bWater = NavPick >= Num; const int At = bWater ? NavPick - Num : NavPick, Column = At % ACROSS, To = At + Along * ACROSS, Here = bWater ? All - Num : Num;
		if (To >= 0 && To / ACROSS <= (Here - 1) / ACROSS) NavPick = (bWater ? Num : 0) + FMath::Min(To, Here - 1);
		else if (!bWater && Along > 0 && All > Num) NavPick = Num + FMath::Min(Column, All - Num - 1);
		else if (bWater && Along < 0 && Num) NavPick = FMath::Min((Num - 1) / ACROSS * ACROSS + Column, Num - 1);
	}
	if (!Confirm()) return;
	const bool bWater = NavPick >= Num; const int Index = Kinds[bWater][bWater ? NavPick - Num : NavPick];
	if (!Story.Seen.Contains(Index)) { Speaker->Play(SE_BUMP); return; }
	Turn(EScreen::None); bMenu = false; if (NavSeek(Index, bWater)) return;
	if (Kinds[!bWater].Contains(Index) && NavSeek(Index, !bWater)) return; // it lives on the other ground too
	Begin(10202);
}

void ARemasterHUD::DrawNav(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = GetWorld()->GetTimeSeconds(); const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, A); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Shade = Ink(TEXT("000000"), 0.5f);
	const TArray<int> Kinds[] = { G.NavKinds(false), G.NavKinds(true) }; const int Num = Kinds[0].Num(), All = Num + Kinds[1].Num(); const float In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe));
	DrawTech(S, X0, Y0, 19, G.Dex.Items[NAV_ITEM], G.Named(FString(TEXT("{btn:A} Search   ")) + (G.HasHabitats() ? TEXT("{btn:L}{btn:R} Habitats   ") : TEXT("")) + TEXT("{btn:B} Back")));
	if (G.HasHabitats()) { NavTabs(G, 0, S, X0, Y0); Put(G.Dex.Places.FindRef(G.Zone), 298 - Wide(G.Dex.Places.FindRef(G.Zone)), 6, 0.7f); } else Ends(G.Dex.Places.FindRef(G.Zone), 468, 6);

	const int Index = !All ? 0 : G.NavPick < Num ? Kinds[0][G.NavPick] : Kinds[1][G.NavPick - Num]; const bool bSeen = G.Story.Seen.Contains(Index), bCaught = G.Story.Caught.Contains(Index);
	for (int i = 0; i < 200; i++) { const float Left = X0 + 8 * S, Long = (176 - i / 8) * S; DrawRect(Ink(TEXT("12181C"), 0.92f), Left, Y(36 + i), Long, S); DrawRect(Deep, Left + Long, Y(36 + i), 2 * S, S); }
	DrawRect(Aqua, X(8), Y(36), 3 * S, 200 * S);
	for (int i = 0; i < 36; i++) { const float A = i * PI / 18 + T * 0.15f; DrawRect(Ink(TEXT("5CCFC9"), i % 3 ? 0.18f : 0.5f), X(91 + 50 * FMath::Cos(A)), Y(90 + FMath::RoundToFloat(50 * FMath::Sin(A))), (i % 3 ? 2 : 4) * S, (i % 3 ? 2 : 4) * S); }
	if (!bSeen) Write(TEXT("?"), X(91) - 15 * S, Y(56), 5 * S, 1, 0.35f, true);
	else { Shape(X(51), Y(134), 80, 8, S, FIntVector4(4, 4, 4, 4), Shade); if (G.Dex.Pictures.Contains(Index)) { FMon M; M.Index = Index; Front(G.Dex, M, X(91), Y(139), S, 150, 98, T); } }
	Slant(X(12), Y(145), 158 * S, 19, S, 7, Lit); DrawRect(Aqua, X(12), Y(164), 158 * S, S); Put(bSeen ? G.Dex.Kinds[Index].Name : TEXT("-----"), 24, 146); if (bCaught) Icon(23, X(146), Y(147), S);
	const bool bChain = Index && G.Story.ChainKind == Index && G.Story.Chain; const FString Hidden = Index && G.Dex.Kinds[Index].Abilities[2] ? G.Dex.Abilities[G.Dex.Kinds[Index].Abilities[2]] : FString(TEXT("-----"));
	const TPair<FString, FString> Lines[] = { { TEXT("Search Level"), bSeen ? FString::FromInt(G.Story.Sought.FindRef(Index)) : TEXT("-") }, { TEXT("Chain"), bChain ? FString::FromInt(G.Story.Chain) : TEXT("-") }, { TEXT("Level Bonus"), bChain ? FString::Printf(TEXT("+%d"), Bonus(G.Story.Chain + 1)) : TEXT("-") } };
	for (int i = 0; i < 3; i++) { Put(Lines[i].Key, 18, 167 + i * 15, 0.7f); Ends(Lines[i].Value, 164 - i * 2, 167 + i * 15); }
	Put(TEXT("Hidden Ability"), 18, 212, 0.7f); Ends(bCaught ? Hidden : TEXT("?"), 158, bCaught ? 223 : 212);

	// who lives here, by where it hides
	if (!All) Put(TEXT("No wild Pok\u00e9mon live here."), 212, 120, 0.7f);
	float Top = 36;
	for (int Part = 0, i = 0; Part < 2; Part++)
	{
		if (!Kinds[Part].Num()) continue;
		Slant(X(200), Y(Top), 262 * S, 17, S, 7, Sheet); DrawRect(Deep, X(200), Y(Top + 17), 262 * S, S); Put(Part ? TEXT("On the water") : TEXT("In the grass"), 212, Top + 1); Top += 21;
		int Met = 0; for (const int K : Kinds[Part]) Met += G.Story.Caught.Contains(K); const FString Got = FString::Printf(TEXT("%d/%d"), Met, Kinds[Part].Num()); Ends(Got, 452, Top - 20, 0.85f); Icon(23, X(434 - Wide(Got)), Y(Top - 20), S);
		for (int k = 0; k < Kinds[Part].Num(); k++, i++)
		{
			const int Who = Kinds[Part][k]; const bool bOn = i == G.NavPick, bKnown = G.Story.Seen.Contains(Who); const float Px = 204 + k % ACROSS * 37 + (1 - In) * (20 + k * 3), Py = Top + k / ACROSS * 35;
			Shape(X(Px + 2), Y(Py + 2), 35, 32, S, FIntVector4(5, 2, 5, 2), Shade); Panel(X(Px), Y(Py), 35, 32, S, FIntVector4(5, 2, 5, 2), bOn ? Lit : bKnown ? Sheet : Ink(TEXT("2B3A42")), bOn ? Aqua : Deep);
			const int Beat = bOn && bKnown && FMath::Frac(T * 3) >= 0.5f ? 32 : 0; Picture(FString::Printf(TEXT("mini%d"), Who), TEXT("ui"), FIntRect(0, Beat, 32, Beat + 32), X(Px + 2), Y(Py - 3), S, bKnown ? 1 : 0);
			if (G.Story.Caught.Contains(Who)) DrawRect(Aqua, X(Px + 28), Y(Py + 26), 3 * S, 3 * S);
		}
		Top += ((Kinds[Part].Num() - 1) / ACROSS + 1) * 35 + 3;
	}
}

void ARemasterHUD::DrawNavMark(const ARemasterGame& G, int S) // on the way: where it hides, and what the DexNav knows of it
{
	const auto& N = G.Nav; if (!N.bOn || N.Zone != G.Zone || G.Staging) return;
	const float T = GetWorld()->GetTimeSeconds(), W = Canvas->SizeX; const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264"));
	if (const FVector P = Project(G.NavAt()); P.Z > 0) for (const int Sx : { -1, 1 }) for (const int Sy : { -1, 1 })
	{
		const float R = (13 + FMath::RoundToFloat(FMath::Sin(T * 5) * 1.5f)) * S, Cx = P.X + Sx * R, Cy = P.Y + Sy * R * 0.8f, Long = 6 * S;
		DrawRect(Aqua, Sx < 0 ? Cx : Cx - Long, Sy < 0 ? Cy : Cy - 2 * S, Long, 2 * S); DrawRect(Aqua, Sx < 0 ? Cx : Cx - 2 * S, Sy < 0 ? Cy : Cy - Long, 2 * S, Long);
	}
	const float X0 = W - 178 * S, Y0 = 10 * S; const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	Slant(X0 + 3 * S, Y0 + 3 * S, 172 * S, 44, S, 10, Ink(TEXT("000000"), 0.4f)); Slant(X0, Y0, 172 * S, 44, S, 10, Ink(TEXT("101317"), 0.94f)); DrawRect(Deep, X0, Y(44), 172 * S, 2 * S); DrawRect(Aqua, X0, Y(44), 172 * S * N.Steps / NAV_STEPS, 2 * S);
	const FKind& K = G.Dex.Kinds[N.Mon.Index]; const bool bRare = K.Abilities[2] && N.Mon.Ability == K.Abilities[2];
	Picture(FString::Printf(TEXT("mini%d"), N.Mon.Index), TEXT("ui"), FIntRect(0, 0, 32, 32), X(12), Y(4), S);
	Write(FString::Printf(TEXT("%s  Lv.%d"), *K.Name, N.Mon.Level), X(48), Y(4), S, 99, 1, true); Write(bRare ? FString(TEXT("Hidden Ability")) : G.Dex.Abilities[N.Mon.Ability], X(48), Y(23), S, 99, 0.75f, true);
	for (int i = 0; i < 3; i++) for (int r = 0; r < 7; r++) { const int Wide2 = r < 4 ? 1 + 2 * r : 13 - 2 * r; DrawRect(i < N.Stars ? Aqua : Ink(TEXT("5CCFC9"), 0.22f), X(138 + i * 9 - Wide2 / 2), Y(27 + r), Wide2 * S, S); } // how many perfect stats
	if (N.Mon.bShiny) FBattleFieldFx::StampRomFx(*this, ERomFx::Star, X(158), Y(13), 16 * S, SHINY_INK);
}

// ---- the check ----

void ARemasterGame::CheckNav()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, double Got, double Low, double High) { if (Got < Low || Got > High) { Wrong++; UE_LOG(LogRemasterNav, Error, TEXT("%s: %.2f, not %.2f to %.2f"), What, Got, Low, High); } };
	const FStory Kept = Story; const int Was = Zone; Zone = 437; const TArray<int> Grass = NavKinds(false); Is(TEXT("kinds in Route 19's grass"), Grass.Num(), 3, 20); int Picture = 0;
	for (const auto* Table : { &Dex.Wild, &Dex.DarkWild, &Dex.Shaking, &Dex.SurfWild, &Dex.Rippling }) for (const auto& Z : *Table) for (const auto& Pool : Z.Value.Seasons) for (const FDex::FMeet& M : Pool.Slots) Picture += M.Index && !Dex.Pictures.Contains(M.Index);
	Is(TEXT("without a picture"), Picture, 0, 0);
	const int Who = Grass.IsValidIndex(0) ? Grass[0] : 504; int Low = 100, High = 0; for (const FDex::FMeet* M : NavSlots(false)) if (M->Index == Who) { Low = FMath::Min(Low, M->Low); High = FMath::Max(High, M->High); }
	constexpr int TIMES = 4000;
	for (int Step = 0; Step < 6; Step++)
	{
		const int Before[] = { 0, 4, 9, 24, 49, 99 }; Story.Sought.Add(Who, Before[Step]); Story.ChainKind = Who; Story.Chain = Step * 10; const int More = FMath::Min((Step * 10 + 1) / 5, 10); double Stars[4] = {}, Hidden = 0; int Off = 0;
		for (int i = 0; i < TIMES; i++) { int N = 0; const FMon M = NavMeet(Who, false, N); Stars[N] += 100. / TIMES; Hidden += (M.Ability == Dex.Kinds[Who].Abilities[2] && Dex.Kinds[Who].Abilities[2]) * 100. / TIMES; int Best = 0; for (int V : M.IV) Best += V == 31; Off += Best < N || M.Level < Low + More || M.Level > High + More || M.Moves.Num() > 4 || !M.Moves.Num(); }
		Is(TEXT("levels, stats and moves"), Off, 0, 0); for (int n = 0; n < 3; n++) Is(TEXT("perfect stats"), Stars[n], CHANCES[Step][3 + n] - 3, CHANCES[Step][3 + n] + 3); if (Dex.Kinds[Who].Abilities[2]) Is(TEXT("Hidden Ability"), Hidden, CHANCES[Step][0] - 3, CHANCES[Step][0] + 3);
	}
	Story.Sought.Reset(); Story.Chain = 0; Nav = FNav(); Nav.Mon.Index = Who; for (int i = 0; i < 3; i++) { NavMeets(); NavEnds(true); } Is(TEXT("a chain"), Story.Chain, 3, 3); Is(TEXT("a search level"), Story.Sought[Who], 3, 3);
	Nav.Mon.Index = Who + 1; NavMeets(); Is(TEXT("another kind"), Story.Chain, 1, 1); NavEnds(false); Is(TEXT("ran"), Story.Chain, 0, 0); NavEnds(false); Is(TEXT("search level stays"), Story.Sought[Who], 3, 3);
	Story = Kept; Zone = Was; Nav = FNav(); UE_LOG(LogRemasterNav, Display, TEXT("DexNav check: %d wrong"), Wrong);
}
