#include "Story.h"
#include "GameFramework/PlayerController.h"
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Components/StaticMeshComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogStory, Log, All);

namespace
{
constexpr int HERO = 255, FRIEND = 254;                     // the scripts' numbers for the player and who walks along
constexpr int OWN_TEXT = 0x400;                             // "the text file that belongs to this script"
constexpr int CANCELLED = 0xFFFE;
constexpr int PARTNER = 1; /* among the variables, where the ROM has none: which trainer that one is, or 0 */ constexpr int ACCOMPANIED = 2406;                           // the flag the game itself keeps up while someone walks along
constexpr float FRAME = 1 / 30.f;
constexpr int HOLLOW = 0x7F00;                               // out of the ROM's own numbers: the grotto that was entered, and from where
}

int& FRunner::Var(int Number) { return (Number >= 0x8000 ? Local : Game.Story.Vars).FindOrAdd(Number); }

bool FRunner::Compare(int How, int A, int B)
{
	switch (How)
	{
	case 0: return A < B; case 1: return A == B; case 2: return A > B; case 3: return A <= B; case 4: return A >= B; case 5: return A != B;
	case 6: return A == 1 || B == 1; case 7: return A == 1 && B == 1; default: return false;
	}
}

bool FRunner::Find(int Script, FPlace& Out) const
{
	int N = Script - 1; Out = FPlace();
	if (Script < 1000) { Out.File = Game.ScriptFile; Out.Text = Game.TextFile; }
	else for (const auto& V : Game.Tale->GetArrayField(TEXT("shared")))
	{
		const auto& R = V->AsArray(); const int First = R[0]->AsNumber(); if (Script < First || Script > R[1]->AsNumber()) continue;
		N = Script - First; Out.File = R[2]->AsNumber(); Out.Text = R[3]->AsNumber(); break;
	}
	const FStoryFile* F = Game.StoryFiles.Find(Out.File); if (!F || N < 0) return false;
	const TArray<uint8>& D = F->Code; int P = 0;
	for (;; P += 4, N--)
	{
		if (P + 4 > D.Num() || (D[P] == 0x13 && D[P + 1] == 0xFD)) return false;
		if (N == 0) break;
	}
	Out.At = P + 4 + int32(D[P] | D[P + 1] << 8 | D[P + 2] << 16 | uint32(D[P + 3]) << 24); return D.IsValidIndex(Out.At);
}

bool FRunner::Start(int Script, int WithPerson)
{
	FPlace P; if (!Find(Script, P)) { UE_LOG(LogStory, Warning, TEXT("no script %d in zone %d"), Script, Game.Zone); return false; }
	Places = { P }; Stack.Reset(); Local.Reset(); Words.Reset(); Person = WithPerson; Local.Add(0x8011, WithPerson); Next = 0; Wait = EWait::No; bOn = true;
	if (!bNow) UE_LOG(LogStory, Display, TEXT("script %d in zone %d starts"), Script, Game.Zone);
	return true;
}

void FRunner::End()
{
	bOn = false; Places.Reset(); if (bNow) return;
	Game.FadeTo = 0; Game.bAway = Game.bPurse = false; Game.Rows.Reset(); Game.bHold = false; Game.Pages.Reset();
	if (FFigure* F = Game.Who(Person)) { F->Facing = F->Home; Game.Pose(*F, false); }
	UE_LOG(LogStory, Display, TEXT("the script ends in zone %d, player at %d,%d"), Game.Zone, Game.Hero.At.X, Game.Hero.At.Y);
	if (Next) { const int N = Next; Next = 0; Start(N); }
}

bool FRunner::Ready(float Seconds)
{
	if (bNow) return true;
	switch (Wait)
	{
	case EWait::Time: case EWait::Camera: Left -= Seconds; return Left <= 0;
	case EWait::Message: return !Game.Pages.Num() || (Game.bHold && Game.Page == Game.Pages.Num() - 1 && Game.Shown >= Game.Letters(Game.Pages.Last()));
	case EWait::Choice: if (Game.Rows.Num() || Game.Staging) return false; Var(Answer) = Game.Chosen; UE_LOG(LogStory, Display, TEXT("answer: %d"), Game.Chosen); return true;
	case EWait::Walk: return !Game.Hero.Busy() && !Game.People.ContainsByPredicate([](const FFigure& F) { return F.Queue.Num() || (F.Moving > 0) || F.Pause > 0; });
	case EWait::Fade: return FMath::IsNearlyEqual(Game.Fade, Game.FadeTo, 0.01f);
	case EWait::Zone: return Game.Going < 0;
	case EWait::Sound: return Game.SoundLeft <= 0;
	case EWait::Battle: return !Game.Fight && !Game.Turning;
	case EWait::Shop: return Game.OnShow != EScreen::Shop;
	case EWait::Film: return !Game.Staging;
	case EWait::Member: if (Game.Picking > 0) return false; Var(Answer) = -Game.Picking; if (Chosen) Var(Chosen) = Game.Picking != -0xFF; Chosen = 0; Game.Picking = 0; return true;
	case EWait::Cup: return CupReady();
	case EWait::Boxes: return Game.BoxMode < 0;
	case EWait::Name: if (Game.OnShow == EScreen::Name) return false; Var(Answer) = !Game.Named().Nick.IsEmpty(); return true;
	default: return true;
	}
}

void FRunner::Run(float Seconds)
{
	for (int Budget = 20000; bOn; Seconds = 0)
	{
		if (!Ready(Seconds)) return;
		Wait = EWait::No;
		if (!Budget--) { UE_LOG(LogStory, Error, TEXT("a script goes round for ever; stopped")); return End(); }
		Step();
	}
}

FString FRunner::Name(const TCHAR* Kind, int Number) const
{
	const auto& List = Game.Tale->GetObjectField(TEXT("names"))->GetArrayField(Kind); return List.IsValidIndex(Number) ? List[Number]->AsString() : FString(TEXT("?"));
}

TArray<FString> FRunner::Pages(int Text, int Number) const
{
	TArray<FString> Out; const TArray<TSharedPtr<FJsonValue>>* All; const FObj Files = Game.Tale->GetObjectField(TEXT("texts"));
	if ((!Files->TryGetArrayField(FString::FromInt(Game.Mine(Text)), All) && !Files->TryGetArrayField(FString::FromInt(Text), All)) || !All->IsValidIndex(Number)) { UE_LOG(LogStory, Warning, TEXT("no text %d in file %d"), Number, Text); return Out; }
	for (const auto& V : (*All)[Number]->AsArray())
	{
		FString& S = Out.Add_GetRef(V->AsString()); for (const auto& W : Words) S.ReplaceInline(*FString::Printf(TEXT("{w%d}"), W.Key), *W.Value);
	}
	return Out;
}

void FRunner::Message(int Text, int Number)
{
	if (bNow) return;
	const TArray<FString> What = Pages(Text == OWN_TEXT ? Places.Last().Text : Text, Number); if (!What.Num()) return;
	// with a question right after it, the last page stays until that is answered
	const TArray<uint8>& D = Game.StoryFiles[Places.Last().File].Code; const int At = Places.Last().At, Op = At + 1 < D.Num() ? D[At] | D[At + 1] << 8 : 0;
	Game.Say(What); Game.Learn(&What);
	// Some scripts put the speaker before the first line, others identify the actor.
	int Colon;
	if (What[0].FindChar(':', Colon) && Colon > 0 && Colon <= 20 && !What[0].Left(Colon).Contains(TEXT("\n")) && !What[0].Left(Colon).Contains(TEXT("{")))
	{
		Game.TalkName = What[0].Left(Colon);
		Game.Pages[0] = What[0].Mid(Colon+1).TrimStart();
	}
	else if (const FFigure* Actor = Game.Who(Person))
	{
		switch (Actor->Sprite)
		{
		case 78: Game.TalkName = TEXT("Nurse Joy"); break;
		case 82: Game.TalkName = TEXT("Nurse"); break;
		case 77: Game.TalkName = TEXT("Clerk"); break;
		case 291: Game.TalkName = TEXT("Hugh"); break;
		case 223: Game.TalkName = TEXT("Cheren"); break;
		case 249: Game.TalkName = TEXT("Bianca"); break;
		case 251: Game.TalkName = TEXT("Mom"); break;
		case 360: Game.TalkName = TEXT("Alder"); break;
		case 34: case 35: if (Game.Zone == 445) Game.TalkName = TEXT("Rancher"); break;
		default: if (Actor->Id >= 0 && Actor->Id < 254 && Actor->Frames > 1) Game.TalkName = Actor->Sight ? TEXT("Trainer") : TEXT("Local"); break;
		}
	}
	Game.bHold = Op == 0x47 || Op == 0xAD || Op == 0xAE || Op == 0xB2; Wait = EWait::Message;
	UE_LOG(LogStory, Display, TEXT("says: %s"), *What[0].Replace(TEXT("\n"), TEXT(" ")));
}

