// Choosing the first Pokemon: Black 2's own scene, Bianca opening her case, with its models, movements and camera (convert/opening.py) out in the open, under the sun of the hour.
#include "Staging.h"
#include "RemasterGame.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterStarters, Log, All);

namespace
{
const FVector HERE(140, -550, 3); constexpr float K = 3;      // where she kneels in the clearing, between its two rings of grass; cm to a unit of the original
constexpr float PACE = 30, LATCH = 104, LAST = 150, SMILES = 43, SMILED = 69; // of the original's movement: pictures a second, when the lid comes up, its end, when she laughs
constexpr float APART = 4.4f, WELL = 28.2f, NEAR_US = 13.7f; // the three wells of the case
constexpr float THROWN = 0.5f, FALLS = 0.3f, CM = 1.2f;     // seconds of the Ball's flight and of the drop; cm to a pixel of the Pokemon
const FVector STAGE(-24, -128, 0);                           // where the Pokemon stands
enum { OPENS, CHOOSES, SHOWS, SURE, BACK, YES };
}

struct FPuppet // a model with a place for every corner in every frame
{
	UProceduralMeshComponent* Mesh = nullptr; int Corners = 0, Frames = 0, Last = -1; const float* Moves = nullptr; TArray<uint8> File; struct FPart { int First, Count; }; TArray<FPart> Parts; float Floor = 0;

	void Fill(const FPart& P, float At, TArray<FVector>& Places, TArray<FVector>& Normals) const
	{
		const int A = FMath::Clamp(int(At), 0, Frames - 1), B = FMath::Min(A + 1, Frames - 1); const float T = FMath::Clamp(At - A, 0.f, 1.f); Places.SetNum(P.Count); Normals.SetNum(P.Count);
		for (int i = 0; i < P.Count; i++)
		{
			const float *U = Moves + (A * Corners + P.First + i) * 6, *V = Moves + (B * Corners + P.First + i) * 6; const auto N = [&](int k) { return FMath::Lerp(U[k], V[k], T); };
			Places[i] = FVector(N(0), N(2), N(1) - Floor) * K; Normals[i] = FVector(N(3), N(5), N(4));
		}
	}
	bool Load(AActor* On, const TCHAR* Name, const TArray<TSharedPtr<FJsonValue>>& Sections, float InFloor)
	{
		if (!FFileHelper::LoadFileToArray(File, *(FPaths::ProjectContentDir() / TEXT("../extracted/game") / Name)) || File.Num() < 12) return false;
		const int32* Head = (const int32*)File.GetData(); Corners = Head[0]; Frames = Head[2]; Floor = InFloor; if (Corners <= 0 || Frames <= 0 || int64(12) + Corners * 12LL + Head[1] * 4LL + int64(Frames) * Corners * 24 != File.Num()) return false;
		const float* Uv = (const float*)(Head + 3); const uint8* Ink = (const uint8*)(Uv + Corners * 2); const int32* Tris = (const int32*)(Ink + Corners * 4); Moves = (const float*)(Tris + Head[1]);
		Mesh = NewObject<UProceduralMeshComponent>(On); Mesh->SetMobility(EComponentMobility::Movable); Mesh->SetupAttachment(On->GetRootComponent()); Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->bCastShadowAsTwoSided = true; Mesh->RegisterComponent();
		for (const auto& V : Sections)
		{
			const FObj O = V->AsObject(); const FPart P{ (int)O->GetIntegerField(TEXT("first")), (int)O->GetIntegerField(TEXT("count")) }; TArray<FVector> Places, Normals; TArray<FVector2D> Uvs; TArray<FColor> Inks; TArray<int32> Order; Fill(P, 0, Places, Normals);
			for (int i = P.First; i < P.First + P.Count; i++) { Uvs.Add({ Uv[i * 2], Uv[i * 2 + 1] }); Inks.Add(FColor(Ink[i * 4], Ink[i * 4 + 1], Ink[i * 4 + 2])); }
			Order.Append(Tris + O->GetIntegerField(TEXT("tri")), O->GetIntegerField(TEXT("tris"))); Mesh->CreateMeshSection(Parts.Num(), Places, Order, Normals, Uvs, Inks, {}, false); Mesh->SetMaterial(Parts.Num(), Paint(O->GetStringField(TEXT("paint")))); Parts.Add(P);
		}
		return true;
	}
	static UMaterialInterface* Paint(const FString& Name) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Boundless/materials/MI_%s.MI_%s"), *Name, *Name)); }
	void Show(float At)
	{
		if (Last >= Frames - 1 && At >= Frames - 1) return; // it stands still
		for (int i = 0; i < Parts.Num(); i++) { TArray<FVector> Places, Normals; Fill(Parts[i], At, Places, Normals); Mesh->UpdateMeshSection(i, Places, Normals, {}, {}, {}); } Last = int(At);
	}
};

