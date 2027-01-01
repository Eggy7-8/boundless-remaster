// Chargestone Cave's floating stones (convert/stones.py; the ROM's overlay 107): pushed, one flies to the electric crystal in its line and sticks there for good.
// Also Route 7's raised walkway, off which falls who stands still. Like boulders the stones are people of the running visit: kept in the save, and back in their places when the zone is left, as in the ROM.
#include "RemasterGame.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterStones, Log, All);

namespace
{
constexpr float TILE = 100, SHAKE = 0.5f, HOVER = 0.08f; constexpr int FIRST = 200, FAR = 32, STONE_PUSH = 1742, STONE_HIT = 1699, STONE_SHAKE = 1370; // FIRST: the first stone's number among the people HOVER: the model has its dark spot .3 m below the stone
const FIntPoint STEP[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
struct FStones { TArray<FIntPoint> At, Crystals, Beams; };

const FStones* StonesOf(int Zone)
{
	static const TMap<int, FStones> All = []
	{
		TMap<int, FStones> R; FString Text; FObj D;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("extracted/game/stones.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D) || !D) { UE_LOG(LogRemasterStones, Error, TEXT("no floating stones: run convert/stones.py")); return R; }
		const auto Tiles = [](const FObj& O, const TCHAR* Key) { TArray<FIntPoint> T; const TArray<TSharedPtr<FJsonValue>>* List = nullptr; if (O->TryGetArrayField(Key, List)) for (const auto& V : *List) { const auto& P = V->AsArray(); T.Add({ (int)P[0]->AsNumber(), (int)P[1]->AsNumber() }); } return T; };
		for (const auto& P : D->Values) { const FObj O = P.Value->AsObject(); R.Add(FCString::Atoi(*FString(P.Key)), { Tiles(O, TEXT("stones")), Tiles(O, TEXT("crystals")), Tiles(O, TEXT("beams")) }); }
		return R;
	}();
	return All.Find(Zone);
}

bool Stuck(const FStones& S, FIntPoint T) { for (const FIntPoint& D : STEP) if (S.Crystals.Contains(T + D)) return true; return false; }
}

void ARemasterGame::PutStones() // those that a save has brought stay where they are
{
	Shaking.Reset(); Flying.Reset(); const FStones* S = StonesOf(Zone); if (!S) return;
	for (int i = 0; i < S->At.Num(); i++) if (!Who(FIRST + i)) Appear(FIRST + i, STONE, S->At[i], SOUTH);
	TickStones(0);
}

void ARemasterGame::DressStone(FFigure& F)
{
	F.Sprite = STONE; F.Frames = 1; F.Size = FVector2D(1, 1); F.Quad = NewObject<UStaticMeshComponent>(Stage); F.Quad->SetMobility(EComponentMobility::Movable); F.Quad->SetupAttachment(Stage->GetRootComponent());
	UStaticMesh* Own = LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("stone")), nullptr, LOAD_NoWarn | LOAD_Quiet); F.Quad->SetStaticMesh(Own ? Own : LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("boulder"))));
	if (!Own) F.Quad->SetRelativeScale3D(FVector(0.55f)); F.Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision); F.Quad->bCastShadowAsTwoSided = true; F.Quad->RegisterComponent();
}

bool ARemasterGame::TryPushStone(FIntPoint To, int Way)
{
	const FStones* S = StonesOf(Zone); FFigure* B = S ? People.FindByPredicate([&](const FFigure& F) { return F.At == To && F.Sprite == STONE; }) : nullptr; if (!B || Stuck(*S, To)) return false;
	Hero.Moving = 0; if (B->Moving > 0 || Shaking.Contains(B->Id)) return true;
	int Goes = 0;
	for (int n = 1; n <= FAR; n++)
	{
		const FIntPoint T = To + STEP[Way] * n; if (S->Crystals.Contains(T)) { Goes = n - 1; break; }
		if (!Free(T)) break;
	}
	if (!Goes) { Shaking.Add(B->Id, SHAKE); Speaker->Play(STONE_SHAKE); return true; }
	int Frames = 0; for (int Left = Goes; Left; Left--) Frames += Left > 4 ? 16 : Left > 2 ? 8 : 4; // the nearer the crystal, the harder it pulls
	B->From = B->At; B->At = To + STEP[Way] * Goes; B->Speed = 30.f / Frames; B->Moving = 1; Flying.Add(B->Id); Speaker->Play(STONE_PUSH); return true;
}

bool ARemasterGame::OnBeam(const FFigure& F) const { const FStones* S = StonesOf(Zone); return S && S->Beams.Contains(F.At) && (F.bOver || !Bridges.Contains(F.At)); }

