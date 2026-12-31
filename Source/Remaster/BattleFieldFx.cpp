#include "BattleFieldFx.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "RemasterGame.h"
#include "ProceduralMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"

namespace
{
constexpr float FX_PIXEL = 5.f;
constexpr float FX_LOW = 6.f;
constexpr float SHINE = 1.6f; // seconds

UTexture2D* SolidWhiteTex()
{
	static TWeakObjectPtr<UTexture2D> Cached;
	if (Cached.IsValid()) return Cached.Get();
	UTexture2D* Tex = UTexture2D::CreateTransient(4, 4, PF_B8G8R8A8);
	Tex->Filter = TF_Nearest;
	FTexture2DMipMap& Mip = Tex->GetPlatformData()->Mips[0];
	void* Data = Mip.BulkData.Lock(LOCK_READ_WRITE);
	FColor Pixels[16];
	for (FColor& P : Pixels) P = FColor::White;
	FMemory::Memcpy(Data, Pixels, sizeof(Pixels));
	Mip.BulkData.Unlock();
	Tex->UpdateResource();
	Tex->AddToRoot();
	Cached = Tex;
	return Tex;
}

UTexture2D* TerrainDiskTex(uint8 Land)
{
	static TWeakObjectPtr<UTexture2D> Cached[5];
	const int Idx = FMath::Clamp<int>(Land, 0, 4);
	if (Cached[Idx].IsValid()) return Cached[Idx].Get();
	// Calm, matte pixel-stepped terrain wash (Electric, Grassy, Misty, Psychic) with soft feathered edge
	static const FColor Tints[] = { FColor::Black, FColor(198, 168, 42), FColor(50, 152, 60), FColor(186, 122, 158), FColor(142, 76, 174) };
	const FColor Tint = Tints[Idx];
	constexpr int Sz = 32;
	UTexture2D* Tex = UTexture2D::CreateTransient(Sz, Sz, PF_B8G8R8A8);
	Tex->Filter = TF_Nearest;
	FTexture2DMipMap& Mip = Tex->GetPlatformData()->Mips[0];
	FColor* Data = (FColor*)Mip.BulkData.Lock(LOCK_READ_WRITE);
	for (int y = 0; y < Sz; y++) for (int x = 0; x < Sz; x++)
	{
		const float Dx = (x + 0.5f - Sz * 0.5f) / (Sz * 0.5f);
		const float Dy = (y + 0.5f - Sz * 0.5f) / (Sz * 0.5f);
		const float R = FMath::Sqrt(Dx * Dx + Dy * Dy);
		const float Fade = FMath::Clamp(1.f - FMath::Max(0.f, (R - 0.55f) / 0.42f), 0.f, 1.f);
		Data[y * Sz + x] = FColor(Tint.R, Tint.G, Tint.B, (uint8)FMath::RoundToInt(255.f * Fade * Fade));
	}
	Mip.BulkData.Unlock();
	Tex->UpdateResource();
	Tex->AddToRoot();
	Cached[Idx] = Tex;
	return Tex;
}

FQuat DollUpright(float Tilt = 0.f)
{
	return FRotationMatrix::MakeFromXZ(FVector(FMath::Cos(Tilt), 0, FMath::Sin(Tilt)), FVector(0, 1, 0)).ToQuat();
}

void DrawPixelRect(ARemasterHUD& H, float X, float Y, float W, float Hgt, FLinearColor Ink)
{
	H.DrawRect(Ink, FMath::RoundToFloat(X), FMath::RoundToFloat(Y), FMath::Max(1.f, FMath::RoundToFloat(W)), FMath::Max(1.f, FMath::RoundToFloat(Hgt)));
}

void DrawPixelLine(ARemasterHUD& H, FVector2D A, FVector2D B, float Thick, FLinearColor Ink)
{
	const float Dist = FVector2D::Distance(A, B);
	const int Steps = FMath::Clamp(FMath::CeilToInt(Dist / FMath::Max(2.f, Thick)), 1, 40);
	for (int i = 0; i <= Steps; i++)
	{
		const FVector2D P = FMath::Lerp(A, B, float(i) / Steps);
		DrawPixelRect(H, P.X - Thick * 0.5f, P.Y - Thick * 0.5f, Thick, Thick, Ink);
	}
}

void DrawProjectedRing(ARemasterHUD& H, FVector Center, float Rx, float Ry, float Thick, FLinearColor Ink, int Segs = 16)
{
	FVector2D Prev = FVector2D::ZeroVector;
	bool bHavePrev = false;
	for (int i = 0; i <= Segs; i++)
	{
		const float A = 2.f * PI * i / Segs;
		const FVector P = H.Project(Center + FVector(FMath::Cos(A) * Rx, FMath::Sin(A) * Ry, 0));
		const FVector2D Cur(P.X, P.Y);
		if (bHavePrev && P.Z > 0) DrawPixelLine(H, Prev, Cur, Thick, Ink);
		Prev = Cur;
		bHavePrev = P.Z > 0;
	}
}
}

UTexture* FBattleFieldFx::RomFxTex(const ARemasterHUD& H)
{
	return const_cast<ARemasterHUD&>(H).Art(TEXT("rom_fx"));
}

void FBattleFieldFx::StampRomFx(ARemasterHUD& H, ERomFx Slot, float Cx, float Cy, float Size, FLinearColor Ink, bool bFlipX)
{
	UTexture* Tex = RomFxTex(H);
	if (!Tex || Size < 2.f || Ink.A <= 0.01f) return;
	const int S = (int)Slot;
	const float Cell = 1.f / 8.f;
	const float U = (S % 8) * Cell + (bFlipX ? Cell : 0.f);
	const float UL = bFlipX ? -Cell : Cell;
	const float V = (S / 8) * Cell;
	const float Half = FMath::RoundToFloat(Size * 0.5f);
	H.DrawTexture(Tex, FMath::RoundToFloat(Cx - Half), FMath::RoundToFloat(Cy - Half), FMath::RoundToFloat(Size), FMath::RoundToFloat(Size), U, V, UL, Cell, Ink);
}

void FBattleFieldFx::Reset(const ARemasterGame& G, AActor* Stage)
{
	Close();
	StageActor = Stage;
	Clock = 0.f;
	LastLand = 255;
	LastScreens[0] = LastScreens[1] = 0xFFFF;
	for (int i = 0; i < 4; i++) MorphLeft[i] = DollHit[i] = DollScale[i] = LevelLeft[i] = ShineLeft[i] = 0.f;
	if (G.Fight) Apply(G, G.Fight->VisualNow());
}

void FBattleFieldFx::Close()
{
	if (TerrainQuad) { TerrainQuad->DestroyComponent(); TerrainQuad = nullptr; }
	for (int Side = 0; Side < 2; Side++)
	{
		if (ScreenMesh[Side]) { ScreenMesh[Side]->DestroyComponent(); ScreenMesh[Side] = nullptr; }
		ScreenMat[Side] = nullptr;
	}
	for (int Who = 0; Who < 4; Who++)
		if (DollQuad[Who]) { DollQuad[Who]->DestroyComponent(); DollQuad[Who] = nullptr; }
	if (MoveLamp) { MoveLamp->DestroyComponent(); MoveLamp = nullptr; }
	TerrainMat = nullptr;
	StageActor = nullptr;
	State = {};
}

