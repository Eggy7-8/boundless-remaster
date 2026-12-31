#include "Eggs.h"
#include "RemasterGame.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterEgg, Log, All);

int FStory::DepositCare(int Member)
{
	if (!Party.IsValidIndex(Member) || Party[Member].IsEgg()) return INDEX_NONE;
	bool bOtherReady = false;
	for (int i = 0; i < Party.Num(); ++i) if (i != Member && Party[i].Now > 0) bOtherReady = true;
	if (!bOtherReady) return INDEX_NONE;
	for (int Slot = 0; Slot < 2; ++Slot) if (!Care.Resident[Slot].IsSet())
	{
		Care.Resident[Slot] = MoveTemp(Party[Member]); Care.Earned[Slot] = 0; Party.RemoveAt(Member); return Slot;
	}
	return INDEX_NONE;
}

bool FStory::WithdrawCare(int Slot, const FDex& Dex)
{
	if (Slot < 0 || Slot >= 2 || !Care.Resident[Slot].IsSet() || Party.Num() >= 6) return false;
	FMon& M = Care.Resident[Slot].GetValue();
	const auto& Growth = Dex.Growth[Dex.Kinds[M.Index].Growth];
	M.Exp = int(FMath::Min<int64>(int64(M.Exp) + Care.Earned[Slot], Growth[100]));
	const int Before = M.Level; while (M.Level < 100 && M.Exp >= Growth[M.Level + 1]) ++M.Level;
	CareLessons(Dex, Slot, Before); Dex.Heal(M);
	Party.Add(MoveTemp(M)); Care.Resident[Slot].Reset(); Care.Earned[Slot] = 0;
	if (!Slot && Care.Resident[1].IsSet()) { Care.Resident[0] = MoveTemp(Care.Resident[1]); Care.Earned[0] = Care.Earned[1]; Care.Resident[1].Reset(); Care.Earned[1] = 0; } // the other one moves up
	return true;
}

bool FStory::AddEgg(const FDex& Dex, int Species, int Steps, FRandomStream& Random)
{
	if (!Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }) || Party.Num() >= 6 || Steps <= 0 || Steps > 1000000 || Species <= 0 || !Dex.Kinds.IsValidIndex(Species) || Dex.Kinds[Species].Name.IsEmpty()) return false;
	FMon M = Dex.Make(Species, 1, Random);
	M.Now = 0; M.Incubation = Steps; Party.Add(M); return true;
}

TArray<int> FStory::WalkCare(const FDex& Dex)
{
	for (int Slot = 0; Slot < 2; ++Slot) if (Care.Resident[Slot].IsSet() && Care.Earned[Slot] < MAX_int32 / 2) ++Care.Earned[Slot];
	const bool bWarm = Party.ContainsByPredicate([&](const FMon& M)
	{
		if (!M.IsEgg() && Dex.Abilities.IsValidIndex(M.Ability))
		{
			const FString& Ability = Dex.Abilities[M.Ability];
			return Ability == TEXT("Flame Body") || Ability == TEXT("Magma Armor") || Ability == TEXT("Steam Engine"); // the last is Boundless's
		}
		return false;
	});
	TArray<int> Ready;
	for (int Member = 0; Member < Party.Num(); ++Member)
	{
		FMon& M = Party[Member];
		if (!M.IsEgg()) continue;
		M.Incubation = FMath::Max(0, M.Incubation - (bWarm ? 2 : 1));
		if (!M.IsEgg()) { M.From = 0; Dex.Heal(M); Own(M.Index); Ready.Add(Member); }
	}
	return Ready;
}

void ARemasterGame::SeedEgg()
{
	const bool bEgg = FParse::Param(FCommandLine::Get(), TEXT("EggTest")), bCare = FParse::Param(FCommandLine::Get(), TEXT("CareTest"));
	if (!bEgg && !bCare) return;
	if (!Story.Party.Num()) { Story.Party.Add(Dex.Make(498, 8, Luck)); Story.Own(498); }
	if (bCare && Story.Party.Num() < 6)
	{
		Story.Party.Add(Dex.Make(504, 8, Luck)); Story.Own(504);
		Story.DepositCare(Story.Party.Num() - 1); FMon Other = *Story.Care.Resident[0]; Story.Care.Resident[0]->Gender = 0; Other.Gender = 1; Story.Care.Resident[1] = Other; Story.Care.Earned[0] = 400;
	}
	if (bEgg && bCare) Story.Care.Seed = 5; // it waits at the day care
	else if (bEgg) { int Kind = 501; FParse::Value(FCommandLine::Get(), TEXT("EggKind="), Kind); Story.AddEgg(Dex, Kind, 3, Luck); }
}

