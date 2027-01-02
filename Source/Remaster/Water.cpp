// Field moves (Cut, Strength, Rock Smash, Flash check), Surfing, Fishing and still-water reflections.
#include "RemasterGame.h"
#include "Algo/Find.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterWater, Log, All);

namespace
{
constexpr float TILE = 100;
const FIntPoint STEP[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
constexpr int CUT_MOVE = 15, SURF_MOVE = 57, STRENGTH_MOVE = 70, FLASH_MOVE = 148, ROCK_SMASH_MOVE = 249;
constexpr int OLD_ROD = 445, GOOD_ROD = 446, SUPER_ROD = 447;
constexpr int CUT_SPRITE = 108, CUT_SCRIPT = 10004, BOULDER_SCRIPT = 10000, SMASH_SCRIPT = 10018;
constexpr int SPRITE_RIPPLE = 9001, SPRITE_SPLASH = 9002, SPRITE_LURE = 9003, SPRITE_SLASH = 9004, SPRITE_LEAVES = 9005, SPRITE_SHARDS = 9006;
constexpr int SE_CUT = 1651;
constexpr int STRENGTH_FLAG = 2404, PARTNER_FLAG = 2406;

// In Black 2 / Boundless (script 1243), field moves require no Gym Badge; only party knowledge matters.
struct FFieldRule { int Move, Badge; };
constexpr FFieldRule FIELD_RULES[] = {
	{ CUT_MOVE, -1 }, { SURF_MOVE, -1 }, { STRENGTH_MOVE, -1 }, { FLASH_MOVE, -1 }, { ROCK_SMASH_MOVE, -1 },
};

int BadgeRequiredFor(int Move)
{
	for (const FFieldRule& R : FIELD_RULES) if (R.Move == Move) return R.Badge;
	return -1;
}

bool HasBadgeFor(const FStory& S, int Move)
{
	const int B = BadgeRequiredFor(Move);
	return B < 0 || S.Badges.Contains(B);
}

int PartyWithMove(const FStory& S, int Move)
{
	if (!HasBadgeFor(S, Move)) return INDEX_NONE;
	const int Who = S.Party.IndexOfByPredicate([Move](const FMon& M) {
		return M.Moves.ContainsByPredicate([Move](const FSlot& Slot) { return Slot.Move == Move; });
	});
	const int Machine = Move == CUT_MOVE ? 420 : Move == SURF_MOVE ? 422 : Move == STRENGTH_MOVE ? 423 : 0; // in Boundless owning it is enough, then the first one does it (its file 1243 of a/0/5/6)
	return Who == INDEX_NONE && Machine && S.Party.Num() && S.Bag.FindRef(Machine) > 0 ? 0 : Who;
}

bool IsCutTarget(const FFigure& F) { return F.Sprite == CUT_SPRITE || F.Script == CUT_SCRIPT; }
bool IsBoulderTarget(const FFigure& F) { return F.Script == BOULDER_SCRIPT || (F.Sprite >= 8195 && F.Sprite <= 8197); }
bool IsSmashTarget(const FFigure& F, int SmashSprite) { return (SmashSprite > 0 && F.Sprite == SmashSprite) || F.Script == SMASH_SCRIPT; }

UStaticMeshComponent* SpawnBillboardSprite(AActor* Stage, UStaticMesh* Plane, int Sprite, float SizeTiles, float SlopeDeg, FVector At)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Stage);
	C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Stage->GetRootComponent());
	C->SetStaticMesh(Plane); C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	const FString Name = FString::Printf(TEXT("MI_sprite_%d"), Sprite);
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn);
	if (Base)
	{
		auto* Dyn = C->CreateAndSetMaterialInstanceDynamicFromMaterial(0, Base);
		if (Sprite == SPRITE_SLASH || Sprite == SPRITE_SHARDS) Dyn->SetScalarParameterValue(TEXT("Glow"), 0.85f);
	}
	C->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).Rotator());
	C->SetRelativeScale3D(FVector(SizeTiles, SizeTiles / FMath::Cos(FMath::DegreesToRadians(SlopeDeg)), 1));
	C->SetRelativeLocation(At);
	C->RegisterComponent();
	return C;
}
}

