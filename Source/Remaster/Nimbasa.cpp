// Nimbasa City: the roller coaster before the Gym, its rails, carts and switches, and the show on the Gym's runway (convert/nimbasa.py).
#include "RemasterGame.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterNimbasa, Log, All);

struct FCoaster
{
	struct FPose { FVector At, Back, Up; };
	struct FStop { FIntPoint Tile; int Frame; };                 // Tile: the last one of the platform, the cart is two before it
	struct FWay { TArray<FPose> Path; TArray<FStop> Stops; };
	struct FRail { FVector2D At; int Switch; FWay Ways[2]; TArray<UStaticMeshComponent*> Looks[2]; USceneComponent* Cart; double Now = 0; int Goal = 0; };
	TArray<FRail> Rails; TArray<UStaticMeshComponent*> Switches[4][2];
	enum class EStep { No, Trainer, StepsOut, Fight, In, Ride } Step = EStep::No; int On = -1; FIntPoint To; bool bSet = false, bPlaced = false;
	static int State(const FStory& S, int Switch) { return S.Vars.FindRef(0x400B + Switch) != 0; } // the variables the ROM's scripts ask before they call a switch
	const FWay& Way(const FRail& R, const FStory& S) const { return R.Ways[State(S, R.Switch)]; }
};
constexpr float TILE = 100, RATE = 30;

TArray<UStaticMeshComponent*> Models(AActor* Stage, const TArray<TSharedPtr<FJsonValue>>& Names, FVector At, USceneComponent* To) // Driftveil.cpp too
{
	TArray<UStaticMeshComponent*> R;
	for (const auto& V : Names) if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Boundless/meshes/%s.%s"), *V->AsString(), *V->AsString())))
	{
		auto* C = NewObject<UStaticMeshComponent>(Stage); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(To ? To : Stage->GetRootComponent()); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bCastShadowAsTwoSided = true; C->SetRelativeLocation(At); C->RegisterComponent(); R.Add(C);
	}
	return R;
}

void ARemasterGame::ReadCoaster(const FObj& S)
{
	Coaster.Reset(); Seat.Reset(); const FObj* All; if (!S->TryGetObjectField(TEXT("coaster"), All)) return;
	Coaster = MakeShared<FCoaster>(); const auto Num = [](const TSharedPtr<FJsonValue>& V, int i) { return V->AsArray()[i]->AsNumber(); };
	const auto Put = [&](const TArray<TSharedPtr<FJsonValue>>& Names, FVector At, USceneComponent* To) { return Models(Stage, Names, At, To); };
	for (const auto& V : (*All)->GetArrayField(TEXT("rails")))
	{
		const FObj O = V->AsObject(); FCoaster::FRail& R = Coaster->Rails.AddDefaulted_GetRef(); const auto& At = O->GetArrayField(TEXT("at")); R.At = { At[0]->AsNumber(), At[1]->AsNumber() }; R.Switch = O->GetIntegerField(TEXT("switch"));
		const FVector Zero(R.At * TILE, S->GetArrayField(TEXT("height"))[0]->AsArray()[0]->AsNumber() * TILE); // every platform is as high as the ground under the rails
		for (int i = 0; i < 2; i++)
		{
			const FObj W = O->GetArrayField(TEXT("ways"))[i]->AsObject();
			for (const auto& P : W->GetArrayField(TEXT("path"))) R.Ways[i].Path.Add({ Zero + FVector(Num(P, 0), Num(P, 1), Num(P, 2)) * TILE, FVector(Num(P, 3), Num(P, 4), Num(P, 5)), FVector(Num(P, 6), Num(P, 7), Num(P, 8)) });
			for (const auto& P : W->GetArrayField(TEXT("stops"))) R.Ways[i].Stops.Add({ FIntPoint(Num(P, 0), Num(P, 1)), int(Num(P, 2)) });
			R.Looks[i] = Put(O->GetArrayField(TEXT("mesh"))[i]->AsArray(), Zero, nullptr);
		}
		R.Cart = NewObject<USceneComponent>(Stage); R.Cart->SetMobility(EComponentMobility::Movable); R.Cart->SetupAttachment(Stage->GetRootComponent()); R.Cart->RegisterComponent(); Put((*All)->GetArrayField(TEXT("cart")), FVector::ZeroVector, R.Cart);
	}
	const auto& Where = (*All)->GetArrayField(TEXT("switches"));
	for (int i = 0; i < 4; i++) for (int Is = 0; Is < 2; Is++) { const FObj O = Where[i]->AsObject(); const auto& At = O->GetArrayField(TEXT("at")); Coaster->Switches[i][Is] = Put(O->GetArrayField(TEXT("mesh"))[Is]->AsArray(), FVector(At[0]->AsNumber(), At[1]->AsNumber(), S->GetArrayField(TEXT("height"))[0]->AsArray()[0]->AsNumber()) * TILE, nullptr); }
}

