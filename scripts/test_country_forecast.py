"""Deterministic tests for per-corridor annual and same-period forecasts."""
import json, math
from pathlib import Path
from country_forecast import fit, generate, HORIZON, BAND_SCALE
ROOT=Path(__file__).resolve().parent.parent
r=json.loads((ROOT/'research.json').read_text())
data=json.loads((ROOT/'data/remittances_series.json').read_text())
coverage=json.loads((ROOT/'data/coverage.json').read_text())
f=generate(r,[x['usd_million'] for x in data],coverage)
us=f['annual']['US']
assert us['last_actual']==max(y for y,v in r['annual'].items() if 'US' in v)
assert len(us['path'])==HORIZON and us['n']>=5
for key,group in f.items():
    for cc,m in group.items():
        if m['reason']: assert not m['path'];continue
        assert len(m['path'])==HORIZON and m['validation_n']>=2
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
# bands carry the pooled calibration scale; national years covered by the monthly model use that model
base=fit({str(y):v for y,v in zip(range(2014,2026),[10,12,11,13,15,14,16,18,17,19,21,20])},2025)
assert math.isclose(base['path'][0]['hi80']>base['path'][0]['median'],True) and BAND_SCALE>1
totals=[dict(year=2026,actual_months=9,median=20600,lo50=20300,hi50=20900,lo80=19950,hi80=21400)]
g=generate(r,[x['usd_million'] for x in data],coverage,totals)['ai']['UZ']['path'][0]
assert g['period']=='2026' and g['basis']=='monthly_model' and g['lo80']==19950 and g['hi80']==21400
assert 'basis' not in generate(r,[x['usd_million'] for x in data],coverage)['ai']['UZ']['path'][0]
print('Country and annual forecast tests passed:', {k:sum(not v['reason'] for v in a.values()) for k,a in f.items()})
