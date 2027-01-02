// A battle on the screen: plays what the rules in Battle.cpp leave to show, in a clearing in the woods (convert/clearing.py).
#include "Pokedex.h"
#include "BattleFieldFx.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterBattle, Log, All);

namespace
{
const FVector ARENA(0, 0, 0);
const FVector SPOTS[2] = { FVector(-165, 0, 0), FVector(120, -760, 0) }, SPOTS4[4] = { FVector(-352, 20, 0), FVector(500, -760, 0), FVector(-98, -30, 0), FVector(165, -790, 0) }; // as in convert/clearing.py; the player's Pokemon, the wild one
constexpr float PIXEL = 5;                                  // cm to a pixel of a Pokemon's picture
constexpr float LOW = 6, NARROW = 35; const FVector EYE(0, 640, 230), EYE4(0, 900, 262); // the camera: down, upright angle of view, place
constexpr float MEGA_TIME = 2.5f, MEGA_BREAK = 1.55f;
constexpr float PARADE = 2.7f, LET_GO = 0.66f, OPENS = 1.02f, FALLS = 0.3f, HIGH = 250; // seconds: of a trainer before the stripes; till the player lets the Ball go, till it opens, of the Pokemon's drop from HIGH cm
const TCHAR* COLOURS[] = { TEXT("A8A77A"), TEXT("C22E28"), TEXT("A98FF3"), TEXT("A33EA1"), TEXT("E2BF65"), TEXT("B6A136"), TEXT("A6B91A"), TEXT("735797"), TEXT("B7B7CE"),
	TEXT("EE8130"), TEXT("6390F0"), TEXT("7AC74C"), TEXT("F7D02C"), TEXT("F95587"), TEXT("96D9D6"), TEXT("6F35FC"), TEXT("705746"), TEXT("D685AD") }; // of the types, in the ROM's order
const FDex::FPicture StandIn = { FIntPoint(32, 40), FIntRect(0, 0, 32, 40) };
const FDex::FPicture& PictureOf(const FDex& Dex, int Index, int Who)
{
	const auto* Pair = Dex.Pictures.Find(Index); return Pair && Pair->IsValidIndex(~Who & 1) ? (*Pair)[~Who & 1] : StandIn;
}
FLinearColor Colour(const TCHAR* Hex) { return FLinearColor(FColor::FromHex(Hex)); }
float Any(float Low, float High) { return FMath::FRand() * (High - Low) + Low; } // for the looks only: the rules have their own luck
FQuat Upright(float Tilt = 0) { return FRotationMatrix::MakeFromXZ(FVector(FMath::Cos(Tilt), 0, FMath::Sin(Tilt)), FVector(0, 1, 0)).ToQuat(); }
enum class EBattleStage { Clearing, Street, Ranch, Gym, Cave, Harbour, Club, Room, Water, Desert, Fairground, Lostlorn, Bridge, Mine, Marsh, CaveRed, Volcano };
const TCHAR* const STAGE_MESHES[] = { TEXT("clearing"), TEXT("street"), TEXT("ranch"), TEXT("gym"), TEXT("cave"), TEXT("harbour"), TEXT("club"), TEXT("room"), TEXT("water"), TEXT("desert"), TEXT("fairground"), TEXT("lostlorn"), TEXT("bridge"), TEXT("mine"), TEXT("marsh"), TEXT("cave_red"), TEXT("volcano") };
const TCHAR* const STAGE_STANDS[] = { TEXT("stand"), TEXT("stand_street"), TEXT("stand"), TEXT("stand_gym"), TEXT("stand_cave"), TEXT("stand_street"), TEXT("stand_club"), TEXT("stand_room"), TEXT("stand_water"), TEXT("stand_desert"), TEXT("stand_street"), TEXT("stand_lostlorn"), TEXT("stand_bridge"), TEXT("stand_mine"), TEXT("stand_marsh"), TEXT("stand_cave_red"), TEXT("stand_volcano") };
bool InACave(EBattleStage K) { return K == EBattleStage::Cave || K == EBattleStage::CaveRed; }
bool StageOutside(EBattleStage K) { return !InACave(K) && K != EBattleStage::Club && K != EBattleStage::Room && K != EBattleStage::Mine; }
EBattleStage StageFor(int Zone, bool bFieldOutside = true, bool bOnWater = false, const FDex* Dex = nullptr)
{
	static const int Wanted = [] { int N = -1; FParse::Value(FCommandLine::Get(), TEXT("-Arena="), N); return N; }(); // for tests: a place by its number above
	if (Wanted >= 0 && Wanted < UE_ARRAY_COUNT(STAGE_MESHES)) return (EBattleStage)Wanted;
	if (bOnWater) return EBattleStage::Water;
	static const TPair<int, EBattleStage> Table[] = {
		{ 427, EBattleStage::Street }, { 439, EBattleStage::Street },
		{ 444, EBattleStage::Ranch }, { 445, EBattleStage::Ranch },
		{ 436, EBattleStage::Gym }, { 489, EBattleStage::Gym },
		{ 448, EBattleStage::Harbour }, { 456, EBattleStage::Harbour }, { 457, EBattleStage::Harbour },
		{ 28, EBattleStage::Street }, { 30, EBattleStage::Street }, { 31, EBattleStage::Street }, { 32, EBattleStage::Street }, { 33, EBattleStage::Street }, { 34, EBattleStage::Street }, { 35, EBattleStage::Street },
		{ 36, EBattleStage::Harbour }, { 37, EBattleStage::Harbour }, { 38, EBattleStage::Harbour }, { 39, EBattleStage::Harbour }, { 40, EBattleStage::Harbour }, { 29, EBattleStage::Gym }, { 488, EBattleStage::Gym },
		{ 495, EBattleStage::Cave }, { 496, EBattleStage::Cave }, { 497, EBattleStage::Cave }, { 498, EBattleStage::Cave }, { 499, EBattleStage::Cave }, { 501, EBattleStage::Street },
		{ 490, EBattleStage::Street }, { 63, EBattleStage::Gym }, { 585, EBattleStage::Gym },
		{ 455, EBattleStage::Club }, { 502, EBattleStage::Club },
		{ 326, EBattleStage::Desert }, { 458, EBattleStage::Volcano }, { 461, EBattleStage::Volcano },
		{ 62, EBattleStage::Fairground }, { 64, EBattleStage::Fairground }, { 289, EBattleStage::Fairground },
		{ 249, EBattleStage::Bridge }, { 253, EBattleStage::Bridge }, { 254, EBattleStage::Bridge }, { 263, EBattleStage::Bridge },
		{ 97, EBattleStage::Mine }, { 98, EBattleStage::Mine }, { 192, EBattleStage::Gym }, { 193, EBattleStage::Gym }, { 552, EBattleStage::Harbour }, { 503, EBattleStage::Mine }, { 504, EBattleStage::Mine }, { 505, EBattleStage::Mine },
		{ 506, EBattleStage::Mine }, { 507, EBattleStage::Mine }, { 508, EBattleStage::Mine },
		{ 345, EBattleStage::Marsh }, { 346, EBattleStage::Marsh },
		{ 238, EBattleStage::Water }, { 240, EBattleStage::Water }, { 312, EBattleStage::Water }, { 316, EBattleStage::Water },
		{ 374, EBattleStage::Water }, { 387, EBattleStage::Water }, { 412, EBattleStage::Water }, { 423, EBattleStage::Water },
		{ 463, EBattleStage::Water }, { 465, EBattleStage::Water }, { 474, EBattleStage::Water },
		{ 1053, EBattleStage::Water }, { 1061, EBattleStage::Water }, { 1080, EBattleStage::Water },
	};
	if (Zone >= 531 && Zone <= 542) return EBattleStage::CaveRed; // inside Reversal Mountain
	for (const auto& Entry : Table) if (Entry.Key == Zone) return Entry.Value;
	if (Dex && Dex->Arenas.IsValidIndex(Zone))
	{
		const int Btl = Dex->Arenas[Zone] >> 5, Type = Dex->Arenas[Zone] & 31;
		if (Btl == 10) return EBattleStage::Desert;
		if (Type == 4 && Btl == 2) return EBattleStage::Bridge;
		if (Btl == 6 && Type < 2) return EBattleStage::Lostlorn; // 1: the Hidden Grottos
		if (Btl == 8 && Type == 0) return EBattleStage::Water;
		if (Btl == 4 || Type == 3) return EBattleStage::Cave;
		if (Type == 1 || Type == 2 || Type == 5) return EBattleStage::Room;
		if (Btl == 2 || Btl == 3) return EBattleStage::Street;
		if (Btl < 2) return bFieldOutside ? EBattleStage::Clearing : EBattleStage::Room;
	}
	static const int Caves[] = {
		195, 196, 197, 200, 201, 202, 203, 204, 228, 231, 234, 324, 325, 328, 333, 334, 335, 388,
		503, 504, 505, 506, 507, 508, 509, 515, 516, 517, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542,
		565, 587, 590, 591, 593, 594, 596, 604, 607, 609, 610, 611, 612, 613,
		619, 621, 622, 624, 625, 626, 631,
		1113, 1114, 1115, 1122, 1123, 1124, 1181, 1182, 1184, 1204, 1218, 1219, 1220, 1221, 1222, 1223, 1224, 1225,
		1227, 1238, 1239, 1240, 1241, 1245, 1247, 1248, 1249, 1250, 1251, 1252, 1253,
	};
	for (int Z : Caves) if (Z == Zone) return EBattleStage::Cave;
	static const int Rooms[] = {
		1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 29,
		41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 63, 65, 66, 67, 68, 69,
		70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95,
		97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 108, 109, 110, 111, 112, 114, 115, 116, 117, 118, 119,
		121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 140, 141, 142, 143, 144, 145, 146,
		148, 149, 150, 151, 153, 159, 160, 161, 192, 193, 207, 208, 209, 210, 211, 212, 213, 229, 236, 237, 239,
		241, 242, 243, 244, 245, 246, 247, 248, 251, 252, 273, 274, 277, 278, 318, 320, 332, 338, 339, 340, 341,
		347, 349, 350, 351, 366, 369, 371, 372, 373, 375, 379, 380, 381, 384, 390, 391, 392, 393, 394, 395, 396, 398,
		404, 405, 407, 408, 409, 410, 411, 413, 414, 422, 425, 428, 429, 430, 431, 432, 433, 434, 435, 438,
		440, 441, 442, 443, 447, 449, 450, 451, 452, 453, 454, 459, 460, 462, 466, 467, 468, 469, 470, 471, 472, 473,
		476, 477, 478, 479, 480, 481, 482, 483, 484, 485, 486, 487, 488, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499,
		510, 511, 512, 513, 514, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 543, 544, 545, 546, 547, 548, 549, 550,
		569, 570, 571, 572, 585, 597, 598, 599, 600, 601, 602, 603, 605, 606, 608, 632, 633, 634,
	};
	for (int Z : Rooms) if (Z == Zone) return EBattleStage::Room;
	return bFieldOutside ? EBattleStage::Clearing : EBattleStage::Room;
}
}

float ARemasterGame::CmOf(int Kind, int Who) const
{
	const FPokedex::FEntry* E = Zukan ? Zukan->Entries.Find(Kind) : nullptr; if (!E) return PIXEL;
	const FIntRect& Box = PictureOf(Dex, Kind, Who).Box; const float Size = Who & 1 ? FMath::Clamp(300 * FMath::Pow(E->Metres() / 1.2f, 0.6f), 140.f, 470.f) : FMath::Clamp(215 * FMath::Pow(E->Metres() / 1.2f, 0.45f), 115.f, 310.f); // the span is narrowed, so that the tiny are seen and the giants fit; more so on the near side
	return FMath::Min(Size / FMath::Sqrt(FMath::Max(1.f, float(Box.Area()))), Who & 1 ? 480.f / FMath::Max3(1, Box.Width(), Box.Height()) : FMath::Min(400.f / FMath::Max(1, Box.Width()), 258.f / FMath::Max(1, Box.Height()))); // near: its head stays under its plate
}

float ARemasterGame::Tall(int Who) const { return PictureOf(Dex, Fighters[Who].Seen(), Who).Box.Height() * Cm(Who); }

FVector ARemasterGame::Spot(int Who, float Up) const { return ARENA + (Fight && Fight->bDouble ? SPOTS4[Who] : SPOTS[Who]) + FVector(0, 0, Up); }

UStaticMeshComponent* ARemasterGame::Figure(const FString& Name)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Stage); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Stage->GetRootComponent());
	C->SetStaticMesh(Plane); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bCastShadowAsTwoSided = true; C->SetVisibility(false);
	if (!Name.IsEmpty()) C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/MI_mon_%s.MI_mon_%s"), *Name, *Name))); C->RegisterComponent(); return C;
}

int CallRoom(int Zone, bool bOutside, const FDex& Dex) // what is behind the player in a call: a room, a cave, town, woods, hills, the sea, desert
{
	switch (StageFor(Zone, bOutside, false, &Dex)) { case EBattleStage::Cave: case EBattleStage::CaveRed: case EBattleStage::Mine: return 1; case EBattleStage::Street: case EBattleStage::Fairground: return bOutside ? 2 : 0; case EBattleStage::Clearing: case EBattleStage::Lostlorn: case EBattleStage::Marsh: return 3; case EBattleStage::Ranch: case EBattleStage::Bridge: case EBattleStage::Volcano: return 4; case EBattleStage::Harbour: case EBattleStage::Water: return 5; case EBattleStage::Desert: return 6; default: return 0; }
}
const TCHAR* StandFor(int Zone, bool bFieldOutside, const FDex& Dex) { return STAGE_STANDS[(int)StageFor(Zone, bFieldOutside, false, &Dex)]; } // the ground under a Pokemon there

void ARemasterGame::BattleAssets(TArray<FSoftObjectPath>& Paths) const
{
	const int Place = int(StageFor(Zone, bOutside, bSurfing || WildKind > 0, &Dex));
	const TCHAR* Mesh = STAGE_MESHES[Place];
	Paths.AddUnique(FSoftObjectPath(ModelPath(FString(Mesh))));
	for (const TCHAR* Name : { STAGE_STANDS[Place], TEXT("ball") })
		Paths.AddUnique(FSoftObjectPath(FString::Printf(TEXT("/Game/Boundless/materials/MI_mon_%s.MI_mon_%s"), Name, Name)));
}

