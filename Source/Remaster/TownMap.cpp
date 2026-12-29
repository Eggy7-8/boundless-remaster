// The Town Map: the ROM's picture of Unova with its places (convert/options.py). The cursor moves freely; what it is over is named and described.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"

static constexpr int MAP_WIDE = 256, MAP_HIGH = 168;
enum { AT_X, AT_Y, REACH, FROM_X, FROM_Y, TO_X, TO_Y, SHOWN_BY, NAME, SAID, THERE }; // a place, as options.py writes it

const TArray<TSharedPtr<FJsonValue>>* ARemasterGame::MapPlace(int I) const // nothing for one that the story still hides
{
	const TArray<TSharedPtr<FJsonValue>>* All; if (!Extra || !Extra->TryGetArrayField(TEXT("places"), All) || !All->IsValidIndex(I)) return nullptr;
	const auto& P = (*All)[I]->AsArray(); const int Flag = P[SHOWN_BY]->AsNumber(); return !Flag || Story.Flags.Contains(Flag) ? &P : nullptr;
}

int ARemasterGame::MapHere() const { int I = -1; const FObj* Here; if (Extra && Extra->TryGetObjectField(TEXT("here"), Here)) (*Here)->TryGetNumberField(FString::FromInt(Zone), I); return I; }

