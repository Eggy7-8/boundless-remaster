// Evolving: the rules, with the ROM's own table (convert/data.py), and the scene in the battle's clearing.
// The kinds and the numbers of friendship are Black 2's: github.com/fuddlesworth/pokebw2, src/pml/pml_evolution_check.c and pml_pokemon_friendship.c.
// Boundless's own, from 32 on, are told by a man in its bank 395 of texts, which convert/data.py compares.
#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterEvolve, Log, All);
const TCHAR* StandFor(int Zone, bool bFieldOutside, const FDex& Dex);

// ---- the rules ----

static constexpr int SOOTHE_BELL = 218, EVERSTONE = 229;
static int Fate(const FMon& M) { int N = M.Nature; for (int V : M.IV) N += V; return N; } // shortcut: stands for the ROM's random number of each Pokemon, which ours don't have; when something else needs it as well

void FDex::Befriend(FMon& M, int Low, int Middle, int High) const
{
	const int Is = Fond(M); int By = Is < 100 ? Low : Is < 200 ? Middle : High; if (By > 0 && M.Item == SOOTHE_BELL) By = By * 3 / 2;
	M.Friend = FMath::Clamp(Is + By, 0, 255);
}

const FKind::FInto* FDex::Ripe(const FMon& M, const TArray<FMon>& Party, bool bNight, int Stone) const
{
	if (M.IsEgg()) return nullptr;
	if (!Stone && M.Item == EVERSTONE) return nullptr;
	return Kinds[M.Index].Evolves.FindByPredicate([&](const FKind::FInto& E)
	{
		if (Stone) return E.Of == Stone && (E.How == 8 || E.How == 44 || (E.How == 17 && M.Gender == 0) || (E.How == 18 && M.Gender == 1));
		const bool bGrown = M.Level >= E.Of; const int Type = E.Of >> 8, Low = E.Of & 255; // two in one number: type and level (34), friendship and type (42)
		switch (E.How)
		{
		case 1: return Fond(M) >= 220;
		case 4: return bGrown;
		case 12: return bGrown && Fate(M) % 10 < 5;
		case 13: return bGrown && Fate(M) % 10 >= 5;
		case 19: return !bNight && M.Item == E.Of;
		case 20: return bNight && M.Item == E.Of;
		case 21: return M.Moves.ContainsByPredicate([&](const FSlot& S) { return S.Move == E.Of; });
		case 23: return bGrown && M.Gender == 0;
		case 24: return bGrown && M.Gender == 1;
		case 32: return bGrown && !bNight;
		case 33: return bGrown && bNight;
		case 34: return M.Level >= Low && Party.ContainsByPredicate([&](const FMon& P) { const int (&T)[2] = Kinds[P.Index].Types; return T[0] == Type || T[1] == Type; });
		case 36: return !bNight && Fond(M) >= E.Of;
		case 37: return bNight && Fond(M) >= E.Of;
		case 38: return M.Steps >= E.Of;
		case 39: return Fond(M) >= E.Of;
		case 42: return Fond(M) >= Type && M.Moves.ContainsByPredicate([&](const FSlot& S) { return Moves[S.Move].Type == Low; });
		default: return false; // not made: notes/helpers/evolving/README.md
		}
	});
}

void FDex::Evolve(FMon& M, FKind::FInto By, TArray<int>& Lessons) const
{
	const int (&Old)[3] = Kinds[M.Index].Abilities, (&New)[3] = Kinds[By.To].Abilities; const int Before = Most(M);
	const int Slot = M.Ability == Old[0] ? (Old[0] == Old[1] || !Old[1] ? Fate(M) & 1 : 0) : M.Ability == Old[2] ? 2 : M.Ability == Old[1]; // both the same: which one it has does not show until now
	M.Friend = Fond(M); M.Index = By.To; M.Ability = New[Slot] ? New[Slot] : New[0]; M.Steps = 0; if (M.Now > 0) M.Now = FMath::Max(1, M.Now + Most(M) - Before);
	if (By.How == 19 || By.How == 20) M.Item = 0; // used up
	for (const auto& L : Kinds[By.To].Learns) if (!L.Value || L.Value == M.Level) Lessons.AddUnique(L.Key); // level 0: taught by evolving
}