void ARemasterGame::Balance(float Seconds) // 60 pictures of the ROM without a step, then down: ahead if there is room, else in its own order
{
	if (Hero.Moving > 0 || bSurfing || !OnBeam(Hero)) { Balanced = 0; return; }
	if ((Balanced += Seconds) < 2) return;
	Balanced = 0; for (const int Way : { Hero.Facing, int(EAST), int(WEST), int(NORTH), int(SOUTH) }) if (!StonesOf(Zone)->Beams.Contains(Hero.At + STEP[Way]) && Alight(Hero.At + STEP[Way])) { Hero.Facing = Way; Pose(Hero, false); return; }
}

void ARemasterGame::TickStones(float Seconds)
{
	const FStones* S = StonesOf(Zone); if (!S) return;
	for (FFigure& F : People) if (F.Sprite == STONE && F.Quad && F.Quad->GetStaticMesh())
	{
		if (F.Moving <= 0 && Flying.Remove(F.Id)) { Speaker->Play(STONE_HIT); Jolt = 0.25f; }
		float* Left = Shaking.Find(F.Id); if (Left && (*Left -= Seconds) <= 0) { Shaking.Remove(F.Id); Left = nullptr; }
		const float Part = FMath::Square(1 - FMath::Clamp(F.Moving, 0.f, 1.f)); const FVector2D P = FMath::Lerp(FVector2D(F.From), FVector2D(F.At), Part);
		const float Up = HOVER + (Stuck(*S, F.At) ? 0 : 0.07f * FMath::Sin(Clock * 2 + F.Id)), Aside = Left ? 0.05f * FMath::Sin(*Left * 60) : 0;
		const FBox Box = F.Quad->GetStaticMesh()->GetBoundingBox(); const float Big = F.Quad->GetRelativeScale3D().X; // the ROM's model stands beside its own middle
		F.Quad->SetRelativeLocation(FVector(Bent(P + 0.5) + FVector2D(Aside, 0), FMath::Lerp(Height(F.From), Height(F.At), Part) + Up) * TILE - FVector(FVector2D(Box.GetCenter()), Box.Min.Z) * Big);
	}
}

// ---- the check: from the south entrance to Mistralton, with the seven pushes that the way needs ----

