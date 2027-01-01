#include "RemasterGame.h"
#include "BattleFieldFx.h"
#include "Engine/Canvas.h"

namespace
{
enum class ELook : uint8
{
	None, Tackle, Scratch, Pound, Dash, Bite, Water, Shell, Ember, FireRush, Whip, Twister, Drain, Growl, Leer, Tail, Sand,
	Work, Shock, Static, Gust, Wing, Needle, Thread, BugBite, Rock, Tremor, Quake, Mind, Guard, Sonic, Kick, Chop,
	Beam, Missile, Fall, Rise, Wave, Slash, Fist, Powder, Aura, Stat,
	// Expanded distinct looks for top-met story moves & clean type/shape fallbacks
	Peck, Claw, Slap, Mud, Roll, Bubble, Sludge, Smoke, Ghost, Wisp, EyeLook, Charm, BellSound, Focus, Shield, BugSwarm, Star, Crush, LeafCut, Ice, TailSlam, Hazard,
	Count
};

ELook LookOf(int Number, const FMove& M)
{
	switch (Number)
	{
	case 1: return ELook::Pound;
	case 2: return ELook::Chop;
	case 10: return ELook::Scratch;
	case 16: return ELook::Gust;
	case 17: return ELook::Wing;
	case 22: return ELook::Whip;
	case 28: return ELook::Sand;
	case 31: return ELook::Peck;       // Fury Attack
	case 33: return ELook::Tackle;
	case 34: case 36: case 29: case 175: return ELook::Crush; // Body Slam, Take Down, Headbutt, Flail
	case 39: return ELook::Tail;
	case 40: return ELook::Needle;
	case 43: return ELook::Leer;
	case 44: case 158: case 242: return ELook::Bite; // Bite, Hyper Fang, Crunch
	case 45: return ELook::Growl;
	case 48: return ELook::Sonic;
	case 50: case 316: return ELook::EyeLook;        // Disable, Odor Sleuth
	case 52: return ELook::Ember;
	case 55: case 240: case 346: case 487: case 392: case 352: return ELook::Water; // Water Gun, Rain Dance, Water Sport, Soak, Aqua Ring, Water Pulse
	case 61: case 145: return ELook::Bubble;         // BubbleBeam, Bubble
	case 64: return ELook::Peck;
	case 67: return ELook::Kick;
	case 71: return ELook::Drain;
	case 74: case 116: case 268: case 99: return ELook::Focus; // Growth, Focus Energy, Charge, Rage
	case 75: return ELook::LeafCut;                  // Razor Leaf
	case 81: return ELook::Thread;
	case 84: return ELook::Shock;
	case 86: case 209: case 609: return ELook::Static; // Thunder Wave, Spark, Nuzzle
	case 88: return ELook::Rock;
	case 89: return ELook::Quake;
	case 93: return ELook::Mind;
	case 98: case 228: case 425: return ELook::Dash; // Quick Attack, Pursuit, Shadow Sneak
	case 101: case 122: case 174: case 310: case 109: return ELook::Ghost; // Night Shade, Lick, Curse, Astonish, Confuse Ray
	case 103: case 312: case 215: return ELook::BellSound; // Screech, Aromatherapy, Heal Bell
	case 106: case 182: case 334: return ELook::Shield;    // Harden, Protect, Iron Defense
	case 108: return ELook::Smoke;                         // SmokeScreen
	case 111: return ELook::Guard;
	case 124: case 139: case 491: case 51: case 123: return ELook::Sludge; // Sludge, Poison Gas, Acid Spray, Acid, Smog
	case 129: case 584: return ELook::Star;                // Swift, Fairy Wind
	case 154: case 232: return ELook::Claw;                // Fury Swipes, Metal Claw
	case 185: case 372: case 681: case 251: return ELook::Crush; // Faint Attack, Assurance, Power Trip, Beat Up
	case 189: case 300: return ELook::Mud;                 // Mud-Slap, Mud Sport
	case 191: case 390: case 446: return ELook::Hazard;    // Spikes, Toxic Spikes, Stealth Rock
	case 205: return ELook::Roll;                          // Rollout
	case 210: case 314: return ELook::Claw;                // Fury Cutter, Air Cutter
	case 222: return ELook::Tremor;
	case 249: return ELook::Crush;                         // Rock Smash
	case 252: case 3: return ELook::Slap;                  // Fake Out, DoubleSlap
	case 261: return ELook::Wisp;                          // Will-O-Wisp
	case 270: case 589: case 608: return ELook::Charm;     // Helping Hand, Play Nice, Baby-Doll Eyes
	case 275: return ELook::LeafCut;                       // Ingrain
	case 342: case 401: return ELook::TailSlam;            // Poison Tail, Aqua Tail
	case 406: return ELook::Wave;                          // Dragon Pulse
	case 450: return ELook::BugBite;
	case 488: return ELook::FireRush;
	case 522: return ELook::BugSwarm;                      // Struggle Bug
	case 526: return ELook::Work;
	case 534: return ELook::Shell;
	case 536: return ELook::Twister;
	}
	const auto Named = [&](const TCHAR* Word) { return M.Name.Contains(Word); };
	if (!M.Category)
	{
		if (Named(TEXT("Powder")) || Named(TEXT("Spore"))) return ELook::Powder;
		if (Named(TEXT("Smoke")) || Named(TEXT("Haze")) || Named(TEXT("Mist"))) return ELook::Smoke;
		if (Named(TEXT("Shield")) || Named(TEXT("Protect")) || Named(TEXT("Guard")) || Named(TEXT("Barrier")) || Named(TEXT("Defense"))) return ELook::Shield;
		if (Named(TEXT("Dance")) || Named(TEXT("Focus")) || Named(TEXT("Calm")) || Named(TEXT("Bulk")) || Named(TEXT("Work")) || Named(TEXT("Hone"))) return ELook::Focus;
		if (Named(TEXT("Kiss")) || Named(TEXT("Charm")) || Named(TEXT("Attract")) || Named(TEXT("Heart")) || Named(TEXT("Heal"))) return ELook::Charm;
		if (Named(TEXT("Eye")) || Named(TEXT("Look")) || Named(TEXT("Glare"))) return ELook::EyeLook;
		if (M.Flags & 256) return ELook::BellSound;
		if (M.Type == 3) return ELook::Sludge;
		if (M.Type == 7) return ELook::Ghost;
		if (M.Type == 9) return ELook::Wisp;
		if (M.Type == 10) return ELook::Water;
		if (M.Type == 11) return ELook::LeafCut;
		if (M.Type == 12) return ELook::Static;
		return M.Changes.IsEmpty() ? ELook::Aura : ELook::Stat;
	}
	if (M.Drain > 0) return ELook::Drain;
	if (Named(TEXT("Fang")) || Named(TEXT("Bite")) || Named(TEXT("Crunch")) || Named(TEXT("Jaw"))) return ELook::Bite;
	if (Named(TEXT("Punch")) || Named(TEXT("Hammer")) || Named(TEXT("Fist"))) return ELook::Fist;
	if (Named(TEXT("Kick")) || Named(TEXT("Stomp"))) return ELook::Kick;
	if (Named(TEXT("Slap")) || Named(TEXT("Palm"))) return ELook::Slap;
	if (Named(TEXT("Claw")) || Named(TEXT("Slash")) || Named(TEXT("Cutter")) || Named(TEXT("Razor")) || Named(TEXT("Scissor"))) return ELook::Claw;
	if (Named(TEXT("Tail"))) return ELook::TailSlam;
	if (Named(TEXT("Peck")) || Named(TEXT("Horn")) || Named(TEXT("Drill")) || Named(TEXT("Jab"))) return ELook::Peck;
	if (Named(TEXT("Mud"))) return ELook::Mud;
	if (Named(TEXT("Bubble"))) return ELook::Bubble;
	if (Named(TEXT("Roll")) || Named(TEXT("Wheel")) || Named(TEXT("Spin"))) return ELook::Roll;
	if (M.Flags & 256 || Named(TEXT("Pulse")) || Named(TEXT("Wave"))) return ELook::Wave;
	if (Named(TEXT("Beam")) || Named(TEXT("Cannon")) || Named(TEXT("Laser"))) return ELook::Beam;
	if (Named(TEXT("Meteor")) || Named(TEXT("Blizzard")) || Named(TEXT("Thunder")) || Named(TEXT("Drop"))) return ELook::Fall;
	if (M.Category == 1 && (M.Flags & 1))
	{
		if (Named(TEXT("Rush")) || Named(TEXT("Charge")) || Named(TEXT("Dash")) || Named(TEXT("Blitz")) || Named(TEXT("Jet"))) return ELook::Dash;
		switch (M.Type)
		{
		case 1: return ELook::Fist;
		case 2: return ELook::Wing;
		case 3: return ELook::Sludge;
		case 6: return ELook::BugSwarm;
		case 7: return ELook::Ghost;
		case 9: return ELook::FireRush;
		case 10: return ELook::Water;
		case 11: return ELook::LeafCut;
		case 12: return ELook::Static;
		case 14: return ELook::Ice;
		case 17: return ELook::Star;
		default: return ELook::Crush;
		}
	}
	switch (M.Type)
	{
	case 2: return ELook::Gust;
	case 3: return ELook::Sludge;
	case 4: return ELook::Rise;
	case 5: return ELook::Rock;
	case 6: return ELook::BugSwarm;
	case 7: return ELook::Ghost;
	case 8: return ELook::Shield;
	case 9: return ELook::Ember;
	case 10: return ELook::Water;
	case 11: return ELook::LeafCut;
	case 12: return ELook::Shock;
	case 13: return ELook::Mind;
	case 14: return ELook::Ice;
	case 17: return ELook::Star;
	default: return M.Category == 1 ? ELook::Crush : ELook::Beam;
	}
}

bool Lunges(ELook Look, const FMove& M)
{
	switch (Look)
	{
	case ELook::Tackle: case ELook::Scratch: case ELook::Pound: case ELook::Dash: case ELook::Bite:
	case ELook::Shell: case ELook::FireRush: case ELook::Wing: case ELook::BugBite: case ELook::Kick:
	case ELook::Chop: case ELook::Peck: case ELook::Crush: case ELook::Roll: case ELook::TailSlam:
	case ELook::Slap: return true;
	case ELook::Slash: case ELook::Fist: case ELook::Claw: return (M.Flags & 1) != 0;
	default: return false;
	}
}

float Unit(float T) { return FMath::Clamp(T, 0.f, 1.f); }
float Bell(float T) { return FMath::Sin(PI * Unit(T)); }

struct FInk { FLinearColor Edge, Main, Light; };
FInk Pigment(ELook Look, int Type)
{
	const TCHAR* Colours[] = { TEXT("BFA77D"), TEXT("BD735C"), TEXT("A7B8C9"), TEXT("AC74AD"), TEXT("B39264"), TEXT("A1907A"),
		TEXT("A2B467"), TEXT("AC8AB8"), TEXT("9EAEB7"), TEXT("D87548"), TEXT("5FAACA"), TEXT("77AD66"),
		TEXT("C9AA53"), TEXT("BC84AC"), TEXT("8BB8CE"), TEXT("9889C2"), TEXT("A68E87"), TEXT("CAA2B8") };
	const TCHAR* Hex = Colours[FMath::Clamp(Type, 0, int(UE_ARRAY_COUNT(Colours)) - 1)];
	switch (Look)
	{
	case ELook::Tackle: case ELook::Crush: Hex = TEXT("D9954D"); break;
	case ELook::Growl: case ELook::Work: case ELook::Focus: Hex = TEXT("CB8C54"); break;
	case ELook::Leer: case ELook::EyeLook: Hex = TEXT("C97862"); break;
	case ELook::Guard: case ELook::Thread: case ELook::Shield: Hex = TEXT("AAB8AD"); break;
	case ELook::Sonic: case ELook::BellSound: Hex = TEXT("9E9FC5"); break;
	case ELook::Mud: Hex = TEXT("8F6A44"); break;
	case ELook::Sludge: Hex = TEXT("9C52B5"); break;
	case ELook::Wisp: Hex = TEXT("5EA8E0"); break;
	case ELook::Smoke: Hex = TEXT("8C909A"); break;
	case ELook::Beam: if (!Type) Hex = TEXT("F0A03C"); break;
	case ELook::Fall: case ELook::Shock: case ELook::Static: if (Type == 12) Hex = TEXT("F2C62E"); break;
	default: break;
	}
	const FLinearColor Ink(FColor::FromHex(Hex));
	return { FLinearColor(Ink.R * 0.27f, Ink.G * 0.27f, Ink.B * 0.27f), Ink, FMath::Lerp(Ink, FLinearColor(FColor::FromHex(TEXT("DFD6AF"))), 0.42f) };
}

float Heft(const FMove* M) { return M && M->Power > 1 ? FMath::Clamp(M->Power / 90.f, 0.7f, 1.4f) : 0.8f; } // how heavy a move looks
float Bulk(const ARemasterGame& G, int Who) { return FMath::Clamp(G.Tall(Who) / 135, 1.25f, 2.6f); } // effects grow with who they touch

const char* Flame[] = {"  1    ", "  12 1 ", "  12221", " 122321", "1223331", "1233221", " 12221 ", "  111  "};
const char* Leaf[] = {"    11", "  1221", " 12321", "12321 ", "1221  ", "11    "};
const char* Stone[] = {"  111 ", " 13221", "133221", "122211", " 1111 "};
const char* Drop[] = {"  1  ", " 121 ", " 1321", "13221", " 121 ", "  1  "};
const char* Fang[] = {" 111 ", "13321", "1321 ", " 21  ", " 1   "};
const char* Shell[] = {"   11  ", "  1221 ", " 123321", "1323211", "1232211", "122111 ", " 11    "};
}

