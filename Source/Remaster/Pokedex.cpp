// The Pokedex: who counts as seen and caught, the list in Unova's and in the national order, each one's page, and the Habitat List: who lives where. Its words and orders: extracted/game/dex.json, by convert/pokedex.py.
// shortcut: the national list is open from the start, as Boundless's added Pokemon stand only there; no search, no forms page, until asked for.
#include "Pokedex.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterDex, Log, All);

namespace
{
constexpr int ROWS = 9;
FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }
}

// ---- the rules ----

void ARemasterGame::LoadDex(const FObj& D)
{
	Zukan = MakeShared<FPokedex>(); FPokedex& B = *Zukan;
	for (int i = 0; i < 2; i++) for (const auto& V : D->GetArrayField(i ? TEXT("national") : TEXT("unova"))) B.Lists[i].Add(V->AsNumber());
	for (int i = 0; i < B.Lists[1].Num(); i++) B.Icons.Add(B.Lists[1][i], i);
	for (const auto& P : D->GetObjectField(TEXT("entries"))->Values) { const auto& V = P.Value->AsArray(); B.Entries.Add(FCString::Atoi(*FString(P.Key)), { (int)V[0]->AsNumber(), V[1]->AsString(), V[2]->AsString(), V[3]->AsString(), V[4]->AsString() }); }
	for (const auto& V : D->GetArrayField(TEXT("unknown"))) B.Unknown.Add(V->AsString());
	for (const auto& P : D->GetObjectField(TEXT("words"))->Values) B.Words.Add(FString(P.Key), P.Value->AsString());
}

FString ARemasterGame::DexWord(const TCHAR* What) const { return Zukan ? Zukan->Words.FindRef(What) : FString(); }

FIntPoint ARemasterGame::DexTotals(int List) const
{
	FIntPoint N(0, 0); if (!Zukan) return N;
	const TSet<int> Seen = Zukan->Kinds(Story.Seen), Caught = Zukan->Kinds(Story.Caught);
	for (const int K : Zukan->Lists[List]) { N.X += Seen.Contains(K); N.Y += Caught.Contains(K); }
	return N;
}

void ARemasterGame::Register(int Index) // a catch. The first of its kind gets the game's words and its page, as in Black 2
{
	const FPokedex::FEntry* E = Zukan ? Zukan->Entries.Find(Index) : nullptr; const bool bNew = E && !Zukan->Kinds(Story.Caught).Contains(E->Of);
	Story.Own(Index); if (!bNew) return;
	FSaid Told = Dex.Said[TEXT("dex")]; for (FString& Line : Told) Line.ReplaceInline(TEXT("{w0}"), *Dex.Kinds[Index].Name);
	Fight->Shows.Add({ EShow::Dex, 0, Index, 0, Told });
	UE_LOG(LogRemasterDex, Display, TEXT("new in the Pokedex: %s"), *Dex.Kinds[Index].Name);
}

// ---- the screens ----

void ARemasterGame::OpenDex(int Index) // the list, or at once the page of this one
{
	const TArray<int>* L = Zukan->Lists; DexHeld = 0; Nature.bFrom = false;
	if (Index)
	{
		const int Kind = Zukan->Entries[Index].Of; DexList = L[0].Contains(Kind) ? 0 : 1; DexAt = L[DexList].Find(Kind); DexShown = Index;
		Speaker->Cry(Index); return Turn(EScreen::DexPage);
	}
	if (!L[DexList].IsValidIndex(DexAt)) { const TSet<int> Seen = Zukan->Kinds(Story.Seen); DexAt = FMath::Max(0, L[DexList].IndexOfByPredicate([&](int K) { return Seen.Contains(K); })); } // the first time: on the first one seen
	Turn(EScreen::Dex);
}

void ARemasterGame::PlayDex(int Along, int Across, int Side)
{
	const TArray<int>& L = Zukan->Lists[DexList]; const int Kind = L[DexAt];
	if (OnShow == EScreen::DexPage)
	{
		if (Cancel()) return Turn(Nature.bFrom ? EScreen::Habitat : EScreen::Dex);
		if (Confirm()) { Speaker->Cry(DexShown); return; }
		if (Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("C"))) return OpenHabitats(Zukan->Entries[DexShown].Of);
		const int By = Side ? Side : Along; if (!By) return;
		const TSet<int> Seen = Zukan->Kinds(Story.Seen); int To = DexAt; do To += By; while (L.IsValidIndex(To) && !Seen.Contains(L[To]));
		if (L.IsValidIndex(To)) { DexAt = To; DexShown = Zukan->Shown(Story, L[To]); Wipe = 0.4f; Speaker->Cry(DexShown); }
		return;
	}
	// a held direction goes on by itself, faster and faster
	const auto Holds = [&](const TCHAR* Way) { return Down(FName(FString(TEXT("Gamepad_DPad_")) + Way), Way, FName(FString(TEXT("Gamepad_LeftStick_")) + Way)) ? 1 : 0; };
	const int Way = Holds(TEXT("Down")) - Holds(TEXT("Up")), Flip = Way ? 0 : (Down(TEXT("Gamepad_RightShoulder"), TEXT("PageDown")) ? 1 : 0) - (Down(TEXT("Gamepad_LeftShoulder"), TEXT("PageUp")) ? 1 : 0);
	const auto Gone = [](float T, float First, float More) { T = FMath::Max(0.f, T - 0.35f); return FMath::FloorToInt(First * T + More * T * T); };
	const float Was = DexHeld; if (Along || Side || !(Way || Flip)) DexHeld = 0; else DexHeld += FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f);
	int By = Along + Side * ROWS; if (!By && DexHeld > 0) By = Way ? Way * (Gone(DexHeld, 16, 14) - Gone(Was, 16, 14)) : Flip * ROWS * (Gone(DexHeld, 7, 0) - Gone(Was, 7, 0));
	if (Along && !L.IsValidIndex(DexAt + Along)) DexAt = Along > 0 ? 0 : L.Num() - 1; else DexAt = FMath::Clamp(DexAt + By, 0, L.Num() - 1); // a press at the end goes round
	if (Across) { DexList ^= 1; DexAt = Zukan->Lists[DexList].Find(Kind); if (DexAt < 0) return OpenDex(); }
	if (Cancel()) return Turn(EScreen::None);
	if (Confirm()) if (const int Index = Zukan->Shown(Story, Zukan->Lists[DexList][DexAt])) { DexShown = Index; Speaker->Cry(Index); Turn(EScreen::DexPage); }
}

