// What moves by itself out of doors: doors that open, moths at the lamps, fireflies over grass and water, petals and leaves of the season, prints in sand. Only to look at: nothing here blocks a way or is saved. The birds are in Walking.cpp.
#include "RemasterGame.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "KismetProceduralMeshLibrary.h"
#include "ProceduralMeshComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterLiving, Log, All);

namespace { constexpr float TILE = 100, SWING = 0.2f; constexpr int LEAF = 4; static const FIntPoint WAYS[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }; }

// ---- doors ----

void ARemasterGame::FindDoor(FIntPoint At, float Open) // the model of a door at a tile, if there is one; Open: 1 when it stands open already
{
	Leaves.Reset(); DoorOpen = Open; if (!bOutside || !Stage) return;
	const FVector Near = Base + FVector(At.X + 0.5f, At.Y + 0.5f, Height(At)) * TILE; UStaticMeshComponent* Door = nullptr; float Best = 1.6f * TILE;
	TInlineComponentArray<UStaticMeshComponent*> All(Stage.Get());
	for (UStaticMeshComponent* C : All) if (C->ComponentHasTag(TEXT("door"))) if (const float Far = FVector::Dist2D(C->Bounds.Origin, Near); Far < Best) { Best = Far; Door = C; }
	if (!Door) return;
	const FBox Box = Door->GetStaticMesh()->GetBoundingBox();
	if (FMath::Abs(Box.GetCenter().X) > 20) { Leaves.Add({ Door, Door->GetRelativeLocation(), 0 }); return MoveDoor(); } // it hangs on its own zero point: it swings
	UProceduralMeshComponent *Left = NewObject<UProceduralMeshComponent>(Stage), *Right = nullptr; Left->SetupAttachment(Door); Left->SetCollisionEnabled(ECollisionEnabled::NoCollision); Left->RegisterComponent(); // two wings of glass: cut in the middle, they slide apart
	UKismetProceduralMeshLibrary::CopyProceduralMeshFromStaticMeshComponent(Door, 0, Left, false);
	UKismetProceduralMeshLibrary::SliceProceduralMesh(Left, Door->GetComponentTransform().TransformPosition(FVector(Box.GetCenter().X, 0, 0)), -Door->GetComponentTransform().GetUnitAxis(EAxis::X), true, Right, EProcMeshSliceCapOption::NoCap, nullptr);
	if (!Right || !Left->GetNumSections()) { Left->DestroyComponent(); return; }
	Right->SetCollisionEnabled(ECollisionEnabled::NoCollision); Right->AttachToComponent(Door, FAttachmentTransformRules::KeepWorldTransform); Door->SetVisibility(false);
	Leaves.Add({ Left, Left->GetRelativeLocation(), float(Box.Min.X) }); Leaves.Add({ Right, Right->GetRelativeLocation(), float(Box.Max.X) }); MoveDoor();
}

void ARemasterGame::MoveDoor()
{
	const float Part = FMath::SmoothStep(0.f, 1.f, DoorOpen);
	for (const FLeaf& L : Leaves) if (USceneComponent* C = L.On.Get())
	{
		if (!L.Edge) { C->SetRelativeRotation(FRotator(0, 80 * Part, 0)); continue; }
		const float Wide = 1 - 0.88f * Part; C->SetRelativeScale3D(FVector(Wide, 1, 1)); C->SetRelativeLocation(L.Home + FVector(L.Edge * (1 - Wide), 0, 0)); // gathered at its outer edge, as if behind the wall
	}
}

