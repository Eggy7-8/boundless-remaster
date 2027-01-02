// The rules of a battle, against a wild Pokemon or a trainer, with numbers and messages from the ROM (extracted/battle/battle.json). Draws nothing: it leaves a list of what to show.
#pragma once
#include "CoreMinimal.h"

enum { SHINY_CHARM = 632 }; FString ModelPath(const FString& Name); using FSaid = TArray<FString>; // a message's pages, with {w0}, {w1} for names and numbers
enum { HP, ATTACK, DEFENSE, SPATTACK, SPDEFENSE, SPEED, ACCURACY, EVASION }; // as the ROM's moves number the stats
enum class ECombatWeather : uint8 { Clear, Sun, Rain, Sand, Hail }; // as the ROM numbers them
enum class EStatus : uint8 { Well, Paralyzed, Asleep, Frozen, Burned, Poisoned }; // as its moves number them

struct FKind { FString Name; int Stats[6], Evs[6], Types[2], Abilities[3], Held[3], Catch, Exp, Growth, Gender, Weight, Friend, Form = 0; TArray<TPair<int, int>> Learns; struct FInto { int How, Of, To; }; TArray<FInto> Evolves; }; // move, level; Friend: friendship at first; Evolves: Evolve.cpp
struct FMove
{
	FString Name; int Type, Quality, Category, Power, Accuracy, PP, Priority, Condition, Chance, CritStage, Flinch, Drain, Heal, Target, MinHits, MaxHits, Flags, Effect, MinTurns, MaxTurns;
	struct FChange { int Stat, Stages, Chance; }; TArray<FChange> Changes;
	int Number = 0; bool bPlain = false, bTurned = false; // as it is used: without its added effects for Sheer Force; its type changed by an Ability
	bool OnSelf() const { return Target == 7 || Target == 1 || Target == 6; }
	bool AtFoe() const { return !OnSelf() && Target != 2 && Target != 8 && (Target < 10 || Target > 12); } // 8: all; 10 to 12: the field, or a side of it
};
struct FSlot { int Move = 0, PP = 0; }; using FSlots = TArray<FSlot*, TInlineAllocator<4>>;

// One Pokemon somebody has
struct FMon
{
	int Index = 0, Level = 1, Exp = 0, Now = 0, Nature = 0, Ability = 0, Item = 0, Sleep = 0, SleepFirst = 0, Gender = 0; // Now: its HP; Gender: 0 male, 1 female, 2 neither
	int IV[6] = {}, EV[6] = {}; EStatus Status = EStatus::Well; TArray<FSlot> Moves;
	static constexpr int NICK = 10; FString Nick; // what its Trainer calls it, at most that long; empty: its kind's name
	int Tag = 0; // which of a trainer's it is, in their battle
	int Incubation = 0, From = 0; bool IsEgg() const { return Incubation > 0; } int Face() const { return IsEgg() ? 650 : Index; } // From: 1 the Day-Care Couple, 2 a gift; Face: of its small picture, the ROM's number of an Egg
	int Ball = 4; // the one it lives in, by its item
	int Home = 0; // the game it was met in, FGameKind::Game; 0: the one that is running
	bool bShiny = false; int Friend = -1, Steps = 0; // friendship, -1: as its kind's at first; Steps: walked in the party since it was caught or evolved
};

struct FTrainer { FString Name, Kind; int Look = 0, AI = 0, Money = 0, Act = 0, Gift = 0; bool bTwo = false; TArray<TArray<int>> Team; }; // bTwo: two of them are out at once; Team: number, level, IV, gender, ability, item, moves, as battle.py writes them