// ---- drawing: Black 2's black and technical aqua, as the pause menu ----

void ARemasterHUD::DrawTech(int S, float X0, float Y0, int Sign, const FString& Title, const FString& Help) // the ground both the Pokedex and the Trainer Card stand on
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds(); const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Faint = Ink(TEXT("5CCFC9"), 0.30f), Bar = Ink(TEXT("101317")); const int Grid = 16 * S;
	DrawRect(Ink(TEXT("0A0D10")), 0, 0, W, H); Covers = GetWorld()->GetAuthGameMode<ARemasterGame>()->OnShow;
	for (float V = FMath::Fmod(X0, float(Grid)); V < W; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), V, 0, S, H);
	for (float V = FMath::Fmod(Y0, float(Grid)); V < H; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), 0, V, W, S);
	const float Drift = FMath::Fmod(T * 6, 48.f);
	for (int i = -12; i < 40; i++) if (i % 5 == 0 || i % 5 == 1) Slant(X(i * 24 + Drift - 24), Y(28), 9 * S, 214, S, 60, Ink(TEXT("5CCFC9"), 0.022f));
	DrawRect(Bar, 0, 0, W, Y(27)); DrawRect(Aqua, 0, Y(27), W, S); DrawRect(Bar, 0, Y(242), W, H - Y(242)); DrawRect(Ink(TEXT("1D6264")), 0, Y(242), W, S);
	for (float V = FMath::Fmod(X0, 4.f * S); V < W; V += 4 * S) DrawRect(Faint, V, Y(28), S, (FMath::RoundToInt((V - X0) / (4 * S)) % 5 ? 2 : 4) * S);
	Icon(Sign, X(14), Y(5), S); Write(Title, X(35), Y(6), S, 99, 1, true); Write(Help, X(468 - Wide(Help)), Y(248), S, 99, 1, true);
}

void ARemasterHUD::Tabs(const TArray<FString>& Names, int On, int S, float X0, float Y0)
{
	for (int i = 0; i < Names.Num(); i++)
	{
		const bool bOn = i == On; const float Px = 466 - (Names.Num() - i) * 80;
		Slant(X0 + Px * S, Y0 + 5 * S, 74 * S, 17, S, 8, Ink(bOn ? TEXT("2A918F") : TEXT("171B20"))); DrawRect(Ink(bOn ? TEXT("5CCFC9") : TEXT("1D6264")), X0 + Px * S, Y0 + 22 * S, 74 * S, (bOn ? 2 : 1) * S); Write(Names[i], X0 + (Px + 41 - Wide(Names[i]) / 2) * S, Y0 + 6 * S, S, 999, bOn ? 1 : 0.55f, true);
	}
}

void ARemasterHUD::NavTabs(const ARemasterGame& G, int On, int S, float X0, float Y0) { Tabs({ TEXT("NEARBY"), G.DexWord(TEXT("habitat")) }, On, S, X0, Y0); }

