#include "BattleFieldFx.h"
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

	// 2. Rooms & Gravity — calm sky/upper plane cues away from lower-right battle menu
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
			for (int i = 0; i < 3; i++)
			{
				const float A = Clock * 3.6f + i * (2.f * PI / 3.f);
				const FVector P = H.Project(Head + FVector(FMath::Cos(A) * 52, FMath::Sin(A) * 28, 22));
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
				if (P.Z > 0) StampRomFx(H, ERomFx::Frost, P.X, P.Y, 24.f * Px * RowScale, FLinearColor(0.62f, 0.86f, 0.94f, 0.78f));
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

float ARemasterGame::PlayHealFx(int Count, int PersonId)
{
	if (FFigure* N = Who(PersonId))
	{
		N->Facing = NORTH;
		Pose(*N, false);
		HealFx.At = Base + FVector((N->At.X + 0.5f) * 100.f, (N->At.Y - 1.55f) * 100.f, Height(N->At) * 100.f + 78.f);
	}
	else HealFx.At = Feet() + FVector(0, -200.f, 78.f);

	HealFx.Count = FMath::Clamp(Count, 1, 6);
	const float Len = Speaker->Play(1300, true);
	HealFx.Dur = FMath::Clamp(Len > 0.2f ? Len : 2.5f, 2.0f, 2.85f);
	HealFx.Time = 0.f;
	HealFx.bOn = true;
	return FMath::Max(1.8f, HealFx.Dur - 0.15f);
}

void ARemasterHUD::DrawHealFx(const ARemasterGame& G, int S)
{
	if (!G.HealFx.bOn) return;
	const FVector Ctr = Project(G.HealFx.At);
	if (Ctr.Z <= 0) return;
	const float Cm = FMath::Abs(Project(G.HealFx.At + FVector(0, 0, 100)).Y - Ctr.Y) / 100.f;
	const float T = G.HealFx.Time, Dur = G.HealFx.Dur;
	const float Fade = FMath::Clamp((Dur - T) * 3.f, 0.f, 1.f);
	const float Px = FMath::Max(float(S), FMath::RoundToFloat(Cm * 2.2f));

	// Four subtle chimes timed over 0.65..1.95s of the Center jingle
	float Beat = 0.f;
	for (float BeatAt : { 0.68f, 1.00f, 1.32f, 1.66f })
		if (T >= BeatAt && T < BeatAt + 0.28f) Beat = FMath::Max(Beat, FMath::Sin(PI * (T - BeatAt) / 0.28f));
	if (T >= 1.68f && T < 2.18f) Beat = FMath::Max(Beat, 0.65f * FMath::Sin(PI * (T - 1.68f) / 0.50f));

	// Soft matte aqua ring pulsing on the tray center
	if (Beat > 0.02f)
		FBattleFieldFx::StampRomFx(*this, ERomFx::HealRing, Ctr.X, Ctr.Y, (52.f + Beat * 16.f) * Px * 0.6f, FLinearColor(0.32f, 0.80f, 0.68f, 0.62f * Beat * Fade));

	// Crisp pixel Poke Balls on the 2x3 tray slots
	static const FVector2D TraySlots[6] = {
		{ -24.f, -20.f }, { 24.f, -20.f }, { -30.f, 0.f }, { 30.f, 0.f }, { -24.f, 20.f }, { 24.f, 20.f }
	};
	for (int i = 0; i < G.HealFx.Count; i++)
	{
		if (T < i * 0.08f) continue;
		const float Pop = FMath::Clamp((T - i * 0.08f) / 0.12f, 0.f, 1.f);
		const FVector P = Project(G.HealFx.At + FVector(TraySlots[i].X, TraySlots[i].Y, (1.f - Pop) * 16.f));
		if (P.Z <= 0) continue;
		const float R = Px * 3.2f;
		const FLinearColor TopCol = Beat > 0.2f ? FLinearColor::LerpUsingHSV(FLinearColor(0.76f, 0.22f, 0.18f, Fade), FLinearColor(0.90f, 0.74f, 0.30f, Fade), Beat * 0.75f) : FLinearColor(0.76f, 0.22f, 0.18f, Fade);
		DrawPixelRect(*this, P.X - R, P.Y - R, R * 2.f, R, TopCol);
		DrawPixelRect(*this, P.X - R, P.Y, R * 2.f, R, FLinearColor(0.86f, 0.86f, 0.84f, Fade));
		DrawPixelRect(*this, P.X - R, P.Y - Px * 0.5f, R * 2.f, Px, FLinearColor(0.10f, 0.10f, 0.12f, Fade));
		DrawPixelRect(*this, P.X - Px * 0.6f, P.Y - Px * 0.6f, Px * 1.2f, Px * 1.2f, Beat > 0.2f ? FLinearColor(0.92f, 0.82f, 0.40f, Fade) : FLinearColor(0.86f, 0.86f, 0.84f, Fade));
	}

	// Short floating ROM musical notes during the jingle
	for (int n = 0; n < 3; n++)
	{
		const float Start = 0.68f + n * 0.34f;
		if (T < Start || T > Start + 0.95f) continue;
		const float NU = (T - Start) / 0.95f;
		const FVector NP = Project(G.HealFx.At + FVector((n - 1) * 32.f + FMath::Sin(NU * 5.f) * 6.f, 0, 22.f + NU * 56.f));
		if (NP.Z > 0)
			FBattleFieldFx::StampRomFx(*this, (n & 1) ? ERomFx::Note2 : ERomFx::Note1, NP.X, NP.Y, 18.f * Px, FLinearColor(0.46f, 0.86f, 0.72f, 0.86f * FMath::Sin(PI * NU) * Fade));
	}
}
