// The menus of the field (Pokemon and its summary, Bag, Save) and the saved game itself.
#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Dom/JsonObject.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Crc.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "Windows/WindowsHWrapper.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

void SaveNicknames(FArchive& Ar, FStory& S); // Nickname.cpp

DEFINE_LOG_CATEGORY_STATIC(LogRemasterMenu, Log, All);

// ---- the saved game ----

static constexpr uint32 SAVE_MARK = 0x584C4442; // "BDLX"
static constexpr int MAX_SAVE = 8 * 1024 * 1024, MAX_PARKED = 32, ROM_WORD = 0xFFFF, PEOPLE = 255;

static bool Between(int N, int Low, int High) { return N >= Low && N <= High; }
static int Count(FArchive& Ar, int Num, int Limit, int Bytes)
{
	Ar << Num; if (Ar.IsLoading() && (!Between(Num, 0, Limit) || int64(Num) * Bytes > Ar.TotalSize() - Ar.Tell())) Ar.SetError();
	return Ar.IsError() ? 0 : Num;
}
template<class T> static void Array(FArchive& Ar, TArray<T>& A, int Limit, int Bytes)
{
	const int N = Count(Ar, A.Num(), Limit, Bytes); if (Ar.IsLoading()) A.SetNum(N);
	for (T& V : A) { if (Ar.IsError()) break; Ar << V; }
}
static void Numbers(FArchive& Ar, TSet<int>& S)
{
	const int N = Count(Ar, S.Num(), ROM_WORD + 1, 4);
	if (Ar.IsSaving()) { for (int V : S) Ar << V; return; }
	for (int i = 0; i < N && !Ar.IsError(); i++)
	{
		int V = 0; Ar << V; if (!Between(V, 0, ROM_WORD) || S.Contains(V)) Ar.SetError(); else S.Add(V);
	}
}
template<class T> static void Entries(FArchive& Ar, TMap<int, T>& M, int Limit, int Bytes)
{
	const int N = Count(Ar, M.Num(), Limit, Bytes);
	if (Ar.IsSaving()) { for (auto& P : M) { int K = P.Key; Ar << K << P.Value; } return; }
	for (int i = 0; i < N && !Ar.IsError(); i++)
	{
		int K = 0; T V{}; Ar << K << V; if (M.Contains(K)) Ar.SetError(); else M.Add(K, V);
	}
}
static FArchive& operator<<(FArchive& Ar, FSlot& S) { return Ar << S.Move << S.PP; }
static void PartyMon(FArchive& Ar, FMon& M, uint32 Version)
{
	Ar << M.Index << M.Level << M.Exp << M.Now << M.Nature << M.Ability << M.Item << M.Sleep << M.Gender; for (int& V : M.IV) Ar << V; for (int& V : M.EV) Ar << V;
	uint8 Status = (uint8)M.Status; Ar << Status; M.Status = (EStatus)Status; Array(Ar, M.Moves, 4, 8);
	if (Version >= 4) Ar << M.SleepFirst; else M.SleepFirst = M.Status == EStatus::Asleep ? M.Sleep : 0;
	if (Version >= 7) Ar << M.Friend << M.Steps; if (Version >= 12) Ar << M.bShiny; if (Version >= 15) Ar << M.Home;
}
static FArchive& operator<<(FArchive& Ar, FSavedPerson& P)
{
	return Ar << P.Id << P.Sprite << P.Facing << P.Home << P.At.X << P.At.Y << P.Start.X << P.Start.Y << P.bScenePerson << P.bVisible << P.bLocked << P.bStill;
}
static void Boxes(FArchive& Ar, FStory& S, uint32 Version)
{
	Ar << S.BoxShown; const int K = Count(Ar, S.Stored.Num(), BOXES * BOX_SIZE, Version >= 7 ? 105 : 97);
	if (Ar.IsSaving()) { for (auto& P : S.Stored) { int Place = P.Key; Ar << Place; PartyMon(Ar, P.Value, Version); } return; }
	for (int i = 0; i < K && !Ar.IsError(); i++) { int Place = 0; FMon M; Ar << Place; PartyMon(Ar, M, Version); if (!Between(Place, 0, BOXES * BOX_SIZE - 1) || S.Stored.Contains(Place)) Ar.SetError(); else S.Stored.Add(Place, MoveTemp(M)); }
}
static void OwnFields(FArchive& Ar, FStory& S, const uint32 Version) // the DexNav and the Medals
{
	if (Version < 11) return;
	Entries(Ar, S.Sought, ROM_WORD, 8); Ar << S.Chain << S.ChainKind; Entries(Ar, S.Records, ROM_WORD, 8); Entries(Ar, S.Medals, 255, 8); Ar << S.MedalRank;
}
static void All(FArchive& Ar, FSaved& G, uint32 Version, int Items)
{
	FStory& S = G.Story; if (Version >= 14) Ar << S.Game; if (!KindOf(S.Game)) return Ar.SetError();
	Ar << G.Zone << G.At.X << G.At.Y << G.Facing << G.Played;
	// UE's v1/v2 containers wrote an int32 count followed by elements (key then value for a map).
	Numbers(Ar, S.Flags); Numbers(Ar, S.Beaten); Numbers(Ar, S.Badges); Entries(Ar, S.Vars, ROM_WORD + 1, 8); Entries(Ar, S.Bag, Items, 8);
	Ar << S.Money << S.Difficulty; const int N = Count(Ar, S.Party.Num(), 6, Version >= 7 ? 101 : Version >= 4 ? 93 : 89); if (Ar.IsLoading()) S.Party.SetNum(N);
	for (FMon& M : S.Party) { if (Ar.IsError()) break; PartyMon(Ar, M, Version); }
	Ar << S.Friend.bOn << S.Friend.bMoves << S.Friend.Sprite << S.Friend.Script; if (Version > 1) Ar << S.RestZone << S.RestAt.X << S.RestAt.Y;
	if (Version >= 5) { TArray<int> Letters; for (const TCHAR L : S.Name) Letters.Add(L); Array(Ar, Letters, 7, 4); if (Ar.IsLoading() && Letters.Num()) { S.Name.Reset(); for (const int L : Letters) S.Name.AppendChar(TCHAR(L)); } } // before that everyone was Nate
	G.bVisit = Version >= 3;
	if (G.bVisit) { Ar << G.Tune; Array(Ar, G.People, PEOPLE, 48); Array(Ar, G.Waiting, ROM_WORD + 1, 4); Entries(Ar, G.Placed, PEOPLE, 16); }
	if (Version >= 6) Boxes(Ar, S, Version);
	if (Version >= 8) { Numbers(Ar, S.Seen); Numbers(Ar, S.Caught); Ar << S.Id << S.Began; } // the Pokedex and the Trainer Card
}
static void SaveBalls(FArchive& Ar, FStory& S, uint32 Version) // which one each lives in
{
	if (Version < 13) return;
	TArray<FMon*> All; for (FMon& M : S.Party) All.Add(&M); for (auto& P : S.Stored) All.Add(&P.Value);
	for (FMon* M : All) { Ar << M->Ball; if (M->Ball < 1 || M->Ball > 1000) return Ar.SetError(); }
}
static void SaveParked(FArchive& Ar, FStory& S, uint32 Version) // before the Eggs: those end the file, and may be missing
{
	if (Version < 15) return;
	const int N = Count(Ar, S.Parked.Num(), MAX_PARKED, 4); if (Ar.IsLoading()) S.Parked.SetNum(N);
	for (TArray<uint8>& P : S.Parked) { if (Ar.IsError()) return; const int Long = Count(Ar, P.Num(), MAX_SAVE, 1); if (Ar.IsLoading()) P.SetNumUninitialized(Long); Ar.Serialize(P.GetData(), Long); }
}
void FStory::Settle()
{
	const auto Set = [&](FMon& M) { if (!M.Home) M.Home = Game; };
	for (FMon& M : Party) Set(M); for (auto& P : Stored) Set(P.Value); for (auto& R : Care.Resident) if (R.IsSet()) Set(R.GetValue());
}
static void SaveEggs(FArchive& Ar, FStory& S, uint32 Version)
{
	if (Version < 10) return;
	if (Ar.IsLoading() && Ar.AtEnd()) return;
	int32 Boxed = 0; for (const auto& P : S.Stored) Boxed += P.Value.IsEgg();
	if (Ar.IsSaving() && !S.Care.Resident[0].IsSet() && !S.Care.Resident[1].IsSet()
		&& !S.Party.ContainsByPredicate([](const FMon& M) { return M.IsEgg(); }) && (Version < 12 || !Boxed)) return;
	uint32 Marker = 0x53474745; Ar << Marker; if (Marker != 0x53474745) return Ar.SetError();
	for (FMon& M : S.Party) { Ar << M.Incubation; if (Version >= 12) Ar << M.From; }
	for (int Slot = 0; Slot < 2 && !Ar.IsError(); ++Slot)
	{
		auto& Resident = S.Care.Resident[Slot];
		uint8 Present = Resident.IsSet() ? 1 : 0; Ar << Present;
		if (Present > 1) return Ar.SetError();
		if (!Present) continue;
		if (Ar.IsLoading()) Resident.Emplace();
		FMon& M = Resident.GetValue();
		PartyMon(Ar, M, Version);
		TArray<uint16> Letters; for (const TCHAR L : M.Nick) Letters.Add(uint16(L));
		Array(Ar, Letters, FMon::NICK, 2);
		if (Ar.IsLoading()) for (const uint16 Letter : Letters) M.Nick.AppendChar(TCHAR(Letter));
		Ar << S.Care.Earned[Slot]; if (Version >= 13) Ar << M.Ball;
	}
	if (Version < 12) return;
	Ar << S.Care.Walked << S.Care.Seed << Boxed; // then the Eggs in the boxes: place, steps, from whom
	if (Ar.IsSaving()) { for (auto& P : S.Stored) if (P.Value.IsEgg()) { int Place = P.Key; Ar << Place << P.Value.Incubation << P.Value.From; } return; }
	for (int i = 0; i < Boxed && !Ar.IsError(); i++) { int Place = 0, Steps = 0, From = 0; Ar << Place << Steps << From; if (FMon* M = S.Stored.Find(Place)) { M->Incubation = Steps; M->From = From; } else Ar.SetError(); }
}

static bool Parts(FArchive& Ar, FSaved& G, uint32 Version, int Items) // the body, both ways
{
	FStory& S = G.Story; All(Ar, G, Version, Items); if (Version >= 9 && !Ar.IsError()) SaveNicknames(Ar, S); if (!Ar.IsError()) FieldItemSave(Ar, S, Version); if (!Ar.IsError()) OwnFields(Ar, S, Version);
	if (!Ar.IsError()) SaveBalls(Ar, S, Version); if (!Ar.IsError()) SaveParked(Ar, S, Version); if (!Ar.IsError()) SaveEggs(Ar, S, Version); return !Ar.IsError();
}