void ARemasterGame::Clearing() // the battle's own stage; the zone's waits, hidden
{
	TRACE_CPUPROFILER_EVENT_SCOPE(BuildBattleStage);
	FieldLook = Camera->PostProcessSettings; Field = Stage; Field->SetActorHiddenInGame(true); if (Day) Day->SetActorHiddenInGame(true); Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->RegisterComponent();
	const EBattleStage Kind = StageFor(Zone, bOutside, bSurfing || WildKind > 0, &Dex); const bool bSky = StageOutside(Kind);
	{ TGuardValue<bool> Outdoors(bOutside, bSky); Light(); }
	auto* Sun = Stage->FindComponentByClass<UDirectionalLightComponent>();
	FPostProcessSettings& P = Camera->PostProcessSettings; P.bOverride_ColorSaturation = true; P.ColorSaturation = FVector4(1, 1, 1, Kind == EBattleStage::Club ? 0.95f : 0.9f);
	if (!bSky) for (auto* M : TInlineComponentArray<UStaticMeshComponent*>(Stage)) M->DestroyComponent(); // hide the field room's void quad
	const TCHAR* Mesh = STAGE_MESHES[(int)Kind];
	UStaticMeshComponent* Woods = NewObject<UStaticMeshComponent>(Stage); Woods->SetMobility(EComponentMobility::Movable); Woods->SetupAttachment(Stage->GetRootComponent()); Woods->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Woods->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *ModelPath(FString(Mesh)))); Woods->SetRelativeLocation(ARENA); Woods->bCastShadowAsTwoSided = true; Woods->SetCastShadow(bSky); ApplySeason(Woods, Dex.SeasonMats); ApplySeason(Woods, SeasonMats); Woods->RegisterComponent();
	if (bSky)
	{
		Sun->SetRelativeRotation(FRotator(-40, -36, 0));
		Above = Woods->CreateDynamicMaterialInstance(Woods->GetMaterialIndex(TEXT("clearing_sky"))); SunScale = 3.6f / 2.6f; SkyScale = 1.5f / 1.6f; Daylight();
		if (Kind == EBattleStage::Fairground) // subtle warm fairground lamps on flanks after sundown
		{
			const float At = HourNow(); const float Eve = (At < 6.5f || At >= 17.5f) ? 1.f : 0.25f;
			for (const float X : { -950.f, 950.f })
			{
				auto* Glow = NewObject<UPointLightComponent>(Stage); Glow->SetMobility(EComponentMobility::Movable); Glow->SetupAttachment(Stage->GetRootComponent());
				Glow->SetRelativeLocation(ARENA + FVector(X, -1550, 260)); Glow->SetIntensityUnits(ELightUnits::Unitless); Glow->SetAttenuationRadius(1800);
				Glow->SetIntensity(2400 * Eve); Glow->SetLightColor(FLinearColor(1.f, 0.78f, 0.42f)); Glow->SetCastShadows(false); Glow->RegisterComponent();
			}
		}
		return;
	}
	Above = nullptr;
	Sun->SetRelativeRotation(FRotator(-50, -36, 0));
	Sun->SetIntensity(Kind == EBattleStage::Club ? 1.5f : Kind == EBattleStage::Mine ? 2.1f : Kind == EBattleStage::Cave ? 2.6f : 2.1f);
	Sun->SetLightColor(Kind == EBattleStage::Club ? FLinearColor(0.84f, 0.78f, 1.f) : Kind == EBattleStage::Mine ? FLinearColor(0.96f, 0.86f, 0.70f) : Kind == EBattleStage::Cave ? FLinearColor(0.88f, 0.90f, 1.f) : FLinearColor(1.f, 0.96f, 0.90f));
	if (auto* Overhead = Stage->FindComponentByClass<UPointLightComponent>())
	{
		Overhead->SetRelativeLocation(ARENA + FVector(0, -300, 680)); Overhead->SetAttenuationRadius(4800);
		Overhead->SetIntensity(Kind == EBattleStage::Club ? 7500 : Kind == EBattleStage::Mine ? 19000 : Kind == EBattleStage::Cave ? 15000 : 14000);
		Overhead->SetLightColor(Kind == EBattleStage::Club ? FLinearColor(0.76f, 0.66f, 1.f) : Kind == EBattleStage::Mine ? FLinearColor(1.f, 0.84f, 0.60f) : Kind == EBattleStage::Cave ? FLinearColor(0.78f, 0.85f, 1.f) : FLinearColor(1.f, 0.94f, 0.85f));
	}
	auto* Fill = NewObject<UPointLightComponent>(Stage); Fill->SetMobility(EComponentMobility::Movable); Fill->SetupAttachment(Stage->GetRootComponent());
	Fill->SetRelativeLocation(ARENA + FVector(0, 420, 320)); Fill->SetIntensityUnits(ELightUnits::Unitless); Fill->SetAttenuationRadius(4800);
	Fill->SetIntensity(Kind == EBattleStage::Club ? 4800 : Kind == EBattleStage::Mine ? 9500 : 7000); Fill->SetCastShadows(false);
	Fill->SetLightColor(Kind == EBattleStage::Club ? FLinearColor(0.88f, 0.84f, 1.f) : Kind == EBattleStage::Mine ? FLinearColor(0.95f, 0.85f, 0.72f) : Kind == EBattleStage::Cave ? FLinearColor(0.86f, 0.90f, 1.f) : FLinearColor(1.f, 0.96f, 0.92f));
	Fill->RegisterComponent();
	if (InACave(Kind))
	{
		const bool bRed = Kind == EBattleStage::CaveRed; Sun->SetIntensity(bRed ? 2.5f : 2.6f);
		if (auto* Overhead = Stage->FindComponentByClass<UPointLightComponent>()) { Overhead->SetRelativeLocation(ARENA + FVector(0, -300, 540)); Overhead->SetIntensity(bRed ? 12000 : 13000); Overhead->SetLightColor(bRed ? FLinearColor(1, 0.82f, 0.66f) : FLinearColor(0.8f, 0.86f, 1)); }
		Fill->SetIntensity(9000); if (bRed) { Sun->SetLightColor(FLinearColor(1, 0.88f, 0.78f)); Fill->SetLightColor(FLinearColor(1, 0.9f, 0.82f)); }
		const struct { FVector At; float Power, Reach; FLinearColor Ink; } Glows[2][3] = { // the passage's end; the crystals or the embers
			{ { FVector(1040, -3600, 240), 6000, 1500, FLinearColor(0.5f, 0.8f, 1) }, { FVector(-700, -1300, 70), 500, 500, FLinearColor(0.25f, 0.8f, 0.9f) }, { FVector(870, -1160, 70), 500, 500, FLinearColor(0.3f, 0.65f, 1) } },
			{ { FVector(900, -3500, 200), 5000, 1400, FLinearColor(1, 0.42f, 0.18f) }, { FVector(-700, -1000, 50), 700, 500, FLinearColor(1, 0.36f, 0.12f) }, { FVector(860, -1100, 50), 700, 500, FLinearColor(1, 0.36f, 0.12f) } } };
		for (const auto& G : Glows[bRed])
		{
			auto* Glow = NewObject<UPointLightComponent>(Stage); Glow->SetMobility(EComponentMobility::Movable); Glow->SetupAttachment(Stage->GetRootComponent()); Glow->SetRelativeLocation(ARENA + G.At); Glow->SetIntensityUnits(ELightUnits::Unitless);
			Glow->SetAttenuationRadius(G.Reach); Glow->SetIntensity(G.Power); Glow->SetLightColor(G.Ink); Glow->SetCastShadows(false); Glow->RegisterComponent();
		}
	}
	if (Kind == EBattleStage::Mine) for (const float Side : { -1.f, 1.f }) // warm mine lanterns on timber posts
	{
		auto* Lamp = NewObject<UPointLightComponent>(Stage); Lamp->SetMobility(EComponentMobility::Movable); Lamp->SetupAttachment(Stage->GetRootComponent()); Lamp->SetRelativeLocation(ARENA + FVector(Side * 1020, -1350, 290)); Lamp->SetIntensityUnits(ELightUnits::Unitless);
		Lamp->SetAttenuationRadius(1300); Lamp->SetIntensity(3200); Lamp->SetLightColor(FLinearColor(1.f, 0.72f, 0.34f)); Lamp->SetCastShadows(false); Lamp->RegisterComponent();
	}
}

void ARemasterGame::Seek() // out of the menu; and again when the question of a player without a Pokemon is answered
{
	if (bLending) { bLending = false; if (!Chosen) return; Lent = { Dex.Make(Chosen, 5, Luck) }; LentBag = { { 4, 5 } }; }
	else if (!Story.Party.Num() && !Lent.Num())
	{
		TArray<FString> Names = { TEXT("Not now") }; TArray<int> Numbers = { 0 }; for (int K : Dex.Starters) { Names.Insert(Dex.Kinds[K].Name, Names.Num() - 1); Numbers.Insert(K, Numbers.Num() - 1); }
		Say({ Story.Name + TEXT(" has no Pok\u00E9mon yet.\nBorrow one for this battle?") }); Ask(Names, Numbers, 0, 0); bLending = true; return;
	}
	FParse::Value(FCommandLine::Get(), TEXT("-Foe="), Foe); // for tests
	ClearTravel();
	TArray<FSoftObjectPath> Paths; BattleAssets(Paths);
	TravelAhead = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
	Turning = 1; bWon = false; Speaker->Music(Tune(), false, 0); Versus = Foe && (Tune() == TUNE_LEADER || Tune() == TUNE_RIVAL) && Dex.Faces.Contains(Dex.Trainers[Foe].Look) ? 0 : -1;
}

int ARemasterGame::Tune() const { return CupTune ? CupTune : !Foe ? TUNE_WILD : Dex.Trainers[Foe].Name == TEXT("Hugh") ? TUNE_RIVAL : Dex.Trainers[Foe].Kind == TEXT("Leader") ? TUNE_LEADER : TUNE_TRAINER; }

void ARemasterGame::Settle() // the money of a battle that is over; still to be said
{
	const auto Tell = [&](const TCHAR* What, int Sum) { FSaid P = Dex.Said[What]; for (FString& S : P) { S.ReplaceInline(TEXT("{w0}"), *Story.Name); S.ReplaceInline(TEXT("{w1}"), *FString::FromInt(Sum)); } Fight->Shows.Add({ EShow::Say, 0, 0, 0, P }); };
	if (Fight->End == FBattle::EEnd::Won && Foe) { int Sum = 0; for (int By : { Foe, Foe2 }) if (By) { const FTrainer& T = Dex.Trainers[By]; Sum += T.Money * 4 * T.Team.Last()[1]; } if (Fight->Rich()) Sum *= 2; Story.Money += Sum; if (Sum) Tell(TEXT("won"), Sum); }
	if (Fight->End == FBattle::EEnd::Won && Fight->Coins) { if (Fight->Rich()) Fight->Coins *= 2; Story.Money += Fight->Coins; Tell(TEXT("picked_up"), Fight->Coins); }
	if (Fight->End != FBattle::EEnd::Lost || Lent.Num()) return;
	const int By[] = { 8, 16, 24, 36, 48, 64, 80, 100, 120 }; int Level = 1; for (const FMon& M : Story.Party) Level = FMath::Max(Level, M.Level);
	const int Sum = FMath::Min(Story.Money, Level * By[FMath::Min(8, Story.Badges.Num())]); Story.Money -= Sum; Tell(Foe ? TEXT("paid") : TEXT("panic"), Sum); Tell(TEXT("lost"), 0);
}

void ARemasterGame::Wake() // after a lost battle, where they were healed last
{
	for (FMon& M : Story.Party) Dex.Heal(M);
	Going = Story.RestZone; Arrive = Story.RestAt; ArriveFacing = SOUTH;
}

void ARemasterGame::Open()
{
	OwnRules(); Dex.Player = Story.Name; const int Seed = Luck.RandHelper(1 << 30);
	const EBattleStage Where = StageFor(Zone, bOutside, bSurfing || WildKind > 0, &Dex);
	const ECombatWeather Outside = WantedWeather == EWeather::Rain ? ECombatWeather::Rain : WantedWeather == EWeather::Snow ? ECombatWeather::Hail : WantedWeather == EWeather::Sand ? ECombatWeather::Sand : ECombatWeather::Clear;
	if (int Kind = 0; FParse::Value(FCommandLine::Get(), TEXT("-Wild="), Kind)) { Met = Dex.Make(Kind, 20, Luck); bMet = true; } // for tests
	Fight = Pairing(Seed, Outside); if (!Fight) Fight = Foe ? MakeUnique<FBattle>(Dex, Team(), Foe, Seed, Outside) : MakeUnique<FBattle>(Dex, Team(), bMet ? Met : Dex.Meet(Luck, Zone, WildKind), Seed, Outside); bMet = false; WeatherOnStage.Reset();
	if (Outside != ECombatWeather::Clear) { WeatherOnStage = Outside; FMemory::Memzero(WeatherMix); WeatherMix[Outside == ECombatWeather::Rain ? (int)EWeather::Rain : Outside == ECombatWeather::Hail ? (int)EWeather::Snow : (int)EWeather::Sand] = 0.75f; }
	Fight->Place = InACave(Where) || Where == EBattleStage::Mine ? FBattle::InCave : Where == EBattleStage::Water ? FBattle::OnWater : Where == EBattleStage::Marsh ? FBattle::InPuddle : Where == EBattleStage::Desert || Where == EBattleStage::Volcano ? FBattle::OnPlain : Where == EBattleStage::Clearing || Where == EBattleStage::Ranch || Where == EBattleStage::Lostlorn ? FBattle::InGrass : FBattle::InTown;
	Fight->bMegaRing = Dex.MegaRing > 0 && Bag().FindRef(Dex.MegaRing) > 0;
	Fight->Owned = &Story.Caught; Fight->bNight = Night(); Fight->bDemo = bDemo; Fight->bSet = Options.bSet; bToName = false; Thrower[0] = bDemo ? 1000 : OwnBack(); Thrower[1] = Fight->Partner ? Backs(Fight->Partner) : -1; bDemo = false;
	Levels.Reset(); for (const FMon& M : Story.Party) Levels.Add(M.Level);
	Clearing(); // shortcut: also in caves, rooms and on beaches; when the story gets to one
	const TCHAR* Stand = STAGE_STANDS[(int)Where];
	for (int Who = 0; Who < (Fight->bDouble ? 4 : 2); Who++) { FFighter& F = Fighters[Who]; F = FFighter(); F.Earth = Figure(Stand); F.Earth->SetRelativeLocationAndRotation(Spot(Who, 2) - FVector(0, 20, 0), FRotator::ZeroRotator); const float Wide = (Who & 1 ? 3.1f : 3.5f) * (Fight->bDouble ? 0.74f : 1.f); F.Earth->SetRelativeScale3D(FVector(Wide, Wide, 1)); /* with four out, two patches lie side by side and must not meet */ F.Earth->SetCastShadow(false); F.Earth->SetVisibility(true); }
	const auto Person = [&](int Look) -> UStaticMeshComponent* { if (!Dex.Faces.Contains(Look)) return nullptr; const FString Name = FString::Printf(TEXT("t%d"), Look); UStaticMeshComponent* C = Figure(Look < 3000 ? Name : FString(TEXT("t0"))); UMaterialInstanceDynamic* D = C->CreateDynamicMaterialInstance(0); D->SetScalarParameterValue(TEXT("Frames"), Dex.Faces[Look][0].Frames); if (Look >= 3000) D->SetTextureParameterValue(TEXT("Tex"), ShinyPicture(Name, TEXT("backs"))); return C; };
	for (int i = 0; i < 2; i++) { const int By = i ? Foe2 : Foe; Face[i] = By ? Person(Dex.Trainers[By].Look) : nullptr; FaceAt[i] = FaceTo[i] = 1; Me[i] = Person(Thrower[i]); MeAt[i] = MeTo[i] = 0; MeTime[i] = -1; } FaceTime = 0;
	LastPrompt = FocusKey = -1; WildEntry = 0; Sparks.Reset(); MoveShow = MoveHit = {}; Jolt = ShotLeft = 0; bCut = true; Parade = Face[0] ? 0 : -1;
	Ball = Figure(TEXT("ball")); Ball2 = Figure(TEXT("ball")); BallTime = -1; BallDim = BallPull = 0; bGotcha = false; Dimmed.Reset(); Board = EBoard::None; Showing = 0; Beat = 0.5f; Rest = 0; FMemory::Memzero(Picked); LastMove[0] = LastMove[1] = Asking = MegaTo = 0; MegaWho = -1; bMegaArmed = false; Pages.Reset(); Log.Reset();
	BattleFx = MakeShared<FBattleFieldFx>(); BattleFx->Reset(*this, Stage);
	if (Parade >= 0)
	{
		// Setup events may come before the challenge. Preserve them for normal playback.
		const int Challenge = Fight->Shows.IndexOfByPredicate([](const FShow& Event)
		{
			return Event.What == EShow::Say && !Event.Pages.IsEmpty();
		});
		FString Line;
		if (Challenge != INDEX_NONE)
		{
			Line = FString::Join(Fight->Shows[Challenge].Pages, TEXT("\n"));
			Fight->Shows.RemoveAt(Challenge);
		}
		Log.Add({ Line });
	}
	Hero.Quad->SetHiddenInGame(true); for (FFigure& F : People) F.Quad->SetHiddenInGame(true);
	UE_LOG(LogRemasterBattle, Display, TEXT("%s %s, level %d, %d HP, against %s, level %d"), Foe ? *Dex.Trainers[Foe].Name : TEXT("wild"), *Dex.Name(Fight->Wild), Fight->Wild.Level, Fight->Wild.Now, *Dex.Name(Fight->Mon(0)), Fight->Mon(0).Level);
}

