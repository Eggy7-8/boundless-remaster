# Travelling between regions: global access

Design, 1 January 2027. Nothing here is built. It continues `../../black-white/campaigns/README.md` ("campaigns" below) and was checked against the code of that day, in which save version 14 with the field `Game` is already in the working tree.
Names marked *new* do not exist yet. Facts about games other than Black 2 are from memory and must be checked when their data is converted (marked **M**).

## Said by the user

- Done with a region, **or wishing to move**: a boat or plane to the next one. There a person says: "you don't have global Pokemon access just yet until you complete this region! Please let me have your items and Pokemon, don't worry, they will be here if you wish to return to a region you have global access to."
- Global access comes from becoming Champion **in each game**.
- Unova: the first game before the sequel, no way back; the end of the first game is a choice found in the game.
- Sources: Kanto is based on FireRed/LeafGreen but mainly made from HeartGold/SoulSilver; Johto is HeartGold/SoulSilver; Hoenn is all three original games, continued with the story of Omega Ruby/Alpha Sapphire; Sinnoh is Platinum; Unova as planned; from the sixth generation on it is open how.
- Every region works like Boundless, **with all Pokemon available in each region no matter what**. The one exception: **legendaries "should only be gotten in their respective regions"**.

## The decisions

1. **Every game is a whole save, put away whole** (`Parked`, as in campaigns). Only one runs.
2. **A region without access is sealed**: nothing goes in, nothing comes out. Its team, boxes, Bag and money wait there, exactly as left.
3. **Regions with access share**: the team, things and money travel along, and every PC there shows the boxes of all games with access.
4. **There is no third store.** What the person at the desk "keeps" lies in the save of the region you came from. Nothing can be there and here at once.
5. **Access is not stored, it is asked**: has the game `CLEARED` (`Story.h:12`)? One truth, so it can never disagree with the story.
6. **Access belongs to a game, not to land.** Starting Black 2 closes Unova again until you are its Champion.
7. You may leave before being Champion, once you have reached the port.
8. Save version **15**: `Parked`, and for each Pokemon the game it comes from.

### Why this mix

| | Whole saves only | One global store only | **Chosen: whole saves, opened to each other by access** |
|---|---|---|---|
| Fresh start in a new region | yes | only with rules for every thing | yes |
| Returning to an unfinished region | exact | team and HM users may be gone: softlock | exact |
| Old friends after access | each stuck in its region | yes | yes |
| Nine times 720 Pokemon | fit | do not fit in 720 places | stay in their own boxes, nothing is merged |
| New code | little | much | the PC's pages and one function for things |

## 1. States and what may be carried

| State | How the game knows | World map | Travel there |
|---|---|---|---|
| Not made | no `scenes.json` for it | grey, "Coming soon!" as today | no |
| Never visited | files there, no save of it | coloured, "A new journey" | yes: desk, then that region's own beginning |
| In progress | its newest game is without `CLEARED` | coloured, lock, badges | yes: desk, then where you left |
| Global access | its newest game has `CLEARED` | bright, star | yes, with everything |
| Cannot be opened | its bytes or files fail the check | grey, "This journey cannot be opened now." | no; it is **not** begun anew, the bytes stay |

"Newest" matters for Unova only: once Black 2 exists, Black no longer counts for the state.

### What goes along

| Thing | Access to access | Into a sealed region | Out of a sealed region | Why |
|---|---|---|---|---|
| Team, held items, Eggs | comes along, healed | stays | stays | |
| Boxes | stay, but every PC with access shows them | not shown | not shown | no merging, so never full |
| Things, medicine, Balls, Berries (pockets 0, 1, 3) | come along, up to 999; the rest stays and comes next time | stay | stay | |
| TMs (pocket 2, without 420-425) | come along if missing | stay | stay | strong moves are what breaks early Gyms |
| Money | comes along up to the limit (`Shop.cpp:10`) | stays | stays | |
| HMs, key items, registered item | never | never | never | scripts ask for them; each region gives its own |
| Badges, flags, vars, Repel, DexNav levels | never | never | never | they belong to the story |
| Medals, Battle Points, Day Care | never; fetch a Pokemon from the Day Care first | never | never | |
| Name, number, avatar | always | always | always | the same person |
| Difficulty | copied once, when a region begins | same | not touched | each region can be changed on its own |
| Pokedex | each region has its own, see below | same | same | |
| Key Stone and other battle devices | see section 2 | its own only | | |

