// Castelia City: its streets on curves, Burgh's threads, the crowds of the avenues, and the ship coming into the harbour (convert/castelia.py).
#include "Staging.h"
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "ProceduralMeshComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterCastelia, Log, All);

namespace Castelia
{
constexpr float TILE = 100;
constexpr int GYM = 29, HATCH = 488, STOREY = 40;           // Burgh's Gym, his own room over it, tiles from one of its floors to the next
const FIntPoint STEP[4] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
constexpr int CROWD = 10, LANE = 12, SEEN = 16;             // how many walk an avenue, tiles in a row they need, from where on nobody sees them come and go
}
using namespace Castelia;

// ---- streets that bend ----

void ARemasterGame::ReadStreets(const FObj& S, int From)
{
	Bends.Reset(); Threads.Reset(); Lanes.Reset(); Strung = -1; bRush = false; Turned = 0; double Pitch = 0; S->TryGetNumberField(TEXT("pitch"), Pitch); LooksDown = Pitch; Pitch = 0; S->TryGetNumberField(TEXT("away"), Pitch); Closer = Pitch; Landing = Zone == GYM && From == HATCH;
	const TArray<TSharedPtr<FJsonValue>>* All;
	if (S->TryGetArrayField(TEXT("bend"), All))
	{
		Bends.SetNum(Width * Depth);
		for (const auto& V : *All) { const auto& B = V->AsArray(); const auto N = [&](int i) { return B[i]->AsNumber(); }; Bends[int(N(1)) * Width + int(N(0))] = { FVector2D(N(2), N(3)), float(N(4)), int(N(5)), int(N(6)), int(N(7)), true }; }
	}
	if (S->TryGetArrayField(TEXT("cocoons"), All)) for (const auto& V : *All)
	{
		const FObj O = V->AsObject(); const auto N = [&](const TCHAR* K) { double R = 0; O->TryGetNumberField(K, R); return int(R); }; const TArray<TSharedPtr<FJsonValue>>* To;
		Threads.Add({ { N(TEXT("x")), N(TEXT("z")) }, O->TryGetArrayField(TEXT("to"), To) ? FIntPoint((*To)[0]->AsNumber(), (*To)[1]->AsNumber()) : FIntPoint::ZeroValue, N(TEXT("way")), N(TEXT("out")), N(TEXT("land")) });
	}
}

const ARemasterGame::FBend* ARemasterGame::Bend(FIntPoint T) const { return Bends.Num() && T.X >= 0 && T.Y >= 0 && T.X < Width && T.Y < Depth && Bends[T.Y * Width + T.X].bOn ? &Bends[T.Y * Width + T.X] : nullptr; }

FVector2D ARemasterGame::Bent(FVector2D P, float* Yaw) const // where a point of the tiles really lies, in tiles
{
	if (Yaw) *Yaw = 0;
	if (!Bends.Num()) return P;
	const FVector2D Q = P - 0.5; const FIntPoint T(FMath::FloorToInt(Q.X), FMath::FloorToInt(Q.Y)); const FVector2D F = Q - FVector2D(T); FVector2D At(0, 0); double All = 0, Turn = 0; const FBend* First = nullptr;
	for (int i = 0; i < 4; i++) if (const FBend* B = Bend(T + FIntPoint(i & 1, i >> 1)))
	{
		const double W = (i & 1 ? F.X : 1 - F.X) * (i >> 1 ? F.Y : 1 - F.Y); if (W < 1e-6) continue;
		if (!First) First = B;
		At += B->At * W; Turn += FMath::FindDeltaAngleDegrees(First->Yaw, B->Yaw) * W; All += W;
	}
	if (!First) return P;
	if (Yaw) *Yaw = First->Yaw + Turn / All;
	return At / All;
}

