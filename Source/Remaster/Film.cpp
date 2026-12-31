// A free camera for trailers and pictures: only the test player's words (-Play) reach it. See convert/trailer.py.
//   Film:4;30,13,2,0,20,14,30,40;34,13,2,10,12,9,30,40   in 4 seconds from one view to the next; "4e" starts and stops softly; more than two make a curve
//     each view: what it looks at (tile x, tile z, height), yaw, down, how many tiles away, angle of view from top to bottom, blur
//   Film:sky,20   the painted sky behind it all, for places that have none; 20 tiles lower than usual, to cover the world's end
//   Film:with   the views' places are measured from the player from now on
//   Film:off   Film:bare (nothing written on the picture)   Film:full   Film:hour,5,21,6 (the light goes from 5 to 21 o'clock in 6 seconds)
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"

float FilmHour = -1; // as HourNow gives it; below 0: the real one
namespace { float HourTo = -1, HourRate = 0, SkyDrop = 0; bool bSky = false, bWith = false; constexpr float SKY = 150; TArray<TWeakObjectPtr<UStaticMeshComponent>> Panes; }

bool ARemasterGame::FilmWord(const FString& Word)
{
	if (!Word.StartsWith(TEXT("Film:"))) return false;
	const FString What = Word.Mid(5); TArray<FString> P; What.ParseIntoArray(P, TEXT(";"));
	if (What == TEXT("off")) { Views.Reset(); Turned = 0; }
	else if (What == TEXT("bare") || What == TEXT("full")) bBare = What == TEXT("bare");
	else if (What == TEXT("with")) bWith = true;
	else if (What.StartsWith(TEXT("sky,"))) { bSky = true; SkyDrop = FCString::Atof(*What.Mid(4)); }
	else if (What.StartsWith(TEXT("hour,"))) { TArray<FString> H; What.Mid(5).ParseIntoArray(H, TEXT(",")); if (H.Num() == 3) { FilmHour = FCString::Atof(*H[0]); HourTo = FCString::Atof(*H[1]); HourRate = (HourTo - FilmHour) / FMath::Max(0.01f, FCString::Atof(*H[2])); } }
	else if (P.Num() > 1)
	{
		Views.Reset(); ViewTime = 0; ViewLong = FMath::Max(0.01f, FCString::Atof(*P[0])); bViewSoft = P[0].EndsWith(TEXT("e"));
		for (int i = 1; i < P.Num(); i++) { TArray<FString> N; P[i].ParseIntoArray(N, TEXT(",")); if (N.Num() != 8) { UE_LOG(LogTemp, Error, TEXT("Film: 8 numbers a view: %s"), *P[i]); Views.Reset(); return true; } TArray<float> V; for (const FString& O : N) V.Add(FCString::Atof(*O)); Views.Add(V); }
	}
	return true;
}

void ARemasterGame::FilmLook(float Seconds)
{
	if (HourRate) { FilmHour += HourRate * Seconds; if ((HourTo - FilmHour) * HourRate <= 0) { FilmHour = HourTo; HourRate = 0; } }
	if (!Views.Num()) return;
	ViewTime += Seconds; float Part = FMath::Clamp(ViewTime / ViewLong, 0.f, 1.f); if (bViewSoft) Part = FMath::SmoothStep(0.f, 1.f, Part);
	const float Along = Part * (Views.Num() - 1); const int i = FMath::Min(int(Along), FMath::Max(0, Views.Num() - 2)); const auto K = [&](int n) -> const TArray<float>& { return Views[FMath::Clamp(n, 0, Views.Num() - 1)]; };
	float V[8]; for (int n = 0; n < 8; n++) { const float A = K(i)[n], B = K(i + 1)[n]; V[n] = Views.Num() == 2 ? FMath::Lerp(A, B, Along - i) : FMath::CubicInterp(A, (B - K(i - 1)[n]) / 2, B, (K(i + 2)[n] - A) / 2, Along - i); }
	const FVector At = FVector(V[0], V[1], V[2]) * 100 + (bWith && !Fight && !Evolving ? Place(Hero) : FVector::ZeroVector); Turned = V[3]; Slope = V[4]; const float Away = V[5] * 100; const FRotator Turn(-Slope, -90 + Turned, 0); const FVector Lens = At - Turn.Vector() * Away;
	FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); const float Aspect = Screen.X / FMath::Max(Screen.Y, 1.);
	GNearClippingPlane = 10; Camera->SetWorldLocationAndRotation((Fight || Evolving ? FVector::ZeroVector : Base) + Lens, Turn); Camera->SetAspectRatio(Aspect);
	Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(V[6] / 2)) * Aspect)));
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Away; Camera->PostProcessSettings.DepthOfFieldSensorWidth = V[7] * Aspect;
	if (Fight || Evolving) return;
	Straighten(Lens); if (!bSky || Zone == 427) return; // Aspertia's lookout has its own
	if (!Heavens.Num())
	{
		Panes.Reset(); for (int n = 0; n < 3; n++)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Stage); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Stage->GetRootComponent()); C->SetStaticMesh(Plane); C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/materials/MI_clearing_sky.MI_clearing_sky")));
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->RegisterComponent(); Heavens.Add(C->CreateDynamicMaterialInstance(0)); Panes.Add(C);
		}
		Daylight();
	}
	const FQuat Round = FRotator(0, Turned, 0).Quaternion();
	for (int n = 0; n < Panes.Num(); n++) if (Panes[n].IsValid()) Panes[n]->SetRelativeTransform(FTransform(Round * FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), Lens + Round.RotateVector(FVector((n - 1) * 2.4f * SKY, -SKY, (0.32f * SKY - SkyDrop)) * 100), FVector(2.4f * SKY, 0.78f * SKY, 1)));
}
