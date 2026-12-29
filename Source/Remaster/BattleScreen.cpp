// A battle on the screen: plays what the rules in Battle.cpp leave to show, in a clearing in the woods (convert/clearing.py).
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterBattle, Log, All);

namespace
{
const FVector ARENA(0, 0, 0);
const FVector SPOTS[2] = { FVector(-165, 0, 0), FVector(120, -760, 0) }; // as in convert/clearing.py; the player's Pokemon, the wild one
constexpr float PIXEL = 5;                                  // cm to a pixel of a Pokemon's picture
constexpr float LOW = 6, NARROW = 35; const FVector EYE(0, 640, 230); // the camera: down, upright angle of view, place
constexpr float FLY = 0.55f, CLOSE = 0.35f, SHAKE = 0.6f;   // seconds of a thrown ball
const TCHAR* COLOURS[] = { TEXT("A8A77A"), TEXT("C22E28"), TEXT("A98FF3"), TEXT("A33EA1"), TEXT("E2BF65"), TEXT("B6A136"), TEXT("A6B91A"), TEXT("735797"), TEXT("B7B7CE"),
	TEXT("EE8130"), TEXT("6390F0"), TEXT("7AC74C"), TEXT("F7D02C"), TEXT("F95587"), TEXT("96D9D6"), TEXT("6F35FC"), TEXT("705746"), TEXT("D685AD") }; // of the types, in the ROM's order
const FDex::FPicture StandIn = { FIntPoint(32, 40), FIntRect(0, 0, 32, 40) };
const FDex::FPicture& PictureOf(const FDex& Dex, int Index, int Who)
{
	const auto* Pair = Dex.Pictures.Find(Index); return Pair && Pair->IsValidIndex(1 - Who) ? (*Pair)[1 - Who] : StandIn;
}
FLinearColor Colour(const TCHAR* Hex) { return FLinearColor(FColor::FromHex(Hex)); }
FQuat Upright(float Tilt = 0) { return FRotationMatrix::MakeFromXZ(FVector(FMath::Cos(Tilt), 0, FMath::Sin(Tilt)), FVector(0, 1, 0)).ToQuat(); }
}

FVector ARemasterGame::Spot(int Who, float Up) const { return ARENA + SPOTS[Who] + FVector(0, 0, Up); }

UStaticMeshComponent* ARemasterGame::Figure(const FString& Name)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Stage); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Stage->GetRootComponent());
	C->SetStaticMesh(Plane); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bCastShadowAsTwoSided = true; C->SetVisibility(false);
	if (!Name.IsEmpty()) C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/MI_mon_%s.MI_mon_%s"), *Name, *Name))); C->RegisterComponent(); return C;
}

void ARemasterGame::Clearing() // the battle's own stage; the zone's waits, hidden
{
	FieldLook = Camera->PostProcessSettings; Field = Stage; Field->SetActorHiddenInGame(true); Stage = GetWorld()->SpawnActor<AActor>(); Stage->SetRootComponent(NewObject<USceneComponent>(Stage, TEXT("Root"))); Stage->GetRootComponent()->RegisterComponent();
	{ TGuardValue<bool> Outdoors(bOutside, true); Light(); }
	Stage->FindComponentByClass<UExponentialHeightFogComponent>()->SetVisibility(false); // so low, the camera looks through too much of it
	auto* Sun = Stage->FindComponentByClass<UDirectionalLightComponent>(); Sun->SetRelativeRotation(FRotator(-40, -36, 0));
	FPostProcessSettings& P = Camera->PostProcessSettings; P.bOverride_ColorSaturation = true; P.ColorSaturation = FVector4(1, 1, 1, 0.9f);
	UStaticMeshComponent* Woods = NewObject<UStaticMeshComponent>(Stage); Woods->SetMobility(EComponentMobility::Movable); Woods->SetupAttachment(Stage->GetRootComponent()); Woods->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Woods->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Boundless/meshes/clearing.clearing"))); Woods->SetRelativeLocation(ARENA); Woods->bCastShadowAsTwoSided = true; Woods->RegisterComponent();
	Above = Woods->CreateDynamicMaterialInstance(Woods->GetMaterialIndex(TEXT("clearing_sky"))); SunScale = 3.6f / 2.6f; SkyScale = 1.5f / 1.6f; Daylight();
}

void ARemasterGame::Seek() // out of the menu; and again when the question of a player without a Pokemon is answered
{
	if (bLending) { bLending = false; if (!Chosen) return; Lent = { Dex.Make(Chosen, 5, Luck) }; LentBag = { { 4, 5 } }; }
	else if (!Story.Party.Num())
	{
		TArray<FString> Names = { TEXT("Not now") }; TArray<int> Numbers = { 0 }; for (int K : Dex.Starters) { Names.Insert(Dex.Kinds[K].Name, Names.Num() - 1); Numbers.Insert(K, Numbers.Num() - 1); }
		Say({ TEXT("Nate has no Pok\u00E9mon yet.\nBorrow one for this battle?") }); Ask(Names, Numbers, 0, 0); bLending = true; return;
	}
	FParse::Value(FCommandLine::Get(), TEXT("-Foe="), Foe); // for tests
	Turning = 1; bWon = false; Speaker->Music(Tune(), false, 0);
}

