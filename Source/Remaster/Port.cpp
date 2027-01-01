// The ports: the clerk who sends travellers on, the choice on the world map (TownMap.cpp), the journey and the desk at its end. What may travel, and what never does: Regions.cpp; the scenes: notes/regions/travel/README.md, section 4.
#include "Staging.h"
#include "RemasterGame.h"
#include "Engine/Canvas.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterPort, Log, All);

FString RegionName(int Region); // TownMap.cpp
namespace
{
constexpr int TOLD = 0xF102; // a flag of our own: the clerk has told of global access
constexpr int CLERK = 361, HORN = 1757; // her pictures; the ROM's deep horn of three notes
constexpr int LONGEST = 34; // letters a line
enum { SEE_MAP, SAIL, TEAMS, REPLACE }; // Voyage.Ask
enum { NOTHING, LOOK, CHOOSE, SAVE };   // Voyage.Next, once the clerk has spoken; the first three are Voyage.Map's too
bool Champion(const FStory& S) { return S.Flags.Contains(CLEARED); }
bool Fights(const FStory& S) { return S.Party.ContainsByPredicate([](const FMon& M) { return !M.IsEgg() && M.Now > 0; }); }
}

bool ARemasterGame::Sails(int Region) const // it is made, or a game of it waits in the save
{
	static const bool bStandIn = FParse::Param(FCommandLine::Get(), TEXT("StandIn")); if (Region == STANDIN && !bStandIn) return false;
	static const TSet<int> Made = [] { TSet<int> R; for (const int I : { UNOVA, JOHTO, KANTO, HOENN, SINNOH, STANDIN }) if (FPaths::FileExists(FPaths::ProjectDir() / TEXT("extracted") / FirstOf(I)->Folder / TEXT("game.json"))) R.Add(I); return R; }();
	return Made.Contains(Region) || Newest(Region);
}

bool ARemasterGame::Ships() const { const int Here = KindOf(Story.Game)->Region; for (const int I : { UNOVA, JOHTO, KANTO, HOENN, SINNOH, STANDIN }) if (I != Here && Sails(I)) return true; return false; }

void ARemasterGame::ReadShores() // when the map opens, as it unpacks the saves of the other games
{
	Voyage.Shores.Reset(); if (!Ships()) return;
	for (const int I : { UNOVA, JOHTO, KANTO, HOENN, SINNOH, STANDIN }) if (Sails(I))
	{
		FVoyage::FShore& Q = Voyage.Shores.Add(I); Q.State = Access(I); const FGameKind* K = Newest(I);
		if (K && K->Game == Story.Game) Q.Badges = Story.Badges.Num();
		else if (Q.State == EAccess::Going || Q.State == EAccess::Open) for (const TArray<uint8>& P : Story.Parked) if (FSaved G; GameOf(P) == K->Game && Unpack(P, G, Data, Dex, false)) { Q.Badges = G.Story.Badges.Num(); Q.bTeam = Fights(G.Story); }
	}
}

void ARemasterGame::Tells(const FString& Text) // the clerk. Two lines a page; | begins a new one
{
	TArray<FString> Parts, Out; Text.ParseIntoArray(Parts, TEXT("|"));
	for (const FString& Part : Parts)
	{
		TArray<FString> Words, Lines = { FString() }; Part.ParseIntoArrayWS(Words);
		for (const FString& W : Words) { FString& L = Lines.Last(); if (L.IsEmpty()) L = W; else if (L.Len() + 1 + W.Len() <= LONGEST) L += TEXT(" ") + W; else Lines.Add(W); }
		for (int i = 0; i < Lines.Num(); i += 2) Out.Add(Lines.IsValidIndex(i + 1) ? Lines[i] + TEXT("\n") + Lines[i + 1] : Lines[i]);
	}
	Say(Out); TalkName = TEXT("Clerk");
}

// ---- at the port ----

void ARemasterGame::PutClerk() // the stand-in region has her among its own people
{
	if (Info.Desk > 0 && Zone == Info.Port.Zone && !Who(Info.Desk)) Appear(Info.Desk, CLERK, Info.Port.At + FIntPoint(0, -1), SOUTH);
}

void ARemasterGame::AskShip(int What, const FString& Text, const TArray<FString>& Answers, int IfCancelled, int First) { Question(EAsk::Ship, Text, Answers, IfCancelled, First); TalkName = TEXT("Clerk"); Voyage.Ask = What; }

void ARemasterGame::AskDesk()
{
	if (FFigure* F = Who(Info.Desk)) { F->Facing = Hero.Facing ^ 1; Pose(*F, false); }
	if (!Ships()) return Tells(TEXT("No ships to other regions yet."));
	AskShip(SEE_MAP, TEXT("Ships leave for every region.\nWould you like to see the map?"), { TEXT("Yes"), TEXT("No") }, 1, 1);
}