void ARemasterGame::Close()
{
	const TCHAR* Ends[] = { TEXT("no"), TEXT("won"), TEXT("lost"), TEXT("away"), TEXT("caught") };
	if (Fight->End == FBattle::EEnd::Caught && !Lent.Num()) Story.Keep(Dex, Fight->Wild);
	if (Fight->End != FBattle::EEnd::Lost && Alongside()) for (FMon& Own : Story.Party) Dex.Heal(Own); // whoever walks along sees to them, as Bianca promises
	CountCup(); bTook = Fight->End == FBattle::EEnd::Caught; bWon = Foe ? Fight->End == FBattle::EEnd::Won : Fight->End != FBattle::EEnd::Lost; if (Fight->End == FBattle::EEnd::Lost && !Foe && !Lent.Num()) Wake(); // against a trainer the story goes on first
	const FMon& M = Team()[0]; UE_LOG(LogRemasterBattle, Display, TEXT("battle over: %s; first is %s, level %d, %d of %d HP; %d in the party, %d balls"), Ends[(int)Fight->End], *Dex.Name(M), M.Level, M.Now, Dex.Most(M), Story.Party.Num(), Story.Bag.FindRef(4));
	Count(4); for (const auto& P : Fight->Tally) if (P.Key == 26) CountToday(26, 10051, P.Value); else Count(P.Key, P.Value); if (Fight->End == FBattle::EEnd::Caught) CountCatch(WildKind == 2);
	NavEnds(Fight->End == FBattle::EEnd::Won || Fight->End == FBattle::EEnd::Caught); Ripen();
	for (FFighter& F : Fighters) { if (F.Quad) F.Quad->DestroyComponent(); if (F.Earth) F.Earth->DestroyComponent(); F = FFighter(); }
	Speaker->Music(FieldMusic(), true);
	Stage->Destroy(); Stage = Field; Field = nullptr; Stage->SetActorHiddenInGame(false); if (Day) Day->SetActorHiddenInGame(false); Above = nullptr; SunScale = SkyScale = 1; LitFor = -1; Camera->PostProcessSettings = FieldLook; Ball = Ball2 = nullptr; BallTime = -1; Dimmed.Reset(); for (int i = 0; i < 2; i++) Face[i] = Me[i] = nullptr; Sparks.Reset(); Parade = Versus = -1; Fight.Reset(); Foe = Foe2 = Ally = 0; bPaired = false; Lent.Reset(); Pages.Reset(); Board = EBoard::None;
	if (BattleFx) { BattleFx->Close(); BattleFx.Reset(); }
	Hero.Quad->SetHiddenInGame(false); for (FFigure& F : People) F.Quad->SetHiddenInGame(false); WildKind = 0;
}

// ---- time ----

void ARemasterGame::Play(float Seconds)
{
	const int Prompt = Pages.Num() ? -1 : OnShow != EScreen::None ? 200 + int(OnShow) : Lesson ? (bLessonAsk ? 101 : 100) : int(Board) + 16 * Asking;
	PromptAge = Prompt == LastPrompt ? PromptAge + Seconds : 0;
	LastPrompt = Prompt;
	const int Key = int(Board) * 16 + Row;
	FocusAge = Key == FocusKey ? FocusAge + Seconds : 0; FocusKey = Key;
	WildEntry = FMath::Max(0.f, WildEntry - Seconds);
	const bool bSkipMega = MegaWho >= 0 && (Confirm() || Cancel() || Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("R"), TEXT("Gamepad_FaceButton_Left")));
	if (MegaTo && (bSkipMega || Beat - Seconds <= MEGA_TIME - MEGA_BREAK)) RevealMega();
	Clock += Seconds; Stand(Seconds);
	if (bSkipMega) { MegaWho = -1; Beat = ShotLeft = 0; return; }
	if (MegaWho >= 0 && Beat <= Seconds) MegaWho = -1;
	const auto Weak = [&](const FFighter& Own) { return Own.Quad && Own.Mon.Now > 0 && Own.Hp * 5 <= Dex.Most(Own.Mon); };
	if (Parade >= 0) { Parade = Confirm() && Parade > 1.65f ? FMath::Max(Parade + Seconds, PARADE - 0.4f) : Parade + Seconds; if (Parade < PARADE) return; Parade = -1; }
	if (bWon) Speaker->Music(!Foe ? TUNE_WON : Tune() == TUNE_LEADER ? TUNE_BEAT_LEADER : TUNE_BEAT); else if (Weak(Fighters[0]) || (!Ally && Weak(Fighters[2]))) Speaker->Music(TUNE_PINCH, false, 0.1f); else Speaker->Music(Tune(), true, 0.1f);
	if (Pages.Num())
	{
		const bool bAll = Shown >= Letters(Pages[Page]), bPress = Confirm() || Cancel(); Shown = bPress ? 9999 : Shown + Seconds * Reads(); if (!bAll) return;
		Rest += Seconds; if (Rest < (bPress ? 0.22f : bGotcha ? 2.1f : 0.8f)) return; // goes on by itself, as battles do
		Rest = 0; if (++Page < Pages.Num()) { Shown = 0; if (TalkName.IsEmpty()) Log.Add({ Pages[Page] }); return; }
		Pages.Reset(); if (Lesson || OnShow != EScreen::None || Board != EBoard::None) return;
	}
	if (Lesson) { if (PromptAge >= 0.42f) PlayLesson(); return; }
	if (OnShow == EScreen::NewEntry) return Registering(Seconds);
	if (OnShow != EScreen::None) { Wipe = FMath::Min(1.f, Wipe + Seconds * 6); if (PromptAge >= 0.28f) PlayScreen(); return; }
	Beat -= Seconds; while (Beat <= 0 && !Lesson && !Pages.Num() && Showing < Fight->Shows.Num()) Show(Fight->Shows[Showing++]);
	if (Beat > 0 || Lesson || Pages.Num()) return;
	if (Fight->End != FBattle::EEnd::No && Board == EBoard::None) { if (bToName) { bToName = false; Board = EBoard::Name; Row = 0; } else Turning = -1; return; }
	if (Board == EBoard::None && Fight->bDemo) return Teach();
	if (Fight->bDouble && Board == EBoard::None && !Fight->bMustSwitch && AskPair()) return;
	if (!Fight->bDouble && Fight->Goes()) { Fight->Fight(-1); return FinishChoice(); }
	if (Board == EBoard::None) { Board = Fight->bMustSwitch ? EBoard::Party : Fight->bOffers ? EBoard::Offer : EBoard::Commands; Row = FMath::Max(0, Cells().IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); return; }
	if (PromptAge >= (Board == EBoard::Offer ? 0.8f : Board == EBoard::Name || Board == EBoard::Party ? 0.55f : 0.24f)) Choose();
}

void ARemasterGame::DressFighter(int Who)
{
	FFighter& F = Fighters[Who]; if (F.Quad) F.Quad->DestroyComponent(); const int Index = F.Seen(); const FDex::FPicture& Q = PictureOf(Dex, Index, Who); const FString Name = FString::Printf(TEXT("%d%s"), Index, Who & 1 ? TEXT("f") : TEXT("b"));
	F.Quad = Figure(&Q == &StandIn ? FString() : Name);
	F.Look = &Q == &StandIn ? nullptr : F.Quad->CreateDynamicMaterialInstance(0); if (F.Look) F.Look->SetScalarParameterValue(TEXT("Frames"), Q.Frames); Dye(F.Look, F.Mon, Name);
}

void ARemasterGame::RevealMega()
{
	FFighter& F = Fighters[MegaWho]; const int Form = MegaTo; MegaTo = 0; F.bMega = true;
	if (&PictureOf(Dex, Form, MegaWho) != &StandIn) { F.Mega = Form; F.Time = 0; DressFighter(MegaWho); }
	if (Speaker->Cry(Form) <= 0) Speaker->Cry(F.Mon.Index);
}