void ARemasterGame::Stand(FFigure& F) // upright on its feet, towards the camera
{
	Settle(F); const auto Beneath = [&](FIntPoint T, bool bOver) { const auto* High = bOver ? nullptr : Bridges.Find(T); return High && High->Value > Height(T) + 1; }; if (F.Look && Bridges.Num() && !Heads) F.Look->SetScalarParameterValue(TEXT("Under"), Beneath(F.At, F.bOver) || Beneath(F.From, F.bWasOver));
	const FQuat Round = FRotator(0, Turned, 0).Quaternion(); if (Bends.Num() || Views.Num()) F.Quad->SetRelativeRotation(Round * FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat());
	const float Up = &F == &Hero && bSurfing ? 26.f + (F.Hop > 0 ? 0.f : FMath::Sin(SurfTime * 4.f) * 4.5f) : 0.f; // on its mount
	F.Quad->SetRelativeLocation(Place(F) + Round.RotateVector(FVector(0, F.Nudge, Up + F.Quad->GetRelativeScale3D().Y * TILE * (0.5f - 1 / (16 * F.Size.Y)))));
}

// ---- Burgh's Gym: into a cocoon, along its thread, out of the other one ----

bool ARemasterGame::Climb(FIntPoint T)
{
	if (T == Hero.At) return false;
	if (Zone == HATCH && (T == FIntPoint(15, 20) || T == FIntPoint(9, 13))) return Begin(T.X == 15 ? 1 : 2);
	Strung = Threads.IndexOfByPredicate([&](const FThread& F) { return F.Way == Hero.Facing && F.At == T + STEP[Hero.Facing]; });
	const int Closed = Strung < 0 ? 0 : Threads[Strung].Land == 4 ? 265 : Threads[Strung].At == FIntPoint(105, 15) ? 266 : 0; // two cocoons break open in the story: coming back from Burgh, and after Jack
	if (Closed && !Story.Flags.Contains(Closed)) Strung = -1;
	return Strung >= 0 && Begin(1);
}

bool ARemasterGame::Slide()
{
	if (Landing) { Landing = 0; Hero.Quad->SetVisibility(false); return Begin(Hero.At.X >= 2 * STOREY ? 5 : 4); }
	const FThread F = Threads[Strung]; const auto Run = [&](int Script) { Strung = -1; bAway = false; Begin(Script); Runner.Put(0x8000, F.At.Y); Runner.Put(0x8001, F.Out); return true; };
	if (F.Land) return Run(3);
	if (Hero.At != F.To)
	{
		const FVector From = Place(Hero); Hero.At = Hero.From = F.To; Hero.Quad->SetVisibility(false); Pose(Hero, false); const FVector To = Place(Hero);
		Watch(FVector2D(To) / TILE, To.Z / TILE, FMath::Clamp(FVector::Dist(From, To) / TILE / 12, 0.8f, 1.8f)); return true;
	}
	return WatchFor > 0 || Run(2);
}

// ---- the crowds ----