int ARemasterGame::Tune() const { return !Foe ? TUNE_WILD : Dex.Trainers[Foe].Name == TEXT("Hugh") ? TUNE_RIVAL : Dex.Trainers[Foe].Kind == TEXT("Leader") ? TUNE_LEADER : TUNE_TRAINER; }

void ARemasterGame::Settle() // the money of a battle that is over; still to be said
{
	const auto Tell = [&](const TCHAR* What, int Sum) { FSaid P = Dex.Said[What]; for (FString& S : P) { S.ReplaceInline(TEXT("{w0}"), TEXT("Nate")); S.ReplaceInline(TEXT("{w1}"), *FString::FromInt(Sum)); } Fight->Shows.Add({ EShow::Say, 0, 0, 0, P }); };
	if (Fight->End == FBattle::EEnd::Won && Foe) { const FTrainer& T = Dex.Trainers[Foe]; const int Sum = T.Money * 4 * T.Team.Last()[1]; Story.Money += Sum; Tell(TEXT("won"), Sum); }
	if (Fight->End != FBattle::EEnd::Lost || Lent.Num()) return;
	const int By[] = { 8, 16, 24, 36, 48, 64, 80, 100, 120 }; int Level = 1; for (const FMon& M : Story.Party) Level = FMath::Max(Level, M.Level);
	const int Sum = FMath::Min(Story.Money, Level * By[FMath::Min(8, Story.Badges.Num())]); Story.Money -= Sum; Tell(Foe ? TEXT("paid") : TEXT("panic"), Sum); Tell(TEXT("lost"), 0);
}

void ARemasterGame::Wake() // after a lost battle, where they were healed last
{
	for (FMon& M : Story.Party) Dex.Heal(M);
	Going = Story.RestZone; Arrive = Story.RestAt; ArriveFacing = SOUTH;
}

void ARemasterGame::Open()
{
	const int Seed = Luck.RandHelper(1 << 30); Fight = Foe ? MakeUnique<FBattle>(Dex, Team(), Foe, Seed) : MakeUnique<FBattle>(Dex, Team(), bMet ? Met : Dex.Meet(Luck, Zone), Seed); bMet = false;
	Clearing(); // shortcut: also in caves, rooms and on beaches; when the story gets to one
	for (int Who = 0; Who < 2; Who++) { FFighter& F = Fighters[Who]; F = FFighter(); F.Earth = Figure(TEXT("stand")); F.Earth->SetRelativeLocationAndRotation(Spot(Who, 2) - FVector(0, 20, 0), FRotator::ZeroRotator); F.Earth->SetRelativeScale3D(Who ? FVector(3.1f, 3.1f, 1) : FVector(3.5f, 3.5f, 1)); F.Earth->SetCastShadow(false); F.Earth->SetVisibility(true); }
	Face = nullptr; if (Foe && Dex.Faces.Contains(Dex.Trainers[Foe].Look)) { const int Look = Dex.Trainers[Foe].Look; Face = Figure(FString::Printf(TEXT("t%d"), Look)); Face->CreateDynamicMaterialInstance(0)->SetScalarParameterValue(TEXT("Frames"), Dex.Faces[Look][0].Frames); FaceAt = 2; FaceTo = FaceTime = 0; }
	Ball = Figure(TEXT("ball")); BallTime = -1; Board = EBoard::None; Showing = 0; Beat = 0.5f; Rest = 0; FMemory::Memzero(Picked); Pages.Reset(); Log.Reset();
	Hero.Quad->SetHiddenInGame(true); for (FFigure& F : People) F.Quad->SetHiddenInGame(true);
	UE_LOG(LogRemasterBattle, Display, TEXT("%s %s, level %d, %d HP, against %s, level %d"), Foe ? *Dex.Trainers[Foe].Name : TEXT("wild"), *Dex.Name(Fight->Wild), Fight->Wild.Level, Fight->Wild.Now, *Dex.Name(Fight->Mon(0)), Fight->Mon(0).Level);
}

void ARemasterGame::Close()
{
	const TCHAR* Ends[] = { TEXT("no"), TEXT("won"), TEXT("lost"), TEXT("away"), TEXT("caught") };
	if (Fight->End == FBattle::EEnd::Caught && !Lent.Num() && Story.Party.Num() < 6) { Story.Party.Add(Fight->Wild); }
	bWon = Fight->End == FBattle::EEnd::Won; if (Fight->End == FBattle::EEnd::Lost && !Foe && !Lent.Num()) Wake(); // against a trainer the story goes on first
	const FMon& M = Team()[0]; UE_LOG(LogRemasterBattle, Display, TEXT("battle over: %s; first is %s, level %d, %d of %d HP; %d in the party, %d balls"), Ends[(int)Fight->End], *Dex.Name(M), M.Level, M.Now, Dex.Most(M), Story.Party.Num(), Story.Bag.FindRef(4));
	for (FFighter& F : Fighters) { if (F.Quad) F.Quad->DestroyComponent(); F.Earth->DestroyComponent(); F = FFighter(); }
	Speaker->Music(FieldTune, true);
	Stage->Destroy(); Stage = Field; Field = nullptr; Stage->SetActorHiddenInGame(false); Above = nullptr; SunScale = SkyScale = 1; LitFor = -1; Camera->PostProcessSettings = FieldLook; Ball = Face = nullptr; Fight.Reset(); Foe = 0; Lent.Reset(); Pages.Reset(); Board = EBoard::None;
	Hero.Quad->SetHiddenInGame(false); for (FFigure& F : People) F.Quad->SetHiddenInGame(false);
}