struct FStarters : FStaging
{
	FPuppet Bianca, Balls[3]; int Face = -1, Ring = -1, Pick = 1; TArray<FVector4f> Path; UStaticMeshComponent* Mon = nullptr; UMaterialInstanceDynamic* Look = nullptr; const FDex::FPicture* Q = nullptr;
	float Lift[3] = {}, Size = 0, Film = 0; bool bLaughs = false; // Size: of the Pokemon, 0 to 1

	FStarters(ARemasterGame& Game) : FStaging(Game) {}
	int Kind(int i) const { return G.Dex.Starters[i]; } // Snivy, Tepig, Oshawott, as the original lays them out from the left and numbers them

	bool Begin()
	{
		if (!Read() || G.Dex.Starters.Num() != 3) return false;
		for (int i = 0; i < 3; i++) if (!G.Dex.Pictures.Contains(Kind(i))) return false;
		G.Clearing(); const float Floor = Data->GetNumberField(TEXT("floor")); bool bAll = Bianca.Load(G.Stage, TEXT("case.bin"), Data->GetArrayField(TEXT("case")), Floor); for (FPuppet& B : Balls) bAll &= B.Load(G.Stage, TEXT("ball.bin"), Data->GetArrayField(TEXT("ball")), 0);
		if (!bAll) { UE_LOG(LogRemasterStarters, Error, TEXT("extracted/game/case.bin or ball.bin is missing or broken: run convert/opening.py")); Leave(); return false; }
		Bianca.Mesh->SetRelativeLocation(HERE); const auto Find = [&](const TCHAR* List, const TCHAR* Part) { return Data->GetArrayField(List).IndexOfByPredicate([&](const TSharedPtr<FJsonValue>& V) { return V->AsObject()->GetStringField(TEXT("paint")).Contains(Part); }); }; Face = Find(TEXT("case"), TEXT("bell_f_1")); Ring = Find(TEXT("ball"), TEXT("kankyou_l"));
		for (const auto& V : Data->GetArrayField(TEXT("camera"))) { const auto& C = V->AsArray(); Path.Add(FVector4f(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber() - Floor, C[3]->AsNumber())); }
		G.Hero.Quad->SetHiddenInGame(true); for (FFigure& F : G.People) F.Quad->SetHiddenInGame(true);
		auto* Lamp = NewObject<UPointLightComponent>(G.Stage); Lamp->SetMobility(EComponentMobility::Movable); Lamp->SetupAttachment(G.Stage->GetRootComponent()); Lamp->SetRelativeLocation(HERE + FVector(60, 230, 130)); Lamp->SetIntensityUnits(ELightUnits::Unitless); Lamp->SetIntensity(650); Lamp->SetAttenuationRadius(620); Lamp->SetLightColor(FLinearColor(1, 0.88f, 0.72f)); Lamp->SetCastShadows(false); Lamp->RegisterComponent();
		G.Sparks.Reset(); G.Pages.Reset(); G.FadeTo = 0; G.Fade = 1; G.Chosen = 0; return true; // the story has already made it dark, and makes it light again afterwards
	}
	void Leave()
	{
		G.Stage->Destroy(); G.Stage = G.Field; G.Field = nullptr; G.Stage->SetActorHiddenInGame(false); if (G.Day) G.Day->SetActorHiddenInGame(false); G.Hero.Quad->SetHiddenInGame(false); for (FFigure& F : G.People) F.Quad->SetHiddenInGame(false);
		G.Above = nullptr; G.SunScale = G.SkyScale = 1; G.LitFor = -1; G.Camera->PostProcessSettings = G.FieldLook; G.Sparks.Reset(); G.Pages.Reset(); G.Rows.Reset(); G.bHold = false;
	}

