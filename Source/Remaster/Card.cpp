// The Trainer Card: the player and the journey in front, Unova's badges on the back; and the scene in which one is won. Words and pictures: extracted/game/card.json, by convert/card.py.
#include "RemasterGame.h"
#include "Staging.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ScopeExit.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterCard, Log, All);

struct FCard { TMap<FString, FString> Words; TArray<FString> Months, Leaders, Badges; FDex::FPicture Player; };

namespace
{
constexpr double TURN = 0.5; // seconds
FLinearColor Ink(const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }
}

void ARemasterGame::LoadCard(const FObj& D)
{
	Card = MakeShared<FCard>(); for (const auto& P : D->GetObjectField(TEXT("words"))->Values) Card->Words.Add(FString(P.Key), P.Value->AsString());
	const auto Texts = [&](const TCHAR* Field, TArray<FString>& Out) { for (const auto& V : D->GetArrayField(Field)) Out.Add(V->AsString()); };
	Texts(TEXT("months"), Card->Months); Texts(TEXT("leaders"), Card->Leaders); Texts(TEXT("badges"), Card->Badges);
	const FObj O = D->GetObjectField(TEXT("player")); const auto N = [&](const TCHAR* Field, int i) { return (int)O->GetArrayField(Field)[i]->AsNumber(); }; FDex::FPicture& Q = Card->Player;
	Q.Size = { N(TEXT("size"), 0), N(TEXT("size"), 1) }; Q.Box = FIntRect(N(TEXT("box"), 0), N(TEXT("box"), 1), N(TEXT("box"), 2), N(TEXT("box"), 3)); Q.Frames = O->GetIntegerField(TEXT("frames")); Q.Long = 0;
	for (int i = 0; i + 1 < O->GetArrayField(TEXT("steps")).Num(); i += 2) { Q.Steps.Add({ N(TEXT("steps"), i), N(TEXT("steps"), i + 1) }); Q.Long += Q.Steps.Last().Value; }
}

void ARemasterGame::OpenCard() { CardSide = CardPick = 0; CardTurned = -9; CardSince = GetWorld()->GetTimeSeconds(); Turn(EScreen::Card); }

void ARemasterGame::PlayCard(int Across)
{
	if (GetWorld()->GetTimeSeconds() - CardTurned < TURN) return;
	if (Cancel()) return Turn(EScreen::None);
	if (Confirm()) { CardSide ^= 1; CardTurned = GetWorld()->GetTimeSeconds(); }
	else if (CardSide) CardPick = (CardPick + Across + 8) % 8;
}

