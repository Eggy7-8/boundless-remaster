// Checks of the field, the Abilities and the moves on them, with fixed numbers: Mew against Mew at level 50, with 207 HP, 167 Attack, 136 Defense and 152 of the rest
#include "Battle.h"
#include "BattleEffects.h"

DEFINE_LOG_CATEGORY_STATIC(LogBattleField, Log, All);

int FBattle::CheckField(const FDex& D, const FMon& Plain)
{
	int Bad = 0, Done = 0; const auto Is = [&](const TCHAR* What, int Got, int Want) { Done++; if (Got != Want) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check %s: %d, not %d"), What, Got, Want); } };
	const auto In = [&](const TCHAR* What, int Got, int Low, int High) { Done++; if (Got < Low || Got > High) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check %s: %d, not %d to %d"), What, Got, Low, High); } }; // of what is drawn by lot
	const auto Gift = [&](const TCHAR* Name) { if (!*Name) return 0; const int A = D.Abilities.IndexOfByKey(Name); if (A < 0) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check: no Ability %s"), Name); } return FMath::Max(0, A); };
	const auto Move = [&](const TCHAR* Name) { const int N = D.Moves.IndexOfByPredicate([&](const FMove& V) { return V.Name == Name; }); if (N < 0) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check: no move %s"), Name); } return FMath::Max(0, N); };
	const auto One = [&](const TCHAR* Name, int Holding = 0) { FMon M = Plain; M.Ability = Gift(Name); M.Item = Holding; M.Moves = { { 150, 40 }, { 33, 35 } }; D.Heal(M); return M; };
	struct FTest // two of the player's with the first Ability, against one
	{
		TArray<FMon> P; FBattle B; FTest(const FDex& D, const FMon& Mine, const FMon& Its, int Seed = 7, ECombatWeather W = ECombatWeather::Clear) : P{ Mine, Mine }, B(D, P, Its, Seed, W) { B.Begin(); }
		int Hp(int Who) { return B.Mon(Who).Now; }
	};
	{
		FMon Target = One(TEXT("Volt Absorb")); Target.Now -= 30;
		FTest T(D, Target, One(TEXT("")));
		T.B.Trainer = 180;
		const int Electric = Move(TEXT("Thunderbolt")), PlainHit = Move(TEXT("Tackle")), Burn = Move(TEXT("Will-O-Wisp"));
		T.B.Wild.Moves = { { Electric, 1 }, { PlainHit, 1 } };
		const int BeforeHp = T.Hp(0), BeforeShows = T.B.Shows.Num();
		Is(TEXT("trainer avoids an absorbing ability"), T.B.Picks(), 1);
		Is(TEXT("AI preview produces no healing"), T.Hp(0), BeforeHp);
		Is(TEXT("AI preview produces no messages"), T.B.Shows.Num(), BeforeShows);
		T.B.Vol[1].Ability = Gift(TEXT("Mold Breaker"));
		Is(TEXT("ability bypass keeps the move eligible"), T.B.Worth(Electric) >= 0, true);
		T.B.Vol[0].Types[0] = T.B.Vol[0].Types[1] = D.Types.IndexOfByKey(TEXT("Ground"));
		Is(TEXT("trainer avoids type immunity even with bypass"), T.B.Picks(), 1);
		T.B.Vol[0].Types[0] = T.B.Vol[0].Types[1] = D.Types.IndexOfByKey(TEXT("Fire"));
		T.B.Wild.Moves[0].Move = Burn;
		Is(TEXT("trainer avoids a status the target cannot receive"), T.B.Picks(), 1);
		T.B.Wild.Moves[1].PP = 0;
		Is(TEXT("trainer can spend PP when all moves are blocked"), T.B.Picks(), 0);
		T.B.Wild.Moves[0].Move = Move(TEXT("Yawn"));
		Is(TEXT("delayed status remains eligible"), T.B.Worth(T.B.Wild.Moves[0].Move) >= 0, true);
		T.B.Vol[0].Drowsy = 1;
		Is(TEXT("trainer avoids reapplying delayed status"), T.B.Worth(T.B.Wild.Moves[0].Move) < 0, true);
	}
	{
		const auto Berry = [&](const TCHAR* Name) { return D.Items.IndexOfByKey(Name); };
		const int Hp = Berry(TEXT("Oran Berry")), Cure = Berry(TEXT("Pecha Berry")), PP = Berry(TEXT("Leppa Berry")), Clear = Berry(TEXT("Persim Berry"));
		Is(TEXT("recovery items are present"), Hp > 0 && Cure > 0 && PP > 0 && Clear > 0, true);
		FTest T(D, One(TEXT("")), One(TEXT("")));
		FMon& M = T.B.Mon(0);
		M.Item = Hp; M.Now = 120; T.B.Eat(0);
		Is(TEXT("held HP recovery waits for low HP"), M.Item, Hp);
		M.Now = 100; T.B.Eat(0);
		Is(TEXT("held HP recovery amount"), M.Now, 110);
		Is(TEXT("held HP item spent once"), M.Item, 0);
		M.Item = Cure; T.B.Ill(0, EStatus::Poisoned); T.B.Toxic.Add(T.B.Key(0)); T.B.Vol[0].Toxic = 2;
		T.B.Eat(0);
		Is(TEXT("held status recovery clears the toxic counter"), M.Status == EStatus::Well && !T.B.Toxic.Contains(T.B.Key(0)) && T.B.Vol[0].Toxic == 0, true);
		M.Item = PP; M.Moves[1].PP = 1; T.B.Eat(0);
		Is(TEXT("held PP recovery waits for depletion"), M.Item, PP);
		M.Moves[1].PP = 0; T.B.Eat(0);
		Is(TEXT("held PP restored"), M.Moves[1].PP, 10);
		Is(TEXT("held PP item spent once"), M.Item, 0);

		T.B.Wild.Ability = Gift(TEXT("Unnerve")); M.Item = Clear; T.B.Vol[0].Confused = 3;
		T.B.Eat(0);
		Is(TEXT("item suppression keeps the held item and confusion"), M.Item == Clear && T.B.Vol[0].Confused == 3, true);
		T.B.Wild.Ability = 0; T.B.Eat(0);
		Is(TEXT("held confusion recovery"), M.Item == 0 && T.B.Vol[0].Confused == 0, true);

		FMon Bag = One(TEXT("")); Bag.Now = 190;
		Is(TEXT("Bag HP recovery uses the same amount"), !D.Use(Hp, Bag).IsEmpty() && Bag.Now == 200, true);
		Bag.Status = EStatus::Poisoned;
		Is(TEXT("Bag status recovery"), !D.Use(Cure, Bag).IsEmpty() && Bag.Status == EStatus::Well, true);
		Bag.Moves[1].PP = 30;
		Is(TEXT("Bag PP recovery caps at the move maximum"), !D.Use(PP, Bag).IsEmpty() && Bag.Moves[1].PP == 35, true);
	}
	const auto Hits = [&](FBattle& B, int Who, int N, bool bCritical)
	{
		TGuardValue<int> Moving(B.Mover, Who); TGuardValue<bool> Piercing(B.bPierces, B.Has(Who, TEXT("Mold Breaker"))); const FMove V = B.Shaped(Who, N); const int P = B.Power(Who, V), E = B.HitType(Who, V);
		return E ? B.Blow(Who, V, FMath::Max(1, Scale(P, B.Might(Who, V, P))), bCritical, 0, E) : 0;
	};
	// b, h, B, P, N, n: burned; at a third; the other one burned, poisoned, under half, just not full; R, L: it has a screen; c: critical; l: moves last
	const struct { const TCHAR* Mine; const TCHAR* Its; const TCHAR* Move; ECombatWeather W; const TCHAR* How; int Want; } Sums[] = {
		{ TEXT(""), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 23 },
		{ TEXT(""), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Sun, TEXT(""), 61 },
		{ TEXT(""), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Rain, TEXT(""), 20 },
		{ TEXT(""), TEXT(""), TEXT("Water Gun"), ECombatWeather::Rain, TEXT(""), 28 },
		{ TEXT(""), TEXT(""), TEXT("Water Gun"), ECombatWeather::Sun, TEXT(""), 9 },
		{ TEXT("Cloud Nine"), TEXT(""), TEXT("Water Gun"), ECombatWeather::Rain, TEXT(""), 19 },
		{ TEXT(""), TEXT(""), TEXT("SolarBeam"), ECombatWeather::Rain, TEXT(""), 28 },
		{ TEXT(""), TEXT(""), TEXT("SolarBeam"), ECombatWeather::Sun, TEXT(""), 54 },
		{ TEXT(""), TEXT(""), TEXT("Weather Ball"), ECombatWeather::Sun, TEXT(""), 69 },
		{ TEXT(""), TEXT(""), TEXT("Weather Ball"), ECombatWeather::Sand, TEXT(""), 46 },
		{ TEXT("Sand Force"), TEXT(""), TEXT("Rock Slide"), ECombatWeather::Sand, TEXT(""), 54 },
		{ TEXT("Solar Power"), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Sun, TEXT(""), 91 },
		{ TEXT("Technician"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 34 },
		{ TEXT("Technician"), TEXT(""), TEXT("Body Slam"), ECombatWeather::Clear, TEXT(""), 47 },
		{ TEXT("Iron Fist"), TEXT(""), TEXT("DynamicPunch"), ECombatWeather::Clear, TEXT(""), 33 },
		{ TEXT("Tough Claws"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 30 },
		{ TEXT("Strong Jaw"), TEXT(""), TEXT("Bite"), ECombatWeather::Clear, TEXT(""), 100 },
		{ TEXT("Sharpness"), TEXT(""), TEXT("X-Scissor"), ECombatWeather::Clear, TEXT(""), 132 },
		{ TEXT("Reckless"), TEXT(""), TEXT("Double-Edge"), ECombatWeather::Clear, TEXT(""), 79 },
		{ TEXT("Sheer Force"), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT(""), 53 },
		{ TEXT("Sheer Force"), TEXT(""), TEXT("Water Gun"), ECombatWeather::Clear, TEXT(""), 19 },
		{ TEXT("Galvanize"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 27 },
		{ TEXT("Analytic"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("l"), 30 },
		{ TEXT(""), TEXT("Heatproof"), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT(""), 21 },
		{ TEXT(""), TEXT("Dry Skin"), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT(""), 51 },
		{ TEXT("Punk Rock"), TEXT(""), TEXT("Hyper Voice"), ECombatWeather::Clear, TEXT(""), 53 },
		{ TEXT("Huge Power"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 45 },
		{ TEXT("Hustle"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 34 },
		{ TEXT("Guts"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("b"), 34 },
		{ TEXT(""), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("b"), 11 },
		{ TEXT(""), TEXT(""), TEXT("Facade"), ECombatWeather::Clear, TEXT("b"), 77 },
		{ TEXT("Blaze"), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT("h"), 61 },
		{ TEXT("Blaze"), TEXT(""), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT(""), 41 },
		{ TEXT("Defeatist"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("h"), 12 },
		{ TEXT("Steelworker"), TEXT(""), TEXT("Metal Claw"), ECombatWeather::Clear, TEXT(""), 42 },
		{ TEXT("Transistor"), TEXT(""), TEXT("Thunderbolt"), ECombatWeather::Clear, TEXT(""), 53 },
		{ TEXT(""), TEXT("Thick Fat"), TEXT("Ice Beam"), ECombatWeather::Clear, TEXT(""), 21 },
		{ TEXT("Water Bubble"), TEXT(""), TEXT("Water Gun"), ECombatWeather::Clear, TEXT(""), 37 },
		{ TEXT("Adaptability"), TEXT(""), TEXT("Psychic"), ECombatWeather::Clear, TEXT(""), 41 },
		{ TEXT(""), TEXT(""), TEXT("Psychic"), ECombatWeather::Clear, TEXT(""), 30 },
		{ TEXT(""), TEXT("Marvel Scale"), TEXT("Tackle"), ECombatWeather::Clear, TEXT("B"), 16 },
		{ TEXT(""), TEXT("Fur Coat"), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 12 },
		{ TEXT("Mold Breaker"), TEXT("Fur Coat"), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 23 },
		{ TEXT(""), TEXT("Multiscale"), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 11 },
		{ TEXT(""), TEXT("Multiscale"), TEXT("Tackle"), ECombatWeather::Clear, TEXT("n"), 23 },
		{ TEXT(""), TEXT("Filter"), TEXT("Bite"), ECombatWeather::Clear, TEXT(""), 51 },
		{ TEXT("Tinted Lens"), TEXT(""), TEXT("Psychic"), ECombatWeather::Clear, TEXT(""), 60 },
		{ TEXT("Neuroforce"), TEXT(""), TEXT("Bite"), ECombatWeather::Clear, TEXT(""), 85 },
		{ TEXT(""), TEXT("Ice Scales"), TEXT("Ice Beam"), ECombatWeather::Clear, TEXT(""), 20 },
		{ TEXT(""), TEXT("Fluffy"), TEXT("Tackle"), ECombatWeather::Clear, TEXT(""), 11 },
		{ TEXT(""), TEXT("Fluffy"), TEXT("Flamethrower"), ECombatWeather::Clear, TEXT(""), 82 },
		{ TEXT(""), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("R"), 11 },
		{ TEXT(""), TEXT(""), TEXT("Water Gun"), ECombatWeather::Clear, TEXT("R"), 19 },
		{ TEXT(""), TEXT(""), TEXT("Water Gun"), ECombatWeather::Clear, TEXT("L"), 9 },
		{ TEXT(""), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("Rc"), 34 },
		{ TEXT("Infiltrator"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("R"), 23 },
		{ TEXT("Sniper"), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("c"), 51 },
		{ TEXT(""), TEXT(""), TEXT("Tackle"), ECombatWeather::Clear, TEXT("c"), 34 },
		{ TEXT(""), TEXT(""), TEXT("Acrobatics"), ECombatWeather::Clear, TEXT(""), 61 },
		{ TEXT(""), TEXT(""), TEXT("Hex"), ECombatWeather::Clear, TEXT("B"), 118 },
		{ TEXT(""), TEXT(""), TEXT("Venoshock"), ECombatWeather::Clear, TEXT("P"), 59 },
		{ TEXT(""), TEXT(""), TEXT("Brine"), ECombatWeather::Clear, TEXT("N"), 59 },
		{ TEXT(""), TEXT(""), TEXT("Psyshock"), ECombatWeather::Clear, TEXT(""), 30 },
		{ TEXT(""), TEXT(""), TEXT("Body Press"), ECombatWeather::Clear, TEXT(""), 18 },
		{ TEXT(""), TEXT(""), TEXT("Foul Play"), ECombatWeather::Clear, TEXT(""), 106 },
		{ TEXT(""), TEXT(""), TEXT("Freeze-Dry"), ECombatWeather::Clear, TEXT(""), 32 },
		{ TEXT(""), TEXT(""), TEXT("Gyro Ball"), ECombatWeather::Clear, TEXT(""), 16 },
		{ TEXT(""), TEXT(""), TEXT("Eruption"), ECombatWeather::Clear, TEXT(""), 68 },
		{ TEXT(""), TEXT(""), TEXT("Eruption"), ECombatWeather::Clear, TEXT("h"), 23 },
		{ TEXT(""), TEXT(""), TEXT("Stored Power"), ECombatWeather::Clear, TEXT(""), 7 },
		{ TEXT(""), TEXT(""), TEXT("Hidden Power"), ECombatWeather::Clear, TEXT(""), 56 },
		{ TEXT(""), TEXT(""), TEXT("Low Kick"), ECombatWeather::Clear, TEXT(""), 6 },
	};
	for (const auto& S : Sums)
	{
		FTest T(D, One(S.Mine), One(S.Its)); FBattle& B = T.B; B.Sky = S.W; B.SkyTurns = 5; B.Pending[1] = 33; const FString How = S.How; const auto Got = [&](const TCHAR* C) { return How.Contains(C, ESearchCase::CaseSensitive); };
		if (Got(TEXT("b"))) B.Mon(0).Status = EStatus::Burned; if (Got(TEXT("h"))) B.Mon(0).Now = 68; if (Got(TEXT("B"))) B.Wild.Status = EStatus::Burned; if (Got(TEXT("P"))) B.Wild.Status = EStatus::Poisoned; if (Got(TEXT("N"))) B.Wild.Now = 100; if (Got(TEXT("n"))) B.Wild.Now = 206;
		if (Got(TEXT("R"))) B.Sides[1].Time[Reflect] = 5; if (Got(TEXT("L"))) B.Sides[1].Time[LightScreen] = 5; if (Got(TEXT("l"))) B.Pending[1] = 0;
		Is(*FString::Printf(TEXT("damage of %s %s on %s, %s"), S.Mine, S.Move, S.Its, S.How), Hits(B, 0, Move(S.Move), Got(TEXT("c"))), S.Want);
	}

	const auto After = [](FBattle& B, int N) { for (int i = 0; i < N; i++) B.After(); };
	using W = ECombatWeather; const auto Sky = [](FBattle& B, W What) { B.Sky = What; B.SkyTurns = 99; };
	// weather
	{ FTest T(D, One(TEXT("Drizzle")), One(TEXT(""))); Is(TEXT("Drizzle"), (int)T.B.Sky * 10 + T.B.SkyTurns, 25); After(T.B, 4); Is(TEXT("rain after four turns"), (int)T.B.Sky, 2); After(T.B, 1); Is(TEXT("rain after five"), (int)T.B.Sky, 0); }
	{ FTest T(D, One(TEXT("Sand Stream"), 283), One(TEXT(""))); Is(TEXT("Smooth Rock"), T.B.SkyTurns, 8); Is(TEXT("no sandstorm damage yet"), T.Hp(1), 207); After(T.B, 1); Is(TEXT("sandstorm hurts"), T.Hp(1), 195); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Overcoat")), 7, W::Hail); After(T.B, 9); Is(TEXT("the place's own hail stays"), (int)T.B.Sky, 4); Is(TEXT("hail hurts nine times"), T.Hp(0), 99); Is(TEXT("Overcoat"), T.Hp(1), 207); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(0, Move(TEXT("Rain Dance"))); Is(TEXT("Rain Dance"), (int)T.B.Sky, 2); T.B.Execute(1, Move(TEXT("Rain Dance"))); Is(TEXT("Rain Dance in rain"), T.B.Shows.Last().Pages == D.Said[TEXT("failed")], 1); }
	{ FTest T(D, One(TEXT("Cloud Nine")), One(TEXT(""))); Sky(T.B, W::Sand); Is(TEXT("Cloud Nine"), (int)T.B.Weather(), 0); After(T.B, 1); Is(TEXT("no sandstorm under Cloud Nine"), T.Hp(1), 207); }
	const struct { const TCHAR* Name; W What; int Want; } Turns[] = { { TEXT("Rain Dish"), W::Rain, 112 }, { TEXT("Ice Body"), W::Hail, 112 }, { TEXT("Dry Skin"), W::Rain, 125 }, { TEXT("Dry Skin"), W::Sun, 75 }, { TEXT("Solar Power"), W::Sun, 75 }, { TEXT("Sand Veil"), W::Sand, 100 }, { TEXT("Magic Guard"), W::Hail, 100 }, { TEXT(""), W::Sand, 88 } };
	for (const auto& S : Turns) { FTest T(D, One(S.Name), One(TEXT(""))); Sky(T.B, S.What); T.B.Mon(0).Now = 100; After(T.B, 1); Is(*FString::Printf(TEXT("a turn of %s"), S.Name), T.Hp(0), S.Want); }
	{ FTest T(D, One(TEXT("Hydration")), One(TEXT(""))); Sky(T.B, W::Rain); T.B.Ill(0, EStatus::Burned); After(T.B, 1); Is(TEXT("Hydration"), (int)T.B.Mon(0).Status, 0); }
	for (const auto& S : { TPair<W, int>{ W::Sun, 139 }, { W::Clear, 104 }, { W::Rain, 53 } }) { FTest T(D, One(TEXT("")), One(TEXT(""))); Sky(T.B, S.Key); T.B.Mon(0).Now = 1; T.B.Execute(0, Move(TEXT("Moonlight"))); Is(TEXT("Moonlight"), T.Hp(0), S.Value); }
	{
		FTest T(D, One(TEXT("")), One(TEXT(""))); const auto Aims = [&](const TCHAR* N) { return T.B.Aim(0, D.Moves[Move(N)]); }; Is(TEXT("Thunder"), Aims(TEXT("Thunder")), 70); Sky(T.B, W::Rain); Is(TEXT("Thunder in rain"), Aims(TEXT("Thunder")), 101); Sky(T.B, W::Sun); Is(TEXT("Thunder in the sun"), Aims(TEXT("Thunder")), 50); Sky(T.B, W::Hail); Is(TEXT("Blizzard in hail"), Aims(TEXT("Blizzard")), 101);
		T.B.Execute(0, 76); Is(TEXT("SolarBeam gathers"), T.B.Goes() && T.Hp(1) == 207, 1); T.B.Use(0, -1); Is(TEXT("SolarBeam fires"), !T.B.Goes() && T.Hp(1) < 207, 1); T.B.Wild.Now = 207; Sky(T.B, W::Sun); T.B.Execute(0, 76); Is(TEXT("SolarBeam in the sun"), !T.B.Goes() && T.Hp(1) < 207, 1);
	}
	{ FTest T(D, One(TEXT("Hustle")), One(TEXT("Sand Veil"))); Is(TEXT("Hustle aims"), T.B.Aim(0, D.Moves[33]), 80); Sky(T.B, W::Sand); Is(TEXT("Sand Veil"), T.B.Aim(0, D.Moves[33]), 64); }
	{ FTest T(D, One(TEXT("Compoundeyes")), One(TEXT(""))); Is(TEXT("Compoundeyes"), T.B.Aim(0, D.Moves[Move(TEXT("Thunder"))]), 91); }
	// Speed and the order of a turn
	const struct { const TCHAR* Name; W What; EStatus S; int Want; } Paces[] = { { TEXT(""), W::Rain, EStatus::Well, 152 }, { TEXT("Swift Swim"), W::Rain, EStatus::Well, 304 }, { TEXT("Chlorophyll"), W::Sun, EStatus::Well, 304 }, { TEXT("Sand Rush"), W::Sand, EStatus::Well, 304 }, { TEXT("Slush Rush"), W::Hail, EStatus::Well, 304 }, { TEXT(""), W::Clear, EStatus::Paralyzed, 76 }, { TEXT("Quick Feet"), W::Clear, EStatus::Paralyzed, 228 }, { TEXT("Slow Start"), W::Clear, EStatus::Well, 76 } };
	for (const auto& S : Paces) { FTest T(D, One(S.Name), One(TEXT(""))); Sky(T.B, S.What); T.B.Mon(0).Status = S.S; Is(*FString::Printf(TEXT("Speed with %s"), S.Name), T.B.Pace(0), S.Want); }
	{ FTest T(D, One(TEXT("Slow Start")), One(TEXT(""))); After(T.B, 5); Is(TEXT("Slow Start ends"), T.B.Pace(0), 152); T.B.Execute(0, Move(TEXT("Tailwind"))); Is(TEXT("Tailwind"), T.B.Pace(0), 304); After(T.B, 4); Is(TEXT("Tailwind ends"), T.B.Pace(0), 152); }
	const struct { const TCHAR* Name; const TCHAR* Move; int Want; } Ranks[] = { { TEXT(""), TEXT("Quick Attack"), 10 }, { TEXT("Prankster"), TEXT("Growl"), 10 }, { TEXT("Prankster"), TEXT("Tackle"), 0 }, { TEXT("Gale Wings"), TEXT("Drill Peck"), 10 }, { TEXT("Triage"), TEXT("Absorb"), 30 }, { TEXT("Stall"), TEXT("Tackle"), -1 } };
	for (const auto& S : Ranks) { FTest T(D, One(S.Name), One(TEXT(""))); Is(*FString::Printf(TEXT("%s with %s"), S.Move, S.Name), T.B.Urgency(0, Move(S.Move)), S.Want); }
	// what lies on the ground
	for (int Layers = 1; Layers < 4; Layers++) { const int Want[] = { 0, 182, 173, 156 }; FTest T(D, One(TEXT("")), One(TEXT(""))); for (int i = 0; i < Layers; i++) T.B.Execute(1, 191); T.B.Clear(0); T.B.Arrive(0); Is(TEXT("Spikes"), T.Hp(0), Want[Layers]); if (Layers == 3) { T.B.Execute(1, 191); Is(TEXT("a fourth Spikes"), T.B.Shows.Last().Pages == D.Said[TEXT("failed")], 1); T.B.Execute(0, 229); Is(TEXT("Rapid Spin clears"), T.B.Sides[0].Spikes, 0); } }
	{ FTest T(D, One(TEXT("Levitate")), One(TEXT(""))); T.B.Execute(1, 191); T.B.Execute(1, 390); T.B.Execute(1, 564); T.B.Arrive(0); Is(TEXT("Levitate over the ground"), T.Hp(0) + (int)T.B.Mon(0).Status + T.B.Stage[0][SPEED], 207); T.B.Execute(1, 446); T.B.Arrive(0); Is(TEXT("Stealth Rock"), T.Hp(0), 182); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(1, 390); T.B.Execute(1, 390); T.B.Execute(1, 564); T.B.Arrive(0); Is(TEXT("Sticky Web"), T.B.Stage[0][SPEED], -1); After(T.B, 1); Is(TEXT("bad poison, first turn"), T.Hp(0), 195); After(T.B, 1); Is(TEXT("bad poison, second turn"), T.Hp(0), 170); T.B.Execute(1, 432); Is(TEXT("Defog clears the other side"), T.B.Sides[0].PoisonSpikes + T.B.Sides[0].bWeb, 0); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(1, 390); T.B.Sides[0].PoisonSpikes = 2; T.B.Switch(1); T.B.Shows.Reset(); const int Was = T.B.Vol[0].Toxic; T.B.Switch(0); T.B.Switch(1); Is(TEXT("bad poison starts anew after switching"), Was == 2 && T.B.Vol[0].Toxic == 2, 1); }
	// screens
	{ FTest T(D, One(TEXT("Infiltrator")), One(TEXT(""), 269)); T.B.Execute(1, 115); T.B.Execute(1, 113); Is(TEXT("Light Clay"), T.B.Sides[1].Time[Reflect] * 10 + T.B.Sides[1].Time[LightScreen], 88); T.B.Execute(0, 280); Is(TEXT("Brick Break"), T.B.Sides[1].Time[Reflect] + T.B.Sides[1].Time[LightScreen], 0); T.B.Execute(1, 115); After(T.B, 7); const int Left = T.B.Sides[1].Time[Reflect]; After(T.B, 1); Is(TEXT("Reflect lasts eight turns"), Left * 10 + T.B.Sides[1].Time[Reflect], 10); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(1, 219); T.B.Execute(1, 54); T.B.Execute(0, 147); T.B.Execute(0, 45); Is(TEXT("Safeguard and Mist"), (int)T.B.Wild.Status + T.B.Stage[1][ATTACK], 0); T.B.Stage[0][ATTACK] = 3; T.B.Execute(1, 114); Is(TEXT("Haze"), T.B.Stage[0][ATTACK], 0); }
	{ int Lucky = 0, Plainly = 0; for (int Seed = 0; Seed < 400; Seed++) { FTest T(D, One(TEXT("Super Luck")), One(TEXT("")), Seed); T.B.Execute(0, 33); Plainly += T.B.Shows.ContainsByPredicate([&](const FShow& S) { return S.Pages == D.Said[TEXT("critical")]; }); T.B.Shows.Reset(); T.B.Execute(1, 381); T.B.Execute(0, 33); Lucky += T.B.Shows.ContainsByPredicate([&](const FShow& S) { return S.Pages == D.Said[TEXT("critical")]; }); } In(TEXT("one critical hit in eight"), Plainly, 32, 68); Is(TEXT("Lucky Chant"), Lucky, 0); }
	// coming in
	const struct { const TCHAR* Mine; const TCHAR* Its; int Who, Stat, Want; } Comes[] = { { TEXT("Intimidate"), TEXT(""), 1, ATTACK, -1 }, { TEXT("Intimidate"), TEXT("Guard Dog"), 1, ATTACK, 1 }, { TEXT("Intimidate"), TEXT("Clear Body"), 1, ATTACK, 0 }, { TEXT("Intimidate"), TEXT("Hyper Cutter"), 1, ATTACK, 0 }, { TEXT("Intimidate"), TEXT("Contrary"), 1, ATTACK, 1 }, { TEXT("Intimidate"), TEXT("Simple"), 1, ATTACK, -2 },
		{ TEXT("Intimidate"), TEXT("Defiant"), 1, ATTACK, 1 }, { TEXT("Intimidate"), TEXT("Competitive"), 1, SPATTACK, 2 }, { TEXT("Intimidate"), TEXT("Mirror Armor"), 0, ATTACK, -1 }, { TEXT("Download"), TEXT(""), 0, ATTACK, 1 }, { TEXT("Dauntless Shield"), TEXT(""), 0, DEFENSE, 1 }, { TEXT("Supersweet Syrup"), TEXT(""), 1, EVASION, -1 }, { TEXT("Trace"), TEXT("Intimidate"), 1, ATTACK, -1 } };
	for (const auto& S : Comes) { FTest T(D, One(S.Mine), One(S.Its)); Is(*FString::Printf(TEXT("%s meets %s"), S.Mine, S.Its), T.B.Stage[S.Who][S.Stat], S.Want); }
	{ FTest T(D, One(TEXT("Intrepid Sword")), One(TEXT(""))); T.B.Clear(0); T.B.Arrive(0); Is(TEXT("Intrepid Sword works once"), T.B.Stage[0][ATTACK], 0); }
	{ FTest T(D, One(TEXT("Pressure")), One(TEXT(""))); T.B.Use(1, 1); Is(TEXT("Pressure"), T.B.Wild.Moves[1].PP, 33); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Shadow Tag"))); T.B.Switch(1); Is(TEXT("Shadow Tag"), T.B.Active, 0); T.B.Vol[0].Types[0] = T.B.Vol[0].Types[1] = 7; Is(TEXT("a Ghost is never held"), T.B.Trapped(0), 0); }
	{ FTest T(D, One(TEXT("Regenerator")), One(TEXT(""))); T.B.Mon(0).Now = 100; T.B.Switch(1); Is(TEXT("Regenerator"), T.P[0].Now, 169); }
	// what a hit sets off
	const struct { const TCHAR* Its; const TCHAR* Move; int Who, Stat, Want; } Sets[] = { { TEXT("Justified"), TEXT("Bite"), 1, ATTACK, 1 }, { TEXT("Rattled"), TEXT("Shadow Claw"), 1, SPEED, 1 }, { TEXT("Stamina"), TEXT("Tackle"), 1, DEFENSE, 1 }, { TEXT("Water Compaction"), TEXT("Water Gun"), 1, DEFENSE, 2 }, { TEXT("Steam Engine"), TEXT("Flamethrower"), 1, SPEED, 6 }, { TEXT("Weak Armor"), TEXT("Tackle"), 1, SPEED, 1 },
		{ TEXT("Weak Armor"), TEXT("Tackle"), 1, DEFENSE, -1 }, { TEXT("Weak Armor"), TEXT("Water Gun"), 1, SPEED, 0 }, { TEXT("Gooey"), TEXT("Tackle"), 0, SPEED, -1 }, { TEXT("Gooey"), TEXT("Water Gun"), 0, SPEED, 0 }, { TEXT("Cotton Down"), TEXT("Water Gun"), 0, SPEED, -1 }, { TEXT("Thermal Exchange"), TEXT("Flamethrower"), 1, ATTACK, 1 }, { TEXT("Boiler"), TEXT("Flamethrower"), 1, SPEED, 6 },
		{ TEXT("Lightningrod"), TEXT("Thunderbolt"), 1, SPATTACK, 1 }, { TEXT("Motor Drive"), TEXT("Thunder Wave"), 1, SPEED, 1 }, { TEXT("Sap Sipper"), TEXT("Grass Knot"), 1, ATTACK, 1 }, { TEXT("Well-Baked Body"), TEXT("Flamethrower"), 1, DEFENSE, 2 }, { TEXT("Wind Rider"), TEXT("Gust"), 1, ATTACK, 1 }, { TEXT("Magic Bounce"), TEXT("Growl"), 0, ATTACK, -1 }, { TEXT("Good as Gold"), TEXT("Growl"), 1, ATTACK, 0 }, { TEXT("Soundproof"), TEXT("Growl"), 1, ATTACK, 0 } };
	for (const auto& S : Sets) { FTest T(D, One(TEXT("")), One(S.Its)); T.B.Execute(0, Move(S.Move)); Is(*FString::Printf(TEXT("%s after %s, stat %d"), S.Its, S.Move, S.Stat), T.B.Stage[S.Who][S.Stat], S.Want); }
	const struct { const TCHAR* Mine; const TCHAR* Its; const TCHAR* Move; int Want; } Safe[] = { { TEXT(""), TEXT("Levitate"), TEXT("Earthquake"), 207 }, { TEXT(""), TEXT("Volt Absorb"), TEXT("Thunderbolt"), 207 }, { TEXT(""), TEXT("Flash Fire"), TEXT("Flamethrower"), 207 }, { TEXT(""), TEXT("Wonder Guard"), TEXT("Tackle"), 207 }, { TEXT(""), TEXT("Bulletproof"), TEXT("Shadow Ball"), 207 }, { TEXT(""), TEXT("Dazzling"), TEXT("Quick Attack"), 207 }, { TEXT(""), TEXT("Damp"), TEXT("Explosion"), 207 }, { TEXT(""), TEXT("Sturdy"), TEXT("Fissure"), 207 } };
	for (const auto& S : Safe) { FTest T(D, One(S.Mine), One(S.Its)); T.B.Execute(0, Move(S.Move)); Is(*FString::Printf(TEXT("%s against %s"), S.Its, S.Move), T.Hp(1), S.Want); }
	{ FTest T(D, One(TEXT("Mold Breaker")), One(TEXT("Levitate"))); T.B.Execute(0, 89); Is(TEXT("Mold Breaker"), T.Hp(1) < 207, 1); T.B.Wild.Now = 100; T.B.Wild.Ability = Gift(TEXT("Water Absorb")); T.B.Mon(0).Ability = 0; T.B.Execute(0, 55); Is(TEXT("Water Absorb heals a quarter"), T.Hp(1), 151); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Flash Fire"))); T.B.Execute(0, 53); Is(TEXT("Flash Fire strengthens"), Hits(T.B, 1, 53, false), 61); }
	{ FTest T(D, One(TEXT("Prankster")), One(TEXT(""))); T.B.Vol[1].Types[0] = 16; T.B.Execute(0, 45); Is(TEXT("Dark against Prankster"), T.B.Stage[1][ATTACK], 0); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Rough Skin"))); T.B.Execute(0, 33); Is(TEXT("Rough Skin"), T.Hp(0), 182); T.B.Execute(0, 55); Is(TEXT("Rough Skin without contact"), T.Hp(0), 182); T.B.Mon(0).Ability = Gift(TEXT("Long Reach")); T.B.Execute(0, 33); Is(TEXT("Long Reach"), T.Hp(0), 182); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Aftermath"))); T.B.Wild.Now = 1; T.B.Execute(0, 33); Is(TEXT("Aftermath"), T.Hp(0), 156); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Innards Out"))); T.B.Wild.Now = 9; T.B.Execute(0, 33); Is(TEXT("Innards Out"), T.Hp(0), 198); }
	{ FTest T(D, One(TEXT("Static")), One(TEXT("Mummy"))); T.B.Execute(0, 33); Is(TEXT("Mummy"), T.B.Has(0, TEXT("Mummy")), 1); }
	{ FTest T(D, One(TEXT("")), One(TEXT("Berserk"))); T.B.Wild.Now = 104; T.B.Execute(0, 33); Is(TEXT("Berserk"), T.B.Stage[1][SPATTACK], 1); T.B.Execute(0, 33); Is(TEXT("Berserk only on the way down"), T.B.Stage[1][SPATTACK], 1); }
	{
		int N[6] = {}; for (int Seed = 0; Seed < 400; Seed++)
		{
			{ FTest T(D, One(TEXT("")), One(TEXT("Static")), Seed); T.B.Execute(0, 33); N[0] += T.B.Mon(0).Status == EStatus::Paralyzed; } { FTest T(D, One(TEXT("Poison Touch")), One(TEXT("")), Seed); T.B.Execute(0, 33); N[1] += T.B.Wild.Status == EStatus::Poisoned; } { FTest T(D, One(TEXT("Shed Skin")), One(TEXT("")), Seed); T.B.Ill(0, EStatus::Paralyzed); After(T.B, 1); N[2] += T.B.Mon(0).Status == EStatus::Well; }
			{ FTest T(D, One(TEXT("Serene Grace")), One(TEXT("")), Seed); T.B.Execute(0, 85); N[3] += T.B.Wild.Status == EStatus::Paralyzed; } { FTest T(D, One(TEXT("Skill Link")), One(TEXT("")), Seed); T.B.Execute(0, 331); T.B.Mon(0).Ability = 0; int Many = 0; for (const FShow& S : T.B.Shows) Many += S.What == EShow::Hit; N[4] += Many == 5; } { FTest T(D, One(TEXT("Sheer Force")), One(TEXT("")), Seed); T.B.Execute(0, 85); N[5] += T.B.Wild.Status != EStatus::Well; }
		}
		In(TEXT("Static, 30 of 100"), N[0], 92, 148); In(TEXT("Poison Touch, 30 of 100"), N[1], 92, 148); In(TEXT("Shed Skin, 33 of 100"), N[2], 104, 160); In(TEXT("Serene Grace, 20 of 100"), N[3], 56, 104); Is(TEXT("Skill Link"), N[4], 400); Is(TEXT("Sheer Force has no added effect"), N[5], 0);
	}
	// conditions
	const struct { const TCHAR* Name; EStatus S; W What; int Want; } Ills[] = { { TEXT(""), EStatus::Burned, W::Clear, 4 }, { TEXT("Limber"), EStatus::Paralyzed, W::Clear, 0 }, { TEXT("Immunity"), EStatus::Poisoned, W::Clear, 0 }, { TEXT("Insomnia"), EStatus::Asleep, W::Clear, 0 }, { TEXT("Water Veil"), EStatus::Burned, W::Clear, 0 }, { TEXT("Magma Armor"), EStatus::Frozen, W::Clear, 0 }, { TEXT("Leaf Guard"), EStatus::Burned, W::Sun, 0 }, { TEXT("Leaf Guard"), EStatus::Burned, W::Rain, 4 }, { TEXT(""), EStatus::Frozen, W::Sun, 0 }, { TEXT("Purifying Salt"), EStatus::Poisoned, W::Clear, 0 }, { TEXT("Comatose"), EStatus::Asleep, W::Clear, 0 } };
	for (const auto& S : Ills) { FTest T(D, One(S.Name), One(TEXT(""))); Sky(T.B, S.What); T.B.Afflict(0, (int)S.S, 1); Is(*FString::Printf(TEXT("status %d with %s"), (int)S.S, S.Name), (int)T.B.Mon(0).Status, S.Want); }
	{ FTest T(D, One(TEXT("Corrosion")), One(TEXT("Synchronize"))); T.B.Vol[1].Types[0] = T.B.Vol[0].Types[0] = 12; T.B.Afflict(1, (int)EStatus::Paralyzed, 0); Is(TEXT("Electric is never paralyzed"), (int)T.B.Wild.Status, 0); T.B.Vol[1].Types[0] = 8; T.B.Afflict(1, (int)EStatus::Poisoned, 0); Is(TEXT("Corrosion and Synchronize"), (int)T.B.Wild.Status * 10 + (int)T.B.Mon(0).Status, 55); }
	{ FTest T(D, One(TEXT("Poison Heal")), One(TEXT(""))); T.B.Mon(0).Now = 100; T.B.Ill(0, EStatus::Poisoned); T.B.Ill(1, EStatus::Burned); After(T.B, 1); Is(TEXT("Poison Heal"), T.Hp(0), 125); Is(TEXT("a burn, one sixteenth"), T.Hp(1), 195); T.B.Wild.Status = EStatus::Asleep; T.B.Wild.Now = 207; T.B.Mon(0).Ability = Gift(TEXT("Bad Dreams")); After(T.B, 1); Is(TEXT("Bad Dreams"), T.Hp(1), 182); }
	{ FTest T(D, One(TEXT("Speed Boost")), One(TEXT(""))); T.B.Fight(0); Is(TEXT("Speed Boost"), T.B.Stage[0][SPEED], 1); T.B.Switch(1); Is(TEXT("Speed Boost waits a turn"), T.B.Stage[0][SPEED], 0); }
	{ FTest T(D, One(TEXT("Moody")), One(TEXT(""))); After(T.B, 1); int Sum = 0; for (int S = ATTACK; S <= EVASION; S++) Sum += T.B.Stage[0][S]; Is(TEXT("Moody"), Sum, 1); }
	{ FTest T(D, One(TEXT("Moxie")), One(TEXT(""))); T.B.Wild.Now = 1; T.B.Execute(0, 33); Is(TEXT("Moxie"), T.B.Stage[0][ATTACK], 1); } { FTest T(D, One(TEXT("Beast Boost")), One(TEXT(""))); T.B.Wild.Now = 1; T.B.Execute(0, 33); Is(TEXT("Beast Boost"), T.B.Stage[0][ATTACK], 1); }
	{ FTest T(D, One(TEXT("Truant")), One(TEXT(""))); for (int i = 0; i < 4; i++) T.B.Use(0, 0); Is(TEXT("Truant"), T.P[0].Moves[0].PP, D.Moves[150].PP - 2); }
	{ FTest T(D, One(TEXT("Protean")), One(TEXT(""))); T.B.Execute(0, 33); Is(TEXT("Protean"), T.B.KindsType(0, 0) && !T.B.KindsType(0, 13), 1); }
	{ FTest T(D, One(TEXT("Rock Head")), One(TEXT(""))); T.B.Execute(0, 38); Is(TEXT("Rock Head"), T.Hp(0), 207); }
	// moves
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Now = 50; T.B.Execute(0, 156); Is(TEXT("Rest"), T.Hp(0) * 10 + T.B.Mon(0).Sleep, 2073); T.B.Ill(0, EStatus::Well); T.B.Execute(0, 187); Is(TEXT("Belly Drum"), T.Hp(0) * 10 + T.B.Stage[0][ATTACK], 1046); T.B.Execute(0, 187); Is(TEXT("Belly Drum again"), T.Hp(0), 104); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(0, 504); Is(TEXT("Shell Smash"), T.B.Stage[0][ATTACK] * 10 + T.B.Stage[0][DEFENSE], 19); T.B.Execute(1, 174); Is(TEXT("Curse"), T.B.Stage[1][ATTACK] * 100 + T.B.Stage[1][DEFENSE] * 10 + T.B.Stage[1][SPEED], 109); T.B.Vol[1].Types[0] = 7; T.B.Execute(1, 174); const int Paid = T.Hp(1); After(T.B, 1); Is(TEXT("a Ghost's Curse"), Paid * 1000 + T.Hp(0), 104156); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Now = 7; T.B.Execute(0, 220); Is(TEXT("Pain Split"), T.Hp(0) * 1000 + T.Hp(1), 107107); T.B.Execute(0, 69); Is(TEXT("Seismic Toss"), T.Hp(1), 57); T.B.Execute(1, 283); Is(TEXT("Endeavor"), T.Hp(0), 57); T.B.Begin(); T.B.Execute(1, 68); Is(TEXT("Counter unhurt"), T.Hp(0), 57); T.B.Mon(0).Now = 207; T.B.Execute(0, 69); T.B.Execute(1, 68); Is(TEXT("Counter"), T.Hp(0), 107); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Wild.Now = 2; T.B.Execute(0, 206); Is(TEXT("False Swipe"), T.Hp(1), 1); T.B.Wild.Now = 207; T.B.Execute(0, 262); Is(TEXT("Memento"), T.Hp(0) * 10 + T.B.Stage[1][ATTACK] + T.B.Stage[1][SPATTACK], -4); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Friend = 200; Is(TEXT("Return and Frustration"), T.B.Power(0, D.Moves[216]) * 100 + T.B.Power(0, D.Moves[218]), 8022); T.B.Mon(0).Gender = T.B.Wild.Gender = 1; T.B.Execute(0, 445); T.B.Execute(0, 598); Is(TEXT("Captivate needs the other gender, Eerie Impulse does not"), T.B.Stage[1][SPATTACK], -2); T.B.Sides[0].Spikes = 1; T.B.Execute(0, 349); Is(TEXT("Dragon Dance leaves the ground"), T.B.Sides[0].Spikes, 1); T.B.Execute(0, 882); Is(TEXT("Tidy Up"), T.B.Sides[0].Spikes * 10 + T.B.Stage[0][ATTACK], 2); T.B.Execute(0, 575); Is(TEXT("Parting Shot is not made"), T.Hp(0), 207); }
	{ FTest T(D, One(TEXT("Static")), One(TEXT("Pressure"))); T.B.Execute(0, 285); Is(TEXT("Skill Swap"), T.B.Has(0, TEXT("Pressure")) && T.B.Has(1, TEXT("Static")), 1); T.B.Execute(0, 487); Is(TEXT("Soak"), T.B.Types(1)[0] * 100 + T.B.Types(1)[1], 1010); T.B.Execute(0, 388); Is(TEXT("Worry Seed"), T.B.Has(1, TEXT("Insomnia")), 1); T.B.Execute(1, 393); T.B.Execute(0, 89); Is(TEXT("Magnet Rise"), T.Hp(1), 207); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Now = 100; T.B.Execute(0, 275); T.B.Execute(0, 392); After(T.B, 1); Is(TEXT("Ingrain and Aqua Ring"), T.Hp(0) * 10 + T.B.Trapped(0), 1241); T.B.Execute(0, 171); Is(TEXT("Nightmare on one awake"), T.B.Vol[1].bNightmare, 0); T.B.Wild.Status = EStatus::Asleep; T.B.Execute(0, 171); After(T.B, 1); Is(TEXT("Nightmare"), T.Hp(1), 156); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Execute(0, 200); Is(TEXT("Outrage goes on"), T.B.Goes(), 1); T.B.Wild.Now = 207; int N = 1; while (T.B.Goes() && N < 9) { T.B.Use(0, -1); T.B.Wild.Now = 207; N++; } Is(TEXT("Outrage ends in confusion"), (N == 2 || N == 3) && T.B.Vol[0].Confused > 0, 1); }
	{ FTest T(D, One(TEXT("No Guard")), One(TEXT(""))); T.B.Execute(0, 63); T.B.Wild.Now = 207; const bool bRests = T.B.Goes(); T.B.Use(0, 1); Is(TEXT("Hyper Beam rests"), bRests && !T.B.Goes() && T.Hp(1) == 207, 1); T.P[0].Moves[0] = { 210, 20 }; int Last = 0, Grows = 0; for (int i = 0; i < 3; i++) { T.B.Use(0, 0); T.B.Wild.Now = 207; const int P = T.B.Power(0, D.Moves[210]); Grows += P > Last; Last = P; } Is(TEXT("Fury Cutter"), Grows * 1000 + Last, 2160); }
	{ int Ko = 0, Hurts = 0; for (int Seed = 0; Seed < 400; Seed++) { FTest T(D, One(TEXT("")), One(TEXT("")), Seed); T.B.Execute(0, 90); Ko += !T.Hp(1); FTest U(D, One(TEXT("")), One(TEXT("")), Seed); U.B.Vol[0].bLoves = true; U.B.Use(0, 1); Hurts += U.P[0].Moves[1].PP == 34; } In(TEXT("Fissure, 30 of 100"), Ko, 92, 148); In(TEXT("love, 50 of 100"), Hurts, 170, 230); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Gender = 0; T.B.Execute(0, 213); Is(TEXT("Attract without genders"), T.B.Vol[1].bLoves, 0); T.B.Wild.Gender = 1; T.B.Execute(0, 213); Is(TEXT("Attract"), T.B.Vol[1].bLoves, 1); T.B.Execute(0, 212); T.B.Clear(0); Is(TEXT("free when the other one leaves"), T.B.Vol[1].bLoves || T.B.Trapped(1), 0); }
	{ FTest T(D, One(TEXT("")), One(TEXT(""))); T.B.Mon(0).Now = 1; T.B.Ill(1, EStatus::Burned); T.B.Wild.Moves = { { 33, 35 } }; T.B.Fight(0); Is(TEXT("a turn with a faint ends as others do"), T.B.bMustSwitch && T.Hp(1) == 195, 1); }
	// any Pokemon with any Ability, moves and thing: no message with a gap, no HP out of bounds, no battle without an end
	FRandomStream Luck(3); TArray<int> Kinds, Moves; for (int i = 1; i < D.Kinds.Num(); i++) if (D.Kinds[i].Stats[0] && !D.Kinds[i].Name.IsEmpty() && D.Kinds[i].Learns.Num()) Kinds.Add(i); for (int i = 1; i < D.Moves.Num(); i++) if (!D.Moves[i].Name.StartsWith(TEXT("-")) && !D.Moves[i].Name.IsEmpty()) Moves.Add(i);
	const int Things[] = { 0, 0, 155, 156, 269, 275, 282, 284, 295, 296, 816, 214, 217, 219, 220, 221, 230, 234, 253, 270, 272, 273, 277, 278, 279, 281, 287, 288, 297, 538, 540, 545, 546, 564, 813, 815, 822 }; int Rounds = 0, Turned = 0;
	const auto Odd = [&] { FMon M = D.Make(Kinds[Luck.RandHelper(Kinds.Num())], Luck.RandRange(20, 60), Luck); do M.Ability = Luck.RandHelper(D.Abilities.Num()); while (D.Abilities[M.Ability].StartsWith(TEXT("-"))); M.Item = Things[Luck.RandHelper(UE_ARRAY_COUNT(Things))]; M.Moves.Reset(); while (M.Moves.Num() < 4) M.Moves.Add({ Moves[Luck.RandHelper(Moves.Num())], 0 }); D.Heal(M); return M; };
	for (; Rounds < 6000 && !Bad; Rounds++)
	{
		TArray<FMon> P = { Odd(), Odd(), Odd() }; const FMon Its = Odd(); FBattle B(D, P, Its, Rounds, ECombatWeather(Luck.RandHelper(5))); if (Rounds % 2) { B.Trainer = 180; B.Others = { Odd(), Odd() }; } int Turn = 0;
		while (B.End == EEnd::No && ++Turn < 700)
		{
			const int Other = P.IndexOfByPredicate([&](const FMon& M) { return M.Now > 0 && &M != &B.Mon(0); }); TArray<int> Can; for (int i = 0; i < 4; i++) if (B.Mon(0).Moves[i].PP > 0) Can.Add(i);
			if (B.bMustSwitch) B.Switch(Other); else if (B.bOffers) B.Switch(Other >= 0 && Luck.RandHelper(2) ? Other : -1); else if (!B.Goes() && Other >= 0 && Luck.RandHelper(8) == 0) B.Switch(Other); else B.Fight(Can.Num() ? Can[Luck.RandHelper(Can.Num())] : -1);
			for (const FShow& S : B.Shows) for (const FString& Page : S.Pages) if (Page.IsEmpty() || Page.Contains(TEXT("{w"))) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check: message with a gap: %s"), *Page); }
			for (const FMon* M : { &B.Mon(0), &B.Wild }) if (M->Now < 0 || M->Now > D.Most(*M)) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check: %d of %d HP"), M->Now, D.Most(*M)); }
			if (Bad) { for (const FShow& S : B.Shows) for (const FString& Page : S.Pages) UE_LOG(LogBattleField, Error, TEXT("  %s"), *Page.Replace(TEXT("\n"), TEXT(" "))); break; }
		}
		Turned += Turn; if (B.End == EEnd::No && !Bad) { Bad++; UE_LOG(LogBattleField, Error, TEXT("check: battle %d has no end"), Rounds); }
	}
	UE_LOG(LogBattleField, Display, TEXT("%d battles with anything, %d turns"), Rounds, Turned);
	UE_LOG(LogBattleField, Display, TEXT("field, Abilities and their moves: %d checks, %d wrong"), Done, Bad); return Bad;
}
