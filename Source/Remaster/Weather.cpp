#include "RemasterGame.h"
#include "CanvasItem.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterWeather, Log, All);

namespace
{
constexpr int TILE = 100;
enum { LEAF = 4, PRINT, DROP, SHADE, RING };
const TCHAR* const Names[] = { TEXT("clear"), TEXT("rain"), TEXT("fog"), TEXT("leaves"), TEXT("petals"), TEXT("snow"), TEXT("sun"), TEXT("sand") };
static_assert(UE_ARRAY_COUNT(Names) == (int)EWeather::Count);

EWeather ReadKind(const FString& Name, EWeather Else)
{
	for (int i = 0; i < UE_ARRAY_COUNT(Names); i++) if (Name.Equals(Names[i], ESearchCase::IgnoreCase)) return EWeather(i);
	return Name.Equals(TEXT("none"), ESearchCase::IgnoreCase) ? EWeather::Clear : Else;
}

EWeather Override(EWeather Kind)
{
	static const EWeather Forced = [] {
		FString Name;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-Weather="), Name)) return EWeather::Count;
		const EWeather Found = ReadKind(Name, EWeather::Count);
		if (Found == EWeather::Count) UE_LOG(LogRemasterWeather, Warning, TEXT("unknown weather '%s'"), *Name);
		return Found;
	}();
	return Forced == EWeather::Count ? Kind : Forced;
}

bool FadeWeather(float* Mix, EWeather Kind, float Seconds)
{
	bool bChanging = false;
	for (int i = 1; i < (int)EWeather::Count; ++i)
	{
		const float Goal = i == (int)Kind ? 1 : 0;
		bChanging |= Mix[i] != Goal;
		Mix[i] = FMath::FInterpConstantTo(Mix[i], Goal, Seconds, 1 / 2.5f);
	}
	return bChanging;
}
}

void ARemasterGame::ReadWeather(const FObj& S)
{
	FString Name; S->TryGetStringField(TEXT("weather"), Name);
	WantedWeather = bOutside ? Override(ReadKind(Name, EWeather::Clear)) : EWeather::Clear;
	if (!Blend)
	{
		for (FPressGrass& P : PressGrass) P.Left = 0;
		RainWait = 0;
	}
	if (bOutside && !Wind.IsValid()) Wind = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Boundless/MPC_FieldWind.MPC_FieldWind"), nullptr, LOAD_NoWarn);
	UE_LOG(LogRemasterWeather, Display, TEXT("zone %d weather %s"), (int)S->GetNumberField(TEXT("zone")), Names[(int)WantedWeather]);
}

void ARemasterGame::WeatherScript(int Code)
{
	if (!bOutside) return;
	switch (Code)
	{
	case 0: WantedWeather = Override(EWeather::Clear); break;
	case 1: case 2: WantedWeather = Override(EWeather::Rain); break;
	case 4: case 5: WantedWeather = Override(EWeather::Snow); break;
	case 8: case 9: WantedWeather = Override(EWeather::Fog); break;
	}
}

void ARemasterGame::WeatherLight(const AActor* On, float Sun, float Sky)
{
	const float Rain = WeatherMix[(int)EWeather::Rain], Fog = WeatherMix[(int)EWeather::Fog], Snow = WeatherMix[(int)EWeather::Snow];
	const float Sunlight = WeatherMix[(int)EWeather::Sun], Sand = WeatherMix[(int)EWeather::Sand];
	if (auto* L = On->FindComponentByClass<UDirectionalLightComponent>()) L->SetIntensity(Sun * (1 + 0.20f * Sunlight - 0.34f * Rain - 0.15f * Fog - 0.14f * Snow - 0.22f * Sand));
	if (auto* L = On->FindComponentByClass<USkyLightComponent>()) L->SetIntensity(Sky * (1 - 0.24f * Rain - 0.06f * Fog));
	if (auto* F = On->FindComponentByClass<UExponentialHeightFogComponent>())
	{
		const float Haze = FMath::Max(Sand * 0.85f, FMath::Max3(Fog, Rain * 0.24f, Snow * 0.18f));
		F->SetFogDensity(0.012f + Haze * 0.064f);
		F->SetStartDistance(FMath::Lerp(3200.f, 350.f, Haze));
		F->SetFogInscatteringColor(FMath::Lerp(FLinearColor(0.28f, 0.34f, 0.40f), FLinearColor(0.50f, 0.33f, 0.19f), Sand) * (FMath::Clamp(Sun * 0.27f, 0.15f, 0.95f) * FMath::Min(1.f, Haze * 3)));
		if (Field) F->SetVisibility(Haze > 0.001f);
	}
}

