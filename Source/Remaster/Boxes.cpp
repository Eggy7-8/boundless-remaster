// The PC's Pokemon Storage System: what may be moved where, and the screen of the boxes (the story script opens it: CallPC).
// shortcut: all 24 boxes are open from the start (the original opens 8, then more as they fill); no Battle Box, no moving held items, no jumping to a box by name, until asked for.
#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterBox, Log, All);

namespace
{
enum { DO_MOVE, DO_DEPOSIT, DO_WITHDRAW, DO_SUMMARY, DO_RELEASE, DO_BACK };
constexpr int WIDE = 6, HIGH = 5; // a box's places across and down

void Restore(const FDex& Dex, FMon& M) { if (M.IsEgg()) return; M.Now = Dex.Most(M); M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; } // a box keeps no wounds and no illness
bool Fights(const TArray<FMon>& Party) { return Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }); }
}

// ---- the rules ----

const FMon* FStory::At(int Place) const
{
	if (Place >= PARTY) return Party.IsValidIndex(Place - PARTY) ? &Party[Place - PARTY] : nullptr;
	return Stored.Find(Place);
}

int FStory::FreePlace() const
{
	for (int i = 0; i < BOXES * BOX_SIZE; i++) { const int Place = (BoxShown * BOX_SIZE + i) % (BOXES * BOX_SIZE); if (!Stored.Contains(Place)) return Place; }
	return -1;
}

int FStory::Keep(const FDex& Dex, const FMon& M)
{
	Own(M.Index); if (Party.Num() < 6) return PARTY + Party.Add(M);
	const int Place = FreePlace(); if (Place >= 0) Restore(Dex, Stored.Add(Place, M));
	return Place;
}

bool FStory::Shift(const FDex& Dex, int From, int To)
{
	if (From == To || !At(From)) return false;
	TArray<FMon> P = Party; TMap<int, FMon> B = Stored; const bool bSwaps = At(To) != nullptr;
	FMon Moved = *At(From), Other; if (bSwaps) Other = *At(To);
	const int I = From - PARTY, J = To - PARTY;
	if (From >= PARTY && To >= PARTY) { if (bSwaps) P.Swap(I, J); else { P.RemoveAt(I); P.Add(Moved); } } // the party has no gaps
	else if (From >= PARTY)
	{
		Restore(Dex, Moved); B.Add(To, Moved); if (bSwaps) P[I] = Other; else P.RemoveAt(I);
	}
	else if (To >= PARTY)
	{
		if (bSwaps) { P[J] = Moved; Restore(Dex, Other); B.Add(From, Other); }
		else { if (P.Num() >= 6) return false; P.Add(Moved); B.Remove(From); }
	}
	else { B.Add(To, Moved); if (bSwaps) B.Add(From, Other); else B.Remove(From); }
	if (!Fights(P)) return false;
	Party = MoveTemp(P); Stored = MoveTemp(B); return true;
}

bool FStory::Release(int Place)
{
	const FMon* M = At(Place); if (!M || M->IsEgg()) return false;
	const int Item = M->Item;
	if (Place < PARTY) Stored.Remove(Place);
	else { TArray<FMon> P = Party; P.RemoveAt(Place - PARTY); if (!Fights(P)) return false; Party = MoveTemp(P); }
	if (Item) Bag.FindOrAdd(Item)++; // what it held stays with the player
	return true;
}

// ---- the screen ----

FString ARemasterGame::BoxSaid(const TCHAR* What) const
{
	const FSaid* Said = Dex.Said.Find(What); return Said && Said->Num() ? (*Said)[0] : FString(What);
}

void ARemasterGame::OpenBoxes(int Mode)
{
	BoxMode = Mode; BoxHeld = -1; BoxActs.Reset(); BoxAt = Mode == 0 ? PARTY : 0; OnShow = EScreen::Boxes; Wipe = 0;
}

