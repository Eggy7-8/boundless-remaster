// Two against two on the screen: who fights in pairs, what each of the player's two is told, and at whom it goes. The rules are in BattleDouble.cpp, the pictures in BattleScreen.cpp
#include "RemasterGame.h"
#include "Misc/CommandLine.h"

const int ARemasterGame::PLACES[4] = { 3, 1, 0, 2 };

bool ARemasterGame::SendsTwo() const // enough of the party can fight
{
	int Able = 0; for (const FMon& M : Mine()) Able += M.Now > 0; return Able > 1;
}

int ARemasterGame::Backs(int Trainer) const { return 2000 + Dex.Trainers[Trainer].Look; } // as battle.py numbers those who may stand beside the player

TUniquePtr<FBattle> ARemasterGame::Pairing(int Seed, ECombatWeather Outside) // none for one against one
{
	if (FParse::Value(FCommandLine::Get(), TEXT("-Foe2="), Foe2) | FParse::Value(FCommandLine::Get(), TEXT("-Ally="), Ally)) {} bPaired |= FParse::Param(FCommandLine::Get(), TEXT("Pair")); // for tests
	const bool bPair = Foe ? Foe2 || Ally || (Dex.Trainers[Foe].bTwo && SendsTwo()) : bPaired; if (!bPair) return nullptr;
	FBattle::FTwo T; T.Trainer = Foe; T.Trainer2 = Foe2; T.Partner = Ally;
	if (!Foe) { T.A = bMet ? Met : Dex.Meet(Luck, Zone); T.B = bMet && Met2.Index ? Met2 : Dex.Meet(Luck, Zone); Met2 = {}; }
	return MakeUnique<FBattle>(Dex, Team(), T, Seed, Outside);
}

FVector ARemasterGame::Mid(int Side, float Up) const { return Fight && Fight->bDouble ? (Spot(Side, Up) + Spot(Side ^ 2, Up)) / 2 : Spot(Side, Up); }

bool ARemasterGame::Out(int Member) const { return Member == Fight->Active || Member == Fight->Active2 || (Asking && Orders[0].What == FBattle::FOrder::Change && Orders[0].A == Member); }

bool ARemasterGame::Aimed(int Who) const // its plate has the colour of what is being chosen
{
	if (!Fight->bDouble || Board == EBoard::None || Board == EBoard::Name || Pages.Num()) return false; return Board == EBoard::Target ? PLACES[Row] == Who : Asking == Who;
}

TArray<FCell> ARemasterGame::Marks() const
{
	const int Slot = Picked[(int)EBoard::Moves]; const FMove& V = Dex.Moves[Fight->Slots(Asking)[Slot]->Move]; const auto Can = Fight->Targets(Asking, Slot); TArray<FCell> R;
	for (int Who : PLACES)
	{
		const FMon& M = Fight->Mon(Who); if (M.Now <= 0) { R.Add({ FString(), FString(), -1, FString(), true }); continue; }
		const int E = V.Category && (Who & 1) ? Dex.Against(V.Type, M) : 16; R.Add({ Dex.Name(M), FString::Printf(TEXT("Lv.%d"), M.Level), -1, E == 16 ? TEXT("") : !E ? TEXT("No effect") : E > 16 ? TEXT("Super") : TEXT("Resist"), !Can.Contains(Who) });
	}
	return R;
}

bool ARemasterGame::AskPair() // the first of the two that must be asked; when none has to, the turn goes by itself
{
	Orders[0] = Orders[1] = {}; Asking = Fight->Asked(0) ? 0 : 2; Picked[(int)EBoard::Moves] = LastMove[Asking / 2]; if (Asking && !Fight->Asked(2)) { Asking = 0; Fight->Turn({}, {}); FinishChoice(); return true; } return false;
}

