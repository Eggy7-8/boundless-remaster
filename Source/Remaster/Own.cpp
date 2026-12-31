// What Boundless adds to Black 2's rules: the level cap, what the difficulty changes, the options on Select, and its items and move relearner for the party. Where the ROM has each: notes/helpers/own/systems.md.
#include "RemasterGame.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterOwn, Log, All);

enum { AUTO_RUN = 0x500F, LEVEL_CAP = 0x5001, INFINITE_REPEL = 0x5011, EGG_MOVES = 0x508A, CAPSULE = 770, PATCH = 771, BOTTLE_CAP = 811, GOLD_CAP = 812, MOCHI = 823, SE_CAP = 1391 }; // the script's variables, then items

static FSaid With(const FSaid& Pages, const FString& A, const FString& B = FString()) { FSaid R; for (const FString& P : Pages) R.Add(P.Replace(TEXT("{w0}"), *A).Replace(TEXT("{w1}"), *B)); return R; }

bool ARemasterGame::Switched(int Var) const { return Story.Vars.FindRef(Var) == 1; }
bool ARemasterGame::AutoRun() const { return Switched(AUTO_RUN); }
bool ARemasterGame::RepelsAll() const { return Switched(INFINITE_REPEL); }

void ARemasterGame::OwnRules()
{
	static const int Caps[] = { 15, 21, 28, 34, 38, 45, 53, 58, 74 }; // by badges
	const int Raised = Story.Vars.FindRef(LEVEL_CAP); Dex.Cap = Raised > 99 ? 100 : FMath::Max(Raised, Caps[FMath::Min(8, Story.Badges.Num())]);
	Dex.Shift = (Story.Difficulty - 1) * Dex.Shifts.FindRef(Zone); Dex.bHard = Story.Difficulty == 2; static const bool bAll = FParse::Param(FCommandLine::Get(), TEXT("Shiny")); Dex.Rolls = bAll ? 8192 : Story.Bag.FindRef(SHINY_CHARM) > 0 ? 3 : 1; // the switch is for looking at them
}

FSaid FDex::Special(int Item, FMon& M) const
{
	const FKind& K = Kinds[M.Index]; const int Before = Most(M); const auto Grown = [&] { if (M.Now > 0) M.Now = FMath::Clamp(M.Now + Most(M) - Before, 1, Most(M)); }; const auto Says = [&](const FString& Key, const FString& What = FString()) { return With(Said[Key], Name(M), What); };
	static const int Vitamins[] = { HP, ATTACK, DEFENSE, SPEED, SPATTACK, -1, -1, SPDEFENSE }; // from item 45 on
	if (const FString* Mint = Mints.Find(Item)) { const int To = Natures.Find(*Mint); if (M.Nature == To) return {}; M.Nature = To; Grown(); return Says(FString::Printf(TEXT("mint%d"), Item)); }
	if (Item >= 45 && Item <= 52 && Vitamins[Item - 45] >= 0)
	{
		const int S = Vitamins[Item - 45]; int Sum = 0; for (int V : M.EV) Sum += V; const int By = FMath::Min3(10, 100 - M.EV[S], 510 - Sum); if (By <= 0) return {};
		M.EV[S] += By; Befriend(M, 5, 3, 2); Grown(); return Says(TEXT("base_rose"), Stat(S));
	}
	if (Item == MOCHI) { int Sum = 0; for (int& V : M.EV) { Sum += V; V = 0; } if (!Sum) return {}; Grown(); return Says(TEXT("bases_reset")); }
	if (Item == GOLD_CAP) { bool bAny = false; for (int& V : M.IV) { bAny |= V < 31; V = 31; } if (!bAny) return {}; Grown(); return Says(TEXT("all_maxed")); }
	const bool bHidden = K.Abilities[2] && M.Ability == K.Abilities[2] && M.Ability != K.Abilities[0] && M.Ability != K.Abilities[1]; int To = 0;
	if (Item == CAPSULE && !bHidden && K.Abilities[1]) To = M.Ability == K.Abilities[0] ? K.Abilities[1] : K.Abilities[0];
	if (Item == PATCH) To = bHidden ? K.Abilities[0] : K.Abilities[2]; // back again too, as the hack does. shortcut: to the first one, where the game goes by its hidden number; if those are ever kept
	if (!To || To == M.Ability) return {};
	M.Ability = To; return Says(TEXT("ability_now"), Abilities[To]);
}