void ARemasterGame::Show(const FShow& S)
{
	FFighter& F = Fighters[S.Who]; const auto Part = [&](int Exp) { const TArray<int>& G = Dex.Growth[Dex.Kinds[F.Mon.Index].Growth]; const int L = F.Mon.Level; return L >= 100 ? 0 : FMath::Clamp(float(Exp - G[L]) / (G[L + 1] - G[L]), 0.f, 1.f); }; const auto Shine = [&](int Row) { F.Effect = Row; F.EffectTime = 0; };
	if (BattleFx) BattleFx->OnShow(*this, S);
	switch (S.What)
	{
	case EShow::Say: bGotcha = Showing > 1 && Fight->Shows[Showing - 2].What == EShow::Caught; if (Fight->End == FBattle::EEnd::Away) Speaker->Play(SE_FLEE);
	{ const FShow* Then = Showing < Fight->Shows.Num() ? &Fight->Shows[Showing] : nullptr; Say(S.Pages); if (Foe && S.B < 0) TalkName = Dex.Trainers[S.B == -3 && Foe2 ? Foe2 : Foe].Name; Rest = 0; if (Then && Then->What == EShow::Come && !(Then->Who & 1)) MeTo[Then->Who && Ally] = 1; if (TalkName.IsEmpty()) Log.Add({ Pages[0], Then && Then->What == EShow::Act ? Then->Who : -1 }); } for (const FString& P : S.Pages) UE_LOG(LogRemasterBattle, Display, TEXT("  %s"), *P.Replace(TEXT("\n"), TEXT(" "))); break;
	case EShow::Come:
	{
		const bool bIts = S.Who & 1; const int Own = S.Who && Ally; if (bIts) { FaceTo[S.Who == 3 && Foe2] = 1; if (!Fight->bDemo) Story.Seen.Add(S.Mon.Index); } // steps back, and stays
		if (!bIts || Foe) { F.Came = bIts ? LET_GO : 0; F.bDown = false; if (!bIts) { MeTo[Own] = 1; MeTime[Own] = 0; } } else { F.Came = -1; WildEntry = 0.68f; ShotAt = S.Who; ShotLeft = 1.16f; Speaker->Cry(S.Mon.Index); }
		F.Impact = F.Recovery = F.Promotion = F.ExpDuration = 0; F.Mon = S.Mon; F.Hp = S.Mon.Now; F.Exp = F.ExpTo = Part(S.Mon.Exp); F.Size = F.SizeTo = bIts && !Foe; F.Lunge = F.LungeTo = 0; F.Effect = -1; F.Sunk = F.SunkTo = 0; F.Shape = 0; F.bMega = S.B != 0; F.Mega = S.B && &PictureOf(Dex, S.B, S.Who) != &StandIn ? S.B : 0; DressFighter(S.Who); DressBall(S.Who > 1 ? Ball2 : Ball, S.Mon.Ball);
		Beat = F.Came < 0 ? 1.12f : OPENS + FALLS + 0.45f - F.Came; if (Showing < Fight->Shows.Num() && Fight->Shows[Showing].What == EShow::Come && (Fight->Shows[Showing].Who ^ S.Who) == 2) Beat = 0.16f; break; // two at once
	}
	case EShow::Beaten: FaceTo[S.Who == 3 && Foe2] = 0; Beat = 0.4f; break;
	case EShow::Leave: F.SizeTo = 0; Scatter(Spot(S.Who, 90), FLinearColor(1, 0.25f, 0.2f), 16, 160, 0); Beat = 0.35f; break;
	case EShow::Mega:
		MegaWho = S.Who; MegaTo = S.A; Beat = MEGA_TIME;
		if (Options.bScenes) { ShotAt = S.Who; ShotLeft = Beat; }
		else { RevealMega(); MegaWho = -1; Beat = 0.1f; }
		break;
	case EShow::Act: StartMoveShow(S); break;
	case EShow::Hit: Speaker->Play(S.A > 16 ? SE_STRONG : S.A < 16 ? SE_WEAK : SE_HIT); F.Hurt = 1; F.bCriticalTag = S.B != 0; F.Impact = 1; HitMoveShow(S); break;
	case EShow::Dodge: if (!Options.bScenes) break; F.Dodge = 1; Speaker->Play(SE_THROW); Puff(Spot(S.Who, 8), 70); Beat = 0.5f; break;
	case EShow::Stat: Speaker->Play(S.A ? 1566 : 1568); for (int i = 0; i < 18; i++) Sparks.Add({ Spot(S.Who, S.A ? 0 : 170) + FVector(Any(-90.f, 90.f), 40, 0), FVector(0, 0, S.A ? 190 : -190), 0.8f, 0.8f, Any(4.f, 9.f), 0, S.A ? FLinearColor(1, 0.5f, 0.15f) : FLinearColor(0.25f, 0.5f, 1), 0 }); Shine(S.A ? 20 : 21); Beat = 0.68f; break;
	case EShow::Hp: if (S.A < F.Mon.Now && F.Impact <= 0) { F.bCriticalTag = false; F.Impact = 1; } if (S.A > F.Mon.Now) { F.Recovery = 1; Shine(19); Speaker->Play(SE_HEAL); } Beat = 0.25f + FMath::Abs(F.Hp - S.A) / Dex.Most(F.Mon) / 1.5f; F.Mon.Now = S.A; break;
	case EShow::Status: F.Mon.Status = (EStatus)S.A; break;
	case EShow::Shape: F.Shape = S.B && &PictureOf(Dex, S.A, S.Who) == &StandIn ? S.B : S.A; DressFighter(S.Who); Scatter(Spot(S.Who, 90), FLinearColor(0.9f, 0.9f, 1), 24, 160, 0); Beat = 0.5f; break;
	case EShow::Hide: F.SunkTo = S.A; Puff(Spot(S.Who, 8), S.Who & 1 ? 90 : 120); Beat = 0.4f; break;
	case EShow::Places: { FFighter& With = Fighters[S.Who ^ 2]; Swap(F, With); Swap(F.Earth, With.Earth); for (int W : { S.Who, S.Who ^ 2 }) Puff(Spot(W, 8), 110); Beat = 0.5f; break; }
	case EShow::Weather: WeatherOnStage = ECombatWeather(S.A); break;
	case EShow::Faint: Speaker->Play(SE_FAINT); bWon |= (S.Who & 1) && Fight->End == FBattle::EEnd::Won; F.SunkTo = 1; Scatter(Spot(S.Who, 70), FLinearColor(0.35f, 0.65f, 1), 40, 130, -40); ShotLeft = 0; Beat = 0.8f; break;
	case EShow::Ball: // in the lesson Bianca is seen throwing, and the Ball leaves their hand (BallTime: below 0 till then)
		if (Me[0]) { MeTo[0] = 1; MeTime[0] = 0; } StartCatch(S, Me[0] ? LET_GO : 0, Me[0] ? FVector(-150, 185, 225) + (Fight->bDouble ? EYE4 - EYE : FVector::ZeroVector) : Spot(0, 150)); break;
	case EShow::Caught: bWon = true; Speaker->Play(JINGLE_CAUGHT, true); break;
	case EShow::Exp:
		F.ExpStart = F.Exp; F.ExpTo = FMath::Clamp(Part(S.A), 0.f, 1.f); F.ExpTime = 0;
		F.ExpDuration = 0.62f + FMath::Abs(F.ExpTo - F.Exp) * 0.85f; if (F.ExpTo > F.Exp) Speaker->Play(SE_EXP, false, F.ExpDuration); // as long as the bar moves, as in Black 2
		Beat = F.ExpDuration + 0.12f; break;
	case EShow::Level: F.Promotion = 1; F.ExpDuration = 0; Beat = 1.3f; Scatter(Spot(S.Who, 40), FLinearColor(1, 1, 0.8f), 30, 150, -120); ShotAt = S.Who; ShotLeft = 1.4f; Speaker->Play(JINGLE_LEVEL, true); F.Mon = S.Mon; F.Hp = S.Mon.Now; F.Exp = F.ExpTo = 0; break;
	case EShow::Learn: StartLesson(S.A, S.B); break;
	case EShow::Dex: OpenRegister(S.A); Beat = 0.1f; break;
	}
}

void ARemasterGame::Stand(float Seconds)
{
	const auto To = [&](float& V, float Goal, float Rate) { V = FMath::FInterpConstantTo(V, Goal, Seconds, Rate); };
	Catching(Seconds);
	Drift(Seconds); ShotLeft -= Seconds;
	const FVector Near = Fight->bDouble ? EYE4 - EYE : FVector::ZeroVector;
	for (int i = 0; i < 2; i++) if (Me[i])
	{
		To(MeAt[i], MeTo[i], 3); if (MeTime[i] >= 0 && (MeTime[i] += Seconds) > LET_GO + 0.45f) MeTo[i] = 0; if (MeAt[i] <= 0) MeTime[i] = -1;
		const FDex::FPicture& Q = Dex.Faces[Thrower[i]][0]; Cast<UMaterialInstanceDynamic>(Me[i]->GetMaterial(0))->SetScalarParameterValue(TEXT("Frame"), MeTime[i] < 0 ? 0 : Q.At(FMath::Min(MeTime[i] * 60, Q.Long - 1.f)));
		const float Out = FMath::Square(1 - MeAt[i]); constexpr float Cm = 1.6f; // from the side, where the screen ends
		Me[i]->SetRelativeTransform(FTransform(Upright(), Near + FVector(-205 + 105 * i - 620 * Out, 190 - 10 * i, 22 + Q.Size.Y * Cm / 2), FVector(Q.Size.X * Cm, Q.Size.Y * Cm, 100) / 100)); Me[i]->SetVisibility(MeAt[i] > 0);
	}
	FaceTime += Seconds * 60;
	for (int i = 0; i < 2; i++) if (Face[i])
	{
		To(FaceAt[i], FaceTo[i], 2.5f); const FDex::FPicture& Q = Dex.Faces[Dex.Trainers[i ? Foe2 : Foe].Look][0]; const float Tall = PIXEL / FMath::Cos(FMath::DegreesToRadians(LOW)); // moves once, then stands
		Cast<UMaterialInstanceDynamic>(Face[i]->GetMaterial(0))->SetScalarParameterValue(TEXT("Frame"), Q.At(FMath::Min(FaceTime, Q.Long - 1.f)));
		FVector P = (Foe2 || !Fight->bDouble ? Spot(i * 2 + 1, 0) : Mid(1, 0)) + FVector(0, 0, (Q.Box.Max.Y - Q.Size.Y / 2.f) * Tall); const float Back = FMath::Min(FaceAt[i], 1.f); P.Z -= Back * (Dex.Trainers[i ? Foe2 : Foe].Look == 58 ? 4.4f : 0.35f) * Tall; P += FVector((Fight->bDouble ? Foe2 ? 150 : 0 : 190) * Back + 1400 * (FaceAt[i] - Back), -330 * Back, 0); P.X -= ((Q.Box.Min.X + Q.Box.Max.X) / 2.f - Q.Size.X / 2.f) * PIXEL;
		Face[i]->SetRelativeTransform(FTransform(Upright(), P, FVector(Q.Size.X * PIXEL, Q.Size.Y * Tall, 100) / 100)); Face[i]->SetVisibility(true);
	}
	for (int Who = 0; Who < 4; Who++)
	{
		FFighter& F = Fighters[Who]; if (!F.Quad) continue; const bool bIts = Who & 1; UStaticMeshComponent* Thrown = Who > 1 ? Ball2 : Ball;
		float Up = 0;
		if (F.Came >= 0) // its Ball flies, opens high up, and it drops
		{
			const float Was = F.Came; F.Came += Seconds; const auto Past = [&](float T) { return Was < T && F.Came >= T; }; const FVector Apex = Spot(Who, HIGH + 60);
			if (Past(LET_GO) || (bIts && Was == LET_GO)) Speaker->Play(SE_THROW);
			const float T = (F.Came - LET_GO) / (OPENS - LET_GO); constexpr float Side = 96;
			if (T >= 0) Thrown->SetRelativeTransform(FTransform(Upright(-T * 5 * PI), FMath::Lerp(bIts ? (Fight->bDouble && !Foe2 ? Mid(1, 150) - FVector(150, 0, 0) : Spot(Who, 150)) + FVector(190, -320, 0) : Near + FVector(-150 + (Who && Ally ? 105 : 0), 185, 225), Apex, T) + FVector(0, 0, FMath::Sin(PI * T) * 60), FVector(Side, Side, 100) * (bIts ? 1 : FMath::Lerp(0.4f, 1.f, T)) / 100));
			Thrown->SetVisibility(T >= 0 && T < 1);
			if (Past(OPENS)) { Speaker->Play(SE_OUT); Speaker->Cry(F.Mon.Index); F.SizeTo = 1; F.Size = 0.3f; Scatter(Apex, FLinearColor(0.75f, 0.9f, 1), 34, 330, 0); for (int i = 0; i < 9; i++) { const float A = 2 * PI * (i + Any(0.f, 1.f) * 0.6f) / 9; Sparks.Add({ Apex, FVector(FMath::Cos(A), 0, FMath::Sin(A)) * 900, 0.35f, 0.35f, 5, 0, FLinearColor(0.85f, 0.95f, 1), 2 }); } }
			Up = HIGH * (1 - FMath::Square(FMath::Clamp((F.Came - OPENS) / FALLS, 0.f, 1.f)));
			if (Past(OPENS + FALLS)) { Speaker->Play(SE_BUMP); Jolt = 0.7f; Puff(Spot(Who, 8), bIts ? 90 : 120); }
			if (F.Came > OPENS + FALLS + 0.15f) F.Came = -1;
		}
		To(F.Lunge, F.LungeTo, F.LungeTo ? 3.8f : 3); if (F.Lunge >= 1 && (F.Stayed += Seconds) > 0.42f) F.LungeTo = 0;
		To(F.Hp, F.Mon.Now, Dex.Most(F.Mon) * 1.5f); To(F.Impact, 0, F.bCriticalTag ? 1.35f : 2.6f); To(F.Recovery, 0, 1.25f); To(F.Promotion, 0, 0.75f);
		if (F.ExpDuration > 0)
		{
			F.ExpTime += Seconds;
			F.Exp = FMath::Lerp(F.ExpStart, F.ExpTo, FMath::SmoothStep(0.f, F.ExpDuration, F.ExpTime));
			if (F.ExpTime >= F.ExpDuration) { F.ExpDuration = 0; if (F.ExpTo >= 1 && F.ExpStart < 1) Speaker->Play(SE_EXP_FULL); }
		}
		 To(F.Size, F.SizeTo, 4); To(F.Sunk, F.SunkTo, 2.5f); To(F.Act, 0, F.Category == 2 ? 2 : 3.3f); To(F.Hurt, 0, 3); To(F.Dodge, 0, 1.35f); F.EffectTime += Seconds;
		const FDex::FPicture& Q = PictureOf(Dex, F.Seen(), Who); const FIntRect& Box = Q.Box; const float Pixel = Cm(Who), Tall = Pixel * F.Size * (1 - F.Sunk) / FMath::Cos(FMath::DegreesToRadians(LOW)), Wide = Pixel * F.Size * (1 - F.Sunk * 0.6f);
		if (F.Mon.Status != EStatus::Frozen && F.SunkTo == 0) F.Time += Seconds * (F.Mon.Status == EStatus::Well ? 60 : 30); // slower when it is not well
		if (F.Look) F.Look->SetScalarParameterValue(TEXT("Frame"), Q.At(F.Time));
		FVector P = Spot(Who, (Box.Max.Y - Q.Size.Y / 2.f) * Tall - F.Sunk * Box.Height() * Tall * 0.3f + Up); P.X -= ((Box.Min.X + Box.Max.X) / 2.f - Q.Size.X / 2.f) * Wide; if (Who == BallAt && BallPull > 0) P = FMath::Lerp(P, BallPath(BallTime), BallPull);
		if (WildEntry > 0 && bIts && !Foe)
		{
			const float Remaining = WildEntry / 0.68f;
			P.X += 420 * Remaining * Remaining;
			P.Z += 52 * FMath::Sin(PI * Remaining);
			if (WildEntry <= Seconds) Scatter(Spot(Who, 8), FLinearColor(0.78f, 0.69f, 0.45f), 14, 80, -90);
		}
		if (F.Lunge > 0) P += (Spot(F.Whom, 0) + FVector(bIts ? 68 : -68, 45, 0) - Spot(Who, 0)) * FMath::InterpEaseInOut(0.f, 1.f, F.Lunge, 1.6f) + FVector(0, 0, FMath::Sin(PI * F.Lunge) * 130); else if (F.Category != 1) P.Z += FMath::Abs(FMath::Sin(2 * PI * F.Act)) * 14;
		if (F.Dodge > 0) // a quick hop aside, a moment there, and back
		{
			const float T = 1 - F.Dodge, Away = FMath::SmoothStep(0.f, 0.22f, T) * (1 - FMath::SmoothStep(0.62f, 1.f, T));
			P.X += (bIts ? 1 : -1) * (Fight->bDouble ? 120 : 165) * Away; P.Z += 70 * FMath::Sin(PI * FMath::Min(1.f, T / 0.3f)) + 35 * FMath::Sin(PI * FMath::Clamp((T - 0.62f) / 0.38f, 0.f, 1.f));
		}
		P.X += FMath::Sin(Clock * 60) * 9 * F.Hurt + (bIts ? 45 : -45) * FMath::Sin(PI * F.Hurt); // thrown back a little
		F.Quad->SetRelativeTransform(FTransform(Upright(), P, FVector(Q.Size.X * Wide, Q.Size.Y * Tall, 100) / 100)); F.Quad->SetVisibility(F.Size > 0.02f && F.Sunk < 0.98f && (F.Hurt <= 0 || FMath::Fmod(Clock, 0.12f) < 0.07f));
	}
	if (BattleFx) BattleFx->Tick(*this, Seconds);
}

