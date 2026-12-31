// A new game's beginning: Professor Juniper in her laboratory with Black 2's own words and pictures, staged after Gamma Emerald (notes/video). Its art: convert/opening.py.
#include "Staging.h"
#include "RemasterGame.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterStaging, Log, All);

// ---- what both scenes use ----

void FStaging::Look(float Seconds)
{
	const FShot To = Shot(); const float K = bCut ? 1 : 1 - FMath::Exp(-Rate * Seconds); bCut = false;
	Lens = { FMath::Lerp(Lens.At, To.At, K), FMath::Lerp(Lens.Down, To.Down, K), FMath::Lerp(Lens.Sharp, To.Sharp, K), FMath::Lerp(Lens.Blur, To.Blur, K) }; G.Frame(Lens.At, Lens.Down, Lens.Sharp, Lens.Blur);
}

bool FStaging::Read()
{
	FString Text; if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("../extracted/game/opening.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data)) return true;
	UE_LOG(LogRemasterStaging, Error, TEXT("extracted/game/opening.json is missing or broken: run convert/opening.py")); return false;
}

TArray<FString> FStaging::Said(const TCHAR* Key) const { TArray<FString> R; Data->GetObjectField(TEXT("say"))->TryGetStringArrayField(Key, R); for (FString& P : R) P.ReplaceInline(TEXT("{w0}"), *G.Story.Name); return R; }

void FStaging::Stand(UStaticMeshComponent* C, FVector2D Pixels, float Cm, FVector Feet, float Tilt) const
{
	C->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(FMath::Cos(Tilt), 0, FMath::Sin(Tilt)), FVector(0, 1, 0)).ToQuat(), Feet + FVector(0, 0, Pixels.Y * Cm / 2), FVector(Pixels.X * Cm, Pixels.Y * Cm, 100) / 100)); C->SetVisibility(Cm > 0.01f);
}

void FStaging::Flash(FVector At, float Size)
{
	for (int i = 0; i < 38; i++) { const float A = FMath::FRandRange(0.f, 2 * PI), Life = FMath::FRandRange(0.5f, 1.2f); G.Sparks.Add({ At, FVector(FMath::Cos(A), 0.2f, FMath::Sin(A)) * Size * FMath::FRandRange(60.f, 260.f), Life, Life, Size * FMath::FRandRange(1.5f, 5.f), Size * 60, i % 3 ? FLinearColor(0.7f, 0.88f, 1) : FLinearColor(1, 1, 1), 0 }); }
	for (int i = 0; i < 11; i++) { const float A = 2 * PI * (i + FMath::FRand() * 0.6f) / 11; G.Sparks.Add({ At, FVector(FMath::Cos(A), 0, FMath::Sin(A)) * Size * 520, 0.4f, 0.4f, 3, 0, FLinearColor(0.85f, 0.95f, 1), 2 }); }
}

void FStaging::Dust(FVector At, float Size)
{
	for (int i = 0; i < 14; i++) { const float A = 2 * PI * (i + FMath::FRand()) / 14, Life = FMath::FRandRange(0.35f, 0.65f); const FVector Out(FMath::Cos(A), FMath::Sin(A) * 0.4f, 0); G.Sparks.Add({ At + Out * Size * 18 + FVector(0, 6, 0), Out * Size * 130 + FVector(0, 0, 16 * Size), Life, Life, Size * FMath::FRandRange(3.f, 7.f), 0, FLinearColor(0.93f, 0.92f, 0.86f), 1 }); }
}

// ---- the board for names ----

static const TCHAR* KEYS[] = { TEXT("ABCDEFGHIJ"), TEXT("KLMNOPQRST"), TEXT("UVWXYZ-.' "), TEXT("abcdefghij"), TEXT("klmnopqrst"), TEXT("uvwxyz!?, "), TEXT("0123456789") };

