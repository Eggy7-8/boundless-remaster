// Which games there are, and reading one game's files: all of them, or nothing changes.
#include "Games.h"
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Misc/Base64.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterGames, Log, All);

static TConstArrayView<FGameKind> Kinds()
{
	static const FGameKind All[] = {
		{ BLACK2, UNOVA, 2, 0, TEXT("game"), TEXT("Black 2") }, { WHITE2, UNOVA, 2, 0, TEXT("game"), TEXT("White 2") },
		{ 21, UNOVA, 1, 1, TEXT("black"), TEXT("Black") }, { 20, UNOVA, 1, 1, TEXT("black"), TEXT("White") },
		{ 8, JOHTO, 1, 2, TEXT("johto"), TEXT("SoulSilver") }, { 7, JOHTO, 1, 2, TEXT("johto"), TEXT("HeartGold") },
		{ 4, KANTO, 1, 3, TEXT("kanto"), TEXT("FireRed") }, { 5, KANTO, 1, 3, TEXT("kanto"), TEXT("LeafGreen") },
		{ 3, HOENN, 1, 4, TEXT("hoenn"), TEXT("Emerald") }, { 12, SINNOH, 1, 5, TEXT("sinnoh"), TEXT("Platinum") },
		{ 250, STANDIN, 1, 99, TEXT("standin"), TEXT("the stand-in") } };
	return All;
}
const FGameKind* KindOf(int Game) { return Kinds().FindByPredicate([&](const FGameKind& K) { return K.Game == Game; }); }
const FGameKind* FirstOf(int Region) { return Kinds().FindByPredicate([&](const FGameKind& K) { return K.Region == Region; }); }

static bool Json(const FString& Path, FObj& Out) { FString Text; return FFileHelper::LoadFileToString(Text, *Path) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Out) && Out; }

// Both versions of a game share their files. Scenes, story and game.json are each game's own; the land past a map's end is numbered by zone and may be missing
bool ARemasterGame::ReadGame(int Game)
{
	const FGameKind* K = KindOf(Game); if (!K) return false; if (Data && Tale && Block == K->Block) return true;
	const FString From = FPaths::ProjectDir() / TEXT("extracted") / K->Folder; FObj NewData, NewTale, NewEdges, NewOver, Facts;
	const auto Has = [](const FObj& O, std::initializer_list<const TCHAR*> Keys) { for (const TCHAR* Key : Keys) if (!O->HasField(Key)) return false; return true; };
	if (!Json(From / TEXT("scenes.json"), NewData) || !Has(NewData, { TEXT("scenes"), TEXT("sprites"), TEXT("font"), TEXT("hero") }) || !Json(From / TEXT("story.json"), NewTale) || !Has(NewTale, { TEXT("scripts"), TEXT("texts"), TEXT("commands"), TEXT("shared"), TEXT("names") }) || !Json(From / TEXT("game.json"), Facts))
	{
		UE_LOG(LogRemasterGames, Error, TEXT("the files of %s are missing or broken, in extracted/%s"), K->Name, K->Folder); return false;
	}
	const FObj Scenes = NewData->GetObjectField(TEXT("scenes")); bool bGood = true; FGameInfo NewInfo;
	const auto Spot = [&](const TCHAR* Key, FSpot& Out) { const TArray<TSharedPtr<FJsonValue>>* V; if (!Facts->TryGetArrayField(Key, V) || V->Num() != 3) { bGood = false; return; } Out = { (int)(*V)[0]->AsNumber(), { (int)(*V)[1]->AsNumber(), (int)(*V)[2]->AsNumber() } }; bGood &= Scenes->HasField(FString::FromInt(Out.Zone)); };
	Spot(TEXT("start"), NewInfo.Start); Spot(TEXT("rest"), NewInfo.Rest); Spot(TEXT("port"), NewInfo.Port);
	if (!bGood) { UE_LOG(LogRemasterGames, Error, TEXT("extracted/%s/game.json names a place that there is not"), K->Folder); return false; }
	Facts->TryGetNumberField(TEXT("begin"), NewInfo.Begin); Facts->TryGetNumberField(TEXT("desk"), NewInfo.Desk); Facts->TryGetStringField(TEXT("rival"), NewInfo.Rival);
	if (!Json(From / TEXT("edges.json"), NewEdges)) UE_LOG(LogRemasterGames, Warning, TEXT("no land past the maps' ends: run convert/edges.py"));
	if (!Json(From / TEXT("over.json"), NewOver)) UE_LOG(LogRemasterGames, Warning, TEXT("no way over another: run convert/overpass.py"));

	Data = NewData; Tale = NewTale; Edges = NewEdges; Crossings = NewOver; Info = NewInfo; Block = K->Block;
	StoryFiles.Reset(); for (const auto& P : Tale->GetObjectField(TEXT("scripts"))->Values) FBase64::Decode(P.Value->AsString(), StoryFiles.Add(FCString::Atoi(*FString(P.Key))).Code);
	Commands.Reset(); for (const auto& P : Tale->GetObjectField(TEXT("commands"))->Values) { const auto& V = P.Value->AsArray(); Commands.Add(FCString::Atoi(*FString(P.Key)), { V[0]->AsString(), V[1]->AsString() }); }
	const FObj Letters = Data->GetObjectField(TEXT("font")); const auto& C = Letters->GetArrayField(TEXT("cell")); Cell = { (int)C[0]->AsNumber(), (int)C[1]->AsNumber() };
	Font.Reset(); for (const auto& P : Letters->GetObjectField(TEXT("chars"))->Values) { const auto& V = P.Value->AsArray(); Font.Add((TCHAR)FCString::Atoi(*FString(P.Key)), { (int)V[0]->AsNumber(), (int)V[1]->AsNumber(), (int)V[2]->AsNumber() }); }
	SeasonMats.Reset(); const auto Seasons = [&](const FObj& O) { for (const auto& P : O->Values) { TArray<FString>& List = SeasonMats.Add(FString(P.Key)); for (const auto& V : P.Value->AsArray()) List.Add(V->AsString()); } };
	if (const FObj* Own; Data->TryGetObjectField(TEXT("seasons"), Own)) Seasons(*Own); if (FObj New; Json(FPaths::ProjectDir() / TEXT("extracted/hd/seasons.json"), New)) Seasons(New);
	ReadFieldItems(); UE_LOG(LogRemasterGames, Display, TEXT("the files of %s: %d zones"), K->Name, Scenes->Values.Num()); return true;
}

int ARemasterGame::Ours(int Sprite) const { return Data->GetObjectField(TEXT("sprites"))->HasField(FString::FromInt(Mine(Sprite))) ? Mine(Sprite) : Sprite; }