void ARemasterGame::Rush(float Seconds)
{
	const auto Far = [&](FIntPoint T) { return FMath::Abs(T.Y - Hero.At.Y) > SEEN; };
	const auto Send = [&](FFigure& F, bool bAnywhere) // onto a lane: one goes up it, the next one down
	{
		const int i = Luck.RandHelper(Lanes.Num()), Long = Lanes[i].Value; const bool bUp = i & 1; const FIntPoint T = Lanes[i].Key + FIntPoint(0, bAnywhere ? Luck.RandHelper(Long) : bUp ? Long - 1 : 0);
		if (!Free(T) || T == Hero.At || (!bAnywhere && !Far(T))) return;
		F.At = F.From = T; F.Facing = bUp ? NORTH : SOUTH; F.Moving = F.Wait = 0; F.Quad->SetVisibility(true); Pose(F, false);
	};
	if (!Lanes.Num())
	{
		for (int x = 0; x < Width; x++) for (int z = 0, First = 0; z <= Depth; z++) if (z == Depth || !Free({ x, z })) { if (z - First >= LANE) Lanes.Emplace(FIntPoint(x, First), z - First); First = z + 1; }
		if (!Lanes.Num()) { bRush = false; return; }
		for (int i = 0; i < CROWD; i++) { FFigure& F = Beyond.AddDefaulted_GetRef(); F.At = F.From = { -9, -9 }; F.Nudge = 70 - i; Dress(F, 52 + i % 2); F.Quad->SetVisibility(false); Send(F, true); }
	}
	for (FFigure& F : Beyond)
	{
		if (F.At.X < 0) { if ((F.Wait -= Seconds) <= 0) { F.Wait = 1; Send(F, false); } continue; }
		if (F.Moving > 0 && (F.Moving -= Seconds * F.Speed) > 0) { Pose(F, false); continue; }
		const FIntPoint To = F.At + STEP[F.Facing]; F.From = F.At;
		if (Free(To) && To != Hero.At && (Hero.Moving <= 0 || To != Hero.From)) { F.Steps++; F.At = To; F.Speed = 4; F.Moving = FMath::Max(1 + F.Moving, 0.01f); F.Wait = 0; }
		else
		{
			F.Moving = 0; F.Steps &= ~1;
			if (!Open(Ground(To)) && Far(F.At)) { F.At = F.From = { -9, -9 }; F.Quad->SetVisibility(false); F.Wait = Luck.FRandRange(0.f, 3.f); continue; }
			if ((F.Wait += Seconds) > 1.2f) { F.Facing ^= 1; F.Wait = 0; } // somebody stands there: the other way then
		}
		Pose(F, false);
	}
}

// ---- the ship ----

