// Catching: the Ball's flight, how it draws the Pokemon in, falls, shakes and shuts or bursts; and the page of a kind that is new in the Pokedex.
#include "RemasterGame.h"
#include "Pokedex.h"
#include "Camera/CameraComponent.h"
#include "Components/LightComponentBase.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

UTexture2D* ShinyPicture(const FString& Name, const TCHAR* Folder);

namespace Catch
{
// seconds of a thrown Ball: it hits, hangs above, opens, shuts, drops, lands, rests; then the shakes, a breath, and what becomes of it
constexpr float HITS = 0.62f, HANGS = 0.90f, OPENS = 0.96f, SHUTS = 1.66f, DROPS = 1.84f, LANDS = 2.14f, RESTS = 2.80f, SHAKE = 0.98f, HOLD = 0.55f, LIGHTS = 0.45f, CM = 3;
enum { SE_CLICK = 1396, SE_KNOCK = 1393, SE_LOGIN = 1372, SE_COUNT = 1389, JINGLE_ENTRY = 1345 };
enum EFace { SHUT, AJAR, OPEN, LIT, DARK };
FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }
float Part(float T, float From, float To) { return FMath::Clamp((T - From) / (To - From), 0.f, 1.f); }
float Ease(float T) { return 1 - FMath::Cube(1 - FMath::Clamp(T, 0.f, 1.f)); }
float Rand(int i, int k) { return FMath::Frac(FMath::Abs(FMath::Sin(i * 12.9898f + k * 78.233f)) * 43758.5453f); } // always the same for the same two
FQuat Rolled(float A) { return FRotationMatrix::MakeFromXZ(FVector(FMath::Cos(A), 0, FMath::Sin(A)), FVector(0, 1, 0)).ToQuat(); }
}
using namespace Catch;

float ARemasterGame::Verdict() const { return RESTS + SHAKE * BallShakes + HOLD; }
bool ARemasterGame::Throwing() const { return BallTime > -1 && (bBallHolds || BallTime < Verdict() + 0.55f); }

void ARemasterGame::DressBall(UStaticMeshComponent* On, int Item) const
{
	UTexture2D* T = ShinyPicture(FString::Printf(TEXT("ball%d"), Dex.BallInks.Contains(Item) ? Item : 4), TEXT("balls")); if (!On || !T) return;
	auto* Look = Cast<UMaterialInstanceDynamic>(On->GetMaterial(0)); if (!Look) Look = On->CreateDynamicMaterialInstance(0);
	Look->SetTextureParameterValue(TEXT("Tex"), T); Look->SetScalarParameterValue(TEXT("Frames"), 5); Look->SetScalarParameterValue(TEXT("Frame"), SHUT); Look->SetScalarParameterValue(TEXT("Glow"), 0.12f);
}

void ARemasterGame::StartCatch(const FShow& S, float Wait, FVector From)
{
	BallTime = -Wait; BallAt = S.Who; BallShakes = S.A; bBallHolds = S.B != 0; BallKind = S.Move ? S.Move : 4; BallFrom = From; BallPull = 0; DressBall(Ball, BallKind);
	if (!Wait) Speaker->Play(SE_THROW);
	if (!Dimmed.Num()) for (auto* L : TInlineComponentArray<ULightComponentBase*>(Stage)) Dimmed.Add({ L, L->Intensity });
	Beat = Verdict() + (bBallHolds ? LIGHTS + 0.1f : 0.85f) + Wait;
}

FVector ARemasterGame::BallPath(float T) const
{
	const auto* Both = Dex.Pictures.Find(Fighters[BallAt].Seen()); const float Tall = Both && Both->Num() ? (*Both)[0].Box.Height() * 5 : 180;
	const FVector Body = Spot(BallAt, FMath::Clamp(Tall * 0.5f, 40.f, 170.f)) + FVector(0, 14, 0), Peak = Spot(BallAt, FMath::Clamp(Tall + 40, 150.f, 235.f)) + FVector(-75, 45, 0), Floor = Spot(BallAt, 9 * CM) + FVector(0, 14, 0);
	if (T < HITS) { const float U = FMath::Max(0.f, T / HITS); return FMath::Lerp(BallFrom, Body, U) + FVector(-42 * FMath::Sin(PI * U), 0, 480 * U * (1 - U)); }
	if (T < DROPS) { const float U = Ease(Part(T, HITS, HANGS)); return FMath::Lerp(Body, Peak, U) + FVector(0, 0, 35 * FMath::Sin(PI * U) + 3 * FMath::Sin(T * 9) * U); }
	const float Fall = Part(T, DROPS, LANDS), One = Part(T, LANDS, LANDS + 0.34f), Two = Part(T, LANDS + 0.34f, LANDS + 0.54f);
	FVector P = FMath::Lerp(Peak, Floor, Fall); P.Z = FMath::Lerp(Peak.Z, Floor.Z, Fall * Fall) + 40 * 4 * One * (1 - One) + 11 * 4 * Two * (1 - Two); return P;
}