void ARemasterGame::PlayBoxes(int Along, int Across, int Side)
{
	Wipe = FMath::Min(1.f, Wipe);
	const auto Box = [&](int By) { Story.BoxShown = (Story.BoxShown + By + BOXES) % BOXES; };
	if (Side) Box(Side);
	if (BoxAt < 0) { if (Across) Box(Across); if (Along > 0) BoxAt = 0; }
	else if (BoxAt >= PARTY) // two across, three down, the box to the right
	{
		const int I = BoxAt - PARTY, Down = FMath::Clamp(I / 2 + Along, 0, 2), Col = I % 2 + Across;
		BoxAt = Col > 1 ? Down * WIDE : PARTY + Down * 2 + FMath::Max(Col, 0);
	}
	else
	{
		const int Col = BoxAt % WIDE + Across, Down = BoxAt / WIDE + Along;
		if (Col < 0) BoxAt = PARTY + FMath::Min(BoxAt / WIDE, 2) * 2 + 1;
		else BoxAt = Down < 0 ? -1 : FMath::Min(Down, HIGH - 1) * WIDE + FMath::Min(Col, WIDE - 1);
	}
	if (Cancel())
	{
		if (BoxHeld >= 0) { BoxHeld = -1; return; }
		return Question(EAsk::Box, BoxSaid(TEXT("goon")), { TEXT("Yes"), TEXT("No") }, 1); // BoxActs empty: this question
	}
	const bool bGrab = Pressed(TEXT("Gamepad_FaceButton_Left"), TEXT("C")); // lifts and puts down without the list of choices
	if ((!Confirm() && !bGrab) || BoxAt < 0) return;
	const int Place = BoxAt >= PARTY ? BoxAt : Story.BoxShown * BOX_SIZE + BoxAt;
	if (BoxHeld >= 0)
	{
		if (bGrab) Speaker->Play(SE_YES);
		if (BoxHeld == Place || Story.Shift(Dex, BoxHeld, Place)) BoxHeld = -1; else Say({ BoxSaid(TEXT("last")) });
		return;
	}
	const FMon* M = Story.At(Place); if (!M) return;
	if (bGrab) { BoxHeld = Place; Speaker->Play(SE_YES); return; }
	BoxActs = { DO_MOVE, Place >= PARTY ? DO_DEPOSIT : DO_WITHDRAW, DO_SUMMARY, DO_RELEASE, DO_BACK };
	Question(EAsk::Box, FString(), { BoxSaid(TEXT("do_move")), BoxSaid(Place >= PARTY ? TEXT("do_deposit") : TEXT("do_withdraw")), BoxSaid(TEXT("do_summary")), BoxSaid(TEXT("do_release")), BoxSaid(TEXT("do_cancel")) }, 4);
}

void ARemasterGame::AnswerBoxes()
{
	const TArray<int> Acts = MoveTemp(BoxActs); BoxActs.Reset();
	if (!Acts.Num()) { if (Chosen == 1) { BoxMode = -1; OnShow = EScreen::None; } return; } // "Continue Box operations?"
	const int Place = BoxAt >= PARTY ? BoxAt : Story.BoxShown * BOX_SIZE + BoxAt;
	const FMon* M = Story.At(Place); if (!M) return;
	const FString Name = Dex.Name(*M); const auto Named = [&](const TCHAR* What) { return BoxSaid(What).Replace(TEXT("{w0}"), *Name); };
	if (Acts.Num() == 1) // "Release this Pokémon?"
	{
		if (Chosen == 0 && Story.Release(Place)) { Say({ Named(TEXT("released")), Named(TEXT("byebye")) }); UE_LOG(LogRemasterBox, Display, TEXT("released %s"), *Name); }
		return;
	}
	switch (Acts.IsValidIndex(Chosen) ? Acts[Chosen] : DO_BACK)
	{
	case DO_MOVE: BoxHeld = Place; break;
	case DO_DEPOSIT:
	{
		int To = Story.BoxShown * BOX_SIZE; while (To < (Story.BoxShown + 1) * BOX_SIZE && Story.Stored.Contains(To)) To++;
		if (To == (Story.BoxShown + 1) * BOX_SIZE) Say({ BoxSaid(TEXT("boxfull")) });
		else if (!Story.Shift(Dex, Place, To)) Say({ BoxSaid(TEXT("last")) });
		else UE_LOG(LogRemasterBox, Display, TEXT("deposited %s"), *Name);
		break;
	}
	case DO_WITHDRAW:
		if (!Story.Shift(Dex, Place, PARTY + Story.Party.Num())) Say({ BoxSaid(TEXT("full")) });
		else UE_LOG(LogRemasterBox, Display, TEXT("withdrew %s"), *Name);
		break;
	case DO_SUMMARY: LookAt(); break;
	case DO_RELEASE:
	{
		if (M->IsEgg()) return Say({ Breeding().Word(TEXT("release")) });
		FStory Try = Story; if (!Try.Release(Place)) return Say({ BoxSaid(TEXT("last")) });
		BoxActs = { DO_RELEASE }; Question(EAsk::Box, BoxSaid(TEXT("release")), { TEXT("Yes"), TEXT("No") }, 1, 1); break;
	}
	default: break;
	}
}