void ARemasterGame::Aim()
{
	const bool bTwo = Fight->bDouble; const float Far = bTwo ? 330 : 0; const FFighter &Own = Fighters[Fighters[2].Came >= 0 ? 2 : 0], &Other = Fighters[Fighters[3].Came >= 0 ? 3 : 1]; const float Seconds = FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f);
	const FVector Wide = ARENA + (bTwo ? EYE4 : EYE) + FVector(FMath::Sin(Clock * 0.32f) * 55, FMath::Sin(Clock * 0.21f) * 25, FMath::Sin(Clock * 0.47f) * 10) * (bTwo ? 0.5f : 1.f); // never quite still
	FVector To = Wide; float Down = LOW, Rate = 3.2f, Blur = 5; int Of = -1;
	const float TrainerTop = Face[0] && Foe ? Dex.Faces[Dex.Trainers[Foe].Look][0].Box.Height() * PIXEL / FMath::Cos(FMath::DegreesToRadians(LOW)) : 0.f;
	if (Parade >= 0) { const float Head = FMath::Max(TrainerTop, 320.f); const float Half = FMath::Max(Head * 0.54f, 160.f); To = Mid(1, Head * 0.56f) + FVector(bTwo ? 0 : 100, Half / FMath::Tan(FMath::DegreesToRadians(NARROW / 2)) - 330, 0); Down = 0; Blur = 9; Of = 1; }
	else if (CatchShot(Wide, To, Down, Rate, Blur, Of)) {}
	else if (Own.Came >= 0 || MeTo[0] > 0 || MeTo[1] > 0) { const bool bOpen = Own.Came > LET_GO; To = Wide + FVector(bOpen ? -45 : -25, bOpen ? 110 : 40, bOpen ? 40 : 0); Down = Own.Came >= 0 && Own.Came > LET_GO && Own.Came < OPENS + FALLS ? 0.5f : LOW; Rate = 4; }
	else if (Other.Came >= 0) { To = Mid(1, FMath::Max(150.f, TrainerTop * 0.42f)) + FVector(20, FMath::Max(560.f, TrainerTop * 1.60f) + Far, 0); Down = Other.Came < OPENS + FALLS ? -4 : Face[0] ? 1.5f : 3; Rate = 5; Of = 1; }
	else if (!Own.Quad) { To = Mid(1, FMath::Max(125.f, TrainerTop * 0.42f)) + FVector(0, FMath::Max(520.f, TrainerTop * 1.62f) + Far + Clock * 2, 0); Down = Face[0] ? 1.5f : 4; Blur = 8; Rate = 5; Of = 1; }
	else if (ShotLeft > 0 && ShotAt >= 0) { To = bTwo ? Mid(ShotAt & 1, 0) + (ShotAt & 1 ? FVector(-20, 1030, 190) : FVector(60, 740, 215)) : ShotAt ? FVector(45, 260, 185) : FVector(-95, 520, 205); Down = ShotAt & 1 ? 6 : 7; Rate = 6; Of = ShotAt; }
	Eyepoint = bCut ? To : FMath::VInterpTo(Eyepoint, To, Seconds, Rate); LensDown = bCut ? Down : FMath::FInterpTo(LensDown, Down, Seconds, Rate);
	const float Yaw = Of < 0 ? FMath::RadiansToDegrees(FMath::Atan2(Eyepoint.X, 1000)) : 0; LensYaw = bCut ? Yaw : FMath::FInterpTo(LensYaw, Yaw, Seconds, Rate); bCut = false;
	const FVector Shake = FVector(FMath::Sin(Clock * 71), 0, FMath::Sin(Clock * 93)) * 13 * Jolt * Jolt;
	Frame(Eyepoint + Shake, LensDown, Of < 0 ? (bTwo ? 1230 : 1000) : FMath::Max(150., Eyepoint.Y - (Spot(Of, 0).Y - (Of == 1 && Parade >= 0 ? 330.f : 0.f))), Blur, LensYaw);
}

void ARemasterGame::Drift(float Seconds) // sparks and dust, in battle and on the way
{
	Jolt = FMath::Max(0.f, Jolt - Seconds * 2.5f);
	for (FSpark& P : Sparks) { P.Left -= Seconds; P.At += P.Go * Seconds; P.Go.Z -= P.Fall * Seconds; P.Go *= FMath::Pow(P.Kind == 1 ? 0.05f : 0.35f, Seconds); } Sparks.RemoveAll([](const FSpark& P) { return P.Left <= 0; });
}

void ARemasterGame::Scatter(FVector At, FLinearColor Ink, int Count, float Pace, float Fall)
{
	for (int i = 0; i < Count; i++) { const float A = Any(0, 2 * PI), Life = Any(0.45f, 1.f); Sparks.Add({ At + FVector(FMath::Cos(A), 0, FMath::Sin(A)) * 30, FVector(FMath::Cos(A), 0.2f, FMath::Sin(A)) * Pace * Any(0.4f, 1.3f), Life, Life, Any(4.f, 13.f), Fall, Ink, 0 }); }
}

void ARemasterGame::Puff(FVector At, float Wide) // dust where something lands
{
	for (int i = 0; i < 16; i++) { const float A = 2 * PI * (i + Any(0.f, 1.f)) / 16, Life = Any(0.35f, 0.6f); const FVector Out(FMath::Cos(A), FMath::Sin(A) * 0.4f, 0); Sparks.Add({ At + Out * Wide * 0.6f + FVector(0, 30, 0), Out * Wide * 5 + FVector(0, 0, 45), Life, Life, Any(16.f, 30.f), 0, FLinearColor(0.93f, 0.92f, 0.84f), 1 }); }
}

void ARemasterGame::Frame(FVector At, float Down, float Sharp, float Blur, float Yaw) // a low camera; Sharp: how far off the picture is in focus
{
	FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); const float Aspect = Screen.X / FMath::Max(Screen.Y, 1.);
	Camera->SetWorldLocationAndRotation(At, FRotator(-Down, -90 - Yaw, 0)); Camera->SetAspectRatio(Aspect);
	Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(NARROW / 2)) * Aspect)));
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Sharp; Camera->PostProcessSettings.DepthOfFieldSensorWidth = Blur * Aspect;
}

// ---- choosing ----

constexpr float FLEE = 0.28f; // seconds from the upper button to running

bool ARemasterGame::MegaChoice() const { return Fight->CanMega(Asking) && (!Asking || !Orders[0].bMega); }

TArray<FCell> ARemasterGame::Cells() const
{
	TArray<FCell> R;
	if (Board == EBoard::Commands) for (const TCHAR* T : { TEXT("FIGHT!"), TEXT("POK\u00E9MON"), TEXT("BAG"), TEXT("RUN") }) R.Add({ T });
	if (Board == EBoard::Moves && !Fight->Usable(Asking)) return { { Dex.Moves[165].Name, {}, Dex.Moves[165].Type } };
	if (Board == EBoard::Moves) for (const FSlot* Now : Fight->Slots(Asking))
	{
		const FSlot& L = *Now; 		const FMove& M = Dex.Moves[L.Move]; const int E = !M.Category || (Fight->bDouble && !Fight->Lone()) ? 16 : Dex.Against(M.Type, Fight->Types(Fight->Wild.Now > 0 || !Fight->bDouble ? 1 : 3), false);
		R.Add({ M.Name, FString(E == 16 ? TEXT("PP ") : TEXT("")) + FString::Printf(TEXT("%d/%d"), L.PP, M.PP), M.Type, E == 16 ? TEXT("") : E == 0 ? TEXT("No effect") : E > 16 ? TEXT("Super") : TEXT("Resist"), L.PP <= 0 || Fight->Barred(Asking, L.Move).Num() > 0 });
	}
	if (Board == EBoard::Target) return Marks();
	if (Board == EBoard::Offer || Board == EBoard::Name) R = { { TEXT("Yes") }, { TEXT("No") } };
	if (Board == EBoard::Party) for (int i = 0; i < Mine().Num(); i++) { const FMon& M = Mine()[i]; R.Add({ Dex.Name(M), FString::Printf(TEXT("Lv.%d  %d/%d"), M.Level, M.Now, Dex.Most(M)), -1, TEXT(""), M.Now <= 0 || Out(i) }); }
	return R;
}

void ARemasterGame::Choose()
{
	if (Fleeing > 0) { Shortcuts(); return; }
	const TArray<FCell> All = Cells(); const auto Go = [&](EBoard To) { Picked[(int)Board] = Row; Board = To; Row = Picked[(int)To]; const TArray<FCell> New = Cells(); if (To == EBoard::Party || !New.IsValidIndex(Row)) Row = FMath::Max(0, New.IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); };
	const auto Try = [&](int To) { if (All.IsValidIndex(To)) Row = To; }; const bool bGrid = Board == EBoard::Commands || Board == EBoard::Moves || Board == EBoard::Target; const int Was = Row, Down = bGrid ? 2 : 1;
	if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up")) || (Board == EBoard::Party && Pressed(TEXT("W"), NAME_None))) Try(Row - Down);
	if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down")) || (Board == EBoard::Party && Pressed(TEXT("S"), NAME_None))) Try(Row + Down);
	if (Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left")) && bGrid && Row % 2) Try(Row - 1);
	if (Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right")) && bGrid && Row % 2 == 0) Try(Row + 1);
	if (Board == EBoard::Moves)
	{
		if (MegaChoice() && Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("R"))) { bMegaArmed = !bMegaArmed; Speaker->Play(bMegaArmed ? SE_YES : SE_MOVE); return; }
		if (Pressed(TEXT("Gamepad_FaceButton_Left"), TEXT("C"))) bMoveCard = !bMoveCard;
		else if (Confirm()) bMoveCard = false;
		else if (Cancel() && bMoveCard) { bMoveCard = false; return; }
		else if (Cancel()) bMegaArmed = false;
	}
	if (Board == EBoard::Commands && Shortcuts()) return;
	if (Fight->bDouble && !Fight->bMustSwitch && Board != EBoard::Name) return ChooseTwo(All, Was);
	const bool bKeeps = (Board == EBoard::Offer || Board == EBoard::Name) && (Cancel() || (Confirm() && Row == 1));
	if (Cancel() && !bKeeps) { if (Board != EBoard::Commands && !Fight->bMustSwitch) Go(Fight->bOffers ? EBoard::Offer : EBoard::Commands); return; }
	if (!Confirm() && !bKeeps) return;
	switch (Board)
	{
	case EBoard::Name: Board = EBoard::None; if (bKeeps) Stow(); else OpenNaming(-1); return;
	case EBoard::Commands:
		if (Row == 0) { if (Fight->Usable() || MegaChoice()) return Go(EBoard::Moves); Fight->Fight(-1); }
		else if (Row == 2) { InList = Top = 0; return Turn(EScreen::Bag); }
		else if (Foe && Row == 3) return BattleMessage(Dex.Said[TEXT("norun")]);
		else if (Row == 1) return Go(EBoard::Party);
		else Fight->Run();
		break;
	case EBoard::Moves: if (All[Row].bOff) { const FSlot& S = *Fight->Slots(0)[Row]; return BattleMessage(S.PP > 0 ? Fight->Barred(0, S.Move) : Dex.Said[TEXT("empty")]); } Fight->Fight(Fight->Usable() ? Row : -1, bMegaArmed); break;
	case EBoard::Offer: if (!bKeeps) return Go(EBoard::Party); Fight->Switch(-1); break;
	case EBoard::Party:
		if (All[Row].bOff) return BattleMessage({ Out(Row) && Mine()[Row].Now > 0 ? All[Row].Text + TEXT(" is already\nin battle!") : All[Row].Text + TEXT(" has no energy\nleft to battle!") });
		LastMove[Fight->Asks / 2] = 0; Fight->Switch(Row); Picked[(int)EBoard::Moves] = 0; break;
	default: break;
	}
	FinishChoice();
}

// ---- items in battle, and the two buttons that save the way there ----

void ARemasterGame::UseInBattle(int Item)
{
	int& Left = (Lent.Num() ? LentBag : Story.Bag).FindChecked(Item);
	if (Item >= 1 && Item <= 4)
	{
		if (Fight->Trainer) return BattleMessage(Dex.Said[TEXT("blocked")]); if (Fight->bDouble) return GiveItem(Item, -1);
		Left--; LastItem = Item; LastFor = -1; Fight->Throw(Item); return FinishChoice();
	}
	// shortcut: the four original ball choices and single-stat X items, until the other battle item effects are implemented
	if (!Dex.BattleItem(Item)) return BattleMessage({ TEXT("You can't use this item in battle.") });
	if (Dex.XStat(Item) != INDEX_NONE)
	{
		if (Fight->bDouble) return GiveItem(Item, Fight->Member(Asking));
		if (!Fight->UseItem(Item, Fight->Active, Left)) return BattleMessage({ TEXT("It won't have any effect.") });
		LastItem = Item; LastFor = Fight->Active; return FinishChoice();
	}
	Using = Item; bGive = false; Cursor = FMath::Max(0, Fight->Member(Asking)); Turn(EScreen::Party);
}

int ARemasterGame::LastLeft() const { return LastItem && !(LastFor < 0 && Foe) ? (Lent.Num() ? LentBag : Story.Bag).FindRef(LastItem) : 0; } // no Ball at a trainer's

void ARemasterGame::UseLast() // on the same one as before, else on the one that is out
{
	if (LastFor < 0 || Dex.XStat(LastItem) != INDEX_NONE) return UseInBattle(LastItem);
	const int Out = FMath::Max(0, Fight->Member(Asking)), For = Mine().IsValidIndex(LastFor) && Fight->Helps(LastItem, LastFor) ? LastFor : Out;
	if (Fight->bDouble) return GiveItem(LastItem, For);
	if (!Fight->UseItem(LastItem, For, (Lent.Num() ? LentBag : Story.Bag).FindChecked(LastItem))) return BattleMessage({ TEXT("It won't have any effect.") });
	LastFor = For; FinishChoice();
}

bool ARemasterGame::Shortcuts()
{
	if (Fleeing > 0) // RUN is seen going down first
	{
		if ((Fleeing -= GetWorld()->GetDeltaSeconds()) > 0) return true;
		if (Fight->bDouble) Order({ FBattle::FOrder::Flee }); else { Fight->Run(); FinishChoice(); } return true;
	}
	if (Options.bQuickRun && !Foe && Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("R"))) { Row = 3; FocusAge = 0; Fleeing = FLEE; return true; }
	if (LastLeft() > 0 && Pressed(TEXT("Gamepad_FaceButton_Left"), TEXT("C"))) { UseLast(); return true; }
	return false;
}

void ARemasterGame::BattleMessage(const FSaid& What)
{
	if (What.IsEmpty()) return;
	Say(What); Rest = 0; Log.Add({ What[0] });
}

