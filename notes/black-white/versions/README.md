# Black 2 and White 2: what differs, and how to swap

Written 2027-01-01 from the two ROMs, the decompilation (github.com/fuddlesworth/pokebw2) and public guides. Numbers and own words only.

- `scripts.md`: every use of 0xE0 and 0x49 in Boundless, with zone, place, script number and both branches.
- `white2_wild.json`: turns Boundless's Black 2 wild lists into White 2's.
- `versions.py`: makes both and checks them. `python versions.py BOUNDLESS_ROM PLAIN_ROM POKEBW2_FOLDER` (about 3 seconds).

"Certain" below means read in the decompiled code or in the ROM. Anything else is marked.

## 1. Scripts

**193 uses in Boundless** (103 of 0xE0, 90 of 0x49); plain Black 2 has 200. 174 have an effect, 19 ask and then do the same thing either way.
**39 are in zones the remaster has, 38 with an effect.** They are in 14 zones:

| Zone | Place | What changes |
|---|---|---|
| 32 | Castelia City | one line |
| 51 | Castelia Gate | one line; which Route 4 the north door leads to (326 Black 2, 551 White 2) |
| 95 | Nimbasa City | one line |
| 96 | Driftveil City | a whole conversation, trainer 366 / 367 |
| 105 | Driftveil Market | three lines |
| 158 | Desert Resort | Funfest mission 9 / 10 |
| 329 | Route 5 | the biker's ten lines, trainer 339 / 340 |
| 336 | Route 6 | one line |
| 427 | Aspertia City | the opening fades through black / white, legendary model 23 / 22 |
| 440 | Floccesy Town | eight lines and notices; gift Pokemon 443 Gible / 147 Dratini |
| 451 | Virbank City | two lines |
| 490 | Join Avenue | which of two warps is moved out of the way |
| 552 | Plasma Frigate | warps, and where four grunts walk |
| 603 | Driftveil, tournament side | one line |

The larger ones elsewhere (numbers in scripts.md): Opelucid City 120, Dragonspiral Tower 213 (Zekrom 644 / Reshiram 643), N's Castle 278, Giant Chasm 604 (Kyurem's form and films), Undella Bay 240, Plasma Frigate 553-564, Victory Road 573/588/590, the Cottonee / Petilil figures.

**The order of 0x49's arguments: certain.** Text file (the game ignores it; 1024 is the zone's own), White 2's message, Black 2's message, speaker, position, frame. The game's handler takes the second message when it is Black 2, and the lines beside 0xE0 about Zekrom and Reshiram agree. On 2027-01-01 `Story.cpp` already does this at lines 306 and 319; nothing to change there.

**Watch out**
- Boundless edited the Black 2 side of fights only. Route 5's biker has six Pokemon at level 32-33 as trainer 339, but the plain three at level 26 as trainer 340. White 2 players would get easier, unedited fights. Advice: in White 2 use Black 2's team, and turn its version-only species with the wild map.
- At the Dreamyard (file 304) Boundless overwrites the answer by a flag, so both versions' events can happen in Black 2.
- Some Plasma Frigate grunts (shared file 1288) are other trainers in White 2, about one level lower.

**How sure is the list?** Every one of the 938 script files is read to the end without an unknown command. Seven commands that Boundless added, and the Join Avenue talk command, have argument sizes I worked out from the bytes after them. The count of 0x49 in plain Black 2 equals the decompilation's (90). For 0xE0 it has 95 and I have 110: the other 15 are in file 1288, where the decompilation left raw bytes. A scan for 0xE0 in bytes that no jump reaches found none. What a branch does is found by running it, so an effect that depends on other story variables may show only one of its paths.

## 2. What the game's own code decides

Certain unless marked. * = touches a zone the remaster has.

| What | Black 2 | White 2 |
|---|---|---|
| City | Black City, zone 0 | White Forest, zone 424; gate 295 for 294 |
| Route 4 * | zone 326, wild table 104, doors to 327, 328, 520, 522, 524 | zone 551, table 105, own people and text, doors to 526-530 |
| Route 4's map * | pieces 29-35 | pieces 325-331 |
| Driftveil Market 105 * | room 60 | rooms 214-217, one per season |
| Desert Resort 157 * (its look) | area 22 | area 250 |
| Nimbasa Gate 92 * | board text | other board text; also gates 131, 133, 366 |
| Mistralton | pieces 56-59 | 215-218 |
| Opelucid | pieces 74-77; rooms 68, 161, 402 | 200-203; rooms 67, 160, 403; own music |
| Reversal Mountain | zones 537-542, tables 55-60 | zones 531-536, tables 49-54 |
| Swarms | Plusle (Route 6 *), Volbeat (Route 3), Sudowoodo (Route 20), Ariados (Route 22) | Minun, Illumise, Mr. Mime, Ledian |
| Trade in a Route 4 house * | Cottonee / Petilil | the other way round |
| Roaming weather | gusts | thunder |
| High tower | Black Tower | White Treehollow |
| Key for the other difficulty | Challenge | Easy |
| Films, credits | over black | over white, own pictures |

