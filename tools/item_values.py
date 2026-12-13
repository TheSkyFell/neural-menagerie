# Writes tools/item_values.json: the Shipping Bin value of every item a mob in tools/mob_table.json can drop, taken
# from the Create: Mint & Machine economy's price file. generate_models.py uses it to keep each prediction's worth at or
# under its simulation cost. Run from the repository root:
#   python3 tools/item_values.py <path to config/mintmachine_economy/shipping_prices.json>
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
table = json.load(open(os.path.join(ROOT, 'tools', 'mob_table.json')))
trades = json.load(open(sys.argv[1]))['trades']
items = {item for mob in table['mobs'].values() for item in mob['drops']}
items |= {'botania:life_essence', 'botania:black_lotus', 'ars_nouveau:wilden_tribute',
          'bosses_of_mass_destruction:obsidian_heart', 'bosses_of_mass_destruction:blazing_eye'}
values = {}
for item in sorted(items):
    trade = trades.get(item)
    if trade:
        # [items sold, coin, coins, value, reason]: the value is for the whole batch of items
        values[item] = round(trade[3] / trade[0], 3)
with open(os.path.join(ROOT, 'tools', 'item_values.json'), 'w', newline='\n') as f:
    json.dump(values, f, indent=1, sort_keys=True)
    f.write('\n')
print(len(values), 'of', len(items), 'items have a value')
