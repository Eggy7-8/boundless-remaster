// The Pokedex: who counts as seen and caught, the list in Unova's and in the national order, and each one's page. Its words and orders: extracted/game/dex.json, by convert/pokedex.py.
// shortcut: the national list is open from the start, as Boundless's added Pokemon stand only there; no search, no forms page, no Habitat List, until asked for.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterDex, Log, All);

struct FPokedex
{
	struct FEntry { int Of = 0; FString Kind, Height, Weight, Said; }; // Of: whose form it is, or itself
	TMap<int, FEntry> Entries; TArray<int> Lists[2]; TMap<int, int> Icons; TArray<FString> Unknown; TMap<FString, FString> Words; // Icons: by Pokemon, their place in ui/dexmini.png
	TMap<int, TArray<TPair<FString, FString>>> Where; // place, ways to meet it there
	TSet<int> Kinds(const TSet<int>& Some) const { TSet<int> R; for (const int I : Some) if (const FEntry* E = Entries.Find(I)) R.Add(E->Of); return R; }
	int Shown(const FStory& S, int Kind) const // the one of its forms the player knows best; 0: never seen
	{
		for (const TSet<int>* Some : { &S.Caught, &S.Seen })
		{
			if (Some->Contains(Kind)) return Kind;
			for (const int I : *Some) if (const FEntry* E = Entries.Find(I)) if (E->Of == Kind) return I;
		}
		return 0;
	}
	int Number(int List, int At) const { return At + List; } // Unova's begins with 000
};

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
	for (const auto& P : D->GetObjectField(TEXT("where"))->Values) for (const auto& V : P.Value->AsArray()) B.Where.FindOrAdd(FCString::Atoi(*FString(P.Key))).Emplace(V->AsArray()[0]->AsString(), V->AsArray()[1]->AsString());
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
	Fight->Shows.Add({ EShow::Say, 0, 0, 0, Told }); Fight->Shows.Add({ EShow::Dex, 0, Index });
	UE_LOG(LogRemasterDex, Display, TEXT("new in the Pokedex: %s"), *Dex.Kinds[Index].Name);
}

// ---- the screens ----

void ARemasterGame::OpenDex(int Index) // the list, or at once the page of this one
{
	const TArray<int>* L = Zukan->Lists; DexHeld = 0;
	if (Index)
	{
		const int Kind = Zukan->Entries[Index].Of; DexList = L[0].Contains(Kind) ? 0 : 1; DexAt = L[DexList].Find(Kind); DexShown = Index; Leaf = 0;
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
		if (Across) Leaf = FMath::Clamp(Leaf + Across, 0, 1);
		if (Fight) { if (Confirm() || Cancel()) OnShow = EScreen::None; return; }
		if (Cancel()) return Turn(EScreen::Dex);
		if (Confirm()) { Speaker->Cry(DexShown); return; }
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
	if (Confirm()) if (const int Index = Zukan->Shown(Story, Zukan->Lists[DexList][DexAt])) { DexShown = Index; Leaf = 0; Speaker->Cry(Index); Turn(EScreen::DexPage); }
}

// ---- drawing: Black 2's black and technical aqua, as the pause menu ----

void ARemasterHUD::DrawTech(int S, float X0, float Y0, int Sign, const FString& Title, const FString& Help) // the ground both the Pokedex and the Trainer Card stand on
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds(); const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Faint = Ink(TEXT("5CCFC9"), 0.30f), Bar = Ink(TEXT("101317")); const int Grid = 16 * S;
	DrawRect(Ink(TEXT("0A0D10")), 0, 0, W, H);
	for (float V = FMath::Fmod(X0, float(Grid)); V < W; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), V, 0, S, H);
	for (float V = FMath::Fmod(Y0, float(Grid)); V < H; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), 0, V, W, S);
	const float Drift = FMath::Fmod(T * 6, 48.f);
	for (int i = -12; i < 40; i++) if (i % 5 == 0 || i % 5 == 1) Slant(X(i * 24 + Drift - 24), Y(28), 9 * S, 214, S, 60, Ink(TEXT("5CCFC9"), 0.022f));
	DrawRect(Bar, 0, 0, W, Y(27)); DrawRect(Aqua, 0, Y(27), W, S); DrawRect(Bar, 0, Y(242), W, H - Y(242)); DrawRect(Ink(TEXT("1D6264")), 0, Y(242), W, S);
	for (float V = FMath::Fmod(X0, 4.f * S); V < W; V += 4 * S) DrawRect(Faint, V, Y(28), S, (FMath::RoundToInt((V - X0) / (4 * S)) % 5 ? 2 : 4) * S);
	Icon(Sign, X(14), Y(5), S); Write(Title, X(35), Y(6), S, 99, 1, true); Write(Help, X(468 - Wide(Help)), Y(248), S, 99, 1, true);
}

