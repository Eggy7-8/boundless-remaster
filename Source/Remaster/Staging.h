// A scene with a stage of its own over the game: Professor Juniper's opening (Opening.cpp), Bianca's case with the first Pokemon (Starters.cpp).
#pragma once
#include "CoreMinimal.h"

class ARemasterGame; class ARemasterHUD; class FJsonObject; class UStaticMeshComponent;

// The board to write a name on: with the controller, the arrows or the keyboard's own letters. For the player (Opening.cpp) and for Pokemon (Nickname.cpp)
struct FNameBoard
{
	static constexpr int LINES = 7;
	FString Typed; int Longest = 7, Across = 9, Down = LINES; bool bNeeded = true; // Down LINES: the row with BACK and OK; bNeeded: OK wants a letter
	bool Type(ARemasterGame& G); // true: OK
	void Draw(ARemasterHUD& On, int S, float X, float Y, const FString& Title, float Clock, float A) const; // 232 by 218 of the letters' pixels
};

struct FStaging
{
	struct FShot { FVector At; float Down, Sharp, Blur; }; // Sharp: how far off the picture is in focus
	FStaging(ARemasterGame& Game) : G(Game) {}
	virtual ~FStaging() {}
	virtual bool Tick(float Seconds) = 0;
	virtual bool IsNaming() const { return false; } // false: it is over
	virtual FShot Shot() const = 0; // what the camera is drawn to
	virtual void Draw(ARemasterHUD& On, int S) = 0;
	virtual void Look(float Seconds);
	static TUniquePtr<FStaging> Opening(ARemasterGame& G); // nothing when convert/opening.py was not run
	static TUniquePtr<FStaging> Starters(ARemasterGame& G);
	static TUniquePtr<FStaging> Crossing(ARemasterGame& G); // Castelia.cpp: the ship comes into Castelia's harbour
	static TUniquePtr<FStaging> Flight(ARemasterGame& G, bool bBack = false); // Castelia.cpp: Skyla's plane leaves Mistralton, or Lentimas on its way back
	static TUniquePtr<FStaging> Ice(ARemasterGame& G); // Castelia.cpp: Team Plasma's frigate over Opelucid
	static TUniquePtr<FStaging> Sailing(ARemasterGame& G); // Port.cpp: to another region, and the desk there
	static TUniquePtr<FStaging> Call(ARemasterGame& G, int Number); // Call.cpp: someone calls on the Xtransceiver
	static TUniquePtr<FStaging> Award(ARemasterGame& G, int Badge); // Card.cpp: a badge is won
protected:
	ARemasterGame& G; TSharedPtr<FJsonObject> Data; int Step = 0; float Time = 0, Clock = 0, Rate = 1.6f; FShot Lens; bool bCut = true; // Time: since this step began; Rate: how fast the camera follows
	bool Read(); TArray<FString> Said(const TCHAR* Key) const;
	void Go(int To) { Step = To; Time = 0; }
	bool Past(float T, float Seconds) const { return Time >= T && Time - Seconds < T; }
	void Stand(UStaticMeshComponent* C, FVector2D Pixels, float Cm, FVector Feet, float Tilt = 0) const; // Cm: to a pixel
	void Flash(FVector At, float Size); void Dust(FVector At, float Size); // as a Ball opens; where something lands. Size: 1 for one a metre tall
};
