// Moves that shield, lock, or do their work later. What is said comes from the ROM; which move a substitute or a shield lets through is in its moves' flags
#include "Battle.h"
#include "BattleEffects.h"

namespace
{
constexpr int CONTACT = 1, SHIELDED = 8, SOUND = 0x100, FLIES = 0x200, HEALS = 0x1000, PSYCHIC = 13;
bool IsShield(int Guard) { return Guard && Guard != No::Endure && Guard != No::MagicCoat && Guard != No::Snatch; }
}

FSaid FBattle::Barred(int Who, int Number, bool bNow)
{
	const FMove& V = Dex.Moves[Number]; const FVolatile& B = Vol[Who]; const auto No = [&](const TCHAR* Words) { return Told(Words, Who, V.Name); }; if (Number == No::Struggle) return {};
	if (B.Disabled == Number) return No(TEXT("disable_bars"));
	if (B.Unhealed && V.Flags & HEALS) return No(TEXT("heal_bars"));
	if (B.Choked && V.Flags & SOUND) return No(TEXT("chop_bars"));
	if (B.Taunted && !V.Category && V.Effect != Fx::MeFirst) return No(TEXT("taunt_bars"));
	if (Vol[!Who].bSeals && Known(!Who, Number)) return No(TEXT("seal_bars"));
	if (Rooms[Heavy] && V.Flags & FLIES) return No(TEXT("gravity_bars"));
	if (Number == No::Belch && !Ate.Contains(Key(Who))) return No(TEXT("belch_bars"));
	if (bNow) return {};
	if (B.Encored && B.Encored != Number) return Told(TEXT("only"), Who, Dex.Moves[B.Encored].Name);
	if (B.bTormented && B.Last == Number) return No(TEXT("torment_bars"));
	return {};
}

bool FBattle::Shuts(int Who, const FMove& V)
{
	const int Foe = !Who; int& G = Vol[Foe].Guard; if (!IsShield(G)) return false; const bool bTouch = V.Flags & CONTACT;
	if (V.Effect == Fx::Feint || V.Effect == Fx::FuryDrop || V.Effect == Fx::Vanish) { G = 0; Both(V.Number == No::Feint ? TEXT("feinted") : TEXT("broke"), Foe); return false; }
	if (!(V.Flags & SHIELDED) || (bTouch && Any(Who, { TEXT("Unseen Fist"), TEXT("One Blow"), TEXT("Rapid Flow") }))) return false;
	if (G == No::WideGuard ? V.Target != 4 && V.Target != 5 : G == No::QuickGuard ? Urgency(Who, V.Number) < 10 : (G == No::KingsShield || G == No::Obstruct) && !V.Category) return false;
	Both(G == No::WideGuard ? TEXT("wide_saves") : G == No::QuickGuard ? TEXT("quick_saves") : TEXT("guards"), Foe); if (!bTouch) return true;
	if (G == No::KingsShield) Change(Who, ATTACK, -1, true, true);
	if (G == No::Obstruct) Change(Who, DEFENSE, -2, true, true);
	if (G == No::SpikyShield) Aches(Who, 8, TEXT("was_hurt"));
	if (G == No::BanefulBunker) Afflict(Who, (int)EStatus::Poisoned, Foe);
	return true;
}