void FBattleFieldFx::Apply(const ARemasterGame& G, const FBattleFieldSnap& S)
{
	uint16 WasDoll[4] = {};
	for (int Who = 0; Who < 4; Who++) WasDoll[Who] = State.Mon[Who].Doll;
	State = S;
	for (int Who = 0; Who < 4; Who++)
	{
		if (S.Mon[Who].Doll && !WasDoll[Who]) DollScale[Who] = 0.25f;
		if (!S.Mon[Who].Doll && WasDoll[Who] && DollQuad[Who]) DollQuad[Who]->SetVisibility(false);
	}
	if (S.Land != LastLand) { LastLand = S.Land; RebuildTerrainMesh(G); }
	for (int Side = 0; Side < 2; Side++)
		if (S.Screens[Side] != LastScreens[Side]) { LastScreens[Side] = S.Screens[Side]; RebuildScreenMesh(G, Side); }
}

void FBattleFieldFx::OnShow(const ARemasterGame& G, const FShow& S)
{
	switch (S.What)
	{
	case EShow::Field:
		if (G.Fight && G.Fight->FieldSnaps.IsValidIndex(S.A)) Apply(G, G.Fight->FieldSnaps[S.A]);
		break;
	case EShow::Come: if (S.Who >= 0 && S.Who < 4) ShineLeft[S.Who] = S.Mon.bShiny ? SHINE : 0.f; break; // runs once it stands there
	case EShow::Shape:
		if (S.Who >= 0 && S.Who < 4) MorphLeft[S.Who] = 0.75f;
		break;
	case EShow::Level:
		if (S.Who >= 0 && S.Who < 4) LevelLeft[S.Who] = 1.05f;
		break;
	case EShow::Hit:
		if (S.Who >= 0 && S.Who < 4 && State.Mon[S.Who].Doll > 0) DollHit[S.Who] = 1.f;
		break;
	case EShow::Places:
		if (S.Who >= 0 && S.Who < 4)
		{
			const int Mate = S.Who ^ 2;
			::Swap(DollQuad[S.Who], DollQuad[Mate]);
			::Swap(DollScale[S.Who], DollScale[Mate]);
			::Swap(DollHit[S.Who], DollHit[Mate]);
			::Swap(MorphLeft[S.Who], MorphLeft[Mate]);
			::Swap(LevelLeft[S.Who], LevelLeft[Mate]); ::Swap(ShineLeft[S.Who], ShineLeft[Mate]);
			::Swap(State.Mon[S.Who], State.Mon[Mate]);
		}
		break;
	case EShow::Leave:
	case EShow::Faint:
		if (S.Who >= 0 && S.Who < 4) DollScale[S.Who] = 0.f;
		break;
	default:
		break;
	}
}

void FBattleFieldFx::RebuildTerrainMesh(const ARemasterGame& G)
{
	if (!StageActor) return;
	if (!State.Land) { if (TerrainQuad) TerrainQuad->SetVisibility(false); return; }
	if (!TerrainQuad)
	{
		TerrainQuad = NewObject<UStaticMeshComponent>(StageActor);
		TerrainQuad->SetMobility(EComponentMobility::Movable);
		TerrainQuad->SetupAttachment(StageActor->GetRootComponent());
		TerrainQuad->SetStaticMesh(G.Plane);
		TerrainQuad->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		TerrainQuad->SetCastShadow(false);
		auto* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_Glass.M_Glass"));
		TerrainMat = UMaterialInstanceDynamic::Create(Base, StageActor);
		TerrainMat->SetScalarParameterValue(TEXT("Alpha"), 0.34f);
		TerrainMat->SetScalarParameterValue(TEXT("Glow"), 0.04f);
		TerrainQuad->SetMaterial(0, TerrainMat);
		TerrainQuad->SetRelativeLocationAndRotation(FVector(0, -380, 3.5f), FRotator::ZeroRotator);
		TerrainQuad->SetRelativeScale3D(FVector(15.f, 15.f, 1.f));
		TerrainQuad->RegisterComponent();
	}
	TerrainMat->SetTextureParameterValue(TEXT("Tex"), TerrainDiskTex(State.Land));
	TerrainQuad->SetVisibility(true);
}

void FBattleFieldFx::RebuildScreenMesh(const ARemasterGame& G, int Side)
{
	if (!StageActor) return;
	const uint16 Mask = State.Screens[Side];
	// Reflect(0), LightScreen(1), AuroraVeil(2), Mist(3), Safeguard(4), LuckyChant(6)
	const uint16 PaneBits = Mask & 0x5F;
	if (!PaneBits) { if (ScreenMesh[Side]) ScreenMesh[Side]->SetVisibility(false); return; }
	if (!ScreenMesh[Side])
	{
		auto* Mesh = NewObject<UProceduralMeshComponent>(StageActor);
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetupAttachment(StageActor->GetRootComponent());
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetCastShadow(false);
		auto* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_Glass.M_Glass"));
		ScreenMat[Side] = UMaterialInstanceDynamic::Create(Base, StageActor);
		ScreenMat[Side]->SetTextureParameterValue(TEXT("Tex"), SolidWhiteTex());
		ScreenMat[Side]->SetScalarParameterValue(TEXT("Alpha"), 0.24f);
		ScreenMat[Side]->SetScalarParameterValue(TEXT("Glow"), 0.02f);
		Mesh->SetMaterial(0, ScreenMat[Side]);
		Mesh->RegisterComponent();
		ScreenMesh[Side] = Mesh;
	}
	FColor Tint(165, 174, 188);
	if (Mask & (1 << 2)) Tint = FColor(84, 176, 158);
	else if ((Mask & 3) == 3) Tint = FColor(122, 158, 176);
	else if (Mask & (1 << 0)) Tint = FColor(186, 114, 54);
	else if (Mask & (1 << 1)) Tint = FColor(74, 140, 202);
	else if (Mask & (1 << 4)) Tint = FColor(110, 184, 132);
	else if (Mask & (1 << 3)) Tint = FColor(168, 178, 190);

	const bool bTwo = G.Fight && G.Fight->bDouble;
	const FVector P = G.Mid(Side, 0) + FVector(0, Side ? 145.f : -135.f, 0);
	const float W = bTwo ? 255.f : (Side ? 125.f : 140.f), C = 22.f, H = 126.f;
	TArray<FVector> V = {
		P + FVector(-W + C, 0, 14), P + FVector(W - C, 0, 14), P + FVector(W, 0, 14 + C),
		P + FVector(W, 0, H - C), P + FVector(W - C, 0, H), P + FVector(-W + C, 0, H),
		P + FVector(-W, 0, H - C), P + FVector(-W, 0, 14 + C)
	};
	TArray<int32> T = { 0,1,2, 0,2,3, 0,3,4, 0,4,5, 0,5,6, 0,6,7 };
	TArray<FVector> N; TArray<FVector2D> U; TArray<FColor> Cols;
	for (int i = 0; i < 8; i++) { N.Add(FVector(0, 1, 0)); U.Add(FVector2D(0.5f, 0.5f)); Cols.Add(Tint); }
	ScreenMesh[Side]->CreateMeshSection(0, V, T, N, U, Cols, {}, false);
	ScreenMesh[Side]->SetVisibility(true);
}

