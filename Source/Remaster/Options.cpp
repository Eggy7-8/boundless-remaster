// The options, out of the pause menu: Black 2's words (convert/options.py) in the pause menu's look. Kept for the machine, not in the save.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "EngineUtils.h"
#include "ImageUtils.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "HAL/FileManager.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/GameUserSettings.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterOptions, Log, All);
enum { ROW_SPEED, ROW_SCENES, ROW_STYLE, ROW_MUSIC, ROW_SOUNDS, ROW_SCREEN, ROW_FRAMES, ROW_BUTTONS, ROW_RUN, ROW_AVATAR, OPTIONS };

static bool Testing() { return FCString::Strifind(FCommandLine::Get(), TEXT("-Play=")) != nullptr; }
static const TCHAR* Section() { return Testing() ? TEXT("RemasterTest") : TEXT("Remaster"); } // tests never change the player's

FString ARemasterGame::Word(const TCHAR* Key) const { const FObj* Words; FString R; return Extra && Extra->TryGetObjectField(TEXT("words"), Words) && (*Words)->TryGetStringField(Key, R) ? R : FString(Key); }

UTexture2D* ARemasterGame::AvatarArt(int Sprite) const
{
	if (!Avatars.IsValidIndex(Avatar)) return nullptr;
	const FString BaseName = FPaths::ProjectDir() / TEXT("extracted/avatars") / Avatars[Avatar];
	const FString Suffix = Sprite == RidingSprite ? TEXT(".bike") : Sprite == SurfingSprite ? TEXT(".surf") : Sprite == FishingSprite ? TEXT(".fish") : TEXT("");
	const FString Path = BaseName + Suffix + TEXT(".png");
	static TMap<FString,UTexture2D*> Cache;
	if (UTexture2D** Found = Cache.Find(Path)) return *Found;
	UTexture2D* T = FPaths::FileExists(Path) ? FImageUtils::ImportFileAsTexture2D(Path) : nullptr;
	const int Size = Sprite == FishingSprite ? 64 : 32;
	const int Frames = Sprite == RidingSprite ? 16 : Sprite == SurfingSprite ? 4 : Sprite == FishingSprite ? 12 : 24;
	if (!T || T->GetSizeY() != Size || T->GetSizeX() != Size*Frames) return Cache.Add(Path,nullptr);
	T->Filter = TF_Nearest; T->AddressX = T->AddressY = TA_Clamp; T->SRGB = true; T->UpdateResource(); T->AddToRoot();
	return Cache.Add(Path,T);
}

bool ARemasterHUD::Self(const ARemasterGame& G, float Mid, float Feet, int Big, int Most, int Rows, float Light)
{
	if (!G.Avatars.IsValidIndex(G.Avatar)) return false; UTexture2D* T = ShinyPicture(TEXT("front ") + G.Avatars[G.Avatar], TEXT("title")); if (!T) return false;
	const int W = T->GetSizeX(), H = T->GetSizeY(), Wide = FMath::Min(W, Most), Tall = FMath::Min(H, Rows), From = (W - Wide) / 2;
	DrawTexture(T, FMath::RoundToFloat(Mid - Wide * Big / 2.f), Feet - Tall * Big, Wide * Big, Tall * Big, float(From) / W, 0, float(Wide) / W, float(Tall) / H, FLinearColor(Light, Light, Light)); return true;
}