bool FBattle::Refuses(int Who, const FMove& V)
{
	const int Foe = !Who; const FVolatile& Mine = Vol[Who]; const FVolatile& Its = Vol[Foe]; const auto Veiled = [&](bool bToo = false) { return Guards(Foe, { TEXT("Aroma Veil") }) || (bToo && Guards(Foe, { TEXT("Oblivious") })); };
	const FMon& M = Mon(Who); if (Rooms[Heavy] && V.Flags & FLIES) return true;
	switch (V.Effect)
	{
	case Fx::Gravity: return Rooms[Heavy] > 0;
	case Fx::Terrain: return V.Number != No::MagicRoom && Land == LandOf(V.Number);
	case Fx::Trick: return (!M.Item && !Mon(Foe).Item) || Stuck(Who) || Stuck(Foe);
	case Fx::Bestow: return !M.Item || Mon(Foe).Item || Stuck(Who);
	case Fx::Recycle: return M.Item || !Spent.Contains(Key(Who));
	case Fx::Fling: return !Item(Who) || Stuck(Who) || !Dex.Goods[M.Item].Weight;
	case Fx::NaturalGift: return !Item(Who) || Dex.Goods[M.Item].Pocket != 3 || !Dex.Goods[M.Item].Gift;
	case Fx::Guard: case Fx::Endure: case Fx::WideGuard: case Fx::QuickGuard: return bLast;
	case Fx::Substitute: return Mine.Doll || Mon(Who).Now <= Part(Who, 4);
	case Fx::Disable: return Its.Disabled || Veiled() || !Spited(Foe);
	case Fx::Encore: { const int Not[] = { 102, 118, 119, 144, 165, 166, 214, 227, 267, 274, 382, 383 }; return Its.Encored || Veiled() || OneOf(Its.Last, Not) || !Spited(Foe); }
	case Fx::Taunt: return Its.Taunted || Veiled(true);
	case Fx::Torment: return Its.bTormented || Veiled();
	case Fx::HealBlock: return Its.Unhealed || Veiled();
	case Fx::Embargo: return Its.Embargoed > 0;
	case Fx::Imprison: return Mine.bSeals;
	case Fx::LockOn: return Mine.Sure > 0;
	case Fx::Perish: return (Mine.Perish || Has(Who, TEXT("Soundproof"))) && (Down(Foe) || Its.Perish || Guards(Foe, { TEXT("Soundproof") }));
	case Fx::Wish: return Sides[Who].WishIn > 0;
	case Fx::Delayed: return Sides[Foe].HitIn > 0;
	case Fx::Phaze: return !Drags(Foe, true);
	case Fx::Transform: return !Becomes(Who, true);
	case Fx::Mimic: { const int Not[] = { 0, 102, 118, 144, 165, 166, 448 }; return Mine.Shape || Mine.MimicAt >= 0 || OneOf(Its.Last, Not) || Known(Who, Its.Last) || !Known(Who, V.Number); }
	case Fx::Sketch: { const int Not[] = { 0, 165, 166, 448 }; return Mine.Shape || OneOf(Its.Last, Not) || Known(Who, Its.Last) || !Known(Who, V.Number); }
	case Fx::SleepTalk: return !Sleeps(Who);
	case Fx::Escape: return Trainer || Trapped(Who);
	case Fx::BatonPass: case Fx::HealingWish: case Fx::LunarDance: return !Reserve(Who).Num();
	}
	return false;
}