void FBattleFieldFx::Tick(ARemasterGame& G, float Seconds)
{
	Clock += Seconds;
	FVector LampAt = FVector::ZeroVector; FLinearColor LampInk = FLinearColor::White; float LampPower = 0; const bool bLamp = StageActor && MoveLight(G, LampAt, LampInk, LampPower);
	if (bLamp && !MoveLamp)
	{
		MoveLamp = NewObject<UPointLightComponent>(StageActor); MoveLamp->SetMobility(EComponentMobility::Movable); MoveLamp->SetupAttachment(StageActor->GetRootComponent());
		MoveLamp->SetIntensityUnits(ELightUnits::Unitless); MoveLamp->SetAttenuationRadius(1100); MoveLamp->SetCastShadows(false); MoveLamp->RegisterComponent();
	}
	if (MoveLamp) { MoveLamp->SetIntensity(9000 * LampPower); if (bLamp) { MoveLamp->SetRelativeLocation(LampAt); MoveLamp->SetLightColor(LampInk); } }
	const int MaxSpots = G.Fight && G.Fight->bDouble ? 4 : 2;
	for (int Who = 0; Who < MaxSpots; Who++)
	{
		MorphLeft[Who] = FMath::Max(0.f, MorphLeft[Who] - Seconds);
		DollHit[Who] = FMath::Max(0.f, DollHit[Who] - Seconds * 3.5f);
		LevelLeft[Who] = FMath::Max(0.f, LevelLeft[Who] - Seconds); if (G.Fighters[Who].Size > 0.95f && G.Fighters[Who].Came < 0) ShineLeft[Who] = FMath::Max(0.f, ShineLeft[Who] - Seconds);

		const bool bHasDoll = State.Mon[Who].Doll > 0 && G.Fighters[Who].Quad != nullptr && G.Fighters[Who].Size > 0.05f;
		if (bHasDoll && !DollQuad[Who])
		{
			DollQuad[Who] = G.Figure((Who & 1) ? TEXT("subf") : TEXT("subb"));
			if (auto* Mat = DollQuad[Who]->CreateDynamicMaterialInstance(0)) Mat->SetScalarParameterValue(TEXT("Frames"), 1);
		}
		if (DollQuad[Who])
		{
			DollScale[Who] = FMath::FInterpTo(DollScale[Who], bHasDoll ? 1.f : 0.f, Seconds, 12.f);
			const bool bShow = bHasDoll || DollScale[Who] > 0.05f;
			DollQuad[Who]->SetVisibility(bShow);
			if (bShow)
			{
				const float Wide = FX_PIXEL * DollScale[Who];
				const float Tall = Wide / FMath::Cos(FMath::DegreesToRadians(FX_LOW));
				const float Hop = FMath::Abs(FMath::Sin(Clock * 2.8f + Who)) * 5.f;
				const float Shake = FMath::Sin(Clock * 65.f) * 8.f * DollHit[Who];
				const FVector P = G.Spot(Who, ((Who & 1) ? 14.f : 13.f) * Tall + Hop) + FVector(Shake, 36.f, 0);
				DollQuad[Who]->SetRelativeTransform(FTransform(DollUpright(), P, FVector(96.f * Wide, 96.f * Tall, 100) / 100));
			}
		}
		if (bHasDoll && G.Fighters[Who].Quad)
		{
			const FTransform Cur = G.Fighters[Who].Quad->GetRelativeTransform();
			const FVector Off = (Who & 1) ? FVector(56.f, -130.f, 6.f) : FVector(-44.f, -135.f, 6.f);
			G.Fighters[Who].Quad->SetRelativeTransform(FTransform(Cur.GetRotation(), Cur.GetLocation() + Off, Cur.GetScale3D() * 0.78f));
		}
	}
	if (ScreenMat[0]) ScreenMat[0]->SetScalarParameterValue(TEXT("Alpha"), 0.22f + 0.04f * FMath::Sin(Clock * 2.2f));
	if (ScreenMat[1]) ScreenMat[1]->SetScalarParameterValue(TEXT("Alpha"), 0.22f + 0.04f * FMath::Sin(Clock * 2.2f + 1.5f));
}

