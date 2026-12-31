// The title screen, after the user's picture of Gamma Emerald's: the player and the save's own team from behind, in the rain, before Black Kyurem. It wakes, roars, and the camera draws back over them.
// Pictures: convert/title.py and trainers.py, read from extracted/title; sky, puddles and light: convert/title_import.py.
#include "Pokedex.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterTitle, Log, All);

namespace
{
constexpr float STRIKE = 0.45f, RISES = 1.0f, ROARS = 2.35f, PULLS = 3.25f, LANDS = 5.55f, SETTLED = 6.0f, LEAVING = 1.15f; // seconds: lightning, its ice lights up, it roars, the camera draws back, the logo lands; how long going on takes
constexpr int KYUREM = 646, THUNDER = 87; constexpr float BEAST_CM = 5.3f, HERO_CM = 0.99f; // its cry; the move whose sound is thunder; cm to a pixel
const FVector FAR_OFF(0, -1700, 104), STANDS(0, 493, 12); // the player: so near the camera that the screen ends where the ROM's picture does, above the knees
float Part(float T, float From, float To) { return FMath::Clamp((T - From) / (To - From), 0.f, 1.f); }
float Luck(int I, float K) { return FMath::Frac(FMath::Abs(FMath::Sin(I * K) * 43758.5453f)); }
}

struct FTitleShow
{
	struct FPiece { UStaticMeshComponent *Quad = nullptr, *Under = nullptr; UMaterialInstanceDynamic *Look = nullptr, *Mirror = nullptr; FVector Feet = FVector::ZeroVector; FVector2D Size = FVector2D::ZeroVector; float Lean = 0; }; // Under, Mirror: in the puddles
	struct FMate { FPiece P; FDex::FPicture Shown; int Kind = 0; FString Tag; float Cm = 1; int Late = 0; bool bShiny = false; };
	ARemasterGame& G; TArray<FPiece> All; TArray<FMate> Team; FPiece Hero, Beast; UMaterialInstanceDynamic *Veins = nullptr, *Sky = nullptr, *Pools = nullptr, *Beams = nullptr, *Heart = nullptr;
	UDirectionalLightComponent* Bolt = nullptr; UPointLightComponent* Cold = nullptr; FDex::FPicture Moves; int Idle = 96, Roar = 312; float Roared = -9, Flash = 0, Strike = 0, NextBolt = 14, NextRoar = 30, Leaving = -1, Listed = 0, Slid = 0; int Going = 0; bool bCried = false, bLanded = false, bStruck = false;
	FVector Eye = FVector::ZeroVector;
	FTitleShow(ARemasterGame& Game) : G(Game) {}