struct FDex
{
	int Cap = 100, Shift = 0; bool bHard = false; TMap<int, int> Shifts; TArray<TArray<int>> Eggs; // Boundless's own rules, Own.cpp: no Exp. Points from Cap on; Shift: levels the Trainers get on top, bHard: they think further; Shifts: by zone; Eggs: moves by kind
	FSaid Special(int Item, FMon& M) const; TArray<int> Forgotten(const FMon& M, bool bEggs) const; TArray<int> EggMoves(int Index) const; TMap<int, FString> Mints; TArray<FString> StatNames; const FString& Stat(int S) const { return StatNames[S]; }
	TMap<int, TPair<FLinearColor, FLinearColor>> BallInks; // by item, from balls.py: every Ball there is
	TArray<FString> CupNames; TMap<int, TArray<TArray<int>>> CupPools; // Tournament.cpp
	TArray<FTrainer> Trainers; TMap<int, TMap<int, FSaid>> Speech; // Speech: by trainer, then 0 before, 1 beaten, 2 afterwards
	TArray<FMon> Team(int Trainer, bool bFoe = true) const; bool Shown(int Trainer) const; // Shown: it and all of its Pokemon have pictures
	struct FGood { int Pocket, Price, Heal, PP, bAll, Cure, bRevive, Hold, Thrown, Weight, Gift, Sort; }; TArray<FGood> Goods; TArray<FString> ItemSaid, MoveSaid, AbilitySaid, Natures; TMap<int, FString> Places; // Heal: 255 all, 254 half, 253 a quarter; PP: 127 all, bAll: of every move; Hold: what it does when it is held; Thrown, Weight: Fling's effect and power; Gift, Sort: Natural Gift's power and type
	TArray<FKind> Kinds; TArray<FMove> Moves; TArray<TArray<int>> Growth, Chart; TArray<FString> Types, Abilities, Items;
	void Versions(bool bWhite); // Version.cpp: whose wild Pokemon
	struct FMeet { int Index, Low, High; }; struct FGrass { struct FPool { int Rate = 0; TArray<FMeet> Slots; }; TArray<FPool> Seasons; const FPool& Pool() const; }; TMap<int, FGrass> Wild, SurfWild, FishWild, DarkWild, Shaking, Rippling; // the last two: rustling grass and rippling water, for the DexNav
	 TArray<int> Starters; struct FPicture { FIntPoint Size; FIntRect Box; int Frames = 1, Long = 1; TArray<TPair<int, int>> Steps; int At(float Time) const { int Tick = int(Time) % Long, Step = 0; while (Tick >= Steps[Step].Value) Tick -= Steps[Step++].Value; return Steps[Step].Key; } }; TMap<FString, int> Throws = { { TEXT("Rosa"), 2001 }, { TEXT("Lyra"), 2238 } }; /* the avatars from behind, in Faces; from 3000 on in extracted/backs */ TMap<int, TArray<FPicture>> Pictures, Faces; // Faces: of trainers, by their Look; the front, the back; Box: what is drawn of it; Steps: frame, 60ths of a second
	TMap<FString, FSaid> Said; TMap<FString, TArray<FSaid>> Both; TMap<FString, TArray<TArray<FSaid>>> Stats; TArray<TArray<FSaid>> Used; // Both, Stats, Used: the player's, the wild one's, a trainer's
	TMap<FString, TArray<FString>> SeasonMats;
	TArray<int> Arenas; // (btl << 5) | mapType per ROM zone ID

