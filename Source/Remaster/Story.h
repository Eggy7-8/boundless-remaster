// Runs the ROM's own story scripts, command by command, from extracted/game/story.json.
#pragma once
#include "CoreMinimal.h"
#include "Battle.h"

class ARemasterGame; class FJsonObject;

// What the story remembers
struct FStory
{
	TSet<int> Flags, Beaten, Badges; TMap<int, int> Vars, Bag; int Money = 0, Difficulty = 1; FString Name = TEXT("Nate");
	TArray<FMon> Party; int RestZone = 428; FIntPoint RestAt = FIntPoint(13, 5); // Rest: where they were healed last, and wake up after a lost battle
	struct { bool bOn = false, bMoves = true; int Sprite = 0, Script = 0; } Friend; // who walks behind the player
};

struct FStoryFile { TArray<uint8> Code; };
struct FCommand { FString Name, Form; };

class FRunner
{
public:
	FRunner(ARemasterGame& G, bool bAtOnce = false) : Game(G), bNow(bAtOnce) {}
	bool Start(int Script, int WithPerson = -1); // by its number in this zone, or a shared one
	void Run(float Seconds);
	bool On() const { return bOn; }
private:
	struct FPlace { int File = 0, Text = 0, At = 0; TArray<int> Back; };
	enum class EWait { No, Time, Message, Choice, Walk, Fade, Zone, Camera, Sound, Battle, Shop };
	ARemasterGame& Game; bool bNow = false, bOn = false; EWait Wait = EWait::No; float Left = 0;
	TArray<FPlace> Places; TArray<int> Stack; TMap<int, int> Local; TMap<int, FString> Words; int X = 0, Y = 0, Person = -1, Next = 0, Answer = 0;
	bool Find(int Script, FPlace& Out) const;
	bool Ready(float Seconds);
	void Step();
	void End();
	void Message(int Text, int Number);
	void Move(int Zone, int X, int Z, int Facing);
	TArray<FString> Pages(int Text, int Number) const;
	int& Var(int Number);
	int Pop() { return Stack.Num() ? Stack.Pop() : 0; }
	FString Name(const TCHAR* Kind, int Number) const;
	static bool Compare(int How, int A, int B);
};