void ARemasterGame::PressSwitch(int Which) // its rail joins the next platform from now on, and the cart comes round to where the player is
{
	if (!Coaster || Which < 0 || Which > 3) return;
	Story.Vars.Add(0x400B + Which, 1); Coaster->bSet = false; UE_LOG(LogRemasterNimbasa, Display, TEXT("switch %d"), Which);
}

bool ARemasterGame::BoardCart(FIntPoint T)
{
	if (!Coaster || Hero.Facing != NORTH || T == Hero.At) return false;
	for (int i = 0; i < Coaster->Rails.Num(); i++)
	{
		const auto& R = Coaster->Rails[i]; const auto& Stops = Coaster->Way(R, Story).Stops; const auto* From = Stops.FindByPredicate([&](const auto& Q) { return Q.Tile == Hero.At; });
		if (!From || int(R.Now) != From->Frame) continue; // the cart is not there yet
		const auto* Other = Stops.FindByPredicate([&](const auto& Q) { return Q.Tile != Hero.At; });
		Coaster->On = i; Coaster->To = Other ? Other->Tile : Hero.At; Hero.Moving = Held = 0;
		// two Trainers come along in the cart the first time, at the ROM's own places for them
		const int Beaten = Hero.At == FIntPoint(16, 15) ? 377 : Hero.At == FIntPoint(49, 40) ? 378 : 0; const bool bTrainer = Beaten && !Story.Flags.Contains(Beaten);
		Coaster->Step = bTrainer ? FCoaster::EStep::Trainer : FCoaster::EStep::In; return Begin(bTrainer ? 12 : 10);
	}
	return false;
}

bool ARemasterGame::Rides() // what follows when a script of the ride has ended
{
	if (!Coaster) return false;
	using EStep = FCoaster::EStep; auto& C = *Coaster;
	switch (C.Step)
	{
	case EStep::Trainer: C.Step = EStep::StepsOut; return Begin(6);
	case EStep::StepsOut: C.Step = EStep::Fight; return Begin(7);
	case EStep::Fight: C.Step = EStep::No; return false;
	case EStep::In:
	{
		auto& R = C.Rails[C.On]; const auto& W = C.Way(R, Story); const auto* Stop = W.Stops.FindByPredicate([&](const auto& Q) { return Q.Tile == C.To; });
		R.Goal = Stop->Frame; if (R.Goal == int(R.Now)) R.Now += 1; C.Step = EStep::Ride; UE_LOG(LogRemasterNimbasa, Display, TEXT("rail %d to %d,%d"), C.On + 1, C.To.X, C.To.Y); return true;
	}
	case EStep::Ride:
		if (int(C.Rails[C.On].Now) != C.Rails[C.On].Goal) return true;
		C.Step = EStep::No; Seat.Reset(); Hero.At = Hero.From = C.To - FIntPoint(0, 2); return Begin(11);
	default: return false;
	}
}

