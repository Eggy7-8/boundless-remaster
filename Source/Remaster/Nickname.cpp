// Nicknames: after a catch, and where the story's scripts ask for one (CallPokemonNameInput). The board is the player's own name's (Opening.cpp).
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Serialization/Archive.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterName, Log, All);

FMon& ARemasterGame::Named() { return NamingAt < 0 ? Fight->Wild : Story.Party[NamingAt]; }

void ARemasterGame::OpenNaming(int Member) // of the party, or -1: the one just caught
{
	NamingAt = Member; Namer = FNameBoard(); Namer.Longest = FMon::NICK; Namer.bNeeded = false; Namer.Typed = Named().Nick; Turn(EScreen::Name);
}

void ARemasterGame::PlayNaming()
{
	if (!Namer.Type(*this)) return;
	FMon& M = Named(); M.Nick = Namer.Typed == Dex.Kinds[M.Index].Name ? FString() : Namer.Typed; OnShow = EScreen::None; if (M.Nick.Len()) Count(30);
	UE_LOG(LogRemasterName, Display, TEXT("%s is called %s"), *Dex.Kinds[M.Index].Name, *Dex.Name(M)); if (NamingAt < 0) Stow();
}

void ARemasterGame::Stow() // says which box a caught one goes to, when the party is full; Close puts it there
{
	if (Story.Party.Num() < 6) return;
	const int Place = Story.FreePlace();
	FSaid Told = Place < 0 ? FSaid{ TEXT("(Every Box is full:\nit was let go.)") } : Dex.Said[Story.Flags.Contains(2411) ? TEXT("to_amanita") : TEXT("to_someone")];
	for (FString& Line : Told) { Line.ReplaceInline(TEXT("{w0}"), *Dex.Name(Fight->Wild)); if (Place >= 0) Line.ReplaceInline(TEXT("{w1}"), *BoxSaid(*FString::Printf(TEXT("box%d"), Place / BOX_SIZE))); }
	Fight->Shows.Add({ EShow::Say, 0, 0, 0, Told });
}

void ARemasterHUD::DrawNaming(const ARemasterGame& G, int S, float X0, float Y0)
{
	const FMon& M = G.NamingAt < 0 && G.Fight ? G.Fight->Wild : G.Story.Party[FMath::Max(0, G.NamingAt)]; const FString& Kind = G.Dex.Kinds[M.Index].Name; const float T = GetWorld()->GetTimeSeconds();
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }; const auto X = [&](float V) { return X0 + V * S; }; const auto Y = [&](float V) { return Y0 + V * S; };
	const FString Title = G.Word(TEXT("nickname")).Replace(TEXT("{w0}"), *Kind); DrawSheet(S, X0, Y0, TEXT("POK\u00C9MON"), DO_PARTY, G.Named(TEXT("{btn:B} Delete   {btn:START}: OK")));
	for (int i = 0; i < 9; i++) DrawRect(Ink(TEXT("5CCFC9"), 0.05f + 0.02f * i), X(118 - 88 + FMath::Square(i - 4) * 3), Y(190 + i * 2), (176 - FMath::Square(i - 4) * 6) * S, 2 * S); // the light it stands in
	Front(G.Dex, M, X(118), Y(200), S, 190, 150, T);
	const FString Level = FString::Printf(TEXT("Lv.%d"), M.Level); const int Long = Wide(Kind) + Wide(Level) + (M.Gender < 2 ? 52 : 36); const float At = 118 - Long / 2; Slant(X(At), Y(218), Long * S, 20, S, 8, Ink(TEXT("1D6264"))); Write(Kind, X(At + 13), Y(220), S, 99, 1, true); if (M.Gender < 2) Icon(33 + M.Gender, X(At + 16 + Wide(Kind)), Y(220), S); Write(Level, X(At + Long - 13 - Wide(Level)), Y(220), S, 99, 1, true);
	G.Namer.Draw(*this, S, X(236), Y(29), Title, T, 1);
	if (G.Wipe < 1) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, Canvas->SizeX, Canvas->SizeY);
}

// ---- in the save: one block at its end, from version 9 on; who by place, and the letters ----

