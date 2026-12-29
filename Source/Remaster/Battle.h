// The rules of a wild battle, with numbers and messages from the ROM (extracted/battle/battle.json). Draws nothing: it leaves a list of what to show.
#pragma once
#include "CoreMinimal.h"

using FSaid = TArray<FString>; // a message's pages, with {w0}, {w1} for names and numbers
enum { HP, ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED, ACCURACY, EVASION }; // as the ROM's moves number the stats
enum class EStatus : uint8 { Well, Paralyzed, Asleep, Frozen, Burned, Poisoned }; // as its moves number them

struct FKind { FString Name; int Stats[6], Evs[6], Types[2], Abilities[3], Held[3], Catch, Exp, Growth, Gender; TArray<TPair<int, int>> Learns; }; // move, level
struct FMove
{
	FString Name; int Type, Quality, Category, Power, Accuracy, PP, Priority, Condition, Chance, CritStage, Flinch, Drain, Heal, Target, MinHits, MaxHits, Flags;
	struct FChange { int Stat, Stages, Chance; }; TArray<FChange> Changes;
	bool OnSelf() const { return Target == 7 || Target == 1 || Target == 6; }
};
struct FSlot { int Move = 0, PP = 0; };

// One Pokemon somebody has
struct FMon
{
	int Index = 0, Level = 1, Exp = 0, Now = 0, Nature = 0, Ability = 0, Item = 0, Sleep = 0, Gender = 0; // Now: its HP; Gender: 0 male, 1 female, 2 neither
	int IV[6] = {}, EV[6] = {}; EStatus Status = EStatus::Well; TArray<FSlot> Moves;
};

struct FDex
{
	struct FGood { int Pocket, Price, Heal, PP, bAll, Cure, bRevive; }; TArray<FGood> Goods; TArray<FString> ItemSaid, MoveSaid, AbilitySaid, Natures; TMap<int, FString> Places; // Heal: 255 all, 254 half, 253 a quarter; PP: 127 all, bAll: of every move
	TArray<FKind> Kinds; TArray<FMove> Moves; TArray<TArray<int>> Growth, Chart; TArray<FString> Types, Abilities, Items;
	struct FMeet { int Index, Low, High; }; TArray<FMeet> Grass; TArray<int> Starters; struct FPicture { FIntPoint Size; FIntRect Box; int Frames = 1, Long = 1; TArray<TPair<int, int>> Steps; int At(float Time) const { int Tick = int(Time) % Long, Step = 0; while (Tick >= Steps[Step].Value) Tick -= Steps[Step++].Value; return Steps[Step].Key; } }; TMap<int, TArray<FPicture>> Pictures; // the front, the back; Box: what is drawn of it; Steps: frame, 60ths of a second
	TMap<FString, FSaid> Said; TMap<FString, TArray<FSaid>> Both; TMap<FString, TArray<TArray<FSaid>>> Stats; TArray<TArray<FSaid>> Used; // Both, Stats, Used: the player's, the wild one's

	bool Load(const FString& Path);
	FMon Make(int Index, int Level, FRandomStream& Luck) const;
	FMon Meet(FRandomStream& Luck) const; // out of the grass
	int Stat(const FMon& M, int Which) const;
	int Most(const FMon& M) const { return Stat(M, HP); }
	void Heal(FMon& M) const;
	FString Use(int Item, FMon& M) const; // out of the Bag; says what it did, or nothing when it did nothing
	const FString& Name(const FMon& M) const { return Kinds[M.Index].Name; }
	int Against(int Type, const FMon& M) const; // 16 is plain
	static int Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned);
	static int Staged(int Value, int Stage, int Base = 2) { return Value * (Base + FMath::Max(Stage, 0)) / (Base + FMath::Max(-Stage, 0)); }
	static int Award(int Pool, int Loser, int Winner);
	static int Hold(int Most, int Now, int Catch, int Ball, EStatus Status); // each of three draws below 65536 must be under this
	bool Check() const; // known examples, and thousands of battles played at random
};

enum class EShow : uint8 { Say, Act, Hit, Hp, Status, Faint, Come, Leave, Ball, Exp, Level, Stat };
struct FShow { EShow What; int Who = 0, A = 0, B = 0; FSaid Pages; FMon Mon; int Move = 0; }; // Who: 0 the player's, 1 the wild one; A of a Hit: how well it works, 16 is plain; Move: of an Act; Mon: as it was then, for Come and Level

class FBattle
{
public:
	enum class EEnd : uint8 { No, Won, Lost, Away, Caught };
	FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed);
	void Fight(int Slot); // its place among the moves; -1: none is left to use
	void Throw(int Ball); void Switch(int To); void Run();
	FMon& Mon(int Who) { return Who ? Wild : Party[Active]; }
	bool Usable() { return Mon(0).Moves.ContainsByPredicate([](const FSlot& S) { return S.PP > 0; }); }
	TArray<FShow> Shows; int Active = 0; bool bMustSwitch = false; EEnd End = EEnd::No; FMon Wild;
private:
	const FDex& Dex; TArray<FMon>& Party; FRandomStream Luck; int Tries = 0; TSet<int> Fought;
	int Stage[2][8] = {}; bool bFlinched[2] = {}, bLight[2] = {};
	int Below(int N) { return Luck.RandHelper(N); }
	bool Has(int Who, const TCHAR* Ability) { return Dex.Abilities[Mon(Who).Ability] == Ability; }
	bool Broken(int Who) { return Has(!Who, TEXT("Mold Breaker")); } // the other one's attack ignores this one's Ability
	void Say(const FSaid& What, const TArray<FString>& Names = {});
	void Both(const TCHAR* What, int Who, const FString& Second = FString()) { Say(Dex.Both[What][Who], { Dex.Name(Mon(Who)), Second }); }
	void Hurt(int Who, int By); void Restore(int Who, int By); void Ill(int Who, EStatus S);
	int Pace(int Who);
	int Picks(); // the wild one's move
	void Use(int Who, int Slot); void Strike(int Who, const FMove& M); bool Afflict(int Who, int Condition, bool bSay); void Change(int Who, int Stat, int By, bool bByOther, bool bSay);
	void Eat(int Who); bool Fallen(); void After(); void Reward(); void Gain(int Member, int Exp); void Enter(int To);
};