bool FDex::CheckEvolving() const
{
	int Bad = 0; const auto Is = [&](const TCHAR* What, bool bGood) { if (!bGood) { Bad++; UE_LOG(LogRemasterEvolve, Error, TEXT("check: %s"), What); } };
	const auto Into = [&](FMon M, bool bNight = false, int Stone = 0, int With = 0) { TArray<FMon> P = { M }; if (With) P.Add(FMon{ With }); const auto* E = Ripe(M, P, bNight, Stone); return E ? E->To : 0; };
	const auto Own = [](int Index, int Level) { FMon M; M.Index = Index; M.Level = Level; return M; };
	FMon M = Own(495, 16); Is(TEXT("Snivy at 16 and 17"), !Into(M) && Into(Own(495, 17)) == 496 && Into(Own(495, 40)) == 496); M.Level = 17; M.Item = EVERSTONE; Is(TEXT("Everstone"), !Into(M));
	M = Own(133, 20); M.Item = EVERSTONE; Is(TEXT("stones, Everstone or not"), Into(M, false, 82) == 136 && Into(M, true, 740) == 471 && !Into(M, false, 80)); M.Item = 0; Is(TEXT("Eevee just so"), !Into(M));
	M.Friend = 159; Is(TEXT("nearly fond"), !Into(M)); M.Friend = 160; Is(TEXT("fond by day and at night"), Into(M) == 196 && Into(M, true) == 197);
	const int Fairy = Moves.IndexOfByPredicate([&](const FMove& V) { return V.Type == 17 && V.Name.Len(); }); M.Moves = { { Fairy, 1 } }; Is(TEXT("Sylveon"), Into(M) == 923 && Into(M, true) == 923);
	Is(TEXT("day and night"), Into(Own(723, 25)) == 724 && Into(Own(723, 25), true) == 1416); Is(TEXT("in Dark company"), !Into(Own(719, 32)) && !Into(Own(719, 31), false, 0, 509) && Into(Own(719, 32), false, 0, 509) == 720);
	M = Own(731, 50); M.Steps = 999; Is(TEXT("999 steps"), !Into(M)); M.Steps++; Is(TEXT("1,000 steps"), Into(M) == 732);
	M = Own(265, 7); const int One = Into(M); M.Nature = 5; Is(TEXT("Wurmple's two ways"), One == 266 && Into(M) == 268);
	M = Own(281, 20); Is(TEXT("Dawn Stone by sex"), Into(M, false, 109) == 475); M.Gender = 1; Is(TEXT("Dawn Stone by sex"), !Into(M, false, 109));
	M = Own(207, 30); M.Item = 327; Is(TEXT("held at night"), !Into(M) && Into(M, true) == 472); M = Own(108, 30); M.Moves = { { 205, 5 } }; Is(TEXT("knows Rollout"), Into(M) == 463);
	M = Own(495, 17); for (int& V : M.IV) V = 20; M.Exp = Growth[Kinds[495].Growth][17]; M.Ability = Kinds[495].Abilities[2]; M.Moves = { { 33, 3 } }; M.Item = 17; const int Full = Most(M); M.Now = Full - 7; M.Friend = 99; Befriend(M, 5, 4, 3); M.Item = SOOTHE_BELL; Befriend(M, 5, 4, 3); const FMon Was = M; TArray<int> Lessons; Evolve(M, *Ripe(M, {}, false), Lessons);
	Is(TEXT("friendship"), M.Friend == 110); Is(TEXT("evolved"), M.Index == 496 && M.Now == Most(M) - 7 && Most(M) > Full && M.Ability == Kinds[496].Abilities[2] && M.Exp == Was.Exp && M.Level == 17 && M.Moves.Num() == 1 && M.Item == SOOTHE_BELL);
	M = Own(498, 17); M.Ability = Kinds[498].Abilities[0]; Lessons.Reset(); Evolve(M, *Ripe(M, {}, false), Lessons); int Taught = 0; for (const auto& L : Kinds[499].Learns) Taught += !L.Value || L.Value == 17; Is(TEXT("fainted stays so, and Pignite's lessons"), M.Now == 0 && M.Ability && Taught > 0 && Lessons.Num() == Taught);
	int Shown = 0; for (const auto& P : Wild) for (const auto& Pool : P.Value.Seasons) for (const FMeet& S : Pool.Slots) for (const auto& E : Kinds[S.Index].Evolves) { Shown++; Is(TEXT("a picture of what the wild ones become"), Pictures.Contains(E.To)); } Is(TEXT("wild ones evolve"), Shown > 30);
	UE_LOG(LogRemasterEvolve, Display, TEXT("evolving check: %d wrong"), Bad); return !Bad;
}

// ---- when ----

bool Night() // Black 2's hours of each season; a season is a month long
{
	const int Dawn[] = { 5, 4, 6, 7 }, Dark[] = { 20, 21, 20, 19 }; const float At = HourNow(); return At < Dawn[SeasonNow()] || At >= Dark[SeasonNow()];
}

