# Writes Neural Menagerie's Hostile Neural Networks data models from tools/mob_table.json (measured on a test server)
# and tools/trivia.json (written by hand). Run from the repository root: python3 tools/generate_models.py
#
# How the numbers are chosen, so they sit next to Hostile Neural Networks' own models:
# - Simulation cost (FE/t) grows with the mob's health, matching HNN's (a 20-health mob costs 128; bosses 1024-8192).
# - Fabricator counts per prediction follow HNN's own models, fitted against measured drops per kill:
#   about 30 x (drops per kill)^0.35 for ordinary mobs (1 per kill -> 32), and 1.5 x drops per kill for bosses.
#   Uncommon items are capped at 8, rare at 2 and epic at 1; blocks dropped by bosses at what one kill gives.
# - No prediction is worth more than its simulation cost: count x item value (tools/item_values.json, the
#   Create: Mint & Machine Shipping Bin) stays at or under the model's FE/t, which is where HNN's own shulker model
#   sits. Counts above that come down; one per prediction is the least an item can give.
# - Bosses keep their unique loot (materials, cores, essences, eggs) but never trophies, heads, weapons, tools,
#   armour or music discs. Ordinary mobs lose weapons, tools, armour, spawn eggs and music discs too.
# - The generalized prediction follows where the mob lives: Nether, End or space, Twilight Forest, else Overworld.
import json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = json.load(open(os.path.join(ROOT, 'tools', 'mob_table.json')))
MOBS, ITEMS = T['mobs'], T['items']
TRIVIA = json.load(open(os.path.join(ROOT, 'tools', 'trivia.json')))
VALUES = json.load(open(os.path.join(ROOT, 'tools', 'item_values.json')))
OUT = os.path.join(ROOT, 'src', 'main', 'resources')
MODID = 'neural_menagerie'

# One model for mobs that share their drops. The first is the model's entity, the rest its variants.
GROUPS = [
    ['minecraft:horse', 'minecraft:donkey', 'minecraft:mule'],
    ['minecraft:llama', 'minecraft:trader_llama'],
    ['cataclysm:deepling', 'cataclysm:deepling_brute', 'cataclysm:deepling_angler'],
    ['cataclysm:draugr', 'cataclysm:royal_draugr', 'cataclysm:elite_draugr'],
    ['cataclysm:cindaria', 'cataclysm:hippocamtus', 'cataclysm:clawdian', 'cataclysm:urchinkin'],
    ['thaumaturge:brainy_zombie', 'thaumaturge:brainy_drowned', 'thaumaturge:brainy_husk'],
    ['thaumaturge:cultist_knight', 'thaumaturge:cultist_cleric', 'thaumaturge:cultist_ranger', 'thaumaturge:cultist_ranger_captain'],
    ['thaumaturge:turret_crossbow', 'thaumaturge:turret_crossbow_advanced'],
    ['naturalist:bear', 'naturalist:black_bear'],
    ['naturalist:desert_scorpion', 'naturalist:jungle_scorpion'],
    ['naturalist:lizard', 'naturalist:lizard_tail'],
    ['undergarden:rotwalker', 'undergarden:rotling', 'undergarden:rotbelcher', 'undergarden:rotbeast'],
    ['undergarden:mog', 'undergarden:smog_mog'],
]
# Items a mob drops that its model leaves out: a hatchling shouldn't make its parent boss's egg for a
# fraction of the boss's simulation cost.
LEAVE_OFF = {'cataclysm:the_baby_leviathan': {'cataclysm:abyssal_egg'}}
# Mobs whose only drops aren't worth simulating.
SKIP = {'minecraft:pillager', 'naturalist:butterfly', 'naturalist:caterpillar', 'naturalist:giant_isopod', 'minecraft:nautilus',
        # Beta 4: only stone or decoration, a breakable pot, a mask, and bosses whose only loot is a dungeon key and stone
        'undergarden:stoneborn', 'undergarden:sploogie', 'undergarden:mysterious_pot', 'undergarden:denizen', 'aether:sentry',
        'aether:slider', 'deep_aether:eots_controller'}