void ARemasterHUD::DrawDex(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = GetWorld()->GetTimeSeconds(); const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, A); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Shade = Ink(TEXT("000000"), 0.5f);
	const FPokedex& B = *G.Zukan; const TArray<int>& L = B.Lists[G.DexList]; const bool bPage = G.OnShow == EScreen::DexPage; const float In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe));
	const TSet<int> Seen = B.Kinds(G.Story.Seen), Caught = B.Kinds(G.Story.Caught); const int Kind = L[G.DexAt], Index = bPage ? G.DexShown : B.Shown(G.Story, Kind);
	DrawTech(S, X0, Y0, DO_DEX, G.DexWord(G.DexList ? TEXT("national") : TEXT("unova")), G.Named(!bPage ? TEXT("{btn:A} Choose   {btn:L}{btn:R} Page   {btn:B} Back") : TEXT("{btn:L}{btn:R} Other Pok\u00E9mon   {btn:B} Back")));
	if (!bPage) Tabs({ TEXT("UNOVA"), TEXT("NATIONAL") }, G.DexList, S, X0, Y0);

	// the window at the left with the Pokemon large in it, before a turning ring
	for (int i = 0; i < 200; i++) { const float Left = X0 + 8 * S, Long = (176 - i / 8) * S; DrawRect(Ink(TEXT("12181C"), 0.92f), Left, Y(36 + i), Long, S); DrawRect(Deep, Left + Long, Y(36 + i), 2 * S, S); }
	DrawRect(Aqua, X(8), Y(36), 3 * S, 200 * S);
	for (int i = 0; i < 36; i++) { const float A = i * PI / 18 + T * 0.15f; DrawRect(Ink(TEXT("5CCFC9"), i % 3 ? 0.18f : 0.5f), X(91 + 70 * FMath::Cos(A)), Y(120 + FMath::RoundToFloat(70 * FMath::Sin(A))), (i % 3 ? 2 : 4) * S, (i % 3 ? 2 : 4) * S); }
	if (!Index) Write(TEXT("?"), X(91) - 18 * S, Y(75), 6 * S, 1, 0.35f, true);
	else
	{
		Shape(X(46), Y(188), 90, 9, S, FIntVector4(4, 4, 4, 4), Shade);
		if (G.Dex.Pictures.Contains(Index)) { FMon M; M.Index = Index; Front(G.Dex, M, X(91), Y(194), S, 160, 146, T); }
		else { const int At = B.Icons.FindRef(Kind); Picture(TEXT("dexmini"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(At % 64 * 32, At / 64 * 64), X(43), Y(96), 3 * S); } // nobody one can meet yet
	}
	const FIntPoint Sum = G.DexTotals(G.DexList);
	if (!bPage) for (int i = 0; i < 2; i++)
	{
		const float Px = 16 + i * 74, Wd = i ? 72 : 62; Slant(X(Px), Y(210), Wd * S, 20, S, 6, Sheet); DrawRect(i ? Aqua : Deep, X(Px), Y(230), Wd * S, S);
		const FString N = FString::FromInt(i ? Sum.Y : Sum.X); if (i) Icon(23, X(Px + 8), Y(212), S); else Put(G.DexWord(TEXT("seen")), Px + 9, 212, 0.7f); Ends(N, Px + Wd - 4, 212);
	}

	const auto Digits = [&](int At) { return FString::Printf(TEXT("%03d"), B.Number(G.DexList, At)); };
	if (!bPage)
	{
		const int Top = FMath::Clamp(G.DexAt - ROWS / 2, 0, FMath::Max(0, L.Num() - ROWS)); const auto Out = [&](int i) { return 206 + (Top + i == G.DexAt ? -10 : 0) + (1 - In) * (30 + i * 12); };
		for (int i = 0; i < ROWS && Top + i < L.Num(); i++)
		{
			const bool bOn = Top + i == G.DexAt; const float Px = Out(i), Py = 35 + i * 22.5f;
			Slant(X(Px + 2), Y(Py + 2), 246 * S, 20, S, 8, Shade); Slant(X(Px), Y(Py), 246 * S, 20, S, 8, bOn ? Lit : Sheet); DrawRect(bOn ? Aqua : Deep, X(Px), Y(Py + 20), 246 * S, S);
		}
		for (int i = 0; i < ROWS && Top + i < L.Num(); i++) // over all strips: the icons reach out of theirs
		{
			const int K = L[Top + i]; const bool bOn = Top + i == G.DexAt, bSeen = Seen.Contains(K); const float Px = Out(i), Py = 35 + i * 22.5f, A = bSeen ? 1 : bOn ? 0.75f : 0.4f;
			Put(Digits(Top + i), Px + 14, Py + 2, bSeen ? 0.85f : A); if (!bSeen) { Put(TEXT("-----"), Px + 82, Py + 2, A); continue; }
			const int At = B.Icons.FindRef(K), Beat = bOn && FMath::Frac(T * 3) >= 0.5f ? 32 : 0; Picture(TEXT("dexmini"), TEXT("ui"), FIntRect(0, Beat, 32, Beat + 32) + FIntPoint(At % 64 * 32, At / 64 * 64), X(Px + 44), Y(Py - 9), S);
			Put(G.Dex.Kinds[K].Name, Px + 82, Py + 2); if (Caught.Contains(K)) Icon(23, X(Px + 218), Y(Py + 2), S);
		}
		const float Tall = 202.f * ROWS / L.Num(); DrawRect(Sheet, X(468), Y(36), 3 * S, 202 * S); DrawRect(Aqua, X(468), Y(36 + (202 - FMath::Max(6.f, Tall)) * Top / FMath::Max(1, L.Num() - ROWS)), 3 * S, FMath::Max(6.f, Tall) * S);
	}
	else
	{
		const FPokedex::FEntry& E = B.Entries[Index]; const FKind& K = G.Dex.Kinds[Index]; const bool bHas = Caught.Contains(Kind); const float Px = 196 + (1 - In) * 30;
		Slant(X(Px + 2), Y(37), 262 * S, 26, S, 10, Shade); Slant(X(Px), Y(35), 262 * S, 26, S, 10, Lit); DrawRect(Aqua, X(Px), Y(61), 262 * S, 2 * S);
		Put(Digits(G.DexAt), Px + 16, 40, 0.85f); Put(K.Name, Px + 48, 40); if (bHas) Icon(23, X(Px + 236), Y(40), S);
		{ const FString Cry = G.Named(TEXT("{btn:A}  ")) + G.DexWord(TEXT("cry")); Slant(X(16), Y(210), (Wide(Cry) + 24) * S, 20, S, 6, Sheet); DrawRect(Aqua, X(16), Y(230), (Wide(Cry) + 24) * S, S); Put(Cry, 29, 212);
			const FString Where = G.Named(TEXT("{btn:X}  ")) + G.DexWord(TEXT("habitat")); const float At = 16 + Wide(Cry) + 28; Slant(X(At), Y(210), (Wide(Where) + 24) * S, 20, S, 6, Lit); DrawRect(Aqua, X(At), Y(230), (Wide(Where) + 24) * S, S); Put(Where, At + 13, 212); }
		// as in Black 2, one only seen keeps the rest to itself
		{
			Put(bHas ? E.Kind : B.Unknown[0], Px + 14, 68);
			for (int i = 0; bHas && i < (K.Types[0] == K.Types[1] ? 1 : 2); i++) { Icon(K.Types[i], X(Px + 14 + i * 74), Y(88), S); Put(G.Dex.Types[K.Types[i]], Px + 34 + i * 74, 89); }
			for (int i = 0; i < 2; i++)
			{
				const float At = Px + i * 130; Slant(X(At), Y(110), 124 * S, 22, S, 8, Sheet); DrawRect(Deep, X(At), Y(132), 124 * S, S);
				Put(G.DexWord(i ? TEXT("wt") : TEXT("ht")), At + 14, 113, 0.7f); Ends(bHas ? (i ? E.Weight : E.Height) : B.Unknown[i ? 2 : 1], At + 116, 113);
			}
			Shape(X(Px), Y(142), 262, 88, S, FIntVector4(0, 14, 0, 14), Sheet); DrawRect(Aqua, X(Px), Y(142), 3 * S, 74 * S);
			if (bHas) { const TArray<FString> Lines = Fold(E.Said, 236); for (int i = 0; i < Lines.Num() && i < 4; i++) Put(Lines[i], Px + 14, 151 + i * 18); }
		}
	}
	if (G.Wipe < 1 && G.Wipe < 0.5f) DrawRect(FLinearColor(0, 0, 0, 1 - 2 * G.Wipe), 0, 0, Canvas->SizeX, Canvas->SizeY);
}