void ARemasterGame::Catching(float Seconds)
{
	if (BallTime <= -1) return;
	const float Was = BallTime, V = Verdict(); BallTime += Seconds; const float T = BallTime; const auto Past = [&](float At) { return Was < At && T >= At; };
	FFighter& Its = Fighters[BallAt]; const TPair<FLinearColor, FLinearColor> Inks = Dex.BallInks.FindRef(BallKind); FVector P = BallPath(T); float Angle = 0, Big = 1; int Look = SHUT;
	const auto Burst = [&](int Count, float Pace, float Size, FLinearColor C) { for (int i = 0; i < Count; i++) { const float A = 2 * PI * (i + FMath::FRand() * 0.6f) / Count; Sparks.Add({ P, FVector(FMath::Cos(A), 0, FMath::Sin(A)) * Pace, 0.34f, 0.34f, Size, 0, C, 3 }); } };

	const auto Dust = [&](int Count, float Pace) { for (int i = 0; i < Count; i++) { const float Side = i & 1 ? 1.f : -1.f, Life = FMath::FRandRange(0.35f, 0.6f); Sparks.Add({ Spot(BallAt, 5) + FVector(Side * 22, 20, 0), FVector(Side * Pace * FMath::FRandRange(0.5f, 1.5f), 0, Pace * FMath::FRandRange(0.05f, 0.45f)), Life, Life, FMath::FRandRange(4.f, 9.f), 40, FLinearColor(0.30f, 0.25f, 0.17f), 0 }); } };

	if (T < HITS) Angle = -FMath::Max(0.f, T / HITS) * 6 * PI;
	else if (T < HANGS) Angle = 2 * PI * (1 - Ease(Part(T, HITS, HANGS)));
	else if (T < DROPS) { Look = T < OPENS - 0.03f || T > SHUTS ? SHUT : T < OPENS + 0.03f || T > SHUTS - 0.07f ? AJAR : OPEN; if (Look == OPEN) P += FVector(FMath::Sin(T * 90), 0, FMath::Sin(T * 71)) * 1.6f; }
	else if (T < LANDS) Angle = -0.45f * Part(T, DROPS, LANDS);
	else if (T < RESTS) Angle = -0.45f * FMath::Exp(-4.5f * (T - LANDS)) * FMath::Cos(10 * (T - LANDS)) * (1 - Part(T, RESTS - 0.15f, RESTS));
	else
	{
		const int Shake = FMath::FloorToInt((T - RESTS) / SHAKE); const float Way = (T - RESTS) / SHAKE - Shake, Rock = Part(Way, 0.10f, 0.62f);
		if (Shake < BallShakes && Rock > 0 && Rock < 1) { Angle = (Shake & 1 ? -1 : 1) * (0.62f + 0.12f * Shake) * FMath::Sin(2 * PI * Rock) * FMath::Sin(PI * Rock); Look = LIT; }
		const float A = FMath::Abs(Angle), Sole = 3 * CM; P.X -= FMath::Sign(Angle) * (9 * CM * FMath::Sin(A) + Sole * (1 - FMath::Cos(A))); P.Z += Sole * FMath::Sin(A) - 9 * CM * (1 - FMath::Cos(A)); // it rolls on its edge and does not slide
		if (T < V && Shake >= BallShakes) { if (bBallHolds) Look = FMath::Fmod(V - T, 0.18f) < 0.09f ? LIT : SHUT; else { const float K = Part(T, V - 0.32f, V); Big = 1 + 0.24f * K * K + 0.05f * K * FMath::Sin(T * 80); if (K > 0.45f) Look = AJAR; } }
		if (T >= V && bBallHolds) { Look = T < V + LIGHTS ? DARK : SHUT; Big = 1 + 0.30f * FMath::Exp(-9 * (T - V)) + (T < V + LIGHTS ? 0 : 0.35f * FMath::Exp(-7 * (T - V - LIGHTS))); }
	}

	if (Was < 0 && T >= 0) Speaker->Play(SE_THROW);
	if (Past(HITS)) { Speaker->Play(SE_WEAK); Jolt = 0.4f; Burst(9, 620, 6, FLinearColor(1, 0.95f, 0.7f)); Scatter(P, Inks.Key, 10, 190, 200); }
	if (Past(OPENS)) { Speaker->Play(SE_INTO); Burst(12, 760, 5, FLinearColor(0.8f, 1, 0.97f)); }
	if (Past(SHUTS)) { Speaker->Play(SE_KNOCK); Jolt = 0.3f; Burst(8, 480, 5, Inks.Key); }
	if (Past(LANDS)) { Speaker->Play(SE_KNOCK); Dust(16, 150); Jolt = 0.25f; }
	if (Past(LANDS + 0.34f)) { Speaker->Play(SE_KNOCK, false, 0, 0.6f); Dust(8, 80); }
	for (int i = 0; i < BallShakes; i++) if (Past(RESTS + SHAKE * (i + 0.10f))) { Speaker->Play(SE_SHAKE); Jolt = 0.16f + 0.05f * i; Scatter(Spot(BallAt, 6), FLinearColor(0.34f, 0.28f, 0.19f), 7, 85, 160); }
	if (Past(V))
	{
		if (bBallHolds) { Speaker->Play(SE_CLICK); Jolt = 0.2f; }
		else { Speaker->Play(SE_OUT); Speaker->Cry(Its.Mon.Index); Jolt = 1; Burst(16, 1000, 9, FLinearColor(0.85f, 1, 0.98f)); Scatter(P, Inks.Key, 22, 420, 260); Scatter(P, Inks.Value, 14, 360, 260); Dust(18, 210); }
	}
	if (bBallHolds && Past(V + LIGHTS)) { Burst(18, 820, 6, FLinearColor(1, 0.86f, 0.3f)); Scatter(P, Inks.Key, 26, 330, 60); Scatter(P, Inks.Value, 20, 280, 60); Scatter(P, FLinearColor(1, 0.8f, 0.25f), 20, 230, 40); }

	// the one it is thrown at: turned to light, drawn in; or out again
	float Pale = 0, Size = 1; BallPull = 0; const bool bOut = !bBallHolds && T >= V;
	if (bOut) { const float K = Part(T, V, V + 0.34f); Pale = 1 - Part(T, V + 0.12f, V + 0.6f); Size = Ease(K) * (1 + 0.22f * FMath::Sin(PI * K)); BallPull = FMath::Square(1 - K); }
	else if (T >= OPENS) { const float U = Part(T, OPENS + 0.12f, SHUTS - 0.06f); Pale = Part(T, OPENS, OPENS + 0.12f); Size = 1 - FMath::InterpEaseInOut(0.f, 1.f, U, 1.7f) * 0.97f; BallPull = U * U; if (U >= 1) Size = 0; }
	Its.Size = Its.SizeTo = Size; if (Its.Look) { Its.Look->SetScalarParameterValue(TEXT("Pale"), Pale); Its.Look->SetScalarParameterValue(TEXT("Glow"), 0.45f * Pale); }

	// the place grows dark around it, but not the Ball
	const float Goal = T < OPENS || bOut ? 0.f : T < V + LIGHTS || !bBallHolds ? 0.8f : 0.4f; BallDim = FMath::FInterpConstantTo(BallDim, Goal, Seconds, T < V ? 1.1f : 3);
	for (const auto& L : Dimmed) if (IsValid(L.Key)) L.Key->Intensity = L.Value * (1 - 0.86f * BallDim), L.Key->MarkRenderStateDirty();
	Camera->PostProcessSettings.VignetteIntensity = FMath::Lerp(FieldLook.VignetteIntensity, 1.1f, BallDim);
	auto* Skin = Cast<UMaterialInstanceDynamic>(Ball->GetMaterial(0)); if (Skin) { Skin->SetScalarParameterValue(TEXT("Frame"), Look); Skin->SetScalarParameterValue(TEXT("Glow"), 0.12f + 0.28f * BallDim); }
	const float Side = 32 * CM * Big; if (T >= RESTS) P.Z += 9 * CM * (Big - 1); Ball->SetRelativeTransform(FTransform(Rolled(Angle), P, FVector(Side, Side, 100) / 100)); Ball->SetVisibility(T >= 0 && !bOut);
	if (bOut && T > V + 0.85f) { BallTime = -1; Dimmed.Reset(); }
}