void FBattleFieldFx::DrawBack(ARemasterHUD& H, const ARemasterGame& G, int Scale) const
{
	const float Px = FMath::Max(2, Scale - 1);
	const float W = H.HudCanvas()->SizeX, Hgt = H.HudCanvas()->SizeY;
	const bool bTwo = G.Fight && G.Fight->bDouble;

	// 1. Four terrains: slow, small matte ROM particles over the arena
	if (State.Land)
	{
		for (int i = 0; i < 20; i++)
		{
			const float T = FMath::Fmod(Clock * (State.Land == 3 ? 0.16f : 0.22f) + i * 0.137f, 1.f);
			const float BaseX = -560.f + ((i * 239) % 1120);
			const float BaseY = -840.f + ((i * 313) % 880);
			FVector World(BaseX, BaseY, 10.f + T * 54.f);
			ERomFx Slot = ERomFx::Sparkle; FLinearColor Ink(0.85f, 0.85f, 0.85f, 0.62f); float Sz = 20.f * Px;
			switch (State.Land)
			{
			case 1: Slot = (i % 2) ? ERomFx::Bolt0 : ERomFx::Sparkle; Ink = FLinearColor(0.90f, 0.76f, 0.24f, 0.72f); World.Z = 8.f + ((i * 19) % 28); break;
			case 2: Slot = (i % 3 == 0) ? ERomFx::Petal : ERomFx::Leaf; Ink = FLinearColor(0.88f, 0.92f, 0.84f, 0.78f); World.X += FMath::Sin(Clock * 1.4f + i) * 28.f; break;
			case 3: Slot = (i % 3) ? ERomFx::Mist : ERomFx::Dust; Ink = FLinearColor(0.88f, 0.68f, 0.80f, 0.48f); World.X += T * 80.f - 40.f; World.Z = 10.f + (i % 4) * 10.f; Sz *= 1.35f; break;
			case 4: Slot = (i % 2) ? ERomFx::Sparkle : ERomFx::Swirl; Ink = FLinearColor(0.82f, 0.44f, 0.90f, 0.64f); break;
			}
			const FVector Sc = H.Project(World);
			if (Sc.Z > 0 && !(Sc.X > W * 0.56f && Sc.Y > Hgt * 0.62f))
			{
				Ink.A *= FMath::Clamp(FMath::Sin(PI * T) * 1.3f, 0.f, 1.f);
				StampRomFx(H, Slot, Sc.X, Sc.Y, Sz, Ink);
			}
		}
	}

	// 2. Rooms & Gravity â€” calm sky/upper plane cues away from lower-right battle menu
	if (State.Rooms & 1)
	{
		const FLinearColor Grid(0.72f, 0.36f, 0.92f, 0.42f);
		for (int i = -3; i <= 3; i++)
		{
			const float Off = FMath::Fmod(Clock * 24.f, 140.f);
			const FVector A = H.Project(FVector(-660, -450 + i * 160 + Off, 180)), B = H.Project(FVector(660, -450 + i * 160 + Off, 180));
			if (A.Z > 0 && B.Z > 0) DrawPixelLine(H, {A.X, A.Y}, {B.X, B.Y}, Px, Grid);
			const FVector C = H.Project(FVector(i * 210, -1040, 180)), D = H.Project(FVector(i * 210, 80, 180));
			if (C.Z > 0 && D.Z > 0) DrawPixelLine(H, {C.X, C.Y}, {D.X, D.Y}, Px, Grid);
		}
		for (int k : { -1, 1 }) { const FVector P = H.Project(FVector(k * 310, -780, 210)); if (P.Z > 0) StampRomFx(H, ERomFx::Swirl, P.X, P.Y, 28.f * Px, FLinearColor(0.78f, 0.48f, 0.94f, 0.65f)); }
	}
	if (State.Rooms & 2)
	{
		for (int i = 0; i < 8; i++)
		{
			const float T = FMath::Fmod(Clock * 0.25f + i / 8.f, 1.f);
			const FVector P = H.Project(FVector(-460 + (i % 4) * 300, -780 + (i / 4) * 480, 60 + T * 180));
			if (P.Z > 0 && !(P.X > W * 0.56f && P.Y > Hgt * 0.62f)) StampRomFx(H, ERomFx::Sparkle, P.X, P.Y, 20.f * Px, FLinearColor(0.45f, 0.84f, 0.88f, 0.68f * FMath::Sin(PI * T)));
		}
	}
	if (State.Rooms & 4)
	{
		for (int i = 0; i < 8; i++)
		{
			const float A = Clock * 0.4f + i * PI * 0.25f;
			const FVector P = H.Project(FVector(FMath::Cos(A) * 520, -380 + FMath::Sin(A) * 520, 140));
			if (P.Z > 0 && !(P.X > W * 0.56f && P.Y > Hgt * 0.62f)) StampRomFx(H, ERomFx::Star, P.X, P.Y, 18.f * Px, FLinearColor(0.88f, 0.52f, 0.82f, 0.62f));
		}
	}
	if (State.Rooms & 8)
	{
		for (int i = 0; i < 10; i++)
		{
			const float T = FMath::Fmod(Clock * 0.65f + i * 0.117f, 1.f);
			const FVector Top = H.Project(FVector(-400 + i * 90, -680 + (i % 2) * 360, 260 - T * 220));
			const FVector Bot = H.Project(FVector(-400 + i * 90, -680 + (i % 2) * 360, 215 - T * 220));
			if (Top.Z > 0 && Bot.Z > 0 && !(Bot.X > W * 0.56f && Bot.Y > Hgt * 0.62f))
				DrawPixelLine(H, {Top.X, Top.Y}, {Bot.X, Bot.Y}, Px, FLinearColor(0.58f, 0.36f, 0.82f, 0.62f * FMath::Sin(PI * T)));
		}
		for (int Who = 0; Who < (bTwo ? 4 : 2); Who++) if (G.Fighters[Who].Quad && G.Fighters[Who].Size > 0.05f)
			DrawProjectedRing(H, G.Spot(Who, 4), 106, 106, Px, FLinearColor(0.48f, 0.26f, 0.72f, 0.62f));
	}

	// 3. Entry Hazards, Tailwind & Pledge Fields per side (0=player, 1=foe), centered on G.Mid(Side, 4)
	for (int Side = 0; Side < 2; Side++)
	{
		const auto& S = State.Side[Side];
		const FVector Center = G.Mid(Side, 4);
		const float FrontY = Side ? 125.f : -130.f;
		const float RowScale = Side ? 0.68f : 0.90f;
		const float Span = bTwo ? 1.85f : 1.0f;

		if (S.bWeb)
		{
			const FLinearColor WebInk(0.78f, 0.80f, 0.82f, 0.50f);
			const float Rx = 92.f * Span, Ry = 92.f;
			DrawProjectedRing(H, Center + FVector(0, FrontY * 0.25f, 0), Rx, Ry, Px * 0.6f, WebInk, 8);
			DrawProjectedRing(H, Center + FVector(0, FrontY * 0.25f, 0), Rx * 0.55f, Ry * 0.55f, Px * 0.6f, WebInk, 8);
			for (int k = 0; k < 4; k++)
			{
				const float A = k * PI * 0.25f;
				const FVector P1 = H.Project(Center + FVector(FMath::Cos(A) * Rx, FrontY * 0.25f + FMath::Sin(A) * Ry, 0));
				const FVector P2 = H.Project(Center + FVector(-FMath::Cos(A) * Rx, FrontY * 0.25f - FMath::Sin(A) * Ry, 0));
				if (P1.Z > 0 && P2.Z > 0) DrawPixelLine(H, {P1.X, P1.Y}, {P2.X, P2.Y}, Px * 0.55f, WebInk);
			}
		}
		for (int i = 0; i < S.Spikes; i++) for (int c = 0; c < 2; c++)
		{
			const float Xo = (i * 2 + c - (S.Spikes - 0.5f)) * 40.f * (bTwo ? 1.5f : 1.f);
			const FVector P = H.Project(Center + FVector(Xo, FrontY + ((i + c) % 2) * (Side ? -22.f : 22.f), 10.f));
			if (P.Z > 0) StampRomFx(H, ERomFx::Spike, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.76f, 0.78f, 0.84f, 0.92f));
		}
		for (int i = 0; i < S.PoisonSpikes; i++) for (int c = 0; c < 2; c++)
		{
			const float Xo = (i * 2 + c - (S.PoisonSpikes - 0.5f)) * 44.f * (bTwo ? 1.5f : 1.f);
			const FVector P = H.Project(Center + FVector(Xo, FrontY + (Side ? -35.f : 35.f), 12.f));
			if (P.Z > 0) StampRomFx(H, ERomFx::Spike, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.62f, 0.28f, 0.82f, 0.92f));
		}
		if (S.bRocks)
		{
			for (int i = 0; i < 6; i++)
			{
				const float A = Clock * 0.7f + i * (PI / 3.f);
				const float Bob = FMath::Sin(Clock * 2.2f + i * 1.1f) * 7.f;
				const FVector P = H.Project(Center + FVector(FMath::Cos(A) * 124.f * Span, FMath::Sin(A) * 92.f, 36.f + (i % 2) * 26.f + Bob));
				if (P.Z > 0 && !(Side == 0 && P.X > W * 0.56f && P.Y > Hgt * 0.62f))
					StampRomFx(H, i % 2 ? ERomFx::SharpRock : ERomFx::Stone, P.X, P.Y, 44.f * Px * RowScale, FLinearColor(0.80f, 0.72f, 0.64f, 0.94f));
			}
		}
		if (State.Screens[Side] & (1 << 5)) // Tailwind
		{
			for (int i = 0; i < 3; i++)
			{
				const float T = FMath::Fmod(Clock * 0.9f + i * 0.33f, 1.f);
				const FVector P = H.Project(Center + FVector((-95 + i * 95) * Span, Side ? -60 + T * 220 : 60 - T * 220, 42 + i * 22));
				if (P.Z > 0) StampRomFx(H, ERomFx::Arc, P.X, P.Y, 24.f * Px * RowScale, FLinearColor(0.76f, 0.88f, 0.92f, 0.62f * FMath::Sin(PI * T)), Side != 0);
			}
		}
		if (State.Screens[Side] & (1 << 7)) // Rainbow Pledge
		{
			const FLinearColor Bow[] = { {0.82f,0.34f,0.34f,0.45f}, {0.82f,0.72f,0.28f,0.45f}, {0.34f,0.74f,0.82f,0.45f} };
			for (int b = 0; b < 3; b++) DrawProjectedRing(H, Center + FVector(0, 0, 125 + b * 8), 110 * Span, 12, Px * 0.7f, Bow[b], 10);
		}
		if (State.Screens[Side] & (1 << 8)) // Fire Sea Pledge
		{
			for (int i = 0; i < 4; i++)
			{
				const FVector P = H.Project(Center + FVector((-110 + i * 74) * Span, FMath::Sin(Clock * 2 + i) * 35, 16));
				if (P.Z > 0) StampRomFx(H, ERomFx(i % 2), P.X, P.Y, 12.f * Px * RowScale, FLinearColor(0.92f, 0.48f, 0.22f, 0.58f));
			}
		}
		if (State.Screens[Side] & (1 << 9)) // Swamp Pledge
		{
			for (int i = 0; i < 4; i++)
			{
				const float T = FMath::Fmod(Clock * 0.5f + i * 0.25f, 1.f);
				const FVector P = H.Project(Center + FVector((-90 + i * 60) * Span, ((i % 2) ? 32.f : -32.f), 8 + T * 24));
				if (P.Z > 0) StampRomFx(H, ERomFx::Bubble, P.X, P.Y, 10.f * Px * RowScale, FLinearColor(0.48f, 0.36f, 0.68f, 0.55f * FMath::Sin(PI * T)));
			}
		}
	}
}

