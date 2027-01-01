// The PC's Pokemon Storage System: what may be moved where, and the screen of the boxes (the story script opens it: CallPC).
// shortcut: all 24 boxes are open from the start (the original opens 8, then more as they fill); no Battle Box, no moving held items, no jumping to a box by name, until asked for.
#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Misc/Paths.h"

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

namespace
{
bool OpenBoxPage(const FStory& S, int Index, FSaved& Page, const FObj& Data, const FDex& Dex)
{
	if (!S.Flags.Contains(CLEARED) || !S.Parked.IsValidIndex(Index)) return false;
	const TArray<uint8>& Bytes = S.Parked[Index];
	return KindOf(GameOf(Bytes)) && Unpack(Bytes, Page, Data, Dex, false) && Page.Story.Flags.Contains(CLEARED);
}

int BoxDeposit(const FStory& S)
{
	const int End = (S.BoxShown + 1) * BOX_SIZE;
	for (int At = S.BoxShown * BOX_SIZE; At < End; At++) if (!S.Stored.Contains(At)) return At;
	return -1;
}

int BoxTake(const FStory& S) { return S.Party.Num() < 6 ? PARTY + S.Party.Num() : S.FreePlace(); }
}

void ARemasterGame::ReadBoxPage()
{
	FSaved Away;
	if (BoxPages.IsValidIndex(BoxPage) && OpenBoxPage(Story, BoxPages[BoxPage], Away, Data, Dex)) BoxAway = MoveTemp(Away.Story);
	else { BoxPage = -1; BoxAway = FStory(); }
}

bool ARemasterGame::MoveAcrossBox(int There, int Here)
{
	if (!Across(Story, BoxPages[BoxPage], There, Here, Data, Dex)) return false;
	const int BoxNumber = BoxAway.BoxShown; ReadBoxPage(); BoxAway.BoxShown = BoxNumber;
	return true;
}

FString ARemasterGame::BoxSaid(const TCHAR* What) const
{
	const FSaid* Said = Dex.Said.Find(What); return Said && Said->Num() ? (*Said)[0] : FString(What);
}

void ARemasterGame::OpenBoxes(int Mode)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("TestPages")) && !FPaths::GetBaseFilename(SaveFile()).Equals(TEXT("boundless"), ESearchCase::IgnoreCase)
		&& Story.Game != 250 && !Story.Parked.Num() && Story.Party.Num())
	{
		Story.Flags.Add(CLEARED); FSaved Away = Snapshot(); Away.Story.Settle(); Away.Story.Game = 250; Away.Story.BoxShown = 0;
		if (!Away.Story.Stored.Contains(0)) Away.Story.Stored.Add(0, Away.Story.Party[0]);
		Story.Parked.Add(Pack(Away, Dex.Items.Num()));
	}
	BoxPages.Reset(); BoxPage = -1; BoxAway = FStory();
	if (Story.Flags.Contains(CLEARED))
		for (int i = 0; i < Story.Parked.Num(); i++) { FSaved Away; if (OpenBoxPage(Story, i, Away, Data, Dex)) BoxPages.Add(i); }
	BoxMode = Mode; BoxHeld = -1; BoxActs.Reset(); BoxAt = Mode == 0 ? PARTY : 0; OnShow = EScreen::Boxes; Wipe = 0;
}