enum class EStep : uint8 { Closing, Words, Change, Shown, Lessons, Stopped, Leaving, HatchShake, HatchReveal, HatchName };
struct FEvolve
{
	TArray<TPair<int, int>> Queue; int Member = 0, Stone = 0; // who, and the stone used on them
	EStep Step = EStep::Closing; float Time = 0, Clock = 0, Pale = 0, Dim = 0, Flash = 0, Spray = 0, Tall = 0; bool bStage = false, bNew = false, bCut = true, bHatch = false, bName = false; // Pale: how much only a shape is seen; Dim: of the light around; Tall: cm of the bigger one
	FKind::FInto Into; FString Name; TArray<int> Lessons; int Kinds[2] = {}; UStaticMeshComponent* Quads[2] = {}; UMaterialInstanceDynamic* Looks[2] = {}; UPointLightComponent* Glow = nullptr; float Sun = 0, Sky = 0, Heaven = 0; FVector At; float Down = 4;
	void Go(EStep To) { Step = To; Time = 0; }
	bool Past(float T, float Seconds) const { return Time >= T && Time - Seconds < T; }
	// 0 the old shape, 1 the new one: to and fro, faster and faster
	float Way() const { const float U = FMath::Clamp((Time - GATHER) / (BURST - GATHER), 0.f, 1.f); return bNew ? 1 : 0.5f - 0.5f * FMath::Cos(2 * PI * (1.5f * U + 6 * U * U * U)); }
	static constexpr float GATHER = 2, BURST = 9;
};
enum { TUNE_EVOLVE = 1010, JINGLE_EVOLVED = 1305, SE_GATHER = 2011, SE_LIGHT = 2012, SE_BEAT = 2013, SE_CLOSE = 2014, SE_BURST = 2015 };
static const FLinearColor AQUA(0.10f, 0.42f, 0.46f), MIST(0.42f, 0.66f, 0.66f);

void ARemasterGame::Evolve(int Member, int Stone)
{
	if (!Dex.Ripe(Story.Party[Member], Story.Party, Night(), Stone)) return;
	if (!Evolving) Evolving = MakeShared<FEvolve>();
	Evolving->Queue.Add({ Member, Stone });
}

void ARemasterGame::Ripen() // as in Black 2 after a battle won, left or ended by a catch, but not after a lost one
{
	if (Lent.Num() || Fight->End == FBattle::EEnd::Lost) return;
	for (int i = 0; i < Levels.Num(); i++) if (Story.Party[i].Level > Levels[i]) Evolve(i);
}

void ARemasterGame::Stroll()
{
	Count(0); OwnRules(); Hatches.Append(Story.WalkCare(Dex)); Story.Court(Luck);
	for (FMon& M : Story.Party) if (!M.IsEgg() && ++M.Steps % 128 == 0 && FMath::RandBool()) Dex.Befriend(M, 2, 2, 1);
}

// ---- the scene ----

void ARemasterGame::HatchNext() { if (!Begin(2250)) Hatch(); } // the ROM's own script: "Oh?", then the scene, then the Medals' count

void ARemasterGame::Hatch()
{
	if (!Hatches.Num()) return; const int Member = Hatches[0];
	Hatches.RemoveAt(0);
	if (!Story.Party.IsValidIndex(Member) || Story.Party[Member].IsEgg()) return;
	Evolving = MakeShared<FEvolve>();
	Evolving->bHatch = true;
	Evolving->Member = Member;
}

void ARemasterGame::EndEvolve()
{
	Stage->Destroy(); Stage = Field; Field = nullptr; Stage->SetActorHiddenInGame(false); if (Day) Day->SetActorHiddenInGame(false); Hero.Quad->SetHiddenInGame(false); for (FFigure& F : People) F.Quad->SetHiddenInGame(false);
	Above = nullptr; SunScale = SkyScale = 1; LitFor = -1; Camera->PostProcessSettings = FieldLook; Sparks.Reset(); Jolt = 0; Pages.Reset(); Speaker->Music(FieldMusic(), true); Evolving.Reset(); Fade = 1;
}

