// The rules of a battle, against a wild Pokemon or a trainer, with numbers and messages from the ROM (extracted/battle/battle.json). Draws nothing: it leaves a list of what to show.
#pragma once
#include "CoreMinimal.h"

using FSaid = TArray<FString>; // a message's pages, with {w0}, {w1} for names and numbers
enum { HP, ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED, ACCURACY, EVASION }; // as the ROM's moves number the stats
enum class EStatus : uint8 { Well, Paralyzed, Asleep, Frozen, Burned, Poisoned }; // as its moves number them

struct FKind { FString Name; int Stats[6], Evs[6], Types[2], Abilities[3], Held[3], Catch, Exp, Growth, Gender, Weight, Friend; TArray<TPair<int, int>> Learns; struct FInto { int How, Of, To; }; TArray<FInto> Evolves; }; // move, level; Friend: friendship at first; Evolves: Evolve.cpp
struct FMove
{
	FString Name; int Type, Quality, Category, Power, Accuracy, PP, Priority, Condition, Chance, CritStage, Flinch, Drain, Heal, Target, MinHits, MaxHits, Flags, Effect, MinTurns, MaxTurns;
	struct FChange { int Stat, Stages, Chance; }; TArray<FChange> Changes;
	bool OnSelf() const { return Target == 7 || Target == 1 || Target == 6; }
};
struct FSlot { int Move = 0, PP = 0; };

// One Pokemon somebody has
struct FMon
{
	int Index = 0, Level = 1, Exp = 0, Now = 0, Nature = 0, Ability = 0, Item = 0, Sleep = 0, SleepFirst = 0, Gender = 0; // Now: its HP; Gender: 0 male, 1 female, 2 neither
	int IV[6] = {}, EV[6] = {}; EStatus Status = EStatus::Well; TArray<FSlot> Moves;
	int Friend = -1, Steps = 0; // friendship, -1: as its kind's at first; Steps: walked in the party since it was caught or evolved
};

struct FTrainer { FString Name, Kind; int Look = 0, AI = 0, Money = 0, Act = 0, Gift = 0; TArray<TArray<int>> Team; }; // Team: number, level, IV, gender, ability, item, moves, as battle.py writes them

struct FDex
{
	TArray<FTrainer> Trainers; TMap<int, TMap<int, FSaid>> Speech; // Speech: by trainer, then 0 before, 1 beaten, 2 afterwards
	TArray<FMon> Team(int Trainer) const; bool Shown(int Trainer) const; // Shown: all of its Pokemon have pictures
	struct FGood { int Pocket, Price, Heal, PP, bAll, Cure, bRevive; }; TArray<FGood> Goods; TArray<FString> ItemSaid, MoveSaid, AbilitySaid, Natures; TMap<int, FString> Places; // Heal: 255 all, 254 half, 253 a quarter; PP: 127 all, bAll: of every move
	TArray<FKind> Kinds; TArray<FMove> Moves; TArray<TArray<int>> Growth, Chart; TArray<FString> Types, Abilities, Items;
	struct FMeet { int Index, Low, High; }; struct FGrass { int Rate = 0; TArray<FMeet> Slots; }; TMap<int, FGrass> Wild; TArray<int> Starters; struct FPicture { FIntPoint Size; FIntRect Box; int Frames = 1, Long = 1; TArray<TPair<int, int>> Steps; int At(float Time) const { int Tick = int(Time) % Long, Step = 0; while (Tick >= Steps[Step].Value) Tick -= Steps[Step++].Value; return Steps[Step].Key; } }; TMap<int, TArray<FPicture>> Pictures, Faces; // Faces: of trainers, by their Look; the front, the back; Box: what is drawn of it; Steps: frame, 60ths of a second
	TMap<FString, FSaid> Said; TMap<FString, TArray<FSaid>> Both; TMap<FString, TArray<TArray<FSaid>>> Stats; TArray<TArray<FSaid>> Used; // Both, Stats, Used: the player's, the wild one's, a trainer's

	FString Player = TEXT("Nate"); bool Load(const FString& Path);
	FMon Make(int Index, int Level, FRandomStream& Luck) const;
	FMon Meet(FRandomStream& Luck, int Zone = 437) const; // out of a zone's grass
	int Stat(const FMon& M, int Which) const;
	int Most(const FMon& M) const { return Stat(M, HP); }
	void Heal(FMon& M) const;
	FSaid Use(int Item, FMon& M, TArray<int>* Lessons = nullptr) const; // returns no pages if the item had no effect
	static bool KeepsMove(int Move);
	FSaid Learn(FMon& M, int Move, int Forget = INDEX_NONE) const;
	bool BattleItem(int Item) const;
	static int XStat(int Item);
	const FString& Name(const FMon& M) const { return Kinds[M.Index].Name; }
	int Against(int Type, const FMon& M, bool bSeen = false) const; // 16 is plain
	static int Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned);
	static int Staged(int Value, int Stage, int Base = 2) { return Value * (Base + FMath::Max(Stage, 0)) / (Base + FMath::Max(-Stage, 0)); }
	static int Award(int Pool, int Loser, int Winner);
	static int Hold(int Most, int Now, int Catch, int Ball, EStatus Status); // each of three draws below 65536 must be under this
	// friendship and evolving: Evolve.cpp
	int Fond(const FMon& M) const { return M.Friend < 0 ? Kinds[M.Index].Friend : M.Friend; }
	void Befriend(FMon& M, int Low, int Middle, int High) const; // by how fond it is already: below 100, below 200, above
	const FKind::FInto* Ripe(const FMon& M, const TArray<FMon>& Party, bool bNight, int Stone = 0) const; // what it evolves into, if it does; Stone: used on it, else after a new level
	void Evolve(FMon& M, FKind::FInto By, TArray<int>& Lessons) const;
	bool CheckEvolving() const;
	bool Check() const; // known examples, and thousands of battles played at random