TArray<uint8> Pack(FSaved& G, int Items, uint32 Version)
{
	G.Story.Settle(); TArray<uint8> Body, D; { FMemoryWriter Out(Body); Parts(Out, G, Version, Items); }
	const uint32 Head[] = { SAVE_MARK, Version, FCrc::MemCrc32(Body.GetData(), Body.Num()) }; D.Append((const uint8*)Head, sizeof Head); D.Append(Body); return D;
}
static bool Bad(int Line) { UE_LOG(LogRemasterMenu, Warning, TEXT("a save breaks the rule in line %d"), Line); return false; }
static bool Whole(const TArray<uint8>& D, uint32 (&Head)[3]) // mark, version and checksum
{
	if (D.Num() < 16 || D.Num() > MAX_SAVE) return false;
	FMemory::Memcpy(Head, D.GetData(), sizeof Head); return Head[0] == SAVE_MARK && Head[1] >= 1 && Head[1] <= SAVE_VERSION && Head[2] == FCrc::MemCrc32(D.GetData() + 12, D.Num() - 12);
}
int GameOf(const TArray<uint8>& D)
{
	uint32 Head[3]; if (!Whole(D, Head)) return 0;
	int Game = BLACK2; if (Head[1] >= 14) FMemory::Memcpy(&Game, D.GetData() + 12, 4); return Game;
}
bool Unpack(const TArray<uint8>& D, FSaved& G, const FObj& Data, const FDex& Dex, bool bPlace)
{
	uint32 Head[3]; if (!Whole(D, Head)) return false;
	FMemoryReader In(D); In.Seek(12); if (!Parts(In, G, Head[1], Dex.Items.Num()) || In.Tell() != D.Num()) return Bad(__LINE__);

	const FObj Scenes = Data->GetObjectField(TEXT("scenes")), Sprites = Data->GetObjectField(TEXT("sprites")); const FObj *Here = nullptr, *Rest = nullptr;
	const auto TileIn = [](const FObj& Scene, FIntPoint T, int Edge = 0) { return Between(T.X, -Edge, Scene->GetIntegerField(TEXT("w")) - 1 + Edge) && Between(T.Y, -Edge, Scene->GetIntegerField(TEXT("h")) - 1 + Edge); };
	const auto Facing = [](int V) { return Between(V, NORTH, EAST); };
	const auto Sprite = [&](int V) { return !bPlace || V == STONE || Sprites->HasField(FString::FromInt(V)); };
	FStory& S = G.Story; if (Head[1] < 15) S.Settle();
	if (S.Parked.Num()) // one that cannot be read stays as it is, and only its game is closed; but a game within a game, or the same one twice, was never written
	{
		TSet<FIntPoint> Kinds = { { KindOf(S.Game)->Region, KindOf(S.Game)->Part } };
		for (const TArray<uint8>& P : S.Parked) if (const int Other = GameOf(P))
		{
			const FGameKind* K = KindOf(Other); bool bTwice = false; if (!K) return Bad(__LINE__); Kinds.Add({ K->Region, K->Part }, &bTwice); if (bTwice) return Bad(__LINE__);
			uint32 Of[3]; Whole(P, Of); FMemoryReader Deep(P); Deep.Seek(12); FSaved Inner; if (Of[1] >= 15 && Parts(Deep, Inner, Of[1], Dex.Items.Num()) && Inner.Story.Parked.Num()) return Bad(__LINE__);
		}
	}
	if (bPlace && (!Scenes->TryGetObjectField(FString::FromInt(G.Zone), Here) || !TileIn(*Here, G.At) || !Scenes->TryGetObjectField(FString::FromInt(S.RestZone), Rest) || !TileIn(*Rest, S.RestAt))) return Bad(__LINE__);
	if (!Facing(G.Facing) || !FMath::IsFinite(G.Played) || G.Played < 0 || G.Played > double(MAX_int32) || !Between(S.Difficulty, 0, 2) || !Between(S.Money, 0, MAX_int32 / 2)) return Bad(__LINE__);
	if (!Between(S.Friend.Script, 0, ROM_WORD) || S.Friend.Sprite < 0 || (S.Friend.bOn && !Sprite(S.Friend.Sprite)) || (G.bVisit && !Between(G.Tune, -1, ROM_WORD))) return Bad(__LINE__);
	for (const auto& V : S.Vars) if (!Between(V.Key, 0, 0x7FFF) || !Between(V.Value, -ROM_WORD, ROM_WORD)) return Bad(__LINE__);
	const auto Item = [&](int I) { return Dex.Items.IsValidIndex(I) && Dex.Goods.IsValidIndex(I) && Dex.ItemSaid.IsValidIndex(I); };
	for (const auto& V : S.Bag) if (!Item(V.Key) || !Between(V.Value, 0, MAX_int32 / 2)) return Bad(__LINE__);
	if (!Between(S.RepelSteps, 0, 250) || (S.RegisteredItem && (!Item(S.RegisteredItem) || Dex.Goods[S.RegisteredItem].Pocket != 4 || S.Bag.FindRef(S.RegisteredItem) <= 0))) return Bad(__LINE__);
	for (const auto& V : S.Sought) if (!Dex.Kinds.IsValidIndex(V.Key) || !Between(V.Value, 0, 999)) return Bad(__LINE__);
	for (const auto& V : S.Records) if (!Between(V.Key, 0, ROM_WORD) || V.Value < 0) return Bad(__LINE__);
	for (const auto& V : S.Medals) if (!Between(V.Key, 0, 254) || V.Value < 0) return Bad(__LINE__);
	if (!Between(S.Chain, 0, 999) || !Between(S.ChainKind, 0, Dex.Kinds.Num() - 1) || !Between(S.MedalRank, 0, 4)) return Bad(__LINE__);
	TArray<const FMon*> Owned; for (const FMon& M : S.Party) Owned.Add(&M); for (const auto& P : S.Stored) Owned.Add(&P.Value);
	for (int Slot = 0; Slot < 2; ++Slot) if (S.Care.Resident[Slot].IsSet())
	{
		if (!Between(S.Care.Earned[Slot], 0, MAX_int32 / 2)) return Bad(__LINE__);
		Owned.Add(&S.Care.Resident[Slot].GetValue());
	}
	if (!Between(S.BoxShown, 0, BOXES - 1) || !Between(S.Care.Walked, 0, 256) || S.Care.Seed < 0 || (S.Care.Seed && !(S.Care.Resident[0].IsSet() && S.Care.Resident[1].IsSet()))) return Bad(__LINE__);
	for (const FMon* Each : Owned)
	{
		const FMon& M = *Each;
		if (!Between(M.Incubation, 0, 1000000) || !Between(M.From, 0, 2) || !KindOf(M.Home) || (M.IsEgg() && (M.Now != 0 || M.Item || M.Level != 1 || M.Status != EStatus::Well))) return Bad(__LINE__);
		if (M.Index <= 0 || !Dex.Kinds.IsValidIndex(M.Index) || !Between(M.Level, 1, 100) || !Between(M.Nature, 0, 24) || !Dex.Natures.IsValidIndex(M.Nature) ||
			!Dex.Abilities.IsValidIndex(M.Ability) || !Dex.AbilitySaid.IsValidIndex(M.Ability) || !Item(M.Item) || !Between(M.Gender, 0, 2) || !Between(M.Friend, -1, 255) || M.Steps < 0 ||
			!Between((int)M.Status, 0, (int)EStatus::Poisoned) || !Between(M.Sleep, M.Status == EStatus::Asleep ? 1 : -1, 4) ||
			(M.Status == EStatus::Asleep ? !Between(M.SleepFirst, M.Sleep, 4) : M.SleepFirst != 0)) return Bad(__LINE__);
		int EV = 0; for (int i = 0; i < 6; i++) { if (!Between(M.IV[i], 0, 31) || !Between(M.EV[i], 0, 255)) return Bad(__LINE__); EV += M.EV[i]; }
		const FKind& Kind = Dex.Kinds[M.Index]; if (Kind.Name.IsEmpty()) return Bad(__LINE__);
		const int Growth = Kind.Growth; if (!Dex.Growth.IsValidIndex(Growth) || !Dex.Growth[Growth].IsValidIndex(100)) return Bad(__LINE__);
		const auto& Needs = Dex.Growth[Growth]; if (EV > 510 || !Between(M.Exp, Needs[M.Level], M.Level < 100 ? Needs[M.Level + 1] - 1 : Needs[100]) || !Between(M.Now, 0, Dex.Most(M))) return Bad(__LINE__);
		for (const TCHAR L : M.Nick) if (!Data->GetObjectField(TEXT("font"))->GetObjectField(TEXT("chars"))->HasField(FString::FromInt(L))) return Bad(__LINE__);
		for (const FSlot& V : M.Moves)
			if (V.Move <= 0 || !Dex.Moves.IsValidIndex(V.Move) || !Dex.Used.IsValidIndex(V.Move) || Dex.Used[V.Move].Num() < 2 || !Dex.MoveSaid.IsValidIndex(V.Move) || !Between(V.PP, 0, Dex.Moves[V.Move].PP)) return Bad(__LINE__);
	}

	if (Head[1] < 8) { for (const FMon* M : Owned) S.Own(M->Index); S.Id = Head[2] & 0xFFFF; } // from before the Pokedex: what is owned counts, and the file makes the number, the same one until it is saved
	for (const int I : S.Seen) if (I <= 0 || !Dex.Kinds.IsValidIndex(I) || Dex.Kinds[I].Name.IsEmpty()) return Bad(__LINE__);
	if (!S.Seen.Includes(S.Caught) || !Between(S.Id, 0, 0xFFFF) || S.Began < 0 || S.Began > FDateTime::MaxValue().GetTicks()) return Bad(__LINE__);

	if (!bPlace) return true;
	int Last = -1; const int Triggers = (*Here)->GetArrayField(TEXT("when")).Num();
	for (int Id : G.Waiting) { if (Id <= Last || Id >= Triggers) return Bad(__LINE__); Last = Id; }
	for (const auto& P : G.Placed) if (!Between(P.Key, 0, 253) || !TileIn(*Here, P.Value.Key, 32) || !Facing(P.Value.Value)) return Bad(__LINE__);
	TSet<int> Seen;
	for (const FSavedPerson& P : G.People)
	{
		if (!Between(P.Id, 0, 254) || Seen.Contains(P.Id) || !Sprite(P.Sprite) || !TileIn(*Here, P.At, 32) || !TileIn(*Here, P.Start, 32) || !Facing(P.Facing) || !Facing(P.Home)) return Bad(__LINE__);
		Seen.Add(P.Id);
		if (P.Id == 254 && (P.bScenePerson || P.Sprite != S.Friend.Sprite)) return Bad(__LINE__);
		if (P.bScenePerson && !(*Here)->GetArrayField(TEXT("people")).ContainsByPredicate([&](const auto& V) { const FObj O = V->AsObject(); return O->GetIntegerField(TEXT("id")) == P.Id && (O->HasField(TEXT("look")) /* a variable tells it */ || O->GetIntegerField(TEXT("sprite")) == P.Sprite); })) return Bad(__LINE__);
	}
	return true;
}

