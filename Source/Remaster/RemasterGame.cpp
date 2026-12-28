#include "RemasterGame.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/InputDeviceSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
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
constexpr float PITCH = 50, VIEW = 34.5f, DISTANCE = 2350;      // the camera: down, upright angle of view, away
const FIntPoint STEP[4] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
using FObj = TSharedPtr<FJsonObject>;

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
	FString Text; const FString Path = FPaths::ProjectContentDir() / TEXT("../extracted/game/scenes.json");
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data))
	{
		UE_LOG(LogRemaster, Error, TEXT("%s is missing or broken: run convert/aspertia.py"), *Path);
		return UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	}
	const FObj Letters = Data->GetObjectField(TEXT("font")); const auto& C = Letters->GetArrayField(TEXT("cell"));
	Cell = { (int)C[0]->AsNumber(), (int)C[1]->AsNumber() };
	for (const auto& Pair : Letters->GetObjectField(TEXT("chars"))->Values)
	{
		const auto& V = Pair.Value->AsArray();
		Font.Add((TCHAR)FCString::Atoi(*FString(Pair.Key)), { (int)V[0]->AsNumber(), (int)V[1]->AsNumber(), (int)V[2]->AsNumber() });
	}
	GAreScreenMessagesEnabled = false;
	GConfig->GetBool(TEXT("Remaster"), TEXT("PlayStationLayout"), bPlayStationLayout, GGameUserSettingsIni);

	Eye = GetWorld()->SpawnActor<ACameraActor>(); Camera = Cast<ACameraActor>(Eye)->GetCameraComponent(); Camera->bConstrainAspectRatio = false;
	APlayerController* Pad = GetWorld()->GetFirstPlayerController(); Pad->SetViewTarget(Eye); Pad->bShowMouseCursor = false;
	Pad->SetInputMode(FInputModeGameOnly());

	FString Play; if (FParse::Value(FCommandLine::Get(), TEXT("-Play="), Play)) Play.ParseIntoArrayWS(Script);
	ScriptWait = 4; // time for textures and shaders
	int Start[3] = { 427, 15, 58 }; FString At; // in front of the player's house
	if (FParse::Value(FCommandLine::Get(), TEXT("-At="), At, false)) { TArray<FString> P; At.ParseIntoArray(P, TEXT(",")); for (int i = 0; i < P.Num() && i < 3; i++) Start[i] = FCString::Atoi(*P[i]); }
	Load(Start[0], { Start[1], Start[2] }, SOUTH); Fade = 1;
}

// ---- the scene ----