void FBattleFieldFx::DrawFront(ARemasterHUD& H, const ARemasterGame& G, int Scale) const
{
	const float Px = FMath::Max(2, Scale - 1);
	const bool bTwo = G.Fight && G.Fight->bDouble;

	// Barrier pane edge lines & corner markers per side
	for (int Side = 0; Side < 2; Side++)
	{
		const float RowScale = Side ? 0.68f : 0.92f;
		const float Span = bTwo ? 1.75f : 1.0f;
		const FVector P = G.Mid(Side, 0) + FVector(0, Side ? 145.f : -135.f, 0);
		const uint16 Mask = State.Screens[Side];
		if (Mask & (1 << 0)) for (int i = -1; i <= 1; i++)
		{
			const FVector A = H.Project(P + FVector((i * 75 - 38) * Span, 0, 22)), B = H.Project(P + FVector((i * 75 + 38) * Span, 0, 118));
			if (A.Z > 0 && B.Z > 0) DrawPixelLine(H, {A.X, A.Y}, {B.X, B.Y}, Px * 0.6f, FLinearColor(0.88f, 0.56f, 0.22f, 0.44f));
		}
		if (Mask & (1 << 1)) for (int i = 0; i < 3; i++)
		{
			const FVector A = H.Project(P + FVector(-120 * Span, 0, 34 + i * 38)), B = H.Project(P + FVector(120 * Span, 0, 34 + i * 38));
			if (A.Z > 0 && B.Z > 0) DrawPixelLine(H, {A.X, A.Y}, {B.X, B.Y}, Px * 0.6f, FLinearColor(0.42f, 0.72f, 0.90f, 0.44f));
		}
		if (Mask & (1 << 2))
		{
			const FVector A = H.Project(P + FVector(-140 * Span, 0, 128)), B = H.Project(P + FVector(140 * Span, 0, 128));
			if (A.Z > 0 && B.Z > 0) DrawPixelLine(H, {A.X, A.Y}, {B.X, B.Y}, Px * 0.8f, FLinearColor(0.50f, 0.86f, 0.74f, 0.58f));
		}
		if (Mask & (1 << 4))
		{
			const FVector Angels = H.Project(P + FVector((Side ? 135 : -140) * Span, 0, 115));
			if (Angels.Z > 0) StampRomFx(H, ERomFx::Angel, Angels.X, Angels.Y, 24.f * Px * RowScale, FLinearColor(0.84f, 0.94f, 0.88f, 0.86f));
		}
		if (Mask & (1 << 3)) for (int i = 0; i < 3; i++)
		{
			const float Shift = FMath::Sin(Clock * 0.9f + i * 2.1f) * 35.f;
			const FVector Mp = H.Project(P + FVector((-95 + i * 95) * Span + Shift, Side ? -15.f : 10.f, 22.f));
			if (Mp.Z > 0) StampRomFx(H, ERomFx::Mist, Mp.X, Mp.Y, 30.f * Px * RowScale, FLinearColor(0.86f, 0.88f, 0.92f, 0.48f));
		}
	}

	// Active spot visuals for all Pokemon out (0..3 in doubles, 0..1 in singles)
	const int MaxSpots = bTwo ? 4 : 2;
	for (int Who = 0; Who < MaxSpots; Who++)
	{
		const float RowScale = (Who & 1) ? 0.68f : 0.92f;
		const FVector Base = G.Spot(Who, 0);
		const FVector Head = G.Spot(Who, 145);

		if (MorphLeft[Who] > 0.f)
		{
			const float U = 1.f - MorphLeft[Who] / 0.75f;
			const FVector Center = H.Project(G.Spot(Who, 65));
			if (Center.Z > 0)
			{
				const float R = (20.f + U * 56.f) * Px * RowScale;
				StampRomFx(H, ERomFx::EvoSwirl, Center.X, Center.Y, R * 1.35f, FLinearColor(0.86f, 0.52f, 0.90f, 0.72f * (1.f - U)));
				StampRomFx(H, ERomFx::EvoGlow, Center.X, Center.Y, R, FLinearColor(0.92f, 0.80f, 0.92f, 0.66f * (1.f - U)));
			}
		}

		if (ShineLeft[Who] > 0.f && ShineLeft[Who] < SHINE) // a shiny one: stars burst out of it, then it twinkles
		{
			const float U = 1.f - ShineLeft[Who] / SHINE; const FVector C = H.Project(G.Spot(Who, 70)); if (C.Z > 0) for (int i = 0; i < 14; i++)
			{
				const bool bStar = i < 8; const float T = FMath::Clamp(bStar ? U * 1.7f : U * 2.f - 0.5f - (i - 8) * 0.08f, 0.f, 1.f), A = i * (bStar ? PI / 4 : 2.4f), R = (bStar ? 24.f + 100.f * FMath::Sqrt(T) : 44.f + 16.f * (i % 3)) * Px * RowScale;
				if (T > 0 && T < 1) StampRomFx(H, bStar && i % 2 ? ERomFx::Star : ERomFx::Sparkle, C.X + FMath::Cos(A) * R, C.Y + FMath::Sin(A) * R * 0.85f, (bStar ? 46.f : 54.f) * FMath::Sin(PI * FMath::Min(1.f, T + 0.15f)) * Px * RowScale, i % 2 ? SHINY_INK : FLinearColor(1, 1, 0.92f, 0.95f));
			}
		}
		if (LevelLeft[Who] > 0.f)
		{
			const float U = 1.f - LevelLeft[Who] / 1.05f;
			const float Fade = FMath::Clamp(LevelLeft[Who] * 2.2f, 0.f, 1.f);
			for (int RingIdx = 0; RingIdx < 2; RingIdx++)
			{
				const float RU = FMath::Clamp(U - RingIdx * 0.14f, 0.f, 1.f);
				const FVector RP = H.Project(Base + FVector(0, 0, 14.f + RU * 86.f));
				if (RP.Z > 0) StampRomFx(H, ERomFx::HealRing, RP.X, RP.Y, (52.f - RU * 14.f) * Px * RowScale, FLinearColor(0.90f, 0.76f, 0.30f, (RingIdx ? 0.52f : 0.78f) * Fade));
			}
			for (int i = 0; i < 6; i++)
			{
				const float SpU = FMath::Frac(U * 1.25f + i / 6.f);
				const float A = Clock * 6.2f + i * (PI / 3.f);
				const float Rad = 44.f * (1.f - 0.35f * SpU);
				const FVector SP = H.Project(Base + FVector(FMath::Cos(A) * Rad, FMath::Sin(A) * 26.f, 18.f + SpU * 96.f));
				if (SP.Z > 0) StampRomFx(H, (i & 1) ? ERomFx::Star : ERomFx::Sparkle, SP.X, SP.Y, 17.f * Px * RowScale, FLinearColor(0.90f, 0.80f, 0.38f, 0.86f * Fade * FMath::Sin(PI * SpU)));
			}
		}

		const auto& M = State.Mon[Who];
		if (!G.Fighters[Who].Quad || G.Fighters[Who].Size < 0.1f) continue;

		if (M.bSeeded)
		{
			for (int k : { -1, 1 })
			{
				const FVector P = H.Project(Base + FVector(k * 44, 14, 22));
				if (P.Z > 0) StampRomFx(H, ERomFx::Roots, P.X, P.Y, 28.f * Px * RowScale, FLinearColor(0.42f, 0.80f, 0.34f, 0.92f), k > 0);
			}
			const float T = FMath::Fmod(Clock * 0.45f + Who * 0.37f, 1.f);
			const FVector SeedP = H.Project(FMath::Lerp(Base + FVector(0, 0, 35), G.Spot(Who ^ 1, 55), T) + FVector(0, 0, FMath::Sin(PI * T) * 65.f));
			if (SeedP.Z > 0) StampRomFx(H, ERomFx::Leaf, SeedP.X, SeedP.Y, 20.f * Px, FLinearColor(0.50f, 0.86f, 0.36f, 0.86f * FMath::Sin(PI * T)));
		}

		if (M.Binder)
		{
			const int B = M.Binder;
			const bool bFire = B == 83 || B == 463, bWater = B == 250 || B == 128, bSand = B == 328, bBug = B == 611;
			if (bFire || bWater || bSand || bBug)
			{
				for (int i = 0; i < 4; i++)
				{
					const float A = Clock * 3.4f + i * PI * 0.5f;
					const FVector P = H.Project(Base + FVector(FMath::Cos(A) * 66, FMath::Sin(A) * 42, 34 + (i % 2) * 28));
					if (P.Z > 0)
					{
						if (bFire) StampRomFx(H, ERomFx(i % 3), P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.92f, 0.80f, 0.66f, 0.88f));
						else if (bWater) StampRomFx(H, ERomFx::WaterDrop, P.X, P.Y, 20.f * Px * RowScale, FLinearColor(0.48f, 0.76f, 0.94f, 0.88f));
						else if (bSand) StampRomFx(H, ERomFx::Smoke, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.72f, 0.58f, 0.36f, 0.78f));
						else StampRomFx(H, ERomFx::Bee, P.X, P.Y, 20.f * Px * RowScale, FLinearColor(0.92f, 0.92f, 0.92f, 0.90f), FMath::Sin(A) < 0);
					}
				}
			}
			else
			{
				const FLinearColor Rope(0.78f, 0.70f, 0.54f, 0.78f);
				for (int k = 0; k < 2; k++)
					DrawProjectedRing(H, Base + FVector(0, 0, 32 + k * 28 + FMath::Sin(Clock * 5.f + k) * 3.f), 56, 34, Px * 0.9f, Rope);
			}
		}

		if (M.bCursed)
		{
			const FVector P = H.Project(Head + FVector(45, 0, -10));
			if (P.Z > 0) StampRomFx(H, ERomFx::GhostFace, P.X, P.Y, 19.f * Px * RowScale, FLinearColor(0.78f, 0.38f, 0.90f, 0.78f));
		}

		if (M.bConfused)
		{
			const auto* Art=G.Dex.Pictures.Find(G.Fighters[Who].Seen());
			const float Crown=Art && Art->IsValidIndex(~Who&1)?G.Tall(Who):145.f;
			for (int i = 0; i < 3; i++)
			{
				const float A = Clock * 3.6f + i * (2.f * PI / 3.f);
				const FVector P = H.Project(G.Spot(Who,Crown+24)+FVector(FMath::Cos(A)*51,FMath::Sin(A)*18,6*FMath::Sin(2*A)));
				if (P.Z > 0) StampRomFx(H, ERomFx::Duck, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.94f, 0.92f, 0.86f, 0.92f), FMath::Sin(A) > 0);
			}
		}

		switch (EStatus(M.Status))
		{
		case EStatus::Asleep:
			for (int i = 0; i < 2; i++)
			{
				const float T = FMath::Fmod(Clock * 0.55f + i * 0.5f, 1.f);
				const FVector P = H.Project(Head + FVector(18 + FMath::Sin(T * 4.f + i) * 14, 0, 8 + T * 64));
				if (P.Z > 0) StampRomFx(H, ERomFx::SleepZ, P.X, P.Y, (16.f + T * 6.f) * Px * RowScale, FLinearColor(0.76f, 0.82f, 0.94f, 0.88f * FMath::Sin(PI * T)));
			}
			break;
		case EStatus::Burned:
			for (int i = 0; i < 2; i++)
			{
				const float T = FMath::Fmod(Clock * 0.95f + i * 0.5f, 1.f);
				const FVector P = H.Project(Base + FVector((i ? 36 : -36) + FMath::Sin(Clock * 4 + i) * 6, 8, 18 + T * 54));
				if (P.Z > 0) StampRomFx(H, (i % 2) ? ERomFx::Flame0 : ERomFx::Flame2, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.94f, 0.82f, 0.66f, 0.86f * (1.f - T * 0.6f)));
			}
			break;
		case EStatus::Poisoned:
			for (int i = 0; i < 2; i++)
			{
				const float T = FMath::Fmod(Clock * 0.65f + i * 0.5f, 1.f);
				const FVector P = H.Project(Base + FVector((i ? 34 : -34), 8, 22 + T * 56));
				if (P.Z > 0) StampRomFx(H, (i % 2) ? ERomFx::Poison0 : ERomFx::Poison1, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.84f, 0.64f, 0.96f, 0.86f * FMath::Sin(PI * T)));
			}
			break;
		case EStatus::Paralyzed:
			if (FMath::Fmod(Clock + Who * 0.35f, 0.9f) < 0.28f)
			{
				for (int k : { -1, 1 })
				{
					const FVector P = H.Project(Base + FVector(k * 46, 12, 48 + (k > 0 ? 12 : 0)));
					if (P.Z > 0) StampRomFx(H, (k > 0) ? ERomFx::Bolt0 : ERomFx::Bolt1, P.X, P.Y, 22.f * Px * RowScale, FLinearColor(0.92f, 0.78f, 0.22f, 0.88f));
				}
			}
			break;
		case EStatus::Frozen:
			DrawProjectedRing(H, Base + FVector(0, 8, 22), 54, 24, Px, FLinearColor(0.56f, 0.82f, 0.92f, 0.76f), 6);
			for (int k : { -1, 1 })
			{
				const FVector P = H.Project(Base + FVector(k * 36, 12, 38));
				if (P.Z > 0) StampRomFx(H, ERomFx::Sparkle, P.X, P.Y, 24.f * Px * RowScale, FLinearColor(0.62f, 0.86f, 0.94f, 0.78f));
			}
			break;
		default:
			break;
		}
	}
}

