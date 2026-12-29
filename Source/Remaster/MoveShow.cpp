#include "RemasterGame.h"
#include "Engine/Canvas.h"

namespace
{
enum class ELook : uint8
{
	None, Tackle, Scratch, Pound, Dash, Bite, Water, Shell, Ember, FireRush, Whip, Twister, Drain, Growl, Leer, Tail, Sand,
	Work, Shock, Static, Gust, Wing, Needle, Thread, BugBite, Rock, Tremor, Quake, Mind, Guard, Sonic, Kick, Chop,
	Beam, Missile, Fall, Rise, Wave, Slash, Fist, Powder, Aura, Stat, Count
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
	case 33: return ELook::Tackle;
	case 39: return ELook::Tail;
	case 40: return ELook::Needle;
	case 43: return ELook::Leer;
	case 44: return ELook::Bite;
	case 45: return ELook::Growl;
	case 48: return ELook::Sonic;
	case 52: return ELook::Ember;
	case 55: return ELook::Water;
	case 67: return ELook::Kick;
	case 71: return ELook::Drain;
	case 81: return ELook::Thread;
	case 84: return ELook::Shock;
	case 86: return ELook::Static;
	case 88: return ELook::Rock;
	case 89: return ELook::Quake;
	case 93: return ELook::Mind;
	case 98: return ELook::Dash;
	case 111: return ELook::Guard;
	case 222: return ELook::Tremor;
	case 450: return ELook::BugBite;
	case 488: return ELook::FireRush;
	case 526: return ELook::Work;
	case 534: return ELook::Shell;
	case 536: return ELook::Twister;
	}
	const auto Named = [&](const TCHAR* Word) { return M.Name.Contains(Word); };
	if (!M.Category)
	{
		if (Named(TEXT("Powder")) || Named(TEXT("Spore"))) return ELook::Powder;
		if (M.Flags & 256) return ELook::Wave;
		return M.Changes.IsEmpty() ? ELook::Aura : ELook::Stat;
	}
	if (M.Drain > 0) return ELook::Drain;
	if (Named(TEXT("Fang")) || Named(TEXT("Bite"))) return ELook::Bite;
	if (Named(TEXT("Punch"))) return ELook::Fist;
	if (Named(TEXT("Kick"))) return ELook::Kick;
	if (M.Flags & 256 || Named(TEXT("Pulse")) || Named(TEXT("Wave"))) return ELook::Wave;
	if (Named(TEXT("Beam")) || Named(TEXT("Cannon")) || Named(TEXT("Laser"))) return ELook::Beam;
	if (Named(TEXT("Meteor")) || Named(TEXT("Blizzard")) || Named(TEXT("Thunder")) || Named(TEXT("Drop"))) return ELook::Fall;
	if (M.Category == 1 && M.Flags & 1)
	{
		if (Named(TEXT("Rush")) || Named(TEXT("Charge")) || Named(TEXT("Dash"))) return ELook::Dash;
		return M.Type == 0 || M.Type == 1 ? ELook::Fist : ELook::Slash;
	}
	switch (M.Type)
	{
	case 2: return ELook::Gust;
	case 4: return ELook::Rise;
	case 5: return ELook::Rock;
	case 9: return ELook::Ember;
	case 10: return ELook::Water;
	case 12: return ELook::Shock;
	case 13: return ELook::Mind;
	case 14: return ELook::Fall;
	default: return M.Category == 1 || M.Type == 3 || M.Type == 6 || M.Type == 11 ? ELook::Missile : ELook::Beam;
	}
}