struct FCrossing : FStaging // from the open sea into the harbour, on the harbour road's own land
{
	UStaticMeshComponent* Ship = nullptr; FVector Home; bool bIndoors = false; TArray<class UPointLightComponent*> Lamps;
	FCrossing(ARemasterGame& Game) : FStaging(Game) {}
	void Launch(UStaticMesh* Hull)
	{
		Ship = NewObject<UStaticMeshComponent>(G.Stage); Ship->SetMobility(EComponentMobility::Movable); Ship->SetupAttachment(G.Stage->GetRootComponent()); Ship->SetStaticMesh(Hull); Ship->SetCollisionEnabled(ECollisionEnabled::NoCollision); Ship->bCastShadowAsTwoSided = true; Ship->RegisterComponent();
	}
	void Widen(bool bSea, bool bDry) // water or land to the horizon
	{
		auto* Sea = NewObject<UProceduralMeshComponent>(G.Stage); Sea->SetMobility(EComponentMobility::Movable); Sea->SetupAttachment(G.Stage->GetRootComponent()); Sea->SetCollisionEnabled(ECollisionEnabled::NoCollision); Sea->SetCastShadow(false); Sea->RegisterComponent();
		TArray<FVector> Corners; TArray<FVector2D> Uvs; TArray<FVector> Up; for (int i = 0; i < 4; i++) { const FVector2D P(i & 1 ? 6000 : -6000, i >> 1 ? 500 : -9000); Corners.Add(FVector(P, bSea ? SEA : -4) * TILE); Uvs.Add(P / 4); Up.Add(FVector::UpVector); } // to the horizon: the land's own sea ends in sight of its road
		Sea->CreateMeshSection(0, Corners, { 0, 2, 1, 1, 2, 3 }, Up, Uvs, {}, {}, false); Sea->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/materials/MI_t18_sea_mizu1_3o.MI_t18_sea_mizu1_3o")));
		if (!bSea) { auto* Woods = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")), G.Stage); Woods->SetVectorParameterValue(TEXT("Color"), bDry ? FLinearColor(0.20f, 0.085f, 0.045f) : FLinearColor(0.025f, 0.170f, 0.045f)); Sea->SetMaterial(0, Woods); } // from the air: woods to the horizon, or Lentimas's dry earth
	}
	bool Begin(const TCHAR* Model = TEXT("ship"), const TCHAR* Land = TEXT("28"), bool bSea = true)
	{
		const FObj* S; UStaticMesh* Hull = LoadObject<UStaticMesh>(nullptr, *ModelPath(Model)); if (!Hull || !G.Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(Land, S)) return false;
		G.FieldLook = G.Camera->PostProcessSettings; G.Field = G.Stage; G.Field->SetActorHiddenInGame(true); if (G.Day) G.Day->SetActorHiddenInGame(true);
		Home = G.Base; G.Base = FVector::ZeroVector; Lamps = MoveTemp(G.Lamps); G.Lamps.Reset(); bIndoors = !G.bOutside; G.bOutside = true; G.Build(*S); G.Light();
		Launch(Hull);
		G.Sparks.Reset(); G.Fade = 1; G.FadeTo = 0; UE_LOG(LogRemasterCastelia, Display, TEXT("the %s sets out"), Model);
		for (auto* C : TInlineComponentArray<UStaticMeshComponent*>(G.Stage)) if (C != Ship && C->GetStaticMesh() && (C->GetStaticMesh() == Hull || C->GetStaticMesh()->GetName() == TEXT("o56_331") || (bSea && C->GetStaticMesh()->GetName().EndsWith(TEXT("_far"))))) C->SetVisibility(false); // skies painted on boards, for the streets; and the one that stands there
		Widen(bSea, FCString::Atoi(Land) == 458);
		return true;
	}
	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; Clock += Seconds; if ((G.Confirm() || G.Cancel()) && Time > 1 && Time < Long()) Time = Long();
		if (Time >= Long()) G.FadeTo = 1;
		if (Time >= Long() && G.Fade >= 0.99f) { Leave(); return false; }
		Steer(); return true;
	}
	virtual void Steer()
	{
		Ship->SetRelativeLocationAndRotation(FVector(47.4f, Bow(), SEA - 0.1f + 0.12f * FMath::Sin(Clock * 1.1f)) * TILE, FRotator(0.5f * FMath::Sin(Clock * 0.8f), -90, 0.8f * FMath::Sin(Clock * 0.6f)));
	}
	static constexpr float LONG = 9, SEA = -2.72f; float Bow() const { return 175 - 7.5f * Clock; } // its middle, in tiles from the north
	virtual float Long() const { return LONG; }
	virtual void Leave()
	{
		G.Stage->Destroy(); G.Stage = G.Field; G.Field = nullptr; G.Stage->SetActorHiddenInGame(false); if (G.Day) G.Day->SetActorHiddenInGame(false);
		G.Base = Home; G.Lamps = MoveTemp(Lamps); G.bOutside = !bIndoors; G.LitFor = -1; G.Camera->PostProcessSettings = G.FieldLook;
	}
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float Seconds) override // beside it over the water first, then up behind it, the city ahead
	{
		const float Up = FMath::SmoothStep(2.5f, 7.5f, Time); const FVector At(FMath::Lerp(66.f, 47.4f, Up), Bow() + FMath::Lerp(20.f, 58.f, Up), FMath::Lerp(4.f, 24.f, Up));
		G.Frame(At * TILE, FMath::Lerp(-3.f, 9.f, Up), 4500, 4, FMath::Lerp(24.f, 0.f, Up));
	}
	virtual void Draw(ARemasterHUD& On, int S) override {}
};