bool ARemasterGame::TalkFieldMove()
{
	if (bSurfing || bRiding || FieldMove.Move != EFieldMove::None || Fish.Phase != EFishPhase::None) return false;
	const FIntPoint T = Hero.At + STEP[Hero.Facing];
	if (FFigure* Target = People.FindByPredicate([&](const FFigure& F) { return F.At == T; }))
	{
		if (IsCutTarget(*Target))
		{
			const int Who = PartyWithMove(Story, CUT_MOVE);
			if (Who == INDEX_NONE) { Say({ TEXT("This tree looks like it can be\ncut down!") }); return true; }
			FieldMove = { EFieldMove::Cut, Target->Id, Who, 0, T };
			Question(EAsk::FieldMove, TEXT("This tree looks like it can be\ncut down! Would you like to cut it?"), { TEXT("Yes"), TEXT("No") }, 1);
			return true;
		}
		if (IsBoulderTarget(*Target))
		{
			if (Story.Flags.Contains(STRENGTH_FLAG)) { Say({ TEXT("Strength made it possible to move\nboulders around.") }); return true; }
			const int Who = PartyWithMove(Story, STRENGTH_MOVE);
			if (Who == INDEX_NONE) { Say({ TEXT("It's a big boulder, but a Pok\u00e9mon\nmay be able to push it aside.") }); return true; }
			FieldMove = { EFieldMove::Strength, Target->Id, Who, 0, T };
			Question(EAsk::FieldMove, TEXT("A Pok\u00e9mon may push this boulder.\nWould you like to use Strength?"), { TEXT("Yes"), TEXT("No") }, 1);
			return true;
		}
		if (IsSmashTarget(*Target, SmashSprite))
		{
			const int Who = PartyWithMove(Story, ROCK_SMASH_MOVE);
			if (Who == INDEX_NONE) { Say({ TEXT("It's a rugged boulder, but a Pok\u00e9mon\nmay be able to smash it!") }); return true; }
			FieldMove = { EFieldMove::Smash, Target->Id, Who, 0, T };
			Question(EAsk::FieldMove, TEXT("This boulder looks breakable!\nWould you like to use Rock Smash?"), { TEXT("Yes"), TEXT("No") }, 1);
			return true;
		}
		return false;
	}
	if (bOutside && Ground(T) == '~')
	{
		if (Story.Flags.Contains(PARTNER_FLAG)) { Say({ TEXT("Surf can't be used if you have\nsomeone with you.") }); return true; }
		const int Who = PartyWithMove(Story, SURF_MOVE);
		if (Who != INDEX_NONE)
		{
			FieldMove = { EFieldMove::Surf, -1, Who, 0, T };
			Question(EAsk::FieldMove, TEXT("The water is a deep blue...\nWould you like to surf on it?"), { TEXT("Yes"), TEXT("No") }, 1);
			return true;
		}
	}
	return false;
}

void ARemasterGame::AnswerFieldMove()
{
	if (Chosen != 0 || FieldMove.Move == EFieldMove::None) { FieldMove = {}; return; }
	const FString MonName = Story.Party.IsValidIndex(FieldMove.PartyIdx) ? Dex.Name(Story.Party[FieldMove.PartyIdx]) : TEXT("Pok\u00e9mon");
	const TCHAR* MoveName = FieldMove.Move == EFieldMove::Cut ? TEXT("Cut") : FieldMove.Move == EFieldMove::Strength ? TEXT("Strength")
		: FieldMove.Move == EFieldMove::Smash ? TEXT("Rock Smash") : TEXT("Surf");
	Say({ MonName + TEXT(" used ") + MoveName + TEXT("!") });
	FieldMove.Time = FieldMove.Move == EFieldMove::Cut ? 0.65f : FieldMove.Move == EFieldMove::Smash ? 0.65f : 0.40f;
}

void ARemasterGame::PlayCutFx()
{
	const FIntPoint T = Hero.At + STEP[Hero.Facing];
	Speaker->Play(SE_CUT);
	const FVector LocalAt = FVector(T.X + 0.5f, T.Y + 0.5f, Height(T) + 0.7f) * TILE;
	if (!EffectQuad && Stage)
	{
		EffectQuad = SpawnBillboardSprite(Stage, Plane, SPRITE_SLASH, 2.0f, Slope, LocalAt + FVector(0, 62, 60));
	}
	for (int i = 0; i < 10; ++i)
	{
		const FVector Go(FMath::FRandRange(-85.f, 85.f), FMath::FRandRange(-85.f, 85.f), FMath::FRandRange(90.f, 170.f));
		Sparks.Add({ Base + LocalAt + FVector(0, 0, -25), Go, 0.55f, 0.55f, 10, 220, FLinearColor(0.32f, 0.62f, 0.22f, 0.92f), 4 });
	}
}