FBattleFieldSnap FBattle::VisualNow() const
{
	FBattleFieldSnap S;
	FMemory::Memzero(&S, sizeof(S));
	S.Land = (uint8)Land;
	S.Rooms = (Rooms[Twisted] > 0 ? 1 : 0) | (Rooms[Wondrous] > 0 ? 2 : 0) | (Rooms[Magical] > 0 ? 4 : 0) | (Rooms[Heavy] > 0 ? 8 : 0);
	for (int Side = 0; Side < 2; Side++)
	{
		uint16 Mask = 0;
		for (int i = 0; i < SideCount; i++) if (Sides.Two[Side].Time[i] > 0) Mask |= uint16(1u << i);
		S.Screens[Side] = Mask;
		S.Side[Side].Spikes = (uint8)FMath::Clamp(Sides.Two[Side].Spikes, 0, 3);
		S.Side[Side].PoisonSpikes = (uint8)FMath::Clamp(Sides.Two[Side].PoisonSpikes, 0, 2);
		S.Side[Side].bRocks = Sides.Two[Side].bRocks;
		S.Side[Side].bWeb = Sides.Two[Side].bWeb;
	}
	const int MaxSpots = bDouble ? 4 : 2;
	for (int Who = 0; Who < MaxSpots; Who++)
	{
		const FMon& PM = Who == 1 ? Wild : Who == 3 ? Wild2 : Member(Who) < 0 ? Helper : Party[Member(Who)];
		if (PM.Now <= 0) continue;
		S.Mon[Who].Doll = (uint16)FMath::Clamp(Vol[Who].Doll, 0, 65535);
		S.Mon[Who].Binder = (uint16)(Vol[Who].Bound > 0 ? Vol[Who].Binder : 0);
		S.Mon[Who].Status = (uint8)PM.Status;
		S.Mon[Who].bConfused = Vol[Who].Confused > 0;
		S.Mon[Who].bSeeded = Vol[Who].bSeeded;
		S.Mon[Who].bCursed = Vol[Who].bCursed;
	}
	return S;
}

void FBattle::PushField()
{
	const FBattleFieldSnap Now = VisualNow();
	if (!bLastSnap || LastSnap != Now)
	{
		LastSnap = Now;
		bLastSnap = true;
		FieldSnaps.Add(Now);
		Shows.Add({ EShow::Field, 0, FieldSnaps.Num() - 1 });
	}
}