### Coming back to an unfinished region

You stand where you left it, with the team you had. Nothing that happened elsewhere changes it. This answers HMs, half-told scenes and empty teams by itself: the save is the same one.

Places to leave from, so that returning is always safe:

- **The port**, the first time.
- **Any Pokemon Center**, as soon as a second region exists in the save: a shuttle takes you to the port. Without this, a player who tries Kalos would have to reach its harbour (about six badges, M) before seeing their old team again. The list of Centers is written by the converter: rooms with the nurse and a PC.

Refused while a script, battle or staging runs, somebody walks along (`Story.Friend.bOn`), or the player has no Pokemon yet. The clerk then says "Finish what you are doing first."

### How each danger is closed

| Danger | Closed by |
|---|---|
| Softlock | a sealed region is never changed from outside; leaving only from a port or Center; a region with access has all its HMs and a PC where you arrive |
| Duplication | a Pokemon or thing is moved between two copies in memory, both are checked, both go into one file by one write |
| Loss | nothing is merged or released; what does not fit stays where it was and can be seen in the PC |
| Sequence breaking | no key items, HMs, badges or flags ever move |
| Teams too strong | nothing enters a sealed region. No level limits or disobedience needed, and no trick with TMs, held items or Eggs |
| Full boxes | boxes are never filled by travelling, except in one case where the player is asked first (two teams, below) |

### Two teams

Becoming Champion in Kanto gives a second open team: Kanto's, while Unova's still waits in Unova. Only then, at the departure desk **before** sailing to Unova:

- **Bring this team**: the waiting one goes into Unova's boxes. If fewer places are free than needed, this is refused and nothing changes: "There is no room for both teams in Unova. Please make room in a box."
- **Leave it here**: it stays in Kanto and Unova's waiting team is yours again. Always possible.

From a sealed region to one with access, the team left last in a region with access comes to you. `Parked` is kept in the order of leaving, so this needs no field. There always is one: a running game with access can never be without a Pokemon that can fight (`FStory::Shift`).

### All Pokemon in every region, legendaries only at home

- **Ordinary Pokemon**: every one can be had in every region. Travelling is never needed for them, nor is a trade or another version.
- **Legendaries** (mythical ones too): a *new* list names one home region for each. They are met, given and hatched only there, **once per region**, and reach other regions only with global access. Nothing else needs to hold them back, as a sealed region lets nothing in or out.
- **Once**: a legendary appears only while it is missing from this game's `Caught`. The sequel gets a copy of the Pokedex, so what was caught in Black is not there again in Black 2. If its fight belongs to the story, the fight takes place, but it cannot be caught a second time.
- One that was defeated or fled returns after the next win at the League. One that was released does not; releasing says so first.
- **Versions**: the man's swap after the story brings the other version's legendaries and one-time Pokemon, each once (the list in campaigns section 4). So one save can have those of both versions, and of all three in Hoenn.
- **Kanto's legendaries are in Kanto's own game only**, although HeartGold/SoulSilver has some on the same land. In Johto's second half their places are empty.
- **Foreign ones in the originals must go** (M): Black 2 has Heatran, the Regis, Latias and Latios, Cresselia and the lake trio; HeartGold/SoulSilver has Kyogre, Groudon and Rayquaza. Their places get a strong ordinary Pokemon (question 5). Boundless's own additions and `convert/white2_wild.json` need the same look. A foreign one already in a player's save is never taken away.
- **Check for every game and each version** (*new*, a converter test): what can be caught, given, hatched or evolved covers all ordinary Pokemon plus this region's legendaries, and no foreign one. It must run for 22 and 23 each (`FDex::Versions`). Today it can only list what is missing, as 146 zones are converted.

### The Pokedex

Each game keeps its own `Seen` and `Caught`. A page "World" shows all together, worked out when it is opened. Reasons: scripts reward the number caught (`Story.cpp`), so a full Pokedex would hand out gifts at the start; and there is no copy to keep equal. A Pokemon brought in counts as caught there (`FStory::Own`). **A region's Pokedex is complete without the other regions' legendaries**: they are left out of its total and of every reward for completing it, and shown as extras once brought in. Only the World page needs all regions. Inside one region the sequel still gets a copy, as campaigns says.