void ARemasterGame::PlayCutIn(int PartyIdx)
{
	Speaker->Move(CUT_MOVE);
	const FVector At = Feet() + FVector(0, 0, 80);
	for (int i = 0; i < 12; ++i)
	{
		const float A = i * PI / 6;
		Sparks.Add({ At, FVector(FMath::Cos(A), FMath::Sin(A), 0.35f) * 180, 0.35f, 0.35f, 12, 0, FLinearColor(0.85f, 0.95f, 1.f, 0.85f), 2 });
	}
}

void ARemasterGame::TickFieldMove(float Seconds)
{
	const float Was = FieldMove.Time;
	FieldMove.Time -= Seconds;
	const FVector LocalTarget = FVector(FieldMove.Target.X + 0.5f, FieldMove.Target.Y + 0.5f, Height(FieldMove.Target)) * TILE;
	const FVector TargetAt = Base + LocalTarget;
	if (Was >= 0.64f && FieldMove.Move == EFieldMove::Cut)
	{
		Speaker->Play(SE_CUT);
		EffectQuad = SpawnBillboardSprite(Stage, Plane, SPRITE_SLASH, 2.2f, Slope, LocalTarget + FVector(0, 68, 115));
	}
	else if (Was >= 0.64f && FieldMove.Move == EFieldMove::Smash)
	{
		Speaker->Play(SE_STRONG); Jolt = 0.8f;
		EffectQuad = SpawnBillboardSprite(Stage, Plane, SPRITE_SHARDS, 2.3f, Slope, LocalTarget + FVector(0, 68, 120));
	}
	else if (Was >= 0.39f && FieldMove.Move == EFieldMove::Strength)
	{
		Speaker->Play(SE_STRONG); Jolt = 0.55f;
		Story.Flags.Add(STRENGTH_FLAG);
	}
	if (EffectQuad)
	{
		if (auto* D = Cast<UMaterialInstanceDynamic>(EffectQuad->GetMaterial(0)))
			D->SetScalarParameterValue(TEXT("Frame"), FMath::Clamp(int((0.65f - FieldMove.Time) / 0.16f), 0, 3));
		else if (UMaterialInterface* M = EffectQuad->GetMaterial(0))
		{
			auto* Dyn = EffectQuad->CreateAndSetMaterialInstanceDynamicFromMaterial(0, M);
			Dyn->SetScalarParameterValue(TEXT("Frame"), 0);
		}
	}
	if (FieldMove.Move == EFieldMove::Cut && Was > 0.32f && FieldMove.Time <= 0.32f)
	{
		for (int i = 0; i < 12; ++i)
			Sparks.Add({ TargetAt + FVector(0, 0, 40), FVector(FMath::FRandRange(-95.f, 95.f), FMath::FRandRange(-95.f, 95.f), FMath::FRandRange(100.f, 185.f)), 0.55f, 0.55f, 10, 220, FLinearColor(0.32f, 0.64f, 0.22f, 0.92f), 4 });
		Vanish(FieldMove.ActorId);
	}
	if (FieldMove.Move == EFieldMove::Smash && Was > 0.32f && FieldMove.Time <= 0.32f)
	{
		for (int i = 0; i < 12; ++i)
			Sparks.Add({ TargetAt + FVector(0, 0, 35), FVector(FMath::FRandRange(-115.f, 115.f), FMath::FRandRange(-115.f, 115.f), FMath::FRandRange(110.f, 210.f)), 0.5f, 0.5f, 11, 320, FLinearColor(0.45f, 0.42f, 0.38f, 0.95f), 0 });
		Vanish(FieldMove.ActorId);
	}
	if (FieldMove.Time > 0) return;

	if (EffectQuad) { EffectQuad->DestroyComponent(); EffectQuad = nullptr; }
	const EFieldMove DoneMove = FieldMove.Move;
	const FIntPoint Target = FieldMove.Target;
	const int PartyIdx = FieldMove.PartyIdx;
	FieldMove = {};
	if (DoneMove == EFieldMove::Strength) Say({ TEXT("Strength made it possible to move\nboulders around!") });
	else if (DoneMove == EFieldMove::Surf) MountSurf(PartyIdx, Target);
}

