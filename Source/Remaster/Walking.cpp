// The Pokemon that walks behind the player, which Boundless adds: the first of the party that can fight. Its pictures, and what it does and says when it is talked to, are the ROM's (convert/walk.py -> extracted/game/walk.json).
#include "RemasterGame.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterWalk, Log, All);

enum { OUT_STATE = 0x5004 }; // the script's variable: 0 it walks along, 1 and 3 put away for a scene, 2 it jumps out of its Ball now
constexpr float TILE = 100; static const FIntPoint WAYS[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };
constexpr float POP = 0.5f; constexpr int RULE = 20, GENERAL = 70, PER_PLACE = 30, FIRST = 12;

struct FWalkTalk
{
	struct FTurn { int Move, Word, Sound, Feeling; }; struct FAnswer { TArray<FTurn> Turns; int Yes = 0, No = 0, Friend = 0, Mood = 0; }; struct FBeat { int Way, Long, East, Up, South, Cries; };
	TArray<uint8> Rules; TMap<int, FIntPoint> Places; TArray<FAnswer> Answers; TArray<TArray<FBeat>> Moves; TMap<int, int> Kinds, Sizes; TArray<TArray<FString>> Said; TArray<int> Natures;
	int Answer = -1, Turn = 0, Beat = -1; float Left = 0; bool bAsks = false; FString Asking; FVector Shift = FVector::ZeroVector; // what goes on: the answer, whose turn of it, and the beat of its movement
	int Feeling = 0; float FeelingLeft = 0, Popped = -1; int Mood = 0, Home = SOUTH;
};

void ARemasterGame::ReadWalk()
{
	FString Text; TSharedPtr<FJsonObject> O; if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("extracted/game/walk.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O)) return;
	Walker = MakeShared<FWalkTalk>(); FWalkTalk& T = *Walker; const auto Ints = [](const TSharedPtr<FJsonValue>& V) { TArray<int> R; for (const auto& N : V->AsArray()) R.Add((int)N->AsNumber()); return R; };
	const FString Hex = O->GetStringField(TEXT("rules")); T.Rules.SetNum(Hex.Len() / 2); HexToBytes(Hex, T.Rules.GetData());
	for (const auto& P : O->GetObjectField(TEXT("zones"))->Values) { const TArray<int> V = Ints(P.Value); T.Places.Add(FCString::Atoi(*FString(P.Key)), { V[0], V[1] }); }
	for (const auto& V : O->GetArrayField(TEXT("answers")))
	{
		FWalkTalk::FAnswer& A = T.Answers.AddDefaulted_GetRef(); const auto& Q = V->AsObject(); A.Friend = Q->GetIntegerField(TEXT("friend")); A.Mood = Q->GetIntegerField(TEXT("mood"));
		for (const auto& W : Q->GetArrayField(TEXT("turns"))) { const TArray<int> N = Ints(W); A.Turns.Add({ N[0], N[1], N[2], N[3] }); }
		if (const auto& Asks = Q->GetArrayField(TEXT("asks")); Asks.Num()) { A.Yes = (int)Asks[0]->AsNumber(); A.No = (int)Asks[1]->AsNumber(); }
	}
	for (const auto& V : O->GetArrayField(TEXT("moves"))) { auto& M = T.Moves.AddDefaulted_GetRef(); for (const auto& W : V->AsArray()) { const TArray<int> N = Ints(W); M.Add({ N[0], N[1], N[2], N[3], N[4], N[5] }); } }
	for (const TCHAR* Key : { TEXT("kinds"), TEXT("sizes") }) for (const auto& P : O->GetObjectField(Key)->Values) (Key[0] == 'k' ? T.Kinds : T.Sizes).Add(FCString::Atoi(*FString(P.Key)), (int)P.Value->AsNumber());
	for (const auto& V : O->GetArrayField(TEXT("said"))) { auto& P = T.Said.AddDefaulted_GetRef(); for (const auto& W : V->AsArray()) P.Add(W->AsString()); }
	T.Natures = Ints(O->TryGetField(TEXT("natures")));
}

FMon* ARemasterGame::Lead() { return Story.Party.FindByPredicate([&](const FMon& M) { return M.Now > 0 && !Hatches.Contains(int(&M - Story.Party.GetData())); }); } // one about to hatch comes out only afterwards

bool ARemasterGame::BuddyOut() const { return Buddy.Quad && Buddy.Quad->IsVisible(); }

void ARemasterGame::BuddyTo(FIntPoint To) // a step after the player, onto the tile they leave
{
	if (!Buddy.Quad || Buddy.At == To) return;
	const FIntPoint Way = To - Buddy.At; Buddy.Facing = Way.X < 0 ? WEST : Way.X > 0 ? EAST : Way.Y < 0 ? NORTH : SOUTH; Buddy.From = FMath::Abs(Way.X) + FMath::Abs(Way.Y) > 2 ? To : Buddy.At; Buddy.At = To;
	Buddy.Speed = Hero.Speed; Buddy.Moving = Hero.Moving; Buddy.Quad->SetVisibility(true); if (Walker->Mood) Walker->Mood -= FMath::Sign(Walker->Mood);
}

bool ARemasterGame::DressMon(FFigure& F, int Index) // a walking Pokemon's own picture on a figure
{
	const FString Name = FString::Printf(TEXT("MI_mon_w%d"), Index); UMaterialInterface* Skin = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/%s.%s"), *Name, *Name)); if (!Skin || !Walker->Sizes.Contains(Index)) return false;
	F.Sprite = Index; F.Frames = 8; F.Size = FVector2D(Walker->Sizes[Index]) / 16;
	F.Quad = NewObject<UStaticMeshComponent>(Stage); F.Quad->SetMobility(EComponentMobility::Movable); F.Quad->SetupAttachment(Stage->GetRootComponent()); F.Quad->SetStaticMesh(Plane); F.Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision); F.Quad->bCastShadowAsTwoSided = true;
	F.Look = UMaterialInstanceDynamic::Create(Skin, F.Quad); F.Look->SetScalarParameterValue(TEXT("Frames"), 8); F.Quad->SetMaterial(0, F.Look); F.Quad->SetRelativeRotation(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).Rotator());
	F.Quad->SetRelativeScale3D(FVector(F.Size.X, F.Size.Y / FMath::Cos(FMath::DegreesToRadians(Slope)), 1)); F.Quad->RegisterComponent(); return true;
}

