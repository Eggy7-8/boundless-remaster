// The Town Map: Unova as a landscape, and behind it the world with all regions (pictures: convert/map_art.py; places: convert/options.py). The cursor moves freely; what it is over is named and described.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

static constexpr int MAP_WIDE = 256, MAP_HIGH = 168;
static constexpr float PAST_LEFT = 48, PAST_TOP = 40, SHEET_WIDE = 360, SHEET_HIGH = 248, WORLD_WIDE = 1646, WORLD_HIGH = 1280; // PAST: how much more land the picture has than the ROM's map; both as in map_art.py
static const FBox2D Lands(FVector2D(20, 105), FVector2D(1430, 1280)); // the part of the world's picture that has any land
enum { AT_X, AT_Y, REACH, FROM_X, FROM_Y, TO_X, TO_Y, SHOWN_BY, NAME, SAID, THERE, LIFT }; // a place, as options.py writes it

static const struct FRegion { const TCHAR* Name; float X, Y, Reach; int Id = -1; } Regions[] = { // on the world's map; Unova is the first, whose own map this is; Id: of Games.h, for those that are games
	{ TEXT("Unova"), 422, 738, 110, UNOVA }, { TEXT("Kanto"), 1100, 950, 85, KANTO }, { TEXT("Johto"), 925, 945, 85, JOHTO }, { TEXT("Hoenn"), 700, 950, 95, HOENN }, { TEXT("Sinnoh"), 1250, 500, 110, SINNOH }, { TEXT("Kalos"), 400, 480, 110 }, { TEXT("Alola"), 670, 1160, 110 }, { TEXT("Galar"), 165, 300, 120 }, { TEXT("Paldea"), 195, 748, 90 },
	{ TEXT("Orre"), 710, 770, 105 }, { TEXT("Isle of Armor"), 325, 313, 50 }, { TEXT("Crown Tundra"), 165, 545, 75 }, { TEXT("Sevii Islands"), 1140, 1120, 85 }, { TEXT("Faraway Island"), 235, 930, 70 }, { TEXT("Stand-in"), 450, 960, 80, STANDIN } };
FString RegionName(int Region) { for (const FRegion& R : Regions) if (R.Id == Region) return R.Name; return FString(); }
static FVector2D Worldly(FVector2D P) { return { 322 + P.X * 0.8, 662 + P.Y * 1.09 }; } // where a spot of Unova's map lies in the world's

constexpr int KNOWN = 0xF000; // + a place's number: a flag the ROM has no use for, set once the player was there or was told of it

const TArray<TSharedPtr<FJsonValue>>* ARemasterGame::MapPlace(int I) const // nothing for one that is not known yet, or that the story still hides
{
	const TArray<TSharedPtr<FJsonValue>>* All; if (!Extra || !Extra->TryGetArrayField(TEXT("places"), All) || !All->IsValidIndex(I)) return nullptr;
	const auto& P = (*All)[I]->AsArray(); const int Flag = P[SHOWN_BY]->AsNumber(); return Story.Flags.Contains(KNOWN + I) && (!Flag || Story.Flags.Contains(Flag)) ? &P : nullptr;
}

int ARemasterGame::AreaOf(int Of) const { int I = -1; const FObj* Here; if (Extra && Extra->TryGetObjectField(TEXT("here"), Here)) (*Here)->TryGetNumberField(FString::FromInt(Of), I); return I; }
FString ARemasterGame::AreaName(int I) const { const auto* P = MapPlace(I % 1000); return !P ? FString() : I < 1000 ? (*P)[NAME]->AsString() : PartName(I); }
int ARemasterGame::MapHere() const { return AreaOf(Zone); }

void ARemasterGame::Learn(const TArray<FString>* Told) // the place we are in, or those that someone names
{
	const TArray<TSharedPtr<FJsonValue>>* All; if (!Extra || !Extra->TryGetArrayField(TEXT("places"), All)) return;
	if (!Told) { if (const int I = MapHere(); I >= 0) Story.Flags.Add(KNOWN + I); return; }
	const FString Text = FString::Join(*Told, TEXT(" ")).Replace(TEXT("\n"), TEXT(" "));
	for (int i = 0; i < All->Num(); i++)
	{
		const FString Name = (*All)[i]->AsArray()[NAME]->AsString(); int At = -1;
		while ((At = Text.Find(Name, ESearchCase::CaseSensitive, ESearchDir::FromStart, At + 1)) >= 0) if (const int End = At + Name.Len(); End >= Text.Len() || !FChar::IsAlnum(Text[End])) { Story.Flags.Add(KNOWN + i); break; } // not Route 2 in Route 20
	}
}