// Open once, bound the allocation by that handle's length, and identify unreadable files separately from missing files.
static FSaveFileState FileState(const FString& Path)
{
	FSaveFileState R; const DWORD Share = FILE_SHARE_READ | FILE_SHARE_DELETE;
	HANDLE File = ::CreateFileW(*Path, GENERIC_READ, Share, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr); const bool bRead = File != INVALID_HANDLE_VALUE;
	if (!bRead)
	{
		const DWORD Error = ::GetLastError(); if (Error == ERROR_FILE_NOT_FOUND || Error == ERROR_PATH_NOT_FOUND) return R;
		File = ::CreateFileW(*Path, FILE_READ_ATTRIBUTES, Share | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
	}
	R.bPresent = true; R.bKnown = false; if (File == INVALID_HANDLE_VALUE) return R;
	ON_SCOPE_EXIT { ::CloseHandle(File); };
	BY_HANDLE_FILE_INFORMATION I{}; if (!::GetFileInformationByHandle(File, &I) || (I.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) return R;
	const uint32 Stamp[] = { I.dwVolumeSerialNumber, I.nFileIndexHigh, I.nFileIndexLow, I.nFileSizeHigh, I.nFileSizeLow, I.ftCreationTime.dwHighDateTime, I.ftCreationTime.dwLowDateTime, I.ftLastWriteTime.dwHighDateTime, I.ftLastWriteTime.dwLowDateTime };
	FMemory::Memcpy(R.Stamp, Stamp, sizeof Stamp); R.bKnown = true;
	if (bRead && I.nFileSizeHigh == 0 && I.nFileSizeLow <= MAX_SAVE)
	{
		R.Bytes.SetNumUninitialized(I.nFileSizeLow); DWORD Got = 0;
		if (I.nFileSizeLow && (!::ReadFile(File, R.Bytes.GetData(), I.nFileSizeLow, &Got, nullptr) || Got != I.nFileSizeLow)) R.Bytes.Reset();
	}
	return R;
}

static bool StageBytes(const FString& Path, const TArray<uint8>& Bytes)
{
	HANDLE File = ::CreateFileW(*Path, GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
	if (File == INVALID_HANDLE_VALUE) return false;
	DWORD Written = 0; const bool bGood = ::WriteFile(File, Bytes.GetData(), Bytes.Num(), &Written, nullptr) && Written == (DWORD)Bytes.Num() && ::FlushFileBuffers(File);
	::CloseHandle(File); if (!bGood) ::DeleteFileW(*Path); return bGood;
}

static FString Hours(double Seconds) { return FString::Printf(TEXT("%d:%02d"), int(Seconds / 3600), int(Seconds / 60) % 60); }

FString ARemasterGame::SaveFile() const // tests have one of their own, so that they never touch the player's
{
	FString Name = FCString::Strifind(FCommandLine::Get(), TEXT("-Play=")) ? TEXT("test") : TEXT("boundless"); FParse::Value(FCommandLine::Get(), TEXT("-Save="), Name);
	return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("saves") / Name + TEXT(".sav"));
}

static bool NewerSave(const TArray<uint8>& Bytes)
{
	uint32 Header[3];
	if (Bytes.Num() < sizeof Header) return false;
	FMemory::Memcpy(Header, Bytes.GetData(), sizeof Header);
	return Header[0] == SAVE_MARK && Header[1] > SAVE_VERSION;
}

bool ARemasterGame::ReadSave(const FString& PathOverride)
{
	const FString Path = PathOverride.IsEmpty() ? SaveFile() : PathOverride;
	bSaved = bSavedFromBackup = false; SaveSource = {}; OwnSave = {}; OwnBackup = {}; DamagedMain = {}; SaveNotice.Reset();
	for (int i = 0; i < 2; i++)
	{
		const FString At = i ? Path + TEXT(".bak") : Path; FSaveFileState File = FileState(At); FSaved G;
		if (NewerSave(File.Bytes)) { SaveNotice = TEXT("Save needs a newer version."); return false; }
		if (const int Of = GameOf(File.Bytes); KindOf(Of) && !ReadGame(Of)) { SaveNotice = TEXT("The files of this game are missing."); return false; } // the save is whole: no backup instead of it
		if (!Unpack(File.Bytes, G, Data, Dex))
		{
			if (File.bPresent) { SaveNotice = TEXT("Save could not be read."); UE_LOG(LogRemasterMenu, Warning, TEXT("%s is unreadable"), *At); }
			if (!i) DamagedMain = MoveTemp(File);
			continue;
		}
		SaveNotice.Reset();
		Saved = MoveTemp(G); SaveSource = MoveTemp(File); bSavedFromBackup = i != 0; return bSaved = true;
	}
	return false;
}

FSaved ARemasterGame::Snapshot() const
{
	FSaved G; G.Story = Story; G.Zone = Zone; G.At = Hero.At; G.Facing = Hero.Facing; G.Played = Played; G.Tune = FieldTune; G.Placed = Placed;
	for (const FFigure& F : People) G.People.Add({ F.Id, F.Sprite, F.Facing, F.Home, F.At, F.Start, F.bScenePerson, F.Quad->IsVisible(), F.bLocked, F.bStill });
	for (const FTrigger& T : Waiting) G.Waiting.Add(T.VisitId);
	return G;
}

ESaveResult ARemasterGame::WriteSave(bool bApproved, const FString& PathOverride)
{
	const FString Path = PathOverride.IsEmpty() ? SaveFile() : PathOverride, Bak = Path + TEXT(".bak"), Lock = Path + TEXT(".lock");
	IFileManager& Files = IFileManager::Get(); Files.MakeDirectory(*FPaths::GetPath(Path), true);
	// Keep the lock file: closing the share-denied handle unlocks the slot, even after process termination.
	HANDLE Guard = ::CreateFileW(*Lock, GENERIC_WRITE, 0, nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
	if (Guard == INVALID_HANDLE_VALUE) return ESaveResult::Failed;
	ON_SCOPE_EXIT { ::CloseHandle(Guard); };
	const FSaveFileState Main = FileState(Path), Back = FileState(Bak);
	FSaved Old, Backup; const auto Here = [&](const TArray<uint8>& B) { const FGameKind* K = KindOf(GameOf(B)); return !K || K->Block == Block; }; // after a journey the file is still the other game's
	const bool bMain = Unpack(Main.Bytes, Old, Data, Dex, Here(Main.Bytes)), bBack = Unpack(Back.Bytes, Backup, Data, Dex, Here(Back.Bytes));
	if (NewerSave(Main.Bytes) || NewerSave(Back.Bytes)) return ESaveResult::Newer;
	const bool bOwnMain = bMain && Main == OwnSave;
	const bool bRepair = bSavedFromBackup && !bMain && Main == DamagedMain && bBack && Back == OwnBackup;
	const bool bOccupied = Main.bPresent || Back.bPresent, bReadable = Main.bPresent ? bMain : bBack;
	const bool bOwn = Main.bPresent ? bOwnMain : bBack && Back == OwnBackup;
	if (bApproved && (!Main.bKnown || !Back.bKnown)) return ESaveResult::Failed;
	if (bOccupied && !bRepair && (!bOwn || !bReadable) && (!bApproved || !(Main == AskedSave && Back == AskedBackup)))
	{
		AskedSave = Main; AskedBackup = Back; return bReadable ? ESaveResult::Other : ESaveResult::Unreadable;
	}
	if (!Main.bKnown || !Back.bKnown) return ESaveResult::Failed;

	FSaved G = Snapshot();
	const TArray<uint8> D = Pack(G, Dex.Items.Num());

	const FString Id = FGuid::NewGuid().ToString(), New = Path + TEXT(".new-") + Id, Previous = Path + TEXT(".previous-") + Id;
	if (!StageBytes(New, D)) return ESaveResult::Failed;
	ON_SCOPE_EXIT { ::DeleteFileW(*New); };
	FSaved Again; const FSaveFileState Fresh = FileState(New);
	if (Fresh.Bytes != D || !Unpack(Fresh.Bytes, Again, Data, Dex)) return ESaveResult::Failed;

	// Protect the previous good primary before publishing the new one.
	if (Main.bPresent && !bOwnMain && !::CopyFileW(*Path, *(Path + TEXT(".replaced-") + Id), true)) return ESaveResult::Failed;
	if (bMain && Back.bPresent && (!bBack || !(Back == OwnBackup)) && !::CopyFileW(*Bak, *(Bak + TEXT(".replaced-") + Id), true)) return ESaveResult::Failed;
	if (bMain && (Main.Bytes[4] != uint8(SAVE_VERSION) || Story.Parked.Num() > Old.Story.Parked.Num()) && !::CopyFileW(*Path, *(Path + TEXT(".kept-") + Id), true)) return ESaveResult::Failed; // the last one an older game can read, or from before a game was left
	if (bMain && !StageBytes(Previous, Main.Bytes)) return ESaveResult::Failed;
	ON_SCOPE_EXIT { if (bMain) ::DeleteFileW(*Previous); };
	if (!(Main == FileState(Path)) || !(Back == FileState(Bak))) return ESaveResult::Failed;
	if (bMain)
	{
		if (!::MoveFileExW(*Previous, *Bak, MOVEFILE_WRITE_THROUGH | (Back.bPresent ? MOVEFILE_REPLACE_EXISTING : 0))) return ESaveResult::Failed;
		OwnBackup = FileState(Bak);
	}
	if (!::MoveFileExW(*New, *Path, MOVEFILE_WRITE_THROUGH | (Main.bPresent ? MOVEFILE_REPLACE_EXISTING : 0))) return ESaveResult::Failed;
	bSavedFromBackup = false;
	Saved = MoveTemp(G); bSaved = true; OwnSave = FileState(Path);
	UE_LOG(LogRemasterMenu, Display, TEXT("saved: zone %d at %d,%d, %d in the party, %d kinds of item, %d flags"), Zone, Hero.At.X, Hero.At.Y, Story.Party.Num(), Story.Bag.Num(), Story.Flags.Num());
	return ESaveResult::Written;
}

void ARemasterGame::Resume()
{
	if (bSavedFromBackup) OwnBackup = SaveSource; else OwnSave = SaveSource;
	bTitle = false; MenuOpen = 0; TitleShow.Reset(); Story = Saved.Story; Played = Saved.Played; Recall(); Load(Saved.Zone, Saved.At, Saved.Facing, &Saved);
	if (bSavedFromBackup) Say({ TEXT("Loaded your backup save.") });
	UE_LOG(LogRemasterMenu, Display, TEXT("goes on: zone %d at %d,%d, %d in the party, %d kinds of item, %d flags"), Zone, Hero.At.X, Hero.At.Y, Story.Party.Num(), Story.Bag.Num(), Story.Flags.Num());
}

// ---- the pause menu (drawn and walked through in Pause.cpp) ----

TArray<FCell> ARemasterGame::MenuRows() const // Type: the row's icon, which also says what it does
{
	TArray<FCell> R; const auto Add = [&](const FString& Text, int What, const FString& Note = FString()) { R.Add({ Text, Note, What }); };
	if (bTitle) { if (bSaved) Add(TEXT("Continue"), DO_RESUME, Hours(Saved.Played)); Add(TEXT("New game"), DO_NEW); }
	else
	{
		if (Story.Party.Num()) Add(TEXT("Pokémon"), DO_PARTY);
		if (Zukan && Story.Seen.Num()) Add(TEXT("Pokédex"), DO_DEX);
		if (Story.Bag.FindRef(NAV_ITEM) > 0) Add(Dex.Items[NAV_ITEM], NAV_ITEM);
		Add(TEXT("Bag"), DO_BAG); Add(TEXT("Save"), DO_SAVE); if (Card) Add(TEXT("Card"), DO_CARD);
		if (Medals && Story.Bag.FindRef(MEDAL_ITEM) > 0) Add(Dex.Items[MEDAL_ITEM], MEDAL_ITEM);
		if (FString Tested; FParse::Value(FCommandLine::Get(), TEXT("-Play="), Tested)) Add(TEXT("Wild battle"), DO_FIGHT); // for tests; players meet them in the grass
		Add(TEXT("Debug"), DO_DEBUG);
	}
	Add(bTitle ? Named(TEXT("{btn:A} confirms, {btn:B} runs")) : FString(TEXT("Options")), DO_BUTTONS); Add(TEXT("Quit to desktop"), DO_QUIT); return R;
}

void ARemasterGame::Pick(int What)
{
	if (What == DO_BUTTONS && bTitle) return SwapButtons();
	if (What == DO_NEW) { Turning = 2; return; }
	if (What == DO_RESUME && bTitle) { Turning = 3; return; }
	if (What == DO_QUIT && bTitle) return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	bMenu = false; MenuAt = Row;
	if (What == DO_FIGHT) Seek();
	else if (What == DO_PARTY) { Cursor = 0; Turn(EScreen::Party); }
	else if (What == DO_BAG) Turn(EScreen::Bag);
	else if (What == DO_BUTTONS) { Cursor = 0; Turn(EScreen::Options); }
	else if (What == DO_DEBUG) { Cursor = 0; Turn(EScreen::Debug); }
	else if (What == DO_DEX) OpenDex();
	else if (What == DO_CARD) OpenCard();
	else if (What == NAV_ITEM) OpenNav();
	else if (What == MEDAL_ITEM) OpenMedals();
	else if (What == DO_SAVE) { Turn(EScreen::Save); Question(EAsk::Save, TEXT("Would you like to save the game?"), { TEXT("Yes"), TEXT("No") }, 1); }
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

void ARemasterGame::StoreSave(bool bOver)
{
	Count(1); const ESaveResult Result = WriteSave(bOver); if (Result != ESaveResult::Written) Count(1, -1); // it counts itself
	if (Result == ESaveResult::Other || Result == ESaveResult::Unreadable)
		return Question(EAsk::Over, Result == ESaveResult::Unreadable ? TEXT("This slot contains a save the game cannot read.\nReplace it with this one?") : TEXT("There is a save from another journey.\nReplace it with this one?"), { TEXT("Yes"), TEXT("No") }, 1, 1);
	if (Result == ESaveResult::Newer) return Say({ TEXT("This save needs a newer version.") });
	if (Result == ESaveResult::Written) Speaker->Play(SE_SAVE);
	Say({ Result == ESaveResult::Written ? *(Story.Name + TEXT(" saved the game.")) : TEXT("The game could not be saved.\nPlease try again.") });
}

void ARemasterGame::QuickSave() // at once and without leaving the menu; only if something is in the way, by the usual page
{
	Count(1); if (WriteSave(false) == ESaveResult::Written) { Speaker->Play(SE_SAVE); SavedFor = 2; return; }
	Count(1, -1); bMenu = false; MenuAt = Row; Turn(EScreen::Save); StoreSave(false);
}

void ARemasterGame::Answered()
{
	const EAsk Was = Asked; Asked = EAsk::No;
	if (Was == EAsk::Own) return AnswerOwn();
	if (Was == EAsk::Version) { if (Chosen == 0) SwapVersion(); return; }
	if (Was == EAsk::Ship) return AnswerShip();
	if (Was == EAsk::Box) return AnswerBoxes();
	if (Was == EAsk::KeyItem) return AnswerKeyItem();
	if (Was == EAsk::FieldMove) return AnswerFieldMove();
	if (Was == EAsk::Shop || Was == EAsk::Trade) return AnswerShop(Was);
	if (Was == EAsk::Quit) { if (Chosen == 0) UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); else { bMenu = true; Row = MenuAt; } }
	else if (Was == EAsk::Save || Was == EAsk::Over)
	{
		if (Chosen) return Turn(EScreen::None);
		StoreSave(Was == EAsk::Over);
	}
	else if (Was == EAsk::Mon)
	{
		FMon& M = Story.Party[Cursor];
		if (Chosen == 0) Turn(EScreen::Summary);
		else if (Chosen == 1) Lifted = Cursor;
		else if (Chosen == 2 && !M.IsEgg()) AskOwn(true);
		else if (Chosen == 3 && M.Item) { Say({ TEXT("Took the ") + Dex.Items[M.Item] + TEXT("\nfrom ") + Dex.Name(M) + TEXT(".") }); Story.Bag.FindOrAdd(M.Item)++; M.Item = 0; }
	}
	else if (const TArray<int> L = Goods(); Chosen < 2 && L.IsValidIndex(InList))
	{
		if (Chosen == 0 && IsFieldItem(L[InList])) return UseFieldItem(L[InList]);
		if (!Story.Party.Num()) return Say({ TEXT("You have no Pokémon yet.") });
		Using = L[InList]; bGive = Chosen == 1; Cursor = 0; Turn(EScreen::Party);
	}
}

// ---- the screens ----

const TMap<int, int>& ARemasterGame::Bag() const { return Lent.Num() ? LentBag : Story.Bag; }

TArray<int> ARemasterGame::Goods(int FromPocket) const
{
	TArray<int> R; for (const auto& I : Bag()) if (I.Value > 0 && Dex.Goods.IsValidIndex(I.Key) && (Dex.MegaStones.Contains(I.Key) ? MEGA_POCKET : Dex.Goods[I.Key].Pocket) == (FromPocket == INDEX_NONE ? Pocket : FromPocket)) R.Add(I.Key);
	if (Fight) R.Sort();
	return R;
}

TArray<FCell> ARemasterGame::LessonCells() const
{
	TArray<FCell> R; const auto Add = [&](int Move, int PP, const FString& Note, bool bLocked)
	{
		const FMove& V = Dex.Moves[Move]; R.Add({ V.Name, Note.IsEmpty() ? FString::Printf(TEXT("PP %d/%d"), PP, V.PP) : Note, V.Type, {}, bLocked });
	};
	for (const FSlot& S : Mine()[Student].Moves)
	{
		const bool bLocked = Dex.KeepsMove(S.Move); Add(S.Move, S.PP, bLocked ? TEXT("HM") : TEXT(""), bLocked);
	}
	Add(Lesson, Dex.Moves[Lesson].PP, TEXT("Skip learning"), false); return R;
}

void ARemasterGame::StartLesson(int Member, int Move)
{
	FMon& M = Team()[Member];
	if (Move <= 0 || !Dex.Moves.IsValidIndex(Move) || M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == Move; })) return;
	if (M.Moves.Num() < 4)
	{
		const FSaid Learned = Dex.Learn(M, Move);
		if (Fight) BattleMessage(Learned); else Say(Learned);
		return;
	}
	bLessonAsk = bReplace = false; Student = Member; Lesson = Move; LessonRow = 0;
}

void ARemasterGame::PlayLesson()
{
	FMon& M = Team()[Student]; const int Last = M.Moves.Num();
	if (bLessonAsk)
	{
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up")) ||
			Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) { bReplace = !bReplace; return; }
		if (!Cancel() && !Confirm()) return;
		bLessonAsk = false;
		if (Cancel() || !bReplace) return;
	}
	else
	{
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) LessonRow = (LessonRow + Last) % (Last + 1);
		if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) LessonRow = (LessonRow + 1) % (Last + 1);
		if (Confirm() && !Cancel() && LessonRow < Last && !Dex.KeepsMove(M.Moves[LessonRow].Move))
		{
			bLessonAsk = true; bReplace = false; return;
		}
	}
	const bool bSkip = Cancel() || (Confirm() && LessonRow == Last);
	if (!Confirm() && !bSkip) return;
	const bool bLocked = !bSkip && Dex.KeepsMove(M.Moves[LessonRow].Move);
	FSaid Did;
	if (bSkip) Did = { Dex.Name(M) + TEXT(" kept its current moves.") };
	else if (bLocked) Did = { TEXT("HM moves cannot be replaced.") };
	else Did = Dex.Learn(M, Lesson, LessonRow);
	if (!bLocked) Lesson = 0;
	if (Fight) BattleMessage(Did); else Say(Did);
}

