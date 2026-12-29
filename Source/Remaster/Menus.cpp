// The menus of the field (Pokemon and its summary, Bag, Save) and the saved game itself.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Crc.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterMenu, Log, All);

// ---- the saved game ----

static constexpr uint32 SAVE_MARK = 0x584C4442, SAVE_VERSION = 2; // "BDLX"; the version goes up when what follows changes, and older ones must then still be read

static FArchive& operator<<(FArchive& Ar, FSlot& S) { return Ar << S.Move << S.PP; }
static FArchive& operator<<(FArchive& Ar, FMon& M)
{
	Ar << M.Index << M.Level << M.Exp << M.Now << M.Nature << M.Ability << M.Item << M.Sleep << M.Gender; for (int& V : M.IV) Ar << V; for (int& V : M.EV) Ar << V;
	uint8 Status = (uint8)M.Status; Ar << Status; M.Status = (EStatus)Status; return Ar << M.Moves;
}
static void All(FArchive& Ar, FSaved& G, uint32 Version = SAVE_VERSION)
{
	FStory& S = G.Story; Ar << G.Zone << G.At.X << G.At.Y << G.Facing << G.Played << S.Flags << S.Beaten << S.Badges << S.Vars << S.Bag << S.Money << S.Difficulty << S.Party;
	Ar << S.Friend.bOn << S.Friend.bMoves << S.Friend.Sprite << S.Friend.Script; if (Version > 1) Ar << S.RestZone << S.RestAt.X << S.RestAt.Y;
}
static bool Unpack(const FString& Path, FSaved& Out)
{
	TArray<uint8> D; if (!FFileHelper::LoadFileToArray(D, *Path, FILEREAD_Silent) || D.Num() < 12) return false;
	uint32 Head[3]; FMemory::Memcpy(Head, D.GetData(), 12); if (Head[0] != SAVE_MARK || Head[1] < 1 || Head[1] > SAVE_VERSION || Head[2] != FCrc::MemCrc32(D.GetData() + 12, D.Num() - 12)) return false;
	D.RemoveAt(0, 12); FMemoryReader In(D); All(In, Out, Head[1]); return !In.IsError();
}
static FString Hours(double Seconds) { return FString::Printf(TEXT("%d:%02d"), int(Seconds / 3600), int(Seconds / 60) % 60); }

FString ARemasterGame::SaveFile() const // tests have one of their own, so that they never touch the player's
{
	FString Name = FCString::Strifind(FCommandLine::Get(), TEXT("-Play=")) ? TEXT("test") : TEXT("boundless"); FParse::Value(FCommandLine::Get(), TEXT("-Save="), Name);
	return FPaths::ProjectDir() / TEXT("saves") / Name + TEXT(".sav");
}

bool ARemasterGame::ReadSave()
{
	for (const FString& Path : { SaveFile(), SaveFile() + TEXT(".bak") })
	{
		FSaved G; if (!Unpack(Path, G)) { if (IFileManager::Get().FileExists(*Path)) UE_LOG(LogRemasterMenu, Warning, TEXT("%s is damaged"), *Path); continue; }
		Saved = MoveTemp(G); return bSaved = true;
	}
	return bSaved = false;
}

bool ARemasterGame::WriteSave()
{
	FSaved G; G.Story = Story; G.Zone = Zone; G.At = Hero.At; G.Facing = Hero.Facing; G.Played = Played;
	TArray<uint8> Body, D; { FMemoryWriter Out(Body); All(Out, G); }
	const uint32 Head[3] = { SAVE_MARK, SAVE_VERSION, FCrc::MemCrc32(Body.GetData(), Body.Num()) }; D.Append((const uint8*)Head, 12); D.Append(Body);
	// written beside the old one and read again before it takes its place; the old one stays as .bak, unless it is damaged
	const FString Path = SaveFile(), New = Path + TEXT(".new"); IFileManager& Files = IFileManager::Get(); FSaved Again, Old;
	bool bGood = FFileHelper::SaveArrayToFile(D, *New) && Unpack(New, Again) && Again.Story.Party.Num() == Story.Party.Num();
	if (bGood && Unpack(Path, Old)) bGood = Files.Move(*(Path + TEXT(".bak")), *Path);
	bGood = bGood && Files.Move(*Path, *New);
	UE_LOG(LogRemasterMenu, Display, TEXT("saved: %s, zone %d at %d,%d, %d in the party, %d kinds of item, %d flags"), bGood ? TEXT("yes") : TEXT("NO"), Zone, Hero.At.X, Hero.At.Y, Story.Party.Num(), Story.Bag.Num(), Story.Flags.Num());
	if (bGood) { Saved = MoveTemp(G); bSaved = bOwn = true; }
	return bGood;
}