// ---- Pidove that sit about by day and fly up before whoever comes near: no one to talk to, and in nobody's way ----

void ARemasterGame::ClearFlock() { for (FFigure& F : Flock) if (IsValid(F.Quad)) F.Quad->DestroyComponent(); Flock.Reset(); FlockUp = -1; FlockWait = 3; }

void ARemasterGame::TickFlock(float Seconds)
{
	constexpr int PIDOVE = 519; const float Now = GetWorld()->GetTimeSeconds();
	if (!Flock.Num())
	{
		if ((FlockWait -= Seconds) > 0) return; FlockWait = 0.5f;
		if (!Walker || !bOutside || bTitle || Staging || bSurfing || Runner.On() || Going >= 0 || Night() || WantedWeather != EWeather::Clear) return;
		auto& L = WeatherLuck; const FIntPoint At = Hero.At + FIntPoint(L.RandRange(5, 9) * (L.RandHelper(2) ? 1 : -1), L.RandRange(-4, 3));
		for (int Y = 0; Y <= 1; Y++) for (int X = -1; X <= 1; X++) if (const FIntPoint T = At + FIntPoint(X, Y); Ground(T) != '.' || !Free(T) || Bridges.Contains(T) || FMath::Abs(Height(T) - Height(At)) > 0.05f) return;
		if (People.ContainsByPredicate([&](const FFigure& F) { return (F.At - At).Size() < 3; })) return;
		static const FIntPoint Seats[] = { { 0, 0 }, { 1, 1 }, { -1, 0 } };
		for (int i = 0, Many = 2 + L.RandHelper(2); i < Many; i++) { FFigure F; F.At = F.From = At + Seats[i]; F.Facing = L.RandHelper(2) ? WEST : EAST; F.Nudge = 0.3f * i; if (!DressMon(F, PIDOVE)) return ClearFlock(); Flock.Add(F); }
		UE_LOG(LogRemasterWalk, Display, TEXT("%d Pidove at %d,%d, the player at %d,%d"), Flock.Num(), At.X, At.Y, Hero.At.X, Hero.At.Y); return;
	}
	float Near = 1e6f; for (const FFigure& F : Flock) Near = FMath::Min(Near, float(FVector2D::Distance(FVector2D(F.From), FVector2D(Hero.At))));
	if (FlockUp < 0 && Near > 18) return ClearFlock();
	if (FlockUp < 0 && Near < (Hero.Speed > 5 && Hero.Moving > 0 ? 3.6f : 2.3f))
	{
		FlockUp = 0; Speaker->Play(1751, false, 0, 0.6f); // the ROM's sound for wings
		const int Way = Flock[0].At.X < Hero.At.X ? -1 : 1; for (FFigure& F : Flock) { F.Facing = Way < 0 ? WEST : EAST; F.Moving = 1; if (!Bends.Num()) F.At.X += Way * 9; }
	}
	if (FlockUp >= 0 && (FlockUp += Seconds) > 2.2f) { ClearFlock(); FlockWait = WeatherLuck.FRandRange(15, 35); return; }
	for (int i = 0; i < Flock.Num(); i++)
	{
		FFigure& F = Flock[i]; const float Air = FMath::Max(0.f, FlockUp - i * 0.12f); F.Raise = 0;
		if (Air > 0) { F.Moving = FMath::Max(0.001f, 1 - Air / 2); F.Raise = Height(F.From) + 3.2f * Air + FMath::Sin(Air * 14) * 0.1f - Place(F).Z / TILE; }
		else if (FMath::Frac(Now * 0.23f + i * 0.37f) < 0.06f) F.Raise = 0.12f; // a little hop
		F.Look->SetScalarParameterValue(TEXT("Frame"), F.Facing * 2 + (FMath::Frac(Now * (Air > 0 ? 7 : 0.8f) + i * 0.4f) >= 0.5f)); Stand(F);
	}
}