void ARemasterGame::PlayEvolve(float Seconds)
{
	const TSharedPtr<FEvolve> Kept = Evolving; FEvolve& E = *Kept; E.Time += Seconds; E.Clock += Seconds;
	const bool bDark = E.Step == EStep::Closing || E.Step == EStep::Leaving; Fade = FMath::FInterpConstantTo(Fade, bDark ? 1 : 0, Seconds, bDark ? 4 : 2);
	if (E.Step == EStep::Closing)
	{
		if (Fade < 1) return;
		const FKind::FInto* To = nullptr; while (E.Queue.Num() && !To) { E.Member = E.Queue[0].Key; E.Stone = E.Queue[0].Value; E.Queue.RemoveAt(0); To = Dex.Ripe(Story.Party[E.Member], Story.Party, Night(), E.Stone); } // the ones before them count as they are by now
		if (!To && !E.bHatch) { if (E.bStage) EndEvolve(); else Evolving.Reset(); return; }
		if (!E.bStage)
		{
			Speaker->Music(-1, false, 0.3f); Clearing(); E.bStage = true; Sparks.Reset(); E.Sun = Stage->FindComponentByClass<UDirectionalLightComponent>()->Intensity; E.Sky = Stage->FindComponentByClass<USkyLightComponent>()->Intensity; if (Above) Above->GetScalarParameterValue(TEXT("Glow"), E.Heaven);
			UStaticMeshComponent* Earth = Figure(StandFor(Zone, bOutside, Dex)); Hero.Quad->SetHiddenInGame(true); for (FFigure& F : People) F.Quad->SetHiddenInGame(true); Earth->SetRelativeLocationAndRotation(Spot(1, 2) - FVector(0, 20, 0), FRotator::ZeroRotator); Earth->SetRelativeScale3D(FVector(3.6f, 3.4f, 1)); Earth->SetCastShadow(false); Earth->SetVisibility(true);
			E.Glow = NewObject<UPointLightComponent>(Stage); E.Glow->SetMobility(EComponentMobility::Movable); E.Glow->SetupAttachment(Stage->GetRootComponent()); E.Glow->SetIntensityUnits(ELightUnits::Unitless); E.Glow->SetIntensity(0); E.Glow->SetAttenuationRadius(900); E.Glow->SetLightColor(FLinearColor(0.35f, 0.85f, 0.9f)); E.Glow->SetCastShadows(false); E.Glow->RegisterComponent();
		}
		const FMon& M = Story.Party[E.Member];
		if (To) E.Into = *To;
		E.Name = Dex.Name(M); E.Kinds[0] = E.bHatch ? INDEX_NONE : M.Index; E.Kinds[1] = To ? To->To : M.Index;
		E.bNew = false; E.bCut = true; E.Pale = E.Flash = 0; E.Dim = E.bHatch ? 0.78f : 0; E.Tall = E.bHatch ? 155.f : 0; E.Lessons.Reset();
		for (int i = 0; i < 2; i++)
		{
			if (E.Quads[i]) E.Quads[i]->DestroyComponent();
			const auto* Q = Dex.Pictures.Find(E.Kinds[i]); E.Quads[i] = E.bHatch && i == 0 ? nullptr : Figure(Q ? FString::Printf(TEXT("%df"), E.Kinds[i]) : FString()); E.Looks[i] = Q ? E.Quads[i]->CreateDynamicMaterialInstance(0) : nullptr;
			if (Q) { E.Looks[i]->SetScalarParameterValue(TEXT("Frames"), (*Q)[0].Frames); Dye(E.Looks[i], M, FString::Printf(TEXT("%df"), E.Kinds[i])); E.Tall = FMath::Max(E.Tall, (*Q)[0].Box.Height() * CmOf(E.Kinds[i], 1)); }
		}
		E.Glow->SetRelativeLocation(Spot(1, E.Tall * 0.45f) + FVector(0, 130, 0));
		E.Go(E.bHatch ? EStep::HatchShake : EStep::Words);
		if (To) UE_LOG(LogRemasterEvolve, Display, TEXT("%s, level %d, evolves into %s"), *E.Name, M.Level, *Dex.Kinds[E.Into.To].Name);
	}

	// the two shapes, the light and what flies
	const auto Near = [&](float& V, float To, float Long) { V = FMath::FInterpConstantTo(V, To, Seconds, 1 / Long); };
	const bool bChange = E.Step == EStep::Change; Near(E.Pale, bChange, bChange ? 1.5f : 1.1f); Near(E.Dim, bChange ? 1.f : E.bHatch ? (E.bNew ? 0.24f : 0.78f) : 0.f, bChange ? 1.8f : 1.4f); Near(E.Flash, 0, 0.55f);
	const float Way = bChange ? E.Way() : E.bNew, Full = FMath::SmoothStep(0.f, 1.f, E.Pale); const int On = Way > 0.5f; const FVector Middle = Spot(1, E.Tall * 0.45f);
	const bool bDim = Night(); // a little light of its own then, or it is lost before the trees
	for (int i = 0; i < 2; i++)
	{
		const auto* Both = Dex.Pictures.Find(E.Kinds[i]); if (!Both) continue;
		const FDex::FPicture& Q = (*Both)[0]; const float Own = CmOf(E.Kinds[i], 1), High = Q.Box.Height() * Own, Other = Dex.Pictures.Contains(E.Kinds[!i]) ? Dex.Pictures[E.Kinds[!i]][0].Box.Height() * CmOf(E.Kinds[!i], 1) : High; // each as large as in battle
		const float Size = Own * FMath::Lerp(1.f, FMath::Lerp(High, Other, i ? 1 - Way : Way) / High, bChange ? 1.f : 0.f) * (1 + 0.05f * Full * FMath::Sin(E.Clock * 5)), Up = Size / FMath::Cos(FMath::DegreesToRadians(E.Down)); // the shapes meet at one height
		FVector P = Spot(1, (Q.Box.Max.Y - Q.Size.Y / 2.f) * Up); P.X -= ((Q.Box.Min.X + Q.Box.Max.X) / 2.f - Q.Size.X / 2.f) * Size;
		E.Quads[i]->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector(1, 0, 0), FVector(0, 1, 0)).ToQuat(), P, FVector(Q.Size.X * Size, Q.Size.Y * Up, 100) / 100)); E.Quads[i]->SetVisibility(i == On);
		E.Looks[i]->SetScalarParameterValue(TEXT("Frame"), Q.At(E.Clock * 60 * (1 - 0.6f * Full))); E.Looks[i]->SetScalarParameterValue(TEXT("Pale"), Full); E.Looks[i]->SetScalarParameterValue(TEXT("Glow"), FMath::Max(Full * 0.3f, bDim ? 0.14f : 0.f));
	}
	Stage->FindComponentByClass<UDirectionalLightComponent>()->SetIntensity(E.Sun * (1 - 0.86f * E.Dim)); Stage->FindComponentByClass<USkyLightComponent>()->SetIntensity(E.Sky * (1 - 0.72f * E.Dim)); if (Above) Above->SetScalarParameterValue(TEXT("Glow"), E.Heaven * (1 - 0.8f * E.Dim));
	E.Glow->SetIntensity(800 * Full * (1 + 0.15f * FMath::Sin(E.Clock * 7)) + 1200 * E.Flash);
	if (bChange && E.Time < E.BURST - 0.4f) for (E.Spray += Seconds * FMath::Lerp(45.f, 130.f, E.Time / E.BURST); E.Spray >= 1; E.Spray--) // drawn in from all around, turning
	{
		const float A = FMath::FRand() * 2 * PI, Far = FMath::FRandRange(0.8f, 1.5f) * FMath::Max(E.Tall * 0.75f, 190.f), Life = FMath::FRandRange(0.7f, 1.05f); const FVector Out(FMath::Cos(A), 0, FMath::Sin(A)), Turn(-Out.Z, 0, Out.X); FVector From = Middle + Out * Far + FVector(0, FMath::FRandRange(-60.f, 90.f), 0); From.Z = FMath::Max(From.Z, 8.);
		Sparks.Add({ From, (Middle - From) * 1.45f + Turn * Far * 0.75f, Life, Life, FMath::FRandRange(7.f, 15.f), 0, FMath::RandBool() ? AQUA * 1.6f : MIST, FMath::RandHelper(7) ? 0 : 2 });
	}

	// what is said, and what comes next
	if (E.Step == EStep::HatchName && Rows.Num() && Shown >= Letters(Pages[Page]))
	{
		if (Pressed(TEXT("Gamepad_DPad_Up"), TEXT("Up"), TEXT("Gamepad_LeftStick_Up"))) Row = (Row + Rows.Num() - 1) % Rows.Num();
		else if (Pressed(TEXT("Gamepad_DPad_Down"), TEXT("Down"), TEXT("Gamepad_LeftStick_Down"))) Row = (Row + 1) % Rows.Num();
		const bool bNo = Cancel();
		if (bNo || Confirm())
		{
			E.bName = !bNo && Values[Row] == 1;
			Rows.Reset(); Pages.Reset(); bHold = false;
			E.Go(EStep::Leaving);
		}
		return;
	}
	if (Pages.Num())
	{
		Opened = FMath::Min(1.f, Opened + Seconds * 8); Shown += Seconds * Reads(); if (!Confirm() && !Cancel()) return;
		if (Shown < Letters(Pages[Page])) Shown = 9999; else if (Page + 1 < Pages.Num()) { Page++; Shown = 0; } else Pages.Reset();
		return;
	}
	if (Lesson) return PlayLesson();
	const auto Tell = [&](const TCHAR* What) { FSaid P = Dex.Said[What]; for (FString& S : P) { S.ReplaceInline(TEXT("{w0}"), *E.Name); S.ReplaceInline(TEXT("{w1}"), *Dex.Kinds[E.Into.To].Name); UE_LOG(LogRemasterEvolve, Display, TEXT("  %s"), *S.Replace(TEXT("\n"), TEXT(" "))); } Say(P); };
	const auto Scatter = [&](int Count, float Pace, float Fall) { for (int i = 0; i < Count; i++) { const float A = FMath::FRand() * 2 * PI, Life = FMath::FRandRange(0.5f, 1.1f); const FVector Out(FMath::Cos(A), 0.15f, FMath::Sin(A)); Sparks.Add({ Middle + Out * E.Tall * 0.25f, Out * Pace * FMath::FRandRange(0.4f, 1.3f), Life, Life, FMath::FRandRange(7.f, 17.f), Fall, i % 3 ? MIST : AQUA * 1.6f, 0 }); } };
	switch (E.Step)
	{
	case EStep::Words: if (E.Past(0.7f, Seconds)) { Speaker->Cry(E.Kinds[0]); Tell(TEXT("evolving")); } else if (E.Time > 0.7f) { E.Go(EStep::Change); Speaker->Music(TUNE_EVOLVE, false, 0.05f); Speaker->Play(SE_GATHER); } break;
	case EStep::Change:
		if (Cancel() && !E.Stone && E.Time > 0.3f && E.Time < E.BURST - 0.4f) { E.Go(EStep::Stopped); Speaker->Music(-1, false, 0.4f); Speaker->Play(SE_NO); Scatter(26, 170, 160); break; }
		if (E.Past(1.6f, Seconds)) Speaker->Play(SE_LIGHT);
		for (float T : { 5.8f, 6.7f, 7.5f }) if (E.Past(T, Seconds)) Speaker->Play(SE_BEAT);
		if (E.Past(E.BURST - 0.9f, Seconds)) Speaker->Play(SE_CLOSE);
		if (E.Time < E.BURST) break;
		Count(10); Dex.Evolve(Story.Party[E.Member], E.Into, E.Lessons); Story.Own(Story.Party[E.Member].Index); E.bNew = true; E.Flash = 1; E.Go(EStep::Shown); Jolt = 0.8f; Speaker->Play(SE_BURST); Speaker->Music(-1, false, 0.6f); Sparks.Reset(); Scatter(54, 420, 90);
		for (int i = 0; i < 14; i++) { const float A = 2 * PI * (i + FMath::FRand() * 0.6f) / 14; Sparks.Add({ Middle, FVector(FMath::Cos(A), 0, FMath::Sin(A)) * FMath::Max(E.Tall * 3.2f, 900.f), 0.5f, 0.5f, 5, 0, MIST, 2 }); }
		break;
	case EStep::Shown: if (E.Past(1.1f, Seconds)) Speaker->Cry(E.Kinds[1]); if (E.Past(2.4f, Seconds)) { Speaker->Play(JINGLE_EVOLVED, true); Tell(TEXT("evolved")); } else if (E.Time > 2.4f) E.Go(EStep::Lessons); break;
	case EStep::Stopped: if (E.Past(1.2f, Seconds)) Tell(TEXT("unevolved")); else if (E.Time > 1.2f) E.Go(E.Queue.Num() ? EStep::Closing : EStep::Leaving); break;
	case EStep::Lessons: if (E.Lessons.Num()) { const int Move = E.Lessons[0]; E.Lessons.RemoveAt(0); StartLesson(E.Member, Move); } else E.Go(E.Queue.Num() ? EStep::Closing : EStep::Leaving); break;
	case EStep::HatchShake:
		if (E.Time >= 2.15f)
		{
			E.bNew = true; E.Flash = 0.55f; E.Go(EStep::HatchReveal);
			Scatter(22, 155, 80);
			Speaker->Cry(E.Kinds[1]);
			UE_LOG(LogRemasterEvolve, Display, TEXT("%s hatched in party slot %d"), *E.Name, E.Member);
		}
		break;
	case EStep::HatchReveal:
		if (E.Past(0.45f, Seconds)) Say({ Breeding().Word(TEXT("hatched")).Replace(TEXT("{w0}"), *E.Name) });
		else if (E.Time > 0.45f)
		{
			Say({ Breeding().Word(TEXT("nickname")).Replace(TEXT("{w0}"), *E.Name) });
			bHold = true;
			Ask({ TEXT("Yes"), TEXT("No") }, { 1, 0 }, 1, 0);
			E.Go(EStep::HatchName);
		}
		break;
	case EStep::Leaving:
		if (Fade >= 1)
		{
			EndEvolve();
			if (E.bName) OpenNaming(E.Member);
		}
		break;
	default: break;
	}
}