void ARemasterGame::ReadOptions()
{
	const auto Number = [&](const TCHAR* Key, int& V, int Most) { GConfig->GetInt(Section(), Key, V, GGameUserSettingsIni); V = FMath::Clamp(V, 0, Most); }; const auto Flag = [&](const TCHAR* Key, bool& V) { GConfig->GetBool(Section(), Key, V, GGameUserSettingsIni); };
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(FPaths::ProjectDir() / TEXT("extracted/avatars/*.png")), true, false);
	Files.Sort(); Avatars = {TEXT("Nate")};
	for (const FString& File : Files) if (!FPaths::GetBaseFilename(File).Contains(TEXT("."))) Avatars.AddUnique(FPaths::GetBaseFilename(File));
	FString Selected; GConfig->GetString(Section(), TEXT("Avatar"), Selected, GGameUserSettingsIni); if (Testing()) FParse::Value(FCommandLine::Get(), TEXT("Avatar="), Selected);
	Avatar = FMath::Max(0, Avatars.IndexOfByKey(Selected));
	Number(TEXT("TextSpeed"), Options.Speed, 2); Number(TEXT("Music"), Options.Music, 10); Number(TEXT("Sounds"), Options.Sounds, 10); Number(TEXT("Frames"), Options.Frames, 2);
	Flag(TEXT("MoveScenes"), Options.bScenes); Flag(TEXT("SetStyle"), Options.bSet); Flag(TEXT("Window"), Options.bWindow); Flag(TEXT("PlayStationLayout"), bPlayStationLayout); Flag(TEXT("QuickRun"), Options.bQuickRun);
	Speaker->Loud(Options.Music, Options.Sounds); if (Options.bWindow && !Testing()) ShowWindow();
}

void ARemasterGame::WriteOptions() const
{
	const auto Number = [&](const TCHAR* Key, int V) { GConfig->SetInt(Section(), Key, V, GGameUserSettingsIni); }; const auto Flag = [&](const TCHAR* Key, bool V) { GConfig->SetBool(Section(), Key, V, GGameUserSettingsIni); };
	if (Avatars.IsValidIndex(Avatar)) GConfig->SetString(Section(), TEXT("Avatar"), *Avatars[Avatar], GGameUserSettingsIni);
	Number(TEXT("TextSpeed"), Options.Speed); Number(TEXT("Music"), Options.Music); Number(TEXT("Sounds"), Options.Sounds); Number(TEXT("Frames"), Options.Frames);
	Flag(TEXT("MoveScenes"), Options.bScenes); Flag(TEXT("SetStyle"), Options.bSet); Flag(TEXT("Window"), Options.bWindow); Flag(TEXT("PlayStationLayout"), bPlayStationLayout); Flag(TEXT("QuickRun"), Options.bQuickRun); GConfig->Flush(false, GGameUserSettingsIni);
	UE_LOG(LogRemasterOptions, Display, TEXT("options: speed %d, scenes %d, set %d, music %d, sounds %d, window %d, layout %d"), Options.Speed, Options.bScenes, Options.bSet, Options.Music, Options.Sounds, Options.bWindow, bPlayStationLayout);
}

void ARemasterGame::ShowWindow() const // three quarters of the monitor, or all of it without a border
{
	if (Testing()) return;
	UGameUserSettings* U = GEngine ? GEngine->GetGameUserSettings() : nullptr; if (!U) return;
	const FIntPoint All = U->GetDesktopResolution(); U->SetFullscreenMode(Options.bWindow ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
	U->SetScreenResolution(Options.bWindow ? All * 3 / 4 : All); U->ApplyResolutionSettings(false);
}

void ARemasterGame::EaseOff() // no more work for the graphics card than can be seen
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController(); const ARemasterHUD* Hud = P ? Cast<ARemasterHUD>(P->MyHUD) : nullptr;
	if (UGameViewportClient* V = GetWorld()->GetGameViewport()) V->bDisableWorldRendering = Hud && OnShow != EScreen::None && Hud->Covers == OnShow; // a full screen menu hides the world
	if (Testing() && !FParse::Param(FCommandLine::Get(), TEXT("Limit"))) return;
	static const float MOST[] = { 60, 120, 0 }; const float Want = FApp::HasFocus() || Testing() ? MOST[Options.Frames] : 20;
	static float Now = -1; if (Want != Now) GEngine->SetMaxFPS(Now = Want);
}

float ARemasterGame::Reads() const { const float Pace[] = { 28, 55, 110 }; return Running() ? 160 : Pace[Options.Speed]; }

