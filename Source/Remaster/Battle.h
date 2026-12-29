// The rules of a battle, against a wild Pokemon or a trainer, with numbers and messages from the ROM (extracted/battle/battle.json). Draws nothing: it leaves a list of what to show.
#pragma once
#include "CoreMinimal.h"

using FSaid = TArray<FString>; // a message's pages, with {w0}, {w1} for names and numbers
enum { HP, ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED, ACCURACY, EVASION }; // as the ROM's moves number the stats
enum class ECombatWeather : uint8 { Clear, Sun, Rain, Sand, Hail }; // as the ROM numbers them
enum class EStatus : uint8 { Well, Paralyzed, Asleep, Frozen, Burned, Poisoned }; // as its moves number them

struct FKind { FString Name; int Stats[6], Evs[6], Types[2], Abilities[3], Held[3], Catch, Exp, Growth, Gender, Weight, Friend; TArray<TPair<int, int>> Learns; struct FInto { int How, Of, To; }; TArray<FInto> Evolves; }; // move, level; Friend: friendship at first; Evolves: Evolve.cpp
struct FMove
{
	FString Name; int Type, Quality, Category, Power, Accuracy, PP, Priority, Condition, Chance, CritStage, Flinch, Drain, Heal, Target, MinHits, MaxHits, Flags, Effect, MinTurns, MaxTurns;
	struct FChange { int Stat, Stages, Chance; }; TArray<FChange> Changes;
	int Number = 0; bool bPlain = false, bTurned = false; // as it is used: without its added effects for Sheer Force; its type changed by an Ability
	bool OnSelf() const { return Target == 7 || Target == 1 || Target == 6; }
	bool AtFoe() const { return !OnSelf() && Target != 2 && (Target < 10 || Target > 12); } // 10 to 12: the field, or a side of it
};
struct FSlot { int Move = 0, PP = 0; };

// One Pokemon somebody has
struct FMon
{
	int Index = 0, Level = 1, Exp = 0, Now = 0, Nature = 0, Ability = 0, Item = 0, Sleep = 0, SleepFirst = 0, Gender = 0; // Now: its HP; Gender: 0 male, 1 female, 2 neither
	int IV[6] = {}, EV[6] = {}; EStatus Status = EStatus::Well; TArray<FSlot> Moves;
	static constexpr int NICK = 10; FString Nick; // what its Trainer calls it, at most that long; empty: its kind's name
	int Friend = -1, Steps = 0; // friendship, -1: as its kind's at first; Steps: walked in the party since it was caught or evolved
};

struct FTrainer { FString Name, Kind; int Look = 0, AI = 0, Money = 0, Act = 0, Gift = 0; TArray<TArray<int>> Team; }; // Team: number, level, IV, gender, ability, item, moves, as battle.py writes them

struct FDex
{
	TArray<FTrainer> Trainers; TMap<int, TMap<int, FSaid>> Speech; // Speech: by trainer, then 0 before, 1 beaten, 2 afterwards
	TArray<FMon> Team(int Trainer) const; bool Shown(int Trainer) const; // Shown: all of its Pokemon have pictures
	struct FGood { int Pocket, Price, Heal, PP, bAll, Cure, bRevive; }; TArray<FGood> Goods; TArray<FString> ItemSaid, MoveSaid, AbilitySaid, Natures; TMap<int, FString> Places; // Heal: 255 all, 254 half, 253 a quarter; PP: 127 all, bAll: of every move
	TArray<FKind> Kinds; TArray<FMove> Moves; TArray<TArray<int>> Growth, Chart; TArray<FString> Types, Abilities, Items;
	struct FMeet { int Index, Low, High; }; struct FGrass { struct FPool { int Rate = 0; TArray<FMeet> Slots; }; TArray<FPool> Seasons; const FPool& Pool() const; }; TMap<int, FGrass> Wild; TArray<int> Starters; struct FPicture { FIntPoint Size; FIntRect Box; int Frames = 1, Long = 1; TArray<TPair<int, int>> Steps; int At(float Time) const { int Tick = int(Time) % Long, Step = 0; while (Tick >= Steps[Step].Value) Tick -= Steps[Step++].Value; return Steps[Step].Key; } }; TMap<int, TArray<FPicture>> Pictures, Faces; // Faces: of trainers, by their Look; the front, the back; Box: what is drawn of it; Steps: frame, 60ths of a second
	TMap<FString, FSaid> Said; TMap<FString, TArray<FSaid>> Both; TMap<FString, TArray<TArray<FSaid>>> Stats; TArray<TArray<FSaid>> Used; // Both, Stats, Used: the player's, the wild one's, a trainer's
	TMap<FString, TArray<FString>> SeasonMats;

