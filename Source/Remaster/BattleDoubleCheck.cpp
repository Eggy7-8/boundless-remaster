// Checks of two against two: what each move, Ability and order does among four, then thousands of battles with anything in them
#include "Battle.h"
#include "BattleEffects.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattleDouble, Log, All);

int FBattle::CheckDouble(const FDex& D, const FMon& Plain)
{
	int Bad = 0, Done = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { Done++; if (Got != Want) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check %s: %d, not %d"), What, Got, Want); } };
	const auto Find = [&](const TArray<FString>& In, const TCHAR* Name) { const int N = In.IndexOfByKey(Name); if (N < 0) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: no %s"), Name); } return FMath::Max(0, N); };
	const auto Move = [&](const TCHAR* Name) { const int N = D.Moves.IndexOfByPredicate([&](const FMove& V) { return V.Name == Name; }); if (N < 0) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: no move %s"), Name); } return FMath::Max(0, N); };
	const auto One = [&](const TCHAR* Name, std::initializer_list<const TCHAR*> Knows = { TEXT("Splash") }, int Holding = 0) { FMon M = Plain; M.Ability = *Name ? Find(D.Abilities, Name) : 0; M.Item = Holding; M.Moves.Reset(); for (const TCHAR* K : Knows) M.Moves.Add({ Move(K), 1 }); D.Heal(M); return M; };
	const FMon Mew = One(TEXT("")); using FO = FOrder;
	struct FTest // 0 and 2 against 1 and 3, all Mew with 207 HP; a third waits
	{
		TArray<FMon> P; FBattle B; FTest(const FDex& Dex, const FMon& M0, const FMon& M2, const FMon& M1, const FMon& M3, int Seed = 7) : P{ M0, M2, M0 }, B(Dex, P, FTwo{ M1, M3 }, Seed) { B.Begin(); }
		int Hp(int Who) { return B.Mon(Who).Now; } int Lost(int Who) { return 207 - Hp(Who); }
		void Go(int Who, int Number, int At = -1) { B.Chosen[Who] = At; B.bLast = false; B.Vol[Who].Last = Number; B.Execute(Who, Number); }
		int Blow(int Who, int At, int Number, int Power) { TGuardValue<int> F(B.Pair, Who * 4 + At); TGuardValue<int> M(B.Mover, Who); const FMove V = B.Shaped(Who, Number); return B.Blow(Who, V, Scale(Power, B.Might(Who, V, Power)), false, 0, 16); }
	};
	const auto Four = [&](const TCHAR* A = TEXT(""), const TCHAR* B = TEXT(""), const TCHAR* C = TEXT(""), const TCHAR* E = TEXT("")) { return FTest(D, One(A), One(B), One(C), One(E)); };
	const int Tackle = Move(TEXT("Tackle")), Surf = Move(TEXT("Surf")), Slide = Move(TEXT("Rock Slide")), Swift = Move(TEXT("Swift")), Bolt = Move(TEXT("ThunderShock")), Gun = Move(TEXT("Water Gun")), Growl = Move(TEXT("Growl"));
	// ---- whom it hits ----
	{ FTest T = Four(); Is(TEXT("four are out"), T.B.Active * 10 + T.B.Active2, 1); T.Go(0, Surf); Is(TEXT("Surf hits both foes and the partner"), (T.Lost(1) > 0) + (T.Lost(3) > 0) + (T.Lost(2) > 0) + (T.Lost(0) > 0) * 10, 3); }
	{ FTest T = Four(); T.Go(0, Swift); Is(TEXT("Swift hits both foes only"), (T.Lost(1) > 0) + (T.Lost(3) > 0) + (T.Lost(2) > 0) * 10, 2); T.Go(3, Growl); Is(TEXT("Growl on both"), T.B.Stage[0][ATTACK] + T.B.Stage[2][ATTACK] * 10 + T.B.Stage[1][ATTACK] * 100, -11); }
	{ FTest U = Four(); U.Go(0, Tackle, 3); Is(TEXT("Tackle at the other foe"), (U.Lost(3) > 0) * 10 + (U.Lost(1) > 0), 10); U.Go(0, Tackle, 2); Is(TEXT("Tackle at the partner"), U.Lost(2) > 0, 1); U.B.Wild2.Now = 0; const int Was = U.Hp(1); U.Go(0, Tackle, 3); Is(TEXT("the target has fallen: the other one"), U.Hp(1) < Was, 1); }
	{ FTest T = Four(); const int A = T.Blow(0, 1, Swift, 100); T.B.bSpread = true; const int B = T.Blow(0, 1, Swift, 100); Is(TEXT("three quarters for each of several"), FMath::Abs(B * 4 - A * 3) <= 6, 1); }
	{ FTest T = Four(); T.B.Wild2.Now = 0; T.Go(0, Swift); FBattle S(D, T.P, Mew, 7); S.Begin(); S.Execute(0, Swift); Is(TEXT("one alone takes all of it"), FMath::Abs(T.Lost(1) - (207 - S.Wild.Now)) < 12, 1); }
	{ int Both = 0, First = 0; for (int Seed = 0; Seed < 200; Seed++) { FTest T(D, Mew, Mew, Mew, Mew, Seed); T.Go(0, Move(TEXT("Thrash"))); First += T.Lost(1) > 0; Both += T.Lost(3) > 0; } Is(TEXT("Thrash takes either foe"), First + Both == 200 && First > 70 && Both > 70, 1); }
	{ FTest T = Four(); T.Go(0, Move(TEXT("Dragon Darts"))); Is(TEXT("Dragon Darts, one for each"), T.Lost(1) > 0 && T.Lost(3) > 0 && FMath::Abs(T.Lost(1) - T.Lost(3)) < 30, 1); }
	{ FTest T = Four(); T.Go(0, Move(TEXT("Explosion"))); T.B.Fallen(); Is(TEXT("Explosion"), !T.Hp(0) && T.Lost(1) > 60 && T.Lost(2) > 60 && T.Lost(3) > 60, 1); }
	{ FTest T = Four(); T.Go(1, Tackle, 0); T.Go(3, Tackle, 2); const int Took = T.Lost(0); T.Go(0, Move(TEXT("Counter")), 3); Is(TEXT("Counter goes at the one that hit it"), T.Lost(1) == Took * 2 && !T.Lost(3), 1); }
	{ FTest T = Four(); T.B.Sides[1].Time[Reflect] = 5; const int A = T.Blow(0, 1, Tackle, 100); T.B.Sides[1].Time[Reflect] = 0; Is(TEXT("Reflect takes a third"), FMath::Abs(A * 100 / T.Blow(0, 1, Tackle, 100) - 66) < 3, 1); }
	// ---- who draws it, and who dodges ----
	{ FTest T = Four(); T.Go(3, Move(TEXT("Follow Me"))); T.Go(0, Tackle, 1); Is(TEXT("Follow Me"), T.Lost(3) > 0 && !T.Lost(1), 1); T.Go(0, Move(TEXT("Snipe Shot")), 1); Is(TEXT("Snipe Shot is not drawn"), T.Lost(1) > 0, 1); T.B.Begin(); const int Was = T.Hp(1); T.Go(0, Tackle, 1); Is(TEXT("Follow Me ends with the turn"), T.Hp(1) < Was, 1); }
	{ FTest T = Four(TEXT(""), TEXT("Stalwart")); T.Go(3, Move(TEXT("Rage Powder"))); T.B.Vol[0].Types[0] = T.B.Vol[0].Types[1] = 11; T.Go(0, Tackle, 1); Is(TEXT("Rage Powder and Grass"), T.Lost(1) > 0 && !T.Lost(3), 1); T.Go(2, Tackle, 1); Is(TEXT("Stalwart"), T.Lost(3), 0); }
	{ FTest T = Four(TEXT(""), TEXT("Storm Drain"), TEXT(""), TEXT("Lightningrod")); T.Go(0, Bolt, 1); Is(TEXT("Lightningrod"), T.Lost(1) + T.Lost(3) + T.B.Stage[3][SPATTACK] * 1000, 1000); T.Go(0, Gun, 1); Is(TEXT("Storm Drain, the partner's"), T.Lost(1) + T.B.Stage[2][SPATTACK] * 1000, 1000); }
	{ FTest T = Four(TEXT(""), TEXT("Telepathy")); T.Go(0, Surf); Is(TEXT("Telepathy"), T.Lost(2) == 0 && T.Lost(1) > 0, 1); T.Go(1, Surf); Is(TEXT("Telepathy only for the partner's"), T.Lost(2) > 0, 1); }
	{ FTest T = Four(); T.Go(3, Move(TEXT("Wide Guard"))); T.Go(0, Swift); Is(TEXT("Wide Guard for both"), T.Lost(1) + T.Lost(3), 0); T.Go(0, Tackle, 1); Is(TEXT("Wide Guard lets one through"), T.Lost(1) > 0, 1); }
	{ FTest T = Four(TEXT(""), TEXT(""), TEXT(""), TEXT("Queenly Majesty")); T.Go(0, Move(TEXT("Quick Attack")), 1); Is(TEXT("Queenly Majesty for the partner"), T.Lost(1), 0); }
	{ FTest T = Four(TEXT(""), TEXT(""), TEXT(""), TEXT("Magic Bounce")); T.Go(0, Move(TEXT("Spikes"))); Is(TEXT("Magic Bounce for its side"), T.B.Sides[0].Spikes * 10 + T.B.Sides[1].Spikes, 10); T.Go(2, Growl); Is(TEXT("Magic Bounce of a move at both"), T.B.Stage[1][ATTACK] * 100 + T.B.Stage[3][ATTACK] * 10 + T.B.Stage[0][ATTACK] + T.B.Stage[2][ATTACK], -102); }
	// ---- partners ----
	{ FTest T = Four(); T.B.Pending[2] = Tackle; const int A = T.Blow(2, 1, Tackle, 100); T.Go(0, Move(TEXT("Helping Hand"))); Is(TEXT("Helping Hand"), FMath::Abs(T.Blow(2, 1, Tackle, 100) * 2 - A * 3) < 8, 1); T.B.Pending[2] = 0; T.B.Vol[2].bHelped = false; T.Go(0, Move(TEXT("Helping Hand"))); Is(TEXT("Helping Hand after its move"), T.B.Vol[2].bHelped, 0); }
	const struct { const TCHAR* Mine; const TCHAR* With; const TCHAR* Its; const TCHAR* Hit; int Of100; } Lifts[] = { { TEXT("Plus"), TEXT("Minus"), TEXT(""), TEXT("Swift"), 150 }, { TEXT("Plus"), TEXT(""), TEXT(""), TEXT("Swift"), 100 }, { TEXT(""), TEXT("Battery"), TEXT(""), TEXT("Swift"), 130 }, { TEXT(""), TEXT("Battery"), TEXT(""), TEXT("Tackle"), 100 }, { TEXT(""), TEXT("Power Spot"), TEXT(""), TEXT("Tackle"), 130 }, { TEXT(""), TEXT("Steely Spirit"), TEXT(""), TEXT("Iron Head"), 150 }, { TEXT(""), TEXT(""), TEXT("Friend Guard"), TEXT("Tackle"), 75 } };
	for (const auto& L : Lifts) { FTest T = Four(L.Mine, L.With, TEXT(""), L.Its), U = Four(); const int A = T.Blow(0, 1, Move(L.Hit), 100), B = U.Blow(0, 1, Move(L.Hit), 100); Is(*FString::Printf(TEXT("%s%s%s, %s"), L.Mine, L.With, L.Its, L.Hit), FMath::Abs(A * 100 / B - L.Of100) < 4, 1); }
	{ FTest T = Four(TEXT("Flower Veil"), TEXT(""), TEXT("Sweet Veil"), TEXT("")); T.B.Vol[2].Types[0] = T.B.Vol[2].Types[1] = 11; T.Go(1, Growl); Is(TEXT("Flower Veil for a Grass partner"), T.B.Stage[2][ATTACK] * 10 + T.B.Stage[0][ATTACK], -1); T.B.Afflict(2, (int)EStatus::Burned, 1); T.B.Afflict(3, (int)EStatus::Asleep, 0); Is(TEXT("Flower Veil and Sweet Veil against a status"), (int)T.B.Mon(2).Status + (int)T.B.Mon(3).Status, 0); }
	{ FTest T = Four(TEXT("Aroma Veil")); T.Go(1, Move(TEXT("Taunt")), 2); Is(TEXT("Aroma Veil"), T.B.Vol[2].Taunted, 0); }
	{ int Cured = 0; for (int Seed = 0; Seed < 200; Seed++) { FTest T(D, One(TEXT("Healer")), Mew, Mew, Mew, Seed); T.B.Ill(2, EStatus::Burned); T.B.Close(0); Cured += T.B.Mon(2).Status == EStatus::Well; } Is(TEXT("Healer, 30 of 100"), Cured > 40 && Cured < 82, 1); }
	{ FTest T = Four(TEXT(""), TEXT("Symbiosis")); T.B.Mon(0).Item = 155; T.B.Mon(2).Item = 269; T.B.Mon(0).Now = 50; T.B.Eat(0); Is(TEXT("Symbiosis"), T.B.Mon(0).Item * 1000 + T.B.Mon(2).Item, 269000); }
	{ FTest T = Four(TEXT("Intimidate"), TEXT("Receiver")); T.B.Hurt(0, 207); T.B.Fallen(); Is(TEXT("Receiver"), T.B.Has(2, TEXT("Intimidate")), 1); }
	{ FTest T = Four(TEXT("Hospitality"), TEXT("")); T.B.Mon(2).Now = 100; T.B.Arrive(0); Is(TEXT("Hospitality"), T.Hp(2), 151); T.B.Mon(0).Ability = Find(D.Abilities, TEXT("Costar")); T.B.Stage[2][ATTACK] = 2; T.B.Arrive(0); Is(TEXT("Costar"), T.B.Stage[0][ATTACK], 2); T.B.Mon(0).Ability = Find(D.Abilities, TEXT("Curious Medicine")); T.B.Arrive(0); Is(TEXT("Curious Medicine"), T.B.Stage[2][ATTACK], 0); }
	{ FTest T = Four(TEXT("Intimidate")); Is(TEXT("Intimidate on both"), T.B.Stage[1][ATTACK] * 100 + T.B.Stage[3][ATTACK] * 10 + T.B.Stage[2][ATTACK], -110); }
	{ FTest T = Four(); T.B.Mon(0).Now = T.B.Mon(2).Now = 50; T.Go(0, Move(TEXT("Life Dew"))); Is(TEXT("Life Dew"), T.Hp(0) * 1000 + T.Hp(2), 101101); T.Go(0, Move(TEXT("Heal Pulse")), 2); Is(TEXT("Heal Pulse on the partner"), T.Hp(2), 204); T.Go(0, Move(TEXT("Acupressure")), 2); int Sum = 0; for (int S : T.B.Stage[2]) Sum += S; Is(TEXT("Acupressure on the partner"), Sum, 2); }
	{ FTest T = Four(); T.Go(0, Move(TEXT("Flame Burst")), 1); Is(TEXT("Flame Burst"), T.Lost(1) > 0 && T.Lost(3) == 12 && !T.Lost(2), 1); T.Go(0, Move(TEXT("Perish Song"))); Is(TEXT("Perish Song"), T.B.Vol[0].Perish + T.B.Vol[1].Perish + T.B.Vol[2].Perish + T.B.Vol[3].Perish, 16); }
	{ FTest T = Four(); T.B.Stage[1][ATTACK] = T.B.Stage[2][ATTACK] = 2; T.Go(3, Move(TEXT("Haze"))); Is(TEXT("Haze"), T.B.Stage[1][ATTACK] + T.B.Stage[2][ATTACK], 0); T.Go(0, Move(TEXT("Leech Seed")), 3); T.B.Mon(0).Now = 100; T.B.After(); Is(TEXT("Leech Seed feeds the one that sowed"), T.Lost(3) == 25 && T.Hp(0) == 125 && T.Hp(2) == 207, 1); }
	{ FTest T = Four(); T.B.Queue = { 1, 2, 3 }; T.Go(0, Move(TEXT("After You")), 3); Is(TEXT("After You"), T.B.Queue[0], 3); T.Go(0, Move(TEXT("Quash")), 3); Is(TEXT("Quash"), T.B.Queue.Last(), 3); }
	const struct { const TCHAR* A; const TCHAR* B; int Side; ESide What; } Pledges[] = { { TEXT("Water Pledge"), TEXT("Fire Pledge"), 0, Rainbow }, { TEXT("Grass Pledge"), TEXT("Fire Pledge"), 1, FireSea }, { TEXT("Water Pledge"), TEXT("Grass Pledge"), 1, Swamp } };
	for (const auto& X : Pledges)
	{
		FTest T(D, One(TEXT(""), { X.A }), One(TEXT(""), { X.B }), Mew, Mew); T.B.Turn({ FO::Move, 0, 1 }, { FO::Move, 0, 1 }); Is(*FString::Printf(TEXT("%s and %s"), X.A, X.B), T.B.Sides[X.Side].Time[X.What] * 10 + (T.Lost(1) > 60) + (T.Lost(3) == (X.What == FireSea ? 25 : 0)), 32);
	}
	{ FTest T(D, One(TEXT(""), { TEXT("Round") }), One(TEXT(""), { TEXT("Round") }), Mew, Mew); T.B.Turn({ FO::Move, 0, 1 }, { FO::Move, 0, 3 }); Is(TEXT("Round is louder together"), FMath::Max(T.Lost(1), T.Lost(3)) * 10 > FMath::Min(T.Lost(1), T.Lost(3)) * 16, 1); }
	{ FTest T(D, One(TEXT(""), { TEXT("Ally Switch"), TEXT("Splash") }), One(TEXT("Pressure")), One(TEXT(""), { TEXT("Tackle") }), Mew); T.B.Turn({ FO::Move, 0 }, { FO::Move, 0 }); Is(TEXT("Ally Switch"), T.B.Active * 10 + T.B.Active2, 10); Is(TEXT("each keeps what it is"), T.B.Has(0, TEXT("Pressure")) && T.B.Key(2) == 0, 1); }
	// ---- a turn, falling and coming ----
	{ FTest T = Four(); T.B.Turn({ FO::Change, 2 }, { FO::Move, 0 }); Is(TEXT("one changes, the other moves"), T.B.Active * 10 + T.B.Active2 + (T.P[1].Moves[0].PP == D.Moves[150].PP - 1) * 100, 121); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""), { TEXT("U-turn") }), Mew, Mew); T.B.Turn({ FO::Move, 0 }, { FO::Move, 0, 3 }); Is(TEXT("U-turn asks for its own place"), T.B.bMustSwitch * 10 + T.B.Asks, 12); T.B.Switch(2); Is(TEXT("and goes on"), !T.B.bMustSwitch && T.B.Active2 == 2 && T.B.End == EEnd::No, 1); }
	{
		FTest T = Four(); T.P[0].Now = T.P[1].Now = 1; T.B.Ill(0, EStatus::Burned); T.B.Ill(2, EStatus::Burned); T.B.Turn({ FO::Move, 0 }, { FO::Move, 0 }); Is(TEXT("both fell, one is left"), T.B.bMustSwitch * 10 + T.B.Asks, 10); T.B.Switch(2);
		Is(TEXT("it goes on with one"), !T.B.bMustSwitch && T.B.End == EEnd::No && T.B.Down(2) && T.B.Asked(0) && !T.B.Asked(2), 1); T.B.Turn({ FO::Move, 0 }, {}); T.B.Hurt(0, 207); T.B.Fallen(); T.B.SettleTwo(); Is(TEXT("lost"), (int)T.B.End, (int)EEnd::Lost);
	}
	{
		FMon Low = One(TEXT(""), { TEXT("Swift") }); FTest T(D, Low, Low, Mew, Mew); T.B.Wild.Now = 1; T.B.Wild2.Now = 207; T.B.Throw(1); const bool bShut = T.B.End == EEnd::No; T.B.Turn({ FO::Move, 0 }, { FO::Move, 0 }); Is(TEXT("both that met it get Exp."), T.P[0].Exp > Low.Exp && T.P[1].Exp == T.P[0].Exp && T.P[2].Exp == Low.Exp, 1);
		Is(TEXT("a Ball only at one alone"), bShut && T.B.Lone() && T.B.End == EEnd::No, 1); T.B.Turn({ FO::Ball, 1 }, { FO::Move, 0 }); Is(TEXT("caught the one on the right"), T.B.End == EEnd::Caught && T.B.Wild.Now > 0, 1);
	}
	{ int Away = 0; FMon Fast = Mew; Fast.EV[SPEED] = 0; FTest T(D, Mew, Mew, Fast, Fast); T.B.Run(); Away = T.B.End == EEnd::Away; Is(TEXT("running from two"), Away, 1); }
	{ FTest T = Four(); T.P[2].Now = 100; const bool bBoth = !T.B.Helps(17, 0) && T.B.Helps(17, 2); T.B.Turn({ FO::Good, 17, 2 }, { FO::Move, 0 }); Is(TEXT("an item and a move"), bBoth && T.P[2].Now == 120 && T.P[1].Moves[0].PP == D.Moves[150].PP - 1, 1); }
	{ FTest T = Four(TEXT(""), TEXT(""), TEXT("Shadow Tag")); T.B.Turn({ FO::Flee }, {}); Is(TEXT("a trapper keeps both"), T.B.End == EEnd::No && T.B.Shows.Num() == 1 && T.B.Stays(2).Num(), 1); }
	{ TArray<FMon> P = { Mew, Mew }; FBattle B(D, P, FTwo{ {}, {}, 175 }, 5); Is(TEXT("Lia & Lily bring two at once"), B.Others.Num() == 2 && !B.Down(1) && !B.Down(3) && D.Trainers[175].bTwo, 1); B.Wild.Now = B.Wild2.Now = 0; B.Fallen(); B.SettleTwo(); Is(TEXT("and then two more"), !B.Others.Num() && !B.Down(1) && !B.Down(3), 1); B.Wild.Now = B.Wild2.Now = 0; B.Fallen(); B.SettleTwo(); Is(TEXT("beaten"), (int)B.End, (int)EEnd::Won); }

	// ---- things that are held ----
	{ FTest T = Four(); T.P[0].Item = Find(D.Items, TEXT("Life Orb")); T.Go(0, Swift); Is(TEXT("Life Orb costs once for two hits"), T.Lost(0), 20); T.P[0].Item = Find(D.Items, TEXT("Normal Gem")); const int A = T.Blow(0, 3, Swift, 100); T.B.Wild.Now = T.B.Wild2.Now = 207; T.B.Luck.Initialize(4); T.Go(0, Swift); const int Two = T.Lost(1) + T.Lost(3); T.B.Wild.Now = T.B.Wild2.Now = 207; T.B.Luck.Initialize(4); T.Go(0, Swift); Is(TEXT("a Gem lifts both hits"), A > 0 && Two * 10 > (T.Lost(1) + T.Lost(3)) * 13, 1); }
	{ FTest T = Four(); T.B.Mon(2).Item = T.B.Mon(3).Item = Find(D.Items, TEXT("Leftovers")); T.B.Mon(2).Now = T.B.Mon(3).Now = T.B.Mon(0).Now = 100; T.B.After(); Is(TEXT("Leftovers for each that holds them"), T.Hp(0) == 100 && T.Hp(2) == 112 && T.Hp(3) == 112, 1); }
	{ FTest T = Four(); T.B.Mon(3).Item = Find(D.Items, TEXT("Rocky Helmet")); T.Go(2, Tackle, 3); Is(TEXT("Rocky Helmet hurts the one that touched"), T.Lost(2) * 100 + T.Lost(0), 3400); T.B.Mon(2).Item = Find(D.Items, TEXT("Lagging Tail")); T.B.Pending[2] = Tackle; Is(TEXT("Lagging Tail"), T.B.Hurry(2), -2); }

	// any Pokemon with any Ability, moves and thing, in each kind of pair
	FRandomStream Luck(3); TArray<int> Kinds, Moves; for (int i = 1; i < D.Kinds.Num(); i++) if (D.Kinds[i].Stats[0] && !D.Kinds[i].Name.IsEmpty() && D.Kinds[i].Learns.Num()) Kinds.Add(i); for (int i = 1; i < D.Moves.Num(); i++) if (!D.Moves[i].Name.StartsWith(TEXT("-")) && !D.Moves[i].Name.IsEmpty()) Moves.Add(i);
	const int Things[] = { 0, 0, 155, 156, 269, 275, 282, 284, 295, 296, 816, 214, 217, 219, 220, 221, 230, 234, 253, 270, 272, 273, 277, 278, 279, 281, 287, 288, 297, 538, 540, 545, 546, 564, 813, 815, 822 }; int Rounds = 0, Turned = 0, Ends[5] = {};
	const auto Odd = [&] { FMon M = D.Make(Kinds[Luck.RandHelper(Kinds.Num())], Luck.RandRange(20, 60), Luck); do M.Ability = Luck.RandHelper(D.Abilities.Num()); while (D.Abilities[M.Ability].StartsWith(TEXT("-"))); M.Item = Things[Luck.RandHelper(UE_ARRAY_COUNT(Things))]; M.Moves.Reset(); while (M.Moves.Num() < 4) M.Moves.Add({ Moves[Luck.RandHelper(Moves.Num())], 0 }); D.Heal(M); return M; };
	for (; Rounds < 4000 && !Bad; Rounds++)
	{
		TArray<FMon> P; for (int i = Luck.RandRange(1, 4); i > 0; i--) P.Add(Odd()); FTwo Two{ Odd(), Odd() }; const int Kind = Rounds % 4; if (Kind) { Two.Trainer = 175; Two.Trainer2 = Kind > 1 ? 180 : 0; Two.Partner = Kind > 2 ? 181 : 0; }
		FBattle B(D, P, Two, Rounds, ECombatWeather(Luck.RandHelper(5))); if (Kind) for (TArray<FMon>* Its : { &B.Others, &B.Others2, &B.Helpers }) for (FMon& M : *Its) { const int Tag = M.Tag; M = Odd(); M.Tag = Tag; } int Turn = 0;
		while (B.End == EEnd::No && ++Turn < 700)
		{
			const auto Free = [&](int Not) { TArray<int> R; for (int i = 0; i < P.Num(); i++) if (P[i].Now > 0 && i != B.Active && i != B.Active2 && i != Not) R.Add(i); return R.Num() ? R[Luck.RandHelper(R.Num())] : -1; };
			if (B.bMustSwitch) B.Switch(Free(-1));
			else
			{
				FO O[2]; for (int i : { 0, 1 }) if (const int W = i * 2; B.Asked(W))
				{
					const int To = Free(O[0].What == FO::Change ? O[0].A : -1); if (To >= 0 && Luck.RandHelper(8) == 0) { O[i] = { FO::Change, To }; continue; } if (!Kind && B.Lone() && Luck.RandHelper(8) == 0) { O[i] = { FO::Ball, 4 }; continue; }
					TArray<int> Can; for (int s = 0; s < B.Slots(W).Num(); s++) if (B.Slots(W)[s]->PP > 0 && !B.Barred(W, B.Slots(W)[s]->Move).Num()) Can.Add(s); O[i] = { FO::Move, Can.Num() ? Can[Luck.RandHelper(Can.Num())] : -1 };
					const auto At = B.Targets(W, O[i].A); if (At.Num()) O[i].B = At[Luck.RandHelper(At.Num())];
				}
				B.Turn(O[0], O[1]);
			}
			for (const FShow& S : B.Shows) for (const FString& Page : S.Pages) if (Page.IsEmpty() || Page.Contains(TEXT("{w")) || Page.Contains(TEXT("not made yet"))) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: message %s"), *Page); }
			for (int W : { 0, 1, 2, 3 }) if (const FMon& M = B.Mon(W); M.Index && (M.Now < 0 || M.Now > D.Most(M))) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: %d of %d HP"), M.Now, D.Most(M)); }
			if (B.Active == B.Active2) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: one in two places")); }
			if (Bad) { for (const FShow& S : B.Shows) for (const FString& Page : S.Pages) UE_LOG(LogBattleDouble, Error, TEXT("  %s"), *Page.Replace(TEXT("\n"), TEXT(" "))); break; }
		}
		Turned += Turn; Ends[(int)B.End]++; if (B.End == EEnd::No && !Bad) { Bad++; UE_LOG(LogBattleDouble, Error, TEXT("check: battle %d has no end"), Rounds); }
	}
	UE_LOG(LogBattleDouble, Display, TEXT("two against two: %d checks, %d wrong; %d battles with anything, %d turns: won %d, lost %d, away %d, caught %d"), Done, Bad, Rounds, Turned, Ends[1], Ends[2], Ends[3], Ends[4]); return Bad;
}
