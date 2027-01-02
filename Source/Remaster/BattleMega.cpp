#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterMega, Log, All);

void FDex::ReadMegas()
{
	MegaRing = Items.IndexOfByKey(TEXT("Mega Ring")); if (MegaRing < 0) MegaRing = Items.IndexOfByKey(TEXT("Key Stone"));
	MegaStones.Reset(); MegaAbilities.Reset(); FString Text; TSharedPtr<FJsonObject> Table; const TSharedPtr<FJsonObject> *Stones = nullptr, *Powers = nullptr;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("convert/megas.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Table)
		|| !Table || !Table->TryGetObjectField(TEXT("stones"), Stones) || !Table->TryGetObjectField(TEXT("abilities"), Powers)) { UE_LOG(LogRemasterMega, Warning, TEXT("Could not read convert/megas.json")); return; }
	for (const auto& P : (*Stones)->Values)
	{
		const int Item = FCString::Atoi(*FString(P.Key)); if (Item <= 0 || !Items.IsValidIndex(Item)) continue;
		for (const auto& Q : P.Value->AsObject()->Values)
		{
			const int Own = FCString::Atoi(*FString(Q.Key)), Form = Q.Value->AsNumber();
			if (Own > 0 && Form > 0 && Form != Own && Kinds.IsValidIndex(Own) && Kinds.IsValidIndex(Form) && !Kinds[Own].Name.IsEmpty() && Kinds[Form].Name == Kinds[Own].Name) MegaStones.FindOrAdd(Item).Add(Own, Form);
		}
	}
	for (const auto& P : (*Powers)->Values) if (const int A = Abilities.IndexOfByKey(P.Value->AsString()); A >= 0) MegaAbilities.Add(FCString::Atoi(*FString(P.Key)), A);
}

bool FBattle::CanMega(int Who)
{
	if (End != EEnd::No || bDemo || bMustSwitch || bOffers || MegaBy[Who & 1] >= 0 || Down(Who) || Goes(Who) || Vol[Who].Shape) return false;
	const bool bRing = Member(Who) >= 0 ? bMegaRing : (Who & 1) ? Trainer != 0 : Partner != 0; // Trainers with a matching stone have theirs
	return bRing && Dex.MegaStone(Mon(Who));
}

void FBattle::Megas(int Mask)
{
	FSpots Ready; int Before[4] = {};
	for (int W : All()) if ((Mask & (1 << W)) && CanMega(W)) { Ready.Add(W); Before[W] = Pace(W); }
	Ready.Sort([&](int A, int B) { return Before[A] == Before[B] ? A < B : Before[A] > Before[B]; });
	for (int W : Ready) if (CanMega(W))
	{
		const FMon& M = Mon(W); const int Form = Dex.MegaStone(M); MegaBy[W & 1] = Key(W); MegaAs[W & 1] = Form;
		FVolatile& V = Vol[W]; V.Ability = V.Types[0] = V.Types[1] = -1; V.Slow = 0; V.bFlashFire = V.bLoafs = false;
		Shows.Add({ EShow::Mega, W, Form });
		const TCHAR* Whose = W & 1 ? TEXT("The foe's ") : Member(W) < 0 ? TEXT("Your ally's ") : TEXT("");
		Say({ FString::Printf(TEXT("%s%s Mega Evolved!"), Whose, *Dex.Name(M)) }); Wakes(W); if (bDouble) Company(W);
	}
}

