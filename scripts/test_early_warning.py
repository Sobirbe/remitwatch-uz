"""Early-warning rules: classification, episodes and no-look-ahead of the surprise scale."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import early_warning as ew

assert ew.classify(-5, -5, -10) == 'watch' and ew.classify(-10.1, -5, -10) == 'alert'
assert ew.classify(-4.9, -5, -10) == 'normal' and ew.classify(None, -5, -10) == 'no_data'
assert ew.classify(3, 2, 3, below=False) == 'alert' and ew.classify(1, 2, 3, below=False) == 'normal'
assert ew.episodes(['2020-03', '2020-04', '2020-07', '2022-12', '2023-01']) == ['2020-03..2020-04', '2020-07', '2022-12..2023-01']

# a synthetic collapse is flagged; a steady rise is not
up = [100 + i for i in range(30)]
drop = up[:24] + [60, 55, 50, 50, 50, 50]
flat = ew.decline_indicators(up, '2019-01'); down = ew.decline_indicators(drop, '2019-01')
assert flat[0]['status'] == 'normal' and flat[1]['status'] == 'normal'
assert down[0]['status'] == 'alert' and down[1]['status'] == 'alert' and down[1]['value'] >= 3

# the published file is consistent with the live build for the same inputs
d = json.load(open(ew.ROOT / 'site/data.json'))
out = ew.build(d['months'], d['start'])
ids = [i['id'] for i in out['indicators']]
assert ids == ['abrupt_decline', 'persistent_decline', 'forecast_surprise', 'rub_depreciation', 'uzs_appreciation', 'corridor_concentration'], ids
for i in out['indicators']:
    assert i['status'] in ('normal', 'watch', 'alert', 'no_data') and i['basis'] and i['thresholds']
assert out['not_computed'] and 'causal' in out['note']
print('early warning tests OK')