bool FNameBoard::Type(ARemasterGame& G)
{
	const auto Add = [&](TCHAR L) { if (Typed.Len() < Longest && G.Font.Contains(L) && (L != ' ' || Typed.Len())) { Typed.AppendChar(L); G.Speaker->Play(SE_MOVE); } }; const bool bShift = G.Down(TEXT("LeftShift"), TEXT("RightShift"));
	const auto Letter = [&](const FString& Key, TCHAR L) { if (G.Pressed(*Key, NAME_None)) { Add(L); Down = LINES; Across = 9; } };
	for (TCHAR L = 'A'; L <= 'Z'; L++) Letter(FString::Chr(L), bShift || !Typed.Len() ? L : TCHAR(L + 32));
	const TCHAR* Digits[] = { TEXT("Zero"), TEXT("One"), TEXT("Two"), TEXT("Three"), TEXT("Four"), TEXT("Five"), TEXT("Six"), TEXT("Seven"), TEXT("Eight"), TEXT("Nine") }; for (int i = 0; i < 10; i++) Letter(Digits[i], '0' + i);
	Letter(TEXT("SpaceBar"), ' ');
	const int WasAcross = Across, WasDown = Down;
	if (G.Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) Down = (Down + LINES) % (LINES + 1); if (G.Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) Down = (Down + 1) % (LINES + 1);
	const int Way = G.Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right")) - G.Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left")); if (Way) Across = Down == LINES ? (Across < 5 ? 9 : 0) : (Across + Way + 10) % 10;
	if (Across != WasAcross || Down != WasDown) G.Speaker->Play(SE_MOVE);
	const bool bLow = G.Pressed(TEXT("Gamepad_FaceButton_Bottom"), NAME_None), bSide = G.Pressed(TEXT("Gamepad_FaceButton_Right"), NAME_None), bPress = (G.bPlayStationLayout ? bLow : bSide) || G.Pressed(TEXT("Enter"), NAME_None);
	const auto Shorten = [&] { if (Typed.Len()) { Typed.LeftChopInline(1); G.Speaker->Play(SE_NO); } };
	if ((G.bPlayStationLayout ? bSide : bLow) || G.Pressed(TEXT("BackSpace"), NAME_None)) Shorten();
	if (bPress && Down < LINES) Add(KEYS[Down][Across]); else if (bPress && Across < 5) Shorten();
	if (G.Pressed(TEXT("Gamepad_Special_Right"), NAME_None)) { Down = LINES; Across = 9; }
	if (!bPress || Down < LINES || Across < 5) return false;
	Typed.TrimEndInline(); if (bNeeded && !Typed.Len()) { G.Speaker->Play(SE_BUMP); return false; }
	G.Speaker->Play(SE_YES); return true;
}

void FNameBoard::Draw(ARemasterHUD& On, int S, float X, float Y, const FString& Title, float Clock, float A) const
{
	const FLinearColor Aqua(0.10f, 0.62f, 0.78f, A), Black1(0.006f, 0.008f, 0.012f, 0.86f * A), Key(0.030f, 0.036f, 0.050f, A); constexpr int Pw = 232, Ph = 218; const int Pitch = FMath::Min(22, 210 / Longest);
	On.Panel(X, Y, Pw, Ph, S, FIntVector4(3, 12, 3, 12), Black1, Aqua); On.Write(Title, X + 14 * S, Y + 9 * S, S, 99, A, true); On.DrawRect(Aqua, X + 12 * S, Y + 26 * S, (Pw - 24) * S, S);
	for (int i = 0; i < Longest; i++)
	{
		const float Lx = X + (118 - Longest * Pitch / 2 + i * Pitch) * S; const bool bNow = i == FMath::Min(Typed.Len(), Longest - 1); On.DrawRect(bNow ? Aqua : FLinearColor(0.25f, 0.28f, 0.33f, A), Lx, Y + 52 * S, 18 * S, 2 * S);
		if (i < Typed.Len()) { const FString L = FString::Chr(Typed[i]); On.Write(L, Lx + (9 - On.Wide(L) / 2) * S, Y + 35 * S, S, 1, A, true); }
		else if (bNow && FMath::Frac(Clock * 1.6f) < 0.6f) On.DrawRect(Aqua, Lx + 8 * S, Y + 36 * S, S, 13 * S);
	}
	for (int y = 0; y <= LINES; y++) for (int x = 0; x < (y < LINES ? 10 : 2); x++)
	{
		const bool bWide = y == LINES, bOn = y == Down && (bWide ? x == (Across >= 5) : x == Across); const int Kw = bWide ? 101 : 19; const float Kx = X + (12 + x * (bWide ? 107 : 21)) * S, Ky = Y + (61 + y * 18 + (bWide ? 3 : 0)) * S;
		const FString L = bWide ? (x ? TEXT("OK") : TEXT("BACK")) : KEYS[y][x] == ' ' ? TEXT("_") : FString::Chr(KEYS[y][x]); On.Shape(Kx, Ky, Kw, 16, S, FIntVector4(1, 4, 1, 4), bOn ? Aqua : Key); On.Write(L, Kx + (Kw - On.Wide(L)) / 2 * S, Ky + S, S, 9, A, true);
	}
}