bool Lunges(ELook Look, const FMove& M)
{
	switch (Look)
	{
	case ELook::Tackle: case ELook::Scratch: case ELook::Pound: case ELook::Dash: case ELook::Bite:
	case ELook::Shell: case ELook::FireRush: case ELook::Wing: case ELook::BugBite: case ELook::Kick:
	case ELook::Chop: return true;
	case ELook::Slash: case ELook::Fist: return (M.Flags & 1) != 0;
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
	case ELook::Tackle: Hex = TEXT("D9954D"); break;
	case ELook::Growl: case ELook::Work: Hex = TEXT("CB8C54"); break;
	case ELook::Leer: Hex = TEXT("C97862"); break;
	case ELook::Guard: case ELook::Thread: Hex = TEXT("AAB8AD"); break;
	case ELook::Sonic: Hex = TEXT("9E9FC5"); break;
	default: break;
	}
	const FLinearColor Ink(FColor::FromHex(Hex));
	return { Ink * 0.27f, Ink, FMath::Lerp(Ink, FLinearColor(FColor::FromHex(TEXT("DFD6AF"))), 0.42f) };
}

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
	const TPair<int, ELook> Examples[] = { {33, ELook::Tackle}, {55, ELook::Water}, {86, ELook::Static}, {88, ELook::Rock}, {89, ELook::Quake}, {534, ELook::Shell}, {536, ELook::Twister} };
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
	int Whom = S.Who ^ 1; for (int i = Showing; i < Fight->Shows.Num() && Fight->Shows[i].What != EShow::Act; i++) if (const FShow& Then = Fight->Shows[i]; Then.What == EShow::Hit && Then.Who != S.Who) { Whom = Then.Who; break; }
	MoveShow = { S.Move, S.Who, Clock, Beat, Whom }; Fighters[S.Who].Whom = Whom;
	FFighter& F = Fighters[S.Who]; F.Act = 1; F.Category = M.Category;
	if (bLunge) { F.LungeTo = 1; F.Stayed = Look == ELook::Dash ? 0.2f : 0; }
	ShotAt = M.OnSelf() || Look == ELook::Tail ? S.Who : bLunge ? Whom : -1;
	ShotLeft = Beat + (M.Category ? 0.55f : 0.26f);
}

void ARemasterGame::HitMoveShow(const FShow& S)
{
	if (!Options.bScenes) { MoveHit = {}; Beat = 0.35f; return; }
	const FShow* Before = Showing >= 2 ? &Fight->Shows[Showing - 2] : nullptr;
	const bool bSelfHit = Before && Before->What == EShow::Say && Before->Pages == Dex.Said[TEXT("selfhit")];
	const int Number = !bSelfHit && MoveShow.Number > 0 && MoveShow.Who != S.Who ? MoveShow.Number : INDEX_NONE;
	const bool bQuake = Number == 89 || Number == 222;
	MoveHit = { Number, S.Who, Clock, bQuake ? 0.48f : 0.32f, Number > 0 ? MoveShow.Who : S.Who ^ 1 };
	Jolt = bQuake || S.A > 16 ? 1.f : 0.60f;
	ShotAt = S.Who; ShotLeft = FMath::Max(ShotLeft, 0.55f);
	Beat = FMath::Max(0.35f, MoveHit.Long);
}