void ARemasterGame::Order(FBattle::FOrder O)
{
	using FO = FBattle::FOrder; const int At = Asking / 2; Orders[At] = O; if (O.What == FO::Move) LastMove[At] = FMath::Max(0, O.A); else if (O.What == FO::Change) LastMove[At] = 0;
	OnShow = EScreen::None; Using = 0; if (!At && O.What != FO::Flee && Fight->Asked(2)) { Asking = 2; Picked[(int)EBoard::Moves] = LastMove[1]; Board = EBoard::Commands; Row = 0; return; }
	Fight->Turn(Orders[0], Orders[1]); Orders[0] = Orders[1] = {}; Asking = 0; Board = EBoard::None; FinishChoice();
}

void ARemasterGame::GiveItem(int Item, int For) // For: -1 for a Ball. It leaves the Bag now, and is put back when the player thinks again
{
	using FO = FBattle::FOrder; if (For < 0 && !Fight->Lone()) return BattleMessage(Dex.Said[TEXT("no_aim")]);
	if (For >= 0 && !Fight->Helps(Item, For)) return BattleMessage({ TEXT("It won't have any effect.") });
	(Lent.Num() ? LentBag : Story.Bag).FindChecked(Item)--; Order({ For < 0 ? FO::Ball : FO::Good, Item, For });
}

void ARemasterGame::ChooseTwo(const TArray<FCell>& All, int Was)
{
	using FO = FBattle::FOrder; const auto Go = [&](EBoard To) { Board = To; Row = To == EBoard::Moves ? Picked[(int)To] : 0; const TArray<FCell> New = Cells(); if (!New.IsValidIndex(Row) || (To != EBoard::Moves && New[Row].bOff)) Row = FMath::Max(0, New.IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); };
	if (Board == EBoard::Target && All[Row].bOff) Row = All[Row ^ 1].bOff ? Was : Row ^ 1; // over those it can't go at
	if (Cancel())
	{
		if (Board != EBoard::Commands) return Go(Board == EBoard::Target ? EBoard::Moves : EBoard::Commands); if (!Asking || !Fight->Asked(0)) return;
		if (Orders[0].What == FO::Good || Orders[0].What == FO::Ball) (Lent.Num() ? LentBag : Story.Bag).FindOrAdd(Orders[0].A)++;
		Orders[0] = {}; Asking = 0; Picked[(int)EBoard::Moves] = LastMove[0]; Row = 0; return;
	}
	if (!Confirm()) return;
	if (Board == EBoard::Commands)
	{
		if (Row == 0) { if (Fight->Usable(Asking)) return Go(EBoard::Moves); return Order({ FO::Move, -1 }); }
		if (Row == 2) { InList = Top = 0; return Turn(EScreen::Bag); }
		if (Row == 3) { if (Foe) return BattleMessage(Dex.Said[TEXT("norun")]); return Order({ FO::Flee }); }
		if (const FSaid No = Fight->Stays(Asking); No.Num()) return BattleMessage(No); return Go(EBoard::Party);
	}
	if (Board == EBoard::Moves)
	{
		if (All[Row].bOff) { const FSlot& S = *Fight->Slots(Asking)[Row]; return BattleMessage(S.PP > 0 ? Fight->Barred(Asking, S.Move) : Dex.Said[TEXT("empty")]); }
		Picked[(int)EBoard::Moves] = Row; if (Fight->Targets(Asking, Row).Num()) return Go(EBoard::Target); return Order({ FO::Move, Row });
	}
	if (Board == EBoard::Target) { if (!All[Row].bOff) Order({ FO::Move, Picked[(int)EBoard::Moves], PLACES[Row] }); return; }
	if (All[Row].bOff) return BattleMessage(Mine()[Row].Now <= 0 ? FSaid{ All[Row].Text + TEXT(" has no energy\nleft to battle!") } : FSaid{ Dex.Said[Row == Orders[0].A && Asking && Orders[0].What == FO::Change ? TEXT("selected") : TEXT("in_battle")][0].Replace(TEXT("{w0}"), *All[Row].Text) });
	Order({ FO::Change, Row });
}

// ---- before it: in the grass, and trainers who see the player together ----