bool ARemasterGame::CheckMoveShows() const
{
	int Wrong = 0;
	TSet<ELook> Looks;
	for (int Number = 0; Number < Dex.Moves.Num(); ++Number)
	{
		const ELook Look = LookOf(Number, Dex.Moves[Number]);
		Wrong += Look <= ELook::None || Look >= ELook::Count;
		Looks.Add(Look);
	}
	const TPair<int, ELook> Examples[] = {
		{33, ELook::Tackle}, {55, ELook::Water}, {86, ELook::Static}, {88, ELook::Rock}, {89, ELook::Quake}, {534, ELook::Shell}, {536, ELook::Twister},
		{189, ELook::Mud}, {64, ELook::Peck}, {205, ELook::Roll}, {209, ELook::Static}, {609, ELook::Static}, {124, ELook::Sludge}, {139, ELook::Sludge},
		{108, ELook::Smoke}, {61, ELook::Bubble}, {242, ELook::Bite}, {310, ELook::Ghost}, {154, ELook::Claw}, {116, ELook::Focus}, {106, ELook::Shield},
		{261, ELook::Wisp}, {608, ELook::Charm}, {522, ELook::BugSwarm}, {129, ELook::Star}, {75, ELook::LeafCut}, {252, ELook::Slap}, {50, ELook::EyeLook}
	};
	for (const auto& Example : Examples)
		Wrong += !Dex.Moves.IsValidIndex(Example.Key) || LookOf(Example.Key, Dex.Moves[Example.Key]) != Example.Value;
	UE_LOG(LogTemp, Display, TEXT("Move shows: %d numbers, %d effects, %d wrong"), Dex.Moves.Num(), Looks.Num(), Wrong);
	return Wrong == 0;
}

