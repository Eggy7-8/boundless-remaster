#include "RemasterGame.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Misc/PackageName.h"
#include "Components/StaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/InputDeviceSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Base64.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemaster, Log, All);

namespace
{
constexpr float TILE = 100;                                  // Unreal units (cm) to a tile
constexpr float WALK = 4, RUN = 8;                           // tiles a second
constexpr float TURN = 0.09f;                                // a shorter press only turns
constexpr float PITCH = 50, ROOM_PITCH = 42, VISTA = 13, VIEW = 34.5f, DISTANCE = 2350;      // the camera: down, upright angle of view, away
const FIntPoint STEP[4] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };

TArray<FString> Strings(const FObj& O, const TCHAR* Key) { TArray<FString> R; O->TryGetStringArrayField(Key, R); return R; }
FIntPoint Tile(const FObj& O) { return { O->GetIntegerField(TEXT("x")), O->GetIntegerField(TEXT("z")) }; }
template <class T> T* Add(AActor* To) { T* C = NewObject<T>(To); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(To->GetRootComponent()); return C; }
}

ARemasterGame::ARemasterGame()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr; HUDClass = ARemasterHUD::StaticClass();
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Quad(TEXT("/Engine/BasicShapes/Plane.Plane"));
	Plane = Quad.Object;
}