void ARemasterGame::PlayBoxes(int Along, int Right, int Side)
{
	Wipe = FMath::Min(1.f, Wipe);
	if (BoxPages.Num() && BoxHeld < 0 && Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("V")))
	{
		BoxPage = BoxPage + 1 < BoxPages.Num() ? BoxPage + 1 : -1; ReadBoxPage(); Speaker->Play(SE_YES); return;
	}
	FStory& BoxStory = BoxPage >= 0 ? BoxAway : Story;
	const auto Box = [&](int By) { BoxStory.BoxShown = (BoxStory.BoxShown + By + BOXES) % BOXES; };
	if (Side) Box(Side);
	if (BoxAt < 0) { if (Right) Box(Right); if (Along > 0) BoxAt = 0; }
	else if (BoxAt >= PARTY) // two across, three down, the box to the right
	{
		const int I = BoxAt - PARTY, Down = FMath::Clamp(I / 2 + Along, 0, 2), Col = I % 2 + Right;
		BoxAt = Col > 1 ? Down * WIDE : PARTY + Down * 2 + FMath::Max(Col, 0);
	}
	else
	{
		const int Col = BoxAt % WIDE + Right, Down = BoxAt / WIDE + Along;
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
	const int Place = BoxAt >= PARTY ? BoxAt : BoxStory.BoxShown * BOX_SIZE + BoxAt;
	if (BoxHeld >= 0)
	{
		if (bGrab) Speaker->Play(SE_YES);
		const bool bCross = BoxPage >= 0 && (BoxHeld < PARTY) != (Place < PARTY);
		if (BoxHeld == Place) BoxHeld = -1;
		else if (BoxPage >= 0 && BoxHeld < PARTY && Place < PARTY) return;
		else if (bCross ? MoveAcrossBox(FMath::Min(BoxHeld, Place), FMath::Max(BoxHeld, Place)) : Story.Shift(Dex, BoxHeld, Place)) BoxHeld = -1;
		else Say({ BoxSaid(TEXT("last")) });
		return;
	}
	if (!(Place >= PARTY ? Story : BoxStory).At(Place)) return;
	if (bGrab) { BoxHeld = Place; Speaker->Play(SE_YES); return; }
	BoxActs = { DO_MOVE, Place >= PARTY ? DO_DEPOSIT : DO_WITHDRAW, DO_SUMMARY };
	FSaid Choices = { BoxSaid(TEXT("do_move")), BoxSaid(Place >= PARTY ? TEXT("do_deposit") : TEXT("do_withdraw")), BoxSaid(TEXT("do_summary")) };
	if (BoxPage < 0) { BoxActs.Add(DO_RELEASE); Choices.Add(BoxSaid(TEXT("do_release"))); }
	BoxActs.Add(DO_BACK); Choices.Add(BoxSaid(TEXT("do_cancel")));
	Question(EAsk::Box, FString(), Choices, BoxActs.Num() - 1);
}

void ARemasterGame::AnswerBoxes()
{
	const TArray<int> Acts = MoveTemp(BoxActs); BoxActs.Reset();
	if (!Acts.Num()) { if (Chosen == 1) { BoxMode = -1; OnShow = EScreen::None; } return; } // "Continue Box operations?"
	const FStory& BoxStory = BoxPage >= 0 ? BoxAway : Story;
	const int Place = BoxAt >= PARTY ? BoxAt : BoxStory.BoxShown * BOX_SIZE + BoxAt;
	const FMon* M = (Place >= PARTY ? Story : BoxStory).At(Place); if (!M) return;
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
		const int To = BoxDeposit(BoxStory);
		if (To < 0) Say({ BoxSaid(TEXT("boxfull")) });
		else if (!(BoxPage >= 0 ? MoveAcrossBox(To, Place) : Story.Shift(Dex, Place, To))) Say({ BoxSaid(TEXT("last")) });
		else UE_LOG(LogRemasterBox, Display, TEXT("deposited %s"), *Name);
		break;
	}
	case DO_WITHDRAW:
	{
		const int To = BoxPage >= 0 ? BoxTake(Story) : PARTY + Story.Party.Num();
		if (To < 0) Say({ BoxSaid(TEXT("boxfull")) });
		else if (!(BoxPage >= 0 ? MoveAcrossBox(Place, To) : Story.Shift(Dex, Place, To))) Say({ BoxSaid(BoxPage >= 0 ? TEXT("last") : TEXT("full")) });
		else UE_LOG(LogRemasterBox, Display, TEXT("withdrew %s"), *Name);
		break;
	}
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
	const FStory& BoxStory = BoxPage >= 0 ? BoxAway : Story;
	Cursor = BoxAt >= PARTY ? BoxAt - PARTY : 0;
	if (BoxAt < PARTY) for (int i = 0; i < BOX_SIZE; i++) if (const FMon* M = BoxStory.Stored.Find(BoxStory.BoxShown * BOX_SIZE + i)) { if (i == BoxAt) Cursor = Lent.Num(); Lent.Add(*M); }
	Turn(EScreen::Summary);
}