void ARemasterGame::StartMoveShow(const FShow& S)
{
	if (!Options.bScenes) { MoveShow = {}; Beat = 0.3f; return; }
	const FMove& M = Dex.Moves[S.Move];
	const ELook Look = LookOf(S.Move, M);
	const bool bLunge = Lunges(Look, M);
	const float Sound = Speaker->Move(S.Move);
	Beat = !M.Category ? 0.46f : bLunge ? 0.30f : M.Category == 2 ? 0.56f : 0.48f;
	Beat += FMath::Clamp((Sound - Beat) * 0.18f, 0.f, 0.10f);
	int Whom = S.Who ^ 1; bool bDodged = false; for (int i = Showing; i < Fight->Shows.Num() && Fight->Shows[i].What != EShow::Act; i++) if (const FShow& Then = Fight->Shows[i]; (Then.What == EShow::Hit || Then.What == EShow::Dodge) && Then.Who != S.Who) { Whom = Then.Who; bDodged = Then.What == EShow::Dodge; break; }
	MoveShow = { S.Move, S.Who, Clock, Beat, Whom }; Fighters[S.Who].Whom = Whom;
	FFighter& F = Fighters[S.Who]; F.Act = 1; F.Category = M.Category;
	if (bLunge) { F.LungeTo = 1; F.Stayed = Look == ELook::Dash || Look == ELook::Roll ? 0.2f : 0; }
	ShotAt = M.OnSelf() || Look == ELook::Tail || Look == ELook::Focus || Look == ELook::Shield ? S.Who : bLunge ? Whom : -1;
	ShotLeft = Beat + (M.Category ? 0.55f : 0.26f);
	if (Look == ELook::Quake || Look == ELook::Tremor) Jolt = 0.8f;
	if (bDodged) { Beat -= 0.16f; ShotAt = -1; } // it leaps before the move arrives, with both in the picture
}

void ARemasterGame::HitMoveShow(const FShow& S)
{
	if (!Options.bScenes) { MoveHit = {}; Beat = 0.35f; return; }
	const FShow* Before = Showing >= 2 ? &Fight->Shows[Showing - 2] : nullptr;
	const bool bSelfHit = Before && Before->What == EShow::Say && Before->Pages == Dex.Said[TEXT("selfhit")];
	const int Number = !bSelfHit && MoveShow.Number > 0 && MoveShow.Who != S.Who ? MoveShow.Number : INDEX_NONE;
	const bool bQuake = Number == 89 || Number == 222;
	MoveHit = { Number, S.Who, Clock, bQuake ? 0.48f : 0.32f, Number > 0 ? MoveShow.Who : S.Who ^ 1 };
	const FMove* M = Dex.Moves.IsValidIndex(Number) ? &Dex.Moves[Number] : nullptr; const float Weight = Heft(M);
	Jolt = FMath::Clamp((bQuake || S.A > 16 ? 1.f : 0.60f) * Weight, 0.5f, 1.25f);
	const float High = Tall(S.Who); const FInk Ink = Pigment(M ? LookOf(Number, *M) : ELook::Pound, M ? M->Type : 0);
	Scatter(Spot(S.Who, FMath::Min(High / 2, 240.f)), Ink.Main, 14 * Weight, 210 * Bulk(*this, S.Who), 420);
	if (Weight >= 1) { Scatter(Spot(S.Who, 20), Ink.Light, 10, 260, 380); Puff(Spot(S.Who, 8), 60 * Bulk(*this, S.Who)); }
	ShotAt = S.Who; ShotLeft = FMath::Max(ShotLeft, 0.55f);
	Beat = FMath::Max(0.35f, MoveHit.Long);
}

bool FBattleFieldFx::MoveLight(const ARemasterGame& G, FVector& At, FLinearColor& Ink, float& Power)
{
	const auto Lit = [&](const ARemasterGame::FMoveCue& Cue, bool bHit)
	{
		const float T = Cue.Long > 0 ? (G.Clock - Cue.At) / Cue.Long : 1; if (T < 0 || T >= 1 || !G.Dex.Moves.IsValidIndex(Cue.Number)) return false;
		const FMove& M = G.Dex.Moves[Cue.Number]; const ELook Look = LookOf(Cue.Number, M); if (!bHit && (!M.Category || Lunges(Look, M))) return false;
		const FVector To = G.Spot(bHit ? Cue.Who : Cue.Whom, 120), From = G.Spot(Cue.Who, 120);
		At = (bHit ? To : FMath::Lerp(From, To, Unit(T * 1.6f))) + FVector(0, 170, 0);
		Ink = Pigment(Look, M.Type).Main; Power = Heft(&M) * (bHit ? FMath::Square(1 - T) : 0.45f * Bell(T)); return true;
	};
	return Lit(G.MoveHit, true) || Lit(G.MoveShow, false);
}