void ARemasterGame::Recall() // a save from before places were noted: every place up to the furthest that shows in it
{
	for (int i = 0; i < 0x100; i++) if (Story.Flags.Contains(KNOWN + i)) return;
	static constexpr int WAY[] = { 428, 437, 439, 446, 445, 448, 456, 566, 28, 495, 326, 490, 62, 329, 253, 96, 191, 331, 194, 107 }; // the story's own order, a zone of each
	const FObj Scenes = Data->GetObjectField(TEXT("scenes")), Here = Extra ? Extra->GetObjectField(TEXT("here")) : nullptr; if (!Here) return;
	const auto Place = [&](int Of) { int I = -1; Here->TryGetNumberField(FString::FromInt(Of), I); return I; };
	TSet<int> Been = { Place(Saved.Zone), Place(Story.RestZone) }; int Last = -1;
	for (const auto& S : Scenes->Values) for (const auto& V : S.Value->AsObject()->GetArrayField(TEXT("people"))) if (const int Runs = V->AsObject()->GetIntegerField(TEXT("script")); Runs >= 3000 && Runs < 7000 && Story.Beaten.Contains((Runs - 3000) % 2000)) Been.Add(Place(FCString::Atoi(*FString(S.Key))));
	for (int i = 0; i < UE_ARRAY_COUNT(WAY); i++) if (Been.Contains(Place(WAY[i]))) Last = i;
	for (int i = 0; i <= Last; i++) Been.Add(Place(WAY[i]));
	for (const int I : Been) if (I >= 0) Story.Flags.Add(KNOWN + I);
}