void ARemasterGame::BeginPlay()
{
	Super::BeginPlay();
	const auto Read = [](const TCHAR* Name, FObj& Out) { FString Text; return FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("../extracted/game") / Name)) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Out); };
	if (!ReadGame(BLACK2))
	{
		UE_LOG(LogRemaster, Error, TEXT("extracted/game is missing or broken: run convert/all.sh"));
		return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	}
	if (!Dex.Load(FPaths::ProjectContentDir() / TEXT("../extracted/battle/battle.json")))
	{
		Data.Reset(); UE_LOG(LogRemaster, Error, TEXT("extracted/battle is missing or broken: run convert/battle.py"));
		return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	}
	Read(TEXT("shop.json"), ShopData); if (!Read(TEXT("options.json"), Extra)) UE_LOG(LogRemaster, Error, TEXT("extracted/game/options.json is missing: run convert/options.py"));
	if (FObj D; Read(TEXT("dex.json"), D)) LoadDex(D); if (FObj D; Zukan && Read(TEXT("card.json"), D)) LoadCard(D); if (FObj D; Read(TEXT("medals.json"), D)) LoadMedals(D);
	Bicycle = FMath::Max(0, Dex.Items.Find(FString(TEXT("Bicycle")))); ReadWalk();
	if (FParse::Param(FCommandLine::Get(), TEXT("ShinyCheck"))) { CheckShiny(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("EggCheck"))) { CheckEggs(); CheckBreeding(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("MegaCheck"))) { CheckMega(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("SaveCheck"))) { CheckSaves(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("TravelCheck"))) { CheckTravel(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("OwnCheck"))) { CheckWalk(); CheckOwn(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("FieldItemsCheck"))) { CheckFieldItems(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("ShopCheck"))) { Data.Reset(); CheckShop(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("BoxCheck"))) { const FObj Scenes = Data; Data.Reset(); CheckBoxes(Scenes, Dex); CheckNames(Scenes, Dex); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("DexCheck"))) { const FObj Scenes = Data; Data.Reset(); CheckDex(Scenes); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("WaterCheck"))) { CheckWater(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("WindCheck"))) { CheckWind(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	Speaker = NewObject<USpeaker>(this);
	if (FParse::Param(FCommandLine::Get(), TEXT("BattleCheck"))) { CheckWater(); Data.Reset(); Dex.Check(); CheckMoveShows(); CheckWeather(); Speaker->Check(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	bRecords = FParse::Param(FCommandLine::Get(), TEXT("Record")); Speaker->Begin(this);
	int Seed = FMath::Rand(); FParse::Value(FCommandLine::Get(), TEXT("-Seed="), Seed); Luck.Initialize(Seed);
	GAreScreenMessagesEnabled = false;
	ReadOptions();

	Eye = GetWorld()->SpawnActor<ACameraActor>(); Camera = Cast<ACameraActor>(Eye)->GetCameraComponent(); Camera->bConstrainAspectRatio = false;
	APlayerController* Pad = GetWorld()->GetFirstPlayerController(); Pad->SetViewTarget(Eye); Pad->bShowMouseCursor = false;
	Pad->SetInputMode(FInputModeGameOnly());

	FString Play; if (FParse::Value(FCommandLine::Get(), TEXT("-Play="), Play)) { Play.ParseIntoArrayWS(Script); if (FString Reel, Left; FParse::Value(FCommandLine::Get(), TEXT("-Reel="), Reel, false) && Reel.Split(TEXT(","), &FilmName, &Left)) { FilmLeft = FCString::Atoi(*Left); FilmStep = 0; bBare = true; } } // -Reel=name,count: every picture from the very first, bare
	ScriptWait = 4; // time for textures and shaders
	AtOnce(9600); // the ROM's own list of what a new game starts with
	Story.Id = GetTypeHash(FGuid::NewGuid()) & 0xFFFF; Story.Began = FDateTime::Now().GetTicks();
	int Start[3] = { Info.Start.Zone, 0, 0 }; FString At;
	const bool bNew = !FCString::Strifind(FCommandLine::Get(), TEXT("-At="));
	FString Set; if (FParse::Value(FCommandLine::Get(), TEXT("-Set="), Set, false)) // for tests: 40A1:3 a variable, F745:1 a flag, P501:5 a Pokemon and its level, I4:5 five of item 4, M57:0 Surf in the first place of the Pokemon named just before, B0:1 the first badge, R0:5000 a count for the Medals
	{
		Grant(Set, false);
	}
	SeedEgg();
	if (Bicycle && FParse::Param(FCommandLine::Get(), TEXT("Bike"))) Story.Bag.FindOrAdd(Bicycle) = 1;
	if (FParse::Value(FCommandLine::Get(), TEXT("-At="), At, false)) { TArray<FString> P; At.ParseIntoArray(P, TEXT(",")); for (int i = 0; i < P.Num() && i < 3; i++) Start[i] = FCString::Atoi(*P[i]); }
	if (FParse::Param(FCommandLine::Get(), TEXT("DragonCheck"))) { CheckDragons(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (FParse::Param(FCommandLine::Get(), TEXT("StoneCheck"))) { CheckStones(); return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
	if (bNew && (!Script.Num() || FParse::Param(FCommandLine::Get(), TEXT("Boot")))) { Boot = ScriptWait = 0; return; } // tests begin at the title, unless they ask for the logo
	if (bNew) return Title();
	Load(Start[0], { Start[1], Start[2] }, SOUTH); Fade = 1;
}

void ARemasterGame::NewGame() { bRiding = bRepelExpired = false; bTitle = false; MenuOpen = 0; TitleShow.Reset(); OwnSave = {}; OwnBackup = {}; ReadGame(BLACK2); Staging = FStaging::Opening(*this); if (!Staging) Begun(); }
void ARemasterGame::Begun() { Story.Began = FDateTime::Now().GetTicks(); Story.RestZone = Info.Rest.Zone; Story.RestAt = Info.Rest.At; Load(Info.Start.Zone, Info.Start.At, SOUTH); Fade = 1; if (Info.Begin) Begin(Info.Begin); } // the player's room; Mom comes home

// ---- the scene ----

void ARemasterGame::ApplySeason(UStaticMeshComponent* C, const TMap<FString, TArray<FString>>& Map, bool bAgain) const
{
	const int S = bOutside ? SeasonNow() : 0; if ((S == 0 && !bAgain) || !C || !C->GetStaticMesh()) return;
	const TArray<FStaticMaterial>& Slots = C->GetStaticMesh()->GetStaticMaterials();
	for (int i = 0; i < Slots.Num(); i++)
		if (const TArray<FString>* Variants = Map.Find(Slots[i].MaterialSlotName.ToString()); Variants && Variants->IsValidIndex(S) && (bAgain || (*Variants)[S] != (*Variants)[0]))
			if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/MI_%s.MI_%s"), *(*Variants)[S], *(*Variants)[S])))
				C->SetMaterial(i, Mat);
}

namespace
{
constexpr int Floccesy[] = {445, 444, 446, 439, 437};
bool InValley(int Id) { for (int Z : Floccesy) if (Z == Id) return true; return false; }
FIntPoint WorldTile(const FObj& Scene)
{
	return Scene->GetIntegerField(TEXT("zone")) == 445 ? FIntPoint(96,572) :
		FIntPoint(Scene->GetIntegerField(TEXT("x0")),Scene->GetIntegerField(TEXT("z0")));
}
const FName TerrainTag(TEXT("ContinuousTerrain"));
}

FString ModelPath(const FString& Name) // the new model where there is one (notes/HD.md), else the ROM's
{
	static TMap<FString, FString> Known; if (const FString* P = Known.Find(Name)) return *P;
	const FString New = TEXT("/Game/Boundless/hd/meshes/") + Name; return Known.Add(Name, (FPackageName::DoesPackageExist(New) ? New : TEXT("/Game/Boundless/meshes/") + Name) + TEXT(".") + Name);
}

// What stands on a new piece of land (trees, grass, flowers, lamps), drawn as copies: art/models/terrain.py writes the list
static void Strew(AActor* Stage, UStaticMeshComponent* Land, const FString& Name, TMap<FString, UStaticMesh*>& Meshes, TFunctionRef<void(UStaticMeshComponent*)> Dress)
{
	struct FKind { ANSICHAR Mesh[32]; int32 Count; };
	TArray<uint8> Raw; const FString File = FPaths::ProjectContentDir() / TEXT("../extracted/hd/places") / Name + TEXT(".bin");
	if (!IFileManager::Get().FileExists(*File) || !FFileHelper::LoadFileToArray(Raw, *File)) return;
	for (int64 At = 0; At + (int64)sizeof(FKind) <= Raw.Num();)
	{
		FKind K; FMemory::Memcpy(&K, &Raw[At], sizeof(K)); At += sizeof(K); K.Mesh[31] = 0; if (K.Count < 0 || At + int64(K.Count) * 24 > Raw.Num()) { UE_LOG(LogRemaster, Error, TEXT("broken: %s"), *File); return; }
		const FString Kind(K.Mesh); UStaticMesh** Found = Meshes.Find(Kind); UStaticMesh* Mesh = Found ? *Found : Meshes.Add(Kind, LoadObject<UStaticMesh>(nullptr, *ModelPath(Kind)));
		if (!Mesh) { UE_LOG(LogRemaster, Error, TEXT("no model %s"), *Kind); At += int64(K.Count) * 24; continue; }
		auto* C = NewObject<UHierarchicalInstancedStaticMeshComponent>(Stage); C->SetupAttachment(Land); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bCastShadowAsTwoSided = true; C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Static;
		if (Kind == TEXT("hd_smoke")) C->SetCastShadow(false);
		if (Kind.StartsWith(TEXT("hd_tuft"))) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->SetCullDistances(3200, 4200); }
		TArray<FTransform> All; All.Reserve(K.Count);
		for (int i = 0; i < K.Count; i++, At += 24) { float V[6]; FMemory::Memcpy(V, &Raw[At], 24); All.Emplace(FRotator(0, V[3], 0), FVector(V[0], V[2], V[1]) * 100, FVector(V[4], V[4], V[5])); }
		Dress(C); C->RegisterComponent(); C->AddInstances(All, false);
	}
}

void ARemasterGame::Build(const FObj& S) // a zone's ground and buildings, on a stage of their own
{
	TRACE_CPUPROFILER_EVENT_SCOPE(BuildFieldGeometry);
	TMap<FString, UStaticMesh*> Meshes;
	Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->SetRelativeLocation(Base); Stage->GetRootComponent()->RegisterComponent();
	const bool Shared = S->HasField(TEXT("zone")) && InValley(S->GetIntegerField(TEXT("zone")));
	TArray<FObj> TerrainScenes;
	if (Shared) for (int Z : Floccesy) TerrainScenes.Add(Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Z)));
	else TerrainScenes.Add(S);
	TSet<FString> BuiltModels;
	for (const FObj& Layer : TerrainScenes)
	{
	TArray<TSharedPtr<FJsonValue>> Models = Layer->GetArrayField(TEXT("models")); const TArray<TSharedPtr<FJsonValue>>* More = nullptr;
	if (Edges && Edges->TryGetArrayField(FString::FromInt(Layer->GetIntegerField(TEXT("zone"))), More)) Models.Append(*More); // the land goes on past the map's end: convert/edges.py
	bool bFiller = false;
	for (const auto& V : Models)
	{
		const FObj M = V->AsObject(); const FString Name = M->GetStringField(TEXT("mesh")); const auto& P = M->GetArrayField(TEXT("at"));
		if (!M->HasField(TEXT("door"))) bFiller = Name.StartsWith(TEXT("o")) && Name.EndsWith(TEXT("_0")) && FMath::Fmod(P[0]->AsNumber(), 32.) == 16 && FMath::Abs(FMath::Fmod(P[2]->AsNumber(), 32.) - 16) <= 0.5; // the ROM's maps of open sea have an area's first model, a Center, left lying in their middle
		if (bFiller) continue; // and the door that follows it
		if (int White = 0; M->TryGetNumberField(TEXT("white"), White) && (Story.Game == WHITE2) != (White != 0)) continue;
		if (const TArray<TSharedPtr<FJsonValue>>* Only; M->TryGetArrayField(TEXT("only"), Only) && (Story.Vars.FindRef(0x4031 + int((*Only)[0]->AsNumber())) != 0) != ((*Only)[1]->AsNumber() != 0)) continue; // a piece of map from before or after something has happened
		FVector Placement(P[0]->AsNumber(),P[2]->AsNumber(),P[1]->AsNumber());
		if (Shared)
		{
			if (Name.EndsWith(TEXT("_far"))) continue; // painted flat, for the view from Aspertia's lookout only
			const int Id = Layer->GetIntegerField(TEXT("zone"));
			Placement += FVector(FVector2D(WorldTile(Layer)),0);
			// The gateway map contains simplified copies of the ranch props. Only the ranch owns them.
			if (Id != 445 && !Name.StartsWith(TEXT("map")) && Placement.X >= 96 && Placement.X < 160 && Placement.Y >= 608 && Placement.Y < 636) continue;
			if (Name == TEXT("map285") || Name == TEXT("map376")) Placement.Z -= 0.08;
			const FString Key = Name + TEXT("/") + Placement.ToString() + FString::Printf(TEXT("/%g/%d"), M->GetNumberField(TEXT("yaw")),int(M->HasField(TEXT("mirror")))) + (M->HasField(TEXT("flip")) ? TEXT("/flip") : TEXT(""));
			if (BuiltModels.Contains(Key)) continue;
			BuiltModels.Add(Key);
		}
		UStaticMesh** Found = Meshes.Find(Name);
		UStaticMesh* Mesh = Found ? *Found : Meshes.Add(Name, LoadObject<UStaticMesh>(nullptr, *ModelPath(Name)));
		if (!Mesh) { UE_LOG(LogRemaster, Error, TEXT("no model %s"), *Name); continue; }
		UStaticMeshComponent* C = Add<UStaticMeshComponent>(Stage); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (Shared)
		{
			C->ComponentTags.Add(TerrainTag); C->SetAbsolute(true,false,false);
			C->SetCullDistance(Name.StartsWith(TEXT("map")) ? 9000.f : 6500.f);
		}
		C->SetRelativeLocation(Placement * TILE);
		if (M->HasField(TEXT("mirror"))) C->SetRelativeScale3D(FVector(-1, 1, 1));
		if (const TArray<TSharedPtr<FJsonValue>>* Flip; M->TryGetArrayField(TEXT("flip"), Flip)) C->SetRelativeScale3D(FVector((*Flip)[0]->AsNumber(), (*Flip)[1]->AsNumber(), 1));
		C->SetRelativeRotation(FRotator(0, -M->GetNumberField(TEXT("yaw")), 0)); C->bCastShadowAsTwoSided = true; if (M->HasField(TEXT("shadeless"))) C->SetCastShadow(false); if (M->HasField(TEXT("door"))) { C->ComponentTags.Add(TEXT("door")); C->SetMobility(EComponentMobility::Movable); } C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; ApplySeason(C, SeasonMats); C->RegisterComponent();
		Strew(Stage, C, Name, Meshes, [&](UStaticMeshComponent* Of) { if (Shared) Of->ComponentTags.Add(TerrainTag); ApplySeason(Of, SeasonMats); });
		const TArray<TSharedPtr<FJsonValue>>* Glows; if (M->TryGetArrayField(TEXT("lamps"), Glows)) for (const auto& G : *Glows)
		{
			const auto& At = G->AsArray(); Lamp(C, FVector(At[0]->AsNumber(), At[2]->AsNumber(), At[1]->AsNumber()));
		}
	}
	}
}

void ARemasterGame::Load(int NewZone, FIntPoint At, int Facing, const FSaved* Visit)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(LoadFieldZone);
	if (HealFx.bOn) EndHealing();
	const double Started = FPlatformTime::Seconds(); double Built = Started;
	ON_SCOPE_EXIT { if (FParse::Param(FCommandLine::Get(), TEXT("ProfileField"))) UE_LOG(LogRemaster, Display, TEXT("zone timing %d: geometry through %.2f ms, total %.2f ms"), NewZone, (Built - Started) * 1000, (FPlatformTime::Seconds() - Started) * 1000); };
	const FObj S = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(NewZone));
	const bool Continuous = Stage && Blend > 0 && !Visit && InValley(Zone) && InValley(NewZone);
	if (Continuous)
	{
		for (const FFigure& P : People) if (P.bScenePerson && P.Id >= 0 && P.Id < 254)
			ValleyPoses.Add(Zone*1000+P.Id, {P.At,P.Facing});
		TInlineComponentArray<USceneComponent*> Components(Stage.Get());
		for (USceneComponent* C : Components)
		{
			if (C == Stage->GetRootComponent() || C->ComponentHasTag(TerrainTag) ||
				(C->GetAttachParent() && C->GetAttachParent()->ComponentHasTag(TerrainTag))) continue;
			C->DestroyComponent();
		}
		Lamps.RemoveAll([](UPointLightComponent* Lamp) { return !IsValid(Lamp); });
	}
	else
	{
		if (Stage) Stage->Destroy();
		Lamps.Reset(); ValleyPoses.Reset();
	}
	ClearFlock(); Leaves.Reset(); DoorOpen = 0; const int Was = Zone; Beyond.Reset(); bOutside = S->GetBoolField(TEXT("outside")); if (!bOutside || Visit) bRiding = false; if (!bOutside || Visit || Blend <= 0) bSurfing = false; bFishing = false; WildKind = 0; Stir = {}; Lure = {}; FieldMove = {}; Fish = {}; SurfMount = EffectQuad = BobberQuad = nullptr; SurfTime = SurfRippleLeft = 0; Base = bOutside ? FVector(FVector2D(WorldTile(S)),0) * TILE : FVector::ZeroVector;
	if (Continuous)
	{
		Stage->SetActorLocation(Base);
		// A scripted walk targets local coordinates. Release its held key on arrival.
		if (ScriptSteps>0) ScriptGoal=At;
	}
	else Build(S);
	Built = FPlatformTime::Seconds();
	if (!bOutside && Day) { Day->Destroy(); Day = nullptr; }
	if (!Blend) Sparks.Reset();
	ReadWeather(S);
	FieldTune = Visit && Visit->bVisit ? Visit->Tune : TuneOf(S); Speaker->Music(FieldMusic(), true, Blend > 0 ? Blend : 0.4f, Blend > 0);
	Zone = NewZone; Learn(); Width = S->GetIntegerField(TEXT("w")); Depth = S->GetIntegerField(TEXT("h"));
	Blocked = Strings(S, TEXT("blocked")); Heights.Reset(); People.Reset(); Signs.Reset(); Doors.Reset(); Triggers.Reset(); Waiting.Reset(); Placed.Reset(); Spotter = -1; Beside.Reset(); ReadStreets(S, Was); ReadCoaster(S); ReadRunway(S); ReadMine(S);
	for (const auto& V : S->GetArrayField(TEXT("beside"))) { const FObj O = V->AsObject(); Beside.Add({ (int)O->GetIntegerField(TEXT("to")), (int)O->GetIntegerField(TEXT("x")), (int)O->GetIntegerField(TEXT("z")) }); }
	Origin = { S->GetIntegerField(TEXT("x0")), S->GetIntegerField(TEXT("z0")) }; ScriptFile = S->GetIntegerField(TEXT("script")); TextFile = S->GetIntegerField(TEXT("text"));
	if (!Visit)
	{
		for (int i = 0; i < 100; i++) Story.Flags.Remove(i); // these are a zone's own, as in the game
		Story.Flags.Remove(2404);
		for (int i = 0x4000; i < 0x4020; i++) Story.Vars.Remove(i);
	}
	for (const auto& R : S->GetArrayField(TEXT("height"))) { auto& Line = Heights.AddDefaulted_GetRef(); for (const auto& V : R->AsArray()) Line.Add(V->AsNumber()); }
	if (const TArray<TSharedPtr<FJsonValue>>* Changed = nullptr; S->TryGetArrayField(TEXT("changed"), Changed)) for (const auto& V : *Changed) // where White 2, or what has happened, has other ground
	{
		const auto& C = V->AsArray(); if ((!C[0]->IsNull() && (Story.Game == WHITE2) != (C[0]->AsNumber() != 0)) || (!C[1]->IsNull() && !Story.Vars.FindRef(0x4031 + int(C[1]->AsNumber())))) continue;
		for (const auto& Q : C[2]->AsArray()) { const auto& T = Q->AsArray(); const int X = T[0]->AsNumber(), Z = T[1]->AsNumber(); if (Blocked.IsValidIndex(Z) && Blocked[Z].IsValidIndex(X)) { Blocked[Z][X] = T[2]->AsString()[0]; Heights[Z][X] = T[3]->AsNumber(); } }
	}

	ReadOver();
	for (const auto& V : S->GetArrayField(TEXT("signs"))) Signs.Add({ Tile(V->AsObject()), (int)V->AsObject()->GetIntegerField(TEXT("script")) });
	for (const auto& V : S->GetArrayField(TEXT("triggers")))
	{
		const FObj O = V->AsObject(); const FIntPoint T = Tile(O);
		Triggers.Add({ O->GetIntegerField(TEXT("script")), O->GetIntegerField(TEXT("value")), O->GetIntegerField(TEXT("var")), T.X, T.Y, O->GetIntegerField(TEXT("w")), O->GetIntegerField(TEXT("h")) });
	}
	const auto& When = S->GetArrayField(TEXT("when"));
	for (int i = 0; i < When.Num(); i++) if (!Visit || !Visit->bVisit || Visit->Waiting.Contains(i))
	{
		const auto& W = When[i]->AsArray(); Waiting.Add({ (int)W[2]->AsNumber(), (int)W[1]->AsNumber(), (int)W[0]->AsNumber(), 0, 0, 0, 0, i });
	}
	for (const auto& V : S->GetArrayField(TEXT("doors")))
	{
		const FObj O = V->AsObject(); const FIntPoint T = Tile(O);
		Doors.Add({ O->GetIntegerField(TEXT("to")), O->GetIntegerField(TEXT("door")), O->GetIntegerField(TEXT("way")), T.X, T.Y, O->GetIntegerField(TEXT("w")), O->GetIntegerField(TEXT("h")) });
	}
	// The two gates are the same arch, offset by 32 columns and 36 rows.
	if (Zone == 445)
	{
		for (int Y = 54; Y <= 57; ++Y) for (int X = 45; X <= 47; ++X) Blocked[Y][X] = '.';
		for (FDoor& Door : Doors) if (Door.To == 444) Door.Z = 58;
	}
	if (LooksDown) Slope = LooksDown;
	const FBox Box = Stage->GetComponentsBoundingBox(true); Room = FBox2D(FVector2D(Box.Min), FVector2D(Box.Max));
	Hero.At = At; ReadWind(); ReadDragons(); // after the room's size, which the fans outside it would change
	Buddy = FFigure(); Hero = FFigure(); Hero.At = Hero.From = At; Hero.Facing = Facing; Hero.Id = 255; Dress(Hero, FieldSprite());
	if (bSurfing) { SurfMount = NewObject<UStaticMeshComponent>(Stage); SurfMount->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("hero_ride")))); SurfMount->SetCollisionEnabled(ECollisionEnabled::NoCollision); SurfMount->SetMobility(EComponentMobility::Movable); SurfMount->RegisterComponent(); }
	const auto Scripts = [&](const TCHAR* Key) { for (const auto& V : S->GetArrayField(Key)) AtOnce((int)V->AsNumber()); };
	if (Visit && Visit->bVisit)
	{
		Placed = Visit->Placed;
		for (const FSavedPerson& P : Visit->People)
		{
			if (P.bScenePerson) Appear(P.Id); else Appear(P.Id, P.Sprite, P.At, P.Facing);
			if (FFigure* F = Who(P.Id))
			{
				F->At = F->From = P.At; F->Start = P.Start; F->Facing = P.Facing; F->Home = P.Home; F->bLocked = P.bLocked; F->bStill = P.bStill;
				F->Quad->SetVisibility(P.bVisible); Pose(*F, false);
			}
		}
	}
	else
	{
		Scripts(TEXT("first")); for (const auto& V : S->GetArrayField(TEXT("people"))) if (!Story.Flags.Contains(V->AsObject()->GetIntegerField(TEXT("hidden")))) Appear(V->AsObject());
		if (Story.Friend.bOn) { Appear(254, Story.Friend.Sprite, At, Facing); if (FFigure* F = Who(254)) F->Quad->SetVisibility(false); }
		if (Zone == 435 && Story.Flags.Contains(CLEARED)) Appear(SWAPPER, 34, { 6, 17 }, EAST); // Aspertia's Pokemon Center, after the story
		Scripts(TEXT("then"));
		if (Visit)
		{
			Story = Visit->Story; Hero.At = Hero.From = At; Hero.Facing = Hero.Home = Facing; Pose(Hero, false);
			if (Zone == 428 && Story.Vars.FindRef(0x40A0) == 1) if (FFigure* Mom = Who(0)) { Mom->At = Mom->From = { 8, 7 }; Pose(*Mom, false); }
		}
	}
	PutClerk(); PutStones(); FillHoles();
	if (bOutside) for (const auto& D : Doors) if (D.W < 3 && D.H < 3) Lamp(Stage->GetRootComponent(), FVector(Bent(FVector2D(D.X + D.W / 2.f, D.Z + D.H + 0.3f)), Height({ D.X, D.Z }) + 2.8f)); // over the doorstep, where the way in is no road
	if (bOutside) for (const FBeside& N : Beside) // the next zone's people, till it is walked into
	{
		if (InValley(Zone) && InValley(N.To)) continue;
		const FObj O = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(N.To)); const FIntPoint Off = FIntPoint(O->GetIntegerField(TEXT("x0")), O->GetIntegerField(TEXT("z0"))) - Origin;
		for (const auto& V : O->GetArrayField(TEXT("people")))
		{
			const FObj P = V->AsObject(); const FIntPoint T = Tile(P), Here = T + Off; const int Looks = P->GetIntegerField(TEXT("sprite")), Hidden = P->GetIntegerField(TEXT("hidden"));
			if (Here.X < N.X || Here.X >= N.X + 32 || Here.Y < N.Z || Here.Y >= N.Z + 32 || (Hidden >= 100 && Story.Flags.Contains(Hidden)) || !Data->GetObjectField(TEXT("sprites"))->HasField(FString::FromInt(Looks))) continue;
			FFigure& F = Beyond.AddDefaulted_GetRef(); F.At = F.From = Here; F.Nudge = 1 + P->GetIntegerField(TEXT("id")) % 60; F.Facing = P->GetIntegerField(TEXT("facing")); F.Raise = O->GetArrayField(TEXT("height"))[T.Y]->AsArray()[T.X]->AsNumber() - Height(Here); Dress(F, Looks);
		}
	}
	if (InValley(Zone))
	{
		for (FFigure& Actor : People)
			if (const auto* PoseAt = ValleyPoses.Find(Zone*1000+Actor.Id); PoseAt && Actor.bWalks && PoseAt->Key != Hero.At && (Actor.At == PoseAt->Key || Free(PoseAt->Key)))
			{
				Actor.At = Actor.From = PoseAt->Key; Actor.Facing = PoseAt->Value; Pose(Actor,false);
			}
		for (int Neighbor : Floccesy) if (Neighbor != Zone)
		{
			const FObj Other = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Neighbor));
			const FIntPoint Offset = WorldTile(Other) - WorldTile(S);
			for (const auto& Entry : Other->GetArrayField(TEXT("people")))
			{
				const FObj P = Entry->AsObject();
				const int Hidden=P->GetIntegerField(TEXT("hidden")), Id=P->GetIntegerField(TEXT("id")), Sprite=P->GetIntegerField(TEXT("sprite"));
				if ((Hidden && Story.Flags.Contains(Hidden)) || !Data->GetObjectField(TEXT("sprites"))->HasField(FString::FromInt(Sprite))) continue;
				const auto* Kept = ValleyPoses.Find(Neighbor*1000+Id);
				const FIntPoint T = Kept ? Kept->Key : Tile(P);
				if (T.X<0 || T.Y<0 || T.X>=Other->GetIntegerField(TEXT("w")) || T.Y>=Other->GetIntegerField(TEXT("h"))) continue;
				FFigure& F = Beyond.AddDefaulted_GetRef(); F.At = F.From = T + Offset;
				F.Facing = Kept ? Kept->Value : P->GetIntegerField(TEXT("facing")); F.Nudge=1+Id%60;
				F.Raise = Other->GetArrayField(TEXT("height"))[T.Y]->AsArray()[T.X]->AsNumber()-Height(F.At);
				Dress(F,Sprite); F.Quad->SetCullDistance(6000);
			}
		}
		UE_LOG(LogRemaster,Display,TEXT("continuous field %s, zone %d, retained %d"), *Stage->GetName(), Zone, int(Continuous));
	}
	TArray<FSoftObjectPath> Next;
	for (const FBeside& N : Beside) ZoneAssets(Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(N.To)), {}, Next);
	BattleAssets(Next);
	Ahead = Next.Num() ? UAssetManager::GetStreamableManager().RequestAsyncLoad(Next) : nullptr;
	ClearTravel(); // so that walking over does not stall
	Heavens.Reset(); if (Zone == 427) for (int i = -1; i < 2; i++) // a painted sky, seen from the lookout
	{
		UStaticMeshComponent* C = Add<UStaticMeshComponent>(Stage); C->SetStaticMesh(Plane); C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/materials/MI_clearing_sky.MI_clearing_sky"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false);
		C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), FVector(6 + i * 224, -60, 26) * TILE, FVector(224, 70, 1))); C->RegisterComponent(); Heavens.Add(C->CreateDynamicMaterialInstance(0));
	}
	CameraHeight = Height(At); Eyes = Bent(FVector2D(At) + 0.5, &Turned); Slope = Steep(); Light();
	if (const FString Name = Dex.Places.FindRef(Zone); bOutside && Name != Known) { Known = Name; Banner = 0; }
	if (bOutside && SeenSeason != SeasonNow()) { SeenSeason = SeasonNow(); SeasonBanner = 0; }
	SpawnWaterTests();
	UE_LOG(LogRemaster, Display, TEXT("zone %d: %d people, at %d,%d, %s"), Zone, People.Num(), At.X, At.Y, *Room.ToString());
}

// ---- the story: what Story.cpp has done in the scene ----

void ARemasterGame::AtOnce(int Number) { FRunner R(*this, true); if (R.Start(Number)) R.Run(0); }

FFigure* ARemasterGame::Who(int Id) { return Id == 255 ? &Hero : People.FindByPredicate([&](const FFigure& F) { return F.Id == Id; }); }

