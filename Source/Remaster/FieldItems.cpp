// Field use of the Bag's reusable machines, registered key items and consumables.
#include "RemasterGame.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/Archive.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterFieldItems, Log, All);

namespace
{
enum class EFit { Unable, Known, Able };
constexpr int ESCAPE_ROPE = 78;

int RepelLength(int Item)
{
	switch (Item)
	{
	case 76: return 200;
	case 77: return 250;
	case 79: return 100;
	default: return 0;
	}
}

int MachineBit(int Item)
{
	// The compatibility words put all 95 TMs before the six HMs.
	if (Item >= 328 && Item <= 419) return Item - 328;
	if (Item >= 618 && Item <= 620) return Item - 618 + 92;
	if (Item >= 420 && Item <= 425) return Item - 420 + 95;
	return INDEX_NONE;
}

EFit FitMachine(const FMon& M, int Move, int Bit, const uint32* Words)
{
	if (M.Moves.ContainsByPredicate([Move](const FSlot& Slot) { return Slot.Move == Move; })) return EFit::Known;
	return Words && Bit >= 0 && (Words[Bit / 32] & (uint32(1) << (Bit % 32))) ? EFit::Able : EFit::Unable;
}
}

void FieldItemSave(FArchive& Ar, FStory& S, uint32 Version)
{
	if (Version >= 10) Ar << S.RegisteredItem << S.RepelSteps;
	else if (Ar.IsLoading()) S.RegisteredItem = S.RepelSteps = 0;
}

void ARemasterGame::ReadFieldItems()
{
	FString Text; TArray<TSharedPtr<FJsonValue>> Species;
	const FString Path = FPaths::ProjectDir() / TEXT("extracted/data/pokemon.json");
	if (FFileHelper::LoadFileToString(Text, *Path) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Species))
	{
		MachineWords.SetNum(Species.Num());
		for (int i = 0; i < Species.Num(); ++i)
		{
			const FObj* Kind;
			const TArray<TSharedPtr<FJsonValue>>* Words;
			if (!Species[i]->TryGetObject(Kind) || !(*Kind)->TryGetArrayField(TEXT("machine_words"), Words) || Words->Num() != 4) continue;
			for (int j = 0; j < 4; ++j) MachineWords[i].Word[j] = uint32((*Words)[j]->AsNumber());
		}
	}
	else UE_LOG(LogRemasterFieldItems, Warning, TEXT("machine compatibility unavailable: run convert/data.py"));

	const auto ReadSprite = [&](const TCHAR* Key, int& Out)
	{
		int V = 0;
		if (Data->TryGetNumberField(Key, V) && V > 0
			&& Data->GetObjectField(TEXT("sprites"))->HasField(FString::FromInt(V))
			&& FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Boundless/materials/MI_sprite_%d"), V))) Out = V;
	};
	const auto ReadTune = [&](const TCHAR* Key, int& Out)
	{
		int V = -1;
		if (Data->TryGetNumberField(Key, V) && V >= 0
			&& FPaths::FileExists(FPaths::ProjectDir() / FString::Printf(TEXT("extracted/sound/%d.wav"), V))) Out = V;
	};
	ReadSprite(TEXT("cycling_sprite"), RidingSprite); ReadTune(TEXT("cycling_music"), RidingTune);
	ReadSprite(TEXT("surfing_sprite"), SurfingSprite); ReadTune(TEXT("surfing_music"), SurfingTune);
	ReadSprite(TEXT("fishing_sprite"), FishingSprite); ReadSprite(TEXT("smash_sprite"), SmashSprite);
}

int ARemasterGame::MachineMove(int Item) const
{
	const FObj* Machines; int Move = 0;
	if (MachineBit(Item) < 0 || !Tale->TryGetObjectField(TEXT("tms"), Machines)
		|| !(*Machines)->TryGetNumberField(FString::FromInt(Item), Move) || Move <= 0 || !Dex.Moves.IsValidIndex(Move)) return 0;
	return Move;
}

const TCHAR* ARemasterGame::MachineHint(const FMon& M) const
{
	if (Fight || Pocket != 2 || !Using) return nullptr;
	const int Move = MachineMove(Using), Bit = MachineBit(Using);
	const uint32* Words = MachineWords.IsValidIndex(M.Index) ? MachineWords[M.Index].Word : nullptr;
	switch (FitMachine(M, Move, Bit, Words))
	{
	case EFit::Able: return TEXT("Able");
	case EFit::Known: return TEXT("Already knows");
	default: return TEXT("Unable");
	}
}

void ARemasterGame::StartMachine(int Item)
{
	if (!MachineMove(Item) || !MachineWords.Num()) return Say({ TEXT("This machine can't be used right now.") });
	if (!Story.Party.Num()) return Say({ TEXT("You have no Pok\u00e9mon yet.") });
	Using = Item; bGive = false; Cursor = 0;
	Turn(EScreen::Party);
}