void ARemasterGame::TickBuddy(float Seconds)
{
	if (!Walker) return;
	FWalkTalk& T = *Walker; const FMon* M = Lead(); int* State = Story.Vars.Find(OUT_STATE); if (State && (*State == 1 || *State == 3) && !Runner.On() && Going < 0 && Hero.Moving > 0) *State = 0; // the scene that put it away is over
	const bool bBattle = Fight || Evolving || Staging, bWanted = M && T.Sizes.Contains(M->Index) && Stage && !bTitle && !bRiding && !bSurfing && !(Heads && Seat) && !Story.Friend.bOn && (!State || *State == 0 || *State == 2);
	if (Buddy.Quad && !bBattle && (!bWanted || Buddy.Sprite != M->Index || Buddy.bShiny != M->bShiny)) { Buddy.Quad->DestroyComponent(); if (Buddy.Reflect) Buddy.Reflect->DestroyComponent(); Buddy = FFigure(); T.Answer = -1; T.Popped = -1; }
	if (bBattle) { if (Buddy.Quad) Buddy.Quad->SetHiddenInGame(true); T.FeelingLeft = 0; return; }
	if (M && (bRiding || bSurfing || (Heads && Seat))) bBuddyPops = true; // out of its Ball again afterwards
	if (!bWanted || Going >= 0) return;
	if (!Buddy.Quad)
	{
		Buddy.Id = 253; Buddy.At = Buddy.From = Hero.At; Buddy.Facing = Hero.Facing; Buddy.Nudge = 0.5f;
		if (!DressMon(Buddy, M->Index)) { T.Sizes.Remove(M->Index); Buddy = FFigure(); return; }
		Buddy.bShiny = M->bShiny; Dye(Buddy.Look, *M, FString::Printf(TEXT("w%d"), M->Index)); Buddy.Quad->SetVisibility(false); // it comes out of the door behind the player
		if (Reach(Floor(Hero), Hero.At + WAYS[Hero.Facing ^ 1]) >= 0 && ((State && *State == 2) || bBuddyPops)) { Buddy.At = Buddy.From = Hero.At + WAYS[Hero.Facing ^ 1]; T.Popped = 0; Buddy.Quad->SetVisibility(true); Speaker->Play(SE_OUT); }
		if (State && *State == 2) *State = 0; bBuddyPops = false;
	}
	Buddy.Quad->SetHiddenInGame(false); FVector Shift = FVector::ZeroVector; float Size = 1;
	if (T.Popped >= 0)
	{
		if (T.Popped == 0) Scatter(Place(Buddy) + FVector(0, 0, 60), FLinearColor(0.75f, 0.9f, 1), 18, 170, 0);
		T.Popped += Seconds; Size = FMath::Clamp(T.Popped / POP, 0.15f, 1.f); if (T.Popped >= POP) { T.Popped = -1; Speaker->Cry(Buddy.Sprite); }
	}
	if (Buddy.Moving > 0 && (Buddy.Moving -= Seconds * Buddy.Speed) <= 0) { Buddy.Moving = 0; Buddy.From = Buddy.At; Buddy.Steps++; Tread(Buddy); }
	T.FeelingLeft -= Seconds;
	if (T.Answer >= 0 && T.Beat >= 0) Shift = T.Shift / 16 * TILE;
	const float Time = GetWorld()->GetTimeSeconds(); Buddy.Look->SetScalarParameterValue(TEXT("Frame"), Buddy.Facing * 2 + (FMath::Frac(Time * (Buddy.Moving > 0 ? 3.75f : 1.9f)) >= 0.5f)); // it never stands quite still
	Stand(Buddy); if (!Shift.IsZero()) Buddy.Quad->AddRelativeLocation(Shift);
	const float High = Buddy.Size.Y / FMath::Cos(FMath::DegreesToRadians(Slope)); Buddy.Quad->SetRelativeScale3D(FVector(Buddy.Size.X * Size, High * Size, 1));
}