// ---- the Habitat List: every place the player knows of where Pokemon live, and who they are ----

bool ARemasterGame::HasHabitats() const { return Zukan && (Story.Flags.Contains(HABITATS) || Story.Vars.FindRef(0x4153) >= 2); } // the second: Bianca added it before we kept note of that

// Places the Town Map shows as one, but where other kinds live in each part: the list has a line for each. A spot is the area + 1000 * the part.
static const TCHAR* const INSIDE = TEXT("Reversal Mountain, inside");
static const struct { int Zone, Part; const TCHAR* Name; } PARTS[] = { { 157, 1, TEXT("Desert Resort, entry") }, { 158, 2, TEXT("Desert Resort") }, { 456, 1, TEXT("Virbank Complex outer") }, { 457, 2, TEXT("Virbank Complex inner") }, { 503, 1, TEXT("Relic Passage, east") }, { 504, 2, TEXT("Relic Passage, west") }, { 505, 2, TEXT("Relic Passage, west") },
	{ 195, 1, TEXT("Chargestone Cave, 1F") }, { 196, 2, TEXT("Chargestone Cave, below") }, { 197, 2, TEXT("Chargestone Cave, below") }, { 339, 1, TEXT("Celestial Tower, 2F") }, { 340, 2, TEXT("Celestial Tower, 3F") }, { 341, 3, TEXT("Celestial Tower, 4F") }, { 342, 4, TEXT("Celestial Tower, 5F") },
	{ 461, 1, TEXT("Reversal Mountain, outside") }, { 531, 2, INSIDE }, { 532, 2, INSIDE }, { 533, 2, INSIDE }, { 534, 2, INSIDE }, { 535, 2, INSIDE }, { 536, 2, INSIDE }, { 537, 2, INSIDE }, { 538, 2, INSIDE }, { 539, 2, INSIDE }, { 540, 2, INSIDE }, { 541, 2, INSIDE }, { 542, 2, INSIDE } };
int ARemasterGame::SpotOf(int Of) const { const int I = AreaOf(Of); if (I >= 0) for (const auto& P : PARTS) if (P.Zone == Of) return I + 1000 * P.Part; return I; }
FString ARemasterGame::PartName(int Spot) const { for (const auto& P : PARTS) if (SpotOf(P.Zone) == Spot) return P.Name; return FString(); }

TArray<ARemasterGame::FDweller> ARemasterGame::Dwellers(int Area, int Way, int Season, bool* bSeasons) const
{
	TArray<FDweller> R; bool bListed = false; const TMap<int, FDex::FGrass>* Tables[] = { &Dex.Wild, &Dex.DarkWild, &Dex.Shaking, &Dex.SurfWild, &Dex.Rippling, &Dex.FishWild };
	for (int k = 0; k < 6; k++) if (Way < 0 || k == Way) for (const auto& Z : *Tables[k])
	{
		if ((Area < 1000 ? AreaOf(Z.Key) : SpotOf(Z.Key)) != Area) continue;
		const auto& All = Z.Value.Seasons; if (bSeasons && All.Num() == 4) *bSeasons = true;
		for (int i = 0; i < All.Num(); i++)
		{
			if (Season >= 0 && All.Num() == 4 && i != Season) continue;
			TArray<FDweller> Here; const auto Of = [](TArray<FDweller>& In, int Index) { return In.FindByPredicate([&](const FDweller& D) { return D.Index == Index; }); };
			for (int s = 0; s < All[i].Slots.Num(); s++)
			{
				const FDex::FMeet& M = All[i].Slots[s]; if (!M.Index) continue;
				FDweller* D = Of(Here, M.Index); if (!D) D = &Here.Add_GetRef({ M.Index, 0, 0, M.Low, M.High });
				D->Least = D->Most += FDex::Odds(k < 3 ? 0 : k < 5 ? 1 : 2, s); D->Low = FMath::Min(D->Low, M.Low); D->High = FMath::Max(D->High, M.High);
			}
			for (FDweller& D : R) if (!Of(Here, D.Index)) D.Least = 0;
			for (FDweller& N : Here) if (FDweller* D = Of(R, N.Index)) *D = { N.Index, FMath::Min(D->Least, N.Least), FMath::Max(D->Most, N.Most), FMath::Min(D->Low, N.Low), FMath::Max(D->High, N.High) }; else { if (bListed) N.Least = 0; R.Add(N); }
			bListed = true;
		}
	}
	return R;
}

