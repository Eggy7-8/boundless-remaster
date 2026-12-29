#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/StaticMesh.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

static FIntPoint SceneTile(const FObj& O) { return { O->GetIntegerField(TEXT("x")), O->GetIntegerField(TEXT("z")) }; }

static void AddZoneSprites(const FObj& Scene, const FObj& Sprites, TArray<FSoftObjectPath>& Paths, const FIntRect* Window = nullptr)
{
	for (const auto& V : Scene->GetArrayField(TEXT("people")))
	{
		const FObj Person = V->AsObject();
		if (Window && !Window->Contains(SceneTile(Person))) continue;
		const int Sprite = Person->GetIntegerField(TEXT("sprite"));
		if (Sprite >= 8195 && Sprite <= 8197) Paths.AddUnique(FSoftObjectPath(TEXT("/Game/Boundless/meshes/boulder.boulder")));
		else if (Sprites->HasField(FString::FromInt(Sprite)))
			Paths.AddUnique(FSoftObjectPath(FString::Printf(TEXT("/Game/Boundless/materials/MI_sprite_%d.MI_sprite_%d"), Sprite, Sprite)));
	}
}

void ARemasterGame::ZoneAssets(const FObj& Scene, const FObj& Sprites, TArray<FSoftObjectPath>& Paths)
{
	for (const auto& V : Scene->GetArrayField(TEXT("models")))
	{
		const FString Name = V->AsObject()->GetStringField(TEXT("mesh"));
		Paths.AddUnique(FSoftObjectPath(FString::Printf(TEXT("/Game/Boundless/meshes/%s.%s"), *Name, *Name)));
	}
	if (Sprites) AddZoneSprites(Scene, Sprites, Paths);
}

void ARemasterGame::ClearTravel()
{
	TravelSeason.Reset(); TravelAhead.Reset();
	WarmingZone = INDEX_NONE; bTravelSeasonRequested = false;
}

void ARemasterGame::WarmTravel(int To)
{
	if (WarmingZone == To) return;
	TRACE_CPUPROFILER_EVENT_SCOPE(RequestFieldAssets);
	const FObj* Scene;
	if (!Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(To), Scene)) return;

	ClearTravel();
	WarmingZone = To;
	Speaker->WarmMusic((*Scene)->GetIntegerField(TEXT("music")));
	TArray<FSoftObjectPath> Paths;
	const FObj Sprites = Data->GetObjectField(TEXT("sprites"));
	ZoneAssets(*Scene, Sprites, Paths);
	const FIntPoint Centre((*Scene)->GetIntegerField(TEXT("x0")), (*Scene)->GetIntegerField(TEXT("z0")));
	for (const auto& V : (*Scene)->GetArrayField(TEXT("beside")))
	{
		const FObj N = V->AsObject();
		const FObj Neighbor = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(N->GetIntegerField(TEXT("to"))));
		const FIntPoint OriginThere(Neighbor->GetIntegerField(TEXT("x0")), Neighbor->GetIntegerField(TEXT("z0")));
		const FIntPoint Low = SceneTile(N) + Centre - OriginThere;
		const FIntRect Window(Low, Low + FIntPoint(32, 32));
		AddZoneSprites(Neighbor, Sprites, Paths, &Window);
	}
	if (Paths.Num()) TravelAhead = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
}

bool ARemasterGame::TravelReady()
{
	if (TravelAhead && !TravelAhead->HasLoadCompleted()) return false;
	if (!bTravelSeasonRequested)
	{
		TArray<UObject*> Assets;
		if (TravelAhead) TravelAhead->GetLoadedAssets(Assets);
		for (const UObject* Asset : Assets)
			if (const UStaticMesh* Mesh = Cast<UStaticMesh>(Asset); Mesh && Mesh->IsCompiling()) return false;

		const int Season = SeasonNow();
		if (WarmingZone >= 0 && Season > 0)
		{
			TArray<FSoftObjectPath> Paths;
			for (const UObject* Asset : Assets)
				if (const UStaticMesh* Mesh = Cast<UStaticMesh>(Asset))
					for (const FStaticMaterial& Slot : Mesh->GetStaticMaterials())
						if (const TArray<FString>* Variants = SeasonMats.Find(Slot.MaterialSlotName.ToString()); Variants && Variants->IsValidIndex(Season) && (*Variants)[Season] != (*Variants)[0])
						{
							const FString& Name = (*Variants)[Season];
							Paths.AddUnique(FSoftObjectPath(FString::Printf(TEXT("/Game/Boundless/materials/MI_%s.MI_%s"), *Name, *Name)));
						}
			if (Paths.Num()) TravelSeason = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
		}
		bTravelSeasonRequested = true;
	}
	return (!TravelSeason || TravelSeason->HasLoadCompleted()) && (WarmingZone < 0 || Speaker->IsMusicReady());
}

void ARemasterGame::WarmNearby()
{
	// A scripted teleport already has its own destination in the same preload slot.
	if (Script.Num() && Script[0].StartsWith(TEXT("Z:"))) return;
	const bool bReady = TravelReady();
	if (!bReady && WarmingZone >= 0) return;

	int Nearest = INDEX_NONE, Distance = 9;
	const auto Check = [&](int ZoneTo, int X, int Z, int W, int H)
	{
		const int Steps = FMath::Abs(Hero.At.X - FMath::Clamp(Hero.At.X, X, X + W - 1))
			+ FMath::Abs(Hero.At.Y - FMath::Clamp(Hero.At.Y, Z, Z + H - 1));
		if (Steps < Distance || (Steps == Distance && ZoneTo == WarmingZone))
		{
			Nearest = ZoneTo; Distance = Steps;
		}
	};
	for (const FBeside& N : Beside) Check(N.To, N.X, N.Z, 32, 32);
	for (const FDoor& D : Doors) Check(D.To, D.X, D.Z, D.W, D.H);
	if (Nearest >= 0 && Nearest != WarmingZone) WarmTravel(Nearest);
}
