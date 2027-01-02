// Mistralton Gym's wind (convert/wind.py): one clock for the whole hall, a blast south over the open tiles, the big fans, the wind meters and the two crates.
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "GameFramework/Actor.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterWind, Log, All);

using FModels = TArray<UStaticMeshComponent*>; FModels Models(AActor* Stage, const TArray<TSharedPtr<FJsonValue>>& Names, FVector At, USceneComponent* To = nullptr); // Nimbasa.cpp

namespace
{
constexpr float TILE = 100, RATE = 30, RISES = 60, BLOWS = 120, LASTS = 60 / RATE, PACE = 14;                   // the clock's pictures a second, as the field of the ROM: a walker gets through the hall too (-WindCheck), when the wind rises and blows; seconds of a blast, tiles a second in flight
constexpr int GYM = 108, HATCH_ROW = 8, DOORSTEP = 50, FALLS = 9;                                           // the tile before Skyla's stage blows one out of the door; the guide falls so many tiles south of where he stood: the script then walks the player up to him
constexpr int SE_FLY = 2072, SE_HUM = 2073, SE_AGAINST = 2074, SE_BLAST = 2076, SE_CRATE = 2077, SE_GUST = 2078, SE_LAND = 2079;
const TCHAR OPEN = '.', START = '2', OUTWARD = '3', STILL = '4';
}

struct FGale
{
	TArray<FString> Rows; bool bOn = false, bHum = false; float Clock = 0, HumLeft = 0; int Heard = -1;       // bOn: the first step onto row 42 starts the clock
	float Blast = -1, Lift = 0.3f, Ends = LASTS; int Id = 255; FIntPoint To; bool bFlies = false, bAgainst = false, bOut = false, bDown = false, bOver = false; // Blast: its seconds, or -1; Lift: when it takes somebody; bOver: over walls; bAgainst: somebody stops them
	FModels Blades, Wheels; float Turn = 0, Spin = 0, FanPace = 1, MeterPace = 2, Streaks = 0;
	struct FCrate { FIntPoint At; FModels Whole; TArray<TPair<UStaticMeshComponent*, FVector>> Bits; float Broken = -1; }; TArray<FCrate> Crates;
	TCHAR On(FIntPoint T) const { return Rows.IsValidIndex(T.Y) && Rows[T.Y].IsValidIndex(T.X) ? Rows[T.Y][T.X] : '1'; }
	int Force() const { return Blast >= 0 ? 2 : Clock >= RISES; }
};