TArray<int> ARemasterGame::Habitats() const // along the story's way
{
	if (Nature.Only) return Nature.Areas;
	static constexpr int WAY[] = { 427, 437, 614, 446, 445, 448, 456, 457, 500, 495, 326, 157, 158, 503, 504, 329, 383, 253, 331, 333, 506 }; TArray<int> R; const auto Add = [&](int Of) { if (const int I = SpotOf(Of); I >= 0 && MapPlace(I % 1000)) R.AddUnique(I); };
	for (const int Z : WAY) Add(Z);
	for (const auto* Table : { &Dex.Wild, &Dex.DarkWild, &Dex.Shaking, &Dex.SurfWild, &Dex.Rippling, &Dex.FishWild }) for (const auto& Z : *Table) Add(Z.Key);
	return R;
}

int ARemasterGame::Counted(const TArray<FDweller>& Some, bool bCaught) const
{
	const TSet<int> Has = Zukan ? Zukan->Kinds(bCaught ? Story.Caught : Story.Seen) : TSet<int>(); int N = 0;
	for (const FDweller& D : Some) if (const FPokedex::FEntry* E = Zukan ? Zukan->Entries.Find(D.Index) : nullptr) N += Has.Contains(E->Of);
	return N;
}

static constexpr int SOUGHT = 9;
void ARemasterGame::Browse(int Way) // to the next page there is; Way 0: stays if there is this one; SOUGHT: to where the one that is looked for lives
{
	const TArray<int> All = Habitats(); if (!All.IsValidIndex(Nature.Area)) return;
	if (Way == SOUGHT) { Way = 0; for (int s = 0; s < 4; s++) for (int p = 0; p < 6; p++) if (const int Of = (SeasonNow() + s) % 4; Sought(Dwellers(All[Nature.Area], p, Of)) >= 0) { Nature.Season = Of; Nature.Page = p; return; } }
	for (int i = 0; i < 6; i++) { Nature.Page = (Nature.Page + Way + 6) % 6; if (Dwellers(All[Nature.Area], Nature.Page, Nature.Season).Num()) return; if (!Way) Way = 1; }
}

int ARemasterGame::Sought(const TArray<FDweller>& In) const { return In.IndexOfByPredicate([&](const FDweller& D) { const auto* E = Zukan->Entries.Find(D.Index); return Nature.Only && E && E->Of == Nature.Only; }); }

void ARemasterGame::OpenHabitats(int Only) // where the player is, if anyone lives there; Only: the places of this kind
{
	Nature = {}; const TArray<int> All = Habitats(); Nature.Only = Only; Nature.Season = SeasonNow();
	if (Only) Nature.Areas = All.FilterByPredicate([&](int I) { return Sought(Dwellers(I, -1, -1)) >= 0; });
	Nature.Area = FMath::Max(0, Habitats().Find(SpotOf(Zone))); Browse(Only ? SOUGHT : 0); Turn(EScreen::Habitat);
}

static constexpr int ABREAST = 7;

void ARemasterGame::PlayHabitats(int Along, int Across, int Side)
{
	const TArray<int> All = Habitats(); bool bSeasons = false; const TArray<FDweller> Here = All.Num() ? Dwellers(All[Nature.Area], Nature.Page, Nature.Season, &bSeasons) : TArray<FDweller>();
	if (!Nature.bIn && (Cancel() || (Across && !Nature.Only))) { if (Nature.Only) return Turn(EScreen::DexPage); return OpenNav(); }
	if (!Here.Num()) return;
	if (Side) { Browse(Side); Nature.Pick = 0; Wipe = 0.4f; return; }
	if (bSeasons && Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("C"))) { Nature.Season = (Nature.Season + 1) % 4; Nature.Pick = 0; Browse(0); Wipe = 0.4f; return; }
	if (!Nature.bIn)
	{
		if (Along) { Nature.Area = (Nature.Area + Along + All.Num()) % All.Num(); Nature.Page = Nature.Pick = 0; Browse(Nature.Only ? SOUGHT : 0); }
		else if (Confirm()) { Nature.bIn = true; Nature.Pick = FMath::Max(0, Sought(Here)); }
		return;
	}
	if (Cancel()) { Nature.bIn = false; return; }
	if (Across) Nature.Pick = (Nature.Pick + Across + Here.Num()) % Here.Num();
	if (const int To = Nature.Pick + Along * ABREAST; Along && To >= 0 && To / ABREAST <= (Here.Num() - 1) / ABREAST) Nature.Pick = FMath::Min(To, Here.Num() - 1);
	if (!Confirm()) return;
	const FPokedex::FEntry* E = Zukan->Entries.Find(Here[Nature.Pick].Index); const int Index = E ? Zukan->Shown(Story, E->Of) : 0; if (!Index) { Speaker->Play(SE_BUMP); return; }
	OpenDex(Index); Nature.bFrom = true;
}