void ARemasterGame::Load(int NewZone, FIntPoint At, int Facing)
{
	const FObj S = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(NewZone));
	if (Stage) Stage->Destroy();
	Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->RegisterComponent();
	Zone = NewZone; bOutside = S->GetBoolField(TEXT("outside")); Width = S->GetIntegerField(TEXT("w")); Depth = S->GetIntegerField(TEXT("h"));
	Blocked = Strings(S, TEXT("blocked")); Heights.Reset(); People.Reset(); Signs.Reset(); Doors.Reset(); Talking = nullptr;
	for (const auto& R : S->GetArrayField(TEXT("height"))) { auto& Line = Heights.AddDefaulted_GetRef(); for (const auto& V : R->AsArray()) Line.Add(V->AsNumber()); }

	for (const auto& V : S->GetArrayField(TEXT("models")))
	{
		const FObj M = V->AsObject(); const FString Name = M->GetStringField(TEXT("mesh")); const auto& P = M->GetArrayField(TEXT("at"));
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Boundless/meshes/%s.%s"), *Name, *Name));
		if (!Mesh) { UE_LOG(LogRemaster, Error, TEXT("no model %s"), *Name); continue; }
		UStaticMeshComponent* C = Add<UStaticMeshComponent>(Stage); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRelativeLocation(FVector(P[0]->AsNumber(), P[2]->AsNumber(), P[1]->AsNumber()) * TILE);
		if (M->HasField(TEXT("mirror"))) C->SetRelativeScale3D(FVector(-1, 1, 1));
		C->SetRelativeRotation(FRotator(0, -M->GetNumberField(TEXT("yaw")), 0)); C->bCastShadowAsTwoSided = true; C->RegisterComponent();
	}
	for (const auto& V : S->GetArrayField(TEXT("people")))
	{
		const FObj O = V->AsObject(); FFigure& F = People.AddDefaulted_GetRef(); F.Nudge = People.Num();
		for (const auto& W : O->GetArrayField(TEXT("ways"))) F.Ways.Add((int)W->AsNumber());
		const auto& Area = O->GetArrayField(TEXT("area")); F.Area = { (int)Area[0]->AsNumber(), (int)Area[1]->AsNumber() }; F.bWalks = O->GetBoolField(TEXT("walks"));
		F.Start = F.At = F.From = Tile(O); F.Facing = F.Home = O->GetIntegerField(TEXT("facing")); F.Says = Strings(O, TEXT("says")); Dress(F, O->GetIntegerField(TEXT("sprite")));
	}
	for (const auto& V : S->GetArrayField(TEXT("signs"))) Signs.Add({ Tile(V->AsObject()), Strings(V->AsObject(), TEXT("says")) });
	for (const auto& V : S->GetArrayField(TEXT("doors")))
	{
		const FObj O = V->AsObject(); const FIntPoint T = Tile(O);
		Doors.Add({ O->GetIntegerField(TEXT("to")), O->GetIntegerField(TEXT("door")), O->GetIntegerField(TEXT("way")), T.X, T.Y, O->GetIntegerField(TEXT("w")), O->GetIntegerField(TEXT("h")) });
	}
	const FBox Box = Stage->GetComponentsBoundingBox(true); Room = FBox2D(FVector2D(Box.Min), FVector2D(Box.Max));
	Hero = FFigure(); Hero.At = Hero.From = At; Hero.Facing = Facing; Dress(Hero, Data->GetIntegerField(TEXT("hero")));
	CameraHeight = Height(At); Light();
	UE_LOG(LogRemaster, Display, TEXT("zone %d: %d people, at %d,%d, %s"), Zone, People.Num(), At.X, At.Y, *Room.ToString());
}

void ARemasterGame::Light()
{
	UDirectionalLightComponent* Sun = Add<UDirectionalLightComponent>(Stage); USkyLightComponent* Sky = Add<USkyLightComponent>(Stage);
	FPostProcessSettings& P = Camera->PostProcessSettings; P = FPostProcessSettings();
	if (bOutside)
	{
		Sun->SetRelativeRotation(FRotator(-48, -62, 0)); Sun->SetIntensity(3.2f); Sun->SetLightColor(FLinearColor(1, 0.93f, 0.8f)); Sun->SetAtmosphereSunLight(true);
		Sun->DynamicShadowDistanceMovableLight = 9000; Sun->LightSourceAngle = 0.8f; Sun->RegisterComponent();
		Add<USkyAtmosphereComponent>(Stage)->RegisterComponent();
		Sky->bRealTimeCapture = true; Sky->SetIntensity(3); Sky->RegisterComponent();
		UExponentialHeightFogComponent* Fog = Add<UExponentialHeightFogComponent>(Stage); Fog->SetFogDensity(0.012f); Fog->SetStartDistance(3200); Fog->SetFogMaxOpacity(0.85f); Fog->RegisterComponent();
	}
	else
	{
		Sun->SetRelativeRotation(FRotator(-72, -50, 0)); Sun->SetIntensity(2.2f); Sun->SetLightColor(FLinearColor(1, 0.95f, 0.88f)); Sun->LightSourceAngle = 3; Sun->RegisterComponent();
		UPointLightComponent* Lamp = Add<UPointLightComponent>(Stage); Lamp->SetRelativeLocation(FVector(7, 12, 6) * TILE); Lamp->SetIntensityUnits(ELightUnits::Unitless);
		Lamp->SetIntensity(12000); Lamp->SetAttenuationRadius(1800); Lamp->SetLightColor(FLinearColor(1, 0.9f, 0.75f)); Lamp->SetCastShadows(false); Lamp->RegisterComponent();
		UStaticMeshComponent* Floor = Add<UStaticMeshComponent>(Stage); Floor->SetStaticMesh(Plane); Floor->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_Around.M_Around")));
		Floor->SetRelativeLocation(FVector(Room.GetCenter(), -400)); Floor->SetRelativeScale3D(FVector(100, 100, 1)); Floor->SetCastShadow(false); Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision); Floor->RegisterComponent();
	}
	P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 2.2f;
	P.bOverride_BloomIntensity = true; P.BloomIntensity = 0.5f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.35f;
	P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f; // the pixel art keeps its own colours
}

