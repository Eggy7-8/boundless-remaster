#include "Sound.h"
#include "Async/Async.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterSound, Log, All);

void USpeaker::Begin(AActor* Owner)
{
	FString Text; TSharedPtr<FJsonObject> D;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("extracted/sound/sound.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), D)) { UE_LOG(LogRemasterSound, Error, TEXT("no sound: run convert/sound.py")); return; }
	for (const auto& P : D->GetObjectField(TEXT("loops"))->Values) { const auto& V = P.Value->AsArray(); Loops.Add(FCString::Atoi(*FString(P.Key)), { (int)V[0]->AsNumber(), (int)V[1]->AsNumber() }); }
	for (const auto& P : D->GetObjectField(TEXT("moves"))->Values) Moves.Add(FCString::Atoi(*FString(P.Key)), (int)P.Value->AsNumber());
	Shower.Clip = Get(TEXT("rain"), false); SetSampleRate(RATE); NumChannels = 2; Duration = INDEFINITELY_LOOPING_DURATION; bLooping = true; SoundGroup = SOUNDGROUP_Music;
	Voice = UGameplayStatics::SpawnSound2D(Owner, this, 1, 1, 0, nullptr, false, true);
}

void USpeaker::End() { if (IsValid(Voice.Get())) Voice->Stop(); Voice = nullptr; }

USpeaker::FHeld USpeaker::ReadClip(const FString& Path)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(LoadSoundClip);
	TArray<uint8> File; FHeld C;
	if (FFileHelper::LoadFileToArray(File, *Path, FILEREAD_Silent) && File.Num() > 48) { C = MakeShared<FClip, ESPMode::ThreadSafe>(); C->Data.SetNumUninitialized((File.Num() - 44) / 4 * 2); FMemory::Memcpy(C->Data.GetData(), File.GetData() + 44, C->Data.Num() * 2); } // convert/sound.py writes a plain 44 byte head
	return C;
}

USpeaker::FHeld USpeaker::Get(const FString& Name, bool bKeep)
{
	if (bKeep) if (const FHeld* K = Kept.Find(Name)) return *K;
	FHeld C = ReadClip(FPaths::ProjectDir() / TEXT("extracted/sound") / Name + TEXT(".wav"));
	if (!C && Loops.Num()) UE_LOG(LogRemasterSound, Warning, TEXT("no sound %s"), *Name);
	if (bKeep) Kept.Add(Name, C);
	return C;
}

void USpeaker::WarmMusic(int Id)
{
	if (Id == WarmedId) return;
	WarmedClip = TFuture<FHeld>(); WarmedId = -1;
	if (Id < 0) return;
	{ FScopeLock Hold(&Lock); if (Id == (Goal == 0 ? Next.Id : Now.Id)) return; }
	WarmedId = Id;
	const FString Path = FPaths::ProjectDir() / TEXT("extracted/sound") / FString::FromInt(Id) + TEXT(".wav");
	WarmedClip = Async(EAsyncExecution::ThreadPool, [Path] { return ReadClip(Path); });
}

void USpeaker::Music(int Id, bool bGoOn, float Out, bool bBoth)
{
	{ FScopeLock Hold(&Lock); if (Id == (Goal == 0 ? Next.Id : Now.Id)) return; }
	FVoice V; V.Id = Id;
	if (Id == WarmedId && WarmedClip.IsValid() && WarmedClip.IsReady())
	{
		V.Clip = WarmedClip.Consume(); WarmedId = -1;
		if (!V.Clip && Loops.Num()) UE_LOG(LogRemasterSound, Warning, TEXT("no sound %d"), Id);
	}
	else if (Id >= 0) V.Clip = Get(FString::FromInt(Id), false);
	if (V.Clip) { const FIntPoint* L = Loops.Find(Id); V.Clip->To = L ? FMath::Min(L->Y, V.Clip->Frames()) : 0; V.Clip->From = L ? L->X : 0; }
	UE_LOG(LogRemasterSound, Display, TEXT("tune %d"), Id);
	FScopeLock Hold(&Lock); if (Now.Id >= 0) Left.Add(Now.Id, Now.At);
	if (bGoOn && V.Clip) V.At = Left.FindRef(Id) % FMath::Max(1, V.Clip->Frames());
	Next = V; bBlend = bBoth; Goal = 0; Step = 1 / FMath::Max(1.f, Out * RATE);
}

float USpeaker::Add(FHeld Clip, bool bJingle, int Stop, float Fade, float Loud)
{
	if (!Clip) return 0;
	FVoice V; V.Clip = Clip; if (Stop < Clip->Frames()) V.Stop = Stop; V.Fade = Fade * RATE; V.Loud = Loud; FScopeLock Hold(&Lock);
	if (bJingle) Jingle = V; else { if (Voices.Num() > 11) Voices.RemoveAt(0); Voices.Add(V); }
	return float(V.Stop ? V.Stop : Clip->Frames()) / RATE;
}

float USpeaker::Play(int Id, bool bJingle, float Long, float Loud) { UE_LOG(LogRemasterSound, Verbose, TEXT("sound %d"), Id); return Add(Get(FString::FromInt(Id), true), bJingle, Long * RATE, 0.06f, Loud); }
float USpeaker::Move(int Move) { const int* Id = Moves.Find(Move); if (!Id) return 0; UE_LOG(LogRemasterSound, Verbose, TEXT("sound %d of move %d"), *Id, Move); return Add(Get(FString::FromInt(*Id), true), false, MOVE_LONG * RATE); }
float USpeaker::Cry(int Index) { UE_LOG(LogRemasterSound, Verbose, TEXT("cry %d"), Index); return Add(Get(FString::Printf(TEXT("cry%d"), Index), true), false); }