void ARemasterGame::PlayOptions(int Along, int Across)
{
	Cursor = (Cursor + Along + OPTIONS) % OPTIONS;
	if (Cancel()) return Turn(EScreen::None);
	const bool bYes = Confirm(); const int By = Across ? Across : bYes ? 1 : 0; if (!By) return;
	const auto Step = [&](int& V, int Most) { V = bYes && !Across ? (V + 1) % (Most + 1) : FMath::Clamp(V + By, 0, Most); };
	const auto Pick = [&](bool& V) { V = bYes && !Across ? !V : By > 0; }; // the left one is false
	const FOptions Was = Options;
	switch (Cursor)
	{
	case ROW_AVATAR:
		Avatar = (Avatar + By + Avatars.Num()) % Avatars.Num();
		if (!bTitle && Hero.Quad && Hero.Look)
		{
			Hero.Quad->DestroyComponent();
			if (Hero.Reflect) { Hero.Reflect->DestroyComponent(); Hero.Reflect = nullptr; }
			Dress(Hero, FieldSprite());
		}
		break;
	case ROW_SPEED: Step(Options.Speed, 2); break;
	case ROW_SCENES: { bool bOff = !Options.bScenes; Pick(bOff); Options.bScenes = !bOff; break; }
	case ROW_RUN: { bool bOff = !Options.bQuickRun; Pick(bOff); Options.bQuickRun = !bOff; break; }
	case ROW_STYLE: Pick(Options.bSet); break;
	case ROW_MUSIC: Step(Options.Music, 10); break;
	case ROW_SOUNDS: Step(Options.Sounds, 10); break;
	case ROW_SCREEN: Pick(Options.bWindow); if (Options.bWindow != Was.bWindow) ShowWindow(); break;
	case ROW_FRAMES: Step(Options.Frames, 2); break;
	case ROW_BUTTONS: { bool bSide = !bPlayStationLayout; Pick(bSide); if (bSide == bPlayStationLayout) SwapButtons(); break; }
	}
	Speaker->Loud(Options.Music, Options.Sounds); if (Across) Speaker->Play(SE_MOVE); WriteOptions();
}

void ARemasterGame::PlayDebug(int Along, int Across) // season and time of day by hand, until the game is closed
{
	if (Along) Cursor = (Cursor + Along + 3) % 3;
	if (Cancel()) return Turn(EScreen::None);
	const int By = Across ? Across : Confirm() ? 1 : 0; if (!By) return;
	if (Cursor == 2) { Speaker->Play(SE_MOVE); return SwapVersion(); }
	int& V = Cursor ? DebugTime : DebugSeason; V = (V + By + 5) % 5; LitFor = -1; Speaker->Play(SE_MOVE);
	if (bOutside) for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UStaticMeshComponent*> Parts(*It); for (UStaticMeshComponent* C : Parts) ApplySeason(C, SeasonMats, true);
	}
}

// ---- drawing ----

static FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }

