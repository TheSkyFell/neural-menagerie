# Neural Menagerie

[Hostile Neural Networks](https://www.curseforge.com/minecraft/mc-mods/hostile-neural-networks) data models for mobs
from other mods, so they can be simulated like the vanilla ones.

163 models, from Naturalist, L_Ender's Cataclysm, Thaumaturge, Wilder Nature, Friends & Foes, Quark, Bosses of Mass
Destruction, Botania, Ars Nouveau, Forbidden & Arcanus, Enchanted, the Let's Do mods, Crabber's Delight, The Twilight
Forest, The Aether, Deep Aether, The Undergarden and Create Riftborne, plus the vanilla mobs Hostile Neural Networks leaves out (horses, llamas, fish, striders, turtles and more).
Each model loads only when its mob's mod is installed (Vanilla Backport for the copper golem, camel husk, parched and
zombie nautilus).

## How the numbers were chosen

The drops come from each mob's own loot table, measured on a test server: 400 rolls per mob, as if a player killed it.
The numbers are set to sit next to Hostile Neural Networks' own models:

- **Simulation cost** grows with the mob's health, as HNN's do: a 20-health mob costs 128 FE/t; bosses 1,024 to 8,192.
- **Fabricator output** per prediction follows HNN's own models, fitted against measured drops per kill: about
  30 × (drops per kill)^0.35 for ordinary mobs, so one drop per kill gives a stack of 32. Monsters with 100 or more
  health give what a few kills would; bosses give one and a half kills' worth.
  Uncommon items are capped at 8, rare at 2 and epic at 1, and ordinary mobs give at most 16 of a modded ingot.
- **No prediction is worth more than its simulation cost**: count × the item's value (`tools/item_values.json`, the
  Create: Mint & Machine Shipping Bin) stays at or under the model's FE/t, which is where HNN's own shulker model sits.
  Counts above that come down, to no fewer than one.
- **Bosses** give their materials (cores, essences, ingots, eggs), never trophies, heads, weapons, armour or music
  discs. Ordinary mobs don't give weapons, tools, armour, spawn eggs or music discs either. Dungeon keys are left out
  too, since they would open a dungeon's treasure without its boss; so the Slider, the Valkyrie Queen and the Eye of
  the Storm, whose other drops are only stone or a weapon, have no model.
- The **generalized prediction** follows where the mob lives: Nether, End or space, Twilight Forest, else Overworld.
- Mobs that share their drops share a model (for example all three deeplings, or horses, donkeys and mules).

`tools/mob_table.json` holds the measurements and `tools/generate_models.py` writes every model from it; the trivia
lines are in `tools/trivia.json`.

## Requirements

- Minecraft 1.21.1, NeoForge 21.1
- Hostile Neural Networks 6.6 or newer

## Licence

MIT. Made for the Create: Mint & Machine modpack.

This mod was made with the help of an AI assistant (Claude) and tested on a dedicated server.