// ---- time ----

void ARemasterGame::Play(float Seconds)
{
	Clock += Seconds; Stand(Seconds); const FFighter& Own = Fighters[0];
	if (bWon) Speaker->Music(!Foe ? TUNE_WON : Tune() == TUNE_LEADER ? TUNE_BEAT_LEADER : TUNE_BEAT); else if (Own.Quad && Own.Mon.Now > 0 && Own.Hp * 5 <= Dex.Most(Own.Mon)) Speaker->Music(TUNE_PINCH, false, 0.1f); else Speaker->Music(Tune(), true, 0.1f);
	if (Pages.Num())
	{
		const bool bAll = Shown >= Letters(Pages[Page]), bPress = Confirm() || Cancel(); Shown = bPress ? 9999 : Shown + Seconds * 55; if (!bAll) return;
		if (!bPress && (Rest += Seconds) < 0.6f) return; // goes on by itself, as battles do
		Rest = 0; if (++Page < Pages.Num()) { Shown = 0; Log.Add({ Pages[Page] }); return; }
		Pages.Reset(); if (Lesson || OnShow != EScreen::None || Board != EBoard::None) return;
	}
	if (Lesson) return PlayLesson();
	if (OnShow != EScreen::None) { Wipe = FMath::Min(1.f, Wipe + Seconds * 6); return PlayScreen(); }
	Beat -= Seconds; while (Beat <= 0 && !Lesson && !Pages.Num() && Showing < Fight->Shows.Num()) Show(Fight->Shows[Showing++]);
	if (Beat > 0 || Lesson || Pages.Num()) return;
	if (Fight->End != FBattle::EEnd::No) { Turning = -1; return; }
	if (Board == EBoard::None) { Board = Fight->bMustSwitch ? EBoard::Party : Fight->bOffers ? EBoard::Offer : EBoard::Commands; Row = FMath::Max(0, Cells().IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); return; }
	Choose();
}

void ARemasterGame::Show(const FShow& S)
{
	FFighter& F = Fighters[S.Who]; const auto Part = [&](int Exp) { const TArray<int>& G = Dex.Growth[Dex.Kinds[F.Mon.Index].Growth]; const int L = F.Mon.Level; return L >= 100 ? 0 : FMath::Clamp(float(Exp - G[L]) / (G[L + 1] - G[L]), 0.f, 1.f); }; const auto Shine = [&](int Row) { F.Effect = Row; F.EffectTime = 0; };
	switch (S.What)
	{
	case EShow::Say: if (Fight->End == FBattle::EEnd::Away) Speaker->Play(SE_FLEE);
	{ const FShow* Then = Showing < Fight->Shows.Num() ? &Fight->Shows[Showing] : nullptr; Say(S.Pages); Rest = 0; Log.Add({ Pages[0], Then && Then->What == EShow::Act ? Then->Who : -1 }); } for (const FString& P : S.Pages) UE_LOG(LogRemasterBattle, Display, TEXT("  %s"), *P.Replace(TEXT("\n"), TEXT(" "))); break;
	case EShow::Come:
	{
		if (S.Who) FaceTo = 1; // steps back, and stays
		if (!S.Who || Foe) Speaker->Play(SE_OUT);
		Speaker->Cry(S.Mon.Index);
		F.Mon = S.Mon; F.Hp = S.Mon.Now; F.Exp = F.ExpTo = Part(S.Mon.Exp); F.Size = S.Who && !Foe; F.SizeTo = 1; F.Effect = -1; F.Sunk = F.SunkTo = 0; if (F.Quad) F.Quad->DestroyComponent();
		const FDex::FPicture& Q = PictureOf(Dex, F.Mon.Index, S.Who);
		F.Quad = Figure(&Q == &StandIn ? FString() : FString::Printf(TEXT("%d%s"), F.Mon.Index, S.Who ? TEXT("f") : TEXT("b")));
		F.Look = &Q == &StandIn ? nullptr : F.Quad->CreateDynamicMaterialInstance(0); if (F.Look) F.Look->SetScalarParameterValue(TEXT("Frames"), Q.Frames);
		Beat = F.Size ? 0.1f : 0.4f; break;
	}
	case EShow::Beaten: FaceTo = 0; Beat = 0.4f; break;
	case EShow::Leave: F.SizeTo = 0; Beat = 0.35f; break;
	case EShow::Act: Speaker->Move(S.Move); F.Act = 1; F.Type = S.A; F.Category = S.B; Beat = S.B == 2 ? 0.5f : 0.3f; break;
	case EShow::Hit: Speaker->Play(S.A > 16 ? SE_STRONG : S.A < 16 ? SE_WEAK : SE_HIT); F.Hurt = 1; Shine(Fighters[!S.Who].Type); Beat = 0.35f; break;
	case EShow::Stat: Shine(S.A ? 20 : 21); Beat = 0.35f; break;
	case EShow::Hp: if (S.A > F.Mon.Now) { Shine(19); Speaker->Play(SE_HEAL); } Beat = 0.25f + FMath::Abs(F.Hp - S.A) / Dex.Most(F.Mon) / 1.5f; F.Mon.Now = S.A; break;
	case EShow::Status: F.Mon.Status = (EStatus)S.A; break;
	case EShow::Faint: Speaker->Play(SE_FAINT); bWon |= S.Who == 1 && Fight->End == FBattle::EEnd::Won; F.SunkTo = 1; Beat = 0.5f; break;
	case EShow::Ball: Speaker->Play(SE_THROW); BallTime = 0; BallShakes = S.A; bBallHolds = S.B != 0; Beat = FLY + CLOSE + SHAKE * S.A + 0.4f; break;
	case EShow::Caught: bWon = true; Speaker->Play(JINGLE_CAUGHT, true); break;
	case EShow::Exp: F.ExpTo = Part(S.A); Beat = 0.2f + FMath::Abs(F.ExpTo - F.Exp) * 0.7f; break;
	case EShow::Level: Speaker->Play(JINGLE_LEVEL, true); F.Mon = S.Mon; F.Hp = S.Mon.Now; F.Exp = F.ExpTo = 0; break;
	case EShow::Learn: StartLesson(S.A, S.B); break;
	}
}

