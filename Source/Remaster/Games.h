// The games one save can hold. A game's numbers of zones, script files, texts and people are its block * BLOCK + its own; Unova's sequels are block 0 and keep theirs.
#pragma once
#include "CoreMinimal.h"

constexpr int BLOCK = 100000;
enum ERegion { UNOVA, JOHTO, KANTO, HOENN, SINNOH, STANDIN = 99 };
struct FGameKind { int Game, Region, Part, Block; const TCHAR *Folder, *Name; }; // Game: the games' own version number; Part: 1 before 2, in Unova; Folder: in extracted/
const FGameKind* KindOf(int Game); // nothing: no game of this number
const FGameKind* FirstOf(int Region); // the one a journey there begins with; nothing: no such region
enum class EAccess : uint8 { NotMade, New, Going, Open, Broken }; // a region's state, worked out from the save: Regions.cpp. Open: its Champion, so that Pokemon and things may come along
struct FSpot { int Zone = 0; FIntPoint At = FIntPoint::ZeroValue; };
struct FGameInfo { FSpot Start, Rest, Port; int Begin = 0, Desk = -1; FString Rival; }; // game.json. Begin: the script a new game starts with; Desk: who sends travellers on, at the Port