bool ARemasterGame::AimEvolve()
{
	if (!Evolving || !Evolving->bStage) return false;
	FEvolve& E = *Evolving; const float Seconds = FMath::Min(GetWorld()->GetDeltaSeconds(), 0.1f); const bool bChange = E.Step == EStep::Change, bAfter = E.Step == EStep::Shown || E.Step == EStep::Lessons || (E.bHatch && E.bNew);
	// Near: the Pokemon's share of the picture's height; the camera closes in while it changes, starts back at the burst and stays a little to the side
	const float Part = bChange ? E.Time / E.BURST : 0, Near = bChange ? FMath::Lerp(0.40f, 0.49f, FMath::SmoothStep(0.f, 1.f, Part)) : bAfter ? 0.45f : 0.42f, Away = FMath::Clamp(E.Tall / Near / 0.6306f, 520.f, 1500.f);
	const float Side = bChange ? FMath::Lerp(-0.16f, 0.13f, Part) : bAfter ? 0.10f + 0.02f * FMath::Sin(E.Clock * 0.4f) : -0.16f; const FVector Middle = Spot(1, E.Tall * 0.48f);
	const FVector To = Middle + FVector(Side * Away, Away, Away * 0.035f + FMath::Sin(E.Clock * 0.5f) * 6);
	E.At = E.bCut ? To : FMath::VInterpTo(E.At, To, Seconds, bAfter ? 5 : 2.2f); E.bCut = false; const FVector From = E.At - Middle;
	const FVector Shake = FVector(FMath::Sin(E.Clock * 71), 0, FMath::Sin(E.Clock * 93)) * 13 * Jolt * Jolt;
	Frame(E.At + Shake, E.Down = FMath::RadiansToDegrees(FMath::Atan2(From.Z, From.Y)), From.Y, 8, FMath::RadiansToDegrees(FMath::Atan2(From.X, From.Y))); return true;
}

