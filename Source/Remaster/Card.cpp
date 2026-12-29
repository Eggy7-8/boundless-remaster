// The Trainer Card: the player and the journey in front, Unova's badges on the back. Words and pictures: extracted/game/card.json, by convert/card.py.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Misc/ScopeExit.h"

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
		Front(TEXT("card"), TEXT("mons"), FIntRect(F * Q.Size.X, 0, (F + 1) * Q.Size.X, Q.Size.Y), Q.Box, X(378), Y(215), S * 2, S, 112, 146);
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