private:
	friend class FBattle;
	FSaid Grow(FMon& M, TArray<int>& Lessons) const;
};

enum class EShow : uint8 { Say, Act, Hit, Hp, Status, Faint, Come, Leave, Ball, Caught, Exp, Level, Stat, Beaten, Learn }; // Beaten: the trainer, who comes back into the picture
struct FShow { EShow What; int Who = 0, A = 0, B = 0; FSaid Pages; FMon Mon; int Move = 0; }; // Who: 0 the player's, 1 the other one; A of a Hit: how well it works, 16 is plain; A and B of Learn: party member and new move; Move: of an Act; Mon: as it was then, for Come and Level

class FBattle
{
public:
	enum class EEnd : uint8 { No, Won, Lost, Away, Caught };
	FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed);
	FBattle(const FDex& D, TArray<FMon>& P, int WithTrainer, int Seed);
	void Fight(int Slot); // its place among the moves; -1: none is left to use
	void Throw(int Ball); bool UseItem(int Item, int Member, int& Left); void Switch(int To); void Run(); // To: -1 keeps the one that is out, when bOffers
	FMon& Mon(int Who) { return Who ? Wild : Party[Active]; }
	bool Usable() { return Mon(0).Moves.ContainsByPredicate([](const FSlot& S) { return S.PP > 0; }); }
	bool bDemo = false; // Bianca's lesson: the other one is never knocked out, and their Ball holds
	TArray<FShow> Shows; int Active = 0; bool bMustSwitch = false, bOffers = false; EEnd End = EEnd::No; FMon Wild; int Trainer = 0; TArray<FMon> Others; // bOffers: before the trainer's next one comes; Wild: also the trainer's that is out; Others: the trainer's still to come
private:
	friend struct FDex;
	const FDex& Dex; TArray<FMon>& Party; FRandomStream Luck; int Tries = 0, Turns = 0; TSet<int> Fought;
	int Stage[2][8] = {}; bool bFlinched[2] = {}, bLight[2] = {};
	struct FVolatile
	{
		int Confused = 0, Bound = 0, Binder = 0, BindPart = 16, Drowsy = 0, Last = 0, Sports = 0;
		bool bFocused = false, bSeeded = false, bSeen = false;
	} Vol[2];
	int LastMove = 0;
	int Below(int N) { return Luck.RandHelper(N); }
	bool Has(int Who, const TCHAR* Ability) { return Dex.Abilities[Mon(Who).Ability] == Ability; }
	bool Holds(int Who, int Item) { return Mon(Who).Item == Item; }
	bool KindsType(int Who, int Type) { const int (&T)[2] = Dex.Kinds[Mon(Who).Index].Types; return T[0] == Type || T[1] == Type; }
	bool Broken(int Who) { return Has(!Who, TEXT("Mold Breaker")); } // the other one's attack ignores this one's Ability
	void Say(const FSaid& What, const TArray<FString>& Names = {});
	void Both(const TCHAR* What, int Who, const FString& Second = FString()) { Say(Dex.Both[What][Side(Who)], { Dex.Name(Mon(Who)), Second }); }
	void Hurt(int Who, int By); void Restore(int Who, int By); void Ill(int Who, EStatus S);
	int Pace(int Who); int Power(int Who, const FMove& V); int Critical(int Who, const FMove& V); void Clear(int Who);
	int Side(int Who) const { return !Who ? 0 : Trainer ? 2 : 1; } // whose message
	int Picks(); // the other one's move
	int Worth(int Move); // how good a trainer finds it; 100 is plain
	static bool Made(const FMove& M);
	int Blow(int Who, const FMove& M, int Power, int Strength, bool bCritical, int Roll, bool bOwn, int Effect); void Next();
	bool Copyable(int Number) const; bool CanConfuse(int Who); bool Confuse(int Who, const FMove& V, bool bDirect);
	bool CanYawn(int Who); FSlot* Spited(int Who); void Bind(int Who, int Number); void Unbind(int Who, bool bSay);
	void Use(int Who, int Slot); void Execute(int Who, int Number); void Strike(int Who, const FMove& V, int Number); void Crash(int Who);
	bool Afflict(int Who, int Condition, bool bSay, bool bIgnoreAbility = false); void Change(int Who, int Stat, int By, bool bByOther, bool bSay);
	void Eat(int Who); bool Fallen(); void After(); void Reward(); void Gain(int Member, int Exp); void Enter(int To);
};