// commands from 1000 on are a place's own: the World Tournament's have 1000 more in commands.json, the Plasma Frigate's 2000, Join Avenue's are as they are
static int OwnFrom(int File) { return (File >= 1277 && File <= 1279) || File == 384 || File == 386 ? 1000 : File >= 1104 && File <= 1167 ? 2000 : 0; }

// Burgh's Gym: its floors, 10 tiles above one another, lie side by side as tiles (convert/castelia.py)
static int Storey(int Zone, int High) { return Zone == 29 && High < 40 ? High / 10 * 40 : 0; }

void FRunner::Move(int Zone, int ToX, int ToZ, int Facing, int High)
{
	const TSharedPtr<FJsonObject>* S; Zone = Game.Mine(Zone);
	if (!Game.Data->GetObjectField(TEXT("scenes"))->TryGetObjectField(FString::FromInt(Zone), S)) { UE_LOG(LogStory, Warning, TEXT("zone %d is not part of this yet"), Zone); Next = 0; Game.FadeTo = 0; if (!bNow) { Game.Say({ TEXT("(The way there is not made yet.)") }); Wait = EWait::Message; } return; }
	Game.Arrive = { ToX + Storey(Zone, High) - (*S)->GetIntegerField(TEXT("x0")), ToZ - (*S)->GetIntegerField(TEXT("z0")) }; Game.ArriveFacing = Facing; Game.Going = Zone; Wait = EWait::Zone;
}

// The trades with people in houses, by the ROM's number: what they ask for, what they give
static const TMap<int, TPair<int, int>> Traded = { { 24, { 546, 548 } }, { 26, { 587, 526 } } };

// Where some walks lead that end in the open and are then taken away: file and place of the walk's command, and the tile. Doors close by and ways out of view are found without this; see WalkOff
struct FGoal { int File, From; FIntPoint To; };
static const FGoal Goals[] = {
	{ 896, 0xcfc, { 36, 27 } }, { 124, 0x10a1, { 15, 51 } }, { 1104, 0xeca, { 18, 14 } }, { 1104, 0xed8, { 18, 14 } }, { 1104, 0xf5e, { 18, 16 } },
	{ 1004, 0x5dd, { 9, 15 } }, { 1004, 0x5ef, { 9, 15 } }, { 1004, 0x674, { 9, 15 } }, { 1004, 0x682, { 9, 15 } }, { 128, 0x92f, { 9, 15 } },
	{ 208, 0x424, { 7, 25 } }, { 208, 0x475, { 7, 25 } }, { 208, 0x45b, { 7, 25 } }, { 658, 0x13b7, { 18, 9 } }, { 658, 0x13bf, { 18, 10 } },
	{ 980, 0x792, { 11, 68 } }, { 980, 0x7a8, { 11, 68 } }, { 88, 0x410, { 7, 2 } } };

// The way with the fewest steps and turns, and not back at once where they came from; nothing when there is none
static TArray<int> Way(FIntPoint At, int Facing, TFunctionRef<bool(FIntPoint)> Ends, TFunctionRef<bool(FIntPoint,FIntPoint)> CanStep, int Most = 200)
{
	const FIntPoint Directions[]={{0,-1},{0,1},{-1,0},{1,0}};
	struct FNode { int Cost, Steps, Parent, Way; FIntPoint Tile; };
	TArray<FNode> Nodes={{0,0,-1,Facing,At}}; TArray<TPair<int,int>> Heap={{0,0}}; TSet<FIntVector> Seen;
	const auto Nearer=[](const TPair<int,int>& A,const TPair<int,int>& B){ return A.Key!=B.Key ? A.Key<B.Key : A.Value<B.Value; };
	while(Heap.Num() && Seen.Num()<8000)
	{
		TPair<int,int> Top; Heap.HeapPop(Top,Nearer); const FNode Node=Nodes[Top.Value];
		bool bKnown=false; Seen.Add(FIntVector(Node.Tile.X,Node.Tile.Y,Node.Way),&bKnown); if(bKnown) continue;
		if(Node.Steps && Ends(Node.Tile))
		{
			TArray<int> Result;
			for(int n=Top.Value;n>0;n=Nodes[n].Parent) Result.Insert(Nodes[n].Way,0);
			return Result;
		}
		if(Node.Steps<Most) for(int To=0;To<4;To++) if(const FIntPoint Next=Node.Tile+Directions[To];CanStep(Node.Tile,Next))
			Heap.HeapPush({Node.Cost+1+(To==Node.Way ? 0 : Node.Steps || To!=(Facing^1) ? 3 : 20),Nodes.Add({Node.Cost+1+(To==Node.Way ? 0 : Node.Steps || To!=(Facing^1) ? 3 : 20),Node.Steps+1,Top.Value,To,Next})},Nearer);
	}
	return {};
}

