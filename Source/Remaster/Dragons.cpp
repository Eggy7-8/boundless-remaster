// Opelucid Gym's dragon heads (convert/dragons.py; the ROM's overlay 99): the player rides on one, the other brings the Trainers. One long film of 1100 pictures moves them all; a ride is a part of it, forwards or backwards.
#include "RemasterGame.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "ProceduralMeshComponent.h"
#include "UObject/StrongObjectPtr.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterDragons, Log, All);

namespace
{
constexpr float TILE = 100, RATE = 30, ENDS = 0.1f;                                                         // pictures a second; ENDS: what a script waits longer than the ride
constexpr int GYM = 121, MIDDLE = 2, TOP = 3, HEAD = 0x7F18, VICTORS = 0x7F20, LIT = 0x4000, GATE = 0x40CF;  // HEAD, VICTORS: among the variables, where the ROM has none: on which head one stands, level * 3 + 0 left, 1 right, 2 middle; the six that won each badge. LIT: four arrows; GATE: 1 the fight is won, 2 the way up is open
constexpr int SE_START = 2182, SE_RIDE = 2183, SE_LANDS = 2184, SE_CALLS = 2185, SE_CRASH = 2186, SE_LIGHT = 2188;
const FIntPoint NEXT[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } };

struct FSkin // a dragon, or a part of the other one: corners on bones
{
	struct FPart { int First, Count, Arrow; TStrongObjectPtr<UMaterialInterface> Paint[2]; /* held: the one not shown would be cleared away after a battle */ }; TArray<FPart> Parts; UProceduralMeshComponent* Mesh = nullptr; FVector At; int Bones = 0, Corners = 0, ShownA = -1, ShownB = -1; float ShownT = 0; const float *Body = nullptr, *Moves = nullptr;
	const float* Of(int Frame) const { return Moves + Frame * Bones * 12; }
	bool Same(int A, int B) const { return A == B || (A >= 0 && B >= 0 && !FMemory::Memcmp(Of(A), Of(B), Bones * 48)); }
	void Fill(const FPart& P, int A, int B, float T, TArray<FVector>& Places, TArray<FVector>& Normals) const
	{
		const float *MA = Of(A), *MB = Of(B); Places.SetNum(P.Count); Normals.SetNum(P.Count);
		for (int i = 0; i < P.Count; i++)
		{
			const float* V = Body + (P.First + i) * 9; const int Bone = int(V[0]) * 12; float Q[3], N[3];
			for (int r = 0; r < 3; r++) { float M[4]; for (int c = 0; c < 4; c++) M[c] = FMath::Lerp(MA[Bone + r * 4 + c], MB[Bone + r * 4 + c], T); Q[r] = M[0] * V[1] + M[1] * V[2] + M[2] * V[3] + M[3]; N[r] = M[0] * V[4] + M[1] * V[5] + M[2] * V[6]; }
			Places[i] = (At + FVector(Q[0], Q[2], Q[1]) / 16) * TILE; Normals[i] = FVector(N[0], N[2], N[1]).GetSafeNormal();
		}
	}
	void Show(float Frame, int Last)
	{
		const int A = FMath::Clamp(int(Frame), 0, Last), B = FMath::Min(A + 1, Last); const float T = Frame - A; if (Same(A, ShownA) && Same(B, ShownB) && (T == ShownT || Same(A, B))) return;
		TArray<FVector> Places, Normals; for (int i = 0; i < Parts.Num(); i++) { Fill(Parts[i], A, B, T, Places, Normals); Mesh->UpdateMeshSection(i, Places, Normals, {}, {}, {}); } ShownA = A; ShownB = B; ShownT = T;
	}
};
}

struct FDragons
{
	struct FRide { int From = -1, To = -1; bool bHits = false; }; struct FStand { int Frame = -1, High = 0; FIntPoint At; }; FStand Stands[12]; FRide Rides[12][4]; TMap<int, int> Lanes; /* person, and whose way */ TArray<TArray<FVector>> Ways;
	int Way = -1, Long = 0, Lamp = -1; float Gone = 0, Burns = 0, Frame = 0, UsualTilt = 0, LastTilt = 0; bool bShown = false, bLow = false; // Way: of the ride that is on; Lamp: the gate whose light flickers, for Burns pictures so far
	TArray<uint8> Raw; TArray<FSkin> Skins; int Painted = -1;
	FVector On(int Lane, float F) const { const auto& W = Ways[Lane]; const int A = FMath::Clamp(int(F), 0, W.Num() - 1); return FMath::Lerp(W[A], W[FMath::Min(A + 1, W.Num() - 1)], F - A) * TILE; }
	static int Flickers(int Gate) { return Gate ? 20 : 16; }
};