	FString Player = TEXT("Nate"); bool Load(const FString& Path);
	int Rolls = 1; bool Shines(FRandomStream& Luck) const { return Luck.RandHelper(8192) < Rolls; } // for a wild one; Rolls: three with the Shiny Charm
	FMon Make(int Index, int Level, FRandomStream& Luck) const;
	static int Odds(int Kind, int Slot); /* of 100; Kind: 1 surfing, 2 fishing, any other on land */ FMon Meet(FRandomStream& Luck, int Zone = 437, int Kind = 0) const; // out of a zone's grass, surf or fishing table
	int Stat(const FMon& M, int Which, int Form = 0) const;
	int MegaRing = 0; TMap<int, TMap<int, int>> MegaStones; TMap<int, int> MegaAbilities;
	void ReadMegas(); int MegaStone(const FMon& M) const { if (const auto* Forms = MegaStones.Find(M.Item)) return Forms->FindRef(M.Index); return 0; }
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
	static int Damage(int Level, int Power, int Attack, int Defense, bool bCritical, int Roll, bool bOwnType, int Effect, bool bBurned, int Weather = 4096, int Stab = 6144, int Final = 4096, int Spread = 4096);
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

struct FBattleFieldSnap
{
	uint8 Land = 0, Rooms = 0; uint16 Screens[2] = {};
	struct FSide { uint8 Spikes = 0, PoisonSpikes = 0; bool bRocks = false, bWeb = false; } Side[2];
	struct FMonSnap { uint16 Doll = 0, Binder = 0; uint8 Status = 0; bool bConfused = false, bSeeded = false, bCursed = false; } Mon[4];
	bool operator==(const FBattleFieldSnap& O) const { return FMemory::Memcmp(this, &O, sizeof(O)) == 0; }
	bool operator!=(const FBattleFieldSnap& O) const { return !(*this == O); }
};
enum class EShow : uint8 { Say, Act, Hit, Hp, Status, Faint, Come, Leave, Ball, Caught, Exp, Level, Stat, Beaten, Learn, Weather, Dex, Hide, Shape, Places, Field, Dodge, Mega }; // Beaten: the trainer, who comes back into the picture
struct FShow { EShow What; int Who = 0, A = 0, B = 0; FSaid Pages; FMon Mon; int Move = 0; }; // Who: 0 the player's, 1 the other one, two against two also 2 and 3 beside them; A of a Hit: how well it works, 16 is plain; A and B of Learn: party member and new move; A of Dex: whose page; A of Hide: gone into the air or the ground, or back; A of Shape: whose looks it takes; Places: Who and the one beside it change them; Move: of an Act, and which Ball it is; Mon: as it was then, for Come and Level

class FBattle
{
public:
	enum class EEnd : uint8 { No, Won, Lost, Away, Caught };
	FBattle(const FDex& D, TArray<FMon>& P, const FMon& W, int Seed, ECombatWeather Outside = ECombatWeather::Clear); // Outside: the place's own weather
	FBattle(const FDex& D, TArray<FMon>& P, int WithTrainer, int Seed, ECombatWeather Outside = ECombatWeather::Clear);
	struct FTwo { FMon A, B; int Trainer = 0, Trainer2 = 0, Partner = 0; }; FBattle(const FDex& D, TArray<FMon>& P, const FTwo& T, int Seed, ECombatWeather Outside = ECombatWeather::Clear); // two against two: a wild pair, or a trainer with two out, or two trainers; Partner: the trainer beside the player. The rest of it is in BattleDouble.cpp
	bool bDouble = false; int Active2 = -1, Trainer2 = 0, Partner = 0, Asks = 0; FMon Wild2, Helper; TArray<FMon> Others2, Helpers; // Active2: the party's other one that is out; Asks: the place that bMustSwitch asks for
	struct FOrder { enum EWhat : uint8 { None, Move, Change, Good, Ball, Flee } What = None; int A = -1, B = -1; bool bMega = false; }; // Move: slot, target; Change: to; Good: item, party member; Ball: item
	void Turn(const FOrder& First, const FOrder& Next); bool Asked(int Who) { return Member(Who) >= 0 && !Down(Who) && !Goes(Who); } bool Helps(int Item, int For) { return Treat(Item, For, true); } // the orders for 0 and 2, where they are asked; whether an item would do anything
	TArray<int, TInlineAllocator<4>> Targets(int Who, int Slot); FSaid Stays(int Who) { return Trapped(Who) ? Told(TEXT("cannot_switch"), Who) : FSaid(); } bool Lone() { return !bDouble || Down(1) || Down(3); } // whom the player may choose, none: nothing to choose; why it cannot be called back; whether a Ball can be aimed
	int Member(int Who) const { return !Who ? Active : Who == 2 && !Partner ? Active2 : INDEX_NONE; } // of the player's party
	const FTrainer& Boss(int Who) const { return Dex.Trainers[Who == 2 ? Partner : Who == 3 && Trainer2 ? Trainer2 : Trainer]; }
	bool CanMega(int Who); void Fight(int Slot, bool bMega = false); // its place among the moves; -1: none is left to use
	const TSet<int>* Owned = nullptr; bool bNight = false; int Rate(int Ball) const; // Owned: the kinds caught before; Rate: how well this Ball holds the wild one, 4096 is plain
	void Throw(int Ball); bool UseItem(int Item, int For, int& Left); void Switch(int To); void Run(); // To: -1 keeps the one that is out, when bOffers
	FMon& Mon(int Who) { return Who == 1 ? Wild : Who == 3 ? Wild2 : Member(Who) < 0 ? Helper : Party[Member(Who)]; }
	bool Goes(int Who = 0) const { return !bMustSwitch && !bOffers && End == EEnd::No && (Vol[Who].Locked || Vol[Who].bRest || Vol[Who].bLifted); } // it goes on with its move, or rests, without being asked
	bool Usable(int Who = 0) { return Slots(Who).ContainsByPredicate([this, Who](const FSlot* S) { return S->PP > 0 && !Barred(Who, S->Move).Num(); }); }
	FSlots Slots(int Who) { FSlots R; TArray<FSlot>& Own = Vol[Who].Shape ? Vol[Who].Moves : Mon(Who).Moves; for (int i = 0; i < Own.Num(); i++) R.Add(i == Vol[Who].MimicAt ? &Vol[Who].Mimic : &Own[i]); return R; } // its moves as they are now
	FSlot* Known(int Who, int Number) { FSlot** S = Slots(Who).FindByPredicate([&](const FSlot* X) { return X->Move == Number; }); return S ? *S : nullptr; }
	FSaid Barred(int Who, int Number, bool bNow = false); // what keeps it from using this move, in the game's words; bNow: as it is about to, else when it is chosen
	bool bSet = false; // the option: a trainer's next one comes without an offer to change
	bool bDemo = false; // Bianca's lesson: the other one is never knocked out, and their Ball holds
	TMap<int, int> Tally; void Note(int Who, int What) { if (!(Who & 1)) Tally.FindOrAdd(What)++; } // what the Medals count of the player's moves
	TArray<FShow> Shows; TArray<FBattleFieldSnap> FieldSnaps; FBattleFieldSnap VisualNow() const; void PushField(); int Active = 0; bool bMustSwitch = false, bOffers = false; EEnd End = EEnd::No; FMon Wild; int Trainer = 0; TArray<FMon> Others; // bOffers: before the trainer's next one comes; Wild: also the trainer's that is out; Others: the trainer's still to come
	bool Rich() const { const auto Coin = [&](int i) { return Party.IsValidIndex(i) && (Party[i].Item == 223 || Party[i].Item == 319); }; if (Coin(Active) || Coin(Active2)) return true; for (int i : Been) if (Coin(i)) return true; return false; } // Amulet Coin or Luck Incense: twice the money
	enum EPlace { InTown, OnPlain, InCave, InGrass, OnWater, InPuddle, OnSnow, OnIce }; int Place = InGrass, Coins = 0; // for Nature Power and its like; from Pay Day
private:
	friend class ARemasterGame;
	friend struct FDex;
	const FDex& Dex; TArray<FMon>& Party; FRandomStream Luck; int Tries = 0, Turns = 0; TSet<int> Fought[2], Been; // which of the party has met 1, and 3; Been: has been out at all
	enum ESide { Reflect, LightScreen, AuroraVeil, Mist, Safeguard, Tailwind, LuckyChant, Rainbow, FireSea, Swamp, SideCount };
	struct FSpot { int WishIn = 0, WishBy = 0, HitIn = 0, HitMove = 0, HitKey = 0, Gift = 0; FString Wisher; FMon Seer; } Spots[4]; struct FSideField { int Time[SideCount] = {}, Grief = 0; int Spikes = 0, PoisonSpikes = 0; bool bRocks = false, bWeb = false; }; struct { FSideField Two[2]; FSideField& operator[](int Who) { return Two[Who & 1]; } } Sides; // Wish: the HP that come, and from whom; Hit: Future Sight, on this side, and who foresaw it; Gift: the move that heals the next one; Grief: 1 in the turn after one has fallen
	FBattleFieldSnap LastSnap; bool bLastSnap = false;
	enum class ELand : uint8 { None, Electric, Grassy, Misty, Psychic } Land = ELand::None; enum ERoom { Twisted, Wondrous, Magical, Heavy, RoomCount }; int LandTurns = 0, Rooms[RoomCount] = {}; // Heavy: Gravity
	TArray<int> Brought, Owns; TMap<int, int> Spent; TSet<int> Ate; int Thrown = 0, Echoes = 0, Latest = 0, Prior = 0; bool bEchoed = false, bIons = false; TMap<int, int> Beaten; // Echoes: turns in a row with Echoed Voice; Latest: this turn's last move, Prior: the one before; bIons: Normal moves are electric; Beaten, by Key: hits taken
	// the party's items at first, and those that are not used up; by Key: the last one used, who ate a Berry; Thrown: by Fling, or given to nature
	ECombatWeather Sky = ECombatWeather::Clear; int SkyTurns = 0; // 0: until another comes
	TSet<int> Toxic, Once; // by Key: who is badly poisoned; whose Ability has done what it does once a battle
	int Mover = -1; bool bPierces = false, bFaintSeen[4] = {}; int Pending[4] = {}; bool bLast = true; // bLast: nobody moves after the one that does now
	// whose move is being carried out, and whether it ignores Abilities; Pending: the moves still to come this turn
	int NextUp = -1, NextSlot = 0; bool bPivot = false, bPasses = false, bHunts = false, bAhead = false; // NextUp: who still moves this turn; bPivot: the player's has left in the middle of it, bPasses: and leaves what it had to the next; bHunts: Pursuit; bAhead: Me First
	int Stage[4][8] = {}; bool bFlinched[4] = {}, bLight[4] = {};
	enum EBond { ByBind, ByLove, ByHold, BySeed, ByAim, ByLift, BondCount };
	struct FVolatile
	{
		int Confused = 0, Bound = 0, Binder = 0, BindPart = 16, Drowsy = 0, Last = 0, Sports = 0, Toxic = 0;
		int Ability = -1, Types[2] = { -1, -1 }, Locked = 0, Rage = 0, Slow = 0, Took = 0, TookBy = 0, Streak = 0, Acts = 0, Rise = 0;
		int Guard = 0, Row = 0, Doll = 0, Disabled = 0, DisabledFor = 0, Encored = 0, EncoredFor = 0, Taunted = 0, Unhealed = 0, Embargoed = 0, Choked = 0, Perish = 0, Sure = 0, Biding = 0, Stored = 0; // Guard: the move that shields it this turn, Row: how often in a row; Doll: its substitute's HP; the others: turns left
		bool bTormented = false, bSeals = false, bBond = false, bGrudge = false, bRages = false, bKeen = false, bFelled = false; int Choice = 0, Floats = 0, Stock = 0, Stocked[2] = {}, Roar = 0, Syrup = 0, Under[2] = {}; TArray<int> Did; bool bCurled = false, bPerched = false, bMiracle = false, bFlopped = false, bRose = false, bSank = false, bExposed = false, bSalted = false, bLifted = false; // Stocked: what Stockpile raised; Roar: turns of Uproar; bPerched: Roost, Under: its types before; Did: its moves so far; bFlopped: its last move did nothing; bRose, bSank: a stat this turn; bLifted: by Sky Drop
		// bKeen: its next move is aimed better; bFelled: stays on the ground; Floats: Telekinesis
		int Shape = 0, Stats[6] = {}, MimicAt = -1; FSlot Mimic; TArray<FSlot> Moves; // Shape: whom it has turned into, Moves: with these; Stats: where not its own; Mimic: in the place of one move
		// Ability, Types: if they were changed; Locked: the move it goes on with; Took: HP lost to the last hit of this turn, TookBy: its category
		bool bFocused = false, bSeeded = false, bSeen = false, bFlashFire = false, bFresh = true, bMoved = false, bHit = false, bRest = false, bReady = false, bShifted = false, bLoafs = false; // bFresh: came in this turn; bMoved: has had its move this turn; bRest: must recharge; bReady: its power is gathered
		bool bLoves = false, bHeld = false, bStays = false, bCursed = false, bNightmare = false, bRooted = false, bRinged = false, bCharged = false, bSmall = false, bNimble = false;
		int Bond[BondCount] = {}, TookFrom = -1, Joined = 0; bool bCenter = false, bHelped = false, bChorus = false; // Bond: whose doing it is; TookFrom: who hit it last this turn; Joined: the Pledge that waits for this one's; bCenter: Follow Me; bChorus: Round, after its partner's
	} Vol[4];
	int LastMove = 0;
	// two against two: 0 and 2 stand on the player's side, 1 and 3 on the other. In BattleDouble.cpp
	using FSpots = TArray<int, TInlineAllocator<4>>; FOrder Plan[4]; TArray<int> Queue, Fresh; int Chosen[4] = { -1, -1, -1, -1 }, Pair = -1, Swaps = -1, Fell[2] = {}; bool bSpread = false, bMore = false, bDrawn = false; // Queue: who still moves; Fresh: who has just come and does nothing before all have; Chosen: whom each aims at; Pair: who faces whom now, as 4 * one + the other; Swaps: by Ally Switch; bSpread: a move that hits several, bMore: another after this one; bDrawn: by Lightningrod and its like
	int Facing(int Who) { if (!bDouble) return Who ^ 1; if (Pair >= 0) { if (Who == Pair >> 2) return Pair & 3; if (Who == (Pair & 3)) return Pair >> 2; } return Down(Who ^ 1) && !Down(Who ^ 3) ? Who ^ 3 : Who ^ 1; }
	FSpots All(int From = 0) const { return bDouble ? FSpots{ From, From ^ 1, From ^ 3, From ^ 2 } : FSpots{ From, From ^ 1 }; }
	FSpots Foes(int Who) { if (!bDouble) return { Who ^ 1 }; FSpots R; for (int W : { Who ^ 1, Who ^ 3 }) if (!Down(W)) R.Add(W); return R; }
	int Mate(int Who) { return bDouble && !Down(Who ^ 2) ? Who ^ 2 : -1; } bool Beside(int Who, std::initializer_list<const TCHAR*> Names, bool bGuards = false) { const int M = Mate(Who); return M >= 0 && (bGuards ? Guards(M, Names) : Any(M, Names)); } // the one beside it has such an Ability
	bool By(int Who, EBond What, int Whose) const { return !bDouble || Vol[Who].Bond[What] == Whose; } int Carries(int Who) { for (int W : All(Who)) if (W != Who && Vol[W].bLifted && By(W, ByLift, Who)) return W; return -1; } // whom it has taken up by Sky Drop
	FSpots Paced(); void Meets(int Who) { if (!(Who & 1)) return; TSet<int>& F = Fought[Who >> 1]; F = { Active }; if (Member(2) >= 0) F.Add(Active2); Been.Append(F); } int Sports() const { int R = 0; for (const FVolatile& B : Vol) R |= B.Sports; return R; } bool Roars() const { for (const FVolatile& B : Vol) if (B.Roar) return true; return false; }
	TArray<FMon>& Rest(int Who) { return Who == 2 && Partner ? Helpers : !(Who & 1) ? Party : Who == 3 && Trainer2 ? Others2 : Others; } void Drop(int Who) { if (NextUp == Who) NextUp = -1; Queue.Remove(Who); } // those that are not out; its move is lost
	int Hurry(int Who); FSpots Aims(int Who, const FMove& V); void Reach(int Who, const FMove& V, int Number, int Previous, bool bBounced); void Decide(int Who); void SettleTwo(); void SwapPlaces(int Who); bool Together(int Who, const FMove& V); bool Joins(int Who, FMove& V); void Joined(int Who, const FMove& V); // what else it adds to its priority; at whom a move goes; the move at one of them; a trainer's or a wild one's plan; moves with a partner, and the Pledges
	bool Treat(int Item, int For, bool bAsks); bool Toss(int Ball); void Company(int Who); static int CheckDouble(const FDex& D, const FMon& Plain); // Company: Abilities that work on the partner when it comes in
	int Below(int N) { return Luck.RandHelper(N); }
	bool bMegaRing = false; int MegaBy[2] = { -1, -1 }, MegaAs[2] = {};
	int MegaForm(int Who) { return MegaBy[Who & 1] == Key(Who) ? MegaAs[Who & 1] : 0; }
	void Megas(int Mask); int MegaAbility(int Form) const { if (const int* A = Dex.MegaAbilities.Find(Form)) return *A; return Dex.Kinds[Form].Abilities[0]; }
	int Ability(int Who) { if (Vol[Who].Ability >= 0) return Vol[Who].Ability; if (const int Form = MegaForm(Who)) return MegaAbility(Form); return Mon(Who).Ability; }
	bool Has(int Who, const TCHAR* Name) { return Dex.Abilities.IsValidIndex(Ability(Who)) && Dex.Abilities[Ability(Who)] == Name; }
	bool Any(int Who, std::initializer_list<const TCHAR*> Names) { for (const TCHAR* N : Names) if (Has(Who, N)) return true; return false; }
	bool Broken(int Who) { return bPierces && Mover >= 0 && Mover != Who; } // the attack ignores this one's Ability
	bool Guards(int Who, std::initializer_list<const TCHAR*> Names) { return !Broken(Who) && Any(Who, Names); }
	int Item(int Who) { return Has(Who, TEXT("Klutz")) || Vol[Who].Embargoed || Rooms[Magical] ? 0 : Mon(Who).Item; }
	bool Holds(int Who, int What) { return Item(Who) == What; }
	bool HoldsNamed(int Who, const TCHAR* Name) { return Dex.Items[Item(Who)] == Name; }
	int KindIndex(int Who) { if (Vol[Who].Shape) return Vol[Who].Shape; if (const int Form = MegaForm(Who)) return Form; return Mon(Who).Index; }
	const FKind& Kind(int Who) { return Dex.Kinds[KindIndex(Who)]; }
	int Base(int Who, int S, bool bRaw = false) { if (Rooms[Wondrous] && !bRaw) S = S == DEFENSE ? SPDEFENSE : S == SPDEFENSE ? DEFENSE : S; return Vol[Who].Stats[S] ? Vol[Who].Stats[S] : Dex.Stat(Mon(Who), S, MegaForm(Who)); } // before its stages
	const int (&Types(int Who))[2] { return Vol[Who].Types[0] >= 0 ? Vol[Who].Types : Kind(Who).Types; }
	bool KindsType(int Who, int Type) { const int (&T)[2] = Types(Who); return T[0] == Type || T[1] == Type; }
	bool Down(int Who) { return Mon(Who).Now <= 0; }
	bool Full(int Who) { return Mon(Who).Now >= Dex.Most(Mon(Who)); }
	bool Sated(int Who) { return Full(Who) || Vol[Who].Unhealed; } // nothing heals it
	int Part(int Who, int N) { return FMath::Max(1, Dex.Most(Mon(Who)) / N); }
	bool Sleeps(int Who) { return Mon(Who).Status == EStatus::Asleep || Has(Who, TEXT("Comatose")); }
	int Key(int Who) { return Who & 1 ? 100 + Mon(Who).Tag : Who && Partner ? 200 + Helper.Tag : Member(Who); }
	void Say(const FSaid& What, const TArray<FString>& Names = {});
	void Dodges(int Who) { if (Away(Who) == EAway::Here && Mon(Who).Status != EStatus::Asleep && Mon(Who).Status != EStatus::Frozen) Shows.Add({ EShow::Dodge, Who }); Both(TEXT("avoided"), Who); }
	void Both(const TCHAR* What, int Who, const FString& Second = FString()) { Say(Dex.Both[What][Side(Who)], { Dex.Name(Mon(Who)), Second }); }
	void Duo(const TCHAR* What, int Who, const FString& Third = FString()) { const int Its = Facing(Who); Say(Dex.Both[What][(Who ^ Its) & 1 ? (!(Who & 1) ? Side(1) : Trainer ? 5 : 3) : !(Who & 1) ? 0 : Trainer ? 6 : 4], { Dex.Name(Mon(Who)), Dex.Name(Mon(Its)), Third }); } // of both that are out
	FSaid Told(const TCHAR* What, int Who, const FString& Second = FString());
	// shields, locks and what comes later, in BattleMoves.cpp
	bool Refuses(int Who, const FMove& V); bool Works(int Who, const FMove& V); bool Shuts(int Who, const FMove& V); bool Covers(int Who, const FMove& V) { return Vol[Facing(Who)].Doll && !(V.Flags & 0x2000) && !Has(Who, TEXT("Infiltrator")); } // Fails and Special for them; a shield before the foe; its substitute
	enum class EAway { Here, Air, Ground, Water, Gone }; EAway Away(int Who); bool Reaches(int Who, const FMove& V); // where it hides during its move; whether this one's move finds the foe there
	TArray<int> Reserve(int Who); void Leave(int Who); void Trade(int Who, int To, bool bPass, bool bDragged = false); void Pivots(int Who, bool bPass = false); void Hunted(int Who); bool Drags(int Who, bool bPreview = false); void Resume(); // who could come; goes back; another comes; leaves by its own move; Pursuit on the way; Who is driven out; the rest of the turn
	int Called(int Who, const FMove& V); bool Becomes(int Who, bool bPreview = false); // the move that this one calls, 0: none; turns into the foe
	void Follows(int Who, const FMove& V, bool bReached); void Unstock(int Who); TArray<int> Guises(int Who, const FMove& V); void Lifts(int Who, const FMove& V); void Frees(int Who); const int (&Around())[3]; void Lands(int Who); // after a hit; types it could turn into; Sky Drop's two halves; what the place gives: move, type, what else; Lands: on the ground, to stay
	void Comes(int Who); void Expire(int Who); // at the end of a turn
	// what they hold, in BattleItems.cpp
	bool Stuck(int Who); bool CanTake(int Who); void Lose(int Who, bool bForGood = false); void Spend(int Who); void Gets(int Who, int What, bool bBack = false); void Return(); void Ends(EEnd How) { End = How; MegaAs[0] = MegaAs[1] = 0; Return(); } // Return: the party has its own things again
	bool Nervous(int Who) { for (int W : Foes(Who)) if (!Down(W) && Any(W, { TEXT("Unnerve"), TEXT("As One") })) return true; return false; } int Berry(int Who) { const int I = Item(Who); return Dex.Goods.IsValidIndex(I) && Dex.Goods[I].Pocket == 3 && !Nervous(Who) ? Dex.Goods[I].Hold : 0; } // what its Berry does
	bool Taste(int Who, int What, bool bForced); void Eaten(int Who); bool Softens(int Who, const FMove& V, int Effect); void Relish(int Who, const FMove& V, int Effect); void Loots(int Who, const FMove& V); int HeldType(int Who, int Number);
	int Choice(int Who) { const int I = Item(Who); return I == 220 || I == 287 || I == 297 ? Vol[Who].Choice : 0; } bool HeldBy(int Who, int What, std::initializer_list<const TCHAR*> Kinds); void Works(int Who); void Tends(int Who); void Lasts(int Who); void Pays(int Who, const FMove& V); void Shines(int Who, const FMove& V); int Jewel = 0, Landed = 0; // the move a Choice item keeps it to; a thing that helps only these kinds; "used its ..."; what helps when it is needed; what works at the end of each turn; what a move costs or gives; a Gem, Jewel: the type it lifts, plus one; Landed: the damage of this move so far
	// Softens: its Berry weakens the attack; Relish: Berries that wait for a hit; Loots: after one
	// the field, in BattleField.cpp
	bool SetLand(ELand What, int Who); void Blend(int Who); bool Stands(int Who) { return Grounded(Who) && Away(Who) == EAway::Here; } bool LandKeeps(int Who, EStatus S); bool Falls(int Who); static ELand LandOf(int Number); // Stands: where a terrain works; Falls: out of the air
	bool Grounded(int Who); ECombatWeather Weather(); bool SetWeather(ECombatWeather What, int Long); void ClearSide(int Who, bool bHazards, bool bScreens); bool LayWeb(int Who); bool LayRocks(int Who); bool LaySpikes(int Who); bool LayPoison(int Who);
	bool Special(int Who, const FMove& V); bool Fails(int Who, const FMove& V); // moves that do something of their own; whether a status move would do nothing now
	int Arms(int Who, const FMove& V); int Fixed(int Who, const FMove& V); int Might(int Who, const FMove& V, int Power); int Attack(int Who, const FMove& V, bool bCritical); int Guard(int Who, const FMove& V, bool bCritical); int Final(int Who, const FMove& V, bool bCritical, int Effect);
	int Aim(int Who, const FMove& V); int HitType(int Who, const FMove& V); int Weight(int Who); int Faints(int Who); int Raised(int Who);
	// Abilities, in BattleAbility.cpp
	void Tell(int Who) { Say(Dex.Said[TEXT("ability")], { Dex.Name(Mon(Who)), Dex.Abilities[Ability(Who)] }); }
	void Arrive(int Who); void Wakes(int Who); void Takes(int Who, int NewAbility); static bool Fast(const FString& Name); // what waits for one that comes in; its Ability at work; another Ability; one that can't be changed
	FMove Shaped(int Who, int Number); int Urgency(int Who, int Number); bool Pierces(int Who, const FMove& V); bool Blocks(int Who, const FMove& V, bool bPreview = false); int Boost(int Who, const FMove& V);
	bool StopsStatus(int Who, EStatus S); void Struck(int Who, const FMove& V, int Before, bool bCritical); void Touched(int Who); void Felled(int Who); bool Trapped(int Who); bool Loves(int Who, bool bCan = false);
	template<class T> bool Proves(int Who, T Do) { const int At = Shows.Num(); if (!Do()) return false; Tell(Who); FShow S = Shows.Pop(); Shows.Insert(MoveTemp(S), At); return true; } // names the Ability first, but only if it did something