void ARemasterGame::Dress(FFigure& F, int Sprite)
{
	const FObj O = Data->GetObjectField(TEXT("sprites"))->GetObjectField(FString::FromInt(Sprite)); const auto& Size = O->GetArrayField(TEXT("size"));
	F.Frames = O->GetIntegerField(TEXT("frames")); F.Size = FVector2D(Size[0]->AsNumber(), Size[1]->AsNumber()) / 16;
	F.Quad = Add<UStaticMeshComponent>(Stage); F.Quad->SetStaticMesh(Plane); F.Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision); F.Quad->bCastShadowAsTwoSided = true;
	const FString Name = FString::Printf(TEXT("MI_sprite_%d"), Sprite);
	F.Look = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/%s.%s"), *Name, *Name)), F.Quad);
	F.Quad->SetMaterial(0, F.Look); F.Quad->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).Rotator());
	// upright, and as much taller as the tilted camera flattens it: its pixels come out square
	F.Quad->SetRelativeScale3D(FVector(F.Size.X, F.Size.Y / FMath::Cos(FMath::DegreesToRadians(PITCH)), 1)); F.Quad->RegisterComponent(); Pose(F, false);
}

void ARemasterGame::Pose(FFigure& F, bool bRunning)
{
	const bool bStep = F.Moving > 0.5f, bOther = F.Steps & 1; bool bFlip = false; int Frame;
	if (F.Frames >= 12) Frame = F.Facing * 3 + (bStep ? 1 + bOther : 0) + (bRunning && F.Frames >= 24 ? 12 : 0);
	else // seven pictures: right is left turned round, and the other foot is the same one turned round
	{
		Frame = F.Facing < WEST ? F.Facing * 2 + bStep : 4 + (bStep ? 1 + bOther : 0);
		bFlip = F.Facing == EAST || (F.Facing < WEST && bStep && bOther);
	}
	F.Look->SetScalarParameterValue(TEXT("Frame"), Frame); F.Look->SetScalarParameterValue(TEXT("Flip"), bFlip);
	F.Quad->SetRelativeLocation(Place(F) + FVector(0, F.Nudge, F.Quad->GetRelativeScale3D().Y * TILE * (0.5f - 1 / (16 * F.Size.Y))));
}

float ARemasterGame::Height(FIntPoint T) const { return Heights.IsValidIndex(T.Y) && Heights[T.Y].IsValidIndex(T.X) ? Heights[T.Y][T.X] : 0; }

FVector ARemasterGame::Place(const FFigure& F) const
{
	const float Back = FMath::Clamp(F.Moving, 0.f, 1.f); const FVector2D P = FVector2D(F.At) + FVector2D(F.From - F.At) * Back;
	return FVector(P.X + 0.5, P.Y + 0.5, FMath::Lerp(Height(F.At), Height(F.From), Back)) * TILE;
}