	FString Player = TEXT("Nate"); bool Load(const FString& Path);
	FMon Make(int Index, int Level, FRandomStream& Luck) const;
	FMon Meet(FRandomStream& Luck, int Zone = 437) const; // out of a zone's grass
	int Stat(const FMon& M, int Which) const;
	int Most(const FMon& M) const { return Stat(M, HP); }
	void Heal(FMon& M) const;
	FSaid Recovery(const FGood& G, FMon& M) const;
	FSaid Use(int Item, FMon& M, TArray<int>* Lessons = nullptr) const; // returns no pages if the item had no effect
	static bool KeepsMove(int Move);
	FSaid Learn(FMon& M, int Move, int Forget = INDEX_NONE) const;
	bool BattleItem(int Item) const;
	static int XStat(int Item);
	const FString& Name(const FMon& M) const { return M.Nick.IsEmpty() ? Kinds[M.Index].Name : M.Nick; }
	int Against(int Type, const FMon& M, bool bSeen = false) const { return Against(Type, Kinds[M.Index].Types, bSeen); } // 16 is plain
	int Against(int Type, const int (&T)[2], bool bSeen) const;
	static int Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned, int Weather = 4096, int Stab = 6144, int Final = 4096);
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

enum class EShow : uint8 { Say, Act, Hit, Hp, Status, Faint, Come, Leave, Ball, Caught, Exp, Level, Stat, Beaten, Learn, Weather, Dex }; // Beaten: the trainer, who comes back into the picture
struct FShow { EShow What; int Who = 0, A = 0, B = 0; FSaid Pages; FMon Mon; int Move = 0; }; // Who: 0 the player's, 1 the other one; A of a Hit: how well it works, 16 is plain; A and B of Learn: party member and new move; A of Dex: whose page; Move: of an Act; Mon: as it was then, for Come and Level

class FBattle
{
public:
	enum class EEnd : uint8 { No, Won, Lost, Away, Caught };
	FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed, ECombatWeather Outside = ECombatWeather::Clear); // Outside: the place's own weather
	FBattle(const FDex& D, TArray<FMon>& P, int WithTrainer, int Seed, ECombatWeather Outside = ECombatWeather::Clear);
	void Fight(int Slot); // its place among the moves; -1: none is left to use
	void Throw(int Ball); bool UseItem(int Item, int Member, int& Left); void Switch(int To); void Run(); // To: -1 keeps the one that is out, when bOffers
	FMon& Mon(int Who) { return Who ? Wild : Party[Active]; }
	bool Goes() const { return !bMustSwitch && !bOffers && End == EEnd::No && (Vol[0].Locked || Vol[0].bRest); } // it goes on with its move, or rests, without being asked
	bool Usable() { return Mon(0).Moves.ContainsByPredicate([](const FSlot& S) { return S.PP > 0; }); }
	bool bSet = false; // the option: a trainer's next one comes without an offer to change
	bool bDemo = false; // Bianca's lesson: the other one is never knocked out, and their Ball holds
	TArray<FShow> Shows; int Active = 0; bool bMustSwitch = false, bOffers = false; EEnd End = EEnd::No; FMon Wild; int Trainer = 0; TArray<FMon> Others; // bOffers: before the trainer's next one comes; Wild: also the trainer's that is out; Others: the trainer's still to come