struct FFlight : FCrossing // down Mistralton's runway to the north, and up; or out of Lentimas to the south
{
	const bool bBack; const float Way, X, From, Floor; // Way: north -1, south 1
	FFlight(ARemasterGame& Game, bool bBackTo) : FCrossing(Game), bBack(bBackTo), Way(bBack ? 1 : -1), X(bBack ? 4 : 15), From(bBack ? 15 : 72), Floor(bBack ? -5 : 0) {}
	float Along() const { return From + Way * 0.85f * Clock * Clock; } float High() const { const float T = FMath::Max(0.f, Clock - 3.8f); return Floor + 0.42f * T * T; }
	virtual void Steer() override { const float Up = FMath::SmoothStep(3.4f, 5.5f, Clock); Ship->SetRelativeLocationAndRotation(FVector(X, Along(), High() + 0.02f * FMath::Sin(Clock * 40) * (1 - Up)) * TILE, (FRotator(14 * Up, 90 * Way, 1.5f * Up * FMath::Sin(Clock * 1.7f)).Quaternion() * FRotator(0, TURN + 90, 0).Quaternion()).Rotator()); }
	static constexpr float TURN = 180; // the model's nose points south
	virtual void Look(float Seconds) override // low beside the runway while it gathers speed, then behind it as the land falls away
	{
		const float Up = FMath::SmoothStep(3.f, 7.f, Time); const FVector At(X - Way * FMath::Lerp(1.5f, 0.f, Up), Along() - Way * FMath::Lerp(8.f, 17.f, Up), High() + FMath::Lerp(1.f, 7.f, Up));
		G.Frame(At * TILE, FMath::Lerp(8.f, 12.f, Up), 2600, 4, FMath::Lerp(8.f, 0.f, Up) + (bBack ? 180 : 0));
	}
};
TUniquePtr<FStaging> FStaging::Flight(ARemasterGame& G, bool bBack) { TUniquePtr<FFlight> O = MakeUnique<FFlight>(G, bBack); if (!O->Begin(TEXT("o9_331"), bBack ? TEXT("458") : TEXT("107"), false)) return nullptr; return O; }

