// Aspertia City, the first piece: reads extracted/game/ and the imported assets, and runs the field. Its story is run by Story.cpp.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "Sound.h"
#include "Story.h"
#include "Staging.h"
#include "RemasterGame.generated.h"

class FJsonObject; class UStaticMesh; class UStaticMeshComponent; class UMaterialInstanceDynamic; class UCameraComponent; class UTexture2D;
using FObj = TSharedPtr<FJsonObject>;

// Directions as the ROM numbers them
enum { NORTH, SOUTH, WEST, EAST };
int SeasonNow(); float HourNow(); extern int DebugSeason, DebugTime; /* the debug menu's; 0: the real one */ bool Night(); // 0 spring .. 3 winter; -Season= and -Hour= for tests

UTexture2D* ShinyPicture(const FString& Name, const TCHAR* Folder = TEXT("shiny")); void Dye(class UMaterialInstanceDynamic* Look, const FMon& M, const FString& Name); // Shiny.cpp
struct FFigure
{
	int Id = -1, Script = 0, Sprite = 0; bool bShiny = false; // as the story knows them
	FIntPoint At = FIntPoint::ZeroValue, From = FIntPoint::ZeroValue;
	FIntPoint Known = FIntPoint(MIN_int32, 0); bool bOver = false, bWasOver = false; // on which floor of At and of From, where one way goes over another; Known: the tile that was last found out for
	int Facing = SOUTH, Home = SOUTH, Frames = 0, Steps = 0;
	float Nudge = 0; // cm nearer: two in one plane would paint their empty pixels over each other
	float Moving = 0, Speed = 0; // tiles left in this step, tiles a second
	FVector2D Size = FVector2D(2, 2); // in tiles
	TArray<TPair<int, int>> Queue; float Pause = 0, Hop = 0, HopFor = 0, Raise = 0; bool bLocked = false, bStill = false; TOptional<FVector> Borne; /* carried there, whatever the floor: Dragons.cpp */ TCHAR Bubble = 0; float BubbleLeft = 0; // what a script makes them do: movement code, times
	bool Busy() const { return Moving > 0 || Pause > 0 || Queue.Num(); }
	int Sight = 0; // of a trainer, in tiles
	TArray<int> Ways; bool bWalks = false, bScenePerson = false; FIntPoint Goal = FIntPoint(-1, -1); /* where a walk of the story leads, when that is known */ FIntPoint Start = FIntPoint::ZeroValue, Area = FIntPoint::ZeroValue; float Wait = 1; // turns or walks by itself
	UStaticMeshComponent* Quad = nullptr; UMaterialInstanceDynamic* Look = nullptr; UStaticMeshComponent* Reflect = nullptr;
};
// A Pokemon in battle, as it is shown: the rules are already further
struct FFighter
{
	float ExpStart = 0, ExpTime = 0, ExpDuration = 0;
	float Impact = 0, Recovery = 0, Promotion = 0;
	bool bCriticalTag = false;
	FMon Mon; float Hp = 0, Exp = 0, ExpTo = 0; // what the bars show
	float Size = 0, SizeTo = 0, Sunk = 0, SunkTo = 0, Act = 0, Hurt = 0; bool bMega = false; int Category = 0, Effect = -1, Shape = 0, Mega = 0; int Seen() const { return Shape ? Shape : Mega ? Mega : Mon.Index; } float EffectTime = 0; // Effect: row of notes/gemini/effects/effects.json; Act, Hurt: what is left of a move, of a blow
	UStaticMeshComponent* Quad = nullptr; UStaticMeshComponent* Earth = nullptr; UMaterialInstanceDynamic* Look = nullptr; float Time = 0; // Earth: the patch it stands on
	float Dodge = 0; float Came = -1, Lunge = 0, LungeTo = 0, Stayed = 0; bool bDown = false; int Whom = 0; // Whom: at whom it jumps; Dodge: what is left of its leap out of a move's way; Came: seconds since its Ball was thrown, -1 when it stands; Lunge: how far it has jumped at the other one
};
enum class EWeather : uint8 { Clear, Rain, Fog, Leaves, Petals, Snow, Sun, Sand, Count };
struct FSpark { FVector At, Go; float Left, Life, Size, Fall; FLinearColor Ink; int Kind; }; // Kind: 0 a square, 1 dust, 2 a thin ray, 3 a spike of a burst; Size in cm
enum class EBoard : uint8 { None, Commands, Moves, Balls, Party, Offer, Name, Target }; // Offer: change before the trainer's next one comes? Name: does the caught one get a nickname? Target: whom of four the move goes at
struct FCell { FString Text, Note; int Type = -1; FString Hint; bool bOff = false; };
enum class EScreen : uint8 { None, Party, Summary, Bag, Save, Shop, Boxes, Options, Map, Name, Dex, DexPage, Card, Nav, Medals, Habitat, NewEntry, Debug };
enum class EAsk : uint8 { No, Mon, Item, Save, Over, Quit, Shop, Trade, Box, KeyItem, FieldMove, Own, Version, Ship }; // what the question on the screen is about
enum { DO_FIGHT = 21, DO_NEW = 23, DO_DEX = 25, DO_PARTY, DO_BAG, DO_RESUME, DO_CARD = DO_RESUME /* its icon; the one stands only on the title, the other only in the field */, DO_SAVE, DO_BUTTONS, DO_QUIT = 32, DO_DEBUG = 40 /* draws the options' icon */, NAV_ITEM = 431, MEDAL_ITEM = 627 /* these two by their item */, MEDAL_FX = 0x4E /* from here on a script's effect shows a Medal */ }; // the menu's rows, by their icon; DO_BUTTONS: the layout on the title, all options in the game
struct FSavedPerson
{
	int Id = 0, Sprite = 0, Facing = 0, Home = 0; FIntPoint At = FIntPoint::ZeroValue, Start = FIntPoint::ZeroValue;
	bool bScenePerson = false, bVisible = true, bLocked = false, bStill = false;
};
struct FSaved
{
	FStory Story; int Zone = 0, Facing = 0; FIntPoint At = FIntPoint::ZeroValue; double Played = 0;
	bool bVisit = false; int Tune = 0; TArray<FSavedPerson> People; TArray<int> Waiting; TMap<int, TPair<FIntPoint, int>> Placed;
};
struct FSaveFileState
{
	TArray<uint8> Bytes; uint32 Stamp[9] = {}; bool bPresent = false, bKnown = true;
	bool operator==(const FSaveFileState& R) const { return bKnown && R.bKnown && bPresent == R.bPresent && FMemory::Memcmp(Stamp, R.Stamp, sizeof Stamp) == 0 && Bytes == R.Bytes; }
};
enum class ESaveResult { Failed, Written, Other, Unreadable, Newer };
// the saved game's bytes, and back: Menus.cpp. Unpack refuses what breaks a rule
constexpr uint32 SAVE_VERSION = 15; // 15: the other games and where each Pokemon was met, 14: which version of the game, 13: whose Ball is which, 12: breeding, 8: Pokedex and Trainer Card, 9: nicknames, 10: registered item and Repel
TArray<uint8> Pack(FSaved& G, int Items, uint32 Version = SAVE_VERSION);
int GameOf(const TArray<uint8>& Bytes); // the running game's number; 0: no whole save, or a newer one
bool Unpack(const TArray<uint8>& Bytes, FSaved& G, const FObj& Data, const FDex& Dex, bool bPlace = true); // bPlace off: Data is another game's, so places and people are not judged
bool Depart(FSaved& Run, int To, bool bBring, const FSaved* Fresh, const FObj& Data, const FDex& Dex, FString& Why); bool Across(FStory& S, int Index, int There, int Here, const FObj& Data, const FDex& Dex); // Regions.cpp
constexpr int STONE = 9100; // the looks of a floating stone: a number of our own, past the ROM's and the effects'
struct FDoor { int To, Door, Way, X, Z, W, H; };
struct FSign { FIntPoint At; int Script; };
struct FTrigger { int Script, Value, Var, X, Z, W, H; int VisitId = INDEX_NONE; };