bool ARemasterGame::Free(FIntPoint T) const
{
	if (!Blocked.IsValidIndex(T.Y) || !Blocked[T.Y].IsValidIndex(T.X) || Blocked[T.Y][T.X] == '#') return false;
	return !People.ContainsByPredicate([&](const FFigure& F) { return F.At == T; });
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
bool ARemasterGame::Confirm() const { return Pressed(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Bottom") : TEXT("Gamepad_FaceButton_Right"), TEXT("Z"), TEXT("Enter")); }
bool ARemasterGame::Cancel() const { return Pressed(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom"), TEXT("X"), TEXT("BackSpace")); }
bool ARemasterGame::Running() const { return Down(bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom"), TEXT("X"), TEXT("LeftShift")); }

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
	return Text.Replace(TEXT("{PLAYER}"), TEXT("Nate")).Replace(TEXT("{RIVAL}"), TEXT("Hugh"))
		.Replace(TEXT("{btn:A}"), bPlayStationLayout ? Low : Side).Replace(TEXT("{btn:B}"), bPlayStationLayout ? Side : Low)
		.Replace(TEXT("{btn:X}"), bXbox ? TEXT("Y") : TEXT("\u25B3")).Replace(TEXT("{btn:Y}"), bXbox ? TEXT("X") : TEXT("\u25A1"))
		.Replace(TEXT("{btn:L}"), bXbox ? TEXT("LB") : TEXT("L1")).Replace(TEXT("{btn:R}"), bXbox ? TEXT("RB") : TEXT("R1"))
		.Replace(TEXT("{btn:START}"), bXbox ? TEXT("Menu") : TEXT("Options")).Replace(TEXT("{btn:SELECT}"), bXbox ? TEXT("View") : TEXT("Create"));
}

TArray<FString> ARemasterGame::MenuRows() const { return { TEXT("Continue"), Named(TEXT("Buttons: {btn:A} confirms, {btn:B} runs")), TEXT("Quit to desktop") }; }

void ARemasterGame::Say(const TArray<FString>& What) { if (What.Num()) { Pages = What; Page = 0; Shown = Opened = 0; } }

void ARemasterGame::Talk()
{
	const FIntPoint T = Hero.At + STEP[Hero.Facing];
	for (FFigure& F : People) if (F.At == T)
	{
		F.Facing = Hero.Facing ^ 1; Pose(F, false); Talking = &F; Say(F.Says); if (!F.Says.Num()) { F.Facing = F.Home; Pose(F, false); Talking = nullptr; }
		return;
	}
	for (const FSign& S : Signs) if (S.At == T) return Say(S.Says);
}

bool ARemasterGame::Enter(FIntPoint T)
{
	for (const FDoor& D : Doors) if (T.X >= D.X && T.X < D.X + D.W && T.Y >= D.Z && T.Y < D.Z + D.H
		&& (D.Way == 1 ? Hero.Facing == SOUTH : D.Way == 2 ? Hero.Facing == NORTH : Hero.Facing >= WEST))
	{
		const FObj* There; if (!Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(D.To), There)) { Say({ TEXT("This way isn't part of the first piece yet.") }); return true; }
		const FObj O = (*There)->GetArrayField(TEXT("doors"))[D.Door]->AsObject(); Arrive = Tile(O) + FIntPoint(O->GetIntegerField(TEXT("w")) / 2, 0);
		const TArray<FString> Walls = Strings(*There, TEXT("blocked")); const int Way = O->GetIntegerField(TEXT("way"));
		const auto Open = [&](FIntPoint P) { return Walls.IsValidIndex(P.Y) && Walls[P.Y].IsValidIndex(P.X) && Walls[P.Y][P.X] != '#'; };
		// out of it the other way than it is gone into; off its tile where that is inside a wall
		ArriveFacing = Way == 1 ? NORTH : Way == 2 ? SOUTH : Open(Arrive + STEP[WEST]) ? WEST : EAST;
		if (!Open(Arrive)) Arrive += STEP[ArriveFacing];
		Going = D.To; return true;
	}
	return false;
}

void ARemasterGame::Walk(float Seconds)
{
	if (Hero.Moving > 0)
	{
		Hero.Moving -= Seconds * Hero.Speed;
		if (Hero.Moving > 0) return Pose(Hero, Hero.Speed > WALK);
		Hero.Steps++; // what is left over goes into the next step, so that a run stays even
	}
	const int Way = Wanted();
	if (Way < 0) { Hero.Moving = Held = 0; return Pose(Hero, false); }
	if (Way != Hero.Facing && Held == 0) { Hero.Facing = Way; Held = KINDA_SMALL_NUMBER; Hero.Moving = 0; return Pose(Hero, false); }
	Hero.Facing = Way; if (Held < TURN && Hero.Moving == 0) { Held += Seconds; return Pose(Hero, false); }
	const FIntPoint To = Hero.At + STEP[Way];
	if (Free(To)) { Hero.From = Hero.At; Hero.At = To; Hero.Speed = Running() ? RUN : WALK; Hero.Moving = FMath::Max(1 + Hero.Moving, 0.01f); }
	else { Hero.Moving = 0; if (!Enter(To)) Enter(Hero.At); }
	Pose(Hero, Hero.Moving > 0 && Hero.Speed > WALK);
}

void ARemasterGame::Live(FFigure& F, float Seconds, bool bFree)
{
	if (F.Moving > 0) { F.Moving -= Seconds * F.Speed; if (F.Moving <= 0) { F.Moving = 0; F.From = F.At; F.Steps++; } return Pose(F, false); }
	if (!bFree || !F.Ways.Num() || (F.Wait -= Seconds) > 0) return;
	F.Wait = FMath::RandRange(1, 4) * 16 / 30.f; F.Facing = F.Home = F.Ways[FMath::RandHelper(F.Ways.Num())];
	const FIntPoint To = F.At + STEP[F.Facing], Away = To - F.Start;
	if (F.bWalks && FMath::Abs(Away.X) <= F.Area.X && FMath::Abs(Away.Y) <= F.Area.Y && Free(To) && Hero.At != To && (Hero.Moving <= 0 || Hero.From != To)) { F.From = F.At; F.At = To; F.Speed = WALK; F.Moving = 1; }
	Pose(F, false);
}

void ARemasterGame::Look(float Seconds)
{
	FVector At = Place(Hero); CameraHeight = FMath::FInterpTo(CameraHeight, At.Z / TILE, Seconds, 8); At.Z = CameraHeight * TILE + 90;
	const FRotator Turn(-PITCH, -90, 0); const float Away = bOutside ? DISTANCE : DISTANCE * 0.8f;
	FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); const float Aspect = Screen.X / FMath::Max(Screen.Y, 1.);
	if (!bOutside) // a room stays in the middle of the screen, a bigger one than that scrolls up to its walls
	{
		const float Tall = Away * FMath::Tan(FMath::DegreesToRadians(VIEW / 2)); const FVector2D Half(Tall * Aspect, Tall / FMath::Sin(FMath::DegreesToRadians(PITCH)));
		const auto Within = [](float V, float Low, float High) { return Low > High ? (Low + High) / 2 : FMath::Clamp(V, Low, High); };
		At.X = Within(At.X, Room.Min.X + Half.X - TILE, Room.Max.X - Half.X + TILE); At.Y = Within(At.Y, Room.Min.Y + Half.Y - TILE, Room.Max.Y - Half.Y + TILE);
	}
	const FVector Lens = At - Turn.Vector() * Away; Camera->SetWorldLocationAndRotation(Lens, Turn);
	const auto Straighten = [&](FFigure& F) // the higher end is nearer to the camera: moved so much inwards that it stays above the feet
	{
		const FVector From = Place(F) - Lens; const float Tall = F.Quad->GetRelativeScale3D().Y * TILE;
		F.Look->SetScalarParameterValue(TEXT("Lean"), -From.X * Tall * FMath::Sin(FMath::DegreesToRadians(PITCH)) / (From | Turn.Vector()));
	};
	Straighten(Hero); for (FFigure& F : People) Straighten(F);
	// the same height of world on every screen: a wider one only sees more to the sides
	Camera->SetAspectRatio(Aspect); // Unreal takes the angle below as this shape's
	Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(VIEW / 2)) * Aspect)));
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Away; Camera->PostProcessSettings.DepthOfFieldSensorWidth = 150 * Aspect;
}