void ARemasterGame::Stand(float Seconds)
{
	const auto To = [&](float& V, float Goal, float Rate) { V = FMath::FInterpConstantTo(V, Goal, Seconds, Rate); };
	if (BallTime >= 0)
	{
		BallTime += Seconds; const float Shaken = BallTime - FLY - CLOSE, Whole = SHAKE * BallShakes; const auto Past = [&](float T) { return BallTime >= T && BallTime - Seconds < T; }; Fighters[1].SizeTo = BallTime > FLY && (bBallHolds || Shaken < Whole);
		const float T = FMath::Min(1.f, BallTime / FLY), Tilt = Shaken > 0 && Shaken < Whole ? FMath::Sin(FMath::Fmod(Shaken, SHAKE) / SHAKE * 2 * PI) * 0.5f : 0; Fighters[1].SizeTo = BallTime < FLY || (!bBallHolds && Shaken >= Whole);
		if (Past(FLY)) Speaker->Play(SE_INTO);
		for (int i = 0; i < BallShakes; i++) if (Past(FLY + CLOSE + SHAKE * i)) Speaker->Play(SE_SHAKE);
		if (!bBallHolds && Past(FLY + CLOSE + Whole)) Speaker->Play(SE_OUT);
		const float Drop = FMath::Clamp((BallTime - FLY) / CLOSE, 0.f, 1.f), Side = 9 * PIXEL;
		const FVector P = FMath::Lerp(Spot(0, 150), Spot(1, 90), T) + FVector(Tilt * 12, 0, FMath::Sin(PI * T) * 130 - Drop * Drop * (90 - Side / 2)) + FVector(0, 12, 0);
		Ball->SetRelativeTransform(FTransform(Upright(T < 1 ? -T * 4 * PI : Tilt), P, FVector(Side, Side, 100) / 100)); Ball->SetVisibility(bBallHolds || Shaken < Whole);
	}
	if (Face)
	{
		To(FaceAt, FaceTo, 2.5f); FaceTime += Seconds * 60; const FDex::FPicture& Q = Dex.Faces[Dex.Trainers[Foe].Look][0]; const float Tall = PIXEL / FMath::Cos(FMath::DegreesToRadians(LOW)); // moves once, then stands
		Cast<UMaterialInstanceDynamic>(Face->GetMaterial(0))->SetScalarParameterValue(TEXT("Frame"), Q.At(FMath::Min(FaceTime, Q.Long - 1.f)));
		FVector P = Spot(1, (Q.Box.Max.Y - Q.Size.Y / 2.f) * Tall); const float Back = FMath::Min(FaceAt, 1.f); P += FVector(190 * Back + 1400 * (FaceAt - Back), -330 * Back, 0); P.X -= ((Q.Box.Min.X + Q.Box.Max.X) / 2.f - Q.Size.X / 2.f) * PIXEL;
		Face->SetRelativeTransform(FTransform(Upright(), P, FVector(Q.Size.X * PIXEL, Q.Size.Y * Tall, 100) / 100)); Face->SetVisibility(true);
	}
	for (int Who = 0; Who < 2; Who++)
	{
		FFighter& F = Fighters[Who]; if (!F.Quad) continue;
		To(F.Hp, F.Mon.Now, Dex.Most(F.Mon) * 1.5f); To(F.Exp, F.ExpTo, 1.5f); To(F.Size, F.SizeTo, 4); To(F.Sunk, F.SunkTo, 2.5f); To(F.Act, 0, F.Category == 2 ? 2 : 3.3f); To(F.Hurt, 0, 3); F.EffectTime += Seconds;
		const FDex::FPicture& Q = PictureOf(Dex, F.Mon.Index, Who); const FIntRect& Box = Q.Box; const float Tall = PIXEL * F.Size / FMath::Cos(FMath::DegreesToRadians(LOW)), Wide = PIXEL * F.Size;
		if (F.Mon.Status != EStatus::Frozen && F.SunkTo == 0) F.Time += Seconds * (F.Mon.Status == EStatus::Well ? 60 : 30); // slower when it is not well
		if (F.Look) F.Look->SetScalarParameterValue(TEXT("Frame"), Q.At(F.Time));
		FVector P = Spot(Who, (Box.Max.Y - Q.Size.Y / 2.f) * Tall - F.Sunk * Box.Height() * Tall * 1.2f); P.X -= ((Box.Min.X + Box.Max.X) / 2.f - Q.Size.X / 2.f) * Wide;
		const float Swing = FMath::Sin(PI * F.Act); if (F.Category == 1) P += (SPOTS[!Who] - SPOTS[Who]) * Swing * 0.22f; else P.Z += FMath::Abs(FMath::Sin(2 * PI * F.Act)) * 14;
		P.X += FMath::Sin(Clock * 60) * 9 * F.Hurt;
		F.Quad->SetRelativeTransform(FTransform(Upright(), P, FVector(Q.Size.X * Wide, Q.Size.Y * Tall, 100) / 100)); F.Quad->SetVisibility(F.Size > 0.02f && F.Sunk < 0.98f && (F.Hurt <= 0 || FMath::Fmod(Clock, 0.12f) < 0.07f));
	}
}