void ARemasterGame::PlayScreen()
{
	if (Lesson) return PlayLesson();
	if (CandyLessons.Num())
	{
		const int Move = CandyLessons[0]; CandyLessons.RemoveAt(0); return StartLesson(Cursor, Move);
	}
	const auto Way = [&](const TCHAR* Name) { return Pressed(FName(FString(TEXT("Gamepad_DPad_")) + Name), Name, FName(FString(TEXT("Gamepad_LeftStick_")) + Name)) ? 1 : 0; };
	const int Across = Way(TEXT("Right")) - Way(TEXT("Left")), Along = Way(TEXT("Down")) - Way(TEXT("Up")), Side = (Pressed(TEXT("Gamepad_RightShoulder"), TEXT("PageDown")) ? 1 : 0) - (Pressed(TEXT("Gamepad_LeftShoulder"), TEXT("PageUp")) ? 1 : 0), Num = Team().Num();
	// a direction that is held goes on by itself; the Pokedex, the maps and the options have their own way or need none
	const auto Holds = [&](const TCHAR* Name) { return Down(FName(FString(TEXT("Gamepad_DPad_")) + Name), Name, FName(FString(TEXT("Gamepad_LeftStick_")) + Name)) ? 1 : 0; };
	const int HeldAlong = Holds(TEXT("Down")) - Holds(TEXT("Up")), HeldAcross = Holds(TEXT("Right")) - Holds(TEXT("Left")); const float Before = ListHeld;
	if (Along || Across || Side || !(HeldAlong || HeldAcross)) ListHeld = 0; else ListHeld += FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f);
	const bool bAgain = ListHeld > 0.35f && FMath::FloorToInt((ListHeld - 0.35f) * 14) != FMath::FloorToInt((Before - 0.35f) * 14);
	const int Down1 = Along ? Along : bAgain ? HeldAlong : 0, Right1 = Across ? Across : bAgain ? HeldAcross : 0;
	if (OnShow == EScreen::Shop) return PlayShop(Down1, ShopCount ? Right1 : Across);
	if (OnShow == EScreen::Boxes) return PlayBoxes(Down1, Right1, Side);
	if (OnShow == EScreen::Options) return PlayOptions(Along, Across);
	if (OnShow == EScreen::Debug) return PlayDebug(Along, Across);
	if (OnShow == EScreen::Map) return PlayMap();
	if (OnShow == EScreen::NewEntry) return; // Registering
	if (OnShow == EScreen::Name) return PlayNaming();
	if (OnShow == EScreen::Dex || OnShow == EScreen::DexPage) return PlayDex(Along, Across, Side);
	if (OnShow == EScreen::Habitat) return PlayHabitats(Along, Across, Side);
	if (OnShow == EScreen::Card) return PlayCard(Across);
	if (OnShow == EScreen::Nav) return PlayNav(Down1, Right1, Side);
	if (OnShow == EScreen::Medals) return PlayMedals(Along, Across, Side);
	if (OnShow == EScreen::Save) return Turn(EScreen::None); // its question is answered and its message read
	if (OnShow == EScreen::Party)
	{
		if (bDone) { bDone = false; if (Using == 50 || Using == 887) Evolve(Cursor); Using = 0; return Turn(EScreen::Bag); }
		const int Vertical = Along + (Pressed(TEXT("S"), NAME_None) ? 1 : 0) - (Pressed(TEXT("W"), NAME_None) ? 1 : 0);
		if (Num) Cursor = Vertical ? (Cursor + FMath::Sign(Vertical) + Num) % Num : FMath::Clamp(Cursor + (bAgain ? HeldAlong : 0), 0, Num - 1); // a press at the end goes round
		if (CanLift() && Pressed(TEXT("Gamepad_FaceButton_Left"), TEXT("C"))) // the quick way to another order: lift, move, put down
		{
			if (Lifted >= 0 && Lifted != Cursor) Story.Party.Swap(Lifted, Cursor);
			Lifted = Lifted >= 0 ? -1 : Cursor; Speaker->Play(SE_YES); return;
		}
		if (Cancel()) { if (Picking > 0) { Picking = -0xFF; OnShow = EScreen::None; return; } if (Lifted >= 0) Lifted = -1; else if (Using) { Using = 0; Turn(EScreen::Bag); } else Turn(EScreen::None); return; }
		if (!Confirm() || !Team().IsValidIndex(Cursor)) return;
		if (Picking > 0) { Picking = -Cursor; OnShow = EScreen::None; return; }
		if (Fight)
		{
			int& Left = (Lent.Num() ? LentBag : Story.Bag).FindChecked(Using);
			if (Fight->bDouble) return GiveItem(Using, Cursor);
			if (!Fight->UseItem(Using, Cursor, Left)) return BattleMessage({ TEXT("It won't have any effect.") });
			LastItem = Using; LastFor = Cursor; return FinishChoice();
		}
		FMon& M = Story.Party[Cursor];
		if (Lifted >= 0) { if (Lifted != Cursor) Story.Party.Swap(Lifted, Cursor); Lifted = -1; return; }
		if (M.IsEgg() && Using) return Say({ Breeding().Word(bGive ? TEXT("hold") : TEXT("useless")) });
		if (!Using)
		{
			TArray<FString> What = { TEXT("Summary"), TEXT("Switch"), TEXT("Move relearner"), TEXT("Cancel") }; if (M.IsEgg()) What.RemoveAt(2); if (M.Item) What.Insert(TEXT("Take item"), 3);
			return Question(EAsk::Mon, FString(), What, 4);
		}
		if (Pocket == 2) return TeachMachine();
		int& Left = Story.Bag.FindOrAdd(Using);
		if (bGive)
		{
			const int Old = M.Item; M.Item = Using; Left--; Say({ Dex.Name(M) + TEXT(" was given\nthe ") + Dex.Items[Using] + TEXT(" to hold.") });
			if (Old) { Story.Bag.FindOrAdd(Old)++; Pages.Add(TEXT("The ") + Dex.Items[Old] + TEXT(" went back\ninto the Bag.")); }
		}
		else if (Dex.Ripe(M, Story.Party, false, Using)) { Left--; bDone = true; return Evolve(Cursor, Using); }
		else
		{
			if (Using == 811) return AskOwn(false);
			OwnRules(); const FSaid Did = Dex.Use(Using, M, &CandyLessons); if (Did.IsEmpty()) return Say({ TEXT("It won't have any effect.") });
			if (Using != 887) Left--; Say(Did); // that one never runs out
		}
		UE_LOG(LogRemasterMenu, Display, TEXT("%s: %s"), *Dex.Items[Using], *Pages[0].Replace(TEXT("\n"), TEXT(" "))); bDone = true;
	}
	else if (OnShow == EScreen::Summary)
	{
		if (Across) { Leaf = FMath::Clamp(Leaf + Across, 0, 2); Reading = 0; }
		if (Side || (Along && Leaf < 2)) { Cursor = (Cursor + (Side ? Side : Along) + Num) % Num; Reading = 0; }
		else if (Along) Reading = FMath::Clamp(Reading + Along, 0, FMath::Max(0, Team()[Cursor].Moves.Num() - 1));
		if (Cancel()) { if (BoxMode >= 0) LookedAt(); else Turn(EScreen::Party); }
	}
	else
	{
		if (Across || Side) // each pocket keeps its place
		{
			PocketAt[Pocket] = FIntPoint(InList, Top); Pocket = (Pocket + (Across ? Across : Side) + 6) % 6; InList = PocketAt[Pocket].X; Top = PocketAt[Pocket].Y; Wipe = 0.6f;
		}
		if (!Fight && !Lent.Num() && Pressed(TEXT("Gamepad_FaceButton_Left"), TEXT("C"))) // by kind, then by name
		{
			if (bByName) Story.Bag.KeySort([&](int A, int B) { return Dex.Items[A] < Dex.Items[B]; }); else Story.Bag.KeySort(TLess<int>());
			bByName = !bByName; InList = Top = 0; Wipe = 0.6f; Speaker->Play(SE_YES);
		}
		const TArray<int> L = Goods(); if (Along && !L.IsValidIndex(InList + Along)) InList = Along > 0 ? 0 : L.Num() - 1; else InList += Down1;
		InList = FMath::Clamp(InList, 0, FMath::Max(0, L.Num() - 1)); Top = FMath::Clamp(Top, FMath::Max(0, InList - 7), InList);
		if (Cancel()) { if (Fight) OnShow = EScreen::None; else Turn(EScreen::None); return; }
		if (!Confirm() || !L.IsValidIndex(InList)) return;
		if (Fight)
		{
			return UseInBattle(L[InList]);
		}
		if (Pocket == 2) return StartMachine(L[InList]);
		if (Pocket == 4) return AskKeyItem();
		if (!Num && !IsFieldItem(L[InList])) return Say({ TEXT("You have no Pokémon yet.") });
		Question(EAsk::Item, FString(), { TEXT("Use"), TEXT("Give"), TEXT("Cancel") }, 2);
	}
}