// ---- the opening ----

namespace
{
const FVector PROFESSOR(440, 800, 0), GUEST(545, 850, 0), PLAYER(625, 805, 0); // on the laboratory's floor, in cm: x to the right, y towards us
constexpr float HERS = 1.32f, ITS = 0.95f, HIS = 0.70f;     // cm to a pixel of each picture
constexpr float FLIGHT = 0.55f, DROP = 0.3f;
enum { DARK, HELLO, NAME, TOSS, POKEMON, RESEARCH, YOU, ENTER, ASK, TYPE, RIGHT, WONDERFUL, ENTRUST, LEAVE };
}

struct FOpening : FStaging
{
	FDex::FPicture Hers, Its; int Kind = 0; FVector2D Ball, His; float HisCm = HIS; UStaticMeshComponent *Juniper = nullptr, *Guest = nullptr, *Nate = nullptr, *Thrown = nullptr; UMaterialInstanceDynamic *JuniperLook = nullptr, *GuestLook = nullptr;
	FNameBoard Name; float Board = 0, Came = -1, Walked = 0, Black = 1; bool bTossed = false; // Came: seconds since the Pokemon left its Ball

	FOpening(ARemasterGame& Game) : FStaging(Game) {}

	static FDex::FPicture Picture(const FObj& O)
	{
		FDex::FPicture Q; const auto N = [&](const TCHAR* Key, int i) { return (int)O->GetArrayField(Key)[i]->AsNumber(); }; Q.Size = { N(TEXT("size"), 0), N(TEXT("size"), 1) }; Q.Box = FIntRect(N(TEXT("box"), 0), N(TEXT("box"), 1), N(TEXT("box"), 2), N(TEXT("box"), 3)); Q.Frames = O->GetIntegerField(TEXT("frames")); Q.Long = 0;
		for (int i = 0; i < O->GetArrayField(TEXT("steps")).Num(); i += 2) { Q.Steps.Add({ N(TEXT("steps"), i), N(TEXT("steps"), i + 1) }); Q.Long += N(TEXT("steps"), i + 1); } return Q;
	}

	bool Begin()
	{
		if (!Read()) return false;
		if (G.Stage) G.Stage->Destroy(); G.Lamps.Reset(); G.Sparks.Reset(); G.Build(Data->GetObjectField(TEXT("room")));
		const auto Figure = [&](const FString& Name, int Frames, UMaterialInstanceDynamic*& Look) { UStaticMeshComponent* C = G.Figure(Name); Look = C->CreateDynamicMaterialInstance(0); Look->SetScalarParameterValue(TEXT("Frames"), Frames); return C; }; UMaterialInstanceDynamic* None;
		const FObj J = Data->GetObjectField(TEXT("juniper")), P = Data->GetObjectField(TEXT("shown")); Hers = Picture(J); Its = Picture(P); Kind = P->GetIntegerField(TEXT("kind")); const auto& B = J->GetArrayField(TEXT("ball")); Ball = FVector2D(B[0]->AsNumber(), B[1]->AsNumber()); const auto& H = Data->GetArrayField(TEXT("player")); His = FVector2D(H[0]->AsNumber(), H[1]->AsNumber());
		Juniper = Figure(TEXT("juniper"), Hers.Frames, JuniperLook); Guest = Figure(FString::Printf(TEXT("%df"), Kind), Its.Frames, GuestLook); Nate = Figure(TEXT("player"), 1, None);
		if (G.Avatar > 0 && G.Avatars.IsValidIndex(G.Avatar)) if (UTexture2D* T = ShinyPicture(TEXT("front ") + G.Avatars[G.Avatar], TEXT("title"))) { None->SetTextureParameterValue(TEXT("Tex"), T); HisCm = HIS * His.Y / T->GetSizeY(); His = FVector2D(T->GetSizeX(), T->GetSizeY()); } // the one chosen
		Thrown = G.Figure(TEXT("ball")); Lights();
		Name.Typed = G.Story.Name; G.Speaker->Music(1008); return true;
	}