## 2. What global access gives

| | Without access | With access |
|---|---|---|
| Team, things, money | the region's own | the same ones in every region with access |
| PC | this region's 24 boxes | a page for each game with access: its boxes and the team left there. Move both ways. No releasing on other pages |
| Level cap | by badges (`Own.cpp:16`) | 100 (question 4). Boundless itself stays at 74 with 8 badges |
| Opponents | as the region has them | the same. No scaling of wild Pokemon or story |
| Gym Leaders and League again | no | as far as the region's own scripts have it. Later, as an extra: their teams raised to your highest level with the existing `Dex.Shift` |
| Mega Evolution (Boundless has the stones and the Key Stone, item 1001; our battles cannot do it yet) | this region's own Key Stone | the Key Stone of any region with access counts |
| Z-Moves, Dynamax, Terastal | undecided; no region needs them before Alola | the same rule: a short list of devices, asked with *new* `HasWorld(Item)` |
| Shiny Charm | its own | the same list |

**Why no scaling:** access means the story there is done. A strong team in a finished region is the reward. Scaling would also need a second set of numbers for every trainer.

**Before being Champion** a player may: leave from the port, begin any other region, have as many unfinished ones as they like, and go back and forth. They may not use one region's Pokemon in another. With no region finished, every one is sealed.

**A superseded first game** (Black, once Black 2 runs) keeps its `CLEARED`. Its boxes are therefore a page in every PC with access: in Kanto at once if you are Champion there, in Black 2 after its Champion. This replaces the Pokemon half of campaigns' `Fetch`; its rules for things become `Pool` here. So there is one mechanism instead of two.

## 3. The regions and their ports

| Region | Game numbers | Port | Reached (M) | Access when | Notes |
|---|---|---|---|---|---|
| Kanto | 4 FireRed, 5 LeafGreen | Vermilion City, another ship than the S.S. Anne | 2 badges | Champion | the S.S. Anne sails once and is part of the story |
| Johto | 7 HeartGold, 8 SoulSilver | Olivine City | 4 badges | Champion (after 8 badges) | see below |
| Hoenn | 2 Ruby, 1 Sapphire, 3 Emerald | Slateport; Lilycove as a second desk | 2 badges | Champion | the Omega Ruby/Alpha Sapphire chapter comes after, in the same save |
| Sinnoh | 12 Platinum | Canalave City | 5 badges | Champion | one version, so no man who swaps |
| Unova | 20 to 23 | **Castelia's piers**; Mistralton's runway for the plane later | 2 badges in Black 2 | Champion of the running game | piers and the arriving ship exist (`Castelia.cpp`, `FCrossing`); Mistralton is not made |
| Kalos | 24 X, 25 Y | Coumarine City | 6 badges | Champion | |
| Alola | 30 to 33 | Hau'oli ferry terminal | start | Champion | |
| Galar | 44, 45 | Hulbury | 1 badge | Champion | |
| Paldea | 50, 51 | Porto Marinada or Levincia | early | Champion | decide with its map |
| Orre | 15 Colosseum; XD needs a number of ours, both say 15 | Gateon Port | | the end of its story: it has no Champion | Shadow Pokemon may not leave before they are purified |

Islands on our map (Isle of Armor, Crown Tundra, Sevii, Faraway) are parts of their region, never a choice of their own.
The plane is a second way to leave, from Mistralton. Elsewhere it would need an airport the games do not show; the arrival is always the port's desk.

### Johto and Kanto: train, S.S. Aqua, Tohjo Falls

Both are made from the same HeartGold/SoulSilver land, but they are **two games**: Kanto's own story, and Johto's, whose second half visits Kanto three years later. Models are shared; scripts, flags and badges are not. The rule: **you enter Kanto's towns with your things only if you are Champion in both.**

