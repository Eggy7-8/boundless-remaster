// The logo when the game starts, as a studio's: the box slams in, BOUND is cut out of it, and LESS breaks out through its side. Pictures and sound: convert/boot.py.
#include "RemasterGame.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"

namespace
{
constexpr float SLAM = 0.45f, SWEEP = 0.75f, SWEPT = 1.10f, BURST = 1.55f, LEAVES = 3.35f, ENDS = 3.85f; // the first four as in convert/boot.py
constexpr int STING = 90000;
float Part(float T, float From, float To) { return FMath::Clamp((T - From) / (To - From), 0.f, 1.f); }
float Out(float T) { return 1 - FMath::Cube(1 - T); }
}

void ARemasterGame::PlayBoot(float Seconds)
{
	if (Boot == 0) Speaker->Play(STING);
	Boot += Seconds;
	if (Boot < ENDS && !(Boot > 0.2f && (Confirm() || Cancel() || Pressed(TEXT("Gamepad_Special_Right"), TEXT("Escape")) || Pressed(TEXT("SpaceBar"), NAME_None)))) return;
	Speaker->Hush(); Boot = -1; Title();
}

void ARemasterHUD::DrawBoot(const ARemasterGame& G)
{ const TGuardValue<bool> AsIs(bPlain, true);
	const float W = Canvas->SizeX, H = Canvas->SizeY, T = G.Boot, Hit = T > BURST ? FMath::Exp(-(T - BURST) * 5) : 0, Knock = T > SLAM ? FMath::Exp(-(T - SLAM) * 12) : 0;
	const FLinearColor Blue(FColor::FromHex(TEXT("1092E3"))), Navy(FColor::FromHex(TEXT("141B2B"))), White(FLinearColor::White); const auto Faint = [](FLinearColor C, float A) { C.A = A; return C; };
	DrawRect(Navy, 0, 0, W, H);
	const float Square = H / 22.5f; for (float X = FMath::Fmod(W / 2, Square); X < W; X += Square) DrawRect(Faint(Blue, 0.07f + 0.30f * Hit), X, 0, FMath::Max(1.f, H / 1080), H); for (float Y = 0; Y < H; Y += Square) DrawRect(Faint(Blue, 0.07f + 0.30f * Hit), 0, Y, W, FMath::Max(1.f, H / 1080));

	UTexture2D *Fill = Art(TEXT("boot_fill")), *Bound = Art(TEXT("boot_bound")), *Less = Art(TEXT("boot_less")); if (!Fill || !Bound || !Less) return;
	const float Strain = T > SWEPT && T < BURST ? FMath::Square(Part(T, SWEPT, BURST)) : 0; // the box can hardly hold it
	const float Lw = FMath::Min(W * 0.56f, H * 0.98f) * (1 + 0.035f * Part(T, BURST, ENDS)), One = Lw / 2048, Tall = 512 * One, Shake = H * (0.010f * Hit + 0.007f * Knock + 0.0035f * Strain);
	const float X = (W - Lw) / 2 + FMath::Sin(T * 97) * Shake, Y = (H - 356 * One) / 2 + FMath::Sin(T * 131) * Shake;
	const auto Put = [&](UTexture2D* P, float Dx, FLinearColor Ink, float To = 1) { if (To > 0) DrawTexture(P, X + Dx, Y, Lw * To, Tall, 0, 0, To, 1, Ink); };

	const float In = Part(T, SLAM - 0.22f, SLAM), Far = -(X + Lw) * (1 - In * In); if (In <= 0) return;
	if (In < 1) for (int i = 0; i < 7; i++) DrawRect(Faint(i % 3 ? Blue : White, 0.5f), X + Far - W * 0.5f, Y + (30 + i * 47) * One, W * 0.5f + 60 * One, (i % 2 ? 5 : 12) * One); // the wind behind it
	if (T > BURST)
	{
		const float Go = Part(T, BURST, BURST + 0.22f), Over = FMath::Sin(Part(T, BURST + 0.16f, BURST + 0.5f) * PI) * 26 * One; // a little too far, and back
		Put(Less, (Out(Go) - 1) * 800 * One + Over, White);
		for (int i = 0; i < 16; i++) // splinters, flying off along the box's slant
		{
			const float R = FMath::Frac(FMath::Sin(i * 12.9f) * 43758.5f), Q = FMath::Frac(FMath::Sin(i * 78.2f) * 43758.5f), Fly = Out(Part(T, BURST, BURST + 0.5f + R * 0.4f)), Side = (8 + 22 * Q) * One * (1 - Fly);
			if (Side > 0.5f) DrawRect(i % 3 ? Blue : White, X + (1250 + Fly * (300 + 900 * R)) * One, Y + (178 + (Q - 0.5f) * (260 + 620 * Fly)) * One, Side * 2.4f, Side);
		}
	}
	const float Cut = Part(T, SWEEP, SWEPT);
	Put(Fill, Far, Cut > 0 ? Navy : Blue); // behind the letters' holes, so that LESS comes out from behind the box
	if (Cut > 0)
	{
		Put(Bound, 0, Blue, Cut * 0.64f);
		if (Cut < 1) { const float At = X + Cut * 0.64f * Lw, Size = 0.64f * Lw * (1 - Cut); DrawTexture(Fill, At, Y, Size, Tall, Cut * 0.64f, 0, 0.64f * (1 - Cut), 1, Blue); DrawRect(White, At - 5 * One, Y - 26 * One, 10 * One, 408 * One); DrawRect(Faint(White, 0.25f), At - 40 * One, Y - 10 * One, 36 * One, 376 * One); } // the light that cuts
	}
	if (Knock > 0.02f) Put(Fill, 0, Faint(White, 0.7f * Knock));
	if (Hit > 0.02f) DrawRect(Faint(White, 0.45f * Hit * Hit), 0, 0, W, H);
	DrawRect(FLinearColor(0, 0, 0, Part(T, LEAVES, ENDS - 0.05f)), 0, 0, W, H);
}