	void Lights() // the sun through a window that is not seen, dim light everywhere, the tank's glow
	{
		const auto Part = [&](USceneComponent* C) { C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(G.Stage->GetRootComponent()); };
		const auto Beam = [&](FRotator Way, float Power, FLinearColor Ink, bool bShadows) { auto* L = NewObject<UDirectionalLightComponent>(G.Stage); Part(L); L->SetRelativeRotation(Way); L->SetIntensity(Power); L->SetLightColor(Ink); L->SetCastShadows(bShadows); L->LightSourceAngle = 0.6f; L->DynamicShadowDistanceMovableLight = 4000; L->RegisterComponent(); return L; };
		const FRotator Way(-43, -148, 0); auto* Sun = Beam(Way, 4.4f, FLinearColor(1, 0.86f, 0.62f), true); Sun->SetVolumetricScatteringIntensity(2.2f); Beam(FRotator(-55, -80, 0), 1.0f, FLinearColor(0.62f, 0.74f, 1), false);
		const FVector Middle = PROFESSOR + FVector(40, 20, 60) - Way.Vector() * 700; const FQuat Turned = FRotationMatrix::MakeFromZY(Way.Vector(), FVector::UpVector).ToQuat(); // the window: what is dark around two rows of panes
		const auto Shade = [&](float X, float Y, float W, float H) { UStaticMeshComponent* C = G.Figure(FString()); C->SetRelativeTransform(FTransform(Turned, Middle + Turned.RotateVector(FVector(X, Y, 0)), FVector(W, H, 100) / 100)); C->SetVisibility(true); C->SetHiddenInGame(true); C->SetCastHiddenShadow(true); };
		Shade(-1130, 0, 2000, 4000); Shade(1130, 0, 2000, 4000); Shade(0, 1110, 300, 2000); Shade(0, -1110, 300, 2000); Shade(0, 0, 14, 230); Shade(0, 0, 270, 12);
		const struct { FVector At; float Power, Reach; FLinearColor Ink; } Glows[] = { { FVector(400, 420, 150), 1500, 420, FLinearColor(0.2f, 0.85f, 1) }, { FVector(560, 1050, 260), 1100, 900, FLinearColor(1, 0.9f, 0.78f) } };
		for (const auto& L : Glows) { auto* P = NewObject<UPointLightComponent>(G.Stage); Part(P); P->SetRelativeLocation(L.At); P->SetIntensityUnits(ELightUnits::Unitless); P->SetIntensity(L.Power); P->SetAttenuationRadius(L.Reach); P->SetLightColor(L.Ink); P->SetCastShadows(false); P->RegisterComponent(); }
		auto* Fog = NewObject<UExponentialHeightFogComponent>(G.Stage); Part(Fog); Fog->SetFogDensity(0.03f); Fog->SetFogHeightFalloff(0.05f); Fog->SetFogInscatteringColor(FLinearColor(0.01f, 0.013f, 0.02f)); Fog->SetVolumetricFog(true); Fog->SetVolumetricFogDistance(1600); Fog->SetVolumetricFogExtinctionScale(1.5f); Fog->RegisterComponent();
		FPostProcessSettings& P = G.Camera->PostProcessSettings; P = FPostProcessSettings(); P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 2.2f;
		P.bOverride_BloomIntensity = true; P.BloomIntensity = 0.7f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.6f; P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f;
	}