void ARemasterHUD::DrawSheet(int S, float X0, float Y0, const FString& Title, int Sign, const FString& Help) // what options, map and names stand on: the pause menu's sheet
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, Now = GetWorld()->GetTimeSeconds(); const auto Y = [&](float V) { return Y0 + V * S; };
	const FLinearColor Sheet = Ink(TEXT("101317")), Aqua = Ink(TEXT("5CCFC9")), Faint = Ink(TEXT("5CCFC9"), 0.3f); const int Grid = 16 * S;
	DrawRect(Ink(TEXT("0A0D10")), 0, 0, W, H); Covers = GetWorld()->GetAuthGameMode<ARemasterGame>()->OnShow;
	for (float V = FMath::Fmod(X0, float(Grid)); V < W; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), V, 0, S, H);
	for (float V = FMath::Fmod(Y0, float(Grid)); V < H; V += Grid) DrawRect(Ink(TEXT("5CCFC9"), 0.055f), 0, V, W, S);
	const float Drift = FMath::RoundToFloat(FMath::Fmod(Now * 3, 6.f));
	for (int y = 0; y < H; y += 2 * S) for (const float At : { X0 - 58 * S, W - X0 - 30 * S }) { const float Lean = FMath::FloorToFloat((H - y) / (4.f * S)) * S; DrawRect(Ink(TEXT("5CCFC9"), 0.07f), At + Lean - Drift * S, y, 30 * S, 2 * S); DrawRect(Faint, At + Lean - (Drift - 36) * S, y, S, 2 * S); }
	DrawRect(Sheet, 0, 0, W, Y(27)); DrawRect(Aqua, 0, Y(27), W, S); for (int i = 0; i < 4; i++) Slant(X0 + (12 + i * 7) * S, Y(8), 3 * S, 12, S, 6, Aqua);
	if (Sign >= 0) Icon(Sign, X0 + 46 * S, Y(6), S); Write(Title, X0 + (Sign >= 0 ? 67 : 48) * S, Y(6), S, 99, 1, true);
	DrawRect(Sheet, 0, Y(248), W, H - Y(248)); DrawRect(Ink(TEXT("1D6264")), 0, Y(248), W, S); Write(Help, X0 + (468 - Wide(Help)) * S, Y(251), S, 99, 1, true);
}