void ARemasterHUD::DrawHabitats(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = GetWorld()->GetTimeSeconds(), In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe)); const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, A); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Shade = Ink(TEXT("000000"), 0.5f);
	const FPokedex& B = *G.Zukan; const TArray<int> All = G.Habitats(); const auto& N = G.Nature; const int Area = All.IsValidIndex(N.Area) ? All[N.Area] : -1; bool bSeasons = false; const auto Here = G.Dwellers(Area, N.Page, N.Season, &bSeasons);
	const auto Stamp = [&](const TArray<ARemasterGame::FDweller>& Who, float Px, float Py) { if (!Who.Num()) return; if (G.Counted(Who, true) == Who.Num()) Icon(23, X(Px), Y(Py), S); else if (G.Counted(Who, false) == Who.Num()) { Disc(X(Px + 8), Y(Py + 8), 6, S, Aqua); Disc(X(Px + 8), Y(Py + 8), 3, S, Sheet); } }; // all met; all caught
	DrawTech(S, X0, Y0, 19, N.Only ? G.Dex.Kinds[G.DexShown].Name : B.Words[TEXT("habitats")], G.Named(FString(TEXT("{btn:L}{btn:R} Other kinds   ")) + (bSeasons ? TEXT("{btn:X} Season   ") : TEXT("")) + (N.bIn ? TEXT("{btn:A} Page   {btn:B} Back") : TEXT("{btn:A} Choose   {btn:B} Back")))); if (!N.Only) NavTabs(G, 1, S, X0, Y0);

	// the places
	const int Top = FMath::Clamp(N.Area - ROWS / 2, 0, FMath::Max(0, All.Num() - ROWS));
	for (int i = 0; i < ROWS && Top + i < All.Num(); i++)
	{
		const int I = All[Top + i]; const bool bOn = Top + i == N.Area; const float Px = 10 + (bOn ? 8 : 0), Py = 35 + i * 22.5f;
		Slant(X(Px + 2), Y(Py + 2), 168 * S, 20, S, 8, Shade); Slant(X(Px), Y(Py), 168 * S, 20, S, 8, bOn && !N.bIn ? Lit : bOn ? Ink(TEXT("1B5B5E")) : Sheet); DrawRect(bOn ? Aqua : Deep, X(Px), Y(Py + 20), 168 * S, S);
		if (I == G.SpotOf(G.Zone)) DrawRect(Aqua, X(Px + 7), Y(Py + 8), 3 * S, 5 * S); // the player is here
		Put(G.AreaName(I), Px + 15, Py + 2, bOn ? 1 : 0.8f); Stamp(G.Dwellers(I, -1, -1), Px + 143, Py + 2);
	}
	if (All.Num() > ROWS) { const float Tall = 202.f * ROWS / All.Num(); DrawRect(Sheet, X(4), Y(36), 2 * S, 202 * S); DrawRect(Aqua, X(4), Y(36 + (202 - Tall) * Top / (All.Num() - ROWS)), 2 * S, Tall * S); }
	if (Area < 0) { Put(N.Only ? TEXT("No place you know of.") : TEXT("No place with wild Pok\u00e9mon is known yet."), 206, 120, 0.7f); return; }
	const int Sel = N.bIn ? N.Pick : G.Sought(Here);

	// how they are met there: three kinds, and under them the pages of this one
	const TCHAR* Kinds[] = { TEXT("Land"), TEXT("Water"), TEXT("Fishing") }; const auto KindOf = [](int P) { return P < 3 ? 0 : P < 5 ? 1 : 2; }; bool Has[6], bAny[3] = {}; for (int p = 0; p < 6; p++) { Has[p] = G.Dwellers(Area, p, N.Season).Num() > 0; bAny[KindOf(p)] |= Has[p]; }
	bool bOpen = false, bSand = Area % 1000 == G.AreaOf(157); for (const auto* Table : { &G.Dex.Wild, &G.Dex.DarkWild, &G.Dex.Shaking }) for (const auto& Z : *Table) if (const FObj* Scene = nullptr; G.SpotOf(Z.Key) == Area && G.Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(Z.Key), Scene)) bOpen |= (*Scene)->GetBoolField(TEXT("outside"));
	const TCHAR* Names[] = { bSand ? TEXT("Sand") : bOpen ? TEXT("Tall grass") : TEXT("Cave"), TEXT("Dark grass"), !bOpen ? TEXT("Dust cloud") : Has[0] ? TEXT("Rustling grass") : TEXT("Flying shadow"), TEXT("Surfing"), TEXT("Rippling water"), TEXT("Fishing") };
	for (int k = 0; k < 3; k++)
	{
		const bool bOn = k == KindOf(N.Page); const float Px = 204 + k * 88; Slant(X(Px), Y(35), 84 * S, 19, S, 7, bOn ? Lit : Sheet); DrawRect(bOn ? Aqua : Deep, X(Px), Y(54), 84 * S, S);
		Put(Kinds[k], Px + 45 - Wide(Kinds[k]) / 2, 37, bOn ? 1 : bAny[k] ? 0.7f : 0.3f);
	}
	float Along = 210; for (int p = 0; p < 6; p++) if (Has[p] && KindOf(p) == KindOf(N.Page)) { Put(Names[p], Along, 58, p == N.Page ? 1 : 0.5f); if (p == N.Page) DrawRect(Aqua, X(Along), Y(74), Wide(Names[p]) * S, S); Along += Wide(Names[p]) + 12; }

	// who lives there and how often one meets it: a shadow until seen, a Ball once caught
	for (int i = 0; i < Here.Num(); i++)
	{
		const auto& D = Here[i]; const bool bOn = i == Sel, bSeen = G.Counted({ D }, false) > 0; const float Px = 206 + i % ABREAST * 37 + (1 - In) * (20 + i * 3), Py = 82 + i / ABREAST * 44;
		Shape(X(Px + 2), Y(Py + 2), 35, 40, S, FIntVector4(5, 2, 5, 2), Shade); Panel(X(Px), Y(Py), 35, 40, S, FIntVector4(5, 2, 5, 2), bOn ? Lit : bSeen ? Sheet : Ink(TEXT("2B3A42")), bOn ? Aqua : Deep);
		const int Beat = bOn && bSeen && FMath::Frac(T * 3) >= 0.5f ? 32 : 0; Picture(FString::Printf(TEXT("mini%d"), D.Index), TEXT("ui"), FIntRect(0, Beat, 32, Beat + 32), X(Px + 2), Y(Py - 6), S, bSeen ? 1 : 0);
		if (G.Counted({ D }, true)) Icon(23, X(Px + 21), Y(Py - 2), S);
		const FString Often = D.Least == D.Most ? FString::Printf(TEXT("%d%%"), D.Most) : FString::Printf(TEXT("%d-%d%%"), D.Least, D.Most); Put(Often, Px + 18 - Wide(Often) / 2, Py + 24, 0.95f);
	}
	Slant(X(204), Y(216), 260 * S, 20, S, 8, Sheet); DrawRect(Aqua, X(204), Y(236), 260 * S, S);
	if (Here.IsValidIndex(Sel))
	{
		const auto& D = Here[Sel]; Put(G.Counted({ D }, false) ? G.Dex.Kinds[D.Index].Name : TEXT("-----"), 218, 218); Ends(D.Low == D.High ? FString::Printf(TEXT("Lv.%d"), D.Low) : FString::Printf(TEXT("Lv.%d-%d"), D.Low, D.High), 452, 218, 0.8f);
	}
	else { Put(FString::Printf(TEXT("%s %d/%d   %s %d/%d"), *B.Words[TEXT("seen")], G.Counted(Here, false), Here.Num(), *B.Words[TEXT("caught")], G.Counted(Here, true), Here.Num()), 218, 218, 0.85f); if (bSeasons) Ends(B.Words[FString::Printf(TEXT("season%d"), N.Season)], 452, 218); }
	if (G.Wipe < 0.5f) DrawRect(FLinearColor(0, 0, 0, 1 - 2 * G.Wipe), 0, 0, Canvas->SizeX, Canvas->SizeY);
}