// ---- drawing: a middle of 480 by 270 pixels on every screen, the colours go on to its edges ----

static FLinearColor Hex(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }

FString ARemasterHUD::Fit(const FString& Text, int Width) const
{
	if (Wide(Text) <= Width) return Text;
	FString Short = Text;
	while (Short.Len() && Wide(Short) + Wide(TEXT("...")) > Width) Short.LeftChopInline(1);
	return Short + TEXT("...");
}

void ARemasterHUD::Slant(float X, float Y, float W, int H, int S, int Lean, FLinearColor Ink)
{
	for (int i = 0; i < H; i++)
		DrawRect(Ink, X + (H - 1 - i) * Lean / (H - 1) * S, Y + i * S, W, S);
}

void ARemasterHUD::Disc(float X, float Y, int R, int S, FLinearColor Ink)
{
	for (int i = -R; i <= R; i++)
	{
		const int Half = FMath::FloorToInt(FMath::Sqrt(float(R * R - i * i)));
		DrawRect(Ink, X - Half * S, Y + i * S, (2 * Half + 1) * S, S);
	}
}

void ARemasterHUD::DrawChoices(const ARemasterGame& G, const TArray<FString>& Choices, int Selected, int S, float Top, float Bottom, FLinearColor Accent)
{
	const float Right = Canvas->SizeX; if (G.OnShow == EScreen::Bag || G.OnShow == EScreen::Save) Accent = Hex(TEXT("9DDACD"));
	const int Room = FMath::Max(1, FMath::FloorToInt((Bottom - Top) / S) / 20), Most = FMath::Min(Room, Choices.Num()), First = FMath::Clamp(Selected - Most / 2, 0, Choices.Num() - Most); // a longer list goes along with the cursor
	const int Step = FMath::Clamp(FMath::FloorToInt((Bottom - Top) / S) / FMath::Max(1, Most), 20, 23);
	const int Tall = Step - 3, Lean = 11;
	const float Y = Bottom - (First + Most) * Step * S;
	int Width = 94;
	for (const FString& Choice : Choices) Width = FMath::Max(Width, Wide(G.Named(Choice)) + 43);
	Width = FMath::Min(Width, 172);
	for (int i = First; i < First + Most; i++)
	{
		const bool bOn = i == Selected;
		const int Reach = Width + (bOn ? 9 : 0);
		const float X = Right - Reach * S, At = Y + i * Step * S;
		Slant(X, At + S, Reach * S, Tall, S, Lean, Hex(TEXT("080809"), 0.8f));
		Slant(X, At, Reach * S, Tall, S, Lean, bOn ? Accent : Hex(TEXT("29292D")));
		DrawRect(bOn ? Hex(TEXT("242429")) : Accent, X + (Lean + 5) * S, At + (Tall / 2 - 2) * S, 3 * S, 5 * S);
		Write(Fit(G.Named(Choices[i]), Width - 42), X + (Lean + 14) * S, At + S, S, 999, 1, !bOn || G.OnShow == EScreen::Shop); // white on the shop's aqua: the dark letters turn brown on it
	}
}