void ARemasterGame::CheckEggs()
{
	int Wrong = 0;
	const auto Check = [&](bool bPass, const TCHAR* What) { if (!bPass) { ++Wrong; UE_LOG(LogRemasterEgg, Error, TEXT("%s"), What); } };
	FRandomStream Random(13); FStory Test;
	Test.Party = { Dex.Make(498, 8, Random), Dex.Make(504, 8, Random), Dex.Make(495, 8, Random) };
	Test.Own(498); Test.Own(504); Test.Own(495);
	Check(Test.DepositCare(1) == 0 && Test.DepositCare(1) == 1, TEXT("two independent care slots"));
	Check(Test.DepositCare(0) < 0, TEXT("care preserves a battle-ready member"));
	Check(Test.AddEgg(Dex, 501, 4, Random) && Test.Party.Last().IsEgg() && Test.Party.Last().Now == 0 && !Test.Caught.Contains(501), TEXT("egg is inactive before hatching"));
	TArray<FMon> Team = { Test.Party.Last(), Test.Party[0] };
	const FMon Opponent = Dex.Make(504, 4, Random);
	FBattle Single(Dex, Team, Opponent, 3);
	Single.Switch(0);
	Check(Single.Active == 1, TEXT("a single battle skips the egg at entry and on switch"));
	FBattle Double(Dex, Team, FBattle::FTwo{ Opponent, Opponent }, 4);
	Check(Double.Active == 1 && Double.Active2 == -1, TEXT("a double battle leaves the egg out"));
	Dex.Heal(Test.Party.Last());
	Check(Test.Party.Last().Now == 0, TEXT("party healing skips an egg"));
	FSaved Start, Loaded, Legacy; Start.Zone = 427; Start.At = { 15, 58 }; Start.Story = Test;
	Start.Story.Party.Last().From = 2; Start.Story.Care.Seed = 77; Start.Story.Care.Walked = 48; { FMon Boxed = Test.Party.Last(); Boxed.Incubation = 900; Boxed.From = 1; Boxed.bShiny = true; Start.Story.Stored.Add(40, Boxed); }
	{ FStory Moved = Start.Story; const int Egg = PARTY + Moved.Party.Num() - 1; Check(Moved.Shift(Dex, Egg, 41) && Moved.Stored[41].IsEgg() && Moved.Stored[41].Now == 0 && !Moved.Release(41) && Moved.Shift(Dex, 41, PARTY + Moved.Party.Num()) && Moved.Party.Last().Incubation == 4, TEXT("an egg goes into a box and back")); }
	FSaved Eleven; Check(Unpack(Pack(Start, Dex.Items.Num(), 11), Eleven, Data, Dex) && Eleven.Story.Party.Last().Incubation == 4 && !Eleven.Story.Care.Seed && Eleven.Story.Care.Resident[1].IsSet(), TEXT("version 11 keeps its eggs"));
	Check(Unpack(Pack(Start, Dex.Items.Num()), Loaded, Data, Dex) && Loaded.Story.Party.Last().Incubation == 4 && Loaded.Story.Party.Last().From == 2 && Loaded.Story.Care.Seed == 77 && Loaded.Story.Care.Walked == 48 && Loaded.Story.Stored[40].Incubation == 900 && Loaded.Story.Stored[40].From == 1 && Loaded.Story.Stored[40].bShiny && !Loaded.Story.Party.Last().bShiny && Loaded.Story.Care.Resident[1].IsSet(), TEXT("care and incubation save round trip"));
	Check(Unpack(Pack(Start, Dex.Items.Num(), 9), Legacy, Data, Dex) && !Legacy.Story.Party.Last().IsEgg() && !Legacy.Story.Care.Resident[1].IsSet(), TEXT("legacy layout"));
	const int Before = Test.Care.Resident[0]->Exp;
	for (int i = 0; i < 3; ++i) Check(Test.WalkCare(Dex).IsEmpty(), TEXT("egg waits for all walking steps"));
	Check(Test.WalkCare(Dex) == TArray<int>{ Test.Party.Num() - 1 } && !Test.Party.Last().IsEgg() && Test.Party.Last().Now > 0 && Test.Caught.Contains(501), TEXT("walk hatches and registers the egg"));
	Check(Test.WithdrawCare(0, Dex) && Test.Party.Last().Exp == Before + 4 && Test.Care.Resident[0].IsSet() && !Test.Care.Resident[1].IsSet(), TEXT("care experience is applied on withdrawal"));
	const int Warm = Dex.Abilities.IndexOfByKey(TEXT("Flame Body"));
	if (Warm >= 0)
	{
		Test.Party[0].Ability = Warm;
		const int First = Test.Party.Num();
		Check(Test.AddEgg(Dex, 501, 2, Random) && Test.AddEgg(Dex, 501, 2, Random), TEXT("two eggs of the same species can incubate together"));
		Check(Test.WalkCare(Dex) == TArray<int>{ First, First + 1 }, TEXT("warm companion hatches both eggs and identifies their separate party slots"));
		Check(Test.WalkCare(Dex).IsEmpty(), TEXT("hatches are reported once"));
	}
	else Check(false, TEXT("warm companion ability fixture"));
	UE_LOG(LogRemasterEgg, Display, TEXT("egg check: %d wrong"), Wrong);
}
