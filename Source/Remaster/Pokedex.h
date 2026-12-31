// What the Pokedex knows (extracted/game/dex.json); read in Pokedex.cpp.
#pragma once
#include "RemasterGame.h"

struct FPokedex
{
	struct FEntry { int Of = 0; FString Kind, Height, Weight, Said; float Metres() const { FString Feet, Inches; return Height.Split(TEXT("'"), &Feet, &Inches) ? FCString::Atoi(*Feet) * 0.3048f + FCString::Atoi(*Inches) * 0.0254f : 1; } }; // Of: whose form it is, or itself
	TMap<int, FEntry> Entries; TArray<int> Lists[2]; TMap<int, int> Icons; TArray<FString> Unknown; TMap<FString, FString> Words; // Icons: by Pokemon, their place in ui/dexmini.png
	TSet<int> Kinds(const TSet<int>& Some) const { TSet<int> R; for (const int I : Some) if (const FEntry* E = Entries.Find(I)) R.Add(E->Of); return R; }
	int Shown(const FStory& S, int Kind) const // the one of its forms the player knows best; 0: never seen
	{
		for (const TSet<int>* Some : { &S.Caught, &S.Seen })
		{
			if (Some->Contains(Kind)) return Kind;
			for (const int I : *Some) if (const FEntry* E = Entries.Find(I)) if (E->Of == Kind) return I;
		}
		return 0;
	}
	int Number(int List, int At) const { return At + List; } // Unova's begins with 000
};