void FRunner::Step()
{
	const auto Door=[&](FIntPoint T){ return Game.Doors.ContainsByPredicate([&](const FDoor& Q){ return T.X>=Q.X && T.X<Q.X+Q.W && T.Y>=Q.Z && T.Y<Q.Z+Q.H; }); };
	const auto CanStep=[&](FIntPoint Prev,FIntPoint Tile){
		if (Tile==Game.Hero.At || Door(Tile)) return false;
		if (Tile.X<0 || Tile.Y<0 || Tile.X>=Game.Width || Tile.Y>=Game.Depth) return Game.OpenBeyond(Tile); // over the edge, into the next zone
		return Game.Free(Tile) && FMath::Abs(Game.Height(Tile)-Game.Height(Prev))<1.05f; // stairs rise by 1
	};
	const auto Unseen=[&](FIntPoint Tile){
		APlayerController* PC=Game.GetWorld()->GetFirstPlayerController(); int W=0,H=0; if(PC) PC->GetViewportSize(W,H); if(!W || !H) return false;
		FFigure Probe; Probe.At=Probe.From=Tile; const FVector Feet=Game.Base+Game.Place(Probe); FVector2D A,B; // with the top of the picture
		return PC->ProjectWorldLocationToScreen(Feet,A) && PC->ProjectWorldLocationToScreen(Feet+FVector(0,0,210),B) &&
			(FMath::Max(A.X,B.X)<-.06*W || FMath::Min(A.X,B.X)>1.06*W || FMath::Max(A.Y,B.Y)<-.08*H || FMath::Min(A.Y,B.Y)>1.08*H);
	};
	const auto Offscreen=[&](const FFigure& Actor){ return Way(Actor.At,Actor.Facing,Unseen,CanStep); };
	// Someone who has walked and is now taken away, or put elsewhere, in sight: the DS view ended there, ours does not. They go on by themselves: to their known goal, through a door at hand, or out of view
	const auto WalkOff=[&](const FFigure& F){
		if (Game.Fade>.5f || Game.Fight || !F.Steps || F.Speed<=0 || !F.Quad->IsVisible() || F.Id>=254 || Door(F.At)) return false;
		static const FIntPoint Directions[]={{0,-1},{0,1},{-1,0},{1,0}}; TArray<int> Path; const auto Onto=[&](FIntPoint A,FIntPoint B){ return Door(B) || CanStep(A,B); };
		if (F.Goal.X>=0) { if (F.Goal==F.At) return false; Path=Way(F.At,F.Facing,[&](FIntPoint T){ return T==F.Goal || Unseen(T); },[&](FIntPoint A,FIntPoint B){ return B==F.Goal || CanStep(A,B); }); }
		if (!Path.Num()) Path=Way(F.At,F.Facing,Door,[&](FIntPoint A,FIntPoint B){ return (A!=F.At || B-A!=Directions[F.Facing^1]) && Onto(A,B); },2);
		if (!Path.Num()) { FIntPoint T=F.At; for (int i=1;i<9;i++) { const FIntPoint To=T+Directions[F.Facing]; if (!Onto(T,To)) break; T=To; if (Door(T)) { Path.Init(F.Facing,i); break; } } }
		if (!Path.Num() && Game.bOutside) Path=Offscreen(F);
		if (!Path.Num()) return false;
		FFigure& Exit=Game.Beyond.Add_GetRef(F); Exit.Id=-2; Exit.Queue.Reset(); for (int To:Path) Exit.Queue.Emplace((Exit.Speed>5?16:12)+To,1);
		FIntPoint End=F.At; for (int To:Path) End+=Directions[To]; UE_LOG(LogStory,Display,TEXT("%d walks off from %d,%d to %d,%d, %d steps%s"),F.Id,F.At.X,F.At.Y,End.X,End.Y,Path.Num(),Door(End) ? TEXT(", a door") : TEXT("")); return true;
	};
	const auto Approach=[&](FFigure& Actor){
		const FIntPoint Directions[]={{0,-1},{0,1},{-1,0},{1,0}};
		const auto Path=Offscreen(Actor);
		for(int Way:Path) Actor.At+=Directions[Way];
		Actor.From=Actor.At;
		for(int j=Path.Num()-1;j>=0;--j) Actor.Queue.Emplace(16+(Path[j]^1),1);
		UE_LOG(LogStory,Display,TEXT("Ranch approach %d, %d steps"),Actor.Id,Path.Num());
	};
	FPlace& P = Places.Last(); const TArray<uint8>& D = Game.StoryFiles[P.File].Code; FStory& S = Game.Story;
	const auto Read = [&](int Bytes) { uint32 V = 0; for (int i = 0; i < Bytes; i++) V |= uint32(D.IsValidIndex(P.At + i) ? D[P.At + i] : 0) << 8 * i; P.At += Bytes; return int(V); };
	const int From = P.At; int Op = Read(2); if (Op >= 1000) Op += OwnFrom(P.File); const FCommand* C = Game.Commands.Find(Op);
	if (!C || !D.IsValidIndex(From + 1)) { UE_LOG(LogStory, Error, TEXT("command %d at %x of file %d is unknown; the script stops here"), Op, From, P.File); return End(); }
	int A[12] = {}; int N = 0;
	for (const TCHAR K : C->Form)
	{
		if (N == 12) break;
		int V = Read(K == 'B' ? 1 : K == 'I' ? 4 : 2); if (K == 'A' && V >= 0x4000 && V < 0xC000) V = Var(V); A[N++] = V;
	}
	// Whoever was just put into the open in sight comes in from out of view, or through a door, before the scene goes on. The Shadow Triad (182) and everything that is not a person do appear from nowhere
	if (Fresh.Num() && Op != 0x69 && Op != 0x6B && Op != 0x6D)
	{
		const TArray<int> Who = MoveTemp(Fresh); Fresh.Reset(); bool bCome = false;
		if (!bNow && Game.Fade < .5f && Game.FadeTo < .5f && !Game.Fight && !(Game.Zone == 445 && P.File == 890)) for (const int Id : Who) if (FFigure* F = Game.Who(Id); F && F->Id < 254 && F->Frames > 1 && F->Sprite % BLOCK < 8192 && F->Sprite != 182 && F->Quad->IsVisible() && !F->Busy() && !Door(F->At) && ARemasterGame::Open(Game.Ground(F->At)) && !Unseen(F->At))
		{
			const auto Onto = [&](FIntPoint Q, FIntPoint T) { return Door(T) || CanStep(Q, T); }; const int Back = F->Facing ^ 1;
			TArray<int> Path = Way(F->At, Back, Door, Onto, Game.bOutside ? 2 : 40); if (!Path.Num()) Path = Way(F->At, Back, Unseen, CanStep, 40);
			UE_LOG(LogStory, Display, TEXT("%d comes in, %d steps"), Id, Path.Num()); if (!Path.Num()) continue;
			static const FIntPoint Directions[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }; const int Facing = F->Facing;
			for (const int To : Path) F->At += Directions[To];
			for (int i = Path.Num() - 1; i >= 0; i--) F->Queue.Emplace(16 + (Path[i] ^ 1), 1);
			F->Queue.Emplace(Facing, 1); F->From = F->At; Game.Pose(*F, false); bCome = true;
		}
		if (bCome) { P.At = From; Wait = EWait::Walk; return; }
	}
	// Whoever is leaving is gone before the next words, if it does not take them too long
	if (Op == 0x34 || Op == 0x35 || Op == 0x38 || Op == 0x3A || Op == 0x3C || Op == 0x3D || Op == 0x43 || Op == 0x48 || Op == 0x49 || Op == 0x4A)
	{
		if (!bNow && Leaving < 2.5f && Game.Beyond.ContainsByPredicate([](const FFigure& F) { return F.Id == -2; })) { P.At = From; Leaving += Left = .1f; Wait = EWait::Time; return; }
		Leaving = 0;
	}
	const FIntPoint Zero = Game.Origin; const auto Pause = [&](float T) { Wait = EWait::Time; Left = T; };
	switch (Op)
	{
	// where to go on
	case 0x02: return End();
	case 0x1D: Places.Pop(); if (!Places.Num()) End(); return;
	case 0x03: return Pause(A[0] * FRAME);
	case 0x136: return Game.WeatherScript(A[0]);
	case 0x04: P.Back.Add(P.At); P.At += A[0]; return;
	case 0x05: if (P.Back.Num()) P.At = P.Back.Pop(); else End(); return;
	case 0x1E: P.At += A[0]; return;
	case 0x1F: if (A[0] == 0xFF ? Pop() != 1 : Compare(A[0], X, Y)) P.At += A[1]; return;
	case 0x20: if (Compare(A[0], X, Y)) { P.Back.Add(P.At); P.At += A[1]; } return;
	case 0x1C:
	{
		// The shared clerk script is passed the shop ID in its first argument.
		if (A[0] == 10110 && !bNow) { Game.OpenShop(Var(0x8000), Person); Wait = EWait::Shop; return; }
		FPlace To; if (Find(A[0], To)) Places.Add(To); else UE_LOG(LogStory, Warning, TEXT("no shared script %d"), A[0]); return;
	}
	case 0x21: Next = A[0]; return;
	// numbers
	case 0x08: case 0x09: Stack.Add(A[0]); return;
	case 0x0A: Var(A[0]) = Pop(); return;
	case 0x0B: Pop(); return;
	case 0x0C: { const int B = Pop(); Stack.Add(Pop() + B); return; }
	case 0x0D: { const int B = Pop(); Stack.Add(Pop() - B); return; }
	case 0x0E: { const int B = Pop(); Stack.Add(Pop() * B); return; }
	case 0x0F: { const int B = Pop(), Of = Pop(); Stack.Add(B ? Of / B : 0); return; }
	case 0x10: Stack.Add(S.Flags.Contains(A[0])); return;
	case 0x11: { const int B = Pop(); Stack.Add(Compare(A[0], Pop(), B)); return; }
	case 0x19: X = Var(A[0]); Y = A[1]; return;
	case 0x1A: X = Var(A[0]); Y = Var(A[1]); return;
	case 0x23: S.Flags.Add(A[0]); return;
	case 0x24: S.Flags.Remove(A[0]); return;
	case 0x25: Var(A[1]) = S.Flags.Contains(A[0]); return;
	case 0x26: Var(A[0]) = Var(A[0]) + A[1] & 0xFFFF; return;
	case 0x27: Var(A[0]) = Var(A[0]) - A[1] & 0xFFFF; return;
	case 0x28: case 0x2A: Var(A[0]) = A[1]; return;
	case 0x29: { const int V = Var(A[1]); Var(A[0]) = V; return; }
	case 0x2B: Var(A[0]) = Var(A[0]) * A[1] & 0xFFFF; return;
	case 0xCB: Var(A[0]) = FMath::RandHelper(FMath::Max(1, A[1])); return;
	case 0x156: S.Flags.Add(CLEARED); return;                // the Hall of Fame: the story is done
	case 0xE0: Var(A[0]) = Game.Zone == 51 || Game.Zone == 490 || Game.Zone == 552 ? int(BLACK2) : S.Game; return; // 22 White 2, 23 Black 2. shortcut: these three places' doors lead to White 2's own Route 4 and frigate, until those are made
	case 0xE1: Var(A[0]) = 0; return;                        // a boy
	case 0xCC: Var(A[0]) = P.Text % BLOCK; return;
	// Black 2's hours of day per season (arm9 @ 0x8bf89): 0 morning, 1 day, 2 evening, 3 night
	case 0xCD: { static const int Morn[] = { 5, 4, 6, 7 }, DayH[] = { 10, 9, 10, 11 }, Eve[] = { 17, 19, 17, 17 }, Dark[] = { 20, 21, 20, 19 }; const int Seas = SeasonNow(), Hour = int(HourNow()) % 24; Var(A[0]) = Hour < Morn[Seas] ? 3 : Hour < DayH[Seas] ? 0 : Hour < Eve[Seas] ? 1 : Hour < Dark[Seas] ? 2 : 3; return; }
	case 0xCF: Var(A[0]) = (int(FDateTime::Now().GetDayOfWeek()) + 1) % 7; return; // Sunday is 0
	case 0xD1: { const FDateTime Now = FDateTime::Now(); Var(A[0]) = Now.GetHour(); Var(A[1]) = Now.GetMinute(); return; }
	case 0xD0: { const FDateTime Now = FDateTime::Now(); Var(A[0]) = Now.GetMonth(); Var(A[1]) = Now.GetDay(); return; }
	case 0xD2: Var(A[0]) = SeasonNow(); return;
	// talking and choosing
	case 0x34: case 0x35: case 0x38: case 0x43: return Message(OWN_TEXT, A[0]);
	case 0x3A: case 0x4A: return Message(OWN_TEXT, A[0]);
	case 0x3C: case 0x3D: case 0x48: return Message(A[0], A[1]);
	case 0x49: return Message(A[0], S.Game == WHITE2 ? A[1] : A[2]); // other words in Black 2 than in White 2
	case 0x36: Game.MedalUp = 0; [[fallthrough]]; case 0x39: case 0x3B: case 0x3E: case 0x3F: case 0x44: if (Game.bHold) { Game.bHold = false; Game.Pages.Reset(); } return;
	case 0x47: Game.Ask({ TEXT("Yes"), TEXT("No") }, { 0, 1 }, 0, 1); Answer = A[0]; Wait = EWait::Choice; return;
	case 0xAD: case 0xAE: case 0xB2: Game.Offer.Reset(); Game.OfferHints.Reset(); Game.Values.Reset(); Game.Row = A[2]; Game.OnCancel = A[3] & 1 ? CANCELLED : -1; Answer = A[4]; return;
	case 0xAF: { const TArray<FString> T = Pages(P.Text, A[0]); Game.Offer.Add(T.Num() ? T[0] : FString()); Game.OfferHints.Add(A[1] == 0xFFFF ? FString() : FString::Join(Pages(P.Text, A[1]), TEXT("\n"))); Game.Values.Add(A[2]); return; }
	case 0xB0: case 0xB1: if (Game.Offer.Num()) { Game.Ask(TArray<FString>(Game.Offer), TArray<int>(Game.Values), Game.Row, Game.OnCancel); Game.Hints = Game.OfferHints; Wait = EWait::Choice; } return;
	case 0x153: Answer = A[0]; Wait = EWait::Choice; if ((Game.Staging = FStaging::Starters(Game)).IsValid()) return;
		Game.Say({ TEXT("Which Pok\u00E9mon do you choose?") }); Game.bHold = true; Game.Ask({ Name(TEXT("species"), 495), Name(TEXT("species"), 498), Name(TEXT("species"), 501) }, { 0, 1, 2 }, 0, -1); Answer = A[0]; Wait = EWait::Choice; return;
	// names put into the text
	case 0x4C: Words.Add(A[0], S.Name); return;
	case 0x290: Words.Add(A[0], Game.Info.Rival); return;
	case 0x4D: case 0x4E: case 0x4F: Words.Add(A[0], Name(TEXT("items"), A[1])); return;
	case 0x50: { int Move = 0; Game.Tale->GetObjectField(TEXT("tms"))->TryGetNumberField(FString::FromInt(A[1]), Move); Words.Add(A[0], Name(TEXT("moves"), Move)); return; } // of a TM
	case 0x51: Words.Add(A[0], Name(TEXT("moves"), A[1])); return;
	case 0x52: Words.Add(A[0], TEXT("Bag")); return;
	case 0x53: case 0x54: Words.Add(A[0], S.Party.IsValidIndex(A[1]) ? Game.Dex.Name(S.Party[A[1]]) : TEXT("Pok\u00E9mon")); return;
	case 0x57: case 0x58: Words.Add(A[0], Name(TEXT("species"), A[1])); return;
	case 0x5C: Words.Add(A[0], FString::FromInt(A[1])); return;
	case 0x61: case 0x62: Words.Add(A[0], Name(TEXT("classes"), A[1])); return;
	case 0x29A: Words.Add(A[0], Name(TEXT("natures"), A[1])); return;
	// people
	case 0x64: if (FFigure* F = Game.Who(A[0]))
	{
		// File 890 ends these walks inside a widescreen view, before dialogue
		// or a later relocation. Leave along the path while the scene is running.
		if (!bNow && Game.Zone==445 && P.File==890 &&
			((From==0x833 && F->Id==16) || (From==0x8e8 && F->Id==0) ||
			 (From==0x938 && F->Id==1) || (From==0x944 && F->Id==3)))
		{
			const auto Path=Offscreen(*F);
			if (Path.Num())
			{
				for (int Way:Path) F->Queue.Emplace(16+Way,1);
				UE_LOG(LogStory,Display,TEXT("Ranch exit %d, %d steps"),F->Id,Path.Num());
				return;
			}
		}
		F->Goal = FIntPoint(-1, -1); if (F->Id < 254) for (const FGoal& G : Goals) if (G.File == P.File && G.From == From) F->Goal = G.To;
		const int Before = F->Queue.Num(); FIntPoint T = F->At; bool bWas = Door(T);
		for (int Q = P.At + A[1]; D.IsValidIndex(Q + 3) && D[Q] + D[Q + 1] * 256 != 0xFE; Q += 4) F->Queue.Add({ D[Q] + D[Q + 1] * 256, FMath::Max(1, D[Q + 2] + D[Q + 3] * 256) });
		// a walk that goes on inside the wall behind a door ends in the door
		if (!Before && F->Id < 254 && Game.bOutside) for (int i = 0; i < F->Queue.Num(); i++)
		{
			const int Code = F->Queue[i].Key; if (Code < 4 || Code > 23) continue;
			static const FIntPoint Directions[]={{0,-1},{0,1},{-1,0},{1,0}};
			for (int k = 1; k <= F->Queue[i].Value; k++)
			{
				T += Directions[(Code - 4) % 4]; const bool bIs = Door(T);
				if (bIs && !bWas && !Door(T + Directions[(Code - 4) % 4]) && !ARemasterGame::Open(Game.Ground(T + Directions[(Code - 4) % 4])) && (k < F->Queue[i].Value || i + 1 < F->Queue.Num())) { F->Queue[i].Value = k; F->Queue.SetNum(i + 1); break; }
				bWas = bIs;
			}
		}
	} return;
	case 0x24F: if (FFigure* F = Game.Who(A[0]))
	{
		const FIntPoint Destination=FIntPoint(A[1],A[2])-Zero;
		if (!bNow && Game.Zone==445 && P.File==890 && From>=0x259 && From<0x29f)
		{
			// Both owners share a spawn tile in the original. Route to the staging marks independently.
			F->From=F->At=Destination; Approach(*F); Game.Pose(*F,false);
		}
		else Game.Route(*F,Destination,A[4],A[5]==0);
		F->Goal = FIntPoint(-1, -1);
	} return;
	case 0x65: Wait = EWait::Walk; return;
	case 0x67: if (const FFigure* F = Game.Who(A[0])) { Var(A[1]) = F->At.X + Zero.X; Var(A[2]) = F->At.Y + Zero.Y; } return;
	case 0x68: Var(A[0]) = Game.Hero.At.X + Zero.X; Var(A[1]) = Game.Hero.At.Y + Zero.Y; return;
	case 0x71: case 0x72: if (const FFigure* F = Game.Who(Op == 0x71 ? HERO : A[0])) if (const auto* B = Game.Bend(F->At)) { const int i = Op - 0x71; Var(A[i]) = B->Line; Var(A[i + 1]) = B->Front; Var(A[i + 2]) = B->Index; } else if (F && Game.Zone == 255) { const int i = Op - 0x71; Var(A[i]) = 8; Var(A[i + 1]) = F->At.X - 55; Var(A[i + 2]) = F->At.Y - 23; } return; // Village Bridge lies on the map's own tiles (castelia.py). shortcut: told as if all of it were Stonewall's stretch, the only one asked about
	case 0x7D: if (FFigure* F = Game.Zone == 255 ? Game.Who(A[0]) : nullptr) { F->Start = F->At = F->From = { 55 + A[2], 23 + A[3] }; F->bOver = true; F->Known = F->At; Game.Pose(*F, false); } return;
	case 0x75: if (A[0] == 1 && Game.bRiding) Game.Dismount(); return;
	case 0x78: Var(A[0]) = Game.bRiding; return;
	case 0x134: Game.bRush = true; return;
	case 0x6E: Var(A[0]) = Game.Hero.Facing; return;
	case 0x6D: if (FFigure* F = Game.Who(A[0]))
	{
		if (const FIntPoint To = FIntPoint(A[1] + Storey(Game.Zone, A[2]), A[3]) - Zero; !bNow && !(Game.Zone == 445 && P.File == 890) && F->Id < 254 && To != F->At && F->Steps && F->Speed > 0 && F->Quad->IsVisible() && Game.Fade < .5f && !Game.Fight && !Unseen(F->At)) // in sight: nobody jumps
		{
			const auto Path = Way(F->At, F->Facing, [&](FIntPoint T) { return T == To; }, [&](FIntPoint Q, FIntPoint T) { return T == To || CanStep(Q, T); }, 15);
			if (Path.Num()) { for (int Go : Path) F->Queue.Emplace((F->Speed > 5 ? 16 : 12) + Go, 1); F->Queue.Emplace(A[4] & 3, 1); F->Start = To; UE_LOG(LogStory, Display, TEXT("%d walks to %d,%d instead of jumping"), F->Id, To.X, To.Y); return; }
			if (WalkOff(*F)) { const FFigure Was = *F; Game.People.RemoveAll([&](const FFigure& Q) { return Q.Id == A[0]; }); Game.Appear(Was.Id, Was.Sprite, To, A[4] & 3); if (FFigure* New = Game.Who(A[0])) { New->Script = Was.Script; New->Sight = Was.Sight; New->Ways = Was.Ways; New->bWalks = Was.bWalks; New->Area = Was.Area; New->bScenePerson = Was.bScenePerson; } return; }
		}
		F->At = F->From = F->Start = FIntPoint(A[1] + Storey(Game.Zone, A[2]), A[3]) - Zero; F->Facing = F->Home = A[4] & 3; F->Moving = 0;
		if (!bNow && Game.Zone==445 && P.File==890 && (From==0x879 || From==0x885)) Approach(*F);
		Game.Pose(*F, false); } return;
	case 0x7B: if (FFigure* F = Game.Who(A[0])) { F->From = F->At; F->At = F->Start = FIntPoint(A[1], A[3]) - Zero; const float For = FMath::Abs(Game.Height(F->At) - Game.Height(F->From)) > 2 ? 0.95f : 16 / 30.f; F->Speed = 1 / For; F->Moving = 1; F->Hop = F->HopFor = For; } return;
	case 0x1D9: Game.Placed.Add(A[0], { FIntPoint(A[2], A[4]) - Zero, A[1] & 3 }); return; // who, facing, x, height, z
	case 0x69: if (A[4] >= 162 && A[4] <= 164) A[4] = Var(0x4020 + A[4] - 162); // looks that a variable tells
		Game.Appear(A[3], Game.Ours(A[4]), FIntPoint(A[0], A[1]) - Zero, A[2] & 3); Fresh.AddUnique(A[3]); return;
	case 0x6A: for (const auto& V : Game.Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Game.Zone))->GetArrayField(TEXT("people"))) if (V->AsObject()->GetIntegerField(TEXT("id")) == A[0]) Var(A[1]) = V->AsObject()->GetIntegerField(TEXT("hidden")); return; // the flag that keeps this person away: an item that was taken
	case 0x6B: Game.Appear(A[0]); Fresh.AddUnique(A[0]); return;
	case 0x6C:
	{
		// The script goes on at once; whoever it was finishes the way alone
		if (const FFigure* F = bNow ? nullptr : Game.Who(A[0]); F && WalkOff(*F)) { Game.People.RemoveAll([&](const FFigure& Q) { return Q.Id == A[0]; }); return; }
		Game.Vanish(A[0]); return;
	}
	case 0x74: if (FFigure* F = Game.Who(Person)) { F->Facing = Game.Hero.Facing ^ 1; Game.Pose(*F, false); } return;
	case 0x250: if (FFigure* F = Game.Who(A[0])) { S.Flags.Add(ACCOMPANIED); S.Friend.bOn = true; S.Friend.bMoves = false; S.Friend.Sprite = F->Sprite; S.Friend.Script = A[4]; S.Vars.Add(PARTNER, A[3]); F->Id = FRIEND; F->bScenePerson = false; F->Script = A[4]; F->Ways.Reset(); } return;
	case 0x251: S.Flags.Remove(ACCOMPANIED); S.Vars.Remove(PARTNER); S.Friend.bOn = false; return;
	case 0x253: S.Friend.bMoves = A[0] != 0; return;
	// the picture
	case 0xB3: Game.FadeTo = A[2] / 16.f; return;
	case 0x1A4: case 0x1A6: case 0x1AC: case 0x1AE: Game.FadeTo = 1; return;
	case 0x1A3: case 0x1A5: case 0x1A8: case 0x1AB: case 0x1AD: Game.FadeTo = 0; return;
	case 0xB4: case 0x1A7: Wait = EWait::Fade; return;
	case 0x143: Game.FilmTilt = A[0] * 360 / 65536.f; Game.Watch(FVector2D(A[3], A[5]) / 65536 - FVector2D(Zero), A[4] / 65536.f, A[6] * FRAME); Left = A[6] * FRAME; return;
	case 0x144: case 0x147: Game.bAway = false; Left = Game.WatchFor = A[0] * FRAME; return;
	case 0x145: Wait = EWait::Camera; return;
	case 0x140: Game.bAway = false; return;
	case 0xC2: return Move(A[0], A[1], A[2], A[3] & 3);
	case 0xC4: return Move(A[0], A[1], A[3], A[4] & 3, A[2]);
	case 0x130: if (!bNow) Game.Speaker->Play(1371); return; // PokecenPCOpen
	case 0x12F: if (!bNow) return Pause(Game.PlayHealFx(A[0], Person)); return;
	// what the player has
	case 0xB5: S.Bag.FindOrAdd(A[0]) += A[1]; Var(A[2]) = 1; return;
	case 0xB6: { int& Has = S.Bag.FindOrAdd(A[0]); Var(A[2]) = Has >= A[1]; Has = FMath::Max(0, Has - A[1]); if (!Has && S.RegisteredItem == A[0]) S.RegisteredItem = 0; return; }
	case 0xB7: Var(A[2]) = 1; return;
	case 0xB8: Var(A[2]) = S.Bag.FindRef(A[0]) >= A[1]; return;
	case 0xB9: Var(A[1]) = S.Bag.FindRef(A[0]); return;
	case 0x2D4: { int Own = 0; for (const auto& Disc : Game.Tale->GetObjectField(TEXT("tms"))->Values) Own += S.Bag.FindRef(FCString::Atoi(*FString(Disc.Key))) > 0; Var(A[0]) = Own; return; }
	case 0x11B: { const int* T = S.Party.IsValidIndex(A[2]) ? Game.Dex.Kinds[S.Party[A[2]].Index].Types : nullptr; Var(A[0]) = T ? T[0] : 0; Var(A[1]) = T ? T[T[1] >= 0] : 0; return; }
	case 0x79: Var(A[2]) = 0; for (const auto& V : Game.Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Game.Zone))->GetArrayField(TEXT("people"))) if (int Own; V->AsObject()->GetIntegerField(TEXT("id")) == A[0] && V->AsObject()->TryGetNumberField(TEXT("param"), Own)) Var(A[2]) = Own; return; // the level of what looks like an item
	case 0x214: Game.SoundLeft = Game.Speaker->Cry(A[0]); Wait = EWait::Sound; return; // shortcut: its cry without its picture; when a screen for one Pokemon is there
	case 0xBC: Var(A[0]) = Game.Stir.Item; return; // what lay in the dust cloud or under the shadow
	case 0xBA: Var(A[1]) = Game.Tale->GetObjectField(TEXT("tms"))->HasField(FString::FromInt(A[0])); return;
	case 0xF9: S.Money += A[0]; return;
	case 0xFA: S.Money = FMath::Max(0, S.Money - A[0]); return;
	case 0xFB: Var(A[0]) = S.Money >= A[1]; return;
	case 0xFE: Var(A[0]) = S.Party.IsValidIndex(A[1]) && !S.Party[A[1]].IsEgg() ? S.Party[A[1]].Index : 0; return;
	case 0xD5: Var(A[0]) = S.Badges.Contains(A[1]); return;
	case 0xD6: S.Badges.Add(A[0]); return;
	case 0xD7: Var(A[0]) = S.Badges.Num(); return;
	case 0x103: { int Count = 0; for (const FMon& M : S.Party) Count += A[1] == 5 ? 0 : A[1] == 1 ? !M.IsEgg() : A[1] == 3 ? M.IsEgg() : A[1] != 2 || M.Now > 0; Var(A[0]) = A[1] == 5 ? 6 - S.Party.Num() : Count; return; } // 1: no Eggs, 2: those that can fight, 3: Eggs, 5: free places
	case 0x101: Var(A[0]) = S.Party.IsValidIndex(A[1]) && S.Party[A[1]].Now == Game.Dex.Most(S.Party[A[1]]); return;
	case 0x24E: Var(A[0]) = S.Party.IsValidIndex(A[1]) && !S.Party[A[1]].Moves.ContainsByPredicate([&](const FSlot& M) { return M.PP < Game.Dex.Moves[M.Move].PP; }); return;
	case 0x104: Game.NoteHurt(); for (FMon& M : S.Party) Game.Dex.Heal(M); if (!Game.bOutside) { S.RestZone = Game.Zone; S.RestAt = Game.Hero.At; } return;
	case 0x188: { int& Has = S.Records.FindOrAdd(0xF002); Has = FMath::Min(9999, Has + A[0]); UE_LOG(LogStory, Display, TEXT("%d BP"), Has); return; } // shortcut: BP are only kept, under a number of our own; when a place sells for them
	case 0x10C: { FMon Gift = Game.Dex.Make(A[1], A[3], Game.Luck); Gift.bShiny = !Game.Luck.RandHelper(8192); S.Keep(Game.Dex, Gift); } Var(A[0]) = 1; UE_LOG(LogStory, Display, TEXT("%s joins, level %d"), *Name(TEXT("species"), A[1]), A[3]); return;
	case 0x105: Var(A[0]) = 0; if (bNow || !S.Party.IsValidIndex(A[1]) || S.Party[A[1]].IsEgg()) return; Answer = A[0]; Game.OpenNaming(A[1]); Wait = EWait::Name; return; // 1: it has a nickname
	case 0x110: Var(A[0]) = A[2] == 0x75 && S.Party.IsValidIndex(A[1]) && !S.Party[A[1]].Nick.IsEmpty(); return; // shortcut: only whether it has a nickname, 0 for all else (the first nature); when a script needs more
	case 0x10D: Var(A[0]) = 0; return;                        // shortcut: always the first Pokemon; when Pokemon of one type are asked for
	case 0x116: { const int At = S.Party.IndexOfByPredicate([&](const FMon& M) { return !M.IsEgg() && M.Moves.ContainsByPredicate([&](const FSlot& Q) { return Q.Move == A[1]; }); }); Var(A[0]) = At == INDEX_NONE ? 6 : At; return; } // who knows this move; 6: nobody
	case 0x184: S.Difficulty = A[0] > 2 ? 1 : A[0]; return;
	case 0x2AF: Var(A[0]) = S.Difficulty; return;
	// sounds: tunes, effects, jingles, cries
	case 0x98: case 0x235: Game.Speaker->Music(Game.FieldTune = A[0]); return;
	case 0x9F: Game.Speaker->Music(A[0]); return;
	case 0x9E: case 0x238: Game.FieldTune = ARemasterGame::TuneOf(Game.Data->GetObjectField(TEXT("scenes"))->GetObjectField(FString::FromInt(Game.Zone))); Game.Speaker->Music(Game.FieldTune, true); return;
	case 0xA1: case 0x245: case 0x246: Game.Speaker->Music(-1); return;
	case 0xA2: Game.Speaker->Music(Game.FieldTune, true); return;
	case 0xA6: Game.SoundLeft = Game.Speaker->Play(A[0]); return;
	case 0xA9: Game.SoundLeft = Game.Speaker->Play(A[0], true); return;
	case 0xAB: case 0x23A: Game.SoundLeft = Game.Speaker->Cry(A[0]); return;
	case 0xA8: case 0xAA: case 0xAC: Wait = EWait::Sound; return;
	case 0xA5: Var(A[0]) = !Var(0x3FFF + A[1]); return; // is this part of the band still playing? Roxie's scripts note who has stopped in 4000 to 4003, and only fight once it is quiet
	case 0x155: if (!bNow && (Game.Staging = FStaging::Call(Game, A[0])).IsValid()) Wait = EWait::Film; return;
	// films. 0x154 sets out for other places too, which are not made; 0x19B's first numbers are for a boy, 55 to 62 for a girl
	case 0x13F: case 0x141: case 0x142: return;              // the camera is always at hand here
	case 0x154: if (!bNow && (Game.Staging = A[0] == 24 || A[0] == 25 ? FStaging::Flight(Game, A[0] == 25) : A[0] == 14 || A[0] == 15 ? FStaging::Ice(Game) : FStaging::Crossing(Game)).IsValid()) Wait = EWait::Film; return;
	// Haxorus comes out of its Ball, and goes back: 0 out, 1 in
	case 0x20E: case 0x20F: if (!bNow) { const FIntPoint T = FIntPoint(A[1], A[3]) - Zero; Game.Speaker->Play(SE_OUT); Game.Puff(Game.Base + FVector(T.X + 0.5f, T.Y + 0.5f, Game.Height(T) + 0.05f) * 100, 60); } return;
	case 0x210: case 0x211: if (!bNow) Pause(0.4f); return;
	case 0x148: if (!bNow) Game.Jolt = 1; return;
	case 0x22D: if (!bNow && A[0] == 628) Game.SoundLeft = Game.Speaker->Play(1780); return; // the DNA Splicers are brought out. shortcut: heard, not seen; when they have a picture
	case 0x240: Game.Speaker->Dim(FMath::Max(A[0], 1) / 127.f, A[1] * FRAME); return;
	case 0x241: Game.Speaker->Dim(1, A[0] * FRAME); return;
	// a model of the place taken hold of by its tile, its movement, and the wait for it. shortcut: a swing about its top, as the Tower's bell has; when others move in another way
	case 0x127: Var(A[0]) = Game.Hold(FIntPoint(A[2], A[1]) - Zero); return; // given as z, x, height
	case 0x129: Game.Swing = 0; return;
	case 0x12A: if (!bNow) Pause(3); return;
	case 0x128: return;
	case 0x19B: if (A[0] >= MEDAL_FX && A[0] < MEDAL_FX + 27) { if (!bNow) { Game.MedalUp = A[0] - MEDAL_FX + 1; Game.MedalSince = Game.GetWorld()->GetTimeSeconds(); } return; }
		if (const int Badge = A[0] >= 55 && A[0] < 63 ? A[0] - 55 : A[0] == 2 ? 0 : A[0] > 3 && A[0] < 11 ? A[0] - 3 : -1; !bNow && Badge >= 0) { Game.Staging = FStaging::Award(Game, Badge); Wait = EWait::Film; } return;
	// battles: a trainer and perhaps a second one; the player's partner and two trainers; a wild one
	case 663: if (A[2] && Game.Dex.Kinds.IsValidIndex(A[0]) && Game.Dex.Kinds[A[0]].Form) A[0] = Game.Dex.Kinds[A[0]].Form + A[2] - 1; [[fallthrough]]; // its species, level, form and ways
	case 0x86: case 0x85: case 0x174:
	{
		if (Op == 0x85) for (const int Black : { 339, 366 }) if (A[0] == Black + 1) A[0] = Black; // Boundless gave only Black 2's trainers new teams; White 2 fights the same ones
		const bool bCan = S.Party.ContainsByPredicate([](const FMon& M) { return M.Now > 0; }), bTrainer = Op == 0x85 || Op == 0x86, bPartner = Op == 0x86; const int First = A[bPartner], Then = !bTrainer ? 0 : bPartner ? A[2] : A[1] != A[0] ? A[1] : 0;
		if (!bCan || !(bTrainer ? Game.Dex.Shown(First) && (!Then || Game.Dex.Shown(Then)) && (!bPartner || (Game.Dex.Shown(A[0]) && Game.Dex.Faces.Contains(Game.Backs(A[0])))) : Game.Dex.Pictures.Contains(A[0]))) { Game.bWon = true; Game.bTook = false; UE_LOG(LogStory, Warning, TEXT("no pictures for the battle with %d"), First); Game.Say({ TEXT("(This battle is not made yet.\nIt counts as won.)") }); Wait = EWait::Message; return; }
		if (bTrainer) { Game.Foe = First; Game.Foe2 = Then; Game.Ally = bPartner ? A[0] : 0; } else { Game.Met = Game.Dex.Make(A[0], A[1], Game.Luck); Game.Met.bShiny = Game.Dex.Shines(Game.Luck); Game.bMet = true; }
		Game.Seek(); Wait = EWait::Battle; return; // shortcut: Trainer 384's triple and 385's rotation battle are fought as single ones, until Battle.cpp knows three at once
	}
	// Bianca's catching lesson, and the PC's boxes (0 deposit, 1 withdraw, 2 move; 3 items and 4 the Battle Box are not made)
	case 0x179: if (bNow) return; Game.Demonstrate(); Wait = EWait::Battle; return;
	case 0x14F:
		Var(A[0]) = 0; if (bNow) return;                          // 0: back to the PC's menu afterwards
		if (A[1] > 2) { Game.Say({ TEXT("(This is not made yet.)") }); Wait = EWait::Message; return; }
		Game.OpenBoxes(A[1]); Wait = EWait::Boxes; return;
	case 0x8D: case 0x177: Var(A[0]) = Game.bWon; return; // a wild one: also when it was caught or got away
	case 0x178: Var(A[0]) = !Game.bTook; return;           // 0: caught
	case 0x8C: case 0x176: Game.Wake(); return End();
	case 0x84: Var(A[0]) = Game.Who(Person) ? (Game.Who(Person)->Script - 3000) % 2000 : 0; return; // from 5000 on: the second person of a pair
	case 0x7F: Var(A[1]) = Game.Watchers.IsValidIndex(A[0]) && Game.Who(Game.Watchers[A[0]].Id) ? (Game.Who(Game.Watchers[A[0]].Id)->Script - 3000) % 2000 : 0; return; // those who have seen the player
	case 0x80: Game.EyeComes(A[0]); return;
	case 0x81: Wait = EWait::Walk; return;
	case 0x82: Var(A[1]) = Game.Watchers.IsValidIndex(A[0]) ? Game.Watchers[A[0]].Id : 0; return;
	case 0x83: Var(A[0]) = Game.EyeKind; return;
	case 0x252: Var(A[0]) = Game.Alongside(); return;
	case 0x87: if (const auto* T = Game.Dex.Speech.Find(A[0])) if (const FSaid* What = T->Find(A[1])) { Game.Say(*What); if (Game.Dex.Trainers.IsValidIndex(A[0])) Game.TalkName = Game.Dex.Trainers[A[0]].Name; Wait = EWait::Message; UE_LOG(LogStory, Display, TEXT("trainer %d says: %s"), A[0], *(*What)[0].Replace(TEXT("\n"), TEXT(" "))); } return;
	case 0x88: { const FFigure* F = Game.Who(Person); const int By = F ? F->Script - 3000 : 0; const bool bPair = By >= 2000 || (Game.Dex.Trainers.IsValidIndex(By) && Game.Dex.Trainers[By].bTwo); Var(A[0]) = !bPair ? 0 : By < 2000 ? 3 : 7; Var(A[1]) = !bPair ? 2 : By < 2000 ? 5 : 9; Var(A[2]) = !bPair ? 3 : By < 2000 ? 6 : 10; return; } // which of their messages: before, afterwards, with too few Pokemon
	case 0x8A: Var(A[1]) = Game.Dex.Trainers.IsValidIndex(A[0]) && Game.Dex.Trainers[A[0]].bTwo; return;
	case 0x92: Var(A[1]) = Game.Dex.Trainers.IsValidIndex(A[0]) ? Game.Dex.Trainers[A[0]].Act : 0; return;
	case 0x93: Var(A[1]) = Game.Dex.Trainers.IsValidIndex(A[0]) ? Game.Dex.Trainers[A[0]].Gift : 0; return;
	case 0xBB: Var(A[1]) = Game.Dex.Goods.IsValidIndex(A[0]) ? Game.Dex.Goods[A[0]].Pocket : 0; return;
	case 0x149: // a shop of the script's own: Boundless's stalls in Driftveil and at the Tournament (convert/story_shops.py)
	{
		Var(A[1]) = 0; if (bNow) return;
		FString Text; TSharedPtr<FJsonObject> All; const TArray<TSharedPtr<FJsonValue>>* Stock = nullptr;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("extracted/game/story_shops.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), All) || !All->TryGetArrayField(FString::FromInt(A[0]), Stock))
			{ UE_LOG(LogStory, Error, TEXT("no stock for shop %d: run convert/story_shops.py"), A[0]); return; }
		Game.OpenShop(0xFF, Person); Game.ShopStock.Reset(); for (const auto& V : *Stock) if (Game.ShopPrice(int(V->AsNumber())) > 0) Game.ShopStock.Add(int(V->AsNumber()));
		Wait = EWait::Shop; return;
	}
	// one of the party: asked for (was one chosen, and which), how fond it is of the player, one of a kind, and the type its Hidden Power would have
	case 0x107: Var(A[1]) = 0; if (bNow) return; Chosen = A[1]; Answer = A[2]; Game.Picking = 1; Game.Cursor = 0; Game.Turn(EScreen::Party); Wait = EWait::Member; return;
	// a trade with somebody in a house: 0 when it is the one they ask for. shortcut: those met so far (Traded), without the film; when others are met, they are added there
	case 0x1B5: { const auto* Two = Traded.Find(A[1]); Var(A[0]) = !(Two && S.Party.IsValidIndex(A[2]) && !S.Party[A[2]].IsEgg() && S.Party[A[2]].Index == Two->Key); return; }
	case 0x22F: Words.Add(A[0], Name(TEXT("species"), Traded[24].Key)); return; // the one that was given away; its nickname is not kept
	case 0x1B4: if (const auto* Two = Traded.Find(A[0]); Two && S.Party.IsValidIndex(A[1])) { S.Party[A[1]] = Game.Dex.Make(Two->Value, S.Party[A[1]].Level, Game.Luck); S.Own(Two->Value); Game.SoundLeft = Game.Speaker->Cry(Two->Value); Wait = EWait::Sound; } return;
	case 0xFC: Var(A[0]) = S.Party.IsValidIndex(A[1]) ? Game.Dex.Fond(S.Party[A[1]]) : 0; return;
	case 0xFD: if (S.Party.IsValidIndex(A[0])) { FMon& M = S.Party[A[0]]; M.Friend = FMath::Clamp(A[2] == 1 ? Game.Dex.Fond(M) + A[1] : A[2] == 2 ? Game.Dex.Fond(M) - A[1] : A[1], 0, 255); } return;
	case 0x118: { const int At = S.Party.IndexOfByPredicate([&](const FMon& M) { return !M.IsEgg() && M.Index == A[0]; }); Var(A[1]) = At != INDEX_NONE; Var(A[2]) = FMath::Max(At, 0); return; }
	case 0x223: Var(A[0]) = 17; if (S.Party.IsValidIndex(A[1])) { const int* I = S.Party[A[1]].IV; int Bits = 0, i = 0; for (int Stat : { HP, ATTACK, DEFENSE, SPEED, SPATTACK, SPDEFENSE }) Bits |= (I[Stat] & 1) << i++; Var(A[0]) = 1 + Bits * 15 / 63; } return;
	case 0x56: Words.Add(A[0], Game.Dex.Types.IsValidIndex(A[1]) ? Game.Dex.Types[A[1]] : FString()); return;
	case 0x95: S.Beaten.Add(A[0]); return;
	case 0x96: S.Beaten.Remove(A[0]); return;
	case 0x97: Var(A[1]) = S.Beaten.Contains(A[0]); return;
	case 0xC5: { static const FIntPoint Dir[] = { { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }; Game.MountSurf(0, Game.Hero.At + Dir[Game.Hero.Facing]); } return;
	case 0xC7: Game.PlayCutFx(); return;
	case 0x19C: Game.PlayCutIn(A[0]); return;
	case 0x17C: Game.PressSwitch(A[0]); return;
	case 0x28E: if (bNow) return; return Pause(Game.Gust(A[0])); // the wind of Mistralton Gym, and its propellers: Wind.cpp
	case 0x2BB: Game.Propellers(); return;
	case 0x2A4: Game.ResetHead(); return; // Opelucid Gym's dragons: Dragons.cpp
	case 0x2A5: if (bNow) return; return Pause(Game.RideHead(A[0]));
	case 0x2A6: Game.LightArrows(); return;
	case 0x2A7: if (bNow) return; return Pause(Game.LightGate(A[0]));
	case 0x2A8: case 0x2A9: return; // memory round a battle
	case 0x11E: Game.KeepVictors(A[0]); return;
	case 0x11F: { const TArray<FString> Won = Game.Victors(A[0]); for (int i = 0; i < Won.Num(); i++) Words.Add(i, Won[i]); Var(A[1]) = Won.Num(); return; }
	case 0x186: case 0x187: case 0x18C: case 0x18D: case 0x18E: if (bNow) return; return Pause(Game.RunLift(Op, A[0], C->Form.Len() > 1 ? A[1] : 0));
	case 0x13: Var(A[0]) |= A[1]; return;
	case 0xDA: Var(0x4031 + A[0]) = A[1] != 0; return;        // what has changed the map, seen when it is next come to
	// a sign or a door that is somewhere else now, or nowhere: which one, x, height, z
	case 0x1D7: if (Game.Signs.IsValidIndex(A[0])) Game.Signs[A[0]].At = FIntPoint(A[1], A[3]) - Zero; return;
	case 0x1D8: if (Game.Doors.IsValidIndex(A[0])) { Game.Doors[A[0]].X = A[1] - Zero.X; Game.Doors[A[0]].Z = A[3] - Zero.Y; } return;
	case 0xBF: return Move(A[0], A[1], A[2], A[3] & 3);
	case 0xDD: Var(A[1]) = A[0] ? S.Caught.Num() : S.Seen.Num(); return;
	case 0xDE: S.Seen.Add(A[0]); return;
	case 0x108: Var(A[0]) = S.Party.IsValidIndex(A[1]) ? S.Party[A[1]].Moves.Num() : 0; return;
	case 0x10A: Var(A[0]) = S.Party.IsValidIndex(A[1]) && S.Party[A[1]].Moves.IsValidIndex(A[2]) ? S.Party[A[1]].Moves[A[2]].Move : 0; return;
	case 0x115: Var(A[0]) = S.Party.IsValidIndex(A[2]) && S.Party[A[2]].Moves.ContainsByPredicate([&](const FSlot& Q) { return Q.Move == A[1]; }); return;
	// one with more told of it: species, form, level, ability; and N's own, whose level is told
	case 0x10E: case 0x2EA: { FMon M = Game.Dex.Make(A[1], Op == 0x10E ? A[3] : A[2], Game.Luck); if (Op == 0x10E && A[4] > 0) M.Ability = Game.Dex.Kinds[M.Index].Abilities[FMath::Clamp(A[4] - 1, 0, 2)]; S.Keep(Game.Dex, M); Var(A[0]) = 1; UE_LOG(LogStory, Display, TEXT("%s joins, level %d"), *Name(TEXT("species"), A[1]), M.Level); return; }
	case 602: case 604: case 605: case 607: Game.Perform(Op, A[0], A[1], A[2]); return;
	// Hidden Grottos: which one, and the way back out of it, are kept with the story's other numbers. shortcut: the one Bianca shows, with its first Pokemon; when the others are made
	case 719: { const int Area = Game.AreaOf(A[0]); const auto All = Game.Dwellers(Area, -1, -1); Var(A[3]) = All.Num() && Game.Counted(All, false) == All.Num(); return; } // is that Habitat List filled up? By seeing them all
	case 720: S.Flags.Add(HABITATS); return;
	case 741: S.Vars.Add(HOLLOW, A[0]); return;
	case 659: { const FIntPoint Out = Game.Hero.At + Zero; S.Vars.Add(HOLLOW + 1, Out.X); S.Vars.Add(HOLLOW + 2, Out.Y); S.Vars.Add(HOLLOW + 3, Game.Zone % BLOCK); return Move(518, 15, 26, 0); }
	case 662: return Move(S.Vars.FindRef(HOLLOW + 3), S.Vars.FindRef(HOLLOW + 1), S.Vars.FindRef(HOLLOW + 2), 1);
	case 661: S.Vars.Remove(HOLLOW); Game.Vanish(224); return;
	case 742: if (const FObj* In; Game.Tale->GetObjectField(TEXT("grottos"))->TryGetObjectField(FString::FromInt(S.Vars.FindRef(HOLLOW)), In)) { Game.Appear(224, 9100 + (*In)->GetIntegerField(TEXT("who")), { 15, 12 }, 1); if (FFigure* F = Game.Who(224)) F->Script = 1; } return;
	case 660:
		if (const FObj* In; Game.Tale->GetObjectField(TEXT("grottos"))->TryGetObjectField(FString::FromInt(S.Vars.FindRef(HOLLOW)), In))
			Var(A[1]) = A[0] == 0 ? (*In)->GetIntegerField(TEXT("who")) : A[0] == 1 ? FMath::RandRange((*In)->GetIntegerField(TEXT("low")), (*In)->GetIntegerField(TEXT("high"))) : A[0] == 3 ? FMath::RandHelper(100) < (*In)->GetIntegerField(TEXT("female")) : 0;
		return;
	// Join Avenue: what its manager likes to say (2: as a greeting, 3: when moved), and the words for it in the text. shortcut: some of the ROM's words, and by the player's own name; when the avenue has its shops
	case 1023: if (const TArray<TSharedPtr<FJsonValue>>* All = nullptr; !bNow && Game.Tale->GetObjectField(TEXT("phrases"))->TryGetArrayField(FString::FromInt(A[0]), All)) { TArray<FString> What; TArray<int> Which; for (const auto& V : *All) { Which.Add(What.Num()); What.Add(V->AsString()); } Game.Ask(What, Which, 0, 0); Answer = 0x8F00 + A[0]; Wait = EWait::Choice; } return;
	case 1007: if (A[0] == 4) Words.Add(A[3], S.Name); else if (A[0] == 19 || A[0] == 20) Words.Add(A[3], Game.Tale->GetObjectField(TEXT("phrases"))->GetArrayField(FString::FromInt(A[0] - 17))[Var(0x8F00 + A[0] - 17)]->AsString()); return;
	default: if (Medal(Op, A) || DayCare(Op, A)) return; if (Op >= 2000 && Op < 3000) return Cup(Op - 1000, A); if (!Game.Skipped.Contains(Op)) { Game.Skipped.Add(Op); UE_LOG(LogStory, Display, TEXT("left out: %s"), *C->Name); }
	}
}