void ARemasterHUD::Front(const FDex& Dex, const FMon& M, float X, float FeetY, int S, int MaxW, int MaxH, float Time)
{
	if (M.IsEgg()) return Front(TEXT("egg"), TEXT("ui"), FIntRect(0, 0, 28, 30), FIntRect(0, 0, 28, 30), X, FeetY, S * 5 / 2, S, MaxW, MaxH);
	const auto* Both = Dex.Pictures.Find(M.Index);
	if (!Both || !Both->Num()) return;
	const FDex::FPicture& Q = (*Both)[0];
	const int F = Q.At(Time * 60);
	Front(FString::Printf(TEXT("%df"), M.Index), M.bShiny ? TEXT("shiny") : TEXT("mons"), FIntRect(F * Q.Size.X, 0, (F + 1) * Q.Size.X, Q.Size.Y),
		Q.Box, X, FeetY, S * 5 / 2, S, MaxW, MaxH);
}

void ARemasterHUD::Front(const FString& Name, const TCHAR* Folder, FIntRect Frame, FIntRect Box, float X, float FeetY, int Big, int S, int MaxW, int MaxH)
{
	while (Big > 1 && (Box.Height() * Big > MaxH * S || Box.Width() * Big > MaxW * S)) Big--;
	Picture(Name, Folder, Frame, FMath::RoundToFloat(X - (Box.Min.X + Box.Max.X) / 2.f * Big), FeetY - Box.Max.Y * Big, Big);
}

void ARemasterHUD::DrawParty(const ARemasterGame& G, int S, float X0, float Y0, int Selected, const FString& Prompt, bool bCanBack)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds();
	const auto X = [&](int V) { return X0 + V * S; }; const auto Y = [&](int V) { return Y0 + V * S; };
	const FDex& Dex = G.Dex;
	const TArray<FMon>& Party = G.Mine();
	const FLinearColor Dark = Hex(TEXT("19191D")), Rim = Hex(TEXT("45454B")), Accent = Hex(TEXT("9DDACD"));
	DrawRect(Dark, 0, 0, W, Y(35));
	DrawRect(Dark, 0, Y(235), W, H - Y(235));
	for (int i = 0; i < 200; i++)
	{
		const int Left = 259 + (199 - i) / 5, Right = Left + 174;
		DrawRect(Dark, 0, Y(35 + i), X(Left), S);
		DrawRect(Dark, X(Right), Y(35 + i), W - X(Right), S);
		DrawRect(Hex(TEXT("141416"), 0.38f), X(Left), Y(35 + i), (Right - Left) * S, S);
		DrawRect(Rim, X(Left), Y(35 + i), 2 * S, S);
		DrawRect(Rim, X(Right - 2), Y(35 + i), 2 * S, S);
	}
	DrawRect(Rim, 0, Y(34), W, S);
	DrawRect(Rim, 0, Y(235), W, S);
	Icon(DO_PARTY, X(17), Y(10), S);
	Write(TEXT("POK\u00C9MON"), X(38), Y(10), S, 99, 1, true);
	const bool bSwitch = G.Fight && G.OnShow == EScreen::None;
	for (int i = 0; i < Party.Num() && i < 6; i++)
	{
		const FMon& M = Party[i];
		const bool bOn = i == Selected, bOut = M.Now <= 0, bOff = bOut || (bSwitch && G.Out(i));
		const int Px = bOn ? 30 : 18, Py = 41 + 32 * i;
		const float Alpha = bOff ? 0.63f : 1;
		Slant(X(Px), Y(Py + 2), 217 * S, 29, S, 10, Hex(TEXT("0D0D0F")));
		Slant(X(Px), Y(Py), 217 * S, 29, S, 10, bOn || i == G.Lifted ? Accent : Rim);
		Slant(X(Px + 2), Y(Py + 1), 213 * S, 27, S, 10, Hex(bOn ? TEXT("36383B") : TEXT("28282D")));
		if (i == G.Lifted) DrawRect(Accent, X(Px + 10), Y(Py + 21), 24 * S, 2 * S);
		const int Frame = (!bOut || M.IsEgg()) && FMath::Frac(T * (bOn ? 3.f : 1.3f)) >= 0.5f ? 32 : 0;
		Picture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui"), FIntRect(0, Frame, 32, Frame + 32), X(Px + 9), Y(Py - 2), S, M.IsEgg() ? 1 : Alpha);
		if (M.IsEgg()) { Write(Breeding().Word(TEXT("name")), X(Px + 43), Y(Py + 7), S, 99, 1, true); continue; }
		const FString Level = FString::Printf(TEXT("Lv.%d"), M.Level), Hp = FString::Printf(TEXT("%d/%d"), M.Now, Dex.Most(M));
		const int LevelX = 212 - Wide(Level);
		const FString Name = Fit(Dex.Name(M), LevelX - (M.Gender < 2 ? 69 : 50));
		Write(Name, X(Px + 43), Y(Py), S, 99, Alpha, true);
		if (M.Gender < 2) Icon(33 + M.Gender, X(Px + 46 + Wide(Name)), Y(Py), S, Alpha);
		Write(Level, X(Px + LevelX), Y(Py), S, 99, Alpha, true);
		if (const TCHAR* Hint = G.MachineHint(M))
		{
			Write(Hint, X(Px + 43), Y(Py + 14), S, 99, 1, true);
			continue;
		}
		const int HpX = 212 - Wide(Hp), Ill = bOut ? 6 : int(M.Status) - 1;
		const int BarEnd = HpX - (Ill >= 0 ? 34 : 6);
		Bar(X(Px + 43), Y(Py + 20), (BarEnd - 43) * S, 5 * S, S, float(M.Now) / Dex.Most(M), bWhite ? Hex(TEXT("2FB05A")) : Accent); // White 2's accent is red, which here would say nearly out
		if (Ill >= 0) Picture(TEXT("status"), TEXT("ui"), FIntRect(0, Ill * 12, 28, Ill * 12 + 12), X(Px + BarEnd + 2), Y(Py + 15), S);
		Write(Hp, X(Px + HpX), Y(Py + 14), S, 99, Alpha, true);
	}
	if (Party.IsValidIndex(Selected))
	{
		const FMon& M = Party[Selected];
		const bool bActions = G.Rows.Num() > 0;
		Front(Dex, M, X(363), Y(bActions ? 132 : 198), S, 128, bActions ? 90 : 139, T);
		if (M.Item && !bActions)
		{
			const FString Item = Fit(Dex.Items[M.Item], 151);
			const int Half = (Wide(Item) + 1) / 2;
			Slant(X(354 - Half - 6), Y(209), (2 * Half + 12) * S, 18, S, 6, Dark);
			Write(Item, X(358 - Half), Y(210), S, 99, 1, true);
		}
	}
	if (!G.Pages.Num())
	{
		const FString Help = G.Named(FString(TEXT("{btn:A} Choose")) + (G.OnShow == EScreen::Party && G.CanLift() ? G.Lifted >= 0 ? TEXT("   {btn:Y} Put here") : TEXT("   {btn:Y} Move") : TEXT("")) + (bCanBack ? TEXT("   {btn:B} Back") : TEXT("")));
		Write(Fit(Prompt, 429 - Wide(Help)), X(17), Y(245), S, 99, 1, true);
		Write(Help, X(462 - Wide(Help)), Y(245), S, 99, 1, true);
	}
}

TArray<FString> ARemasterHUD::Fold(const FString& Text, int Most) const
{
	TArray<FString> Words, R = { FString() }; Text.ParseIntoArrayWS(Words);
	for (const FString& W : Words) { const FString Longer = R.Last().IsEmpty() ? W : R.Last() + TEXT(" ") + W; if (Wide(Longer) > Most && !R.Last().IsEmpty()) R.Add(W); else R.Last() = Longer; }
	return R;
}

void ARemasterHUD::Picture(const FString& Name, const TCHAR* Folder, FIntRect Part, float X, float Y, int S, float Light)
{
	if (UTexture2D* T = Art(*Name, Folder)) { const FVector2D Size(T->GetSurfaceWidth(), T->GetSurfaceHeight()); DrawTexture(T, X, Y, Part.Width() * S, Part.Height() * S, Part.Min.X / Size.X, Part.Min.Y / Size.Y, Part.Width() / Size.X, Part.Height() / Size.Y, FLinearColor(Light, Light, Light)); }
}

static const TCHAR* const Tints[] = { TEXT("A8A77A"), TEXT("C22E28"), TEXT("A98FF3"), TEXT("A33EA1"), TEXT("E2BF65"), TEXT("B6A136"), TEXT("A6B91A"), TEXT("735797"), TEXT("B7B7CE"),
	TEXT("EE8130"), TEXT("6390F0"), TEXT("7AC74C"), TEXT("F7D02C"), TEXT("F95587"), TEXT("96D9D6"), TEXT("6F35FC"), TEXT("705746"), TEXT("D685AD") };

void ARemasterHUD::MoveCard(const ARemasterGame& G, int Id, const FString& Before, float X, float Y, int S)
{
	const TGuardValue<bool> AsIs(bPlain,true); const FMove& V=G.Dex.Moves[Id]; const FLinearColor Hue=Hex(Tints[V.Type]);
	const auto TextAt=[&](const FString& Words,int U,int Down){ Write(Words,X+U*S,Y+Down*S,S,999,1,true); };
	Panel(X,Y,264,108,S,FIntVector4(3,8,3,8),Hex(TEXT("1F2938")),Hue);
	Panel(X,Y,264,22,S,FIntVector4(3,8,3,8),FMath::Lerp(Hex(TEXT("101722")),Hue,.49f),Hue);
	TextAt(Before+V.Name,8,3);
	TextAt(FString::Printf(TEXT("PP %d"),V.PP),207,3);
	const TCHAR* Sorts[]={TEXT("Status"),TEXT("Physical"),TEXT("Special")};
	TextAt(Sorts[V.Category],8,24);
	TextAt(TEXT("Power ")+(V.Power>1?FString::FromInt(V.Power):FString(V.Power?TEXT("Var"):TEXT("--"))),80,24);
	TextAt(TEXT("Acc ")+(V.Accuracy>0&&V.Accuracy<=100?FString::FromInt(V.Accuracy)+TEXT("%"):FString(TEXT("--"))),178,24);
	const auto Lines=Fold(G.Dex.MoveSaid[Id],246);
	for(int k=0;k<Lines.Num()&&k<4;++k) TextAt(Lines[k],8,42+k*15);
}