| Link | Johto running, not Champion | Johto's Champion, not Kanto's | Champion in both | Kanto running |
|---|---|---|---|---|
| On foot: Route 27, Tohjo Falls, Route 26, Victory Road, Indigo Plateau | open, as in the original: it is Johto's own way to its League and counts as Johto | the same | the same | closed past the gate west of Viridian: "That is the way to Johto. Please take the ship at Vermilion." |
| Gate at the League towards Viridian; Mt. Silver | closed | closed: "Kanto does not know you yet." | open | its League is its own |
| S.S. Aqua, Olivine to Vermilion | no ticket yet | an ordinary journey: desk, then Kanto's own story | sails into Johto's second half, no desk | the line does not exist yet; Vermilion's desk offers Johto |
| Magnet Train, Goldenrod to Saffron | no pass yet | the same as the ship | the same | "The line is still being built." |

- Inside Johto's second half nothing is parked. It is one game, with its own eight more badges.
- Champion in both has two Kantos. The link goes to the later one; the port's world map goes to Kanto's own game. The map says "Kanto" and, while there, "Kanto, three years later".
- Red waits on Mt. Silver after Kanto's story has been played, which suits him.
- Price: someone who starts in Johto must play Kanto before Johto's second half. Nothing of the main story is behind it (question 3).

## 4. The moments on screen

**A. A new game.** "New game" opens the world map (`DrawMap`, already there): "Where does your journey begin?" Choose a region, then a version if it has more than one. No desk, no journey; the region's own opening. Until a second region is made: as today.

**B. The port.** A clerk stands there, put out like the man who swaps versions (`Appear(SWAPPER...)`, `RemasterGame.cpp:335`).
> Clerk: "Ships leave from here for every region. Would you like to see the map?"
> *not Champion yet:* "You are not the Champion here yet. Your Pokemon and things will stay in Unova and wait for you. Nothing will change until you return."

The first answer is No.

**C. The world map.** As it is today, plus the states of section 1, and a line of what will happen: "Your team comes along." / "You start anew here. Your team is kept for you." / "Your journey goes on: 3 badges." A asks: "Sail to Kanto?" B goes back.

**D. Leaving.** The game saves first ("We save before boarding"). If that fails, nobody sails. Then fade.

**E. The journey.** About nine seconds, can be skipped: the ship on open sea, the name of the region, the new port ahead. `FCrossing` does this for Castelia today; each port needs its own stage. While a port has none: dark screen, ship's horn, "Two days later. Vermilion City."

**F. The desk, first visit.**
> Clerk: "Welcome to Kanto! May I see your Trainer Card? Oh, {name}, all the way from Unova!"
> "You don't have global Pokemon access here just yet. You get it by completing this region!"
> "Please let me have your items and Pokemon."
> *six Balls go on the counter, one by one*
> "Don't worry, they are safe. You can use them in every region you have global access to."
> "Good luck. I want to see you become Champion!"

Coming from a region without access, the middle is: "Your Pokemon stayed in Unova, as you are not its Champion yet. They will wait for you there."

All of this is a staging: the player cannot walk in the port, so no script of a town far ahead can start. Then "A few days later. Pallet Town." and the region's own beginning.

**G. Back to an unfinished region.**
> Clerk: "Welcome back! Let me take those." *Balls on the counter* "And here is the team you left with us."

Then you stand where you left.

**H. Back to a region with access.**
> Clerk: "Champion! You have global access. Your team and things may come with you."
> *from a sealed region:* "And here is the team we kept for you."

**I. The day access is granted.** After the Hall of Fame and the credits, at the first moment the player can walk again:
> Call from the clerk: "Congratulations, Champion! You now have global access in Kanto."
> "Every PC here shows the boxes of all regions you have access to. Take the ship, and your team comes along."

Then the world map opens once, and Kanto brightens. A flag of our own, *new* `TOLD = 0xF102`, keeps it from coming twice. With no other region in the save the second line is: "Other regions are waiting. Ask for me at the port."

**J. Black to Black 2** (wherever the user puts that choice) needs one more sentence: "Until you are Champion again, nothing can be brought to Unova, and what you have here waits."

## 5. The save

| Field | Where | Rule |
|---|---|---|
| `Game` (version 14) | first four bytes | `All` allows 22 and 23 only: change to the numbers in the table of games |
| `Parked` (**15**) | before `SaveEggs`, as campaigns says | at most 32 entries; each a full `Pack` with an empty `Parked` of its own; no two with the same region and part; none of the running one; in order of leaving |
| `FMon::Home` (**15**) | `PartyMon`, 4 bytes | the game it was caught in; for the Summary: "Met in Kanto". Cannot be found out later, once Pokemon have mixed, so it must come now |