void ARemasterHUD::DrawDex(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = GetWorld()->GetTimeSeconds(); const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, A); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Shade = Ink(TEXT("000000"), 0.5f);
	const FPokedex& B = *G.Zukan; const TArray<int>& L = B.Lists[G.DexList]; const bool bPage = G.OnShow == EScreen::DexPage; const float In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe));
	const TSet<int> Seen = B.Kinds(G.Story.Seen), Caught = B.Kinds(G.Story.Caught); const int Kind = L[G.DexAt], Index = bPage ? G.DexShown : B.Shown(G.Story, Kind);
	DrawTech(S, X0, Y0, DO_DEX, G.DexWord(G.DexList ? TEXT("national") : TEXT("unova")), G.Named(!bPage ? TEXT("{btn:A} Choose   {btn:L}{btn:R} Page   {btn:B} Back") : G.Fight ? TEXT("{btn:A} Go on") : TEXT("{btn:B} Back")));

	// two tabs at the upper right: the other list, or the page's other leaf
	const FString Tabs[] = { bPage ? G.DexWord(TEXT("info")) : TEXT("UNOVA"), bPage ? G.DexWord(TEXT("habitat")) : TEXT("NATIONAL") };
	for (int i = 0; i < 2; i++)
	{
		const bool bOn = i == (bPage ? G.Leaf : G.DexList); const float Px = 306 + i * 80;
		Slant(X(Px), Y(5), 74 * S, 17, S, 8, bOn ? Lit : Sheet); DrawRect(bOn ? Aqua : Deep, X(Px), Y(22), 74 * S, (bOn ? 2 : 1) * S); Put(Tabs[i], Px + 41 - Wide(Tabs[i]) / 2, 6, bOn ? 1 : 0.55f);
	}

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
		if (!G.Fight) { const FString Cry = G.Named(TEXT("{btn:A}  ")) + G.DexWord(TEXT("cry")); Slant(X(16), Y(210), (Wide(Cry) + 24) * S, 20, S, 6, Sheet); DrawRect(Aqua, X(16), Y(230), (Wide(Cry) + 24) * S, S); Put(Cry, 29, 212); }
		if (G.Leaf == 0) // as in Black 2, one only seen keeps the rest to itself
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
		else
		{
			const auto* Where = B.Where.Find(Kind); if (!Where) Put(G.DexWord(TEXT("nowhere")), Px + 14, 72, 0.7f);
			for (int i = 0; Where && i < Where->Num() && i < 7; i++) // shortcut: seven places, all there is so far; when one lives in more
			{
				const float Py = 69 + i * 24; Slant(X(Px), Y(Py), 262 * S, 21, S, 8, Sheet); DrawRect(Deep, X(Px), Y(Py + 21), 262 * S, S);
				Put((*Where)[i].Key, Px + 14, Py + 3); Ends((*Where)[i].Value, Px + 252, Py + 3, 0.7f);
			}
		}
	}
	if (G.Wipe < 1 && G.Wipe < 0.5f) DrawRect(FLinearColor(0, 0, 0, 1 - 2 * G.Wipe), 0, 0, Canvas->SizeX, Canvas->SizeY);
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
		Register(504); Is(Fight->Shows.Num() == 2 && Fight->Shows[1].What == EShow::Dex && Fight->Shows[1].A == 504 && !Fight->Shows[0].Pages[0].Contains(TEXT("{w")), TEXT("the first catch opens its page"));
		Register(504); Is(Fight->Shows.Num() == 2 && Story.Caught.Contains(504), TEXT("the second one does not")); Fight.Reset();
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