void ARemasterGame::CheckStones()
{
	int Wrong = 0; const auto Is = [&](bool bOk, const FString& What) { if (!bOk) { Wrong++; UE_LOG(LogRemasterStones, Error, TEXT("%s"), *What); } };
	const auto Ways = [&](FIntPoint From) // every tile that can be walked to
	{
		TArray<FIntPoint> R = { From }; TSet<FIntPoint> Seen = { From }; const TCHAR Down[] = { 0, 'v', '<', '>' };
		for (int i = 0; i < R.Num(); i++) for (int w = 0; w < 4; w++)
		{
			FIntPoint T = R[i] + STEP[w]; if (Reach(Floor(R[i], false), T) < 0) { if (Ground(T) != Down[w] || !Free(T + STEP[w])) continue; T += STEP[w]; }
			if (!Seen.Contains(T)) { Seen.Add(T); R.Add(T); }
		}
		return Seen;
	};
	const auto Stones = [&] { TMap<int, FIntPoint> R; for (const FFigure& F : People) if (F.Sprite == STONE) R.Add(F.Id, F.At); return R; };
	const auto Rests = [&] { for (int i = 0; i < 200; i++) { for (FFigure& F : People) if (F.Sprite == STONE) Live(F, 0.02f, false); TickStones(0.02f); } };
	const auto Push = [&](FIntPoint At, int Way, int Goes)
	{
		const FString Name = FString::Printf(TEXT("zone %d, the stone at %d,%d"), Zone, At.X, At.Y); const FFigure* F = People.FindByPredicate([&](const FFigure& Q) { return Q.At == At && Q.Sprite == STONE; }); if (!F) return Is(false, Name + TEXT(" is not there"));
		const int Id = F->Id; const FIntPoint Behind = At - STEP[Way]; Is(Ways(Hero.At).Contains(Behind), Name + TEXT(" cannot be walked to")); Hero.At = Hero.From = Behind; Hero.Facing = Way;
		Is(TryPushStone(At, Way) && Who(Id)->At == At + STEP[Way] * Goes && (Goes > 0) == Flying.Contains(Id) && (Goes == 0) == Shaking.Contains(Id), Name + TEXT(" goes elsewhere")); Rests();
		Is(!Flying.Num() && !Shaking.Num() && Who(Id)->From == Who(Id)->At, Name + TEXT(" does not come to rest")); if (Goes) Is(!TryPushStone(At + STEP[Way] * Goes, Way), Name + TEXT(" can be pushed again"));
	};
	const auto LeavesBy = [&](int To, int Door) // through a door that can be walked to
	{
		const TSet<FIntPoint> All = Ways(Hero.At); for (const FDoor& D : TArray<FDoor>(Doors)) if (D.To == To && D.Door == Door) for (int w = 0; w < 4; w++) for (const FIntPoint T : { FIntPoint(D.X, D.Z), FIntPoint(D.X, D.Z) - STEP[w] })
			if (All.Contains(T)) { Hero.At = Hero.From = T; Hero.Facing = w; if (Enter({ D.X, D.Z }) && Going == To) return true; }
		return false;
	};
	const auto Through = [&] { const int To = Going; Going = -1; Load(To, Arrive, ArriveFacing); };
	const auto Scenes = Data->GetObjectField(TEXT("scenes")); if (!Scenes->HasField(TEXT("195")) || !Scenes->HasField(TEXT("196")) || !Scenes->HasField(TEXT("107")) || !StonesOf(195)) { UE_LOG(LogRemasterStones, Error, TEXT("stone check: 1 wrong, the cave is not converted")); return; }

	Story.Flags.Append({ 962, 788, 789 }); Load(195, { 7, 59 }, NORTH); Is(Stones().Num() == 12, TEXT("twelve stones")); Is(!LeavesBy(196, 1) && !LeavesBy(107, 5), TEXT("without a push there is a way out"));
	Push({ 15, 39 }, NORTH, 0); // a wall
	Load(195, { 7, 59 }, NORTH); Appear(199, STONE, { 13, 39 }, SOUTH); Push({ 15, 39 }, WEST, 0); Vanish(199); // somebody in the way
	Push({ 15, 39 }, WEST, 3); Push({ 9, 26 }, EAST, 6); Push({ 24, 16 }, WEST, 6); Push({ 24, 17 }, SOUTH, 6); Push({ 60, 42 }, SOUTH, 3);

	const auto Before = Stones(); const int Items = Dex.Items.Num(); FSaved Now = Snapshot(), Back; const bool bRead = Unpack(Pack(Now, Items), Back, Data, Dex); Is(bRead, TEXT("a save with pushed stones is refused"));
	if (bRead) { Load(Back.Zone, Back.At, Back.Facing, &Back); Is(Stones().OrderIndependentCompareEqual(Before), TEXT("after loading the stones stand elsewhere")); }
	FSaved Old = Snapshot(), Older; Old.People.RemoveAll([](const FSavedPerson& P) { return P.Sprite == STONE; }); if (Unpack(Pack(Old, Items), Older, Data, Dex)) { const FIntPoint At = Hero.At; Load(195, At, SOUTH, &Older); Is(Stones().Num() == 12, TEXT("a save from before the stones has none")); Load(Now.Zone, At, Now.Facing, &Now); } else Is(false, TEXT("a save from before the stones is refused"));

	Is(LeavesBy(196, 1), TEXT("no way to 196")); if (Going == 196) { Through(); Push({ 45, 14 }, WEST, 4); Push({ 43, 12 }, NORTH, 5); Is(LeavesBy(195, 4), TEXT("no way back to 195")); }
	if (Going == 195) { Through(); Is(Stones().FindRef(FIRST) == FIntPoint(15, 39), TEXT("the stones are not back in their places")); Is(LeavesBy(107, 5), TEXT("no way to Mistralton")); }
	Is(Going == 107, TEXT("the way does not end in Mistralton"));

	const FStones* Seven = StonesOf(337); if (!Seven || !Scenes->HasField(TEXT("337"))) Is(false, TEXT("Route 7 is not converted")); else
	{
		Going = -1; int Falls = 0; Load(337, Seven->Beams[0], SOUTH);
		for (const FIntPoint& T : Seven->Beams) // from every tile of the walkway
		{
			const auto Stands = [&] { Hero.At = Hero.From = Hero.Known = T; Hero.bOver = Bridges.Contains(T); Hero.Moving = Hero.Hop = Balanced = 0; }; Stands(); const float High = Floor(Hero).Value;
			Balance(1.9f); Is(Hero.At == T, TEXT("down too early")); Hero.Moving = 1; Balance(0.1f); Hero.Moving = 0; Balance(1.9f); Is(Hero.At == T, TEXT("a step does not start the time again"));
			Balance(0.2f); if (Hero.At != T) { Falls++; Settle(Hero); Is(High - Floor(Hero).Value > 1 && !OnBeam(Hero), FString::Printf(TEXT("from %d,%d it is no fall"), T.X, T.Y)); }
		}
		UE_LOG(LogRemasterStones, Display, TEXT("wrong if few: %d of %d tiles of the walkway let one fall"), Falls, Seven->Beams.Num()); Is(Falls > 50, TEXT("hardly a tile lets one fall"));
	} UE_LOG(LogRemasterStones, Display, TEXT("stone check: %d wrong"), Wrong);
}