void ARemasterGame::TeachMachine()
{
	const FMon& M = Story.Party[Cursor];
	const int Move = MachineMove(Using), Bit = MachineBit(Using);
	if (!Move) return;
	const uint32* Words = MachineWords.IsValidIndex(M.Index) ? MachineWords[M.Index].Word : nullptr;
	switch (FitMachine(M, Move, Bit, Words))
	{
	case EFit::Known: return Say({ Dex.Name(M) + TEXT(" already knows\n") + Dex.Moves[Move].Name + TEXT(".") });
	case EFit::Unable: return Say({ Dex.Name(M) + TEXT(" can't learn\n") + Dex.Moves[Move].Name + TEXT(".") });
	case EFit::Able: bDone = true; return StartLesson(Cursor, Move);
	}
}

void ARemasterGame::AskKeyItem()
{
	const int Item = Goods()[InList];
	Question(EAsk::KeyItem, FString(), { TEXT("Use"), Story.RegisteredItem == Item ? TEXT("Deregister") : TEXT("Register"), TEXT("Cancel") }, 2);
}

void ARemasterGame::AnswerKeyItem()
{
	const TArray<int> Items = Goods();
	if (Pocket != 4 || !Items.IsValidIndex(InList)) return;
	const int Item = Items[InList];
	if (Chosen == 0) return UseFieldItem(Item);
	if (Chosen != 1) return;
	Story.RegisteredItem = Story.RegisteredItem == Item ? 0 : Item;
	Say({ Dex.Items[Item] + (Story.RegisteredItem ? TEXT(" was registered.") : TEXT(" was deregistered.")) });
	UE_LOG(LogRemasterFieldItems, Display, TEXT("registered key item: %d"), Story.RegisteredItem);
}

bool ARemasterGame::RegisteredShortcut()
{
	if (!Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("R"))) return false;
	if (Story.RegisteredItem && Story.Bag.FindRef(Story.RegisteredItem) > 0) UseFieldItem(Story.RegisteredItem);
	else Say({ TEXT("No key item is registered.") });
	return true;
}

int ARemasterGame::FieldSprite() const { return bFishing && FishingSprite ? FishingSprite : bSurfing && SurfingSprite ? SurfingSprite : bRiding && RidingSprite ? RidingSprite : Data->GetIntegerField(TEXT("hero")); }
int ARemasterGame::TuneOf(const FObj& S) { const TArray<TSharedPtr<FJsonValue>>* Four; return S->TryGetArrayField(TEXT("tunes"), Four) && Four->Num() == 4 ? int((*Four)[SeasonNow()]->AsNumber()) : S->GetIntegerField(TEXT("music")); } // the routes have a tune for each season
int ARemasterGame::FieldMusic() const { return bSurfing && SurfingTune >= 0 ? SurfingTune : bRiding && RidingTune >= 0 ? RidingTune : FieldTune; }

void ARemasterGame::DressHero()
{
	const int Sprite = FieldSprite();
	if (Hero.Sprite != Sprite)
	{
		Hero.Quad->DestroyComponent();
		if (Hero.Reflect) { Hero.Reflect->DestroyComponent(); Hero.Reflect = nullptr; }
		Dress(Hero, Sprite);
	}
}

bool ARemasterGame::IsFieldItem(int Item) const { return Item == ESCAPE_ROPE || (Item >= 445 && Item <= 447) || RepelLength(Item) > 0; }

void ARemasterGame::Dismount() { bRiding = false; DressHero(); if (RidingTune >= 0) Speaker->Music(FieldMusic(), true); }

void ARemasterGame::UseFieldItem(int Item)
{
	if (Story.Bag.FindRef(Item) <= 0 || (Item == 442 && OpenMap())) return; // 442: the Town Map
	if (Item == NAV_ITEM) return OpenNav();
	if (Item == MEDAL_ITEM && Medals) return OpenMedals();
	if (Item >= 445 && Item <= 447) { UseRod(Item); return; }
	if (Bicycle && Item == Bicycle)
	{
		if (!bOutside) return Say({ TEXT("You can't ride the Bicycle indoors.") });
		if (bSurfing) return Say({ TEXT("You can't ride the Bicycle while surfing.") });
		bRiding = !bRiding; DressHero();
		if (bRiding) { Speaker->Play(1375); Count(3); }
		if (RidingTune >= 0) Speaker->Music(FieldMusic(), true);
		UE_LOG(LogRemasterFieldItems, Display, TEXT("bicycle: %s"), bRiding ? TEXT("riding") : TEXT("dismounted"));
	}
	else if (const int Steps = RepelLength(Item))
	{
		if (Story.RepelSteps) return Say({ TEXT("A Repel is already in effect.") });
		Story.Bag.FindChecked(Item)--; Story.RepelSteps = Steps; bRepelExpired = false;
		Say({ Story.Name + TEXT(" used the ") + Dex.Items[Item] + TEXT(".") });
	}
	else return Say({ TEXT("You can't use that here.") });
	if (OnShow == EScreen::Bag) { Turn(EScreen::None); bMenu = false; }
}