void ARemasterGame::Felt(TArray<uint8>& R, const FMon& M) const // what the ROM's rules ask about, in its order
{
	const FWalkTalk& T = *Walker; R.Init(0, 16); const int Full = Dex.Most(M); const FKind& K = Dex.Kinds[M.Index]; static const uint8 Ills[] = { 1, 3, 2, 8, 4, 5 };
	R[0] = M.Item > 0; R[1] = !M.Item ? 8 : M.Item >= 149 && M.Item <= 212 ? 6 : 4; R[2] = M.Now >= Full ? 1 : M.Now * 4 >= Full * 3 ? 2 : M.Now * 2 >= Full ? 3 : M.Now * 100 >= Full * 26 ? 4 : 5; R[3] = Ills[(int)M.Status];
	R[4] = K.Types[0] + 1; R[5] = K.Types[1] + 1; R[6] = Dex.Fond(M); R[7] = T.Natures[M.Nature]; R[8] = M.Gender ? 2 : 1; R[9] = T.Kinds.FindRef(M.Index);
	for (const FFigure& F : People) if (F.Id != 254 && FMath::Abs(F.At.X - Buddy.At.X) <= 1 && FMath::Abs(F.At.Y - Buddy.At.Y) <= 1) R[10]++; R[10] = FMath::Min<int>(R[10], 5);
	R[11] = 1; const TCHAR On = Ground(Buddy.At); R[12] = On == '"' ? 2 : 0; R[13] = 2; // shortcut: of the ground only the tall grass, and never in the shade; when the field keeps the ROM's tiles
	const int Hour = FMath::FloorToInt(HourNow()); R[14] = Hour <= 3 ? 5 : Hour <= 9 ? 1 : Hour <= 16 ? 2 : Hour <= 19 ? 3 : 4; static const uint8 Ways[] = { 3, 4, 2, 1 }; R[15] = Ways[Hero.Facing];
}