```cpp
// one row for each game: number, region on the map, part (Unova: 1 or 2), folder, port zone and tile, level caps
struct FGameKind { int Game, Region, Part; const TCHAR* Folder; int Port; FIntPoint At; /* caps */ };
const FGameKind* KindOf(int Game);                     // nothing: unknown, refuse the save
enum class EAccess { NotMade, New, Going, Open, Broken };
EAccess Access(int Region) const;                      // worked out, never stored
void Pool(const FDex& Dex, FStory& To, FStory& From);  // things, TMs, money; what does not fit stays in From
bool Travel(int Region, bool bBring);                  // below
```

**`Travel`**, all on copies until step 6:
1. Check the place and state. Save.
2. Load the other game's files with campaigns' `ReadGame(int)` into new objects. Missing: stop, nothing changed.
3. `Pack` the running game without its `Parked`.
4. Open the other region's newest save (`Unpack`), or make a new one with `Fresh`.
5. Both with access: move the team (or not, see two teams), then `Pool` from every game with access. From a sealed one to one with access: fetch the waiting team, then `Pool`.
6. Open every changed piece again and compare: the number of Pokemon over all games, and of each item plus money, is the same as before. If not: stop, keep the old, log it.
7. Swap everything in, `Load` at the kept place (as `Resume` does).

`Pool` also runs on the day of access. The PC's other pages use the same way: open a copy, move, check, pack again, put both in place.

**Migration**

| From | To 15 |
|---|---|
| 1 to 13 | `Game` 23, nothing parked, `Home` 23 |
| 14 | keeps its `Game`; nothing parked; `Home` = that `Game` |
| A parked save of an older version | stays as it is until that region is visited; `Unpack` reads all versions |
| Going back to an older program | refused by itself ("needs a newer version"); the `.kept-` copy from the change of version is the way back |

**Writing**: campaigns section 2 lists three places that must change (`Unpack` by the loaded data, falling back to `.bak` when files are missing, the kept copy). One changes here: make `.kept-` when the **number of parked games grows**, not whenever `Game` changes. Otherwise every journey and every swap would leave a file behind.

**Broken pieces**: file damaged: `.bak`, as today. One parked game unreadable inside a whole file: the rest plays on, its bytes are written back unchanged, its region shows "cannot be opened". Converted files missing for the running game: no Continue, nothing written. For a parked one: only that region is grey.

**Size**: a Pokemon takes about 160 bytes, a game with all 720 places full about 150 KB with its flags. Fourteen full games are about 2 MB; the player's save today has 4 KB. `MAX_SAVE` is 1 MB and is asked in `Unpack` and `FileState`: raise it to 8 MB. Too large a save today would fail the reading back and never replace the old file. Time to write 2 MB: not measured.

**Tests** (`-SaveCheck` and a *new* `-TravelCheck`, no scene needed)

| Test | Right when |
|---|---|
| Versions 1 to 14 load | `Home` and `Game` as in the table; party, boxes, flags equal |
| 15 round trip: 0, 1, 14 parked, with and without Eggs | bytes equal |
| Parked with a wrong checksum, a parked inside a parked, two of one region and part, unknown `Game` | the first loads and keeps the bytes; the others are refused |
| Every pair of states, there and back | a sealed region's bytes are equal before and after, but for the order |
| 1,000 random journeys, PC moves and days of access with three regions | the sum of Pokemon, items and money never changes; always a team that can fight where there is access |
| 720 and 719 full boxes, two teams | asked and refused, or moved whole |
| A legendary: caught in Black, then Black 2; caught, then swapped; defeated; brought from elsewhere | never twice from one region; the other version's appear; it returns; the region's own are not affected |
| 999 of an item on both sides, money at the limit | the rest stays behind |
| Files of the other game taken away | nothing changes, save file equal byte for byte |
| Program ended between leaving and the first save | back at the port, all there |

## 6. Order of work