bool FBattle::Works(int Who, const FMove& V)
{
	const int Foe = !Who, Late = Vol[Foe].bMoved; FVolatile& Mine = Vol[Who]; FVolatile& Its = Vol[Foe]; // Late: a turn that the foe has already had does not count
	const auto Room = [&](ERoom R, const TCHAR* On, const TCHAR* Off) { Rooms[R] = Rooms[R] ? 0 : 5; Say(Dex.Said[Rooms[R] ? On : Off]); return true; };
	switch (V.Effect)
	{
	case Fx::Gravity: Rooms[Heavy] = 5; Say(Dex.Said[TEXT("gravity")]); for (int W : { Who, Foe }) if (Falls(W) && !Down(W)) Both(TEXT("gravity_down"), W); return true;
	case Fx::TrickRoom: if (Rooms[Twisted]) return Room(Twisted, TEXT("untwisted"), TEXT("untwisted")); Rooms[Twisted] = 5; Both(TEXT("twisted"), Who); return true;
	case Fx::WonderRoom: return Room(Wondrous, TEXT("wonder"), TEXT("no_wonder"));
	case Fx::Terrain: if (V.Number != No::MagicRoom) return SetLand(LandOf(V.Number), Who); return Room(Magical, TEXT("magic"), TEXT("no_magic"));
	case Fx::Trick:
	{
		if (Mon(Foe).Item && !CanTake(Foe)) { Tell(Foe); Both(TEXT("not_stolen"), Foe); return true; }
		const int A = Mon(Who).Item, B = Mon(Foe).Item; Lose(Who); Lose(Foe); if (B) Gets(Who, B); if (A) Gets(Foe, A); Both(TEXT("exchanged"), Who);
		for (int W : { Who, Foe }) if (Mon(W).Item) Both(TEXT("obtained"), W, Dex.Items[Mon(W).Item]); Eat(Foe); return true;
	}
	case Fx::Bestow: { const int A = Mon(Who).Item; Lose(Who); Gets(Foe, A); Duo(TEXT("received"), Foe, Dex.Items[A]); Eat(Foe); return true; }
	case Fx::Recycle: Gets(Who, Spent[Key(Who)], true); Both(TEXT("found"), Who, Dex.Items[Mon(Who).Item]); return true;
	case Fx::Guard: case Fx::Endure: case Fx::WideGuard: case Fx::QuickGuard:
		if (Below(1 << FMath::Min(8, Mine.Row))) { Mine.Row = 0; Say(Dex.Said[TEXT("failed")]); return true; }
		Mine.Row++; Mine.Guard = V.Number; Both(V.Effect == Fx::Endure ? TEXT("braced") : V.Effect == Fx::WideGuard ? TEXT("wide") : V.Effect == Fx::QuickGuard ? TEXT("quick") : TEXT("guarded"), Who); return true;
	case Fx::MagicCoat: Mine.Guard = V.Number; Both(TEXT("coat"), Who); return true;
	case Fx::Snatch: Mine.Guard = V.Number; Both(TEXT("snatches"), Who); return true;
	case Fx::Substitute: Mine.Doll = Part(Who, 4); Hurt(Who, Mine.Doll); Unbind(Who, false); Both(TEXT("doll"), Who); return true;
	case Fx::Disable: Its.Disabled = Its.Last; Its.DisabledFor = 4 + Late; Both(TEXT("disabled"), Foe, Dex.Moves[Its.Last].Name); return true;
	case Fx::Encore: Its.Encored = Its.Last; Its.EncoredFor = 3 + Late; Both(TEXT("encored"), Foe); return true;
	case Fx::Taunt: Its.Taunted = 3 + Late; Both(TEXT("taunted"), Foe); return true;
	case Fx::Torment: Its.bTormented = true; Both(TEXT("torment"), Foe); return true;
	case Fx::HealBlock: Its.Unhealed = 5; Both(TEXT("unhealed"), Foe); return true;
	case Fx::Embargo: Its.Embargoed = 5; Both(TEXT("embargo"), Foe); return true;
	case Fx::Imprison: Mine.bSeals = true; Both(TEXT("seals"), Who); return true;
	case Fx::DestinyBond: Mine.bBond = true; Both(TEXT("bond"), Who); return true;
	case Fx::Grudge: Mine.bGrudge = true; Both(TEXT("grudge"), Who); return true;
	case Fx::LockOn: Mine.Sure = 2; Duo(TEXT("aims"), Who); return true;
	case Fx::Perish: for (int W : { Who, Foe }) if (!Vol[W].Perish && !Down(W) && !(W == Who ? Has(W, TEXT("Soundproof")) : Guards(W, { TEXT("Soundproof") }))) Vol[W].Perish = 4; Say(Dex.Said[TEXT("perish")]); return true;
	case Fx::Wish: { FSideField& S = Sides[Who]; S.WishIn = 2; S.WishBy = FMath::Max(1, Dex.Most(Mon(Who)) / 2); S.Wisher = Dex.Name(Mon(Who)); return true; }
	case Fx::Phaze: Drags(Foe); return true;
	case Fx::Transform: Becomes(Who); return true;
	case Fx::Mimic: Mine.MimicAt = Slots(Who).IndexOfByKey(Known(Who, V.Number)); Mine.Mimic = { Its.Last, FMath::Min(5, Dex.Moves[Its.Last].PP) }; Both(TEXT("learned"), Who, Dex.Moves[Its.Last].Name); return true;
	case Fx::Sketch: *Known(Who, V.Number) = { Its.Last, Dex.Moves[Its.Last].PP }; Both(TEXT("sketched"), Who, Dex.Moves[Its.Last].Name); return true;
	case Fx::Escape: Ends(EEnd::Away); Both(TEXT("fled"), Who); return true;
	case Fx::BatonPass: Pivots(Who, true); return true;
	case Fx::HealingWish: case Fx::LunarDance: Sides[Who].Gift = V.Number; Hurt(Who, Mon(Who).Now); return true;
	}
	return false;
}

// ---- calling and copying ----