	static UMaterialInterface* Mat(const TCHAR* Path) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/%s"), Path)); }
	void Place(FPiece& P) const
	{
		const FQuat Up = FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(); const FVector Scale(P.Size.X / 100, P.Size.Y / 100, 1); const auto Set = [&](UStaticMeshComponent* C, float Side)
		{
			const FQuat Q = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(P.Lean * Side)); C->SetRelativeTransform(FTransform(Q * Up, FVector(P.Feet.X, P.Feet.Y, P.Feet.Z * Side) + Q.RotateVector(FVector(0, 0, P.Size.Y / 2 * Side)), Scale));
		};
		Set(P.Quad, 1); if (P.Under) Set(P.Under, -1);
	}
	FPiece Put(UMaterialInterface* Base, UTexture2D* Tex, FVector2D Pixels, float Cm, FVector Feet, bool bFlip = false, float Lean = 0, float Frames = 1, float Mirrored = 0.8f)
	{
		FPiece P; P.Feet = Feet; P.Size = Pixels * Cm; P.Lean = Lean; P.Quad = G.Figure(FString()); P.Quad->SetMaterial(0, Base); P.Quad->SetVisibility(true); P.Look = P.Quad->CreateDynamicMaterialInstance(0); const auto Both = [&](const TCHAR* N, float V) { P.Look->SetScalarParameterValue(N, V); if (P.Mirror) P.Mirror->SetScalarParameterValue(N, V); };
		if (Mirrored > 0) { P.Under = G.Figure(FString()); P.Under->SetMaterial(0, Mat(TEXT("title/M_Mirror"))); P.Under->SetVisibility(true); P.Under->SetCastShadow(false); P.Under->TranslucencySortPriority = 3000 + FMath::RoundToInt(Feet.Y); P.Mirror = P.Under->CreateDynamicMaterialInstance(0); P.Mirror->SetScalarParameterValue(TEXT("Alpha"), Mirrored); }
		if (Tex) { P.Look->SetTextureParameterValue(TEXT("Tex"), Tex); if (P.Mirror) P.Mirror->SetTextureParameterValue(TEXT("Tex"), Tex); }
		Both(TEXT("Flip"), bFlip); Both(TEXT("Frames"), Frames); Place(P); All.Add(P); return P;
	}
	UMaterialInstanceDynamic* Light(const TCHAR* Name, FVector Middle, FVector2D Cm, int Order = 0) // a sheet of light, upright
	{
		UStaticMeshComponent* C = G.Figure(FString()); C->SetMaterial(0, Mat(Name)); C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), Middle, FVector(Cm.X / 100, Cm.Y / 100, 1))); C->SetCastShadow(false); C->SetVisibility(true); C->TranslucencySortPriority = Order; return C->CreateDynamicMaterialInstance(0);
	}

	void Build()
	{
		FString Text; TSharedPtr<FJsonObject> D; Moves.Steps = { { 0, 60 } }; Moves.Long = 60; UMaterialInterface* Sprite = Mat(TEXT("M_Sprite"));
		if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("extracted/game/title.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D) && D)
		{
			const auto& S = D->GetArrayField(TEXT("steps")); Moves.Frames = D->GetIntegerField(TEXT("frames")); Idle = D->GetIntegerField(TEXT("idle")); Roar = D->GetIntegerField(TEXT("roar")); Moves.Steps.Reset(); Moves.Long = 0;
			for (int i = 0; i + 1 < S.Num(); i += 2) { Moves.Steps.Add({ int(S[i]->AsNumber()), int(S[i + 1]->AsNumber()) }); Moves.Long += Moves.Steps.Last().Value; }
		}
		else UE_LOG(LogRemasterTitle, Error, TEXT("extracted/game/title.json is missing: run convert/title.py"));
		const auto Own = [](const TCHAR* Name) { return ShinyPicture(Name, TEXT("title")); }; const auto Pixels = [](const UTexture2D* T, int Frames = 1) { return T ? FVector2D(T->GetSizeX() / Frames, T->GetSizeY()) : FVector2D(32, 32); };

		{ UStaticMeshComponent* C = G.Figure(FString()); C->SetMaterial(0, Mat(TEXT("title/M_Storm"))); C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), FVector(0, -6000, 1440), FVector(200, 48, 1))); C->SetCastShadow(false); C->SetVisibility(true); Sky = C->CreateDynamicMaterialInstance(0); }
		for (int x = -1; x < 2; x++) for (int y = 0; y < 2; y++) { UStaticMeshComponent* F = G.Figure(TEXT("floor")); F->SetRelativeLocation(FVector(x * 3300, -900 - y * 3300, 0)); F->SetRelativeScale3D(FVector(33, 33, 1)); F->SetVisibility(true); }
		{ UStaticMeshComponent* C = G.Figure(FString()); C->SetMaterial(0, Mat(TEXT("title/M_Pools"))); C->SetRelativeLocation(FVector(0, -1600, 1)); C->SetRelativeScale3D(FVector(99, 52, 1)); C->SetCastShadow(false); C->SetVisibility(true); C->TranslucencySortPriority = 0; Pools = C->CreateDynamicMaterialInstance(0); }

		struct FStone { int Kind; float Cm, X, Y, Lean; bool bFlip; };
		for (const FStone& R : { FStone{ 2, 4.3f, -800, -330, 7, false }, FStone{ 2, 4.3f, 850, -420, -9, true }, FStone{ 1, 4.6f, -640, -1150, -6, false }, FStone{ 0, 4.2f, 730, -1050, 11, true }, FStone{ 0, 4.8f, -1300, -900, 5, false }, FStone{ 1, 6, 1340, -1200, -5, true },
			FStone{ 1, 4.6f, 1120, -2300, 8, true }, FStone{ 0, 4, -1150, -2350, -8, false }, FStone{ 2, 4, 1980, -1900, 4, true }, FStone{ 2, 4, -2050, -1900, -5, false } })
		{
			UTexture2D* T = Own(*FString::Printf(TEXT("ruin%d"), R.Kind)); Put(Sprite, T, Pixels(T), R.Cm, FVector(R.X, R.Y, -30), R.bFlip, R.Lean);
			Signs.Add(Put(Mat(TEXT("title/M_Vein")), Own(*FString::Printf(TEXT("glyph%d"), R.Kind)), Pixels(T), R.Cm, FVector(R.X, R.Y + 3, -30), R.bFlip, R.Lean, 1, 0).Look);
		}
		struct FIce { const TCHAR* Name; float Cm, X, Y, Lean; bool bFlip; };
		for (const FIce& R : { FIce{ TEXT("ice0"), 3.4f, -400, -1880, -10, false }, FIce{ TEXT("ice1"), 3.2f, 420, -1900, 12, false }, FIce{ TEXT("ice2"), 2.6f, -470, -1480, -4, false }, FIce{ TEXT("ice2"), 2.8f, 500, -1430, 5, true }, FIce{ TEXT("ice0"), 2.1f, -690, -760, -8, true }, FIce{ TEXT("ice1"), 1.9f, 610, -620, 9, true }, FIce{ TEXT("ice2"), 1.5f, 900, -120, 3, false }, FIce{ TEXT("ice2"), 1.3f, -760, -60, -5, true } })
		{ UTexture2D* T = Own(R.Name); const FPiece P = Put(Sprite, T, Pixels(T), R.Cm, FVector(R.X, R.Y, -8), R.bFlip, R.Lean); P.Look->SetScalarParameterValue(TEXT("Glow"), 0.35f); }

		Heart = Light(TEXT("title/M_Haze"), FAR_OFF + FVector(0, -60, 270), { 1900, 1500 }, 5); Heart->SetScalarParameterValue(TEXT("Kind"), 0); Heart->SetVectorParameterValue(TEXT("Ink"), FLinearColor(0.10f, 0.42f, 0.60f));
		Beams = Light(TEXT("title/M_Haze"), FAR_OFF + FVector(30, -50, 300), { 3400, 3400 }, 6); Beams->SetScalarParameterValue(TEXT("Kind"), 2); Beams->SetVectorParameterValue(TEXT("Ink"), FLinearColor(0.20f, 0.72f, 1));
		{ UTexture2D *Body = Own(TEXT("kyurem")), *Ice = Own(TEXT("kyuremlit")); const FVector2D Q = Pixels(Body, Moves.Frames); Beast = Put(Sprite, Body, Q, BEAST_CM, FAR_OFF, false, 0, Moves.Frames, 0.7f); if (Beast.Mirror) Beast.Mirror->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.6f, 0.7f, 0.9f));
			Veins = Light(TEXT("title/M_Vein"), FAR_OFF + FVector(0, 4, Q.Y * BEAST_CM / 2), Q * BEAST_CM, 7); Veins->SetTextureParameterValue(TEXT("Tex"), Ice); Veins->SetScalarParameterValue(TEXT("Frames"), Moves.Frames);
			UStaticMeshComponent* U = G.Figure(FString()); U->SetMaterial(0, Mat(TEXT("title/M_Mirror"))); U->SetVisibility(true); U->SetCastShadow(false); U->TranslucencySortPriority = 3000 + FMath::RoundToInt(FAR_OFF.Y) + 1; FPiece M; M.Under = M.Quad = U; M.Feet = FAR_OFF; M.Size = Q * BEAST_CM; U->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), FAR_OFF - FVector(0, 0, Q.Y * BEAST_CM / 2), FVector(Q.X * BEAST_CM / 100, Q.Y * BEAST_CM / 100, 1)));
			M.Mirror = M.Look = U->CreateDynamicMaterialInstance(0); M.Mirror->SetTextureParameterValue(TEXT("Tex"), Ice); M.Mirror->SetScalarParameterValue(TEXT("Frames"), Moves.Frames); M.Mirror->SetScalarParameterValue(TEXT("Vein"), 1); M.Mirror->SetVectorParameterValue(TEXT("Tint"), FLinearColor::White); M.Mirror->SetScalarParameterValue(TEXT("Alpha"), 1); M.Mirror->SetScalarParameterValue(TEXT("Fade"), 0.35f); All.Add(M); Glint = M.Mirror; }
		{ UTexture2D* T = Own(TEXT("ledge")); Put(Sprite, T, Pixels(T), 3.6f, FVector(20, FAR_OFF.Y + 8, -16)); }
		int Seed = 0; for (const FVector4& R : { FVector4(0, -1450, 60, 0.20f), FVector4(-300, -700, 45, 0.10f), FVector4(300, -150, 40, 0.055f) }) { UMaterialInstanceDynamic* M = Light(TEXT("title/M_Haze"), FVector(R.X, R.Y, R.Z), { 4200, 340 }, 3000 + int(R.Y)); M->SetScalarParameterValue(TEXT("Kind"), 1); M->SetScalarParameterValue(TEXT("Seed"), Seed++ * 7.3f); M->SetScalarParameterValue(TEXT("Power"), R.W); M->SetVectorParameterValue(TEXT("Ink"), FLinearColor(0.45f, 0.68f, 0.9f)); }

		{ const FString Name = G.Avatars.IsValidIndex(G.Avatar) ? G.Avatars[G.Avatar] : FString(TEXT("Nate")); UTexture2D* T = Own(*Name); if (!T) T = Own(TEXT("Nate")); Hero = Put(Sprite, T, Pixels(T, 2), HERO_CM, STANDS, false, 0, 2, 0); }
		Gather(Sprite);

		const auto Join = [&](USceneComponent* C) { C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(G.Stage->GetRootComponent()); };
		auto* Moon = NewObject<UDirectionalLightComponent>(G.Stage); Join(Moon); Moon->SetRelativeRotation(FRotator(-46, -79, 0)); Moon->SetIntensity(2.5f); Moon->SetLightColor(FLinearColor(0.70f, 0.80f, 1)); Moon->LightSourceAngle = 2; Moon->DynamicShadowDistanceMovableLight = 5000; Moon->RegisterComponent();
		Bolt = NewObject<UDirectionalLightComponent>(G.Stage); Join(Bolt); Bolt->SetRelativeRotation(FRotator(-35, -118, 0)); Bolt->SetIntensity(0); Bolt->SetLightColor(FLinearColor(0.75f, 0.86f, 1)); Bolt->ForwardShadingPriority = -1; Bolt->SetCastShadows(false); Bolt->RegisterComponent();
		const auto Lamp = [&](FVector At, float Power, float Reach, FLinearColor Ink) { auto* P = NewObject<UPointLightComponent>(G.Stage); Join(P); P->SetRelativeLocation(At); P->SetIntensityUnits(ELightUnits::Unitless); P->SetIntensity(Power); P->SetAttenuationRadius(Reach); P->SetLightColor(Ink); P->SetCastShadows(false); P->RegisterComponent(); return P; };
		Cold = Lamp(FAR_OFF + FVector(0, 260, 330), 9000, 1900, FLinearColor(0.25f, 0.75f, 1)); Lamp(FVector(-60, 745, 260), 1100, 1100, FLinearColor(1, 0.88f, 0.74f));
		auto* Fog = NewObject<UExponentialHeightFogComponent>(G.Stage); Join(Fog); Fog->SetFogDensity(0.05f); Fog->SetFogHeightFalloff(0.12f); Fog->SetStartDistance(1000); Fog->SetFogMaxOpacity(0.55f); Fog->SetFogInscatteringColor(FLinearColor(0.055f, 0.085f, 0.15f)); Fog->RegisterComponent();
		FPostProcessSettings& P = G.Camera->PostProcessSettings; P = FPostProcessSettings(); P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 2.2f;
		P.bOverride_BloomIntensity = true; P.BloomIntensity = 1.1f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.6f; P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f;
	}
	UMaterialInstanceDynamic* Glint = nullptr; TArray<UMaterialInstanceDynamic*> Signs; // its ice in the puddles; the carvings

	void Gather(UMaterialInterface* Sprite) // the save's own party; the three first partners before there is one
	{
		TArray<FMon> Who; if (G.bSaved) for (const FMon& M : G.Saved.Story.Party) if (!M.IsEgg()) Who.Add(M);
		if (!Who.Num()) for (const int K : G.Dex.Starters) { FMon M; M.Index = K; M.Level = 5; Who.Add(M); }
		FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); if (Screen.X < 1) Screen = FVector2D(GSystemResolution.ResX, GSystemResolution.ResY); /* nothing is drawn yet */ const float Room = 203.f * FMath::Clamp(Screen.X / FMath::Max(Screen.Y, 1.), 1.3, 2.4) - 98; // cm on either side of the player
		const auto Size = [&](int Kind) // cm, by its height in the Pokedex; the span between the tiny and the giant is narrowed to fit the screen
		{
			const FPokedex::FEntry* E = G.Zukan ? G.Zukan->Entries.Find(Kind) : nullptr; FString Feet, Inches; float Metres = 1; if (E && E->Height.Split(TEXT("'"), &Feet, &Inches)) Metres = FCString::Atoi(*Feet) * 0.3048f + FCString::Atoi(*Inches) * 0.0254f;
			return FMath::Clamp(66 * FMath::Pow(Metres, 0.65f), 34.f, 135.f) * (Who.Num() < 5 ? 1.25f : 1);
		};
		TArray<FMate> Side[2], Fits;
		for (const FMon& M : Who)
		{
			const auto* Pair = G.Dex.Pictures.Find(M.Index); if (!Pair || !Pair->IsValidIndex(1)) { UE_LOG(LogRemasterTitle, Warning, TEXT("no picture of %d from behind"), M.Index); continue; }
			FMate T; T.Kind = M.Index; T.Shown = (*Pair)[1]; T.Tag = FString::Printf(TEXT("%s  Lv.%d"), *G.Dex.Name(M), M.Level); T.Late = Fits.Num() * 41; T.Cm = Size(M.Index) / FMath::Sqrt(FMath::Max(1.f, float(T.Shown.Box.Area()))); T.P.Size.X = T.Shown.Box.Width() * T.Cm; T.P.Lean = M.bShiny || FParse::Param(FCommandLine::Get(), TEXT("Shiny")); Fits.Add(T);
		}
		Fits.StableSort([](const FMate& A, const FMate& B) { return A.P.Size.X > B.P.Size.X; }); float Full[2] = {}; const int Most = (Fits.Num() + 1) / 2; // the widest first, each to the side with more room
		for (const FMate& T : Fits) { const int s = Side[0].Num() >= Most || (Side[1].Num() < Most && Full[1] < Full[0]) ? 1 : 0; Side[s].Add(T); Full[s] += T.P.Size.X; }
		for (TArray<FMate>& Row : Side) if (Row.Num() == 3) Row.Swap(0, 1); // the largest in the middle, in front
		for (int s = 0; s < 2; s++)
		{
			TArray<FMate>& Row = Side[s]; if (!Row.Num()) continue; float Wide = 0; for (const FMate& T : Row) Wide += T.P.Size.X; const float Lap = Row.Num() > 1 ? FMath::Clamp((Room - Wide) / (Row.Num() - 1), -70.f, 26.f) : 0; float X = 62 + (Row.Num() == 1 ? 24 : 0); const float Way = s ? 1 : -1;
			for (int i = 0; i < Row.Num(); i++)
			{
				FMate& T = Row[i]; const bool bShiny = T.P.Lean > 0; const FDex::FPicture& Q = T.Shown; const float Deep = i == 1 ? 225 : i == 0 ? 140 : 100, Mid = (X + T.P.Size.X / 2) * (776 - Deep) / 571; X += T.P.Size.X + Lap; const FString Name = FString::Printf(TEXT("%db"), T.Kind);
				const float Off = ((Q.Box.Min.X + Q.Box.Max.X) / 2.f - Q.Size.X / 2.f) * T.Cm * (s ? -1 : 1); UTexture2D* Tex = bShiny ? ShinyPicture(Name) : LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Boundless/mons/T_%s.T_%s"), *Name, *Name));
				T.P = Put(Sprite, Tex, FVector2D(Q.Size), T.Cm, FVector(Way * Mid - Off, Deep, (Q.Box.Max.Y - Q.Size.Y) * T.Cm), s == 1, 0, Q.Frames); T.bShiny = bShiny; Team.Add(T);
			}
		}
		UE_LOG(LogRemasterTitle, Display, TEXT("title: %d beside the player, %.0f cm on a side, screen %.0f x %.0f%s"), Team.Num(), Room, Screen.X, Screen.Y, G.bSaved ? TEXT(", out of the save") : TEXT(""));
	}

	void Bang(float Power, bool bSound) { Flash = Power; Strike = 1; Sky->SetScalarParameterValue(TEXT("Seed"), 0.5f + (FMath::RandBool() ? 1 : -1) * FMath::FRandRange(0.045f, 0.16f)); if (bSound) G.Speaker->Move(THUNDER); }
	void Cry() { Roared = G.TitleTime; G.Speaker->Cry(KYUREM); }
	void Skip() { G.TitleTime = FMath::Max(G.TitleTime, SETTLED); if (!bLanded) Flash = 0.8f; bStruck = bCried = bLanded = true; }

	void Tick(float Seconds)
	{
		const float T = G.TitleTime; Flash = FMath::FInterpTo(Flash, 0, Seconds, 5.5f); Strike = FMath::Max(0.f, Strike - Seconds * 4.5f); if (Leaving >= 0) Leaving += Seconds; Listed = G.bAsked ? Listed + Seconds : 0;
		if (!bStruck && T > STRIKE) { bStruck = true; Bang(1.5f, true); } if (!bCried && T > ROARS) { bCried = true; Cry(); } if (!bLanded && T > LANDS) { bLanded = true; Bang(1.1f, true); }
		if (T > NextBolt) { NextBolt = T + FMath::FRandRange(7.f, 15.f); Bang(FMath::FRandRange(0.35f, 0.8f), false); }
		if (T > NextRoar && Leaving < 0) { NextRoar = T + FMath::FRandRange(26.f, 44.f); if (!G.bAsked) Roared = T; } // now and then, without a sound
		const float Since = T - Roared, Rise = 1.15f * FMath::SmoothStep(RISES, ROARS - 0.15f, T), Rage = Since > 0 && Since < 3 ? FMath::Exp(-Since * 1.1f) * FMath::Min(1.f, Since * 6) : 0;
		const int Ticks = Since >= 0 && Since * 60 < Moves.Long - Roar ? Roar + int(Since * 60) : int(T * 60) % Idle; const float Frame = Moves.At(Ticks);
		for (UMaterialInstanceDynamic* M : { Beast.Look, Beast.Mirror, Veins, Glint }) if (M) M->SetScalarParameterValue(TEXT("Frame"), Frame);
		for (UMaterialInstanceDynamic* M : { Veins, Glint }) { M->SetScalarParameterValue(TEXT("Rise"), Rise); M->SetScalarParameterValue(TEXT("Power"), M == Veins ? 4.6f + 6 * Rage : 2.2f + 3 * Rage); }
		for (int i = 0; i < Signs.Num(); i++) { Signs[i]->SetScalarParameterValue(TEXT("Rise"), 1.15f * FMath::SmoothStep(ROARS - 0.2f + i * 0.06f, ROARS + 1.1f + i * 0.06f, T)); Signs[i]->SetScalarParameterValue(TEXT("Power"), (i < 2 ? 0.30f : 0.62f) * (1 + 0.35f * FMath::Sin(T * 1.3f + i * 1.7f)) + (i < 2 ? 1.4f : 3) * Rage); }
		const float Awake = FMath::Clamp(Rise, 0.f, 1.f); Heart->SetScalarParameterValue(TEXT("Power"), Awake * (0.32f + 0.05f * FMath::Sin(T * 1.7f) + 0.9f * Rage)); Beams->SetScalarParameterValue(TEXT("Power"), Awake * (0.22f + 1.5f * Rage)); Cold->SetIntensity(9000 * Awake * (1 + 1.6f * Rage) + 200);
		Sky->SetScalarParameterValue(TEXT("Heart"), Awake * (0.55f + 0.9f * Rage)); Sky->SetScalarParameterValue(TEXT("Flash"), Flash); Sky->SetScalarParameterValue(TEXT("Strike"), Strike > 0.25f || (Strike > 0.05f && Strike < 0.15f) ? 1 : 0); Bolt->SetIntensity(Flash * 3.2f);
		Pools->SetScalarParameterValue(TEXT("Flash"), Flash); Pools->SetScalarParameterValue(TEXT("Wave"), FMath::Max(0.f, Since - 0.25f) * 15); Pools->SetScalarParameterValue(TEXT("Power"), Since > 0.25f && Since < 2 ? 1 - (Since - 0.25f) / 1.75f : 0);

		const float Breath = FMath::Frac(T / 2.6f) > 0.55f ? 1 : 0; Hero.Look->SetScalarParameterValue(TEXT("Frame"), Breath);
		const int Called = Listed > 0.35f && Team.Num() && Leaving < 0 ? int((Listed - 0.35f) / 1.5f) % Team.Num() : -1; const float Hop = Called >= 0 ? FMath::Sin(Part(FMath::Fmod(Listed - 0.35f, 1.5f), 0, 0.30f) * PI) * 15 : 0;
		for (int i = 0; i < Team.Num(); i++)
		{
			FMate& M = Team[i]; for (UMaterialInstanceDynamic* L : { M.P.Look, M.P.Mirror }) L->SetScalarParameterValue(TEXT("Frame"), M.Shown.At(T * 60 + M.Late));
			FPiece P = M.P; P.Feet.Z += (i == Called ? Hop : 0) + 11 * FMath::Sin(Part(Since, 0.30f + (i * 3 % 4) * 0.07f, 0.56f + (i * 3 % 4) * 0.07f) * PI); /* the roar makes them start */ Place(P);
		}
		// the camera: close before it, back over their heads, then still but for a breath
		const float Back = Part(T, PULLS, SETTLED), E = Back * Back * Back * (Back * (Back * 6 - 15) + 10), Creep = 1 - E, Off = Leaving >= 0 ? FMath::Square(FMath::Min(1.f, Leaving / LEAVING)) : 0; Slid = FMath::FInterpTo(Slid, G.bAsked ? 1.f : 0.f, Seconds, 4);
		FVector At(FMath::Lerp(-60.f + T * 9, FMath::Sin(T * 0.23f) * 9, E), FMath::Lerp(-560.f - T * 24, 776.f, E) + 80 * Slid - 560 * Off, FMath::Lerp(64.f, 106 + FMath::Sin(T * 0.31f) * 3, E)); At.Z += 250 * FMath::Exp(-FMath::Square((At.Y - 150) / 270)) * (Off > 0 ? 0.55f : 1) + 90 * FMath::Exp(-FMath::Square((At.Y - 493) / 80)) + 6 * Slid; { FPiece P = Hero; P.Feet += FVector(0, 80, 2) * Slid; Place(P); }
		const float Down = FMath::Lerp(-11.5f, -2.1f, E) + 9 * FMath::Exp(-FMath::Square((At.Y - 250) / 300)) * (Off > 0 ? 0.4f : 1) + 1.9f * Slid, Shake = 7 * Rage * (T < SETTLED && Creep > 0.5f ? 1 : 0.6f) + 3 * FMath::Max(0.f, 1 - FMath::Abs(T - LANDS) * 5);
		At += FVector(FMath::Sin(T * 71) * Shake, 0, FMath::Sin(T * 93) * Shake); Eye = At; const float Sharp = At.Y - FMath::Lerp(float(FAR_OFF.Y), 150.f, E); G.Frame(At, Down, Sharp, FMath::Lerp(3.f, 8.f, E));
		const FLinearColor Lens(At.X, At.Y, At.Z); for (const FPiece& P : All) if (P.Mirror) P.Mirror->SetVectorParameterValue(TEXT("Eye"), Lens); Pools->SetVectorParameterValue(TEXT("Eye"), Lens);
		if (Leaving >= LEAVING) { Leaving = -2; G.Pick(Going); }
	}
};