void ARemasterGame::CheckMega()
{
	int Wrong = 0; const auto Is = [&](bool bGood, const TCHAR* Text, int Item = 0) { if (!bGood) { ++Wrong; UE_LOG(LogRemasterMega, Error, TEXT("%s (%d)"), Text, Item); } };
	FRandomStream Seed(37); const auto Make = [&](int Index, int Item = 0, int Level = 50) { FMon M = Dex.Make(Index, Level, Seed); M.Item = Item; M.Nature = 0; FMemory::Memzero(M.IV); Dex.Heal(M); M.Moves = { { 33, 35 } }; return M; };
	const int Ring = Dex.MegaRing; Is(Ring > 0 && Dex.Goods.IsValidIndex(Ring) && Dex.Goods[Ring].Pocket == 4, TEXT("Key Stone is a bag key item"), Ring);
	FMon Wild = Make(151); Wild.Ability = 0;
	for (int I = 0; I < Dex.ItemSaid.Num(); I++) if (Dex.ItemSaid[I].StartsWith(TEXT("A Mega Stone for "))) Is(Dex.MegaStones.Contains(I), TEXT("stone has a table entry"), I);
	for (const auto& Stone : Dex.MegaStones) for (const auto& Form : Stone.Value)
	{
		TArray<FMon> P = { Make(Form.Key, Stone.Key) }; P[0].Now--; const FMon Before = P[0];
		FBattle B(Dex, P, Wild, 41); Is(!B.CanMega(0) && B.Stuck(0) && !B.CanTake(0), TEXT("ring required and stone stays with owner"), Stone.Key);
		B.bMegaRing = true; Is(B.CanMega(0), TEXT("matching stone allowed"), Stone.Key);
		P[0].Item = 0; Is(!B.CanMega(0), TEXT("stone required"), Stone.Key); P[0].Item = Stone.Key;
		P[0].Index = Wild.Index; Is(!B.CanMega(0) && B.CanTake(0), TEXT("wrong owner cannot use or keep the stone"), Stone.Key); P[0].Index = Before.Index;
		B.Megas(1); Is(B.MegaForm(0) == Form.Value && !B.CanMega(0) && P[0].Now == Before.Now && P[0].Index == Before.Index && P[0].Ability == Before.Ability, TEXT("once, with HP and permanent identity intact"), Stone.Key);
		FMon Expected = Before; Expected.Index = Form.Value;
		for (int S = HP; S <= SPEED; S++) Is(B.Base(0, S, true) == Dex.Stat(Expected, S), TEXT("uses form stats"), Stone.Key);
		Is(B.Ability(0) == B.MegaAbility(Form.Value) && B.Types(0)[0] == Dex.Kinds[Form.Value].Types[0] && B.Types(0)[1] == Dex.Kinds[Form.Value].Types[1], TEXT("uses form ability and types"), Stone.Key);
		B.Ends(FBattle::EEnd::Won); Is(!B.MegaForm(0) && B.Ability(0) == Before.Ability && B.Base(0, SPEED) == Dex.Stat(Before, SPEED) && P[0].Item == Stone.Key, TEXT("form ends on victory"), Stone.Key);
	}
	{
		TArray<FMon> P = { Make(448, 656) }; FBattle B(Dex, P, Wild, 5); B.bMegaRing = true;
		Is(B.Pace(0) < B.Pace(1), TEXT("Lucario starts slower")); B.Fight(0, true);
		const FShow* First = B.Shows.FindByPredicate([](const FShow& S) { return S.What == EShow::Act; });
		Is(First && !First->Who && B.Has(0, TEXT("Adaptability")), TEXT("the new Speed and ability apply to the first move"));
	}
	{
		TArray<FMon> P = { Make(115, 658) }; FBattle B(Dex, P, Wild, 13); B.bMegaRing = true;
		B.Megas(1); B.Use(0, 0); int Hits = 0; for (const FShow& S : B.Shows) Hits += S.What == EShow::Hit && S.Who == 1;
		Is(Hits == 2, TEXT("Parental Bond strikes twice in the Mega turn"));
		const FMove& Knock = Dex.Moves[282]; B.Loots(1, Knock); Is(Knock.Name == TEXT("Knock Off") && P[0].Item == 658 && B.Refuses(1, Dex.Moves[271]), TEXT("Knock Off and Trick cannot take a matching stone"));
	}
	{
		TArray<FMon> P = { Make(6, 661), Make(448, 656) }; const FMon Own = P[0]; FBattle B(Dex, P, Wild, 5); B.bMegaRing = true;
		B.Fight(0, true); Is(B.Weather() == ECombatWeather::Sun && B.Has(0, TEXT("Drought")), TEXT("weather ability starts when Mega Evolving"));
		B.Switch(1); Is(!B.MegaForm(0) && !B.CanMega(0), TEXT("other member cannot Mega Evolve")); B.Switch(0);
		Is(B.MegaForm(0) == Dex.MegaStone(Own) && B.Has(0, TEXT("Drought")), TEXT("switching preserves the Mega form"));
		B.Hurt(0, B.Mon(0).Now); B.Fallen(); B.Finish(); B.Switch(1); Dex.Heal(P[0]); B.Switch(0);
		Is(!B.MegaForm(0) && !B.CanMega(0) && B.Ability(0) == Own.Ability, TEXT("fainting reverts the form and preserves the limit"));
	}
	{
		TArray<FMon> P = { Make(6, 661), Make(448, 656) }; FBattle::FTwo Foes; Foes.Trainer = 155;
		FBattle B(Dex, P, Foes, 31); const int Tag = B.Wild.Tag, Tag2 = B.Wild2.Tag;
		B.Wild = Make(310, 665); B.Wild.Tag = Tag; B.Wild2 = Make(3, 642); B.Wild2.Tag = Tag2; B.bMegaRing = true;
		using FO = FBattle::FOrder; B.Turn({ FO::Move, 0, 1, true }, { FO::Move, 0, 3, true });
		TArray<int> Megas; for (const FShow& S : B.Shows) if (S.What == EShow::Mega) Megas.Add(S.Who);
		Is(Megas == TArray<int>{ 1, 0 } && B.Stage[0][ATTACK] == -1 && B.Stage[2][ATTACK] == -1, TEXT("doubles use one per side in Speed order and Intimidate both opponents"));
	}
	{
		TArray<FMon> P = { Make(448, 656) }; FBattle B(Dex, P, 155, 19);
		while (!Dex.MegaStone(B.Wild) && B.Others.Num()) B.Next(true);
		B.Fight(0); Is(B.Shows.ContainsByPredicate([](const FShow& S) { return S.What == EShow::Mega && S.Who == 1; }), TEXT("Skyla uses her stone on the first turn Altaria is out"));
	}
	for (bool bLose : { false, true })
	{
		FSaved S; S.Zone = 427; S.At = { 15, 58 }; S.Story.Game = WHITE2; S.Story.Party = { Make(448, 656) }; S.Story.Own(448); if (Ring > 0) S.Story.Bag.Add(Ring, 1);
		const FMon Before = S.Story.Party[0]; FBattle B(Dex, S.Story.Party, Make(19, 0, 2), 47); B.bMegaRing = true; B.Megas(1);
		if (bLose) { B.Hurt(0, Before.Now); B.Fallen(); B.Finish(); } else B.Run();
		Is(B.End == (bLose ? FBattle::EEnd::Lost : FBattle::EEnd::Away) && !B.MegaForm(0) && B.Ability(0) == Before.Ability && B.Base(0, SPEED) == Dex.Stat(Before, SPEED), TEXT("loss and escape restore battle stats and ability"));
		FSaved Read; const bool bReads = Unpack(Pack(S, Dex.Items.Num()), Read, Data, Dex) && Read.Story.Party.Num() == 1;
		Is(bReads && Read.Story.Party[0].Index == Before.Index && Read.Story.Party[0].Ability == Before.Ability && Read.Story.Party[0].Item == Before.Item
			&& Read.Story.Party[0].Now == (bLose ? 0 : Before.Now) && Read.Story.Bag.FindRef(Ring) == 1, TEXT("loss and escape save the original Pokemon, HP and both items"));
	}
	UE_LOG(LogRemasterMega, Display, TEXT("mega check: %d wrong"), Wrong);
}
