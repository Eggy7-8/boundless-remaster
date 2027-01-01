// The Center's healing machine: the nurse sets every Ball into its own dish of our model (art/models/rooms_1.py, healer), the machine heals them in the light, its monitor shows each one's HP come back, and the Balls return.
// Measures are centimetres from the machine's foot: X east, Y towards the counter, Z up.
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

UTexture2D* ShinyPicture(const FString& Name, const TCHAR* Folder);

namespace Healing
{
// seconds: the camera comes, the Balls are set down one by one, the light works as long as the jingle plays, the Balls go back
constexpr float COMES = 1.0f, FIRST = 0.75f, STEP = 0.30f, FLIGHT = 0.42f, BREATH = 0.25f, WORKS = 2.9f, BACK = 0.09f, LEAVES = 0.95f;
constexpr int JINGLE = 1300; constexpr float DISH = 99, BALL = 24, PLATE = 98.9f, GLASS = -73;
enum EBall { SHUT, LIT = 3 };
float Part(float T, float From, float To) { return FMath::Clamp((T - From) / (To - From), 0.f, 1.f); }
float Soft(float T, float From, float To) { return FMath::SmoothStep(From, To, T); }
float Rand(int i, int k) { return FMath::Frac(FMath::Abs(FMath::Sin(i * 12.9898f + k * 78.233f)) * 43758.5453f); } // always the same for the same two
FVector Dish(int i) { const float A = PI / 6 + i * PI / 3; return FVector(60 * FMath::Cos(A), -52 * FMath::Sin(A), DISH); }
const int ORDER[] = { 4, 3, 5, 2, 0, 1 }; // from the front middle to the back
const FLinearColor AQUA(0.10f, 0.85f, 0.90f), GREEN(0.16f, 1.f, 0.42f), PALE(0.75f, 1, 0.92f);

struct FShape
{
	TArray<FVector> V, N; TArray<int32> T; TArray<FVector2D> UV; TArray<FColor> C;
	void Quad(const FVector& A, const FVector& B, const FVector& D, const FVector& E, FLinearColor Low, FLinearColor High) // A, B with the one colour, D, E with the other
	{
		const int At = V.Num(); V.Append({ A, B, D, E }); const FColor L = Low.ToFColor(false), H = High.ToFColor(false); C.Append({ L, L, H, H });
		for (int i = 0; i < 4; i++) N.Add(FVector::UpVector); UV.Append({ { 0, 1 }, { 1, 1 }, { 1, 0 }, { 0, 0 } }); T.Append({ At, At + 1, At + 2, At, At + 2, At + 3 });
	}
	void Box(float X, float Z, float W, float H, FLinearColor Ink, float Y = GLASS) { if (W > 0 && H > 0) Quad({ X, Y, Z }, { X + W, Y, Z }, { X + W, Y, Z + H }, { X, Y, Z + H }, Ink, Ink); } // on the monitor
	void Hexagon(float Z, float Out, float In, FLinearColor Outer, FLinearColor Inner, float High = 0) // a flat ring like the plates; High: a wall, its upper edge in the Inner colour
	{
		const auto At = [](int i, float R, float H) { const float A = i * PI / 3; return FVector(R * FMath::Cos(A), R * 0.87f * FMath::Sin(A), H); };
		for (int i = 0; i < 6; i++) Quad(At(i, Out, Z), At(i + 1, Out, Z), At(i + 1, In, Z + High), At(i, In, Z + High), Outer, Inner);
	}
	void Round(const FVector& P, float Out, float In, FLinearColor Outer, FLinearColor Inner)
	{
		const auto At = [&](int i, float R) { const float A = i * PI / 8; return P + FVector(R * FMath::Cos(A), R * FMath::Sin(A), 0); };
		for (int i = 0; i < 16; i++) Quad(At(i, Out), At(i + 1, Out), At(i + 1, In), At(i, In), Outer, Inner);
	}
	void Show(UProceduralMeshComponent* On, int Section) const { On->CreateMeshSection(Section, V, T, N, UV, C, {}, false); }
};

void Shine(ULightComponentBase* L, float To) { if (auto* One = Cast<ULightComponent>(L)) One->SetIntensity(To); else if (auto* Sky = Cast<USkyLightComponent>(L)) Sky->SetIntensity(To); }
FLinearColor Health(float P) { return P > 0.5f ? FLinearColor(0.015f, 0.34f, 0.06f) : P > 0.2f ? FLinearColor(0.50f, 0.24f, 0.01f) : FLinearColor(0.45f, 0.02f, 0.015f); }
}
using namespace Healing;