int FBattle::Called(int Who, const FMove& V)
{
	// shortcut: the lists of what cannot be called are the ones of the games since the sixth generation; when Boundless's own are found
	const int Lone[] = { 68, 165, 166, 168, 182, 194, 197, 203, 214, 243, 264, 266, 267, 270, 271, 274, 289, 343, 364, 382, 383, 415, 469, 476, 495, 501, 511, 516, 546, 547, 548, 555, 588, 596, 601, 661, 668, 792 }, Drowsy[] = { 117, 118, 119, 253, 264, 274, 382, 383, 448, 562 };
	const auto May = [&](int N) { return N && N != V.Number && Made(Dex.Moves[N]) && !Dex.Moves[N].Name.StartsWith(TEXT("-")) && !Dex.Moves[N].Name.IsEmpty(); }; const auto Free = [&](int N) { return May(N) && Copyable(N) && !OneOf(N, Lone); };
	const int Foe = !Who, Its = Pending[Foe]; TArray<int> Can;
	switch (V.Effect)
	{
	case Fx::Metronome: for (int N = 1; N < Dex.Moves.Num(); N++) if (Free(N)) Can.Add(N); break;
	case Fx::MirrorMove: if (May(Vol[Foe].Last) && Dex.Moves[Vol[Foe].Last].Flags & 0x40) Can.Add(Vol[Foe].Last); break;
	case Fx::SleepTalk: for (const FSlot* S : Slots(Who)) if (May(S->Move) && !(Dex.Moves[S->Move].Flags & 2) && !OneOf(S->Move, Drowsy)) Can.Add(S->Move); break;
	case Fx::Assist: for (const FMon& M : Who ? Others : Party) if (&M != &Mon(Who)) for (const FSlot& S : M.Moves) if (Free(S.Move) && !(Dex.Moves[S.Move].Flags & 2)) Can.Add(S.Move); break;
	case Fx::MeFirst: if (May(Its) && Dex.Moves[Its].Category && Copyable(Its) && Dex.Moves[Its].Effect != Fx::MetalBurst && Its != 562) Can.Add(Its); break;
	}
	return Can.Num() ? Can[Below(Can.Num())] : 0;
}

bool FBattle::Becomes(int Who, bool bPreview)
{
	const int Foe = !Who; FVolatile& B = Vol[Who]; FVolatile& T = Vol[Foe]; if (Down(Foe) || B.Shape || T.Shape || T.Doll) return false; if (bPreview) return true;
	B.Shape = Mon(Foe).Index; B.Types[0] = Types(Foe)[0]; B.Types[1] = Types(Foe)[1]; B.Ability = Ability(Foe); B.bFocused = T.bFocused; B.MimicAt = -1; B.Disabled = 0;
	for (int S = ATTACK; S <= SPEED; S++) B.Stats[S] = Base(Foe, S, true); FMemory::Memcpy(Stage[Who], Stage[Foe], sizeof(Stage[Who]));
	B.Moves.Reset(); for (const FSlot* S : Slots(Foe)) B.Moves.Add({ S->Move, FMath::Min(5, Dex.Moves[S->Move].PP) });
	Shows.Add({ EShow::Shape, Who, B.Shape }); Duo(TEXT("transforms"), Who); return true;
}

// ---- hiding, and coming and going in the middle of a turn ----

FBattle::EAway FBattle::Away(int Who)
{
	using enum EAway; if (!Vol[Who].bReady) return Here;
	switch (Dex.Moves[Vol[Who].Locked].Effect) { case Fx::Fly: case Fx::Bounce: return Air; case Fx::Dig: return Ground; case Fx::Dive: return Water; case Fx::Vanish: return Gone; default: return Here; }
}

bool FBattle::Reaches(int Who, const FMove& V)
{
	using enum EAway; const int Foe = !Who, N = V.Number, E = V.Effect; if (Vol[Who].Sure || Has(Who, TEXT("No Guard")) || Has(Foe, TEXT("No Guard")) || (N == 92 && KindsType(Who, 3))) return true;
	switch (Away(Foe))
	{
	case Air: return E == Fx::Gust || E == Fx::Twister || E == Fx::Thunder || E == Fx::Hurricane || E == Fx::SkyUppercut || N == No::SmackDown || N == No::ThousandArrows;
	case Ground: return E == Fx::Quake || E == Fx::Magnitude || N == No::Fissure;
	case Water: return E == Fx::Surf || N == No::Whirlpool;
	default: return Away(Foe) == Here;
	}
}