void ARemasterGame::Weather(float Seconds)
{
	WeatherTime += Seconds;
	static const EWeather BattleLooks[] = { EWeather::Clear, EWeather::Sun, EWeather::Rain, EWeather::Sand, EWeather::Snow };
	const EWeather Desired = Fight && WeatherOnStage.IsSet() ? BattleLooks[int(WeatherOnStage.GetValue())] : WantedWeather;
	const bool bChanging = FadeWeather(WeatherMix, Desired, Seconds); if (Speaker) Speaker->Rain(WeatherMix[(int)EWeather::Rain]);
	if (bChanging || WeatherLightWait > 0)
	{
		WeatherLightWait -= Seconds;
		if ((WeatherLightWait <= 0 || !bChanging) && (bOutside || Fight)) Daylight();
		if (WeatherLightWait <= 0 || !bChanging) WeatherLightWait = bChanging ? 0.08f : 0;
	}

	bool bBent = false;
	if (bOutside && !Fight && Hero.Quad)
	{
		const TCHAR Tile = Floor(Hero).Key;
		if (Tile == '"' || Tile == ':')
		{
			// Keep the actual grass geometry parted while standing. Three slots carry the wake.
			PressGrass[3] = { Feet(), 0.47f };
		}
	}
	for (FPressGrass& P : PressGrass) { P.Left = FMath::Max(0.f, P.Left - Seconds); bBent |= P.Left > 0; }
	const float OldWet = Wetness;
	Wetness = bOutside && !FParse::Param(FCommandLine::Get(), TEXT("NoWaterFx")) ? FMath::Clamp(Wetness + Seconds * (WeatherMix[(int)EWeather::Rain] > 0.1f ? 0.45f * WeatherMix[(int)EWeather::Rain] : -0.06f), 0.f, 1.f) : 0.f;
	if (Wind.IsValid() && (bBent || bGrassBent || !FMath::IsNearlyEqual(OldWet, Wetness)))
	{
		auto* W = GetWorld()->GetParameterCollectionInstance(Wind.Get());
		static const FName Points[] = { TEXT("Foot0"), TEXT("Foot1"), TEXT("Foot2"), TEXT("Foot3") };
		for (int i = 0; i < UE_ARRAY_COUNT(PressGrass); ++i)
		{
			const FPressGrass& P = PressGrass[i];
			W->SetVectorParameterValue(Points[i], FLinearColor(P.At.X, P.At.Y, P.At.Z, P.Force * FMath::SmoothStep(0.f, 0.36f, P.Left)));
		}
		W->SetScalarParameterValue(TEXT("Wetness"), Wetness);
	}
	bGrassBent = bBent;

	const float Rain = WeatherMix[(int)EWeather::Rain];
	if (Rain < 0.025f || (!bOutside && !Fight) || (RainWait -= Seconds) > 0 || Sparks.Num() >= 160) return;
	RainWait = 0.025f;
	for (int i = 0; i < 3; ++i)
	{
		FVector At;
		if (Fight) At = FVector(WeatherLuck.FRandRange(-1100, 1100), WeatherLuck.FRandRange(-1350, 380), 3);
		else
		{
			const FVector2D P = (Bends.Num() ? FVector2D(Hero.At) : Eyes) + FVector2D(WeatherLuck.FRandRange(-18, 18), WeatherLuck.FRandRange(-10, 8));
			const FIntPoint T(FMath::FloorToInt(P.X), FMath::FloorToInt(P.Y));
			if (!Open(Ground(T)) && Ground(T) != '~') continue;
			At = Base + FVector(Bent(P), Height(T) + 0.02f) * TILE;
		}
		Sparks.Add({ At, FVector::ZeroVector, 0.22f, 0.22f, 9, 0, FLinearColor(0.68f, 0.76f, 0.81f, Rain * 0.43f), DROP });
	}
}