void ARemasterGame::Resume()
{
	bTitle = false; Guests.Reset(); Story = Saved.Story; Played = Saved.Played; bOwn = true; Load(Saved.Zone, Saved.At, Saved.Facing);
	UE_LOG(LogRemasterMenu, Display, TEXT("goes on: zone %d at %d,%d, %d in the party, %d kinds of item, %d flags"), Zone, Hero.At.X, Hero.At.Y, Story.Party.Num(), Story.Bag.Num(), Story.Flags.Num());
}

// ---- the small menu ----

TArray<FCell> ARemasterGame::MenuRows() const // Type: the row's icon, which also says what it does
{
	TArray<FCell> R; const auto Add = [&](const FString& Text, int What, const FString& Note = FString()) { R.Add({ Text, Note, What }); };
	if (bTitle) { if (bSaved) Add(TEXT("Continue"), DO_RESUME, Hours(Saved.Played)); Add(TEXT("New game"), DO_NEW); }
	else
	{
		if (Story.Party.Num()) Add(TEXT("Pokémon"), DO_PARTY);
		Add(TEXT("Bag"), DO_BAG); Add(TEXT("Save"), DO_SAVE);
		if (Zone == 427) Add(TEXT("Wild battle"), DO_FIGHT); // shortcut: from the menu, in the city only, until a route with tall grass is built
	}
	Add(Named(TEXT("{btn:A} confirms, {btn:B} runs")), DO_BUTTONS); Add(TEXT("Quit to desktop"), DO_QUIT); return R;
}

void ARemasterGame::Pick(int What)
{
	if (What == DO_BUTTONS) return SwapButtons();
	if (What == DO_NEW) { Turning = 2; return; }
	if (What == DO_RESUME) { Turning = 3; return; }
	if (What == DO_QUIT && bTitle) return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	bMenu = false; MenuAt = Row;
	if (What == DO_FIGHT) Seek();
	else if (What == DO_PARTY) { Cursor = 0; Turn(EScreen::Party); }
	else if (What == DO_BAG) Turn(EScreen::Bag);
	else if (What == DO_SAVE) { ReadSave(); Turn(EScreen::Save); Question(EAsk::Save, TEXT("Would you like to save the game?"), { TEXT("Yes"), TEXT("No") }, 1); }
	else Question(EAsk::Quit, TEXT("Quit to the desktop?\nWhat you did since saving is lost."), { TEXT("Yes"), TEXT("No") }, 1, 1);
}

void ARemasterGame::Turn(EScreen To)
{
	if (To == EScreen::None) { bMenu = true; Row = MenuAt; Using = 0; Lifted = -1; }
	if (To == EScreen::Summary) Leaf = Reading = 0;
	OnShow = To; Wipe = 0;
}

void ARemasterGame::Question(EAsk What, const FString& Text, const TArray<FString>& Answers, int IfCancelled, int First)
{
	if (Text.Len()) { Say({ Text }); bHold = true; }
	TArray<int> Numbers; for (int i = 0; i < Answers.Num(); i++) Numbers.Add(i);
	Ask(Answers, Numbers, First, IfCancelled); Asked = What;
}