TArray<int> FDex::Forgotten(const FMon& M, bool bEggs) const
{
	TArray<int> R; const auto Add = [&](int Move) { if (Move > 0 && !R.Contains(Move) && !M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == Move; })) R.Add(Move); };
	for (const auto& L : Kinds[M.Index].Learns) if (L.Value <= M.Level) Add(L.Key);
	if (bEggs) for (int Move : EggMoves(M.Index)) Add(Move);
	return R;
}

TArray<int> FDex::EggMoves(int First) const
{
	 for (int i = 0; i < Kinds.Num(); i++) if (Kinds[i].Evolves.ContainsByPredicate([&](const FKind::FInto& E) { return E.To == First; })) { First = i; i = -1; } // Egg moves are kept with the one that hatches
	return Eggs.IsValidIndex(First) ? Eggs[First] : TArray<int>();
}

void ARemasterGame::AskOwn(bool bRelearn)
{
	const FMon& M = Story.Party[Cursor]; OwnMoves.Reset(); TArray<FString> What, Notes;
	if (bRelearn)
	{
		OwnMoves = Dex.Forgotten(M, Switched(EGG_MOVES)); if (!OwnMoves.Num()) return Say(With(Dex.Said[TEXT("none_forgotten")], Dex.Name(M)));
		for (int Move : OwnMoves) { const FMove& V = Dex.Moves[Move]; What.Add(V.Name); Notes.Add(FString::Printf(TEXT("%s   Power %s   PP %d   Accuracy %s"), *Dex.Types[V.Type], V.Power > 1 ? *FString::FromInt(V.Power) : TEXT("-"), V.PP, V.Accuracy > 100 ? TEXT("-") : *FString::FromInt(V.Accuracy))); }
	}
	else for (int S = HP; S <= SPEED; S++) What.Add(Dex.Stat(S));
	What.Add(TEXT("Cancel")); Question(EAsk::Own, bRelearn ? FString() : Dex.Said[TEXT("max_which")][0], What, What.Num() - 1); Hints = Notes;
}

void ARemasterGame::AnswerOwn()
{
	FMon& M = Story.Party[Cursor];
	if (OwnMoves.Num()) { if (OwnMoves.IsValidIndex(Chosen)) StartLesson(Cursor, OwnMoves[Chosen]); return; }
	if (Chosen > SPEED) return;
	if (M.IV[Chosen] >= 31) return Say(With(Dex.Said[TEXT("already_max")], Dex.Name(M), Dex.Stat(Chosen)));
	const int Before = Dex.Most(M); M.IV[Chosen] = 31; if (M.Now > 0) M.Now += Dex.Most(M) - Before;
	Story.Bag.FindChecked(BOTTLE_CAP)--; Speaker->Play(SE_CAP); Say(With(Dex.Said[TEXT("maxed_stat")], Dex.Name(M), Dex.Stat(Chosen))); bDone = true;
}