// Route 13's holes in the floor, two tiles by two: where, who the boulder is, and the flag of our own that it lies in there
struct FHole { int Zone; FIntPoint At; int Boulder, Flag; bool Has(FIntPoint T) const { return T.X >= At.X && T.X < At.X + 2 && T.Y >= At.Y && T.Y < At.Y + 2; } };
static const FHole HOLES[] = { { 370, { 46, 14 }, 0, 0xF110 }, { 370, { 48, 91 }, 1, 0xF111 } };

void ARemasterGame::FillHoles()
{
	for (const FHole& H : HOLES) if (H.Zone == Zone && Story.Flags.Contains(H.Flag))
	{
		Vanish(H.Boulder); for (int i = 0; i < 4; i++) Blocked[H.At.Y + i / 2][H.At.X + i % 2] = '.';
		auto* Rock = NewObject<UStaticMeshComponent>(Stage); Rock->SetMobility(EComponentMobility::Movable); Rock->SetupAttachment(Stage->GetRootComponent()); Rock->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("boulder")))); Rock->SetCollisionEnabled(ECollisionEnabled::NoCollision); Rock->RegisterComponent(); if (!Rock->GetStaticMesh()) continue;
		const FBox Box = Rock->GetStaticMesh()->GetBoundingBox(); const float Big = 1.95f * TILE / FMath::Max(1.f, float(Box.GetSize().X)); Rock->SetRelativeScale3D(FVector(Big, Big, Big * 0.5f));
		Rock->SetRelativeLocation(FVector(H.At.X + 1, H.At.Y + 1, Height(H.At) + 0.06f) * TILE - FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z * 0.5f) * Big); // its top is the floor now
	}
}

bool ARemasterGame::TryPushBoulder(FIntPoint To, int Way)
{
	if (!Story.Flags.Contains(STRENGTH_FLAG)) return false;
	FFigure* B = People.FindByPredicate([&](const FFigure& F) { return F.At == To && IsBoulderTarget(F); });
	if (!B || B->Busy()) return false;
	const FIntPoint Next = To + STEP[Way];
	if (const FHole* H = Algo::FindByPredicate(HOLES, [&](const FHole& Q) { return Q.Zone == Zone && Q.Has(Next) && !Story.Flags.Contains(Q.Flag); }))
	{
		Count(10031); Story.Flags.Add(H->Flag); FillHoles(); Hero.From = Hero.At; Hero.At = To; Hero.Speed = 4.5f; Hero.Moving = 1; Follow(Hero.From); Speaker->Play(SE_BUMP); Jolt = 0.4f; return true;
	}
	if (!Free(Next) || Hero.At == Next) return false;
	Count(10031); B->From = B->At; B->At = Next; B->Speed = 4.5f; B->Moving = 1;
	Hero.From = Hero.At; Hero.At = To; Hero.Speed = 4.5f; Hero.Moving = 1; Follow(Hero.From);
	Speaker->Play(SE_BUMP); Jolt = 0.25f;
	const FVector At = Base + FVector(Next.X + 0.5f, Next.Y + 0.5f, Height(Next) + 0.05f) * TILE;
	for (int i = 0; i < 6; ++i)
		Sparks.Add({ At, FVector(FMath::FRandRange(-45.f, 45.f), FMath::FRandRange(-45.f, 45.f), FMath::FRandRange(25.f, 65.f)), 0.35f, 0.35f, 10, 80, FLinearColor(0.55f, 0.48f, 0.38f, 0.65f), 0 });
	return true;
}