# Bosses whose drops come from code rather than their loot table: what one kill gives.
MANUAL_DROPS = {
    'botania:doppleganger': {'botania:life_essence': 6.0, 'botania:black_lotus': 2.0},
    'ars_nouveau:wilden_boss': {'ars_nouveau:wilden_tribute': 1.0},
    'bosses_of_mass_destruction:obsidilith': {'bosses_of_mass_destruction:obsidian_heart': 1.0},
    'bosses_of_mass_destruction:gauntlet': {'bosses_of_mass_destruction:blazing_eye': 1.0},
}
# Mobs that only appear in structures (no natural spawns to read a dimension from).
NETHER = {'quark:wraith', 'cataclysm:ignis', 'cataclysm:ignited_revenant', 'cataclysm:ignited_berserker', 'cataclysm:netherite_monstrosity',
          'friendsandfoes:wildfire', 'bosses_of_mass_destruction:gauntlet', 'minecraft:strider'}
END = {'bosses_of_mass_destruction:obsidilith'}
OVERWORLD_DIMS = {'minecraft:overworld', 'mintmachine:sky_islands', 'mintmachine:mines', 'mintmachine:deep_ocean',
                  'create_dimension:steamworks_realm', 'create_abyss:abyss'}
SPACE_PREFIXES = ('northstar:', 'thaumaturge:outer_lands', 'minecraft:the_end', 'create_riftborne:')

BAD_CLASS = re.compile(r'(Sword|Axe|Bow|Crossbow|Trident|Mace|Armor|Armour|Shield|Digger|Pickaxe|Shovel|Hoe|Tiered|Weapon|'
                       r'Trophy|SpawnEgg|Record|Scepter|Wand|Staff|Spear|Hammer|Glaive|Elytra|Hat|Claw)', re.I)
BOSS_COSTS = [1024, 1536, 2048, 2560, 4096, 6144, 8192]
COSTS = [32, 64, 128, 256, 512, 768, 1024, 1536, 2048]
COUNTS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64]


def nearest(value, options):
    return min(options, key=lambda o: abs(math.log(o) - math.log(max(value, 1e-9))))


def useful(item, boss):
    f = ITEMS.get(item)
    if f is None or item in EXCLUDE:
        return False
    if BAD_CLASS.search(f['class']) or 'music_disc' in item or 'spawn_egg' in item or 'trophy' in item:
        return False
    if boss and (item.endswith('_head') or item.endswith('_skull')):
        return False
    return True


def count_for(item, avg, boss, miniboss):
    f = ITEMS[item]
    if boss:
        n = nearest(max(1.0, 1.5 * avg), COUNTS[:10])
        if f.get('block'):
            n = max(1, round(avg))
    elif miniboss:
        n = nearest(max(1.0, 1.5 * avg, 8 * avg ** 0.35), COUNTS[:10])
    else:
        n = nearest(30 * avg ** 0.35, COUNTS)
    cap = {'UNCOMMON': 8, 'RARE': 2, 'EPIC': 1}.get(f.get('rarity'), 64)
    if not boss and item.endswith('_ingot'):
        cap = min(cap, 32 if item in COMMON_INGOTS else 16)
    if f['stack'] == 1:
        cap = 1
    return max(1, min(n, cap, f['stack']))


def within_value(item, n, sim):
    value = VALUES.get(item)
    if not value:
        return n
    while n > 1 and n * value > sim:
        n = max(c for c in COUNTS if c < n)
    return n


def base_prediction(eid, dims):
    if eid in NETHER:
        return 'nether'
    if eid in END:
        return 'end'
    if eid.startswith('twilightforest:'):
        return 'twilight'
    dims = set(dims)
    if not dims or dims & OVERWORLD_DIMS:
        return 'overworld'
    if dims <= {'minecraft:the_nether'}:
        return 'nether'
    if all(d.startswith(SPACE_PREFIXES) for d in dims):
        return 'end'
    if dims <= {'twilightforest:twilight_forest'}:
        return 'twilight'
    return 'overworld'


def sim_cost(hp, boss):
    if boss:
        return nearest(max(1024, 12 * hp), BOSS_COSTS)
    return nearest(min(2048, max(32, 6.4 * hp)), COSTS)


# Weapons and equipment that the class check can't tell apart from materials.
EXCLUDE = {'cataclysm:infernal_forge', 'cataclysm:sandstorm_in_a_bottle', 'cataclysm:tidal_claws', 'cataclysm:gauntlet_of_guard',
           'cataclysm:remnant_skull',
           # Dungeon keys open a dungeon's treasure chest: making them would skip its boss. The Iron Ring is an accessory.
           'aether:bronze_dungeon_key', 'aether:silver_dungeon_key', 'aether:gold_dungeon_key', 'deep_aether:brass_dungeon_key',
           'aether:iron_ring'}