int32 USpeaker::OnGeneratePCMAudio(TArray<uint8>& Out, int32 Samples) // on the audio thread
{
	const int Frames = Samples / 2; const int Start = Out.Num(); Out.AddZeroed(Frames * 4); int16* To = (int16*)(Out.GetData() + Start); FScopeLock Hold(&Lock); Made.fetch_add(Frames, std::memory_order_relaxed);
	const float Tunes = MusicGain, Effects = EffectGain;
	for (int i = 0; i < Frames; i++)
	{
		float L = 0, R = 0; const auto Take = [&](FVoice& V, float Gain) { const int16* D = V.Clip->Data.GetData() + V.At * 2; L += D[0] * Gain; R += D[1] * Gain; V.At++; };
		if (Jingle.Clip)
		{
			if (Goal == 0) { Now = Next; Next = FVoice(); Goal = 1; }
			Take(Jingle, Effects); if (Jingle.At >= Jingle.Clip->Frames()) { Jingle = FVoice(); Volume = 0; Step = 1 / (0.5f * RATE); }
		}
		else
		{
			Volume = Volume < Goal ? FMath::Min(Goal, Volume + Step) : FMath::Max(Goal, Volume - Step);
			if (Goal == 0 && (Volume <= 0 || !Now.Clip)) { Now = Next; Next = FVoice(); Volume = Goal = 1; }
			const auto Tune = [&](FVoice& V, float Gain) { if (!V.Clip) return; Take(V, Gain * Tunes); if (V.Clip->To && V.At >= V.Clip->To) V.At = V.Clip->From; else if (V.At >= V.Clip->Frames()) V.Clip.Reset(); };
			const bool bTwo = bBlend && Goal == 0; Tune(Now, bTwo ? FMath::Sqrt(Volume) : Volume); if (bTwo) Tune(Next, FMath::Sqrt(1 - Volume));
		}
		for (int k = Voices.Num() - 1; k >= 0; k--) { FVoice& V = Voices[k]; Take(V, V.Loud * (V.Stop ? Effects * FMath::Min(1.f, (V.Stop - V.At) / V.Fade) : Effects)); if (V.At >= (V.Stop ? V.Stop : V.Clip->Frames())) Voices.RemoveAt(k); }
		if (Shower.Clip && (Heard > 0 || Wet > 0)) { const float Goes = Wet; Heard = FMath::FInterpConstantTo(Heard, Goes, 1, 5.f / RATE); Take(Shower, Heard * Effects); if (Shower.At >= Shower.Clip->Frames()) Shower.At = 0; }
		To[i * 2] = (int16)FMath::Clamp(L, -32767.f, 32767.f); To[i * 2 + 1] = (int16)FMath::Clamp(R, -32767.f, 32767.f);
	}
	return Frames * 2;
}

bool USpeaker::Check()
{
	const auto Ramp = [](int From, int Count) { FHeld C = MakeShared<FClip, ESPMode::ThreadSafe>(); for (int i = 0; i < Count; i++) { C->Data.Add(From + i); C->Data.Add(-From - i); } return C; };
	{ FScopeLock Hold(&Lock); Now.Id = 5; Now.Clip = Ramp(100, 12); Now.Clip->From = 4; Now.Clip->To = 10; Volume = Goal = Step = 1; } Add(Ramp(1000, 2), false); TArray<uint8> Out; OnGeneratePCMAudio(Out, 40);
	const int Want[] = { 1100, 1102, 102, 103, 104, 105, 106, 107, 108, 109, 104, 105, 106, 107, 108, 109, 104, 105, 106, 107 }; const int16* Got = (const int16*)Out.GetData(); int Bad = 0;
	for (int i = 0; i < 20; i++) Bad += Got[i * 2] != Want[i] || Got[i * 2 + 1] != -Want[i];
	Out.Reset(); Add(Ramp(500, 3), true); OnGeneratePCMAudio(Out, 6); Got = (const int16*)Out.GetData(); {
		FScopeLock Hold(&Lock); Bad += Got[0] != 500 || Got[4] != 502 || Now.At != 8;
		Next.Id = 6; Next.Clip = Ramp(16000, 12); Volume = 1; Goal = 0; Step = 1 / (0.4f * RATE);
	}
	Out.Reset(); Add(Ramp(600, 3), true); OnGeneratePCMAudio(Out, 10); Got = (const int16*)Out.GetData();
	{
		FScopeLock Hold(&Lock); Bad += Got[4] != 602 || Got[6] != 0 || Got[8] != 1 || Now.Id != 6 || Now.At != 2 || Next.Clip.IsValid();
		Now = FVoice(); Volume = Goal = 1;
		Shower.Clip = Ramp(100, 3); Heard = Wet = 1;
	}
	Out.Reset(); OnGeneratePCMAudio(Out, 8); Got = (const int16*)Out.GetData();
	{
		FScopeLock Hold(&Lock); Bad += Got[0] != 100 || Got[4] != 102 || Got[6] != 100; Shower = FVoice(); Heard = Wet = 0; // the rain goes round
	}
	Add(Ramp(20000, 9), false, 4); Bad += Voices.Num() != 1; Out.Reset(); OnGeneratePCMAudio(Out, 10); Got = (const int16*)Out.GetData(); Bad += !Got[0] || Got[0] > 20000 * 4 / (MOVE_FADE * RATE) + 1 || Got[8] || Voices.Num(); /* a long one fades and ends */ UE_LOG(LogRemasterSound, Display, TEXT("sound check: %d wrong"), Bad); return !Bad;
}