| # | Step | Today, with Unova only? |
|---|---|---|
| 1 | campaigns steps 1 and 3: `Parked`, `bPlace`, `GameOf`, `ReadGame` | yes |
| 2 | Version 15 with `Home`, `MAX_SAVE`, table of games, tests of the save | yes |
| 3 | `Access`, `Pool`, `Travel` without pictures; `-TravelCheck` | yes, on made-up saves |
| 4 | **Stand-in region**: a copy of `extracted/game` under `extracted/standin/game`, number 99, in Hoenn's place on the map, only with `-StandIn`. Saves go to a test file. Trap: it has Unova's own names and zones, so it does not prove that other numbers work | yes |
| 5 | World map: states, choosing, one line of what will happen (`Regions[]`; index 0 means "Unova" in five places of `TownMap.cpp`) | yes, seen with the stand-in |
| 6 | Clerk at Castelia's pier, desk staging, journey with the ship there is. In the normal game he only says: "No ships to other regions yet." | yes |
| 7 | PC pages of other games | yes |
| 8 | Day of access; shuttle from the Centers; `HasWorld` | by test word: the League is not made yet |
| 9 | New game on the map | the screen yes, but only shown when two regions are made |
| 10 | Black/White; then the first real second region with its port, ship stage, level caps and the check of all Pokemon | no, needs data |

After step 4 the whole rule can be played: leave Unova without being Champion, begin the stand-in, return, be made Champion by a test word, travel with the team.

## 7. Edge cases

| Case | What happens |
|---|---|
| Leaves with an Egg, a fainted team or a full box | Egg stays or travels like a Pokemon; the team is healed on access to access; boxes do not matter |
| Only Eggs or fainted Pokemon left | cannot happen: a team needs one that can fight; all are healed before leaving |
| HM user taken from a region with access, then return | every PC shows all pages; the HM itself was never taken away |
| Team put into another region's boxes, that region then begins its sequel | they stay in the finished first game, a page in every PC with access |
| Black finished, Kanto's Champion, now Black 2 begins | Unova is sealed. Black's boxes can be reached from Kanto, not from Black 2 until its Champion |
| Version swapped in a parked region | not possible from outside; on the next visit, with the man |
| Hoenn: which version, and the later chapter | three to choose from; access at the League, before the later chapter, which a strong team may then play |
| Kanto's legendary on Kanto's land in Johto's second half | not there; it is caught in Kanto's own game |
| Legendary of a region left unfinished | stays sealed there with everything else |
| Orre's Shadow legendaries, which are at home in Johto or Kanto (M) | against the rule as it stands; to be decided when Orre is made |
| Shadow Pokemon | held back in Orre, as are its special things; the desk names them |
| A Pokemon from a later region in an early one | same rule book and pictures for all games, so it works everywhere |
| `.bak` from before the journey is loaded | whole and consistent: all regions are in the one file |
| Debug menu swap while regions are parked | changes the running game's version only; same region and part, so no clash |

## 8. Questions for the user

| # | Question | Recommendation |
|---|---|---|
| 1 | May a player leave before being Champion, with the unfinished team waiting there and not usable elsewhere? | Yes, from the port on. It is what "or they wish to move" says, and nothing can break |
| 2 | Does starting Black 2 take Unova's access away until its Champion? | Yes. Otherwise a level 100 team walks through Black 2 |
| 3 | Should Johto's second half (Kanto by ship, train or Viridian) wait until Kanto's own Champion? | Yes. It keeps your rule and the order of time. The other way: count it as Johto and let it open after Johto's Champion |
| 4 | With access: level cap 100 (Boundless stays at 74), and opponents not raised? | Yes. Stronger rematches can come later as an extra |
| 5 | Black 2 itself has legendaries of other regions (Heatran, the Regis, Latias and Latios, Cresselia, the lake trio). Shall they really go from Unova? | Yes, by your rule, each place with a strong ordinary Pokemon instead. They then wait in Sinnoh and Hoenn, which are not made yet |

## Not checked

- Nothing was compiled, run or looked at on screen. Times and sizes are worked out, not measured.
- Everything marked M, all ports' exact places and game numbers outside Unova are from memory.
- Which of Castelia's piers (zones 36 to 40) is free of story people was not looked at.
- Whether Boundless Black 2 really offers every Pokemon to one player, and which legendaries it adds, was not counted. The check in section 1 will show it.