# Newer vanilla mobs that 1.21.1 only has through Vanilla Backport: their models load only with it.
BACKPORT = {'minecraft:camel_husk', 'minecraft:copper_golem', 'minecraft:parched', 'minecraft:zombie_nautilus'}
COMMON_INGOTS = {'minecraft:iron_ingot', 'minecraft:gold_ingot', 'minecraft:copper_ingot'}

COLORS = {'overworld': '#7FB238', 'nether': '#D0473A', 'end': '#B068D6', 'twilight': '#2ECC9A'}


def model(members):
    eid = members[0]
    infos = [MOBS[m] for m in members if m in MOBS]
    main = MOBS[eid]
    boss = any(i['boss'] for i in infos)
    # Strong ordinary monsters (100+ health) drop like bosses do: what a kill gives, not a stack.
    miniboss = not boss and main['category'] == 'monster' and (main['hp'] or 0) >= 100
    drops = {}
    for m in members:
        for item, avg in (MANUAL_DROPS.get(m) or MOBS[m]['drops']).items():
            drops[item] = max(drops.get(item, 0), avg)
    left_off = set().union(*(LEAVE_OFF.get(m, set()) for m in members))
    keep = [(item, avg) for item, avg in drops.items() if avg > 0 and useful(item, boss) and item not in left_off]
    keep.sort(key=lambda kv: (-kv[1], kv[0]))
    if not keep:
        return None
    ns = eid.split(':')[0]
    pred = base_prediction(eid, [d for i in infos for d in i['dims']])
    hp = main['hp'] or 1
    sim = sim_cost(hp, boss)
    fab = []
    for item, avg in keep[:8]:
        d = {'id': item, 'count': within_value(item, count_for(item, avg, boss, miniboss), sim)}
        if item.split(':')[0] not in ('minecraft', ns):
            d['optional'] = True
        fab.append(d)
    size = max(main['width'], main['height'])
    display = {'scale': round(min(1.0, 2.0 / size), 2)} if size > 2.2 else {}
    conditions = [{'type': 'neoforge:mod_loaded', 'modid': 'hostilenetworks'}]
    if ns != 'minecraft':
        conditions.append({'type': 'neoforge:mod_loaded', 'modid': ns})
    if eid in BACKPORT:
        conditions.append({'type': 'neoforge:mod_loaded', 'modid': 'vanillabackport'})
    if pred == 'twilight' and ns != 'twilightforest':
        conditions.append({'type': 'neoforge:mod_loaded', 'modid': 'twilightforest'})
    path = f"{ns}/{eid.split(':')[1]}"
    return path, {
        'neoforge:conditions': conditions,
        'entity': eid,
        'variants': members[1:],
        'name_color': '#FFAA00' if boss else COLORS[pred],
        'display': display,
        'sim_cost': sim,
        'input': {'item': 'hostilenetworks:prediction_matrix'},
        'base_drop': {'id': f'hostilenetworks:{pred}_prediction'},
        'trivia': f'{MODID}.trivia.{path.replace("/", ".")}',
        'fabricator_drops': fab,
    }


def main():
    grouped = {m for g in GROUPS for m in g[1:]}
    plans = [g for g in GROUPS] + [[m] for m in sorted(MOBS) if m not in grouped and m not in SKIP
                                    and not any(m == g[0] for g in GROUPS)]
    models, lang, missing = {}, {}, []
    for members in plans:
        made = model(members)
        if made is None:
            continue
        path, data = made
        models[path] = data
        key = data['trivia']
        if path in TRIVIA:
            lang[key] = TRIVIA[path]
        else:
            missing.append(path)
    if missing:
        raise SystemExit('No trivia for: ' + ', '.join(missing))
    base = os.path.join(OUT, 'data', MODID, 'data_models')
    for path, data in sorted(models.items()):
        p = os.path.join(base, path + '.json')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', newline='\n') as f:
            json.dump(data, f, indent=2)
            f.write('\n')
    p = os.path.join(OUT, 'assets', MODID, 'lang', 'en_us.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', newline='\n') as f:
        json.dump(dict(sorted(lang.items())), f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(len(models), 'models written')


if __name__ == '__main__':
    main()