bool ARemasterGame::CatchShot(const FVector& Wide, FVector& To, float& Down, float& Rate, float& Blur, int& Of) const
{
	if (!Throwing()) return false;
	const float T = BallTime, V = Verdict(); if (T < HITS * 0.5f) { To = Wide + FVector(-65, 0, 39); Down = 4; Rate = 9; return true; }
	Of = BallAt; Blur = 9; Down = 5; Rate = 5;
	if (T < DROPS) { To = Spot(BallAt, BallPath(DROPS - 0.01f).Z - Spot(BallAt, 0).Z - 50) + FVector(-35, 640, 0); Down = 2; Rate = 7; }
	else if (T < RESTS) { To = Spot(BallAt, 150) + FVector(-10, 430, 0); Down = 11; Rate = 13; }
	else if (T < V) { const float Far = 385 - 55 * FMath::Min((T - RESTS) / SHAKE, 3.f); To = Spot(BallAt, 26 + 0.27f * Far) + FVector(0, Far, 0); Down = 15; } // over the grass, closer with each shake
	else if (bBallHolds) { To = Spot(BallAt, 104) + FVector(18 * FMath::Sin((T - V) * 0.5f), 330, 0); Down = 15; Rate = 3; }
	else { To = Spot(BallAt, 120) + FVector(-20, 600, 0); Rate = 9; }
	return true;
}