void ARemasterHUD::DrawOptions(const ARemasterGame& G, int S, float X0, float Y0)
{
	const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; }; const auto Put = [&](const FString& T, float Px, float Py, float A = 1) { Write(T, X(Px), Y(Py), S, 999, A, true); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("14181D")); const ARemasterGame::FOptions& O = G.Options;
	const bool bDebug = G.OnShow == EScreen::Debug;
	DrawSheet(S, X0, Y0, bDebug ? FString(TEXT("DEBUG")) : G.Word(TEXT("title")), DO_BUTTONS, G.Named(TEXT("\u2190 \u2192 Change   {btn:B} Back")));
	const FString Low = G.Named(G.bPlayStationLayout ? TEXT("{btn:A}") : TEXT("{btn:B}")), Side = G.Named(G.bPlayStationLayout ? TEXT("{btn:B}") : TEXT("{btn:A}"));
	struct FRow { FString Name; TArray<FString> Are; int Is; FString Said; };
	const TArray<FRow> Rows = bDebug ? TArray<FRow>{
		{ TEXT("SEASON"), { TEXT("REAL"), TEXT("SPRING"), TEXT("SUMMER"), TEXT("AUTUMN"), TEXT("WINTER") }, DebugSeason, TEXT("REAL follows the calendar.") },
		{ TEXT("TIME"), { TEXT("REAL"), TEXT("DAWN"), TEXT("DAY"), TEXT("DUSK"), TEXT("NIGHT") }, DebugTime, TEXT("REAL follows the clock.") },
		{ TEXT("VERSION"), { TEXT("BLACK 2"), TEXT("WHITE 2") }, G.Story.Game == WHITE2, TEXT("Swaps this game into the other one. In the\nmiddle of the story, a scene may get confused.") } } : TArray<FRow>{
		{ G.Word(TEXT("speed")), { G.Word(TEXT("slow")), G.Word(TEXT("mid")), G.Word(TEXT("fast")) }, O.Speed, G.Word(TEXT("speed_said")) },
		{ G.Word(TEXT("scene")), { G.Word(TEXT("on")), G.Word(TEXT("off")) }, !O.bScenes, G.Word(TEXT("scene_said")) },
		{ G.Word(TEXT("style")), { G.Word(TEXT("shift")), G.Word(TEXT("set")) }, O.bSet, G.Word(TEXT("style_said")) },
		{ TEXT("MUSIC"), {}, O.Music, TEXT("How loud the music is.") }, { G.Word(TEXT("sound")), {}, O.Sounds, TEXT("How loud effects and cries are.") },
		{ TEXT("SCREEN"), { TEXT("FULL"), TEXT("WINDOW") }, O.bWindow, TEXT("The whole monitor, or a window on it.") },
		{ TEXT("FRAME RATE"), { TEXT("60"), TEXT("120"), TEXT("NO LIMIT") }, O.Frames, TEXT("60 is easiest on the graphics card. No limit uses all of it.") },
		{ TEXT("BUTTONS"), { Low + TEXT(" CONFIRMS"), Side + TEXT(" CONFIRMS") }, !G.bPlayStationLayout, G.Named(TEXT("{btn:A} confirms, {btn:B} goes back and runs.")) },
		{ TEXT("QUICK RUN"), { G.Word(TEXT("on")), G.Word(TEXT("off")) }, !O.bQuickRun, G.Named(TEXT("In wild battles, {btn:X} runs at once.")) },
		{ TEXT("AVATAR"), { G.Avatars[G.Avatar] }, 0, TEXT("Choose your overworld trainer.") } };
	for (int i = 0; i < Rows.Num(); i++)
	{
		const auto& R = Rows[i]; const bool bOn = i == G.Cursor; const float Px = bOn ? 24 : 32, Py = 30 + i * 35 / 2; const int Wd = bOn ? 432 : 416;
		Slant(X(Px + 2), Y(Py + 3), Wd * S, 15, S, 8, Ink(TEXT("000000"), 0.5f)); Slant(X(Px), Y(Py), Wd * S, 15, S, 8, bOn ? Ink(TEXT("1B4A4D")) : Sheet); DrawRect(bOn ? Aqua : Deep, X(Px), Y(Py + 15), Wd * S, (bOn ? 2 : 1) * S);
		if (bOn) Slant(X(Px), Y(Py), 6 * S, 15, S, 8, Aqua);
		Put(R.Name, 54, Py, bOn ? 1 : 0.8f);
		if (R.Are.Num()) { const int Cell = 240 / R.Are.Num(); for (int k = 0; k < R.Are.Num(); k++) { const bool bIs = k == R.Is; const float At = 192 + k * Cell; if (bIs) { Slant(X(At), Y(Py + 1), (Cell - 6) * S, 13, S, 6, bOn ? Lit : Deep); } Put(R.Are[k], At + (Cell - Wide(R.Are[k])) / 2, Py, bIs ? 1 : 0.4f); } }
		else { for (int k = 0; k < 10; k++) Slant(X(194 + k * 20), Y(Py + 3), 13 * S, 10, S, 5, k < R.Is ? bOn ? Aqua : Lit : Ink(TEXT("5CCFC9"), 0.13f)); const FString N = FString::FromInt(R.Is); Put(N, 424 - Wide(N), Py, bOn ? 1 : 0.8f); }
	}
	Panel(X(24), Y(207), 432, 38, S, FIntVector4(3, 8, 3, 8), Ink(TEXT("101317")), Deep); if (Rows.IsValidIndex(G.Cursor)) Put(Rows[G.Cursor].Said, 36, 209);
	if (!bDebug && G.Cursor == ROW_AVATAR) if (UTexture2D* T = G.AvatarArt(231)) // the whole trainer, in a window that opens over the rows
	{
		Panel(X(330), Y(29), 128, 155, S, FIntVector4(3, 14, 3, 14), Ink(TEXT("101317")), Aqua); for (int i = 0; i < 4; i++) Slant(X(336 + i * 7), Y(172), 3 * S, 8, S, 4, Deep);
		const int Frame = 3 + int(GetWorld()->GetTimeSeconds()*5) % 3;
		Self(G, X(376), Y(182), S, 88, 150); DrawTexture(T, X(422), Y(148), 32*S, 32*S, Frame/24.f, 0, 1.f/24, 1, FLinearColor::White);
	}
	if (G.Wipe < 1) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, Canvas->SizeX, Canvas->SizeY);
}