bool ARemasterGame::OpenMap()
{
	if (!Extra) return false;
	if (OnShow != EScreen::Map) MapBack = OnShow;
	const auto* P = MapPlace(Cursor = MapHere()); MapAt = P ? FVector2D((*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber()) : FVector2D(MAP_WIDE, MAP_HIGH) / 2; Turn(EScreen::Map); return true;
}

void ARemasterGame::PlayMap()
{
	if (Cancel()) { Turn(MapBack); if (MapBack == EScreen::None) bMenu = false; return; }
	if (Confirm()) { OpenMap(); Wipe = 1; return; } // back to where the player is
	const auto Push = [&](const TCHAR* Name, const TCHAR* Key) { return Down(FName(FString(TEXT("Gamepad_DPad_")) + Name), Name, FName(FString(TEXT("Gamepad_LeftStick_")) + Name)) || Down(Key, NAME_None) ? 1 : 0; };
	const FVector2D Way = FVector2D(Push(TEXT("Right"), TEXT("D")) - Push(TEXT("Left"), TEXT("A")), Push(TEXT("Down"), TEXT("S")) - Push(TEXT("Up"), TEXT("W"))).GetSafeNormal();
	MapAt += Way * FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f) * (Cursor < 0 ? 90 : 55); // slower over a place, so that small ones are not missed
	MapAt.X = FMath::Clamp(MapAt.X, 0., MAP_WIDE - 1.); MapAt.Y = FMath::Clamp(MapAt.Y, 0., MAP_HIGH - 1.);
	Cursor = -1; double Near = MAX_dbl; const TArray<TSharedPtr<FJsonValue>>* All; if (!Extra->TryGetArrayField(TEXT("places"), All)) return;
	for (int i = 0; i < All->Num(); i++) if (const auto* P = MapPlace(i)) if (const double Far = FVector2D::Distance(MapAt, FVector2D((*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber())); Far <= (*P)[REACH]->AsNumber() && Far < Near) { Near = Far; Cursor = i; }
}

void ARemasterHUD::DrawMap(const ARemasterGame& G, int S, float X0, float Y0)
{
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }; const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds();
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Dark = Ink(TEXT("101317")); constexpr int CARD = 150, TALL = 206;
	DrawSheet(S, X0, Y0, G.Word(TEXT("map")), -1, G.Named(TEXT("{btn:A} Your place   {btn:B} Back")));
	const int Big = FMath::Max(1, FMath::FloorToInt(FMath::Min((W - (CARD + 16) * S) / MAP_WIDE, TALL * S / float(MAP_HIGH)))); // of the map's pixels, as many as fit
	const float Mw = MAP_WIDE * Big, Mh = MAP_HIGH * Big, Left = FMath::FloorToFloat((W - Mw - (CARD + 6) * S) / 2), Top = Y0 + FMath::FloorToFloat((138 * S) - Mh / 2), Cx = Left + Mw + 6 * S, Cy = Y0 + 35 * S;
	DrawRect(Deep, Left - 2 * S, Top - 2 * S, Mw + 4 * S, Mh + 4 * S); DrawRect(Dark, Left - S, Top - S, Mw + 2 * S, Mh + 2 * S); Picture(TEXT("townmap"), TEXT("ui"), FIntRect(0, 0, MAP_WIDE, MAP_HIGH), Left, Top, Big);
	const auto Corners = [&](float X, float Y, int R, int Thick, FLinearColor C) { for (const int Sx : { -1, 1 }) for (const int Sy : { -1, 1 }) { const float Px = X + Sx * R * Big, Py = Y + Sy * R * Big, Long = 3 * Big; DrawRect(C, Sx < 0 ? Px : Px - Long, Sy < 0 ? Py : Py - Thick, Long, Thick); DrawRect(C, Sx < 0 ? Px : Px - Thick, Sy < 0 ? Py : Py - Long, Thick, Long); } };
	const auto Of = [&](const TArray<TSharedPtr<FJsonValue>>& P) { return FVector2D(Left + (P[AT_X]->AsNumber() + 0.5) * Big, Top + (P[AT_Y]->AsNumber() + 0.5) * Big); };
	if (const auto* P = G.MapPlace(G.MapHere()); P && FMath::Frac(T * 1.3f) < 0.62f) // the player, blinking
	{
		const FVector2D At = Of(*P); const int Man = FMath::Max(1, Big / 2); Disc(At.X, At.Y, 4, Big, Ink(TEXT("0A0D10"))); Disc(At.X, At.Y, 3, Big, Ink(TEXT("E8483C"))); Disc(At.X, At.Y, 1, Big, FLinearColor::White);
		if (const int Look = G.Hero.Sprite) Picture(FString::FromInt(Look), TEXT("sprites"), FIntRect(3 * 32, 0, 4 * 32, 32), At.X - 16 * Man, At.Y - 35 * Man, Man); // looking at us
	}
	const auto* P = G.MapPlace(G.Cursor); const FVector2D At(FMath::RoundToFloat(Left + (G.MapAt.X + 0.5) * Big), FMath::RoundToFloat(Top + (G.MapAt.Y + 0.5) * Big));
	const int R = (P ? 6 : 7) + (FMath::Frac(T * 1.6f) < 0.5f); Corners(At.X + S, At.Y + S, R, S, Ink(TEXT("000000"), 0.7f)); Corners(At.X, At.Y, R, S, P ? FLinearColor::White : Aqua);
	Shape(Cx, Cy, CARD, TALL, S, FIntVector4(3, 12, 3, 12), Deep); Shape(Cx + S, Cy + S, CARD - 2, TALL - 2, S, FIntVector4(3, 12, 3, 12), Dark);
	if (P)
	{
		const FString Name = (*P)[NAME]->AsString(); float Y = Cy + 6 * S; const auto Lines = [&](const FString& Text, int In, int Most) { for (const FString& L : Fold(Text, Most)) { Write(L, Cx + In * S, Y, S, 99, 1, true); Y += 16 * S; } };
		Lines(Name, 10, CARD - 20); DrawRect(Aqua, Cx + 10 * S, Y + 2 * S, (CARD - 20) * S, S); Y += 7 * S; Lines((*P)[SAID]->AsString(), 10, CARD - 18);
		Y += 6 * S; for (const auto& V : (*P)[THERE]->AsArray()) { if (Y > Cy + (TALL - 20) * S) break; Slant(Cx + 10 * S, Y + 4 * S, 3 * S, 8, S, 4, Aqua); Lines(V->AsString(), 21, CARD - 28); }
		const int Long = Wide(Name) + 16; const float Tx = FMath::Clamp(At.X - Long * S / 2, Left, Left + Mw - (Long + 6) * S), Ty = At.Y - Top < 34 * S ? At.Y + 10 * Big : At.Y - 8 * Big - 20 * S; Slant(Tx + S, Ty + 2 * S, Long * S, 18, S, 6, Ink(TEXT("000000"), 0.5f)); Slant(Tx, Ty, Long * S, 18, S, 6, Dark); DrawRect(Aqua, Tx, Ty + 18 * S, Long * S, S); Write(Name, Tx + 11 * S, Ty + S, S, 99, 1, true);
	}
	if (G.Wipe < 1) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, W, H);
}
