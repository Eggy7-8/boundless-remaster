#include "RemasterGame.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterController, Log, All);

bool ARemasterGame::IsControllerCheckpoint(const FString& Name) const
{
	if (Name == TEXT("Title")) return bTitle && !bAsked;
	if (Name == TEXT("TitleMenu")) return bTitle && bAsked;
	if (Name == TEXT("Keyboard")) return Staging && Staging->IsNaming();
	if (Name == TEXT("NameEntered")) return Staging && !Staging->IsNaming() && Story.Name.EndsWith(TEXT("9"));
	if (Name == TEXT("Opened")) return Zone == 428 && !bTitle && !Staging;
	if (Name == TEXT("Pause")) return bMenu;
	if (Name == TEXT("Free")) return !bTitle && !Staging && !Fight && !bMenu && OnShow == EScreen::None && !Runner.On() && !Pages.Num() && !Rows.Num();
	if (Name == TEXT("Battle")) return Fight && Board == EBoard::Commands && OnShow == EScreen::None && !Pages.Num();
	if (Name == TEXT("Moves")) return Fight && Board == EBoard::Moves;
	if (Name == TEXT("BattleBag")) return Fight && OnShow == EScreen::Bag;
	if (Name == TEXT("ShopList")) return OnShow == EScreen::Shop && !bShopCounter && !Rows.Num() && !Pages.Num();
	if (Name == TEXT("ShopCount")) return OnShow == EScreen::Shop && ShopCount > 0;
	if (Name == TEXT("ShopCounter")) return OnShow == EScreen::Shop && bShopCounter && Rows.Num() > 0;
	if (Name == TEXT("Bag")) return !Fight && OnShow == EScreen::Bag;
	if (Name == TEXT("Boxes")) return OnShow == EScreen::Boxes;
	if (Name == TEXT("Map")) return OnShow == EScreen::Map;
	if (Name == TEXT("Options")) return OnShow == EScreen::Options;
	if (Name == TEXT("Dex")) return OnShow == EScreen::Dex;
	if (Name == TEXT("Habitat")) return OnShow == EScreen::Habitat && !Nature.bIn;
	if (Name == TEXT("DexPage")) return OnShow == EScreen::DexPage;
	return false;
}

void ARemasterGame::ControllerStep(const FString& Token)
{
	const bool bCancel = Token.StartsWith(TEXT("JB:"));
	const FString Name = Token.Mid(bCancel ? 3 : 2);
	const bool bPassed = IsControllerCheckpoint(Name);
	if (!bPassed && Token[0] == 'J' && ++ControllerWait <= 75)
	{
		Script.Insert(Token, 0);
		ScriptKey = bPlayStationLayout != bCancel ? TEXT("Gamepad_FaceButton_Bottom") : TEXT("Gamepad_FaceButton_Right");
		Press(ScriptKey, true); ScriptWait = 0.05f;
		return;
	}
	ControllerWait = 0;
	if (bPassed) { UE_LOG(LogRemasterController, Display, TEXT("controller checkpoint %s passed"), *Name); }
	else
	{
		UE_LOG(LogRemasterController, Error, TEXT("controller checkpoint %s failed (zone %d, screen %d, battle screen %d, cursor %d, %d choices)"), *Name, Zone, int(OnShow), int(Board), Row, Rows.Num());
		Script = { TEXT("Q") };
	}
}