void ARemasterGame::FinishChoice()
{
	OnShow = EScreen::None; Using = 0; MoveShow = MoveHit = {}; bMegaArmed = false;
	Picked[(int)Board] = Row; Picked[(int)EBoard::Commands] = 0; Board = EBoard::None; Showing = 0; Beat = 0; Settle();
	if (Fight->End != FBattle::EEnd::Caught) return;
	if (Lent.Num()) Fight->Shows.Add({ EShow::Say, 0, 0, 0, { TEXT("(Practice with a borrowed Pok\u00E9mon:\nnothing is kept.)") } });
	else { Register(Fight->Wild.Index); if (Story.Party.Num() < 6 || Story.FreePlace() >= 0) bToName = true; else Stow(); }
}

// ---- drawing ----

void ARemasterHUD::Plate(const ARemasterGame& G, int Who, int S) // hangs over its Pokemon and points at it
{
	if (G.Throwing()) return; const TGuardValue<bool> AsIs(bPlain, true);
	const FFighter& F = G.Fighters[Who]; if (!F.Quad || F.Size < 0.9f || F.SunkTo > 0 || F.Came >= 0) return;
	const FMon& M = F.Mon; const bool bIts = Who & 1, bAimed = G.Aimed(Who); const FString Level = FString::Printf(TEXT("Lv.%d"), M.Level); const int W = FMath::Max(bIts ? 116 : 118, 24 + (M.Gender < 2 ? 13 : 0) + Wide(G.Dex.Name(M)) + Wide(Level)), H = bIts ? 32 : 45; /* wider for a long name */ FVector Head = Project(G.Spot(Who, G.Tall(Who) + (G.BattleFx && G.BattleFx->Confused(Who) ? 62 : 14)));
	if (G.Fight->bDouble) { const float Gap = Project(G.Mid(Who & 1, 0)).X - Head.X, Room = (W / 2 + 3) * S; if (FMath::Abs(Gap) < Room && G.Fighters[Who ^ 2].Quad) Head.X -= (Gap < 0 ? -1 : 1) * (Room - FMath::Abs(Gap)); } // never over the one beside it
	const float Kick = F.Impact * F.Impact * (F.bCriticalTag ? 12.f : 4.f);
	Head.X += S * Kick * FMath::Sin(F.Impact * 39);
	Head.Y -= S * (Kick + 6 * FMath::Sin(PI * F.Recovery) + 10 * FMath::Sin(PI * F.Promotion));
	const float X = FMath::RoundToFloat(Head.X - W * S / 2), Y = FMath::RoundToFloat(FMath::Max(Head.Y - (H + 8) * S, 6.f * S)) + FMath::RoundToFloat(FMath::Sin(GetWorld()->GetTimeSeconds() * 2 + Who * 2)) * S;
	const float Lean = bIts ? 0.02f : 0.045f, Mid = X + W * S / 2; FMatrix Shear = FMatrix::Identity; Shear.M[0][1] = Lean; Shear.M[3][1] = -Lean * Mid; Canvas->Canvas->PushRelativeTransform(Shear); ON_SCOPE_EXIT { Canvas->Canvas->PopTransform(); };
	const FLinearColor Glow = F.Promotion > 0 ? Colour(TEXT("FFE78C")) : F.Recovery > 0 ? Colour(TEXT("65FFCC")) : Colour(F.bCriticalTag ? TEXT("FF763D") : TEXT("FF9999"));
	const float Pulse = FMath::Max3(F.Impact, F.Recovery, F.Promotion);
	if (Pulse > 0)
	{
		const float Radius = (1 - Pulse) * (F.bCriticalTag && F.Impact > 0 ? 22 : 9);
		FLinearColor Halo = Glow; Halo.A = Pulse * 0.65f;
		for (int k = 0; k < 12; ++k)
		{
			const float A = k * PI / 6;
			const float Dx = FMath::Cos(A), Dy = FMath::Sin(A);
			DrawLine(Mid + Dx * (W/2 + Radius) * S, Y + (H/2 + Dy * (H/2 + Radius)) * S,
				Mid + Dx * (W/2 + Radius + 6*Pulse) * S, Y + (H/2 + Dy * (H/2 + Radius + 6*Pulse)) * S, Halo, 2*S);
		}
	}
	const FLinearColor Fill = FMath::Lerp(Colour(TEXT("D2D2D8")), Glow, Pulse * 0.72f), Edge = Colour(bAimed ? TEXT("FFB01E") : TEXT("FFFFFF")), Dark = FLinearColor(0.12f, 0.12f, 0.14f); if (bAimed) Panel(X - 2 * S, Y - 2 * S, W + 4, H + 4, S, FIntVector4(3, 3, 6, 6), Edge, Edge);
	Panel(X, Y, W, H, S, FIntVector4(2, 2, 5, 5), Fill, Edge); for (int k = 0; k < 6; k++) DrawRect(Edge, X + (W / 2 - 6 + k) * S, Y + (H - 1 + k) * S, (12 - 2 * k) * S, S); // the tip
	DrawRect(Colour(TEXT("C2C2CA")), X + 3 * S, Y + 19 * S, (W - 6) * S, S);
	if (F.Promotion > 0)
	{
		Slant(Mid - 38*S, Y - 19*S, 76*S, 18, S, 6, Colour(TEXT("133442")));
		Write(TEXT("LEVEL UP!"), Mid - 29*S, Y - 18*S, S, 99, 1, true);
	}
	float At = X + 8 * S; if (M.Gender < 2) { Icon(33 + M.Gender, At - 3 * S, Y + 3 * S, S); At += 13 * S; }
	Write(G.Dex.Name(M), At, Y + 4 * S, S, 99, 1); if (F.bMega) Shape(Mid - 4 * S, Y - 5 * S, 9, 9, S, FIntVector4(4, 4, 4, 4), Colour(TEXT("7948B7"))); Write(Level, X + (W - 8 - Wide(Level)) * S, Y + 4 * S, S, 99, 1);
	const TCHAR* Ills[] = { TEXT("HP"), TEXT("PAR"), TEXT("SLP"), TEXT("FRZ"), TEXT("BRN"), TEXT("PSN") }; const TCHAR* Inks[] = { TEXT("1E7A6A"), TEXT("B08A10"), TEXT("6E6E8C"), TEXT("3A8FB0"), TEXT("C2501E"), TEXT("8A3A9A") };
	const FString Tag = Ills[(int)M.Status]; const float Part = F.Hp / G.Dex.Most(M), Line = Y + 21 * S; DrawRect(Dark, X + 8 * S, Line, (W - 16) * S, 9 * S); // the bar, with its name in front
	// Cut the rim first, then taper into the face with a lit lower lip.
	const int DamageMarks = FMath::Clamp(int((1-Part)*8),0,7);
	for(int j=0;j<DamageMarks;++j)
	{
		const int Seed=(M.Index*31+Who*13+j*47)%97;
		const int SideOfTag=(j*3+Who+M.Index)%4;
		int U=SideOfTag<2 ? (SideOfTag?W-1:1) : 12+(Seed*7)%(W-24);
		int V=SideOfTag<2 ? 7+Seed%(H-14) : (SideOfTag==2?0:H-1);
		const int Dx=SideOfTag<2?(SideOfTag?-1:1):(U<W/2?1:-1), Dy=SideOfTag<2?(V<H/2?1:-1):(SideOfTag==2?1:-1);
		auto Cut=[&](int A,int B,int C,int D,float Thickness){
			for(int Lip=1;Lip>=0;--Lip)
				DrawLine(X+A*S,Y+(B+Lip)*S,X+C*S,Y+(D+Lip)*S,Lip?FLinearColor(1,1,1,.65f):Colour(TEXT("343443")),Thickness*S);
		};
		for(int k=0;k<3+Seed%3;++k)
		{
			const int Step=1+((Seed>>(k+1))&1);
			const int A=U+Dx*(k%2?0:Step), B=V+Dy*(k%2?Step:0);
			if(k==2 && Seed%3) Cut(U,V,U+Dx*3,V-Dy*(Seed%2+1),.65f);
			Cut(U,V,A,B,1.6f-.24f*k); U=A; V=B;
		}
	}
	DrawRect(Colour(Inks[(int)M.Status]), X + 9 * S, Line + S, (Wide(Tag) + 4) * S, 7 * S); Write(Tag, X + 11 * S, Line - 3 * S, S, 9, 1, true);
	Bar(X + (14 + Wide(Tag)) * S, Line + S, (W - 23 - Wide(Tag)) * S, 7 * S, S, Part, Colour(Part > 0.5f ? TEXT("2FC24A") : Part > 0.2f ? TEXT("F0B81E") : TEXT("E0402E"))); if (bIts) return;
	const FString Hp = FString::Printf(TEXT("%d/%d"), FMath::CeilToInt(F.Hp), G.Dex.Most(M)); Write(Hp, X + (W - 9 - Wide(Hp)) * S, Y + 28 * S, S, 99, 1); DrawRect(FLinearColor::White, X + 5 * S, Y + (H - 4) * S, (W - 10) * S, 2 * S); DrawRect(Colour(TEXT("2C9BF0")), X + 5 * S, Y + (H - 4) * S, (W - 10) * F.Exp * S, 2 * S);
}

void ARemasterHUD::DrawSparks(const ARemasterGame& G, int S) // squares of the letters' size, whatever they show
{ const TGuardValue<bool> AsIs(bPlain, true);
	// Canvas particles have no scene depth. Project each visible walking quad once,
	// including its camera tilt, so ground marks cannot paint over a passing character.
	TArray<FBox2D,TInlineAllocator<2>> Masks;
	if (!G.Fight && G.bOutside && G.Sparks.Num())
	{
		const auto Cover=[&](const FFigure& Walker){
			if (!Walker.Quad || !Walker.Quad->IsVisible()) return;
			FBox2D Bounds(ForceInit);
			for (int X : {-1,1}) for (int Y : {-1,1})
			{
				const FVector Corner=Project(Walker.Quad->GetComponentTransform().TransformPosition(FVector(X*38,Y*50,0)));
				if (Corner.Z>0) Bounds+=FVector2D(Corner);
			}
			if (Bounds.bIsValid) Masks.Add(Bounds.ExpandBy(2*S));
		};
		Cover(G.Hero); if (G.BuddyOut()) Cover(G.Buddy);
	}
	for (const FSpark& P : G.Sparks)
	{
		const FVector At = Project(P.At); if (At.Z <= 0) continue;
		const float Cm = FMath::Abs(Project(P.At + FVector(0, 0, 100)).Y - At.Y) / 100, Rest = P.Left / P.Life; FLinearColor Ink = P.Ink; Ink.A *= FMath::Min(1.f, Rest * 2);
		if (Masks.Num() && (P.Kind==0 || P.Kind==1 || P.Kind==5 || P.Kind==6))
		{
			const double Margin=FMath::Max<double>(S,P.Size*Cm*2);
			if (Masks.ContainsByPredicate([&](const FBox2D& Mask){return Mask.ExpandBy(Margin).IsInside(FVector2D(At));})) continue;
		}
		if (DrawFieldSpark(P, At, Cm, Rest, Ink, S)) continue;
		if (P.Kind == 1) { const int R = FMath::Max(1, FMath::RoundToInt(P.Size * Cm * FMath::Min(1.3f - Rest * 0.6f, Rest * 2.2f) / S)); Disc(At.X, At.Y + S, R, S, FLinearColor(0.55f, 0.52f, 0.42f, P.Ink.A)); Disc(At.X, At.Y, R, S, P.Ink); continue; } // dust grows, then shrinks away; it does not fade
		if (!P.Kind) { const float Side = FMath::Max<float>(S, FMath::GridSnap<float>(P.Size * Cm * FMath::Min(1.f, Rest * 1.6f), S)); DrawRect(Ink, FMath::GridSnap<float>(At.X, S), FMath::GridSnap<float>(At.Y, S), Side, Side); continue; }
		const FVector Tip = Project(P.At + P.Go * (P.Kind == 2 ? 0.35f : 0.2f)); const FVector2D From(At.X, At.Y), Way = FVector2D(Tip) - From; const int N = FMath::Clamp(int(Way.Size() / S), 2, 90);
		for (int i = 0; i < N; i++) { const float T = float(i) / N, Thick = P.Kind == 2 ? S : FMath::Max<float>(S, FMath::GridSnap<float>(P.Size * Cm * (1 - T) * Rest, S)); const FVector2D Q = From + Way * T; DrawRect(P.Kind == 3 && T < 0.35f ? FLinearColor(1, 1, 0.85f, Ink.A) : Ink, FMath::GridSnap<float>(Q.X - Thick / 2, S), FMath::GridSnap<float>(Q.Y - Thick / 2, S), Thick, Thick); }
	}
}

void ARemasterHUD::Trainer(const ARemasterGame& G, int Look, float X, float FeetY, int Big, float Time, int Rows) // X: the middle; Rows: only so many from the top, ending at FeetY
{
	const FDex::FPicture& Q = G.Dex.Faces[Look][0]; const int F = Q.At(FMath::Min(Time * 60, Q.Long - 1.f)), Low = FMath::Min(Q.Box.Max.Y, Q.Box.Min.Y + Rows);
	Picture(FString::Printf(TEXT("t%d"), Look), Look < 3000 ? TEXT("mons") : TEXT("backs"), FIntRect(F * Q.Size.X, 0, (F + 1) * Q.Size.X, Low), FMath::RoundToFloat(X - (Q.Box.Min.X + Q.Box.Max.X) / 2.f * Big), FeetY - Low * Big, Big);
}

