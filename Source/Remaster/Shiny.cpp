// Shiny Pokemon: their pictures, which convert/battle.py and walk.py leave in extracted/shiny as they are to be shown, and the check of who becomes one.
#include "RemasterGame.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterShiny, Log, All);

UTexture2D* ShinyPicture(const FString& Name, const TCHAR* Folder) // 498f, 498b, w498; also the faces of calls; read when it is first needed, and kept
{
	static TMap<FString, UTexture2D*> All; if (UTexture2D** Has = All.Find(Name)) return *Has;
	UTexture2D* T = FImageUtils::ImportFileAsTexture2D(FPaths::ProjectDir() / TEXT("extracted") / Folder / Name + TEXT(".png"));
	if (T) { T->Filter = TF_Nearest; T->AddressX = T->AddressY = TA_Clamp; T->SRGB = true; T->UpdateResource(); T->AddToRoot(); } else UE_LOG(LogRemasterShiny, Warning, TEXT("no picture %s in %s"), *Name, Folder);
	return All.Add(Name, T);
}

void Dye(UMaterialInstanceDynamic* Look, const FMon& M, const FString& Name) { if (M.bShiny && Look) if (UTexture2D* T = ShinyPicture(Name)) Look->SetTextureParameterValue(TEXT("Tex"), T); }

void ARemasterGame::CheckShiny()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, int Got, int Low, int High) { if (Got < Low || Got > High) { Wrong++; UE_LOG(LogRemasterShiny, Error, TEXT("check: %s is %d, not %d to %d"), What, Got, Low, High); } };
	const auto Of = [&](int Tries, TFunctionRef<bool()> One) { int N = 0; for (int i = 0; i < Tries; i++) N += One(); return N; };
	const FStory Kept = Story; const int Was = Zone; Zone = 437; const int Kind = NavKinds(false)[0]; int Stars = 0; Story = FStory();
	OwnRules(); Is(TEXT("shiny ones of 163,840 wild ones"), Of(163840, [&] { return Dex.Meet(Luck, 437).bShiny; }), 4, 40);
	Story.Bag.Add(SHINY_CHARM, 1); OwnRules(); Is(TEXT("and with the Shiny Charm"), Of(163840, [&] { return Dex.Meet(Luck, 437).bShiny; }), 33, 92); Story.Bag.Reset(); OwnRules();
	const auto InChain = [&](int Level, int Chain) { Story.Sought.Add(Kind, Level); Story.ChainKind = Kind; Story.Chain = Chain; return Of(40960, [&] { return NavMeet(Kind, false, Stars).bShiny; }); }; // 10 for each roll, and 5 for the usual one
	Is(TEXT("by the DexNav at first"), InChain(0, 0), 0, 16); Is(TEXT("at search level 100"), InChain(100, 0), 35, 97); Is(TEXT("in a chain of 50"), InChain(100, 49), 66, 146); Is(TEXT("in a chain of 100"), InChain(100, 99), 133, 240);
	Story.Care.Resident[0] = Dex.Make(504, 9, Luck); Story.Care.Resident[1] = Dex.Make(504, 9, Luck); Is(TEXT("of 81,920 Eggs"), Of(81920, [&] { Story.Care.Seed = Luck.RandRange(1, MAX_int32 - 1); return Story.Bred(Dex).bShiny; }), 1, 24);
	Is(TEXT("Trainers'"), Of(500, [&] { return Dex.Team(1 + Luck.RandHelper(600)).ContainsByPredicate([](const FMon& M) { return M.bShiny; }); }), 0, 0);
	int None = 0; for (const auto& P : Dex.Pictures) for (const TCHAR* Side : { TEXT("f"), TEXT("b") }) None += !FPaths::FileExists(FPaths::ProjectDir() / FString::Printf(TEXT("extracted/shiny/%d%s.png"), P.Key, Side)); Is(TEXT("missing pictures"), None, 0, 0);
	Story = Kept; Zone = Was; UE_LOG(LogRemasterShiny, Display, TEXT("shiny check, %d Pokemon with pictures: %d wrong"), Dex.Pictures.Num(), Wrong);
}