	FVector Well(int i) const { return HERE + FVector((i - 1) * APART, NEAR_US, WELL - Bianca.Floor) * K; }
	FVector Spot() const { return HERE + STAGE + FVector(0, 270, 0); }

	virtual FShot Shot() const override
	{
		const FVector Drift(FMath::Sin(Clock * 0.45f) * 2.5f, 0, FMath::Sin(Clock * 0.31f) * 1.5f);
		if (Step == OPENS) { const FVector4f& C = Path[FMath::Clamp(int(Film), 0, Path.Num() - 1)]; const float Z = FMath::Min(C.W, 105.f); return { HERE + FVector(C.Y, Z, C.Z) * K + Drift, -C.X, (Z - NEAR_US) * K, 6 }; }
		if (Step == CHOOSES || Step == BACK) return { HERE + FVector((Pick - 1) * APART * 0.75f, 56, 48.5f - Bianca.Floor) * K + Drift * 0.4f, 22.5f, 135, 4 };
		const bool bNear = Step == SHOWS && Time < THROWN + FALLS + 0.5f || Step == YES; return { Spot() + FVector(20, bNear ? 170 : 205, bNear ? 55 : 56) + Drift, 5, bNear ? 170.f : 205.f, 5 };
	}

	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; Clock += Seconds; const bool bYes = G.Confirm(), bQuiet = !G.Pages.Num() && !G.Rows.Num(); Rate = Step == OPENS ? 9 : Step == CHOOSES ? 5 : 3.4f; G.Drift(Seconds);
		const auto Tell = [&](const FString& What) { G.Say({ What }); G.bHold = true; };
		const auto Name = [&] { const TCHAR* Which[] = { TEXT("grass"), TEXT("fire"), TEXT("water") }; Tell(Said(Which[Pick])[0].Replace(TEXT("{w1}"), *G.Dex.Kinds[Kind(Pick)].Name)); };
		switch (Step)
		{
		case OPENS:
		{
			const float Was = Film; if (bYes && Film > 5) Film = FMath::Max(Film, LAST - 8); Film = FMath::Min(LAST, Film + Seconds * PACE); if (Was < LATCH && Film >= LATCH) G.Speaker->Play(1638);
			if (Film >= LAST) { Tell(Said(TEXT("choose"))[0]); Go(CHOOSES); } break;
		}
		case CHOOSES:
		{
			const int Way = (G.Pressed(TEXT("Gamepad_DPad_Right"), TEXT("Right"), TEXT("Gamepad_LeftStick_Right")) || G.Pressed(TEXT("D"), NAME_None)) - (G.Pressed(TEXT("Gamepad_DPad_Left"), TEXT("Left"), TEXT("Gamepad_LeftStick_Left")) || G.Pressed(TEXT("A"), NAME_None));
			if (Way && Pick + Way >= 0 && Pick + Way < 3) { Pick += Way; G.Speaker->Play(SE_MOVE); Name(); }
			else if (Time > 1.4f && Time - Seconds <= 1.4f && G.Pages.Num() && G.Pages[0] == Said(TEXT("choose"))[0]) Name();
			else if (bYes && Time > 0.25f) { G.Speaker->Play(SE_YES); G.Pages.Reset(); G.bHold = false; Take(); Go(SHOWS); } break;
		}
		case SHOWS:
			if (bYes && Time < THROWN) Time = THROWN; // the rest is short
			if (Time == Seconds) G.Speaker->Play(SE_THROW);
			if (Size <= 0 && Time >= THROWN) { Size = 0.3f; G.Speaker->Play(SE_OUT); G.Speaker->Cry(Kind(Pick)); Flash(Spot() + FVector(0, 0, 95), 0.7f); }
			if (Time > THROWN + FALLS + 0.9f) { Tell(Said(TEXT("sure"))[0]); G.Ask({ Said(TEXT("yes"))[0], Said(TEXT("no"))[0] }, { 1, 0 }, 0, 0); Go(SURE); } break;
		case SURE: if (bQuiet) { Go(G.Chosen ? YES : BACK); if (G.Chosen) { G.Speaker->Cry(Kind(Pick)); Flash(Spot() + FVector(0, 0, 35), 0.6f); bLaughs = true; } else G.Speaker->Play(SE_INTO); } break;
		case BACK: if (Time > 0.7f) { Mon->DestroyComponent(); Mon = nullptr; Size = 0; Name(); Go(CHOOSES); } break;
		case YES: if (Time > 1.5f) G.FadeTo = 1; if (Time > 1.5f && G.Fade >= 0.99f) { UE_LOG(LogRemasterStarters, Display, TEXT("chosen: %s"), *G.Dex.Kinds[Kind(Pick)].Name); Leave(); G.Chosen = Pick; return false; } break;
		}
		Pose(Seconds); return true;
	}

	void Take()
	{
		Q = &G.Dex.Pictures[Kind(Pick)][0]; Mon = G.Figure(FString::Printf(TEXT("%df"), Kind(Pick))); Look = Mon->CreateDynamicMaterialInstance(0); Look->SetScalarParameterValue(TEXT("Frames"), Q->Frames);
	}

	void Pose(float Seconds)
	{
		Bianca.Show(Film); const float Breath = 1 + 0.0035f * FMath::Sin(Clock * 2.1f); Bianca.Mesh->SetRelativeScale3D(FVector(1, 1, Breath));
		const bool bSmile = bLaughs || Film < 4 || (Film >= SMILES && Film < SMILED); /* the first ones in the dark: a paint not seen yet takes a moment to be ready */ if (Face >= 0) Bianca.Mesh->SetMaterial(Face, FPuppet::Paint(bSmile ? TEXT("case_face2") : Data->GetArrayField(TEXT("case"))[Face]->AsObject()->GetStringField(TEXT("paint"))));
		const float Fall = FMath::Clamp((Time - THROWN) / FALLS, 0.f, 1.f), High = Step == SHOWS ? 75 * (1 - Fall * Fall) : 0; const bool bOut = Step == SHOWS || Step == SURE || Step == YES;
		for (int i = 0; i < 3; i++)
		{
			const bool bThis = i == Pick, bRests = Step == CHOOSES && bThis; Lift[i] = FMath::FInterpTo(Lift[i], bRests ? 1.f : 0.f, Seconds, 9.f); UProceduralMeshComponent* M = Balls[i].Mesh; FVector At = Well(i) + FVector(0, 0, Lift[i] * (4.5f + FMath::Sin(Clock * 3) * 0.7f)); float Roll = Lift[i] * FMath::Sin(Clock * 4) * 9, Pitch = 24, Big = 0.86f + 0.1f * Lift[i]; bool bSeen = Film > LATCH - 6;
			if (bThis && (bOut || Step == BACK)) // to where it opens, or back from there
			{
				const float T = Step == SHOWS ? Time / THROWN : Step == BACK ? 1 - (Time - 0.25f) / 0.45f : 1; bSeen = T < 1; const float E = FMath::Clamp(T, 0.f, 1.f); At = FMath::Lerp(At, Spot() + FVector(0, 0, 95), E) + FVector(0, 0, FMath::Sin(PI * E) * 22); Pitch += E * 720; Big += E * 0.5f;
			}
			M->SetRelativeTransform(FTransform(FRotator(0, 0, -Pitch) + FRotator(Roll, 0, 0), At, FVector(Big))); M->SetVisibility(bSeen); if (Ring >= 0) M->SetMeshSectionVisible(Ring, bRests);
		}
		if (!Mon) return;
		if (Step == SHOWS && Size > 0) { const float Was = Time - Seconds; Size = FMath::Min(1.f, Size + Seconds * 5); if (Was < THROWN + FALLS && Time >= THROWN + FALLS) { G.Speaker->Play(SE_BUMP); Dust(Spot(), 0.9f); } } else if (Step == BACK) Size = FMath::Max(0.f, Size - Seconds * 4);
		Look->SetScalarParameterValue(TEXT("Frame"), Q->At(Clock * 60)); const float Hop = Step == YES ? FMath::Abs(FMath::Sin(FMath::Min(Time, 0.7f) / 0.35f * PI)) * 14 : 0;
		Stand(Mon, FVector2D(Q->Size), CM * Size, Spot() + FVector(-((Q->Box.Min.X + Q->Box.Max.X) / 2.f - Q->Size.X / 2.f) * CM, 0, High + Hop - (Q->Size.Y - Q->Box.Max.Y) * CM * Size));
	}

	virtual void Draw(ARemasterHUD& On, int S) override
	{
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY; On.DrawSparks(G, S);
		if (Step == SHOWS && Time > THROWN && Time < THROWN + 0.25f) On.DrawRect(FLinearColor(1, 1, 1, 0.7f * (1 - (Time - THROWN) * 4)), 0, 0, W, H);
		if (Step == CHOOSES) for (const int Way : { -1, 1 }) if (Pick + Way >= 0 && Pick + Way < 3) // there is another one on this side
		{
			const FVector P = On.Project(Well(Pick) + FVector(Way * 6, 4, 3)); const float X = P.X + Way * FMath::RoundToFloat(1.5f + 1.5f * FMath::Sin(Clock * 6)) * S; for (int i = 0; i < 7; i++) On.DrawRect(FLinearColor(0.1f, 0.75f, 0.95f), X + Way * i * S, P.Y - (6 - i) * S, S, (13 - 2 * i) * S);
		}
		if ((Step == SHOWS && Time > THROWN + FALLS) || Step == SURE || Step == YES) // who it is
		{
			const float In = Step == SHOWS ? 1 - FMath::Square(1 - FMath::Min(1.f, (Time - THROWN - FALLS) * 4)) : 1; const FKind& K1 = G.Dex.Kinds[Kind(Pick)]; const FString Sort = Said(*FString::Printf(TEXT("kind%d"), Kind(Pick)))[0]; const int Wide = 176; const float X = W - Wide * S * In, Y = FMath::RoundToFloat(H * 0.2f);
			On.Slant(X + 5 * S, Y + 3 * S, W - X, 50, S, 18, FLinearColor(0, 0, 0, 0.35f)); On.Slant(X, Y, W - X, 50, S, 18, FLinearColor(0.008f, 0.009f, 0.013f, 0.92f)); On.Slant(X, Y, 4 * S, 50, S, 18, FLinearColor(0.1f, 0.62f, 0.78f));
			On.Write(K1.Name, X + 30 * S, Y + 5 * S, 2 * S > 9 ? 9 : S * 3 / 2 + 1, 99, 1, true); On.Icon(K1.Types[0], X + 24 * S, Y + 29 * S, S); On.Write(Sort, X + 44 * S, Y + 30 * S, S, 99, 1, true);
		}
	}
};

TUniquePtr<FStaging> FStaging::Starters(ARemasterGame& G) { TUniquePtr<FStarters> O = MakeUnique<FStarters>(G); if (!O->Begin()) return nullptr; return O; }