private:
	friend struct FDex;
	const FDex& Dex; TArray<FMon>& Party; FRandomStream Luck; int Tries = 0, Turns = 0; TSet<int> Fought;
	enum ESide { Reflect, LightScreen, AuroraVeil, Mist, Safeguard, Tailwind, LuckyChant, SideCount };
	struct FSideField { int Time[SideCount] = {}; int Spikes = 0, PoisonSpikes = 0; bool bRocks = false, bWeb = false; } Sides[2];
	ECombatWeather Sky = ECombatWeather::Clear; int SkyTurns = 0; // 0: until another comes
	TSet<int> Toxic, Once; // by Key: who is badly poisoned; whose Ability has done what it does once a battle
	int Mover = -1; bool bPierces = false, bFaintSeen[2] = {}; int Pending[2] = {}; // whose move is being carried out, and whether it ignores Abilities; Pending: the moves still to come this turn
	int Stage[2][8] = {}; bool bFlinched[2] = {}, bLight[2] = {};
	struct FVolatile
	{
		int Confused = 0, Bound = 0, Binder = 0, BindPart = 16, Drowsy = 0, Last = 0, Sports = 0, Toxic = 0;
		int Ability = -1, Types[2] = { -1, -1 }, Locked = 0, Rage = 0, Slow = 0, Took = 0, TookBy = 0, Streak = 0, Acts = 0, Rise = 0; // Ability, Types: if they were changed; Locked: the move it goes on with; Took: HP lost to the last hit of this turn, TookBy: its category
		bool bFocused = false, bSeeded = false, bSeen = false, bFlashFire = false, bFresh = true, bMoved = false, bHit = false, bRest = false, bReady = false, bShifted = false, bLoafs = false; // bFresh: came in this turn; bMoved: has had its move this turn; bRest: must recharge; bReady: its power is gathered
		bool bLoves = false, bHeld = false, bStays = false, bCursed = false, bNightmare = false, bRooted = false, bRinged = false, bCharged = false, bSmall = false, bNimble = false;
	} Vol[2];
	int LastMove = 0;
	int Below(int N) { return Luck.RandHelper(N); }
	int Ability(int Who) { return Vol[Who].Ability >= 0 ? Vol[Who].Ability : Mon(Who).Ability; }
	bool Has(int Who, const TCHAR* Name) { return Dex.Abilities.IsValidIndex(Ability(Who)) && Dex.Abilities[Ability(Who)] == Name; }
	bool Any(int Who, std::initializer_list<const TCHAR*> Names) { for (const TCHAR* N : Names) if (Has(Who, N)) return true; return false; }
	bool Broken(int Who) { return bPierces && Mover == !Who; } // the attack ignores this one's Ability
	bool Guards(int Who, std::initializer_list<const TCHAR*> Names) { return !Broken(Who) && Any(Who, Names); }
	int Item(int Who) { return Has(Who, TEXT("Klutz")) ? 0 : Mon(Who).Item; }
	bool Holds(int Who, int What) { return Item(Who) == What; }
	bool HoldsNamed(int Who, const TCHAR* Name) { return Dex.Items[Item(Who)] == Name; }
	const int (&Types(int Who))[2] { return Vol[Who].Types[0] >= 0 ? Vol[Who].Types : Dex.Kinds[Mon(Who).Index].Types; }
	bool KindsType(int Who, int Type) { const int (&T)[2] = Types(Who); return T[0] == Type || T[1] == Type; }
	bool Down(int Who) { return Mon(Who).Now <= 0; }
	bool Full(int Who) { return Mon(Who).Now >= Dex.Most(Mon(Who)); }
	int Part(int Who, int N) { return FMath::Max(1, Dex.Most(Mon(Who)) / N); }
	bool Sleeps(int Who) { return Mon(Who).Status == EStatus::Asleep || Has(Who, TEXT("Comatose")); }
	int Key(int Who) { return Who ? 100 + Others.Num() : Active; }
	void Say(const FSaid& What, const TArray<FString>& Names = {});
	void Both(const TCHAR* What, int Who, const FString& Second = FString()) { Say(Dex.Both[What][Side(Who)], { Dex.Name(Mon(Who)), Second }); }
	// the field, in BattleField.cpp
	bool Grounded(int Who); ECombatWeather Weather(); bool SetWeather(ECombatWeather What, int Long); void ClearSide(int Who, bool bHazards, bool bScreens); bool LayWeb(int Who); bool LayRocks(int Who); bool LaySpikes(int Who); bool LayPoison(int Who);
	bool Special(int Who, const FMove& V); bool Fails(int Who, const FMove& V); // moves that do something of their own; whether a status move would do nothing now
	int Fixed(int Who, const FMove& V); int Might(int Who, const FMove& V, int Power); int Attack(int Who, const FMove& V, bool bCritical); int Guard(int Who, const FMove& V, bool bCritical); int Final(int Who, const FMove& V, bool bCritical, int Effect);
	int Aim(int Who, const FMove& V); int HitType(int Who, const FMove& V); int Weight(int Who); int Faints(int Who); int Raised(int Who);
	// Abilities, in BattleAbility.cpp
	void Tell(int Who) { Say(Dex.Said[TEXT("ability")], { Dex.Name(Mon(Who)), Dex.Abilities[Ability(Who)] }); }
	void Arrive(int Who); void Wakes(int Who); void Takes(int Who, int NewAbility); static bool Fast(const FString& Name); // what waits for one that comes in; its Ability at work; another Ability; one that can't be changed
	FMove Shaped(int Who, int Number); int Urgency(int Who, int Number); bool Pierces(int Who, const FMove& V); bool Blocks(int Who, const FMove& V, bool bPreview = false); int Boost(int Who, const FMove& V);
	bool StopsStatus(int Who, EStatus S); void Struck(int Who, const FMove& V, int Before, bool bCritical); void Touched(int Who); void Felled(int Who); bool Trapped(int Who); bool Loves(int Who, bool bCan = false);
	template<class T> bool Proves(int Who, T Do) { const int At = Shows.Num(); if (!Do()) return false; Tell(Who); FShow S = Shows.Pop(); Shows.Insert(MoveTemp(S), At); return true; } // names the Ability first, but only if it did something

	bool Aches(int Who, int N, const TCHAR* Words, const FString& Second = FString()); void Close(int Who);
	void Spend(int Who) { Mon(Who).Item = 0; bLight[Who] = Has(Who, TEXT("Unburden")); } bool Shielded(int Who) { return Sides[Who].Time[Safeguard] && Mover == !Who && !Has(!Who, TEXT("Infiltrator")); }
	void Hurt(int Who, int By); void Restore(int Who, int By); void Ill(int Who, EStatus S);
	int Pace(int Who); int Power(int Who, const FMove& V); int Critical(int Who, const FMove& V); void Clear(int Who);
	int Side(int Who) const { return !Who ? 0 : Trainer ? 2 : 1; } // whose message
	int Picks(); // the other one's move
	int Worth(int Move); // how good a trainer finds it; 100 is plain
	static bool Made(const FMove& M);
	int Blow(int Who, const FMove& M, int Power, bool bCritical, int Roll, int Effect); void Next(bool bOpening = false); void Open(ECombatWeather Outside); void Begin();
	bool Copyable(int Number) const; bool CanConfuse(int Who); bool Confuse(int Who, const FMove& V, bool bDirect, const TCHAR* Words = TEXT("confused"));
	bool CanYawn(int Who); FSlot* Spited(int Who); void Bind(int Who, int Number); void Unbind(int Who, bool bSay);
	void Use(int Who, int Slot); void Execute(int Who, int Number, bool bBounced = false); void Strike(int Who, const FMove& V, int Number); void Crash(int Who);
	bool CanAfflict(int Who, EStatus S, int From); bool Afflict(int Who, int Condition, int From = -1, bool bBadly = false); void Change(int Who, int Stat, int By, bool bByOther, bool bSay); // From: who causes it, -1 nobody
	static int CheckField(const FDex& D, const FMon& Plain);
	void Eat(int Who); bool Fallen(); bool Over(); void Finish(); void After(); void Reward(); void Gain(int Member, int Exp); void Enter(int To); // Fallen: who fell, told once; Finish: the end of the turn, and what comes next
	void Settle();
};