void ARemasterHUD::DrawLesson(const ARemasterGame& G, int S)
{
	S=FMath::Max(1,FMath::Min(Canvas->SizeX/466,Canvas->SizeY/256));
	const TArray<FCell> Cells = G.LessonCells(); const int W = 316;
	if (G.bLessonAsk)
	{
		const FString Ask = FString::Printf(TEXT("Replace %s with %s?"), *Cells[G.LessonRow].Text, *Cells.Last().Text);
		const TArray<FCell> Choices = { { TEXT("Go back") }, { TEXT("Replace move") } };
		List((Canvas->SizeX - W * S) / 2, (Canvas->SizeY - 98 * S) / 2, W, S, Ask, Choices, G.bReplace ? 1 : 0, 1, false);
		return;
	}
	const FString Prompt = FString::Printf(TEXT("Which move should %s forget?"), *G.Dex.Name(G.Mine()[G.Student]));
	const float L=(Canvas->SizeX-466*S)/2, Top=(Canvas->SizeY-256*S)/2;
	const auto TextAt=[&](FString Words,int U,int V){ Write(Words,L+U*S,Top+V*S,S,999,1,true); };
	const auto BoxAt=[&](int U,int V,int Width,int Height,FLinearColor Fill,FLinearColor Edge){
		Panel(L+U*S,Top+V*S,Width,Height,S,FIntVector4(3,8,3,8),Fill,Edge);
	};
	const FLinearColor Aqua=Hex(TEXT("50EADA")), Ink=Hex(TEXT("101722"));
	BoxAt(0,0,466,256,Ink,Aqua); TextAt(Prompt,12,6);
	const FMon& StudentMon=G.Mine()[G.Student];
	for(int i=0;i<5;++i)
	{
		const int Id=i==4 ? G.Lesson : StudentMon.Moves[i].Move;
		const FMove& V=G.Dex.Moves[Id];
		const FLinearColor Hue=Hex(Tints[V.Type]);
		const bool On=i==G.LessonRow;
		const int R=28+44*i;
		BoxAt(On?12:6,R,178,40,FMath::Lerp(Ink,Hue,On?.57f:.27f),On?FLinearColor::White:Hue);
		Icon(V.Type,L+19*S,Top+(R+4)*S,S);
		TextAt(i==4?FString(TEXT("Keep current moves")):V.Name,40,R+3);
		TextAt(G.Dex.Types[V.Type],20,R+20);
		TextAt(i==4?FString(TEXT("Skip")):Cells[i].Note,104,R+20);
		if(i!=4 && !On) continue;
		const int Y=i==4?140:28;
		MoveCard(G,Id,i==4?TEXT("New   "):TEXT("Known   "),L+196*S,Top+Y*S,S);
	}
	if(G.LessonRow==4) TextAt(TEXT("No move will be replaced."),207,74);
}