void ARemasterHUD::DrawMoveShow(const ARemasterGame& G)
{ const TGuardValue<bool> AsIs(bPlain, true);
	const auto Draw = [&](const ARemasterGame::FMoveCue& Cue, bool bHit)
	{
		if (Cue.Long <= 0 || G.Clock >= Cue.At + Cue.Long) return;
		const FMove* M = G.Dex.Moves.IsValidIndex(Cue.Number) ? &G.Dex.Moves[Cue.Number] : nullptr;
		const ELook Look = M ? LookOf(Cue.Number, *M) : ELook::Pound;
		const int From = bHit ? Cue.Whom : Cue.Who, To = bHit ? Cue.Who : Cue.Whom; const bool bIts = From & 1;
		const float T = Unit((G.Clock - Cue.At) / Cue.Long), Alpha = bHit ? Unit((1 - T) * 3) : Unit((1 - T) * 5);
		const FInk Ink = Pigment(Look, M ? M->Type : 0);
		const auto Place = [&](int Who)
		{
			const auto* Pics = G.Dex.Pictures.Find(G.Fighters[Who].Seen());
			return G.Spot(Who, Pics && Pics->IsValidIndex(~Who & 1) ? FMath::Clamp(G.Tall(Who) / 2, 44.f, 230.f) : 85);
		};
		const FVector A = Place(From), B = Place(To);
		const float Own = Bulk(G, From), Its = Bulk(G, To), Weight = Heft(M);
		const auto Big = [&](const FVector& P) { return FMath::Abs(B.Y - A.Y) < 200 ? Its : FMath::Lerp(Own, Its, Unit((P.Y - A.Y) / (B.Y - A.Y))); };
		const auto At = [&](double X, double Z) { return B + Its * FVector(X, 0, Z); };
		const auto Flow = [&](float Progress, double X, double Z) { return FMath::Lerp(A, B, Unit(Progress)) + FMath::Lerp(Own, Its, Unit(Progress)) * FVector(X, 0, Z); };
		const double Side = bIts ? -1 : 1;
		const auto Pixel = [&](const FVector& P)
		{
			return FMath::Clamp(FMath::RoundToInt(FMath::Abs(Project(P + FVector(0, 0, 50)).Y - Project(P).Y) / 10), 1, 16);
		};
		const auto Rect = [&](const FVector2D& P, int Step, int W, int H, FLinearColor Colour)
		{
			Colour.A = Alpha;
			DrawRect(Colour, FMath::GridSnap(P.X - W * Step * 0.5, double(Step)), FMath::GridSnap(P.Y - H * Step * 0.5, double(Step)), W * Step, H * Step);
		};
		const auto Dot = [&](const FVector& P, int Size, FLinearColor Colour)
		{
			const FVector Q = Project(P);
			const int N = FMath::RoundToInt(Size * Big(P)); if (Q.Z > 0) Rect(FVector2D(Q), Pixel(P), N, N, Colour);
		};
		const auto Rom = [&](const FVector& P, ERomFx Slot, float Scale, FLinearColor Tint = FLinearColor(0.92f, 0.92f, 0.92f), bool bFlip = false)
		{
			const FVector Q = Project(P); if (Q.Z <= 0) return;
			Tint.A *= Alpha;
			FBattleFieldFx::StampRomFx(*this, Slot, Q.X, Q.Y, FMath::Max(1, FMath::RoundToInt(Pixel(P) * 11.f * Scale * Big(P) / 16)) * 16, Tint, bFlip); // whole steps of its own pixels
		};
		const auto Stamp = [&](const FVector& P, TArrayView<const char* const> Rows, int Size, bool bFlip = false, bool bInvert = false)
		{
			const FVector Q = Project(P); if (Q.Z <= 0) return;
			const int Step = FMath::RoundToInt(Pixel(P) * Size * Big(P)), W = FCStringAnsi::Strlen(Rows[0]), H = Rows.Num();
			const FLinearColor Shades[] = { Ink.Edge, Ink.Main, Ink.Light };
			for (int Y = 0; Y < H; ++Y)
				for (int X = 0; X < W; ++X)
					if (Rows[Y][X] != ' ')
						Rect(FVector2D(Q) + FVector2D((bFlip ? -1 : 1) * (X - W / 2) * Step, (bInvert ? -1 : 1) * (Y - H / 2) * Step),
							Step, 1, 1, Shades[Rows[Y][X] - '1']);
		};
		const auto Line = [&](const FVector& P, const FVector& End, int Thick, FLinearColor Colour)
		{
			const FVector U = Project(P), V = Project(End); if (U.Z <= 0 || V.Z <= 0) return;
			const FVector2D Vec = FVector2D(V - U);
			Thick = FMath::Max(1, FMath::RoundToInt(Thick * Big((P + End) * 0.5)));
			const int Step = Pixel((P + End) * 0.5), Count = FMath::Clamp(FMath::CeilToInt(Vec.GetAbsMax() / (Step * FMath::Max(1, Thick / 3))), 1, 220);
			for (int I = 0; I <= Count; ++I) Rect(FVector2D(U) + Vec * I / Count, Step, Thick, Thick, Colour);
		};
		const auto Ring = [&](const FVector& P, double Width, double Height, int Thick, FLinearColor Colour)
		{
			Width *= Big(P); Height *= Big(P);
			FVector Prev = P + FVector(Width, 0, 0);
			for (int I = 1; I <= 16; ++I)
			{
				const double Angle = I * 2 * PI / 16;
				const FVector Next = P + FVector(FMath::Cos(Angle) * Width, 0, FMath::Sin(Angle) * Height);
				Line(Prev, Next, Thick, Colour); Prev = Next;
			}
		};
		const auto Ripples = [&](int Count, double Wide, double Tall)
		{
			for (int I = 0; I < Count; ++I)
			{
				const float U = T * 1.32f - I * 0.16f; if (U <= 0 || U >= 1) continue;
				Ring(Flow(U, 0, 0), 10 + Wide * U, 14 + Tall * U, I == 0 ? 2 : 1, I % 2 ? Ink.Main : Ink.Light);
			}
		};
		const auto Chips = [&](int Count, double Wide, double High)
		{
			Count *= 2;
			for (int I = 0; I < Count; ++I)
			{
				const double Angle = I * 2.39996;
				Dot(At(FMath::Cos(Angle) * Wide * (0.25 + T), FMath::Sin(Angle) * High * (0.3 + T) - T * T * 25),
					1 + (I % 3 == 0), I % 3 == 0 ? Ink.Light : Ink.Main);
			}
		};
		const auto Slash = [&](double X, double Z, double Dx, double Dz, int Width)
		{
			const float Cut = Unit(T * 4); // a bowed cut, thick in its middle, drawn in one sweep
			for (int Layer = 0; Layer < 3; ++Layer)
				for (int I = 0; I < 12 * Cut; ++I)
				{
					const auto On = [&](float U) { return At(X + Dx * U + Dz * 0.16 * Bell(U), Z + Dz * U - Dx * 0.16 * Bell(U)); };
					const float Full = (Width + 1) * Bell((I + 0.5f) / 12) * (1 - 0.32f * Layer);
					if (Full >= 0.5f) Line(On(I / 12.f), On((I + 1) / 12.f), FMath::CeilToInt(Full), Layer == 0 ? Ink.Edge : Layer == 1 ? Ink.Main : Ink.Light);
				}
		};
		const auto Bolt = [&](const FVector& P, const FVector& End, int Seed, float Height)
		{
			const FVector Way = End - P; const bool bSteep = FMath::Abs(Way.Z) > FMath::Abs(Way.X) + FMath::Abs(Way.Y); // it zigzags across its way
			const auto Off = [&](double Much) { return bSteep ? FVector(Much, 0, 0) : FVector(0, 0, Much); };
			for (int Layer = 0; Layer < 3; ++Layer)
			{
				FVector Prev = P;
				for (int I = 1; I <= 8; ++I)
				{
					const FVector Next = FMath::Lerp(P, End, I / 8.0) + Off(I == 8 ? 0 : FMath::Sin(I * 8.34 + Seed) * Height * Big(End));
					Line(Prev, Next, Way.SizeSquared() > 400 * 400 ? 5 - Layer * 2 : 3 - Layer, Layer == 0 ? Ink.Edge : Layer == 1 ? Ink.Main : Ink.Light);
					if (I % 3 == 2) Line(Next, Next + Way * 0.09 + Off(FMath::Sin(I * 5.1 + Seed) * Height * 2.2), Layer == 0 ? 3 : 1, Layer == 0 ? Ink.Edge : Ink.Main); // a branch
					Prev = Next;
				}
			}
		};
		const auto Falling = [&](const FVector& P, int Size)
		{
			switch (M ? M->Type : 0)
			{
			case 9: case 15: case 16: // a burning rock with its tail
				for (int J = 4; J > 0; --J) Rom(P + FVector(26, 0, 52) * J * 0.55 * Its, ERomFx((J + int(T * 20)) % 3), Size * (0.85f - J * 0.11f));
				Rom(P, ERomFx::Fireball, Size * 0.95f); break;
			case 10: Stamp(P, Drop, Size); break;
			case 14: Rom(P, ERomFx::Icicle, Size * 1.1f, FLinearColor(0.72f, 0.92f, 1.f)); break;
			case 12: Rom(P, ERomFx(int(ERomFx::Bolt0) + (int(T * 14) + Size) % 2), Size * 1.2f, FLinearColor(1.f, 0.88f, 0.34f)); break;
			default: Rom(P, ERomFx::SharpRock, Size * 1.0f); break;
			}
		};
		const auto Stream = [&](TFunctionRef<void(const FVector&, float, int)> Each, double Loose, int Count) // fills the whole way, wider towards the target, and stays a moment
		{
			const float Front = T * 2.6f, Back = (T - 0.62f) * 2.7f;
			for (int J = 0; J < Count; ++J)
			{
				const int I = bIts ? J : Count - 1 - J; const float U = 0.10f + 0.90f * I / (Count - 1); if (U > Front || U < Back) continue; // the far ones first
				const double Spread = Loose * (0.35 + 0.65 * U) * Weight, Turn = I * 2.4 - T * 26;
				Each(Flow(U, FMath::Sin(Turn) * Spread, FMath::Cos(Turn * 1.3) * Spread * 0.6), U, I);
			}
		};
		const auto Shaft = [&](float Thick, FLinearColor Edge, FLinearColor Main, FLinearColor Light)
		{
			const float Front = Unit(T * 2.6f), Back = Unit((T - 0.66f) * 3); constexpr int Parts = 16;
			for (int Layer = 0; Layer < 3; ++Layer)
				for (int I = 0; I < Parts; ++I)
				{
					const float U = 0.13f + 0.87f * I / Parts, V = 0.13f + 0.87f * (I + 1) / Parts; if (V <= Back || U >= Front) continue;
					const float Full = Thick * Weight * FMath::Min(1.f, 0.28f + I * 0.13f) * (1 - 0.31f * Layer) * (0.92f + 0.12f * FMath::Sin(I * 2.1f - T * 45));
					Line(Flow(FMath::Max(U, Back), 0, 0), Flow(FMath::Min(V, Front), 0, 0), FMath::Max(1, FMath::RoundToInt(Full)), Layer == 0 ? Edge : Layer == 1 ? Main : Light);
				}
		};
		const auto Edges = [&]() // wedges from the picture's rim towards the blow
		{
			if (Weight < 0.95f || T > 0.55f) return;
			const FVector Q = Project(B); const float W = Canvas->SizeX, H = Canvas->SizeY; const int Step = FMath::Max(2, FMath::RoundToInt(H / 180));
			for (int I = 0; I < 22; ++I)
			{
				const float Angle = (I + 0.5f * FMath::Sin(I * 7.3f)) * 2 * PI / 22; FVector2D Way(FMath::Cos(Angle), FMath::Sin(Angle));
				const FVector2D Rim(W / 2 + Way.X * W * 0.72f, H / 2 + Way.Y * H * 0.72f), P(FMath::Clamp(Rim.X, 0., double(W)), FMath::Clamp(Rim.Y, 0., double(H)));
				Way = (FVector2D(Q) - P).GetSafeNormal(); const int Long = (9 + I * 5 % 8) * (1 - T);
				for (int J = 0; J < Long; ++J) { const int Thick = FMath::Max(1, 4 - J * 4 / Long); FLinearColor Colour = I % 2 ? Ink.Main : Ink.Light; Rect(P + Way * J * Step * 2, Step, Thick, Thick, Colour); }
			}
		};
		const auto Upheaval = [&](float Phase) // the ground between the two breaks open
		{
			const FVector Near = G.Spot(From, 4), Off = G.Spot(To, 4);
			for (int I = 0; I < 26; ++I)
			{
				const int Row = bIts ? I : 25 - I; const float U = Row / 25.f, Up = Bell(Unit(Phase * 1.9f - U * 0.7f)); if (Up < 0.05f || (bHit && U < 0.4f)) continue; // the blow is seen from close by: none before the lens
				const FVector Base = FMath::Lerp(Near, Off, double(U)) + FVector(FMath::Sin(I * 4.7) * (190 + 130 * U), 0, 0);
				Rom(Base + FVector(0, 0, 8), ERomFx::Smoke, 0.9f, FLinearColor(0.52f, 0.40f, 0.27f, 0.8f));
				Rom(Base + FVector(0, 0, Up * (70 + I % 4 * 38)), I % 3 ? ERomFx::SharpRock : ERomFx::Stone, 0.65f + I % 3 * 0.25f, FLinearColor(0.80f, 0.64f, 0.46f), I % 2 != 0);
			}
		};
		const auto Ground = [&](double Wide, int Count, float Phase)
		{
			Wide *= FMath::Sqrt(Its);
			const FVector Floor = G.Spot(To, 8);
			for (int I = 0; I < Count; ++I)
			{
				const double Angle = I * 2.39996, Radius = Wide * (0.35 + (I % 4) * 0.23);
				const FVector Base = Floor + FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 0);
				const float Up = Bell(Unit(Phase * 1.32f - (I % 4) * 0.105f)) * (75 + (I % 4) * 30) * FMath::Sqrt(Its);
				if (Up < 8) continue;
				const FVector Peak = Base + FVector(FMath::Cos(Angle) * 16, 0, Up);
				for (int Step = 0; Step < 4; ++Step)
				{
					const FVector Low = FMath::Lerp(Base, Peak, Step / 4.0), High = FMath::Lerp(Base, Peak, (Step + 1) / 4.0);
					Line(Low, High, 4 - Step, Ink.Edge);
					Line(Low, High, Step < 2 ? 2 : 1, Ink.Main);
				}
				if (I % 3 != 0) Stamp(Peak + FVector(FMath::Cos(Angle) * Up * 0.3, 0, Up * 0.26), Stone, 1 + (I % 4 == 0));
			}
		};

		if (bHit)
		{
			Edges();
			switch (Look)
			{
			case ELook::Scratch: case ELook::Claw:
				Rom(B, ERomFx::Claw3, 1.4f, Ink.Main, bIts);
				for (int I = 0; I < 3; ++I) Slash(Side * (-43 + 27 * I), 64 - I * 9 - T * 28, Side * 51, -100, 3);
				break;
			case ELook::Chop: Slash(-Side * 42, 93 - T * 75, Side * 68, -137, 6); Chips(7, 85, 72); break;
			case ELook::Peck:
				Rom(At(0, 10), ERomFx::Spike, 1.2f, Ink.Light, bIts);
				for (int I = -1; I <= 1; ++I) Slash(-Side * 58, I * 24, Side * 116, I * -12, 4);
				Chips(7, 75, 55); break;
			case ELook::Slap:
				Rom(At(Side * (18 - 32 * T), 12), T < 0.5f ? ERomFx::SlapRed : ERomFx::Burst, 1.3f, Ink.Light, bIts);
				Chips(7, 85, 70); break;
			case ELook::Kick:
				Rom(At(0, 0), ERomFx::Foot, 1.2f, Ink.Main, bIts);
				Slash(-Side * 100, -44, Side * 164, 22, 5); Chips(9, 110, 30); break;
			case ELook::Shell:
				Stamp(At(-Side * (22 - 32 * T), 26 - 35 * T), Shell, 3, bIts);
				Slash(-Side * 43, 66, Side * 106, -116, 3); Chips(8, 90, 74); break;
			case ELook::Roll:
				Rom(At(Side * (20 - 40 * T), -8), ERomFx::Stone, 1.45f, Ink.Light);
				Rom(At(0, 12), ERomFx::Burst, 1.25f, Ink.Main); Chips(10, 95, 75); break;
			case ELook::TailSlam:
				Rom(At(0, 10), ERomFx::Arc, 1.55f, Ink.Main, bIts);
				Chips(9, 95, 70); break;
			case ELook::Wing: case ELook::Slash:
				for (int I = 0; I < 2; ++I) Slash(-Side * 76, 40 - I * 43, Side * 139, -55 + I * 34, 5 - I * 2);
				Chips(8, 109, 82); break;
			case ELook::Bite: case ELook::BugBite:
			{
				const float Gap = 54 * (1 - Unit(T * 3.0f)) + 16;
				Rom(At(0, Gap), ERomFx::FangDn, 1.4f, Ink.Light);
				Rom(At(0, -Gap), ERomFx::FangUp, 1.4f, Ink.Light);
				Chips(6, 70, 35); break;
			}
			case ELook::Water: case ELook::Bubble:
				for (int I = -2; I <= 2; ++I) Rom(At(I * (16 + 22 * T), Bell(T) * 42 - T * 48), Look == ELook::Bubble ? ERomFx::Bubble : ERomFx::WaterDrop, 1.15f, FLinearColor(0.65f, 0.88f, 1.f), bIts);
				Chips(8, 90, 65); break;
			case ELook::Mud:
				for (int I = -2; I <= 2; ++I) Rom(At(I * (18 + 20 * T), Bell(T) * 35 - T * 42), ERomFx::Smoke, 1.15f, FLinearColor(0.44f, 0.28f, 0.16f));
				Chips(9, 92, 62); break;
			case ELook::Sludge:
				for (int I = -2; I <= 2; ++I) Rom(At(I * (16 + 20 * T), Bell(T) * 38 - T * 36), I % 2 ? ERomFx::Poison0 : ERomFx::Poison1, 1.2f);
				Chips(8, 88, 65); break;
			case ELook::Ember: case ELook::FireRush:
				if (Weight >= 0.95f) Rom(At(0, 6), T < 0.4f ? ERomFx::Fireball : ERomFx::Boom, 1.9f + T);
				for (int I = -2; I <= 2; ++I) Rom(At(I * (20 + T * 24), Bell(T) * (24 + 10 * FMath::Abs(I))), ERomFx(I == 0 ? 2 : 0), I == 0 ? 1.45f : 1.05f, FLinearColor(0.95f, 0.88f, 0.78f), I > 0);
				Chips(10, 105, 90); break;
			case ELook::Shock: case ELook::Static:
				Rom(At(0, 12), T < 0.5f ? ERomFx::Bolt0 : ERomFx::Bolt1, 1.45f, FLinearColor(0.94f, 0.84f, 0.35f));
				Bolt(At(-62, 82), At(57, -62), int(T * 12), 15);
				Bolt(At(66, 45), At(-53, -26), int(T * 15), 12); Chips(7, 95, 63); break;
			case ELook::Ghost:
				Rom(At(0, 18), ERomFx::GhostFace, 1.35f, FLinearColor(0.84f, 0.56f, 0.96f));
				Rom(At(0, -10), ERomFx::ShadowOrb, 1.2f, FLinearColor(0.56f, 0.24f, 0.84f)); Chips(8, 85, 72); break;
			case ELook::BugSwarm:
				for (int I = 0; I < 4; ++I) Rom(At(FMath::Cos(I * 1.6 + T * 9) * 52, FMath::Sin(I * 1.6 + T * 9) * 38), ERomFx::Bee, 1.05f, FLinearColor(0.95f, 0.95f, 0.95f), I % 2 != 0);
				Chips(7, 82, 65); break;
			case ELook::LeafCut:
				Rom(At(0, 8), ERomFx::GSlash, 1.45f, FLinearColor(0.85f, 0.95f, 0.85f), bIts);
				for (int I = -1; I <= 1; ++I) Rom(At(I * (22 + T * 24), Bell(T) * 30), ERomFx::LeafBite, 1.05f);
				break;
			case ELook::Ice:
				Rom(At(0, 18), ERomFx::Starburst, 1.45f, FLinearColor(0.75f, 0.94f, 1.f));
				Rom(At(-26, -8), ERomFx::Icicle, 1.1f); Chips(8, 85, 68); break;
			case ELook::Star:
				for (int I = -2; I <= 2; ++I) Rom(At(I * 22, FMath::Sin(I * 2 + T * 7) * 32), I % 2 ? ERomFx::Sparkle : ERomFx::Star, 1.1f, Ink.Light);
				Chips(8, 90, 72); break;
			case ELook::Quake: Upheaval(0.48f + T * 0.52f); Ground(142, 11, 0.48f + T * 0.52f); break;
			case ELook::Tremor: Ground(102, 8, 0.48f + T * 0.52f); break;
			case ELook::Rise: Ground(82, 6, 0.48f + T * 0.52f); break;
			case ELook::Rock: case ELook::Fall:
				for (int I = -2; I <= 2; ++I) Falling(At(I * (12 + T * 41), Bell(T) * (42 + I * I * 9) - T * 47), 1 + (I == 0));
				break;
			case ELook::Mind: case ELook::Wave: case ELook::Gust:
				Ring(B, 30 + T * 98, 18 + T * 78, 2, Ink.Main); Chips(8, 85, 70); break;
			case ELook::Drain:
				for (int I = 0; I < 9; ++I) Stamp(Flow(1 - T * 0.93f, FMath::Cos(I * 2.4) * 39, FMath::Sin(I * 2.4 + T * 7) * 52), Leaf, 1, !bIts);
				break;
			case ELook::Whip: case ELook::Twister:
				for (int I = 0; I < 9; ++I) Stamp(At(FMath::Cos(I * 2.4 + T * 4) * (37 + T * 85), FMath::Sin(I * 2.4) * 55 + T * 38), Leaf, 1 + (I % 4 == 0), I % 2 != 0);
				break;
			case ELook::Needle:
				for (int I = -1; I <= 1; ++I) { Rom(At(I * 22, I * 16), ERomFx::Spike, 1.0f, Ink.Light, bIts); Slash(-Side * 60, I * 31 + 9, Side * 96, I * 12 - 14, 2); }
				Chips(8, 74, 70); break;
			case ELook::Dash:
				Rom(At(0, 8), ERomFx::Starburst, 1.25f, Ink.Light);
				for (int I = -1; I <= 1; ++I) Slash(-Side * (100 - T * 75), I * 25, Side * (170 - T * 87), 8, 2);
				Chips(6, 112, 64); break;
			default:
			{
				const bool bSlam = Look == ELook::Pound || Look == ELook::Fist || Look == ELook::Crush;
				const int Count = Look == ELook::Tackle ? 9 : bSlam ? 5 : 6;
				const FVector Centre = B + FVector(0, 0, bSlam ? 17 - T * 45 : 0);
				if (Look == ELook::Fist) { Rom(At(0, 8), ERomFx::Burst, 1.9f + T, Ink.Main); Rom(At(0, 12), ERomFx::Fist, 1.5f, FLinearColor(0.95f, 0.90f, 0.85f), bIts); }
				else if (Look == ELook::Crush) Rom(At(0, 8), ERomFx::Burst, 1.35f, Ink.Light);
				for (int I = 0; I < Count; ++I)
				{
					const double Angle = I * 2 * PI / Count, Reach = (bSlam ? 58 : 88) * (0.42 + T);
					const FVector Ray = Its * FVector(FMath::Cos(Angle), 0, FMath::Sin(Angle));
					Line(Centre + Ray * (10 + T * 38), Centre + Ray * Reach, I % 3 == 0 ? 4 : 2, I % 2 ? Ink.Light : Ink.Main);
				}
				Chips(Count, 91, bSlam ? 51 : 78); break;
			}
			}
			return;
		}
		if (M && Lunges(Look, *M))
		{
			const float Travel = FMath::InterpEaseInOut(0.f, 1.f, Unit(T * 1.12f), 1.6f);
			if (Look == ELook::Dash || Look == ELook::Tackle || Look == ELook::Wing || Look == ELook::FireRush || Look == ELook::Roll || Look == ELook::Static)
				for (int I = 0; I < 8; ++I)
				{
					const float U = Travel - I * 0.036f; if (U <= 0) continue;
					const FVector P = Flow(U, Side * (I % 3 - 1) * 21, Bell(U) * 105 + (I % 4 - 1) * 24);
					if (Look == ELook::FireRush) Rom(P, ERomFx(I % 3), I <= 2 ? 1.15f : 0.85f, FLinearColor::White, bIts);
					else if (Look == ELook::Roll) Rom(P, ERomFx::Stone, 1.25f, Ink.Light);
					else if (Look == ELook::Static) Rom(P, ERomFx(int(ERomFx::Bolt0) + (I & 1)), 1.0f, FLinearColor(0.95f, 0.86f, 0.35f));
					else Line(P - FVector(Side * (32 + I * 4), 0, 0), P, I < 3 ? 2 : 1, I % 2 ? Ink.Main : Ink.Light);
				}
			return;
		}
		switch (Look)
		{
		case ELook::Water:
			if (!M || !M->Category) { Stream([&](const FVector& P, float U, int I) { Rom(P, ERomFx::WaterDrop, 0.9f + I % 3 * 0.2f, FLinearColor(0.75f, 0.92f, 1.f), bIts); }, 34, 14); break; }
			Shaft(6, FLinearColor(0.05f, 0.22f, 0.55f), FLinearColor(0.13f, 0.50f, 0.88f), FLinearColor(0.60f, 0.86f, 0.98f));
			Stream([&](const FVector& P, float U, int I) { Rom(P, ERomFx::WaterDrop, 0.8f + I % 3 * 0.35f, FLinearColor(0.80f, 0.94f, 1.f), bIts); }, 34, 26);
			break;
		case ELook::Bubble:
			for (int I = 0; I < 10; ++I)
			{
				const float U = T * 1.4f - I * 0.055f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 3.1 + T * 5) * 28, Bell(U) * 32 + FMath::Cos(I * 2.3) * 18);
				Rom(P, ERomFx::Bubble, 0.95f + (I % 3) * 0.25f);
			}
			break;
		case ELook::Mud:
			for (int I = 0; I < 10; ++I)
			{
				const float U = T * 1.55f - I * 0.045f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.7) * 36 * U, Bell(U) * 58 + (I % 3 - 1) * 12);
				Rom(P, ERomFx::Smoke, 1.1f, FLinearColor(0.44f, 0.28f, 0.16f));
			}
			break;
		case ELook::Sludge:
			if (M && !M->Category)
			{
				for (int I = 0; I < 10; ++I)
				{
					const float U = T * 1.35f - I * 0.05f; if (U <= 0 || U > 1) continue;
					const FVector P = Flow(U, FMath::Sin(I * 2.2 + T * 3) * 52, Bell(U) * 44 + (I % 3 - 1) * 18);
					Rom(P, I % 3 == 0 ? ERomFx::Mist : ERomFx(int(ERomFx::Poison0) + (I & 1)), 1.15f, FLinearColor(0.84f, 0.56f, 0.96f));
				}
			}
			else
			{
				for (int I = 0; I < 9; ++I)
				{
					const float U = T * 1.45f - I * 0.05f; if (U <= 0 || U > 1) continue;
					const FVector P = Flow(U, FMath::Sin(I * 2.4) * 26, Bell(U) * 62 + FMath::Cos(I * 2.4) * 14);
					Rom(P, ERomFx(int(ERomFx::Poison0) + (I & 1)), 1.15f);
				}
			}
			break;
		case ELook::Smoke:
			for (int I = 0; I < 10; ++I)
			{
				const float U = T * 1.45f - I * 0.04f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.5) * 62 * U, Bell(U) * 42 + FMath::Cos(I * 2.5) * 42 * U);
				Rom(P, I % 2 ? ERomFx::Smoke : ERomFx::Mist, 1.35f, FLinearColor(0.62f, 0.65f, 0.72f));
			}
			break;
		case ELook::Wisp:
			for (int I = 0; I < 4; ++I)
			{
				const float U = Unit(T * 1.35f - I * 0.08f);
				const FVector P = Flow(U, FMath::Cos(I * 1.6 + U * 10) * 44, FMath::Sin(I * 1.6 + U * 10) * 32 + 24);
				Rom(P, ERomFx(int(ERomFx::BFlame0) + (I & 1)), 1.25f);
			}
			break;
		case ELook::Ghost:
			for (int I = 0; I < 5; ++I)
			{
				const float U = Unit(T * 1.45f - I * 0.07f);
				const FVector P = Flow(U, FMath::Sin(U * 8 + I) * 34, Bell(U) * 40);
				Rom(P, I == 0 ? ERomFx::GhostFace : ERomFx::ShadowOrb, 1.15f, FLinearColor(0.62f, 0.28f, 0.88f));
			}
			break;
		case ELook::LeafCut:
			if (Weight >= 0.95f) // a storm of them
			{
				Stream([&](const FVector& P, float U, int I) { Rom(P, I % 3 ? ERomFx::Leaf : ERomFx::LeafBite, 1.0f + I % 4 * 0.25f, FLinearColor::White, I % 2 != 0); }, 74, 44);
				break;
			}
			for (int I = 0; I < 9; ++I)
			{
				const float U = T * 1.55f - I * 0.045f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.5) * (24 + 28 * U), Bell(U) * 28 + FMath::Cos(I * 2.5) * 20);
				Rom(P, I % 2 ? ERomFx::Leaf : ERomFx::LeafBite, 1.1f, FLinearColor::White, bIts);
			}
			break;
		case ELook::Ice:
			for (int I = 0; I < 8; ++I)
			{
				const float U = T * 1.5f - I * 0.05f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.3) * 34, Bell(U) * 35 + FMath::Cos(I * 2.3) * 22);
				Rom(P, I % 2 ? ERomFx::Sparkle : ERomFx::Icicle, 1.1f, FLinearColor(0.78f, 0.94f, 1.f));
			}
			break;
		case ELook::Star:
			for (int I = 0; I < 10; ++I)
			{
				const float U = T * 1.5f - I * 0.045f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.1) * 42 * (1 - U * 0.5f), Bell(U) * 68 + FMath::Cos(I * 2.1) * 24);
				Rom(P, I % 3 == 0 ? ERomFx::Star : ERomFx::Sparkle, 1.1f, Ink.Light);
			}
			break;
		case ELook::BugSwarm:
			for (int I = 0; I < 8; ++I)
			{
				const float U = T * 1.45f - I * 0.05f; if (U <= 0 || U > 1) continue;
				const FVector P = Flow(U, FMath::Sin(I * 2.6 + T * 12) * 36, Bell(U) * 42 + FMath::Cos(I * 2.6) * 22);
				Rom(P, ERomFx::Bee, 1.0f, FLinearColor::White, bIts);
			}
			break;
		case ELook::Hazard:
			for (int I = 0; I < 6; ++I)
			{
				const float U = Unit(T * 1.45f - I * 0.06f);
				const FVector P = Flow(U, (I - 2.5f) * 34 * U, Bell(U) * 145 - U * 35);
				Rom(P, Cue.Number == 446 ? ERomFx::SharpRock : ERomFx::Spike, 1.1f, Cue.Number == 390 ? FLinearColor(0.68f, 0.34f, 0.88f) : FLinearColor(0.84f, 0.84f, 0.88f));
			}
			break;
		case ELook::EyeLook:
			Rom(B + Its * FVector(0, 0, 26), T < 0.65f ? ERomFx::Eye : ERomFx::RedX, 1.45f);
			Line(A + Own * FVector(0, 0, 22), Flow(Unit(T * 2.2f), 0, 22), 2, Ink.Main);
			break;
		case ELook::Charm:
			for (int I = 0; I < 6; ++I)
			{
				const float U = Unit(T * 1.35f - I * 0.07f);
				const FVector P = (M && M->OnSelf() ? A : B) + Its * FVector(FMath::Cos(I * 1.2 + T * 4) * 52, 0, -10 + U * 72);
				Rom(P, I % 2 ? ERomFx::Heart : ERomFx::Petal, 1.05f, Ink.Light);
			}
			break;
		case ELook::BellSound:
			if (Cue.Number == 215 || Cue.Number == 312) Rom(A + Own * FVector(0, 0, 72 + FMath::Sin(T * 18) * 14), ERomFx::Bell, 1.35f);
			for (int I = 0; I < 4; ++I)
			{
				const float U = Unit(T * 1.3f - I * 0.1f);
				Rom(Flow(U, FMath::Sin(I * 2.2 + T * 6) * 44, Bell(U) * 46), I % 2 ? ERomFx::Note1 : ERomFx::Note2, 1.05f, Ink.Light);
			}
			Ripples(3, 72, 68);
			break;
		case ELook::Focus:
		{
			const bool bGrowth = Cue.Number == 74, bCharge = Cue.Number == 268;
			for (int I = 0; I < 6; ++I)
			{
				const float U = FMath::Fmod(T * 1.4f + I * 0.16f, 1.f);
				const FVector P = A + Own * FVector(FMath::Cos(I * 1.1 + T * 5) * 48, 0, -12 + U * 88);
				Rom(P, bGrowth ? ERomFx::Leaf : bCharge ? ERomFx::Bolt0 : (I % 2 ? ERomFx::Anger : ERomFx::Flame0), 1.1f);
			}
			break;
		}
		case ELook::Shield:
			Ring(A, 55 + Bell(T) * 28, 55 + Bell(T) * 28, 3, Ink.Light);
			Rom(A + Own * FVector(0, 0, 12), ERomFx::CRing, 1.55f, Ink.Main);
			break;
		case ELook::Ember: case ELook::Needle: case ELook::Rock: case ELook::Missile: case ELook::Sand: case ELook::Powder:
		{
			if (Look == ELook::Ember && Weight >= 0.75f)
			{
				Stream([&](const FVector& P, float U, int I) { Rom(P, ERomFx((I + int(T * 24)) % 3), 0.8f + 1.0f * U + I % 3 * 0.2f, FLinearColor(0.96f, 0.92f, 0.86f), I % 2 != 0); }, 30, 30);
				break;
			}
			const bool bCloud = Look == ELook::Sand || Look == ELook::Powder;
			const int Count = bCloud ? 27 : Look == ELook::Rock ? 6 : 13;
			for (int I = 0; I < Count; ++I)
			{
				const float U = T * (bCloud ? 1.75f : 1.45f) - I * (bCloud ? 0.024f : 0.044f);
				if (U <= 0 || U > 1) continue;
				const double Spread = bCloud ? 89 * U : 23 + 17 * U, Lift = Look == ELook::Rock ? 190 : Look == ELook::Ember ? 58 : 16;
				const FVector P = Flow(U, FMath::Sin(I * 2.48) * Spread, Bell(U) * Lift + FMath::Cos(I * 2.48) * Spread * 0.55);
				switch (Look)
				{
				case ELook::Ember: Rom(P, ERomFx(I % 3), I < 5 ? 1.25f : 0.9f, FLinearColor(0.95f, 0.90f, 0.80f), bIts); break;
				case ELook::Rock: Rom(P, I % 2 ? ERomFx::Stone : ERomFx::SharpRock, 1.2f); break;
				case ELook::Needle: Line(P - FVector(Side * 28, 0, 14), P, 2, Ink.Edge); Dot(P, 2, Ink.Light); break;
				case ELook::Missile: Rom(P, ERomFx::Starburst, 1.0f, Ink.Light); break;
				default: Dot(P, I % 4 == 0 ? 3 : 1, I % 2 ? Ink.Main : Ink.Light); break;
				}
			}
			break;
		}
		case ELook::Beam:
		{
			Shaft(8, Ink.Edge, Ink.Main, Ink.Light);
			Rom(Flow(0.13f, 0, 0), ERomFx::Starburst, 0.9f * Bell(T) + 0.2f, Ink.Light);
			for (int I = 0; I < 3; ++I) if (const float U = T * 2.2f - I * 0.28f; U > 0 && U < 1) Ring(Flow(U, 0, 0), 16 + 14 * U, 26 + 22 * U, 1, Ink.Light);
			Stream([&](const FVector& P, float U, int I) { Dot(P, 2 + I % 2, I % 2 ? Ink.Main : Ink.Light); }, 40, 18);
			break;
		}
		case ELook::Whip: case ELook::Thread:
		{
			const float Reach = Unit(T * 1.55f);
			for (int I = 0; I < 2 + (Look == ELook::Thread); ++I)
			{
				FVector Last = A;
				for (int J = 1; J <= 12; ++J)
				{
					const double U = Reach * J / 12, Curl = FMath::Sin(U * 8 - T * 10 + I * PI) * (Look == ELook::Whip ? 49 : 36);
					const FVector Next = Flow(U, (I - 0.5) * 11 * J / 12, Curl * Bell(U));
					Line(Last, Next, Look == ELook::Whip ? 4 : 2, Ink.Edge);
					Line(Last, Next, Look == ELook::Whip ? 2 : 1, I % 2 ? Ink.Main : Ink.Light); Last = Next;
				}
			}
			if (Look == ELook::Thread && Reach == 1) Ring(B, 57, 29, 1, Ink.Light);
			break;
		}
		case ELook::Shock: for (int I = 0; I < (Weight >= 0.95f ? 3 : 2); ++I) Bolt(A, Flow(Unit(T * 2.4f), 0, 0), int(T * 14) + I * 2, 26 + I * 14); break;
		case ELook::Static:
		{
			const FVector P = Flow(Unit(T * 1.9f), 0, 0);
			Ring(P, 15 + T * 63, 25 + T * 48, 2, Ink.Main);
			Rom(P, T < 0.5f ? ERomFx::Bolt0 : ERomFx::Bolt1, 1.25f, FLinearColor(0.95f, 0.86f, 0.35f)); break;
		}
		case ELook::Growl: Ripples(3, 56, 48); if (T > 0.55f) Chips(9, 66, 76); break;
		case ELook::Sonic: Ripples(5, 73, 91); break;
		case ELook::Wave: Ripples(3, 88, 81); break;
		case ELook::Leer:
			for (int I : {-1, 1})
			{
				Dot(A + Own * FVector(I * 22, 0, 37), 3, Ink.Light);
				Line(A + Own * FVector(I * 22, 0, 37), Flow(Unit(T * 2.8f), I * 29, 25), 1, Ink.Main);
			}
			break;
		case ELook::Tail:
			for (int I = 0; I < 12; ++I)
			{
				const double Angle = (T * 1.5 - I * 0.047) * 2 * PI;
				Dot(A + Own * FVector(FMath::Cos(Angle) * 89, 0, FMath::Sin(Angle) * 43 - 32), I < 5 ? 2 : 1, I % 2 ? Ink.Main : Ink.Light);
			}
			break;
		case ELook::Twister: case ELook::Gust:
			for (int I = 0; I < 28; ++I)
			{
				const float U = Unit(T * 1.5f);
				const double Angle = I * 0.57 + T * 17, Level = I / 27.0, Wide = 23 + Level * (Look == ELook::Twister ? 96 : 71);
				const FVector P = Flow(U, FMath::Cos(Angle) * Wide, Level * 170 - 72 + FMath::Sin(Angle) * 16);
				if (Look == ELook::Twister && I % 3 == 0) Stamp(P, Leaf, I % 2 + 1, From != 0);
				else Line(P, P + FVector(FMath::Sin(Angle) * 37, 0, 6), 1 + (I % 4 == 0), Ink.Main);
			}
			break;
		case ELook::Drain:
			Ring(B, 21 + T * 44, 14 + T * 34, 2, Ink.Main);
			for (int I = 0; I < 7; ++I)
			{
				const float U = T * 1.85f - I * 0.13f; if (U < 0 || U > 1) continue;
				Dot(Flow(1 - U, FMath::Sin(I * 3 + T * 7) * 31, Bell(U) * 66), 2, Ink.Light);
			}
			break;
		case ELook::Mind:
			for (int I = 0; I < 3; ++I)
			{
				const float U = Unit(T * 1.6f - I * 0.13f); if (U <= 0) continue;
				Ring(Flow(U, 0, 0), 24 + I * 17, 27 + I * 15, 2 - (I == 2), I % 2 ? Ink.Main : Ink.Light);
			}
			break;
		case ELook::Fall:
			if (M && M->Type == 12) // strikes out of the sky, down to the feet
			{
				for (int I = 0; I < 3; ++I)
					if (const float U = T * 1.5f - I * 0.27f; U > 0 && U < 0.6f)
					{
						const FVector Foot = G.Spot(To, 6) + FVector((I - 1) * 75 * (I == 2 ? 0 : 1), 0, 0);
						const FVector Sky = Foot + FVector((I - 1) * 90, 0, 900);
						Bolt(Sky, FMath::Lerp(Sky, Foot, Unit(U * 7)), int(T * 16) + I, 38);
						if (U > 0.14f) Rom(Foot, ERomFx::Starburst, 1.5f, Ink.Light);
					}
				break;
			}
			for (int I = 0; I < 14; ++I)
			{
				const float U = T * 1.9f - I * 0.065f; if (U <= 0) continue;
				const double X = (I * 5 % 14 - 6.5) * 24;
				if (U < 1) Falling(At(X + (1 - U) * 130, -45 + (1 - U) * 330), 1 + (I % 3 == 0));
				else if (U < 1.35f) Rom(At(X, -45), M && (M->Type == 9 || M->Type == 15 || M->Type == 16) ? ERomFx::Boom : ERomFx::Smoke, 1.0f + (U - 1) * 2, M && M->Type == 14 ? FLinearColor(0.75f, 0.93f, 1.f) : FLinearColor(0.9f, 0.82f, 0.72f));
			}
			break;
		case ELook::Quake: Upheaval(T * 0.48f); Ground(142, 11, T * 0.48f); break;
		case ELook::Tremor: Upheaval(T * 0.48f); Ground(102, 8, T * 0.48f); break;
		case ELook::Rise: Ground(82, 6, T * 0.48f); break;
		default:
		{
			const bool bGuard = Look == ELook::Guard, bUp = Look == ELook::Work || (M && M->OnSelf());
			const FVector P = bUp || bGuard ? A : B;
			if (bGuard || Look == ELook::Aura) Ring(P, 47 + Bell(T) * 44, 43 + Bell(T) * 36, bGuard ? 3 : 1, Ink.Main);
			for (int I = 0; I < 14; ++I)
			{
				const double Angle = I * 2.4 + T * (bGuard ? 10 : 3), U = FMath::Fmod(T + I * 0.09, 1.0);
				const FVector Q = P + Big(P) * FVector(FMath::Cos(Angle) * (bGuard ? 73 : 32 + U * 50), 0, bGuard ? FMath::Sin(Angle) * 65 : (U - 0.5) * (bUp ? 173 : -144));
				if (Look == ELook::Work) Line(Q, Q + FVector(0, 0, 17 + I % 3 * 8), 2, I % 2 ? Ink.Main : Ink.Light);
				else Dot(Q, I % 4 == 0 ? 3 : 2, I % 2 ? Ink.Main : Ink.Light);
			}
			break;
		}
		}
	};
	Draw(G.MoveShow, false);
	Draw(G.MoveHit, true);
}