void ARemasterGame::Title()
{
	if (Stage) Stage->Destroy();
	if (Day) { Day->Destroy(); Day = nullptr; }
	Beyond.Reset(); Base = FVector::ZeroVector; Known.Reset(); Banner = -1;
	Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->RegisterComponent();
	Speaker->Music(TUNE_TITLE); if (ReadSave()) WarmTravel(Saved.Zone); bTitle = true; bAsked = false; TitleTime = 0; Row = 0; Fade = 1; TitleShow = MakeShared<FTitleShow>(*this); TitleShow->Build(); TitleShow->Tick(0);
}

void ARemasterGame::PlayTitle(float Seconds)
{
	TitleTime += Seconds; const TSharedPtr<FTitleShow> Show = TitleShow; if (!Show || Show->Leaving != -1) return;
	if (!bAsked) { if (Confirm() || Pressed(TEXT("Gamepad_Special_Right"), TEXT("SpaceBar"))) { Show->Skip(); bAsked = true; Row = 0; } return; }
	const int Last = MenuRows().Num();
	if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up")) || Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left"))) Row = (Row + Last - 1) % Last;
	if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down")) || Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right"))) Row = (Row + 1) % Last;
	if (Cancel()) bAsked = false;
	else if (Confirm())
	{
		const int What = MenuRows()[Row].Type; if (What == DO_RESUME || What == DO_NEW) { Show->Leaving = 0; Show->Going = What; Show->Cry(); } else Pick(What); // it roars once more, and in they go
	}
}