int ARemasterGame::Answering(const FMon& M, FRandomStream& With) const // the first rule that fits: some for everywhere, then those of the place, then the rest
{
	const FWalkTalk& T = *Walker; TArray<uint8> R; Felt(R, M); const FIntPoint Spot = T.Places.FindRef(Zone); const auto In = [](int V, int Low, int High) { return V >= Low && V <= High; };
	static const int Moods[10][2] = { { 127, 127 }, { 100, 126 }, { 50, 99 }, { 30, 49 }, { -29, 29 }, { -49, -30 }, { -126, -50 }, { -127, -127 }, { 0, 127 }, { -127, -1 } }, Fonds[10][2] = { { 255, 255 }, { 200, 254 }, { 150, 199 }, { 90, 149 }, { 60, 89 }, { 30, 59 }, { 1, 29 }, { 0, 0 }, { 90, 255 }, { 0, 59 } }, Sorts[5][2] = { { 0, 19 }, { 0, 130 }, { 140, 149 }, { 160, 255 }, { 220, 255 } };
	const auto Fits = [&](int Row)
	{
		const uint8* Q = T.Rules.GetData() + Row * RULE; const auto Two = [&](int i) { return Q[i] | Q[i + 1] << 8; };
		if (!(Two(10) >> 6) || With.RandHelper(100) >= Q[17] || (Two(18) && !Story.Flags.Contains(Two(18)))) return false;
		const int Held = Q[3] & 31, Ill = Q[2] >> 5, Near = Two(10) & 7, Type = Q[4] & 31, Mood = Q[1] & 15, Fond = Q[1] >> 4;
		if (Held && (Held == 9 ? !R[0] : R[1] != Held)) return false;
		if ((Q[0] && Q[0] != R[2]) || (Ill && (Ill == 7 ? R[3] == 1 : R[3] != Ill)) || (Near && (Near == 5 ? R[10] <= 4 : R[10] != Near)) || (Type && R[4] != Type && R[5] != Type)) return false;
		if (((Q[8] & 7) && (Q[8] & 7) != R[11]) || (Two(14) && Two(14) != R[12]) || (Q[5] && Q[5] != R[13]) || (Two(12) && Two(12) != Spot.Y) || ((Two(10) >> 3 & 7) && (Two(10) >> 3 & 7) != R[14])) return false;
		if (Mood && (Mood > 10 || !In(T.Mood, Moods[Mood - 1][0], Moods[Mood - 1][1]))) return false;
		if (Fond && (Fond > 10 || !In(R[6], Fonds[Fond - 1][0], Fonds[Fond - 1][1]))) return false;
		if ((Q[2] & 7) && (Q[2] & 7) != R[7]) return false;
		if (Q[6] && (Q[6] == 255 || (Q[6] >= 250 ? !In(R[9], Sorts[Q[6] - 250][0], Sorts[Q[6] - 250][1]) : Q[6] != R[9]))) return false;
		return !((Q[2] >> 3 & 3) && (Q[2] >> 3 & 3) != R[8]) && !(Two(8) >> 13 && Two(8) >> 13 != R[15]);
	};
	const auto Look = [&](int From, int Count) { for (int i = From; i < From + Count && (i + 1) * RULE <= T.Rules.Num(); i++) if (Fits(i)) return (T.Rules[i * RULE + 10] | T.Rules[i * RULE + 11] << 8) >> 6; return 0; };
	int A = Look(0, FIRST); if (!A && Spot.X) A = Look(GENERAL + (Spot.X - 1) * PER_PLACE, PER_PLACE); return A ? A : Look(FIRST, GENERAL - FIRST);
}

bool ARemasterGame::TalkBuddy()
{
	const FMon* M = Lead(); if (!BuddyOut() || !M || Buddy.Moving > 0 || Walker->Popped >= 0 || Buddy.At != Hero.At + WAYS[Hero.Facing]) return false;
	const int A = Answering(*M, Luck); if (!Walker->Answers.IsValidIndex(A - 1)) return false;
	Walker->Home = Buddy.Facing = Hero.Facing ^ 1; Walker->Answer = A - 1; Walker->Turn = 0; StartTurn(); return true;
}

void ARemasterGame::StartTurn() { FWalkTalk& T = *Walker; T.Beat = 0; T.Left = -1; T.Shift = FVector::ZeroVector; T.bAsks = false; }