bool ARemasterGame::OpenMap()
{
	if (!Extra) return false;
	if (OnShow != EScreen::Map) MapBack = OnShow;
	const auto* P = MapPlace(Cursor = MapHere()); MapEye = MapAt = P ? FVector2D((*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber()) : FVector2D(MAP_WIDE, MAP_HIGH) / 2; bWorld = false; MapOut = 0; Voyage.Map = 0; ReadShores(); Turn(EScreen::Map); return true;
}

static FVector2D OnWorld(int Region) { for (const FRegion& R : Regions) if (R.Id == Region) return { R.X, R.Y }; return { Regions[0].X, Regions[0].Y }; }
void ARemasterGame::OpenWorld(int Why) { if (!OpenMap()) return; Voyage.Map = Why; bWorld = true; MapOut = 1; Cursor = -1; WorldAt = OnWorld(KindOf(Story.Game)->Region); }

void ARemasterGame::PlayMap()
{
	const float Seconds = FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f); MapOut = FMath::FInterpConstantTo(MapOut, bWorld ? 1.f : 0.f, Seconds, 1.25f);
	const auto Show = [&](bool bAll) { bWorld = bAll; Cursor = -1; if (bAll) WorldAt = OnWorld(KindOf(Story.Game)->Region); };
	const bool bBack = Cancel(), bYes = Confirm(), bSwap = Pressed(TEXT("Gamepad_FaceButton_Top"), TEXT("C")) || Pressed(TEXT("Gamepad_LeftShoulder"), TEXT("PageUp")) || Pressed(TEXT("Gamepad_RightShoulder"), TEXT("PageDown"));
	if (Voyage.Map && bBack) { Turn(EScreen::None); bMenu = false; Voyage.Map = 0; return; }
	if (Voyage.Map > 1 && bYes && Cursor >= 0) return AskSail(Regions[Cursor].Id);
	if (bBack && !bWorld) { Turn(MapBack); if (MapBack == EScreen::None) bMenu = false; return; }
	if (!Voyage.Map && (bBack || bSwap || (bWorld && bYes && Cursor == 0))) return Show(!bWorld);
	if (bYes && !bWorld) { const auto* P = MapPlace(MapHere()); if (P) MapAt = FVector2D((*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber()); } // back to where the player is
	const auto Push = [&](const TCHAR* Name, const TCHAR* Key) { return Down(FName(FString(TEXT("Gamepad_DPad_")) + Name), Name, FName(FString(TEXT("Gamepad_LeftStick_")) + Name)) || Down(Key, NAME_None) ? 1 : 0; };
	const FVector2D Way = FVector2D(Push(TEXT("Right"), TEXT("D")) - Push(TEXT("Left"), TEXT("A")), Push(TEXT("Down"), TEXT("S")) - Push(TEXT("Up"), TEXT("W"))).GetSafeNormal();
	double Near = MAX_dbl; const int Was = Cursor; Cursor = -1; const auto Try = [&](int I, FVector2D At, FVector2D Spot, double Reach) { if (const double Far = FVector2D::Distance(At, Spot); Far <= Reach && Far < Near) { Near = Far; Cursor = I; } };
	if (bWorld)
	{
		WorldAt += Way * Seconds * 480; WorldAt.X = FMath::Clamp(WorldAt.X, Lands.Min.X, Lands.Max.X); WorldAt.Y = FMath::Clamp(WorldAt.Y, Lands.Min.Y, Lands.Max.Y);
		for (int i = 0; i < UE_ARRAY_COUNT(Regions); i++) if (Regions[i].Id != STANDIN || Voyage.Shores.Contains(STANDIN)) Try(i, WorldAt, FVector2D(Regions[i].X, Regions[i].Y), Regions[i].Reach);
		return;
	}
	MapAt += Way * Seconds * (Was < 0 ? 90 : 55); // slower over a place, so that small ones are not missed
	MapAt.X = FMath::Clamp(MapAt.X, 0., MAP_WIDE - 1.); MapAt.Y = FMath::Clamp(MapAt.Y, 0., MAP_HIGH - 1.); MapEye = FMath::Vector2DInterpTo(MapEye, MapAt, Seconds, 5);
	const TArray<TSharedPtr<FJsonValue>>* All; if (!Extra->TryGetArrayField(TEXT("places"), All)) return;
	for (int i = 0; i < All->Num(); i++) if (const auto* P = MapPlace(i)) Try(i, MapAt, FVector2D((*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber()), (*P)[REACH]->AsNumber());
}

void ARemasterHUD::DrawLock(float X, float Y, int S, FLinearColor Ink) // 7 wide, 9 high
{
	DrawRect(Ink, X + 2 * S, Y, 3 * S, S); DrawRect(Ink, X + S, Y + S, S, 3 * S); DrawRect(Ink, X + 5 * S, Y + S, S, 3 * S); DrawRect(Ink, X, Y + 4 * S, 7 * S, 5 * S); DrawRect(FLinearColor(0.01f, 0.012f, 0.016f, Ink.A), X + 3 * S, Y + 5 * S, S, 2 * S);
}

void ARemasterHUD::Cloud(const ARemasterGame& G) // a dark mist over all of Unova that is not near a known place; one texel to a pixel of the ROM's map
{
	const TArray<TSharedPtr<FJsonValue>>* All; if (!G.Extra->TryGetArrayField(TEXT("places"), All)) return;
	TArray<FVector2D> Known; int Key = 0; for (int i = 0; i < All->Num(); i++) if (const auto* P = G.MapPlace(i)) { Known.Add({ (*P)[AT_X]->AsNumber(), (*P)[AT_Y]->AsNumber() }); Key = HashCombine(Key, i + 1); }
	if (Clouds && Key == CloudsFor) return;
	constexpr int Wide = SHEET_WIDE, High = SHEET_HIGH; TArray<FColor> Ink; Ink.SetNumUninitialized(Wide * High);
	for (int Y = 0; Y < High; Y++) for (int X = 0; X < Wide; X++)
	{
		const FVector2D At(X - PAST_LEFT, Y - PAST_TOP); double Near = 1e9; for (const FVector2D& K : Known) Near = FMath::Min(Near, FVector2D::Distance(At, K));
		const float Puff = FMath::PerlinNoise2D(At / 26) + 0.5f * FMath::PerlinNoise2D(At / 11 + FVector2D(40, 7)), Rim = FMath::Clamp(FMath::Min3(X, Y, FMath::Min(Wide - 1 - X, High - 1 - Y)) / 16.f, 0.f, 1.f), Lit = 1 + 0.45f * Puff * Rim; // plain at the rim, which goes on past the sheet
		Ink[Y * Wide + X] = FColor(uint8(26 * Lit), uint8(42 * Lit), uint8(56 * Lit), uint8(255 * FMath::SmoothStep(14.f, 21.f, float(Near) + 4 * Puff)));
	}
	if (!Clouds) { Clouds = UTexture2D::CreateTransient(Wide, High, PF_B8G8R8A8); Clouds->Filter = TF_Bilinear; Clouds->AddressX = Clouds->AddressY = TA_Clamp; }
	auto& Mip = Clouds->GetPlatformData()->Mips[0]; FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Ink.GetData(), Ink.Num() * 4); Mip.BulkData.Unlock(); Clouds->UpdateResource(); CloudsFor = Key;
}

void ARemasterHUD::DrawMap(const ARemasterGame& G, int S, float X0, float Y0)
{
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; }; const float W = Canvas->SizeX, H = Canvas->SizeY, T = GetWorld()->GetTimeSeconds();
	const FLinearColor Aqua = Ink(TEXT("5CCFC9")), Deep = Ink(TEXT("1D6264")), Dark = Ink(TEXT("101317")), Grey = Ink(TEXT("8E99A5")); constexpr int CARD = 150, TALL = 206;
	const float Top = Y0 + 28 * S, High = 220 * S, Cy = Y0 + 35 * S, Cx = FMath::Min(W - (CARD + 10) * S, X0 + 480 * S + (W - X0 - 480 * S) * 0.5f - (CARD + 10) * S); const FVector2D Mid(W / 2, Top + High / 2);
	if (!Sheets[0]) for (int i = 0; i < 2; i++) if (auto* Base = LoadObject<UMaterialInterface>(nullptr, i ? TEXT("/Game/Boundless/map/MI_world.MI_world") : TEXT("/Game/Boundless/map/MI_unova.MI_unova"))) Sheets[i] = UMaterialInstanceDynamic::Create(Base, this);
	if (!Sheets[0] || !Sheets[1]) return;

	// one camera for both maps: from Unova's scale to the whole world's
	const float Out = FMath::SmoothStep(0.f, 1.f, G.MapOut), Near = 2.f * S, Whole = FMath::Max<float>(High / Lands.GetSize().Y, (W - (CARD + 20) * S) * 0.72f / Lands.GetSize().X), Scale = FMath::Exp(FMath::Lerp(FMath::Loge(Near / 0.93f), FMath::Loge(Whole), Out)), Mine = Scale * 0.93f; // Scale: of the world's pixels, Mine: of Unova's
	const auto Within = [](double V, double From, double To) { return From > To ? (From + To) / 2 : FMath::Clamp(V, From, To); };
	const FVector2D Half = FVector2D(W, High) / 2 / Near, Eye(Within(G.MapEye.X, Half.X - PAST_LEFT, SHEET_WIDE - PAST_LEFT - Half.X + CARD * S / Near), Within(G.MapEye.Y, Half.Y - PAST_TOP, SHEET_HIGH - PAST_TOP - Half.Y));
	const FVector2D Room = FVector2D(W, High) / 2 / Whole, Far(Within(G.WorldAt.X, Lands.Min.X + Room.X, Lands.Max.X - Room.X) + CARD * S * 0.4f / Whole, Within(G.WorldAt.Y, Lands.Min.Y + Room.Y, Lands.Max.Y - Room.Y)), Look = FMath::Lerp(Worldly(Eye), Far, Out);
	const auto Lay = [&](UMaterialInterface* Sheet, FVector2D At, float Big, float Wide, float Tall) { const FVector2D From = At - FVector2D(W, High) / 2 / Big; DrawMaterial(Sheet, 0, Top, W, High, From.X / Wide, From.Y / Tall, W / Big / Wide, High / Big / Tall); };
	const float Clear = 1 - FMath::SmoothStep(0.12f, 0.5f, Out); const FVector2D Back = Eye + (Look - Worldly(Eye)) / 0.93;
	if (Clear < 1) Lay(Sheets[1], Look, Scale, WORLD_WIDE, WORLD_HIGH);
	if (Clear > 0) { Sheets[0]->SetScalarParameterValue(TEXT("Show"), Clear); Lay(Sheets[0], Back + FVector2D(PAST_LEFT, PAST_TOP), Mine, SHEET_WIDE, SHEET_HIGH);
		Cloud(G); const FVector2D From = Back + FVector2D(PAST_LEFT, PAST_TOP) - FVector2D(W, High) / 2 / Mine; if (Clouds) DrawTexture(Clouds, 0, Top, W, High, From.X / SHEET_WIDE, From.Y / SHEET_HIGH, W / Mine / SHEET_WIDE, High / Mine / SHEET_HIGH, FLinearColor(1, 1, 1, Clear), BLEND_Translucent); }

	const int Small = FMath::Max(1, S - 2); const auto Round = [](FVector2D P) { return FVector2D(FMath::RoundToFloat(P.X), FMath::RoundToFloat(P.Y)); };
	const auto Tag = [&](const FString& Text, FVector2D At, FLinearColor Plate, bool bLocked, float A = 1) // a small plate with a name, its middle at At
	{
		const int Long = Wide(Text) + (bLocked ? 21 : 12); const float X = FMath::RoundToFloat(At.X - Long * Small / 2), Y = FMath::RoundToFloat(At.Y - 8 * Small); Plate.A *= A;
		Slant(X, Y, (Long - 5) * Small, 16, Small, 5, Plate); if (bLocked) DrawLock(X + 7 * Small, Y + 3 * Small, Small, FLinearColor(Grey.R, Grey.G, Grey.B, A)); Write(Text, X + (bLocked ? 17 : 6) * Small, Y, Small, 99, bLocked ? 0.72f * A : A, true);
	};
	const auto Corners = [&](FVector2D At, int R, FLinearColor C) { for (const int Sx : { -1, 1 }) for (const int Sy : { -1, 1 }) { const float Px = At.X + Sx * R * S, Py = At.Y + Sy * R * S, Long = 5 * S; DrawRect(C, Sx < 0 ? Px : Px - Long, Sy < 0 ? Py : Py - S, Long, S); DrawRect(C, Sx < 0 ? Px : Px - S, Sy < 0 ? Py : Py - Long, S, Long); } };
	const auto Aim = [&](FVector2D At, bool bOn) { const int R = (bOn ? 9 : 10) + (FMath::Frac(T * 1.6f) < 0.5f); Corners(At + FVector2D(S, S), R, Ink(TEXT("000000"), 0.7f)); Corners(At, R, bOn ? FLinearColor::White : Aqua); };
	FString Name; TArray<FString> Said, There; bool bLocked = false; const TArray<TSharedPtr<FJsonValue>>* All = nullptr; G.Extra->TryGetArrayField(TEXT("places"), All);

	if (G.MapOut <= 0 && All) // Unova's places
	{
		const auto Of = [&](FVector2D P, float Up = 0) { return Round(Mid + (P + FVector2D(0.5, 0.5 - Up) - Eye) * Near); }; const auto Spot = [&](const TArray<TSharedPtr<FJsonValue>>& P) { return Of(FVector2D(P[AT_X]->AsNumber(), P[AT_Y]->AsNumber()), P.IsValidIndex(LIFT) ? P[LIFT]->AsNumber() : 0); };
		const auto Town = [&](const FString& N) { return N.EndsWith(TEXT(" Town")) || N.EndsWith(TEXT(" City")) || N.EndsWith(TEXT(" League")); }; const int Here = G.MapHere();
		for (const bool bTowns : { false, true }) for (int i = 0; i < All->Num(); i++) if (const auto* P = G.MapPlace(i))
		{
			const FString N = (*P)[NAME]->AsString(); if (Town(N) != bTowns || N.StartsWith(TEXT("Route "))) continue; const FVector2D At = Spot(*P); const bool bOn = i == G.Cursor;
			if (At.X < -60 * S || At.X > W + 60 * S || At.Y < Top || At.Y > Top + High) continue;
			if (!bTowns) { Disc(At.X, At.Y, 3, Small, Dark); Disc(At.X, At.Y, 2, Small, bOn ? FLinearColor::White : Ink(TEXT("F2B63C"))); continue; }
			Disc(At.X, At.Y, 6, Small, Dark); Disc(At.X, At.Y, 5, Small, bOn ? FLinearColor::White : Aqua); Disc(At.X, At.Y, 3, Small, Dark); Disc(At.X, At.Y, 1, Small, FLinearColor::White);
			if (!bOn) Tag(N, At + FVector2D(0, 17 * Small), Ink(TEXT("101317"), 0.78f), false);
		}
		if (const auto* P = G.MapPlace(Here)) // the player
		{
			const FVector2D At = Spot(*P); const int Man = Small; const float Beat = FMath::Frac(T * 0.7f); const int R = 6 + FMath::RoundToInt(12 * Beat);
			for (int i = 0; i < 40; i++) { const float A = 2 * PI * i / 40; DrawRect(FLinearColor(1, 0.25f, 0.18f, 1 - Beat), At.X + FMath::Cos(A) * R * Small, At.Y + FMath::Sin(A) * R * 0.8f * Small, 2 * Small, 2 * Small); }
			if (const int Pose = G.Hero.Sprite) Picture(FString::FromInt(Pose), TEXT("sprites"), FIntRect(3 * 32, 0, 4 * 32, 32), At.X - 16 * Man, At.Y - (34 + (FMath::Frac(T * 0.9f) < 0.5f)) * Man, Man); // looking at us
		}
		if (const auto* P = G.MapPlace(G.Cursor))
		{
			Name = (*P)[NAME]->AsString(); Said.Add((*P)[SAID]->AsString()); for (const auto& V : (*P)[THERE]->AsArray()) if (!V->AsString().Contains(TEXT("{"))) There.Add(V->AsString());
		}
		const FVector2D At = Of(G.MapAt, 0.8f); Aim(At, Name.Len() > 0); if (Name.Len()) Tag(Name, At + FVector2D(0, 11 * S + 9 * Small), Ink(TEXT("1D6264")), false);
	}
	else if (G.MapOut >= 1) // the regions
	{
		const auto Of = [&](FVector2D P) { return Round(Mid + (P - Look) * Scale); };
		const int Here = KindOf(G.Story.Game)->Region; const auto StateOf = [&](int i) { const auto* Q = G.Voyage.Shores.Find(Regions[i].Id); return Q ? Q->State : Regions[i].Id == Here ? EAccess::Going : EAccess::NotMade; };
		for (int i = UE_ARRAY_COUNT(Regions) - 1; i >= 0; i--)
		{
			if (Regions[i].Id == STANDIN && !G.Voyage.Shores.Contains(STANDIN)) continue;
			const bool bOn = i == G.Cursor, bHere = Regions[i].Id == Here; const EAccess Is = StateOf(i); const bool bShut = Is == EAccess::NotMade || Is == EAccess::Broken;
			const FLinearColor Plate = bShut ? Ink(bOn ? TEXT("3A444F") : TEXT("14191F"), bOn ? 1 : 0.72f) : Is == EAccess::Open || bHere ? (bOn ? Ink(TEXT("2A918F")) : Deep) : Is == EAccess::New ? Ink(bOn ? TEXT("3C78C8") : TEXT("28508C")) : Ink(bOn ? TEXT("B87820") : TEXT("7C5014"));
			Tag((Is == EAccess::Open ? TEXT("\u2605 ") : TEXT("")) + FString(Regions[i].Name), Of(FVector2D(Regions[i].X, Regions[i].Y)), Plate, bShut || (Is == EAccess::Going && !bHere));
		}
		Aim(Of(G.WorldAt), G.Cursor >= 0);
		if (G.Cursor >= 0)
		{
			const EAccess Is = StateOf(G.Cursor); const auto* Q = G.Voyage.Shores.Find(Regions[G.Cursor].Id); const bool bFree = G.Story.Flags.Contains(CLEARED); Name = Regions[G.Cursor].Name; bLocked = Is == EAccess::NotMade || Is == EAccess::Broken;
			if (Is == EAccess::Open) Said.Add(TEXT("\u2605 Global access"));
			if (Regions[G.Cursor].Id == Here) { Said.Add(TEXT("Your journey is here.")); There.Add(FString::Printf(TEXT("Badges: %d of 8"), G.Story.Badges.Num())); }
			else if (Is == EAccess::NotMade) Said.Add(TEXT("Coming soon! This region is still in development."));
			else if (Is == EAccess::Broken) Said.Add(TEXT("This journey cannot be opened now."));
			else if (Is == EAccess::New) { Said.Add(TEXT("A new journey")); There.Add(TEXT("You start anew here.")); There.Add(TEXT("Your team is kept for you.")); }
			else if (Is == EAccess::Going) Said.Add(FString::Printf(TEXT("Your journey goes on: %d %s."), Q->Badges, Q->Badges == 1 ? TEXT("badge") : TEXT("badges")));
			else There.Add(bFree ? Q->bTeam ? TEXT("Your team may come along. Another one waits there.") : TEXT("Your team comes along.") : Q->bTeam ? TEXT("Your team there waits for you.") : TEXT("The team we keep for you waits there."));
		}
	}

	// over the map: the bars, and the card of what the cursor is on
	DrawRect(Dark, 0, 0, W, Top - S); DrawRect(Aqua, 0, Top - S, W, S); for (int i = 0; i < 4; i++) Slant(X0 + (12 + i * 7) * S, Y0 + 8 * S, 3 * S, 12, S, 6, Aqua); Write(G.Voyage.Map > 1 ? FString(TEXT("Where shall we sail?")) : G.bWorld ? FString(TEXT("World Map")) : G.Word(TEXT("map")), X0 + 48 * S, Y0 + 6 * S, S, 99, 1, true);
	const FString Help = G.Named(G.Voyage.Map > 1 ? TEXT("{btn:A} Sail   {btn:B} Back") : G.Voyage.Map ? TEXT("{btn:B} Close") : G.bWorld ? TEXT("{btn:A} Choose   {btn:X} Unova   {btn:B} Back") : TEXT("{btn:A} Your place   {btn:X} World   {btn:B} Back"));
	DrawRect(Dark, 0, Top + High, W, H - Top - High); DrawRect(Deep, 0, Top + High, W, S); Write(Help, X0 + (468 - Wide(Help)) * S, Y0 + 251 * S, S, 99, 1, true);
	if (Name.Len())
	{
		const TArray<FString> Title = Fold(Name, CARD - (bLocked ? 36 : 20)); TArray<FString> Text; for (const FString& V : Said) Text.Append(Fold(V, CARD - 18)); TArray<TPair<FString, bool>> List; for (const FString& V : There) { bool bFirst = true; for (const FString& L : Fold(V, CARD - 31)) { List.Add({ L, bFirst }); bFirst = false; } }
		const int Rows = Title.Num() + Text.Num() + List.Num(), Long = FMath::Min(TALL, 6 + Rows * 16 + 7 + (List.Num() ? 6 : 0) + 8); const FLinearColor Line = bLocked ? Ink(TEXT("5A6672")) : Aqua; float Y = Cy + 6 * S;
		Shape(Cx + 2 * S, Cy + 3 * S, CARD, Long, S, FIntVector4(3, 12, 3, 12), Ink(TEXT("000000"), 0.4f)); Shape(Cx, Cy, CARD, Long, S, FIntVector4(3, 12, 3, 12), bLocked ? Ink(TEXT("3A444F")) : Deep); Shape(Cx + S, Cy + S, CARD - 2, Long - 2, S, FIntVector4(3, 12, 3, 12), Dark);
		if (bLocked) DrawLock(Cx + (CARD - 22) * S, Cy + 10 * S, S, Grey);
		const auto Put = [&](const FString& L, int In) { if (Y <= Cy + (Long - 18) * S) Write(L, Cx + In * S, Y, S, 99, 1, true); Y += 16 * S; };
		for (const FString& L : Title) Put(L, 10); DrawRect(Line, Cx + 10 * S, Y + 2 * S, (CARD - 20) * S, S); Y += 7 * S; for (const FString& L : Text) Put(L, 10);
		if (List.Num()) Y += 6 * S; for (const auto& L : List) { if (L.Value && Y <= Cy + (Long - 18) * S) Slant(Cx + 10 * S, Y + 4 * S, 3 * S, 8, S, 4, Aqua); Put(L.Key, 21); }
	}
	if (G.Wipe < 1) DrawRect(FLinearColor(0, 0, 0, 1 - G.Wipe), 0, 0, W, H);
}
