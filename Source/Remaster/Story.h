// Runs the ROM's own story scripts, command by command, from extracted/game/story.json.
#pragma once
#include "CoreMinimal.h"
#include "Eggs.h"
#include "Games.h"

class ARemasterGame; class FJsonObject;

constexpr int HABITATS = 0xF100; // a flag of our own, past those of the Town Map: the Pokedex has its Habitat List
constexpr int BOXES = 24, BOX_SIZE = 30, PARTY = 10000; // a place for a Pokemon: box * BOX_SIZE + slot, or PARTY + its place in the party

// What the story remembers
enum { WHITE2 = 22, BLACK2 = 23, CLEARED = 0xF101, SWAPPER = 253 }; // CLEARED: a flag of our own, this game's story is done; SWAPPER: the man who swaps the versions; // the ROM's own numbers
struct FStory
{
	int Game = BLACK2; // which version it is played as: Version.cpp
	TArray<TArray<uint8>> Parked; // the other games' whole saves, each as Pack wrote it, in the order they were left
	void Settle(); // every Pokemon met in this game gets to know it, before the number changes
	TSet<int> Flags, Beaten, Badges; TMap<int, int> Vars, Bag; int Money = 0, Difficulty = 1; FString Name = TEXT("Nate");
	TMap<int, FMon> Stored; int BoxShown = 0; // the PC's boxes, by place; BoxShown: the one last looked at
	TSet<int> Seen, Caught; void Own(int Index) { Seen.Add(Index); Caught.Add(Index); } // the Pokedex, by number, forms too: Pokedex.cpp
	int Id = 0; int64 Began = 0; // the Trainer Card's number, and when the adventure started, in ticks; 0: not known
	// Boxes.cpp
	const FMon* At(int Place) const; int FreePlace() const; // the first free place, from the shown box on; -1: every box is full
	int Keep(const FDex& Dex, const FMon& M); // a new one: to the party, else a box. Its place, or -1 if there is none
	bool Shift(const FDex& Dex, int From, int To); // moves or swaps; refused if no Pokemon that can fight would be left
	bool Release(int Place);
	FDayCare Care;
	int DepositCare(int Member);
	bool WithdrawCare(int Slot, const FDex& Dex);
	bool AddEgg(const FDex& Dex, int Species, int Steps, FRandomStream& Random);
	TArray<int> WalkCare(const FDex& Dex);
	// Breeding.cpp. Brood: an Egg of it joins the party
	int CareChance() const; void Court(FRandomStream& Luck); FMon Bred(const FDex& Dex) const; bool TakeEgg(const FDex& Dex); void Brood(const FDex& Dex, FMon M, int From); int CareLevel(const FDex& Dex, int Slot) const; void CareLessons(const FDex& Dex, int Slot, int Before);
	int RegisteredItem = 0, RepelSteps = 0;
	TMap<int, int> Sought; int Chain = 0, ChainKind = 0; // the DexNav: search levels by Pokemon, and how often in a row it was the same one
	TMap<int, int> Records, Medals; int MedalRank = 0; // Medals.cpp. Records: counts by the ROM's number; Medals: by number, how far, and the day
	TArray<FMon> Party; int RestZone = 428; FIntPoint RestAt = FIntPoint(13, 5); // Rest: where they were healed last, and wake up after a lost battle
	struct { bool bOn = false, bMoves = true; int Sprite = 0, Script = 0; } Friend; // who walks behind the player
};

void FieldItemSave(FArchive& Ar, FStory& S, uint32 Version);

struct FStoryFile { TArray<uint8> Code; };
struct FCommand { FString Name, Form; };

class FRunner
{
public:
	FRunner(ARemasterGame& G, bool bAtOnce = false) : Game(G), bNow(bAtOnce) {}
	bool Start(int Script, int WithPerson = -1); // by its number in this zone, or a shared one
	void Run(float Seconds);
	bool On() const { return bOn; }
	void Put(int Number, int Value) { Var(Number) = Value; }
private:
	struct FPlace { int File = 0, Text = 0, At = 0; TArray<int> Back; };
	enum class EWait { No, Time, Message, Choice, Walk, Fade, Zone, Camera, Sound, Battle, Shop, Boxes, Name, Film, Member, Cup };
	ARemasterGame& Game; bool bNow = false, bOn = false; EWait Wait = EWait::No; float Left = 0, Leaving = 0; /* how long words have waited for people who leave */ TArray<int> Fresh; // put into the picture by the last commands
	TArray<FPlace> Places; TArray<int> Stack; TMap<int, int> Local; TMap<int, FString> Words; int X = 0, Y = 0, Person = -1, Next = 0, Answer = 0, Chosen = 0;
	bool Medal(int Op, const int* A); // Medals.cpp
	bool DayCare(int Op, const int* A); // Breeding.cpp
	bool Find(int Script, FPlace& Out) const;
	bool Ready(float Seconds);
	void Step();
	void End();
	void Message(int Text, int Number);
	void Move(int Zone, int X, int Z, int Facing, int High = 0);
	TArray<FString> Pages(int Text, int Number) const;
	int& Var(int Number);
	void Cup(int What, const int* A); bool CupReady(); // the World Tournament's own commands: Tournament.cpp
	int Pop() { return Stack.Num() ? Stack.Pop() : 0; }
	FString Name(const TCHAR* Kind, int Number) const;
	static bool Compare(int How, int A, int B);
};