bool ARemasterGame::RepelAllows(const FMon& Wild) const
{
	const FMon* Lead = Story.Party.FindByPredicate([](const FMon& M) { return M.Now > 0; });
	return !Story.RepelSteps || !Lead || Wild.Level >= Lead->Level;
}

void ARemasterGame::StepRepel()
{
	if (Story.RepelSteps > 0 && --Story.RepelSteps == 0) bRepelExpired = true;
}

void ARemasterGame::CheckFieldItems()
{
	int Wrong = 0;
	const auto Check = [&](bool bPass, const TCHAR* What)
	{
		if (!bPass) { ++Wrong; UE_LOG(LogRemasterFieldItems, Error, TEXT("%s"), What); }
	};
	FRandomStream Random(13);
	constexpr int TM = 410;
	const int Move = MachineMove(TM), Bit = MachineBit(TM);
	const int Species = MachineWords.IndexOfByPredicate([Bit](const FMachineBits& Bits) { return (Bits.Word[Bit / 32] & (uint32(1) << (Bit % 32))) != 0; });
	Check(Move > 0 && Species > 0 && Dex.Kinds.IsValidIndex(Species), TEXT("machine data"));
	if (Move > 0 && Species > 0 && Dex.Kinds.IsValidIndex(Species))
	{
		FMon M = Dex.Make(Species, 20, Random);
		M.Moves.Reset();
		Check(FitMachine(M, Move, Bit, MachineWords[Species].Word) == EFit::Able && FitMachine(M, Move, Bit, nullptr) == EFit::Unable, TEXT("machine compatibility"));
		Story.Party.Add(M); Story.Bag.Add(TM, 1); Pocket = 2;
		StartMachine(TM); TeachMachine();
		FMon& StudentMon = Story.Party[0];
		Check(StudentMon.Moves.Num() == 1 && FitMachine(StudentMon, Move, Bit, MachineWords[Species].Word) == EFit::Known && Story.Bag.FindRef(TM) == 1, TEXT("learning from a reusable machine"));
		StudentMon.Moves.Reset();
		for (int I = 1; StudentMon.Moves.Num() < 4 && Dex.Moves.IsValidIndex(I); ++I)
			if (I != Move && !Dex.KeepsMove(I) && Dex.Moves[I].PP > 0) StudentMon.Moves.Add({ I, Dex.Moves[I].PP });
		TeachMachine();
		Check(Lesson == Move && StudentMon.Moves.Num() == 4, TEXT("full moveset opens the shared lesson"));
		Dex.Learn(StudentMon, Move, 2);
		Check(StudentMon.Moves.Num() == 4 && StudentMon.Moves[2].Move == Move && Story.Bag.FindRef(TM) == 1, TEXT("replaced one move"));
	}
	if (MachineWords.IsValidIndex(7))
	{
		const int Cut = MachineMove(420), Surf = MachineMove(422);
		const FMon Squirtle = Dex.Make(7, 5, Random);
		Check(Cut > 0 && Surf > 0 && FitMachine(Squirtle, Cut, MachineBit(420), MachineWords[7].Word) == EFit::Unable
			&& FitMachine(Squirtle, Surf, MachineBit(422), MachineWords[7].Word) == EFit::Able, TEXT("HM compatibility follows the last TM"));
	}
	Check(Bicycle > 0, TEXT("bicycle data"));
	if (Bicycle > 0)
	{
		Story.Bag.Add(Bicycle, 1); Pocket = 4; InList = 0; Chosen = 1;
		AnswerKeyItem();
		Check(Story.RegisteredItem == Bicycle, TEXT("registered the key item"));
		AnswerKeyItem();
		Check(!Story.RegisteredItem, TEXT("deregistered the key item"));
		AnswerKeyItem();
	}
	Story.Bag.Add(79, 1); UseFieldItem(79);
	Check(Story.RepelSteps == 100 && Story.Bag.FindRef(79) == 0, TEXT("activated and consumed a Repel"));
	if (Story.Party.Num())
	{
		FMon Wild = Story.Party[0]; --Wild.Level;
		Check(!RepelAllows(Wild), TEXT("Repel blocks a lower-level encounter"));
		++Wild.Level;
		Check(RepelAllows(Wild), TEXT("Repel allows an equal-level encounter"));
	}
	StepRepel();
	FSaved SavedGame; SavedGame.Zone = 427; SavedGame.At = { 15, 58 }; SavedGame.Story = Story;
	FSaved Again, Old;
	Check(Unpack(Pack(SavedGame, Dex.Items.Num()), Again, Data, Dex) && Again.Story.RegisteredItem == Bicycle && Again.Story.RepelSteps == 99, TEXT("field state survives a version 10 save"));
	Check(Unpack(Pack(SavedGame, Dex.Items.Num(), 7), Old, Data, Dex) && !Old.Story.RegisteredItem && !Old.Story.RepelSteps, TEXT("version 7 save defaults"));
	UE_LOG(LogRemasterFieldItems, Display, TEXT("field items check: %d wrong"), Wrong);
}
