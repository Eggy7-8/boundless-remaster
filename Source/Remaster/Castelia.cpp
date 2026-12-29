// Castelia City: its streets on curves, Burgh's threads, the crowds of the avenues, and two films: the ship coming into the harbour, a badge going into its case (convert/castelia.py).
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
	const FQuat Round = FRotator(0, Turned, 0).Quaternion(); if (Bends.Num()) F.Quad->SetRelativeRotation(Round * FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat());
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

struct FCrossing : FStaging // from the open sea into the harbour, on the harbour road's own land. shortcut: Castelia only; when the story sails elsewhere
{
	UStaticMeshComponent* Ship = nullptr; FVector Home; bool bIndoors = false; TArray<class UPointLightComponent*> Lamps;
	FCrossing(ARemasterGame& Game) : FStaging(Game) {}
	bool Begin()
	{
		const FObj* S; UStaticMesh* Hull = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Boundless/meshes/ship.ship")); if (!Hull || !G.Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(TEXT("28"), S)) return false;
		G.FieldLook = G.Camera->PostProcessSettings; G.Field = G.Stage; G.Field->SetActorHiddenInGame(true); if (G.Day) G.Day->SetActorHiddenInGame(true);
		Home = G.Base; G.Base = FVector::ZeroVector; Lamps = MoveTemp(G.Lamps); G.Lamps.Reset(); bIndoors = !G.bOutside; G.bOutside = true; G.Build(*S); G.Light();
		Ship = NewObject<UStaticMeshComponent>(G.Stage); Ship->SetMobility(EComponentMobility::Movable); Ship->SetupAttachment(G.Stage->GetRootComponent()); Ship->SetStaticMesh(Hull); Ship->SetCollisionEnabled(ECollisionEnabled::NoCollision); Ship->bCastShadowAsTwoSided = true; Ship->RegisterComponent();
		for (auto* C : TInlineComponentArray<UStaticMeshComponent*>(G.Stage)) if (C->GetStaticMesh() && C->GetStaticMesh()->GetName().EndsWith(TEXT("_far"))) C->SetVisibility(false); // skies painted on boards, for the streets
		auto* Sea = NewObject<UProceduralMeshComponent>(G.Stage); Sea->SetMobility(EComponentMobility::Movable); Sea->SetupAttachment(G.Stage->GetRootComponent()); Sea->SetCollisionEnabled(ECollisionEnabled::NoCollision); Sea->SetCastShadow(false); Sea->RegisterComponent();
		TArray<FVector> Corners; TArray<FVector2D> Uvs; TArray<FVector> Up; for (int i = 0; i < 4; i++) { const FVector2D P(i & 1 ? 6000 : -6000, i >> 1 ? 500 : -9000); Corners.Add(FVector(P, SEA) * TILE); Uvs.Add(P / 4); Up.Add(FVector::UpVector); } // to the horizon: the land's own sea ends in sight of its road
		Sea->CreateMeshSection(0, Corners, { 0, 2, 1, 1, 2, 3 }, Up, Uvs, {}, {}, false); Sea->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/materials/MI_t18_sea_mizu1_3o.MI_t18_sea_mizu1_3o")));
		G.Sparks.Reset(); G.Fade = 1; G.FadeTo = 0; UE_LOG(LogRemasterCastelia, Display, TEXT("the ship sails")); return true;
	}
	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; Clock += Seconds; if (G.Confirm() && Time > 1 && Time < LONG) Time = LONG;
		if (Time >= LONG) G.FadeTo = 1;
		if (Time >= LONG && G.Fade >= 0.99f) { Leave(); return false; }
		Ship->SetRelativeLocationAndRotation(FVector(47.4f, Bow(), SEA - 0.1f + 0.12f * FMath::Sin(Clock * 1.1f)) * TILE, FRotator(0.5f * FMath::Sin(Clock * 0.8f), -90, 0.8f * FMath::Sin(Clock * 0.6f))); return true;
	}
	static constexpr float LONG = 9, SEA = -2.72f; float Bow() const { return 175 - 7.5f * Clock; } // its middle, in tiles from the north
	void Leave()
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
TUniquePtr<FStaging> FStaging::Crossing(ARemasterGame& G) { TUniquePtr<FCrossing> O = MakeUnique<FCrossing>(G); if (!O->Begin()) return nullptr; return O; }

