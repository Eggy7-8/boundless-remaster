// Plays the ROM's music, effects and cries (extracted/sound, made by convert/sound.py), mixed by itself so that tunes loop to the sample.
#pragma once
#include "CoreMinimal.h"
#include "Async/Future.h"
#include "Sound/SoundWaveProcedural.h"
#include <atomic>
#include "Sound.generated.h"

// The ROM's numbers. A tune of -1 is silence, 0 the title's
enum { TUNE_TITLE = 0, TUNE_WILD = 1128, TUNE_TRAINER = 1130, TUNE_LEADER = 1132, TUNE_RIVAL = 1133, TUNE_PINCH = 1146, TUNE_WON = 1148, TUNE_BEAT = 1149, TUNE_BEAT_LEADER = 1150, JINGLE_LEVEL = 1301, JINGLE_CAUGHT = 1304, JINGLE_BADGE = 1306, SE_PAGE = 1351, SE_MOVE = 1352, SE_YES = 1356, SE_NO = 1361, SE_OPEN = 1364, SE_SAVE = 1368, SE_BUMP = 1370,
	SE_STRONG = 1379, SE_HIT = 1380, SE_WEAK = 1381, SE_THROW = 1382, SE_INTO = 1383, SE_OUT = 1384, SE_FLEE = 1386, SE_SHAKE = 1387, SE_FAINT = 1388, SE_EXP = 1389, SE_EXP_FULL = 1390, SE_HEAL = 1391, SE_DOOR = 1669, SE_DOOR_SHUT = 1670, SE_STAMP = 2224 };

UCLASS()
class USpeaker : public USoundWaveProcedural
{
	GENERATED_BODY()
public:
	static constexpr int RATE = 32728; static constexpr float MOVE_LONG = 1.5f, MOVE_FADE = 0.5f;
	void Begin(AActor* Owner); void End();
	void Music(int Id, bool bGoOn = false, float Out = 0.4f, bool bBoth = false); // bGoOn: where it was when it last stopped; Out: seconds the old one takes to fade; bBoth: the new one rises meanwhile
	void WarmMusic(int Id);
	bool IsMusicReady() const { return !WarmedClip.IsValid() || WarmedClip.IsReady(); }
	float Play(int Id, bool bJingle = false, float Long = 0, float Loud = 1); // how many seconds it lasts; the music waits for a jingle. Long: cut off after so many seconds
	float Cry(int Index);
	void Loud(int Tunes, int Effects) { MusicGain = Tunes * Tunes / 100.f; EffectGain = Effects * Effects / 100.f; } // the options: 0 to 10
	void Hush() { FScopeLock Hold(&Lock); Voices.Reset(); } // cuts all effects off
	void Dim(float To, float Seconds) { FScopeLock Hold(&Lock); if (Goal != 0) { Goal = To; Step = 1 / FMath::Max(1.f, Seconds * RATE); } } // the music, until it is told otherwise; To is above 0
	float Move(int Move); // at most MOVE_LONG seconds: some of the ROM's go on for 5, long after our show is over
	void Rain(float Loud) { Wet = Loud; } // 0 to 1, as the rain outside
	virtual int32 OnGeneratePCMAudio(TArray<uint8>& Out, int32 Samples) override;
	bool Check(); // that a loop has no gap and a jingle holds the tune
	std::atomic<int64> Made{0}; // frames, so far
private:
	std::atomic<float> MusicGain{1.f}, EffectGain{1.f};
	UPROPERTY() TObjectPtr<class UAudioComponent> Voice; // held, or the garbage collector ends the sound after a minute
	struct FClip { TArray<int16> Data; int From = 0, To = 0; int Frames() const { return Data.Num() / 2; } }; using FHeld = TSharedPtr<FClip, ESPMode::ThreadSafe>; // From, To: the loop
	struct FVoice { FHeld Clip; int Id = -1, At = 0, Stop = 0; float Fade = 1, Loud = 1; }; // Stop: the frame it has faded out by, or 0; Fade: how many frames that takes
	static FHeld ReadClip(const FString& Path);
	int WarmedId = -1; TFuture<FHeld> WarmedClip;
	FHeld Get(const FString& Name, bool bKeep); float Add(FHeld Clip, bool bJingle, int Stop = 0, float Fade = MOVE_FADE, float Loud = 1);
	TMap<FString, FHeld> Kept; TMap<int, FIntPoint> Loops; TMap<int, int> Moves, Left; // Left: where each tune was
	FCriticalSection Lock; FVoice Now, Next, Jingle; TArray<FVoice> Voices; float Volume = 1, Goal = 1, Step = 1; bool bBlend = false; // the music's; under Lock
	FVoice Shower; std::atomic<float> Wet{0}; float Heard = 0; // the rain's
};
