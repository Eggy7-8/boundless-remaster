"""Check the ROM's Mega forms and write the battle table. Read only from extracted/."""
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# These names differ between the item text and the ROM's species list.
NAMES = {"Corviknight": "Corvknight", "Centiskorch": "Centskorch", "Crabominable": "Crabmnable"}

# A form number here is its offset from first_form, not its species-table index.
# Use these for species with more than one matching form and stone-specific prerequisites.
FORMS = {
    "Venusaurite": [(-1, 0)], "Venusaurite G": [(-1, 1)],
    "Charizardite X": [(-1, 0)], "Charizardite Y": [(-1, 1)], "Charizardite G": [(-1, 2)],
    "Blastoisinite": [(-1, 0)], "Blastoisinite G": [(-1, 1)],
    "Gengarite": [(-1, 0)], "Gengarite G": [(-1, 1)],
    "Mewtwonite X": [(-1, 0)], "Mewtwonite Y": [(-1, 1)],
    "Raichunite X": [(-1, 1)], "Raichunite Y": [(-1, 2)],
    "Absolite": [(-1, 0)], "Absolite Z": [(-1, 1)],
    "Garchompite": [(-1, 0)], "Garchompite Z": [(-1, 1)],
    "Lucarionite": [(-1, 0)], "Lucarionite Z": [(-1, 1)],
    "Floettite": [(4, 5)], "Zygardite": [(3, 4)], "Terapagosite": [(0, 1)],
    "Meowsticite": [(-1, 1), (0, 2)],
    "Urshifite G": [(-1, 1), (0, 2)],
    "Tatsugirinite": [(-1, 2), (0, 3), (1, 4)],
}

# One diagnostic stat for the named variants, in addition to checking the total.
VARIANT_STATS = {
    "Charizardite X": ("attack", 130), "Charizardite Y": ("special_attack", 159),
    "Mewtwonite X": ("attack", 190), "Mewtwonite Y": ("special_attack", 194),
    "Raichunite X": ("attack", 135), "Raichunite Y": ("special_attack", 160),
    "Absolite Z": ("speed", 151), "Garchompite Z": ("speed", 151),
    "Lucarionite Z": ("speed", 151),
}
BATTLE_STATS = ("hp", "attack", "defense", "special_attack", "special_defense", "speed")
TOTAL_GAIN = {"Pikachunite G": 140, "Inteleonite G": 80, "Zygardite": 70, "Terapagosite": 35}

# The ROM records ordinary abilities in the legacy Mega entries. The abilities
# from the original turn-based Mega rules are listed in Bulbapedia's Mega Evolution
# table. Mod forms and newer forms use the ability in the ROM's form entry.
LEGACY_ABILITIES = {
    "Gengarite": "Shadow Tag", "Gardevoirite": "Pixilate", "Ampharosite": "Mold Breaker",
    "Venusaurite": "Thick Fat", "Charizardite X": "Tough Claws", "Blastoisinite": "Mega Launcher",
    "Mewtwonite X": "Steadfast", "Mewtwonite Y": "Insomnia", "Blazikenite": "Speed Boost",
    "Medichamite": "Pure Power", "Houndoominite": "Solar Power", "Aggronite": "Filter",
    "Banettite": "Prankster", "Tyranitarite": "Sand Stream", "Scizorite": "Technician",
    "Pinsirite": "Aerilate", "Aerodactylite": "Tough Claws", "Lucarionite": "Adaptability",
    "Abomasite": "Snow Warning", "Kangaskhanite": "Parental Bond", "Gyaradosite": "Mold Breaker",
    "Absolite": "Magic Bounce", "Charizardite Y": "Drought", "Alakazite": "Trace",
    "Heracronite": "Skill Link", "Mawilite": "Huge Power", "Manectite": "Intimidate",
    "Garchompite": "Sand Force", "Latiasite": "Levitate", "Latiosite": "Levitate",
    "Swampertite": "Swift Swim", "Sceptilite": "Lightningrod", "Sablenite": "Magic Bounce",
    "Altarianite": "Pixilate", "Galladite": "Inner Focus", "Audinite": "Healer",
    "Metagrossite": "Tough Claws", "Sharpedonite": "Strong Jaw", "Slowbronite": "Shell Armor",
    "Steelixite": "Sand Force", "Pidgeotite": "No Guard", "Glalitite": "Refrigerate",
    "Diancite": "Magic Bounce", "Cameruptite": "Sheer Force", "Lopunnite": "Scrappy",
    "Salamencite": "Aerilate", "Beedrillite": "Adaptability",
}