bool ARemasterGame::DoorOpens(float Seconds) // on the way in: true till the player is through and the picture may go dark
{
	if (!Leaves.Num()) return false;
	if (DoorOpen < 1) { DoorOpen = FMath::Min(1.f, DoorOpen + Seconds / SWING); MoveDoor(); if (DoorOpen < 1) return true; if (const FIntPoint To = Hero.At + WAYS[Hero.Facing]; FMath::Abs(Height(To) - Floor(Hero).Value) < 0.6f) { Hero.From = Hero.At; Hero.At = To; Hero.Speed = 4; Hero.Moving = 1; } }
	Hero.Moving = FMath::Max(0.f, Hero.Moving - Seconds * Hero.Speed); Pose(Hero, false); return Hero.Moving > 0.5f;
}

// ---- the air ----

void ARemasterGame::Tread(const FFigure& F)
{
	StepWeather(F); if (!bOutside || WantedWeather != EWeather::Sand || !Open(Floor(F).Key) || F.Hop > 0 || !F.Quad || !F.Quad->IsVisible() || Sparks.Num() >= 150) return;
	const FIntPoint W = WAYS[F.Facing]; const FVector Onward(W.X, W.Y, 0), At = Base + FVector(Bent(FVector2D(F.At) + 0.5), Floor(F).Value + 0.03f) * TILE;
	for (int i : { -1, 1 }) Sparks.Add({ At + FVector(-W.Y, W.X, 0) * 11 * i + Onward * 22 * i, FVector::ZeroVector, 4, 4, 15, 0, FLinearColor(0.30f, 0.19f, 0.09f, 0.5f), 0 });
}

int ARemasterGame::Hold(FIntPoint At) // the nearest prop
{
	float Near = 4; Gripped = nullptr; Swing = -1;
	for (auto* C : TInlineComponentArray<UStaticMeshComponent*>(Stage)) if (C->GetStaticMesh() && !C->GetStaticMesh()->GetName().StartsWith(TEXT("map")) && !C->GetStaticMesh()->GetName().StartsWith(TEXT("hd_")))
		if (const float Far = FVector2D::Distance(FVector2D(C->GetRelativeLocation()) / TILE, FVector2D(At) + .5f); Far < Near) { Near = Far; Gripped = C; }
	UE_LOG(LogRemasterLiving, Display, TEXT("held at %d,%d: %s"), At.X, At.Y, Gripped.IsValid() ? *Gripped->GetStaticMesh()->GetName() : TEXT("nothing")); if (!Gripped.IsValid()) return 0;
	Gripped->SetMobility(EComponentMobility::Movable); GrippedAt = Gripped->GetRelativeTransform(); return 1;
}