void ARemasterGame::Answered()
{
	const EAsk Was = Asked; Asked = EAsk::No;
	if (Was == EAsk::Quit) { if (Chosen == 0) UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); else { bMenu = true; Row = MenuAt; } }
	else if (Was == EAsk::Save || Was == EAsk::Over)
	{
		if (Chosen) return Turn(EScreen::None);
		if (Was == EAsk::Save && bSaved && !bOwn) return Question(EAsk::Over, TEXT("There is a save from another journey.\nReplace it with this one?"), { TEXT("Yes"), TEXT("No") }, 1, 1);
		const bool bGood = WriteSave(); if (bGood) Speaker->Play(SE_SAVE);
		Say({ bGood ? TEXT("Nate saved the game.") : TEXT("The game could not be saved.\nThe earlier save is still there.") });
	}
	else if (Was == EAsk::Mon)
	{
		FMon& M = Story.Party[Cursor];
		if (Chosen == 0) Turn(EScreen::Summary);
		else if (Chosen == 1) Lifted = Cursor;
		else if (Chosen == 2 && M.Item) { Say({ TEXT("Took the ") + Dex.Items[M.Item] + TEXT("\nfrom ") + Dex.Name(M) + TEXT(".") }); Story.Bag.FindOrAdd(M.Item)++; M.Item = 0; }
	}
	else if (const TArray<int> L = Goods(); Chosen < 2 && L.IsValidIndex(InList)) { Using = L[InList]; bGive = Chosen == 1; Cursor = 0; Turn(EScreen::Party); }
}

// ---- the screens ----

TArray<int> ARemasterGame::Goods() const
{
	TArray<int> R; for (const auto& I : Story.Bag) if (I.Value > 0 && Dex.Goods.IsValidIndex(I.Key) && Dex.Goods[I.Key].Pocket == Pocket) R.Add(I.Key);
	return R;
}

void ARemasterGame::PlayScreen()
{
	const auto Way = [&](const TCHAR* Name) { return Pressed(FName(FString(TEXT("Gamepad_DPad_")) + Name), Name, FName(FString(TEXT("Gamepad_LeftStick_")) + Name)) ? 1 : 0; };
	const int Across = Way(TEXT("Right")) - Way(TEXT("Left")), Along = Way(TEXT("Down")) - Way(TEXT("Up")), Side = (Pressed(TEXT("Gamepad_RightShoulder"), TEXT("PageDown")) ? 1 : 0) - (Pressed(TEXT("Gamepad_LeftShoulder"), TEXT("PageUp")) ? 1 : 0), Num = Story.Party.Num();
	if (OnShow == EScreen::Save) return Turn(EScreen::None); // its question is answered and its message read
	if (OnShow == EScreen::Party)
	{
		if (bDone) { bDone = false; Using = 0; return Turn(EScreen::Bag); }
		const int To = Cursor + Along * 2 + (Across > 0 && Cursor % 2 == 0 ? 1 : Across < 0 && Cursor % 2 ? -1 : 0); if (To >= 0 && To < Num) Cursor = To;
		if (Cancel()) { if (Lifted >= 0) Lifted = -1; else if (Using) { Using = 0; Turn(EScreen::Bag); } else Turn(EScreen::None); return; }
		if (!Confirm() || !Story.Party.IsValidIndex(Cursor)) return;
		FMon& M = Story.Party[Cursor];
		if (Lifted >= 0) { if (Lifted != Cursor) Story.Party.Swap(Lifted, Cursor); Lifted = -1; return; }
		if (!Using)
		{
			TArray<FString> What = { TEXT("Summary"), TEXT("Switch"), TEXT("Cancel") }; if (M.Item) What.Insert(TEXT("Take item"), 2);
			return Question(EAsk::Mon, FString(), What, 3);
		}
		int& Left = Story.Bag.FindOrAdd(Using);
		if (bGive)
		{
			const int Old = M.Item; M.Item = Using; Left--; Say({ Dex.Name(M) + TEXT(" was given\nthe ") + Dex.Items[Using] + TEXT(" to hold.") });
			if (Old) { Story.Bag.FindOrAdd(Old)++; Pages.Add(TEXT("The ") + Dex.Items[Old] + TEXT(" went back\ninto the Bag.")); }
		}
		else
		{
			const FString Did = Dex.Use(Using, M); if (Did.IsEmpty()) return Say({ TEXT("It won't have any effect.") });
			Left--; Say({ Did });
		}
		UE_LOG(LogRemasterMenu, Display, TEXT("%s: %s"), *Dex.Items[Using], *Pages[0].Replace(TEXT("\n"), TEXT(" "))); bDone = true;
	}
	else if (OnShow == EScreen::Summary)
	{
		if (Across) { Leaf = FMath::Clamp(Leaf + Across, 0, 2); Reading = 0; }
		if (Side || (Along && Leaf < 2)) { Cursor = (Cursor + (Side ? Side : Along) + Num) % Num; Reading = 0; }
		else if (Along) Reading = FMath::Clamp(Reading + Along, 0, FMath::Max(0, Story.Party[Cursor].Moves.Num() - 1));
		if (Cancel()) Turn(EScreen::Party);
	}
	else
	{
		if (Across || Side) { Pocket = (Pocket + (Across ? Across : Side) + 5) % 5; InList = Top = 0; }
		const TArray<int> L = Goods(); InList = FMath::Clamp(InList + Along, 0, FMath::Max(0, L.Num() - 1)); Top = FMath::Clamp(Top, FMath::Max(0, InList - 7), InList);
		if (Cancel()) return Turn(EScreen::None);
		if (!Confirm() || !L.IsValidIndex(InList)) return;
		if (!Num) return Say({ TEXT("You have no Pokémon yet.") });
		if (Pocket == 2 || Pocket == 4) return Say({ TEXT("(This can't be used yet.)") }); // shortcut: TMs and key items do nothing, until moves can be taught and there are places for the others
		Question(EAsk::Item, FString(), { TEXT("Use"), TEXT("Give"), TEXT("Cancel") }, 2);
	}
}