void ARemasterGame::Appear(const FObj& O)
{
	const int Id = O->GetIntegerField(TEXT("id")); const auto* To = Placed.Find(Id); int Look = 0; O->TryGetNumberField(TEXT("look"), Look); const bool bMe = Look == 0x4021 && Zone == 120; /* stands in for the hero */ Appear(Id, bMe ? int(Data->GetIntegerField(TEXT("hero"))) : Look && Story.Vars.FindRef(Look) ? Ours(Story.Vars[Look]) : O->GetIntegerField(TEXT("sprite")), To ? To->Key : Tile(O), To ? To->Value : O->GetIntegerField(TEXT("facing")));
	FFigure* F = Who(Id); if (!F) return;
	if (bMe && F->Look) if (UTexture2D* Skin = AvatarArt(F->Sprite)) F->Look->SetTextureParameterValue(TEXT("Tex"), Skin); // in what the player chose
	F->bScenePerson = true;
	for (const auto& W : O->GetArrayField(TEXT("ways"))) F->Ways.Add((int)W->AsNumber());
	const auto& Area = O->GetArrayField(TEXT("area")); F->Area = { (int)Area[0]->AsNumber(), (int)Area[1]->AsNumber() }; F->bWalks = O->GetBoolField(TEXT("walks")); F->Sight = O->GetIntegerField(TEXT("sight")); F->Script = O->GetIntegerField(TEXT("script")); if (!To && O->HasField(TEXT("over")) && Bridges.Contains(F->At)) { F->Known = F->At; F->bOver = true; } // stands on Village Bridge, not below it
}

void ARemasterGame::Appear(int Id)
{
	for (const auto& V : Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Zone))->GetArrayField(TEXT("people"))) if (V->AsObject()->GetIntegerField(TEXT("id")) == Id) return Appear(V->AsObject());
}

void ARemasterGame::Appear(int Id, int Sprite, FIntPoint At, int Facing)
{
	if ((Sprite < 8195 || Sprite > 8197) && Sprite != STONE && !Data->GetObjectField(TEXT("sprites"))->HasField(FString::FromInt(Sprite))) { UE_LOG(LogRemaster, Error, TEXT("no pictures of person %d"), Sprite); return; }
	Vanish(Id); FFigure& F = People.AddDefaulted_GetRef(); F.Id = Id; F.Nudge = 1 + Id % 60; F.Start = F.At = F.From = At; F.Facing = F.Home = Facing;
	if (Id == 254) F.Script = Story.Friend.Script;
	Dress(F, Sprite);
}

void ARemasterGame::Vanish(int Id)
{
	const int i = People.IndexOfByPredicate([&](const FFigure& F) { return F.Id == Id; }); if (i == INDEX_NONE) return;
	People[i].Quad->DestroyComponent(); if (People[i].Reflect) People[i].Reflect->DestroyComponent(); People.RemoveAt(i);
}

void ARemasterGame::Route(FFigure& F, FIntPoint To, int Frames, bool bAcrossFirst)
{
	const int Speeds[] = { 32, 16, 8, 4, 2 }; int Pace = 2; for (int i = 0; i < 5; i++) if (Speeds[i] == Frames) Pace = i;
	const FIntPoint Way = To - F.At; const TPair<int, int> Across(4 + Pace * 4 + (Way.X < 0 ? WEST : EAST), FMath::Abs(Way.X)), Along(4 + Pace * 4 + (Way.Y < 0 ? NORTH : SOUTH), FMath::Abs(Way.Y));
	for (const auto& Q : { bAcrossFirst ? Across : Along, bAcrossFirst ? Along : Across }) if (Q.Value) F.Queue.Add(Q);
}

void ARemasterGame::Follow(FIntPoint To)
{
	BuddyTo(To); FFigure* F = Who(254); if (!F || F->At == To) return;
	F->Quad->SetVisibility(true); const FIntPoint Way = To - F->At; F->Facing = F->Home = Way.X < 0 ? WEST : Way.X > 0 ? EAST : Way.Y < 0 ? NORTH : SOUTH; F->From = F->At; F->At = To; F->Speed = Hero.Speed; F->Moving = Hero.Moving;
}

// The ROM's movement codes: include/constants/movements.h of github.com/fuddlesworth/pokebw2, but the ROM hops eight ways and not six, so that from 52 on its codes are two higher than written there
void ARemasterGame::Act(FFigure& F, float Seconds)
{
	F.BubbleLeft -= Seconds; Land(F, Seconds); float Over = 0;
	if (F.Moving > 0) { F.Moving -= Seconds * F.Speed; if (F.Moving > 0) return Pose(F, F.Speed > 5); Over = F.Moving; F.Moving = 0; F.From = F.At; F.Steps++; Tread(F); }
	if (F.Pause > 0) { F.Pause -= Seconds; if (F.Pause > 0) return Pose(F, false); F.Pause = 0; }
	while (F.Queue.Num() && F.Moving <= 0 && F.Pause <= 0)
	{
		int C = F.Queue[0].Key; if (--F.Queue[0].Value <= 0) F.Queue.RemoveAt(0);
		const int Hops = C >= 44 && C < 52 ? C - 44 : -1; if (C > 51) C -= 2;
		const auto Turn = [&](int Way) { if (!F.bLocked) F.Facing = F.Home = Way; };
		const auto Walk = [&](int Way, int Frames, int Tiles = 1)
		{
			F.From = F.At; F.At += STEP[Way] * Tiles; F.Speed = 30.f / Frames; F.Moving = FMath::Max(1 + Over, 0.01f); Over = 0;
			if (F.Id == 255) { if (Story.Friend.bOn && Story.Friend.bMoves) Follow(F.From); else BuddyTo(F.From); }
		};
		const auto Jump = [&](int Frames) { F.Hop = F.HopFor = Frames / 30.f; };
		const auto Mark = [&](TCHAR What) { F.Bubble = What; F.BubbleLeft = F.Pause = 0.8f; };
		const int Beats[] = { 32, 16, 8, 4, 2 }; const auto In = [&](int First, int Last) { return C >= First && C <= Last; };
		// stepping one way while looking another, in the ROM's order
		const int Looks[3][4] = { { WEST, EAST, SOUTH, NORTH }, { EAST, WEST, NORTH, SOUTH }, { SOUTH, NORTH, EAST, WEST } }; const auto Side = [&](int First, int Frames) { const int i = C - First; Turn(Looks[i / 4 % 3][i % 4]); Walk(i % 4, Frames); };
		if (Hops >= 0) { Turn(Hops % 4); const int T = Hops < 4 ? 16 : 8; Jump(T); F.Pause = T / 30.f; }
		else if (In(0, 3)) Turn(C);
		else if (In(4, 23)) { Turn((C - 4) % 4); Walk((C - 4) % 4, Beats[(C - 4) / 4]); }
		else if (In(24, 43)) { Turn((C - 24) % 4); F.Pause = Beats[(C - 24) / 4] / 30.f; }
		else if (In(50, 53)) { Turn(C - 50); Jump(8); Walk(C - 50, 8); }
		else if (In(54, 57)) { Turn(C - 54); Jump(16); Walk(C - 54, 16, 2); }
		else if (In(58, 64)) { const int T[] = { 1, 2, 4, 8, 15, 16, 32 }; F.Pause = T[C - 58] / 30.f; }
		else if (C == 67 || C == 68) F.Quad->SetVisibility(C == 68);
		else if (C == 69 || C == 70) F.bLocked = C == 69;
		else if (C == 71 || C == 72) F.bStill = C == 71;
		else if (C == 73 || C == 99 || C == 101 || C == 151 || C == 187) Mark('!');
		else if (In(74, 89)) { const int T[] = { 6, 3, 1, 4 }; Turn((C - 74) % 4); Walk((C - 74) % 4, T[(C - 74) / 4]); }
		else if (In(94, 97)) { Turn(C - 94); Walk(C - 94, 7); }
		else if (In(103, 114)) Side(103, 8);
		else if (In(119, 130)) Side(119, 4);
		else if (In(131, 142)) { Jump(8); Side(131, 8); }
		else if (In(153, 156)) { Turn(C - 153); Walk(C - 153, 16); }
		else if (C == 157) Mark('?');
		else if (C == 158) Mark(0x266A);
		else if (C == 159) Mark(0x2026);
		else if (C == 160) F.Pause = 8 / 30.f;
		else if (In(161, 164)) { Turn(C - 161); Walk(C - 161, 6); }
		else if (In(165, 168)) { Turn(C - 165); Walk(C - 165, 12); }
		else if (C == 182 || C == 183) { Puff(Base + Place(F), 60); F.Pause = 0.5f; } // the Shadow Triad comes, and goes
	}
	Pose(F, F.Moving > 0 && F.Speed > 5);
}

void ARemasterGame::Ask(const TArray<FString>& What, const TArray<int>& Answers, int First, int IfCancelled)
{
	Hints.Reset(); Rows = What; Values = Answers; Row = FMath::Clamp(First, 0, What.Num() - 1); OnCancel = IfCancelled; MenuOpen = 0;
}

bool ARemasterGame::Stepped()
{
	for (const FTrigger& T : Triggers) if ((Zone != 255 || Hero.bOver) && OnHead(T) && Hero.At.X >= T.X && Hero.At.X < T.X + T.W && Hero.At.Y >= T.Z && Hero.At.Y < T.Z + T.H && Story.Vars.FindRef(T.Var) == T.Value) return Begin(T.Script);
	return Blown();
}

bool ARemasterGame::Seen() // by a trainer who has not been beaten: they come over, and then their script runs
{
	if (!Story.Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; })) return false; if (SeenByTwo()) return true;
	for (FFigure& F : People)
	{
		const int Far = F.Script < 5000 ? Sees(F) : 0; if (!Far || (Dex.Trainers.IsValidIndex(F.Script - 3000) && Dex.Trainers[F.Script - 3000].bTwo)) continue; // a pair: SeenByTwo
		F.Home = F.Facing; F.Queue.Add({ 75, 1 }); if (Far > 1) F.Queue.Add({ 8 + F.Facing, Far - 1 }); // the mark, then their steps
		Spotter = F.Id; Hero.Moving = Held = 0; Hero.From = Hero.At; Pose(Hero, false); UE_LOG(LogRemaster, Display, TEXT("seen by trainer %d from %d tiles"), F.Script - 3000, Far); return true;
	}
	return false;
}

bool ARemasterGame::Waits() // scripts that start as soon as a variable has a value; each once in a visit
{
	if (Strung >= 0 || Landing) return Slide();
	if (Rides() || Blown()) return true;
	for (int i = 0; i < Waiting.Num(); i++) if (Story.Vars.FindRef(Waiting[i].Var) == Waiting[i].Value) { const int Number = Waiting[i].Script; Waiting.RemoveAt(i); return Begin(Number); }
	return false;
}

TArray<TPair<FVector, TCHAR>> ARemasterGame::Bubbles() const
{
	TArray<TPair<FVector, TCHAR>> R; const auto Look = [&](const FFigure& F) { if (F.BubbleLeft > 0) R.Add({ Base + Place(F) + FVector(0, 0, F.Size.Y * TILE * 1.35f), F.Bubble }); };
	if (Stage) { Look(Hero); for (const FFigure& F : People) Look(F); }
	return R;
}

// ---- the light of the hour ----

void ARemasterGame::Lamp(USceneComponent* On, FVector At) // At: in tiles
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(Stage); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(On); L->SetRelativeLocation(At * TILE);
	L->SetIntensityUnits(ELightUnits::Unitless); L->SetAttenuationRadius(5.5f * TILE); L->SetLightColor(FLinearColor(1, 0.66f, 0.32f)); L->SetCastShadows(false); L->RegisterComponent(); Lamps.Add(L);
}

struct FHour { float At; FLinearColor Sun; float Power; FLinearColor Sky; float SkyPower; };
static const FHour* HoursFor(int Season)
{
	static const FHour Curve[4][8] = {
		{ { 0, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 5, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 6.5f, { 1, 0.70f, 0.55f }, 1.7f, { 0.80f, 0.78f, 1 }, 1.7f }, { 9, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 16.5f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 18.5f, { 1, 0.50f, 0.24f }, 2.6f, { 0.72f, 0.62f, 1 }, 1.4f }, { 20, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 24, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f } }, // spring
		{ { 0, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 4, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 5.5f, { 1, 0.70f, 0.55f }, 1.7f, { 0.80f, 0.78f, 1 }, 1.7f }, { 8, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 18.5f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 20, { 1, 0.50f, 0.24f }, 2.6f, { 0.72f, 0.62f, 1 }, 1.4f }, { 21, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 24, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f } }, // summer
		{ { 0, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 6, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 7.5f, { 1, 0.70f, 0.55f }, 1.7f, { 0.80f, 0.78f, 1 }, 1.7f }, { 9.5f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 16.5f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 18.5f, { 1, 0.50f, 0.24f }, 2.6f, { 0.72f, 0.62f, 1 }, 1.4f }, { 20, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 24, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f } }, // autumn
		{ { 0, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 7, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 8.5f, { 1, 0.70f, 0.55f }, 1.7f, { 0.80f, 0.78f, 1 }, 1.7f }, { 10.5f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 16.0f, { 1, 0.93f, 0.8f }, 2.6f, { 1, 1, 1 }, 1.6f }, { 17.8f, { 1, 0.50f, 0.24f }, 2.6f, { 0.72f, 0.62f, 1 }, 1.4f }, { 19, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f }, { 24, { 0.42f, 0.58f, 1 }, 0.75f, { 0.30f, 0.48f, 1 }, 2.2f } }, // winter
	};
	return Curve[Season];
}

int DebugSeason = 0, DebugTime = 0;
int SeasonNow() { if (DebugSeason) return DebugSeason - 1; static int Set = -1; static const bool bSet = FParse::Value(FCommandLine::Get(), TEXT("-Season="), Set); return bSet ? FMath::Clamp(Set, 0, 3) : (FDateTime::Now().GetMonth() - 1) % 4; }
extern float FilmHour; float HourNow() { if (FilmHour >= 0) return FilmHour; if (DebugTime) { static const float Times[4][4] = { { 6.5f, 12, 17.8f, 23 }, { 5.5f, 12, 19.8f, 23 }, { 7.5f, 12, 17.8f, 23 }, { 8.5f, 12, 17.6f, 23 } }; return Times[SeasonNow()][DebugTime - 1]; } static float Set = -1; static const bool bSet = FParse::Value(FCommandLine::Get(), TEXT("-Hour="), Set); const FDateTime Now = FDateTime::Now(); return bSet ? Set : Now.GetHour() + Now.GetMinute() / 60.f; } // -Hour: for tests