void ARemasterHUD::DrawCard(const ARemasterGame& G, int S, float X0, float Y0)
{
	const double Now = GetWorld()->GetTimeSeconds(); const FCard& C = *G.Card; const FStory& Story = G.Story;
	const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + FMath::RoundToFloat(V) * S; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1) { Write(Text, X(Px), Y(Py), S, 999, A, true); }; const auto Ends = [&](const FString& Text, float Px, float Py) { Put(Text, Px - Wide(Text), Py); };
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Lit = Ink(TEXT("2A918F")), Sheet = Ink(TEXT("171B20")), Face = Ink(TEXT("20262C")), Shade = Ink(TEXT("000000"), 0.5f);
	const float Part = FMath::Clamp(float((Now - G.CardTurned) / TURN), 0.f, 1.f), Angle = (0.5f - 0.5f * FMath::Cos(PI * Part)) * PI; const bool bHalf = Angle > PI / 2, bBack = (G.CardSide == 1) == (bHalf || Part >= 1);
	UTexture2D* Pins = Art(TEXT("badges")); Art(TEXT("leaders")); // both from the first picture on: they take one to load, which would show in the turn
	DrawTech(S, X0, Y0, DO_CARD, C.Words[TEXT("title")], G.Named(TEXT("{btn:A} Turn over   {btn:B} Back")));

	// turning over: the card swings round its upright middle, seen from close by
	const float Swing = Part >= 1 ? 0 : bHalf ? Angle - PI : Angle, Mx = X(240), My = Y(135);
	FMatrix Move = FMatrix::Identity; Move.M[0][0] = FMath::Max(0.01f, FMath::Cos(Swing)); Move.M[0][3] = FMath::Sin(Swing) / (900 * S);
	Canvas->Canvas->PushRelativeTransform(FTranslationMatrix(FVector(-Mx, -My, 0)) * Move * FTranslationMatrix(FVector(Mx, My, 0))); ON_SCOPE_EXIT { Canvas->Canvas->PopTransform(); };
	const FIntVector4 Cut(0, 18, 0, 18);
	Shape(X(27), Y(41), 432, 196, S, Cut, Shade); Shape(X(24), Y(36), 432, 196, S, Cut, Aqua); Shape(X(25), Y(37), 430, 194, S, Cut, Deep); Shape(X(26), Y(38), 428, 192, S, Cut, Face);
	for (int i = 0; i < 9; i++) Slant(X(34 + i * 46), Y(62), 16 * S, 167, S, 22, Ink(TEXT("5CCFC9"), 0.025f));
	Shape(X(26), Y(38), 428, 22, S, FIntVector4(0, 17, 0, 0), Lit); DrawRect(Aqua, X(26), Y(60), 428 * S, S);
	for (int i = 0; i < 4; i++) Slant(X(34 + i * 7), Y(43), 3 * S, 12, S, 6, Aqua);
	if (bBack) Put(Story.Name, 68, 41); Ends(C.Words[TEXT("id")] + FString::Printf(TEXT("  %05d"), Story.Id), 430, 41);

	if (!bBack)
	{
		const FDateTime Began(Story.Began); const FIntPoint Known = G.DexTotals(1); const int Minutes = G.Played / 60;
		const TPair<FString, FString> Lines[] = { { C.Words[TEXT("name")], Story.Name }, { C.Words[TEXT("money")], FString::Printf(TEXT("$%d"), Story.Money) }, { C.Words[TEXT("dex")], FString::Printf(TEXT("%s %d   %s %d"), *G.DexWord(TEXT("seen")), Known.X, *G.DexWord(TEXT("caught")), Known.Y) },
			{ C.Words[TEXT("time")], FString::Printf(TEXT("%d:%02d"), Minutes / 60, Minutes % 60) }, { C.Words[TEXT("began")], Story.Began ? FString::Printf(TEXT("%s %d, %d  %02d:%02d"), *C.Months[Began.GetMonth() - 1], Began.GetDay(), Began.GetYear(), Began.GetHour(), Began.GetMinute()) : C.Words[TEXT("never")] } };
		for (int i = 0; i < 5; i++)
		{
			const float Px = 38 + 3 * (4 - i), Py = 70 + i * 31; const FLinearColor Under = i ? Deep : Aqua;
			Slant(X(Px), Y(Py), 262 * S, 24, S, 9, Sheet); DrawRect(Under, X(Px), Y(Py + 24), 262 * S, S); Put(Lines[i].Key, Px + 13, Py + 4, 0.7f); Ends(Lines[i].Value, Px + 254, Py + 4);
		}
		// the player, straightening up once, in a slanted window
		for (int i = 0; i < 160; i++) DrawRect(Ink(TEXT("101418")), X(326 - i / 8), Y(66 + i), 116 * S, S);
		for (int i = 0; i < 160; i++) { DrawRect(Aqua, X(326 - i / 8), Y(66 + i), 2 * S, S); DrawRect(Deep, X(326 - i / 8 + 115), Y(66 + i), S, S); }
		Shape(X(340), Y(210), 76, 9, S, FIntVector4(4, 4, 4, 4), Shade);
		const FDex::FPicture& Q = C.Player; const int F = Q.At(FMath::Min(float(Now - G.CardSince) * 60, Q.Long - 1.f));
		if (!G.Avatar || !Self(G, X(378), Y(215), S, 112, 146)) Front(TEXT("card"), TEXT("mons"), FIntRect(F * Q.Size.X, 0, (F + 1) * Q.Size.X, Q.Size.Y), Q.Box, X(378), Y(215), S * 2, S, 112, 146);
		return;
	}
	const auto Pin = [&](int i, bool bWon, float Px, float Py, float Size) { if (Pins) DrawTexture(Pins, X0 + Px * S, Y0 + Py * S, Size * S, Size * S, i / 8.f, bWon ? 0 : 0.5f, 1 / 8.f, 0.5f); };
	for (int i = 0; i < 8; i++)
	{
		const bool bOn = i == G.CardPick, bWon = Story.Badges.Contains(i); const float Px = 34 + i * 52;
		Shape(X(Px), Y(67), 48, 134, S, FIntVector4(0, 8, 0, 8), bOn ? Aqua : Deep); Shape(X(Px + 1), Y(68), 46, 132, S, FIntVector4(0, 8, 0, 8), bOn ? Ink(TEXT("1B5B5E")) : Sheet);
		Picture(TEXT("leaders"), TEXT("ui"), FIntRect(i * 32, 0, i * 32 + 32, 66), X(Px + 8), Y(71), S, bWon ? 1 : 0.35f);
		const float Grown = bOn ? 60 + 2 * FMath::Sin(Now * 4) : 54; Pin(i, bWon, Px + 24 - Grown / 2, 168 - Grown / 2, Grown);
	}
	const FString Leader = C.Leaders[G.CardPick], Badge = C.Badges[G.CardPick]; Slant(X(46), Y(206), 388 * S, 19, S, 8, Sheet); DrawRect(Aqua, X(46), Y(225), 388 * S, S); Put(Badge, 60, 207); Ends(Leader, 426, 207);
}

