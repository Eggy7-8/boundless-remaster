// The clerk's counter, stock and Bag sales, and how they look: after Gamma Emerald's shop, with Delibird behind it.
#include "RemasterGame.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"

DEFINE_LOG_CATEGORY_STATIC(LogRemasterShop, Log, All);

namespace
{
constexpr int MAX_STACK = 999, MAX_CASH = MAX_int32 / 2, DELIBIRD = 225;
constexpr double SHUT = 0.22, HELD = 0.45, DONE = 0.68; // the two halves: shut after, begin to open after, gone after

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
	bShopLeaving = false;
	ShopWipe = -DONE;
	ShopHad = Story.Money;
	ShopAct = 0;
	ShopCounter(TEXT("greet"));
}

void ARemasterGame::ShopCounter(const TCHAR* Words)
{
	bShopCounter = true;
	ShopCount = 0;
	Question(EAsk::Shop, ShopLine(Words), { TEXT("Buy"), TEXT("Sell"), TEXT("Cancel") }, 2);
}

FString ARemasterGame::ShopLine(const TCHAR* Which, const TArray<FString>& With) const // the ROM's own words, as convert/shop.py writes them
{
	const FObj* Said; FString Line;
	if (ShopData.IsValid() && ShopData->TryGetObjectField(TEXT("said"), Said)) (*Said)->TryGetStringField(Which, Line);
	for (int i = 0; i < With.Num(); i++) Line.ReplaceInline(*FString::Printf(TEXT("{w%d}"), i), *With[i]);
	return Line;
}

void ARemasterGame::ShopDoes(int Act, const FString& Words) // Act: what Delibird makes of it, 1 a purchase, 2 a sale, 3 no
{
	ShopAct = Act; ShopWord = Words; ShopActed = GetWorld()->GetTimeSeconds();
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
		bShopSell = Chosen == 1;
		ShopRow = ShopTop = ShopPocket = ShopAct = 0;
		ShopWord.Reset();
		ShopWipe = GetWorld()->GetTimeSeconds(); // the halves close; PlayShop changes what is behind them
		ShopListed = ShopWipe + HELD;
		return;
	}
	if (Chosen == 0)
	{
		const int Before = Story.Money;
		const FString Name = Dex.Items[ShopItem];
		if (Trade(Story, ShopItem, Dex.Goods[ShopItem], bShopSell, ShopCount))
		{
			UE_LOG(LogRemasterShop, Display, TEXT("%s %d; owned %d, money %d"), bShopSell ? TEXT("sold") : TEXT("bought"), ShopCount, Story.Bag.FindRef(ShopItem), Story.Money);
			if (!bShopSell) { Count(21); Count(22, Before - Story.Money); }
			ShopHad = Before;
			const bool bBonus = !bShopSell && ShopItem == 4 && ShopCount >= 10; if (bBonus) { Story.Bag.FindOrAdd(12)++; Count(31); } // a Premier Ball with ten Poke Balls
			ShopDoes(bShopSell ? 2 : 1, bShopSell ? ShopLine(TEXT("sold"), { Name, FString::FromInt(Story.Money - Before) }) : bBonus ? ShopLine(TEXT("bonus")) : ShopLine(TEXT("thanks")));
		}
		else ShopDoes(3, TEXT("The trade could not be completed."));
	}
	ShopCount = 0;
}

void ARemasterGame::PlayShop(int Along, int Across)
{
	const double Now = GetWorld()->GetTimeSeconds(), Since = Now - ShopWipe;
	if (bShopLeaving)
	{
		if (Since >= SHUT) bShopCounter = true;
		if (Since >= DONE) { bShopLeaving = false; ShopCounter(TEXT("again")); }
		return;
	}
	if (bShopCounter && Since >= SHUT) bShopCounter = false;
	if (Since < DONE) return;

	if (ShopCount)
	{
		const int Most = Limit(Story, ShopItem, Dex.Goods[ShopItem], bShopSell);
		ShopCount = FMath::Clamp(ShopCount - Along + Across * 10, 1, Most);
		if (Cancel()) ShopCount = 0;
		else if (Confirm()) Question(EAsk::Trade, FString(), { bShopSell ? TEXT("Sell") : TEXT("Buy"), TEXT("Back") }, 1, 1);
		return;
	}

	if (Cancel()) { bShopLeaving = true; ShopWipe = Now; return; }
	if (bShopSell && Across)
	{
		ShopPocket = (ShopPocket + Across + 6) % 6;
		ShopRow = ShopTop = 0;
		ShopWord.Reset(); ShopListed = Now;
	}
	const TArray<int> List = ShopGoods();
	const int Was = ShopRow;
	ShopRow = FMath::Clamp(ShopRow + Along, 0, FMath::Max(0, List.Num() - 1));
	ShopTop = FMath::Clamp(ShopTop, FMath::Max(0, ShopRow - 6), ShopRow);
	if (ShopRow != Was) ShopWord.Reset();
	if (!Confirm() || !List.IsValidIndex(ShopRow)) return;
	ShopItem = List[ShopRow];
	const FDex::FGood& Good = Dex.Goods[ShopItem];
	if (!Price(Good, bShopSell)) return ShopDoes(3, ShopLine(TEXT("cant"), { Dex.Items[ShopItem] }));
	if (!Limit(Story, ShopItem, Good, bShopSell))
	{
		if (bShopSell) return ShopDoes(3, TEXT("Your wallet is full."));
		return ShopDoes(3, ShopLine(StackSpace(Good, Story.Bag.FindRef(ShopItem)) ? TEXT("broke") : TEXT("full")));
	}
	ShopWord.Reset();
	ShopCount = 1;
}