void ARemasterGame::Tick(float Seconds)
{
	Super::Tick(Seconds); if (!Stage) return;
	Seconds = FMath::Min(Seconds, 0.1f); RunScript(Seconds);
	MenuOpen = FMath::Clamp(MenuOpen + (bMenu ? Seconds : -Seconds) * 8, 0.f, 1.f);
	if (Going >= 0) { Fade += Seconds * 5; if (Fade >= 1.2f) { Load(Going, Arrive, ArriveFacing); Going = -1; Fade = 1; } Look(Seconds); return; }
	Fade = FMath::Max(0.f, Fade - Seconds * 3);
	if (bMenu)
	{
		const int Rows = MenuRows().Num();
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) Row = (Row + Rows - 1) % Rows;
		if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) Row = (Row + 1) % Rows;
		if (Cancel() || Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape")) || (Confirm() && Row == 0)) bMenu = false;
		else if (Confirm() && Row == 1) { bPlayStationLayout = !bPlayStationLayout; GConfig->SetBool(TEXT("Remaster"), TEXT("PlayStationLayout"), bPlayStationLayout, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
		else if (Confirm()) UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
	}
	else if (Pages.Num())
	{
		Opened = FMath::Min(1.f, Opened + Seconds * 8); Shown += Seconds * (Running() ? 160 : 55);
		if (Confirm() || Cancel())
		{
			if (Shown < Letters(Pages[Page])) Shown = 9999;
			else if (++Page < Pages.Num()) Shown = 0;
			else { Pages.Reset(); if (Talking) { Talking->Facing = Talking->Home; Pose(*Talking, false); Talking = nullptr; } }
		}
	}
	else if (Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape")) && Hero.Moving <= 0) { bMenu = true; Row = 0; }
	else if (Confirm() && Hero.Moving <= 0) Talk();
	else Walk(Seconds);
	for (FFigure& F : People) Live(F, Seconds, !bMenu && !Pages.Num());
	Look(Seconds);
}

// ---- tests: U/D/L/R<tiles>, r<way><tiles> running, A B M buttons, W<seconds>, F frame rate, S:<name> picture, Q quit ----

void ARemasterGame::Press(FName Key, bool bDown)
{
	APlayerController* P = GetWorld()->GetFirstPlayerController();
	P->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), FKey(Key), bDown ? IE_Pressed : IE_Released, FPlatformTime::Cycles64()));
}

