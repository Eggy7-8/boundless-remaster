// Driftveil City: Clay's mine with its belts, lamps and lifts (convert/driftveil.py).
#include "RemasterGame.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterDriftveil, Log, All);

using FModels = TArray<UStaticMeshComponent*>; FModels Models(AActor* Stage, const TArray<TSharedPtr<FJsonValue>>& Names, FVector At, USceneComponent* To = nullptr); // Nimbasa.cpp
constexpr float TILE = 100, HIGH = 5; // HIGH: how far a lift goes, in tiles

struct FMine
{
	struct FPad { FIntPoint At, To; int Way, Lamp; bool bUnder; }; TArray<FPad> Pads;     // bUnder: through a tunnel
	TArray<UPointLightComponent*> Lamps;
	struct FLift { FModels Looks; FVector Home; float Now = 0, From = 0, To = 0, Part = 1, For = 1; bool bPlayer = false, bShakes = false; }; TArray<FLift> Lifts; // the visitors', Clay's, then the lookouts'
	const FPad* On = nullptr; int Clay = 7;
};

void ARemasterGame::ReadMine(const FObj& S)
{
	Pit.Reset(); Hero.Raise = 0; Hero.bStill = false; const FObj* All; if (!S->TryGetObjectField(TEXT("mine"), All)) return;
	Pit = MakeShared<FMine>(); const TArray<TSharedPtr<FJsonValue>>* List;
	const auto Put = [&](const TSharedPtr<FJsonValue>& V, FVector& At) { const FObj O = V->AsObject(); const auto& P = O->GetArrayField(TEXT("at")); At = FVector(P[0]->AsNumber(), P[1]->AsNumber(), 0) * TILE; return Models(Stage, O->GetArrayField(TEXT("mesh")), At); };
	FVector At; if ((*All)->TryGetArrayField(TEXT("belts"), List)) for (const auto& V : *List) Put(V, At);
	if ((*All)->TryGetArrayField(TEXT("pads"), List)) for (const auto& V : *List) { const auto& P = V->AsArray(); const auto N = [&](int i) { return int(P[i]->AsNumber()); }; Pit->Pads.Add({ { N(0), N(1) }, { N(3), N(4) }, N(2), N(5), P[6]->AsBool() }); }
	if ((*All)->TryGetArrayField(TEXT("lamps"), List)) for (const auto& V : *List)
	{
		auto*& L = Pit->Lamps.AddDefaulted_GetRef(); const auto& P = V->AsArray(); At = FVector(P[0]->AsNumber(), P[1]->AsNumber(), 0) * TILE;
		L = NewObject<UPointLightComponent>(Stage); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(Stage->GetRootComponent()); L->SetRelativeLocation(At + FVector(0, 0, 3.5f * TILE)); L->SetIntensityUnits(ELightUnits::Unitless);
		L->SetIntensity(16000); L->SetAttenuationRadius(9 * TILE); L->SetLightColor(FLinearColor(1, 0.8f, 0.5f)); L->SetCastShadows(false); L->SetVisibility(false); L->RegisterComponent();
	}
	for (const auto& V : (*All)->GetArrayField(TEXT("lifts"))) { FMine::FLift& L = Pit->Lifts.AddDefaulted_GetRef(); L.Looks = Put(V, L.Home); }
	if (!Pit->Pads.Num()) { Pit->Clay = 251; RunLift(0x187, Story.Vars.FindRef(0x40C3) == 3 && Story.Badges.Contains(4), 0); } // the room above: one of the two is there
}

bool ARemasterGame::RideBelt() // walking on from a belt's end, the way it runs
{
	if (!Pit || Story.Vars.FindRef(0x40B7) == 1) return false;
	const auto* P = Pit->Pads.FindByPredicate([&](const auto& Q) { return Q.At == Hero.At && Q.Way == Hero.Facing; }); if (!P) return false;
	Pit->On = P; const float Far = FVector2D(P->To - P->At).Size(); Hero.From = Hero.At; Hero.At = P->To; Hero.Moving = 1; Hero.Speed = 7.5f / Far; Hero.bStill = true; Held = 0; Speaker->Play(0x876);
	if (Pit->Lamps.IsValidIndex(P->Lamp)) Pit->Lamps[P->Lamp]->SetVisibility(true);
	UE_LOG(LogRemasterDriftveil, Display, TEXT("belt to %d,%d, lamp %d"), P->To.X, P->To.Y, P->Lamp); return true;
}

float ARemasterGame::RunLift(int What, int Which, int Up) // the Gym's own commands; how long the script waits
{
	if (!Pit) return 0; auto& M = *Pit;
	const auto Go = [&](int i, float From, float To, float For, bool bPlayer) { if (!M.Lifts.IsValidIndex(i)) return 0.f; auto& L = M.Lifts[i]; L.From = L.Now = From; L.To = To; L.For = For; L.Part = For > 0 ? 0 : 1; L.bPlayer = bPlayer; L.bShakes = i < 2; return For; };
	const auto Sound = [&](int Se) { if (Speaker) Speaker->Play(Se); };
	UE_LOG(LogRemasterDriftveil, Display, TEXT("lift %x: %d %d"), What, Which, Up);
	switch (What)
	{
	case 0x186: return Go(0, HIGH, HIGH, 0, true);                                         // the visitors' lift waits above
	case 0x18C: Sound(0x6CA); return Go(2 + Which, Up ? HIGH : 0, Up ? 0 : HIGH, 0.9f, true); // a lookout's; its second number is 0 for up
	case 0x18D: Sound(Which ? 0x6CB : 0x6DA); return Go(Which == 2, Which ? 0 : HIGH, Which ? HIGH : 0, 1.35f, true);
	case 0x187: for (int i = 0; i < 2; i++) for (auto* C : M.Lifts[i].Looks) C->SetVisibility(i == Which); return Go(Which, Up ? -HIGH : 0, Up ? -HIGH : 0, 0, Up != 0);
	case 0x18E: Sound(0x6CB); return Go(Which == 2, Which == 1 ? 0 : -HIGH, Which == 1 ? -HIGH : 0, 1.35f, true);
	default: return 0;
	}
}

void ARemasterGame::PlayMine(float Seconds)
{
	if (!Pit) return; auto& M = *Pit;
	if (M.On) { const float Far = FVector2D(M.On->To - M.On->At).Size(), Gone = Far * (1 - Hero.Moving); Hero.Quad->SetVisibility(!M.On->bUnder || Hero.Moving <= 0 || Gone < 3 || Gone > Far - 3); if (Hero.Moving <= 0) { M.On = nullptr; Hero.bStill = false; } }
	for (auto& L : M.Lifts)
	{
		if (L.Part < 1) { L.Part = FMath::Min(1.f, L.Part + Seconds / L.For); L.Now = FMath::Lerp(L.From, L.To, L.Part); }
		const float Shake = L.Part < 1 && L.bShakes ? 0.03f * FMath::Sin(L.Part * 60) : 0; for (auto* C : L.Looks) C->SetRelativeLocation(L.Home + FVector(0, 0, L.Now + Shake) * TILE);
		if (!L.bPlayer) continue;
		Hero.Raise = L.Now + Shake; if (&L == &M.Lifts[1]) if (FFigure* F = Who(M.Clay)) F->Raise = Hero.Raise;
		if (L.Part >= 1 && L.Now == 0) L.bPlayer = false;
	}
}