bool ARemasterGame::BuddyTalks(float Seconds) // the movement of its turn, then the words, then the next turn or the question
{
	if (!Walker || Walker->Answer < 0) return false;
	FWalkTalk& T = *Walker; const FWalkTalk::FAnswer& A = T.Answers[T.Answer]; FMon* M = Lead(); if (!Buddy.Quad || !M) { T.Answer = -1; return false; }
	if (T.bAsks) { T.bAsks = false; const int Next = Chosen == 0 ? A.Yes : A.No; if (!T.Answers.IsValidIndex(Next - 1)) { T.Answer = -1; return true; } T.Answer = Next - 1; T.Turn = 0; StartTurn(); return true; }
	if (!A.Turns.IsValidIndex(T.Turn)) // said and done
	{
		M->Friend = FMath::Clamp(Dex.Fond(*M) + A.Friend, 0, 255); T.Mood = FMath::Clamp(T.Mood + A.Mood, -127, 127); Buddy.Facing = T.Home; T.Answer = -1; return true;
	}
	const FWalkTalk::FTurn& N = A.Turns[T.Turn]; const TArray<FWalkTalk::FBeat>* Moves = T.Moves.IsValidIndex(N.Move - 1) ? &T.Moves[N.Move - 1] : nullptr;
	if (T.Beat >= 0 && Moves && T.Beat < Moves->Num())
	{
		const FWalkTalk::FBeat& B = (*Moves)[T.Beat];
		if (T.Left < 0) // it begins
		{
			static const int Ways[] = { NORTH, SOUTH, WEST, EAST }; if (B.Way >= 1 && B.Way <= 4) Buddy.Facing = Ways[B.Way - 1];
			if (B.Cries) { if (N.Sound) Speaker->Cry(M->Index); if (N.Feeling) { T.Feeling = N.Feeling; T.FeelingLeft = 1.3f; } }
			T.Shift += FVector(B.East, B.South, B.Up); T.Left = B.Long / 30.f;
		}
		if ((T.Left -= Seconds) <= 0) { T.Beat++; T.Left = -1; }
		return true;
	}
	if (T.Beat >= 0) // it has moved: now the words
	{
		if (!N.Word && T.FeelingLeft > 0) return true;
		T.Beat = -1; const bool bLast = T.Turn + 1 == A.Turns.Num();
		if (N.Word && T.Said.IsValidIndex(N.Word) && T.Said[N.Word].Num())
		{
			TArray<FString> Words; for (const FString& P : T.Said[N.Word]) Words.Add(P.Replace(TEXT("{w0}"), *Dex.Name(*M)).Replace(TEXT("{w2}"), *Story.Name).Replace(TEXT("{w4}"), M->Item ? *Dex.Items[M->Item] : TEXT("item")));
			if (bLast && A.Yes) T.Asking = Words.Pop(); if (Words.Num()) Say(Words); // the question itself once those before it are read
		}
		return true;
	}
	if (!T.Asking.IsEmpty()) { Say({ T.Asking }); T.Asking.Reset(); bHold = true; Ask({ TEXT("Yes"), TEXT("No") }, { 0, 1 }, 0, 1); T.bAsks = true; return true; }
	T.Turn++; if (A.Turns.IsValidIndex(T.Turn)) StartTurn(); return true;
}

bool ARemasterGame::Feels(FVector& Where, int& Picture) const
{
	if (!Walker || Walker->FeelingLeft <= 0 || !BuddyOut() || Buddy.Quad->bHiddenInGame) return false;
	Where = Base + Place(Buddy) + FVector(0, 0, Buddy.Size.Y * TILE * 1.15f); Picture = (Walker->Feeling - 1) * 2 + (FMath::Frac(GetWorld()->GetTimeSeconds() * 2.5f) >= 0.5f); return true;
}

void ARemasterGame::CheckWalk()
{
	int Wrong = 0; const auto Is = [&](const TCHAR* What, int A, int B) { if (A != B) { Wrong++; UE_LOG(LogRemasterWalk, Error, TEXT("%s: %d, not %d"), What, A, B); } };
	if (!Walker) { UE_LOG(LogRemasterWalk, Error, TEXT("walk check: no walk.json, 1 wrong")); return; }
	FWalkTalk& T = *Walker; Is(TEXT("rules"), T.Rules.Num() % RULE, 0); Is(TEXT("answers"), T.Answers.Num(), 1023);
	for (const auto& A : T.Answers) { for (const auto& N : A.Turns) Is(TEXT("a turn's words and movement"), T.Said.IsValidIndex(N.Word) && (!N.Word || T.Said[N.Word].Num()) && N.Move >= 0 && N.Move <= T.Moves.Num() && N.Feeling <= 14, 1); if (A.Yes) Is(TEXT("a question's answers"), T.Answers.IsValidIndex(A.Yes - 1) && T.Answers.IsValidIndex(A.No - 1), 1); }
	for (const auto& P : Dex.Pictures) Is(TEXT("walking pictures of each"), T.Sizes.Contains(P.Key), 1);
	FRandomStream Random(5); int None = 0, Tries = 0; TSet<int> Different; const int Was = Zone;
	for (const auto& P : T.Places) for (int Index : { 495, 498, 501, 504, 196 }) for (int i = 0; i < 20; i++)
	{
		Zone = P.Key; FMon M = Dex.Make(Index, 5 + i, Random); M.Friend = i * 13; T.Mood = i * 12 - 120; if (i % 3 == 0) M.Item = 155; if (i % 4 == 0) M.Now = FMath::Max(1, M.Now / 3); if (i % 7 == 0) M.Status = EStatus::Poisoned;
		const int A = Answering(M, Random); Tries++; None += !T.Answers.IsValidIndex(A - 1); Different.Add(A);
	}
	Zone = Was; T.Mood = 0; Is(TEXT("talks without an answer"), None, 0);
	UE_LOG(LogRemasterWalk, Display, TEXT("walk check: %d wrong; %d different answers in %d talks"), Wrong, Different.Num(), Tries);
}