void ARemasterGame::RunScript(float Seconds)
{
	Counted++; Slowest = FMath::Max(Slowest, (float)FApp::GetDeltaTime());
	if (!Script.Num() || (ScriptWait -= Seconds) > 0) return;
	const FName Runs = bPlayStationLayout ? TEXT("Gamepad_FaceButton_Right") : TEXT("Gamepad_FaceButton_Bottom");
	if (!ScriptKey.IsNone())
	{
		const bool bWalk = ScriptSteps > 0; // walking ends at the goal, or on giving up in front of something
		if (bWalk && Hero.At != ScriptGoal && Going < 0 && !Pages.Num() && (ScriptSteps = Hero.Moving > 0 ? 60 : ScriptSteps - 1) > 1) return;
		Press(ScriptKey, false); if (bWalk) { Press(Runs, false); UE_LOG(LogRemaster, Display, TEXT("script: zone %d, at %d,%d, height %.2f%s"), Zone, Hero.At.X, Hero.At.Y, Height(Hero.At), Hero.At == ScriptGoal ? TEXT("") : TEXT(", stopped")); }
		ScriptKey = NAME_None; ScriptSteps = 0; ScriptWait = 0.35f; return;
	}
	FString T = Script[0]; Script.RemoveAt(0); const bool bRun = T[0] == 'r'; if (bRun) T.RightChopInline(1);
	const int N = FCString::Atoi(*T.Mid(1)); int Way = INDEX_NONE;
	if (T.Len() > 1 && FString(TEXT("UDLR")).FindChar(T[0], Way))
	{
		const FName Keys[] = { TEXT("Gamepad_DPad_Up"), TEXT("Gamepad_DPad_Down"), TEXT("Gamepad_DPad_Left"), TEXT("Gamepad_DPad_Right") };
		ScriptKey = Keys[Way]; ScriptGoal = Hero.At + STEP[Way] * N; ScriptSteps = 60; if (bRun) Press(Runs, true); Press(ScriptKey, true); ScriptWait = 0;
	}
	else if (T == TEXT("A") || T == TEXT("B") || T == TEXT("M") || T == TEXT("U") || T == TEXT("D"))
	{
		ScriptKey = T == TEXT("M") ? FName(TEXT("Gamepad_Special_Right")) : T == TEXT("U") ? FName(TEXT("Gamepad_DPad_Up")) : T == TEXT("D") ? FName(TEXT("Gamepad_DPad_Down"))
			: (T == TEXT("A")) == bPlayStationLayout ? FName(TEXT("Gamepad_FaceButton_Bottom")) : FName(TEXT("Gamepad_FaceButton_Right"));
		Press(ScriptKey, true); ScriptWait = 0.05f;
	}
	else if (T[0] == 'W') ScriptWait = FCString::Atof(*T.Mid(1));
	else if (T[0] == 'F')
	{
		const double Now = FPlatformTime::Seconds(); UE_LOG(LogRemaster, Display, TEXT("frames: %.1f a second, slowest %.1f ms"), Counted / (Now - CountedFrom), Slowest * 1000);
		Counted = 0; CountedFrom = Now; Slowest = 0;
		TArray<FInputDeviceId> Pads; IPlatformInputDeviceMapper::Get().GetAllConnectedInputDevices(Pads);
		for (const FInputDeviceId& Id : Pads) UE_LOG(LogRemaster, Display, TEXT("device %d: %s"), Id.GetId(), *UInputDeviceSubsystem::Get()->GetInputDeviceHardwareIdentifier(Id).ToString());
		const APlayerController* P = GetWorld()->GetFirstPlayerController(); const FVector X = P->PlayerInput->GetRawVectorKeyValue(EKeys::Gamepad_LeftX), Y = P->PlayerInput->GetRawVectorKeyValue(EKeys::Gamepad_LeftY);
		UE_LOG(LogRemaster, Display, TEXT("last used: %s, left stick %f %f"), *UInputDeviceSubsystem::Get()->GetMostRecentlyUsedHardwareDevice(P->GetPlatformUserId()).HardwareDeviceIdentifier.ToString(), X.X, Y.X);
	}
	else if (T.StartsWith(TEXT("S:"))) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir() / TEXT("pictures") / T.Mid(2) + TEXT(".png"), true, false); ScriptWait = 0.5f; }
	else if (T[0] == 'Q') UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
}