void ARemasterGame::Daylight()
{
	if (Fight && !Above) return;
	const AActor* On = Day && !Field ? Day : ToRawPtr(Stage); auto* Sun = On->FindComponentByClass<UDirectionalLightComponent>(); auto* Sky = On->FindComponentByClass<USkyLightComponent>(); const int Season = SeasonNow(); const FHour* Hours = HoursFor(Season); const float At = LitFor = HourNow(); int i = 0; while (Hours[i + 1].At < At) i++;
	const FHour &A = Hours[i], &B = Hours[i + 1]; const float Part = (At - A.At) / (B.At - A.At), Power = FMath::Lerp(A.Power, B.Power, Part), Dark = 1 - FMath::SmoothStep(0.75f, 2.4f, Power);
	Sun->SetLightColor(FMath::Lerp(A.Sun, B.Sun, Part)); Sky->SetLightColor(FMath::Lerp(A.Sky, B.Sky, Part)); WeatherLight(On, Power * (1.25f + 0.10f * Dark) * SunScale, FMath::Lerp(A.SkyPower, B.SkyPower, Part) * (1.45f + 0.35f * Dark) * SkyScale * (LooksDown && !Field ? 1.7f + 0.9f * Dark : 1)); // a night one can still find the way in
	TArray<UMaterialInstanceDynamic*> Painted = Heavens; if (Above) Painted.Add(Above);
	const float Rain = WeatherMix[(int)EWeather::Rain], Fog = WeatherMix[(int)EWeather::Fog], Snow = WeatherMix[(int)EWeather::Snow], Sand = WeatherMix[(int)EWeather::Sand];
	const float Overcast = FMath::Clamp(Rain + Fog + Snow + Sand * 0.78f, 0.f, 1.f);
	const TCHAR* WeatherSky = Fog >= Rain && Fog >= Snow && Fog >= Sand ? TEXT("fog") : Snow >= Rain && Snow >= Sand ? TEXT("snow") : Sand >= Rain ? TEXT("fog") : TEXT("rain");
	static const float SkyOff[4][4] = { { 5.7f, 7.5f, 17.5f, 19.3f }, { 4.7f, 6.7f, 19.2f, 20.5f }, { 6.7f, 8.5f, 17.5f, 19.3f }, { 7.7f, 9.5f, 16.9f, 18.4f } };
	const TCHAR* Which = At < SkyOff[Season][0] || At >= SkyOff[Season][3] ? TEXT("night") : At < SkyOff[Season][1] || At >= SkyOff[Season][2] ? TEXT("dusk") : TEXT("sky");
	UTexture* ClearTex = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Boundless/textures/T_clearing_%s.T_clearing_%s"), Which, Which));
	UTexture* OverTex = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Boundless/textures/T_clearing_%s_%s.T_clearing_%s_%s"), WeatherSky, Which, WeatherSky, Which));
	for (auto* Air : Painted) { Air->SetTextureParameterValue(TEXT("Tex"), ClearTex); Air->SetTextureParameterValue(TEXT("Overcast"), OverTex); Air->SetScalarParameterValue(TEXT("OvercastMix"), Overcast); }
	for (UPointLightComponent* L : Lamps) { L->SetIntensity(2600 * Dark); L->SetVisibility(Dark > 0.02f); }
	if (auto* Year = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Boundless/hd/MPC_Season.MPC_Season"))) { auto* W = GetWorld()->GetParameterCollectionInstance(Year); W->SetScalarParameterValue(TEXT("Evening"), Dark); W->SetScalarParameterValue(TEXT("Snow"), Season == 3 ? 1 : 0); } // windows light up, snow lies
}

int CallRoom(int Zone, bool bOutside, const FDex& Dex); // BattleScreen.cpp
void ARemasterGame::Light()
{
	if (auto* Year = bOutside ? nullptr : LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Boundless/hd/MPC_Season.MPC_Season"))) GetWorld()->GetParameterCollectionInstance(Year)->SetScalarParameterValue(TEXT("Snow"), 0); // no snow in a room
	const bool bKept = bOutside && !Field && Day; AActor* On = Stage;
	if (bOutside && !Field && !Day) { On = Day = GetWorld()->SpawnActor<AActor>(); Day->SetRootComponent(NewObject<USceneComponent>(Day, TEXT("Root"))); Day->GetRootComponent()->RegisterComponent(); }
	UDirectionalLightComponent* Sun = bKept ? nullptr : Add<UDirectionalLightComponent>(On); USkyLightComponent* Sky = bKept ? nullptr : Add<USkyLightComponent>(On);
	FPostProcessSettings& P = Camera->PostProcessSettings; P = FPostProcessSettings();
	if (bKept) Daylight();
	else if (bOutside)
	{
		Sun->SetRelativeRotation(FRotator(-43, -58, 0)); Sun->SetAtmosphereSunLight(true); // low enough for long shadows
		Sun->DynamicShadowDistanceMovableLight = 9000; Sun->LightSourceAngle = 0.8f; Sun->SetLightFunctionMaterial(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_Clouds.M_Clouds"))); Sun->RegisterComponent();
		Add<USkyAtmosphereComponent>(On)->RegisterComponent();
		Sky->bRealTimeCapture = true; Sky->RegisterComponent();
		UExponentialHeightFogComponent* Fog = Add<UExponentialHeightFogComponent>(On); Fog->SetFogDensity(0.012f); Fog->SetStartDistance(3200); Fog->SetFogMaxOpacity(0.85f); Fog->RegisterComponent(); SunScale = SkyScale = 1; Daylight();
	}
	else
	{
		Sun->SetRelativeRotation(FRotator(-56, -52, 0)); Sun->SetIntensity(Zone == 29 ? 1.3f : Zone == 97 ? 0.7f : 1.9f); Sun->SetLightColor(FLinearColor(1, 0.90f, 0.72f)); Sun->LightSourceAngle = 3; Sun->RegisterComponent();
		if (LooksDown || Zone == 97 || Zone == 121) { auto* Fill = Add<UDirectionalLightComponent>(Stage); Fill->SetRelativeRotation(FRotator(-35, -110, 0)); Fill->SetIntensity(Zone == 29 ? 0.2f : Zone == 97 ? 0.35f : Zone == 121 ? 1.8f : 0.9f); Fill->SetLightColor(FLinearColor(0.85f, 0.92f, 1)); Fill->SetCastShadows(false); Fill->RegisterComponent(); } // halls and sewers whose own walls would keep them black
		UPointLightComponent* Lamp = Add<UPointLightComponent>(Stage); Lamp->SetRelativeLocation(FVector(7, 12, 6) * TILE); Lamp->SetIntensityUnits(ELightUnits::Unitless);
		Lamp->SetIntensity(Zone == 97 ? 0 : 12000); Lamp->SetAttenuationRadius(1800); Lamp->SetLightColor(FLinearColor(1, 0.9f, 0.75f)); Lamp->SetCastShadows(false); Lamp->RegisterComponent();
		UStaticMeshComponent* Floor = Add<UStaticMeshComponent>(Stage); Floor->SetStaticMesh(Plane); Floor->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_Around.M_Around")));
		Floor->SetRelativeLocation(FVector(Room.GetCenter(), FMath::Min(-400., Stage->GetComponentsBoundingBox(true).Min.Z - 100))); Floor->SetRelativeScale3D(FVector(100, 100, 1)); Floor->SetCastShadow(false); Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision); Floor->SetVisibility(CallRoom(Zone, false, Dex) != 1); /* a cave's rock ends in plain black */ Floor->RegisterComponent();
	}
	P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 2.2f;
	P.bOverride_BloomIntensity = true; P.BloomIntensity = 0.5f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = bOutside ? 0.32f : 0.6f;
	if (LooksDown && !Field) { P.bOverride_LumenSkylightLeaking = true; P.LumenSkylightLeaking = 0.6f; } // Castelia's streets are so deep that no sky would reach their shade
	P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f; // the pixel art keeps its own colours
}

void ARemasterGame::Dress(FFigure& F, int Sprite)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(DressFieldActor);
	if (Sprite == STONE) return DressStone(F);
	if (Sprite >= 8195 && Sprite <= 8197)
	{
		F.Sprite = Sprite; F.Frames = 1; F.Size = FVector2D(1, 1);
		F.Quad = Add<UStaticMeshComponent>(Stage); F.Quad->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("boulder"))));
		F.Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision); F.Quad->bCastShadowAsTwoSided = true;
		F.Quad->SetRelativeScale3D(FVector(0.55f)); F.Quad->RegisterComponent(); Pose(F, false); return;
	}
	const FObj O = Data->GetObjectField(TEXT("sprites"))->GetObjectField(FString::FromInt(Sprite)); const auto& Size = O->GetArrayField(TEXT("size"));
	F.Sprite = Sprite; F.Frames = O->GetIntegerField(TEXT("frames")); F.Size = FVector2D(Size[0]->AsNumber(), Size[1]->AsNumber()) / 16;
	F.Quad = Add<UStaticMeshComponent>(Stage); F.Quad->SetStaticMesh(Plane); F.Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision); F.Quad->bCastShadowAsTwoSided = true;
	const FString Name = FString::Printf(TEXT("MI_sprite_%d"), Sprite);
	F.Look = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/%s.%s"), *Name, *Name)), F.Quad);
	if (&F == &Hero) if (UTexture2D* Skin = AvatarArt(Sprite)) F.Look->SetTextureParameterValue(TEXT("Tex"), Skin);
	F.Quad->SetMaterial(0, F.Look); F.Quad->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).Rotator());
	// upright, and as much taller as the tilted camera flattens it: its pixels come out square
	F.Quad->SetRelativeScale3D(FVector(F.Size.X, F.Size.Y / FMath::Cos(FMath::DegreesToRadians(Slope)), 1)); F.Quad->RegisterComponent(); Pose(F, false);
}

void ARemasterGame::Pose(FFigure& F, bool bRunning)
{
	if (!F.Look) { if (F.Quad) F.Quad->SetRelativeLocation(Place(F)); return; }
	const bool bStep = F.Moving > 0.5f && !F.bStill, bOther = F.Steps & 1; bool bFlip = false; int Frame;
	if (F.Hop > 0 && F.Frames == 16) Frame = 12 + F.Facing;
	else if (bFishing && &F == &Hero && F.Frames == 12 && F.Size.X > 3)
	{
		const int Cast = Fish.Phase == EFishPhase::Cast ? FMath::Clamp(int((0.45f - Fish.Timer) / 0.15f), 0, 2) : Fish.Phase == EFishPhase::Bite ? 3 : 2;
		Frame = (F.Facing == EAST ? WEST : F.Facing) * 4 + Cast; bFlip = F.Facing == EAST;
	}
	else if (F.Frames == 4) { Frame = F.Facing == EAST ? WEST : F.Facing; bFlip = F.Facing == EAST; }
	else if (F.Frames < 7) Frame = 0; // a ball on the ground, a tree to cut: one picture
	else if (F.Frames >= 12) Frame = F.Facing * 3 + (bStep ? 1 + bOther : 0) + (bRunning && F.Frames >= 24 ? 12 : 0);
	else // seven pictures: right is left turned round, and the other foot is the same one turned round
	{
		Frame = F.Facing < WEST ? F.Facing * 2 + bStep : 4 + (bStep ? 1 + bOther : 0);
		bFlip = F.Facing == EAST || (F.Facing < WEST && bStep && bOther);
	}
	F.Look->SetScalarParameterValue(TEXT("Frame"), Frame); F.Look->SetScalarParameterValue(TEXT("Flip"), bFlip);
	Stand(F);
}

float ARemasterGame::Height(FIntPoint T) const { return Heights[FMath::Clamp(T.Y, 0, Depth - 1)][FMath::Clamp(T.X, 0, Width - 1)]; } // past the edge, as at the edge

FVector ARemasterGame::Place(const FFigure& F) const
{
	if (Seat && &F == &Hero) return *Seat; if (F.Borne) return *F.Borne;
	const float Back = FMath::Clamp(F.Moving, 0.f, 1.f), Here = Floor(F).Value, There = Floor(F.From, F.bWasOver).Value; const FVector2D P = FVector2D(F.At) + FVector2D(F.From - F.At) * Back; float Z = FMath::Lerp(Here, There, Back);
	if (F.Hop > 0) // thrown up and falling: over the edge first, and only then down
	{
		const float T = 1 - F.Hop / F.HopFor, Down = There - Here, Rise = 0.4f + 0.15f * FVector2D(F.At - F.From).Size() + 0.25f * FMath::Abs(Down) + FMath::Max(0.f, -Down), Pull = FMath::Square(FMath::Sqrt(2 * Rise) + FMath::Sqrt(2 * (Rise + Down)));
		Z = There + FMath::Sqrt(2 * Rise * Pull) * T - Pull * T * T / 2;
	}
	return FVector(Bent(P + 0.5), Z + F.Raise) * TILE;
}

// ---- where one way goes over another ----

constexpr float STAIR = 1.05f; // stairs rise by 1 a tile; more is a wall

void ARemasterGame::ReadOver()
{
	Bridges.Reset(); const TArray<TSharedPtr<FJsonValue>>* Here = nullptr; if (!Crossings || !Crossings->TryGetArrayField(FString::FromInt(Zone), Here)) return;
	for (const auto& V : *Here) { const auto& T = V->AsArray(); Bridges.Add({ int(T[0]->AsNumber()), int(T[1]->AsNumber()) }, { T[2]->AsString()[0], float(T[3]->AsNumber()) }); }
}

TPair<TCHAR, float> ARemasterGame::Floor(FIntPoint T, bool bOver) const { const auto* High = bOver ? Bridges.Find(T) : nullptr; return High ? *High : TPair<TCHAR, float>(Ground(T), Height(T)); }

void ARemasterGame::Settle(FFigure& F) // on the floor nearest to the one it comes from
{
	if (F.Known == F.At) return;
	const bool bNew = F.Known.X == MIN_int32; const float Z = !bNew ? Floor(F.Known, F.bOver).Value : &F == &Buddy ? Floor(Hero).Value : 0; F.bWasOver = !bNew && F.From == F.Known && F.bOver; F.Known = F.At;
	const auto* High = Bridges.Find(F.At); const TCHAR Low = Ground(F.At); if (!High) { F.bOver = false; return; }
	F.bOver = !Open(Low) && Low != '~' ? true : bNew && &F != &Buddy ? &F == &Hero && (bSurfing ? High->Key == '~' : Zone == 255 || Aloft()) : FMath::Abs(High->Value - Z) < FMath::Abs(Height(F.At) - Z);
}

int ARemasterGame::Reach(const TPair<TCHAR, float>& From, FIntPoint To, bool bWater) const // onto which floor one step leads: 0 the ground, 1 the other one, -1 none, as it is taken, a wall or too high
{
	const auto Near = [&](float Z) { return FMath::Abs(Z - From.Value) < STAIR || !(Open(From.Key) || From.Key == '~'); }; const auto Fits = [&](TCHAR On) { return bWater ? On == '~' : Open(On); }; // out of a wall or a doorway anywhere
	const auto* High = Bridges.Find(To); const int R = Fits(Ground(To)) && (bWater || Near(Height(To))) ? 0 : High && Fits(High->Key) && Near(High->Value) ? 1 : -1; if (R < 0) return R;
	const float Z = Floor(To, R > 0).Value; const auto Taken = [&](const FFigure& F) { return F.At == To && F.Id != 254 && FMath::Abs(Floor(F).Value - Z) < STAIR; };
	return People.ContainsByPredicate(Taken) || (bRush && Beyond.ContainsByPredicate(Taken)) ? -1 : R;
}

bool ARemasterGame::OpenBeyond(FIntPoint T) const // in the next zone, which is walked into without a door
{
	const FBeside* B = Beside.FindByPredicate([&](const FBeside& Q) { return T.X >= Q.X && T.X < Q.X + 32 && T.Y >= Q.Z && T.Y < Q.Z + 32; }); if (!B) return false;
	const FObj There = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(B->To)); const FIntPoint To = T + Origin - FIntPoint(There->GetIntegerField(TEXT("x0")), There->GetIntegerField(TEXT("z0")));
	const auto& Lines = There->GetArrayField(TEXT("blocked")); if (!Lines.IsValidIndex(To.Y)) return false; const FString Line = Lines[To.Y]->AsString(); return Line.IsValidIndex(To.X) && Open(Line[To.X]);
}

bool ARemasterGame::Free(FIntPoint T) const
{
	if (!Open(Ground(T))) return false;
	const auto Here = [&](const FFigure& F) { return F.At == T && F.Id != 254; }; return !People.ContainsByPredicate(Here) && !(bRush && Beyond.ContainsByPredicate(Here));
}

// ---- playing ----