void ARemasterGame::CheckOwn()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, int A, int B) { if (A != B) { Wrong++; UE_LOG(LogRemasterOwn, Error, TEXT("%s: %d, not %d"), What, A, B); } };
	FRandomStream Random(3); for (int V : { (int)AUTO_RUN, (int)LEVEL_CAP, (int)INFINITE_REPEL, (int)EGG_MOVES }) Story.Vars.Remove(V);
	const auto Rules = [&](int Badges, int Hard, int In) { Story.Badges.Reset(); for (int i = 0; i < Badges; i++) Story.Badges.Add(i); Story.Difficulty = Hard; Zone = In; OwnRules(); };
	Rules(0, 1, 427); Is(TEXT("cap without a badge"), Dex.Cap, 15); Is(TEXT("no shift on Normal"), Dex.Shift, 0); const TArray<FMon> Plain = Dex.Team(180);
	Rules(2, 2, 28); Is(TEXT("cap with two"), Dex.Cap, 28); Is(TEXT("Castelia on Challenge"), Dex.Shift, 2); Is(TEXT("a Trainer's level"), Dex.Team(180)[0].Level, Plain[0].Level + 2); Is(TEXT("a partner's stays"), Dex.Team(180, false)[0].Level, Plain[0].Level);
	Rules(0, 0, 446); Is(TEXT("Route 20 on Easy"), Dex.Shift, -1); Story.Vars.Add(LEVEL_CAP, 50); OwnRules(); Is(TEXT("cap raised by a script"), Dex.Cap, 50); Story.Vars.Add(LEVEL_CAP, 100); OwnRules(); Is(TEXT("cap lifted"), Dex.Cap, 100); Story.Vars.Remove(LEVEL_CAP); Rules(0, 1, 427);
	TArray<int> Lessons; FMon M = Dex.Make(498, 14, Random); Is(TEXT("Infinite Rare Candy"), Dex.Use(887, M, &Lessons).Num() > 0 && M.Level == 15, 1); Is(TEXT("... stops at the cap"), Dex.Use(887, M, &Lessons).Num() + Dex.Use(50, M, &Lessons).Num(), 0);
	{
		TArray<FMon> Own = { Dex.Make(498, 14, Random) }; FBattle B(Dex, Own, Dex.Make(531, 60, Random), 1); B.Gain(0, 1000000); Is(TEXT("Exp. Points stop at the cap"), Own[0].Level == 15 && Own[0].Exp == Dex.Growth[Dex.Kinds[498].Growth][15], 1);
		B.Shows.Reset(); B.Gain(0, 100); Is(TEXT("none beyond it"), B.Shows.Num(), 0);
	}
	Is(TEXT("Mints"), Dex.Mints.Num(), 21); for (const auto& P : Dex.Mints) { M.Nature = 24; Is(TEXT("a Mint's nature"), Dex.Natures[(Dex.Use(P.Key, M, &Lessons), M.Nature)] == P.Value, 1); Is(TEXT("... once"), Dex.Use(P.Key, M, &Lessons).Num(), 0); }
	FMon Two; for (int i = 1; !Two.Index; i++) { const int (&A)[3] = Dex.Kinds[i].Abilities; if (A[1] && A[0] != A[1] && A[2] && A[2] != A[0] && A[2] != A[1]) Two = Dex.Make(i, 10, Random); }
	const int (&A)[3] = Dex.Kinds[Two.Index].Abilities; Two.Ability = A[0]; Dex.Use(CAPSULE, Two, &Lessons); Is(TEXT("Ability Capsule"), Two.Ability, A[1]); Dex.Use(PATCH, Two, &Lessons); Is(TEXT("Ability Patch"), Two.Ability, A[2]); Is(TEXT("Capsule on a hidden one"), Dex.Use(CAPSULE, Two, &Lessons).Num(), 0); Dex.Use(PATCH, Two, &Lessons); Is(TEXT("Patch back"), Two.Ability, A[0]);
	for (int i = 0; i < 20; i++) Dex.Use(45, M, &Lessons); Is(TEXT("HP Up to 100"), M.EV[HP], 100); Is(TEXT("Mochi"), Dex.Use(MOCHI, M, &Lessons).Num() > 0 && !M.EV[HP], 1); Is(TEXT("Gold Bottle Cap"), Dex.Use(GOLD_CAP, M, &Lessons).Num() > 0 && M.IV[SPEED] == 31 && M.IV[HP] == 31, 1); Is(TEXT("... once"), Dex.Use(GOLD_CAP, M, &Lessons).Num(), 0);
	FMon Pig = Dex.Make(499, 20, Random); Pig.Moves = { { 33, 5 } }; Is(TEXT("an old move"), Dex.Forgotten(Pig, false).Contains(39), 1); Is(TEXT("not a later one"), Dex.Forgotten(Pig, false).Contains(394), 0); Is(TEXT("nor a known one"), Dex.Forgotten(Pig, false).Contains(33), 0); Is(TEXT("Egg moves only when on"), Dex.Forgotten(Pig, false).Contains(276) * 2 + Dex.Forgotten(Pig, true).Contains(276), 1);
	Story.Vars.Add(INFINITE_REPEL, 1); Is(TEXT("Infinite Repel"), RepelsAll(), 1); Story.Vars.Add(AUTO_RUN, 1); Is(TEXT("Auto Run"), AutoRun(), 1);
	CheckNav(); CheckStir(); CheckMedalRules(); UE_LOG(LogRemasterOwn, Display, TEXT("own check: %d wrong"), Wrong);
}