- **Title:** Kyurem's form and cry, the 3D models (446-452 / 454-460), the camera, and the backdrop scrolls the other way.
- **Hidden Grottoes:** each file holds White 2's three slots first, then Black 2's. Boundless made most files equal. Only Pinwheel Forest's two differ: Butterfree / Beedrill and Hariyama / Medicham, White 2's first. `convert/nimbasa.py` reads the first half, which is White 2's. Harmless for Route 5, wrong for Pinwheel.
- **Pokedex:** areas and habitat lists differ. I found no difference in the entries' words.
- **Town map:** other descriptions for Opelucid, Desert Resort, Reversal Mountain, Route 4 and Relic Castle.
- **Smaller:** Join Avenue's players, Funfest missions, the medal box, the Xtransceiver pen, pictures in the Aspertia and Opelucid Gyms and the League, the frigate's switches.
- A later "key" can switch the city regardless of version.

**Not in the Black 2 ROM:** White 2's flat title pictures, its opening film picture, the Opelucid Gym models and manual pages. The White 2 map pieces, rooms, menu colours and 3D title models are in it.

**Route 4 is the one real piece of work.** White 2 has another zone there, with its own people, doors and houses. Boundless left its wild table plain. Cheapest first step: keep zone 326 in both versions, use the White 2 map pieces, and apply the general wild map to table 104. The true version needs zones 551 and 526-530 converted. If 326 is kept, ignore the door change in zone 51 and the warp change in 490.

## 3. Wild Pokemon: white2_wild.json