void ARemasterGame::AskSail(int Region)
{
	const auto* Shore = Voyage.Shores.Find(Region); if (Region == KindOf(Story.Game)->Region) return Tells(TEXT("You are here already."));
	if (!Shore || Shore->State == EAccess::NotMade) return Tells(TEXT("There is no ship to this region yet."));
	if (Shore->State == EAccess::Broken) return Tells(TEXT("This journey cannot be opened now."));
	Voyage.To = Region; AskShip(SAIL, FString::Printf(TEXT("Sail to %s?"), *RegionName(Region)), { TEXT("Yes"), TEXT("No") }, 1, 0);
}

void ARemasterGame::AnswerShip()
{
	const auto Save = [&] { Voyage.Map = NOTHING; OnShow = EScreen::None; Tells(TEXT("We save before boarding.")); Voyage.Next = SAVE; };
	switch (Voyage.Ask)
	{
	case SEE_MAP:
		if (Chosen) return;
		if (Champion(Story)) return OpenWorld(CHOOSE);
		Tells(FString::Printf(TEXT("You are not the Champion here yet.|Your Pok\u00e9mon and things will stay in %s and wait for you.|Nothing will change until you return."), *RegionName(KindOf(Story.Game)->Region))); Voyage.Next = CHOOSE; return;
	case SAIL:
		if (Chosen) return;
		Voyage.bBring = true;
		if (const auto& Shore = Voyage.Shores[Voyage.To]; Champion(Story) && Shore.State == EAccess::Open && Shore.bTeam) return AskShip(TEAMS, FString::Printf(TEXT("Another team waits in %s.\nWhat about this one?"), *RegionName(Voyage.To)), { TEXT("Bring this team"), TEXT("Leave it here") }, 2, 0);
		return Save();
	case TEAMS: if (Chosen > 1) return; Voyage.bBring = Chosen == 0; return Save();
	case REPLACE: if (Chosen == 0) Embark(true); return;
	}
}

void ARemasterGame::Embark(bool bOver) // nobody sails who is not saved
{
	Count(1); const ESaveResult Result = WriteSave(bOver); if (Result != ESaveResult::Written) Count(1, -1);
	if (Result == ESaveResult::Other || Result == ESaveResult::Unreadable) return AskShip(REPLACE, Result == ESaveResult::Other ? TEXT("There is a save from another journey.\nReplace it with this one?") : TEXT("There is a save that cannot be read.\nReplace it with this one?"), { TEXT("Yes"), TEXT("No") }, 1, 1);
	if (Result != ESaveResult::Written) return Tells(TEXT("The game could not be saved. So we cannot sail."));
	Speaker->Play(SE_SAVE); Staging = FStaging::Sailing(*this);
}

bool ARemasterGame::AtDesk() // what comes when the player could walk
{
	if (const int Next = Voyage.Next) { Voyage.Next = NOTHING; if (Next == SAVE) Embark(false); else OpenWorld(Next); return true; }
	if (!Champion(Story) || Story.Flags.Contains(TOLD) || !Ships()) return false;
	Story.Flags.Add(TOLD); Voyage.Next = LOOK; UE_LOG(LogRemasterPort, Display, TEXT("the clerk tells of global access"));
	Tells(FString::Printf(TEXT("Congratulations, Champion! You now have global access in %s.|Every PC here shows the boxes of all regions you have access to.|Take the ship, and your team comes along."), *RegionName(KindOf(Story.Game)->Region))); return true;
}

// ---- the journey, and the desk at its end ----

struct FSailing : FStaging
{
	enum { DARK, SEA, LATER, DESK, AFTER }; static constexpr float FIRST = 0.35f, EACH = 0.3f, FALL = 0.22f; // seconds: until the first Ball falls, from one to the next, how long each falls
	struct FBeat { FString Words; TArray<int> Balls; bool bNew = false; }; // Balls: what lies on the counter meanwhile; bNew: they are put there first
	TArray<FBeat> Beats; int At = 0; bool bSaid = false; FString Line, Place; TUniquePtr<FStaging> Ship;
	FSailing(ARemasterGame& Game) : FStaging(Game) { G.Voyage.bSails = true; G.FadeTo = 1; }
	static TArray<int> BallsOf(const FStory& S) { TArray<int> R; for (const FMon& M : S.Party) R.Add(M.Ball); return R; }

