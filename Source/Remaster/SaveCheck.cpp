#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterSaveCheck, Log, All);

void ARemasterGame::CheckSaves()
{
	const FString Root = FPaths::ProjectSavedDir() / TEXT("SaveCheck") / FGuid::NewGuid().ToString();
	int Wrong = 0;
	const auto Check = [&](bool bPass, const FString& What)
	{
		if (!bPass) { ++Wrong; UE_LOG(LogRemasterSaveCheck, Error, TEXT("%s"), *What); }
	};
	if (!IFileManager::Get().MakeDirectory(*Root, true))
	{
		UE_LOG(LogRemasterSaveCheck, Error, TEXT("save check: could not create test folder"));
		return;
	}
	const auto Put = [](const FString& At, const TArray<uint8>& Bytes) { return FFileHelper::SaveArrayToFile(Bytes, *At); };
	const auto Matches = [](const FString& At, const TArray<uint8>& Bytes)
	{
		TArray<uint8> Actual; return FFileHelper::LoadFileToArray(Actual, *At) && Actual == Bytes;
	};
	FSaved Example; Example.Zone = 427; Example.Story.Game = WHITE2; Example.At = { 15, 58 }; Example.Story.Money = 1200;
	FRandomStream Seed(17);
	FMon Sample = Dex.Make(498, 8, Seed); Sample.Nick = TEXT("Sample"); Sample.Ball = 3;
	Example.Story.Party.Add(Sample); Example.Story.Own(Sample.Index); Example.Story.Stored.Add(BOX_SIZE + 1, Sample);
	Example.Story.RepelSteps = 23; Example.Story.Sought.Add(504, 7); Example.Story.Chain = 3; Example.Story.ChainKind = 504; Example.Story.Records.Add(4, 90); Example.Story.Medals.Add(254, 4); Example.Story.MedalRank = 2;
	for (uint32 Version = 1; Version <= SAVE_VERSION; ++Version)
	{
		const FString At = Root / FString::Printf(TEXT("test-v%u.sav"), Version);
		const bool bPass = Put(At, Pack(Example, Dex.Items.Num(), Version)) && ReadSave(At)
			&& Saved.Story.Money == 1200 && Saved.Zone == Example.Zone && !bSavedFromBackup
			&& Saved.Story.Game == (Version >= 14 ? WHITE2 : BLACK2)
			&& Saved.Story.Party.Num() == 1 && Saved.Story.Party[0].Index == Sample.Index
			&& Saved.Story.Stored.Num() == (Version >= 6 ? 1 : 0)
			&& Saved.Story.Party[0].Nick == (Version >= 9 ? Sample.Nick : FString())
			&& Saved.Story.Party[0].Ball == (Version >= 13 ? 3 : 4)
			&& Saved.Story.RepelSteps == (Version >= 10 ? 23 : 0)
			&& Saved.Story.Sought.FindRef(504) == (Version >= 11 ? 7 : 0) && Saved.Story.Chain == (Version >= 11 ? 3 : 0) && Saved.Story.Records.FindRef(4) == (Version >= 11 ? 90 : 0) && Saved.Story.Medals.FindRef(254) == (Version >= 11 ? 4 : 0) && Saved.Story.MedalRank == (Version >= 11 ? 2 : 0);
		Check(bPass, FString::Printf(TEXT("version %u failed to load"), Version));
		if (bPass) UE_LOG(LogRemasterSaveCheck, Display, TEXT("version %u loaded"), Version);
	}
	const TArray<uint8> Good = Pack(Example, Dex.Items.Num());
	TArray<uint8> Short = Good, Changed = Good; Short.SetNum(Good.Num() / 2); Changed.Last() ^= 1;
	for (int Case = 0; Case < 2; ++Case)
	{
		const TCHAR* Name = Case ? TEXT("changed") : TEXT("cut-off");
		const TArray<uint8>& Bad = Case ? Changed : Short;
		const FString At = Root / FString::Printf(TEXT("test-%s.sav"), Name), Bak = At + TEXT(".bak");
		Check(Put(At, Bad) && !ReadSave(At) && !SaveNotice.IsEmpty(), FString(Name) + TEXT(" file refused without backup"));
		const bool bRecovered = Put(Bak, Good) && ReadSave(At) && bSavedFromBackup && Saved.Story.Money == 1200;
		Check(bRecovered, FString(Name) + TEXT(" file fell back to backup"));
		if (!bRecovered) continue;
		OwnBackup = SaveSource;
		Story = Saved.Story; Story.Money = 2400; Zone = Saved.Zone; Hero.At = Saved.At; Hero.Facing = Saved.Facing;
		Check(WriteSave(false, At) == ESaveResult::Written && Matches(Bak, Good), FString(Name) + TEXT(" file was repaired with the backup intact"));
		TArray<uint8> Previous;
		Check(FFileHelper::LoadFileToArray(Previous, *At) && ReadSave(At) && !bSavedFromBackup && Saved.Story.Money == 2400, TEXT("repaired main file loads"));
		OwnSave = SaveSource; Story.Money = 3600;
		Check(WriteSave(false, At) == ESaveResult::Written && Matches(Bak, Previous) && ReadSave(At) && Saved.Story.Money == 3600, TEXT("a normal write rotates the previous main into the backup"));
		UE_LOG(LogRemasterSaveCheck, Display, TEXT("%s case tested for refusal, backup recovery and repair"), Name);
	}
	// other games in the same file
	const int Items = Dex.Items.Num(); const auto Parked = [&](int Game, int Money) { FSaved P = Example; P.Story.Game = Game; P.Story.Money = Money; P.Zone = 9900062; P.Story.RestZone = 9900065; for (auto& M : P.Story.Party) M.Home = Game; return Pack(P, Items); };
	const auto Opens = [&](const FSaved& G, FSaved& Out) { FSaved Copy = G; return Unpack(Pack(Copy, Items), Out, Data, Dex); };
	FSaved Many = Example, Back; Many.Story.Parked = { Parked(250, 11), Parked(21, 12), Parked(8, 13) }; const TArray<uint8> ManyBytes = Pack(Many, Items);
	Check(Unpack(ManyBytes, Back, Data, Dex) && Back.Story.Parked == Many.Story.Parked && Pack(Back, Items) == ManyBytes && Back.Story.Party[0].Home == WHITE2, TEXT("three parked games come back byte for byte"));
	FSaved Inner; Check(GameOf(Many.Story.Parked[1]) == 21 && Unpack(Many.Story.Parked[1], Inner, Data, Dex, false) && Inner.Story.Money == 12 && Inner.Story.Party[0].Home == 21 && Inner.Zone == 9900062, TEXT("a parked game opens without its places"));
	Check(!Unpack(Many.Story.Parked[1], Inner, Data, Dex), TEXT("and not as one of this game's"));
	FSaved Harmed = Many; Harmed.Story.Parked[1].Last() ^= 1; FSaved HurtBack; Check(Opens(Harmed, HurtBack) && HurtBack.Story.Parked == Harmed.Story.Parked && !GameOf(HurtBack.Story.Parked[1]), TEXT("a broken parked game is kept, and the rest loads"));
	FSaved Twice = Many, Same = Many, Nested = Many, Strange = Many, None; Twice.Story.Parked.Add(Parked(20, 1)); Same.Story.Parked.Add(Parked(BLACK2, 1)); { FSaved Holds = Many; Holds.Story.Game = 3; Nested.Story.Parked = { Pack(Holds, Items) }; } Strange.Story.Game = 99;
	Check(!Opens(Twice, None), TEXT("the same game twice is refused")); Check(!Opens(Same, None), TEXT("the running one among the parked is refused")); Check(!Opens(Nested, None), TEXT("a game in a parked game is refused")); Check(!Opens(Strange, None), TEXT("an unknown game is refused"));
	FSaved Fourteen; Check(Unpack(Pack(Example, Items, 14), Fourteen, Data, Dex) && Fourteen.Story.Party[0].Home == WHITE2 && Fourteen.Story.Stored.FindRef(BOX_SIZE + 1).Home == WHITE2, TEXT("version 14: met in the game it is"));
	FSaved Thirteen; Check(Unpack(Pack(Example, Items, 13), Thirteen, Data, Dex) && Thirteen.Story.Party[0].Home == BLACK2, TEXT("version 13: met in Black 2"));
	{
		FSaved Full = Example; for (int i = 0; i < BOXES * BOX_SIZE; i++) Full.Story.Stored.Add(i, Sample); const double Since = FPlatformTime::Seconds(); FSaved Read;
		for (const int Game : { 250, 21, 8, 4, 3, 12 }) { FSaved P = Full; P.Story.Game = Game; P.Story.Parked.Reset(); Full.Story.Parked.Add(Pack(P, Items)); }
		const TArray<uint8> Big = Pack(Full, Items); Check(Unpack(Big, Read, Data, Dex) && Read.Story.Parked.Num() == 6, TEXT("seven full games")); UE_LOG(LogRemasterSaveCheck, Display, TEXT("seven games with full boxes: %d KB, %.0f ms"), Big.Num() / 1024, (FPlatformTime::Seconds() - Since) * 1000);
	}
	// one game's files for another's, ten times
	const int Zones = Data->GetObjectField(TEXT("scenes"))->Values.Num(); bool bLoads = true; const bool bOther = FPaths::DirectoryExists(FPaths::ProjectDir() / TEXT("extracted/standin"));
	for (int i = 0; i < 10 && bOther; i++) bLoads = bLoads && ReadGame(250) && Mine(62) == 9900062 && Data->GetObjectField(TEXT("scenes"))->HasField(TEXT("9900062")) && ReadGame(WHITE2) && !Block && Data->GetObjectField(TEXT("scenes"))->Values.Num() == Zones && StoryFiles.Num() == Tale->GetObjectField(TEXT("scripts"))->Values.Num();
	Check(bLoads, TEXT("ten times to the stand-in and back")); const FObj Was = Data; Check(!ReadGame(20) && !ReadGame(99) && Data == Was && !Block, TEXT("a game without files changes nothing"));
	{
		const FString At = Root / TEXT("test-missing.sav"); FSaved Gone = Example; Gone.Story.Game = 20; const TArray<uint8> Bytes = Pack(Gone, Items);
		Check(Put(At, Bytes) && Put(At + TEXT(".bak"), Good) && !ReadSave(At) && !SaveNotice.IsEmpty() && Matches(At, Bytes) && Matches(At + TEXT(".bak"), Good), TEXT("a save whose files are missing is left alone"));
	}
	const FString Future = Root / TEXT("test-newer.sav");
	const TArray<uint8> Newer = Pack(Example, Dex.Items.Num(), SAVE_VERSION + 1);
	Check(Put(Future, Newer) && Put(Future + TEXT(".bak"), Good) && !ReadSave(Future)
		&& !SaveNotice.IsEmpty() && WriteSave(true, Future) == ESaveResult::Newer && Matches(Future, Newer)
		&& Matches(Future + TEXT(".bak"), Good), TEXT("newer version refused and preserved"));
	UE_LOG(LogRemasterSaveCheck, Display, TEXT("newer version tested for refusal and preservation"));
	UE_LOG(LogRemasterSaveCheck, Display, TEXT("save check: %d wrong"), Wrong);
}