void ARemasterGame::MountSurf(int PartyIdx, FIntPoint To)
{
	if (bSurfing || Ground(To) != '~') return;
	bRiding = false; bSurfing = true; SurfTime = 0; SurfRippleLeft = 0;
	DressHero();
	if (!SurfMount && Stage)
	{
		SurfMount = NewObject<UStaticMeshComponent>(Stage);
		SurfMount->SetMobility(EComponentMobility::Movable); SurfMount->SetupAttachment(Stage->GetRootComponent());
		SurfMount->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *ModelPath(TEXT("hero_ride"))));
		SurfMount->SetCollisionEnabled(ECollisionEnabled::NoCollision); SurfMount->SetCastShadow(true); SurfMount->RegisterComponent();
	}
	Hero.From = Hero.At; Hero.At = To; Hero.Hop = Hero.HopFor = 0.34f; Hero.Speed = 1 / 0.34f; Hero.Moving = 1; Follow(Hero.From);
	Speaker->Play(SE_WEAK);
	if (SurfingTune >= 0) Speaker->Music(FieldMusic(), true);
	const FVector SplashAt = Base + FVector(To.X + 0.5f, To.Y + 0.5f, Height(To) + 0.05f) * TILE;
	for (int i = 0; i < 8; ++i)
		Sparks.Add({ SplashAt, FVector(FMath::FRandRange(-75.f, 75.f), FMath::FRandRange(-75.f, 75.f), FMath::FRandRange(60.f, 140.f)), 0.40f, 0.40f, 9, 210, FLinearColor(0.75f, 0.88f, 0.96f, 0.85f), 0 });
	UE_LOG(LogRemasterWater, Display, TEXT("surf mounted in zone %d -> %d,%d"), Zone, To.X, To.Y);
}

void ARemasterGame::DismountSurf(FIntPoint To)
{
	if (!bSurfing) return;
	bSurfing = false;
	if (SurfMount) { SurfMount->DestroyComponent(); SurfMount = nullptr; }
	DressHero();
	Hero.From = Hero.At; Hero.At = To; Hero.Hop = Hero.HopFor = 0.32f; Hero.Speed = 1 / 0.32f; Hero.Moving = 1; Follow(Hero.From);
	Speaker->Music(FieldMusic(), true);
	UE_LOG(LogRemasterWater, Display, TEXT("surf dismounted in zone %d -> %d,%d"), Zone, To.X, To.Y);
}

bool ARemasterGame::UseRod(int Item)
{
	if (!bOutside || Hero.Busy() || FieldMove.Move != EFieldMove::None || Fish.Phase != EFishPhase::None) return false;
	const FIntPoint Spot = Hero.At + STEP[Hero.Facing];
	const bool bWater = Ground(Spot) == '~' && !People.ContainsByPredicate([&](const FFigure& F) { return F.At == Spot; });
	if (!bWater) { Say({ TEXT("You can't use that here.") }); return true; }
	if (OnShow == EScreen::Bag) { Turn(EScreen::None); bMenu = false; }
	bRiding = false; bFishing = true; DressHero();
	const FVector BobAt = FVector(Spot.X + 0.5f, Spot.Y + 0.5f, Height(Spot)) * TILE + FVector(0, 0, 54.f);
	BobberQuad = SpawnBillboardSprite(Stage, Plane, SPRITE_LURE, 1.0f, Slope, BobAt);
	Fish = { EFishPhase::Cast, Item, 0.45f, 0, Spot, Luck.RandHelper(100) < 88 };
	UE_LOG(LogRemasterWater, Display, TEXT("fishing cast item %d at %d,%d"), Item, Spot.X, Spot.Y);
	return true;
}