void ARemasterGame::TickLiving(float Seconds)
{
	if (Swing >= 0 && Gripped.IsValid()) // about its top
	{
		Swing += Seconds; const bool bStill = Swing > 6; const FVector Peak(0, 0, Gripped->GetStaticMesh()->GetBoundingBox().Max.Z); const FQuat Lean(FVector::ForwardVector, bStill ? 0 : FMath::DegreesToRadians(38) * FMath::Exp(-.45f * Swing) * FMath::Sin(Swing * 3.4f));
		const FVector Pin = GrippedAt.TransformPosition(Peak); FTransform T = GrippedAt; T.SetRotation(Lean * GrippedAt.GetRotation()); T.SetLocation(Pin - T.TransformVector(Peak)); Gripped->SetRelativeTransform(T); if (bStill) Swing = -1;
	}
	if (LivingIn != Stage) // a new place: does it have trees
	{
		LivingIn = Stage; bTrees = false; TInlineComponentArray<UStaticMeshComponent*> All(Stage.Get());
		for (const UStaticMeshComponent* C : All) if (C->GetStaticMesh()) for (const FStaticMaterial& M : C->GetStaticMesh()->GetStaticMaterials()) bTrees |= M.MaterialSlotName.ToString().Contains(TEXT("_ki0")) || M.MaterialSlotName == TEXT("HD_leaf_ramp");
	}
	if (DoorOpen > 0 && Going < 0) // it shuts behind who has come out
	{
		DoorOpen = FMath::Max(0.f, DoorOpen - (Fade < 0.4f ? Seconds / SWING : 0)); MoveDoor();
		if (DoorOpen <= 0) { for (const FLeaf& L : Leaves) if (USceneComponent* C = L.On.Get(); C && L.Edge) { C->GetAttachParent()->SetVisibility(true); C->DestroyComponent(); } Leaves.Reset(); }
	}
	TickFlock(Seconds);
	if (!bOutside || bTitle || Staging || WeatherMix[(int)EWeather::Rain] + WeatherMix[(int)EWeather::Snow] + WeatherMix[(int)EWeather::Sand] > 0.2f) return;
	const FVector Mid = Feet(); const float Now = WeatherTime; const int Season = SeasonNow(); const bool bDark = Night();
	// Each is worked out anew from the time and lasts one picture, so that none has to be kept
	const auto Show = [&](FVector At, float Size, FLinearColor Ink) { Sparks.Add({ At, FVector::ZeroVector, 1e-4f, 1e-4f, Size, 0, Ink, 0 }); };
	if (bDark && Season != 3)
	{
		int Lit = 0;
		for (const UPointLightComponent* L : Lamps)
		{
			if (!IsValid(L) || !L->IsVisible() || Lit >= 8) continue; const FVector At = L->GetComponentLocation(); if (FMath::Abs(At.X - Mid.X) > 14 * TILE || FMath::Abs(At.Y - Mid.Y) > 9 * TILE) continue;
			Lit++; for (int i = 0; i < 2; i++) { const float T = Now * (2.3f + 0.7f * i) + At.X + i * 2; Show(At + FVector(FMath::Sin(T) * 34 + FMath::Sin(T * 2.7f) * 12, 20, FMath::Cos(T * 1.3f) * 20 + FMath::Sin(T * 5) * 6 - 20), 9, FLinearColor(0.80f, 0.74f, 0.58f, 0.8f)); }
		}
	}
	if (GlowFrom != Hero.At || GlowZone != Zone) // where some may be: looked for once a step, only around the player
	{
		GlowFrom = Hero.At; GlowZone = Zone; Fireflies.Reset();
		if (bDark && Season == 1) for (int Y = -8; Y <= 6; Y++) for (int X = -13; X <= 13; X++) { const FIntPoint T = Hero.At + FIntPoint(X, Y); const TCHAR On = Ground(T); if ((On == '"' || On == ':' || On == '~') && GetTypeHash(T + Origin) % 11 == 0 && Fireflies.Num() < 24) Fireflies.Add(T); }
	}
	for (const FIntPoint T : Fireflies)
	{
		const float Own = (T.X * 37 + T.Y * 91) % 63, On = FMath::Sin(Now * 1.1f + Own); if (On < 0) continue;
		Show(Base + FVector(Bent(FVector2D(T) + 0.5), Height(T) + 0.7f) * TILE + FVector(FMath::Sin(Now * 0.6f + Own) * 70, FMath::Cos(Now * 0.4f + Own) * 40, FMath::Sin(Now * 0.9f + Own) * 25), 11, FLinearColor(0.72f, 0.86f, 0.25f, On));
	}
	if (bTrees && (Season == 0 || Season == 2) && (LeafWait -= Seconds) <= 0 && Sparks.Num() < 120)
	{
		auto& L = WeatherLuck; LeafWait = L.FRandRange(0.25f, 0.6f); const float Life = L.FRandRange(3.f, 4.5f), Shade = L.FRandRange(0.8f, 1.1f);
		Sparks.Add({ Mid + FVector(L.FRandRange(-1500, 1100), L.FRandRange(-800, 500), L.FRandRange(230, 420)), FVector(L.FRandRange(120, 210), 15, -95), Life, Life, 13, 28, (Season ? FLinearColor(0.68f, 0.28f, 0.06f, 0.9f) : FLinearColor(0.90f, 0.52f, 0.66f, 0.9f)) * Shade, LEAF });
	}
}