void ARemasterGame::Aim()
{
	Frame(ARENA + EYE, LOW, 1000, 5);
}

void ARemasterGame::Frame(FVector At, float Down, float Sharp, float Blur) // a low camera; Sharp: how far off the picture is in focus
{
	FVector2D Screen(16, 9); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(Screen); const float Aspect = Screen.X / FMath::Max(Screen.Y, 1.);
	Camera->SetWorldLocationAndRotation(At, FRotator(-Down, -90, 0)); Camera->SetAspectRatio(Aspect);
	Camera->SetFieldOfView(2 * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(NARROW / 2)) * Aspect)));
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Sharp; Camera->PostProcessSettings.DepthOfFieldSensorWidth = Blur * Aspect;
}

// ---- choosing ----

TArray<FCell> ARemasterGame::Cells() const
{
	TArray<FCell> R;
	if (Board == EBoard::Commands) for (const TCHAR* T : { TEXT("FIGHT!"), TEXT("POK\u00E9MON"), TEXT("BAG"), TEXT("RUN") }) R.Add({ T });
	if (Board == EBoard::Moves) for (const FSlot& L : Mine()[Fight->Active].Moves)
	{
		const FMove& M = Dex.Moves[L.Move]; const int E = M.Category ? Dex.Against(M.Type, Fight->Wild) : 16;
		R.Add({ M.Name, FString::Printf(TEXT("PP %d/%d"), L.PP, M.PP), M.Type, E == 16 ? TEXT("") : E == 0 ? TEXT("No effect") : E > 16 ? TEXT("Super") : TEXT("Resisted"), L.PP <= 0 });
	}
	if (Board == EBoard::Offer) R = { { TEXT("Yes") }, { TEXT("No") } };
	if (Board == EBoard::Party) for (int i = 0; i < Mine().Num(); i++) { const FMon& M = Mine()[i]; R.Add({ Dex.Name(M), FString::Printf(TEXT("Lv.%d  %d/%d"), M.Level, M.Now, Dex.Most(M)), -1, TEXT(""), M.Now <= 0 || i == Fight->Active }); }
	return R;
}