void ARemasterHUD::DrawMoveShow(const ARemasterGame& G)
{
	const auto Draw = [&](const ARemasterGame::FMoveCue& Cue, bool bHit)
	{
		if (Cue.Long <= 0 || G.Clock >= Cue.At + Cue.Long) return;
		const FMove* M = G.Dex.Moves.IsValidIndex(Cue.Number) ? &G.Dex.Moves[Cue.Number] : nullptr;
		const ELook Look = M ? LookOf(Cue.Number, *M) : ELook::Pound;
		const int From = bHit ? Cue.Whom : Cue.Who, To = bHit ? Cue.Who : Cue.Whom; const bool bIts = From & 1; // Whom: the other one of the two
		const float T = Unit((G.Clock - Cue.At) / Cue.Long), Alpha = bHit ? Unit((1 - T) * 3) : Unit((1 - T) * 5);
		const FInk Ink = Pigment(Look, M ? M->Type : 0);
		const auto Place = [&](int Who)
		{
			const auto* Pics = G.Dex.Pictures.Find(G.Fighters[Who].Seen());
			return G.Spot(Who, Pics && Pics->IsValidIndex(~Who & 1) ? FMath::Clamp((*Pics)[~Who & 1].Box.Height() * 2.5f, 44.f, 142.f) : 85);
		};
		const FVector A = Place(From), B = Place(To);
		const auto At = [&](double X, double Z) { return B + FVector(X, 0, Z); };
		const auto Flow = [&](float Progress, double X, double Z) { return FMath::Lerp(A, B, Unit(Progress)) + FVector(X, 0, Z); };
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
			if (Q.Z > 0) Rect(FVector2D(Q), Pixel(P), Size, Size, Colour);
		};
		const auto Stamp = [&](const FVector& P, TArrayView<const char* const> Rows, int Size, bool bFlip = false, bool bInvert = false)
		{
			const FVector Q = Project(P); if (Q.Z <= 0) return;
			const int Step = Pixel(P) * Size, W = FCStringAnsi::Strlen(Rows[0]), H = Rows.Num();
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
			const int Step = Pixel((P + End) * 0.5), Count = FMath::Clamp(FMath::CeilToInt(Vec.GetAbsMax() / Step), 1, 220);
			for (int I = 0; I <= Count; ++I) Rect(FVector2D(U) + Vec * I / Count, Step, Thick, Thick, Colour);
		};
		const auto Ring = [&](const FVector& P, double Width, double Height, int Thick, FLinearColor Colour)
		{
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
			for (int I = 0; I < Count; ++I)
			{
				const double Angle = I * 2.39996;
				Dot(At(FMath::Cos(Angle) * Wide * (0.25 + T), FMath::Sin(Angle) * High * (0.3 + T) - T * T * 25),
					1 + (I % 3 == 0), I % 3 == 0 ? Ink.Light : Ink.Main);
			}
		};
		const auto Slash = [&](double X, double Z, double Dx, double Dz, int Width)
		{
			const FVector P = At(X, Z), End = At(X + Dx, Z + Dz);
			Line(P, End, Width, Ink.Edge); Line(P, End, 1, Ink.Light);
		};
		const auto Bolt = [&](const FVector& P, const FVector& End, int Seed, float Height)
		{
			FVector Prev = P;
			for (int I = 1; I <= 8; ++I)
			{
				const FVector Next = FMath::Lerp(P, End, I / 8.0) + FVector(0, 0, I == 8 ? 0 : FMath::Sin(I * 8.34 + Seed) * Height);
				Line(Prev, Next, 3, Ink.Edge); Line(Prev, Next, 1, Ink.Light); Prev = Next;
			}
		};
		const auto Falling = [&](const FVector& P, int Size)
		{
			switch (M ? M->Type : 0)
			{
			case 9: Stamp(P, Flame, Size); break;
			case 10: case 14: Stamp(P, Drop, Size); break;
			case 12: Bolt(P + FVector(0, 0, 46), P - FVector(0, 0, 40), int(T * 12), 14); break;
			default: Stamp(P, Stone, Size); break;
			}
		};
		const auto Ground = [&](double Wide, int Count, float Phase)
		{
			const FVector Floor = G.Spot(To, 8);
			for (int I = 0; I < Count; ++I)
			{
				const double Angle = I * 2.39996, Radius = Wide * (0.35 + (I % 4) * 0.23);
				const FVector Base = Floor + FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 0);
				const float Up = Bell(Unit(Phase * 1.32f - (I % 4) * 0.105f)) * (75 + (I % 4) * 30);
				if (Up < 8) continue;
				const FVector Peak = Base + FVector(FMath::Cos(Angle) * 16, 0, Up);
				for (int Step = 0; Step < 4; ++Step)
				{
					const FVector Low = FMath::Lerp(Base, Peak, Step / 4.0), High = FMath::Lerp(Base, Peak, (Step + 1) / 4.0);
					Line(Low, High, 7 - Step * 2, Ink.Edge);
					Line(Low, High, Step < 2 ? 3 : 1, Ink.Main);
				}
				if (I % 3 != 0) Stamp(Peak + FVector(FMath::Cos(Angle) * Up * 0.3, 0, Up * 0.26), Stone, 1 + (I % 4 == 0));
			}
		};

		if (bHit)
		{
			switch (Look)
			{
			case ELook::Scratch:
				for (int I = 0; I < 3; ++I) Slash(Side * (-43 + 27 * I), 64 - I * 9 - T * 28, Side * 51, -100, 3);
				break;
			case ELook::Chop: Slash(-Side * 42, 93 - T * 75, Side * 68, -137, 6); Chips(7, 85, 72); break;
			case ELook::Kick: Slash(-Side * 100, -44, Side * 164, 22, 5); Chips(9, 110, 30); break;
			case ELook::Shell:
				Stamp(At(-Side * (22 - 32 * T), 26 - 35 * T), Shell, 3, bIts);
				Slash(-Side * 43, 66, Side * 106, -116, 3); Chips(8, 90, 74); break;
			case ELook::Wing: case ELook::Slash:
				for (int I = 0; I < 2; ++I) Slash(-Side * 76, 40 - I * 43, Side * 139, -55 + I * 34, 5 - I * 2);
				Chips(8, 109, 82); break;
			case ELook::Bite: case ELook::BugBite:
				for (int I = -1; I <= 1; ++I)
				{
					const double Gap = 60 * (1 - Unit(T * 3.2)) + 16;
					Stamp(At(I * 29, Gap), Fang, Look == ELook::Bite ? 2 : 1, I > 0);
					Stamp(At(I * 29, -Gap), Fang, Look == ELook::Bite ? 2 : 1, I < 0, true);
				}
				Chips(6, 70, 35); break;
			case ELook::Water:
				for (int I = 0; I < 9; ++I) Stamp(At((I - 4) * (10 + 19 * T), Bell(T) * (46 + I % 3 * 22) - T * 55), Drop, 1, I % 2 != 0);
				break;
			case ELook::Ember: case ELook::FireRush:
				for (int I = -2; I <= 2; ++I) Stamp(At(I * (20 + T * 25), Bell(T) * (24 + 11 * FMath::Abs(I))), Flame, I == 0 ? 3 : 2, I > 0);
				Chips(10, 105, 90); break;
			case ELook::Shock:
				Bolt(At(-62, 82), At(57, -62), int(T * 12), 35);
				Bolt(At(66, 45), At(-53, -26), int(T * 15), 26); Chips(7, 95, 63); break;
			case ELook::Quake: Ground(142, 11, 0.48f + T * 0.52f); break;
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
				for (int I = -1; I <= 1; ++I) Slash(-Side * 60, I * 31 + 9, Side * 96, I * 12 - 14, 2);
				Chips(8, 74, 70); break;
			case ELook::Dash:
				for (int I = -1; I <= 1; ++I) Slash(-Side * (100 - T * 75), I * 25, Side * (170 - T * 87), 8, 2);
				Chips(6, 112, 64); break;
			default:
			{
				const bool bSlam = Look == ELook::Pound || Look == ELook::Fist;
				const int Count = Look == ELook::Tackle ? 9 : bSlam ? 5 : 6;
				const FVector Centre = B + FVector(0, 0, bSlam ? 17 - T * 45 : 0);
				for (int I = 0; I < Count; ++I)
				{
					const double Angle = I * 2 * PI / Count, Reach = (bSlam ? 58 : 88) * (0.42 + T);
					const FVector Ray(FMath::Cos(Angle), 0, FMath::Sin(Angle));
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
			if (Look == ELook::Dash || Look == ELook::Tackle || Look == ELook::Wing || Look == ELook::FireRush)
				for (int I = 0; I < 8; ++I)
				{
					const float U = Travel - I * 0.036f; if (U <= 0) continue;
					const FVector P = Flow(U, Side * (I % 3 - 1) * 21, Bell(U) * 105 + (I % 4 - 1) * 24);
					if (Look == ELook::FireRush) Stamp(P, Flame, I <= 2 ? 2 : 1, bIts);
					else Line(P - FVector(Side * (32 + I * 4), 0, 0), P, I < 3 ? 2 : 1, I % 2 ? Ink.Main : Ink.Light);
				}
			return;
		}
		switch (Look)
		{
		case ELook::Water: case ELook::Ember: case ELook::Needle: case ELook::Rock: case ELook::Missile: case ELook::Sand: case ELook::Powder:
		{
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
				case ELook::Water: Stamp(P, Drop, I < 6 ? 2 : 1, bIts); break;
				case ELook::Ember: Stamp(P, Flame, I % 3 != 0 ? 1 : 2, bIts); break;
				case ELook::Rock: Stamp(P, Stone, 2 + (I == 0)); break;
				case ELook::Needle: Line(P - FVector(Side * 28, 0, 14), P, 2, Ink.Edge); Dot(P, 2, Ink.Light); break;
				case ELook::Missile: Stamp(P, M && M->Type == 11 ? TArrayView<const char* const>(Leaf) : TArrayView<const char* const>(Stone), 1, bIts); break;
				default: Dot(P, I % 4 == 0 ? 3 : 1, I % 2 ? Ink.Main : Ink.Light); break;
				}
			}
			break;
		}
		case ELook::Beam:
		{
			const float Front = Unit(T * 1.65f), Back = Unit((T - 0.48f) * 2.15f);
			Line(Flow(Back, 0, 0), Flow(Front, 0, 0), 6, Ink.Edge);
			Line(Flow(Back, 0, 0), Flow(Front, 0, 0), 3, Ink.Main);
			Line(Flow(Back, 0, 0), Flow(Front, 0, 0), 1, Ink.Light); break;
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
		case ELook::Shock: Bolt(A, Flow(Unit(T * 1.75f), 0, 0), int(T * 14), 39); break;
		case ELook::Static:
		{
			const FVector P = Flow(Unit(T * 1.9f), 0, 0);
			Ring(P, 15 + T * 63, 25 + T * 48, 2, Ink.Main);
			Bolt(P + FVector(-42, 0, 39), P + FVector(48, 0, -34), int(T * 12), 20); break;
		}
		case ELook::Growl: Ripples(3, 56, 48); if (T > 0.55f) Chips(9, 66, 76); break;
		case ELook::Sonic: Ripples(5, 73, 91); break;
		case ELook::Wave: Ripples(3, 88, 81); break;
		case ELook::Leer:
			for (int I : {-1, 1})
			{
				Dot(A + FVector(I * 22, 0, 37), 3, Ink.Light);
				Line(A + FVector(I * 22, 0, 37), Flow(Unit(T * 2.8f), I * 29, 25), 1, Ink.Main);
			}
			break;
		case ELook::Tail:
			for (int I = 0; I < 12; ++I)
			{
				const double Angle = (T * 1.5 - I * 0.047) * 2 * PI;
				Dot(A + FVector(FMath::Cos(Angle) * 89, 0, FMath::Sin(Angle) * 43 - 32), I < 5 ? 2 : 1, I % 2 ? Ink.Main : Ink.Light);
			}
			break;
		case ELook::Twister: case ELook::Gust:
			for (int I = 0; I < 28; ++I)
			{
				const float U = Unit(T * 1.5f);
				const double Angle = I * 0.57 + T * 17, Level = I / 27.0, Wide = 23 + Level * (Look == ELook::Twister ? 96 : 71);
				const FVector P = Flow(U, FMath::Cos(Angle) * Wide, Level * 170 - 72 + FMath::Sin(Angle) * 16);
				if (Look == ELook::Twister && I % 3 == 0) Stamp(P, Leaf, I % 2 + 1, bIts);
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
			for (int I = 0; I < 9; ++I)
			{
				const float U = Unit(T * 1.42f - I * 0.055f);
				Falling(At(26 * (I - 4) + (1 - U) * 74, (1 - U * U) * (180 + I % 3 * 46)), 1 + (I % 3 == 0));
			}
			break;
		case ELook::Quake: Ground(142, 11, T * 0.48f); break;
		case ELook::Tremor: Ground(102, 8, T * 0.48f); break;
		case ELook::Rise: Ground(82, 6, T * 0.48f); break;
		default:
		{
			const bool bGuard = Look == ELook::Guard, bUp = Look == ELook::Work || (M && M->OnSelf());
			const FVector P = bUp || bGuard ? A : B;
			if (bGuard || Look == ELook::Aura) Ring(P, 47 + Bell(T) * 44, 43 + Bell(T) * 36, bGuard ? 3 : 1, Ink.Main);
			for (int I = 0; I < 14; ++I)
			{
				const double Angle = I * 2.4 + T * (bGuard ? 10 : 3), U = FMath::Fmod(T + I * 0.09, 1.0);
				const FVector Q = P + FVector(FMath::Cos(Angle) * (bGuard ? 73 : 32 + U * 50), 0, bGuard ? FMath::Sin(Angle) * 65 : (U - 0.5) * (bUp ? 173 : -144));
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