// ---- drawing: a middle of 480 by 270 pixels, the ground and the bars go on to the screen's edges ----

void ARemasterHUD::DrawShop(const ARemasterGame& G, int S, float X0, float Y0)
{
	const float W = Canvas->SizeX, H = Canvas->SizeY;
	const double Now = GetWorld()->GetTimeSeconds(), Since = Now - G.ShopWipe;
	const auto X = [&](float V) { return X0 + FMath::RoundToFloat(V * S); };
	const auto Y = [&](float V) { return Y0 + FMath::RoundToFloat(V * S); };
	const auto Ink = [](const TCHAR* Digits, float A = 1) { FLinearColor C(FColor::FromHex(Digits)); C.A = A; return C; };
	const auto Put = [&](const FString& Text, float Px, float Py, float A = 1, bool bLight = true) { Write(Text, X(Px), Y(Py), S, 999, A, bLight); };
	const auto Mid = [&](const FString& Text, float Px, float Py) { Put(Text, Px - Wide(Text) / 2, Py); };
	const auto Ease = [](double T) { return float(1 - FMath::Square(1 - FMath::Clamp(T, 0.0, 1.0))); };
	const FLinearColor Teal = Ink(TEXT("1D5358")), Lit = Ink(TEXT("2B8785")), Aqua = Ink(TEXT("6FD6CF")), Grey = Ink(TEXT("393C44")), Night = Ink(TEXT("131418"));
	const auto* Both = G.Dex.Pictures.Find(DELIBIRD);
	const FDex::FPicture* Bird = Both && Both->Num() ? &(*Both)[0] : nullptr;

	if (!G.bShopCounter)
	{
		const float Act = float(Now - G.ShopActed), In = Ease((Now - G.ShopListed) / 0.25);
		const bool bDid = G.ShopAct && Act < 1.2f, bSold = G.ShopAct == 1 || G.ShopAct == 2;
		DrawRect(Night, 0, 0, W, H);
		const int Square = 12 * S;
		for (int Row = 0; Row * Square < H; Row++) for (float V = FMath::Fmod(X0, 2.f * Square) - 2 * Square + (Row & 1) * Square; V < W; V += 2 * Square)
			DrawRect(Ink(TEXT("1B1D23")), V, Row * Square, Square, Square);

		// the seller: hops for a trade, shakes its head at what cannot be
		if (Bird)
		{
			const float Hop = bDid && bSold && Act < 0.8f ? FMath::Abs(FMath::Sin(Act * PI / 0.4f)) * (G.ShopAct == 1 ? 12 : 6) : 0;
			const float Shake = bDid && !bSold && Act < 0.5f ? FMath::Sin(Act * 38) * 5 * (1 - Act * 2) : 0;
			// Front-facing shop portrait. Draw on a coarse pixel grid with independent flippers and eyes.
			const float Cx = X(110 + Shake - 100*(1-In)), Cy = Y(104 - Hop + 1.4f*FMath::Sin(Now*3));
			const float Dot = 2*S;
			const FLinearColor Snow = Ink(TEXT("FFF9F6")), Shade = Ink(TEXT("D4CED5")), Red = Ink(TEXT("E63749")),
				Ruby = Ink(TEXT("AB233D")), Gold = Ink(TEXT("FDC745")), Black = Ink(TEXT("22212E"));
			auto Span = [&](int A, int B, int Row, FLinearColor Color)
			{
				DrawRect(Color,Cx+A*Dot,Cy+Row*Dot,(B-A+1)*Dot,Dot);
			};
			auto Oval = [&](int U, int V, int Rx, int Ry, FLinearColor Color)
			{
				for (int J=-Ry; J<=Ry; ++J)
				{
					const int Radius = FMath::RoundToInt(Rx*FMath::Sqrt(FMath::Max(0.f,1.f-FMath::Square(float(J)/Ry))));
					Span(U-Radius,U+Radius,V+J,Color);
				}
			};
			Oval(0,22,26,25,Black); Oval(0,22,25,24,Ruby); Oval(0,20,24,22,Red);
			const int Wave = FMath::RoundToInt(4*FMath::Sin(Now*3.8) + Hop*0.5f);
			for (int Side : {-1,1}) for (int Pass=1; Pass>=0; --Pass) for (int J=0; J<25; ++J)
			{
				const int V = 15 - J*(Side < 0 ? 28+Wave : -8)/24;
				const int U = Side*(16+J), R = 1 + FMath::RoundToInt(6*FMath::Sin(J*PI/25));
				Oval(U,V,R+Pass,R+Pass,Pass ? Black : Side < 0 ? Red : Ruby);
			}
			Oval(0,23,17,22,Shade); Oval(-1,22,16,21,Snow);
			Oval(0,-6,22,22,Black); Oval(0,-6,21,21,Red);
			Oval(0,0,22,19,Shade); Oval(0,-2,22,19,Snow);
			for (int Side : {-1,1})
			{
				for (int J=0; J<26; ++J)
				{
					const int Outer = 23 + J/3 + (J%9)/2, Inner = J;
					Span(Side<0 ? -Outer : Inner, Side<0 ? -Inner : Outer, -13-J, Snow);
				}
				const int EyeX = Side*10;
				if (FMath::Fmod(Now,3.7) < 0.15) Span(EyeX-5,EyeX+5,-6,Black);
				else
				{
					Oval(EyeX,-7,7,8,Black); Oval(EyeX,-7,5,6,Snow);
					Oval(EyeX-Side*2,-6,3,5,Black); Oval(EyeX-Side*2-1,-8,1,2,Snow);
				}
			}
			const int Mouth = bDid && bSold ? 11 : 7;
			for (int J=0; J<=Mouth; ++J)
			{
				const int R = 7 - J*6/Mouth;
				Span(-R,R,J,Black); Span(1-R,R-1,J,Gold);
				if (R>2) Span(2-R,R-2,J,Ink(TEXT("B82C50")));
			}
			Oval(0,-2,6,4,Gold); Oval(-2,-3,2,1,Ink(TEXT("FFF19A")));
			if (bDid && G.ShopAct == 1) for (int k = 0; k < 9; k++) // sparks
			{
				const float Turn = k * 0.7f + 0.2f, Far = 52 + Act * 46 + (k % 3) * 9, Px = 112 + FMath::Cos(Turn) * Far, Py = 100 - FMath::Sin(Turn) * Far * 0.8f, A = FMath::Max(0.f, 1 - Act);
				DrawRect(Ink(k % 2 ? TEXT("6FD6CF") : TEXT("F2EBC0"), A), X(Px - 3), Y(Py), 7 * S, S);
				DrawRect(Ink(k % 2 ? TEXT("6FD6CF") : TEXT("F2EBC0"), A), X(Px), Y(Py - 3), S, 7 * S);
			}
		}

		// what is chosen: its name, and what it is or what the seller says to it
		const TArray<int> List = G.ShopGoods();
		if (List.IsValidIndex(G.ShopRow))
		{
			const int Item = List[G.ShopRow];
			const bool bSays = !G.ShopWord.IsEmpty();
			DrawRect(Ink(TEXT("08090B"), 0.6f), X(12), Y(164), 210 * S, 82 * S);
			Slant(X(10), Y(161), 196 * S, 19, S, 9, bSays ? Lit : Teal);
			const FString Held = FString::Printf(TEXT("In Bag: %d"), G.Story.Bag.FindRef(Item));
			Put(Fit(G.Dex.Items[Item], 176 - Wide(Held)), 22, 163);
			Put(Held, 200 - Wide(Held), 163);
			DrawRect(bSays ? Aqua : Lit, X(10), Y(182), 210 * S, 61 * S);
			DrawRect(Ink(TEXT("15373B")), X(11), Y(183), 208 * S, 59 * S);
			const TArray<FString> Lines = Fold(bSays ? G.ShopWord : G.Dex.ItemSaid.IsValidIndex(Item) ? G.Dex.ItemSaid[Item] : FString(), 196);
			for (int i = 0; i < 4 && Lines.IsValidIndex(i); i++) Put(Fit(Lines[i], 196), 16, 184 + i * 14);
		}
		else if (!G.ShopWord.IsEmpty()) Put(G.ShopWord, 16, 184);

		// the goods: arrow-headed strips that come in one after another, the chosen one further out
		if (!List.Num()) Put(G.bShopSell ? TEXT("This pocket is empty.") : TEXT("Stock is unavailable."), 272, 60);
		const auto Strip = [&](float Left, float Top, float Wd, FLinearColor Fill)
		{
			for (int r = 0; r < 23; r++) { const float Cut = FMath::Abs(r - 11) * 0.8f; DrawRect(Fill, X(Left + Cut), Y(Top + r), (Wd - Cut) * S, S); }
		};
		for (int i = 0; i < 7 && List.IsValidIndex(G.ShopTop + i); i++)
		{
			const int Item = List[G.ShopTop + i];
			const bool bOn = G.ShopTop + i == G.ShopRow;
			const float Slide = 240 * (1 - Ease((Now - G.ShopListed - i * 0.055) / 0.22));
			const float Left = (bOn ? 244 : 262) + Slide, Top = 42 + i * 28;
			Strip(Left + 2, Top + 3, 462 - Left + Slide, Ink(TEXT("060708"), 0.7f));
			if (bOn) Strip(Left - 2, Top - 1, 466 - Left + Slide, Aqua);
			Strip(Left, Top, 462 - Left + Slide, bOn ? Lit : Teal);
			for (int r = 0; r < 11; r++) DrawRect(bOn ? Aqua : Lit, X(Left + 4 + (r < 6 ? 5 - r : r - 5)), Y(Top + 6 + r), 3 * S, S); // the arrow's mark
			DrawRect(bOn ? Ink(TEXT("1A4548")) : Grey, X(412 + Slide), Y(Top + 2), 48 * S, 19 * S);
			const int Cost = G.ShopPrice(Item);
			const FString Asks = Cost ? FString::Printf(TEXT("$%d"), Cost) : FString(TEXT("--"));
			Picture(TEXT("items"), TEXT("ui"), FIntRect(0, 0, 32, 32) + FIntPoint(Item % 32 * 32, Item / 32 * 32), X(Left + 13), Y(Top - 5), S);
			const FString Owned = G.bShopSell && G.ShopPocket != 4 ? FString::Printf(TEXT("x%d"), G.Story.Bag.FindRef(Item)) : FString();
			Put(Fit(G.Dex.Items[Item], 406 - int(Left - Slide) - 46 - Wide(Owned)), Left + 46, Top + 3);
			Put(Owned, 407 + Slide - Wide(Owned), Top + 3);
			Put(Asks, 456 + Slide - Wide(Asks), Top + 3);
		}
		if (List.Num() > 7)
		{
			DrawRect(Grey, X(469), Y(42), 2 * S, 194 * S);
			DrawRect(Aqua, X(469), Y(42 + 194.f * G.ShopTop / List.Num()), 2 * S, FMath::RoundToFloat(194.f * 7 / List.Num()) * S);
		}

		// money at the upper left, the sign at the upper right, the keys below
		const float Count = bSold ? Ease(Act / 0.5) : 1;
		DrawRect(Grey, 0, Y(4), X(92), 19 * S);
		Slant(X(86), Y(4), 6 * S, 19, S, 8, Grey);
		DrawRect(Aqua, 0, Y(23), X(92), S);
		Put(FString::Printf(TEXT("$%d"), FMath::RoundToInt(FMath::Lerp(float(G.ShopHad), float(G.Story.Money), Count))), 8, 6);
		if (bDid && bSold)
		{
			const FString Change = FString::Printf(TEXT("%s$%d"), G.ShopAct == 1 ? TEXT("-") : TEXT("+"), FMath::Abs(G.Story.Money - G.ShopHad));
			const float A = FMath::Min(1.f, (1.2f - Act) * 3), Py = 26 + Act * 8;
			DrawRect(Ink(G.ShopAct == 1 ? TEXT("96303C") : TEXT("24705F"), A), X(6), Y(Py), (Wide(Change) + 8) * S, 16 * S);
			Put(Change, 10, Py, A);
		}
		Slant(X(330), 0, W - X(330), 30, S, -16, Grey);
		Slant(X(346), Y(30), W - X(346), 2, S, -1, Aqua);
		Write(TEXT("SHOP"), X(391) - Wide(TEXT("SHOP")) * S / 2, Y(1), 2 * S, 99, 1, true);
		if (G.bShopSell)
		{
			const TCHAR* Pockets[] = { TEXT("Items"), TEXT("Medicine"), TEXT("TMs"), TEXT("Berries"), TEXT("Key Items"), TEXT("Mega Stones") };
			Mid(FString::Printf(TEXT("<  %s  >"), Pockets[G.ShopPocket]), 290, 6);
		}
		DrawRect(Ink(TEXT("2A2C33")), 0, Y(249), W, H - Y(249));
		DrawRect(Grey, 0, Y(249), W, S);
		for (int i = 0; i < 6; i++) Slant(X(8 + i * 8), Y(254), 3 * S, 11, S, 7, Grey);
		if (!G.ShopCount)
		{
			const FString Help = G.Named(G.bShopSell ? TEXT("\u2190 \u2192 Pocket   {btn:A} Sell   {btn:B} Back") : TEXT("{btn:A} Buy   {btn:B} Back"));
			Put(Help, 462 - Wide(Help), 251);
		}

		// how many: all else dims, the number stands between two arrows
		if (G.ShopCount)
		{
			DrawRect(Ink(TEXT("050608"), 0.72f), 0, 0, W, H);
			const bool bSure = G.ConfirmingTrade();
			const FString Name = G.Dex.Items[G.ShopItem], Number = FString::FromInt(G.ShopCount), Total = FString::FromInt(G.ShopPrice(G.ShopItem) * G.ShopCount);
			const TArray<FString> Lines = Fold(bSure ? G.ShopLine(G.bShopSell ? TEXT("pay") : TEXT("total"), G.bShopSell ? TArray<FString>{ Total } : TArray<FString>{ Name, Number, Total })
				: G.ShopLine(G.bShopSell ? TEXT("sellhow") : TEXT("how"), { Name }), 220);
			const int Tall = 12 + 15 * Lines.Num();
			DrawRect(Lit, X(124), Y(40), 232 * S, Tall * S);
			DrawRect(Ink(TEXT("17191E")), X(125), Y(41), 230 * S, (Tall - 2) * S);
			for (int i = 0; i < Lines.Num(); i++) Mid(Lines[i], 240, 45 + i * 15);
			const float Bob = FMath::RoundToFloat(FMath::Sin(Now * 6));
			if (!bSure) for (int r = 0; r < 7; r++)
			{
				DrawRect(Aqua, X(239 - r * 1.6f), Y(105 + r - Bob), (2 + r * 3.2f) * S, S);
				DrawRect(Aqua, X(239 - r * 1.6f), Y(161 - r + Bob), (2 + r * 3.2f) * S, S);
			}
			Disc(X(240), Y(136), 20, S, Lit);
			Disc(X(240), Y(136), 18, S, Ink(TEXT("17191E")));
			Write(Number, X(240) - Wide(Number) * S, Y(120), 2 * S, 99, 1, true);
			DrawRect(Grey, X(180), Y(174), 120 * S, 19 * S);
			Mid(TEXT("$") + Total, 240, 176);
			if (!bSure)
			{
				const FString Help = G.Named(TEXT("\u2191 \u2193 1   \u2190 \u2192 10   {btn:A} OK   {btn:B} Back"));
				Put(Help, 462 - Wide(Help), 251);
			}
		}
	}

	// two halves, red and dark, that close over the picture and meet in the seller's face
	if (Since < DONE)
	{
		const float Part = Since < SHUT ? Ease(Since / SHUT) : Since < HELD ? 1 : 1 - FMath::Square(float((Since - HELD) / (DONE - HELD)));
		const float Edge = FMath::CeilToFloat(H / 2 * Part);
		DrawRect(Ink(TEXT("A82A3A")), 0, 0, W, Edge);
		DrawRect(Ink(TEXT("2B2D33")), 0, H - Edge, W, Edge);
		DrawRect(Night, 0, Edge - S, W, S);
		DrawRect(Night, 0, H - Edge, W, S);
		if (Bird)
		{
			const float Left = FMath::RoundToFloat(W / 2 - 14.5f * 3 * S);
			const FString Name = FString::Printf(TEXT("%df"), DELIBIRD);
			Picture(Name, TEXT("mons"), FIntRect(13, 8, 44, 20), Left, Edge - 36 * S, 3 * S);
			Picture(Name, TEXT("mons"), FIntRect(13, 20, 40, 32), Left, H - Edge, 3 * S);
		}
	}
}