// ---- the badge ----

struct FAward : FStaging
{
	int Badge; FAward(ARemasterGame& Game, int Number) : FStaging(Game), Badge(Number) { UE_LOG(LogRemasterCastelia, Display, TEXT("badge %d"), Number + 1); }
	static constexpr float OPENS = 0.45f, SHINES = 1, FLIES = 2.8f, LANDS = 3.2f, LONG = 4.8f;
	virtual bool Tick(float Seconds) override { Time += Seconds; if (G.Confirm() && Time > SHINES + 0.8f) Time = FMath::Max(Time, Time < FLIES ? FLIES : LONG - 0.3f); return Time < LONG; }
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float Seconds) override {} // the field stays as it was, behind it all
	virtual void Draw(ARemasterHUD& On, int S) override
	{
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY, K = FMath::Max(1, FMath::FloorToInt(H * 0.76f / 256)), All = FMath::Clamp((LONG - Time) / 0.3f, 0.f, 1.f);
		const auto Ease = [](float T) { T = FMath::Clamp(T, 0.f, 1.f); return 1 - FMath::Cube(1 - T); }; const auto Ink = [&](float R, float Gr, float B, float A = 1) { return FLinearColor(R, Gr, B, A * All); };
		UTexture2D* Sheet = On.Art(TEXT("badges")); UTexture2D* Lid = On.Art(TEXT("badge_lid")); if (!Sheet || !Lid) return;
		const float Side = 256 * K, X = FMath::RoundToFloat((W - Side) / 2), Y = FMath::RoundToFloat((H - Side) / 2 + 12 * K + (1 - Ease(Time / 0.4f)) * H * 0.7f), Open = Ease((Time - OPENS) / 0.5f);
		On.DrawRect(Ink(0.005f, 0.006f, 0.012f, 0.8f * Ease(Time / 0.35f)), 0, 0, W, H);
		const auto Put = [&](int Which, int State, FVector2D Mid, float Big, float A, float Thin = 1) { const float Bw = 64 * K * Big * Thin, Bh = 128 * K * Big; On.DrawTexture(Sheet, Mid.X - Bw / 2, Mid.Y - Bh / 2, Bw, Bh, State / 4.f, Which / 8.f, 0.25f, 0.125f, Ink(1, 1, 1, A)); };
		const auto Slot = [&](int i) { return FVector2D(X + (32 + i % 4 * 64) * K, Y + (64 + i / 4 * 128) * K); };
		const auto Star = [&](FVector2D P, float R, float A) { const float D = S; R = FMath::GridSnap(R, D); On.DrawRect(Ink(1, 1, 1, A), P.X - R, P.Y - D / 2, 2 * R, D); On.DrawRect(Ink(1, 1, 1, A), P.X - D / 2, P.Y - R, D, 2 * R); On.DrawRect(Ink(1, 1, 0.8f, A), P.X - D, P.Y - D, 2 * D, 2 * D); };
		// the case and what lies in it
		On.DrawRect(Ink(0, 0, 0, 0.4f), X + 4 * K, Y + 5 * K, Side, Side); On.DrawRect(Ink(0.012f, 0.015f, 0.016f), X, Y, Side, Side); On.DrawRect(Ink(0.03f, 0.03f, 0.03f), X + 3 * K, Y + 3 * K, Side - 6 * K, Side - 6 * K);
		for (int i = 0; i < 8; i++) { On.DrawRect(Ink(0.017f, 0.018f, 0.02f), Slot(i).X - 28 * K, Slot(i).Y - 58 * K, 56 * K, 116 * K); const bool bHas = G.Story.Badges.Contains(i) && (i != Badge || Time >= LANDS); Put(i, bHas ? 1 : 0, Slot(i), 1, bHas ? 1 : 0.55f); }
		if (Open < 1) { const float High = Side * FMath::Cos(Open * PI / 2); On.DrawTexture(Lid, X, Y, Side, High, 0, 0, 1, 1, Ink(1 - 0.5f * Open, 1 - 0.5f * Open, 1 - 0.5f * Open)); }
		else { On.DrawRect(Ink(0.07f, 0.41f, 0.66f), X, Y - 14 * K, Side, 12 * K); On.DrawRect(Ink(0.022f, 0.028f, 0.028f), X, Y - 2 * K, Side, 2 * K); } // the lid, seen from its edge
		if (Time < SHINES) return;
		// the new one: a light, then itself, then to its place
		const FVector2D Mid(W / 2, H / 2); const float Fly = FMath::SmoothStep(FLIES, LANDS, Time), Pop = Ease((Time - SHINES) / 0.35f), White = 1 - FMath::SmoothStep(SHINES + 0.45f, SHINES + 1.f, Time);
		const FVector2D At = FMath::Lerp(Mid, Slot(Badge), Fly); const float Big = FMath::Lerp(Pop * 2 + 0.06f * FMath::Sin(Time * 3), 1.f, Fly);
		if (Fly < 1)
		{
			On.DrawRect(Ink(0, 0, 0, 0.55f * Pop * (1 - Fly)), 0, 0, W, H); TArray<FCanvasUVTri> Rays;
			for (int i = 0; i < 14; i++)
			{
				const float A = 2 * PI * i / 14 + Time * 0.35f, Wide = i % 2 ? 0.07f : 0.13f, Long = H * (i % 2 ? 0.42f : 0.62f) * Pop; FCanvasUVTri& T = Rays.AddDefaulted_GetRef(); const FLinearColor C = Ink(1, 0.93f, 0.62f, 0.34f * (1 - Fly));
				T.V0_Pos = At; T.V1_Pos = At + FVector2D(FMath::Cos(A - Wide), FMath::Sin(A - Wide)) * Long; T.V2_Pos = At + FVector2D(FMath::Cos(A + Wide), FMath::Sin(A + Wide)) * Long; T.V0_UV = T.V1_UV = T.V2_UV = FVector2D::ZeroVector; T.V0_Color = C; T.V1_Color = T.V2_Color = FLinearColor(C.R, C.G, C.B, 0);
			}
			if (On.Canvas->DefaultTexture && On.Canvas->DefaultTexture->GetResource()) { FCanvasTriangleItem Item(Rays, On.Canvas->DefaultTexture->GetResource()); Item.BlendMode = SE_BLEND_Translucent; On.Canvas->DrawItem(Item); }
			Put(Badge, 3, At, Big * 1.06f, 0.35f + 0.65f * White); Put(Badge, 1, At, Big, 1 - White); Put(Badge, 3, At, Big, White);
		}
		else if (const float Left = 1 - (Time - LANDS) / 0.5f; Left > 0) Put(Badge, 3, At, 1 + 0.25f * (1 - Left), Left);
		FRandomStream Rand(77 + Badge); // sparkles, each at its own time
		for (int i = 0; i < 26; i++)
		{
			const bool bLate = i >= 14; const float From = bLate ? LANDS + Rand.FRand() * 0.8f : SHINES + 0.2f + Rand.FRand() * 1.5f, T = (Time - From) / Rand.FRandRange(0.35f, 0.7f), A = Rand.FRand() * 2 * PI, R = Rand.FRandRange(0.35f, 1.f) * (bLate ? 60 : 110) * K; const int Size = Rand.RandRange(3, 7);
			if (T > 0 && T < 1) Star((bLate ? Slot(Badge) : Mid) + FVector2D(FMath::Cos(A) * 0.7f, FMath::Sin(A)) * R * (0.85f + 0.3f * T), Size * S * FMath::Sin(T * PI), FMath::Sin(T * PI));
		}
	}
};
TUniquePtr<FStaging> FStaging::Award(ARemasterGame& G, int Badge) { return MakeUnique<FAward>(G, Badge); }