void ARemasterGame::LookAt() // the summary's screen goes through the party, or through what Lent holds: here the shown box
{
	Cursor = BoxAt >= PARTY ? BoxAt - PARTY : 0;
	if (BoxAt < PARTY) for (int i = 0; i < BOX_SIZE; i++) if (const FMon* M = Story.Stored.Find(Story.BoxShown * BOX_SIZE + i)) { if (i == BoxAt) Cursor = Lent.Num(); Lent.Add(*M); }
	Turn(EScreen::Summary);
}

void ARemasterGame::LookedAt() // back from there, with the cursor on the one seen last
{
	if (!Lent.Num()) BoxAt = PARTY + Cursor;
	else for (int i = 0, N = 0; i < BOX_SIZE; i++) if (Story.Stored.Contains(Story.BoxShown * BOX_SIZE + i) && N++ == Cursor) BoxAt = i;
	Lent.Reset(); Turn(EScreen::Boxes);
}

void ARemasterHUD::DrawBoxes(const ARemasterGame& G, int S, float X0, float Y0) // Black 2's black and technical aqua, as the party's screen
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds();
	const auto X = [&](int V) { return X0 + V * S; }; const auto Y = [&](int V) { return Y0 + V * S; };
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; };
	const FLinearColor Dark = Ink(TEXT("19191D")), Deep = Ink(TEXT("222227")), Rim = Ink(TEXT("45454B")), Accent = Ink(TEXT("9DDACD"));
	const FDex& Dex = G.Dex; const FStory& Story = G.Story;
	DrawRect(Ink(TEXT("141416")), 0, 0, W, H); Covers = G.OnShow;
	for (int i = -20; i < 60; i++) Slant(i * 24 * S, Y(35), 9 * S, 200, S, 60, Ink(TEXT("FFFFFF"), 0.018f));
	DrawRect(Dark, 0, 0, W, Y(35)); DrawRect(Dark, 0, Y(235), W, H - Y(235)); DrawRect(Rim, 0, Y(34), W, S); DrawRect(Rim, 0, Y(235), W, S);
	const TCHAR* Modes[] = { TEXT("deposit"), TEXT("withdraw"), TEXT("move") };
	Icon(DO_PARTY, X(17), Y(10), S); Write(G.BoxSaid(Modes[FMath::Clamp(G.BoxMode, 0, 2)]), X(38), Y(10), S, 99, 1, true);
	int Held = 0; for (int i = 0; i < BOX_SIZE; i++) Held += Story.Stored.Contains(Story.BoxShown * BOX_SIZE + i);
	const FString Count = FString::Printf(TEXT("%d/%d"), Held, BOX_SIZE); Write(Count, X(462 - Wide(Count)), Y(10), S, 99, 1, true);

	const int Cursor = G.BoxAt >= PARTY ? G.BoxAt : G.BoxAt < 0 ? -1 : Story.BoxShown * BOX_SIZE + G.BoxAt;
	const auto Mini = [&](const FMon& M, float Px, float Py, bool bMoves, float Alpha)
	{
		const int Frame = bMoves && FMath::Frac(T * 3) >= 0.5f ? 32 : 0; Picture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui"), FIntRect(0, Frame, 32, Frame + 32), Px, Py, S, Alpha);
	};
	const auto Place = [&](int At, int Px, int Py, int Pw, int Ph)
	{
		const bool bOn = At == Cursor; const FMon* M = Story.At(At);
		Shape(X(Px), Y(Py), Pw, Ph, S, FIntVector4(2, 5, 2, 5), bOn ? Accent : Rim); Shape(X(Px + 1), Y(Py + 1), Pw - 2, Ph - 2, S, FIntVector4(2, 5, 2, 5), Ink(bOn ? TEXT("36383B") : TEXT("28282D")));
		if (M) Mini(*M, X(Px + (Pw - 32) / 2), Y(Py + Ph - 33), bOn && G.BoxHeld < 0, At == G.BoxHeld ? 0.3f : M->Now > 0 || M->IsEgg() ? 1 : 0.45f);
	};
	// the party, two across
	Shape(X(8), Y(40), 112, 190, S, FIntVector4(3, 12, 3, 12), Deep); DrawRect(Accent, X(16), Y(58), 96 * S, S); Write(TEXT("PARTY"), X(16), Y(42), S, 99, 1, true);
	for (int i = 0; i < 6; i++) Place(PARTY + i, 13 + i % 2 * 52, 64 + i / 2 * 46, 50, 44);
	// the shown box
	const FString Name = G.BoxSaid(*FString::Printf(TEXT("box%d"), Story.BoxShown));
	const bool bName = G.BoxAt < 0;
	Slant(X(128), Y(40), 202 * S, 19, S, 7, bName ? Accent : Rim); Slant(X(130), Y(41), 198 * S, 17, S, 6, Ink(TEXT("28282D")));
	Write(Name, X(232 - Wide(Name) / 2), Y(42), S, 99, 1, true); Write(TEXT("<"), X(142), Y(42), S, 9, 1, true); Write(TEXT(">"), X(318), Y(42), S, 9, 1, true);
	for (int i = 0; i < BOX_SIZE; i++) Place(Story.BoxShown * BOX_SIZE + i, 128 + i % WIDE * 34, 63 + i / WIDE * 33, 33, 32);
	// whoever is under the cursor, or being moved
	Shape(X(336), Y(40), 136, 190, S, FIntVector4(12, 3, 12, 3), Deep);
	const FMon* M = Story.At(G.BoxHeld >= 0 ? G.BoxHeld : Cursor);
	if (M && M->IsEgg()) { Write(Breeding().Word(TEXT("name")), X(343), Y(43), S, 99, 1, true); if (!G.Rows.Num()) Front(Dex, *M, X(404), Y(163), S, 126, 86, T); }
	else if (M)
	{
		const FKind& K = Dex.Kinds[M->Index]; const FString Level = FString::Printf(TEXT("Lv.%d"), M->Level);
		Write(Fit(Dex.Name(*M), 124), X(343), Y(43), S, 99, 1, true); Write(Level, X(343), Y(59), S, 99, 1, true); if (M->Gender < 2) Icon(33 + M->Gender, X(348 + Wide(Level)), Y(59), S);
		if (M->bShiny) FBattleFieldFx::StampRomFx(*this, ERomFx::Star, X(460), Y(67), 16 * S, SHINY_INK);
		if (!G.Rows.Num()) Front(Dex, *M, X(404), Y(163), S, 126, 86, T);
		for (int i = 0; i < (K.Types[0] == K.Types[1] ? 1 : 2); i++) { Icon(K.Types[i], X(342 + i * 64), Y(168), S); Write(Fit(Dex.Types[K.Types[i]], 45), X(360 + i * 64), Y(169), S, 99, 1, true); }
		DrawRect(Rim, X(343), Y(188), 122 * S, S);
		Write(Fit(Dex.Natures[M->Nature] + TEXT(" nature"), 124), X(343), Y(192), S, 99, 1, true);
		Write(Fit(M->Item ? Dex.Items[M->Item] : FString(TEXT("No item")), 124), X(343), Y(209), S, 99, 1, true);
	}
	if (G.BoxHeld >= 0 && Story.At(G.BoxHeld)) // held over the cursor
	{
		const int I = G.BoxAt - PARTY; const bool bParty = G.BoxAt >= PARTY;
		const int Px = bParty ? 22 + I % 2 * 52 : G.BoxAt < 0 ? 216 : 128 + G.BoxAt % WIDE * 34, Py = bParty ? 64 + I / 2 * 46 : G.BoxAt < 0 ? 30 : 56 + G.BoxAt / WIDE * 33;
		Mini(*Story.At(G.BoxHeld), X(Px), Y(Py), true, 1);
	}
	if (!G.Pages.Num())
	{
		const FString Help = G.Named(G.BoxHeld >= 0 ? TEXT("{btn:Y} Put here  {btn:L}{btn:R} Box  {btn:B} Back") : TEXT("{btn:A} Choose  {btn:Y} Move  {btn:L}{btn:R} Box  {btn:B} Back"));
		Write(Help, X(462 - Wide(Help)), Y(245), S, 99, 1, true);
		if (G.BoxHeld >= 0) Write(Fit(TEXT("Move it where?"), 429 - Wide(Help)), X(17), Y(245), S, 99, 1, true);
	}
	if (G.Wipe < 1) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, W, H);
}

