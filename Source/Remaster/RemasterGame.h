// Aspertia City, the first piece: reads extracted/game/scenes.json and the imported assets, and runs the field.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "RemasterGame.generated.h"

class FJsonObject; class UStaticMesh; class UStaticMeshComponent; class UMaterialInstanceDynamic; class UCameraComponent; class UTexture2D;

// Directions as the ROM numbers them
enum { NORTH, SOUTH, WEST, EAST };

struct FFigure
{
	FIntPoint At = FIntPoint::ZeroValue, From = FIntPoint::ZeroValue;
	int Facing = SOUTH, Home = SOUTH, Frames = 0, Steps = 0;
	float Nudge = 0; // cm nearer: two in one plane would paint their empty pixels over each other
	float Moving = 0, Speed = 0; // tiles left in this step, tiles a second
	FVector2D Size = FVector2D(2, 2); // in tiles
	TArray<FString> Says;
	TArray<int> Ways; bool bWalks = false; FIntPoint Start = FIntPoint::ZeroValue, Area = FIntPoint::ZeroValue; float Wait = 1; // turns or walks by itself
	UStaticMeshComponent* Quad = nullptr; UMaterialInstanceDynamic* Look = nullptr;
};
struct FDoor { int To, Door, Way, X, Z, W, H; };
struct FSign { FIntPoint At; TArray<FString> Says; };

UCLASS()
class ARemasterGame : public AGameModeBase
{
	GENERATED_BODY()
public:
	ARemasterGame();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;

	// What the HUD draws
	TArray<FString> Pages; int Page = 0; float Shown = 0, Opened = 0;
	bool bMenu = false; int Row = 0; float MenuOpen = 0, Fade = 0;
	bool bPlayStationLayout = true; // cross confirms; off: circle confirms, where Nintendo's A is
	TArray<FString> MenuRows() const;
	FString Named(const FString& Text) const;
	int Letters(const FString& Text) const { return Named(Text).Len(); }
	struct FGlyph { int Index = 0, Left = 0, Step = 6; };
	TMap<TCHAR, FGlyph> Font; FIntPoint Cell = FIntPoint(12, 15);

private:
	UPROPERTY() TObjectPtr<UStaticMesh> Plane;
	UPROPERTY() TObjectPtr<AActor> Stage;
	UPROPERTY() TObjectPtr<AActor> Eye;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	TSharedPtr<FJsonObject> Data;
	int Zone = 0, Width = 0, Depth = 0; FBox2D Room; bool bOutside = true;
	TArray<FString> Blocked; TArray<TArray<float>> Heights; TArray<FFigure> People; TArray<FSign> Signs; TArray<FDoor> Doors;
	FFigure Hero; FFigure* Talking = nullptr; float Held = 0, CameraHeight = 0; int Going = -1; FIntPoint Arrive; int ArriveFacing = SOUTH;

	void Load(int NewZone, FIntPoint At, int Facing);
	void Light();
	void Dress(FFigure& F, int Sprite);
	void Pose(FFigure& F, bool bRunning);
	FVector Place(const FFigure& F) const;
	float Height(FIntPoint T) const;
	bool Free(FIntPoint T) const;
	bool Enter(FIntPoint T);
	void Say(const TArray<FString>& What);
	void Talk();
	void Walk(float Seconds);
	void Live(FFigure& F, float Seconds, bool bFree);
	void Look(float Seconds);
	int Wanted() const;
	bool Down(FName A, FName B, FName C = NAME_None) const;
	bool Pressed(FName A, FName B, FName C = NAME_None) const;
	bool Confirm() const; bool Cancel() const; bool Running() const;

	// -Play="R5 U3 A S:name": presses the controller's buttons by itself, for tests without a window
	TArray<FString> Script; float ScriptWait = 0; FName ScriptKey; FIntPoint ScriptGoal; int ScriptSteps = 0; int Counted = 0; double CountedFrom = 0; float Slowest = 0;
	void RunScript(float Seconds);
	void Press(FName Key, bool bDown);
};

UCLASS()
class ARemasterHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
private:
	void Box(float X, float Y, float W, float H, float Corner, float Alpha);
	void Write(const FString& Text, float X, float Y, int Scale, int Count, float Alpha);
	UTexture2D* Art(const TCHAR* Name);
	UPROPERTY() TMap<FName, TObjectPtr<UTexture2D>> Arts;
};
