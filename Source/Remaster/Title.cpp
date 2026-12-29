// The title screen, after the user's picture: the player and a team from behind, in the rain, before Black Kyurem among ruins. Its art: convert/title.py.
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"

void ARemasterGame::Title()
{
	if (Stage) Stage->Destroy();
	if (Day) { Day->Destroy(); Day = nullptr; }
	Beyond.Reset(); Base = FVector::ZeroVector; Known.Reset(); Banner = -1;
	Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->RegisterComponent();
	Speaker->Music(TUNE_TITLE); if (ReadSave()) WarmTravel(Saved.Zone); bTitle = true; bAsked = false; TitleTime = 0; Row = 0; Fade = 1; Guests.Reset();
	const auto Put = [&](const TCHAR* Name, FVector2D Pixels, float Size, FVector Feet, bool bFlip = false) // Size: cm to a pixel; Feet: the middle of its lower edge
	{
		UStaticMeshComponent* C = Figure(Name); C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), Feet + FVector(0, 0, Pixels.Y * Size / 2), FVector(Pixels.X * Size, Pixels.Y * Size, 100) / 100));
		C->SetVisibility(true); UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(0); M->SetScalarParameterValue(TEXT("Flip"), bFlip); return TPair<UStaticMeshComponent*, UMaterialInstanceDynamic*>(C, M);
	};
	{ const auto D = Put(TEXT("dusk"), { 64, 96 }, 50, FVector(0, -6000, -700)); D.Value->SetScalarParameterValue(TEXT("Glow"), 1); D.Key->SetCastShadow(false); D.Key->SetRelativeScale3D(FVector(200, 48, 1)); }
	{ UStaticMeshComponent* F = Figure(TEXT("floor")); F->SetRelativeLocation(FVector(0, -900, 0)); F->SetRelativeScale3D(FVector(33, 33, 1)); F->SetVisibility(true); }
	struct FRuin { const TCHAR* Name; FVector2D Pixels; float Size, X, Y; bool bFlip; };
	for (const FRuin& R : { FRuin{ TEXT("ruin2"), { 120, 260 }, 4, -760, -350, false }, FRuin{ TEXT("ruin2"), { 120, 260 }, 4, 800, -420, true }, FRuin{ TEXT("ruin1"), { 70, 150 }, 4.5f, -560, -1150, false }, FRuin{ TEXT("ruin0"), { 90, 230 }, 4, 640, -1000, true },
		FRuin{ TEXT("ruin0"), { 90, 230 }, 4.5f, -1180, -900, true }, FRuin{ TEXT("ruin1"), { 70, 150 }, 6, 1220, -1200, true }, FRuin{ TEXT("ruin1"), { 70, 150 }, 4, 1040, -2100, false }, FRuin{ TEXT("ruin1"), { 70, 150 }, 4, -1250, -2200, true } }) Put(R.Name, R.Pixels, R.Size, FVector(R.X, R.Y, -20), R.bFlip);

	const auto Size = [](const TCHAR* Name) { const UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Boundless/mons/T_%s.T_%s"), Name, Name)); return T ? FVector2D(T->GetImportedSize()) : FVector2D(96, 96); }; // not GetSizeX: that is a stand-in's until the picture is ready
	const FVector Far(0, -1700, 0); Put(TEXT("kyurem"), Size(TEXT("kyurem")), 5.2f, Far); { const auto L = Put(TEXT("kyuremlit"), Size(TEXT("kyuremlit")), 5.2f, Far + FVector(0, 3, 0)); Lit = L.Value; L.Key->SetCastShadow(false); }
	Put(TEXT("nate"), Size(TEXT("nate")), 1.6f, FVector(0, 205, -34));
	const struct { const TCHAR* Name; float X, Y; } Team[] = { { TEXT("Tepig"), -140, -50 }, { TEXT("Rockruff"), -245, 40 }, { TEXT("Oshawott"), 130, -60 }, { TEXT("Snivy"), 215, 60 }, { TEXT("Pawmi"), 300, -90 } };
	for (const auto& T : Team) for (const auto& P : Dex.Pictures) if (P.Value.IsValidIndex(1) && Dex.Kinds[P.Key].Name == T.Name)
	{
		const FDex::FPicture& Q = P.Value[1]; constexpr float Cm = 2.2f; const auto G = Put(*FString::Printf(TEXT("%db"), P.Key), FVector2D(Q.Size), Cm, FVector(T.X - ((Q.Box.Min.X + Q.Box.Max.X) / 2.f - Q.Size.X / 2.f) * Cm, T.Y, (Q.Box.Max.Y - Q.Size.Y) * Cm));
		G.Value->SetScalarParameterValue(TEXT("Frames"), Q.Frames); Guests.Add({ P.Key, G.Value }); break;
	}

	const auto Part = [&](USceneComponent* C) { C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Stage->GetRootComponent()); };
	auto* Moon = NewObject<UDirectionalLightComponent>(Stage); Part(Moon); Moon->SetRelativeRotation(FRotator(-52, -65, 0)); Moon->SetIntensity(3.4f); Moon->SetLightColor(FLinearColor(0.72f, 0.82f, 1)); Moon->LightSourceAngle = 2; Moon->DynamicShadowDistanceMovableLight = 5000; Moon->RegisterComponent();
	const struct { FVector At; float Power, Reach; FLinearColor Ink; } Glows[] = { { Far + FVector(0, 260, 330), 9000, 1900, FLinearColor(0.25f, 0.75f, 1) }, { FVector(0, 420, 330), 900, 1000, FLinearColor(1, 0.9f, 0.78f) } };
	for (const auto& L : Glows) { auto* P = NewObject<UPointLightComponent>(Stage); Part(P); P->SetRelativeLocation(L.At); P->SetIntensityUnits(ELightUnits::Unitless); P->SetIntensity(L.Power); P->SetAttenuationRadius(L.Reach); P->SetLightColor(L.Ink); P->SetCastShadows(false); P->RegisterComponent(); }
	auto* Fog = NewObject<UExponentialHeightFogComponent>(Stage); Part(Fog); Fog->SetFogDensity(0.05f); Fog->SetFogHeightFalloff(0.12f); Fog->SetStartDistance(900); Fog->SetFogMaxOpacity(0.6f); Fog->SetFogInscatteringColor(FLinearColor(0.10f, 0.13f, 0.20f)); Fog->RegisterComponent();
	FPostProcessSettings& P = Camera->PostProcessSettings; P = FPostProcessSettings(); P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 2.2f;
	P.bOverride_BloomIntensity = true; P.BloomIntensity = 1.1f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.55f; P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f;
}