	virtual FShot Shot() const override
	{
		const FVector Drift(FMath::Sin(Clock * 0.4f) * 7, 0, FMath::Sin(Clock * 0.29f) * 3);
		if (Step == DARK && Time < 0.1f) return { FVector(480, 1430, 200), 12, 640, 7 };
		if (Step == TOSS && Time > 1.1f || Step == POKEMON) return { GUEST + FVector(-35, 385, 100) + Drift * 0.5f, 7, 385, 8 };
		if (Step >= ENTER && Step <= WONDERFUL) { const float Side = Step == TYPE || Step == RIGHT ? 95 : -10; return { PLAYER + FVector(Side, 420, 131) + Drift, 9.5f, 420, 7 }; }
		return { FVector(485, 1265, 128) + Drift, 8, 465, 7 };
	}

	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; Clock += Seconds; const bool bYes = G.Confirm(), bQuiet = !G.Pages.Num() && !G.Rows.Num(); Rate = Step == DARK ? 0.9f : Step == LEAVE ? 0.5f : 2.4f; G.Drift(Seconds);
		if (Step > DARK && Step < ASK && G.Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape"))) { G.Pages.Reset(); Black = 0; Walked = 1; Go(ASK); return true; }
		const auto Next = [&](const TCHAR* What, int To) { G.Say(Said(What)); Go(To); };
		switch (Step)
		{
		case DARK: Black = FMath::Clamp(1 - (Time - 0.8f) / 2.4f, 0.f, 1.f); if (Time > 3.4f || (bYes && Time > 0.3f)) { Next(TEXT("welcome"), HELLO); } break;
		case HELLO: if (bQuiet) Next(TEXT("name"), NAME); break;
		case NAME: if (bQuiet) { Go(TOSS); bTossed = true; } break;
		case TOSS: Toss(Seconds, bYes); if (Came > 1.3f) Next(TEXT("pokemon"), POKEMON); break;
		case POKEMON: if (bQuiet) Next(TEXT("research"), RESEARCH); break;
		case RESEARCH: if (bQuiet) Next(TEXT("you"), YOU); break;
		case YOU: if (bQuiet) Go(ENTER); break;
		case ENTER: Walked = FMath::Min(1.f, Time / 0.7f); if (Time > 1.3f || bYes) Go(ASK); break;
		case ASK: Walked = 1; if (!G.Pages.Num() && Time <= Seconds) G.Say(Said(TEXT("ask"))); else if (bQuiet) { Go(TYPE); Name.Across = 9; Name.Down = FNameBoard::LINES; } break;
		case TYPE: if (Name.Type(G)) { G.Story.Name = Name.Typed; G.Say(Said(TEXT("right"))); G.bHold = true; G.Ask({ Said(TEXT("yes"))[0], Said(TEXT("no"))[0] }, { 1, 0 }, 0, 0); Go(RIGHT); } break;
		case RIGHT: if (bQuiet) { if (G.Chosen) Next(TEXT("wonderful"), WONDERFUL); else Go(TYPE); } break;
		case WONDERFUL: if (bQuiet) Next(TEXT("entrust"), ENTRUST); break;
		case ENTRUST: if (bQuiet) Next(TEXT("go"), LEAVE); break;
		case LEAVE: if (!bQuiet) { Time = 0; break; } if (Time == Seconds) G.Speaker->Music(-1, false, 1.2f); Black = FMath::Min(1.f, Time / 1.3f); if (Time > 1.6f) { G.Sparks.Reset(); G.Begun(); return false; } break;
		}
		Board = FMath::FInterpConstantTo(Board, Step == TYPE ? 1.f : 0.f, Seconds, 5.f); Pose(Seconds); return true;
	}
	bool IsNaming() const override { return Step == TYPE; }

	void Toss(float Seconds, bool bHurry) // she throws her Ball up as in the original; then it flies on by itself, opens, and the Pokemon drops out of it
	{
		const float Leaves = (Hers.Long - 60) / 60.f, Opens = Leaves + FLIGHT; if (bHurry && Time < Leaves) Time = Leaves;
		const FVector Hand = PROFESSOR + FVector((Ball.X - Hers.Size.X / 2.f) * HERS, 3, (Hers.Size.Y - Ball.Y) * HERS), Apex = GUEST + FVector(0, 0, 105); const float T = (Time - Leaves) / FLIGHT;
		if (Past(Leaves, Seconds)) G.Speaker->Play(SE_THROW);
		Thrown->SetVisibility(false); if (T >= 0 && T < 1) Stand(Thrown, FVector2D(100, 100), 0.13f, FMath::Lerp(Hand, Apex, T) + FVector(0, 0, FMath::Sin(PI * T) * 45), -T * 5 * PI);
		if (Came < 0 && Time >= Opens) { Came = 0; G.Speaker->Play(SE_OUT); G.Speaker->Cry(Kind); Flash(Apex, 0.8f); }
	}