void ARemasterHUD::DrawCatch(const ARemasterGame& G, int S) // over the picture of the place: the Ball's trail, the light it draws in, the stars, and what is said of a catch
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.BallTime, V = G.Verdict(); const TPair<FLinearColor, FLinearColor> Inks = G.Dex.BallInks.FindRef(G.BallKind); const FVector P = G.BallPath(T), At = Project(P);
	const float Cm = FMath::Abs(Project(P + FVector(0, 0, 100)).Y - At.Y) / 100; const auto Snap = [&](float N) { return FMath::GridSnap<float>(N, S); }; const auto Dot = [&](float X, float Y, float Side, FLinearColor C) { Side = FMath::Max<float>(S, Snap(Side)); DrawRect(C, Snap(X - Side / 2), Snap(Y - Side / 2), Side, Side); };
	if (T > 0 && T < HITS + 0.12f) for (int i = 14; i > 1; i--) if (const float Then = T - i * 0.013f; Then > 0 && Then < HITS)
	{
		const FVector Q = Project(G.BallPath(Then)); const float Near = FMath::Abs(Project(G.BallPath(Then) + FVector(0, 0, 100)).Y - Q.Y) / 100; FLinearColor C = i % 4 < 2 ? Inks.Key : Inks.Value; C.A = 0.42f * (1 - i / 15.f);
		Disc(Snap(Q.X), Snap(Q.Y), FMath::Max(1, FMath::RoundToInt(22 * (1 - i / 16.f) * Near / S)), S, C);
	}
	if (T >= OPENS && T < SHUTS)
	{
		const float U = Part(T, OPENS, SHUTS), Fade = FMath::Min(1.f, 4 * (1 - U)) * FMath::Min(1.f, U * 8); const FVector Its = Project(G.Spot(G.BallAt, 70)); const FVector2D From(Its.X, Its.Y), Way(At.X - Its.X, At.Y - Its.Y);
		for (int i = 0; i < 30; i++) { const float K = i / 30.f, Broad = FMath::Lerp(150 * (1 - U), 14.f, FMath::Sqrt(K)) * Cm; const float Yy = Snap(From.Y + Way.Y * K), Tall = Snap(FMath::Abs(Way.Y) / 30) + S; DrawRect(FLinearColor(0.55f, 1, 0.95f, 0.17f * Fade), Snap(From.X + Way.X * K - Broad / 2), Yy, Snap(Broad), Tall); DrawRect(FLinearColor(1, 1, 1, 0.20f * Fade), Snap(From.X + Way.X * K - Broad / 6), Yy, Snap(Broad / 3), Tall); }
		for (int i = 0; i < 46; i++) { const float K = FMath::Square(FMath::Frac(T * 2.1f + Rand(i, 1))), Side = (Rand(i, 2) - 0.5f) * 230 * (1 - K), Up = (Rand(i, 3) - 0.35f) * 170 * (1 - K); Dot(From.X + Way.X * K + Side * Cm, From.Y + Way.Y * K - Up * Cm, (3 + 5 * Rand(i, 4)) * Cm * (1.1f - 0.6f * K), i % 3 ? FLinearColor(0.75f, 1, 0.97f, Fade) : Inks.Key.CopyWithNewOpacity(Fade)); }
		const float Flash = FMath::Exp(-9 * (T - OPENS)); if (Flash > 0.05f) Disc(At.X, At.Y, FMath::RoundToInt((40 + 60 * (1 - Flash)) * Cm / S), S, FLinearColor(1, 1, 1, 0.75f * Flash));
	}
	const auto Ring = [&](float Since, float Far, FLinearColor C) { if (Since < 0 || Since > 0.7f) return; const FVector Q = Project(G.Spot(G.BallAt, 3)); const float K = Ease(Since / 0.7f); C.A = 1 - Since / 0.7f; for (int i = 0; i < 44; i++) { const float A = i * PI / 22; Dot(Q.X + FMath::Cos(A) * Far * K * Cm, Q.Y + FMath::Sin(A) * Far * 0.22f * K * Cm, 5 * Cm, C); } };
	for (int i = 0; i < G.BallShakes; i++) Ring(T - RESTS - SHAKE * (i + 0.16f), 105.f + 20 * i, Inks.Key);
	if (G.bBallHolds)
	{
		Ring(T - V, 90, FLinearColor(1, 0.86f, 0.3f)); Ring(T - V - LIGHTS, 190, FLinearColor(1, 0.86f, 0.3f));
		if (const float N = (T - V) / 0.8f; N >= 0 && N < 1) for (int k = -1; k < 2; k++) // three stars, as ever
		{
			const float X = At.X + k * 62 * Ease(N) * Cm, Y = At.Y - (20 + (k ? 28 : 40) * 4 * N * (1 - N)) * Cm; const int Px = FMath::Max(S, FMath::RoundToInt(2.6f * Cm / S) * S); const float A = FMath::Min(1.f, 5 * (1 - N));
			static const TCHAR* Star[] = { TEXT("....#...."), TEXT("....#...."), TEXT("...###..."), TEXT("#########"), TEXT(".#######."), TEXT("..#####.."), TEXT("..#####.."), TEXT(".###.###."), TEXT(".#.....#.") };
			for (int y = 0; y < 9; y++) for (int x = 0; x < 9; x++) if (Star[y][x] == '#') DrawRect(y < 4 ? FLinearColor(1, 0.95f, 0.55f, A) : FLinearColor(1, 0.68f, 0.10f, A), Snap(X) + (x - 4) * Px, Snap(Y) + (y - 4) * Px, Px, Px);
		}
	}

	// black above and below while it is decided, and one light for each shake
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Black = Ink(TEXT("0A0D10")); const float Bars = Snap(26 * S * Ease(G.BallDim / 0.8f));
	if (Bars > 0) { DrawRect(Black, 0, 0, W, Bars); DrawRect(Aqua, 0, Bars, W, S); DrawRect(Black, 0, H - Bars, W, Bars); DrawRect(Aqua, 0, H - Bars - S, W, S); }
	if (T > LANDS && T < V + LIGHTS && Bars > 0) for (int i = 0; i < 3; i++)
	{
		const float Since = T - RESTS - SHAKE * (i + 0.10f), X = W / 2 + (i - 1) * 24 * S, Y = H - Bars / 2; const bool bOn = i < G.BallShakes && Since > 0, bFails = !G.bBallHolds && T > V;
		Disc(X, Y, 6, S, bOn && !bFails ? Aqua : Ink(TEXT("1D6264"))); Disc(X, Y, 4, S, bOn && !bFails ? FMath::Lerp(Aqua, FLinearColor::White, FMath::Exp(-4 * Since)) : Black);
	}
	if (!G.bGotcha || G.OnShow != EScreen::None) return;
	const float Age = T - V - LIGHTS - 0.1f, In = Ease(Age / 0.35f), Late = Ease((Age - 0.12f) / 0.35f); const FMon& M = G.Fight->Wild; const int Two = 2 * S; FString Top = G.Dex.Said[TEXT("caught")][0].Replace(TEXT("{w0}"), *G.Dex.Name(M)), Low; if (!Top.Split(TEXT("\n"), &Top, &Low)) Low.Empty();
	const float Long = (Wide(Low) * 2 + 118) * S, X = FMath::RoundToFloat((W - Long) / 2 - (1 - In) * W), Y = FMath::RoundToFloat(H * 0.68f);
	Slant(X + 3 * S, Y + 4 * S, Long, 50, S, 18, FLinearColor(0, 0, 0, 0.5f)); Slant(X, Y, Long, 50, S, 18, Ink(TEXT("10161A"), 0.97f)); DrawRect(Aqua, X, Y + 50 * S, Long, 2 * S); DrawRect(Aqua, X + 18 * S, Y - S, Long, S);
	const float Tag = FMath::RoundToFloat(X + 80 * S + (1 - Late) * W); Slant(Tag, Y - 13 * S, (Wide(Top) + 28) * S, 20, S, 7, Ink(TEXT("2A918F"))); Write(Top, Tag + 15 * S, Y - 11 * S, S, 99, 1, true);
	Disc(X + 46 * S, Y + 25 * S, 31, S, Aqua); Disc(X + 46 * S, Y + 25 * S, 29, S, Ink(TEXT("10161A"))); Picture(FString::Printf(TEXT("ball%d"), G.BallKind), TEXT("balls"), FIntRect(0, 0, 32, 32), X + 46 * S - 32 * S, Y + 25 * S - 32 * S, Two);
	Write(Low, X + 90 * S, Y + 13 * S, Two, 99, 1, true);
}