bool ARemasterGame::Down(FName A, FName B, FName C) const
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController(); return P->IsInputKeyDown(A) || P->IsInputKeyDown(B) || (!C.IsNone() && P->IsInputKeyDown(C));
}
bool ARemasterGame::Pressed(FName A, FName B, FName C) const
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController(); return P->WasInputKeyJustPressed(A) || P->WasInputKeyJustPressed(B) || (!C.IsNone() && P->WasInputKeyJustPressed(C));
}
void ARemasterGame::SwapButtons() { bPlayStationLayout = !bPlayStationLayout; WriteOptions(); }
bool ARemasterGame::Confirm() const { return Pressed(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Bottom") : TEXT("Gamepad_FaceButton_Right"), TEXT("Z"), TEXT("Enter")); }
bool ARemasterGame::Cancel() const { return Pressed(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom"), TEXT("X"), TEXT("BackSpace")); }
bool ARemasterGame::Running() const { return Down(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom"), TEXT("X"), TEXT("LeftShift")); }

float ARemasterGame::Pace() const { return bRiding ? 12.f : Running() != AutoRun() && Story.Vars.FindRef(0x40A1) >= 7 ? RUN : WALK; } // from 7 on the player has the Running Shoes

int ARemasterGame::Wanted() const
{
	if (Down(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("W"))) return NORTH;
	if (Down(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("S"))) return SOUTH;
	if (Down(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("A"))) return WEST;
	if (Down(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("D"))) return EAST;
	const APlayerController* P = GetWorld()->GetFirstPlayerController(); const float X = P->GetInputAnalogKeyState(EKeys::Gamepad_LeftX), Y = P->GetInputAnalogKeyState(EKeys::Gamepad_LeftY);
	if (FMath::Max(FMath::Abs(X), FMath::Abs(Y)) < 0.4f) return -1;
	return FMath::Abs(X) > FMath::Abs(Y) ? (X < 0 ? WEST : EAST) : (Y > 0 ? NORTH : SOUTH);
}

FString ARemasterGame::Named(const FString& Text) const
{
	if (!Text.Contains(TEXT("{"))) return Text;
	bool bXbox = false;
	if (const UInputDeviceSubsystem* Devices = UInputDeviceSubsystem::Get())
	{
		const FString Pad = Devices->GetMostRecentlyUsedHardwareDevice(GetWorld()->GetFirstPlayerController()->GetPlatformUserId()).HardwareDeviceIdentifier.ToString();
		bXbox = Pad.Contains(TEXT("XInput")) || Pad.Contains(TEXT("Xbox"));
	}
	const TCHAR* Low = bXbox ? TEXT("A") : TEXT("\u00D7"); const TCHAR* Side = bXbox ? TEXT("B") : TEXT("\u25CB");
	return Text.Replace(TEXT("{btn:A}"), bPlayStationLayout ? Low : Side).Replace(TEXT("{btn:B}"), bPlayStationLayout ? Side : Low)
		.Replace(TEXT("{btn:X}"), bXbox ? TEXT("Y") : TEXT("\u25B3")).Replace(TEXT("{btn:Y}"), bXbox ? TEXT("X") : TEXT("\u25A1"))
		.Replace(TEXT("{btn:L}"), bXbox ? TEXT("LB") : TEXT("L1")).Replace(TEXT("{btn:R}"), bXbox ? TEXT("RB") : TEXT("R1"))
		.Replace(TEXT("{btn:START}"), bXbox ? TEXT("Menu") : TEXT("Options")).Replace(TEXT("{btn:SELECT}"), bXbox ? TEXT("View") : TEXT("Create"));
}

bool ARemasterGame::Choosing() const // a cursor is on the screen
{
	const bool bRead = Pages.Num() && Shown < Letters(Pages[Page]);
	if (Evolving) return (Lesson && !Pages.Num()) || (Rows.Num() && !bRead);
	return !Turning && Going < 0 && (Fight ? Board != EBoard::None && !Pages.Num() : bMenu || (bTitle && bAsked) || (Rows.Num() && !bRead) || (OnShow != EScreen::None && OnShow != EScreen::Save && OnShow != EScreen::Name && !Pages.Num()));
}

void ARemasterGame::Ring(bool bChoosing, bool bReading, bool bOpen, uint32 Was) // the clicks of menus and texts; the rest is as it was before this picture
{
	const bool bMoved = Spot() + Page * 7919 + Pages.Num() != Was, bNow = bMenu || (bTitle && bAsked); // bAsked stays set after the title
	if (bChoosing) { if (Confirm()) Speaker->Play(SE_YES); else if (Cancel() || (bOpen && !bNow)) Speaker->Play(SE_NO); else if (bMoved) Speaker->Play(SE_MOVE); }
	else if (!bOpen && bNow) { Speaker->Play(SE_OPEN); Speaker->Play(SE_YES); } // the ROM's is a soft hiss that starts late, lost under the music: with a click in front
	else if (bReading && bMoved && (Confirm() || Cancel())) Speaker->Play(SE_PAGE);
}

void ARemasterGame::EndPlay(const EEndPlayReason::Type Why)
{
	if (Speaker) Speaker->End();
	if (Speaker) UE_LOG(LogRemaster, Display, TEXT("sound: %.1f seconds played"), double(Speaker->Made) / USpeaker::RATE);
	if (bRecords) FFileHelper::SaveArrayToFile(Recorded, *(FPaths::ProjectDir() / TEXT("pictures/sound.pcm")));
	Super::EndPlay(Why);
}

void ARemasterGame::Say(const TArray<FString>& What) { if (What.Num()) { TalkName.Reset(); Pages = What; Page = 0; Shown = Opened = 0; } }

void ARemasterGame::Talk()
{
	if (TalkBuddy() || TalkFieldMove()) return;
	const FIntPoint T = Hero.At + STEP[Hero.Facing], Behind = T + STEP[Hero.Facing];
	if (Ground(T) == 'P') { Begin(10090); return; } // the PC: a tile, not a person or a sign
	if (const FFigure* F = Who(SWAPPER); F && F->At == T) return AskVersion();
	if (const FFigure* F = Zone == Info.Port.Zone ? Who(Info.Desk) : nullptr; F && F->At == T) return AskDesk();
	for (const FFigure& F : People) if (F.At == T && F.Script && (!Heads || FMath::Abs(Floor(Hero).Value * TILE - Place(F).Z) < TILE)) { Begin(F.Script, F.Id); return; }
	for (const FSign& S : Signs) if (S.At == T) { Begin(S.Script); return; }
	// shortcut: over any blocked tile of a room, where the game asks if it is a counter; if someone ever talks through a wall
	const auto InStall = [&] { TArray<FIntPoint> Room = { Behind }; for (int i = 0; i < Room.Num() && Room.Num() < 9; i++) for (const FIntPoint& S : STEP) if (Open(Ground(Room[i] + S))) Room.AddUnique(Room[i] + S); return Room.Num() < 9; }; // outdoors: only to somebody in a stall, a few tiles closed in all around
	if (!Free(T) && (!bOutside || InStall())) for (const FFigure& F : People) if (F.At == Behind && F.Script) { Begin(F.Script, F.Id); return; }
}

bool ARemasterGame::Enter(FIntPoint T)
{
	if (Climb(T) || BoardCart(T) || RideBelt()) return true;
	for (const FDoor& D : Doors) if (T.X >= D.X && T.X < D.X + D.W && T.Y >= D.Z && T.Y < D.Z + D.H
		&& (D.Way == 1 ? Hero.Facing == SOUTH : D.Way == 2 ? Hero.Facing == NORTH : Hero.Facing >= WEST))
	{
		const FObj* There; if (!Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(D.To), There)) { Say({ TEXT("This way isn't part of the first piece yet.") }); return true; }
		const FObj O = (*There)->GetArrayField(TEXT("doors"))[D.Door]->AsObject(); Arrive = Tile(O) + FIntPoint(O->GetIntegerField(TEXT("w")) / 2, 0);
		const TArray<FString> Walls = Strings(*There, TEXT("blocked")); const int Way = O->GetIntegerField(TEXT("way"));
		const auto Clear = [&](FIntPoint P) { return Walls.IsValidIndex(P.Y) && Walls[P.Y].IsValidIndex(P.X) && Open(Walls[P.Y][P.X]); };
		// out of it the other way than it is gone into; off its tile where that is inside a wall
		ArriveFacing = Way == 1 ? NORTH : Way == 2 ? SOUTH : Clear(Arrive + STEP[WEST]) ? WEST : EAST;
		if (!Clear(Arrive)) Arrive += STEP[ArriveFacing];
		if ((Zone == 444 && D.To == 445) || (Zone == 445 && D.To == 444))
		{
			if (D.To == 445) Arrive.Y = 57;
			const FIntPoint Lane = Arrive + FIntPoint(FMath::Clamp(T.X - D.X - 1, -1, 1), 0);
			if (D.To == 445 || Clear(Lane)) Arrive = Lane;
			const int Steps = Hero.Steps; const float Pitch = Slope, Left = Hero.Moving, EyeHeight = CameraHeight;
			const int Destination = D.To;
			TGuardValue<float> Soft(Blend, 1.5f);
			Load(Destination, Arrive, ArriveFacing);
			Hero.From = Hero.At - STEP[ArriveFacing]; Hero.Steps = Steps;
			Hero.Speed = Pace(); Hero.Moving = FMath::Max(0.01f,1+Left); Slope = Pitch; CameraHeight = EyeHeight;
			Pose(Hero, Hero.Speed > WALK); return true;
		}
		else Speaker->Play(bOutside ? SE_DOOR : SE_DOOR_SHUT);
		Leaves.Reset(); if (D.Way == 2) FindDoor(T, 0); Going = D.To; return true;
	}
	return false;
}

bool ARemasterGame::Cross(FIntPoint T) // over the edge into the next zone, without stopping
{
	const FBeside* B = Beside.FindByPredicate([&](const FBeside& Q) { return T.X >= Q.X && T.X < Q.X + 32 && T.Y >= Q.Z && T.Y < Q.Z + 32; }); if (!B || Open(Ground(T)) || Ground(T) == '~') return false;
	const FObj There = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(B->To)); const TArray<FString> Walls = Strings(There, TEXT("blocked"));
	const FIntPoint To = T + Origin - FIntPoint(There->GetIntegerField(TEXT("x0")), There->GetIntegerField(TEXT("z0"))), Step = T - Hero.At;
	if (!Walls.IsValidIndex(To.Y) || !Walls[To.Y].IsValidIndex(To.X)) return false;
	TCHAR Dst = Walls[To.Y][To.X]; if (bSurfing && Dst != '~') { TGuardValue<int> There2(Zone, B->To); const auto Kept = MoveTemp(Bridges); ReadOver(); if (const auto* Under = Bridges.Find(To)) Dst = Under->Key; Bridges = Kept; } // under a bridge
	if (bSurfing ? Dst != '~' : !Open(Dst)) return false;
	if (!InValley(Zone) || !InValley(B->To)) { WarmTravel(B->To); if (!TravelReady()) return true; }
	const float Left = Hero.Moving, High = CameraHeight, Leans = Slope; const double Began = FPlatformTime::Seconds(); const int Steps = Hero.Steps; const FIntPoint Behind = Buddy.At + Origin; const bool bBehind = BuddyOut(); { TGuardValue<float> Soft(Blend, 2.5f); Load(B->To, To, Hero.Facing); }
	Hero.From = To - Step; Hero.Steps = Steps; Hero.Speed = bSurfing ? 8.f : Pace(); Hero.Moving = FMath::Max(1 + Left, 0.01f); CameraHeight = High; Slope = Leans; if (bBehind) { TickBuddy(0); Buddy.At = Buddy.From = Behind - Origin; BuddyTo(Hero.From); }
	UE_LOG(LogRemaster, Display, TEXT("walked into zone %d in %.0f ms"), Zone, (FPlatformTime::Seconds() - Began) * 1000); return true;
}

bool ARemasterGame::Alight(FIntPoint T) // off a pipe, down to the garden under it: the only way in there
{
	const float Fall = Floor(Hero).Value - Height(T); if (bSurfing || !(Hero.bOver || OnBeam(Hero)) || Fall < STAIR || Fall > 2.5f || !Free(T)) return false;
	Hero.From = Hero.At; Hero.At = T; Hero.Speed = 30.f / 16; Hero.Moving = 1; Hero.Hop = Hero.HopFor = 16 / 30.f; Follow(Hero.From); return true;
}

bool ARemasterGame::Leap(FIntPoint T) // down a ledge
{
	const TCHAR Down[] = { 0, 'v', '<', '>' }; const FIntPoint To = T + STEP[Hero.Facing]; if (bSurfing || Ground(T) != Down[Hero.Facing] || !Free(To)) return false;
	Hero.From = Hero.At; Hero.At = To; Hero.Speed = 30.f / 16; Hero.Moving = 1; Hero.Hop = Hero.HopFor = 16 / 30.f; Follow(T); return true;
}

void ARemasterGame::Walk(float Seconds)
{
	WarmNearby(); Land(Hero, Seconds);
	if (Hero.Moving > 0)
	{
		Hero.Moving -= Seconds * Hero.Speed;
		if (Hero.Moving > 0) return Pose(Hero, Hero.Speed > WALK);
		Hero.Steps++; Stroll(); Tread(Hero);
		bHatchStep = !Hatches.IsEmpty(); // finish the hatch before tile scripts can change the party
		const bool bInterrupted = !bHatchStep && (Stepped() || Seen() || NavStep() || StirStep() || Rustle()); StepRepel(); if (bInterrupted || bRepelExpired || bHatchStep) { Hero.Moving = Held = 0; Hero.From = Hero.At; return Pose(Hero, false); } // what is left over goes into the next step, so that a run stays even
	}
	const int Way = Flying.Num() ? -1 : Wanted(); // one waits till a pushed stone has arrived
	if (Way < 0) { Hero.Moving = Held = 0; return Pose(Hero, false); }
	if (Way != Hero.Facing && Held == 0) { Hero.Facing = Way; Held = KINDA_SMALL_NUMBER; Hero.Moving = 0; return Pose(Hero, false); }
	Hero.Facing = Way; if (Held < TURN && Hero.Moving == 0) { Held += Seconds; return Pose(Hero, false); }
	const FIntPoint To = Hero.At + STEP[Way];
	const auto On = Floor(Hero); const bool bGoes = Reach(On, To) >= 0;
	if (bSurfing && Reach(On, To, true) >= 0) { Hero.From = Hero.At; Hero.At = To; Hero.Speed = 8.f; Hero.Moving = FMath::Max(1 + Hero.Moving, 0.01f); Follow(Hero.From); }
	else if (bSurfing && bGoes) { DismountSurf(To); }
	else if (!bSurfing && bGoes) { Hero.From = Hero.At; Hero.At = To; Hero.Speed = Pace(); Hero.Moving = FMath::Max(1 + Hero.Moving, 0.01f); Follow(Hero.From); }
	else if (!bSurfing && (TryPushBoulder(To, Way) || TryPushStone(To, Way))) {}
	else if (Cross(To) || Leap(To) || Alight(To)) {}
	else { Hero.Moving = 0; if (!Enter(To) && !Enter(Hero.At) && (Bumped -= Seconds) <= 0) { Speaker->Play(SE_BUMP); Bumped = 0.5f; } }
	Pose(Hero, Hero.Moving > 0 && Hero.Speed > WALK);
}

void ARemasterGame::Live(FFigure& F, float Seconds, bool bFree)
{
	if (F.Queue.Num()) return Act(F, Seconds); // a way the story has given them, to its end
	if (F.Moving > 0) { F.Moving -= Seconds * F.Speed; if (F.Moving <= 0) { F.Moving = 0; F.From = F.At; F.Steps++; Tread(F); } return Pose(F, false); }
	if (!bFree || F.Id == 254 || !F.Ways.Num() || (F.Wait -= Seconds) > 0) return;
	F.Wait = FMath::RandRange(1, 4) * 16 / 30.f; F.Facing = F.Home = F.Ways[FMath::RandHelper(F.Ways.Num())];
	const FIntPoint To = F.At + STEP[F.Facing], Away = To - F.Start;
	if (F.bWalks && FMath::Abs(Away.X) <= F.Area.X && FMath::Abs(Away.Y) <= F.Area.Y && Reach(Floor(F), To) >= 0 && Hero.At != To && (!BuddyOut() || Buddy.At != To) && (Hero.Moving <= 0 || Hero.From != To)) { F.From = F.At; F.At = To; F.Speed = WALK; F.Moving = 1; }
	Pose(F, false);
}

void ARemasterGame::Land(FFigure& F, float Seconds) // the time of a jump, and the dust at its end
{
	if (F.Hop <= 0 || (F.Hop -= Seconds) > 0) return;
	const float Fell = Height(F.From) - Height(F.At); F.Hop = 0; if (Fell < 0.5f && FMath::Max(FMath::Abs(F.At.X - F.From.X), FMath::Abs(F.At.Y - F.From.Y)) < 2) return;
	Puff(Base + FVector(Bent(FVector2D(F.At) + 0.5), Height(F.At) + 0.05f) * TILE, Fell > 2 ? 60 : 32); if (Fell > 2) { Jolt = 1; Speaker->Play(SE_BUMP); }
}

float ARemasterGame::Steep() const // how far down the camera looks
{
	if (bAway && (Runway || Gale || Heads) && FilmTilt) return FilmTilt; if (const float Low = HeadTilt()) return Low;
	if (LooksDown) return LooksDown;
	if (!bOutside) return ROOM_PITCH;
	return Zone == 427 && Hero.At.X < 8 && Hero.At.Y < 20 ? FMath::Lerp(VISTA, PITCH, FMath::SmoothStep(11.f, 19.f, float(Eyes.Y))) : PITCH; // Aspertia's lookout: up the stairs the land comes into view
}

void ARemasterGame::Straighten(FVector Lens) // the higher end of a figure is nearer to the camera: moved so much inwards that it stays above the feet
{
	const FRotator Turn(-Slope, -90 + Turned, 0); const FQuat Round = FRotator(0, Turned, 0).Quaternion();
	const auto Set = [&](FFigure& F)
	{
		if (!F.Look) return;
		if (const float High = F.Size.Y / FMath::Cos(FMath::DegreesToRadians(Slope)); Bends.Num() || Views.Num() || FMath::Abs(High - F.Quad->GetRelativeScale3D().Y) > 0.001f) { F.Quad->SetRelativeScale3D(FVector(F.Size.X, High, 1)); Stand(F); }
		const FVector From = Place(F) - Lens; const float Tall = F.Quad->GetRelativeScale3D().Y * TILE;
		F.Look->SetScalarParameterValue(TEXT("Lean"), -Round.UnrotateVector(From).X * Tall * FMath::Sin(FMath::DegreesToRadians(Slope)) / (From | Turn.Vector()));
	};
	Set(Hero); if (Buddy.Quad && Walker) Set(Buddy); for (FFigure& F : People) Set(F); for (FFigure& F : Beyond) Set(F); for (FFigure& F : Flock) Set(F);
}

void ARemasterGame::Look(float Seconds)
{
	ON_SCOPE_EXIT { FilmLook(Seconds); };
	GNearClippingPlane = 10;
	if (Staging) return Staging->Look(Seconds);
	if (Fight) return Aim();
	if (AimEvolve()) return;
	if (bTitle) return AimTitle(Seconds);
	FVector At = Place(Hero); const FVector2D Goal = bAway ? Watched : FVector2D(At) / TILE;
	const float High = bAway ? WatchedHigh : At.Z / TILE;
	if (WatchFor > 0) { const float Part = FMath::Min(1.f, Seconds / WatchFor); Eyes = FMath::Lerp(Eyes, Goal, Part); CameraHeight = FMath::Lerp(CameraHeight, High, Part); WatchFor -= Seconds; } else Eyes = bAway || !Runner.On() ? Goal : FMath::Vector2DInterpTo(Eyes, Goal, Seconds, 8);
	At.X = Eyes.X * TILE; At.Y = Eyes.Y * TILE; if (WatchFor <= 0) CameraHeight = FMath::FInterpTo(CameraHeight, High, Seconds, 8); Slope = FMath::FInterpTo(Slope, Steep(), Seconds, 4); const float Vista = bOutside ? (PITCH - Slope) / (PITCH - VISTA) : 0; At.Z = CameraHeight * TILE + 90 + 190 * Vista;
	if (Bends.Num()) { float To; Bent(FVector2D(Hero.At) + FVector2D(Hero.From - Hero.At) * FMath::Clamp(Hero.Moving, 0.f, 1.f) + 0.5, &To); Turned += FMath::FindDeltaAngleDegrees(Turned, To) * (1 - FMath::Exp(-7 * Seconds)); }
	const FRotator Turn(-Slope, -90 + Turned, 0); const float Usual = bOutside ? DISTANCE * (1 - 0.35f * Vista) : DISTANCE * 0.8f, Away = Closer ? Closer * TILE : Usual, HalfView = FMath::Atan(FMath::Tan(FMath::DegreesToRadians(VIEW / 2)) * Usual / Away); // nearer, but as much to be seen
	FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); const float Aspect = Screen.X / FMath::Max(Screen.Y, 1.);
	if (!bOutside) // a room stays in the middle of the screen, a bigger one than that scrolls up to its walls
	{
		const float Tall = Away * FMath::Tan(HalfView); const FVector2D Half(Tall * Aspect, LooksDown ? Away * FMath::Sin(HalfView) / FMath::Sin(FMath::DegreesToRadians(Slope) + HalfView) : Tall / FMath::Sin(FMath::DegreesToRadians(Slope))); // seen flatly the near edge counts, the far one lies behind the wall
		const auto Within = [](float V, float Low, float High) { return Low > High ? (Low + High) / 2 : FMath::Clamp(V, Low, High); };
		At.X = Within(At.X, Room.Min.X + Half.X - TILE, Room.Max.X - Half.X + TILE); At.Y = Within(At.Y, Room.Min.Y + Half.Y - TILE, Room.Max.Y - Half.Y + TILE);
	}
	if (Closer) GNearClippingPlane = Away - 9.3f * TILE; // the drawbridge's truss and Join Avenue's roof beams stand before whoever walks behind them: they are cut away
	const FVector Lens = At - Turn.Vector() * Away; Camera->SetWorldLocationAndRotation(Base + Lens + FVector(FMath::Sin(Jolt * 40), 0, FMath::Sin(Jolt * 55)) * 14 * Jolt * Jolt, Turn);
	Straighten(Lens);
	// the same height of world on every screen: a wider one only sees more to the sides
	Camera->SetAspectRatio(Aspect); // Unreal takes the angle below as this shape's
	Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(HalfView) * Aspect)));
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Away; Camera->PostProcessSettings.DepthOfFieldSensorWidth = FMath::Lerp(150.f, 25.f, Vista) * Aspect;
	if (HealFx.bOn) FilmHealing();
}

