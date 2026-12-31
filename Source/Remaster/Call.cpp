// A call on the Xtransceiver, once the story has let it ring: the picture comes up out of static, everybody on it is seen, blinking and talking, and it switches off. Pictures and words: convert/call.py
#include "RemasterGame.h"
#include "Staging.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterCall, Log, All);
int CallRoom(int Zone, bool bOutside, const FDex& Dex); // BattleScreen.cpp

struct FCall : FStaging
{
	enum { HUGH = 3, MOM = 6, NOBODY = 7, SELF = -2, CLICK = 1364 };
	static constexpr float OPENS = 0.7f, SHUTS = 0.9f; static constexpr int HIGH = 150, CUT = 22; // seconds; how much of the pictures' 192 is shown, and from where
	struct FLine { int Who; TArray<FString> Words; }; TArray<int> Who; TArray<FLine> Lines; int At = -1, Own = -1, Room = 0; float Talked = 0;
	FCall(ARemasterGame& Game) : FStaging(Game) {}
	static FString NameOf(int W) { static const TCHAR* const N[] = { TEXT("Prof. Juniper"), TEXT("Rosa"), TEXT("Nate"), TEXT("Hugh"), TEXT("Cheren"), TEXT("Bianca"), TEXT("Mom"), TEXT("???") }; return N[W]; }
	bool Begin(int Number)
	{
		FString Text; const TSharedPtr<FJsonObject>* Q; const FString File = FPaths::ProjectDir() / TEXT("extracted/game/calls.json");
		if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data) || !Data) { UE_LOG(LogRemasterCall, Error, TEXT("extracted/game/calls.json is missing or broken: run convert/call.py")); return false; }
		if (!Data->TryGetObjectField(FString::FromInt(Number), Q)) { UE_LOG(LogRemasterCall, Warning, TEXT("call %d is not part of this yet"), Number); return false; }
		for (const auto& V : (*Q)->GetArrayField(TEXT("who"))) Who.Add(FMath::Clamp(int(V->AsNumber()), 0, int(NOBODY)));
		for (const auto& V : (*Q)->GetArrayField(TEXT("lines"))) { FLine& L = Lines.AddDefaulted_GetRef(); L.Who = FMath::Clamp(int(V->AsArray()[0]->AsNumber()), 0, int(NOBODY)); for (const auto& P : V->AsArray()[1]->AsArray()) L.Words.Add(P->AsString().Replace(TEXT("{w0}"), *G.Story.Name)); }
		if (!Who.Num() || !Lines.Num()) return false;
		const FString Me = G.Avatars.IsValidIndex(G.Avatar) ? G.Avatars[G.Avatar] : FString(); Own = Me == TEXT("Nate") ? 2 : Me == TEXT("Rosa") ? 1 : Me == TEXT("Lyra") ? 15 : -1; // the others have no picture for this in the ROM: they are seen as on the title
		G.FadeTo = 0; /* the story has put out the light for the call; here the field shows behind it */ Who.Add(SELF); Room = CallRoom(G.Zone, G.bOutside, G.Dex); G.Speaker->Play(CLICK); UE_LOG(LogRemasterCall, Display, TEXT("call %d, %d on it"), Number, Who.Num()); return true;
	}
	virtual bool Tick(float Seconds) override
	{
		Time += Seconds; Clock += Seconds; if (Step == 1) Talked += Seconds;
		switch (Step)
		{
		case 0: if (Time > OPENS + 0.35f) Go(1); return true;
		case 1: if (G.Pages.Num()) return true;
			if (++At < Lines.Num()) { G.Say(Lines[At].Words); G.TalkName = NameOf(Lines[At].Who); return true; }
			G.Speaker->Play(CLICK); Go(2); return true;
		default: return Time < SHUTS;
		}
	}
	virtual FShot Shot() const override { return {}; }
	virtual void Look(float) override {} // the field stays as it was, behind
	static int Hour() { const float H = HourNow(); return H >= 6 && H < 17 ? 0 : H >= 5 && H < 20 ? 1 : 2; } // day, evening, night
	static int Behind(int Place) { return Place < 2 ? Place : 2 + (Place - 2) * 3 + Hour(); } // Place: a room, a cave, town, woods, hills, the sea, desert

	void Pane(ARemasterHUD& On, int S, float X, float Y, int Wide, int W, float Static) const
	{
		const int Face = W == SELF ? Own : W, From = (128 - Wide) / 2; const bool bTalks = Step == 1 && Lines.IsValidIndex(At) && Lines[At].Who == W, bMoves = bTalks && G.Pages.IsValidIndex(G.Page) && G.Shown < G.Letters(G.Pages[G.Page]);
		const FLinearColor Aqua(0.04f, 0.83f, 0.75f), Night(0.008f, 0.015f, 0.025f); const float Light = Step != 1 || bTalks ? 1 : 0.62f;
		On.Panel(X - 3 * S, Y - 3 * S, Wide + 6, HIGH + 6, S, FIntVector4(4, 4, 4, 4), Night, bTalks ? Aqua : FLinearColor(0.02f, 0.16f, 0.16f));
		const int Place = Behind(W == SELF ? Room : W == HUGH ? 5 : W == NOBODY || W == 5 /* Bianca is out in Aspertia */ ? 2 : 0);
		On.Picture(TEXT("rooms"), TEXT("calls"), FIntRect(Place * 128 + From, CUT, Place * 128 + From + Wide, CUT + HIGH), X, Y, S, Light);
		if (Face >= 0)
		{
			const FIntPoint P(Face % 5 * 320, Face / 5 * 192); On.Picture(TEXT("faces"), TEXT("calls"), FIntRect(P.X + From, P.Y + CUT, P.X + From + Wide, P.Y + CUT + HIGH), X, Y, S, Light);
			const float Beat = FMath::Fmod(Clock + (Face + 1) * 0.83f, 3.1f); const int Eyes = Beat < 0.05f || (Beat > 0.12f && Beat < 0.17f) ? 1 : Beat < 0.12f ? 2 : 0, Turn = int(Clock * 9) & 3, Mouth = !bMoves ? 0 : Turn == 3 ? 1 : Turn;
			if (Eyes || Mouth) On.Picture(TEXT("faces"), TEXT("calls"), FIntRect(P.X + 128 + Eyes * 64, P.Y + Mouth * 64, P.X + 192 + Eyes * 64, P.Y + Mouth * 64 + 64), X + (32 - From) * S, Y + (66 - CUT) * S, S, Light);
		}
		else if (On.Self(G, X + Wide / 2.f * S, Y + HIGH * S, 2 * S, Wide / 2, 68, Light)) {}
		else if (UTexture2D* T = G.AvatarArt(-1)) On.DrawTexture(T, X + (Wide / 2 - 48) * S, Y + (HIGH - 96) * S, 96 * S, 96 * S, SOUTH * 3 / 24.f, 0, 1 / 24.f, 1, FLinearColor(Light, Light, Light));
		for (int y = 0; y < HIGH; y += 3) On.DrawRect(FLinearColor(0, 0, 0, 0.10f), X, Y + y * S, Wide * S, S); // the screen's own lines
		if (Static > 0) for (int y = 0; y < HIGH; y += 2) for (int x = 0; x < Wide;) { const int Long = FMath::RandRange(2, 14); if (FMath::FRand() < Static) { const float V = FMath::FRand() * 0.55f; On.DrawRect(FLinearColor(V * 0.75f, V, V, 1), X + x * S, Y + y * S, FMath::Min(Long, Wide - x) * S, 2 * S); } x += Long; }
		const FString Name = W == SELF ? G.Story.Name : NameOf(W); const int Tag = On.Wide(Name) + (bTalks ? 34 : 16);
		On.Slant(X, Y + (HIGH - 18) * S, Tag * S, 18, S, 7, bTalks ? Aqua : FLinearColor(0.008f, 0.015f, 0.025f, 0.9f)); On.Write(Name, X + 5 * S, Y + (HIGH - 17) * S, S, 99, 1, !bTalks);
		if (bTalks) for (int i = 0; i < 4; i++) { const int Up = bMoves ? 2 + FMath::RoundToInt(FMath::Abs(FMath::Sin(Clock * (9 + i * 2.3f) + i * 1.7f)) * 8) : 2; On.DrawRect(Night, X + (On.Wide(Name) + 9 + i * 4) * S, Y + (HIGH - 4 - Up) * S, 2 * S, Up * S); }
	}
	virtual void Draw(ARemasterHUD& On, int) override
	{
		const float W = On.Canvas->SizeX, H = On.Canvas->SizeY; const int S = FMath::Max(1, FMath::FloorToInt(FMath::Min(W / 480, H / 270))); const auto Ease = [](float T) { return 1 - FMath::Cube(1 - FMath::Clamp(T, 0.f, 1.f)); };
		const FLinearColor Aqua(0.04f, 0.83f, 0.75f), Night(0.008f, 0.015f, 0.025f, 0.98f); const int N = Who.Num(), Wide = N > 2 ? 108 : 128, All = N * Wide + (N - 1) * 10 + 20, One = 148, Tall = HIGH + 40;
		const float In = Ease(Clock / 0.35f), Out = Step == 2 ? Ease((Time - 0.35f) / 0.3f) : 0, Open = Step ? 1 : Ease((Time - 0.3f) / (OPENS - 0.3f)); On.DrawRect(FLinearColor(0, 0.004f, 0.008f, 0.72f * In * (1 - Out)), 0, 0, W, H);
		const float Mid = FMath::RoundToFloat(W / 2), Top = FMath::RoundToFloat((H - 270 * S) / 2) + 8 * S + FMath::RoundToFloat((1 - In) * 220) * S; const int Long = FMath::RoundToInt(FMath::Lerp(float(One), float(All), Open));
		if (Out > 0) // switched off: a line, then nothing
		{
			const int High = FMath::Max(2, FMath::RoundToInt(Tall * (1 - Out * 1.4f))), Now = FMath::RoundToInt(All * (1 - FMath::Max(0.f, Out - 0.7f) / 0.3f)); if (Now > 0) On.DrawRect(FMath::Lerp(FLinearColor(0.02f, 0.2f, 0.2f), FLinearColor(0.8f, 1, 0.97f), FMath::Pow(FMath::Min(1.f, Out * 1.4f), 5)) /* bright only once it is thin */, Mid - Now / 2 * S, Top + (Tall - High) / 2 * S, Now * S, High * S); return;
		}
		const float X = Mid - Long / 2 * S; On.Panel(X, Top, Long, Tall, S, FIntVector4(12, 12, 12, 12), Night, Aqua);
		for (int i = 0; i < 4; i++) On.DrawRect(Step ? Aqua : i <= int(Clock * 5) % 4 ? Aqua : FLinearColor(0.03f, 0.12f, 0.12f), X + (14 + i * 4) * S, Top + (15 - i * 2) * S, 3 * S, (3 + i * 2) * S); // how strong the signal is
		const FString Title = Step == 0 ? TEXT("Connecting...") : Step == 2 ? TEXT("Call ended") : TEXT("Xtransceiver"); On.Write(Title, X + 36 * S, Top + 4 * S, S, 99, 1, true);
		if (Step) { const FString Since = FString::Printf(TEXT("%d:%02d"), int(Talked) / 60, int(Talked) % 60); const float Right = X + (Long - 14) * S; On.Write(Since, Right - On.Wide(Since) * S, Top + 4 * S, S, 99, 1, true); if (Step == 1 && FMath::Frac(Talked) < 0.6f) On.Disc(Right - (On.Wide(Since) + 9) * S, Top + 12 * S, 3, S, FLinearColor(0.85f, 0.05f, 0.05f)); }
		if (Open >= 0.98f) for (int i = 0; i < N; i++) Pane(On, S, X + (10 + i * (Wide + 10)) * S, Top + 26 * S, Wide, Who[i], Step == 0 ? 1 - (Time - OPENS * 0.75f) / 0.5f : Step == 2 ? 0.35f + Time : 0);
	}
};
TUniquePtr<FStaging> FStaging::Call(ARemasterGame& G, int Number) { TUniquePtr<FCall> O = MakeUnique<FCall>(G); if (!O->Begin(Number)) return nullptr; return O; }