void ARemasterGame::Choose()
{
	const TArray<FCell> All = Cells(); const auto Go = [&](EBoard To) { Picked[(int)Board] = Row; Board = To; Row = Picked[(int)To]; const TArray<FCell> New = Cells(); if (To == EBoard::Party || !New.IsValidIndex(Row)) Row = FMath::Max(0, New.IndexOfByPredicate([](const FCell& C) { return !C.bOff; })); };
	const auto Try = [&](int To) { if (All.IsValidIndex(To)) Row = To; }; const bool bGrid = Board == EBoard::Commands || Board == EBoard::Moves; const int Down = bGrid ? 2 : 1;
	if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up")) || (Board == EBoard::Party && Pressed(TEXT("W"), NAME_None))) Try(Row - Down);
	if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down")) || (Board == EBoard::Party && Pressed(TEXT("S"), NAME_None))) Try(Row + Down);
	if (Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left")) && bGrid && Row % 2) Try(Row - 1);
	if (Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right")) && bGrid && Row % 2 == 0) Try(Row + 1);
	const bool bKeeps = Board == EBoard::Offer && (Cancel() || (Confirm() && Row == 1));
	if (Cancel() && !bKeeps) { if (Board != EBoard::Commands && !Fight->bMustSwitch) Go(Fight->bOffers ? EBoard::Offer : EBoard::Commands); return; }
	if (!Confirm() && !bKeeps) return;
	switch (Board)
	{
	case EBoard::Commands:
		if (Row == 0) { if (Fight->Usable()) return Go(EBoard::Moves); Fight->Fight(-1); }
		else if (Row == 2) { InList = Top = 0; return Turn(EScreen::Bag); }
		else if (Foe && Row == 3) return BattleMessage(Dex.Said[TEXT("norun")]);
		else if (Row == 1) return Go(EBoard::Party);
		else Fight->Run();
		break;
	case EBoard::Moves: if (All[Row].bOff) return BattleMessage(Dex.Said[TEXT("empty")]); Fight->Fight(Row); break;
	case EBoard::Offer: if (!bKeeps) return Go(EBoard::Party); Fight->Switch(-1); break;
	case EBoard::Party:
		if (All[Row].bOff) return BattleMessage({ Row == Fight->Active && Fight->Mon(0).Now > 0 ? All[Row].Text + TEXT(" is already\nin battle!") : All[Row].Text + TEXT(" has no energy\nleft to battle!") });
		Fight->Switch(Row); Picked[(int)EBoard::Moves] = 0; break;
	default: break;
	}
	FinishChoice();
}

void ARemasterGame::BattleMessage(const FSaid& What)
{
	if (What.IsEmpty()) return;
	Say(What); Rest = 0; Log.Add({ What[0] });
}

void ARemasterGame::FinishChoice()
{
	OnShow = EScreen::None; Using = 0;
	Picked[(int)Board] = Row; Picked[(int)EBoard::Commands] = 0; Board = EBoard::None; Showing = 0; Beat = 0; Settle();
	if (Fight->End == FBattle::EEnd::Caught && (Lent.Num() || Story.Party.Num() >= 6))
		Fight->Shows.Add({ EShow::Say, 0, 0, 0, { Lent.Num() ? TEXT("(Practice with a borrowed Pok\u00E9mon:\nnothing is kept.)") : TEXT("(The party is full, and there is\nno PC yet: it was let go.)") } });
}

// ---- drawing ----

void ARemasterHUD::Plate(const ARemasterGame& G, int Who, int S) // hangs over its Pokemon and points at it
{
	const FFighter& F = G.Fighters[Who]; if (!F.Quad || F.Size < 0.9f || F.SunkTo > 0) return;
	const FMon& M = F.Mon; const FIntRect& Box = PictureOf(G.Dex, M.Index, Who).Box; const int W = Who ? 116 : 118, H = Who ? 32 : 45; const FVector Head = Project(G.Spot(Who, Box.Height() * 5 + 14));
	const float X = FMath::RoundToFloat(Head.X - W * S / 2), Y = FMath::RoundToFloat(FMath::Max(Head.Y - (H + 8) * S, 6.f * S)) + FMath::RoundToFloat(FMath::Sin(GetWorld()->GetTimeSeconds() * 2 + Who * 2)) * S;
	const float Lean = Who ? 0.02f : 0.045f, Mid = X + W * S / 2; FMatrix Shear = FMatrix::Identity; Shear.M[0][1] = Lean; Shear.M[3][1] = -Lean * Mid; Canvas->Canvas->PushRelativeTransform(Shear); ON_SCOPE_EXIT { Canvas->Canvas->PopTransform(); };
	const FLinearColor Fill = Colour(TEXT("D2D2D8")), Edge = Colour(TEXT("FFFFFF")), Dark = FLinearColor(0.12f, 0.12f, 0.14f);
	Panel(X, Y, W, H, S, FIntVector4(2, 2, 5, 5), Fill, Edge); for (int k = 0; k < 6; k++) DrawRect(Edge, X + (W / 2 - 6 + k) * S, Y + (H - 1 + k) * S, (12 - 2 * k) * S, S); // the tip
	DrawRect(Colour(TEXT("C2C2CA")), X + 3 * S, Y + 19 * S, (W - 6) * S, S);
	const FString Level = FString::Printf(TEXT("Lv.%d"), M.Level); float At = X + 8 * S; if (M.Gender < 2) { Icon(33 + M.Gender, At - 3 * S, Y + 3 * S, S); At += 13 * S; }
	Write(G.Dex.Name(M), At, Y + 4 * S, S, 99, 1); Write(Level, X + (W - 8 - Wide(Level)) * S, Y + 4 * S, S, 99, 1);
	const TCHAR* Ills[] = { TEXT("HP"), TEXT("PAR"), TEXT("SLP"), TEXT("FRZ"), TEXT("BRN"), TEXT("PSN") }; const TCHAR* Inks[] = { TEXT("1E7A6A"), TEXT("B08A10"), TEXT("6E6E8C"), TEXT("3A8FB0"), TEXT("C2501E"), TEXT("8A3A9A") };
	const FString Tag = Ills[(int)M.Status]; const float Part = F.Hp / G.Dex.Most(M), Line = Y + 21 * S; DrawRect(Dark, X + 8 * S, Line, (W - 16) * S, 9 * S); // the bar, with its name in front
	DrawRect(Colour(Inks[(int)M.Status]), X + 9 * S, Line + S, (Wide(Tag) + 4) * S, 7 * S); Write(Tag, X + 11 * S, Line - 3 * S, S, 9, 1, true);
	Bar(X + (14 + Wide(Tag)) * S, Line + S, (W - 23 - Wide(Tag)) * S, 7 * S, S, Part, Colour(Part > 0.5f ? TEXT("2FC24A") : Part > 0.2f ? TEXT("F0B81E") : TEXT("E0402E"))); if (Who) return;
	const FString Hp = FString::Printf(TEXT("%d/%d"), FMath::CeilToInt(F.Hp), G.Dex.Most(M)); Write(Hp, X + (W - 9 - Wide(Hp)) * S, Y + 28 * S, S, 99, 1); DrawRect(FLinearColor::White, X + 5 * S, Y + (H - 4) * S, (W - 10) * S, 2 * S); DrawRect(Colour(TEXT("2C9BF0")), X + 5 * S, Y + (H - 4) * S, FMath::RoundToFloat((W - 10) * F.Exp) * S, 2 * S);
}

void ARemasterHUD::DrawFight(const ARemasterGame& G, int S)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY, Right = W - 10 * S, Low = H - 10 * S;
	if (G.OnShow != EScreen::None)
	{
		DrawScreen(G);
		if (G.Pages.Num())
		{
			const float X = FMath::RoundToFloat((W - 280 * S) / 2), Y = H - 62 * S;
			Box(X, Y, 280 * S, 52 * S, S, 1); Write(G.Pages[G.Page], X + 16 * S, Y + 10 * S, S, (int)G.Shown, 1);
		}
		return;
	}
	if (G.Lesson && !G.Pages.Num()) return DrawLesson(G, S);
	if (G.Board == EBoard::Party && !G.Pages.Num())
	{
		const int Ui = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
		const float X = FMath::FloorToFloat((W - 480 * Ui) / 2), Y = FMath::FloorToFloat((H - 270 * Ui) / 2);
		return DrawParty(G, Ui, X, Y, G.Row, G.Fight->bMustSwitch ? TEXT("Which Pok\u00E9mon is next?") : TEXT("Choose a Pok\u00E9mon."), !G.Fight->bMustSwitch);
	}
	for (int Who = 0; Who < 2; Who++) // special moves fly over as sparks of their type's colour
	{
		const FFighter& F = G.Fighters[Who]; if (F.Act <= 0 || F.Category != 2) continue;
		const FVector A = Project(G.Spot(Who, 110)), B = Project(G.Spot(1 - Who, 90)); const float Far = FVector2D::Distance(FVector2D(A), FVector2D(B));
		for (int i = 0; i < 14; i++)
		{
			const float T = (1 - F.Act) * 1.5f - i * 0.035f; if (T < 0 || T > 1) continue;
			const float Side = (3 + i % 3 * 2) * S; const FVector2D P = FMath::Lerp(FVector2D(A), FVector2D(B), T) + FVector2D(0, FMath::Sin(i * 2.4f + T * 5) * Far * 0.05f); DrawRect(Colour(COLOURS[F.Type]) * (i % 2 ? 1.f : 1.6f), P.X - Side / 2, P.Y - Side / 2, Side, Side);
		}
	}
	for (int Who = 0; Who < 2; Who++) // what a blow, a cure or a changed stat looks like: 8 pictures, 20 a second
	{
		const FFighter& F = G.Fighters[Who]; const int Frame = F.EffectTime * 20; if (F.Effect < 0 || Frame > 7) continue;
		const FVector A = Project(G.Spot(Who, 0)), B = Project(G.Spot(Who, 150)); const int Big = FMath::Max(1, FMath::RoundToInt((A.Y - B.Y) / 40));
		Picture(TEXT("effects"), TEXT("ui"), FIntRect(0, 0, 48, 48) + FIntPoint(Frame * 48, F.Effect * 48), FMath::RoundToFloat(B.X - 24 * Big), FMath::RoundToFloat((A.Y + B.Y) / 2 - 24 * Big), Big);
	}
	Plate(G, 1, FMath::Max(1, S - 2)); Plate(G, 0, FMath::Max(1, S - 1));
	const bool bTalks = G.Pages.Num() > 0; if (bTalks || G.Board == EBoard::None) // what happens, line under line, and the team
	{
		const int Big = S; float Y = FMath::RoundToFloat(H * 0.69f) - 6 * S;
		const int S = FMath::Max(1, Big - 1); for (int i = G.Log.Num() - 1, Age = 0; i >= 0 && Age < 4; i--, Age++)
		{
			const auto& L = G.Log[i]; int Lines = 1; for (const TCHAR C : L.Text) Lines += C == '\n'; const float High = (Lines * 17 + 5) * S, A = 1 - Age * 0.27f, X = W - 184 * S; Y -= High + 4 * S;
			const FLinearColor Ink = Age ? FLinearColor(0.006f, 0.007f, 0.012f) : L.Whose == 0 ? FLinearColor(0.07f, 0.2f, 0.015f) : L.Whose == 1 ? FLinearColor(0.27f, 0.025f, 0.02f) : FLinearColor(0.006f, 0.007f, 0.012f);
			for (int k = 0; k < 8; k++) DrawRect(FLinearColor(Ink.R, Ink.G, Ink.B, A * (0.88f - k * 0.075f)), X + k * 23 * S, Y, 23 * S, High); // fades to the right
			Write(L.Text, X + 8 * S, Y + 3 * S, S, Age || !bTalks ? 999 : (int)G.Shown, A, true);
		}
		for (int Who = 0; Who < (G.Fight->Trainer ? 2 : 1); Who++) // both teams, the foe's above
		{
			const TArray<FMon>& Mine = G.Mine(); const int Count = Who ? G.Dex.Trainers[G.Fight->Trainer].Team.Num() : Mine.Num(), Gone = Count - G.Fight->Others.Num() - (G.Fight->Wild.Now > 0); const float Top = FMath::RoundToFloat(H * (Who ? 0.15f : 0.69f)); Shape(W - 100 * S, Top, 100, 13, S, Who ? FIntVector4(11, 0, 0, 0) : FIntVector4(0, 0, 0, 11), FLinearColor(0.012f, 0.013f, 0.02f, 0.92f));
			for (int i = 0; i < 6; i++)
			{
				const float Bx = W - (83 - i * 13) * S, By = Top + 2 * S;
				if (i >= Count) { Shape(Bx, By, 9, 9, S, FIntVector4(3, 3, 3, 3), FLinearColor(0.2f, 0.2f, 0.22f)); Shape(Bx + S, By + S, 7, 7, S, FIntVector4(2, 2, 2, 2), FLinearColor(0.012f, 0.013f, 0.02f)); continue; }
				const float V = (Who ? i >= Gone : Mine[i].Now > 0) ? 1 : 0.18f; DrawTexture(Art(TEXT("ball")), Bx, By, 9 * S, 9 * S, 0, 0, 1, 1, FLinearColor(V, V, V));
			}
		}
		return;
	}
	const TArray<FCell> Cells = G.Cells();
	if (G.Board == EBoard::Offer)
	{
		const int Ui = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270)));
		const float Y = FMath::FloorToFloat((H - 270 * Ui) / 2);
		const FString Prompt = TEXT("Will you switch your Pok\u00E9mon?");
		const float Bottom = Y + 235 * Ui, Start = W - (Wide(Prompt) + 25) * Ui;
		Slant(Start, Bottom - 70 * Ui, W - Start, 20, Ui, 11, Colour(TEXT("29292D")));
		Write(Prompt, Start + 17 * Ui, Bottom - 68 * Ui, Ui, 99, 1, true);
		TArray<FString> Choices;
		for (const FCell& Cell : Cells) Choices.Add(Cell.Text);
		return DrawChoices(G, Choices, G.Row, Ui, Y + 47 * Ui, Bottom, Colour(TEXT("9DDACD")));
	}
	const bool bMoves = G.Board == EBoard::Moves; const int Bw = bMoves ? 108 : 88, Bh = bMoves ? 34 : 24, Gap = 10, Cut = 13; const float X0 = Right - (2 * Bw + Gap) * S, Y0 = Low - (2 * Bh + Gap) * S;
	const TCHAR* Faces[] = { TEXT("D8203A"), TEXT("2A8A3A"), TEXT("D8852A"), TEXT("2F57BE") }; const float Pulse = 0.75f + 0.25f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6);
	for (int i = 0; i < 4; i++)
	{
		const float X = X0 + i % 2 * (Bw + Gap) * S, Y = Y0 + i / 2 * (Bh + Gap) * S; const FIntVector4 Cuts(i == 3 ? Cut : 3, i == 2 ? Cut : 3, i == 0 ? Cut : 3, i == 1 ? Cut : 3); const bool bOn = i == G.Row;
		if (!Cells.IsValidIndex(i)) { Panel(X, Y, Bw, Bh, S, Cuts, FLinearColor(0.02f, 0.021f, 0.028f, 0.8f), FLinearColor(0.05f, 0.052f, 0.065f, 0.8f)); continue; }
		const FCell& C = Cells[i]; FLinearColor Face = Colour(bMoves ? COLOURS[C.Type] : Faces[i]) * (bMoves ? 0.55f : 1.f) * (bOn ? 1.f : 0.62f) * (C.bOff ? 0.4f : 1.f); Face.A = 1; FLinearColor Edge = bOn ? FLinearColor(Pulse, Pulse, Pulse) : Face * 0.45f; Edge.A = 1;
		Panel(X, Y, Bw, Bh, S, Cuts, Face, Edge); FLinearColor Shade = Face * 0.78f; Shade.A = 1; DrawRect(Shade, X + 3 * S, Y + (Bh / 2) * S, (Bw - 6) * S, S); // a seam, as on Black 2's buttons
		if (!bMoves) { const int Icons[] = { 21, 26, 22, 24 }; const int Big = S + S / 3; Icon(Icons[i], X + (Bw - 4) * S - 16 * Big, Y + (Bh * S - 16 * Big) / 2, Big, bOn ? 0.6f : 0.4f); Write(C.Text, X + ((Bw - 14) * S - Wide(C.Text) * Big) / 2, Y + (Bh * S - 14 * Big) / 2, Big, 99, 1, true); continue; }
		Icon(C.Type, X + (Bw - 21) * S, Y + (Bh - 20) * S, S, i == G.Row ? 1 : 0.7f); Write(C.Text, X + 9 * S, Y + 3 * S, S, 99, 1, true); Write(C.Note, X + 9 * S, Y + 18 * S, S, 99, 0.9f, true); if (C.Hint.Len()) Write(C.Hint, X + (Bw - 24 - Wide(C.Hint)) * S, Y + 18 * S, S, 99, 1, true);
	}
	const float Mx = X0 + (Bw + Gap / 2) * S, My = Y0 + (Bh + Gap / 2) * S; Panel(Mx - 16 * S, My - 14 * S, 32, 28, S, FIntVector4(10, 10, 10, 10), FLinearColor(0.02f, 0.021f, 0.028f), FLinearColor(0.07f, 0.072f, 0.09f));
	DrawRect(FLinearColor(0.12f, 0.125f, 0.15f), Mx - 5 * S, My - S, 10 * S, 2 * S); DrawRect(FLinearColor(0.12f, 0.125f, 0.15f), Mx - S, My - 5 * S, 2 * S, 10 * S);
}