// Physical parts and light projected from the Centre machine, in local centimetres.
namespace
{
struct FRecoverySet
{
	TArray<FVector> Vert, Normal;
	TArray<int32> Tri;
	TArray<FVector2D> UV;
	TArray<FColor> Paint;
	void Quad(FVector A,FVector B,FVector C,FVector D,FLinearColor Ink)
	{
		const int N=Vert.Num();
		const FColor Color=Ink.ToFColor(false);
		for(const FVector& P:{A,B,C,D})
		{
			Vert.Add(P); Normal.Add(FVector(0,1,0)); Paint.Add(Color); UV.Add(FVector2D::ZeroVector);
		}
		Tri.Append({N,N+1,N+2,N,N+2,N+3});
	}
	void Strip(FVector P,float W,float H,FLinearColor Ink)
	{
		const FVector X(W*.5f,0,0), Z(0,0,H*.5f);
		Quad(P-X-Z,P+X-Z,P+X+Z,P-X+Z,Ink);
	}
	void Ring(FVector P,float R,float Width,FLinearColor Ink,bool Flat=false,float Arc=1,float Start=0)
	{
		const int Segments=Flat?24:64;
		const auto Dir=[&](int I){
			const float A=Start+2*PI*I*Arc/Segments;
			return FVector(FMath::Cos(A),Flat?FMath::Sin(A):0,Flat?0:FMath::Sin(A));
		};
		for(int I=0;I<Segments;I++)
		{
			const FVector A=Dir(I),B=Dir(I+1);
			Quad(P+A*R,P+B*R,P+B*(R-Width),P+A*(R-Width),Ink);
		}
	}
	void Ball(FVector P,float R,float Power)
	{
		for(int I=0;I<16;I++)
		{
			const auto Point=[&](int J,int K){
				const float A=J*PI/8,B=K*PI/10;
				return FVector(FMath::Sin(A)*FMath::Cos(B),FMath::Cos(A)*FMath::Cos(B),FMath::Sin(B));
			};
			for(int K=-5;K<5;K++)
			{
				const FVector A=Point(I,K);
				const float Value=.53f+.42f*(A|FVector(-.45f,.42f,.78f));
				const FLinearColor Shell=K>=0?FLinearColor(.95f,.035f,.065f):FLinearColor(.86f,.89f,.98f);
				Quad(P+R*A,P+R*Point(I+1,K),P+R*Point(I+1,K+1),P+R*Point(I,K+1),
					FMath::Lerp(Shell*Value,FLinearColor(.72f,1,.94f),Power));
			}
			const FVector A=P+Point(I,0)*R*1.01,B=P+Point(I+1,0)*R*1.01,Z(0,0,R*.09f);
			Quad(A-Z,B-Z,B+Z,A+Z,FLinearColor(.012f,.015f,.028f));
		}
		Ring(P+FVector(0,R*1.04,0),R*.31f,R*.31f,FLinearColor(.014f,.021f,.04f));
		Ring(P+FVector(0,R*1.06,0),R*.19f,R*.19f,FLinearColor::White);
	}
};
}

void ARemasterGame::EndHealing()
{
	for(auto& Portrait:HealFx.Portraits) if(Portrait.IsValid()) Portrait->DestroyComponent();
	if(HealFx.Machine.IsValid() && HealFx.OriginalScreen.IsValid())
		HealFx.Machine->SetMaterial(HealFx.ScreenSlot,HealFx.OriginalScreen.Get());
	if(HealFx.Glow.IsValid()) HealFx.Glow->DestroyComponent();
	if(HealFx.Rig.IsValid()) HealFx.Rig->DestroyComponent();
	HealFx=FHealFxState();
}

float ARemasterGame::PlayHealFx(int Count,int PersonId)
{
	if(HealFx.bOn) EndHealing();
	if(FFigure* Nurse=Who(PersonId)) { Nurse->Facing=NORTH; Pose(*Nurse,false); }
	for(int I=0;I<Story.Party.Num() && HealFx.Count<6;++I)
		if(!Story.Party[I].IsEgg()) HealFx.Members[HealFx.Count++]=I;
	HealFx.Count=FMath::Min(HealFx.Count,FMath::Clamp(Count,1,6));
	// Attach to the imported healing machine. Its screen is a distinct material
	// on the very same mesh as the bezel and the hexagonal pad.
	TInlineComponentArray<UStaticMeshComponent*> Parts(Stage.Get());
	for(auto* Part:Parts)
	{
		if(!Part->GetStaticMesh() || Part->GetStaticMesh()->GetName()!=TEXT("i1_34")) continue;
		for(int I=0;I<Part->GetNumMaterials();++I)
		{
			auto* Mat=Part->GetMaterial(I);
			if(!Mat || !Mat->GetName().Contains(TEXT("pc_meka03"))) continue;
			HealFx.ScreenSlot=I; HealFx.Machine=Part; HealFx.OriginalScreen=Mat;
			HealFx.At=Part->GetComponentLocation();
			break;
		}
		if(HealFx.Machine.IsValid()) break;
	}
	if(!HealFx.Machine.IsValid() || !HealFx.Count) return Speaker->Play(1300,true);
	HealFx.Dur=4.91f+.32f*(HealFx.Count-1);
	HealFx.bOn=true;
	return HealFx.Dur;
}

