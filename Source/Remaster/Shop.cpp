// The clerk's counter, stock and Bag sales.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterShop, Log, All);

namespace
{
constexpr int MAX_STACK = 999, MAX_CASH = MAX_int32 / 2;

int Price(const FDex::FGood& Good, bool bSell)
{
	if (!bSell) return Good.Price;
	return (Good.Pocket == 2 || Good.Pocket == 4) ? 0 : Good.Price / 2;
}

int StackSpace(const FDex::FGood& Good, int Owned)
{
	return FMath::Max(0, (Good.Pocket == 2 || Good.Pocket == 4 ? 1 : MAX_STACK) - Owned);
}

int Limit(const FStory& Story, int Item, const FDex::FGood& Good, bool bSell)
{
	const int Cost = Price(Good, bSell), Owned = Story.Bag.FindRef(Item);
	if (Cost <= 0) return 0;
	return bSell ? FMath::Min(Owned, (MAX_CASH - Story.Money) / Cost)
		: FMath::Min(StackSpace(Good, Owned), Story.Money / Cost);
}

bool Trade(FStory& Story, int Item, const FDex::FGood& Good, bool bSell, int Count)
{
	if (Count <= 0 || Count > Limit(Story, Item, Good, bSell)) return false;
	const int Change = bSell ? -Count : Count;
	Story.Money -= Change * Price(Good, bSell);
	int& Owned = Story.Bag.FindOrAdd(Item);
	Owned += Change;
	if (!Owned) Story.Bag.Remove(Item);
	return true;
}
}

void ARemasterGame::CheckShop()
{
	FStory Test;
	const FDex::FGood Good{ 0, 110, 0, 0, 0, 0, 0 }, Key{ 4, 110, 0, 0, 0, 0, 0 };
	const int Item = 1;
	int Bad = 0;
	const auto Is = [&](bool bOK, const TCHAR* What) { if (!bOK) { Bad++; UE_LOG(LogRemasterShop, Error, TEXT("%s"), What); } };
	Test.Money = 225;
	Is(!Trade(Test, Item, Good, false, 3) && Test.Money == 225 && !Test.Bag.Num(), TEXT("unaffordable purchase changes nothing"));
	Is(Trade(Test, Item, Good, false, 2) && Test.Money == 5 && Test.Bag.FindRef(Item) == 2, TEXT("buy two"));
	Is(!Trade(Test, Item, Good, true, 3) && Test.Money == 5 && Test.Bag.FindRef(Item) == 2, TEXT("cannot sell more than owned"));
	Is(Trade(Test, Item, Good, true, 2) && Test.Money == 115 && !Test.Bag.Num(), TEXT("sell two at half price"));
	Test.Bag.Add(Item, MAX_STACK);
	Is(!Trade(Test, Item, Good, false, 1) && Test.Money == 115 && Test.Bag.FindRef(Item) == MAX_STACK, TEXT("full stack"));
	Is(!Trade(Test, Item, Key, true, 1) && Test.Money == 115 && Test.Bag.FindRef(Item) == MAX_STACK, TEXT("key items cannot be sold"));
	UE_LOG(LogRemasterShop, Display, TEXT("shop check: %d wrong"), Bad);
}

void ARemasterGame::OpenShop(int Id, int Person)
{
	constexpr int BadgeMart = 0xFF, FixedMarts = 26, FirstFixed = 6;
	ShopStock.Reset();
	ShopClerk = 0;
	if (const FFigure* F = Who(Person))
	{
		ShopClerk = F->Sprite;
		const FIntPoint Size(FMath::RoundToInt(F->Size.X * 16), FMath::RoundToInt(F->Size.Y * 16));
		const int Frame = F->Frames >= 12 ? 3 : 2;
		ClerkFrame = FIntRect(Frame * Size.X, 0, (Frame + 1) * Size.X, Size.Y);
	}
	if (ShopData.IsValid() && (Id == BadgeMart || (Id >= 0 && Id < FixedMarts)))
	{
		const auto& Badges = ShopData->GetArrayField(TEXT("badges"));
		const auto& Stock = ShopData->GetArrayField(TEXT("stock"));
		const int Badge = Story.Badges.Num();
		const int File = Id == BadgeMart ? (Badges.IsValidIndex(Badge) ? Badges[Badge]->AsNumber() : INDEX_NONE) : FirstFixed + Id;
		if (Stock.IsValidIndex(File))
			for (const auto& V : Stock[File]->AsArray())
			{
				const int Item = V->AsNumber();
				if (Item > 0 && Dex.Goods.IsValidIndex(Item) && Dex.Items.IsValidIndex(Item) && Price(Dex.Goods[Item], false) > 0)
					ShopStock.Add(Item);
			}
		UE_LOG(LogRemasterShop, Display, TEXT("clerk stock: %d rows, %d badges"), ShopStock.Num(), Badge);
	}
	if (!ShopStock.Num()) UE_LOG(LogRemasterShop, Warning, TEXT("no stock for this clerk; run convert/shop.py with the ROM"));
	OnShow = EScreen::Shop;
	ShopCounter();
}