	void Pose(float Seconds)
	{
		const float Tick = Step == TOSS ? FMath::Min(Time * 60, Hers.Long - 1.f) : bTossed || Step > TOSS ? Hers.Long - 1.f : 0; JuniperLook->SetScalarParameterValue(TEXT("Frame"), Hers.At(Tick)); Stand(Juniper, FVector2D(Hers.Size), HERS, PROFESSOR);
		if (Step > TOSS && Came < 0) Came = 9; // when it was skipped
		if (Step > TOSS) Thrown->SetVisibility(false);
		if (Came >= 0)
		{
			const float Was = Came; Came += Seconds; const float Fallen = FMath::Clamp(Came / DROP, 0.f, 1.f); if (Was < DROP && Came >= DROP) { G.Speaker->Play(SE_BUMP); Dust(GUEST, 1); }
			const float Cm = ITS * FMath::Min(1.f, 0.3f + Came * 4); GuestLook->SetScalarParameterValue(TEXT("Frame"), Its.At(Clock * 60)); Stand(Guest, FVector2D(Its.Size), Cm, GUEST + FVector(0, 0, 85 * (1 - Fallen * Fallen) - (Its.Size.Y - Its.Box.Max.Y) * Cm));
		}
		if (Walked > 0) Stand(Nate, His, HisCm, PLAYER + FVector(560 * FMath::Square(1 - Walked), 0, 0)); else Nate->SetVisibility(false);
	}

	virtual void Draw(ARemasterHUD& On, int S) override;
};

void FOpening::Draw(ARemasterHUD& On, int S)
{
	const float W = On.Canvas->SizeX, H = On.Canvas->SizeY; const auto Luck = [](int I, float K) { return FMath::Frac(FMath::Sin(I * K) * 43758.5453f); };
	for (int i = 0; i < 46; i++) // dust in the sunlight
	{
		const float Pass = Clock * (0.03f + 0.05f * Luck(i, 3.7f)) + Luck(i, 9.1f), At = FMath::Frac(Pass); const FVector P = On.Project(PROFESSOR + FVector(330 * Luck(i, 12.9f) - 120 + 14 * FMath::Sin(Clock * 0.6f + i), 170 * Luck(i, 78.2f) - 90, 230 * (1 - At))); if (P.Z <= 0) continue;
		const int Big = Luck(i, 5.3f) > 0.8f ? S : FMath::Max(1, S / 2); On.DrawRect(FLinearColor(1, 0.92f, 0.7f, 0.5f * FMath::Sin(PI * At) * (0.5f + 0.5f * FMath::Sin(Clock * 1.7f + i * 2.1f))), P.X, P.Y, Big, Big);
	}
	On.DrawSparks(G, S);
	if (Step == TOSS && Came >= 0 && Came < 0.25f) On.DrawRect(FLinearColor(1, 1, 1, 0.75f * (1 - Came * 4)), 0, 0, W, H);
	if (Board > 0)
	{
		const float A = 1 - FMath::Square(1 - Board); constexpr int Ph = 218;
		On.DrawRect(FLinearColor(0, 0, 0, 0.35f * A), 0, 0, W, H); const float X = FMath::RoundToFloat(W / 2 + 0.06f * H - 20 * S + (1 - A) * 30 * S), Y = FMath::RoundToFloat((H - Ph * S) / 2);
		Name.Draw(On, S, X, Y, Said(TEXT("named"))[0], Clock, A);
	}
	else if (Step > DARK && Step < ASK) { const FString Skip = G.Named(TEXT("{btn:START}: Skip")); On.Write(Skip, W - (On.Wide(Skip) + 10) * S, 8 * S, S, 99, 0.55f, true); }
	if (Black > 0) On.DrawRect(FLinearColor(0, 0, 0, FMath::InterpEaseInOut(0.f, 1.f, Black, 1.5f)), 0, 0, W, H);
}

TUniquePtr<FStaging> FStaging::Opening(ARemasterGame& G) { TUniquePtr<FOpening> O = MakeUnique<FOpening>(G); if (!O->Begin()) return nullptr; return O; }