// ---- the dialogue box and the small menu ----

UTexture2D* ARemasterHUD::Art(const TCHAR* Name)
{
	TObjectPtr<UTexture2D>& T = Arts.FindOrAdd(Name); if (!T) T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Boundless/ui/T_%s.T_%s"), Name, Name)); return T;
}

void ARemasterHUD::Box(float X, float Y, float W, float H, float Corner, float Alpha)
{
	const float Xs[] = { X, X + Corner, X + W - Corner, X + W }, Ys[] = { Y, Y + Corner, Y + H - Corner, Y + H }, Uv[] = { 0, 0.375f, 0.625f, 1 };
	for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++)
		DrawTexture(Art(TEXT("box")), Xs[i], Ys[j], Xs[i + 1] - Xs[i], Ys[j + 1] - Ys[j], Uv[i], Uv[j], Uv[i + 1] - Uv[i], Uv[j + 1] - Uv[j], FLinearColor(1, 1, 1, Alpha));
}

void ARemasterHUD::Write(const FString& Text, float X, float Y, int Scale, int Count, float Alpha)
{
	const ARemasterGame* G = GetWorld()->GetAuthGameMode<ARemasterGame>(); UTexture2D* Ink = Art(TEXT("font")); if (!Ink) return;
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
	Super::DrawHUD(); const ARemasterGame* G = GetWorld()->GetAuthGameMode<ARemasterGame>(); if (!G) return;
	const float W = Canvas->SizeX, H = Canvas->SizeY; const int S = FMath::Max(1, FMath::RoundToInt(H / 288)); const auto Ease = [](float T) { return 1 - FMath::Square(1 - T); };
	if (G->Pages.Num())
	{
		const float A = Ease(G->Opened), Bw = 280 * S, Bh = 52 * S, X = FMath::RoundToFloat((W - Bw) / 2), Y = FMath::RoundToFloat(H - Bh - 10 * S + (1 - A) * 14 * S);
		const FString Text = G->Named(G->Pages[G->Page]); Box(X, Y, Bw, Bh, 11 * S, A); Write(Text, X + 16 * S, Y + 10 * S, S, (int)G->Shown, A);
		if (G->Shown >= Text.Len()) Write(TEXT("\u25BC"), X + Bw - 22 * S, Y + Bh - 20 * S + FMath::RoundToFloat(FMath::Sin(GetWorld()->GetTimeSeconds() * 7)) * S, S, 1, A);
	}
	if (G->MenuOpen > 0)
	{
		const TArray<FString> Rows = G->MenuRows(); const float A = Ease(G->MenuOpen), Bw = 200 * S, Bh = (22 + Rows.Num() * 20) * S, X = FMath::RoundToFloat(W - Bw - 10 * S + (1 - A) * 20 * S), Y = 10 * S;
		Box(X, Y, Bw, Bh, 11 * S, A);
		for (int i = 0; i < Rows.Num(); i++) { if (i == G->Row) Write(TEXT("\u2192"), X + 12 * S, Y + (12 + i * 20) * S, S, 1, A); Write(Rows[i], X + 26 * S, Y + (12 + i * 20) * S, S, 999, A); }
	}
	if (G->Fade > 0) DrawRect(FLinearColor(0, 0, 0, FMath::Min(1.f, G->Fade)), 0, 0, W, H);
}