void ARemasterHUD::DrawParade(const ARemasterGame& G, int S) // the trainer before racing stripes
{ const TGuardValue<bool> AsIs(bPlain, true);
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.Parade, Gone = FMath::Clamp((T - PARADE + 0.35f) / 0.35f, 0.f, 1.f); const FTrainer& Who = G.Dex.Trainers[G.Foe];
	const FLinearColor Main = Colour(G.Tune() == TUNE_LEADER ? TEXT("E8B010") : G.Tune() == TUNE_RIVAL ? TEXT("C8283C") : TEXT("1590A8")); const auto Shade = [&](float V) { FLinearColor C = Main * V; C.A = 1 - Gone; return C; };
	DrawRect(Shade(1), 0, 0, W, H);
	for (int i = 0; i < 46; i++) // each of its own length, height and pace
	{
		const auto Own = [&](float K) { return FMath::Frac(FMath::Sin((i + 1) * K) * 43758.5453f); }; const float Long = W * (0.25f + Own(12.9f) * 0.8f), Pace = 1.2f + Own(78.2f) * 1.6f;
		DrawRect(Shade(i % 3 ? 0.78f : 1.35f), W - FMath::Frac(Own(37.7f) + T * Pace) * (W + Long), FMath::GridSnap<float>(Own(5.3f) * H, S), Long, (1 + int(Own(93.1f) * 5)) * S);
	}
	if (Gone > 0) return;
	const FDex::FPicture& Q = G.Dex.Faces[Who.Look][0]; const int Big = FMath::Max(1, FMath::FloorToInt(H * 0.95f / FMath::Max(60, Q.Box.Height()))); const float In = FMath::InterpEaseInOut(0.f, 1.f, FMath::Clamp((T - 0.55f) / 0.45f, 0.f, 1.f), 2.f);
	if (G.Foe2) Trainer(G, G.Dex.Trainers[G.Foe2].Look, FMath::Lerp(W * 0.5f, W * 0.5f + H * 0.2f, In), H + 4 * Big, Big, T);
	Trainer(G, Who.Look, FMath::Lerp(W * 0.5f, W * 0.5f + H * (G.Foe2 ? 0.62f : 0.42f), In), H + 4 * Big, Big, T);
	if (In < 1) return;
	FString Text = G.Log[0].Text.TrimStartAndEnd();
	if (Text.IsEmpty()) Text = Who.Kind + TEXT(" ") + Who.Name + TEXT(" challenges you!");
	const float Bw = FMath::Max(210, int(Wide(Text)) + 28) * S, Y = H * 0.66f; int Lines = 1; for (const TCHAR C : Text) Lines += C == '\n'; const float Left = FMath::Max(12.f * S, W * 0.5f - H * 0.78f);
	Box(Left, Y, Bw, (18 + 17 * FMath::Max(2, Lines)) * S, S, 1);
	DrawRect(FLinearColor(0.014f, 0.022f, 0.045f), Left + 4 * S, Y + 4 * S, Bw - 8 * S, (10 + 17 * FMath::Max(2, Lines)) * S);
	Write(Text, Left + 14 * S, Y + 10 * S, S, Text.Len(), 1, true);
}

void ARemasterHUD::DrawVersus(const ARemasterGame& G, int S) // the band over the field, before a battle that matters
{ const TGuardValue<bool> AsIs(bPlain, true);
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.Versus, Top = FMath::RoundToFloat(H * 0.28f), Tall = FMath::RoundToFloat(H * 0.42f), Mid = W / 2; const auto In = [&](float From, float For) { return 1 - FMath::Square(1 - FMath::Clamp((T - From) / For, 0.f, 1.f)); };
	const float Open = In(0, 0.25f) * W / 2; DrawRect(FLinearColor(0, 0, 0, 0.45f * In(0, 0.3f)), 0, 0, W, H);
	const int Check = 12 * S; for (int y = 0; y * S < Tall; y++) // seam: a slant
	{
		const float Y = Top + y * S, Seam = Mid + (Tall / 2 - y * S) * 0.3f; DrawRect(Colour(TEXT("0E7F8C")), Seam - W, Y, FMath::Max(0.f, Open - W / 2 + W), S); DrawRect(Colour(TEXT("A01828")), Seam + W / 2 - Open, Y, W, S);
	}
	for (int y = 0; y * Check < Tall; y++) for (int x = -1; x * Check < W; x++) if ((x + y) & 1 && Open >= W / 2) DrawRect(FLinearColor(1, 1, 1, 0.05f), x * Check + FMath::Fmod(T * 40 * S, 2.f * Check), Top + y * Check, Check, FMath::Min<float>(Check, Tall - y * Check));
	DrawRect(FLinearColor::Black, 0, Top - 3 * S, W, 3 * S); DrawRect(FLinearColor::Black, 0, Top + Tall, W, 3 * S);
	const FTrainer& Who = G.Dex.Trainers[G.Foe]; const int Big = FMath::Max(1, FMath::RoundToInt(Tall * 1.25f / 58)), Rows = 58; const float Side = H * 0.52f;
	if (T > 0.5f) Trainer(G, Who.Look, Mid + Side + (1 - In(0.5f, 0.3f)) * W * 0.6f, Top + Tall, Big, T - 0.5f, Rows);
	if (const int Own = G.OwnBack(); T > 0.75f && G.Dex.Faces.Contains(Own)) Trainer(G, Own, Mid - Side - (1 - In(0.75f, 0.3f)) * W * 0.6f, Top + Tall, Big, 0, Rows);
	if (T > 0.3f) { const int V = FMath::RoundToInt(S * (5 + 9 * (1 - In(0.3f, 0.2f)))); const FString Text = TEXT("VS"); const float X = Mid - Wide(Text) * V / 2, Y = Top + Tall / 2 - 8 * V; Slant(X - 14 * S, Top + Tall / 2 - 24 * S, Wide(Text) * V + 14 * S, 48, S, 14, FLinearColor(0.01f, 0.01f, 0.015f)); Write(Text, X, Y, V, 9, 1, true); }
	if (T > 0.8f) { Write(G.Story.Name, Mid - Side - Wide(G.Story.Name) * S, Top + Tall + 8 * S, 2 * S, 9, 1, true); Write(Who.Name, Mid + Side - Wide(Who.Name) * S, Top + Tall + 8 * S, 2 * S, 99, 1, true); }
	const float White = In(1.95f, 0.25f); if (White > 0) DrawRect(FLinearColor(1, 1, 1, White), 0, 0, W, H);
}

void ARemasterHUD::DrawPlace(const ARemasterGame& G, int S) // where the player has come to
{
	const float T = G.Banner, In = 1 - FMath::Cube(1 - FMath::Clamp(T / 0.45f, 0.f, 1.f)) - FMath::Square(FMath::Clamp((T - 2.95f) / 0.45f, 0.f, 1.f)); const int Long = Wide(G.Known) * 2 + 62; const float X = -(1 - In) * (Long + 20) * S, Y = 18 * S;
	Slant(X - 20 * S, Y + 4 * S, (Long + 26) * S, 30, S, 10, FLinearColor(Colour(TEXT("1590A8")))); Slant(X - 20 * S, Y, (Long + 20) * S, 30, S, 10, FLinearColor(0.008f, 0.009f, 0.012f));
	Write(G.Known, X + 20 * S, Y + 1 * S, 2 * S, int(FMath::Max(0.f, T - 0.15f) * 60), 1, true);
}

void ARemasterHUD::DrawSeason(const ARemasterGame& G, int S) // short banner on entering the first outdoor zone in a new season
{
	const float T = G.SeasonBanner, A = FMath::Clamp(T / 0.28f, 0.f, 1.f) * (1 - FMath::Clamp((T - 1.45f) / 0.55f, 0.f, 1.f)); if (A <= 0) return;
	const FString Key = FString::Printf(TEXT("season%d"), FMath::Clamp(G.SeenSeason, 0, 3)); UTexture2D* Tex = Art(*Key); if (!Tex) return;
	const float W = Canvas->SizeX, H = Canvas->SizeY, Band = 46 * S;
	DrawRect(FLinearColor(0, 0, 0, 0.58f * A), 0, H * 0.44f - Band / 2, W, Band);
	const int Scale = FMath::Max(1, FMath::RoundToInt(H / 192.f)); const float Tw = Tex->GetSizeX() * Scale, Th = Tex->GetSizeY() * Scale;
	DrawTexture(Tex, FMath::RoundToFloat((W - Tw) / 2), FMath::RoundToFloat(H * 0.44f - Th / 2), Tw, Th, 0, 0, 1, 1, FLinearColor(1, 1, 1, A));
}

void ARemasterHUD::DrawClosing(float Part) // black strips from both sides, in steps
{
	const float W = Canvas->SizeX, H = Canvas->SizeY; constexpr int N = 8;
	for (int i = 0; i < N; i++)
	{
		const float Late = FMath::Abs(i - 3.5f) / 3.5f, Way = FMath::Clamp(Part * 1.9f - (1 - Late) * 0.8f, 0.f, 1.f) * W; const float Y = H * i / N, High = H / N + 1; if (Way <= 0) continue;
		const bool bLeft = i & 1; DrawRect(FLinearColor::Black, bLeft ? 0 : W - Way, Y, Way, High);
		if (Way < W) for (int k = 0; k < 3; k++) DrawRect(FLinearColor::Black, bLeft ? Way + W * (0.02f + k * 0.035f) : W - Way - W * (0.035f + k * 0.035f), Y, W * (0.016f - k * 0.004f), High);
	}
}

void ARemasterHUD::DrawMega(const ARemasterGame& G, int S)
{
	const int Who = G.MegaWho; const float T = MEGA_TIME - G.Beat, Break = T - MEGA_BREAK; const FVector Feet = Project(G.Spot(Who, 0)), Head = Project(G.Spot(Who, G.Tall(Who)));
	if (Feet.Z <= 0 || Head.Z <= 0) return;
	const int P = FMath::Max(2, S - 1); const float H = FMath::Clamp<float>((Feet.Y - Head.Y) * 0.60f, 16 * P, 75 * P), W = H * 0.86f;
	const FVector2D At((Feet.X + Head.X) / 2, (Feet.Y + Head.Y) / 2);
	const FLinearColor Inks[] = { Colour(TEXT("91F8DD")), Colour(TEXT("A79CF6")), Colour(TEXT("F0ABE3")), Colour(TEXT("FBE0A6")) };
	const auto Chip = [&](FVector2D Q, int Size, FLinearColor Ink)
	{
		const float X = FMath::GridSnap<float>(Q.X, P), Y = FMath::GridSnap<float>(Q.Y, P);
		Shape(X - Size * P, Y - Size * P, Size * 2 + 1, Size * 2 + 1, P, FIntVector4(Size, Size, Size, Size), Ink);
	};
	if (Break < 0)
	{
		const float Gather = FMath::Clamp(T / 0.98f, 0.f, 1.f), Wrap = FMath::Clamp((T - 0.48f) / 0.59f, 0.f, 1.f);
		if (Wrap > 0) for (int i = -18; i < 18; i++) // flat facets, in rows of pixels
		{
			const float V = i / 18.f, Span = W * Wrap * (1 - 0.72f * FMath::Abs(V)), Y = At.Y + V * H * Wrap;
			const float Fold = Span * (0.24f - V * 0.54f), Thick = H * Wrap / 18.f + 1;
			DrawRect(FLinearColor(0.26f, 0.22f, 0.54f, 0.94f * Wrap), At.X - Span, Y, Span + Fold, Thick);
			DrawRect(FLinearColor(0.58f, 0.54f, 0.82f, 0.93f * Wrap), At.X + Fold, Y, Span - Fold, Thick);
			DrawRect(FLinearColor(0.70f, 0.91f, 0.91f, 0.9f * Wrap), At.X + Fold, Y, P, Thick);
		}
		for (int i = 0; i < 24; i++)
		{
			const float A = i * (2 * PI) / 24 + T * (i % 2 ? 2.8f : -2.5f), R = 1.08f + (1 - Gather) * (0.4f + (i % 5) * 0.18f);
			const FVector2D Q = At + FVector2D(FMath::Cos(A) * W, FMath::Sin(A) * H) * R;
			FLinearColor Ink = Inks[i % 4]; Ink.A = FMath::Min(1.f, T * 5) * (0.62f + 0.38f * FMath::Sin(i + 17 * T)); Chip(Q, i % 3 ? 1 : 2, Ink);
		}
		if (T > 1.18f)
		{
			const FLinearColor Crack = Colour(TEXT("252147")); const FVector2D Points[] = { At + FVector2D(-W * 0.20f, -H * 0.69f), At + FVector2D(W * 0.24f, -H * 0.14f), At + FVector2D(-W * 0.05f, H * 0.07f), At + FVector2D(W * 0.26f, H * 0.74f) };
			for (int i = 0; i < 3; i++) { const FVector2D Tip = FMath::Lerp(Points[i], Points[i + 1], FMath::Clamp((T - 1.18f) * 11 - i, 0.f, 1.f)); DrawLine(Points[i].X, Points[i].Y, Tip.X, Tip.Y, Crack, P * 1.5f); }
		}
		return;
	}
	for (int i = 0; i < 26; i++)
	{
		const float A = i * (2 * PI) / 26, R = 0.68f + Break * (1.1f + (i % 5) * 0.35f);
		const FVector2D Q = At + FVector2D(FMath::Cos(A) * W * R, FMath::Sin(A) * H * R + 0.45f * H * Break * Break);
		FLinearColor Ink = Inks[i % 4]; Ink.A = FMath::Clamp(1 - Break / 0.85f, 0.f, 1.f); Chip(Q, FMath::Max(1, int((2 + (i % 3)) * (1 - Break))), Ink);
	}
}