void ARemasterGame::ShopCounter()
{
	bShopCounter = true;
	ShopCount = 0;
	Question(EAsk::Shop, FString(), { TEXT("Buy"), TEXT("Sell"), TEXT("Cancel") }, 2);
}

TArray<int> ARemasterGame::ShopGoods() const
{
	TArray<int> List = bShopSell ? Goods(ShopPocket) : ShopStock;
	if (bShopSell) List.Sort();
	return List;
}

int ARemasterGame::ShopPrice(int Item) const { return Price(Dex.Goods[Item], bShopSell); }

void ARemasterGame::AnswerShop(EAsk What)
{
	if (What == EAsk::Shop)
	{
		if (Chosen == 2) { OnShow = EScreen::None; return; }
		bShopCounter = false;
		bShopSell = Chosen == 1;
		ShopRow = ShopTop = ShopPocket = 0;
		if (!bShopSell && !ShopStock.Num()) Say({ TEXT("Stock is unavailable.") });
		return;
	}
	if (Chosen == 0)
	{
		if (Trade(Story, ShopItem, Dex.Goods[ShopItem], bShopSell, ShopCount))
		{
			UE_LOG(LogRemasterShop, Display, TEXT("%s %d; owned %d, money %d"), bShopSell ? TEXT("sold") : TEXT("bought"), ShopCount, Story.Bag.FindRef(ShopItem), Story.Money);
			Say({ bShopSell ? TEXT("Sale complete.") : TEXT("Purchase complete.") });
		}
		else Say({ TEXT("The trade could not be completed.") });
	}
	ShopCount = 0;
}

void ARemasterGame::PlayShop(int Along, int Across)
{
	if (ShopCount)
	{
		const int Most = Limit(Story, ShopItem, Dex.Goods[ShopItem], bShopSell);
		ShopCount = FMath::Clamp(ShopCount - Along + Across * 10, 1, Most);
		if (Cancel()) ShopCount = 0;
		else if (Confirm()) Question(EAsk::Trade, FString(), { TEXT("Yes"), TEXT("No") }, 1, 1);
		return;
	}

	if (Cancel()) return ShopCounter();
	if (bShopSell && Across)
	{
		ShopPocket = (ShopPocket + Across + 5) % 5;
		ShopRow = ShopTop = 0;
	}
	const TArray<int> List = ShopGoods();
	ShopRow = FMath::Clamp(ShopRow + Along, 0, FMath::Max(0, List.Num() - 1));
	ShopTop = FMath::Clamp(ShopTop, FMath::Max(0, ShopRow - 6), ShopRow);
	if (!Confirm() || !List.IsValidIndex(ShopRow)) return;
	ShopItem = List[ShopRow];
	const FDex::FGood& Good = Dex.Goods[ShopItem];
	if (!Price(Good, bShopSell)) return Say({ TEXT("That item cannot be sold.") });
	if (!Limit(Story, ShopItem, Good, bShopSell))
	{
		if (bShopSell) return Say({ TEXT("Your wallet is full.") });
		return Say({ StackSpace(Good, Story.Bag.FindRef(ShopItem)) ? TEXT("You don't have enough money.") : TEXT("There is no room for more of that item.") });
	}
	ShopCount = 1;
}