UCLASS()
class ARemasterGame : public AGameModeBase
{
	GENERATED_BODY()
	friend class FRunner; friend class ARemasterHUD; friend struct FNameBoard; friend struct FStaging; friend struct FOpening; friend struct FStarters; friend struct FCrossing; friend struct FFlight; friend struct FAward; friend struct FBattleFieldFx; friend struct FBoardShow; friend struct FCall; friend struct FCup; friend struct FSailing; friend struct FIce;
public:
	ARemasterGame();
	virtual void BeginPlay() override;
	virtual void Tick(float Seconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;

	// What the HUD draws
	TArray<FString> Pages; int Page = 0; float Shown = 0, Opened = 0;
	bool bMenu = false; int Row = 0; float MenuOpen = 0, Fade = 0;
	bool bPlayStationLayout = true; // cross confirms; off: circle confirms, where Nintendo's A is
	TArray<FString> Rows; TArray<int> Values; int OnCancel = -1, Chosen = 0; // a question of the story and its answers
	TArray<TPair<FVector, TCHAR>> Bubbles() const;
	FVector Feet() const { return Base + Place(Hero); }
	TArray<FCell> MenuRows() const;
	FString Named(const FString& Text) const;
	int Letters(const FString& Text) const { return Named(Text).Len(); }
	struct FGlyph { int Index = 0, Left = 0, Step = 6; };
	TMap<TCHAR, FGlyph> Font; FIntPoint Cell = FIntPoint(12, 15);

	bool bTitle = false, bAsked = false; float TitleTime = 0; // the title screen: Title.cpp; bAsked: its menu is open

	// the menus: Menus.cpp. Cursor: in the party; Lifted: being moved there; InList, Top: in the Bag; Using: the item for whom is being chosen
	EScreen OnShow = EScreen::None; float Wipe = 1; int Cursor = 0, Lifted = -1, Leaf = 0, Reading = 0, Pocket = 0, InList = 0, Top = 0, Using = 0; bool bGive = false;
	float ListHeld = 0; FIntPoint PocketAt[6] = {}; bool bByName = false; bool CanLift() const { return !Fight && !Using && Picking <= 0 && !Lent.Num() && Story.Party.Num() > 1; } // ListHeld: seconds a direction is held; PocketAt: InList and Top of each pocket; bByName: how the Bag is sorted next
	FStory Story; int Zone = 0; double Played = 0;
	// the PC's boxes: Boxes.cpp. BoxMode: -1 closed, else 0 deposit, 1 withdraw, 2 move; BoxAt: the cursor's place, -1 on the box's name; BoxHeld: the one being moved
	int BoxMode = -1, BoxAt = 0, BoxHeld = -1; FString BoxSaid(const TCHAR* What) const; TArray<FString> Hints, OfferHints; // Hints: of the story's question, what each row is for
	// the Pokedex: Pokedex.cpp. DexList: 0 Unova's, 1 the national one; DexAt: the place in it, -1 not opened yet; DexShown: whose page, forms too; DexHeld: seconds a direction is held
	TSharedPtr<struct FPokedex> Zukan; int DexList = 0, DexAt = -1, DexShown = 0; float DexHeld = 0; FString DexWord(const TCHAR* What) const; FIntPoint DexTotals(int List) const; // seen, caught
	// its Habitat List. Page: the table, 0 tall grass, 1 dark grass, 2 rustling grass, 3 surfing, 4 rippling water, 5 fishing; bIn: the cursor is among the Pokemon; bFrom: the page was opened there
	struct FDweller { int Index, Least, Most, Low, High; }; // Least, Most: its chance of 100 where it is met, by part of the place; Low, High: its levels
	struct { int Area = -1, Page = 0, Season = 0, Pick = 0; bool bIn = false, bFrom = false; int Only = 0; TArray<int> Areas; } Nature; /* Only: the kind that is looked for, and where it lives */ bool HasHabitats() const; TArray<int> Habitats() const; TArray<FDweller> Dwellers(int Area, int Page, int Season, bool* bSeasons = nullptr) const; // Page, Season: -1 for all of them
	int Counted(const TArray<FDweller>& Some, bool bCaught) const; void OpenHabitats(int Only = 0); int Sought(const TArray<FDweller>& In) const; void Browse(int Way); void PlayHabitats(int Along, int Across, int Side); int AreaOf(int Of) const; int SpotOf(int Of) const; FString PartName(int Spot) const; FString AreaName(int I) const;
	TSharedPtr<struct FCard> Card; int CardSide = 0, CardPick = 0; double CardTurned = -9, CardSince = 0; // the Trainer Card: Card.cpp. CardPick: the badge
	static constexpr int MEGA_POCKET = 5; TArray<int> Goods(int FromPocket = INDEX_NONE) const; // in this pocket; MEGA_POCKET is ours, in the ROM's numbers the stones lie among the Items
	// FieldItems.cpp
	struct FMachineBits { uint32 Word[4] = {}; }; TArray<FMachineBits> MachineWords;
	int Bicycle = 0, RidingSprite = 0, RidingTune = -1;
	int SurfingSprite = 0, SurfingTune = -1, FishingSprite = 0, SmashSprite = 0, WildKind = 0;
	bool bRiding = false, bSurfing = false, bFishing = false, bRepelExpired = false;
	void ReadFieldItems(); void CheckFieldItems();
	void CheckEggs(); void SeedEgg(); TArray<int> Hatches; bool bHatchStep = false; void HatchNext(); void Hatch(); void CheckBreeding(); void CheckShiny(); bool bPurse = false; int Picking = 0; // Picking: 1 while a script asks for one of the party, then the answer, below 0
	int MachineMove(int Item) const;
	const TCHAR* MachineHint(const FMon& M) const;
	void StartMachine(int Item); void TeachMachine();
	void AskKeyItem(); void AnswerKeyItem(); bool IsFieldItem(int Item) const; void UseFieldItem(int Item);
	void OwnRules(); void AskOwn(bool bRelearn); void AnswerOwn(); void CheckOwn(); bool Switched(int Var) const; bool AutoRun() const; bool RepelsAll() const; TArray<int> OwnMoves; // Own.cpp. OwnMoves: those the relearner offers; none: a Bottle Cap asks for a stat
	FFigure Buddy; TSharedPtr<struct FWalkTalk> Walker; bool bBuddyPops = false; void ReadWalk(); FMon* Lead(); bool BuddyOut() const; void BuddyTo(FIntPoint To); void TickBuddy(float Seconds); bool TalkBuddy(); void StartTurn(); bool BuddyTalks(float Seconds); void Felt(TArray<uint8>& R, const FMon& M) const; int Answering(const FMon& M, FRandomStream& With) const; bool Feels(FVector& Where, int& Picture) const; void CheckWalk(); // Walking.cpp: the Pokemon behind the player
	// Living.cpp, and the birds in Walking.cpp. Leaves: the wings of the door that moves; Edge: the outer one of a wing that slides, 0 for one that swings
	struct FLeaf { TWeakObjectPtr<USceneComponent> On; FVector Home; float Edge; }; TArray<FLeaf> Leaves; float DoorOpen = 0; void FindDoor(FIntPoint At, float Open); void MoveDoor(); bool DoorOpens(float Seconds); void Tread(const FFigure& F); void TickLiving(float Seconds); TWeakObjectPtr<UStaticMeshComponent> Gripped; FTransform GrippedAt; float Swing = -1; int Hold(FIntPoint At); // Gripped: a model the story has taken hold of; Swing: seconds since it was set going
	TWeakObjectPtr<AActor> LivingIn; bool bTrees = false; TArray<FIntPoint> Fireflies; FIntPoint GlowFrom = FIntPoint::ZeroValue; int GlowZone = -1; float LeafWait = 0; TArray<FFigure> Flock; float FlockWait = 3, FlockUp = -1; bool DressMon(FFigure& F, int Index); void TickFlock(float Seconds); void ClearFlock();
	// Medals.cpp. Count: what the ROM counts, by its number; MedalUp: the picture shown while it is given, 0 none
	TSharedPtr<struct FMedals> Medals; int MedalSort = 0, MedalAt = 0, MedalUp = 0; float MedalSince = 0; void LoadMedals(const FObj& D); void Count(int What, int By = 1); void CountToday(int What, int Record, int By); void CountCatch(bool bFished); bool MedalEarned(int Medal) const; void CheckMedals(); int MedalNumber(int Which) const; void OpenMedals(); void PlayMedals(int Along, int Across, int Side); void CheckMedalRules();
	// DexNav.cpp. Stars: its perfect stats; bFight: in the battle with it
	struct FNav { bool bOn = false, bFight = false, bWater = false; int Zone = 0, Steps = 0, Stars = 0; FIntPoint At = FIntPoint::ZeroValue; FMon Mon; float Beat = 0; } Nav; int NavPick = 0;
	TArray<const FDex::FMeet*> NavSlots(bool bWater) const; TArray<int> NavKinds(bool bWater) const; FMon NavMeet(int Index, bool bWater, int& Stars); bool NavSeek(int Index, bool bWater); void NavMeets(); void NavEnds(bool bKept); bool NavStep(); void TickNav(float Seconds); FVector NavAt() const; void OpenNav(); void PlayNav(int Along, int Across, int Side); void CheckNav();
	// Phenomena.cpp. Lure: how likely a wild one has become; Type 0 none lives here, 1 grass, 2 a cave's floor or sand, 3 water. Stir: where the grass rustles; Kind: that ground
	struct FClimb { int Type = 0, Steps = 0, Block = 0, Chance = 0; bool Step(int Setting, FRandomStream& Luck); } Lure;
	struct FStir { bool bOn = false; FIntPoint At = FIntPoint::ZeroValue; TCHAR Kind = 0; int Item = 0, Beats = 0; float Beat = 0, Time = 0; } Stir; int StirSteps = 0;
	void Encounter(FMon&& Wild, int Kind, bool bTwo); TCHAR Stirs(FIntPoint T) const; bool StirUp(); static int StirItem(TCHAR Kind, int Zone, FRandomStream& Luck); bool StirStep(); void TickStir(float Seconds); void CheckStir();
	bool RegisteredShortcut(); bool RepelAllows(const FMon& Wild) const; void StepRepel();
	int FieldSprite() const; int FieldMusic() const; static int TuneOf(const FObj& S); void DressHero(); void Dismount();
	const TMap<int, int>& Bag() const;

	// Options.cpp, TownMap.cpp and Nickname.cpp; Extra: extracted/game/options.json. MapAt: the cursor on the Town Map, in the ROM's map's pixels, Cursor the place under it; bWorld: all regions are shown, WorldAt the cursor there; MapOut: 0 Unova to 1 the world; MapEye: what the middle of the screen shows
	TArray<FString> Avatars;
	int Avatar = 0;
	UTexture2D* AvatarArt(int Sprite) const; int OwnBack() const { return Avatars.IsValidIndex(Avatar) ? Dex.Throws.FindRef(Avatars[Avatar]) : 0; }
	struct FOptions { int Speed = 1, Music = 10, Sounds = 10; bool bScenes = true, bSet = false, bWindow = false, bQuickRun = true; int Frames = 0; } Options; void EaseOff(); int WildOf = BLACK2; void TickVersion(); void SwapVersion(); void AskVersion(); // Frames: 60, 120 or as many as it can
	FObj Extra; EScreen MapBack = EScreen::None; FVector2D MapAt = FVector2D::ZeroVector, WorldAt = FVector2D::ZeroVector, MapEye = FVector2D::ZeroVector; bool bWorld = false; float MapOut = 0; FNameBoard Namer; int NamingAt = -1; // NamingAt: who in the party, -1 the one just caught
	FString Word(const TCHAR* Key) const; const TArray<TSharedPtr<FJsonValue>>* MapPlace(int I) const; int MapHere() const; void Learn(const TArray<FString>* Told = nullptr); void Recall();

	// The clerk keeps the field script waiting while the counter is open.
	int ShopClerk = 0, ShopPocket = 0, ShopRow = 0, ShopTop = 0, ShopItem = 0, ShopCount = 0;
	FIntRect ClerkFrame;
	bool bShopCounter = false, bShopSell = false;
	double ShopWipe = -9, ShopListed = 0, ShopActed = -9; bool bShopLeaving = false; int ShopAct = 0, ShopHad = 0; FString ShopWord; // when the halves closed, the goods came in, the seller last did something; ShopHad: the money before it
	FString ShopLine(const TCHAR* Which, const TArray<FString>& With = {}) const;
	TArray<int> ShopGoods() const;
	int ShopPrice(int Item) const;
	bool ConfirmingTrade() const { return Asked == EAsk::Trade; }
	bool bLessonAsk = false, bReplace = false;
	int Lesson = 0, Student = 0, LessonRow = 0;
	TArray<FCell> LessonCells() const;

	// a battle: BattleScreen.cpp
	FDex Dex; TUniquePtr<FBattle> Fight; FFighter Fighters[4]; TSharedPtr<struct FBattleFieldFx> BattleFx; EBoard Board = EBoard::None; bool bMoveCard = false; int LastItem = 0, LastFor = 0; void UseInBattle(int Item); void UseLast(); int LastLeft() const; bool Shortcuts(); bool MegaChoice() const; bool bMegaArmed = false; // the last item used in a battle, on whom, how many are left
	TArray<FCell> Cells() const; // what can be chosen, two in a row
	const TArray<FMon>& Mine() const { return Lent.Num() ? Lent : Story.Party; }
	float CmOf(int Kind, int Who) const; float Cm(int Who) const { return CmOf(Fighters[Who].Seen(), Who); } float Tall(int Who) const; // of a kind on that side, of the one that is out: cm to a pixel of its picture, by its height in the Pokedex; how high it stands
	FVector Spot(int Who, float Up) const; 
	// two against two: BattleScreenTwo.cpp. Asking: which of the two is asked, 0 or 2; Orders: what they were told; Foe2, Ally: the second trainer, and the one beside the player
	int Asking = 0, LastMove[2] = {}, Foe2 = 0, Ally = 0; bool bPaired = false; FMon Met2; FBattle::FOrder Orders[2]; static const int PLACES[4]; // as they stand on the screen, the other side above
	TUniquePtr<FBattle> Pairing(int Seed, ECombatWeather Outside); bool Out(int Member) const; bool Aimed(int Who) const; FVector Mid(int Side, float Up) const; TArray<FCell> Marks() const;
	bool AskPair(); void Order(FBattle::FOrder O); void ChooseTwo(const TArray<FCell>& All, int Was); void GiveItem(int Item, int For); bool SendsTwo() const; int Backs(int Trainer) const; int Alongside() const;
	struct FEye { int Id, Far; }; TArray<FEye> Watchers; int EyeKind = 0; int Sees(const FFigure& F) const; bool SeenByTwo(); void EyeComes(int Which); // Watchers: the trainers who have seen the player; EyeKind: as the ROM's script for them asks: 1 a pair, 2 two of them, 3 two of them and a partner
	struct FLine { FString Text; int Whose = -1; }; TArray<FLine> Log; // what was said, the last one at the end; Whose: whose move it is

private:
	TArray<FSpark> Sparks; FVector Eyepoint; float FocusAge = 0, Fleeing = 0, WildEntry = 0; int FocusKey = -1, LastPrompt = -1; float PromptAge = 0; FString TalkName;
	float LensDown = 6, LensYaw = 0, Jolt = 0, ShotLeft = 0, Parade = -1, Versus = -1; int ShotAt = 0; bool bCut = true; // the battle's camera: ShotAt whom it looks at for ShotLeft seconds; bCut: jumps instead of gliding. Parade: the trainer before the stripes; Versus: the band before it
	UStaticMeshComponent* Me[2] = {}; float MeAt[2] = {}, MeTo[2] = {}, MeTime[2] = { -1, -1 }; // the player, and the trainer beside, throwing
	struct FMoveCue { int Number = INDEX_NONE, Who = 0; float At = 0, Long = 0; int Whom = 1; };
	FMoveCue MoveShow;
	FMoveCue MoveHit;
	void StartMoveShow(const FShow& S); void HitMoveShow(const FShow& S); bool CheckMoveShows() const;
	void Puff(FVector At, float Wide); void Scatter(FVector At, FLinearColor Ink, int Count, float Pace, float Fall);
	FRandomStream Luck; TArray<FMon> Lent; TMap<int, int> LentBag; bool bLending = false; int Turning = 0, Showing = 0, Picked[8] = {}; // Lent: for a player without a Pokemon; Turning: 1 into a battle, -1 out of it
	float Beat = 0, Rest = 0, Clock = 0, BallTime = -1; int BallShakes = 0, BallAt = 1; bool bBallHolds = false; UStaticMeshComponent* Ball = nullptr; UStaticMeshComponent* Ball2 = nullptr; // Ball2: of those at 2 and 3; BallAt: at whom one is thrown
	// catching: Catch.cpp. BallKind: the Ball's item; BallFrom: where it leaves the hand; BallDim: how dark the place is; BallPull: how far it is drawn into the Ball; bGotcha: the words of a catch are up; Dimmed: the lights as they were
	int BallKind = 4; FVector BallFrom; float BallDim = 0, BallPull = 0, NewAge = 0; bool bGotcha = false; TArray<TPair<class ULightComponentBase*, float>> Dimmed; int NewKind = 0; // NewAge: seconds of a new kind's page, NewKind
	void StartCatch(const FShow& S, float Wait, FVector From); void Catching(float Seconds); FVector BallPath(float T) const; float Verdict() const; bool Throwing() const; void DressBall(UStaticMeshComponent* On, int Item) const;
	bool CatchShot(const FVector& Wide, FVector& To, float& Down, float& Rate, float& Blur, int& Of) const; void OpenRegister(int Index); void Registering(float Seconds);
	int Foe = 0, Spotter = -1; FMon Met; bool bMet = false; // Foe: the trainer to fight, or 0; Met: a Pokemon the story wants met; Spotter: the trainer who has seen the player and comes
	UStaticMeshComponent* Face[2] = {}; float FaceAt[2] = {}, FaceTo[2] = {}, FaceTime = 0; // the trainers' pictures: 0 in its Pokemon's place, 1 behind it, 2 out of sight
	bool Seen(); int Tune() const; void Settle(); void Wake();
	void Seek(); void Open(); void Close(); void Play(float Seconds); void Show(const FShow& S); void DressFighter(int Who); void RevealMega(); int MegaWho = -1, MegaTo = 0; void CheckMega(); void Choose(); void Stand(float Seconds); void Aim();
	TArray<FMon>& Team() { return Lent.Num() ? Lent : Story.Party; }
	TArray<int> CandyLessons;
	void ReadOptions(); void WriteOptions() const; void ShowWindow() const; float Reads() const; void PlayOptions(int Along, int Across); void PlayDebug(int Along, int Across); bool OpenMap(); void PlayMap(); // Reads: letters a second
	bool bToName = false; FMon& Named(); void OpenNaming(int Member); void PlayNaming(); void Stow(); static void CheckNames(const FObj& Data, const FDex& Dex);
	bool bDemo = false; int Thrower[2] = {}; void Demonstrate(); void Teach(); // Bianca's lesson: Demo.cpp. Thrower: whose backs stand at the left, in Dex.Faces
	TArray<int> BoxActs, BoxPages; int BoxPage = -1; FStory BoxAway; void ReadBoxPage(); bool MoveAcrossBox(int There, int Here); void OpenBoxes(int Mode); void PlayBoxes(int Along, int Across, int Side); void AnswerBoxes(); void LookAt(); void LookedAt(); static void CheckBoxes(const FObj& Data, const FDex& Dex);
	void LoadDex(const FObj& D); void OpenDex(int Index = 0); void PlayDex(int Along, int Across, int Side); void Register(int Index); void CheckDex(const FObj& Scenes); void LoadCard(const FObj& D); void OpenCard(); void PlayCard(int Across);
	void StartLesson(int Member, int Move); void PlayLesson();
	void FinishChoice(); void BattleMessage(const FSaid& What);
	void MovePause(const TArray<FCell>& Cells, FIntPoint Direction);
	void Clearing(); FPostProcessSettings FieldLook; // the camera's, for after the battle
	void Title(); void PlayTitle(float Seconds); void AimTitle(float Seconds); void PlayBoot(float Seconds); float Boot = -1; /* seconds of the logo at the start */ void NewGame(); void Begun(); TUniquePtr<FStaging> Staging; friend struct FTitleShow; TSharedPtr<struct FTitleShow> TitleShow; // what stands and moves on the title screen
	void Frame(FVector At, float Down, float Sharp, float Blur, float Yaw = 0);
	UStaticMeshComponent* Figure(const FString& Name);

	UPROPERTY() TObjectPtr<UStaticMesh> Plane;
	UPROPERTY() TObjectPtr<AActor> Stage;
	UPROPERTY() TObjectPtr<AActor> Field; // the zone's own stage, while a battle has its own
	UPROPERTY() TObjectPtr<AActor> Eye;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	TSharedPtr<FJsonObject> Data, Edges, Crossings;
	const FGameKind* Newest(int Region) const; EAccess Access(int Region) const; FString Travel(int Region, bool bBring); void CheckTravel(); FSaved Snapshot() const; // Regions.cpp. Travel says why not; Snapshot: the running game as it would be saved
	// Port.cpp. Map: why the world map is open, 0 as the Town Map, 1 the clerk shows it, 2 to choose; Next: what follows her words; Ask: her question; bSails: on the way, the story waits; Shores: the regions as they were when the map opened, none without ships; bTeam: one that can fight waits there
	struct FVoyage { int Map = 0, Next = 0, Ask = 0, To = 0; bool bBring = true, bSails = false; struct FShore { EAccess State = EAccess::NotMade; int Badges = 0; bool bTeam = false; }; TMap<int, FShore> Shores; } Voyage;
	bool Sails(int Region) const; bool Ships() const; void ReadShores(); void Tells(const FString& Text); void PutClerk(); void AskShip(int What, const FString& Text, const TArray<FString>& Answers, int IfCancelled, int First); void AskDesk(); void AskSail(int Region); void AnswerShip(); void Embark(bool bOver); bool AtDesk(); void OpenWorld(int Why);
	FGameInfo Info; int Block = 0; bool ReadGame(int Game); int Mine(int Number) const { return Number < BLOCK ? Block * BLOCK + Number : Number; } int Ours(int Sprite) const; // Games.cpp. Mine: a number of 16 bits out of a script, in this game's block; Ours: a person's, shared with Unova if this game has no pictures of its own
	int Width = 0, Depth = 0; FBox2D Room; bool bOutside = true;
	FIntPoint Origin; int ScriptFile = 0, TextFile = 0; // the zone's first tile and files, as the ROM numbers them
	TMap<FString, TArray<FString>> SeasonMats;
	void ApplySeason(UStaticMeshComponent* C, const TMap<FString, TArray<FString>>& Map, bool bAgain = false) const;
	TArray<FString> Blocked; TArray<TArray<float>> Heights; TArray<FFigure> People; TArray<FSign> Signs; TArray<FDoor> Doors; TArray<FTrigger> Triggers, Waiting; TMap<int, TPair<FIntPoint, int>> Placed; // Placed: where the story puts people before they appear
	FFigure Hero; float Held = 0, CameraHeight = 0, Slope = 50; FVector Base = FVector::ZeroVector; /* where the zone lies in the world: next to its neighbours */ AActor* Day = nullptr; /* the light outside, kept from zone to zone */ TArray<UMaterialInstanceDynamic*> Heavens; TSharedPtr<struct FStreamableHandle> Ahead, TravelAhead; int WarmingZone = INDEX_NONE; TArray<FFigure> Beyond; /* the people over the border */ float Blend = 0, Banner = -1, SeasonBanner = -1; int SeenSeason = -1; FString Known; /* the place whose name was last shown */ int Going = -1; FIntPoint Arrive; int ArriveFacing = SOUTH;

	void WarmTravel(int To); void WarmNearby(); bool TravelReady(); void ClearTravel();
	static void ZoneAssets(const FObj& Scene, const FObj& Sprites, TArray<FSoftObjectPath>& Paths);
	TSharedPtr<struct FStreamableHandle> TravelSeason; bool bTravelSeasonRequested = false;
	void BattleAssets(TArray<FSoftObjectPath>& Paths) const;
	TMap<int,TPair<FIntPoint,int>> ValleyPoses;
	void Build(const FObj& S); void Load(int NewZone, FIntPoint At, int Facing, const FSaved* Visit = nullptr);
	void ReadWeather(const FObj& S); void Weather(float Seconds); void WeatherLight(const AActor* On, float Sun, float Sky);
	void StepWeather(const FFigure& F); void WeatherScript(int Code); void CheckWeather();
	EWeather WantedWeather = EWeather::Clear; TOptional<ECombatWeather> WeatherOnStage; float WeatherMix[(int)EWeather::Count] = {}, WeatherTime = 0, WeatherLightWait = 0, RainWait = 0;
	struct FPressGrass { FVector At = FVector::ZeroVector; float Left = 0, Force = 1; }; // Force: how far the blades are pushed
	FPressGrass PressGrass[4]; int NextPress = 0; bool bGrassBent = false;
	float Wetness = 0;
	// Water.cpp: field moves, Surf, Fishing and still-water reflections
	UPROPERTY() TObjectPtr<UStaticMeshComponent> SurfMount;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> EffectQuad;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> BobberQuad;
	enum class EFieldMove : uint8 { None, Cut, Strength, Smash, Surf };
	enum class EFishPhase : uint8 { None, Cast, Wait, Bite, Done };
	struct FFieldMoveState { EFieldMove Move = EFieldMove::None; int ActorId = -1, PartyIdx = 0; float Time = 0; FIntPoint Target = FIntPoint::ZeroValue; } FieldMove;
	struct FFishingState { EFishPhase Phase = EFishPhase::None; int Rod = 0; float Timer = 0, Window = 0; FIntPoint Spot = FIntPoint::ZeroValue; bool bBite = false; } Fish;
	float SurfTime = 0, SurfRippleLeft = 0;
	bool TalkFieldMove(); void AnswerFieldMove(); void TickFieldMove(float Seconds);
	bool TryPushBoulder(FIntPoint To, int Way); void FillHoles();
	TMap<int, float> Shaking; TSet<int> Flying; void PutStones(); void DressStone(FFigure& F); bool TryPushStone(FIntPoint To, int Way); void TickStones(float Seconds); void CheckStones(); float Balanced = 0; bool OnBeam(const FFigure& F) const; void Balance(float Seconds); // Stones.cpp, by person. Shaking: seconds left; Balanced: seconds without a step on a walkway
	void MountSurf(int PartyIdx, FIntPoint To); void DismountSurf(FIntPoint To);
	bool UseRod(int Item); void TickFishing(float Seconds);
	void UpdateSurfVisuals(float Seconds); void UpdateWaterEffects(float Seconds);
	void PlayCutFx(); void PlayCutIn(int PartyIdx); void SpawnWaterTests(); void CheckWater();
	struct FHealFxState { bool bOn = false; float Time = 0, Dur = 0, Starts = 0; int Nurse = -1; TArray<int> Members; TArray<float> From; /* Starts: when the light does; From: how well each one was */
		TWeakObjectPtr<class UProceduralMeshComponent> Rig; TWeakObjectPtr<UStaticMeshComponent> Machine; TWeakObjectPtr<class UPointLightComponent> Glow; TArray<TPair<TWeakObjectPtr<class ULightComponentBase>, float>> Lights; } HealFx; // Healing.cpp
	TArray<float> Hurt; double HurtAt = 0; void NoteHurt(); void TickHealing(float Seconds); void FilmHealing(); void EndHealing(); float SavedFor = 0; void StoreSave(bool bOver); void QuickSave(); // SavedFor: seconds the menu still says so
	float PlayHealFx(int Count, int PersonId);
	TWeakObjectPtr<class UMaterialParameterCollection> Wind;
	FRandomStream WeatherLuck{1729};
	void Light(); void Lamp(USceneComponent* On, FVector At); void Daylight(); float SunScale = 1, SkyScale = 1, LitFor = -1; UMaterialInstanceDynamic* Above = nullptr; /* the battle's painted sky */ TArray<class UPointLightComponent*> Lamps; // Daylight: what the clock makes of the light; LitFor: the hour it was made for
	void Dress(FFigure& F, int Sprite); void Land(FFigure& F, float Seconds);
	void Pose(FFigure& F, bool bRunning);
	FVector Place(const FFigure& F) const;
	// Castelia.cpp: streets that bend (tiles laid straight, shown on a curve, the camera turning along), the Gym's threads from cocoon to cocoon, the crowds of the avenues
	TArray<TArray<float>> Views; float ViewTime = 0, ViewLong = 1; bool bViewSoft = false, bBare = false; bool FilmWord(const FString& Word); void FilmLook(float Seconds); void Straighten(FVector Lens); // Film.cpp: a free camera for trailers
	struct FBend { FVector2D At; float Yaw = 0; int Line = 0, Front = 0, Index = 0; bool bOn = false; }; TArray<FBend> Bends; float Turned = 0, LooksDown = 0, Closer = 0; // Turned: the camera, clockwise; LooksDown: how far down it looks here, 0 as usual; Closer: how many tiles away it is, 0 as usual
	struct FThread { FIntPoint At, To; int Way, Out, Land; }; TArray<FThread> Threads; TArray<TPair<FIntPoint, int>> Lanes; int Strung = -1, Landing = 0; bool bRush = false;
	void ReadStreets(const FObj& S, int From); const FBend* Bend(FIntPoint T) const; FVector2D Bent(FVector2D P, float* Yaw = nullptr) const; void Stand(FFigure& F);
	bool Climb(FIntPoint T); bool Slide(); void Rush(float Seconds);
	TSharedPtr<struct FCoaster> Coaster; TOptional<FVector> Seat; void ReadCoaster(const FObj& S); void PressSwitch(int Which); bool BoardCart(FIntPoint T); bool Rides(); void PlayCoaster(float Seconds); // Nimbasa.cpp; Seat: where the player sits in a cart
	TSharedPtr<struct FMine> Pit; void ReadMine(const FObj& S); bool RideBelt(); float RunLift(int What, int Which, int Up); void PlayMine(float Seconds); // Clay's Gym: Driftveil.cpp
	TSharedPtr<struct FGale> Gale; void ReadWind(); bool Blown(); bool Windy() const; void PlayWind(float Seconds); float Gust(int Id); void Propellers(); void CheckWind(); // Skyla's Gym: Wind.cpp
	TSharedPtr<struct FDragons> Heads; void ReadDragons(); void ResetHead(); bool Aloft() const; float HeadTilt() const; bool OnHead(const FTrigger& T) const; void LightArrows(); float LightGate(int Gate); float RideHead(int Way); void PlayDragons(float Seconds); void CheckDragons(); void KeepVictors(int Badge); TArray<FString> Victors(int Badge) const; // Drayden's Gym: Dragons.cpp; Victors: who won a badge
	TSharedPtr<struct FCup> Cup; int CupTune = 0; bool bCupAsked = false; void CountCup(); // the World Tournament: Tournament.cpp
	TSharedPtr<struct FRunway> Runway; float FilmTilt = 0; void ReadRunway(const FObj& S); void Perform(int What, int A, int B, int C); void PlayRunway(float Seconds); // FilmTilt: how far down a film of the Gym looks
	float Height(FIntPoint T) const;
	TMap<FIntPoint, TPair<TCHAR, float>> Bridges; void ReadOver(); TPair<TCHAR, float> Floor(FIntPoint T, bool bOver) const; TPair<TCHAR, float> Floor(const FFigure& F) const { return Floor(F.At, F.bOver); } void Settle(FFigure& F); int Reach(const TPair<TCHAR, float>& From, FIntPoint To, bool bWater = false) const; // Bridges: the second floor of a tile, its ground and height (overpass.py)
	bool OpenBeyond(FIntPoint T) const; bool Free(FIntPoint T) const; TCHAR Ground(FIntPoint T) const { return Blocked.IsValidIndex(T.Y) && Blocked[T.Y].IsValidIndex(T.X) ? Blocked[T.Y][T.X] : '#'; } // as aspertia.py writes it
	static bool Open(TCHAR On) { return On == '.' || On == '"' || On == ':' || On == ','; }
	struct FBeside { int To, X, Z; }; TArray<FBeside> Beside; bool Cross(FIntPoint T); bool Leap(FIntPoint T); bool Alight(FIntPoint T); bool Rustle(); // Beside: 32 tiles of the next zone, walked into without a door
	bool Enter(FIntPoint T);
	void Say(const TArray<FString>& What);
	void Talk();

	// the story
	TSharedPtr<FJsonObject> Tale; TMap<int, FStoryFile> StoryFiles; TMap<int, FCommand> Commands; TSet<int> Skipped;
	FRunner Runner = FRunner(*this); bool bHold = false; TArray<FString> Offer; // bHold: the last page waits for an answer
	float FadeTo = 0; bool bAway = false; FVector2D Watched; float WatchedHigh = 0; float WatchFor = 0; FVector2D Eyes; // bAway: the camera looks at Watched
	bool Begin(int Number, int WithPerson = -1) { return Number > 0 && Runner.Start(Number, WithPerson); }
	void AtOnce(int Number);
	void Ask(const TArray<FString>& What, const TArray<int>& Answers, int First, int IfCancelled);
	bool Stepped();
	bool Waits();
	FFigure* Who(int Id);
	void Appear(const FObj& O);
	void Appear(int Id);
	void Appear(int Id, int Sprite, FIntPoint At, int Facing);
	void Vanish(int Id);
	void Route(FFigure& F, FIntPoint To, int Frames, bool bAcrossFirst);
	void Act(FFigure& F, float Seconds);
	void Follow(FIntPoint To);
	void Watch(FVector2D At, float High, float For) { Watched = At; WatchedHigh = High; WatchFor = For; bAway = true; }
	void Walk(float Seconds);
	void Live(FFigure& F, float Seconds, bool bFree);
	void Look(float Seconds);
	int Wanted() const;
	bool Down(FName A, FName B, FName C = NAME_None) const;
	bool Pressed(FName A, FName B, FName C = NAME_None) const;
	void SwapButtons();
	UPROPERTY() TObjectPtr<USpeaker> Speaker; int FieldTune = -1; float SoundLeft = 0, Bumped = 0; bool bWon = false, bTook = false; TArray<uint8> Recorded; bool bRecords = false; // FieldTune: what plays here outside battles; SoundLeft: seconds of the last sound a script waits for; Recorded: -Record writes what would be heard
	TSharedPtr<struct FEvolve> Evolving; TArray<int> Levels; // Evolve.cpp; Levels: the party's before a battle
	void Evolve(int Member, int Stone = 0); void Ripen(); void Stroll(); void PlayEvolve(float Seconds); bool AimEvolve(); void EndEvolve(); // Ripen: after a battle; Stroll: a step was walked
	bool Choosing() const; void Ring(bool bChoosing, bool bReading, bool bOpen, uint32 Was); uint32 Spot() const { return HashCombine(HashCombine(Row + Cursor * 64, Pocket + InList * 8), Leaf + Reading * 8 + (int)Board * 64 + bMoveCard * 4096 + ShopRow * 997 + ShopPocket * 7993 + ShopCount * 65537 + DexAt * 31 + DexList * 8191 + CardPick * 127 + Nature.Area * 1009 + Nature.Page * 12289 + Nature.Season * 24593 + Nature.Pick * 49157 + Nature.bIn * 98317); }
	FSaved Saved; bool bSaved = false, bSavedFromBackup = false, bDone = false; EAsk Asked = EAsk::No; int MenuAt = 0;
	FString SaveNotice; FSaveFileState SaveSource, OwnSave, OwnBackup, AskedSave, AskedBackup, DamagedMain; // identities of the files read, written or offered for replacement
	FString SaveFile() const; bool ReadSave(const FString& PathOverride = {}); ESaveResult WriteSave(bool bApproved, const FString& PathOverride = {}); void Resume(); void CheckSaves();
	FObj ShopData; TArray<int> ShopStock;
	void OpenShop(int Id, int Person); void ShopCounter(const TCHAR* Words); void ShopDoes(int Act, const FString& Words); void PlayShop(int Along, int Across); void AnswerShop(EAsk What);
	static void CheckShop();
	void Pick(int What); void Turn(EScreen To); void Question(EAsk What, const FString& Text, const TArray<FString>& Answers, int IfCancelled, int First = 0); void Answered(); void PlayScreen();
	bool Confirm() const; bool Cancel() const; bool Running() const; float Pace() const; float Steep() const; void Drift(float Seconds);

	// -Play="R5 U3 A S:name": presses the controller's buttons by itself, for tests without a window
	TArray<FString> Script; float ScriptWait = 0; FName ScriptKey; FIntPoint ScriptGoal; int ScriptSteps = 0, ScriptLost = 0; void Grant(const FString& Set, bool bFirst); bool Guide(const FString& Where, int& Way, int& Far) const; TArray<float> FrameTimes; FString FilmName; float FilmStep = 0, FilmWait = 0; int FilmLeft = 0, FilmAt = 0;
	void RunScript(float Seconds);
	int ControllerWait = 0;
	bool IsControllerCheckpoint(const FString& Name) const;
	void ControllerStep(const FString& Token);
	void Press(FName Key, bool bDown);
};

UCLASS()
class ARemasterHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
	static bool bWhite; bool bPlain = false; FLinearColor Dye(FLinearColor In) const; void DrawRect(FLinearColor Ink, float X, float Y, float W, float H) { Super::DrawRect(Dye(Ink), X, Y, W, H); } // Version.cpp. bPlain: pictures and lights, which look the same in both
	EScreen Covers = EScreen::None; // the screen that hid the whole world in the last picture
private:
	friend struct FNameBoard; friend struct FOpening; friend struct FStarters; friend struct FAward; friend struct FBattleFieldFx; friend struct FBoardShow; friend struct FCall; friend struct FSailing; friend struct FIce;
	UCanvas* HudCanvas() const { return Canvas; }
	// drawn in pixels as big as the letters'; Cuts: how much of the corners is cut off, from the upper left one clockwise
	void Shape(float X, float Y, int W, int H, int S, FIntVector4 Cuts, FLinearColor Ink);
	void DrawMedals(const ARemasterGame& G, int S, float X0, float Y0); void DrawPurse(const ARemasterGame& G, int S); void DrawMedalGift(const ARemasterGame& G, int S);
	void DrawNav(const ARemasterGame& G, int S, float X0, float Y0); void DrawNavMark(const ARemasterGame& G, int S);
	void Panel(float X, float Y, int W, int H, int S, FIntVector4 Cuts, FLinearColor Fill, FLinearColor Edge);
	void Box(float X, float Y, float W, float H, int S, float Alpha);
	void List(float X, float Y, int W, int S, const FString& Title, const TArray<FCell>& Cells, int Row, float Alpha, bool bIcons = false);
	void Bar(float X, float Y, float W, float H, int S, float Part, FLinearColor Ink);
	void Plate(const ARemasterGame& G, int Who, int S);
	void DrawFight(const ARemasterGame& G, int S); void DrawMega(const ARemasterGame& G, int S);
	void DrawTitle(const ARemasterGame& G, int S);
	bool DrawFieldSpark(const FSpark& P, FVector At, float Cm, float Rest, FLinearColor Ink, int S); void DrawWeather(const ARemasterGame& G, int S); void DrawBoot(const ARemasterGame& G); void DrawSparks(const ARemasterGame& G, int S); void DrawParade(const ARemasterGame& G, int S); void DrawVersus(const ARemasterGame& G, int S); void DrawClosing(float Part); void DrawPlace(const ARemasterGame& G, int S); void DrawSeason(const ARemasterGame& G, int S);
	void DrawMoveShow(const ARemasterGame& G); bool DrawEvolve(const ARemasterGame& G, int S);
	void Trainer(const ARemasterGame& G, int Look, float X, float FeetY, int Big, float Time, int Rows = 999);
	bool Self(const ARemasterGame& G, float Mid, float Feet, int Big, int Most, int Rows, float Light = 1); // the avatar from the front, by title.py: Most wide, its upper Rows; false: there is none (Options.cpp)
	void DrawScreen(const ARemasterGame& G);
	void DrawPause(const ARemasterGame& G, float Alpha);
	double PauseSince = 0, PauseSeen = -9; // when the pause menu came up, and when it was last drawn
	void DrawParty(const ARemasterGame& G, int S, float X, float Y, int Selected, const FString& Prompt, bool bCanBack = true);
	void DrawShop(const ARemasterGame& G, int S, float X0, float Y0);
	void DrawSheet(int S, float X0, float Y0, const FString& Title, int Sign, const FString& Help); void DrawLock(float X, float Y, int S, FLinearColor Ink); void DrawOptions(const ARemasterGame& G, int S, float X0, float Y0); void DrawMap(const ARemasterGame& G, int S, float X0, float Y0); void DrawNaming(const ARemasterGame& G, int S, float X0, float Y0);
	void DrawBoxes(const ARemasterGame& G, int S, float X0, float Y0);
	void NavTabs(const ARemasterGame& G, int On, int S, float X0, float Y0);
	void DrawTech(int S, float X0, float Y0, int Sign, const FString& Title, const FString& Help); void DrawDex(const ARemasterGame& G, int S, float X0, float Y0); void DrawHabitats(const ARemasterGame& G, int S, float X0, float Y0); void Tabs(const TArray<FString>& Names, int On, int S, float X0, float Y0); void DrawCard(const ARemasterGame& G, int S, float X0, float Y0);
	void DrawChoices(const ARemasterGame& G, const TArray<FString>& Choices, int Selected, int S, float Top, float Bottom, FLinearColor Accent);
	void Front(const FString& Name, const TCHAR* Folder, FIntRect Frame, FIntRect Box, float X, float FeetY, int Big, int S, int MaxW, int MaxH);
	void Front(const FDex& Dex, const FMon& M, float X, float FeetY, int S, int MaxW, int MaxH, float Time);
	void DrawCatch(const ARemasterGame& G, int S); void DrawRegister(const ARemasterGame& G, int S, float X0, float Y0); // Catch.cpp
	void Slant(float X, float Y, float W, int H, int S, int Lean, FLinearColor Ink);
	void Disc(float X, float Y, int R, int S, FLinearColor Ink);
	FString Fit(const FString& Text, int Width) const;
	void DrawLesson(const ARemasterGame& G, int S); void MoveCard(const ARemasterGame& G, int Id, const FString& Before, float X, float Y, int S); // 264 x 108
	TArray<FString> Fold(const FString& Text, int Most) const;
	void Picture(const FString& Name, const TCHAR* Folder, FIntRect Part, float X, float Y, int S, float Light = 1);
	void Icon(int Which, float X, float Y, int S, float Alpha = 1); // of notes/chatgpt/icons.json
	int Wide(const FString& Text) const;
	void Write(const FString& Text, float X, float Y, int Scale, int Count, float Alpha, bool bLight = false);
	UTexture2D* Art(const TCHAR* Name, const TCHAR* Folder = TEXT("ui"));
	UPROPERTY() TMap<FName, TObjectPtr<UTexture2D>> Arts; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Sheets[2]; UPROPERTY() TObjectPtr<UTexture2D> Clouds; int CloudsFor = -1; void Cloud(const ARemasterGame& G); // the maps of Unova and of the world: TownMap.cpp
};