void ARemasterGame::StepWeather(const FFigure& F)
{
	if (!bOutside || F.Hop > 0 || F.Raise > 0.1f || !F.Quad || !F.Quad->IsVisible() || Sparks.Num() >= 150) return;
	const FIntPoint T = F.At;
	const TCHAR Tile = Floor(F).Key;
	const FVector At = Base + FVector(Bent(FVector2D(T) + 0.5), Floor(F).Value + 0.03f) * TILE;
	const FVector Forward = FRotator(0, Turned, 0).RotateVector(F.Facing < WEST ? FVector(0, F.Facing == NORTH ? -1 : 1, 0) : FVector(F.Facing == WEST ? -1 : 1, 0, 0));
	const FVector Side(-Forward.Y, Forward.X, 0);
	const FVector Foot = At + Side * (F.Steps % 2 ? 11 : -11);
	const auto ScatterStep = [&](int Count, int Kind, float Life, float Size, FLinearColor Ink) {
		for (int i = 0; i < Count; ++i)
		{
			const FVector Go = -Forward * WeatherLuck.FRandRange(15, 65) + Side * WeatherLuck.FRandRange(-53, 53) + FVector(0, 0, Kind == LEAF ? 115 : 45);
			Sparks.Add({ Foot + FVector(0, 0, Kind == LEAF ? 31 : 2), Go, Life, Life, Size, Kind == LEAF ? 210.f : 70.f, Ink, Kind });
		}
	};
	if (Tile == '"' || Tile == ':')
	{
		PressGrass[NextPress] = { At, 0.39f }; NextPress = (NextPress + 1) % (Stir.bOn ? 2 : 3);
		ScatterStep(3, LEAF, 0.38f, 6, FLinearColor(0.34f, 0.56f, 0.18f, 0.88f));
	}
	else if (Tile == '~' || (Tile == '.' && F.Speed > 5 && WeatherMix[(int)EWeather::Rain] > 0.65f))
	{
		Sparks.Add({ Foot, FVector::ZeroVector, 0.32f, 0.32f, 18, 0, FLinearColor(0.70f, 0.85f, 0.90f, 0.56f), DROP });
		ScatterStep(3, 0, 0.31f, 6, FLinearColor(0.66f, 0.78f, 0.83f, 0.70f));
	}
	else
	{
		if (Open(Tile) && WeatherMix[(int)EWeather::Snow] > 0.7f)
			Sparks.Add({ Foot, Forward, 2.1f, 2.1f, 12, 0, FLinearColor(0.22f, 0.19f, 0.16f, 0.35f), PRINT });
		if (F.Speed > 5 && Open(Tile) && WeatherMix[(int)EWeather::Rain] < 0.4f && WeatherMix[(int)EWeather::Snow] < 0.6f)
			ScatterStep(2, 0, 0.28f, 11, FLinearColor(0.54f, 0.48f, 0.34f, 0.38f));
	}
}