void ARemasterGame::LookedAt() // back from there, with the cursor on the one seen last
{
	const FStory& BoxStory = BoxPage >= 0 ? BoxAway : Story;
	if (!Lent.Num()) BoxAt = PARTY + Cursor;
	else for (int i = 0, N = 0; i < BOX_SIZE; i++) if (BoxStory.Stored.Contains(BoxStory.BoxShown * BOX_SIZE + i) && N++ == Cursor) BoxAt = i;
	Lent.Reset(); Turn(EScreen::Boxes);
}

void ARemasterHUD::DrawBoxes(const ARemasterGame& G, int S, float X0, float Y0) // Black 2's black and technical aqua, as the party's screen
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds();
	const auto X = [&](int V) { return X0 + V * S; }; const auto Y = [&](int V) { return Y0 + V * S; };
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; };
	const bool bAway = G.BoxPage >= 0;
	const FLinearColor Dark = Ink(bAway ? TEXT("211D29") : TEXT("19191D")), Deep = Ink(bAway ? TEXT("2B2633") : TEXT("222227")),
		Rim = Ink(bAway ? TEXT("564B60") : TEXT("45454B")), Accent = Ink(bAway ? TEXT("D2B5EC") : TEXT("9DDACD"));
	const FDex& Dex = G.Dex; const FStory& Story = bAway ? G.BoxAway : G.Story;
	const auto Mon = [&](int At) { return (At >= PARTY ? G.Story : Story).At(At); };
	DrawRect(Ink(TEXT("141416")), 0, 0, W, H); Covers = G.OnShow;
	for (int i = -20; i < 60; i++) Slant(i * 24 * S, Y(35), 9 * S, 200, S, 60, Ink(TEXT("FFFFFF"), 0.018f));
	DrawRect(Dark, 0, 0, W, Y(35)); DrawRect(Dark, 0, Y(235), W, H - Y(235)); DrawRect(Rim, 0, Y(34), W, S); DrawRect(Rim, 0, Y(235), W, S);
	const TCHAR* Modes[] = { TEXT("deposit"), TEXT("withdraw"), TEXT("move") };
	Icon(DO_PARTY, X(17), Y(10), S); Write(G.BoxSaid(Modes[FMath::Clamp(G.BoxMode, 0, 2)]), X(38), Y(10), S, 99, 1, true);
	if (G.BoxPages.Num()) if (const FGameKind* K = KindOf(Story.Game))
	{
		const FString Game = Fit(K->Name, 176); const int Left = 240 - Wide(Game) / 2;
		DrawRect(Accent, X(Left), Y(28), Wide(Game) * S, S); Write(Game, X(Left), Y(10), S, 99, 1, true);
	}
	int Held = 0; for (int i = 0; i < BOX_SIZE; i++) Held += Story.Stored.Contains(Story.BoxShown * BOX_SIZE + i);
	const FString Count = FString::Printf(TEXT("%d/%d"), Held, BOX_SIZE); Write(Count, X(462 - Wide(Count)), Y(10), S, 99, 1, true);

	const int Cursor = G.BoxAt >= PARTY ? G.BoxAt : G.BoxAt < 0 ? -1 : Story.BoxShown * BOX_SIZE + G.BoxAt;
	const auto Mini = [&](const FMon& M, float Px, float Py, bool bMoves, float Alpha)
	{
		const int Frame = bMoves && FMath::Frac(T * 3) >= 0.5f ? 32 : 0; Picture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui"), FIntRect(0, Frame, 32, Frame + 32), Px, Py, S, Alpha);
	};
	const auto Place = [&](int At, int Px, int Py, int Pw, int Ph)
	{
		const bool bOn = At == Cursor; const FMon* M = Mon(At);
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
	const FMon* M = Mon(G.BoxHeld >= 0 ? G.BoxHeld : Cursor);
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
	if (G.BoxHeld >= 0 && Mon(G.BoxHeld)) // held over the cursor
	{
		const int I = G.BoxAt - PARTY; const bool bParty = G.BoxAt >= PARTY;
		const int Px = bParty ? 22 + I % 2 * 52 : G.BoxAt < 0 ? 216 : 128 + G.BoxAt % WIDE * 34, Py = bParty ? 64 + I / 2 * 46 : G.BoxAt < 0 ? 30 : 56 + G.BoxAt / WIDE * 33;
		Mini(*Mon(G.BoxHeld), X(Px), Y(Py), true, 1);
	}
	if (!G.Pages.Num())
	{
		const FString Help = G.Named(G.BoxHeld >= 0 ? TEXT("{btn:Y} Put here  {btn:L}{btn:R} Box  {btn:B} Back")
			: G.BoxPages.Num() ? TEXT("{btn:A} Choose  {btn:Y} Move  {btn:L}{btn:R} Box  {btn:X}/V Next game  {btn:B} Back")
			: TEXT("{btn:A} Choose  {btn:Y} Move  {btn:L}{btn:R} Box  {btn:B} Back"));
		Write(Help, X(462 - Wide(Help)), Y(245), S, 99, 1, true);
		if (G.BoxHeld >= 0) Write(Fit(bAway && G.BoxHeld < PARTY ? TEXT("Choose a party slot") : TEXT("Move it where?"), 429 - Wide(Help)), X(17), Y(245), S, 99, 1, true);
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
	FStory Home; Home.Party = { Make(5) };
	FSaved Away, View; Away.Story.Game = 250; Away.Story.Stored.Add(0, Make(8));
	Home.Parked.Add(Pack(Away, Dex.Items.Num()));
	const auto Opens = [&] { View = FSaved(); return OpenBoxPage(Home, 0, View, Data, Dex); };
	Is(!Opens(), TEXT("neither game has cleared"));
	Home.Flags.Add(CLEARED); Is(!Opens(), TEXT("the parked game must have cleared"));
	Away.Story.Flags.Add(CLEARED); Home.Parked[0] = Pack(Away, Dex.Items.Num());
	Home.Flags.Remove(CLEARED); Is(!Opens(), TEXT("the running game must have cleared"));
	Home.Flags.Add(CLEARED); Is(Opens() && View.Story.Stored.Contains(0), TEXT("a cleared game's box page opens"));
	const auto Cross = [&](int There, int Here) { return Across(Home, 0, There, Here, Data, Dex); };
	const TArray<uint8> Before = Home.Parked[0];
	Is(!Cross(1, PARTY) && Home.Parked[0] == Before && Home.Party.Num() == 1, TEXT("cannot put the last fighter away"));
	Is(Cross(0, BoxTake(Home)) && Home.Party.Num() == 2 && Home.Party[1].Level == 8 && Opens() && !View.Story.Stored.Num(), TEXT("take from the parked box"));
	Is(Cross(BoxDeposit(View.Story), PARTY) && Home.Party.Num() == 1 && Opens() && View.Story.Stored.Num() == 1 && View.Story.At(0)->Level == 5, TEXT("put into the parked box"));
	Is(Cross(0, PARTY) && Home.Party.Num() == 1 && Home.Party[0].Level == 5 && Opens() && View.Story.Stored.Num() == 1 && View.Story.At(0)->Level == 8, TEXT("swap with the parked box"));
	while (Home.Party.Num() < 6) Home.Party.Add(Make(6));
	Is(Cross(0, BoxTake(Home)) && Home.Party.Num() == 6 && Home.Stored.Num() == 1 && Home.At(0)->Level == 8 && Opens() && !View.Story.Stored.Num(), TEXT("take to a local box when the party is full"));
	const int Total = Home.Party.Num() + Home.Stored.Num() + View.Story.Stored.Num();
	FMon Egg = Make(1); Egg.Incubation = 120; Egg.Now = 0; Home.Party[1] = Egg;
	Is(Cross(0, PARTY + 1) && Opens() && View.Story.At(0) && View.Story.At(0)->IsEgg() && View.Story.At(0)->Incubation == 120, TEXT("an Egg stays an Egg in the parked box"));
	Is(Cross(0, PARTY + 5) && Home.Party.Num() == 6 && Home.Party[5].IsEgg() && Home.Party[5].Incubation == 120 && Opens()
		&& Home.Party.Num() + Home.Stored.Num() + View.Story.Stored.Num() == Total, TEXT("an Egg can be swapped back without changing the total"));
	UE_LOG(LogRemasterBox, Display, TEXT("box check: %d wrong"), Bad);
}