TArray<int> FBattle::Reserve(int Who)
{
	TArray<int> R; const TArray<FMon>& All = Who ? Others : Party; for (int i = 0; i < All.Num(); i++) if (All[i].Now > 0 && (Who || i != Active)) R.Add(i); return R;
}

void FBattle::Leave(int Who)
{
	FMon& M = Mon(Who); Shows.Add({ EShow::Leave, Who });
	if (Has(Who, TEXT("Natural Cure"))) { M.Status = EStatus::Well; M.Sleep = M.SleepFirst = 0; Toxic.Remove(Key(Who)); }
	if (Has(Who, TEXT("Regenerator"))) M.Now = FMath::Min(Dex.Most(M), M.Now + Dex.Most(M) / 3);
	if (M.Status == EStatus::Asleep) M.Sleep = M.SleepFirst;
}

void FBattle::Trade(int Who, int To, bool bPass, bool bDragged)
{
	const FVolatile Was = Vol[Who]; int Stages[8]; FMemory::Memcpy(Stages, Stage[Who], sizeof(Stages)); if (NextUp == Who) NextUp = -1; // its move is lost
	if (!Who) Enter(To, bDragged);
	else
	{
		::Swap(Wild, Others[To]); Clear(1); Vol[1].Toxic = Toxic.Contains(Key(1)); bFaintSeen[1] = false; Fought = { Active }; const FTrainer& T = Dex.Trainers[Trainer];
		if (!bDragged) Say(Dex.Said[TEXT("sent")], { T.Kind, T.Name, Dex.Name(Wild) }); Shows.Add({ EShow::Come, 1, 0, 0, {}, Wild });
	}
	if (bDragged) Both(TEXT("dragged"), Who);
	if (bPass)
	{
		FVolatile& B = Vol[Who]; FMemory::Memcpy(Stage[Who], Stages, sizeof(Stages)); if (!Was.Ability) B.Ability = 0;
		B.Confused = Was.Confused; B.Doll = Was.Doll; B.Perish = Was.Perish; B.Rise = Was.Rise; B.Sure = Was.Sure; B.Embargoed = Was.Embargoed; B.Unhealed = Was.Unhealed;
		B.bFocused = Was.bFocused; B.bSeeded = Was.bSeeded; B.bRooted = Was.bRooted; B.bRinged = Was.bRinged; B.bCursed = Was.bCursed; B.bHeld = Was.bHeld;
	}
	Arrive(Who);
}

void FBattle::Hunted(int Who) // Pursuit, by a foe that has not moved yet
{
	const int Foe = !Who; if (NextUp != Foe || NextSlot < 0 || Vol[Foe].Locked || Vol[Foe].bRest || Dex.Moves[Slots(Foe)[NextSlot]->Move].Effect != Fx::Pursuit) return;
	NextUp = -1; TGuardValue<bool> Hunts(bHunts, true); Use(Foe, NextSlot);
}

void FBattle::Pivots(int Who, bool bPass)
{
	if (End != EEnd::No || Over() || Down(Who)) return;
	if (Who && !Trainer) { if (Mover == !Who) { Ends(EEnd::Away); Both(TEXT("fled"), Who); } return; } // a wild one that is frightened away; its own U-turn only hits
	const TArray<int> Can = Reserve(Who); if (!Can.Num()) return;
	if (!bPass) Hunted(Who); if (Down(Who) || Over()) return;
	Say(Dex.Both[TEXT("went_back")][Side(Who)], { Dex.Name(Mon(Who)), Who ? Dex.Trainers[Trainer].Name : Dex.Player }); Leave(Who); if (NextUp == Who) NextUp = -1;
	if (Who) return Trade(1, Can[Below(Can.Num())], bPass);
	bPivot = true; bPasses = bPass;
}

bool FBattle::Drags(int Who, bool bPreview)
{
	const bool bHolds = Guards(Who, { TEXT("Suction Cups"), TEXT("Guard Dog") }); const TArray<int> Can = Reserve(Who);
	if (Down(Who) || (Trainer ? !Can.Num() : Mon(Who).Level > Mon(!Who).Level)) return false; if (bPreview) return true;
	if (bHolds || Vol[Who].bRooted) { if (bHolds) Tell(Who); Both(bHolds ? TEXT("anchors") : TEXT("root_holds"), Who); return true; }
	if (!Trainer) { Ends(EEnd::Away); Both(TEXT("fled"), Who); return true; }
	Leave(Who); Trade(Who, Can[Below(Can.Num())], false, true); return true;
}