void ARemasterGame::TickFishing(float Seconds)
{
	const auto EndFish = [&](const TArray<FString>& Msg, bool bEncounter = false)
	{
		if (BobberQuad) { BobberQuad->DestroyComponent(); BobberQuad = nullptr; }
		Hero.BubbleLeft = 0; bFishing = false; DressHero();
		const FIntPoint Spot = Fish.Spot;
		Fish = {};
		if (bEncounter)
		{
			WildKind = 2;
			if (Dex.FishWild.Contains(Zone)) Seek();
			else { Met = Dex.Meet(Luck, Zone, 2); bMet = true; Seek(); }
			UE_LOG(LogRemasterWater, Display, TEXT("fishing battle started at %d,%d"), Spot.X, Spot.Y);
		}
		else Say(Msg);
	};

	const FVector BobAt = FVector(Fish.Spot.X + 0.5f, Fish.Spot.Y + 0.5f, Height(Fish.Spot)) * TILE + FVector(0, 0, 54.f);
	const FVector RippleAt = Base + BobAt - FVector(0, 0, 52.f);
	if (Fish.Phase == EFishPhase::Cast)
	{
		Fish.Timer -= Seconds; Pose(Hero, false);
		if (BobberQuad)
		{
			const float T = FMath::Clamp(1 - Fish.Timer / 0.45f, 0.f, 1.f);
			BobberQuad->SetRelativeLocation(FMath::Lerp(Place(Hero) + FVector(0, 0, 50), BobAt, T) + FVector(0, 0, FMath::Sin(T * PI) * 55));
		}
		if (Fish.Timer <= 0)
		{
			Fish.Phase = EFishPhase::Wait;
			Fish.Timer = Luck.FRandRange(1.1f, 2.1f);
			Sparks.Add({ RippleAt, FVector::ZeroVector, 0.45f, 0.45f, 20, 0, FLinearColor(0.72f, 0.88f, 0.96f, 0.65f), 6 });
		}
		return;
	}
	if (Fish.Phase == EFishPhase::Wait)
	{
		Fish.Timer -= Seconds; Pose(Hero, false);
		if (BobberQuad)
		{
			BobberQuad->SetRelativeLocation(BobAt + FVector(0, 0, FMath::Sin(GetWorld()->GetTimeSeconds() * 5) * 3.f));
			if (auto* D = Cast<UMaterialInstanceDynamic>(BobberQuad->GetMaterial(0)))
				D->SetScalarParameterValue(TEXT("Frame"), int(GetWorld()->GetTimeSeconds() * 5) % 3);
			else if (UMaterialInterface* M = BobberQuad->GetMaterial(0))
				BobberQuad->CreateAndSetMaterialInstanceDynamicFromMaterial(0, M)->SetScalarParameterValue(TEXT("Frame"), 0);
		}
		if (Confirm()) return EndFish({ TEXT("Reeled it in too quickly!") });
		if (Cancel()) return EndFish({});
		if (Fish.Timer <= 0)
		{
			if (!Fish.bBite) return EndFish({ TEXT("Not even a nibble...") });
			Fish.Phase = EFishPhase::Bite; Fish.Window = 1.35f;
			Hero.Bubble = '!'; Hero.BubbleLeft = 1.35f;
			Speaker->Play(SE_YES);
			Sparks.Add({ RippleAt, FVector::ZeroVector, 0.45f, 0.45f, 26, 0, FLinearColor(0.82f, 0.94f, 1.f, 0.85f), 6 });
		}
		return;
	}
	if (Fish.Phase == EFishPhase::Bite)
	{
		Fish.Window -= Seconds; Pose(Hero, false);
		if (BobberQuad) BobberQuad->SetRelativeLocation(BobAt + FVector(0, 0, -6 + FMath::Sin(GetWorld()->GetTimeSeconds() * 28) * 5.f));
		if (Confirm())
		{
			Fish.Phase = EFishPhase::Done; Fish.Timer = 0.05f;
			Say({ TEXT("Oh! A bite!"), TEXT("Landed a Pok\u00e9mon!") });
			Hero.BubbleLeft = 0;
			return;
		}
		if (Fish.Window <= 0) return EndFish({ TEXT("Reeled it in too late!") });
		return;
	}
	if (Fish.Phase == EFishPhase::Done)
	{
		if (BobberQuad) { BobberQuad->DestroyComponent(); BobberQuad = nullptr; }
		if (!Pages.Num()) EndFish({}, true);
	}
}

void ARemasterGame::UpdateSurfVisuals(float Seconds)
{
	if (!bSurfing || !Stage) return;
	SurfTime += Seconds;
	const float Bob = Hero.Hop > 0 ? 0.f : FMath::Sin(SurfTime * 4.f) * 4.5f;
	if (SurfMount)
	{
		static const float Yaws[] = { 180.f, 0.f, 90.f, -90.f };
		SurfMount->SetRelativeLocation(Place(Hero) + FVector(0, 0, 18.f + Bob));
		SurfMount->SetRelativeRotation(FRotator(0, Yaws[Hero.Facing], 0));
	}
	if (Hero.Quad) Pose(Hero, Hero.Moving > 0);
	if ((SurfRippleLeft -= Seconds) <= 0 && Floor(Hero).Key == '~')
	{
		SurfRippleLeft = Hero.Moving > 0 ? 0.16f : 0.45f;
		const FVector At = Place(Hero) + FVector(0, 0, 2.f);
		Sparks.Add({ At, FVector::ZeroVector, 0.42f, 0.42f, Hero.Moving > 0 ? 22.f : 28.f, 0, FLinearColor(0.74f, 0.88f, 0.96f, 0.55f), 6 });
	}
}