struct FIce : FCrossing // Team Plasma's frigate comes over Opelucid City, and buries it in ice: the ROM's films 14 and 15
{
	using FCrossing::FCrossing;
	static constexpr float COMES = 5, FIRES = 6.2f, TURNS = 8.6f, ENDS = 13, SHOT = 0.28f; static constexpr int VOLLEY = 1717, EVENT = 0x4031; AActor* Iced = nullptr; TArray<class UPointLightComponent*> Cold; int Shots = 0; bool bIced = false;
	bool Start()
	{
		if (!Begin(TEXT("frigate"), TEXT("120"), false)) return false;
		AActor* Warm = G.Stage; auto Lit = MoveTemp(G.Lamps); G.Lamps.Reset(); int& Event = G.Story.Vars.FindOrAdd(EVENT); const int Was = Event; Event = 1; G.Build(G.Data->GetObjectField(TEXT("scenes"))->GetObjectField(TEXT("120"))); G.Light(); // the city of afterwards stands ready, unseen
		if (Was) Event = Was; else G.Story.Vars.Remove(EVENT); Iced = G.Stage; Iced->SetActorHiddenInGame(true); Cold = MoveTemp(G.Lamps); G.Lamps = MoveTemp(Lit); G.Stage = Warm; G.Speaker->Music(-1); return true;
	}
	virtual float Long() const override { return ENDS; }
	FVector Where() const { const float In = 1 - FMath::Pow(1 - FMath::Clamp(Clock / COMES, 0.f, 1.f), 3.f); return FVector(FMath::Lerp(-70.f, 36.f, In), 22, 17 + 0.35f * FMath::Sin(Clock * 1.3f)); } // the middle of its hull
	static constexpr float GROWN = 5; // as the film shows it
	virtual void Steer() override
	{
		const FRotator Heads(0, 90, 1.2f * FMath::Sin(Clock * 0.9f)); Ship->SetRelativeScale3D(FVector(GROWN)); Ship->SetRelativeLocationAndRotation((Where() - Heads.RotateVector(FVector(2.05f, 1.1f, 0) * GROWN)) * TILE, Heads); // the model's bow points north, and its middle is not at its root
		const FVector Belly = (Where() + FVector(4, 0, -6)) * TILE; const auto R = [](float A, float B) { return FMath::FRandRange(A, B); };
		if (Time > COMES && Time < FIRES) for (int i = 0; i < 2; i++) { const FVector Off(R(-500, 500), 0, R(-400, 400)); G.Sparks.Add({ Belly + Off, -Off * 2.2f, 0.45f, 0.45f, 70, 0, FLinearColor(0.55f, 0.85f, 1, 0.8f), 0 }); } // it gathers
		if (!bIced && Time > FIRES + Shots * SHOT && Time < TURNS)
		{
			const FVector To(R(10, 54) * TILE, R(14, 46) * TILE, 60); const float Falls = 0.5f; Shots++; G.Jolt = 0.55f; if (Shots % 3 == 1) G.Speaker->Play(VOLLEY);
			for (int i = 0; i < 14; i++) G.Sparks.Add({ FMath::Lerp(Belly, To, i / 40.f), (To - Belly) / Falls * R(0.9f, 1.05f), Falls, Falls, R(45, 110), 0, FLinearColor(0.70f, 0.92f, 1, 0.9f), 0 });
			for (int i = 0; i < 12; i++) G.Sparks.Add({ To, FVector(R(-420, 420), R(-200, 200), R(200, 900)), 0.9f, 0.9f, R(40, 90), 1500, FLinearColor(0.80f, 0.95f, 1, 0.85f), 0 });
		}
		if (!bIced && Time >= TURNS)
		{
			bIced = true; UStaticMesh* Hull = Ship->GetStaticMesh(); G.Stage->Destroy(); G.Stage = Iced; Iced = nullptr; G.Stage->SetActorHiddenInGame(false); G.Lamps = MoveTemp(Cold); G.LitFor = -1; Launch(Hull); Widen(false, false); UE_LOG(LogRemasterCastelia, Display, TEXT("Opelucid lies under the ice")); Steer(); return;
		}
		if (bIced) G.Sparks.Add({ FVector(R(4, 60) * TILE, R(20, 62) * TILE, R(8, 18) * TILE), FVector(R(-60, 60), 0, -160), 3, 3, R(5, 11), 0, FLinearColor(0.9f, 0.97f, 1, 0.8f), 0 });
	}
	virtual void Leave() override { if (Iced) { Iced->Destroy(); Iced = nullptr; } G.Sparks.Reset(); FCrossing::Leave(); }
	virtual void Look(float Seconds) override // over the roofs to the north; then down to the frozen streets
	{
		const float Down = FMath::SmoothStep(TURNS, ENDS, Time), Near = FMath::SmoothStep(0.f, FIRES, Time); const FVector Shake(FMath::Sin(Clock * 71) * 13 * G.Jolt * G.Jolt, 0, FMath::Sin(Clock * 93) * 13 * G.Jolt * G.Jolt); G.Jolt = FMath::Max(0.f, G.Jolt - Seconds * 1.6f);
		G.Frame(FVector(32, FMath::Lerp(FMath::Lerp(84.f, 78.f, Near), 66.f, Down), FMath::Lerp(15.f, 17.f, Down)) * TILE + Shake, FMath::Lerp(-2.f, 16.f, Down), 5000, 4, 0);
	}
	virtual void Draw(ARemasterHUD& On, int S) override // a pale veil while the ice comes down
	{
		const float A = FMath::SmoothStep(TURNS - 0.9f, TURNS - 0.1f, Time) * (1 - FMath::SmoothStep(TURNS + 0.25f, TURNS + 1.6f, Time)); if (A > 0) On.DrawRect(FLinearColor(0.62f, 0.80f, 0.90f, A), 0, 0, On.Canvas->SizeX, On.Canvas->SizeY);
	}
};
TUniquePtr<FStaging> FStaging::Ice(ARemasterGame& G) { TUniquePtr<FIce> O = MakeUnique<FIce>(G); if (!O->Start()) return nullptr; return O; }
TUniquePtr<FStaging> FStaging::Crossing(ARemasterGame& G) { TUniquePtr<FCrossing> O = MakeUnique<FCrossing>(G); if (!O->Begin()) return nullptr; return O; }