// ---- a badge is won: the game's own model of it (convert/badge_import.py) rises, turning, as a white shape, shows itself, and takes its place among the others ----

struct FAward : FStaging
{
	static constexpr float DARK = 0.3f, SHOWS = 1.35f, LANDS = 3.4f, LONG = 6.4f, ENDS = 0.35f, HIGH = 88, WIDE = 214; // seconds; HIGH: the badge's middle, of the letters' 270; WIDE: how many cm those show
	int Badge; UStaticMeshComponent* Pin = nullptr; TArray<UMaterialInstanceDynamic*> Looks; UMaterialInstanceDynamic* Room = nullptr; float Part = 1; // of the screen's height that the letters' 270 take
	FAward(ARemasterGame& Game, int Number) : FStaging(Game), Badge(Number) { UE_LOG(LogRemasterCard, Display, TEXT("badge %d"), Number + 1); }
	void Enter() // a stage of its own; the field waits, hidden
	{
		G.FieldLook = G.Camera->PostProcessSettings; G.Field = G.Stage; G.Field->SetActorHiddenInGame(true); if (G.Day) G.Day->SetActorHiddenInGame(true); G.Sparks.Reset();
		G.Stage = G.GetWorld()->SpawnActor<AActor>(); G.Stage->SetRootComponent(NewObject<USceneComponent>(G.Stage, TEXT("Root"))); G.Stage->GetRootComponent()->RegisterComponent();
		UStaticMeshComponent* Wall = G.Figure(FString()); Wall->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Boundless/badge/M_BadgeRoom.M_BadgeRoom"))); Room = Wall->CreateDynamicMaterialInstance(0);
		Wall->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), FVector(0, -70, 0), FVector(24, 12, 1))); Wall->SetVisibility(true);
		Pin = G.Figure(FString()); Pin->EmptyOverrideMaterials(); Pin->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Boundless/badge/badge%d.badge%d"), Badge, Badge))); Pin->SetVisibility(true);
		for (int i = 0; i < Pin->GetNumMaterials(); i++) Looks.Add(Pin->CreateDynamicMaterialInstance(i));
		FPostProcessSettings& P = G.Camera->PostProcessSettings; P = FPostProcessSettings(); P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldSensorWidth = P.bOverride_DepthOfFieldFocalDistance = true; P.DepthOfFieldFstop = 22;
		P.bOverride_BloomIntensity = true; P.BloomIntensity = 0.55f; P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.5f; P.bOverride_ExpandGamut = P.bOverride_ToneCurveAmount = true; P.ExpandGamut = 0; P.ToneCurveAmount = 0.75f;
	}
	void Leave()
	{
		G.Stage->Destroy(); G.Stage = G.Field; G.Field = nullptr; G.Stage->SetActorHiddenInGame(false); if (G.Day) G.Day->SetActorHiddenInGame(false);
		G.LitFor = -1; G.Camera->PostProcessSettings = G.FieldLook; G.Sparks.Reset(); G.Fade = 1; G.FadeTo = 0;
	}
	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; if (Step == 2 && Time > SHOWS + 0.6f && G.Confirm()) Time = LANDS; else if (Step == 3 && G.Confirm()) Time = FMath::Max(Time, LONG - ENDS);
		if (Step == 0) { if (Time < DARK) return true; Enter(); Step = 1; }
		const float In = FMath::Clamp((Time - DARK) / (SHOWS - DARK), 0.f, 1.f), Slow = FMath::Pow(1 - In, 2.5f), Since = Time - SHOWS; const FVector At(0, 0, -170 * Slow + (Since > 0 ? 1.5f * FMath::Sin(Since * 1.7f) : 0.f));
		if (Step == 1 && Time >= SHOWS) { Step = 2; Flash(FVector(0, 20, 0), 0.55f); }
		if (Step == 2 && Time >= LANDS) { Step = 3; G.Speaker->Play(SE_STAMP); }
		Pin->SetRelativeLocationAndRotation(At, FRotator(0, Since > 0 ? 34 * FMath::Sin(Since * 1.15f) : -900 * Slow, 0)); Pin->SetRelativeScale3D(FVector(Since > 0 ? 1 + 0.16f * FMath::Exp(-5 * Since) : 1));
		for (auto* L : Looks) L->SetScalarParameterValue(TEXT("White"), Since < 0 ? 1 : FMath::Exp(-6 * Since));
		Room->SetScalarParameterValue(TEXT("Power"), Since < 0 ? 0.15f + 0.35f * In : 1 + 1.2f * FMath::Exp(-3 * Since)); Room->SetScalarParameterValue(TEXT("Burst"), Since < 0 ? 0 : 0.2f + 3.6f * Since);
		const float Any = FMath::FRand() * 2 * PI; if (FMath::FRand() < Seconds * (Since < 0 ? 60 : 9)) G.Sparks.Add({ At + FVector(FMath::Cos(Any) * (Since < 0 ? 18 : 62), -10, FMath::Sin(Any) * 58), FVector(0, 0, Since < 0 ? -40 : 14), 0.8f, 0.8f, FMath::FRandRange(0.6f, 1.7f), 0, FLinearColor(0.6f, 1, 0.95f), 0 });
		if (Time < LONG) return true;
		Leave(); return false;
	}
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float Seconds) override { if (Step) G.Frame(FVector(0, 340 / Part, -(135 - HIGH) / 270 * WIDE), 0, 340 / Part, 0.01f); }
	virtual void Draw(ARemasterHUD& On, int) override
	{
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY; const int S = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270))); const float X0 = FMath::FloorToFloat((W - 480 * S) / 2), Y0 = FMath::FloorToFloat((H - 270 * S) / 2);
		Part = 270 * S / H;
		const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V) * S; }; const auto Y = [&](float V) { return Y0 + FMath::RoundToFloat(V) * S; }; const auto Ease = [](float T) { return 1 - FMath::Cube(1 - FMath::Clamp(T, 0.f, 1.f)); };
		const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Sheet = Ink(TEXT("171B20"), 0.94f); const FCard& C = *G.Card; UTexture2D* Pins = On.Art(TEXT("badges"));
		if (Step) On.DrawSparks(G, S);
		if (Step >= 2)
		{
			const float A = Ease((Time - SHOWS - 0.25f) / 0.4f), B = Ease((Time - SHOWS - 0.4f) / 0.4f), Row = Ease((Time - SHOWS - 0.8f) / 0.5f), Fly = FMath::Clamp((Time - LANDS + 0.45f) / 0.45f, 0.f, 1.f), Hit = Step < 3 ? 0 : FMath::Exp(-4 * (Time - LANDS));
			const auto Slot = [&](int i) { return FVector2D(114 + i * 36, 243 + (1 - Row) * 40); };
			On.Slant(X(96 - (1 - A) * 400), Y(168), 288 * S, 32, S, 12, Sheet); On.DrawRect(Aqua, X(96 - (1 - A) * 400), Y(200), 288 * S, 2 * S); On.Slant(X(134 + (1 - B) * 400), Y(204), 212 * S, 18, S, 7, Ink(TEXT("1B5B5E"), 0.94f));
			On.Write(C.Badges[Badge], X(243 - (1 - A) * 400) - On.Wide(C.Badges[Badge]) * S, Y(170), 2 * S, 99, A, true); On.Write(C.Leaders[Badge], X(243 - On.Wide(C.Leaders[Badge]) / 2 + (1 - B) * 400), Y(205), S, 99, B, true);
			int Won = 0;
			for (int i = 0; i < 8; i++)
			{
				const bool bNew = i == Badge, bWon = bNew ? Step == 3 : G.Story.Badges.Contains(i); const FVector2D P = Slot(i); Won += bWon; const float Big = bNew ? 32 + 14 * Hit : 32;
				On.Panel(X(P.X - 16), Y(P.Y - 17), 32, 34, S, FIntVector4(5, 2, 5, 2), bNew && bWon ? Ink(TEXT("1B5B5E")) : Ink(TEXT("171B20")), bNew ? Aqua : Deep);
				if (Pins) On.DrawTexture(Pins, X0 + (P.X - Big / 2) * S, Y0 + (P.Y - Big / 2) * S, Big * S, Big * S, i / 8.f, bWon ? 0 : 0.5f, 1 / 8.f, 0.5f);
			}
			On.Write(FString::Printf(TEXT("%d / 8"), Won), X(396), Y(235 + (1 - Row) * 40), S, 99, Row, true);
			if (Fly > 0 && Step < 3) for (int i = 0; i < 9; i++) if (const float T = FMath::Square(Fly) - i * 0.045f; T > 0) { const FVector2D P = FMath::Lerp(FVector2D(240, HIGH), Slot(Badge), T) - FVector2D(0, 34 * FMath::Sin(T * PI)); const int Side = FMath::Max(1, 6 - i / 2); On.DrawRect(FLinearColor(0.75f, 1, 0.97f, 1 - i / 9.f), X(P.X - Side / 2.f), Y(P.Y - Side / 2.f), Side * S, Side * S); }
			if (Hit > 0.05f) for (int i = 0; i < 12; i++) { const float Turn = i * PI / 6, Far = 16 + 34 * (1 - Hit); On.DrawRect(FLinearColor(0.75f, 1, 0.97f, Hit), X(Slot(Badge).X + Far * FMath::Cos(Turn)), Y(Slot(Badge).Y + Far * FMath::Sin(Turn)), 2 * S, 2 * S); }
		}
		const float Black = Step == 0 ? Time / DARK : FMath::Max(1 - (Time - DARK) / 0.3f, (Time - LONG + ENDS) / ENDS); if (Black > 0) On.DrawRect(FLinearColor(0, 0, 0, FMath::Min(1.f, Black)), 0, 0, W, H);
	}
};
TUniquePtr<FStaging> FStaging::Award(ARemasterGame& G, int Badge) { return MakeUnique<FAward>(G, Badge); }