	bool Leave() // in the dark
	{
		const int From = KindOf(G.Story.Game)->Region; const EAccess State = G.Access(G.Voyage.To); const bool bFree = Champion(G.Story); const TArray<int> Mine = BallsOf(G.Story); const FString Here = RegionName(From), There = RegionName(G.Voyage.To);
		if (const FString Why = G.Travel(G.Voyage.To, G.Voyage.bBring); Why.Len()) { G.Tells(Why); return false; }
		G.Banner = G.SeasonBanner = -1; const TArray<int> Theirs = BallsOf(G.Story);
		const auto Add = [&](const FString& Words, const TArray<int>& Balls = {}, bool bNew = false) { Beats.Add({ Words, Balls, bNew }); };
		if (State == EAccess::New)
		{
			Add(FString::Printf(TEXT("Welcome to %s! May I see your Trainer Card?|Oh, %s, all the way from %s!|You don't have global Pok\u00e9mon access here just yet.|You get it by completing this region!"), *There, *G.Story.Name, *Here));
			if (bFree) { Add(TEXT("Please let me have your items and Pok\u00e9mon.")); Add(TEXT("Don't worry, they are safe.|You can use them in every region you have global access to."), Mine, true); }
			else Add(FString::Printf(TEXT("Your Pok\u00e9mon stayed in %s, as you are not its Champion yet.|They will wait for you there."), *Here));
			Add(TEXT("Good luck. I want to see you become Champion!"), bFree ? Mine : TArray<int>());
		}
		else if (State == EAccess::Going)
		{
			if (bFree) { Add(TEXT("Welcome back! Let me take those.")); Add(FString(), Mine, true); } else Add(TEXT("Welcome back!"));
			Add(TEXT("And here is the team you left with us."), Theirs, true);
		}
		else if (bFree && G.Voyage.bBring) Add(TEXT("Champion! You have global access.|Your team and things may come with you."));
		else { Add(TEXT("Champion! You have global access.")); Add(TEXT("And here is the team we kept for you."), Theirs, true); }

		if (KindOf(G.Story.Game)->Block == 0) Ship = Crossing(G); // shortcut: the one harbour with a stage of its own; each new port may bring one
		G.Speaker->Play(HORN); if (Ship) { Go(SEA); return true; }
		G.Speaker->Music(-1); Line = TEXT("Two days later."); Place = G.Dex.Places.FindRef(G.Info.Port.Zone); if (Place.IsEmpty()) Place = There; G.Fade = G.FadeTo = 0; Go(LATER); return true;
	}

	bool End() { G.Voyage.bSails = false; G.Fade = 1; G.FadeTo = 0; if (G.bOutside && G.Dex.Places.Contains(G.Zone)) G.Banner = 0; G.Speaker->Music(G.FieldMusic(), true); return false; }
	bool Arrived() { if (Beats.Num() && Beats[0].Words.StartsWith(TEXT("Welcome to"))) { Line = TEXT("A few days later."); Place = G.Dex.Places.FindRef(G.Zone); Go(AFTER); return true; } return End(); }