To use it, for each slot: look in `tables[table]`, then in `map`. Replace at most once, because some rules go both ways. Keep level and chance. A replaced species takes form 0. Then apply `forms` (Basculin's stripes).

| | |
|---|---|
| Slots in Boundless | 7792 |
| Changed in all | 359: 216 another species, 143 Basculin's form only |
| Changed in zones the remaster has | 53 |
| Species only in Black 2 / only in White 2 afterwards | 25 / 7 |

Slots per rule (remaster tables in brackets where one is touched):

| Black 2 | White 2 | Slots | Black 2 | White 2 | Slots |
|---|---|---|---|---|---|
| Cottonee | Petilil | 3 (1) | Huntail | Gorebyss | 11 |
| Whimsicott | Lilligant | 9 | Heracross | Pinsir | 8 |
| Gothita | Solosis | 3 (106) | Shelmet | Karrablast | 3 |
| Gothorita | Duosion | 10 | Karrablast | Shelmet | 3 |
| Gothitelle | Reuniclus | 13 | Accelgor | Escavalier | 31 |
| Spoink | Numel | 6 | Escavalier | Accelgor | 31 |
| Grumpig | Camerupt | 12 | Sawk | Throh | 19 |
| Vullaby | Rufflet | 6 (125) | Throh | Sawk | 13 |
| Mandibuzz | Braviary | 4 | Magby | Elekid | 5 (46, 47) |
| Buneary | Skitty | 3 (1) | Magmar | Electabuzz | 0 |
| Lopunny | Delcatty | 4 | Magmortar | Electivire | 16 |
| Trubbish, table 105 only | Minccino | 3 | | | |

**Checks in the script, all passing:** Boundless's lists equal `extracted/data/encounters.json`; the decompilation's Black 2 lists equal the plain ROM in every slot; the eight tables Boundless left alone become exactly the real White 2 lists; no two species turn into the same one; evolutions stay in one family; every wild species is in at least one version.

**Judgement calls**
- Most rules come straight from the plain lists. Mandibuzz, Magmar, Magmortar, Escavalier and Accelgor are not in them as such; I followed their families (`by_family_only`).
- Many White 2 counterparts (Petilil, Pinsir, Skitty, Elekid, Gorebyss, Braviary and others) already live in Boundless's Black 2. So White 2 gains only Solosis, Duosion, Rufflet and Electivire through the map. The other three of its seven (Torkoal, Finneon, Turtonator) come from tables only White 2 reaches.
- Some of Black 2's 25 are missing from White 2 only because table 104 and tables 55-60 are out of reach there. With Route 4 kept as 326 (above), the list gets shorter.
- Plain White 2 also shuffles Trubbish and Minccino on Routes 5 and 16 (tables 106, 125), and single slots in tables 101 and 123. Both species are in both versions and Boundless has changed those lists, so I left them. In plain table 76 Sawk and Throh partly stay put; Boundless has changed that table too.
- That each Reversal Mountain cave belongs to one version is inferred from the warps in the scripts.

## 4. The looks of Black 2 and White 2

Colours are read from the game's palettes, White 2's and Black 2's menus both from the Boundless ROM.

| | Black 2 | White 2 |
|---|---|---|
| Field menu sheets | 4A4A4A, 393939, 292929, 181818 | F6F6EE, DEDED5, CDCDC5, ACACAC |
| Lines / text | CDCDCD / F6F6EE | 838383 / 525252 |
| Accent | 1094E6, 2962C5, 185A94 (blue) | BD1010, 7B0810, CD7B83 (red) |
| Battle, lower screen | 313941 to 101820 (cold) | DED5CD to A49C8B (warm stone) |
| HP gauge | 313131, 181818 | EEE6DE, C5C5C5, ACACAC |
| Battle party | 101010 | FFFFFF, CDCDCD |
| Battle bag | 292929, 202020, 181818 | 414141, 393939, 313129 (dark too) |
| Save report | 393939, 292929 | DEDEDE, C5C5C5 |
| Intro backdrop | 205AAC to 181820 | E6734A to DEDED5 |
| Logo's "2" | 0083CD, 1873BD, 73CDE6 on black | EE1820, D50810, F67331 on white, glow FFE6E6 |
| Legendary on box and title | Black Kyurem: body 001A44, ice 4A8CF7 / 84BDFF, eyes FFFF63 | White Kyurem: body A7C2D7 / DAE6ED, ice 7BADBD, sparks FFCECE |
| Place name, screen fades | black | white |

- The yellow and blue "Pokemon" logo (FFCD00, 395AAC) is the same in both.
- The C-Gear's colour follows the hero, not the version: boy 2073B4, girl E652AC, on 101010.
- Text boxes are frames the player picks. I found no version difference.

**Suggested White 2 theme beside the present one** (my advice; the right column takes values from the table above):

| Part | Black 2 now | White 2 |
|---|---|---|
| Sheets | 0A0D10, 101317, 171B20 | F6F6EE, DEDED5, CDCDC5 |
| Ink | light | 181818, second 525252 |
| Accent | 5CCFC9 | BD1010 |
| Accent, darker | 2A918F | 7B0810 |
| Accent, quiet fill | 1D6264 | CD7B83 |
| Fades, place names | black | white |

HP bars, type colours and warnings should not follow the theme. Red is now the accent, so give "low HP" and "delete" a sign besides colour.

## 5. Black and White, the first games

- **Version numbers:** White 20, Black 21 (certain).
- **Only in Black:** Weedle, Houndour, Shroomish, Cottonee, Gothita and Vullaby families, Murkrow, Honchkrow, Plusle, Volbeat, Tornadus, Reshiram.
- **Only in White:** Caterpie, Paras, Poochyena, Petilil, Solosis and Rufflet families, Misdreavus, Mismagius, Minun, Illumise, Thundurus, Zekrom, and White Forest's Pokemon.
- **Places:** Black City / White Forest; Opelucid modern / old, with another instrument in its music; Mistralton's greenhouses / open plots.
- **People:** Opelucid's leader is Drayden / Iris with the same team. N has Zekrom / Reshiram. Some triple battles are rotation battles in the other game.
- **Looks:** the box shows the legendary you catch, Reshiram on Black and Zekrom on White. This is crosswise to the title colour. The menu background is the same in both (Bulbapedia). I did not confirm colours for the title, logo or battle screen.
- We have neither ROM, so this section rests on guides. Their scripts use other files and numbers; none of the lists above carry over.

## Sources

- Decompilation: https://github.com/fuddlesworth/pokebw2
- Black 2 / White 2: https://www.serebii.net/black2white2/exclusives.shtml, https://www.serebii.net/black2white2/versionarea.shtml, https://www.serebii.net/black2white2/versionmisc.shtml, https://bulbapedia.bulbagarden.net/wiki/B2W2 and https://bulbapedia.bulbagarden.net/wiki/main_menu (both read only as search extracts)
- Black / White: https://www.serebii.net/blackwhite/exclusives.shtml, https://www.serebii.net/blackwhite/versioncity.shtml, https://www.serebii.net/blackwhite/versionbattle.shtml, https://www.serebii.net/blackwhite/bgmusic.shtml, https://gamerguides.com/pokemon-black-white/guide/introduction/welcome/version-differences