bool ARemasterHUD::DrawFieldSpark(const FSpark& P, FVector At, float Cm, float Rest, FLinearColor Ink, int S)
{
	if (P.Kind < LEAF) return false;
	const float X = FMath::GridSnap(At.X, double(S)), Y = FMath::GridSnap(At.Y, double(S));
	if (P.Kind == LEAF)
	{
		const float Side = FMath::Max<float>(S, P.Size * Cm / 2);
		const float Flip = FMath::Sin(Rest * 16 + P.Go.Y);
		DrawRect(Ink, X, Y, 2 * Side, Side); DrawRect(Ink, X + (Flip > 0 ? Side : 0), Y - Side, Side, Side);
	}
	else if (P.Kind == PRINT)
	{
		const FVector Toe = Project(P.At + P.Go.GetSafeNormal() * P.Size);
		DrawRect(Ink, X, Y, S, S); DrawRect(Ink, FMath::GridSnap(Toe.X, double(S)), FMath::GridSnap(Toe.Y, double(S)), S, S);
	}
	else if (P.Kind == RING) // a wave that widens
	{
		const float R = P.Size * Cm * (1 - Rest * 0.85f);
		for (int i = 0; i < 40; i++) { const float A = i * PI / 20; DrawRect(Ink, X + FMath::GridSnap<float>(R * FMath::Cos(A), S), Y + FMath::GridSnap<float>(R * 0.55f * FMath::Sin(A), S), S, S); }
	}
	else if (P.Kind == SHADE) // a bird's, its wings beating
	{
		const float Wing = P.Size * Cm, Lift = FMath::Sin(Rest * 20) * 0.35f; Ink.A = P.Ink.A * FMath::Min(1.f, 4 * FMath::Min(Rest, 1 - Rest));
		for (float D = -Wing; D <= Wing; D += S) { const float K = 1 - FMath::Abs(D) / Wing, Thick = FMath::Max<float>(S, FMath::GridSnap<float>(Wing * (0.16f + 0.40f * K * K), S)); DrawRect(Ink, X + FMath::GridSnap<float>(D, S), Y - FMath::GridSnap<float>(Wing * Lift * (1 - K), S) - Thick / 2, S, Thick); }
	}
	else
	{
		const float R = FMath::Max<float>(S, Cm * P.Size * (1 - Rest) * 2);
		const float Dot = FMath::Max(1.f, S * 0.55f);
		DrawRect(Ink, X - R, Y - Dot, Dot * 2, Dot); DrawRect(Ink, X + R, Y - Dot, Dot * 2, Dot);
		if (Rest > 0.5f) DrawRect(Ink, X, Y - R, Dot, Dot);
	}
	return true;
}