void ARemasterGame::Tick(float Seconds)
{
	TickVersion(); ON_SCOPE_EXIT { EaseOff(); };
	Super::Tick(Seconds); if (Boot >= 0) { Seconds = FMath::Min(Seconds, 0.1f); RunScript(Seconds); return PlayBoot(Seconds); }
	if (!Stage) return;
	TickBuddy(FMath::Min(Seconds, 0.1f));
	if ((bOutside || Fight) && !bTitle && !Staging && FMath::Abs(HourNow() - LitFor) > 0.015f) Daylight(); // once a minute
	Seconds = FMath::Min(Seconds, 0.1f); RunScript(Seconds); if (!bTitle && !Staging && !Evolving) Weather(Seconds); SoundLeft -= Seconds; if (HealFx.bOn) TickHealing(Seconds); if (bRecords) Speaker->OnGeneratePCMAudio(Recorded, FMath::RoundToInt(Seconds * USpeaker::RATE) * 2);
	const bool bChoosing = Choosing(), bReading = Pages.Num() && !Fight && !bChoosing, bOpen = bMenu || (bTitle && bAsked); const uint32 Was = Spot() + Page * 7919 + Pages.Num();
	ON_SCOPE_EXIT { Ring(bChoosing, bReading, bOpen, Was); if (OnShow == EScreen::Party || (Fight && Board == EBoard::Party)) { Camera->PostProcessSettings.DepthOfFieldFocalDistance = 30; Camera->PostProcessSettings.DepthOfFieldSensorWidth = 400; } }; // the game behind the Pokemon screen is out of focus; Look and Frame set both anew at every picture
	MenuOpen = FMath::Clamp(MenuOpen + (bMenu || (bTitle && bAsked) ? Seconds : -Seconds) * 8, 0.f, 1.f);
	if (!Fight) { Drift(Seconds); TickNav(Seconds); TickStir(Seconds); TickLiving(Seconds); if (Banner >= 0 && (Banner += Seconds) > 3.4f) Banner = -1; if (SeasonBanner >= 0 && (SeasonBanner += Seconds) > 2.0f) SeasonBanner = -1; }
	if (Going >= 0)
	{
		WarmTravel(Going); if (DoorOpens(Seconds)) return Look(Seconds);
		Fade = FMath::Min(1.2f, Fade + Seconds * 5);
		const bool bReady = TravelReady();
		if (Fade >= 1.2f && bReady) { const int To = Going; Going = -1; Load(To, Arrive, ArriveFacing); Fade = 1; if (ArriveFacing == SOUTH) FindDoor(Arrive - STEP[SOUTH], 1); }
		Look(Seconds); return;
	}
	if (Turning == 1 && Versus >= 0 && Versus < 2.2f) { Versus += Seconds; Look(Seconds); return; }
	if (Turning) { Fade += Seconds * (Turning < 0 && Fight && Fight->End == FBattle::EEnd::Lost && !Lent.Num() ? 0.65f : Turning == 1 && Versus < 0 ? 1.8f : 4); if (Fade >= 1.1f && (Turning != 1 || TravelReady())) { Turning > 2 ? Resume() : Turning > 1 ? NewGame() : Turning > 0 ? Open() : Close(); if (Turning == 1) ClearTravel(); Turning = 0; Fade = 1; } Look(Seconds); return; }
	if (Evolving) { PlayEvolve(Seconds); return Look(Seconds); }
	Fade = FMath::FInterpConstantTo(Fade, FadeTo, Seconds, 3);
	if (Fight) { Play(Seconds); return Look(Seconds); }
	if (bTitle) { PlayTitle(Seconds); return Look(Seconds); }
	Played += Seconds; Wipe = FMath::Min(1.f, Wipe + Seconds * 6);
	if (Staging && !Staging->Tick(Seconds)) { Staging.Reset(); return Look(Seconds); }
	SavedFor = bMenu ? FMath::Max(0.f, SavedFor - Seconds) : 0;
	if (bMenu)
	{
		const TArray<FCell> Cells = MenuRows();
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up")) || Pressed(TEXT("W"), NAME_None)) MovePause(Cells, FIntPoint(0, -1));
		else if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down")) || Pressed(TEXT("S"), NAME_None)) MovePause(Cells, FIntPoint(0, 1));
		else if (Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left")) || Pressed(TEXT("A"), NAME_None)) MovePause(Cells, FIntPoint(-1, 0));
		else if (Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right")) || Pressed(TEXT("D"), NAME_None)) MovePause(Cells, FIntPoint(1, 0));
		if (Cancel() || Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape"))) bMenu = false;
		else if (Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("R"))) QuickSave();
		else if (Confirm()) Pick(Cells[Row].Type);
	}
	else if (Rows.Num() && (!Pages.Num() || Shown >= Letters(Pages[Page])))
	{
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) Row = (Row + Rows.Num() - 1) % Rows.Num();
		if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) Row = (Row + 1) % Rows.Num();
		const bool bNo = Cancel() && OnCancel >= 0;
		if (Confirm() || bNo) { Chosen = bNo ? OnCancel : Values[Row]; Rows.Reset(); Pages.Reset(); bHold = false; MenuOpen = 0; if (bLending) Seek(); else if (Asked != EAsk::No) Answered(); }
	}
	else if (Pages.Num())
	{
		Opened = FMath::Min(1.f, Opened + Seconds * 8); Shown += Seconds * Reads();
		if (Confirm() || Cancel())
		{
			if (Shown < Letters(Pages[Page])) Shown = 9999;
			else if (Page + 1 < Pages.Num()) { Page++; Shown = 0; }
			else if (!bHold) Pages.Reset();
		}
	}
	else if (Staging) {}
	else if (OnShow != EScreen::None) PlayScreen();
	else if (Runner.On()) {}
	else if (BuddyTalks(Seconds)) {}
	else if (Spotter >= 0)
	{
		FFigure* F = Who(Spotter); if (F) Act(*F, Seconds);
		if (!F || !F->Busy()) { Spotter = -1; if (F) { Hero.Facing = F->Facing ^ 1; Pose(Hero, false); Begin(F->Script, F->Id); } }
	}
	else if (Hero.Moving <= 0 && Hatches.Num()) HatchNext();
	else if (bHatchStep) { bHatchStep = false; if (!Stepped()) Seen(); }
	else if (Hero.Moving <= 0 && (Waits() || Seen() || AtDesk())) {}
	else if (FieldMove.Move != EFieldMove::None) TickFieldMove(Seconds);
	else if (Fish.Phase != EFishPhase::None) TickFishing(Seconds);
	else if (Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape")) && Hero.Moving <= 0) { bMenu = true; Row = 0; }
	else if (Pressed(TEXT("Gamepad_Special_Left"), TEXT("Tab")) && Hero.Moving <= 0) Begin(10862); // Boundless's options on Select
	else if (bRepelExpired) { bRepelExpired = false; Say({ TEXT("The Repel wore off.") }); }
	else if (Hero.Moving <= 0 && RegisteredShortcut()) {}
	else if (Confirm() && Hero.Moving <= 0) Talk();
	else { Walk(Seconds); Balance(Seconds); }
	for (int i = Beyond.Num() - 1; i >= 0; --i)
	{
		FFigure& Exit = Beyond[i];
		if (Exit.Id != -2) continue;
		Act(Exit, Seconds);
		if (Exit.Busy()) continue;
		Exit.Quad->DestroyComponent();
		if (Exit.Reflect) Exit.Reflect->DestroyComponent();
		Beyond.RemoveAtSwap(i);
	}
	if (Runner.On() && !Voyage.bSails) { Act(Hero, Seconds); for (FFigure& F : People) Act(F, Seconds); Runner.Run(Seconds); }
	else for (FFigure& F : People) Live(F, Seconds, !bMenu && !Pages.Num() && OnShow == EScreen::None && Spotter < 0 && FieldMove.Move == EFieldMove::None && Fish.Phase == EFishPhase::None);
	UpdateSurfVisuals(Seconds); UpdateWaterEffects(Seconds);
	if (bRush && !Staging && !Runner.On() && !bMenu && !Pages.Num() && OnShow == EScreen::None) Rush(Seconds);
	PlayCoaster(Seconds); PlayRunway(Seconds); PlayMine(Seconds); PlayWind(Seconds); PlayDragons(Seconds); TickStones(Seconds); Look(Seconds);
}

// ---- tests: U/D/L/R<tiles>, r<way><tiles> running, A B M buttons, G through a whole scene and its battles, C<row> or CB answers the next question, W<seconds>, P:<text> picks the row of a menu or question that begins so, T waits for a battle's next choice (or its end), X fights it to the end with the first move, Y like G but only until the opening or the choice of a Pokemon begins, F frame rate, K:<name> any key of the keyboard, S:<name> picture, V:<name>,<seconds>,<count> pictures all the while, Z:<zone>,<x>,<z> goes there, Q quit ----

void ARemasterGame::Press(FName Key, bool bDown)
{
	APlayerController* P = GetWorld()->GetFirstPlayerController();
	P->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), FKey(Key), bDown ? IE_Pressed : IE_Released, FPlatformTime::Cycles64()));
}

void ARemasterGame::Grant(const FString& Set, bool bFirst) // bFirst: a Pokemon goes to the front of the party
{
	TArray<FString> All; Set.ParseIntoArray(All, TEXT(","));
	ON_SCOPE_EXIT { if (FParse::Param(FCommandLine::Get(), TEXT("Shiny"))) for (FMon& M : Story.Party) M.bShiny = true; };
	for (const FString& One : All) { FString K, V; if (!One.Split(TEXT(":"), &K, &V)) continue; if (K[0] == 'P') { if (Story.Party.Num() == 6) Story.Party.Pop(); Story.Party.Insert(Dex.Make(FCString::Atoi(*K.Mid(1)), FCString::Atoi(*V), Luck), bFirst ? 0 : Story.Party.Num()); Story.Own(Story.Party[bFirst ? 0 : Story.Party.Num() - 1].Index); } else if (K[0] == 'M') { FMon& M = Story.Party[bFirst ? 0 : Story.Party.Num() - 1]; const int Move = FCString::Atoi(*K.Mid(1)); M.Moves[FCString::Atoi(*V) % M.Moves.Num()] = { Move, Dex.Moves[Move].PP }; } else if (K[0] == 'B') Story.Badges.Add(FCString::Atoi(*K.Mid(1))); else if (K[0] == 'I') Story.Bag.Add(FCString::Atoi(*K.Mid(1)), FCString::Atoi(*V)); else if (K[0] == 'R') Story.Records.Add(FCString::Atoi(*K.Mid(1)), FCString::Atoi(*V)); else if (K[0] != 'F') Story.Vars.Add(FParse::HexNumber(*K), FCString::Atoi(*V)); else if (V == TEXT("1")) Story.Flags.Add(FCString::Atoi(*K.Mid(1))); else Story.Flags.Remove(FCString::Atoi(*K.Mid(1))); }
}