static int Headed(int On, int Way) { const int Side = On % 3; return Way == NORTH ? On + 3 : Way == SOUTH ? On - 3 : On - Side + (Side != MIDDLE ? MIDDLE : Way == WEST ? 0 : 1); }

void ARemasterGame::ReadDragons()
{
	Heads.Reset(); if (Zone != GYM) return;
	const FString Files = FPaths::ProjectContentDir() / TEXT("../extracted/game/dragons"); FString Text; FObj D; if (!FFileHelper::LoadFileToString(Text, *(Files + TEXT(".json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) { UE_LOG(LogRemasterDragons, Error, TEXT("extracted/game/dragons.json is missing: run convert/dragons.py")); return; }
	Heads = MakeShared<FDragons>(); auto& W = *Heads; const auto Number = [](const TSharedPtr<FJsonValue>& V) { return V->AsNumber(); };
	const auto& Stands = D->GetArrayField(TEXT("stands")); const auto& Rides = D->GetArrayField(TEXT("rides"));
	for (int i = 0; i < 12; i++)
	{
		if (!Stands[i]->IsNull()) { const FObj O = Stands[i]->AsObject(); const auto& At = O->GetArrayField(TEXT("at")); W.Stands[i] = { int(O->GetIntegerField(TEXT("frame"))), int(O->GetIntegerField(TEXT("high"))), { int(Number(At[0])), int(Number(At[1])) } }; }
		for (int w = 0; w < 4; w++) if (const auto& R = Rides[i]->AsArray()[w]; !R->IsNull()) { const auto& Q = R->AsArray(); W.Rides[i][w] = { int(Number(Q[0])), int(Number(Q[1])), Number(Q[2]) != 0 }; }
	}
	for (const auto& P : D->GetObjectField(TEXT("people"))->Values) W.Lanes.Add(FCString::Atoi(*FString(P.Key)), int(P.Value->AsNumber()));
	for (const auto& L : D->GetArrayField(TEXT("lanes"))) { auto& Lane = W.Ways.AddDefaulted_GetRef(); for (const auto& V : L->AsArray()) { const auto& P = V->AsArray(); Lane.Add(FVector(Number(P[0]), Number(P[1]), Number(P[2]))); } }
	const FObj Cameras = D->GetObjectField(TEXT("camera")); W.UsualTilt = Number(Cameras->GetArrayField(TEXT("usual"))[0]); W.LastTilt = Number(Cameras->GetArrayField(TEXT("last"))[0]);
	if (!Stage) return;
	if (!FFileHelper::LoadFileToArray(W.Raw, *(Files + TEXT(".bin")))) { UE_LOG(LogRemasterDragons, Error, TEXT("extracted/game/dragons.bin is missing: run convert/dragons.py")); return; }
	for (const auto& V : D->GetArrayField(TEXT("skins")))
	{
		const FObj O = V->AsObject(); FSkin& S = W.Skins.AddDefaulted_GetRef(); const auto& At = O->GetArrayField(TEXT("at")); S.At = FVector(Number(At[0]), Number(At[1]), Number(At[2])); S.Bones = O->GetIntegerField(TEXT("bones")); S.Corners = O->GetIntegerField(TEXT("corners"));
		const int64 Start = O->GetIntegerField(TEXT("start")), Count = O->GetIntegerField(TEXT("order")); if (Start + S.Corners * 40LL + Count * 4 + int64(W.Ways[0].Num()) * S.Bones * 48 > W.Raw.Num()) { UE_LOG(LogRemasterDragons, Error, TEXT("dragons.bin is not the one of dragons.json")); W.Skins.Reset(); return; }
		S.Body = (const float*)(W.Raw.GetData() + Start); const uint8* Ink = (const uint8*)(S.Body + S.Corners * 9); const int32* Order = (const int32*)(Ink + S.Corners * 4); S.Moves = (const float*)(Order + Count);
		S.Mesh = NewObject<UProceduralMeshComponent>(Stage); S.Mesh->SetMobility(EComponentMobility::Movable); S.Mesh->SetupAttachment(Stage->GetRootComponent()); S.Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); S.Mesh->bCastShadowAsTwoSided = true; S.Mesh->RegisterComponent();
		for (const auto& Q : O->GetArrayField(TEXT("sections")))
		{
			const FObj P = Q->AsObject(); FSkin::FPart Part{ int(P->GetIntegerField(TEXT("first"))), int(P->GetIntegerField(TEXT("count"))), int(P->GetIntegerField(TEXT("arrow"))) };
			const auto& Paints = P->GetArrayField(TEXT("paint")); for (int i = 0; i < 2; i++) { const FString Name = Paints[FMath::Min(i, Paints.Num() - 1)]->AsString(); Part.Paint[i].Reset(LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/MI_%s.MI_%s"), *Name, *Name))); }
			TArray<FVector> Places, Normals; TArray<FVector2D> Uvs; TArray<FColor> Inks; TArray<int32> Corners; S.Fill(Part, 0, 0, 0, Places, Normals);
			for (int i = Part.First; i < Part.First + Part.Count; i++) { Uvs.Add({ S.Body[i * 9 + 7], S.Body[i * 9 + 8] }); Inks.Add(FColor(Ink[i * 4], Ink[i * 4 + 1], Ink[i * 4 + 2])); }
			Corners.Append(Order + P->GetIntegerField(TEXT("tri")), P->GetIntegerField(TEXT("tris"))); const int N = S.Parts.Num(); S.Mesh->CreateMeshSection(N, Places, Corners, Normals, Uvs, Inks, {}, false); S.Mesh->SetMaterial(N, Part.Paint[0].Get()); S.Parts.Add(Part);
		}
	}
}

void ARemasterGame::ResetHead() // 0x2A4: who comes in finds the head below; a test that starts on another one is there
{
	int On = MIDDLE; if (Heads) for (int i = 11; i >= 0; i--) if (const auto& S = Heads->Stands[i]; S.Frame >= 0 && FMath::Max(FMath::Abs(S.At.X - Hero.At.X), FMath::Abs(S.At.Y - Hero.At.Y)) <= 1) On = i;
	Story.Vars.Add(HEAD, On); if (Aloft()) { Hero.Known.X = MIN_int32; Settle(Hero); }
}

bool ARemasterGame::Aloft() const { return Zone == GYM && Story.Vars.FindRef(HEAD) >= 6; } // on the floors over the others

float ARemasterGame::HeadTilt() const { return Heads && Heads->bLow ? Heads->LastTilt : 0; }

bool ARemasterGame::OnHead(const FTrigger& T) const // the arrows of all levels lie in one plan: only those round the head one stands on count
{
	if (!Heads || T.Var < LIT || T.Var > LIT + EAST) return true;
	const auto& S = Heads->Stands[FMath::Clamp(Story.Vars.FindRef(HEAD), 0, 11)]; return S.At + NEXT[T.Var - LIT] == FIntPoint(T.X, T.Z) && FMath::Abs(Floor(Hero).Value - S.High) < 1;
}

void ARemasterGame::LightArrows() // 0x2A6
{
	if (!Heads) return; const int On = FMath::Clamp(Story.Vars.FindRef(HEAD), 0, 11), Level = On / 3;
	for (int w = 0; w < 4; w++) Story.Vars.Add(LIT + w, Heads->Rides[On][w].From >= 0 && (w != NORTH || Story.Vars.FindRef(GATE + Level) == 2));
}

float ARemasterGame::LightGate(int Gate) // 0x2A7: how long the script waits
{
	if (!Heads) return 0; Heads->Lamp = Gate; Heads->Burns = 0; if (Speaker) Speaker->Play(SE_LIGHT); return FDragons::Flickers(Gate) / RATE + ENDS;
}

float ARemasterGame::RideHead(int Way) // 0x2A5
{
	if (!Heads || Way < 0 || Way > 3 || !Story.Vars.FindRef(LIT + Way)) return 0;
	auto& W = *Heads; const auto& R = W.Rides[FMath::Clamp(Story.Vars.FindRef(HEAD), 0, 11)][Way]; if (R.From < 0) return 0;
	W.Way = Way; W.Gone = 0; W.Frame = R.From; W.Long = FMath::Abs(R.To - R.From); Seat = W.On(0, W.Frame); const bool bLamp = Story.Vars.FindRef(GATE + 1) == 1 || Story.Vars.FindRef(GATE + 2) == 1; return (W.Long + 1 + bLamp * FDragons::Flickers(1)) / RATE + ENDS * 2; // a picture is lost where the lamp takes over
}

void ARemasterGame::PlayDragons(float Seconds)
{
	if (!Heads) return; auto& W = *Heads; int On = FMath::Clamp(Story.Vars.FindRef(HEAD), 0, 11); if (W.Stands[On].Frame < 0) Story.Vars.Add(HEAD, On = MIDDLE);
	const auto Sound = [&](int Se, float Long = 0) { if (Speaker) Speaker->Play(Se, false, Long); };
	const bool bFirst = !W.bShown; if (bFirst) { W.bShown = true; W.Frame = W.Stands[On].Frame; LightArrows(); }
	if (W.Lamp >= 0 && (W.Burns += Seconds * RATE) >= FDragons::Flickers(W.Lamp)) { Story.Vars.Add(GATE + W.Lamp, 2); W.Lamp = -1; LightArrows(); }
	if (W.Way >= 0)
	{
		const auto R = W.Rides[On][W.Way]; const float Was = W.Gone; W.Gone += Seconds * RATE; const auto Past = [&](int At) { return Was < At && W.Gone >= At; };
		const bool bLast = W.Way == NORTH && On / 3 == TOP - 1; const int L = W.Long;
		if (Past(5)) Sound(SE_START); if (Past(10)) Sound(SE_RIDE, (L - 15) / RATE);
		if (bLast) { if (Past(L - 90)) Sound(SE_LANDS); if (Past(L - 70)) Sound(SE_CALLS); W.bLow = W.Gone >= L - 80 && W.Gone < L - 30; }
		if (!R.bHits) { if (Past(L - 5)) Sound(SE_LANDS); }
		else
		{
			if (Past(L - 15)) { if (!bLast) Jolt = 0.8f; if (Stage) Scatter(Base + W.On(0, W.Frame) + FVector(0, -250, 60), FLinearColor(0.34f, 0.31f, 0.25f), 22, 320, 260); } // where the two heads meet
			if (Past(L - 12)) Sound(SE_CRASH);
		}
		W.Frame = R.From + FMath::Min(W.Gone, float(L)) * FMath::Sign(R.To - R.From); Seat = W.On(0, W.Frame);
		if (W.Gone > L)
		{
			Story.Vars.Add(HEAD, On = Headed(On, W.Way)); const auto& S = W.Stands[On]; W.Way = -1; W.bLow = false; W.Frame = S.Frame; Seat.Reset();
			Hero.At = Hero.From = Hero.Known = S.At; Hero.Moving = Held = 0; Hero.bOver = Hero.bWasOver = Aloft() && Bridges.Contains(S.At); if (Stage) Pose(Hero, false);
			const int Opens = Story.Vars.FindRef(GATE + 1) == 1 ? 1 : Story.Vars.FindRef(GATE + 2) == 1 ? 2 : -1; if (Opens > 0) LightGate(Opens); else { Sound(SE_LIGHT); LightArrows(); }
			UE_LOG(LogRemasterDragons, Display, TEXT("the head rests at %d,%d, level %d"), S.At.X, S.At.Y, On / 3);
		}
		else if (Stage) Pose(Hero, false);
	}
	for (FFigure& F : People) // the other dragon's heads carry the Trainers; the one below stands on the floor that is under the highest
	{
		const int* Lane = W.Lanes.Find(F.Id); if (!Lane) { if (F.At == FIntPoint(15, 19) && F.bOver) { F.bOver = F.bWasOver = false; if (Stage) Pose(F, false); } continue; }
		const FVector P = W.On(*Lane, W.Frame); if (F.Borne.IsSet() && F.Borne->Equals(P, 0.01)) continue;
		F.Borne = P; F.At = F.From = F.Known = FIntPoint(FMath::FloorToInt(P.X / TILE), FMath::FloorToInt(P.Y / TILE)); const auto* High = Bridges.Find(F.At); F.bOver = F.bWasOver = High && FMath::Abs(High->Value * TILE - P.Z) < TILE; if (Stage) Pose(F, false);
	}
	if (!W.Skins.Num()) return;
	int Now = 0; for (int w = 0; w < 4; w++) if (W.Lamp >= 0 ? w == NORTH ? W.Burns < 4 || int(W.Burns / 2) % 2 : W.Lamp > 0 && W.Rides[On][w].From >= 0 : W.Way < 0 && Story.Vars.FindRef(LIT + w)) Now |= 1 << w;
	for (FSkin& S : W.Skins) { S.Show(W.Frame, W.Ways[0].Num() - 1); if (Now != W.Painted) for (int i = 0; i < S.Parts.Num(); i++) if (S.Parts[i].Arrow >= 0) S.Mesh->SetMaterial(i, S.Parts[i].Paint[Now >> S.Parts[i].Arrow & 1].Get()); }
	W.Painted = Now;
}

// ---- who won a badge: 0x11E and 0x11F. In the variables, so that older saves load as they are ----

void ARemasterGame::KeepVictors(int Badge) { for (int i = 0; i < 6; i++) Story.Vars.Add(VICTORS + Badge * 6 + i, Story.Party.IsValidIndex(i) && !Story.Party[i].IsEgg() ? Story.Party[i].Index : 0); }

TArray<FString> ARemasterGame::Victors(int Badge) const { TArray<FString> R; if (Badge >= 0 && Badge < 8) for (int i = 0; i < 6; i++) if (const int Kind = Story.Vars.FindRef(VICTORS + Badge * 6 + i); Dex.Kinds.IsValidIndex(Kind) && Kind > 0) R.Add(Dex.Kinds[Kind].Name); return R; }

// ---- -DragonCheck ----

void ARemasterGame::CheckDragons()
{
	int Wrong = 0; const auto Check = [&](bool bOk, const FString& What) { if (!bOk) ++Wrong; if (bOk) UE_LOG(LogRemasterDragons, Display, TEXT("files of the dragons: %s"), *What) else UE_LOG(LogRemasterDragons, Error, TEXT("dragon check: %s"), *What); };
	ON_SCOPE_EXIT { UE_LOG(LogRemasterDragons, Display, TEXT("dragon check: %d wrong"), Wrong); };
	const FObj* S; if (!Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(GYM), S)) return Check(false, TEXT("zone 121 is not in scenes.json"));
	Zone = GYM; Width = (*S)->GetIntegerField(TEXT("w")); Depth = (*S)->GetIntegerField(TEXT("h")); Blocked.Reset(); Heights.Reset(); Triggers.Reset(); Hero = FFigure(); Hero.Id = 255; Story = FStory();
	for (const auto& V : (*S)->GetArrayField(TEXT("blocked"))) Blocked.Add(V->AsString());
	for (const auto& R : (*S)->GetArrayField(TEXT("height"))) { auto& Line = Heights.AddDefaulted_GetRef(); for (const auto& V : R->AsArray()) Line.Add(V->AsNumber()); }
	for (const auto& V : (*S)->GetArrayField(TEXT("triggers"))) { const FObj O = V->AsObject(); const auto I = [&](const TCHAR* K) { return int(O->GetIntegerField(K)); }; Triggers.Add({ I(TEXT("script")), I(TEXT("value")), I(TEXT("var")), I(TEXT("x")), I(TEXT("z")), I(TEXT("w")), I(TEXT("h")) }); }
	const auto Fill = [&] { People.Reset(); for (const auto& V : (*S)->GetArrayField(TEXT("people"))) { const FObj O = V->AsObject(); FFigure& F = People.AddDefaulted_GetRef(); F.Id = O->GetIntegerField(TEXT("id")); F.Script = O->GetIntegerField(TEXT("script")); F.At = F.From = { (int)O->GetIntegerField(TEXT("x")), (int)O->GetIntegerField(TEXT("z")) }; Settle(F); } };
	ReadOver(); Check(Bridges.Num() == 66, FString::Printf(TEXT("%d tiles of upper floors and stair"), Bridges.Num()));
	const auto Arrives = [&](FIntPoint At) { Fill(); ReadDragons(); Hero = FFigure(); Hero.Id = 255; Hero.At = Hero.From = At; Settle(Hero); }; Arrives({ 23, 54 }); if (!Heads) return Check(false, TEXT("no dragons.json"));
	using FAt = TPair<FIntPoint, bool>; const auto Walks = [&] // every place one can walk to from here
	{
		TArray<FAt> All; All.Add(FAt(Hero.At, Hero.bOver)); for (int i = 0; i < All.Num(); i++) { const FAt T = All[i]; for (const FIntPoint N : NEXT) if (const int R = Reach(Floor(T.Key, T.Value), T.Key + N); R >= 0) All.AddUnique(FAt(T.Key + N, R > 0)); } return All;
	};
	const auto Goes = [&](FIntPoint To) { for (const FAt& T : Walks()) if (T.Key == To) { Hero.At = Hero.From = Hero.Known = To; Hero.bOver = T.Value; return true; } return false; };
	const auto Called = [&] { for (const FTrigger& T : Triggers) if (OnHead(T) && Hero.At.X >= T.X && Hero.At.X < T.X + T.W && Hero.At.Y >= T.Z && Hero.At.Y < T.Z + T.H && Story.Vars.FindRef(T.Var) == T.Value) return T.Script; return 0; };
	const auto Talks = [&](int Id) { const FFigure* F = Who(Id); for (const FAt& T : Walks()) for (const FIntPoint N : NEXT) if (T.Key + N == F->At && FMath::Abs(Floor(T.Key, T.Value).Value - Place(*F).Z / TILE) < 1) return true; return false; };
	const auto Runs = [&](float Long, float Step) { for (float T = 0; T < Long; T += Step) PlayDragons(Step); };
	const auto Head = [&] { return Story.Vars.FindRef(HEAD); };
	const auto Presses = [&](int Way, float Step) // onto the arrow, as its script does it
	{
		const auto& From = Heads->Stands[Head()]; const int To = Headed(Head(), Way); if (!Goes(From.At + NEXT[Way]) || Called() != 2 + Way) return false;
		Hero.At = Hero.From = Hero.Known = From.At; Hero.bOver = Aloft() && Bridges.Contains(From.At); const float Long = RideHead(Way); if (Long <= 0) return false; Runs(Long, Step);
		const auto& Now = Heads->Stands[To]; return Head() == To && !Seat.IsSet() && Heads->Way < 0 && Heads->Lamp < 0 && Hero.At == Now.At && FMath::Abs(Floor(Hero).Value - Now.High) < 0.1f && Open(Floor(Hero).Key);
	};
	const auto AllGates = [&](int Gates) { for (int i = 0; i < 3; i++) Story.Vars.Add(GATE + i, Gates); };
	const auto Put = [&](int On) { const auto& T = Heads->Stands[On]; Arrives(T.At); Story.Vars.Add(HEAD, On); Hero.Known = FIntPoint(MIN_int32, 0); Settle(Hero); PlayDragons(0); };

	// every ride, at three paces of the picture, and where the Trainers are then
	int Rode = 0, Bad = 0, Strange = 0; AllGates(2); const TMap<int, int> Meets = { { 3, 2 }, { 4, 3 }, { 6, 5 }, { 7, 4 }, { 11, 6 }, { 2, 1 } };
	for (int On = 0; On < 12; On++) for (int w = 0; w < 4; w++) if (Heads->Rides[On][w].From >= 0) for (const float Step : { 1 / 30.f, 1 / 144.f, 0.1f })
	{
		Put(On); const bool bOk = Presses(w, Step); Rode++; if (!bOk) { Bad++; UE_LOG(LogRemasterDragons, Error, TEXT("dragon check: ride %d from %d ends at %d, %d,%d"), w, On, Head(), Hero.At.X, Hero.At.Y); }
		for (int Id = 1; Id <= 6; Id++) if (Talks(Id) != (Meets.FindRef(Head()) == Id)) { Strange++; UE_LOG(LogRemasterDragons, Error, TEXT("dragon check: person %d at %d,%d from head %d"), Id, Who(Id)->At.X, Who(Id)->At.Y, Head()); }
	}
	Check(!Bad && Rode == 42, FString::Printf(TEXT("%d rides, %d wrong"), Rode, Bad)); Check(!Strange, FString::Printf(TEXT("each Trainer is met on their own head only, %d wrong"), Strange));

	// gates: nothing opens before the fight
	int Leaks = 0; for (const int On : { 2, 5, 8 }) for (const int Value : { 0, 1 }) { AllGates(0); Story.Vars.Add(GATE + On / 3, Value); Put(On); Leaks += Goes(Heads->Stands[On].At + NEXT[NORTH]) && Called() == 2; Leaks += RideHead(NORTH) > 0; }
	Check(!Leaks, FString::Printf(TEXT("the way up is closed before the fight, %d leaks"), Leaks));

	// saved on every place one can walk to, and loaded again
	int Places = 0, Lost = 0; AllGates(2); Story.Party = { Dex.Make(1, 50, Luck) }; Story.Own(1);
	for (int On = 0; On < 12; On++) if (Heads->Stands[On].Frame >= 0)
	{
		Put(On); for (const FAt& T : Walks())
		{
			FSaved G, Back; G.Story = Story; G.Zone = GYM; G.At = T.Key; G.Facing = NORTH; const float High = Floor(T.Key, T.Value).Value; Places++;
			bool bOk = Unpack(Pack(G, Dex.Items.Num()), Back, Data, Dex); if (bOk) { Story = Back.Story; Arrives(Back.At); PlayDragons(0); bOk = Head() == On && FMath::Abs(Floor(Hero).Value - High) < 0.1f && Open(Floor(Hero).Key) && Goes(Heads->Stands[On].At); }
			if (!bOk) { Lost++; UE_LOG(LogRemasterDragons, Error, TEXT("dragon check: saved on head %d at %d,%d"), On, T.Key.X, T.Key.Y); } Put(On);
		}
	}
	Check(!Lost && Places > 90, FString::Printf(TEXT("%d places to save on, %d lost"), Places, Lost));

	// from the door to Drayden and out again, by either side, with the fights
	for (const int Side : { int(WEST), int(EAST) })
	{
		Story = FStory(); Arrives({ 23, 54 }); ResetHead(); Story.Vars.Add(LIT, 0); PlayDragons(0); bool bOk = true; const auto Must = [&](bool b, const TCHAR* What) { if (b) return; bOk = false; UE_LOG(LogRemasterDragons, Error, TEXT("dragon check: on the way, %s"), What); };
		Must(Goes({ 15, 29 }), TEXT("up the stair")); Must(Talks(1), TEXT("the first Trainer")); Must(!Story.Vars.FindRef(LIT), TEXT("closed at first")); Story.Vars.Add(GATE, 1);
		Must(Goes({ 15, 28 }) && Called() == 13, TEXT("the first lamp")); Runs(LightGate(0), 1 / 30.f); Must(Story.Vars.FindRef(GATE) == 2, TEXT("the first gate"));
		const int Back = Side ^ 1; Must(Presses(NORTH, 1 / 60.f), TEXT("to level 1")); Must(Presses(Side, 1 / 60.f), TEXT("aside")); Must(Talks(Side == WEST ? 2 : 3), TEXT("the second Trainer")); Story.Vars.Add(GATE + 1, 1); LightArrows();
		Must(Presses(Back, 1 / 60.f), TEXT("back")); Must(Presses(NORTH, 1 / 60.f), TEXT("to level 2")); Must(Presses(Side, 1 / 60.f), TEXT("aside above")); Must(Talks(Side == WEST ? 5 : 4), TEXT("the third Trainer")); Story.Vars.Add(GATE + 2, 1); LightArrows();
		Must(Presses(Back, 1 / 60.f), TEXT("back above")); Must(Presses(NORTH, 1 / 60.f), TEXT("to level 3")); Must(Goes({ 15, 18 }) && Talks(6), TEXT("Drayden"));
		for (int i = 0; i < 3; i++) Must(Presses(SOUTH, 1 / 60.f), TEXT("down")); Must(Goes({ 23, 55 }), TEXT("out of the door"));
		ResetHead(); Arrives({ 23, 54 }); PlayDragons(0); Must(Goes({ 15, 29 }) && Presses(NORTH, 1 / 60.f), TEXT("up again after coming back"));
		Check(bOk, FString::Printf(TEXT("from the door to Drayden and out again, %s side"), Side == WEST ? TEXT("left") : TEXT("right")));
	}
	Story.Vars.Add(HEAD, 11); Arrives({ 23, 54 }); ResetHead(); Check(Head() == MIDDLE, TEXT("who leaves above or loses a battle finds the head below"));
	Story.Party = { Dex.Make(1, 50, Luck), Dex.Make(4, 50, Luck) }; KeepVictors(6); { FSaved G, Back; G.Story = Story; G.Zone = GYM; G.At = Hero.At; for (const FMon& M : Story.Party) G.Story.Own(M.Index); const bool bOk = Unpack(Pack(G, Dex.Items.Num()), Back, Data, Dex); Story = Back.Story; Check(bOk && Victors(6).Num() == 2 && Victors(6)[1] == Dex.Kinds[4].Name && !Victors(5).Num(), TEXT("who won the badge is kept in the save")); }
}