constexpr int EYES = 3816, STEPS_TO[4][2] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }; // the ROM's script for those who have seen the player

int ARemasterGame::Alongside() const { const int Who = Story.Friend.bOn ? Story.Vars.FindRef(1) : 0; return Dex.Shown(Who) && Dex.Faces.Contains(Backs(Who)) ? Who : 0; } // the trainer who walks along; Story.cpp keeps the number

bool ARemasterGame::Rustles(int Kind) // a step in dark grass, or beside a partner: 40 of 100 are two, as in the ROM's code (overlay 36); beside a partner always
{
	const FDex::FGrass* W = (Kind ? Dex.DarkWild : Dex.Wild).Find(Zone); if (!W || Luck.RandHelper(100) >= W->Pool().Rate) return false;
	Met = Dex.Meet(Luck, Zone, Kind); if (Story.RepelSteps && !RepelAllows(Met)) return false; bMet = true; WildKind = 0; Ally = Alongside();
	if (Ally || (SendsTwo() && Luck.RandHelper(100) < 40)) { Met2 = Dex.Meet(Luck, Zone, Kind); bPaired = true; } Seek(); return true;
}

int ARemasterGame::Sees(const FFigure& F) const // from how many tiles; 0: not at all
{
	if (!F.Sight || F.Moving > 0 || F.Script < 3000 || F.Script >= 7000 || Story.Beaten.Contains((F.Script - 3000) % 2000)) return 0;
	const FIntPoint Step(STEPS_TO[F.Facing][0], STEPS_TO[F.Facing][1]); int Far = 1; while (Far <= F.Sight && F.At + Step * Far != Hero.At && Free(F.At + Step * Far)) Far++;
	return Far <= F.Sight && F.At + Step * Far == Hero.At ? Far : 0;
}

bool ARemasterGame::SeenByTwo() // a pair, when either of them sees the player, or two trainers at once; only while two can answer them
{
	Watchers.Reset(); EyeKind = 0; const int With = Alongside(); if (!With && !SendsTwo()) return false;
	for (const FFigure& F : People) if (const int Far = Sees(F), N = (F.Script - 3000) % 2000; Far && Dex.Trainers.IsValidIndex(N))
	{
		if (Dex.Trainers[N].bTwo)
		{
			const auto Person = [&](int Script) { const FFigure* Q = People.FindByPredicate([&](const FFigure& P) { return P.Script == Script; }); return Q ? Q->Id : F.Id; }; if (!SendsTwo()) continue;
			Watchers = { { Person(3000 + N), Far }, { Person(5000 + N), Far } }; EyeKind = 1; break;
		}
		if (F.Script < 5000 && Watchers.Num() < 2) Watchers.Add({ F.Id, Far });
	}
	if (Watchers.Num() < 2) { Watchers.Reset(); return false; } if (!EyeKind) EyeKind = With ? 3 : 2;
	Hero.Moving = Held = 0; Hero.From = Hero.At; Pose(Hero, false); UE_LOG(LogTemp, Display, TEXT("seen by two, as %d"), EyeKind); return Begin(EYES);
}

void ARemasterGame::EyeComes(int Which) // the mark, then the steps; the second of a pair walks beside the first
{
	if (!Watchers.IsValidIndex(Which)) return; FFigure* F = Who(Watchers[Which].Id); const FFigure* Lead = Who(Watchers[0].Id); if (!F || !Lead || (Which && F == Lead)) return;
	const int Way = EyeKind == 1 ? Lead->Facing : F->Facing; const FIntPoint Step(STEPS_TO[Way][0], STEPS_TO[Way][1]); int Steps = 0; while (Steps + 1 < Watchers[Which].Far && Free(F->At + Step * (Steps + 1))) Steps++;
	F->Home = Way; F->Queue.Add({ Way, 1 }); F->Queue.Add({ 75, 1 }); if (Steps) F->Queue.Add({ 8 + Way, Steps }); if (!Which || EyeKind > 1) { Hero.Facing = Way ^ 1; Pose(Hero, false); }
}