// ---- a kind that is new: read in as a shadow, then known ----

namespace Entry { constexpr float READS = 0.55f, KNOWN = 1.95f, WORDS = 2.55f, STAMP = 3.35f, DONE = 3.9f; } // seconds

void ARemasterGame::OpenRegister(int Index) { NewKind = Index; NewAge = 0; Turn(EScreen::NewEntry); Speaker->Play(SE_OPEN); }

void ARemasterGame::Registering(float Seconds)
{
	const float Was = NewAge; NewAge += Seconds; const auto Past = [&](float At) { return Was < At && NewAge >= At; };
	if (NewAge > 0.4f && (Confirm() || Cancel())) { if (NewAge > Entry::DONE) { Speaker->Play(SE_YES); OnShow = EScreen::None; return; } if (Was < Entry::KNOWN) { Speaker->Cry(NewKind); Speaker->Play(JINGLE_ENTRY, true); } if (Was < Entry::STAMP) Speaker->Play(SE_STAMP); NewAge = Entry::DONE; return; } // the first press shows all of it
	if (Past(Entry::READS)) { Speaker->Play(SE_LOGIN); Speaker->Play(SE_COUNT, false, Entry::KNOWN - Entry::READS); }
	if (Past(Entry::KNOWN)) { Speaker->Cry(NewKind); Speaker->Play(JINGLE_ENTRY, true); }
	if (Past(Entry::STAMP)) Speaker->Play(SE_STAMP);
}

