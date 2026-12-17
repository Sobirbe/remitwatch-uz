"""Macro indicators: arithmetic against the snapshot, definition separation, and safe sync."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import macro_indicators as mi

snap = json.loads(mi.SNAP.read_text())
d = json.load(open(mi.ROOT / 'site/data.json'))
out = mi.build(d['months'], d['start'])
by = {i['id']: i for i in out['indicators']}
v = lambda k, y: snap[k]['values'][str(y)]
assert abs(by['remit_gdp']['series']['2024'] - 100 * v('rem_in', 2024) / v('gdp', 2024)) < 0.01
assert by['remit_per_capita']['series']['2024'] == round(v('rem_in', 2024) / v('pop', 2024))
assert by['net_remittances']['series']['2024'] == round((v('rem_in', 2024) - v('rem_out', 2024)) / 1e6)
assert by['real_value_uzs']['series']['2018'] == 100.0
assert min(map(int, by['remit_gdp']['series'])) == 2018          # nothing across the 2017 rate break
# rolling twelve months reproduces the stored calendar-year total (CBU definition)
assert by['rolling_12m']['series']['2024-12'] == round(sum(d['months'][60:72])) == 14851
assert 'never combined' in out['definition_note'] and {o['id'] for o in out['omitted']} >= {'hhi', 'resilience'}
for i in out['indicators']:
    assert i['meaning'] and i['use'] and i['limitations'] and i['source']

# parse() rejects a wrong series; sync keeps the last good snapshot when retrieval fails
bad = json.dumps([{'sourceid': '2'}, [{'countryiso3code': 'UZB', 'indicator': {'id': 'OTHER'}, 'date': '2020', 'value': 1.0}]])
try: mi.parse(bad, 'NY.GDP.MKTP.CD'); raise SystemExit('wrong indicator accepted')
except AssertionError: pass
before = mi.SNAP.read_text()
def boom(url): raise OSError('down')
assert len(mi.sync(boom)) == len(mi.CODES) and mi.SNAP.read_text() == before
print('macro indicator tests OK')
