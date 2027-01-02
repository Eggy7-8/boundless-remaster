// Black 2 and White 2 in one game: which one the save is (FStory::Game, the ROM's own number), White 2's colours, and the swap.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterVersion, Log, All);
bool ARemasterHUD::bWhite = false;

FLinearColor ARemasterHUD::Dye(FLinearColor In) const // Black 2's menus are night with aqua; White 2's are paper with coral. Everything else keeps its colour
{
	if (!bWhite || bPlain || (In.R <= 0 && In.G <= 0 && In.B <= 0)) return In; // black is a shadow or a fade
	const FColor C = In.CopyWithNewOpacity(1).ToFColorSRGB(); const FLinearColor Hsv = FLinearColor(C.R / 255.f, C.G / 255.f, C.B / 255.f).LinearRGBToHSV(); const float Hue = Hsv.R, Much = Hsv.G, Light = Hsv.B;
	FLinearColor To;
	const auto Of = [](float R, float G, float B) { return FLinearColor(FColor(R, G, B)); };
	if (Light < 0.27f || Much < 0.13f) { const float V = 250 - 222 * Light; To = Of(V, V * 0.985f, V * 0.955f); } // sheets become paper, pale ink becomes dark
	else if (Hue > 158 && Hue < 192) { const float Strong = FMath::Clamp((Light - 0.28f) / 0.5f, 0.f, 1.f); To = Of(FMath::Lerp(250, 219, Strong), FMath::Lerp(222, 68, Strong), FMath::Lerp(208, 52, Strong)); }
	else return In;
	To.A = In.A; return To;
}

void FDex::Versions(bool bWhite) // the tables are Boundless Black 2's; White 2 has its own Pokemon in the places of Black 2's (convert/white2_wild.json)
{
	TMap<int, FGrass>* Tables[] = { &Wild, &SurfWild, &FishWild, &DarkWild, &Shaking, &Rippling }; static TMap<int, FGrass> Black[6]; static TMap<int, int> Turns;
	if (!Turns.Num())
	{
		FString Text; FObj D; if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("convert/white2_wild.json")))) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D);
		if (!D) { UE_LOG(LogRemasterVersion, Error, TEXT("no list of White 2's wild Pokemon")); return; }
		for (const auto& P : D->GetObjectField(TEXT("map"))->Values) if (const int To = P.Value->AsNumber(); Kinds.IsValidIndex(To) && Pictures.Contains(To)) Turns.Add(FCString::Atoi(*FString(P.Key)), To);
		for (int i = 0; i < 6; i++) { Black[i] = *Tables[i]; for (int Cave = 537; Cave <= 542; Cave++) if (const FGrass* Same = Black[i].Find(Cave - 6)) { const FGrass Copy = *Same; Black[i].Add(Cave, Copy); } } // Reversal Mountain as in White 2: Boundless left its caves at the old game's levels
	}
	int Changed = 0; for (int i = 0; i < 6; i++) { *Tables[i] = Black[i]; if (bWhite) for (auto& Z : *Tables[i]) for (auto& Pool : Z.Value.Seasons) for (FMeet& M : Pool.Slots) if (const int* To = Turns.Find(M.Index)) { M.Index = *To; Changed++; } }
	UE_LOG(LogRemasterVersion, Display, TEXT("wild Pokemon of %s, %d places changed"), bWhite ? TEXT("White 2") : TEXT("Black 2"), Changed);
}

void ARemasterGame::TickVersion() // the title shows the saved game's, the field the running one's
{
	const int Is = bTitle ? (bSaved ? Saved.Story.Game : BLACK2) : Story.Game; ARemasterHUD::bWhite = Is == WHITE2;
	if (Is != WildOf) { WildOf = Is; Dex.Versions(Is == WHITE2); }
}

void ARemasterGame::SwapVersion() // only the number changes; the place is set up anew, so that the other version's people and things are there
{
	Story.Settle(); Story.Game = Story.Game == WHITE2 ? BLACK2 : WHITE2; TickVersion(); UE_LOG(LogRemasterVersion, Display, TEXT("the game is version %d now"), Story.Game);
	if (!Fight && !Runner.On() && !Staging) { Load(Zone, Hero.At, Hero.Facing); Fade = 1; }
}

void ARemasterGame::AskVersion()
{
	if (FFigure* F = Who(SWAPPER)) { F->Facing = Hero.Facing ^ 1; Pose(*F, false); }
	Question(EAsk::Version, FString::Printf(TEXT("There are two Unovas, side by side.\nShall I take you to %s?"), Story.Game == WHITE2 ? TEXT("Black 2") : TEXT("White 2")), { TEXT("Yes"), TEXT("No") }, 1, 1);
}
