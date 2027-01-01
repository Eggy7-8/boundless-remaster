// The pause menu: Gamma Emerald's composition (big entries in the middle, small ones below, the game behind) in Black 2's black and technical aqua.
#include "RemasterGame.h"
#include "Engine/Canvas.h"

// where each entry stands on the 480 by 270 middle
static FIntPoint PauseAt(int What, const TArray<FCell>& Cells)
{
	const auto Has = [&](int Which) { return Cells.ContainsByPredicate([&](const FCell& C) { return C.Type == Which; }); };
	if (const int Above[] = { DO_DEX, NAV_ITEM, DO_PARTY, DO_BAG, DO_SAVE }; Has(NAV_ITEM)) for (int i = 0; i < 5; i++) if (Above[i] == What) return FIntPoint(48 + 96 * i, 82);
	if (const int Below[] = { DO_CARD, MEDAL_ITEM, DO_DEBUG, DO_BUTTONS, DO_QUIT }; Has(MEDAL_ITEM)) for (int i = 0; i < 5; i++) if (Below[i] == What) return FIntPoint(52 + 94 * i, 228);
	switch (What)
	{
	case DO_DEX: return FIntPoint(69, 82);
	case DO_PARTY: return FIntPoint(183, 82);
	case DO_BAG: return FIntPoint(297, 82);
	case DO_SAVE: return FIntPoint(411, 82);
	case DO_CARD: return FIntPoint(66, 228);
	case DO_DEBUG: return FIntPoint(182, 228);
	case DO_BUTTONS: return FIntPoint(298, 228);
	default: return FIntPoint(414, 228);
	}
}

void ARemasterGame::MovePause(const TArray<FCell>& Cells, FIntPoint Direction)
{
	const FIntPoint From = PauseAt(Cells[Row].Type, Cells);
	int Best = Row, Cost = MAX_int32;
	for (int i = 0; i < Cells.Num(); i++)
	{
		if (i == Row || Cells[i].Type == DO_FIGHT) continue; // a test's, picked by its name
		const FIntPoint Delta = PauseAt(Cells[i].Type, Cells) - From;
		const int Forward = Delta.X * Direction.X + Delta.Y * Direction.Y;
		const int Side = FMath::Abs(Delta.X * Direction.Y - Delta.Y * Direction.X);
		// Wrap only when there is no button ahead.
		const int Score = Forward > 0 ? Forward + 2 * Side : 2048 + 4 * Forward + 2 * Side;
		if (Score < Cost) { Cost = Score; Best = i; }
	}
	Row = Best;
}