void ARemasterGame::FilmHealing()
{
	auto* Machine=HealFx.Machine.Get();
	if(!Machine) { EndHealing(); return; }
	const float T=HealFx.Time, Left=HealFx.Dur-T;
	const float In=FMath::SmoothStep(0.f,1.12f,T), Out=FMath::SmoothStep(0.f,.93f,Left);
	const float Travel=In*Out;
	const float Green=FMath::SmoothStep(0.f,.66f,3.4f-Left)*FMath::SmoothStep(1.f,1.55f,Left);
	const float Pulse=FMath::Square(FMath::Sin((Left-1.2f)*PI*2.08f))*Green;
	const float Power=FMath::SmoothStep(.15f,.89f,FMath::Min(T,Left));
	const float Bloom=FMath::SmoothStep(0.f,.28f,.28f-FMath::Abs(Left-1.34f));
	const FVector OriginAt=Machine->GetComponentLocation();
	// Keep the same field camera. Dolly over the counter, then drift gently
	// past the display. Look() has already computed the correct return pose.
	const float Aspect=Camera->AspectRatio;
	const FVector ShotEye(38-63*T/HealFx.Dur,194,263);
	const FVector AimAt(0,-37,164);
	// Interpolate camera distance logarithmically to keep the last part of the push smooth.
	const FVector StartOffset=Camera->GetComponentLocation()-OriginAt-AimAt;
	const FVector EndOffset=ShotEye-AimAt;
	const double Range=StartOffset.Size()*FMath::Pow(EndOffset.Size()/StartOffset.Size(),double(Travel));
	const FVector Position=OriginAt+AimAt+FMath::Lerp(StartOffset.GetSafeNormal(),EndOffset.GetSafeNormal(),double(Travel)).GetSafeNormal()*Range;
	const FQuat Rotation=FQuat::Slerp(Camera->GetComponentQuat(),(AimAt-ShotEye).Rotation().Quaternion(),Travel);
	Camera->SetWorldLocationAndRotation(Position,Rotation);
	Camera->SetFieldOfView(FMath::Lerp(Camera->FieldOfView,2*FMath::RadiansToDegrees(FMath::Atan(FMath::Max(.465f*Aspect,.62f))),Travel));
	auto& Post=Camera->PostProcessSettings;
	Post.DepthOfFieldFocalDistance=FMath::Lerp(Post.DepthOfFieldFocalDistance,float((ShotEye-AimAt).Size()),Travel);
	Post.DepthOfFieldSensorWidth=FMath::Lerp(Post.DepthOfFieldSensorWidth,3.f,Travel);
	if(!HealFx.Rig.IsValid())
	{
		auto* Rig=NewObject<UProceduralMeshComponent>(Stage);
		Rig->SetupAttachment(Machine);
		Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision); Rig->SetCastShadow(false);
		Rig->RegisterComponent(); HealFx.Rig=Rig;
		auto* Skin=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Boundless/M_Opaque.M_Opaque")),Rig);
		Skin->SetTextureParameterValue(TEXT("Tex"),SolidWhiteTex()); Skin->SetScalarParameterValue(TEXT("Glow"),.65f);
		Rig->SetMaterial(0,Skin);
		Machine->CreateDynamicMaterialInstance(HealFx.ScreenSlot);
		auto* Lamp=NewObject<UPointLightComponent>(Stage);
		Lamp->SetupAttachment(Machine); Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocation({0,-42,171}); Lamp->SetAttenuationRadius(221);
		Lamp->SetCastShadows(false); Lamp->RegisterComponent(); HealFx.Glow=Lamp;
	}
	const FLinearColor Beam=FMath::Lerp(FLinearColor(.025f,.82f,1),FLinearColor(.13f,1,.42f),Green);
	HealFx.Glow->SetLightColor(Beam);
	HealFx.Glow->SetIntensity(Power*(1400+2200*Pulse+5400*Bloom));
	if(auto* Display=Cast<UMaterialInstanceDynamic>(Machine->GetMaterial(HealFx.ScreenSlot)))
		Display->SetScalarParameterValue(TEXT("Glow"),Power*(.18f+Pulse*.38f+Bloom*2));
	FRecoverySet Set;
	const FLinearColor Ink(.006f,.029f,.048f);
	// Screen aperture on i1_34 is 144 by 66 cm at Y=-84.63. Power it up
	// from the middle, keeping the original moulding and all surrounding geometry.
	const float OpenScreen=FMath::Max(.001f,Power);
	for(int J=0;J<32;++J)
	{
		const float Phase=FMath::Frac(J/32.f+T*.74f);
		const float Intensity=.045f+.04f*(J%2)+.13f*FMath::Pow(Phase,7.f)+Pulse*.12f+Bloom*.55f;
		Set.Strip({0,-84.2,205.+(J-15.5)*2*OpenScreen},142*OpenScreen,2.04f*OpenScreen,Ink+Beam*Intensity);
	}
	for(int Side:{-1,1}) for(int J=0;J<12;J++)
	{
		Set.Strip({Side*66.,-83.7,205.+(J-5.5)*4*OpenScreen},3*Power,2.6f*Power,Beam*(J<Green*12?.95f:.18f));
	}
	const FQuat UprightShot=FRotationMatrix::MakeFromXZ(FVector(1,0,0),FVector(0,1,0)).ToQuat();
	for(int I=0;I<HealFx.Count;++I)
	{
		const float Age=T-.93f-I*.32f;
		const float Pop=FMath::SmoothStep(0.f,.29f,Age)*FMath::SmoothStep(.77f,1.1f,Left);
		const float Reveal=FMath::SmoothStep(.20f,.53f,Age)*FMath::SmoothStep(1.08f,1.36f,Left);
		const int Cols=HealFx.Count<=3?HealFx.Count:(HealFx.Count+1)/2;
		const int SocketRow=I/Cols, N=SocketRow?HealFx.Count-Cols:Cols;
		const float X=I%Cols-(N-1)*.5f;
		const FVector Pad(X*36,HealFx.Count<=3?0:(SocketRow?22:-22),100.8);
		Set.Ring(Pad,15*Power,15*Power,Ink+Beam*(.09f+.13f*Pulse),true);
		Set.Ring(Pad+FVector(0,0,.15),15*Power,1.5f*Power,Beam*(.35f+.6f*Pop),true);
		Set.Ring(Pad+FVector(0,0,.28),10*Pop,10*Pop,Ink,true);
		const float Rise=FMath::Sin(PI*FMath::Clamp(Age/.29f,0.f,1.f));
		const FVector Drop=Pad+FVector(0,0,13+Rise*24+32*(1-Pop));
		Set.Ball(Drop,FMath::Max(.001f,12.8f*Pop),Pulse*.74f+Bloom*.2f);
		// Each projection starts inside the glass and advances towards its ball.
		const float HeightOnScreen=HealFx.Count<=3?205.f:(SocketRow?190.f:220.f);
		const FVector Center(42*X,-83+Reveal*10,HeightOnScreen+3*Reveal);
		const float R=(HealFx.Count<=3?19.f:13.6f)*Reveal;
		Set.Ring(Center,R,.54f*Reveal,Beam);
		Set.Ring(Center+FVector(0,.2,0),R+Reveal,.4f*Reveal,FLinearColor::White,false,.22f,T*2+I);
		for(int J=0;J<9;++J)
		{
			const float U=FMath::Frac(T*1.13f+J*.29f+I*.13f);
			const FVector P=FMath::Lerp(Pad+FVector(0,0,22),Center,double(U))+FVector(5*FMath::Sin(J*7+T*3),0,0);
			const float Size=Reveal*(.28f+.9f*Green)*FMath::Sin(PI*U);
			Set.Strip(P,Size,Size*3,Beam); Set.Strip(P,Size*3,Size,Beam);
		}
		const FMon& Member=Story.Party[HealFx.Members[I]];
		const auto* Pair=Dex.Pictures.Find(Member.Index);
		if(!Pair || Pair->IsEmpty())
		{
			Set.Ball(Center,R*.62f,Pulse); continue;
		}
		const auto& Q=(*Pair)[0];
		if(!HealFx.Portraits[I].IsValid())
		{
			const FString Key=FString::Printf(TEXT("%df"),Member.Index);
			auto* Quad=Figure(Key); HealFx.Portraits[I]=Quad;
			Quad->SetCastShadow(false);
			auto* Skin=Quad->CreateDynamicMaterialInstance(0);
			Skin->SetScalarParameterValue(TEXT("Frames"),Q.Frames);
			Dye(Skin,Member,Key);
		}
		auto* Quad=HealFx.Portraits[I].Get();
		auto* Skin=CastChecked<UMaterialInstanceDynamic>(Quad->GetMaterial(0));
		Skin->SetScalarParameterValue(TEXT("Frame"),Q.At(4.f+4.f*FMath::Sin(Age*4)));
		Skin->SetScalarParameterValue(TEXT("Glow"),.5f+Pulse*.3f);
		Skin->SetScalarParameterValue(TEXT("Pale"),.8f*(1-Reveal)+.35f*Bloom);
		const float Scale=1.56f*R/FMath::Max(1,FMath::Max(Q.Box.Width(),Q.Box.Height()));
		const FVector Pivot((Q.Size.X-Q.Box.Min.X-Q.Box.Max.X)*Scale*.5f,1,
			(Q.Box.Min.Y+Q.Box.Max.Y-Q.Size.Y)*Scale*.5f+.4f*FMath::Sin(T*4+I));
		Quad->SetVisibility(Reveal>.01f);
		if(Reveal>.01f) Quad->SetRelativeTransform(FTransform(UprightShot,OriginAt-Base+Center+Pivot,FVector(Q.Size.X*Scale,Q.Size.Y*Scale,100)/100));
	}
	auto* Rig=HealFx.Rig.Get();
	if(!Rig->GetNumSections()) Rig->CreateMeshSection(0,Set.Vert,Set.Tri,Set.Normal,Set.UV,Set.Paint,{},false);
	else Rig->UpdateMeshSection(0,Set.Vert,Set.Normal,Set.UV,Set.Paint,{});
}