void ARemasterHUD::DrawTitle(const ARemasterGame& G, int S)
{
	const TSharedPtr<FTitleShow> Show = G.TitleShow; if (!Show) return;
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.TitleTime, Since = T - Show->Roared, Gust = Since > 0 ? FMath::Exp(-Since * 0.9f) : 0; const FLinearColor Aqua(0.04f, 0.83f, 0.75f), Night(0.006f, 0.010f, 0.018f); const auto Faint = [](FLinearColor C, float A) { C.A = A; return C; }; const auto Snap = [S](float V) { return FMath::GridSnap<float>(V, S); };
	for (int i = 0, N = FMath::RoundToInt(80 * W / H); i < N; i++) // rain, in the letters' pixels; the roar blows it aside
	{
		const float Pace = 1.2f + Luck(i, 12.9f) * 1.0f, Fall = FMath::Frac(Luck(i, 78.2f) + T * Pace), Lean = 0.13f + 0.5f * Gust * Luck(i, 4.7f), X = FMath::Frac(Luck(i, 37.7f + FMath::FloorToFloat(Luck(i, 78.2f) + T * Pace) * 0.13f)) * W * 1.15f; const int Long = 3 + int(Luck(i, 5.3f) * 4);
		for (int k = 0; k < 3; k++) DrawRect(FLinearColor(0.55f, 0.72f, 0.88f, 0.08f + 0.15f * Luck(i, 5.3f)), Snap(X - Fall * H * Lean - k * S), Snap(Fall * (H + 40 * S) - 20 * S + k * Long * S), S, Long * S);
	}
	const float Awake = Part(T, RISES + 0.4f, ROARS); for (int i = 0; i < 46 && Awake > 0; i++) // frost that rises off it
	{
		const float Life = FMath::Frac(T * (0.10f + 0.10f * Luck(i, 3.7f)) + Luck(i, 9.1f)), Side = (Luck(i, 6.3f) - 0.5f) * W * 0.9f; const FVector2D P(W / 2 + Side * (0.5f + 0.6f * Life) + FMath::Sin(T * 0.8f + i) * 9 * S, H * (0.80f - 0.72f * Life)); const float A = FMath::Sin(Life * PI) * 0.75f * Awake * (0.5f + 0.5f * FMath::Sin(T * 5 + i * 2.1f)); const int Big = Luck(i, 2.3f) > 0.75f ? 2 : 1;
		if (A > 0.02f) DrawRect(FLinearColor(0.45f, 0.92f, 1, A), Snap(P.X), Snap(P.Y), Big * S, Big * S);
	}
	if (Since > 0 && Since < 0.9f) for (int i = 0; i < 44; i++) // the roar itself
	{
		const float Turn = i * 2 * PI / 44 + Luck(i, 8.8f) * 0.12f, Out = (0.30f + 0.75f * Part(Since, 0, 0.45f) + 0.2f * Luck(i, 1.9f)) * W * 0.5f; const FVector Q = Canvas->Project(FAR_OFF + FVector(-150, 0, 330)); const FVector2D D(FMath::Cos(Turn), FMath::Sin(Turn));
		for (int k = 0; k < 9; k++) { const FVector2D P = FVector2D(Q.X, Q.Y) + D * (Out + k * 5 * S); DrawRect(FLinearColor(0.7f, 0.96f, 1, 0.5f * (1 - Since / 0.9f)), Snap(P.X), Snap(P.Y), S * (k > 4 ? 2 : 1), S * (k > 4 ? 2 : 1)); }
	}
	if (const float Bars = 1 - FMath::SmoothStep(LANDS - 0.35f, LANDS + 0.1f, T); Bars > 0) { const float High = FMath::RoundToFloat(H * 0.115f * Bars); DrawRect(FLinearColor::Black, 0, 0, W, High); DrawRect(FLinearColor::Black, 0, H - High, W, High); }

	if (UTexture2D* Name = Art(TEXT("logo")); Name && T > LANDS - 0.16f)
	{
		const float In = Part(T, LANDS - 0.16f, LANDS), Big = 1 + 1.1f * FMath::Square(1 - In), Hit = T > LANDS ? FMath::Exp(-(T - LANDS) * 6) : 0, Nw = Name->GetSizeX(), Nh = Name->GetSizeY(), Lw = Nw * S * Big, Lh = Nh * S * Big, Mid = W / 2 + FMath::Sin(T * 90) * 3 * S * Hit, X = FMath::RoundToFloat(Mid - Lw / 2), Y = FMath::RoundToFloat((7 + Nh / 2) * S - Lh / 2 + FMath::Sin(T * 117) * 2 * S * Hit);
		DrawTexture(Name, X, Y, Lw, Lh, 0, 0, 1, 1, FLinearColor(1, 1, 1, In)); if (Hit > 0.02f) DrawTexture(Name, X, Y, Lw, Lh, 0, 0, 1, 1, FLinearColor(1, 1, 1, Hit), BLEND_Additive);
		if (const float Run = FMath::Fmod(T - LANDS, 6.5f) - 0.5f; T > LANDS && Run > 0 && Run < 0.9f) for (int y = 0; y < Nh; y++) for (int k = 0; k < 2; k++) { const float From = Run / 0.9f * (Nw + 70) - 30 - y * 0.6f - k * 15, Left = FMath::Clamp(From, 0.f, Nw), Right = FMath::Clamp(From + (k ? 4 : 10), 0.f, Nw); if (Right > Left) DrawTexture(Name, X + Left * S, Y + y * S, (Right - Left) * S, S, Left / Nw, y / Nh, (Right - Left) / Nw, 1 / Nh, FLinearColor(1, 1, 1, k ? 0.35f : 0.6f), BLEND_Additive); } // a light runs over it
		if (const float A = Part(T, LANDS + 0.15f, LANDS + 0.5f) * (1 - Show->Slid); A > 0.01f)
		{
			const FString Under = TEXT("BLACK 2 DELUXE"); const float Uw = Wide(Under) * S, Ux = FMath::RoundToFloat((W - Uw) / 2), Uy = (7 + Nh + 1) * S, Line = FMath::RoundToFloat(56 * A) * S; Write(Under, Ux, Uy, S, 99, A, true);
			for (int k = 0; k < 8; k++) { const FLinearColor Ink(0.35f, 0.75f, 1, 0.9f * A * (1 - k / 8.f)); DrawRect(Ink, Ux - 10 * S - Line * (k + 1) / 8, Uy + 7 * S, Line / 8, S); DrawRect(Ink, Ux + Uw + 10 * S + Line * k / 8, Uy + 7 * S, Line / 8, S); }
		}
		if (Hit > 0.03f) DrawRect(FLinearColor(0.8f, 0.95f, 1, 0.5f * Hit * Hit), 0, 0, W, H);
	}
	const float Open = 1 - FMath::Cube(1 - G.MenuOpen), Gone = Show->Leaving >= 0 ? Part(Show->Leaving, 0, 0.25f) : Show->Leaving < -1 ? 1 : 0;
	if (Open > 0 && Gone < 1)
	{
		const TArray<FCell> Cells = G.MenuRows(); const float Slide = FMath::RoundToFloat((1 - Open * (1 - Gone)) * 62) * S, Y = H - 31 * S + Slide; int All = 0; for (const FCell& C : Cells) All += Wide(C.Text); const int Gap = FMath::Clamp((int(W / S) - 12 - All) / FMath::Max(1, Cells.Num()), 33, 46); All += Gap * Cells.Num();
		for (int k = 0; k < 10; k++) DrawRect(FLinearColor(0, 0.004f, 0.01f, 0.085f * Open * (1 - Gone)), 0, H - (6 + k * 8) * S, W, (6 + k * 8) * S);
		DrawRect(Faint(Night, 0.88f), 0, Y, W, 31 * S); DrawRect(Faint(Aqua, 0.9f), 0, Y, W, S); DrawRect(Faint(Aqua, 0.25f), 0, Y + 2 * S, W, S);
		float X = FMath::RoundToFloat((W - All * S) / 2);
		for (int i = 0; i < Cells.Num(); i++)
		{
			const int Long = Wide(Cells[i].Text) + 36; const bool bOn = i == G.Row; const float Up = bOn ? FMath::RoundToFloat(FMath::Abs(FMath::Sin(T * 3)) * 1.4f) * S : 0;
			if (bOn) { Slant(X - 2 * S, Y + 4 * S - Up, (Long - 4) * S, 22, S, 8, Faint(Aqua, 0.35f)); Slant(X, Y + 5 * S - Up, (Long - 8) * S, 20, S, 8, FLinearColor(0.02f, 0.30f, 0.30f)); Slant(X + 1 * S, Y + 6 * S - Up, (Long - 10) * S, 3, S, 1, Faint(Aqua, 0.8f)); }
			Icon(Cells[i].Type, X + 9 * S, Y + 7 * S - Up, S, bOn ? 1 : 0.6f); Write(Cells[i].Text, X + 28 * S, Y + 8 * S - Up, S, 99, bOn ? 1 : 0.6f, true); X += (Long - 36 + Gap) * S;
		}
		if (!G.SaveNotice.IsEmpty()) { const int Long = Wide(G.SaveNotice) + 24; const float Nx = FMath::RoundToFloat((W - Long * S) / 2); Panel(Nx, Y - 26 * S, Long, 20, S, FIntVector4(4, 4, 4, 4), Faint(Night, 0.92f), FLinearColor(0.6f, 0.35f, 0.05f)); Write(G.SaveNotice, Nx + 12 * S, Y - 24 * S, S, 99, 1, true); }
		else if (G.bSaved && Cells.IsValidIndex(G.Row) && Cells[G.Row].Type == DO_RESUME) // where the journey stands
		{
			const FStory& J = G.Saved.Story; const FString Where = G.Dex.Places.FindRef(G.Saved.Zone), Time = Cells[G.Row].Note; const int Name = Wide(J.Name), Place = Wide(Where), Clock = Wide(Time), Long = 22 + Name + 16 + (Place ? Place + 16 : 0) + 8 * 9 + 14 + Clock + 14; float Px = FMath::RoundToFloat((W - Long * S) / 2); const float Py = Y - 25 * S;
			Shape(Px, Py, Long, 20, S, FIntVector4(8, 0, 0, 0), Faint(Night, 0.86f)); DrawRect(Faint(Aqua, 0.7f), Px + 8 * S, Py, (Long - 8) * S, S); Px += 16 * S; Write(J.Name, Px, Py + 3 * S, S, 99, 1, true); Px += (Name + 7) * S; DrawRect(Faint(Aqua, 0.5f), Px, Py + 5 * S, S, 11 * S); Px += 9 * S;
			if (Place) { Write(Where, Px, Py + 3 * S, S, 99, 0.85f, true); Px += (Place + 7) * S; DrawRect(Faint(Aqua, 0.5f), Px, Py + 5 * S, S, 11 * S); Px += 9 * S; }
			for (int i = 0; i < 8; i++) { const bool bWon = J.Badges.Contains(i); Shape(Px + i * 9 * S, Py + 7 * S, 7, 7, S, FIntVector4(3, 3, 3, 3), bWon ? FLinearColor(0.95f, 0.62f, 0.12f) : FLinearColor(0.10f, 0.13f, 0.17f)); if (bWon) DrawRect(FLinearColor(1, 0.92f, 0.6f), Px + (i * 9 + 2) * S, Py + 9 * S, 2 * S, S); } Px += (8 * 9 + 6) * S;
			DrawRect(Faint(Aqua, 0.5f), Px, Py + 5 * S, S, 11 * S); Write(Time, Px + 9 * S, Py + 3 * S, S, 99, 0.85f, true);
		}
		if (const int N = Show->Team.Num(); N && G.bSaved && Show->Listed > 0.35f && Gone <= 0) // each of the team in turn
		{
			const float Turn = FMath::Fmod(Show->Listed - 0.35f, 1.5f); const auto& M = Show->Team[int((Show->Listed - 0.35f) / 1.5f) % N]; const FVector P = Canvas->Project(M.P.Feet + FVector(0, 0, (M.Shown.Size.Y - M.Shown.Box.Min.Y) * M.Cm + 12)); const float A = FMath::Min(Part(Turn, 0, 0.12f), 1 - Part(Turn, 1.36f, 1.5f)); const int Long = Wide(M.Tag) + 18;
			const bool bLeft = M.P.Feet.X < 0; const float Rim = Canvas->Project(STANDS + FVector(bLeft ? -30 : 30, 0, 60)).X, Middle = FMath::RoundToFloat(P.X - Long * S / 2), Nx = FMath::Clamp(bLeft ? FMath::Min(Middle, Rim - Long * S) : FMath::Max(Middle, Rim), 4.f * S, W - (Long + 4) * S), Ny = FMath::RoundToFloat(P.Y - 20 * S + (1 - A) * 5 * S); Shape(Nx, Ny, Long, 18, S, FIntVector4(5, 0, 5, 0), Faint(Night, 0.85f * A)); DrawRect(Faint(Aqua, A), Nx + 5 * S, Ny, (Long - 5) * S, S); Write(M.Tag, Nx + 9 * S, Ny + 2 * S, S, 99, A, true);
			if (M.bShiny && Turn < 0.9f) for (int i = 0; i < 7; i++) // it glitters
			{
				const FVector2D D(FMath::Cos(i * 2.4f), FMath::Sin(i * 2.4f)); const FVector Q = Canvas->Project(M.P.Feet + FVector(D.X * 38 * (0.6f + Turn), 0, 38 + D.Y * 34 * (0.6f + Turn))); const int Arm = FMath::RoundToInt(FMath::Sin(Part(Turn, i * 0.05f, 0.55f + i * 0.05f) * PI) * 3); const float Qx = Snap(Q.X), Qy = Snap(Q.Y); if (Arm < 1) continue;
				const FLinearColor Ink(1, 0.93f, 0.55f); DrawRect(Ink, Qx - Arm * S, Qy, (2 * Arm + 1) * S, S); DrawRect(Ink, Qx, Qy - Arm * S, S, (2 * Arm + 1) * S);
			}
		}
	}
	else if (!G.bAsked && T > SETTLED + 0.3f) { const float A = 0.35f + 0.65f * FMath::Square(FMath::Cos((T - SETTLED) * 1.9f)); const FString Ask = G.Named(TEXT("Press {btn:A}")); const float X = FMath::RoundToFloat((W - Wide(Ask) * S) / 2), Y = H - 27 * S; Slant(X - 26 * S, Y - 2 * S, (Wide(Ask) + 44) * S, 19, S, 7, Faint(Night, 0.72f)); DrawRect(Faint(Aqua, A), X - 26 * S, Y + 17 * S, (Wide(Ask) + 44) * S, S); Write(Ask, X, Y, S, 99, A, true); }
	if (Show->Leaving > 0 || Show->Leaving < -1) { const float A = Show->Leaving < 0 ? 1 : FMath::Square(Part(Show->Leaving, LEAVING * 0.45f, LEAVING)); DrawRect(FLinearColor(0.80f, 0.96f, 1, A), 0, 0, W, H); }
}

void ARemasterGame::AimTitle(float Seconds) { if (const TSharedPtr<FTitleShow> Show = TitleShow) Show->Tick(Seconds); }
