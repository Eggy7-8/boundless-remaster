#pragma once

#include "CoreMinimal.h"
#include "Battle.h"

class AActor;
class ARemasterGame;
class ARemasterHUD;
class UMaterialInstanceDynamic;
class UProceduralMeshComponent;
class UStaticMeshComponent;
class UTexture;

inline const FLinearColor SHINY_INK(0.9f, 0.42f, 0.02f); // a shiny Pokemon's star
// Curated 8x8 ROM battle/field particle atlas (ui/rom_fx.png, 32x32 cells).
enum class ERomFx : uint8
{
	Flame0 = 0, Flame1, Flame2, BFlame0, BFlame1, Bolt0, Bolt1, WaterDrop,
	Bubble, Leaf, LeafBite, Petal, Stone, SharpRock, FangUp, FangDn,
	Claw3, Crescent, Fist, SlapRed, Foot, Star, Sparkle, Dust,
	Ring, Swirl, Angel, Heart, Duck, SleepZ, Mist, Smoke,
	Poison0, Poison1, Spike, Roots, ShadowOrb, Bell, Note1, Note2,
	Eye, Anger, Burst, Bee, RedX, SunGear, Starburst, Gift,
	EvoGlow, EvoSwirl, HealRing, Boom, Fireball, Frost, Icicle, GSlash,
	Egg, Spoon, GhostFace, CRing, SlapBlk, Arc, Seal, WhiteOrb
};

struct FBattleFieldFx
{
	void Reset(const ARemasterGame& G, AActor* Stage);
	void Close();
	void Apply(const ARemasterGame& G, const FBattleFieldSnap& S);
	void OnShow(const ARemasterGame& G, const FShow& S);
	void Tick(ARemasterGame& G, float Seconds);
	void DrawBack(ARemasterHUD& H, const ARemasterGame& G, int Scale) const;
	void DrawFront(ARemasterHUD& H, const ARemasterGame& G, int Scale) const;

	static void StampRomFx(ARemasterHUD& H, ERomFx Slot, float Cx, float Cy, float Size, FLinearColor Ink = FLinearColor::White, bool bFlipX = false);
	static bool MoveLight(const ARemasterGame& G, FVector& At, FLinearColor& Ink, float& Power); // the light a move throws at this moment
	static UTexture* RomFxTex(const ARemasterHUD& H);

bool Confused(int Who) const { return State.Mon[Who].bConfused; }
private:
	AActor* StageActor = nullptr;
	FBattleFieldSnap State;
	float Clock = 0, MorphLeft[4] = {}, DollHit[4] = {}, DollScale[4] = {}, LevelLeft[4] = {}, ShineLeft[4] = {};
	uint8 LastLand = 255;
	uint16 LastScreens[2] = { 0xFFFF, 0xFFFF };

	UStaticMeshComponent* TerrainQuad = nullptr;
	UMaterialInstanceDynamic* TerrainMat = nullptr;
	UProceduralMeshComponent* ScreenMesh[2] = {};
	UMaterialInstanceDynamic* ScreenMat[2] = {};
	UStaticMeshComponent* DollQuad[4] = {};
	class UPointLightComponent* MoveLamp = nullptr;

	void RebuildTerrainMesh(const ARemasterGame& G);
	void RebuildScreenMesh(const ARemasterGame& G, int Side);
};
