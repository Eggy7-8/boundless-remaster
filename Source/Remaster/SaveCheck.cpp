#include "RemasterGame.h"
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
	const FString Future = Root / TEXT("test-newer.sav");
	const TArray<uint8> Newer = Pack(Example, Dex.Items.Num(), SAVE_VERSION + 1);
	Check(Put(Future, Newer) && Put(Future + TEXT(".bak"), Good) && !ReadSave(Future)
		&& !SaveNotice.IsEmpty() && WriteSave(true, Future) == ESaveResult::Newer && Matches(Future, Newer)
		&& Matches(Future + TEXT(".bak"), Good), TEXT("newer version refused and preserved"));
	UE_LOG(LogRemasterSaveCheck, Display, TEXT("newer version tested for refusal and preservation"));
	UE_LOG(LogRemasterSaveCheck, Display, TEXT("save check: %d wrong"), Wrong);
}