def main():
    pokemon = json.loads((ROOT / "extracted/data/pokemon.json").read_text(encoding="utf-8"))
    battle = json.loads((ROOT / "extracted/battle/battle.json").read_text(encoding="utf-8"))
    species = {row["name"]: i for i, row in enumerate(pokemon) if row and row["name"]}
    stones, abilities, missing = {}, {}, []
    for item, name in enumerate(battle["items"]):
        hint = re.match(r"A Mega Stone for ([^.]+)\.", battle["itemsaid"][item])
        if not hint:
            continue
        kind = species.get(NAMES.get(hint[1], hint[1]))
        if kind is None:
            missing.append(f"{item} {name}: no species named {hint[1]}")
            continue
        first = pokemon[kind]["first_form"]
        forms = range(first, first + pokemon[kind]["form_count"] - 1)
        gain = TOTAL_GAIN.get(name, 100)

        def valid(base, form):
            if form not in forms or not pokemon[form] or not battle["pokemon"][form]:
                return False
            old, new = pokemon[base]["stats"], pokemon[form]["stats"]
            actual = battle["pokemon"][form]
            if actual["stats"] != [new[stat] for stat in BATTLE_STATS] or actual["types"] != pokemon[form]["types"]:
                return False
            if sum(new.values()) - sum(old.values()) != gain or new["hp"] != old["hp"]:
                return False
            return name not in VARIANT_STATS or new[VARIANT_STATS[name][0]] == VARIANT_STATS[name][1]

        if name in FORMS:
            pairs = [(kind if old < 0 else first + old, first + new) for old, new in FORMS[name]]
        else:
            pairs = [(kind, form) for form in forms if valid(kind, form)]
        if not pairs or (name not in FORMS and len(pairs) != 1) or any(not valid(*p) for p in pairs):
            matching = [form for form in forms if valid(kind, form)]
            missing.append(f"{item} {name}: expected verified form(s), candidates {matching}, tried {pairs}")
            continue
        if name in LEGACY_ABILITIES:
            ability = LEGACY_ABILITIES[name]
            if ability not in battle["abilities"]:
                missing.append(f"{item} {name}: unknown ability {ability}")
                continue
            for _, form in pairs:
                abilities[form] = ability
        stones[item] = dict(pairs)
        if gain != 100:
            print(f"{item} {name}: verified +{gain} in this data")

    ring = next((i for i, name in enumerate(battle["items"]) if name in ("Mega Ring", "Key Stone")), 0)
    if ring == 0:
        missing.append("No Mega Ring or Key Stone in the item names")
    images = sum(str(form) in battle["pictures"] for entries in stones.values() for form in entries.values())
    print(f"{len(stones)} stones, {sum(map(len, stones.values()))} form matches, {images} with battle pictures")
    print(f"Key item: {ring} {battle['items'][ring]}")
    print("Rayquaza: no held stone, omitted.")
    for line in missing:
        print(line)
    rows = ",\n".join(f'    "{item}": {json.dumps(forms)}' for item, forms in stones.items())
    powers = ",\n".join(f'    "{form}": {json.dumps(ability)}' for form, ability in sorted(abilities.items()))
    table = '{\n  "stones": {\n' + rows + '\n  },\n  "abilities": {\n' + powers + '\n  }\n}\n'
    (ROOT / "convert/megas.json").write_text(table, encoding="utf-8")
    return bool(missing)


if __name__ == "__main__":
    raise SystemExit(main())