bool ARemasterGame::Guide(const FString& Where, int& Way, int& Far) const // the test player's next stretch towards "x,z", "z<zone>", "p<person>" or "s<sign's script>"; Far 0: there, but for turning that way; false: no way there
{
	const int Id = FCString::Atoi(*Where.Mid(1)); TArray<FString> P; Where.ParseIntoArray(P, TEXT(",")); const FIntPoint Goal = P.Num() == 2 ? FIntPoint(FCString::Atoi(*P[0]), FCString::Atoi(*P[1])) : FIntPoint(-1, -1);
	const FBeside* Near[4]; int Count = 0; TArray<FString> Walls; FIntPoint Shift(0, 0); if (Where[0] == 'z') { for (const FBeside& B : Beside) if (B.To == Id && Count < 4) Near[Count++] = &B; }
	if (Count) { const FObj There = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Id)); Walls = Strings(There, TEXT("blocked")); Shift = Origin - FIntPoint(There->GetIntegerField(TEXT("x0")), There->GetIntegerField(TEXT("z0"))); }
	const auto Ends = [&](FIntPoint At, int W) // does it end by pressing W here?
	{
		const FIntPoint T = At + STEP[W];
		if (Where[0] == 'p') return People.ContainsByPredicate([&](const FFigure& F) { return F.Id == Id && F.At == T; });
		if (Where[0] == 's') return Signs.ContainsByPredicate([&](const FSign& S) { return S.Script == Id && S.At == T; });
		if (Where[0] != 'z' || Free(T)) return false;
		for (const FDoor& D : Doors) if (D.To == Id && (D.Way == 1 ? W == SOUTH : D.Way == 2 ? W == NORTH : W >= WEST)) for (const FIntPoint& Q : { At, T }) if (Q.X >= D.X && Q.X < D.X + D.W && Q.Y >= D.Z && Q.Y < D.Z + D.H) return true;
		const FIntPoint To = T + Shift; for (int i = 0; i < Count; i++) if (T.X >= Near[i]->X && T.X < Near[i]->X + 32 && T.Y >= Near[i]->Z && T.Y < Near[i]->Z + 32 && !Open(Ground(T))) return Walls.IsValidIndex(To.Y) && Walls[To.Y].IsValidIndex(To.X) && Open(Walls[To.Y][To.X]);
		return false;
	};
	const FIntVector Start(Hero.At.X, Hero.At.Y, Hero.bOver); const auto Flat = [](const FIntVector& Q) { return FIntPoint(Q.X, Q.Y); }; // each tile, and on which of its floors
	TArray<FIntVector> Queue = { Start }; TMap<FIntVector, TPair<FIntVector, int>> From; From.Add(Start, { Start, -1 }); const TCHAR Down[] = { 0, 'v', '<', '>' }; FIntVector End = Start; int Last = -1; bool bFound = false;
	for (int i = 0; i < Queue.Num() && !bFound; i++)
	{
		const FIntVector Here = Queue[i]; const FIntPoint At = Flat(Here); const auto On = Floor(At, Here.Z > 0); if (At == Goal) { End = Here; bFound = true; break; }
		for (int W = 0; W < 4 && !bFound; W++)
		{
			if (Ends(At, W)) { End = Here; Last = W; bFound = true; break; }
			FIntPoint T = At + STEP[W]; int R = Reach(On, T); if (R < 0) { const float Fall = On.Value - Height(T); if (Down[W] && Ground(T) == Down[W]) T += STEP[W]; else if (!Here.Z || Fall < STAIR || Fall > 2.5f) continue; if (!Free(T)) continue; R = 0; } // down a ledge, or off a pipe (Alight)
			const FIntVector Next(T.X, T.Y, R > 0); if (!From.Contains(Next)) { From.Add(Next, { Here, W }); Queue.Add(Next); }
		}
	}
	if (!bFound) return false;
	if (End == Start) { Way = Last; Far = 0; return true; }
	TArray<int> Ways; for (FIntVector T = End; T != Start; T = From[T].Key) Ways.Insert(From[T].Value, 0);
	Way = Ways[0]; Far = 1; FIntPoint T = Hero.At + STEP[Way]; if (Ground(T) == Down[Way]) { Far = 2; return true; } while (Ways.IsValidIndex(Far) && Ways[Far] == Way && (T += STEP[Way], From.Contains({ T.X, T.Y, 0 }) || From.Contains({ T.X, T.Y, 1 }))) Far++;
	return true;
}

void ARemasterGame::RunScript(float Seconds)
{
	if (FilmLeft > 0 && (FilmWait -= Seconds) <= 0) { static const bool bRaw = FParse::Param(FCommandLine::Get(), TEXT("RawFilm")); FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir() / TEXT("pictures") / FString::Printf(TEXT("%s%02d.%s"), *FilmName, FilmAt++, bRaw ? TEXT("bmp") : TEXT("png")), true, false); FilmWait = FilmStep; FilmLeft--; }
	if (Script.Num()) FrameTimes.Add(float(FApp::GetDeltaTime() * 1000));
	if (!Script.Num() || (ScriptWait -= Seconds) > 0) return;
	const FName Runs = bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom");
	if (!ScriptKey.IsNone())
	{
		const bool bWalk = ScriptSteps > 0; // walking ends at the goal, or on giving up in front of something
		if (bWalk && !Hero.bStill && Hero.At != ScriptGoal && Going < 0 && !Pages.Num() && !Runner.On() && (ScriptSteps = Hero.Moving > 0 ? 60 : ScriptSteps - 1) > 1) return;
		Press(ScriptKey, false); if (bWalk) { Press(Runs, false); UE_LOG(LogRemaster, Display, TEXT("script: zone %d, at %d,%d, height %.2f%s"), Zone, Hero.At.X, Hero.At.Y, Height(Hero.At), Hero.At == ScriptGoal ? TEXT("") : TEXT(", stopped")); }
		ScriptKey = NAME_None; ScriptSteps = 0; ScriptWait = Script.Num() && (Script[0] == TEXT("G") || Script[0][0] == 'C' || Script[0].Contains(TEXT("N:"))) ? 0.03f : 0.35f; return;
	}
	FString T = Script[0]; Script.RemoveAt(0); if (FilmWord(T)) return; const bool bRun = T[0] == 'r'; if (bRun) T.RightChopInline(1);
	if (T.Len() > 1 && T[0] == 'C') // goes on to the next question and gives that answer: C0 the first row, CB back
	{
		if (Rows.Num() && (!Pages.Num() || Shown >= Letters(Pages[Page]))) { if (T[1] != 'B') Row = FMath::Clamp(FCString::Atoi(*T.Mid(1)), 0, Rows.Num() - 1); T = T[1] == 'B' ? TEXT("B") : TEXT("A"); }
		else { if (!Runner.On()) return; Script.Insert(T, 0); if (!Pages.Num() || Rows.Num() || (bHold && Page == Pages.Num() - 1)) { Shown = 9999; return; } Shown = 9999; T = TEXT("A"); }
	}
	if (T.StartsWith(TEXT("PreviewThrow")) && Fight && !Fight->Trainer && Board == EBoard::Commands)
	{
		TArray<FString> P; T.Mid(13).ParseIntoArray(P, TEXT(",")); const int Item = P.Num() ? FCString::Atoi(*P[0]) : 4; if (P.Num() < 2) { Fight->Throw(Item); FinishChoice(); return; } // PreviewThrow:3,2 a Great Ball that shakes twice; 3 of them hold
		const int Shakes = FCString::Atoi(*P[1]); if (Shakes > 2) Fight->Throw(1); else Fight->Throw(4);
		for (FShow& S : Fight->Shows) if (S.What == EShow::Ball) { S.Move = Item; if (S.B) Fight->Wild.Ball = Item; else S.A = Shakes; } FinishChoice(); return;
	}
	if (T == TEXT("PreviewShop") && !Fight) { OpenShop(255,4); return; }
	if (T == TEXT("PreviewHeal") && !Fight) { const FFigure* Nurse=People.FindByPredicate([](const FFigure& F){ return F.Script==2100; }); for (int i = 0; i < Story.Party.Num(); i++) Story.Party[i].Now = Dex.Most(Story.Party[i]) * (i * 17 + 5) / 100; PlayHealFx(6,Nurse ? Nurse->Id : -1); return; }
	if (T == TEXT("PreviewHit") && Fight && Fighters[0].Quad)
	{
		Show({EShow::Hit,0,16,1}); Show({EShow::Hp,0,1}); return;
	}
	if (T == TEXT("PreviewXP") && Fight && Fighters[0].Quad)
	{
		const FMon& M = Fighters[0].Mon;
		if (M.Level < 100) Show({EShow::Exp,0,Dex.Growth[Dex.Kinds[M.Index].Growth][M.Level+1]});
		return;
	}
	if (T == TEXT("PreviewLevel") && Fight && Fighters[0].Quad)
	{
		FMon M = Fighters[0].Mon;
		if (M.Level < 100) { ++M.Level; Show({EShow::Level,0,M.Level,0,{},M}); }
		return;
	}
	if (T.StartsWith(TEXT("Lesson:")) && Fight && Team().Num())
	{
		StartLesson(0, FCString::Atoi(*T.Mid(7)));
		return;
	}
	if (T == TEXT("InspectLesson") && Fight && Team().Num() && Team()[0].Moves.Num())
	{
		UE_LOG(LogRemaster, Display, TEXT("lesson test: first move %d, pending %d, confirming %d"), Team()[0].Moves[0].Move, Lesson, int(bLessonAsk));
		return;
	}
	if (T == TEXT("V")) { if (Windy()) { Script.Insert(T, 0); if (Runner.On() || Pages.Num() || Staging) Script.Insert(TEXT("G"), 0); } return; } // until a blast of Mistralton Gym has just passed
	if (T.StartsWith(TEXT("V:"))) { TArray<FString> P; T.Mid(2).ParseIntoArray(P, TEXT(",")); if (P.Num() == 3) { FilmName = P[0]; FilmStep = FCString::Atof(*P[1]); FilmLeft = FCString::Atoi(*P[2]); FilmAt = 0; FilmWait = 0; } return; }
	if (T.StartsWith(TEXT("P:")))
	{
		if (!bMenu && !(bTitle && bAsked) && !(Rows.Num() && (!Pages.Num() || Shown >= Letters(Pages[Page])))) { Shown = 9999; Script.Insert(T, 0); return; }
		TArray<FString> Shows = Rows; if (!Shows.Num()) for (const FCell& C : MenuRows()) Shows.Add(C.Text);
		const int At = Shows.IndexOfByPredicate([&](const FString& R) { return R.StartsWith(T.Mid(2)); }); if (At < 0) { UE_LOG(LogRemaster, Error, TEXT("script: no row %s"), *T); return; }
		Row = At; T = TEXT("A");
	}
	if (Fight && Board == EBoard::Moves) { const TArray<FCell> Moves = Cells(); if (Moves.IsValidIndex(Row) && Moves[Row].bOff) Row = FMath::Max(0, Moves.IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); } // not the one without PP
	if (T == TEXT("T") || T == TEXT("X"))
	{
		const bool bAsks = Fight && (Board != EBoard::None || Lesson || OnShow == EScreen::Name) && !Pages.Num(); if (!Fight && !Turning) return;
		if (T == TEXT("X") || !bAsks) Script.Insert(T, 0);
		if (T == TEXT("X") && bAsks) { ScriptKey = Lesson && bLessonAsk && !bReplace ? TEXT("Gamepad_DPad_Down") : bPlayStationLayout ? TEXT("Gamepad_FaceButton_Bottom") : TEXT("Gamepad_FaceButton_Right"); Press(ScriptKey, true); ScriptWait = 0.03f; }
		return;
	}
	if (T == TEXT("Y") && Staging) return;
	if (T == TEXT("G") || T == TEXT("Y")) // goes on through a scene, answering with the first row, until the player can walk
	{
		if (!Runner.On() && !Pages.Num() && Going < 0 && !Staging) return;
		Script.Insert(T, 0); if (Pages.Num() || Rows.Num() || Staging || OnShow == EScreen::Name || (Fight && (Board != EBoard::None || Lesson))) { Shown = 9999; ScriptKey = Lesson && bLessonAsk && !bReplace ? TEXT("Gamepad_DPad_Down") : bPlayStationLayout ? TEXT("Gamepad_FaceButton_Bottom") : TEXT("Gamepad_FaceButton_Right"); Press(ScriptKey, true); ScriptWait = 0.03f; } return;
	}
	if (T.StartsWith(TEXT("+:"))) { Grant(T.Mid(2), true); for (FMon& M : Story.Party) Dex.Heal(M); return; } // a gift, and everyone well again
	if (T.StartsWith(TEXT("N:"))) // finds its own way, through scenes and battles; see Guide
	{
		const FString Where = T.Mid(2), Again = (bRun ? TEXT("r") : TEXT("")) + T;
		if (Where[0] == 'z' && Zone == FCString::Atoi(*Where.Mid(1)) && Going < 0) return;
		Script.Insert(Again, 0); if (Going >= 0 || Turning) return;
		if (Fight) { Script.Insert(TEXT("X"), 0); return; }
		if (Runner.On() || Pages.Num() || Staging) { if (Where == FString::Printf(TEXT("%d,%d"), ScriptGoal.X, ScriptGoal.Y)) Script.RemoveAt(0); Script.Insert(TEXT("G"), 0); return; } // a tile with a scene on it may be left at its end
		int Way = -1, Far = 0; if (!Guide(Where, Way, Far)) { if (++ScriptLost < 60) { ScriptWait = 0.2f; return; } UE_LOG(LogRemaster, Error, TEXT("script: no way from zone %d, %d,%d to %s"), Zone, Hero.At.X, Hero.At.Y, *Where); ScriptLost = 0; Script.RemoveAt(0); return; }
		ScriptLost = 0; if (!Far && Where[0] != 'z') { Script.RemoveAt(0); if (Way < 0) return; }
		const FName Keys[] = { TEXT("Gamepad_DPad_Up"), TEXT("Gamepad_DPad_Down"), TEXT("Gamepad_DPad_Left"), TEXT("Gamepad_DPad_Right") };
		ScriptKey = Keys[Way]; ScriptGoal = Hero.At + STEP[Way] * FMath::Max(Far, 1); ScriptSteps = Far ? 60 : 40; if (bRun) Press(Runs, true); Press(ScriptKey, true); ScriptWait = 0; return;
	}
	const int N = FCString::Atoi(*T.Mid(1)); int Way = INDEX_NONE;
	if (T.Len() > 1 && FString(TEXT("UDLR")).FindChar(T[0], Way))
	{
		const FName Keys[] = { TEXT("Gamepad_DPad_Up"), TEXT("Gamepad_DPad_Down"), TEXT("Gamepad_DPad_Left"), TEXT("Gamepad_DPad_Right") };
		ScriptKey = Keys[Way]; ScriptGoal = Hero.At + STEP[Way] * N; ScriptSteps = 60; if (bRun) Press(Runs, true); Press(ScriptKey, true); ScriptWait = 0;
	}
	else if (T == TEXT("A") || T == TEXT("B") || T == TEXT("M") || T == TEXT("U") || T == TEXT("D") || T == TEXT("L") || T == TEXT("R"))
	{
		ScriptKey = T == TEXT("M") ? FName(TEXT("Gamepad_Special_Right")) : T == TEXT("U") ? FName(TEXT("Gamepad_DPad_Up")) : T == TEXT("D") ? FName(TEXT("Gamepad_DPad_Down")) : T == TEXT("L") ? FName(TEXT("Gamepad_DPad_Left")) : T == TEXT("R") ? FName(TEXT("Gamepad_DPad_Right"))
			: (T == TEXT("A")) == bPlayStationLayout ? FName(TEXT("Gamepad_FaceButton_Bottom")) : FName(TEXT("Gamepad_FaceButton_Right"));
		Press(ScriptKey, true); ScriptWait = 0.05f;
	}
	else if (T.StartsWith(TEXT("E:")) || T.StartsWith(TEXT("J:")) || T.StartsWith(TEXT("JB:"))) ControllerStep(T);
	else if (T.StartsWith(TEXT("K:"))) { ScriptKey = *T.Mid(2); Press(ScriptKey, true); ScriptWait = 0.05f; }
	else if (T == TEXT("Alone")) { Hero.Quad->SetHiddenInGame(true); if (Buddy.Quad) Buddy.Quad->SetHiddenInGame(true); for (FFigure& F : People) if (F.Quad) F.Quad->SetHiddenInGame(true); for (FFigure& F : Flock) if (F.Quad) F.Quad->SetHiddenInGame(true); } // the place without anyone, for pictures
	else if (T.StartsWith(TEXT("#:"))) GEngine->Exec(GetWorld(), *T.Mid(2).Replace(TEXT("~"), TEXT(" "))); // a console command, ~ for a space
	else if (T.StartsWith(TEXT("O:"))) Begin(FCString::Atoi(*T.Mid(2))); // a script by its number
	else if (T.StartsWith(TEXT("Stir"))) // rustling grass at once; Stir:1,0 a tile to the right
	{
		TArray<FString> P; T.Mid(5).ParseIntoArray(P, TEXT(",")); for (int i = 0; i < 20 && !StirUp(); i++) {}
		if (P.Num() == 2) { Stir.At = Hero.At + FIntPoint(FCString::Atoi(*P[0]), FCString::Atoi(*P[1])); Stir.Kind = Stirs(Stir.At); Stir.bOn = Stir.Kind != 0; }
	}
	else if (T == TEXT("PreviewFlight")) Staging = FStaging::Flight(*this);
	else if (T.StartsWith(TEXT("X:"))) Staging = FStaging::Award(*this, FCString::Atoi(*T.Mid(2))); // a badge's scene
	else if (T.StartsWith(TEXT("Z:")) && !Fight && !bTitle && !Staging && !Runner.On())
	{
		TArray<FString> Target; T.Mid(2).ParseIntoArray(Target, TEXT(","));
		if (Target.Num() == 3 && Data->GetObjectField(TEXT("scenes"))->HasField(Target[0]))
		{
			const int To = FCString::Atoi(*Target[0]);
			WarmTravel(To);
			if (!TravelReady()) { Script.Insert(T, 0); return; }
			Load(To, { FCString::Atoi(*Target[1]), FCString::Atoi(*Target[2]) }, SOUTH); Fade = 1;
		}
	}
	else if (T[0] == 'W') ScriptWait = FCString::Atof(*T.Mid(1));
	else if (T[0] == 'F')
	{
		FrameTimes.Sort();
		const int Worst = FMath::Max(1, (FrameTimes.Num() + 99) / 100); double Total = 0, Tail = 0;
		for (int i = 0; i < FrameTimes.Num(); ++i) { Total += FrameTimes[i]; if (i >= FrameTimes.Num() - Worst) Tail += FrameTimes[i]; }
		if (FrameTimes.Num()) UE_LOG(LogRemaster, Display, TEXT("frame times %s: %d frames, avg %.2f ms, 1%% low %.1f fps (%.2f ms), slowest %.2f ms"), *T.Mid(2), FrameTimes.Num(), Total / FrameTimes.Num(), 1000 * Worst / Tail, Tail / Worst, FrameTimes.Last());
		FrameTimes.Reset();
		TArray<FInputDeviceId> Pads; IPlatformInputDeviceMapper::Get().GetAllConnectedInputDevices(Pads);
		for (const FInputDeviceId& Id : Pads) UE_LOG(LogRemaster, Display, TEXT("device %d: %s"), Id.GetId(), *UInputDeviceSubsystem::Get()->GetInputDeviceHardwareIdentifier(Id).ToString());
		const APlayerController* P = GetWorld()->GetFirstPlayerController(); const FVector X = P->PlayerInput->GetRawVectorKeyValue(EKeys::Gamepad_LeftX), Y = P->PlayerInput->GetRawVectorKeyValue(EKeys::Gamepad_LeftY);
		UE_LOG(LogRemaster, Display, TEXT("last used: %s, left stick %f %f"), *UInputDeviceSubsystem::Get()->GetMostRecentlyUsedHardwareDevice(P->GetPlatformUserId()).HardwareDeviceIdentifier.ToString(), X.X, Y.X);
	}
	else if (T.StartsWith(TEXT("S:"))) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir() / TEXT("pictures") / T.Mid(2) + TEXT(".png"), true, false); ScriptWait = 0.5f; }
	else if (T[0] == 'Q') UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
}

