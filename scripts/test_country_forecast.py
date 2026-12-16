"""Deterministic tests for per-corridor annual and same-period forecasts."""
import json, math
from pathlib import Path
from country_forecast import fit, generate
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/'research.json').read_text())
data=json.loads((ROOT/'data/remittances_series.json').read_text())
coverage=json.loads((ROOT/'data/coverage.json').read_text())
f=generate(r,[x['usd_million'] for x in data],coverage)
us=f['annual']['US']
assert us['last_actual']==max(y for y,v in r['annual'].items() if 'US' in v)
assert len(us['path'])==10 and us['n']>=5
for key,group in f.items():
    for cc,m in group.items():
        if m['reason']: assert not m['path'];continue
        assert len(m['path'])==10 and m['validation_n']>=2
        assert m['path'][0]['period']==str(int(m['last_actual'])+1)
        for p in m['path']:
            assert all(math.isfinite(p[k]) for k in ('median','lo50','hi50','lo80','hi80'))
            assert 0<=p['lo80']<=p['lo50']<=p['median']<=p['hi50']<=p['hi80']
assert fit({'2022':10,'2023':12,'2024':14},2024)['reason']=='insufficient'
assert fit({str(y):10 for y in range(2014,2022)},2025)['reason']=='stale'
gaps=fit({'2018':25,'2020':30,'2021':35,'2023':42,'2025':48},2025)
assert gaps['n']==5 and gaps['validation_n']==2 and gaps['limited']
flat=fit({str(y):100 for y in range(2018,2026)},2025)
assert all(p['median']==100 for p in flat['path'])
assert fit({str(y):0 for y in range(2018,2026)},2025)['path'][0]['median']==0
assert f==generate(r,[x['usd_million'] for x in data],coverage)
print('Country and annual forecast tests passed:', {k:sum(not v['reason'] for v in a.values()) for k,a in f.items()})