	bool Aches(int Who, int N, const TCHAR* Words, const FString& Second = FString()); void Close(int Who);
	bool Shielded(int Who) { return Sides[Who].Time[Safeguard] && Mover >= 0 && Mover != Who && !Has(Mover, TEXT("Infiltrator")); }
	void Hurt(int Who, int By); void Restore(int Who, int By); void Ill(int Who, EStatus S);
	int Pace(int Who); int Power(int Who, const FMove& V); int Critical(int Who, const FMove& V); void Clear(int Who);
	int Side(int Who) const { return !(Who & 1) ? 0 : Trainer ? 2 : 1; } // whose message
	int Picks(int Who = 1); // the other one's move
	int Worth(int Move, int Who = 1); // how good a trainer finds it; 100 is plain
	static bool Made(const FMove& M);
	int Blow(int Who, const FMove& M, int Power, bool bCritical, int Roll, int Effect); void Next(bool bOpening = false, int Who = 1); void Open(ECombatWeather Outside); void Begin();
	bool Copyable(int Number) const; bool CanConfuse(int Who); bool Confuse(int Who, const FMove& V, bool bDirect, const TCHAR* Words = TEXT("confused"));
	bool CanYawn(int Who); FSlot* Spited(int Who); void Bind(int Who, int Number); void Unbind(int Who, bool bSay);
	void Use(int Who, int Slot); void Execute(int Who, int Number, bool bBounced = false); void Strike(int Who, const FMove& V, int Number); void Crash(int Who);
	bool CanAfflict(int Who, EStatus S, int From); bool Afflict(int Who, int Condition, int From = -1, bool bBadly = false); void Change(int Who, int Stat, int By, bool bByOther, bool bSay); // From: who causes it, -1 nobody
	static int CheckMoves(const FDex& D, const FMon& Plain); static int CheckField(const FDex& D, const FMon& Plain);
	void Eat(int Who); bool Fallen(); bool Over(); void Finish(); void After(); void Reward(int From); void Gain(int For, int Exp, int From = 1); void Enter(int To, bool bDragged = false, int Who = 0); // Fallen: who fell, told once; Finish: the end of the turn, and what comes next
	void Settle();
};