void FBattle::Resume()
{
	const bool bGone = Fallen(); if (End != EEnd::No) return;
	if (bPivot && !Over()) { bMustSwitch = true; return; }
	bPivot = false; if (NextUp < 0) return Finish();
	const int Who = NextUp; NextUp = -1; bLast = true; if (!bGone) Use(Who, NextSlot); Resume();
}

// ---- at the end of a turn ----

void FBattle::Comes(int Who) // what was foreseen or wished for
{
	FSideField& S = Sides[Who]; const int From = !Who; FMon& T = Mon(Who);
	if (S.HitIn && !--S.HitIn && !Down(Who))
	{
		const FMove V = Dex.Moves[S.HitMove]; const bool bHere = !Down(From) && Key(From) == S.HitKey; TGuardValue<int> Moving(Mover, From);
		Both(TEXT("took_attack"), Who, V.Name); const int Effect = HitType(From, V);
		if (!Effect) Both(TEXT("unaffected"), Who); else if (Away(Who) != EAway::Here || Below(100) >= Aim(From, V)) Both(TEXT("avoided"), Who);
		else
		{
			const bool bCritical = Below(24) == 0 && !Sides[Who].Time[LuckyChant] && !Guards(Who, { TEXT("Battle Armor"), TEXT("Shell Armor") }); const int (&Own)[2] = Dex.Kinds[S.Seer.Index].Types; const int Roll = Below(16);
			int By = bHere ? Blow(From, V, FMath::Max(1, Scale(V.Power, Might(From, V, V.Power))), bCritical, Roll, Effect) // shortcut: once it has left, only its own stats and types count; when somebody misses its Ability
				: FDex::Damage(S.Seer.Level, V.Power, Dex.Stat(S.Seer, SPATTACK), Guard(From, V, bCritical), bCritical, Roll, Own[0] == V.Type || Own[1] == V.Type, Effect, false);
			Shows.Add({ EShow::Hit, Who, Effect });
			if (int& Doll = Vol[Who].Doll) { Doll = FMath::Max(0, Doll - By); Both(Doll ? TEXT("doll_hit") : TEXT("doll_gone"), Who); }
			else { const bool bSturdy = By >= T.Now && Full(Who) && Guards(Who, { TEXT("Sturdy") }); Hurt(Who, bSturdy ? T.Now - 1 : By); if (bSturdy) { Tell(Who); Both(TEXT("endured"), Who); } }
			if (bCritical) Say(Dex.Said[TEXT("critical")]); if (Effect != 16) Say(Dex.Said[Effect > 16 ? TEXT("strong") : TEXT("weak")]); if (!Down(Who)) Eat(Who);
		}
	}
	if (S.WishIn && !--S.WishIn && !Down(Who) && !Sated(Who)) { Say(Dex.Both[TEXT("wished")][Side(Who)], { S.Wisher }); Restore(Who, S.WishBy); }
}

void FBattle::Expire(int Who)
{
	FVolatile& B = Vol[Who]; const FSlot* Again = Known(Who, B.Encored);
	if (B.Encored && (!--B.EncoredFor || !Again || !Again->PP)) { B.Encored = 0; Both(TEXT("encore_over"), Who); }
	if (B.Disabled && !--B.DisabledFor) { B.Disabled = 0; Both(TEXT("disable_over"), Who); }
	const auto Ends = [&](int& Left, const TCHAR* Words) { if (Left && !--Left && Words) Both(Words, Who); };
	Ends(B.Taunted, TEXT("taunt_over")); Ends(B.Unhealed, TEXT("heal_over")); Ends(B.Embargoed, TEXT("embargo_over")); Ends(B.Choked, nullptr); Ends(B.Sure, nullptr); if (!B.Embargoed) Eat(Who);
	if (B.Perish) { Both(TEXT("count"), Who, FString::FromInt(--B.Perish)); if (!B.Perish) Hurt(Who, Mon(Who).Now); }
}