void ARemasterGame::PlayTitle(float Seconds)
{
	TitleTime += Seconds; Lit->SetScalarParameterValue(TEXT("Glow"), 5 + 2.5f * FMath::Sin(TitleTime * 1.7f));
	for (int i = 0; i < Guests.Num(); i++) if (const auto* Pair = Dex.Pictures.Find(Guests[i].Kind); Pair && Pair->IsValidIndex(1)) Guests[i].Look->SetScalarParameterValue(TEXT("Frame"), (*Pair)[1].At(TitleTime * 60 + i * 37));
	if (!bAsked) { if (Confirm() || Pressed(TEXT("Gamepad_Special_Right"), TEXT("SpaceBar"))) { bAsked = true; Row = 0; } return; }
	const int Last = MenuRows().Num();
	if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) Row = (Row + Last - 1) % Last;
	if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) Row = (Row + 1) % Last;
	if (Cancel()) bAsked = false;
	else if (Confirm()) Pick(MenuRows()[Row].Type);
}

void ARemasterHUD::DrawTitle(const ARemasterGame& G, int S)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.TitleTime; const auto Luck = [](int I, float K) { return FMath::Frac(FMath::Sin(I * K) * 43758.5453f); };
	for (int i = 0, N = FMath::RoundToInt(70 * W / H); i < N; i++) // rain, in the letters' pixels
	{
		const float Pace = 1.1f + Luck(i, 12.9f) * 0.9f, Fall = FMath::Frac(Luck(i, 78.2f) + T * Pace), X = FMath::Frac(Luck(i, 37.7f + FMath::FloorToFloat(Luck(i, 78.2f) + T * Pace) * 0.13f)) * W; const int Long = 3 + int(Luck(i, 5.3f) * 4);
		for (int k = 0; k < 3; k++) DrawRect(FLinearColor(0.55f, 0.7f, 0.85f, 0.10f + 0.16f * Luck(i, 5.3f)), FMath::GridSnap<float>(X - Fall * H * 0.12f - k * S, S), FMath::GridSnap<float>(Fall * (H + 40 * S) - 20 * S + k * Long * S, S), S, Long * S);
	}
	for (int i = 0; i < 26; i++) // where it hits the floor
	{
		const float Turn = T * 3 + Luck(i, 3.1f), At = FMath::Frac(Turn); const int Seed = i * 131 + int(Turn) % 97; if (At > 0.5f) continue;
		const float X = FMath::GridSnap<float>(Luck(Seed, 9.7f) * W, S), Y = FMath::GridSnap<float>(H * (0.62f + 0.37f * Luck(Seed, 4.9f)), S); const int Out = 1 + int(At * 6); const FLinearColor Ink(0.6f, 0.75f, 0.9f, 0.45f - At * 0.8f); DrawRect(Ink, X - Out * S, Y - Out * S / 2, S, S); DrawRect(Ink, X + Out * S, Y - Out * S / 2, S, S);
	}
	if (UTexture2D* Name = Art(TEXT("logo")))
	{
		const float In = 1 - FMath::Square(1 - FMath::Clamp((T - 0.3f) / 0.7f, 0.f, 1.f)), Lw = Name->GetSizeX() * S, X = FMath::RoundToFloat((W - Lw) / 2), Y = FMath::RoundToFloat((12 - (1 - In) * 16) * S);
		DrawTexture(Name, X, Y, Lw, Name->GetSizeY() * S, 0, 0, 1, 1, FLinearColor(1, 1, 1, In)); const FString Under = TEXT("BLACK 2 DELUXE"); const float Uw = Wide(Under) * S, Ux = FMath::RoundToFloat((W - Uw) / 2), Uy = Y + (Name->GetSizeY() + 1) * S;
		Write(Under, Ux, Uy, S, 99, In, true); for (const float Side : { Ux - 62 * S, Ux + Uw + 10 * S }) DrawRect(FLinearColor(0.35f, 0.7f, 1, 0.8f * In), Side, Uy + 7 * S, 52 * S, S);
	}
	if (G.MenuOpen > 0)
	{
		const TArray<FCell> Cells = G.MenuRows(); const float A = 1 - FMath::Square(1 - G.MenuOpen);
		List(FMath::RoundToFloat(W - 220 * S + (1 - A) * 20 * S), FMath::RoundToFloat(H - (28 + Cells.Num() * 21 + 10) * S), 210, S, G.SaveNotice.IsEmpty() ? FString(TEXT("Boundless")) : G.SaveNotice, Cells, G.Row, A, true);
	}
	else if (T > 1 && FMath::Frac(T * 0.8f) < 0.7f) { const FString Ask = G.Named(TEXT("Press {btn:A}")); const float X = FMath::RoundToFloat((W - Wide(Ask) * S) / 2), Y = H - 30 * S; Shape(X - 14 * S, Y - 3 * S, Wide(Ask) + 28, 21, S, FIntVector4(4, 4, 4, 4), FLinearColor(0.006f, 0.008f, 0.016f, 0.75f)); Write(Ask, X, Y, S, 99, 1, true); }
}