void ARemasterGame::PlayCoaster(float Seconds)
{
	if (!Coaster) return;
	for (int i = 0; i < Coaster->Rails.Num(); i++)
	{
		auto& R = Coaster->Rails[i]; const int Is = FCoaster::State(Story, R.Switch); const auto& W = R.Ways[Is]; const int Long = W.Path.Num();
		if (!Coaster->bSet)
		{
			for (int k = 0; k < 2; k++) { for (auto* C : R.Looks[k]) C->SetVisibility(k == Is); for (auto* C : Coaster->Switches[R.Switch][k]) C->SetVisibility(k == Is); }
			const FCoaster::FStop* Best = nullptr; for (const auto& Q : W.Stops) if (!Best || (Q.Tile - Hero.At).SizeSquared() < (Best->Tile - Hero.At).SizeSquared()) Best = &Q;
			if (R.Now >= Long || !Coaster->bPlaced) R.Now = Best->Frame; R.Goal = Best->Frame;
		}
		if (int(R.Now) != R.Goal) // slower towards the platform
		{
			const double Left = FMath::Fmod(R.Goal - R.Now + Long, double(Long)), Go = Seconds * RATE * FMath::Clamp(Left / 14, 0.12, 1.);
			R.Now = Go >= Left ? R.Goal : FMath::Fmod(R.Now + Go, double(Long)); if (int(R.Now) == R.Goal) R.Now = R.Goal;
		}
		const auto &A = W.Path[int(R.Now) % Long], &B = W.Path[(int(R.Now) + 1) % Long]; const float Part = FMath::Frac(R.Now);
		const FVector At = FMath::Lerp(A.At, B.At, Part); R.Cart->SetRelativeLocationAndRotation(At, FQuat::Slerp(FRotationMatrix::MakeFromXZ(A.Back, A.Up).ToQuat(), FRotationMatrix::MakeFromXZ(B.Back, B.Up).ToQuat(), Part));
		if (i != Coaster->On || Coaster->Step != FCoaster::EStep::Ride) continue;
		Seat = At + A.Up * 0.35f * TILE; Hero.Quad->SetVisibility(A.Up.Z > 0.3); const FVector Bow = -A.Back; Hero.Facing = FMath::Abs(Bow.X) > FMath::Abs(Bow.Y) ? (Bow.X < 0 ? WEST : EAST) : Bow.Y < 0 ? NORTH : SOUTH; Pose(Hero, false);
	}
	Coaster->bSet = Coaster->bPlaced = true;
}

// ---- Elesa's runway: it lights up stretch by stretch, a spot follows whoever comes on ----

struct FRunway
{
	using FModels = TArray<UStaticMeshComponent*>; TMap<FString, TArray<FModels>> Parts;
	int Lit = 0, Screen = 0, On[4] = { -1, -1, -1, -1 }; float Burst = 0; bool bWon = false; // Lit: stretches of the floor; On: whom each spot follows; Burst: seconds of the lights for a win
	void Show(const TCHAR* Name, int Which, bool bShow) { if (auto* All = Parts.Find(Name)) for (int i = 0; i < All->Num(); i++) if (Which < 0 || Which == i) for (auto* C : (*All)[i]) C->SetVisibility(bShow); }
};

void ARemasterGame::ReadRunway(const FObj& S)
{
	Runway.Reset(); const FObj* All; if (!S->TryGetObjectField(TEXT("runway"), All)) return;
	Runway = MakeShared<FRunway>();
	for (const auto& Pair : (*All)->Values) for (const auto& V : Pair.Value->AsArray())
	{
		const FObj O = V->AsObject(); const auto& At = O->GetArrayField(TEXT("at")); auto& Made = Runway->Parts.FindOrAdd(FString(Pair.Key)).Add_GetRef(Models(Stage, O->GetArrayField(TEXT("mesh")), FVector(At[0]->AsNumber(), At[2]->AsNumber(), At[1]->AsNumber()) * TILE, nullptr));
		for (auto* C : Made) C->SetCastShadow(false);
	}
}

void ARemasterGame::Perform(int What, int A, int B, int C) // the Gym's own commands. 602, 605: stretches won; 604: a spot on or off, on whom, which; 607: a moment of the show
{
	if (!Runway) return; auto& R = *Runway; UE_LOG(LogRemasterNimbasa, Display, TEXT("show %d: %d %d %d"), What, A, B, C);
	if (What == 602 || What == 605) R.Lit = FMath::Min(A, 3);
	else if (What == 604) R.On[C & 3] = A ? B : -1;
	else if (A == 1) R.Burst = 2.5f;
	else if (A == 4) R.Screen = 1;
	else if (A == 0 || A == 2) R.bWon = A == 2;
}

void ARemasterGame::PlayRunway(float Seconds)
{
	if (!Runway) return; auto& R = *Runway; R.Burst -= Seconds;
	for (int i = 0; i < 3; i++) R.Show(TEXT("floor"), i, R.Lit > i);
	R.Show(TEXT("rhythm"), -1, R.Lit > 2); R.Show(TEXT("win"), -1, R.bWon || R.Burst > 0); for (int i = 0; i < 2; i++) R.Show(TEXT("screen"), i, R.Screen == i);
	for (int i = 0; i < 4; i++) { const FFigure* F = R.On[i] < 0 ? nullptr : Who(R.On[i]); R.Show(TEXT("spots"), i, F != nullptr); if (F) if (auto* All = R.Parts.Find(TEXT("spots"))) for (auto* M : (*All)[i]) M->SetRelativeLocation(Place(*F)); }
}