bool ARemasterHUD::DrawEvolve(const ARemasterGame& G, int S)
{ const TGuardValue<bool> AsIs(bPlain, true);
	if (!G.Evolving || !G.Evolving->bStage) return false;
	const FEvolve& E = *G.Evolving; const float W = Canvas->SizeX, H = Canvas->SizeY;
	if (E.bHatch && !E.bNew)
	{
		// Three short side-to-side shakes with a rest between them.
		float Shake = 0;
		for (float Beat : { 0.46f, 0.99f, 1.52f })
		{
			const float Turn = (E.Time - Beat) / 0.28f;
			if (Turn > 0 && Turn < 1) Shake = FMath::Sin(2 * PI * Turn) * FMath::Sin(PI * Turn);
		}
		const FVector Foot = Project(G.Spot(1, 2)), Top = Project(G.Spot(1, 108));
		const int Scale = FMath::Max(1, FMath::RoundToInt((Foot.Y - Top.Y) / 30));
		Picture(TEXT("egg"), TEXT("ui"), FIntRect(0, 0, 28, 30), FMath::RoundToFloat(Foot.X + (5 * Shake - 14) * Scale), FMath::RoundToFloat(Foot.Y - 30 * Scale), Scale);
	}
	DrawSparks(G, S);
	if (const FVector Mid = Project(G.Spot(1, E.Tall * 0.48f)); Mid.Z > 0)
	{
		const float Cm = FMath::Abs(Project(G.Spot(1, E.Tall * 0.48f) + FVector(0, 0, 100)).Y - Mid.Y) / 100.f;
		const float Px = FMath::Max<float>(S, Cm * 18.f);
		if (E.Step == EStep::Change && !E.bHatch)
		{
			if (E.Time < 2.2f)
			{
				const float RU = E.Time / 2.2f;
				const FVector RP = Project(G.Spot(1, E.Tall * (0.1f + 0.8f * RU)));
				if (RP.Z > 0) FBattleFieldFx::StampRomFx(*this, ERomFx::HealRing, RP.X, RP.Y, (3.2f - RU) * Px, FLinearColor(0.32f, 0.72f, 0.76f, 0.65f * FMath::Sin(PI * RU)));
			}
			if (E.Pale > 0.08f)
			{
				FBattleFieldFx::StampRomFx(*this, (int(E.Clock * 8) & 1) ? ERomFx::EvoSwirl : ERomFx::EvoGlow, Mid.X, Mid.Y, 5.8f * Px * E.Pale, FLinearColor(0.30f, 0.72f, 0.76f, 0.42f * E.Pale));
				for (int i = 0; i < 6; i++)
				{
					const float A = E.Clock * 4.2f + i * (PI / 3.f), Rad = (105.f - 50.f * FMath::Frac(E.Clock * 0.9f + i / 6.f)) * Cm;
					FBattleFieldFx::StampRomFx(*this, (i & 1) ? ERomFx::Star : ERomFx::Sparkle, Mid.X + FMath::Cos(A) * Rad * 1.4f, Mid.Y + FMath::Sin(A) * Rad, 1.55f * Px, FLinearColor(0.46f, 0.84f, 0.84f, 0.84f * E.Pale));
				}
			}
		}
		else if (E.Step == EStep::Shown && E.Time < 1.15f)
		{
			const float U = E.Time / 1.15f;
			FBattleFieldFx::StampRomFx(*this, ERomFx::HealRing, Mid.X, Mid.Y, (2.4f + U * 3.8f) * Px, FLinearColor(0.36f, 0.78f, 0.80f, 0.68f * (1.f - U)));
			for (int i = 0; i < 8; i++)
			{
				const float A = i * (PI / 4.f) + 0.2f, Far = (24.f + U * 125.f) * Cm;
				FBattleFieldFx::StampRomFx(*this, (i & 1) ? ERomFx::Sparkle : ERomFx::Star, Mid.X + FMath::Cos(A) * Far * 1.3f, Mid.Y + FMath::Sin(A) * Far * 0.9f, (1.4f - 0.5f * U) * Px, FLinearColor(0.48f, 0.84f, 0.84f, 0.82f * (1.f - U)));
			}
		}
	}
	if (E.Flash > 0) DrawRect(FLinearColor(0.30f, 0.52f, 0.54f, 0.42f * FMath::Square(E.Flash)), 0, 0, W, H);
	const float In = FMath::SmoothStep(0.f, 1.f, FMath::Max(E.Dim, E.Pale)); // black strips, the lower one tilted, close in while it changes
	if (In > 0) for (const bool bLow : { false, true })
	{
		const float High = FMath::RoundToFloat(H * 0.105f * In), Lean = bLow ? -0.02f : 0.012f; FMatrix Shear = FMatrix::Identity; Shear.M[0][1] = Lean; Shear.M[3][1] = -Lean * W / 2; Canvas->Canvas->PushRelativeTransform(Shear);
		const float Y = bLow ? H - High : -H * 0.1f; DrawRect(AQUA, 0, bLow ? Y - 2 * S : Y, W, (bLow ? H * 0.2f : High + H * 0.1f) + 2 * S); DrawRect(FLinearColor(0.008f, 0.009f, 0.012f), 0, Y, W, bLow ? H * 0.2f : High + H * 0.1f); Canvas->Canvas->PopTransform();
	}
	if ((E.Step == EStep::Shown && E.Time > 1) || E.Step == EStep::Lessons) // the name of what it is now, as that of a place
	{
		const FKind& K = G.Dex.Kinds[E.Kinds[1]]; const float T = E.Step == EStep::Lessons ? 9 : E.Time - 1, Come = 1 - FMath::Cube(1 - FMath::Clamp(T / 0.45f, 0.f, 1.f)); const int Types = K.Types[0] == K.Types[1] ? 1 : 2, Long = Wide(K.Name) * 2 + 40 + Types * 19; const float X = -(1 - Come) * (Long + 30) * S, Y = 26 * S;
		Slant(X - 20 * S, Y + 4 * S, (Long + 26) * S, 30, S, 10, AQUA); Slant(X - 20 * S, Y, (Long + 20) * S, 30, S, 10, FLinearColor(0.008f, 0.009f, 0.012f));
		Write(K.Name, X + 14 * S, Y + S, 2 * S, int(FMath::Max(0.f, T - 0.15f) * 40), 1, true); for (int i = 0; i < Types; i++) Icon(K.Types[i], X + (Long - 22 - (Types - 1 - i) * 19) * S, Y + 7 * S, S);
	}
	if (G.Pages.Num())
	{
		const float A = 1 - FMath::Square(1 - G.Opened), Bw = 280 * S, Bh = 52 * S, X = FMath::RoundToFloat((W - Bw) / 2), Y = FMath::RoundToFloat(H - Bh - 10 * S + (1 - A) * 14 * S); const FString& Text = G.Pages[G.Page];
		Box(X, Y, Bw, Bh, S, A); Write(Text, X + 16 * S, Y + 10 * S, S, (int)G.Shown, A); if (G.Shown >= Text.Len() && !G.Rows.Num()) Write(TEXT("\u25BC"), X + Bw - 22 * S, Y + Bh - 20 * S + FMath::RoundToFloat(FMath::Sin(E.Clock * 7)) * S, S, 1, A);
	}
	else if (G.Lesson) DrawLesson(G, S);
	if (E.Step == EStep::HatchName && G.Rows.Num() && G.Shown >= G.Letters(G.Pages[G.Page]))
		DrawChoices(G, G.Rows, G.Row, S, H * 0.30f, H - 66 * S, MIST);
	if (G.Fade > 0) DrawRect(FLinearColor(0, 0, 0, FMath::Min(1.f, G.Fade)), 0, 0, W, H);
	return true;
}