void ARemasterGame::NoteHurt() // just before a script makes everyone well: the monitor starts from there
{
	HurtAt = GetWorld()->GetTimeSeconds(); Hurt.Reset(); for (const FMon& M : Story.Party) Hurt.Add(float(M.Now) / FMath::Max(1, Dex.Most(M)));
}

void ARemasterGame::EndHealing()
{
	for (const auto& L : HealFx.Lights) if (L.Key.IsValid()) Shine(L.Key.Get(), L.Value);
	if (HealFx.Glow.IsValid()) HealFx.Glow->DestroyComponent();
	if (HealFx.Rig.IsValid()) HealFx.Rig->DestroyComponent();
	if (FFigure* Nurse = Who(HealFx.Nurse)) Pose(*Nurse, false);
	HealFx = FHealFxState();
}

float ARemasterGame::PlayHealFx(int Count, int PersonId)
{
	if (HealFx.bOn) EndHealing();
	for (auto* Part : TInlineComponentArray<UStaticMeshComponent*>(Stage.Get())) if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetName() == TEXT("i1_34")) { HealFx.Machine = Part; break; }
	const bool bLate = Hurt.Num() == Story.Party.Num() && GetWorld()->GetTimeSeconds() - HurtAt < 60; // the script healed them already
	for (int i = 0; i < Story.Party.Num() && HealFx.Members.Num() < 6; i++) if (const FMon& M = Story.Party[i]; !M.IsEgg()) { HealFx.Members.Add(i); HealFx.From.Add(bLate ? Hurt[i] : float(M.Now) / FMath::Max(1, Dex.Most(M))); }
	Hurt.Reset(); if (FFigure* Nurse = Who(PersonId)) { Nurse->Facing = NORTH; Pose(*Nurse, false); HealFx.Nurse = PersonId; }
	if (!HealFx.Machine.IsValid() || !HealFx.Members.Num())
	{
		if (!HealFx.Machine.IsValid()) UE_LOG(LogTemp, Warning, TEXT("no healing machine (i1_34) in zone %d"), Zone);
		HealFx = FHealFxState(); return Speaker->Play(JINGLE, true);
	}
	for (auto* L : TInlineComponentArray<ULightComponentBase*>(Stage.Get())) HealFx.Lights.Add({ L, L->Intensity });
	auto* Rig = NewObject<UProceduralMeshComponent>(Stage); Rig->SetupAttachment(HealFx.Machine.Get()); Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision); Rig->SetCastShadow(false); Rig->RegisterComponent(); HealFx.Rig = Rig;
	const auto Skin = [&](int Section, const TCHAR* Master, UTexture2D* T, float Glow) { auto* M = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/%s.%s"), Master, Master)), Rig); if (T) M->SetTextureParameterValue(TEXT("Tex"), T); M->SetScalarParameterValue(TEXT("Glow"), Glow); Rig->SetMaterial(Section, M); return M; };
	Skin(0, TEXT("M_Opaque"), nullptr, 0.5f); auto* Air = Skin(1, TEXT("M_HD_Clear"), nullptr, 0.55f); Air->SetScalarParameterValue(TEXT("Alpha"), 1); Air->SetScalarParameterValue(TEXT("Vary"), 0); Air->SetScalarParameterValue(TEXT("SnowOn"), 0);
	for (int i = 0; i < HealFx.Members.Num(); i++)
	{
		const FMon& M = Story.Party[HealFx.Members[i]];
		Skin(2 + i, TEXT("M_Cutout"), ShinyPicture(FString::Printf(TEXT("ball%d"), Dex.BallInks.Contains(M.Ball) ? M.Ball : 4), TEXT("balls")), 0.2f);
		Skin(8 + i, TEXT("M_Cutout"), ShinyPicture(FString::Printf(TEXT("mini%d"), M.Face()), TEXT("ui")), 0.5f);
	}
	auto* Lamp = NewObject<UPointLightComponent>(Stage); Lamp->SetupAttachment(HealFx.Machine.Get()); Lamp->SetMobility(EComponentMobility::Movable); Lamp->SetRelativeLocation({ 0, 10, 165 }); Lamp->SetAttenuationRadius(420); Lamp->SetCastShadows(false); Lamp->SetIntensity(0); Lamp->RegisterComponent(); HealFx.Glow = Lamp;
	HealFx.Starts = FIRST + STEP * (HealFx.Members.Num() - 1) + FLIGHT + BREATH; HealFx.Dur = HealFx.Starts + WORKS + BACK * (HealFx.Members.Num() - 1) + FLIGHT + 0.25f; HealFx.bOn = true;
	return HealFx.Dur;
}

