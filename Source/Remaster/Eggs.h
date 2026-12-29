#pragma once

#include "Battle.h"

struct FDayCare
{
	TOptional<FMon> Resident[2];
	int Earned[2] = {};
	int Walked = 0, Seed = 0; // towards the next time the original asks; Seed: what the waiting Egg is made of, 0: none waits
};

// What the ROM knows about breeding: Breeding.cpp
struct FBreeding
{
	static constexpr int CYCLE = 257; // steps
	struct FEggKind { int Species, Form, Groups[2], Cycles; }; struct FRow { int Species, Form; TArray<int> Moves; };
	TMap<int, FEggKind> Kinds; TMap<int, int> Forms; TMap<int, FIntPoint> Child; TMap<int, FRow> Rows; TMap<int, TArray<int>> Machines; TArray<TArray<int>> Passed, Incense; TArray<int> Power; TMap<FString, FSaid> Words;
	const FEggKind& Kind(int Index) const; int At(int Species, int Form) const { const int* First = Form ? Forms.Find(Species) : nullptr; return First ? *First + Form - 1 : Species; }
	FString Word(const TCHAR* Key) const; static const TCHAR* Watch(int Steps); // which of the four hints
};
const FBreeding& Breeding();