void ARemasterGame::UpdateWaterEffects(float Seconds)
{
	if (!bOutside || !Stage || FParse::Param(FCommandLine::Get(), TEXT("NoWaterFx"))) return;
	static UMaterialInterface* ReflectBase = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/M_SpriteReflect.M_SpriteReflect"), nullptr, LOAD_NoWarn);
	if (!ReflectBase) return; ReflectBase->AddToRoot(); // nothing else holds it in a room without water, and Unreal would clear it away
	const auto SyncReflect = [&](FFigure& F)
	{
		const FIntPoint T = F.At;
		const bool bNearWater = F.Quad && F.Quad->IsVisible() && !F.Quad->bHiddenInGame && F.Frames > 1 && (Ground(T) == '~' || Ground(T + STEP[SOUTH]) == '~');
		if (!bNearWater) { if (F.Reflect) F.Reflect->SetVisibility(false); return; }
		if (!F.Reflect)
		{
			F.Reflect = NewObject<UStaticMeshComponent>(Stage);
			F.Reflect->SetMobility(EComponentMobility::Movable); F.Reflect->SetupAttachment(Stage->GetRootComponent());
			F.Reflect->SetStaticMesh(Plane); F.Reflect->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			F.Reflect->SetCastShadow(false);
			auto* Dyn = F.Reflect->CreateAndSetMaterialInstanceDynamicFromMaterial(0, ReflectBase);
			if (UTexture* Tex = F.bShiny ? ShinyPicture(FString::Printf(TEXT("w%d"), F.Sprite)) : LoadObject<UTexture>(nullptr, *(F.Id == 253 ? FString::Printf(TEXT("/Game/Boundless/mons/T_w%d.T_w%d"), F.Sprite, F.Sprite) : FString::Printf(TEXT("/Game/Boundless/sprites/T_%d.T_%d"), F.Sprite, F.Sprite)), nullptr, LOAD_NoWarn))
				Dyn->SetTextureParameterValue(TEXT("Tex"), Tex);
			if (&F == &Hero) if (UTexture2D* Skin = AvatarArt(F.Sprite)) Dyn->SetTextureParameterValue(TEXT("Tex"), Skin);
			Dyn->SetScalarParameterValue(TEXT("Frames"), F.Frames);
			F.Reflect->RegisterComponent();
		}
		if (auto* Dyn = Cast<UMaterialInstanceDynamic>(F.Reflect->GetMaterial(0)))
		{
			float FrameVal = 0, FlipVal = 0;
			if (F.Look) { F.Look->GetScalarParameterValue(TEXT("Frame"), FrameVal); F.Look->GetScalarParameterValue(TEXT("Flip"), FlipVal); }
			Dyn->SetScalarParameterValue(TEXT("Frame"), FrameVal); Dyn->SetScalarParameterValue(TEXT("Flip"), FlipVal);
		}
		const FIntPoint WaterTile = Ground(T) == '~' ? T : T + STEP[SOUTH];
		const float Z = Height(WaterTile) * TILE + 2.5f;
		const FVector P = Place(F);
		F.Reflect->SetVisibility(true);
		F.Reflect->SetRelativeScale3D(FVector(F.Size.X, F.Size.Y * 0.68f, 1));
		F.Reflect->SetRelativeLocation(FVector(P.X, P.Y + (Ground(T) == '~' ? 52.f : 65.f), Z));
	};
	SyncReflect(Hero);
	SyncReflect(Buddy); for (FFigure& F : People) SyncReflect(F);
}

void ARemasterGame::SpawnWaterTests()
{
	FString At;
	if (FParse::Value(FCommandLine::Get(), TEXT("-Boulder="), At, false))
	{
		TArray<FString> P; At.ParseIntoArray(P, TEXT(","));
		if (P.Num() >= 2) { Appear(249, 8197, { FCString::Atoi(*P[0]), FCString::Atoi(*P[1]) }, SOUTH); if (FFigure* B = Who(249)) B->Script = BOULDER_SCRIPT; }
	}
	if (SmashSprite > 0 && FParse::Value(FCommandLine::Get(), TEXT("-Smash="), At, false))
	{
		TArray<FString> P; At.ParseIntoArray(P, TEXT(","));
		if (P.Num() >= 2) { Appear(248, SmashSprite, { FCString::Atoi(*P[0]), FCString::Atoi(*P[1]) }, SOUTH); if (FFigure* R = Who(248)) R->Script = SMASH_SCRIPT; }
	}
}