void SaveNicknames(FArchive& Ar, FStory& S)
{
	TArray<TPair<int, FMon*>> All; for (int i = 0; i < S.Party.Num(); i++) All.Add({ PARTY + i, &S.Party[i] }); for (auto& P : S.Stored) All.Add({ P.Key, &P.Value });
	int Count = 0; for (const auto& P : All) Count += !P.Value->Nick.IsEmpty(); Ar << Count;
	if (Ar.IsSaving()) { for (auto& P : All) if (int Long = P.Value->Nick.Len()) { Ar << P.Key << Long; for (const TCHAR L : P.Value->Nick) { uint16 Code = L; Ar << Code; } } return; }
	if (Count < 0 || Count > All.Num()) return Ar.SetError();
	for (int i = 0; i < Count && !Ar.IsError(); i++)
	{
		int Place = 0, Long = 0; Ar << Place << Long; const auto* P = All.FindByPredicate([&](const auto& Q) { return Q.Key == Place; }); if (!P || !P->Value->Nick.IsEmpty() || Long < 1 || Long > FMon::NICK) return Ar.SetError();
		for (int k = 0; k < Long; k++) { uint16 Code = 0; Ar << Code; P->Value->Nick.AppendChar(TCHAR(Code)); }
	}
}

// ---- with -BoxCheck: through saving, loading, boxes and evolving ----

void ARemasterGame::CheckNames(const FObj& Data, const FDex& Dex)
{
	int Bad = 0; const auto Is = [&](bool bOK, const TCHAR* What) { if (!bOK) { Bad++; UE_LOG(LogRemasterName, Error, TEXT("%s"), What); } }; FRandomStream Luck(9);
	FStory S; S.Party = { Dex.Make(495, 17, Luck), Dex.Make(506, 5, Luck), Dex.Make(504, 4, Luck) }; S.Party[0].Nick = TEXT("Grass-e. 10"); S.Party[0].Nick.LeftInline(FMon::NICK); S.Party[1].Nick = TEXT("Bo");
	const FString Long = S.Party[0].Nick; Is(Long.Len() == 10 && Dex.Name(S.Party[0]) == Long && Dex.Name(S.Party[2]) == Dex.Kinds[504].Name, TEXT("shown instead of the kind's name"));
	Is(S.Shift(Dex, PARTY + 1, 40) && S.At(40)->Nick == TEXT("Bo"), TEXT("into a box")); while (S.Party.Num() < 6) S.Party.Add(Dex.Make(504, 3, Luck));
	FMon Caught = Dex.Make(506, 3, Luck); Caught.Nick = TEXT("Late"); const int Kept = S.Keep(Dex, Caught); Is(Kept >= 0 && Kept < PARTY && S.At(Kept)->Nick == TEXT("Late"), TEXT("caught with a full party"));
	FSaved G, Back; G.Zone = 427; G.Story = S; Is(Unpack(Pack(G, Dex.Items.Num()), Back, Data, Dex), TEXT("saved and loaded")); FStory& B = Back.Story;
	Is(B.Party.Num() == 6 && B.Party[0].Nick == Long && B.Party[1].Nick.IsEmpty() && B.At(40) && B.At(40)->Nick == TEXT("Bo") && B.At(Kept) && B.At(Kept)->Nick == TEXT("Late"), TEXT("the same names after loading"));
	Is(B.Shift(Dex, 40, PARTY + 2) && B.Party[2].Nick == TEXT("Bo") && B.At(40)->Nick.IsEmpty(), TEXT("swapped out of the box"));
	TArray<int> Lessons; if (const auto* To = Dex.Ripe(B.Party[0], B.Party, false)) Dex.Evolve(B.Party[0], *To, Lessons); Is(B.Party[0].Index == 496 && Dex.Name(B.Party[0]) == Long, TEXT("kept while evolving"));
	FMon Plain = Dex.Make(495, 17, Luck); if (const auto* To = Dex.Ripe(Plain, {}, false)) Dex.Evolve(Plain, *To, Lessons); Is(Dex.Name(Plain) == Dex.Kinds[496].Name, TEXT("without one, the new kind's name"));
	for (const uint32 Old : { 4u, 6u, 7u }) { FSaved Was; Is(Unpack(Pack(G, Dex.Items.Num(), Old), Was, Data, Dex) && Was.Story.Party[0].Nick.IsEmpty() && Was.Story.Party[0].Index == 495, TEXT("an older save loads, without names")); }
	const auto Refused = [&](const FString& Nick) { FSaved Wrong = G, Read; Wrong.Story.Party[0].Nick = Nick; return !Unpack(Pack(Wrong, Dex.Items.Num()), Read, Data, Dex); };
	Is(Refused(TEXT("Elevenchars")) && Refused(TEXT("A\nB")) && !Refused(TEXT("Al 9")), TEXT("too long, or letters there are not, is refused"));
	UE_LOG(LogRemasterName, Display, TEXT("nickname check: %d wrong"), Bad);
}