void ARemasterHUD::DrawWeather(const ARemasterGame& G, int S)
{ const TGuardValue<bool> AsIs(bPlain, true);
	if (!G.bOutside && !G.Fight) return;
	const double W = Canvas->SizeX, H = Canvas->SizeY, T = G.WeatherTime;
	const auto Frac = [](double X) { return X - FMath::FloorToDouble(X); };
	const auto Paint = [&](EWeather Kind, int Count, double Down, double Across, FLinearColor Ink) {
		const float Mix = G.WeatherMix[(int)Kind]; if (Mix < 0.004f) return;
		FRandomStream Rand(937 + int(Kind));
		TArray<FCanvasUVTri> Rain; if (Kind == EWeather::Rain) Rain.Reserve(Count);
		for (int i = 0; i < Count; ++i)
		{
			const float Size = Rand.FRandRange(0.40f, 1.20f), Opacity = Rand.FRandRange(0.35f, 1.f);
			const double Phase = Rand.FRand(), Start = Rand.FRand();
			const double Y = Frac(Start + T * Down * Size) * (H + 80) - 40;
			const double X = Frac(Phase + T * Across * Size + (Kind == EWeather::Rain ? 0 : FMath::Sin(T * 1.6 + i) * 0.016)) * (W + 80) - 40;
			FLinearColor C = Ink; C.A *= Mix * Opacity;
			if (Kind == EWeather::Rain)
			{
				const double Length = Size * H * 0.055;
				const float Width = FMath::Max(1.5f, S * Size * 0.7f);
				const FVector2D A(X, Y), B(X + Width, Y), Tip(X - Length * 0.25, Y - Length);
				FCanvasUVTri& Streak = Rain.AddDefaulted_GetRef();
				Streak.V0_Pos = A; Streak.V1_Pos = B; Streak.V2_Pos = Tip;
				Streak.V0_UV = Streak.V1_UV = Streak.V2_UV = FVector2D::ZeroVector;
				Streak.V0_Color = Streak.V1_Color = C; C.A *= 0.33f; Streak.V2_Color = C;
			}
			else
			{
				const double Pixel = FMath::Max(2.f, S * Size * (Kind == EWeather::Snow ? 2 : 1.4f)), XX = FMath::GridSnap(X, Pixel), YY = FMath::GridSnap(Y, Pixel);
				DrawRect(C, XX, YY, Kind == EWeather::Sand ? Pixel * 7 : Pixel, Pixel);
				if (Kind == EWeather::Leaves || Kind == EWeather::Petals) DrawRect(C, XX + Pixel, YY + (FMath::Sin(T * 3 + i) > 0 ? Pixel : -Pixel), Pixel, Pixel);
			}
		}
		if (Rain.Num() && Canvas->DefaultTexture && Canvas->DefaultTexture->GetResource())
		{
			FCanvasTriangleItem Batch(Rain, Canvas->DefaultTexture->GetResource());
			Batch.BlendMode = SE_BLEND_Translucent; Canvas->DrawItem(Batch);
		}
	};
	const auto Veil = [&](EWeather Kind, FLinearColor Ink) { Ink.A *= G.WeatherMix[(int)Kind]; if (Ink.A > 0.002f) DrawRect(Ink, 0, 0, W, H); };
	Veil(EWeather::Sand, FLinearColor(0.50f, 0.33f, 0.15f, 0.30f)); Veil(EWeather::Sun, FLinearColor(1, 0.62f, 0.18f, 0.09f));
	Paint(EWeather::Rain, 300, 1.7, 0.18, FLinearColor(0.75f, 0.84f, 0.90f, 0.62f));
	Paint(EWeather::Sand, 260, 0.05, 1.1, FLinearColor(0.80f, 0.62f, 0.36f, 0.66f));
	Paint(EWeather::Snow, 150, 0.068, 0.025, FLinearColor(0.89f, 0.94f, 1, 0.83f));
	Paint(EWeather::Leaves, 38, 0.038, 0.14, FLinearColor(0.61f, 0.66f, 0.23f, 0.80f));
	Paint(EWeather::Petals, 44, 0.034, 0.10, FLinearColor(0.93f, 0.59f, 0.71f, 0.76f));
}

void ARemasterGame::CheckWeather()
{
	float Mix[(int)EWeather::Count] = {};
	const auto Rain = [&] { return Mix[(int)EWeather::Rain]; };
	const auto Snow = [&] { return Mix[(int)EWeather::Snow]; };
	FadeWeather(Mix, EWeather::Rain, 2.5f);
	const bool Stayed = !FadeWeather(Mix, EWeather::Rain, 0.5f) && Rain() == 1;
	FadeWeather(Mix, EWeather::Snow, 1.25f);
	const bool Mixed = FMath::IsNearlyEqual(Rain(), 0.5f) && FMath::IsNearlyEqual(Snow(), 0.5f);
	FadeWeather(Mix, EWeather::Clear, 2.5f);
	const int Wrong = !Stayed + !Mixed + (Rain() != 0 || Snow() != 0) + (ReadKind(TEXT("PeTaLs"), EWeather::Clear) != EWeather::Petals);
	UE_LOG(LogRemasterWeather, Display, TEXT("weather check: %d wrong"), Wrong);
}