void ARemasterGame::CheckWater()
{
	int Wrong = 0;
	const auto Check = [&](bool bOk, const TCHAR* What) { if (!bOk) { ++Wrong; UE_LOG(LogRemasterWater, Error, TEXT("water check: %s"), What); } };
	FStory Able; Able.Party.SetNum(2); Check(PartyWithMove(Able, CUT_MOVE) == INDEX_NONE, TEXT("nobody can cut")); Able.Bag.Add(420, 1); Check(PartyWithMove(Able, CUT_MOVE) == 0 && PartyWithMove(Able, SURF_MOVE) == INDEX_NONE, TEXT("the machine is enough"));
	Able.Party[1].Moves.Add({ CUT_MOVE, 1 }); Check(PartyWithMove(Able, CUT_MOVE) == 1, TEXT("who knows it goes first"));
	Check(RidingSprite > 0 && RidingTune >= 0, TEXT("bicycle sprite and music"));
	Check(SurfingSprite > 0 && SurfingTune >= 0 && FishingSprite > 0, TEXT("surf/fishing sprite and music"));
	Check(Dex.SurfWild.Contains(427) && Dex.SurfWild.Contains(437) && Dex.SurfWild.Contains(446) && Dex.FishWild.Contains(446), TEXT("surf and fishing encounter tables"));
	Check(Dex.SurfWild.Find(446) && Dex.SurfWild[446].Seasons.Num() == 4, TEXT("seasonal surf table on Route 20"));

	for (const auto& P : Data->GetObjectField(TEXT("scenes"))->Values)
	{
		const int Z = FCString::Atoi(*FString(P.Key)); const FObj S = P.Value->AsObject();
		const TArray<FString> Walls = [&] { TArray<FString> R; for (const auto& V : S->GetArrayField(TEXT("blocked"))) R.Add(V->AsString()); return R; }();
		const int W = S->GetIntegerField(TEXT("w")), H = S->GetIntegerField(TEXT("h"));
		const int X0 = S->GetIntegerField(TEXT("x0")), Z0 = S->GetIntegerField(TEXT("z0"));
		for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x)
		{
			if (Walls[y][x] != '~') continue;
			for (const FIntPoint D : { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) })
			{
				const int Nx = x + D.X, Ny = y + D.Y;
				if (Nx >= 0 && Nx < W && Ny >= 0 && Ny < H) continue;
				bool bLeadsOut = false;
				for (const auto& V : S->GetArrayField(TEXT("beside")))
				{
					const FObj B = V->AsObject(); const int Bx = B->GetIntegerField(TEXT("x")), Bz = B->GetIntegerField(TEXT("z"));
					if (Nx < Bx || Nx >= Bx + 32 || Ny < Bz || Ny >= Bz + 32) continue;
					const FObj There = Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(B->GetIntegerField(TEXT("to"))));
					const int Tx = Nx + X0 - There->GetIntegerField(TEXT("x0")), Ty = Ny + Z0 - There->GetIntegerField(TEXT("z0"));
					const auto& TW = There->GetArrayField(TEXT("blocked"));
					if (TW.IsValidIndex(Ty) && TW[Ty]->AsString().IsValidIndex(Tx) && TW[Ty]->AsString()[Tx] == '~') bLeadsOut = true;
				}
				if (bLeadsOut) UE_LOG(LogRemasterWater, Display, TEXT("surf crossing: zone %d (%d,%d) connects to adjacent ~"), Z, x, y);
			}
		}
	}
	for (const int Z : { 427, 437, 444, 445, 446, 448, 456 })
	{
		for (int K : { 1, 2 })
		{
			const FMon M = Dex.Meet(Luck, Z, K);
			Check(Dex.Pictures.Contains(M.Index) && M.Level > 0, *FString::Printf(TEXT("zone %d kind %d mon %d has picture"), Z, K, M.Index));
		}
	}
	Check(BadgeRequiredFor(CUT_MOVE) < 0 && BadgeRequiredFor(SURF_MOVE) < 0 && BadgeRequiredFor(STRENGTH_MOVE) < 0 && BadgeRequiredFor(ROCK_SMASH_MOVE) < 0, TEXT("BW2 field moves require 0 badges"));
	UE_LOG(LogRemasterWater, Display, TEXT("water check: %d wrong"), Wrong);
}