// ---- drawing: a middle of 480 by 270 pixels on every screen, the colours go on to its edges ----

static FLinearColor Hex(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }

TArray<FString> ARemasterHUD::Fold(const FString& Text, int Most) const
{
	TArray<FString> Words, R = { FString() }; Text.ParseIntoArrayWS(Words);
	for (const FString& W : Words) { const FString Longer = R.Last().IsEmpty() ? W : R.Last() + TEXT(" ") + W; if (Wide(Longer) > Most && !R.Last().IsEmpty()) R.Add(W); else R.Last() = Longer; }
	return R;
}

void ARemasterHUD::Picture(const FString& Name, const TCHAR* Folder, FIntRect Part, float X, float Y, int S, float Light)
{
	if (UTexture2D* T = Art(*Name, Folder)) { const FVector2D Size(T->GetImportedSize()); DrawTexture(T, X, Y, Part.Width() * S, Part.Height() * S, Part.Min.X / Size.X, Part.Min.Y / Size.Y, Part.Width() / Size.X, Part.Height() / Size.Y, FLinearColor(Light, Light, Light)); }
}

void ARemasterHUD::DrawScreen(const ARemasterGame& G)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds(); const int S = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
	const float X0 = FMath::FloorToFloat((W - 480 * S) / 2), Y0 = FMath::FloorToFloat((H - 270 * S) / 2); const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const TArray<FMon>& Party = G.Story.Party; const FDex& Dex = G.Dex; const FLinearColor Dark = Hex(TEXT("24262E")), Deep = Hex(TEXT("16171D")), Rim = Hex(TEXT("4A4D5A")), White = FLinearColor::White; const FIntVector4 Cut(8, 8, 8, 8), Small(4, 4, 4, 4);
	const auto Put = [&](const FString& Text, float Px, float Py, bool bLight = true, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, bLight); };
	const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, true, A); };
	const auto Mid = [&](const FString& Text, float Px, float Py, bool bLight = true, float A = 1) { Put(Text, FMath::FloorToFloat(Px - Wide(Text) / 2.f), Py, bLight, A); };
	const auto Life = [&](const FMon& M) { const float P = float(M.Now) / Dex.Most(M); return Hex(P > 0.5f ? TEXT("2FC24A") : P > 0.2f ? TEXT("F0B81E") : TEXT("E0402E")); };
	const auto Mini = [&](const FMon& M, float Px, float Py, float Pace, float Light, int Size) { Picture(FString::Printf(TEXT("mini%d"), M.Index), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(0, FMath::Frac(T * Pace) >= 0.5f ? 32 : 0), X(Px), Y(Py), Size, Light); };
	const auto Back = [&](const TCHAR* High, const TCHAR* Low, const TCHAR* Edge) // from one colour to the other, with slanting stripes
	{
		for (int i = 0; i < 18; i++) DrawRect(FMath::Lerp(Hex(High), Hex(Low), i / 17.f), 0, FMath::FloorToFloat(H * i / 18), W, FMath::CeilToFloat(H / 18) + 1);
		for (int i = 0; i < 27; i++) for (const float At : { 0.1f, 0.62f }) DrawRect(Hex(Edge, 0.10f), W * At + (27 - i) * 5 * S, Y(i * 10), 70 * S, 10 * S);
		DrawRect(Hex(Edge), 0, Y(31), W, S); DrawRect(Hex(Edge), 0, Y(236), W, S);
	};
	const auto Foot = [&](const FString& Left, const TCHAR* Right) { if (G.Pages.Num()) return; Panel(X(8), Y(241), 464, 24, S, FIntVector4(3, 8, 3, 8), Dark, Rim); Put(Left, 18, 245); Ends(G.Named(Right), 460, 245); };
	const auto Head = [&](const TCHAR* Text, const TCHAR* Face) { Panel(X(8), Y(4), 120, 24, S, Cut, Hex(Face), White); Mid(Text, 68, 8); };

	if (G.OnShow == EScreen::Save)
	{
		DrawRect(FLinearColor(0, 0, 0, 0.45f), 0, 0, W, H); Panel(X(120), Y(22), 240, 158, S, FIntVector4(12, 12, 12, 12), Dark, Rim); Panel(X(130), Y(29), 84, 22, S, Cut, Hex(TEXT("1E6CB8")), Hex(TEXT("58A8F0"))); Mid(TEXT("SAVE"), 172, 32);
		DrawRect(Hex(TEXT("3A90E8")), X(130), Y(54), 220 * S, S); Put(TEXT("Nate"), 134, 59); Ends(Dex.Places.FindRef(G.Zone), 346, 59);
		const TPair<FString, FString> Lines[] = { { TEXT("Badges"), FString::FromInt(G.Story.Badges.Num()) }, { TEXT("Money"), FString::Printf(TEXT("$%d"), G.Story.Money) }, { TEXT("Play time"), Hours(G.Played) } };
		for (int i = 0; i < 3; i++) { Shape(X(130), Y(78 + i * 20), 220, 18, S, FIntVector4(2, 2, 2, 2), Deep); Put(Lines[i].Key, 137, 79 + i * 20); Ends(Lines[i].Value, 343, 79 + i * 20); }
		for (int i = 0; i < Party.Num(); i++) Mini(Party[i], 135 + i * 35, 142, 0, 1, S);
	}
	else if (G.OnShow == EScreen::Party)
	{
		Back(TEXT("1B3A22"), TEXT("08140C"), TEXT("3FAE3A")); Head(TEXT("POKéMON"), TEXT("2A7A22"));
		for (int i = 0; i < 6; i++)
		{
			const float Px = 8 + i % 2 * 234, Py = 37 + i / 2 * 66; if (!Party.IsValidIndex(i)) { Panel(X(Px), Y(Py), 230, 62, S, Cut, Hex(TEXT("101812"), 0.6f), Hex(TEXT("26382A"), 0.6f)); continue; }
			const FMon& M = Party[i]; const bool bOn = i == G.Cursor, bOut = M.Now <= 0; const float A = bOut ? 0.55f : 1; const FString& Name = Dex.Name(M);
			Panel(X(Px), Y(Py), 230, 62, S, Cut, i == G.Lifted ? Hex(TEXT("7A6412")) : bOn ? Hex(TEXT("2C6A24")) : Dark, bOn ? White : Rim); Mini(M, Px + 1, Py + 2, bOut ? 0 : bOn ? 3 : 1.3f, bOut ? 0.35f : 1, FMath::Max(1, S * 3 / 2));
			Put(Name, Px + 48, Py + 5, true, A); if (M.Gender < 2) Icon(33 + M.Gender, X(Px + 51 + Wide(Name)), Y(Py + 4), S, A); Ends(FString::Printf(TEXT("Lv.%d"), M.Level), Px + 220, Py + 5, A);
			Put(TEXT("HP"), Px + 48, Py + 20, true, A); Bar(X(Px + 65), Y(Py + 24), 155 * S, 7 * S, S, float(M.Now) / Dex.Most(M), Life(M)); Ends(FString::Printf(TEXT("%d/%d"), M.Now, Dex.Most(M)), Px + 220, Py + 38, A);
			const int Ill = bOut ? 6 : (int)M.Status - 1; if (Ill >= 0) Picture(TEXT("status"), TEXT("ui"), FIntRect(0, Ill * 12, 28, Ill * 12 + 12), X(Px + 48), Y(Py + 40), S); if (M.Item) Put(Dex.Items[M.Item], Px + (Ill >= 0 ? 80 : 48), Py + 38, true, A);
		}
		Foot(G.Lifted >= 0 ? FString(TEXT("Move it where?")) : G.Using ? (G.bGive ? TEXT("Give the ") : TEXT("Use the ")) + Dex.Items[G.Using] + (G.bGive ? TEXT(" to which?") : TEXT(" on which?")) : FString(TEXT("Choose a Pokémon.")), TEXT("{btn:A} Choose   {btn:B} Back"));
	}
	else if (G.OnShow == EScreen::Bag)
	{
		const TCHAR* Pockets[] = { TEXT("Items"), TEXT("Medicine"), TEXT("TMs"), TEXT("Berries"), TEXT("Key Items") }; const FLinearColor Gold = Hex(TEXT("E0A81E"));
		Back(TEXT("2E2A1C"), TEXT("0C0B08"), TEXT("E0A81E")); Head(TEXT("BAG"), TEXT("B8860E")); Picture(TEXT("pockets"), TEXT("ui"), FIntRect(G.Pocket * 24, 0, G.Pocket * 24 + 24, 24), X(134), Y(4), S); Ends(FString::Printf(TEXT("$%d"), G.Story.Money), 468, 9);
		for (int i = 0; i < 5; i++) { const bool bOn = i == G.Pocket; Panel(X(8 + i * 93), Y(36), 92, 21, S, Small, bOn ? Hex(TEXT("8A6610")) : Dark, bOn ? White : Rim); Mid(Pockets[i], 54 + i * 93, 38, true, bOn ? 1 : 0.6f); }
		const TArray<int> L = G.Goods(); const auto Item = [&](int I, float Px, float Py, int Size) { Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(I % 32 * 32, I / 32 * 32), X(Px), Y(Py), Size); };
		for (int i = 0; i < 8 && L.IsValidIndex(G.Top + i); i++)
		{
			const int I = L[G.Top + i], Py = 61 + i * 43 / 2; const bool bOn = G.Top + i == G.InList; Panel(X(8), Y(Py), 270, 20, S, FIntVector4(2, 5, 2, 5), bOn ? Hex(TEXT("6A5010")) : Dark, bOn ? White : Rim);
			Put(Dex.Items[I], 20, Py + 2); if (G.Pocket != 4) Ends(FString::Printf(TEXT("x%d"), G.Story.Bag.FindRef(I)), 268, Py + 2);
		}
		if (!L.Num()) Put(TEXT("Nothing in here."), 20, 66, true, 0.6f);
		if (L.Num() > 8) { DrawRect(Deep, X(281), Y(61), 3 * S, 171 * S); DrawRect(Gold, X(281), Y(61 + 171.f * G.Top / L.Num()), 3 * S, 171.f * 8 / L.Num() * S); }
		Panel(X(288), Y(61), 184, 171, S, Cut, Dark, Rim);
		if (L.IsValidIndex(G.InList))
		{
			const int I = L[G.InList]; Shape(X(348), Y(66), 64, 58, S, Cut, Hex(TEXT("3A3D48"))); Item(I, 356, 71, S * 2); Mid(Dex.Items[I], 380, 126); DrawRect(Rim, X(298), Y(143), 164 * S, S);
			const TArray<FString> Lines = Fold(Dex.ItemSaid[I], 166); for (int i = 0; i < Lines.Num() && i < 5; i++) Put(Lines[i], 297, 147 + i * 16);
		}
		Foot(TEXT("Choose an item."), TEXT("{btn:A} Choose   {btn:B} Back"));
	}
	else if (Party.IsValidIndex(G.Cursor)) // the summary, after Black 2's own card: a navy blueprint, white slanted plates
	{
		const int Grid = 12 * S; DrawRect(Hex(TEXT("12161F")), 0, 0, W, H); for (float V = FMath::Fmod(X0, float(Grid)); V < W; V += Grid) DrawRect(Hex(TEXT("2A3246")), V, 0, S, H); for (float V = FMath::Fmod(Y0, float(Grid)); V < H; V += Grid) DrawRect(Hex(TEXT("2A3246")), 0, V, W, S);
		const FMon& M = Party[G.Cursor]; const FKind& K = Dex.Kinds[M.Index]; const FLinearColor Navy = Hex(TEXT("232B4A")), Blue = Hex(TEXT("0C5A92")), Page = Hex(TEXT("F2F5FA"));
		DrawRect(Hex(TEXT("1590E0")), 0, Y(5), W, 21 * S); Put(TEXT("POKéMON INFO"), 14, 8);
		const TCHAR* Leaves[] = { TEXT("INFO"), TEXT("STATS"), TEXT("MOVES") }; for (int i = 0; i < 3; i++) { const bool bOn = i == G.Leaf; Panel(X(262 + i * 70), Y(6), 68, 19, S, Small, bOn ? Page : Blue, bOn ? White : Blue); Mid(Leaves[i], 296 + i * 70, 8, !bOn); }
		const auto Plate = [&](float Px, float Py, int Pw, int Ph, FIntVector4 Cuts) { Shape(X(Px), Y(Py), Pw, Ph, S, Cuts, Hex(TEXT("DCE3EC"))); };
		Shape(X(8), Y(32), 288, 203, S, FIntVector4(0, 0, 0, 16), Navy); Shape(X(300), Y(32), 172, 203, S, FIntVector4(0, 0, 0, 40), Navy);

		// the Pokemon itself, moving as in battle
		Plate(304, 36, 164, 36, FIntVector4(0, 0, 14, 0)); Put(Dex.Name(M), 312, 38, false); if (M.Gender < 2) Icon(33 + M.Gender, X(449), Y(37), S); Put(FString::Printf(TEXT("Lv.%d"), M.Level), 312, 55, false); Shape(X(336), Y(196), 100, 14, S, FIntVector4(6, 6, 6, 6), Hex(TEXT("161C34")));
		if (const auto* Both = Dex.Pictures.Find(M.Index))
		{
			const FDex::FPicture& Q = (*Both)[0]; int Big = S * 5 / 2; while (Big > 1 && (Q.Box.Height() * Big > 120 * S || Q.Box.Width() * Big > 160 * S)) Big--; const int F = Q.At(T * 60);
			Picture(FString::Printf(TEXT("%df"), M.Index), TEXT("mons"), FIntRect(F * Q.Size.X, 0, (F + 1) * Q.Size.X, Q.Size.Y), FMath::RoundToFloat(X(386) - (Q.Box.Min.X + Q.Box.Max.X) / 2.f * Big), Y(204) - Q.Box.Max.Y * Big, Big);
		}
		Mid(M.Item ? Dex.Items[M.Item] : FString(TEXT("No item")), 386, 215);

		if (G.Leaf == 0)
		{
			const TCHAR* Ills[] = { TEXT("Healthy"), TEXT("Paralyzed"), TEXT("Asleep"), TEXT("Frozen"), TEXT("Burned"), TEXT("Poisoned") }; const TArray<int>& Grow = Dex.Growth[K.Growth]; const int From = Grow[M.Level], Next = M.Level < 100 ? Grow[M.Level + 1] : From;
			const TPair<FString, FString> Lines[] = { { TEXT("Species"), Dex.Name(M) }, { TEXT("Type"), FString() }, { TEXT("Nature"), Dex.Natures[M.Nature] }, { TEXT("Trainer"), TEXT("Nate") }, { TEXT("Status"), M.Now <= 0 ? TEXT("Fainted") : Ills[(int)M.Status] } };
			Plate(108, 38, 182, 92, FIntVector4(0, 24, 0, 0)); for (int i = 0; i < 5; i++) { Put(Lines[i].Key, 18, 41 + i * 17); Put(Lines[i].Value, 116, 41 + i * 17, false); }
			for (int i = 0; i < (K.Types[0] == K.Types[1] ? 1 : 2); i++) { Icon(K.Types[i], X(115 + i * 80), Y(57), S); Put(Dex.Types[K.Types[i]], 134 + i * 80, 58, false); }
			Put(TEXT("Exp. Points"), 18, 144); Plate(108, 142, 182, 19, FIntVector4(8, 0, 0, 0)); Put(FString::FromInt(M.Exp), 120, 144, false); Put(TEXT("To next level"), 18, 168); Plate(108, 166, 182, 19, FIntVector4(8, 0, 0, 0)); Put(FString::FromInt(FMath::Max(0, Next - M.Exp)), 120, 168, false);
			Bar(X(108), Y(193), 182 * S, 7 * S, S, Next > From ? float(M.Exp - From) / (Next - From) : 0, Hex(TEXT("3A6AF0")));
		}
		else if (G.Leaf == 1)
		{
			const TCHAR* Names[] = { TEXT("HP"), TEXT("Attack"), TEXT("Defense"), TEXT("Sp. Atk"), TEXT("Sp. Def"), TEXT("Speed") }; const int Order[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }; const int Up = M.Nature / 5, Down = M.Nature % 5; // as the games number the natures
			Plate(108, 38, 182, 110, FIntVector4(0, 24, 0, 0)); Bar(X(176), Y(45), 80 * S, 7 * S, S, float(M.Now) / Dex.Most(M), Life(M));
			for (int i = 0; i < 6; i++)
			{
				const float Py = 41 + i * 17; Put(Names[i], 18, Py); Put(i ? FString::FromInt(Dex.Stat(M, i)) : FString::Printf(TEXT("%d/%d"), M.Now, Dex.Most(M)), 116, Py, false); if (Up == Down) continue;
				for (int k = 0; k < 4; k++) if (Order[Up] == i) DrawRect(Hex(TEXT("D83A3A")), X(153 - k), Y(Py + 6 + k), (2 * k + 1) * S, S); else if (Order[Down] == i) DrawRect(Hex(TEXT("2F6AD8")), X(150 + k), Y(Py + 6 + k), (7 - 2 * k) * S, S);
			}
			Plate(14, 156, 276, 72, FIntVector4(0, 10, 0, 10)); Shape(X(14), Y(156), 66, 18, S, FIntVector4(0, 0, 8, 0), Hex(TEXT("5A6070"))); Put(TEXT("Ability"), 20, 157); Put(Dex.Abilities[M.Ability], 90, 157, false);
			const TArray<FString> Lines = Fold(Dex.AbilitySaid[M.Ability], 250); for (int i = 0; i < Lines.Num() && i < 3; i++) Put(Lines[i], 26, 177 + i * 16, false);
		}
		else for (int i = 0; i < 4; i++)
		{
			const float Py = 37 + i * 27; const bool bHas = M.Moves.IsValidIndex(i), bOn = bHas && i == G.Reading; Panel(X(14), Y(Py), 276, 25, S, Cut, bOn ? Hex(TEXT("5A3A88")) : Dark, bOn ? White : Hex(TEXT("7A4AC0"))); if (!bHas) { Mid(TEXT("-----"), 152, Py + 5, true, 0.6f); continue; }
			const FMove& V = Dex.Moves[M.Moves[i].Move]; Icon(V.Type, X(24), Y(Py + 4), S); Put(V.Name, 45, Py + 5); Ends(FString::Printf(TEXT("PP %d/%d"), M.Moves[i].PP, V.PP), 280, Py + 5); if (!bOn) continue;
			const TCHAR* Sorts[] = { TEXT("Status"), TEXT("Physical"), TEXT("Special") }; const int Icons[] = { 20, 18, 19 }; Plate(14, 148, 276, 82, FIntVector4(0, 10, 0, 10)); Icon(Icons[V.Category], X(20), Y(150), S); Put(Sorts[V.Category], 39, 151, false);
			Put(TEXT("Power ") + (V.Power > 1 ? FString::FromInt(V.Power) : FString(TEXT("--"))), 104, 151, false); Put(TEXT("Accuracy ") + (V.Accuracy > 0 && V.Accuracy <= 100 ? FString::FromInt(V.Accuracy) : FString(TEXT("--"))), 184, 151, false);
			const TArray<FString> Lines = Fold(Dex.MoveSaid[M.Moves[i].Move], 256); for (int k = 0; k < Lines.Num() && k < 3; k++) Put(Lines[k], 24, 172 + k * 17, false);
		}
		Foot(G.Leaf == 2 ? TEXT("Up, down: moves") : TEXT("Up, down: other Pokémon"), TEXT("Left, right: pages   {btn:B} Back"));
	}
	if (G.Wipe < 1 && G.OnShow != EScreen::Save) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, W, H);
}
