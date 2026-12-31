// Checks of the moves in BattleMoves.cpp, with fixed numbers: Mew against Mew at level 50, with 207 HP, 167 Attack, 136 Defense and 152 of the rest
#include "Battle.h"
#include "BattleEffects.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattleMoves, Log, All);

int FBattle::CheckMoves(const FDex& D, const FMon& Plain)
{
	int Bad = 0, Done = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { Done++; if (Got != Want) { Bad++; UE_LOG(LogBattleMoves, Error, TEXT("check %s: %d, not %d"), What, Got, Want); } };
	const auto Find = [&](const TArray<FString>& In, const TCHAR* Name) { const int N = In.IndexOfByKey(Name); if (N < 0) { Bad++; UE_LOG(LogBattleMoves, Error, TEXT("check: no %s"), Name); } return FMath::Max(0, N); };
	const auto Move = [&](const TCHAR* Name) { const int N = D.Moves.IndexOfByPredicate([&](const FMove& V) { return V.Name == Name; }); if (N < 0) { Bad++; UE_LOG(LogBattleMoves, Error, TEXT("check: no move %s"), Name); } return FMath::Max(0, N); };
	const auto One = [&](const TCHAR* Name, std::initializer_list<const TCHAR*> Knows = { TEXT("Splash"), TEXT("Tackle") }, int Holding = 0) { FMon M = Plain; M.Ability = *Name ? Find(D.Abilities, Name) : 0; M.Item = Holding; M.Moves.Reset(); for (const TCHAR* K : Knows) M.Moves.Add({ Move(K), 1 }); D.Heal(M); return M; };
	struct FTest // three of the player's against one; after Go nothing is left of the turn but what the moves did
	{
		const FDex& D; TArray<FMon> P; FBattle B; FTest(const FDex& Dex, const FMon& Mine, const FMon& Its, int Seed = 7) : D(Dex), P{ Mine, Mine, Mine }, B(Dex, P, Its, Seed) { B.Begin(); }
		int Hp(int Who) { return B.Mon(Who).Now; }
		void Go(int Who, int Number, bool bLast = true) { B.bLast = bLast; B.Vol[Who].Last = Number; B.Execute(Who, Number); }
		void End() { B.Fallen(); B.After(); B.Begin(); }
		bool Said(const TCHAR* Key, int Who = -1) { const FSaid& Want = Who < 0 ? D.Said[Key] : D.Both[Key][B.Side(Who)]; const FString Tail = Want.Last().Replace(TEXT("{w0}"), TEXT("Mew")); return B.Shows.ContainsByPredicate([&](const FShow& S) { return S.What == EShow::Say && S.Pages.Num() && (S.Pages.Last() == Tail || (Tail.Contains(TEXT("{w")) && S.Pages.Last().StartsWith(Tail.Left(Tail.Find(TEXT("{w")))))); }); }
	};
	const int Tackle = Move(TEXT("Tackle")), Protect = Move(TEXT("Protect")), Splash = Move(TEXT("Splash"));
	const FMon Mew = One(TEXT(""));
	// ---- shields ----
	{
		FTest T(D, Mew, Mew); T.Go(0, Protect); Is(TEXT("Protect fails when nobody moves after it"), T.Said(TEXT("failed")) && !T.B.Vol[0].Guard, 1);
		T.Go(0, Protect, false); T.Go(1, Tackle); Is(TEXT("Protect"), T.Hp(0), 207); Is(TEXT("Protect says so"), T.Said(TEXT("guards"), 0), 1);
		T.Go(1, Move(TEXT("Growl"))); Is(TEXT("Protect against a status move"), T.B.Stage[0][ATTACK], 0);
		T.Go(1, Move(TEXT("Feint"))); Is(TEXT("Feint goes through and lifts it"), T.Hp(0) < 207 && !T.B.Vol[0].Guard, 1);
		const int Was = T.Hp(0); T.Go(0, Protect, false); T.B.Vol[0].Guard = Protect; T.Go(1, Move(TEXT("Hyper Drill"))); Is(TEXT("Hyper Drill goes through and leaves it"), T.Hp(0) < Was && T.B.Vol[0].Guard == Protect, 1);
	}
	{
		int Twice = 0; for (int Seed = 0; Seed < 200; Seed++) { FTest T(D, Mew, Mew, Seed); T.Go(0, Protect, false); T.B.Begin(); T.Go(0, Protect, false); Twice += T.B.Vol[0].Guard == Protect; }
		Is(TEXT("the second Protect in a row works half of the time"), Twice > 75 && Twice < 125, 1);
	}
	const struct { const TCHAR* Shield; const TCHAR* Hit; const TCHAR* Mine; int Hp, Stat, Stage, Ill; } Shields[] = { // what the one that hits it gets; Hp: what the shielded one keeps, -1: less than all
		{ TEXT("King's Shield"), TEXT("Tackle"), TEXT(""), 207, ATTACK, -1, 0 }, { TEXT("King's Shield"), TEXT("Water Gun"), TEXT(""), 207, ATTACK, 0, 0 }, { TEXT("Obstruct"), TEXT("Tackle"), TEXT(""), 207, DEFENSE, -2, 0 },
		{ TEXT("Baneful Bunker"), TEXT("Tackle"), TEXT(""), 207, ATTACK, 0, (int)EStatus::Poisoned }, { TEXT("Quick Guard"), TEXT("Tackle"), TEXT(""), -1, ATTACK, 0, 0 }, { TEXT("Quick Guard"), TEXT("Quick Attack"), TEXT(""), 207, ATTACK, 0, 0 },
		{ TEXT("Wide Guard"), TEXT("Tackle"), TEXT(""), -1, ATTACK, 0, 0 }, { TEXT("Wide Guard"), TEXT("Surf"), TEXT(""), 207, ATTACK, 0, 0 }, { TEXT("Protect"), TEXT("Tackle"), TEXT("Unseen Fist"), -1, ATTACK, 0, 0 }, { TEXT("Protect"), TEXT("Tackle"), TEXT("One Blow"), -1, ATTACK, 0, 0 },
		{ TEXT("Protect"), TEXT("Water Gun"), TEXT("Rapid Flow"), 207, ATTACK, 0, 0 } };
	for (const auto& S : Shields)
	{
		FTest T(D, One(S.Mine), Mew); T.Go(1, Move(S.Shield), false); T.Go(0, Move(S.Hit)); const FString Name = FString(S.Shield) + TEXT(" against ") + S.Hit + TEXT(" ") + S.Mine;
		Is(*Name, S.Hp < 0 ? T.Hp(1) < 207 : T.Hp(1) == S.Hp, 1); Is(*(Name + TEXT(", stage")), T.B.Stage[0][S.Stat], S.Stage); Is(*(Name + TEXT(", status")), (int)T.B.Mon(0).Status, S.Ill);
	}
	{
		FTest T(D, Mew, Mew); T.Go(1, Move(TEXT("Spiky Shield")), false); T.Go(0, Tackle); Is(TEXT("Spiky Shield hurts by an eighth"), T.Hp(0), 207 - 25);
		T.B.Begin(); T.B.Mon(0).Now = 5; T.Go(0, Move(TEXT("Endure")), false); T.Go(1, Tackle); Is(TEXT("Endure leaves one HP"), T.Hp(0), 1);
		T.B.Begin(); T.Go(0, Move(TEXT("Magic Coat")), false); T.Go(1, Move(TEXT("Thunder Wave"))); Is(TEXT("Magic Coat"), T.B.Mon(0).Status == EStatus::Well && T.B.Wild.Status == EStatus::Paralyzed, 1);
		T.B.Begin(); T.Go(0, Move(TEXT("Snatch")), false); T.Go(1, Move(TEXT("Swords Dance"))); Is(TEXT("Snatch"), T.B.Stage[0][ATTACK] * 10 + T.B.Stage[1][ATTACK], 20);
	}
	// ---- substitute ----
	{
		FTest T(D, Mew, Mew); const int Sub = Move(TEXT("Substitute")); T.Go(0, Sub); Is(TEXT("a substitute costs a quarter"), T.Hp(0) == 156 && T.B.Vol[0].Doll == 51, 1);
		T.Go(0, Sub); Is(TEXT("only one substitute"), T.Said(TEXT("failed")) && T.Hp(0) == 156, 1);
		T.Go(1, Move(TEXT("Thunder Wave"))); T.Go(1, Move(TEXT("Growl"))); T.Go(1, Move(TEXT("Nuzzle"))); Is(TEXT("it takes hits, status and lowered stats"), T.Hp(0) == 156 && T.B.Mon(0).Status == EStatus::Well && !T.B.Stage[0][ATTACK] && T.B.Vol[0].Doll < 51, 1);
		T.Go(1, Move(TEXT("Taunt"))); Is(TEXT("Taunt goes past it"), T.B.Vol[0].Taunted > 0, 1);
		while (T.B.Vol[0].Doll) T.Go(1, Move(TEXT("Hyper Voice"))); Is(TEXT("it fades, and what is too much is lost"), T.Hp(0) == 156 && !T.B.Vol[0].Doll, 1);
		T.B.Vol[0].Doll = 1; T.Go(1, Move(TEXT("Double Kick"))); Is(TEXT("the second hit is on itself"), T.Hp(0) < 156, 1);
		T.B.Mon(0).Now = 51; T.B.Vol[0].Doll = 0; T.Go(0, Sub); Is(TEXT("no substitute with a quarter left"), T.B.Vol[0].Doll, 0);
		T.B.Vol[1].Doll = 51; T.B.Vol[0].Ability = Find(D.Abilities, TEXT("Infiltrator")); T.Go(0, Tackle); Is(TEXT("Infiltrator goes past it"), T.B.Vol[1].Doll == 51 && T.Hp(1) < 207, 1);
	}
	// ---- locks ----
	{
		FTest T(D, One(TEXT(""), { TEXT("Splash"), TEXT("Tackle"), TEXT("Recover"), TEXT("Hyper Voice") }), One(TEXT(""), { TEXT("Splash"), TEXT("Tackle") })); const auto Can = [&](int i) { return !T.B.Barred(0, T.P[0].Moves[i].Move).Num(); }; FVolatile& B = T.B.Vol[0];
		T.Go(1, Move(TEXT("Disable"))); Is(TEXT("nothing to disable yet"), B.Disabled, 0);
		B.Last = Tackle; B.bMoved = true; T.Go(1, Move(TEXT("Disable"))); Is(TEXT("Disable"), !Can(1) && Can(0) && B.DisabledFor == 5, 1); for (int i = 0; i < 5; i++) { Is(TEXT("Disable lasts"), Can(1), 0); T.End(); } Is(TEXT("Disable ends"), Can(1), 1);
		B.Last = Tackle; T.Go(1, Move(TEXT("Encore"))); Is(TEXT("Encore"), Can(1) && !Can(0) && !Can(2), 1); T.B.Shows.Reset(); T.B.Use(0, 0); Is(TEXT("Encore changes what it had chosen"), T.B.LastMove, Tackle); T.End(); T.End(); T.End(); Is(TEXT("Encore lasts three turns"), Can(0), 1);
		T.Go(1, Move(TEXT("Encore"))); T.P[0].Moves[1].PP = 0; T.End(); Is(TEXT("Encore ends without PP"), B.Encored, 0); T.P[0].Moves[1].PP = 35;
		T.Go(1, Move(TEXT("Taunt"))); Is(TEXT("Taunt"), !Can(0) && Can(1) && !Can(2), 1); T.B.Shows.Reset(); T.B.Use(0, 0); Is(TEXT("Taunt stops what it had chosen, and saves its PP"), T.Said(TEXT("taunt_bars"), 0) && T.P[0].Moves[0].PP == 40, 1); T.End(); T.End(); T.End(); Is(TEXT("Taunt lasts three turns"), Can(0), 1);
		B.Last = Tackle; T.Go(1, Move(TEXT("Torment"))); B.Last = Tackle; Is(TEXT("Torment"), !Can(1) && Can(0), 1); B.Last = Splash; Is(TEXT("Torment the turn after"), Can(1) && !Can(0), 1); B.bTormented = false;
		T.P[0].Now = 100; T.Go(1, Move(TEXT("Heal Block"))); B.bRinged = true; T.B.Ill(0, EStatus::Well); T.End(); Is(TEXT("Heal Block"), !Can(2) && T.Hp(0) == 100, 1); for (int i = 0; i < 4; i++) T.End(); Is(TEXT("Heal Block lasts five turns"), Can(2) && T.Hp(0) == 100, 1); T.End(); Is(TEXT("and then it heals again"), T.Hp(0), 112); B.bRinged = false;
		T.Go(1, Move(TEXT("Imprison"))); Is(TEXT("Imprison"), !Can(0) && !Can(1) && Can(2), 1); T.B.Vol[1].bSeals = false;
		T.Go(1, Move(TEXT("Throat Chop"))); Is(TEXT("Throat Chop"), !Can(3) && Can(1), 1); T.End(); Is(TEXT("Throat Chop, a turn later"), Can(3), 0); T.End(); Is(TEXT("Throat Chop ends"), Can(3), 1);
		T.P[0].Item = Find(D.Items, TEXT("Oran Berry")); T.P[0].Now = 60; T.Go(1, Move(TEXT("Embargo"))); int Left = 1; T.B.Eat(0); Is(TEXT("Embargo"), T.Hp(0) == 60 && !T.B.UseItem(17, 0, Left) && Left == 1, 1); for (int i = 0; i < 5; i++) T.End(); Is(TEXT("Embargo ends and the Berry is eaten"), T.Hp(0), 70);
		B.Taunted = B.bTormented = 0; T.B.Vol[0].Ability = Find(D.Abilities, TEXT("Aroma Veil")); B.Last = Tackle; for (const TCHAR* N : { TEXT("Taunt"), TEXT("Torment"), TEXT("Encore"), TEXT("Disable"), TEXT("Heal Block") }) T.Go(1, Move(N)); Is(TEXT("Aroma Veil"), B.Taunted || B.bTormented || B.Encored || B.Disabled || B.Unhealed, 0);
	}
	// ---- what comes later ----
	{
		FTest T(D, Mew, Mew); T.P[0].Now = 1; T.Go(0, Move(TEXT("Destiny Bond"))); T.Go(1, Tackle); Is(TEXT("Destiny Bond"), T.Hp(0) + T.Hp(1), 0);
		FTest G(D, Mew, Mew); G.P[0].Now = 1; G.Go(0, Move(TEXT("Grudge"))); G.Go(1, Tackle); Is(TEXT("Grudge"), G.B.Wild.Moves[1].PP == 0 && G.Hp(1) == 207, 1);
		FTest S(D, Mew, One(TEXT("Soundproof"))); S.Go(0, Move(TEXT("Perish Song"))); for (int i = 0; i < 3; i++) S.End(); Is(TEXT("Perish Song counts three turns"), S.Hp(0) == 207 && S.B.Vol[0].Perish == 1 && !S.B.Vol[1].Perish, 1); S.B.Fallen(); S.B.After(); Is(TEXT("Perish Song"), S.Hp(0), 0);
		FTest W(D, Mew, Mew); W.P[0].Now = W.P[1].Now = 50; W.Go(0, Move(TEXT("Wish"))); W.End(); Is(TEXT("Wish waits"), W.Hp(0), 50); W.B.Switch(1); Is(TEXT("Wish heals who is there then"), W.P[1].Now - 50 <= 103 && W.P[1].Now > 100, 1);
		FTest F(D, Mew, Mew); F.Go(0, Move(TEXT("Future Sight"))); F.Go(0, Move(TEXT("Future Sight"))); Is(TEXT("one Future Sight at a time"), F.Said(TEXT("failed")), 1); F.End(); F.End(); Is(TEXT("Future Sight waits two turns"), F.Hp(1), 207); F.End(); Is(TEXT("Future Sight hits, but Psychic itself takes half"), F.Hp(1) < 207 - 30 && F.Hp(1) > 207 - 75, 1);
		FTest X(D, Mew, Mew); X.Go(0, Move(TEXT("Lock-On"))); X.B.Stage[1][EVASION] = 6; Is(TEXT("Lock-On"), X.B.Aim(0, D.Moves[Move(TEXT("DynamicPunch"))]), 101); X.End(); X.End(); Is(TEXT("Lock-On is over after the next turn"), X.B.Aim(0, D.Moves[Tackle]) < 101, 1);
	}
	// ---- hiding ----
	{
		const struct { const TCHAR* Hides; const TCHAR* Hits; bool bFinds; } Finds[] = { { TEXT("Fly"), TEXT("Tackle"), false }, { TEXT("Fly"), TEXT("Gust"), true }, { TEXT("Fly"), TEXT("Earthquake"), false }, { TEXT("Bounce"), TEXT("Sky Uppercut"), true }, { TEXT("Dig"), TEXT("Earthquake"), true }, { TEXT("Dig"), TEXT("Surf"), false },
			{ TEXT("Dive"), TEXT("Surf"), true }, { TEXT("Dive"), TEXT("Growl"), false }, { TEXT("Phantom Force"), TEXT("Earthquake"), false }, { TEXT("Shadow Force"), TEXT("Tackle"), false } };
		for (const auto& F : Finds)
		{
			FTest T(D, One(TEXT(""), { F.Hides }), Mew); T.B.Use(0, 0); T.B.Vol[1].Sure = 0; const FString Name = FString(F.Hits) + TEXT(" against ") + F.Hides; T.B.Stage[0][ATTACK] = 0; int Was = T.Hp(0);
			for (int i = 0; i < 12 && T.Hp(0) == Was; i++) T.Go(1, Move(F.Hits)); Is(*Name, T.Hp(0) < Was || T.B.Stage[0][ATTACK] < 0, F.bFinds); Is(*(Name + TEXT(": PP once")), T.P[0].Moves[0].PP, D.Moves[Move(F.Hides)].PP - 1);
			Is(TEXT("it goes on by itself"), T.B.Goes(), 1); T.B.Stage[0][ACCURACY] = 6; T.B.Use(0, -1); Is(*(FString(F.Hides) + TEXT(" comes back")), T.B.Away(0) == EAway::Here && T.P[0].Moves[0].PP == D.Moves[Move(F.Hides)].PP - 1, 1);
		}
		FTest T(D, Mew, Mew); T.B.Vol[1].bReady = true; T.B.Vol[1].Locked = Move(TEXT("Dig")); Is(TEXT("Earthquake is doubled underground"), T.B.Might(0, D.Moves[Move(TEXT("Earthquake"))], 100), 8192); T.B.Vol[1].Locked = Move(TEXT("Fly")); Is(TEXT("Gust is doubled in the air"), T.B.Might(0, D.Moves[Move(TEXT("Gust"))], 40), 8192); Is(TEXT("Thunder finds it, and is not doubled"), T.B.Might(0, D.Moves[Move(TEXT("Thunder"))], 110), 4096);
		T.B.Vol[1].Locked = Move(TEXT("Phantom Force")); T.B.Vol[0].Guard = Protect; T.B.Use(1, -1); Is(TEXT("Phantom Force goes through Protect"), T.Hp(0) < 207 && !T.B.Vol[0].Guard, 1);
		FTest H(D, One(TEXT(""), { TEXT("Fly") }, Find(D.Items, TEXT("Power Herb"))), Mew); H.B.Stage[0][ACCURACY] = 6; H.B.Use(0, 0); Is(TEXT("Power Herb"), H.Hp(1) < 207 && !H.P[0].Item, 1);
	}
	{
		FTest T(D, One(TEXT(""), { TEXT("Bide") }), Mew); T.B.Use(0, 0); T.Go(1, Tackle); const int Took = 207 - T.Hp(0); T.B.Begin(); T.B.Use(0, -1); T.B.Begin(); T.B.Use(0, -1); Is(TEXT("Bide gives back twice as much"), 207 - T.Hp(1), 2 * Took); Is(TEXT("Bide is over"), T.B.Goes(), 0);
		FTest N(D, One(TEXT(""), { TEXT("Bide") }), Mew); for (int i = 0; i < 3; i++) N.B.Use(0, i ? -1 : 0); Is(TEXT("Bide without a hit"), N.Said(TEXT("failed")), 1);
		FTest P(D, One(TEXT(""), { TEXT("Focus Punch") }), Mew); P.Go(1, Tackle); P.B.Use(0, 0); Is(TEXT("Focus Punch is lost"), P.Hp(1) == 207 && P.Said(TEXT("lost_focus"), 0), 1); P.B.Begin(); P.B.Use(0, 0); Is(TEXT("Focus Punch"), P.Hp(1) < 207, 1);
		FTest R(D, One(TEXT(""), { TEXT("Rage"), TEXT("Splash") }), Mew); R.B.Use(0, 0); R.Go(1, Tackle); R.B.Use(0, 1); R.Go(1, Tackle); Is(TEXT("Rage builds until another move"), R.B.Stage[0][ATTACK], 1);
	}
	// ---- coming and going ----
	{
		const auto Trainers = [&](FTest& T) { T.B.Trainer = 180; T.B.Others = { T.B.Wild, T.B.Wild }; T.B.Others[0].Tag = 1; T.B.Others[1].Tag = 2; };
		FTest T(D, One(TEXT(""), { TEXT("U-turn"), TEXT("Baton Pass"), TEXT("Splash") }), One(TEXT(""), { TEXT("Tackle") })); T.B.Fight(0); Is(TEXT("U-turn asks who comes"), T.B.bMustSwitch && T.B.bPivot && T.Hp(1) < 207, 1); const bool bTookIt = T.P[0].Now < 207; T.B.Switch(1); Is(TEXT("the foe still moves once"), T.B.Active == 1 && (T.P[0].Now < 207) + (T.P[1].Now < 207) == 1 && bTookIt == (T.P[1].Now == 207) && !T.B.bMustSwitch && T.B.Turns == 1, 1);
		T.B.Stage[1][DEFENSE] = 6; T.B.Stage[0][ATTACK] = 2; T.B.Vol[0].Doll = 51; T.B.Vol[0].Taunted = 0; T.B.Fight(1); if (T.B.bMustSwitch) T.B.Switch(2); Is(TEXT("Baton Pass leaves stages and the substitute"), T.B.Active == 2 && T.B.Stage[0][ATTACK] == 2 && T.B.Vol[0].Doll > 0, 1);
		T.P[0].Now = T.P[1].Now = 0; T.B.Shows.Reset(); T.Go(0, Move(TEXT("Baton Pass"))); Is(TEXT("nobody to pass to"), T.Said(TEXT("failed")), 1); const int Was = T.Hp(1); T.Go(0, Move(TEXT("Volt Switch"))); Is(TEXT("alone it stays"), T.Hp(1) < Was && !T.B.bPivot, 1);
		FTest W(D, Mew, Mew); W.Go(1, Move(TEXT("U-turn"))); Is(TEXT("a wild one stays after U-turn"), W.B.End == EEnd::No, 1); W.Go(0, Move(TEXT("Roar"))); Is(TEXT("Roar ends a wild battle"), W.B.End == EEnd::Away, 1);
		FTest L(D, Mew, Mew); L.B.Wild.Level = 60; L.Go(0, Move(TEXT("Roar"))); Is(TEXT("not against a higher level"), L.B.End == EEnd::No && L.Said(TEXT("failed")), 1); L.Go(1, Move(TEXT("Teleport"))); Is(TEXT("Teleport"), L.B.End == EEnd::Away, 1);
		FTest R(D, Mew, Mew); Trainers(R); R.B.Stage[1][ATTACK] = 3; R.Go(0, Move(TEXT("Dragon Tail"))); while (R.B.Wild.Tag == 0 && R.Hp(1) > 0) R.Go(0, Move(TEXT("Dragon Tail"))); Is(TEXT("Dragon Tail brings another"), R.B.Wild.Tag > 0 && R.B.Others.Num() == 2 && !R.B.Stage[1][ATTACK] && R.B.Others.ContainsByPredicate([](const FMon& M) { return M.Tag == 0 && M.Now < 207; }), 1);
		R.B.Vol[1].bRooted = true; const int Tag = R.B.Wild.Tag; R.Go(0, Move(TEXT("Roar"))); Is(TEXT("roots hold against Roar"), R.B.Wild.Tag, Tag); R.B.Vol[1].bRooted = false; R.B.Vol[1].Ability = Find(D.Abilities, TEXT("Suction Cups")); R.Go(0, Move(TEXT("Whirlwind"))); Is(TEXT("Suction Cups"), R.B.Wild.Tag, Tag);
		R.Go(1, Move(TEXT("Roar"))); Is(TEXT("the player's is driven out too"), R.B.Active != 0 && !R.B.bMustSwitch, 1); R.B.Vol[1].Ability = 0; R.Go(1, Move(TEXT("U-turn"))); Is(TEXT("a trainer's U-turn"), R.B.Wild.Tag != Tag, 1);
		FTest S(D, Mew, Mew); Trainers(S); S.Go(0, Move(TEXT("Parting Shot"))); Is(TEXT("Parting Shot"), S.B.Stage[1][ATTACK] * 10 + S.B.Stage[1][SPATTACK] == -11 && S.B.bPivot && S.Hp(0) == 207, 1); S.B.Switch(1); S.B.Vol[1].Ability = Find(D.Abilities, TEXT("Clear Body")); S.Go(0, Move(TEXT("Parting Shot"))); Is(TEXT("Parting Shot that lowers nothing"), S.B.bPivot, 0);
		FTest H(D, Mew, One(TEXT(""), { TEXT("Pursuit") })); H.B.Switch(1); Is(TEXT("Pursuit hits the one that leaves"), H.P[0].Now < 207 && H.P[1].Now == 207 && H.B.Active == 1, 1); const int Plain1 = H.B.Might(1, D.Moves[Move(TEXT("Pursuit"))], 40); Is(TEXT("else Pursuit is plain"), Plain1, 4096);
		H.P[1].Now = 5; H.B.Switch(2); Is(TEXT("Pursuit can knock it out first"), H.P[1].Now == 0 && H.B.bMustSwitch && H.B.Active == 1, 1);
		FTest G(D, Mew, Mew); G.P[1].Now = 20; G.P[1].Status = EStatus::Burned; G.B.Trainer = 0; G.Go(0, Move(TEXT("Healing Wish"))); G.B.Fallen(); G.B.Settle(); G.B.Switch(1); Is(TEXT("Healing Wish"), G.P[0].Now == 0 && G.P[1].Now == 207 && G.P[1].Status == EStatus::Well, 1);
		FTest E(D, One(TEXT("Emergency Exit")), Mew); E.P[0].Now = 110; E.Go(1, Tackle); Is(TEXT("Emergency Exit"), E.B.bPivot, 1); FTest X(D, Mew, One(TEXT("Wimp Out"))); X.B.Wild.Now = 110; X.Go(0, Tackle); Is(TEXT("a wild one with Wimp Out flees"), X.B.End == EEnd::Away, 1);
	}
	// ---- calling and copying ----
	{
		FTest T(D, One(TEXT(""), { TEXT("Mimic"), TEXT("Splash") }), Mew); T.B.Use(0, 0); Is(TEXT("nothing to mimic"), T.Said(TEXT("failed")), 1); T.B.Vol[1].Last = Tackle; T.B.Use(0, 0); Is(TEXT("Mimic"), T.B.Slots(0)[0]->Move == Tackle && T.B.Slots(0)[0]->PP == 5 && T.P[0].Moves[0].Move == Move(TEXT("Mimic")), 1);
		T.B.Use(0, 0); Is(TEXT("a mimicked move and its PP"), T.Hp(1) < 207 && T.B.Slots(0)[0]->PP == 4 && T.P[0].Moves[0].PP == 8, 1); T.B.Switch(1); T.B.Switch(0); Is(TEXT("Mimic is forgotten"), T.B.Slots(0)[0]->Move, Move(TEXT("Mimic")));
		FTest S(D, One(TEXT(""), { TEXT("Sketch") }), Mew); S.B.Vol[1].Last = Tackle; S.B.Use(0, 0); Is(TEXT("Sketch is for good"), S.P[0].Moves[0].Move == Tackle && S.P[0].Moves[0].PP == 35, 1);
	}
	{
		FMon Other = One(TEXT("Levitate"), { TEXT("Surf"), TEXT("Tackle"), TEXT("Growl") }); Other.Index = 143; D.Heal(Other); FTest T(D, One(TEXT(""), { TEXT("Transform") }), Other); T.B.Stage[1][DEFENSE] = 2; const int Hp = T.Hp(0); T.B.Use(0, 0); // Snorlax
		Is(TEXT("Transform copies all but HP"), T.Hp(0) == Hp && T.B.Slots(0).Num() == 3 && T.B.Slots(0)[0]->PP == 5 && T.B.Base(0, ATTACK) == D.Stat(Other, ATTACK) && T.B.Stage[0][DEFENSE] == 2 && T.B.Weight(0) == T.B.Weight(1) && !T.B.KindsType(0, 13) && T.B.Has(0, TEXT("Levitate")), 1);
		T.B.Use(0, 1); Is(TEXT("the party keeps its own"), T.P[0].Index == Plain.Index && T.P[0].Moves.Num() == 1 && T.P[0].Moves[0].PP == 9 && T.B.Slots(0)[1]->PP == 4, 1); T.Go(1, Move(TEXT("Transform"))); Is(TEXT("not into one that has transformed"), T.B.Vol[1].Shape, 0); T.B.Switch(1); Is(TEXT("it is itself again"), T.B.Slots(0).Num() == 1 && T.B.Base(0, ATTACK) == 167, 1);
		FTest I(D, Mew, Other); I.P[1].Ability = Find(D.Abilities, TEXT("Imposter")); I.B.Switch(1); Is(TEXT("Imposter"), I.B.Vol[0].Shape, 143);
	}
	{
		int Hurt = 0, Same = 0; TSet<int> Seen; for (int Seed = 0; Seed < 300; Seed++) { FTest T(D, Mew, Mew, Seed); const int N = T.B.Called(0, D.Moves[Move(TEXT("Metronome"))]); Seen.Add(N); Same += !N || N == Protect || N == Move(TEXT("Metronome")) || D.Moves[N].Name.StartsWith(TEXT("-")); T.Go(0, Move(TEXT("Metronome"))); Hurt += T.Hp(1) < 207; }
		Is(TEXT("Metronome calls many moves"), Seen.Num() > 150 && Hurt > 60 && !Same, 1);
		FTest T(D, One(TEXT(""), { TEXT("Sleep Talk"), TEXT("Tackle"), TEXT("Fly"), TEXT("Snore") }), Mew); T.B.Use(0, 0); Is(TEXT("Sleep Talk needs sleep"), T.Said(TEXT("failed")), 1); T.B.Use(0, 3); Is(TEXT("Snore too"), T.Hp(1), 207);
		T.B.Afflict(0, (int)EStatus::Asleep); T.P[0].Sleep = 9; T.B.Use(0, 1); Is(TEXT("asleep it does nothing else"), T.Hp(1), 207); T.B.Use(0, 0); Is(TEXT("Sleep Talk"), T.Hp(1) < 207 && T.P[0].Moves[1].PP == 35 && T.P[0].Moves[3].PP == 14 && !T.B.Goes(), 1); const int Was = T.Hp(1); T.B.Use(0, 3); Is(TEXT("Snore"), T.Hp(1) < Was, 1);
		FTest A(D, One(TEXT(""), { TEXT("Assist"), TEXT("Mirror Move"), TEXT("Me First") }), Mew); A.B.Use(0, 0); Is(TEXT("Assist finds nothing in the others"), A.Said(TEXT("failed")), 1); A.P[1].Moves = { { Tackle, 1 } }; A.B.Use(0, 0); Is(TEXT("Assist"), A.Hp(1) < 207, 1);
		A.B.Wild.Now = 207; A.B.Vol[1].Last = Move(TEXT("Flamethrower")); A.B.Use(0, 1); Is(TEXT("Mirror Move"), A.Hp(1) < 180, 1); A.B.Vol[1].Last = Move(TEXT("Swords Dance")); A.B.Shows.Reset(); A.B.Use(0, 1); Is(TEXT("Mirror Move knows what cannot be mirrored"), A.Said(TEXT("failed")), 1);
		A.B.Shows.Reset(); A.B.Use(0, 2); Is(TEXT("Me First after the foe"), A.Said(TEXT("failed")), 1); A.B.Pending[1] = Move(TEXT("Surf")); const int Before = A.Hp(1); A.B.Use(0, 2); Is(TEXT("Me First hits harder"), Before - A.Hp(1) >= 51, 1); // Surf alone: 35 to 42
	}
	// ---- terrains, rooms, Gravity ----
	const auto Thing = [&](const TCHAR* Name) { return Find(D.Items, Name); }; const auto Hits = [&](FTest& T, const TCHAR* Name) { const int Was = T.Hp(1); T.B.Luck.Initialize(11); T.Go(0, Move(Name)); const int By = Was - T.Hp(1); T.B.Wild.Now = Was; return By; };
	const struct { const TCHAR* Land; const TCHAR* Hit; int Percent; const TCHAR* Its; } Lands[] = { { TEXT("Elec. Terrain"), TEXT("Thunderbolt"), 130 }, { TEXT("Elec. Terrain"), TEXT("Psyblade"), 150 }, { TEXT("Grassy Terrain"), TEXT("Energy Ball"), 130 }, { TEXT("Grassy Terrain"), TEXT("Earthquake"), 50 }, { TEXT("Grassy Terrain"), TEXT("Bulldoze"), 50 }, { TEXT("Psychic Terrain"), TEXT("Psychic"), 130 }, { TEXT("Misty Terrain"), TEXT("Dragon Pulse"), 50 }, { TEXT("Misty Terrain"), TEXT("Surf"), 100 }, { TEXT("Misty Terrain"), TEXT("Dragon Pulse"), 100, TEXT("Levitate") } };
	for (const auto& L : Lands)
	{
		FTest T(D, Mew, One(L.Its ? L.Its : TEXT(""))); const int Plainly = Hits(T, L.Hit); T.B.Wild.Status = EStatus::Well; FMemory::Memzero(T.B.Stage); T.Go(0, Move(L.Land)); const int Now = Hits(T, L.Hit); const FString Name = FString(L.Hit) + TEXT(" on ") + L.Land;
		const int Got = Now * 100 / FMath::Max(1, Plainly); Is(*Name, FMath::Abs(Got - L.Percent) <= 6 ? L.Percent : Got, L.Percent); T.B.Shows.Reset(); T.Go(0, Move(L.Land)); Is(*(Name + TEXT(", twice")), T.Said(TEXT("failed")), 1);
	}
	{
		FTest T(D, Mew, Mew); T.Go(0, Move(TEXT("Grassy Terrain"))); T.P[0].Now = 100; T.End(); Is(TEXT("Grassy Terrain heals"), T.Hp(0), 112); for (int i = 0; i < 3; i++) T.End(); Is(TEXT("it lasts"), (int)T.B.Land, 2); T.End(); Is(TEXT("five turns"), (int)T.B.Land, 0); T.P[0].Item = Thing(TEXT("Terrain Extender")); T.Go(0, Move(TEXT("Grassy Terrain"))); Is(TEXT("eight"), T.B.LandTurns, 8);
		Is(TEXT("Grassy Glide"), T.B.Urgency(0, Move(TEXT("Grassy Glide"))), 10); T.Go(0, Move(TEXT("Ice Spinner"))); Is(TEXT("Ice Spinner ends it"), (int)T.B.Land, 0); Is(TEXT("Grassy Glide alone"), T.B.Urgency(0, Move(TEXT("Grassy Glide"))), 0);
		T.Go(0, Move(TEXT("Elec. Terrain"))); T.Go(0, Move(TEXT("Spore"))); Is(TEXT("nobody falls asleep on Electric Terrain"), (int)T.B.Wild.Status == 0 && T.Said(TEXT("electric_safe"), 1), 1); T.B.Vol[0].Sure = 2; T.Go(0, Move(TEXT("Toxic"))); Is(TEXT("but is poisoned"), (int)T.B.Wild.Status, (int)EStatus::Poisoned);
		FTest M(D, Mew, Mew); M.Go(0, Move(TEXT("Misty Terrain"))); M.Go(0, Move(TEXT("Thunder Wave"))); M.Go(0, Move(TEXT("Confuse Ray"))); Is(TEXT("Misty Terrain keeps away what ails"), (int)M.B.Wild.Status + M.B.Vol[1].Confused, 0);
		FTest P(D, Mew, Mew); P.Go(0, Move(TEXT("Psychic Terrain"))); P.Go(0, Move(TEXT("Quick Attack"))); Is(TEXT("Psychic Terrain stops what comes first"), P.Hp(1) == 207 && P.Said(TEXT("psychic_safe"), 1), 1); P.B.Vol[1].Rise = 3; P.Go(0, Move(TEXT("Quick Attack"))); Is(TEXT("not in the air"), P.Hp(1) < 207, 1);
	}
	{
		FTest T(D, One(TEXT("Hadron Engine")), One(TEXT("Mimicry"))); Is(TEXT("Hadron Engine"), (int)T.B.Land, 1); Is(TEXT("Mimicry"), T.B.Types(1)[0], 12); T.B.SetLand(ELand::None, 0); Is(TEXT("Mimicry ends"), T.B.Types(1)[0], D.Kinds[Plain.Index].Types[0]);
		FTest C(D, One(TEXT("Surge Surfer")), One(TEXT("Canopy"))); Is(TEXT("Canopy"), (int)C.B.Land, 2); C.B.SetLand(ELand::Electric, 0); Is(TEXT("Surge Surfer"), C.B.Pace(0), 304);
		FTest S(D, Mew, One(TEXT("Seed Sower"))); S.Go(0, Tackle); Is(TEXT("Seed Sower"), (int)S.B.Land, 2); FTest G(D, Mew, One(TEXT("Grass Pelt"))); const int Bare = Hits(G, TEXT("Tackle")); G.B.SetLand(ELand::Grassy, 0); Is(TEXT("Grass Pelt"), FMath::Abs(Hits(G, TEXT("Tackle")) * 3 - Bare * 2) <= 4, 1);
	}
	{
		FMon Slow = Mew; Slow.EV[SPEED] = 0; Slow.IV[SPEED] = 0; FTest T(D, Slow, Mew); T.B.Fight(0); const auto Whose = [&] { for (const FShow& S : T.B.Shows) if (S.What == EShow::Act) return S.Who; return -1; }; Is(TEXT("the faster one first"), Whose(), 1);
		T.Go(0, Move(TEXT("Trick Room"))); T.B.Fight(0); Is(TEXT("Trick Room: the slower one"), Whose(), 0); for (int i = 0; i < 4; i++) T.End(); Is(TEXT("Trick Room ends"), T.B.Rooms[Twisted], 0); T.Go(0, Move(TEXT("Trick Room"))); T.Go(1, Move(TEXT("Trick Room"))); Is(TEXT("Trick Room undoes itself"), T.B.Rooms[Twisted], 0);
		FTest W(D, Mew, Mew); W.Go(0, Move(TEXT("Wonder Room"))); Is(TEXT("Wonder Room"), W.B.Base(1, DEFENSE) * 1000 + W.B.Base(1, SPDEFENSE), 152136); W.Go(1, Move(TEXT("Transform"))); Is(TEXT("Transform takes the true ones"), W.B.Vol[1].Stats[DEFENSE], 136);
		FTest M(D, One(TEXT(""), { TEXT("Splash") }, Thing(TEXT("Sitrus Berry"))), Mew); M.Go(0, Move(TEXT("Magic Room"))); M.P[0].Now = 50; M.B.Eat(0); Is(TEXT("Magic Room"), M.Hp(0), 50); M.Go(0, Move(TEXT("Magic Room"))); M.B.Eat(0); Is(TEXT("Magic Room undone"), M.Hp(0), 101);
	}
	{
		FTest T(D, Mew, One(TEXT("Levitate"))); T.Go(0, Move(TEXT("Earthquake"))); Is(TEXT("Levitate"), T.Hp(1), 207); T.B.Vol[1].Locked = Move(TEXT("Fly")); T.B.Vol[1].bReady = true; T.B.NextUp = 1; T.Go(0, Move(TEXT("Gravity"))); Is(TEXT("Gravity brings it down"), T.B.Away(1) == EAway::Here && T.B.NextUp < 0 && T.Said(TEXT("gravity_down"), 1), 1);
		T.Go(0, Move(TEXT("Earthquake"))); Is(TEXT("and Earthquake hits"), T.Hp(1) < 207, 1); Is(TEXT("no Fly"), T.B.Barred(1, Move(TEXT("Fly"))).Num() > 0 && !T.B.Barred(1, Tackle).Num(), 1); Is(TEXT("Gravity helps to aim"), T.B.Aim(0, D.Moves[Move(TEXT("Hypnosis"))]) > 95, 1); T.B.Shows.Reset(); T.Go(0, Move(TEXT("Gravity"))); Is(TEXT("Gravity twice"), T.Said(TEXT("failed")), 1);
		const int Bird = D.Kinds.IndexOfByPredicate([](const FKind& K) { return K.Name == TEXT("Pidgey"); }); FMon B = Mew; B.Index = Bird; D.Heal(B); FTest F(D, Mew, B); Is(TEXT("Ground against Flying"), F.B.HitType(0, D.Moves[89]), 0); F.B.Rooms[Heavy] = 5; Is(TEXT("in Gravity"), F.B.HitType(0, D.Moves[89]), 16);
	}
	// ---- items ----
	const auto With = [&](const TCHAR* Name, const TCHAR* Gift = TEXT("")) { return One(Gift, { TEXT("Splash"), TEXT("Tackle") }, Thing(Name)); };
	{
		FTest T(D, Mew, With(TEXT("Leftovers"))); const int Hard = Hits(T, TEXT("Knock Off")); Is(TEXT("Knock Off"), T.B.Wild.Item == 0 && T.B.Shows.ContainsByPredicate([](const FShow& S) { return S.Pages.Num() && FString::Join(S.Pages, TEXT(" ")).Contains(TEXT("knocked off")); }), 1); Is(TEXT("Knock Off hits harder before"), FMath::Abs(Hits(T, TEXT("Knock Off")) * 3 - Hard * 2) <= 4, 1);
		FTest S(D, Mew, With(TEXT("Leftovers"), TEXT("Sticky Hold"))); S.Go(0, Move(TEXT("Knock Off"))); S.Go(0, Move(TEXT("Thief"))); S.Go(0, Move(TEXT("Trick"))); Is(TEXT("Sticky Hold"), S.B.Wild.Item && !S.P[0].Item && S.Said(TEXT("not_stolen"), 1), 1);
		FTest H(D, Mew, With(TEXT("Leftovers"))); H.Go(0, Move(TEXT("Thief"))); Is(TEXT("Thief"), H.P[0].Item, Thing(TEXT("Leftovers"))); H.B.Ends(EEnd::Won); Is(TEXT("what a wild one had is kept"), H.P[0].Item, Thing(TEXT("Leftovers")));
		FTest I(D, With(TEXT("Leftovers")), Mew); I.Go(1, Move(TEXT("Covet"))); Is(TEXT("Covet"), I.B.Wild.Item && !I.P[0].Item, 1); I.B.Ends(EEnd::Caught); Is(TEXT("and comes back"), I.P[0].Item && !I.B.Wild.Item, 1);
		FTest X(D, With(TEXT("Leftovers")), With(TEXT("Oran Berry"))); X.B.Trainer = 180; X.Go(0, Move(TEXT("Trick"))); Is(TEXT("Trick"), X.P[0].Item == Thing(TEXT("Oran Berry")) && X.B.Wild.Item == Thing(TEXT("Leftovers")), 1); X.B.Ends(EEnd::Won); Is(TEXT("each its own after a trainer's battle"), X.P[0].Item, Thing(TEXT("Leftovers")));
		FTest B(D, With(TEXT("Leftovers")), Mew); B.Go(0, Move(TEXT("Bestow"))); Is(TEXT("Bestow"), B.B.Wild.Item && !B.P[0].Item, 1); FTest L(D, With(TEXT("Greet Mail")), Mew); L.Go(0, Move(TEXT("Bestow"))); Is(TEXT("mail stays"), L.P[0].Item, 137);
	}
	{
		FTest T(D, With(TEXT("Iron Ball")), Mew); T.Go(0, Move(TEXT("Fling"))); const int Iron = 207 - T.Hp(1); Is(TEXT("Fling an Iron Ball: 130"), Iron >= 118 && Iron <= 212 && !T.P[0].Item, 1); T.B.Shows.Reset(); T.Go(0, Move(TEXT("Fling"))); Is(TEXT("nothing left to fling"), T.Said(TEXT("failed")), 1); T.B.Wild.Now = 207; T.B.Fallen();
		T.Go(0, Move(TEXT("Recycle"))); Is(TEXT("Recycle"), T.P[0].Item, Thing(TEXT("Iron Ball"))); T.Go(0, Move(TEXT("Fling"))); T.B.Ends(EEnd::Won); Is(TEXT("a flung item is gone"), T.P[0].Item, 0);
		const struct { const TCHAR* Item; EStatus S; } Flung[] = { { TEXT("Flame Orb"), EStatus::Burned }, { TEXT("Toxic Orb"), EStatus::Poisoned }, { TEXT("Light Ball"), EStatus::Paralyzed }, { TEXT("Leftovers"), EStatus::Well } }; for (const auto& F : Flung) { FTest O(D, With(F.Item), Mew); O.Go(0, Move(TEXT("Fling"))); Is(F.Item, (int)O.B.Wild.Status, (int)F.S); }
		FTest N(D, With(TEXT("Occa Berry")), Mew); Is(TEXT("Natural Gift's type"), N.B.Shaped(0, 363).Type, 9); N.Go(0, 363); Is(TEXT("Natural Gift"), N.Hp(1) < 180 && !N.P[0].Item, 1); N.B.Shows.Reset(); N.Go(0, 363); Is(TEXT("Natural Gift without a Berry"), N.Said(TEXT("failed")), 1);
		const struct { const TCHAR* Item; const TCHAR* Move; int Type; } Sorts[] = { { TEXT("Flame Plate"), TEXT("Judgment"), 9 }, { TEXT("Iron Plate"), TEXT("Judgment"), 8 }, { TEXT("Pixie Plate"), TEXT("Judgment"), 17 }, { TEXT("Burn Drive"), TEXT("Techno Blast"), 9 }, { TEXT("Fairy Memory"), TEXT("Multi-Attack"), 17 }, { TEXT("Water Memory"), TEXT("Multi-Attack"), 10 }, { TEXT("Leftovers"), TEXT("Judgment"), 0 } }; for (const auto& S : Sorts) { FTest O(D, With(S.Item), Mew); Is(S.Item, O.B.Shaped(0, Move(S.Move)).Type, S.Type); }
	}
	{
		FTest T(D, Mew, With(TEXT("Sitrus Berry"))); T.P[0].Now = 60; Is(TEXT("Belch waits for a Berry"), T.B.Barred(0, 562).Num() > 0, 1); T.Go(0, Move(TEXT("Bug Bite"))); Is(TEXT("Bug Bite eats the Berry"), T.Hp(0) == 111 && !T.B.Wild.Item, 1); Is(TEXT("now it can Belch"), T.B.Barred(0, 562).Num(), 0);
		FTest I(D, Mew, With(TEXT("Oran Berry"))); I.Go(0, Move(TEXT("Incinerate"))); Is(TEXT("Incinerate"), !I.B.Wild.Item && I.Said(TEXT("burnt"), 1), 1);
		const struct { const TCHAR* Item; int Stat; } Pinch[] = { { TEXT("Liechi Berry"), ATTACK }, { TEXT("Ganlon Berry"), DEFENSE }, { TEXT("Salac Berry"), SPEED }, { TEXT("Petaya Berry"), SPATTACK }, { TEXT("Apicot Berry"), SPDEFENSE } };
		for (const auto& P : Pinch) { FTest O(D, With(P.Item), Mew); O.P[0].Now = 52; O.B.Eat(0); Is(P.Item, O.B.Stage[0][P.Stat], 0); O.P[0].Now = 51; O.B.Eat(0); Is(P.Item, O.B.Stage[0][P.Stat] == 1 && !O.P[0].Item, 1); FTest G(D, With(P.Item, TEXT("Gluttony")), Mew); G.P[0].Now = 103; G.B.Eat(0); Is(TEXT("Gluttony"), G.B.Stage[0][P.Stat], 1); }
		FTest R(D, With(TEXT("Liechi Berry"), TEXT("Ripen")), Mew); R.P[0].Now = 51; R.B.Eat(0); Is(TEXT("Ripen"), R.B.Stage[0][ATTACK], 2); FTest L(D, With(TEXT("Lansat Berry")), Mew); L.P[0].Now = 51; L.B.Eat(0); Is(TEXT("Lansat Berry"), L.B.Vol[0].bFocused, 1);
		FTest S(D, With(TEXT("Starf Berry")), Mew); S.P[0].Now = 51; S.B.Eat(0); Is(TEXT("Starf Berry"), S.B.Raised(0), 2); FTest M(D, With(TEXT("Micle Berry")), Mew); M.P[0].Now = 51; M.B.Eat(0); Is(TEXT("Micle Berry"), M.B.Aim(0, D.Moves[Move(TEXT("Hypnosis"))]), 72); M.B.Use(0, 0); Is(TEXT("for one move"), M.B.Vol[0].bKeen, 0);
		FTest F(D, With(TEXT("Wiki Berry")), Mew); F.P[0].Now = 100; F.B.Eat(0); Is(TEXT("Wiki Berry"), F.Hp(0) * 10 + (F.B.Vol[0].Confused > 0), 1250); FTest J(D, With(TEXT("Iapapa Berry")), Mew); J.P[0].Now = 100; J.B.Eat(0); Is(TEXT("Iapapa Berry is not to its taste"), J.Hp(0) * 10 + (J.B.Vol[0].Confused > 0), 1251);
		FTest C(D, With(TEXT("Oran Berry"), TEXT("Cheek Pouch")), Mew); C.P[0].Now = 50; C.B.Eat(0); Is(TEXT("Cheek Pouch"), C.Hp(0), 129); FTest U(D, With(TEXT("Leftovers"), TEXT("Unburden")), Mew); U.Go(1, Move(TEXT("Knock Off"))); Is(TEXT("Unburden"), U.B.Pace(0), 304);
	}
	{
		const auto Soft = [&](const TCHAR* Item, const TCHAR* Hit, int Percent, const TCHAR* Gift = TEXT("")) { FTest A(D, Mew, One(Gift)), B(D, Mew, With(Item, Gift)); const int Bare = Hits(A, Hit), Less = Hits(B, Hit); Is(*(FString(Item) + TEXT(" against ") + Hit), FMath::Abs(Less * 100 / Bare - Percent) <= 2 && (Percent == 100) == (B.B.Wild.Item > 0), 1); };
		Soft(TEXT("Colbur Berry"), TEXT("Dark Pulse"), 50); Soft(TEXT("Tanga Berry"), TEXT("X-Scissor"), 50); Soft(TEXT("Kasib Berry"), TEXT("Shadow Ball"), 50); Soft(TEXT("Occa Berry"), TEXT("Flamethrower"), 100); Soft(TEXT("Chilan Berry"), TEXT("Tackle"), 50); Soft(TEXT("Colbur Berry"), TEXT("Dark Pulse"), 25, TEXT("Ripen"));
		FTest J(D, Mew, With(TEXT("Jaboca Berry"))); J.Go(0, Move(TEXT("Surf"))); Is(TEXT("Jaboca Berry waits"), J.Hp(0), 207); J.Go(0, Tackle); Is(TEXT("Jaboca Berry"), J.Hp(0), 182); FTest R(D, Mew, With(TEXT("Rowap Berry"))); R.Go(0, Move(TEXT("Surf"))); Is(TEXT("Rowap Berry"), R.Hp(0), 182);
		FTest E(D, Mew, With(TEXT("Enigma Berry"))); const int By = Hits(E, TEXT("Dark Pulse")); FTest P(D, Mew, Mew); Is(TEXT("Enigma Berry"), Hits(P, TEXT("Dark Pulse")) - By, 51);
		FMon Slow = With(TEXT("Custap Berry")); Slow.EV[SPEED] = Slow.IV[SPEED] = 0; Slow.Now = 40; FTest C(D, Slow, Mew); C.B.Fight(0); int First = -1; for (const FShow& S : C.B.Shows) if (S.What == EShow::Act && First < 0) First = S.Who; Is(TEXT("Custap Berry"), First == 0 && !C.P[0].Item, 1);
		FTest M(D, One(TEXT("Magician")), With(TEXT("Leftovers"))); M.Go(0, Tackle); Is(TEXT("Magician"), M.P[0].Item, Thing(TEXT("Leftovers"))); FTest K(D, With(TEXT("Leftovers")), One(TEXT("Pickpocket"))); K.Go(0, Tackle); Is(TEXT("Pickpocket"), K.B.Wild.Item, Thing(TEXT("Leftovers")));
		int Grown = 0; for (int Seed = 0; Seed < 200; Seed++) { FTest H(D, With(TEXT("Oran Berry"), TEXT("Harvest")), Mew, Seed); H.P[0].Now = 100; H.B.Eat(0); H.End(); Grown += H.P[0].Item > 0; } Is(TEXT("Harvest, half of the time"), Grown > 75 && Grown < 125, 1);
	}
	// ---- the last ones ----
	const auto Kindred = [&](const TCHAR* Name, int From = 0) { for (int i = From; i < D.Kinds.Num(); i++) if (D.Kinds[i].Name == Name) return i; Bad++; UE_LOG(LogBattleMoves, Error, TEXT("check: no %s"), Name); return 1; }; const auto As = [&](int Kind) { FMon M = Mew; M.Index = Kind; D.Heal(M); return M; };
	const auto Ratio = [&](const TCHAR* What, int Now, int Then, int Percent) { const int Got = Now * 100 / FMath::Max(1, Then); Is(What, FMath::Abs(Got - Percent) <= 7 ? Percent : Got, Percent); };
	{
		FTest T(D, Mew, Mew); T.Go(0, Move(TEXT("Pay Day"))); Is(TEXT("Pay Day"), T.B.Coins, 250); T.Go(1, Move(TEXT("Pay Day"))); Is(TEXT("not the foe's"), T.B.Coins, 250); Is(TEXT("no Amulet Coin"), T.B.Rich(), 0); T.B.Party[0].Item = Thing(TEXT("Amulet Coin")); Is(TEXT("Amulet Coin"), T.B.Rich(), 1);
		int Ill = 0, Shy = 0; for (int Seed = 0; Seed < 400; Seed++) { FTest A(D, Mew, Mew, Seed); A.Go(0, Move(TEXT("Twineedle"))); Ill += A.B.Wild.Status == EStatus::Poisoned; FTest B(D, Mew, Mew, Seed); B.Go(0, Move(TEXT("DoubleIronBash"))); Shy += B.B.bFlinched[1]; } Is(TEXT("Twineedle, 36 of 100"), Ill > 115 && Ill < 175, 1); Is(TEXT("Double Iron Bash, 51 of 100"), Shy > 170 && Shy < 240, 1);
		int All = 0; for (int Seed = 0; Seed < 300; Seed++) { FTest A(D, Mew, Mew, Seed); A.Go(0, Move(TEXT("Population Bomb"))); All += A.B.Beaten.FindRef(A.B.Key(1)) == 10; } Is(TEXT("Population Bomb seldom hits ten times"), All > 70 && All < 145, 1); // 0.9 to the tenth: 105
	}
	{
		FTest T(D, One(TEXT(""), { TEXT("Rollout"), TEXT("Defense Curl") }), Mew); T.B.Vol[0].Sure = 99; int First = 0, Last = 0; for (int i = 0; i < 5; i++) { T.B.Wild.Now = 207; T.B.Luck.Initialize(11); T.B.Use(0, 0); (i ? Last : First) = 207 - T.Hp(1); if (!i) Is(TEXT("Rollout goes on"), T.B.Goes(), 1); if (i == 2) Ratio(TEXT("Rollout, third"), Last, First, 375); /* not 400: the sum adds 2 */ } Is(TEXT("five times"), T.B.Goes(), 0); Is(TEXT("Rollout costs one PP"), T.P[0].Moves[0].PP, D.Moves[205].PP - 1);
		T.B.Use(0, 1); T.B.Wild.Now = 207; T.B.Luck.Initialize(11); T.B.Use(0, 0); Ratio(TEXT("Defense Curl"), 207 - T.Hp(1), First, 200); T.B.Vol[1].Guard = Protect; T.B.Use(0, 0); Is(TEXT("a shield ends Rollout"), T.B.Vol[0].Streak, 0);
		FTest E(D, Mew, Mew); First = Hits(E, TEXT("Echoed Voice")); Ratio(TEXT("Echoed Voice, same turn"), Hits(E, TEXT("Echoed Voice")), First, 100); E.End(); Ratio(TEXT("next turn"), Hits(E, TEXT("Echoed Voice")), First, 200); E.End(); E.End(); Ratio(TEXT("after a pause"), Hits(E, TEXT("Echoed Voice")), First, 100);
	}
	{
		int Healed = 0, Seen[3] = {}; for (int Seed = 0; Seed < 400; Seed++) { FTest A(D, Mew, Mew, Seed); A.B.Vol[0].Sure = 2; A.B.Wild.Now = 100; A.Go(0, Move(TEXT("Present"))); const int H = A.Hp(1); if (H == 151) Healed++; else Seen[H < 40 ? 2 : H < 68 ? 1 : 0]++; } Is(TEXT("Present heals one time in five"), Healed > 55 && Healed < 105, 1); Is(TEXT("Present's three powers"), Seen[0] > 125 && Seen[1] > 75 && Seen[2] > 15, 1);
		FTest B(D, Mew, Mew); B.P[2].Status = EStatus::Burned; B.Go(0, Move(TEXT("Beat Up"))); Is(TEXT("Beat Up: the healthy ones"), B.B.Beaten.FindRef(B.B.Key(1)), 2);
		FTest U(D, Mew, Mew); U.B.Wild.Status = EStatus::Asleep; U.Go(0, Move(TEXT("Uproar"))); Is(TEXT("Uproar wakes"), (int)U.B.Wild.Status, 0); U.End(); Is(TEXT("Uproar goes on"), U.B.Goes() && U.Said(TEXT("uproars"), 0) == false, 1); U.B.Vol[0].Sure = 2; U.Go(0, Move(TEXT("Spore"))); Is(TEXT("nobody sleeps"), (int)U.B.Wild.Status == 0 && U.Said(TEXT("uproar_keeps"), 1), 1); U.End(); U.End(); Is(TEXT("three turns"), U.B.Goes(), 0);
	}
	{
		FTest T(D, Mew, Mew); T.Go(0, Move(TEXT("Spit Up"))); Is(TEXT("Spit Up needs a stock"), T.Said(TEXT("failed")), 1); T.Go(0, Move(TEXT("Stockpile"))); T.Go(0, Move(TEXT("Stockpile"))); Is(TEXT("Stockpile"), T.B.Vol[0].Stock * 100 + T.B.Stage[0][DEFENSE] * 10 + T.B.Stage[0][SPDEFENSE], 222); Is(TEXT("Spit Up: 200"), T.B.Power(0, D.Moves[Move(TEXT("Spit Up"))]), 200);
		T.Go(0, Move(TEXT("Spit Up"))); Is(TEXT("all is spent"), T.B.Vol[0].Stock * 100 + T.B.Stage[0][DEFENSE] * 10 + T.B.Stage[0][SPDEFENSE], 0); T.P[0].Now = 50; T.Go(0, Move(TEXT("Stockpile"))); T.Go(0, Move(TEXT("Stockpile"))); T.Go(0, Move(TEXT("Swallow"))); Is(TEXT("Swallow"), T.Hp(0), 153);
	}
	{
		const struct { int Place, Move, Type; } Places[] = { { InTown, Move(TEXT("Tri Attack")), 0 }, { OnPlain, Move(TEXT("Earthquake")), 4 }, { InCave, Move(TEXT("Rock Slide")), 5 }, { InGrass, Move(TEXT("Seed Bomb")), 11 }, { OnWater, Move(TEXT("Hydro Pump")), 10 }, { InPuddle, Move(TEXT("Mud Bomb")), 4 }, { OnSnow, Move(TEXT("Blizzard")), 14 }, { OnIce, Move(TEXT("Ice Beam")), 14 } };
		for (const auto& P : Places) { FTest T(D, Mew, Mew); T.B.Place = P.Place; T.B.Vol[0].Sure = 2; T.Go(0, Move(TEXT("Nature Power"))); Is(TEXT("Nature Power"), T.Hp(1) < 207 ? T.B.LastMove : 0, P.Move); T.Go(0, Move(TEXT("Camouflage"))); Is(TEXT("Camouflage"), T.B.Types(0)[0], P.Type); }
		const struct { ELand L; int Move; } Lying[] = { { ELand::Electric, Move(TEXT("Thunderbolt")) }, { ELand::Grassy, Move(TEXT("Energy Ball")) }, { ELand::Misty, Move(TEXT("Moonblast")) }, { ELand::Psychic, Move(TEXT("Psychic")) } }; for (const auto& L : Lying) { FTest T(D, Mew, Mew); T.B.SetLand(L.L, 0); Is(TEXT("Nature Power on a terrain"), T.B.Around()[0], L.Move); }
		int Slept = 0; for (int Seed = 0; Seed < 300; Seed++) { FTest T(D, Mew, Mew, Seed); T.Go(0, Move(TEXT("Secret Power"))); Slept += T.B.Wild.Status == EStatus::Asleep; } Is(TEXT("Secret Power in grass, 30 of 100"), Slept > 65 && Slept < 115, 1);
	}
	{
		const FMon Bird = As(Kindred(TEXT("Pidgey"))); FTest T(D, Bird, Mew); T.P[0].Now = 20; T.Go(0, Move(TEXT("Roost"))); Is(TEXT("Roost: on the ground"), T.B.Grounded(0) && T.B.HitType(1, D.Moves[89]) == 16 && T.Hp(0) > 20, 1); T.End(); Is(TEXT("until the turn ends"), T.B.Grounded(0), 0);
		FTest S(D, Mew, Bird); S.Go(0, Move(TEXT("Smack Down"))); if (S.Hp(1) > 0) Is(TEXT("Smack Down"), S.B.HitType(0, D.Moves[89]), 16); FTest A(D, Mew, Bird); Is(TEXT("Thousand Arrows"), A.B.HitType(0, D.Moves[No::ThousandArrows]), 16);
		FTest M(D, Mew, As(Kindred(TEXT("Umbreon")))); Is(TEXT("Psychic against Dark"), M.B.HitType(0, D.Moves[94]), 0); M.B.Stage[1][EVASION] = 6; M.Go(0, Move(TEXT("Miracle Eye"))); Is(TEXT("Miracle Eye"), M.B.HitType(0, D.Moves[94]) * 1000 + M.B.Aim(0, D.Moves[Tackle]), 16100);
		FTest F(D, Mew, Mew); F.Go(0, Move(TEXT("Telekinesis"))); Is(TEXT("Telekinesis"), F.B.HitType(0, D.Moves[89]) == 0 && F.B.Aim(0, D.Moves[Move(TEXT("Hypnosis"))]) > 100, 1); for (int i = 0; i < 3; i++) F.End(); Is(TEXT("three turns"), F.B.Grounded(1), 1); FTest G(D, Mew, As(Kindred(TEXT("Diglett")))); G.Go(0, Move(TEXT("Telekinesis"))); Is(TEXT("not Diglett"), G.Said(TEXT("failed")), 1);
	}
	{
		FTest T(D, Mew, Mew); T.Go(0, Move(TEXT("Acupressure"))); Is(TEXT("Acupressure"), T.B.Raised(0), 2); T.Go(0, Move(TEXT("Psycho Shift"))); Is(TEXT("nothing to shift"), T.Said(TEXT("failed")), 1); T.B.Afflict(0, (int)EStatus::Poisoned, -1, true); T.Go(0, Move(TEXT("Psycho Shift"))); Is(TEXT("Psycho Shift"), T.P[0].Status == EStatus::Well && T.B.Vol[1].Toxic == 1, 1);
		T.Go(0, Move(TEXT("Power Trick"))); Is(TEXT("Power Trick"), T.B.Base(0, ATTACK) * 1000 + T.B.Base(0, DEFENSE), 136167); T.Go(0, Move(TEXT("Guard Split"))); Is(TEXT("Guard Split"), T.B.Base(0, DEFENSE) * 1000 + T.B.Base(1, DEFENSE), 151151); T.Go(0, Move(TEXT("Power Split"))); Is(TEXT("Power Split"), T.B.Base(0, ATTACK) * 1000 + T.B.Base(1, ATTACK), 151151);
		FTest L(D, One(TEXT(""), { TEXT("Last Resort"), TEXT("Splash"), TEXT("Growl") }), Mew); L.B.Use(0, 0); L.B.Use(0, 1); L.B.Use(0, 0); Is(TEXT("Last Resort waits"), L.Hp(1), 207); L.B.Use(0, 2); L.B.Use(0, 0); Is(TEXT("Last Resort"), L.Hp(1) < 207, 1);
		FTest C(D, One(TEXT(""), { TEXT("Conversion"), TEXT("Ember") }), Mew); C.B.Use(0, 0); Is(TEXT("Conversion"), C.B.Types(0)[0], 9); C.B.Vol[1].Last = Move(TEXT("Surf")); C.Go(0, Move(TEXT("Conversion 2"))); Is(TEXT("Conversion 2"), D.Chart[10][C.B.Types(0)[0]] < 4, 1);
		FTest S(D, Mew, Mew); S.P[0].Now = 10; S.Go(0, Move(TEXT("Strength Sap"))); Is(TEXT("Strength Sap"), S.Hp(0) * 10 + S.B.Stage[1][ATTACK], 1769); S.B.Weather(); S.P[0].Now = 10; S.B.SetWeather(ECombatWeather::Sand, 5); S.Go(0, Move(TEXT("Shore Up"))); Is(TEXT("Shore Up in sand"), S.Hp(0), 148);
	}
	{
		const auto Once = [&](const TCHAR* Name, TFunctionRef<void(FTest&)> Set) { FTest T(D, Mew, Mew); Set(T); return Hits(T, Name); }; const auto No = [](FTest&) {};
		Ratio(TEXT("Retaliate"), Once(TEXT("Retaliate"), [](FTest& T) { T.B.Sides[0].Grief = 2; T.B.Begin(); }), Once(TEXT("Retaliate"), No), 200); Ratio(TEXT("Retaliate a turn later"), Once(TEXT("Retaliate"), [](FTest& T) { T.B.Sides[0].Grief = 2; T.B.Begin(); T.B.Begin(); }), Once(TEXT("Retaliate"), No), 100);
		Ratio(TEXT("Fusion Bolt after Fusion Flare"), Once(TEXT("Fusion Bolt"), [&](FTest& T) { T.Go(1, Move(TEXT("Fusion Flare"))); }), Once(TEXT("Fusion Bolt"), No), 200); Ratio(TEXT("Stomping Tantrum"), Once(TEXT("StompingTantrum"), [](FTest& T) { T.B.Vol[0].bFlopped = true; }), Once(TEXT("StompingTantrum"), No), 200);
		Ratio(TEXT("Lash Out"), Once(TEXT("Lash Out"), [&](FTest& T) { T.Go(1, Move(TEXT("Tail Whip"))); }), Once(TEXT("Lash Out"), No), 200); Ratio(TEXT("Hydro Steam in the sun"), Once(TEXT("Hydro Steam"), [](FTest& T) { T.B.SetWeather(ECombatWeather::Sun, 5); }), Once(TEXT("Hydro Steam"), No), 150);
		Ratio(TEXT("Glaive Rush leaves it open"), Once(TEXT("Surf"), [](FTest& T) { T.B.Vol[1].bExposed = true; }), Once(TEXT("Surf"), No), 200); Ratio(TEXT("Hard Press"), Once(TEXT("Hard Press"), [](FTest& T) { T.B.Wild.Now = 104; }), Once(TEXT("Hard Press"), No), 50);
		FTest R(D, Mew, Mew); for (int i = 0; i < 9; i++) { R.P[0].Now = 207; R.Go(1, Tackle); } Is(TEXT("Rage Fist"), R.B.Power(0, D.Moves[No::RageFist]), 350); R.Go(0, Move(TEXT("Glaive Rush"))); Is(TEXT("Glaive Rush"), R.B.Vol[0].bExposed, 1);
		FTest F(D, One(TEXT(""), { TEXT("StompingTantrum"), TEXT("Growl"), TEXT("Gigaton Hammer") }), As(Kindred(TEXT("Pidgey")))); F.B.Use(0, 0); Is(TEXT("a move that did nothing"), F.B.Vol[0].bFlopped, 1); F.B.Use(0, 1); Is(TEXT("one that did"), F.B.Vol[0].bFlopped, 0); F.B.Use(0, 2); Is(TEXT("not twice in a row"), F.B.Barred(0, 893).Num() > 0, 1); F.B.Use(0, 1); Is(TEXT("but later"), F.B.Barred(0, 893).Num(), 0);
	}
	{
		FTest T(D, Mew, Mew); T.B.Stage[1][ATTACK] = 2; T.B.Stage[1][SPEED] = -1; T.Go(0, Move(TEXT("Spectral Thief"))); Is(TEXT("Spectral Thief"), T.B.Stage[0][ATTACK] * 100 + T.B.Stage[1][ATTACK] * 10 - T.B.Stage[1][SPEED], 201); T.Go(0, Move(TEXT("Plasma Fists"))); Is(TEXT("Plasma Fists"), T.B.Shaped(1, Tackle).Type, 12); T.B.Begin(); Is(TEXT("for one turn"), T.B.Shaped(1, Tackle).Type, 0);
		FTest S(D, Mew, Mew); S.Go(0, Move(TEXT("Salt Cure"))); S.B.Wild.Now = 207; S.End(); Is(TEXT("Salt Cure"), S.Hp(1), 182); FTest W(D, Mew, As(Kindred(TEXT("Magikarp")))); W.B.Vol[1].bSalted = true; const int Whole = W.Hp(1); W.End(); Is(TEXT("Salt Cure on Water"), Whole - W.Hp(1), Whole / 4);
		FTest Y(D, Mew, Mew); Y.B.Vol[0].Sure = 2; Y.Go(0, Move(TEXT("Syrup Bomb"))); for (int i = 0; i < 5; i++) Y.End(); Is(TEXT("Syrup Bomb"), Y.B.Stage[1][SPEED], -3); FTest C(D, Mew, Mew); C.B.Vol[0].Sure = 2; C.Go(0, Move(TEXT("Scale Shot"))); Is(TEXT("Scale Shot"), C.B.Stage[0][SPEED] * 10 - C.B.Stage[0][DEFENSE], 11);
		FTest E(D, Mew, Mew); E.B.Use(1, 1); E.Go(0, Move(TEXT("Eerie Spell"))); Is(TEXT("Eerie Spell"), E.B.Wild.Moves[1].PP, 31); FTest J(D, Mew, Mew); J.Go(0, Move(TEXT("BurningJealousy"))); Is(TEXT("Burning Jealousy"), (int)J.B.Wild.Status, 0); J.Go(1, Move(TEXT("Swords Dance"))); J.Go(0, Move(TEXT("BurningJealousy"))); Is(TEXT("Burning Jealousy of the raised"), (int)J.B.Wild.Status, (int)EStatus::Burned);
		Is(TEXT("Photon Geyser: the higher Attack"), T.B.Shaped(0, No::PhotonGeyser).Category, 1); Is(TEXT("Shell Side Arm"), Y.B.Shaped(0, No::ShellSideArm).Category, 1); FTest B(D, As(1293), Mew); Is(TEXT("Raging Bull"), B.B.Shaped(0, No::RagingBull).Type, 10); FTest A(D, As(1466), Mew); Is(TEXT("Aura Wheel"), A.B.Shaped(0, No::AuraWheel).Type, 16); T.B.Shows.Reset(); T.Go(0, No::HyperspaceFury); Is(TEXT("Hyperspace Fury is Hoopa's"), T.Said(TEXT("failed")), 1);
		FTest N(D, As(648), Mew); N.Go(0, No::RelicSong); Is(TEXT("Relic Song"), N.P[0].Index, 702); N.B.Ends(EEnd::Won); Is(TEXT("and back"), N.P[0].Index, 648);
	}
	{
		FTest T(D, One(TEXT(""), { TEXT("Sky Drop"), TEXT("Splash") }), Mew); T.B.Vol[0].Sure = 3; T.B.Use(0, 0); Is(TEXT("Sky Drop lifts"), T.B.Vol[1].bLifted && T.B.Goes() && T.Hp(1) == 207 && T.B.Trapped(1), 1); T.B.Use(1, 1); Is(TEXT("it cannot attack up there"), T.Hp(0), 207); T.B.Begin(); T.B.Use(0, 0); Is(TEXT("Sky Drop"), T.Hp(1) < 207 && !T.B.Vol[1].bLifted && !T.B.Goes(), 1);
		FTest B(D, One(TEXT(""), { TEXT("Sky Drop") }), As(Kindred(TEXT("Pidgey")))); const int Whole = B.Hp(1); B.B.Use(0, 0); B.B.Use(0, 0); Is(TEXT("nothing to a bird"), B.Hp(1) == Whole && !B.B.Vol[1].bLifted, 1); FTest H(D, Mew, As(Kindred(TEXT("Snorlax")))); H.Go(0, Move(TEXT("Sky Drop"))); Is(TEXT("too heavy"), H.Said(TEXT("failed")) && !H.B.Vol[1].bLifted, 1);
	}
	// ---- things that are held ----
	{
		const struct { const TCHAR* Thing; const TCHAR* Hit; int Of100; bool bIts; } Lifts[] = { { TEXT("Mystic Water"), TEXT("Surf"), 120 }, { TEXT("Charcoal"), TEXT("Surf"), 100 }, { TEXT("Splash Plate"), TEXT("Surf"), 120 }, { TEXT("Muscle Band"), TEXT("Tackle"), 110 }, { TEXT("Wise Glasses"), TEXT("Surf"), 110 }, { TEXT("Life Orb"), TEXT("Surf"), 130 },
			{ TEXT("Choice Band"), TEXT("Tackle"), 150 }, { TEXT("Choice Band"), TEXT("Surf"), 100 }, { TEXT("Choice Specs"), TEXT("Surf"), 150 }, { TEXT("Expert Belt"), TEXT("Surf"), 100 }, { TEXT("Water Gem"), TEXT("Surf"), 150 }, { TEXT("Assault Vest"), TEXT("Surf"), 67, true }, { TEXT("Assault Vest"), TEXT("Tackle"), 100, true }, { TEXT("Eviolite"), TEXT("Surf"), 100, true } };
		for (const auto& L : Lifts) { FTest A(D, Mew, Mew), B(D, Mew, Mew); A.B.Mon(L.bIts).Item = Thing(L.Thing); const int Now = Hits(A, L.Hit), Then = Hits(B, L.Hit); Ratio(*FString::Printf(TEXT("%s, %s"), L.Thing, L.Hit), Now, Then, L.Of100); }
		FMon Small = As(Kindred(TEXT("Snorlax"))); Small.Index = Kindred(TEXT("Munchlax")); FTest E(D, Mew, Small), P(D, Mew, Small); E.B.Wild.Item = Thing(TEXT("Eviolite")); const int Soft = Hits(E, TEXT("Surf")); Ratio(TEXT("Eviolite"), Soft, Hits(P, TEXT("Surf")), 67);
		FTest G(D, Mew, Mew); G.P[0].Item = Thing(TEXT("Normal Gem")); G.Go(0, Tackle); Is(TEXT("a Gem is used up"), G.P[0].Item, 0); G.P[0].Item = Thing(TEXT("Fire Gem")); G.Go(0, Tackle); Is(TEXT("not by another type"), G.P[0].Item, Thing(TEXT("Fire Gem")));
	}
	{
		FTest T(D, Mew, Mew); T.P[0].Item = Thing(TEXT("Leftovers")); T.P[0].Now = 100; T.End(); Is(TEXT("Leftovers"), T.Hp(0), 112); T.P[0].Item = Thing(TEXT("Black Sludge")); T.P[0].Now = 100; T.End(); Is(TEXT("Black Sludge"), T.Hp(0), 75); T.B.Vol[0].Types[0] = T.B.Vol[0].Types[1] = 3; T.End(); Is(TEXT("Black Sludge for Poison"), T.Hp(0), 87);
		FTest L(D, Mew, Mew); L.P[0].Item = Thing(TEXT("Life Orb")); L.Go(0, Tackle); Is(TEXT("Life Orb costs a tenth"), L.Hp(0), 187); L.Go(0, Move(TEXT("Growl"))); Is(TEXT("but only an attack does"), L.Hp(0), 187); L.P[0].Ability = Find(D.Abilities, TEXT("Magic Guard")); L.Go(0, Tackle); Is(TEXT("not with Magic Guard"), L.Hp(0), 187);
		FTest S(D, Mew, Mew); S.P[0].Item = Thing(TEXT("Shell Bell")); S.P[0].Now = 100; S.Go(0, Tackle); Is(TEXT("Shell Bell"), S.Hp(0), 100 + (207 - S.Hp(1)) / 8);
		FTest H(D, Mew, Mew); H.B.Wild.Item = Thing(TEXT("Rocky Helmet")); H.Go(0, Tackle); Is(TEXT("Rocky Helmet"), H.Hp(0), 207 - 34); H.Go(0, Move(TEXT("Surf"))); Is(TEXT("not without touching"), H.Hp(0), 207 - 34);
		FTest O(D, Mew, Mew); O.P[0].Item = Thing(TEXT("Flame Orb")); O.B.Wild.Item = Thing(TEXT("Toxic Orb")); O.End(); Is(TEXT("Flame Orb and Toxic Orb"), (int)O.P[0].Status * 10 + (O.B.Wild.Status == EStatus::Poisoned && O.B.Vol[1].Toxic), (int)EStatus::Burned * 10 + 1); Is(TEXT("they hurt only from the next turn on"), O.Hp(0) + O.Hp(1), 414);
	}
	{
		FTest T(D, One(TEXT(""), { TEXT("Tackle"), TEXT("Surf") }), Mew); T.P[0].Item = Thing(TEXT("Choice Scarf")); Is(TEXT("Choice Scarf"), T.B.Pace(0), 228); T.B.Use(0, 0); Is(TEXT("only the first move"), !T.B.Barred(0, Tackle).Num() && T.B.Barred(0, Move(TEXT("Surf"))).Num(), 1); T.P[0].Item = 0; Is(TEXT("free without it"), T.B.Barred(0, Move(TEXT("Surf"))).Num(), 0);
		T.P[0].Item = Thing(TEXT("Choice Band")); T.B.Clear(0); Is(TEXT("free after going back"), T.B.Barred(0, Move(TEXT("Surf"))).Num(), 0); T.P[0].Item = Thing(TEXT("Assault Vest")); Is(TEXT("Assault Vest and status moves"), T.B.Barred(0, Splash).Num() > 0 && !T.B.Barred(0, Tackle).Num(), 1);
		T.P[0].Item = Thing(TEXT("Iron Ball")); Is(TEXT("Iron Ball"), T.B.Pace(0), 76); T.P[0].Item = Thing(TEXT("Scope Lens")); Is(TEXT("Scope Lens"), T.B.Critical(0, D.Moves[Tackle]), 8); T.P[0].Item = Thing(TEXT("Wide Lens")); Is(TEXT("Wide Lens"), T.B.Aim(0, D.Moves[Move(TEXT("Hypnosis"))]), 66); // 60 and a tenth, rounded as the game does
		T.P[0].Item = 0; T.B.Wild.Item = Thing(TEXT("BrightPowder")); Is(TEXT("BrightPowder"), T.B.Aim(0, D.Moves[Tackle]), D.Moves[Tackle].Accuracy * 9 / 10); int Shy = 0, First = 0; FMon Claw = Mew; Claw.Item = Thing(TEXT("King's Rock")); for (int Seed = 0; Seed < 400; Seed++) { FTest K(D, Claw, Mew, Seed); K.Go(0, Tackle); Shy += K.B.bFlinched[1]; K.P[0].Item = Thing(TEXT("Quick Claw")); K.B.Pending[0] = Tackle; First += K.B.Hurry(0) == 5; } Is(TEXT("King's Rock, 10 of 100"), Shy > 22 && Shy < 60, 1); Is(TEXT("Quick Claw, 20 of 100"), First > 55 && First < 106, 1);
	}
	{
		FTest T(D, One(TEXT(""), { TEXT("Splash") }), Mew); T.P[0].Item = Thing(TEXT("White Herb")); T.Go(1, Move(TEXT("Growl"))); T.B.Use(0, 0); Is(TEXT("White Herb"), T.B.Stage[0][ATTACK] * 1000 + T.P[0].Item, 0); T.P[0].Item = Thing(TEXT("Mental Herb")); T.B.Vol[0].Taunted = 3; T.B.Tends(0); Is(TEXT("Mental Herb"), T.B.Vol[0].Taunted * 1000 + T.P[0].Item, 0);
		T.P[0].Item = Thing(TEXT("Grassy Seed")); T.B.SetLand(ELand::Grassy, 1); Is(TEXT("Grassy Seed"), T.B.Stage[0][DEFENSE] * 1000 + T.P[0].Item, 1000); T.B.Wild.Item = Thing(TEXT("Absorb Bulb")); T.Go(0, Tackle); Is(TEXT("Absorb Bulb waits"), T.B.Stage[1][SPATTACK], 0); T.Go(0, Move(TEXT("Surf"))); Is(TEXT("Absorb Bulb"), T.B.Stage[1][SPATTACK] * 1000 + T.B.Wild.Item, 1000);
		FTest B(D, Mew, Mew); B.B.Wild.Item = Thing(TEXT("Sticky Barb")); B.Go(0, Tackle); Is(TEXT("Sticky Barb goes over"), B.P[0].Item * 1000 + B.B.Wild.Item, 288000); B.End(); Is(TEXT("Sticky Barb"), B.Hp(0), 182);
		int Shut = 0; for (int Seed = 0; Seed < 300; Seed++) { FTest C(D, Mew, One(TEXT("Cursed Body")), Seed); C.Go(0, Tackle); Shut += C.B.Vol[0].Disabled == Tackle; } Is(TEXT("Cursed Body, 30 of 100"), Shut > 65 && Shut < 115, 1);
	}
	{
		FMon Low = Mew; Low.Level = 10; Low.Exp = D.Growth[D.Kinds[Low.Index].Growth][10]; for (int& E : Low.EV) E = 0; D.Heal(Low); const auto Wins = [&](int First, int Second) { FTest T(D, Low, Mew); T.P[0].Item = First; T.P[1].Item = Second; T.B.Reward(1); return T.P; };
		const auto Got = [&](const TArray<FMon>& P, int i) { return P[i].Exp - Low.Exp; }; const TArray<FMon> Plain0 = Wins(0, 0), Egg = Wins(Thing(TEXT("Lucky Egg")), 0), Share = Wins(0, Thing(TEXT("Exp. Share"))), Belt = Wins(Thing(TEXT("Power Bracer")), 0);
		Ratio(TEXT("Lucky Egg"), Got(Egg, 0), Got(Plain0, 0), 150); Is(TEXT("nothing without Exp. Share"), Got(Plain0, 1), 0); Is(TEXT("Exp. Share halves it"), Got(Share, 0) == Got(Share, 1) && Got(Share, 2) == 0, 1); Ratio(TEXT("Exp. Share"), Got(Share, 1), Got(Plain0, 0), 50); Is(TEXT("Power Bracer"), Belt[0].EV[ATTACK] - Plain0[0].EV[ATTACK], 4);
	}
	UE_LOG(LogBattleMoves, Display, TEXT("shields, locks and the other moves: %d checks, %d wrong"), Done, Bad);
	return Bad;
}