void ARemasterHUD::DrawFight(const ARemasterGame& G, int S)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, Right = W - 10 * S, Low = H - 10 * S;
	if (G.OnShow != EScreen::None)
	{
		DrawScreen(G);
		if (G.Pages.Num())
		{
			const float X = FMath::RoundToFloat((W - 280 * S) / 2), Y = H - 62 * S;
			Box(X, Y, 280 * S, 52 * S, S, 1); Write(G.Pages[G.Page], X + 16 * S, Y + 10 * S, S, (int)G.Shown, 1);
		}
		return;
	}
	if (G.Lesson && !G.Pages.Num()) return DrawLesson(G, S);
	if (G.Board == EBoard::Party && !G.Pages.Num())
	{
		const int Ui = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
		const float X = FMath::FloorToFloat((W - 480 * Ui) / 2), Y = FMath::FloorToFloat((H - 270 * Ui) / 2);
		return DrawParty(G, Ui, X, Y, G.Row, G.Fight->bMustSwitch ? TEXT("Which Pok\u00E9mon is next?") : TEXT("Choose a Pok\u00E9mon."), !G.Fight->bMustSwitch);
	}
	if (G.BattleFx) G.BattleFx->DrawBack(*this, G, S);
	DrawMoveShow(G);
	if (G.BattleFx) G.BattleFx->DrawFront(*this, G, S);
	for (int Who = 0; Who < 4; Who++) // what a cure or a changed stat looks like: 8 pictures, 20 a second
	{
		const FFighter& F = G.Fighters[Who]; const int Frame = F.EffectTime * 20; if (F.Effect < 0 || Frame > 7) continue;
		const FVector A = Project(G.Spot(Who, 0)), B = Project(G.Spot(Who, 150)); const int Big = FMath::Max(1, FMath::RoundToInt((A.Y - B.Y) / 40));
		Picture(TEXT("effects"), TEXT("ui"), FIntRect(0, 0, 48, 48) + FIntPoint(Frame * 48, F.Effect * 48), FMath::RoundToFloat(B.X - 24 * Big), FMath::RoundToFloat((A.Y + B.Y) / 2 - 24 * Big), Big);
	}
	if (G.Parade >= 0) { DrawSparks(G, S); return DrawParade(G, S); }
	if (G.bBare) { DrawSparks(G, S); if (G.BallTime > -1) DrawCatch(G, S); return; }
	DrawSparks(G, S); if (G.MegaWho >= 0) DrawMega(G, S); for (int Who : { 3, 1 }) Plate(G, Who, FMath::Max(1, S - 2)); if (G.Board != EBoard::Name) for (int Who : { 2, 0 }) Plate(G, Who, FMath::Max(1, S - 1));
	if (G.BallTime > -1) { DrawCatch(G, S); if (G.bGotcha || (G.Throwing() && !G.Pages.Num() && G.Board == EBoard::None)) return; }
	if (G.Pages.IsValidIndex(G.Page) && !G.TalkName.IsEmpty())
	{
		const int Scale = FMath::Max(1,FMath::Min(S,int(W/380)));
		const float Left = (W-360*Scale)/2, Top = H-78*Scale;
		const FLinearColor Ink=Colour(TEXT("101722")), Aqua=Colour(TEXT("50EADA"));
		Panel(Left,Top,360,68,Scale,FIntVector4(4,10,4,10),Ink,Aqua);
		Slant(Left+6*Scale,Top-19*Scale,(Wide(G.TalkName)+26)*Scale,20,Scale,8,Aqua);
		Write(G.TalkName,Left+15*Scale,Top-17*Scale,Scale,99,1,false);
		Write(G.Pages[G.Page],Left+12*Scale,Top+9*Scale,Scale,int(G.Shown),1,true);
		return;
	}
	const bool bTalks = G.Pages.Num() > 0, bPicks = G.Board == EBoard::Commands || G.Board == EBoard::Moves || G.Board == EBoard::Target; if (bTalks || bPicks || G.Board == EBoard::None) // what happens, line under line, and the team
	{
		const int Big = S; const bool bTwo = G.Fight->bDouble; const float Mine0 = bPicks ? Low - (bTwo ? 111 : 84) * S - (G.Fight->Partner ? 29 : 13) * FMath::Max(1, S - 1) : FMath::RoundToFloat(H * (bTwo ? 0.89f : 0.69f)); const bool bTight = bTwo && bPicks && W < H * 2; float Y = bTight ? H * 0.31f : Mine0 - 6 * S; const int Most = !bTwo ? 4 : bTight ? 1 : 2; // with four out, below the other side; while choosing, above the buttons; on a narrow screen one line under their balls, as it would lie over the foe's name
		const int S = FMath::Max(1, Big - 1); for (int i = G.Log.Num() - 1, Age = 0; i >= 0 && Age < Most; i--, Age++)
		{
			auto L = G.Log[i]; { TArray<FString> Said; L.Text.ParseIntoArrayLines(Said); if (Said.ContainsByPredicate([&](const FString& Line) { return Wide(Line) > 172; })) L.Text = FString::Join(Fold(L.Text.Replace(TEXT("\n"), TEXT(" ")), 172), TEXT("\n")); } int Lines = 1; for (const TCHAR C : L.Text) Lines += C == '\n'; const float High = (Lines * 17 + 5) * S, A = 1 - Age * 0.27f, X = W - 184 * S; if (!bTwo && Y - High < H * 0.2f) break; Y -= High + 4 * S;
			const FLinearColor Ink = Age ? FLinearColor(0.006f, 0.007f, 0.012f) : L.Whose >= 0 && !(L.Whose & 1) ? FLinearColor(0.07f, 0.2f, 0.015f) : L.Whose > 0 ? FLinearColor(0.27f, 0.025f, 0.02f) : FLinearColor(0.006f, 0.007f, 0.012f);
			for (int k = 0; k < 8; k++) DrawRect(FLinearColor(Ink.R, Ink.G, Ink.B, A * (0.88f - k * 0.075f)), X + k * 23 * S, Y, 23 * S, High); // fades to the right
			Write(L.Text, X + 8 * S, Y + 3 * S, S, Age || !bTalks ? 999 : (int)G.Shown, A, true);
		}
		const FBattle& B = *G.Fight; const int Of[] = { 0, B.Trainer, B.Partner, B.Trainer2 };
		for (int Who = 0; Who < 4; Who++) if (!Who || Of[Who]) // both teams, the foe's above; each trainer's own
		{
			const TArray<FMon>& Mine = G.Mine(); const int Count = Who ? G.Dex.Trainers[Of[Who]].Team.Num() : Mine.Num(), Gone = Count - (Who == 1 ? B.Others : Who == 2 ? B.Helpers : B.Others2).Num() - ((Who == 1 ? B.Wild : Who == 2 ? B.Helper : B.Wild2).Now > 0) - (Who == 1 && B.bDouble && !B.Trainer2 && B.Wild2.Now > 0); const float Top = (Who & 1 ? FMath::RoundToFloat(H * 0.15f) : Mine0) + (Who > 1 ? 16 * S : 0); Shape(W - 100 * S, Top, 100, 13, S, Who & 1 ? FIntVector4(11, 0, 0, 0) : FIntVector4(0, 0, 0, 11), FLinearColor(0.012f, 0.013f, 0.02f, 0.92f));
			for (int i = 0; i < 6; i++)
			{
				const float Bx = W - (83 - i * 13) * S, By = Top + 2 * S;
				if (i >= Count) { Shape(Bx, By, 9, 9, S, FIntVector4(3, 3, 3, 3), FLinearColor(0.2f, 0.2f, 0.22f)); Shape(Bx + S, By + S, 7, 7, S, FIntVector4(2, 2, 2, 2), FLinearColor(0.012f, 0.013f, 0.02f)); continue; }
				const float V = (Who ? i >= Gone : Mine[i].Now > 0) ? 1 : 0.18f; DrawTexture(Art(TEXT("ball")), Bx, By, 9 * S, 9 * S, 0, 0, 1, 1, FLinearColor(V, V, V));
			}
		}
		if (bTalks || !bPicks) return;
	}
	const TArray<FCell> Cells = G.Cells();
	if (G.Board == EBoard::Offer || G.Board == EBoard::Name)
	{
		const int Ui = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
		const float Y = FMath::FloorToFloat((H - 270 * Ui) / 2);
		const FString Prompt = G.Board == EBoard::Name ? G.Word(TEXT("caught")).Replace(TEXT("\n"), TEXT(" ")).Replace(TEXT("{w0}"), *G.Dex.Name(G.Fight->Wild)) : FString(TEXT("Will you switch your Pok\u00E9mon?"));
		const float Bottom = Y + 235 * Ui, Start = W - (Wide(Prompt) + 25) * Ui;
		Slant(Start, Bottom - 70 * Ui, W - Start, 20, Ui, 11, Colour(TEXT("29292D")));
		Write(Prompt, Start + 17 * Ui, Bottom - 68 * Ui, Ui, 99, 1, true);
		TArray<FString> Choices;
		for (const FCell& Cell : Cells) Choices.Add(Cell.Text);
		return DrawChoices(G, Choices, G.Row, Ui, Y + 47 * Ui, Bottom, Colour(TEXT("9DDACD")));
	}
	const bool bTarget = G.Board == EBoard::Target, bMoves = G.Board == EBoard::Moves || bTarget; int Bw = bMoves ? 108 : 88; if (bMoves) for (const FCell& C : Cells) Bw = FMath::Max3(Bw, 23 + Wide(C.Text), 45 + Wide(C.Note) + Wide(C.Hint)); const int Bh = bMoves ? 34 : 24, Gap = 10, Cut = 13; const float X0 = Right - (2 * Bw + Gap) * S, Y0 = Low - (2 * Bh + Gap) * S;
	const TCHAR* Faces[] = { TEXT("D8203A"), TEXT("2A8A3A"), TEXT("D8852A"), TEXT("2F57BE") }; const float Pulse = 0.75f + 0.25f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6);
	if (G.Fight->bDouble && !bTarget) { const FString Ask = G.Dex.Said[TEXT("what_will")][0].Replace(TEXT("{w0}"), *G.Dex.Name(G.Fight->Mon(G.Asking))); const float Bx = W - (Wide(Ask) + 34) * S; Slant(Bx, Y0 - 27 * S, W - Bx, 20, S, 11, Colour(TEXT("29292D"))); Write(Ask, Bx + 20 * S, Y0 - 25 * S, S, 99, 1, true); }
	for (int i = 0; i < 4; i++)
	{
		const float Focus = i == G.Row ? FMath::Clamp(G.FocusAge / 0.18f, 0.f, 1.f) : 0.f;
		const float Push = i == 3 && G.Fleeing > 0 && !bMoves ? FMath::Sin(PI * FMath::Clamp(1 - G.Fleeing / FLEE, 0.f, 1.f)) : 0.f, Lift = 2 * Focus + 2 * FMath::Sin(PI * Focus) - 5 * Push;
		const float X = X0 + i % 2 * (Bw + Gap) * S, Y = Y0 + (i / 2 * (Bh + Gap) - Lift) * S; const FIntVector4 Cuts(i == 3 ? Cut : 3, i == 2 ? Cut : 3, i == 0 ? Cut : 3, i == 1 ? Cut : 3); const bool bOn = i == G.Row;
		if (!Cells.IsValidIndex(i) || Cells[i].Text.IsEmpty()) { Panel(X, Y, Bw, Bh, S, Cuts, FLinearColor(0.02f, 0.021f, 0.028f, 0.8f), FLinearColor(0.05f, 0.052f, 0.065f, 0.8f)); continue; }
		const TGuardValue<bool> AsIs(bPlain, true); const FCell& C = Cells[i]; FLinearColor Face = Colour(bTarget ? Faces[i < 2 ? 0 : 3] : bMoves ? COLOURS[C.Type] : Faces[i]) * (bMoves ? 0.55f : 1.f) * (bOn ? 1.f : 0.62f) * (C.bOff ? 0.4f : 1.f) * (1 + 0.7f * Push); Face.A = 1; FLinearColor Edge = bOn ? FLinearColor(Pulse, Pulse, Pulse) : Face * 0.45f; Edge.A = 1;
		Panel(X, Y, Bw, Bh, S, Cuts, Face, Edge); FLinearColor Shade = Face * 0.78f; Shade.A = 1; DrawRect(Shade, X + 3 * S, Y + (Bh / 2) * S, (Bw - 6) * S, S); // a seam, as on Black 2's buttons
		if (!bMoves) { const int Icons[] = { 21, 26, 22, 24 }; const int Big = S + S / 3; Icon(Icons[i], X + (Bw - 4) * S - 16 * Big, Y + (Bh * S - 16 * Big) / 2, Big, bOn ? 0.6f : 0.4f); const FString Key = i == 3 && G.Options.bQuickRun && !G.Foe ? G.Named(TEXT("{btn:X}")) : FString(); const float Tx = X + ((Bw - 14) * S - Wide(C.Text) * Big - (Key.Len() ? (Wide(Key) + 3) * S : 0)) / 2;
			Write(C.Text, Tx, Y + (Bh * S - 14 * Big) / 2, Big, 99, 1, true); if (Key.Len()) Write(Key, Tx + Wide(C.Text) * Big + 3 * S, Y + (Bh - 14) * S / 2, S, 99, 1, true); continue; }
		const int In = i % 2 ? 14 : 9, Out = i % 2 ? 21 : 26; if (!bTarget) Icon(C.Type, X + (Bw - Out) * S, Y + (Bh - 20) * S, S, i == G.Row ? 1 : 0.7f); Write(C.Text, X + In * S, Y + 3 * S, S, 99, 1, true); Write(C.Note, X + In * S, Y + 18 * S, S, 99, 0.9f, true); if (C.Hint.Len()) Write(C.Hint, X + (Bw - Out - 3 - Wide(C.Hint)) * S, Y + 18 * S, S, 99, 1, true);
	}
	const float Mx = X0 + (Bw + Gap / 2) * S, My = Y0 + (Bh + Gap / 2) * S; Panel(Mx - 16 * S, My - 14 * S, 32, 28, S, FIntVector4(10, 10, 10, 10), FLinearColor(0.02f, 0.021f, 0.028f), FLinearColor(0.07f, 0.072f, 0.09f));
	DrawRect(FLinearColor(0.12f, 0.125f, 0.15f), Mx - 5 * S, My - S, 10 * S, 2 * S); DrawRect(FLinearColor(0.12f, 0.125f, 0.15f), Mx - S, My - 5 * S, 2 * S, 10 * S);
	if (G.Board == EBoard::Commands) // the last item again
	{
		const int Has = G.LastLeft(); float Down = Low; const auto Tag = [&](const FString& Text) { const int Long = Wide(Text) + 24; Down -= 23 * S; Slant(X0 - (Long + 6) * S, Down + 3 * S, Long * S, 20, S, 8, Colour(TEXT("29292D"))); Write(Text, X0 - (Long - 6) * S, Down + 5 * S, S, 99, 1, true); };
		if (Has > 0) Tag(FString::Printf(TEXT("%s %s \u00D7%d"), *G.Named(TEXT("{btn:Y}")), *G.Dex.Items[G.LastItem], Has));
	}
	if (G.Board != EBoard::Moves) return;
	if (G.bMoveCard) { const int Card = FMath::Max(1, FMath::Min(S - 1, int((X0 - 12 * S) / 264))); MoveCard(G, G.Fight->Usable(G.Asking) ? G.Fight->Slots(G.Asking)[G.Row]->Move : 165, FString(), X0 - 6 * S - 264 * Card, Low - (G.MegaChoice() ? 132 : 108) * Card, Card); }
	else { const FString Tip = G.Named(TEXT("{btn:Y} Details")); const int Long = Wide(Tip) + 24; Slant(X0 - (Long + 6) * S, Low - 20 * S, Long * S, 20, S, 8, Colour(TEXT("29292D"))); Write(Tip, X0 - (Long - 6) * S, Low - 18 * S, S, 99, 1, true); }
	if (G.MegaChoice())
	{
		const bool bOn = G.bMegaArmed; const FString Tip = G.Named(bOn ? TEXT("{btn:X} / R   MEGA ARMED") : TEXT("{btn:X} / R   MEGA EVOLVE")); const int Long = Wide(Tip) + 34; const float X = X0 - (Long + 6) * S, Y = Low - (G.bMoveCard ? 22 : 46) * S;
		Panel(X, Y, Long, 23, S, FIntVector4(4, 8, 8, 4), Colour(bOn ? TEXT("49346E") : TEXT("202636")), Colour(bOn ? TEXT("F5C9FF") : TEXT("77719E")));
		Shape(X + 10 * S, Y + 7 * S, 9, 9, S, FIntVector4(4, 4, 4, 4), Colour(bOn ? TEXT("F9CCFF") : TEXT("77719E"))); Write(Tip, X + 23 * S, Y + 4 * S, S, 99, 1, true);
	}
}