// ---- -BoxCheck: the rules of the boxes, and that they are saved and loaded ----

void ARemasterGame::CheckBoxes(const FObj& Data, const FDex& Dex)
{
	int Bad = 0; const auto Is = [&](bool bOK, const TCHAR* What) { if (!bOK) { Bad++; UE_LOG(LogRemasterBox, Error, TEXT("%s"), What); } };
	FRandomStream Luck(7); const auto Make = [&](int Level) { return Dex.Make(506, Level, Luck); };
	FStory S; S.Party = { Make(5), Make(6) }; S.Party[1].Now = 1; S.Party[1].Status = EStatus::Poisoned;
	Is(S.Shift(Dex, PARTY + 1, 40) && S.Party.Num() == 1 && S.At(40) && S.At(40)->Now == Dex.Most(*S.At(40)) && S.At(40)->Status == EStatus::Well, TEXT("deposit, healed"));
	Is(!S.Shift(Dex, PARTY, 41) && !S.Release(PARTY) && S.Party.Num() == 1, TEXT("the last one stays"));
	S.Party.Add(Make(7)); S.Party[1].Now = 0;
	Is(!S.Shift(Dex, PARTY, 41) && !S.Release(PARTY) && S.Party.Num() == 2, TEXT("the last one that can fight stays"));
	Is(S.Shift(Dex, PARTY, 40) && S.Party.Num() == 2 && S.Party[0].Level == 6 && S.At(40)->Level == 5, TEXT("swap party and box"));
	Is(S.Shift(Dex, 40, 45) && !S.At(40) && S.At(45) && S.At(45)->Level == 5, TEXT("move between places of a box"));
	Is(S.Shift(Dex, 45, PARTY + 2) && S.Party.Num() == 3 && !S.Stored.Num(), TEXT("withdraw"));
	while (S.Party.Num() < 6) S.Party.Add(Make(8));
	S.BoxShown = 1;
	Is(S.Keep(Dex, Make(9)) == BOX_SIZE && S.At(BOX_SIZE)->Level == 9 && S.Party.Num() == 6, TEXT("caught with a full party: the shown box"));
	Is(!S.Shift(Dex, BOX_SIZE, PARTY + 6) && S.Party.Num() == 6, TEXT("no withdrawal into a full party"));
	while (S.Stored.Num() < BOX_SIZE) S.Keep(Dex, Make(10));
	Is(S.FreePlace() == 2 * BOX_SIZE, TEXT("full box: the next one"));
	FStory Full = S; while (Full.FreePlace() >= 0) Full.Keep(Dex, Make(3));
	Is(Full.Stored.Num() == BOXES * BOX_SIZE && Full.Keep(Dex, Make(3)) == -1 && Full.Stored.Num() == BOXES * BOX_SIZE, TEXT("every box full"));
	S.Stored[BOX_SIZE].Item = 17; Is(S.Release(BOX_SIZE) && !S.At(BOX_SIZE) && S.Bag.FindRef(17) == 1, TEXT("release"));

	FSaved G; G.Zone = 427; G.Story = Full; G.Story.BoxShown = 23;
	FSaved Back;
	Is(Unpack(Pack(G, Dex.Items.Num()), Back, Data, Dex) && Back.Story.Stored.Num() == BOXES * BOX_SIZE && Back.Story.BoxShown == 23 && Back.Story.At(31)->Level == G.Story.At(31)->Level && Back.Story.At(31)->Exp == G.Story.At(31)->Exp && Back.Story.Party.Num() == 6, TEXT("saved and loaded"));
	FSaved Old;
	Is(Unpack(Pack(G, Dex.Items.Num(), 5), Old, Data, Dex) && !Old.Story.Stored.Num() && Old.Story.Party.Num() == 6, TEXT("a save from before the boxes loads"));
	FSaved Wrong = G, Read; Wrong.Story.Stored.Add(BOXES * BOX_SIZE, Make(3));
	Is(!Unpack(Pack(Wrong, Dex.Items.Num()), Read, Data, Dex), TEXT("a place that there is not is refused"));
	UE_LOG(LogRemasterBox, Display, TEXT("box check: %d wrong"), Bad);
}