// ---- -DexCheck: seen and caught, and versions 7 and 8 of the saved game ----

void ARemasterGame::CheckDex(const FObj& Scenes)
{
	int Bad = 0; const auto Is = [&](bool bOK, const TCHAR* What) { if (!bOK) { Bad++; UE_LOG(LogRemasterDex, Error, TEXT("%s"), What); } };
	if (!Zukan) { UE_LOG(LogRemasterDex, Error, TEXT("dex.json is missing: run convert/pokedex.py")); return; }
	FRandomStream Any(3); const auto Make = [&](int Index) { return Dex.Make(Index, 5, Any); }; const auto Both = [&](int List) { return DexTotals(List); };
	Story = FStory(); Is(Both(0) == FIntPoint(0, 0) && Both(1) == FIntPoint(0, 0) && !Zukan->Shown(Story, 504), TEXT("nothing at first"));
	Story.Seen.Add(504); Is(Both(0) == FIntPoint(1, 0) && Zukan->Shown(Story, 504) == 504, TEXT("seen is not caught"));
	Story.Keep(Dex, Make(498)); Is(Both(0) == FIntPoint(2, 1) && Story.Caught.Contains(498) && Story.Seen.Contains(498), TEXT("a gift is caught"));
	Story.Keep(Dex, Make(713)); Is(Both(0) == FIntPoint(2, 1) && Both(1) == FIntPoint(3, 2), TEXT("one of Boundless's own is not Unova's"));
	Story.Seen.Add(1323); Is(Both(1) == FIntPoint(4, 2) && Zukan->Shown(Story, 263) == 1323, TEXT("a form counts for its Pokemon"));
	Story.Seen.Add(263); Is(Both(1) == FIntPoint(4, 2) && Zukan->Shown(Story, 263) == 263, TEXT("both forms count once"));
	Story.Own(1323); Is(Both(1) == FIntPoint(4, 3) && Zukan->Shown(Story, 263) == 1323, TEXT("the caught form is shown"));
	const FStory Kept = Story;
	{
		Fight = MakeUnique<FBattle>(Dex, Story.Party, Make(504), 1); Fight->Shows.Reset();
		Register(504); Is(Fight->Shows.Num() == 1 && Fight->Shows[0].What == EShow::Dex && Fight->Shows[0].A == 504 && !Fight->Shows[0].Pages[0].Contains(TEXT("{w")), TEXT("the first catch opens its page"));
		Register(504); Is(Fight->Shows.Num() == 1 && Story.Caught.Contains(504), TEXT("the second one does not")); Fight.Reset();
	}
	{
		const int Way = AreaOf(437); bool bFour = false; const auto Land = Dwellers(Way, 0, 0), All = Dwellers(Way, -1, -1); Story = FStory(); Is(!HasHabitats() && !Habitats().Num(), TEXT("no Habitat List at first")); Story.Vars.Add(0x4153, 2); Is(HasHabitats(), TEXT("a save past Bianca's gift has the list"));
		const auto Lives = [](const TArray<FDweller>& In, int Index) { return In.ContainsByPredicate([&](const FDweller& D) { return D.Index == Index; }); };
		Is(Lives(Land, 504) && !Lives(Dwellers(Way, 5, 0), 504) && All.Num() > Land.Num() && !Dwellers(-2, -1, -1).Num(), TEXT("who lives on Route 19")); Dwellers(AreaOf(446), 3, 0, &bFour); Is(bFour, TEXT("Route 20's water has seasons"));
		for (int p = 0; p < 6; p++) { int Sum = 0; for (const FDweller& D : Dwellers(Way, p, 0)) Sum += D.Most; Is(Sum == (p == 1 ? 0 : 100), TEXT("the chances of a page make 100")); }
		const int Outer = SpotOf(456), Inner = SpotOf(457), Tink = 834; Is(Lives(Dwellers(Outer, 0, 0), Tink) && !Lives(Dwellers(Inner, -1, -1), Tink) && Lives(Dwellers(AreaOf(456), 0, 0), Tink), TEXT("Tinkatink lives outside Virbank Complex, not inside"));
		const TMap<int, FDex::FGrass>* Tables[] = { &Dex.Wild, &Dex.DarkWild, &Dex.Shaking, &Dex.SurfWild, &Dex.Rippling, &Dex.FishWild }; static constexpr int KINDS[] = { 0, 3, 4, 1, 5, 2 }, TIMES = 4000; int Lists = 0; double Off = 0; // what one meets against what the list says
		for (int p = 0; p < 6; p++) for (const auto& Z : *Tables[p])
		{
			TMap<int, int> Came; for (int i = 0; i < TIMES; i++) Came.FindOrAdd(Dex.Meet(Any, Z.Key, KINDS[p]).Index)++;
			const auto Said = Dwellers(SpotOf(Z.Key), p, SeasonNow()); int Listed = 0; Lists++;
			for (const FDweller& D : Said) { const double Of = 100. * Came.FindRef(D.Index) / TIMES; Listed += Came.FindRef(D.Index); Off = FMath::Max(Off, FMath::Max(D.Least - Of, Of - D.Most)); }
			Is(Listed == TIMES, *FString::Printf(TEXT("zone %d, page %d: someone is met who is not listed"), Z.Key, p));
		}
		UE_LOG(LogRemasterDex, Display, TEXT("%d tables met %d times each: at most %.1f points off the list"), Lists, TIMES, Off); Is(Off < 4, TEXT("wild Pokemon come as often as the list says"));
		Story.Flags.Add(0xF000 + Way); Is(Habitats().Num() == 1 && Habitats()[0] == Way, TEXT("only known places are listed")); for (const FDweller& D : All) { Is(Counted(All, false) < All.Num(), TEXT("not all met yet")); Story.Seen.Add(D.Index); } Is(Counted(All, false) == All.Num() && !Counted(All, true), TEXT("all met, none caught"));
		Story = Kept;
	}
	FSaved G; G.Zone = 427; G.Story = Kept; G.Story.Id = 40321; G.Story.Began = FDateTime(2026, 12, 29, 14, 5).GetTicks(); G.Story.Stored.Add(33, Make(733));
	const auto Same = [](const TSet<int>& A, const TSet<int>& B) { return A.Num() == B.Num() && A.Includes(B); };
	FSaved New; Is(Unpack(Pack(G, Dex.Items.Num()), New, Scenes, Dex) && Same(New.Story.Seen, G.Story.Seen) && Same(New.Story.Caught, G.Story.Caught) && New.Story.Id == 40321 && New.Story.Began == G.Story.Began && New.Story.Stored.Num() == 1, TEXT("version 8 saved and loaded"));
	FSaved Old, Twice; const TArray<uint8> Seven = Pack(G, Dex.Items.Num(), 7);
	Is(Unpack(Seven, Old, Scenes, Dex) && Same(Old.Story.Caught, { 498, 713, 733 }) && Same(Old.Story.Seen, Old.Story.Caught) && Old.Story.Id >= 0 && Old.Story.Id <= 65535 && !Old.Story.Began, TEXT("version 7: party and boxes count, and it gets a number"));
	Is(Unpack(Seven, Twice, Scenes, Dex) && Twice.Story.Id == Old.Story.Id, TEXT("version 7 gets the same number each time"));
	FSaved Then; Is(Unpack(Pack(Old, Dex.Items.Num()), Then, Scenes, Dex) && Then.Story.Id == Old.Story.Id && Same(Then.Story.Caught, Old.Story.Caught), TEXT("version 7 goes on as 8"));
	const auto Refused = [&](TFunctionRef<void(FStory&)> Spoil) { FSaved Wrong = G, Read; Spoil(Wrong.Story); return !Unpack(Pack(Wrong, Dex.Items.Num()), Read, Scenes, Dex); };
	Is(Refused([](FStory& S) { S.Caught.Add(25); }), TEXT("caught but never seen is refused")); Is(Refused([](FStory& S) { S.Seen.Add(709); }), TEXT("seen what there is not is refused")); Is(Refused([](FStory& S) { S.Id = 65536; }), TEXT("a number too long is refused"));
	for (const auto& P : Dex.Pictures) Is(Zukan->Entries.Contains(P.Key), TEXT("one that can be met has no page"));
	UE_LOG(LogRemasterDex, Display, TEXT("dex check: %d wrong"), Bad);
}