// ---- the dialogue box and drawing helpers ----

UTexture2D* ARemasterHUD::Art(const TCHAR* Name, const TCHAR* Folder)
{
	if (!FCString::Strcmp(Folder, TEXT("shiny")) || !FCString::Strcmp(Folder, TEXT("calls")) || !FCString::Strcmp(Folder, TEXT("backs")) || !FCString::Strcmp(Folder, TEXT("balls"))) return ShinyPicture(Name, Folder);
	TObjectPtr<UTexture2D>& T = Arts.FindOrAdd(Name); if (!T) T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Boundless/%s/T_%s.T_%s"), Folder, Name, Name)); return T;
}

void ARemasterHUD::Icon(int Which, float X, float Y, int S, float Alpha) { if (UTexture2D* T = Art(TEXT("icons"))) DrawTexture(T, X, Y, 16 * S, 16 * S, Which % 8 / 8.f, Which / 8 * 16.f / T->GetSizeY(), 1 / 8.f, 16.f / T->GetSizeY(), bWhite && !bPlain && Which > 20 && (Which < 33 || Which > 35) ? FLinearColor(0.02f, 0.02f, 0.025f, Alpha) : FLinearColor(1, 1, 1, Alpha)); }

void ARemasterHUD::Shape(float X, float Y, int W, int H, int S, FIntVector4 Cuts, FLinearColor Ink)
{
	const int Top = FMath::Max(Cuts.X, Cuts.Y), Low = FMath::Max(Cuts.Z, Cuts.W);
	const auto Line = [&](int From, int Lines) { const int Under = H - 1 - From, L = FMath::Max3(0, Cuts.X - From, Cuts.W - Under), R = FMath::Max3(0, Cuts.Y - From, Cuts.Z - Under); DrawRect(Ink, X + L * S, Y + From * S, (W - L - R) * S, Lines * S); };
	for (int y = 0; y < Top; y++) Line(y, 1);
	Line(Top, H - Top - Low); for (int y = H - Low; y < H; y++) Line(y, 1);
}

void ARemasterHUD::Panel(float X, float Y, int W, int H, int S, FIntVector4 Cuts, FLinearColor Fill, FLinearColor Edge)
{
	Shape(X + S, Y + 2 * S, W, H, S, Cuts, FLinearColor(0, 0, 0, 0.35f * Fill.A)); Shape(X, Y, W, H, S, Cuts, FLinearColor(Edge.R * 0.12f, Edge.G * 0.12f, Edge.B * 0.12f, Fill.A));
	Shape(X + S, Y + S, W - 2, H - 2, S, Cuts, Edge); Shape(X + 2 * S, Y + 2 * S, W - 4, H - 4, S, Cuts, Fill);
}

void ARemasterHUD::Box(float X, float Y, float W, float H, int S, float Alpha)
{
	Panel(X, Y, W / S, H / S, S, FIntVector4(2, 6, 2, 6), FLinearColor(0.97f, 0.97f, 0.98f, Alpha), FLinearColor(0.42f, 0.42f, 0.46f, Alpha));
}

void ARemasterHUD::Bar(float X, float Y, float W, float H, int S, float Part, FLinearColor Ink)
{
	DrawRect(FLinearColor(0.02f, 0.022f, 0.03f), X, Y, W, H); DrawRect(Ink, X + S, Y + S, FMath::RoundToFloat((W - 2 * S) * FMath::Clamp(Part, 0.f, 1.f)), H - 2 * S);
}

void ARemasterHUD::List(float X, float Y, int W, int S, const FString& Title, const TArray<FCell>& Cells, int Row, float Alpha, bool bIcons) // a dark panel with a title and rows
{
	const auto Grey = [&](float V) { return FLinearColor(V, V * 1.05f, V * 1.25f, Alpha); };
	Panel(X, Y, W, 28 + Cells.Num() * 21, S, FIntVector4(3, 8, 3, 8), Grey(0.022f), Grey(0.09f)); Write(Title, X + 10 * S, Y + 5 * S, S, 99, Alpha, true); DrawRect(Grey(0.5f), X + 8 * S, Y + 21 * S, (W - 16) * S, S);
	for (int i = 0; i < Cells.Num(); i++)
	{
		const FCell& C = Cells[i]; const float Top = Y + (24 + i * 21) * S, A = C.bOff ? Alpha * 0.45f : Alpha; Shape(X + 7 * S, Top, W - 14, 19, S, FIntVector4(1, 3, 1, 3), i == Row ? Grey(0.11f) : Grey(0.009f));
		if (i == Row) for (int k = 0; k < 5; k++) DrawRect(FLinearColor(0.12f, 0.75f, 0.25f, Alpha), X + (5 + k) * S, Top + (5 + k) * S, S, (9 - 2 * k) * S);
		if (bIcons) Icon(C.Type, X + 13 * S, Top + FMath::FloorToFloat(1.5f * S), S, A);
		Write(C.Text, X + (bIcons ? 33 : 14) * S, Top + 2 * S, S, 99, A, true); Write(C.Note, X + (W - 12 - Wide(C.Note)) * S, Top + 2 * S, S, 99, A, true);
	}
}

int ARemasterHUD::Wide(const FString& Text) const
{
	const ARemasterGame* G = GetWorld()->GetAuthGameMode<ARemasterGame>(); int W = 0; for (const TCHAR L : Text) { const auto* Glyph = G->Font.Find(L); W += Glyph ? Glyph->Step : 6; } return W;
}

void ARemasterHUD::Write(const FString& Text, float X, float Y, int Scale, int Count, float Alpha, bool bLight)
{
	const ARemasterGame* G = GetWorld()->GetAuthGameMode<ARemasterGame>(); UTexture2D* Ink = Art(bLight != (bWhite && !bPlain) ? TEXT("light") : TEXT("font")); if (!Ink) return;
	const float U = 1.f / Ink->GetSizeX(), V = 1.f / Ink->GetSizeY(); float At = X;
	for (int i = 0; i < Text.Len() && i < Count; i++)
	{
		if (Text[i] == '\n') { At = X; Y += 17 * Scale; continue; }
		const ARemasterGame::FGlyph* L = G->Font.Find(Text[i]); if (!L) L = G->Font.Find('?'); if (!L) return;
		DrawTexture(Ink, At + L->Left * Scale, Y, G->Cell.X * Scale, G->Cell.Y * Scale, L->Index % 16 * G->Cell.X * U, L->Index / 16 * G->Cell.Y * V, G->Cell.X * U, G->Cell.Y * V, FLinearColor(1, 1, 1, Alpha));
		At += L->Step * Scale;
	}
}

void ARemasterHUD::DrawHUD()
{
	Covers = EScreen::None; Super::DrawHUD(); const ARemasterGame* G = GetWorld()->GetAuthGameMode<ARemasterGame>(); if (!G) return;
	const float W = Canvas->SizeX, H = Canvas->SizeY; const int S = FMath::Max(1, FMath::RoundToInt(H / 288)); const auto Ease = [](float T) { return 1 - FMath::Square(1 - T); };
	if (G->Boot >= 0) return DrawBoot(*G);
	if (DrawEvolve(*G, S)) return;
	if (G->HealFx.bOn) return;
	if (!G->bTitle && !G->Staging) DrawWeather(*G, S);
	if (G->bBare) { if (G->Fight) DrawFight(*G, S); else if (G->bTitle) DrawTitle(*G, S); if (G->Fade > 0) DrawRect(FLinearColor(0, 0, 0, FMath::Min(1.f, G->Fade)), 0, 0, W, H); return; }
	if (G->Fight) DrawFight(*G, S);
	if (G->bTitle) DrawTitle(*G, S);
	if (G->Staging) { const TGuardValue<bool> AsIs(bPlain, true); G->Staging->Draw(*this, S); }
	if (G->Turning < 0 && G->Fight && G->Fight->End == FBattle::EEnd::Lost && !G->Lent.Num())
	{
		const float Curtain = H * 0.5f * FMath::SmoothStep(0.f, 0.92f, G->Fade);
		DrawRect(FLinearColor::Black, 0, 0, W, Curtain);
		DrawRect(FLinearColor::Black, 0, H - Curtain, W, Curtain);
	}
	if (G->Turning == 1 && G->Versus >= 0) DrawVersus(*G, S);
	if (G->Turning == 1 && G->Versus < 0) DrawClosing(G->Fade); else if (G->Fade > 0) DrawRect(FLinearColor(0, 0, 0, FMath::Min(1.f, G->Fade)), 0, 0, W, H);
	if (G->Fight || G->bTitle) return;
	DrawSparks(*G, S); if (G->Banner >= 0 && G->OnShow == EScreen::None && !G->bMenu && !G->Field) DrawPlace(*G, S);
	if (G->SeasonBanner >= 0 && G->OnShow == EScreen::None && !G->bMenu && !G->Field) DrawSeason(*G, S);
	if (G->OnShow != EScreen::None) DrawScreen(*G);
	const bool bHigh = !G->Staging && G->OnShow == EScreen::None && Project(G->Feet()).Y > H * 0.6f; // the talk goes to the top when it would cover the player
	FVector At; int Face = 0; if (G->Feels(At, Face)) if (const FVector P = Project(At); P.Z > 0) Picture(TEXT("emotes"), TEXT("ui"), FIntRect(Face * 16, 0, Face * 16 + 16, 16), P.X - 16 * S, P.Y - 32 * S, 2 * S);
	if (G->OnShow == EScreen::None && !G->bMenu) DrawNavMark(*G, S); DrawMedalGift(*G, S); DrawPurse(*G, S);
	for (const auto& B : G->Bubbles())
	{
		const FVector P = Project(B.Key); const float Side = 22 * S; if (P.Z <= 0) continue;
		Box(P.X - Side / 2, P.Y - Side, Side, Side, S, 1); Write(FString::Chr(B.Value), P.X - 3 * S, P.Y - Side + 4 * S, S, 1, 1);
	}
	if (G->Pages.Num())
	{
		const float A = Ease(G->Opened), Bw = 280 * S, Bh = 52 * S, X = FMath::RoundToFloat((W - Bw) / 2), Y = FMath::RoundToFloat(bHigh ? 10 * S - (1 - A) * 14 * S : H - Bh - 10 * S + (1 - A) * 14 * S);
		const FString Text = G->Named(G->Pages[G->Page]); const FLinearColor Aqua(0.04f,0.83f,0.75f,A), Night(0.008f,0.015f,0.025f,0.97f*A);
		Panel(X,Y,280,52,S,FIntVector4(3,10,3,10),Night,Aqua);
		if (!G->TalkName.IsEmpty())
		{
			const float Top = bHigh ? Y + Bh - S : Y - 19*S;
			Slant(X + 4*S, Top, (Wide(G->TalkName)+30)*S, 20, S, 8, Aqua);
			Slant(X + 8*S, Top+S, (Wide(G->TalkName)+24)*S, 18, S, 7, Night);
			Write(G->TalkName, X + 16*S, Top + 2*S, S, 99, A, true);
		}
		Write(Text, X + 16 * S, Y + 10 * S, S, (int)G->Shown, A, true);
		if (G->Shown >= Text.Len() && !G->Rows.Num()) Write(TEXT("\u25BC"), X + Bw - 22 * S, Y + Bh - 20 * S + FMath::RoundToFloat(FMath::Sin(GetWorld()->GetTimeSeconds() * 7)) * S, S, 1, A, true);
	}
	if (G->Rows.Num() && !G->Pages.Num() && G->OnShow == EScreen::None && G->Hints.IsValidIndex(G->Row) && !G->Hints[G->Row].IsEmpty())
	{
		const float Bw = 280 * S, Bh = 52 * S, X = FMath::RoundToFloat((W - Bw) / 2), Y = H - Bh - 10 * S; Box(X, Y, Bw, Bh, S, 1); Write(G->Named(G->Hints[G->Row]), X + 16 * S, Y + 10 * S, S, 999, 1);
	}
	if (G->Rows.Num() && (!G->Pages.Num() || G->Shown >= G->Letters(G->Pages[G->Page])))
	{
		const int Ui = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
		const float Y = FMath::FloorToFloat((H - 270 * Ui) / 2);
		const FLinearColor Accent = FLinearColor(FColor::FromHex(G->OnShow == EScreen::Party || G->OnShow == EScreen::Boxes ? TEXT("9DDACD") : G->OnShow == EScreen::Shop ? TEXT("2A918F") : G->OnShow == EScreen::Bag ? TEXT("E0A81E") : TEXT("9FC5F2")));
		const float Top = G->OnShow == EScreen::Party && G->Asked != EAsk::Own ? Y + 126 * Ui : bHigh && G->Pages.Num() ? 66 * S : Y + 47 * Ui;
		const float Bottom = (G->Pages.Num() && !bHigh) || (G->Hints.Num() && G->OnShow == EScreen::None) ? H - 66 * S : Y + 235 * Ui;
		DrawChoices(*G, G->Rows, G->Row, Ui, Top, Bottom, Accent);
	}
	if (G->bMenu || (G->MenuOpen > 0 && G->OnShow == EScreen::None && !G->Rows.Num() && !G->Pages.Num()))
		DrawPause(*G, Ease(G->MenuOpen));
}