	virtual bool Tick(float Seconds) override
	{
		const bool bNo = G.Cancel(), bOn = bNo || G.Confirm(); Clock += Seconds; Time += Seconds;
		switch (Step)
		{
		case DARK: if (G.Fade < 0.99f) return true; if (Leave()) return true; G.Voyage.bSails = false; G.FadeTo = 0; return false;
		case SEA: if (Ship->Tick(Seconds)) return true; Ship.Reset(); G.Fade = 1; G.FadeTo = 0; Go(DESK); return true;
		case LATER: if (Time > 4 || (bOn && Time > 0.3f)) { G.Speaker->Music(G.FieldMusic(), true); G.Fade = 1; Go(DESK); } return true;
		case AFTER: return Time > 2.6f || (bOn && Time > 0.3f) ? End() : true;
		}
		if (bNo) { G.Pages.Reset(); return Arrived(); }
		if (G.Pages.Num()) return true;
		const FBeat& B = Beats[At]; const float Done = B.bNew ? FIRST + B.Balls.Num() * EACH + 0.25f : 0;
		if (B.bNew && !bSaid) { if (bOn) Time = FMath::Max(Time, Done); for (int i = 0; i < B.Balls.Num(); i++) if (Past(FIRST + i * EACH + FALL, Seconds)) G.Speaker->Play(SE_SHAKE); }
		if (!bSaid) { if (Time < Done || G.Fade > 0.4f) return true; bSaid = true; if (B.Words.Len()) { G.Tells(B.Words); return true; } }
		if (B.Words.IsEmpty() && Time < Done + 0.5f) return true;
		bSaid = false; Time = 0; return ++At < Beats.Num() ? true : Arrived();
	}
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float Seconds) override { if (Ship) Ship->Look(Seconds); } // else the picture is ours, or dark

	virtual void Draw(ARemasterHUD& On, int S) override
	{
		if (Step == DARK || Ship) return;
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY; const FLinearColor Aqua(0.04f, 0.83f, 0.75f), Night(0.008f, 0.015f, 0.025f); On.DrawRect(FLinearColor(0.002f, 0.004f, 0.008f), 0, 0, W, H);
		if (Step != DESK)
		{
			const float A = FMath::Clamp(Time / 0.6f, 0.f, 1.f); const auto Middle = [&](const FString& Text, float Y, int Big, float Alpha) { On.Write(Text, FMath::RoundToFloat((W - On.Wide(Text) * Big) / 2), Y, Big, 99, Alpha, true); };
			Middle(Line, FMath::RoundToFloat(H / 2) - 26 * S, 2 * S, A); if (Place.Len()) Middle(Place, FMath::RoundToFloat(H / 2) + 12 * S, S, 0.75f * FMath::Clamp((Time - 0.7f) / 0.6f, 0.f, 1.f)); return;
		}
		constexpr int PW = 300, PH = 156, DESKTOP = 104; const float X = FMath::RoundToFloat((W - PW * S) / 2), Y = FMath::RoundToFloat(FMath::Max(8.f * S, (H - 76 * S - PH * S) / 2)); const auto Rect = [&](const TCHAR* Ink, float Px, float Py, float Pw, float Ph) { On.DrawRect(FLinearColor(FColor::FromHex(Ink)), X + Px * S, Y + Py * S, Pw * S, Ph * S); };
		On.Panel(X, Y, PW, PH, S, FIntVector4(3, 3, 3, 3), Night, Aqua);
		Rect(TEXT("24505A"), 4, 4, PW - 8, PH - 8); for (int i = 0; i < 12; i++) Rect(TEXT("1F464F"), 4 + i * 25, 4, 1, DESKTOP - 4); Rect(TEXT("183840"), 4, 86, PW - 8, 3); // the office's wall
		for (const int Side : { 0, 1 }) // two windows on the harbour
		{
			const int L = Side ? 196 : 22; constexpr int Wide = 82; Rect(TEXT("D8E4E4"), L - 3, 15, Wide + 6, 60); Rect(TEXT("7CC4E8"), L, 18, Wide, 18); Rect(TEXT("A4DCF0"), L, 36, Wide, 12); Rect(TEXT("2C7CB4"), L, 48, Wide, 24); Rect(TEXT("4C9CCC"), L, 48, Wide, 2);
			for (int i = 0; i < 7; i++) { const int Long = 6 + i % 3 * 4, Px = int(i * 23 + Side * 11 + Clock * (3 + i % 3)) % (Wide - Long); Rect(TEXT("6CB8DC"), L + Px, 52 + i * 5 % 18, Long, 1); }
			Rect(TEXT("D8E4E4"), L + Wide / 2 - 1, 18, 2, 54); Rect(TEXT("98B0B4"), L - 5, 75, Wide + 10, 3);
		}
		On.Picture(FString::FromInt(CLERK), TEXT("sprites"), FIntRect(64, 0, 96, 32), X + (PW / 2 - 48) * S, Y + (DESKTOP - 82) * S, 3 * S); // from the front, the third of her seven
		Rect(TEXT("E8D0A0"), 4, DESKTOP, PW - 8, 16); Rect(TEXT("F8ECC8"), 4, DESKTOP, PW - 8, 2); Rect(TEXT("B08858"), 4, DESKTOP + 16, PW - 8, 3); Rect(TEXT("805838"), 4, DESKTOP + 19, PW - 8, PH - DESKTOP - 23); for (int i = 0; i < 6; i++) Rect(TEXT("6C4830"), 10 + i * 48, DESKTOP + 24, 40, PH - DESKTOP - 33);
		if (Beats.IsValidIndex(At)) for (int i = 0; i < Beats[At].Balls.Num(); i++)
		{
			const FBeat& B = Beats[At]; const float T = B.bNew && !bSaid ? (Time - FIRST - i * EACH) / FALL : 1; if (T < 0) continue; const int Item = G.Dex.BallInks.Contains(B.Balls[i]) ? B.Balls[i] : 4;
			const float Px = PW / 2 - B.Balls.Num() * 17 + i * 34 + 1, Py = DESKTOP - 20 - (T < 1 ? 50 * (1 - T * T) : 0); if (T >= 1) On.DrawRect(FLinearColor(0.1f, 0.05f, 0.02f, 0.35f), X + (Px + 7) * S, Y + (DESKTOP + 7) * S, 18 * S, 3 * S);
			On.Picture(FString::Printf(TEXT("ball%d"), Item), TEXT("balls"), FIntRect(0, 0, 32, 32), X + Px * S, Y + FMath::RoundToFloat(Py) * S, S);
		}
		const FString Skip = G.Named(TEXT("{btn:B} Skip")); On.Write(Skip, W - (On.Wide(Skip) + 10) * S, 8 * S, S, 99, 0.55f, true);
	}
};
TUniquePtr<FStaging> FStaging::Sailing(ARemasterGame& G) { return MakeUnique<FSailing>(G); }