void ARemasterHUD::DrawRegister(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float T = G.NewAge, W = Canvas->SizeX, H = Canvas->SizeY; const auto X = [&](float N) { return X0 + FMath::RoundToFloat(N) * S; }; const auto Y = [&](float N) { return Y0 + FMath::RoundToFloat(N) * S; };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lights = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")); const FPokedex& B = *G.Zukan; const FPokedex::FEntry& E = B.Entries[G.NewKind]; const FKind& K = G.Dex.Kinds[G.NewKind];
	const float Shuts = Ease(T / 0.32f); if (Shuts < 1) // two black leaves close over the battle
	{
		const int Lines = FMath::CeilToInt(H / S); for (int i = 0; i < Lines; i++) { const float Lean = (Lines / 2 - i) * 0.35f * S, Edge = (W / 2 + 60 * S) * Shuts; DrawRect(Ink(TEXT("0A0D10")), 0, i * S, FMath::Max(0.f, Edge + Lean), S); DrawRect(Aqua, Edge + Lean, i * S, 3 * S, S); DrawRect(Ink(TEXT("0A0D10")), W - Edge + Lean, i * S, W, S); DrawRect(Aqua, W - Edge + Lean - 3 * S, i * S, 3 * S, S); }
		return;
	}
	const bool bKnown = T >= Entry::KNOWN; const int List = B.Lists[0].Contains(E.Of) ? 0 : 1, Place = B.Lists[List].Find(E.Of); const float Scan = Part(T, Entry::READS, Entry::KNOWN), Glow = bKnown ? FMath::Exp(-5 * (T - Entry::KNOWN)) : 0;
	DrawTech(S, X0, Y0, DO_DEX, G.DexWord(List ? TEXT("national") : TEXT("unova")), T > Entry::DONE ? G.Named(TEXT("{btn:A} Go on")) : FString());

	// the window with the Pokemon: a shadow before a light, till the line has gone over it
	for (int i = 0; i < 200; i++) { const float Long = (188 - i / 8) * S; DrawRect(Ink(TEXT("12181C")), X(8), Y(36 + i), Long, S); DrawRect(Deep, X(8) + Long, Y(36 + i), 2 * S, S); } DrawRect(Aqua, X(8), Y(36), 3 * S, 200 * S);
	const float Cx = 96, Cy = 124; for (int r = 5; r > 0; r--) Disc(X(Cx), Y(Cy), 15 * r + (bKnown ? 4 : 0), S, FMath::Lerp(Ink(TEXT("12181C")), Ink(TEXT("5CCFC9")), (6 - r) * (bKnown ? 0.035f : 0.085f + 0.015f * FMath::Sin(T * 9))));
	for (int i = 0; i < 48; i++) { const float A = i * PI / 24 + T * (bKnown ? 0.2f : 1.6f); const int Side = i % 4 ? 2 : 5; DrawRect(Aqua.CopyWithNewOpacity(i % 4 ? 0.35f : 0.9f), X(Cx + 82 * FMath::Cos(A)), Y(Cy + 82 * FMath::Sin(A)), Side * S, Side * S); }
	if (const auto* Both = G.Dex.Pictures.Find(G.NewKind); Both && Both->Num())
	{
		const FDex::FPicture& Q = (*Both)[0]; const bool bShiny = G.Fight && G.Fight->Wild.bShiny && G.Fight->Wild.Index == G.NewKind; const int F = bKnown ? Q.At((T - Entry::KNOWN) * 60) : 0; int Big = S * 3; while (Big > 1 && (Q.Box.Height() * Big > 150 * S || Q.Box.Width() * Big > 160 * S)) Big--;
		const float Left = FMath::RoundToFloat(X(Cx) - (Q.Box.Min.X + Q.Box.Max.X) / 2.f * Big), Top = Y(Cy) + FMath::RoundToFloat(Q.Box.Height() * Big / 2.f) + 6 * S - Q.Box.Max.Y * Big; const FString Name = FString::Printf(TEXT("%df"), G.NewKind); const TCHAR* Folder = bShiny ? TEXT("shiny") : TEXT("mons");
		const int Line = bKnown ? 0 : Q.Box.Max.Y - FMath::RoundToInt(Q.Box.Height() * Scan); const FIntPoint At(F * Q.Size.X, 0);
		if (Line > 0) Picture(Name, Folder, FIntRect(0, 0, Q.Size.X, Line) + At, Left, Top, Big, 0);
		if (Line < Q.Size.Y) Picture(Name, Folder, FIntRect(0, Line, Q.Size.X, Q.Size.Y) + At, Left, Top + Line * Big, Big, bKnown ? 1 : 0.45f);
		if (Scan > 0 && !bKnown) { const float Ly = Top + Line * Big; for (int i = 0; i < 12; i++) DrawRect(Aqua.CopyWithNewOpacity(0.24f - i * 0.02f), X(12), Ly + i * S, 168 * S, S); DrawRect(FLinearColor(0.85f, 1, 0.98f), X(12), Ly - S, 168 * S, 2 * S); }
	}
	if (Glow > 0.02f) DrawRect(FLinearColor(0.85f, 1, 0.98f, Glow), X(11), Y(36), 170 * S, 200 * S);

	const float Px = 208; const FString Number = FString::Printf(TEXT("No. %03d"), bKnown ? B.Number(List, Place) : int(T * 997) % 1000);
	if (!bKnown) // it still reads
	{
		const int Done = FMath::RoundToInt(Scan * 100); Write(Number, X(Px + 14), Y(60), 2 * S, 99, 0.8f, true); const FString Per = FString::Printf(TEXT("%d%%"), Done); Write(Per, X(462 - Wide(Per)), Y(154), S, 99, 1, true);
		DrawRect(Sheet, X(Px), Y(174), 254 * S, 8 * S); DrawRect(Aqua, X(Px), Y(174), 254 * Scan * S, 8 * S); for (int i = 1; i < 32; i++) DrawRect(Ink(TEXT("0A0D10")), X(Px + i * 8 - 1), Y(174), S, 8 * S);
		for (int i = 0; i < 6; i++) for (int k = 0; k < 28; k++) if (Rand(int(T * 14) * 7 + i, k) < 0.55f * Scan + 0.1f) DrawRect(Aqua.CopyWithNewOpacity(0.18f + 0.35f * Rand(i, k)), X(Px + k * 9), Y(100 + i * 8), 6 * S, 4 * S);
		return;
	}
	const float Name = Ease((T - Entry::KNOWN) / 0.28f), Kind = Ease((T - Entry::KNOWN - 0.15f) / 0.28f), Size = Ease((T - Entry::KNOWN - 0.32f) / 0.28f), Text = Ease((T - Entry::WORDS + 0.1f) / 0.25f), Foot = Ease((T - Entry::STAMP + 0.45f) / 0.28f); const auto Away = [&](float In) { return In > 0 ? Px + FMath::RoundToFloat((1 - In) * 90) : 9999.f; };
	Slant(X(Away(Name) + 3), Y(38), 252 * S, 38, S, 14, FLinearColor(0, 0, 0, 0.5f)); Slant(X(Away(Name)), Y(35), 252 * S, 38, S, 14, FMath::Lerp(Lights, FLinearColor::White, Glow)); DrawRect(Aqua, X(Away(Name)), Y(73), 252 * S, 2 * S);
	Write(K.Name, X(Away(Name) + 20), Y(38), 2 * S, 99, 1, true); Write(Number, X(Away(Name) + 246 - Wide(Number)), Y(54), S, 99, 0.85f, true);
	{ const FString Tag = TEXT("NEW"); const float At = Away(Kind) + 214; if (FMath::Frac(T * 1.6f) < 0.75f) { Slant(X(At), Y(79), (Wide(Tag) + 16) * S, 17, S, 6, Ink(TEXT("C8283C"))); Write(Tag, X(At + 9), Y(80), S, 99, 1, true); } }
	Write(E.Kind, X(Away(Kind) + 6), Y(80), S, 99, 1, true); for (int i = 0; i < (K.Types[0] == K.Types[1] ? 1 : 2); i++) { Icon(K.Types[i], X(Away(Kind) + 6 + i * 76), Y(98), S); Write(G.Dex.Types[K.Types[i]], X(Away(Kind) + 26 + i * 76), Y(99), S, 99, 1, true); }
	for (int i = 0; i < 2; i++) { const float At = Away(Size) + i * 126; Slant(X(At), Y(118), 120 * S, 20, S, 7, Sheet); DrawRect(Deep, X(At), Y(138), 120 * S, S); Write(G.DexWord(i ? TEXT("wt") : TEXT("ht")), X(At + 13), Y(120), S, 99, 0.7f, true); const FString& N = i ? E.Weight : E.Height; Write(N, X(At + 113 - Wide(N)), Y(120), S, 99, 1, true); }
	Shape(X(Away(Text)), Y(145), 254, 62, S, FIntVector4(0, 10, 0, 10), Sheet); DrawRect(Aqua, X(Away(Text)), Y(145), 3 * S, 52 * S);
	int Letters = FMath::Max(0, FMath::FloorToInt((T - Entry::WORDS) * 170)); const TArray<FString> Lines = Fold(E.Said, 236); for (int i = 0; i < Lines.Num() && i < 3; i++) { Write(Lines[i].Left(Letters), X(Away(Text) + 12), Y(149 + i * 18), S, 999, 1, true); Letters = FMath::Max(0, Letters - Lines[i].Len()); }

	// how many are now caught, and the Ball that did it as the stamp
	const FIntPoint Sum = G.DexTotals(List); const bool bStamped = T >= Entry::STAMP; const int Have = Sum.Y - !bStamped, All = B.Lists[List].Num(); const FString Count = FString::Printf(TEXT("%d / %d"), Have, All); const float Hit = bStamped ? FMath::Exp(-7 * (T - Entry::STAMP)) : 0, At = Away(Foot);
	Slant(X(At), Y(212), 254 * S, 18, S, 6, Sheet); Write(G.DexWord(TEXT("caught")), X(At + 13), Y(213), S, 99, 0.8f, true); Write(Count, X(At + 246 - Wide(Count)), Y(213), S, 99, 1, true); DrawRect(Deep, X(At), Y(231), 254 * S, 4 * S); DrawRect(FMath::Lerp(Aqua, FLinearColor::White, Hit), X(At), Y(231), FMath::Max(1.f, 254.f * Have / FMath::Max(1, All)) * S, 4 * S);
	if (const float Drop = Part(T, Entry::STAMP - 0.16f, Entry::STAMP); Drop > 0)
	{
		const float Sx = 156, Sy = 208, Side = 64 * (1 + 2.2f * (1 - Drop) + 0.18f * Hit) * S; const int Item = G.Fight ? G.Fight->Wild.Ball : 4;
		if (bStamped) { Disc(X(Sx), Y(Sy), 25, S, FMath::Lerp(Aqua, FLinearColor::White, Hit)); Disc(X(Sx), Y(Sy), 22, S, Ink(TEXT("0A0D10"))); for (int i = 0; Hit > 0.04f && i < 16; i++) { const float A = i * PI / 8, Far = 26 + 34 * (1 - Hit); DrawRect(FLinearColor(0.8f, 1, 0.98f, Hit), X(Sx + Far * FMath::Cos(A)), Y(Sy + Far * FMath::Sin(A)), 3 * S, 3 * S); } }
		if (UTexture2D* Tex = Art(*FString::Printf(TEXT("ball%d"), Item), TEXT("balls"))) DrawTexture(Tex, X(Sx) - Side / 2, Y(Sy) - Side / 2, Side, Side, 0, 0, 0.2f, 1, FLinearColor(1, 1, 1, Drop));
	}
}