void ARemasterGame::ReadWind()
{
	Gale.Reset(); if (Zone != GYM) return;
	FString Text; FObj D; if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("../extracted/game/wind.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) { UE_LOG(LogRemasterWind, Error, TEXT("extracted/game/wind.json is missing: run convert/wind.py")); return; }
	Gale = MakeShared<FGale>(); auto& W = *Gale; for (const auto& V : D->GetArrayField(TEXT("tiles"))) W.Rows.Add(V->AsString()); W.bOn = Hero.At.Y < 42;
	const auto At = [](const TSharedPtr<FJsonValue>& V) { const auto& P = V->AsArray(); return FVector(P[0]->AsNumber(), P[1]->AsNumber(), P.Num() > 2 ? P[2]->AsNumber() : 0) * TILE; };
	for (const auto& V : D->GetArrayField(TEXT("crates"))) { const FVector P = At(V) / TILE; W.Crates.AddDefaulted_GetRef().At = { int(P.X), int(P.Y) }; }
	if (!Stage) return;
	const auto Put = [&](const TCHAR* Name, FVector P) { return Models(Stage, { D->TryGetField(Name) }, P); };
	Put(TEXT("fan"), FVector::ZeroVector); for (const auto& V : D->GetArrayField(TEXT("hubs"))) W.Blades.Append(Put(TEXT("blade"), At(V)));
	for (const auto& V : D->GetArrayField(TEXT("meters"))) { Put(TEXT("meter"), At(V)); W.Wheels.Append(Put(TEXT("wheel"), At(V) + FVector(TILE / 2, TILE / 2, 0))); }
	for (auto& C : W.Crates)
	{
		const FVector P = FVector(C.At) * TILE; C.Whole = Put(TEXT("crate"), P);
		for (const auto& V : D->GetArrayField(TEXT("bits"))) { const FVector Home = P + At(V->AsObject()->TryGetField(TEXT("at"))); for (auto* B : Models(Stage, { V->AsObject()->TryGetField(TEXT("mesh")) }, Home)) { B->SetVisibility(false); C.Bits.Emplace(B, Home); } }
	}
}

void ARemasterGame::Propellers() { if (Gale) Gale->bHum = true; } // 0x2BB

float ARemasterGame::Gust(int Id) // 0x28E: a blast for the story; how long the script waits
{
	const FFigure* F = Id == 255 ? &Hero : Who(Id); if (!Gale || !F) return 0; auto& W = *Gale;
	W.Id = Id; W.To = F->At + FIntPoint(0, FALLS); W.Lift = 0.9f; W.bFlies = W.bOver = true; W.bAgainst = W.bOut = W.bDown = false; W.Blast = 0; W.Ends = W.Lift + FALLS / PACE + 0.5f; // as the ROM: straight on, whatever is there
	if (Speaker) Speaker->Play(SE_GUST, false, 0.9f);
	return W.Ends;
}

bool ARemasterGame::Blown() // at the end of a step and while standing: does the wind have the player now?
{
	if (!Gale) return false; auto& W = *Gale; if (W.Blast >= 0) return true;
	const TCHAR On = W.On(Hero.At); if (On == START) W.bOn = true;
	W.bOut = On == OUTWARD; if (!W.bOut && (!W.bOn || On == STILL || W.Clock < BLOWS)) return false;
	W.Id = 255; W.To = Hero.At; W.bDown = W.bAgainst = W.bOver = false; W.Lift = 0.3f; W.Blast = 0; W.Ends = LASTS;
	if (W.bOut) { W.To.Y = DOORSTEP; W.bOver = true; }
	else if (On == OPEN) for (FIntPoint T = Hero.At + FIntPoint(0, 1); W.On(T) == OPEN; T.Y++) // over what is blocked, but never down onto it
	{
		if ((W.bAgainst = People.ContainsByPredicate([&](const FFigure& F) { return F.At == T && F.Id != 254; }))) break;
		if (Open(Ground(T))) { W.bOver |= T.Y - W.To.Y > 1; W.To = T; }
	}
	W.bFlies = W.To != Hero.At; if (W.bFlies) W.Ends = FMath::Max<float>(LASTS, W.Lift + (W.To.Y - Hero.At.Y) / PACE + 0.2f);
	if (Speaker) { Speaker->Play(SE_GUST, false, 0.5f); Speaker->Play(SE_BLAST, false, W.Ends); }
	UE_LOG(LogRemasterWind, Verbose, TEXT("blast at %d,%d, to %d,%d"), Hero.At.X, Hero.At.Y, W.To.X, W.To.Y); return true;
}

bool ARemasterGame::Windy() const { return Gale && Gale->bOn && (Gale->Blast >= 0 || Gale->Clock > RATE / 10); } // no: a blast has just passed, a whole round to run

void ARemasterGame::PlayWind(float Seconds)
{
	if (!Gale) return; auto& W = *Gale; auto& L = WeatherLuck;
	const auto Dust = [&](FVector At) { if (Stage) for (int i = 0; i < 9; i++) { const float Life = L.FRandRange(0.3f, 0.6f); Sparks.Add({ Base + At * TILE + FVector(L.FRandRange(-35, 35), L.FRandRange(-10, 30), 0), FVector(L.FRandRange(-130, 130), L.FRandRange(20, 160), 50), Life, Life, float(L.FRandRange(6.f, 12.f)), 0, FLinearColor(0.34f, 0.31f, 0.25f, 0.6f), 0 }); } }; // Puff's is white, and blinds in this dark hall
	const auto Sound = [&](int Se, float Long = 0) { if (Speaker) Speaker->Play(Se, false, Long); };
	if (W.Blast < 0) { if (W.bOn && W.On(Hero.At) != STILL && !Runner.On() && !bMenu && !Pages.Num() && OnShow == EScreen::None && Spotter < 0 && !Staging && !FadeTo) W.Clock = FMath::Min(BLOWS, W.Clock + Seconds * RATE); }
	else if (FFigure* F = W.Id == 255 ? &Hero : Who(W.Id); !F) W.Blast = -1;
	else
	{
		const float Was = W.Blast; W.Blast += Seconds;
		if (W.bFlies && Was < W.Lift && W.Blast >= W.Lift)
		{
			const int Far = FMath::Max(1, W.To.Y - F->At.Y); F->Queue.Reset(); F->From = F->At; F->At = W.To; F->Moving = 1; F->Speed = PACE / Far; F->bStill = true; Sound(SE_FLY, Far / PACE);
		}
		else if (W.bFlies && W.Blast > W.Lift && !W.bDown)
		{
			const float Gone = 1 - FMath::Clamp(F->Moving, 0.f, 1.f), Line = FMath::Lerp(float(F->From.Y), float(F->At.Y), Gone); const int Round[] = { SOUTH, WEST, NORTH, EAST }; F->Facing = Round[int(W.Blast * 14) % 4];
			F->Raise = FMath::Sin(PI * Gone) * (W.bOut ? 2.2f : W.bOver ? 1.3f : 0.35f);
			for (auto& C : W.Crates) if (W.bOut && C.Broken < 0 && Line >= C.At.Y)
			{
				C.Broken = 0; Sound(SE_CRATE); for (auto* M : C.Whole) M->SetVisibility(false); for (auto& B : C.Bits) B.Key->SetVisibility(true); Dust(FVector(C.At) + FVector(0.5f, 0.5f, 0.6f));
			}
			if (F->Moving <= 0)
			{
				W.bDown = true; F->bStill = false; F->Raise = 0; F->Facing = W.bOut ? SOUTH : NORTH; F->From = F->At; Sound(W.bAgainst || W.Id != 255 ? SE_AGAINST : SE_LAND); Dust(Place(*F) / TILE);
				if (W.bAgainst) if (FFigure* P = People.FindByPredicate([&](const FFigure& Q) { return Q.At == F->At + FIntPoint(0, 1); })) // a trainer one is blown against looks up, and wants a battle
				{
					const int Looked = P->Facing; P->Facing = NORTH; if (Sees(*P)) F->Facing = SOUTH; else P->Facing = Looked; if (Stage) Pose(*P, false);
				}
			}
		}
		if (Stage) { Pose(*F, false); if (!W.bFlies) F->Quad->AddRelativeLocation(FVector(FMath::Sin(W.Blast * 45) * 4 * FMath::Max(0.f, 1 - W.Blast / LASTS), 0, 0)); } // braced
		if (W.Blast >= W.Ends && (!W.bFlies || W.bDown)) { W.Blast = -1; W.Clock = 0; if (Stage) Pose(*F, false); if (W.bOut) { W.bOut = false; Enter(Hero.At); } }
	}
	if (!Stage) return;
	const int Force = W.Force(); const float Fans[] = { 1, 2, 3 }, Meters[] = { 2, 5, 11 };
	W.FanPace = FMath::FInterpConstantTo(W.FanPace, Fans[Force], Seconds, 4.5f); W.MeterPace = FMath::FInterpConstantTo(W.MeterPace, Meters[Force], Seconds, 5.6f);
	W.Turn = FMath::Fmod(W.Turn + Seconds * W.FanPace * 110, 360.f); W.Spin = FMath::Fmod(W.Spin + Seconds * W.MeterPace * 110, 360.f);
	for (auto* C : W.Blades) C->SetRelativeRotation(FRotator(W.Turn, 0, 0)); for (auto* C : W.Wheels) C->SetRelativeRotation(FRotator(0, W.Spin, 0));
	for (auto& C : W.Crates) if (C.Broken >= 0)
	{
		C.Broken += Seconds; const float T = C.Broken; for (int i = 0; i < C.Bits.Num(); i++) { auto& B = C.Bits[i]; B.Key->SetVisibility(T < 1.1f); B.Key->SetRelativeLocationAndRotation(B.Value + FVector((i - 2) * 130 * T, 220 * T, 330 * T - 490 * T * T), FRotator(T * 400, T * 230 * (i - 2), 0)); }
	}
	if (W.bHum && ((W.HumLeft -= Seconds) <= 0 || Force != W.Heard)) { const float Loud[] = { 0.3f, 0.55f, 0.9f }; W.Heard = Force; W.HumLeft = 1; if (Speaker) Speaker->Play(SE_HUM, false, 1.1f, Loud[Force]); } // shortcut: louder, not higher as in the ROM; when the speaker can bend a pitch
	// the air: thin lines and dust just over the open floor, longer and closer together until it blows
	const float Grows = Force == 2 ? 1 : Force ? 0.15f + 0.45f * (W.Clock - RISES) / (BLOWS - RISES) : 0; const bool bDust = !Grows;
	for (W.Streaks += Seconds * (bDust ? 20 : 1500 * Grows); W.Streaks >= 1; W.Streaks--)
	{
		const FIntPoint T = Hero.At + FIntPoint(L.RandRange(-17, 17), L.RandRange(-15, 8)); int Clear = 0; while (Clear < 9 && W.On(T + FIntPoint(0, Clear)) == OPEN && Open(Ground(T + FIntPoint(0, Clear)))) Clear++;
		if (Clear < 2 || Sparks.Num() > 260) continue; // the last tile before a wall is half hidden behind nothing, the lines are drawn over everything
		const FVector At = Base + FVector(T.X + L.FRand(), T.Y + L.FRand() * 0.5f, Height(T) + L.FRandRange(0.06f, 0.5f)) * TILE; const float Pace = FMath::Min(FMath::Lerp(3.f, 13.f, Grows), (Clear - 1) / 0.5f), Life = FMath::Clamp((Clear - 1) / Pace - 0.35f, 0.14f, 0.45f);
		if (bDust || L.FRand() < 0.35f) Sparks.Add({ At, FVector(L.FRandRange(-12, 12), Pace * TILE * 0.8f, 6), Life, Life, float(L.FRandRange(4.f, 7.f)), 0, FLinearColor(0.58f, 0.53f, 0.41f, 0.7f), 0 });
		else Sparks.Add({ At, FVector(0, Pace * TILE, 0), Life, Life, 3, 0, FLinearColor(0.60f, 0.72f, 0.72f, 0.25f + 0.35f * Grows), 2 });
	}
}

// ---- -WindCheck ----

void ARemasterGame::CheckWind()
{
	int Wrong = 0; const auto Check = [&](bool bOk, const FString& What) { if (!bOk) ++Wrong; if (bOk) UE_LOG(LogRemasterWind, Display, TEXT("files of the wind: %s"), *What) else UE_LOG(LogRemasterWind, Error, TEXT("wind check: %s"), *What); };
	const FObj* S; if (!Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(GYM), S)) return Check(false, TEXT("zone 108 is not in scenes.json"));
	Zone = GYM; Width = (*S)->GetIntegerField(TEXT("w")); Depth = (*S)->GetIntegerField(TEXT("h")); Blocked.Reset(); Heights.Reset(); People.Reset(); Hero = FFigure(); Hero.Id = 255;
	for (const auto& V : (*S)->GetArrayField(TEXT("blocked"))) Blocked.Add(V->AsString());
	for (const auto& R : (*S)->GetArrayField(TEXT("height"))) { auto& Line = Heights.AddDefaulted_GetRef(); for (const auto& V : R->AsArray()) Line.Add(V->AsNumber()); }
	for (const auto& V : (*S)->GetArrayField(TEXT("people"))) { const FObj O = V->AsObject(); FFigure& F = People.AddDefaulted_GetRef(); F.Id = O->GetIntegerField(TEXT("id")); F.At = F.From = { (int)O->GetIntegerField(TEXT("x")), (int)O->GetIntegerField(TEXT("z")) }; }
	ReadOver(); Hero.At = { 1, 33 }; ReadWind(); if (!Gale) return Check(false, TEXT("no wind.json"));
	const auto Stands = [&](FIntPoint At, float Clock) { Gale->Blast = -1; Gale->Clock = Clock; Gale->bOn = true; Hero.At = Hero.From = At; Hero.Moving = 0; };
	const auto Pictures = [&](int Most) { int n = 0; do { if (Hero.Moving > 0 && (Hero.Moving -= Hero.Speed / RATE) <= 0) Hero.From = Hero.At; Blown(); PlayWind(1 / RATE); } while (++n < Most && (Gale->Blast >= 0 || Gale->Clock > 0)); return n; }; // one whole round
	const auto Blasted = [&](FIntPoint At) { Stands(At, BLOWS); Blown(); const FIntPoint To = Gale->Blast >= 0 ? Gale->To : At; Gale->Blast = -1; Hero.At = At; return To; };

	Stands({ 1, 33 }, 0); int n = Pictures(600); Check(Hero.At == FIntPoint(1, 40) && n >= 178 && n <= 184, FString::Printf(TEXT("from 1,33 to %d,%d, a round of %d pictures"), Hero.At.X, Hero.At.Y, n));
	int Kept = 0, Sheltered = 0; for (int z = 0; z < 50; z++) for (int x = 0; x < 23; x++) if (const TCHAR On = Gale->On({ x, z }); Open(Ground({ x, z })) && (On == '1' || On == START)) { Sheltered++; Kept += Blasted({ x, z }) == FIntPoint(x, z); }
	Stands({ 10, 27 }, 0); Hero.At = { 11, 45 }; n = Pictures(600); Check(Kept == Sheltered && Sheltered > 50 && Hero.At == FIntPoint(11, 45), FString::Printf(TEXT("%d of %d sheltered tiles hold"), Kept, Sheltered));
	Stands({ 11, 6 }, 90); for (int i = 0; i < 600; i++) { Blown(); PlayWind(1 / RATE); } Check(Gale->Clock == 90 && Gale->Blast < 0, TEXT("the clock stands in still air"));
	Stands({ 11, 45 }, 0); Gale->bOn = false; for (int i = 0; i < 300; i++) { Blown(); PlayWind(1 / RATE); } const bool bQuiet = Gale->Clock == 0; Hero.At = { 11, 42 }; Blown(); Check(bQuiet && Gale->bOn, TEXT("row 42 starts the clock, nothing before it"));
	Stands({ 11, HATCH_ROW }, 0); Blown(); Check(Gale->To == FIntPoint(11, DOORSTEP) && Open(Ground(Gale->To)), TEXT("from 11,8 out of the door")); Gale->Blast = -1;

	// every step with its time, or waiting as long; a state is a tile and the clock
	int Last = 0; const auto Goes = [&](float Pace, float Late) { Last = FMath::CeilToInt((BLOWS - Late * RATE) * Pace / RATE); }; // Late: seconds one needs to set off after a blast
	using FAt = TTuple<FIntPoint, int>; TMap<FIntPoint, FIntPoint> Falls; TSet<FIntPoint> Landed; const FIntPoint Ways[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 }, { 0, 0 } };
	const auto Way = [&](FIntPoint From, FIntPoint Goal) // how many steps, -1 none
	{
		TMap<FAt, int> Far; TArray<FAt> Todo; Far.Add({ From, 0 }, 0); Todo.Add({ From, 0 });
		for (int i = 0; i < Todo.Num(); i++)
		{
			const FIntPoint T = Todo[i].Get<0>(); const int Phase = Todo[i].Get<1>(), D = Far[Todo[i]]; if (T == Goal) return D;
			for (const FIntPoint W : Ways)
			{
				FIntPoint To = T + W; if (W != FIntPoint(0, 0) && Reach(Floor(T, false), To) < 0) continue;
				const TCHAR On = Gale->On(To); if (On == OUTWARD) continue; int Next = On == STILL ? Phase : Phase + 1;
				if (Next >= Last && On != STILL) { if (!Falls.Contains(To)) Falls.Add(To, Blasted(To)); if (Falls[To] != To) Landed.Add(Falls[To]); To = Falls[To]; Next = 0; }
				if (!Far.Contains({ To, Next })) { Far.Add({ To, Next }, D + 1); Todo.Add({ To, Next }); }
			}
		}
		return -1;
	};
	const FIntPoint Door(11, 49), Skyla(11, 3); Goes(4, 0.3f); n = Way(Door, Skyla); UE_LOG(LogRemasterWind, Display, TEXT("files of the wind: a walker reaches Skyla: %s, %d steps"), n > 0 ? TEXT("yes") : TEXT("no"), n);
	Goes(8, 0.3f); Landed.Reset(); Way(Door, { -1, -1 }); n = Way(Door, Skyla); Check(n > 0, FString::Printf(TEXT("from the door to Skyla in %d steps, running and 0.3 s late after every blast"), n));
	int Stuck = 0, Shut = 0; const TSet<FIntPoint> All = Landed; for (const FIntPoint T : All) { Shut += !Open(Ground(T)); if (Way(T, Door) < 0 || Way(T, Skyla) < 0) { Stuck++; UE_LOG(LogRemasterWind, Error, TEXT("wind check: stuck at %d,%d"), T.X, T.Y); } }
	Check(!Stuck && !Shut && All.Num() > 10, FString::Printf(TEXT("%d places where one lands, %d without a way on, %d blocked"), All.Num(), Stuck, Shut));
	UE_LOG(LogRemasterWind, Display, TEXT("wind check: %d wrong"), Wrong);
}