void ARemasterHUD::DrawScreen(const ARemasterGame& G)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds(); const int S = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
	const float X0 = FMath::FloorToFloat((W - 480 * S) / 2), Y0 = FMath::FloorToFloat((H - 270 * S) / 2 - (G.OnShow == EScreen::Save ? 26 * S * FMath::Square(1 - FMath::Min(1.f, G.Wipe)) : 0)); /* the save panel glides down into its place */ const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const TArray<FMon>& Party = G.Mine(); const FDex& Dex = G.Dex; const FLinearColor Aqua = Hex(TEXT("5CCFC9")), Teal = Hex(TEXT("1D6264")), Lit = Hex(TEXT("2A918F")), Night = Hex(TEXT("101317")), Sheet = Hex(TEXT("171B20")); const float In = 1 - FMath::Square(1 - FMath::Min(1.f, G.Wipe)); // In: how far the screen has come
	const auto Put = [&](const FString& Text, float Px, float Py, bool bLight = true, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, bLight); };
	const auto Ends = [&](const FString& Text, float Px, float Py, float A = 1) { Put(Text, Px - Wide(Text), Py, true, A); };
	const auto Mid = [&](const FString& Text, float Px, float Py, bool bLight = true, float A = 1) { Put(Text, FMath::FloorToFloat(Px - Wide(Text) / 2.f), Py, bLight, A); };
	const auto Life = [&](const FMon& M) { const float P = float(M.Now) / Dex.Most(M); return Hex(P > 0.5f ? TEXT("2FC24A") : P > 0.2f ? TEXT("F0B81E") : TEXT("E0402E")); };
	const auto Mini = [&](const FMon& M, float Px, float Py) { Picture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui"), FIntRect(0, 0, 32, 32), X(Px), Y(Py), S); };

	if (G.Lesson) return DrawLesson(G, S);
	if (G.OnShow == EScreen::Shop) return DrawShop(G, S, X0, Y0);
	if (G.OnShow == EScreen::Boxes) return DrawBoxes(G, S, X0, Y0);
	if (G.OnShow == EScreen::Options || G.OnShow == EScreen::Debug) return DrawOptions(G, S, X0, Y0);
	if (G.OnShow == EScreen::Map) return DrawMap(G, S, X0, Y0);
	if (G.OnShow == EScreen::NewEntry) return DrawRegister(G, S, X0, Y0);
	if (G.OnShow == EScreen::Name) return DrawNaming(G, S, X0, Y0);
	if (G.OnShow == EScreen::Dex || G.OnShow == EScreen::DexPage) return DrawDex(G, S, X0, Y0);
	if (G.OnShow == EScreen::Habitat) return DrawHabitats(G, S, X0, Y0);
	if (G.OnShow == EScreen::Card) return DrawCard(G, S, X0, Y0);
	if (G.OnShow == EScreen::Nav) return DrawNav(G, S, X0, Y0);
	if (G.OnShow == EScreen::Medals) return DrawMedals(G, S, X0, Y0);
	if (G.OnShow == EScreen::Save)
	{
		DrawRect(FLinearColor(0, 0, 0, 0.45f), 0, 0, W, H); Panel(X(120), Y(22), 240, 158, S, FIntVector4(3, 14, 3, 14), Night, Aqua); Slant(X(130), Y(29), 84 * S, 20, S, 8, Lit); Mid(TEXT("SAVE"), 172, 31);
		DrawRect(Aqua, X(130), Y(54), 220 * S, S); Put(G.Story.Name, 134, 59); Ends(Dex.Places.FindRef(G.Zone), 346, 59);
		const TPair<FString, FString> Lines[] = { { TEXT("Badges"), FString::FromInt(G.Story.Badges.Num()) }, { TEXT("Money"), FString::Printf(TEXT("$%d"), G.Story.Money) }, { TEXT("Play time"), Hours(G.Played) } };
		for (int i = 0; i < 3; i++) { Shape(X(130), Y(78 + i * 20), 220, 18, S, FIntVector4(2, 2, 2, 2), Sheet); Put(Lines[i].Key, 137, 79 + i * 20); Ends(Lines[i].Value, 343, 79 + i * 20); }
		for (int i = 0; i < Party.Num(); i++) Mini(Party[i], 135 + i * 35, 142);
	}
	else if (G.OnShow == EScreen::Party)
	{
		const FString Target = G.Rows.Num() && G.Hints.IsValidIndex(G.Row) ? G.Hints[G.Row] : G.Lifted >= 0 ? FString(TEXT("Move it where?")) : G.Using ? (G.bGive ? TEXT("Give the ") : TEXT("Use the ")) + Dex.Items[G.Using] + (G.bGive ? TEXT(" to which?") : TEXT(" on which?")) : FString(TEXT("Choose a Pok\u00E9mon."));
		const int Move = G.Fight ? 0 : G.MachineMove(G.Using);
		DrawParty(G, S, X0, Y0, G.Cursor, Move ? TEXT("Teach ") + Dex.Moves[Move].Name + TEXT(" to whom?") : Target);
	}
	else if (G.OnShow == EScreen::Bag)
	{
		const TCHAR* Pockets[] = { TEXT("Items"), TEXT("Medicine"), TEXT("TMs"), TEXT("Berries"), TEXT("Key Items"), TEXT("Mega Stones") }; int Spare = 464 - 5 - 6 * 22; for (const TCHAR* Name : Pockets) Spare -= Wide(Name);
		DrawTech(S, X0, Y0, DO_BAG, TEXT("BAG"), G.Pages.Num() ? FString() : G.Named(FString(TEXT("{btn:A} Choose   ")) + (G.Fight ? TEXT("") : TEXT("{btn:Y} Sort   ")) + TEXT("{btn:L}{btn:R} Pocket   {btn:B} Back")));
		Ends(FString::Printf(TEXT("$%d"), G.Story.Money), 468, 6);
		for (int i = 0, Px = 8; i < 6; i++) // as wide as their names
		{
			const bool bOn = i == G.Pocket; const int Wd = Wide(Pockets[i]) + 22 + Spare / 6, Left = Px + Spare / 12; Slant(X(Px), Y(33), Wd * S, 19, S, 8, bOn ? Lit : Sheet); DrawRect(bOn ? Aqua : Teal, X(Px), Y(52), Wd * S, (bOn ? 2 : 1) * S);
			const int Stone = 656; // its picture stands for them all
			if (i == G.MEGA_POCKET) Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 24, 24) + FIntPoint(Stone % 32 * 32, Stone / 32 * 32), X(Left - 2), Y(30), S, bOn ? 1 : 0.5f); else Picture(TEXT("pockets"), TEXT("ui"), FIntRect(i * 24, 0, i * 24 + 24, 24), X(Left - 2), Y(30), S, bOn ? 1 : 0.5f);
			Put(Pockets[i], Left + 22, 34, true, bOn ? 1 : 0.6f); Px += Wd + 1;
		}
		const TArray<int> L = G.Goods();
		for (int i = 0; i < 8 && L.IsValidIndex(G.Top + i); i++)
		{
			const int I = L[G.Top + i]; const bool bOn = G.Top + i == G.InList; const float Px = (bOn ? 14 : 8) - FMath::RoundToFloat((1 - In) * (16 + i * 5)), Py = 58 + i * 23; const int Wd = 264;
			Slant(X(Px), Y(Py), Wd * S, 19, S, 7, bOn ? Hex(TEXT("1B4A4D")) : Sheet); DrawRect(bOn ? Aqua : Teal, X(Px), Y(Py + 19), Wd * S, (bOn ? 2 : 1) * S); if (bOn) Slant(X(Px), Y(Py), 6 * S, 19, S, 7, Aqua);
			const FString Many = G.Pocket != 4 ? FString::Printf(TEXT("x%d"), G.Bag().FindRef(I)) : G.Named(I == G.Story.RegisteredItem ? TEXT("{btn:X} Registered") : TEXT("")); const int Taught = G.MachineMove(I);
			Put(Fit(Taught ? Dex.Items[I] + TEXT("  ") + Dex.Moves[Taught].Name : Dex.Items[I], Wd - 34 - Wide(Many)), Px + 16, Py + 2); Ends(Many, Px + Wd - 10, Py + 2);
		}
		if (!L.Num()) Put(TEXT("Nothing in here."), 22, 64, true, 0.6f);
		if (L.Num() > 8) { DrawRect(Sheet, X(282), Y(58), 3 * S, 180 * S); DrawRect(Aqua, X(282), Y(58 + FMath::RoundToFloat(180.f * G.Top / L.Num())), 3 * S, FMath::RoundToFloat(180.f * 8 / L.Num()) * S); }
		Panel(X(290), Y(58), 182, 180, S, FIntVector4(3, 14, 3, 14), Night, Teal);
		if (L.IsValidIndex(G.InList))
		{
			const int I = L[G.InList]; Shape(X(349), Y(64), 64, 60, S, FIntVector4(12, 12, 12, 12), Sheet); Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(I % 32 * 32, I / 32 * 32), X(357), Y(70), S * 2); Mid(Fit(Dex.Items[I], 170), 381, 127); DrawRect(Teal, X(300), Y(145), 162 * S, S);
			const TArray<FString> Lines = Fold(Dex.ItemSaid[I], 164); for (int i = 0; i < Lines.Num() && i < 5; i++) Put(Lines[i], 299, 149 + i * 17);
		}
	}
	else if (Party.IsValidIndex(G.Cursor)) // the summary, after Black 2's own card, in black and aqua
	{
		DrawTech(S, X0, Y0, DO_PARTY, TEXT("POK\u00C9MON INFO"), G.Pages.Num() ? FString() : G.Named(FString(Party[G.Cursor].IsEgg() ? TEXT("") : G.Leaf == 2 ? TEXT("\u2191 \u2193 Move   \u2190 \u2192 Page   ") : TEXT("\u2190 \u2192 Page   ")) + (Party.Num() > 1 ? TEXT("{btn:L}{btn:R} Other Pok\u00E9mon   ") : TEXT("")) + TEXT("{btn:B} Back")));
		const FMon& M = Party[G.Cursor];
		if (M.IsEgg())
		{
			const FBreeding& B = Breeding();
			Shape(X(8), Y(32), 288, 203, S, FIntVector4(0, 0, 0, 16), Night); Shape(X(300), Y(32), 172, 203, S, FIntVector4(0, 0, 0, 40), Night);
			Shape(X(304), Y(36), 164, 36, S, FIntVector4(0, 0, 14, 0), Hex(TEXT("1A2A2E"))); Put(B.Word(TEXT("name")), 312, 46); Shape(X(336), Y(196), 100, 14, S, FIntVector4(6, 6, 6, 6), Hex(TEXT("060809"))); Front(Dex, M, X(386), Y(204), S, 160, 120, T);
			const auto Lines = [&](const FString& Text, float Py) { TArray<FString> L; Text.ParseIntoArrayLines(L); Shape(X(16), Y(Py), 272, 14 + 17 * L.Num(), S, FIntVector4(0, 0, 0, 12), Hex(TEXT("1A2A2E"))); for (int i = 0; i < L.Num(); i++) Put(L[i], 28, Py + 6 + 17 * i); };
			if (M.From) Lines(B.Word(TEXT("memo")).Replace(TEXT("{w8}"), *B.Word(M.From == 1 ? TEXT("couple") : TEXT("hunter"))), 44);
			Lines(B.Word(FBreeding::Watch(M.Incubation)), 132);
			return;
		}
		const FKind& K = Dex.Kinds[M.Index];
		const TCHAR* Leaves[] = { TEXT("INFO"), TEXT("STATS"), TEXT("MOVES") }; for (int i = 0; i < 3; i++) { const bool bOn = i == G.Leaf; Slant(X(262 + i * 70), Y(5), 68 * S, 18, S, 7, bOn ? Lit : Sheet); DrawRect(bOn ? Aqua : Teal, X(262 + i * 70), Y(23), 68 * S, (bOn ? 2 : 1) * S); Mid(Leaves[i], 296 + i * 70, 6, true, bOn ? 1 : 0.6f); }
		const auto Plate = [&](float Px, float Py, int Pw, int Ph, FIntVector4 Cuts) { Shape(X(Px), Y(Py), Pw, Ph, S, Cuts, Hex(TEXT("1A2A2E"))); };
		Shape(X(8), Y(32), 288, 203, S, FIntVector4(0, 0, 0, 16), Night); Shape(X(300), Y(32), 172, 203, S, FIntVector4(0, 0, 0, 40), Night);

		// the Pokemon itself, moving as in battle
		Plate(304, 36, 164, 36, FIntVector4(0, 0, 14, 0)); Put(Dex.Name(M), 312, 38); if (M.Gender < 2) Icon(33 + M.Gender, X(449), Y(37), S); Put(FString::Printf(TEXT("Lv.%d"), M.Level), 312, 55); Shape(X(336), Y(196), 100, 14, S, FIntVector4(6, 6, 6, 6), Hex(TEXT("060809")));
		if (M.bShiny) FBattleFieldFx::StampRomFx(*this, ERomFx::Star, X(441), Y(62), 16 * S, SHINY_INK);
		Front(Dex, M, X(386), Y(204), S, 160, 120, T);
		Mid(M.Item ? Dex.Items[M.Item] : FString(TEXT("No item")), 386, 215);

		if (G.Leaf == 0)
		{
			const TCHAR* Ills[] = { TEXT("Healthy"), TEXT("Paralyzed"), TEXT("Asleep"), TEXT("Frozen"), TEXT("Burned"), TEXT("Poisoned") }; const TArray<int>& Grow = Dex.Growth[K.Growth]; const int From = Grow[M.Level], Next = M.Level < 100 ? Grow[M.Level + 1] : From;
			const TPair<FString, FString> Lines[] = { { TEXT("Species"), K.Name }, { TEXT("Type"), FString() }, { TEXT("Nature"), Dex.Natures[M.Nature] }, { TEXT("Trainer"), G.Story.Name }, { TEXT("Status"), M.Now <= 0 ? TEXT("Fainted") : Ills[(int)M.Status] } };
			Plate(108, 38, 182, 92, FIntVector4(0, 24, 0, 0)); for (int i = 0; i < 5; i++) { Put(Lines[i].Key, 18, 41 + i * 17); Put(Lines[i].Value, 116, 41 + i * 17); }
			for (int i = 0; i < (K.Types[0] == K.Types[1] ? 1 : 2); i++) { Icon(K.Types[i], X(115 + i * 80), Y(57), S); Put(Dex.Types[K.Types[i]], 134 + i * 80, 58); }
			Put(TEXT("Exp. Points"), 18, 144); Plate(108, 142, 182, 19, FIntVector4(8, 0, 0, 0)); Put(FString::FromInt(M.Exp), 120, 144); Put(TEXT("To next level"), 18, 168); Plate(108, 166, 182, 19, FIntVector4(8, 0, 0, 0)); Put(FString::FromInt(FMath::Max(0, Next - M.Exp)), 120, 168);
			Bar(X(108), Y(193), 182 * S, 7 * S, S, Next > From ? float(M.Exp - From) / (Next - From) : 0, Aqua);
		}
		else if (G.Leaf == 1)
		{
			const TCHAR* Names[] = { TEXT("HP"), TEXT("Attack"), TEXT("Defense"), TEXT("Sp. Atk"), TEXT("Sp. Def"), TEXT("Speed") }; const int Order[] = { ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }; const int Up = M.Nature / 5, Down = M.Nature % 5; // as the games number the natures
			Plate(108, 38, 182, 110, FIntVector4(0, 24, 0, 0)); Bar(X(176), Y(45), 80 * S, 7 * S, S, float(M.Now) / Dex.Most(M), Life(M));
			for (int i = 0; i < 6; i++)
			{
				const float Py = 41 + i * 17; Put(Names[i], 18, Py); Put(i ? FString::FromInt(Dex.Stat(M, i)) : FString::Printf(TEXT("%d/%d"), M.Now, Dex.Most(M)), 116, Py); if (Up == Down) continue;
				for (int k = 0; k < 4; k++) if (Order[Up] == i) DrawRect(Hex(TEXT("D83A3A")), X(153 - k), Y(Py + 6 + k), (2 * k + 1) * S, S); else if (Order[Down] == i) DrawRect(Hex(TEXT("2F6AD8")), X(150 + k), Y(Py + 6 + k), (7 - 2 * k) * S, S);
			}
			Plate(14, 156, 276, 72, FIntVector4(0, 10, 0, 10)); Shape(X(14), Y(156), 66, 18, S, FIntVector4(0, 0, 8, 0), Teal); Put(TEXT("Ability"), 20, 157); Put(Dex.Abilities[M.Ability], 90, 157);
			const TArray<FString> Lines = Fold(Dex.AbilitySaid[M.Ability], 250); for (int i = 0; i < Lines.Num() && i < 3; i++) Put(Lines[i], 26, 177 + i * 16);
		}
		else for (int i = 0; i < 4; i++)
		{
			const float Py = 37 + i * 27; const bool bHas = M.Moves.IsValidIndex(i), bOn = bHas && i == G.Reading; Panel(X(14), Y(Py), 276, 25, S, FIntVector4(3, 8, 3, 8), bOn ? Hex(TEXT("1B4A4D")) : Sheet, bOn ? Aqua : Teal); if (!bHas) { Mid(TEXT("-----"), 152, Py + 5, true, 0.6f); continue; }
			const FMove& V = Dex.Moves[M.Moves[i].Move]; Icon(V.Type, X(24), Y(Py + 4), S); Put(V.Name, 45, Py + 5); Ends(FString::Printf(TEXT("PP %d/%d"), M.Moves[i].PP, V.PP), 280, Py + 5); if (!bOn) continue;
			const TCHAR* Sorts[] = { TEXT("Status"), TEXT("Physical"), TEXT("Special") }; const int Icons[] = { 20, 18, 19 }; Plate(14, 148, 276, 82, FIntVector4(0, 10, 0, 10)); Icon(Icons[V.Category], X(20), Y(150), S); Put(Sorts[V.Category], 39, 151);
			Put(TEXT("Power ") + (V.Power > 1 ? FString::FromInt(V.Power) : FString(TEXT("--"))), 104, 151); Put(TEXT("Accuracy ") + (V.Accuracy > 0 && V.Accuracy <= 100 ? FString::FromInt(V.Accuracy) : FString(TEXT("--"))), 184, 151);
			const TArray<FString> Lines = Fold(Dex.MoveSaid[M.Moves[i].Move], 256); for (int k = 0; k < Lines.Num() && k < 3; k++) Put(Lines[k], 24, 172 + k * 17);
		}
	}
	if (G.Wipe < 1 && G.OnShow != EScreen::Save) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, W, H);
}