void ARemasterGame::TickHealing(float Seconds)
{
	const float Was = HealFx.Time, T = HealFx.Time += Seconds; const auto Past = [&](float At) { return Was < At && T >= At; };
	for (int i = 0; i < HealFx.Members.Num(); i++) if (Past(FIRST + i * STEP + FLIGHT)) Speaker->Play(SE_OUT); // the ROM's own sound for it (overlay 33)
	if (Past(HealFx.Starts)) Speaker->Play(JINGLE, true);
	if (T >= HealFx.Dur) EndHealing();
}

void ARemasterGame::FilmHealing() // after Look() has found the field's own picture, which this leaves and comes back to
{
	auto* Machine = HealFx.Machine.Get(); auto* Rig = HealFx.Rig.Get(); if (!Machine || !Rig) return EndHealing();
	const float T = HealFx.Time, H = T - HealFx.Starts, Away = Soft(T, 0, COMES) * (1 - Soft(T, HealFx.Dur - LEAVES, HealFx.Dur)); const int Num = HealFx.Members.Num();
	const float On = Soft(H, -0.2f, 0.25f) * (1 - Soft(H, WORKS - 0.15f, WORKS + 0.3f)), Done = Soft(H, WORKS - 0.75f, WORKS - 0.6f), Flash = Done * (1 - Soft(H, WORKS - 0.6f, WORKS - 0.05f)), Throb = On * FMath::Square(FMath::Sin(H * PI * 1.75f));
	const FLinearColor Light = FMath::Lerp(AQUA, GREEN, Soft(H, 0.3f, WORKS - 0.6f)); const auto Clear = [](FLinearColor C, float A) { C.A = FMath::Clamp(A, 0.f, 1.f); return C; };

	// the camera: over the counter to the machine, and a slow drift past it
	const FVector O = Machine->GetComponentLocation(), Aim = O + FVector(0, -8, 150), Lens = O + FVector(-215 + 20 * T, 470, 430), Start = Camera->GetComponentLocation();
	const FQuat Facing = FQuat::Slerp(Camera->GetComponentQuat(), (Aim - Lens).Rotation().Quaternion(), Away); Camera->SetWorldLocationAndRotation(FMath::Lerp(Start, Lens, Away), Facing);
	const float HalfTall = FMath::Lerp(FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2)) / Camera->AspectRatio, 0.225f, Away); Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(HalfTall * Camera->AspectRatio)));
	auto& Post = Camera->PostProcessSettings; Post.DepthOfFieldFocalDistance = FMath::Lerp(Post.DepthOfFieldFocalDistance, float((Aim - Lens).Size()), Away); Post.DepthOfFieldSensorWidth = FMath::Lerp(Post.DepthOfFieldSensorWidth, 10.f * Camera->AspectRatio, Away);
	const FVector Right = Facing.GetRightVector(), Up = Facing.GetUpVector(), Near = -Facing.GetForwardVector();

	// the room steps back into the dark while the machine works
	for (const auto& L : HealFx.Lights) if (L.Key.IsValid()) Shine(L.Key.Get(), L.Value * (1 - 0.72f * On));
	HealFx.Glow->SetLightColor(Light); HealFx.Glow->SetIntensity(On * (700 + 700 * Throb) + Flash * 2200);

	// the nurse steps up beside the machine, bends a little for every Ball, and steps back
	FVector Hands(112, 118, 110);
	if (FFigure* Nurse = Who(HealFx.Nurse); Nurse && Nurse->Quad)
	{
		const float There = Soft(T, 0.15f, FIRST) * (1 - Soft(T, HealFx.Dur - 0.5f, HealFx.Dur - 0.05f)); const bool bWalks = There > 0.02f && There < 0.98f; float Bend = 0;
		for (int i = 0; i < Num; i++) { const float U = Part(T, FIRST + i * STEP - 0.12f, FIRST + i * STEP + 0.2f); Bend = FMath::Max(Bend, FMath::Sin(PI * U)); }
		const float Was = Nurse->Moving; const int Steps = Nurse->Steps; Nurse->Moving = bWalks && FMath::Frac(T * 4) < 0.5f ? 0.9f : 0; Nurse->Steps = int(T * 4); Nurse->Facing = T > HealFx.Dur - 0.5f ? SOUTH : NORTH; Pose(*Nurse, false); Nurse->Moving = 0; Pose(*Nurse, false);
		if (bWalks && Nurse->Look && Nurse->Frames >= 12) Nurse->Look->SetScalarParameterValue(TEXT("Frame"), Nurse->Facing * 3 + (FMath::Frac(T * 4) < 0.5f ? 1 + (int(T * 4) & 1) : 0));
		Nurse->Moving = Was; Nurse->Steps = Steps; Nurse->Quad->AddRelativeLocation(FVector(128, -62, 0) * There + FVector(0, -3, -5) * Bend);
	}

	FShape Solid, Air; const float Hex = PLATE + 0.5f;
	// waves of light run out over the plates, a shaft stands on them and two rings of light go over the Balls
	if (On > 0.01f || Flash > 0.01f)
	{
		for (int i = 0; i < 9; i++) { const float R = 8 + i * 7.5f, W = FMath::Pow(0.5f + 0.5f * FMath::Cos(i * 0.9f - H * 11), 3); Air.Hexagon(Hex, R + 7, R, Clear(Light, On * (0.10f + 0.55f * W) + Flash * 0.7f), Clear(Light, On * (0.10f + 0.55f * W) + Flash * 0.7f)); }
		Air.Hexagon(Hex, 50, 50, Clear(Light, On * (0.20f + 0.12f * Throb) + Flash * 0.25f), Clear(Light, 0), 95 + 50 * Flash); Air.Hexagon(Hex, 27, 27, Clear(PALE, On * 0.14f + Flash * 0.25f), Clear(PALE, 0), 75 + 60 * Flash);
		for (int k = 0; k < 2; k++) { const float Z = Hex + 30 + 27 * FMath::Sin(H * 4.2f + k * PI), R = 74 * On; Solid.Hexagon(Z, R, R - 2.2f, PALE, Light); Air.Hexagon(Z, R, R, Clear(Light, 0.5f * On), Clear(Light, 0), 9); Air.Hexagon(Z, R, R, Clear(Light, 0.5f * On), Clear(Light, 0), -9); }
		if (Flash > 0.01f) { const float R = 30 + 190 * (1 - Flash); Air.Hexagon(Hex + 14, R, R - 16, Clear(PALE, Flash), Clear(GREEN, 0)); }
		// small crosses rise, as square as the Pokemon's own pixels
		for (int i = 0; i < 34; i++)
		{
			const float U = FMath::Frac(H * (0.45f + 0.3f * Rand(i, 1)) + Rand(i, 2)), A = 2 * PI * Rand(i, 3) + U, R = 18 + 52 * Rand(i, 4), B = (1.1f + 1.3f * Rand(i, 5)) * On * FMath::Sin(PI * U); if (B < 0.1f) continue;
			const FVector P(R * FMath::Cos(A), R * 0.87f * FMath::Sin(A), Hex + 6 + 125 * U); const FLinearColor C = i % 3 ? Light : PALE;
			for (const FVector2D& S : { FVector2D(3, 1), FVector2D(1, 3) }) Solid.Quad(P - Right * B * S.X - Up * B * S.Y, P + Right * B * S.X - Up * B * S.Y, P + Right * B * S.X + Up * B * S.Y, P - Right * B * S.X + Up * B * S.Y, C, C);
		}
	}

	// the Balls, each of its own kind
	for (int i = 0; i < Num; i++)
	{
		const FVector At = Dish(ORDER[i]); const float Goes = HealFx.Starts + WORKS + i * BACK, In = Part(T, FIRST + i * STEP, FIRST + i * STEP + FLIGHT), Out = Part(T, Goes, Goes + FLIGHT), Since = T - FIRST - i * STEP - FLIGHT; const FVector Sits = At + FVector(0, 0, BALL * 0.46f);
		FVector P = Sits; float Roll = 0, Flat = 1, Size = BALL; int Look_ = SHUT;
		if (In < 1) { P = FMath::Lerp(Hands, Sits, In) + FVector(0, 0, 130 * In * (1 - In)); Roll = -2 * PI * (1 - In); Size *= Soft(In, 0, 0.2f); }
		else if (Out > 0) { P = FMath::Lerp(Sits, Hands, Out) + FVector(0, 0, 130 * Out * (1 - Out)); Roll = 2 * PI * Out; Size *= 1 - Soft(Out, 0.82f, 1); }
		else
		{
			Flat = 1 - 0.22f * FMath::Exp(-11 * Since) * FMath::Cos(26 * Since); P.Z -= BALL * 0.5f * (1 - Flat); // it settles into its dish
			P.Z += On * (1 - Done) * (5 + 2.5f * FMath::Sin(H * 5 + i * 1.05f)); Roll = On * (1 - Done) * 0.16f * FMath::Sin(H * 6 + i * 1.3f); if (On > 0.3f && (Done > 0 || FMath::Frac(H * 1.75f - i * 0.12f) < 0.5f)) Look_ = LIT;
			const float Hop = Part(H, WORKS - 0.62f + i * 0.045f, WORKS - 0.30f + i * 0.045f); P.Z += 62 * Hop * (1 - Hop); // all well: they jump for joy, one after another
		}
		if (In >= 1 && Out <= 0)
		{
			const float Ping = FMath::Exp(-5 * FMath::Max(0.f, Since)), Lit = FMath::Max(0.35f, FMath::Max(Ping, On * (0.6f + 0.4f * Throb))); const FVector Rim = At + FVector(0, 0, 0.6f);
			Air.Round(Rim, 15, 10.5f, Clear(Light, 0), Clear(Light, Lit)); Air.Round(Rim, 10.5f, 7, Clear(Light, Lit), Clear(Light, Lit * 0.4f)); if (Ping > 0.03f) { const float R = 12 + 20 * (1 - Ping); Air.Round(Rim, R, R - 3, Clear(PALE, Ping), Clear(PALE, Ping)); }
		}
		FShape Orb; const float S = FMath::Max(0.01f, Size) * 16 / 18; const FVector X = (Right * FMath::Cos(Roll) + Up * FMath::Sin(Roll)) * S * (2 - Flat), Y = (Up * FMath::Cos(Roll) - Right * FMath::Sin(Roll)) * S * Flat, M = P + Near * 4; const FLinearColor White = FLinearColor::White * (0.55f + 0.10f * On);
		Orb.Quad(M - X - Y, M + X - Y, M + X + Y, M - X + Y, White, White); for (FVector2D& U : Orb.UV) U.X = (U.X + Look_) / 5; Orb.Show(Rig, 2 + i);
	}

	// the monitor: a running heartbeat, and under it everyone's HP come back
	const float Power = Soft(T, 0.5f, 0.85f) * (1 - Soft(T, HealFx.Dur - 0.5f, HealFx.Dur - 0.2f)), Mid = 219, Half = 27 * Power; const FLinearColor Dark(0.004f, 0.035f, 0.045f), Line(0.008f, 0.060f, 0.072f);
	if (Power > 0.01f)
	{
		Solid.Box(-62, Mid - Half, 124, 2 * Half, Dark + Light * (0.05f * On + 0.35f * Flash), GLASS);
		for (int i = 0; i < 9; i++) Solid.Box(-62, Mid - Half + 2 * Half * (i + 0.25f) / 9, 124, Power * 1.4f, Line + Light * (0.04f * On + 0.30f * Flash), GLASS + 0.15f);
	}
	if (Power > 0.95f)
	{
		static constexpr int BEATS[] = { 0, 0, 0, 0, 1, 0, 0, -2, 6, -4, 2, 0, 0, 1, 1, 0, 0, 0, 0, 0 }; const int Cols = 58, Head = int(T * 42) % (Cols + 10); int Last = 0; // the trace is drawn anew from left to right, in steps
		for (int i = 0; i < Cols; i++) { const int V = BEATS[i % 20]; const float Age = (Head - i + Cols + 10) % (Cols + 10) / float(Cols + 10), Low = FMath::Min(V, Last), Tall = FMath::Abs(V - Last) + 1; Solid.Box(-58 + i * 2, 236 + Low * 1.5f, 2, (Tall - 1) * 1.5f + 1.1f, FMath::Lerp(Light * 1.1f + FLinearColor(0.1f, 0.1f, 0.1f), Dark, FMath::Min(1.f, Age * 1.15f)), GLASS + 0.3f); Last = V; }
		const float Wide = 20, X0 = -Wide * Num / 2;
		for (int i = 0; i < Num; i++)
		{
			const float X = X0 + i * Wide, Came = Part(T, FIRST + i * STEP + FLIGHT, FIRST + i * STEP + FLIGHT + 0.12f); FShape Mini; if (Came <= 0) { FShape None; Mini.Box(0, 0, 0.01f, 0.01f, FLinearColor::Black); Mini.Show(Rig, 8 + i); continue; }
			const float Full = Part(H, 0.35f + i * 0.13f, 1.25f + i * 0.13f), Hp = FMath::Lerp(HealFx.From[i], 1.f, 1 - FMath::Square(1 - Full)), Blink = Full >= 1 ? FMath::Exp(-5 * (H - 1.25f - i * 0.13f)) : 0; const int Frame = Hp > 0.02f && FMath::Frac(T * (Full >= 1 ? 3.f : 1.3f)) >= 0.5f;
			const float Tall = 17 * Came; Mini.Box(X + 1.5f, 203 + (Full >= 1 ? 1.6f * FMath::Abs(FMath::Sin((H + i * 0.1f) * 8)) * On : 0), 17, Tall, FLinearColor::White * (Hp > 0.02f ? 0.95f : 0.35f), GLASS + 0.6f); for (FVector2D& U : Mini.UV) U = FVector2D(0.14 + 0.72 * U.X, (0.26 + 0.72 * U.Y + Frame) / 2); Mini.Show(Rig, 8 + i);
			Solid.Box(X + 1.5f, 196.5f, 17, 4.6f, PALE * (0.28f + 0.5f * Blink), GLASS + 0.35f); Solid.Box(X + 2.3f, 197.3f, 15.4f, 3, FLinearColor(0.01f, 0.02f, 0.025f), GLASS + 0.5f); Solid.Box(X + 2.3f, 197.3f, 15.4f * Hp, 3, FMath::Lerp(Health(Hp), PALE, Blink), GLASS + 0.65f);
		}
	}
	else for (int i = 0; i < Num; i++) { FShape None; None.Box(0, 0, 0.01f, 0.01f, FLinearColor::Black); None.Show(Rig, 8 + i); }
	if (Solid.V.Num()) Solid.Show(Rig, 0); else Rig->ClearMeshSection(0);
	if (Air.V.Num()) Air.Show(Rig, 1); else Rig->ClearMeshSection(1);
}