void ARemasterHUD::DrawPause(const ARemasterGame& G, float Alpha)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY;
	const int S = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
	const float X0 = FMath::FloorToFloat((W - 480 * S) / 2), Y0 = FMath::FloorToFloat((H - 270 * S) / 2);
	const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V * S); };
	const auto Y = [&](float V) { return Y0 + FMath::RoundToFloat(V * S); };
	const auto Ink = [&](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A * Alpha; return C; };
	const auto Put = [&](const FString& Text, float Px, float Py, bool bLight = true, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A * Alpha, bLight); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Faint = Ink(TEXT("5CCFC9"), 0.30f), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("101317"), 0.95f);

	// how long it has been open: the entries come in one after another
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now - PauseSeen > 0.1) PauseSince = Now;
	PauseSeen = Now;
	const auto Come = [&](int Turn) { return float(1 - FMath::Square(1 - FMath::Clamp((Now - PauseSince - Turn * 0.035) / 0.2, 0.0, 1.0))); };

	// the game behind a near-black sheet with a thin grid, and two slanting bands at the sides
	DrawRect(Ink(TEXT("07090B"), 0.80f), 0, 0, W, H);
	const int Grid = 16 * S;
	for (float V = FMath::Fmod(X0, float(Grid)); V < W; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), V, 0, S, H);
	for (float V = FMath::Fmod(Y0, float(Grid)); V < H; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), 0, V, W, S);
	const float Drift = FMath::RoundToFloat(float(FMath::Fmod(Now * 3, 6.0))), Far = 60 * (1 - Come(0));
	for (int y = 0; y < H; y += 2 * S)
	{
		const float Lean = FMath::FloorToFloat((H - y) / (4.f * S)) * S;
		for (const float At : { X0 - (58 + Far) * S, W - X0 - (30 - Far) * S })
		{
			DrawRect(Ink(TEXT("5CCFC9"), 0.07f), At + Lean - Drift * S, y, 30 * S, 2 * S);
			DrawRect(Faint, At + Lean - (Drift - 36) * S, y, S, 2 * S);
		}
	}

	const auto Item = [&](int Which, float Px, float Py, float Light) { if (Alpha > 0.6f) Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(Which % 32 * 32, Which / 32 * 32), Px, Py, S, Light); };
	// hexagons, flat above and below: filled, or only their outline
	const auto Hexagon = [&](float Cx, float Cy, int Wd, int Ht, FLinearColor Colour, bool bRing = false)
	{
		for (int r = 0; r < Ht; r++)
		{
			const float Cut = FMath::RoundToFloat(FMath::Abs(r + 0.5f - Ht / 2.f) * 0.56f), Left = Cx - Wd / 2.f + Cut, Long = Wd - 2 * Cut;
			if (!bRing || r == 0 || r == Ht - 1) DrawRect(Colour, X(Left), Y(Cy - Ht / 2.f + r), FMath::RoundToFloat(Long) * S, S);
			else { DrawRect(Colour, X(Left), Y(Cy - Ht / 2.f + r), 2 * S, S); DrawRect(Colour, X(Left + Long - 2), Y(Cy - Ht / 2.f + r), 2 * S, S); }
		}
	};
	const FIntPoint Comb[] = { { 14, 50 }, { 30, 59 }, { 14, 68 }, { 466, 186 }, { 450, 195 }, { 466, 204 }, { 450, 213 } }; // as on the C-Gear
	for (int i = 0; i < 7; i++) Hexagon(Comb[i].X, Comb[i].Y, 20, 17, Ink(TEXT("5CCFC9"), 0.16f + 0.16f * FMath::Max(0.f, float(FMath::Sin(Now * 1.6 - i * 0.8)))), true);

	// the hour, the place and the money above
	DrawRect(Sheet, 0, 0, W, Y(27));
	DrawRect(Aqua, 0, Y(27), W, S);
	for (float V = FMath::Fmod(X0, 4.f * S); V < W; V += 4 * S) DrawRect(Faint, V, Y(28), S, (FMath::RoundToInt((V - X0) / (4 * S)) % 5 ? 2 : 4) * S);
	for (int i = 0; i < 4; i++) Slant(X(12 + i * 7), Y(8), 3 * S, 12, S, 6, Aqua);
	const float Down = -22 * (1 - Come(0));
	Put(FDateTime::Now().ToString(TEXT("%H:%M")), 48, 6 + Down);
	DrawRect(Faint, X(92), Y(7), S, 14 * S);
	const FString Money = FString::Printf(TEXT("$%d"), G.Story.Money);
	Put(Money, 468 - Wide(Money), 6 + Down);
	DrawRect(Faint, X(468 - Wide(Money) - 9), Y(7), S, 14 * S);
	Put(Fit(G.Dex.Places.FindRef(G.Zone), 340 - Wide(Money)), 101, 6 + Down);

	const TArray<FCell> Cells = G.MenuRows();
	for (int i = 0; i < Cells.Num(); i++)
	{
		const FCell& Cell = Cells[i]; if (Cell.Type == DO_FIGHT) continue;
		const FIntPoint Pos = PauseAt(Cell.Type, Cells);
		const bool bLarge = Cell.Type == DO_DEX || Cell.Type == DO_PARTY || Cell.Type == DO_BAG || Cell.Type == DO_SAVE || Cell.Type == NAV_ITEM, bOn = i == G.Row;
		const float In = Come(i);
		const bool bSaves = Cell.Type == DO_SAVE, bSaved = bSaves && G.SavedFor > 0;
		const FString Label = bSaved ? FString(TEXT("Saved!")) : Cell.Type == DO_QUIT ? FString(TEXT("Quit")) : Cell.Text;
		if (bLarge)
		{
			const float Px = Pos.X - 200 * (1 - In), Py = Pos.Y;
			const int Wd = bOn ? 92 : 82, Ht = bOn ? 66 : 58;
			Hexagon(Px + 3, Py + 4, Wd, Ht, Ink(TEXT("000000"), 0.5f));
			Hexagon(Px, Py, Wd, Ht, bOn ? Aqua : Deep);
			Hexagon(Px, Py, Wd - (bOn ? 6 : 2), Ht - (bOn ? 6 : 2), bOn ? Ink(TEXT("1B5B5E")) : Sheet);
			if (bOn) Hexagon(Px, Py, Wd + 10, Ht + 8, Faint, true);
			else Hexagon(Px, Py, Wd - 12, Ht - 12, Ink(TEXT("5CCFC9"), 0.12f), true);
			if (Cell.Type == NAV_ITEM) Item(NAV_ITEM, X(Px - 11.5f), Y(Py - 12), bOn ? 1 : 0.75f); else Icon(Cell.Type, X(Px - 16), Y(Py - 16), 2 * S, Alpha * (bOn ? 1 : 0.75f));
			Slant(X(Px - 50), Y(Py + 37), 92 * S, 19, S, 9, bOn || bSaved ? Lit : Sheet);
			DrawRect(bOn || bSaved ? Aqua : Deep, X(Px - 50), Y(Py + 56), 92 * S, (bOn ? 2 : 1) * S);
			const FString Key = bSaves && !bSaved ? G.Named(TEXT("{btn:X}")) : FString(); // saves at once, as Run has its button in battle
			const float Side = Key.Len() ? Wide(Key) + 5 : 0; if (Side) Put(Key, Px - (Wide(Label) + Side) / 2, Py + 39, true, 0.75f);
			Put(Fit(Label, 84), Px - (Wide(Label) - Side) / 2, Py + 39);
			if (bOn) for (int k = 0; k < 2; k++) // two marks that close in on it
			{
				const float Away = Wd / 2.f + 11 + FMath::RoundToFloat(float(FMath::Sin(Now * 6)) * 2);
				for (int r = 0; r < 11; r++) DrawRect(Aqua, X(Px + (k ? Away - 3 : -Away) + (k ? -1 : 1) * (5 - FMath::Abs(r - 5))), Y(Py - 5 + r), 3 * S, S);
			}
		}
		else
		{
			const bool bFive = Cells.ContainsByPredicate([](const FCell& C) { return C.Type == MEDAL_ITEM; }); // the narrower ones
			const float Px = Pos.X - (bFive ? bOn ? 49 : 46 : bOn ? 60 : 56) + 320 * (1 - In), Py = Pos.Y - 11;
			const int Wd = (bOn ? 114 : 106) - (bFive ? 20 : 0), Text = bFive ? 26 : 32;
			Slant(X(Px + 2), Y(Py + 3), Wd * S, 23, S, 10, Ink(TEXT("000000"), 0.5f));
			Slant(X(Px), Y(Py), Wd * S, 23, S, 10, bOn ? Lit : Sheet);
			DrawRect(bOn ? Aqua : Deep, X(Px), Y(Py + 23), Wd * S, (bOn ? 2 : 1) * S);
			if (bOn) DrawRect(Ink(TEXT("1B5B5E")), X(Px + 6), Y(Py), 22 * S, 23 * S);
			if (Cell.Type == MEDAL_ITEM) Item(Cell.Type, X(Px - 1), Y(Py - 2), 1); else Icon(Cell.Type == DO_DEBUG ? DO_BUTTONS : Cell.Type, X(Px + Text - 23), Y(Py + 4), S, Alpha);
			Put(Fit(Label, Wd - Text - 6), Px + Text, Py + 4);
		}
	}

	// the party: six places, the empty ones bare
	const TArray<FMon>& Party = G.Mine();
	for (int i = 0; i < 6; i++)
	{
		const float Px = 17 + (i % 3) * 151 - 260 * (1 - Come(3 + i)), Py = 146 + (i / 3) * 33;
		const bool bHas = Party.IsValidIndex(i);
		Slant(X(Px), Y(Py), 138 * S, 30, S, 8, bHas ? Sheet : Ink(TEXT("101317"), 0.6f));
		DrawRect(bHas ? Deep : Ink(TEXT("5CCFC9"), 0.16f), X(Px), Y(Py + 30), 138 * S, S);
		if (!bHas) { DrawRect(Ink(TEXT("5CCFC9"), 0.16f), X(Px + 34), Y(Py + 15), 80 * S, S); continue; }
		if (Alpha < 0.6f) continue; // the pictures and bars cannot fade: they leave first
		const FMon& M = Party[i];
		const float Part = float(M.Now) / G.Dex.Most(M);
		const int Frame = (M.Now > 0 || M.IsEgg()) && FMath::Frac(Now * 1.3) >= 0.5 ? 32 : 0;
		Picture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui"), FIntRect(0, Frame, 32, Frame + 32), X(Px + 5), Y(Py - 4), S, M.Now > 0 || M.IsEgg() ? 1 : 0.5f);
		if (M.IsEgg()) { Put(Breeding().Word(TEXT("name")), Px + 40, Py + 9); continue; }
		const FString Level = FString::Printf(TEXT("Lv.%d"), M.Level);
		Put(Fit(G.Dex.Name(M), 86 - Wide(Level)), Px + 40, Py + 2);
		Put(Level, Px + 132 - Wide(Level), Py + 2);
		Bar(X(Px + 40), Y(Py + 20), 88 * S, 6 * S, S, Part, Ink(Part > 0.5f ? TEXT("39C47A") : Part > 0.2f ? TEXT("D9A52A") : TEXT("CF4438")));
	}

	DrawRect(Sheet, 0, Y(248), W, H - Y(248));
	DrawRect(Deep, 0, Y(248), W, S);
	const FString Help = G.Named(TEXT("{btn:X} Quick save   {btn:A} Choose   {btn:B} Back"));
	Put(Help, 468 - Wide(Help), 251);
}
