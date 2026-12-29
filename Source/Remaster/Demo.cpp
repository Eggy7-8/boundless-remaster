// Bianca's catching lesson (the story script's CallCaptureDemo): a wild battle that plays by itself, with nothing of the player's in it.
#include "RemasterGame.h"

void ARemasterGame::Demonstrate() // who is sent out and who is met is written in the game's own code: Lillipup 5, Purrloin 2
{
	bDemo = true; Lent = { Dex.Make(506, 5, Luck) }; LentBag.Reset(); Met = Dex.Make(509, 2, Luck); bMet = true; Seek();
}

void ARemasterGame::Teach() // their turn: a blow first, then the Ball
{
	Showing = 0; Beat = 0.4f;
	if (Fight->Wild.Now < Dex.Most(Fight->Wild)) return Fight->Throw(4);
	Fight->Fight(Lent[0].Moves.IndexOfByPredicate([&](const FSlot& S) { return Dex.Moves[S.Move].Category != 0; }));
}
