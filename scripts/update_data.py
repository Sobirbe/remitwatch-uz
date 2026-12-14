"""Run from repository root. Only editorially reviewed macro rows enter the build."""
import csv, json, math, sys, time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import urlopen

D = Path('data')
URL = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/'
codes = set('USD RUB EUR GBP KZT KRW TRY'.split())
fields = ['date','currency','rate_uzs']
def dump(name, value):
    (D/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def validate(rows, series):
    seen = set()
    for r in rows:
        check(set(r)==set(fields), 'FX columns')
        day = date.fromisoformat(r['date'])
        seen.add((day,r['currency']))
        v = float(r['rate_uzs'])
        check(math.isfinite(v) and v>0 and r['currency'] in codes,'FX rate')
    check(len(seen)==len(rows)==7*len({x[0] for x in seen})>0,'FX coverage')
    check(len(series)>=93,'history truncated')
    for i,r in enumerate(series):
        check(r['period']==f'{2019+i//12}-{1+i%12:02}', 'monthly sequence')
        check(type(r['usd_million']) is int and r['usd_million']>0,'monthly amount')
        check(r['status'] in ['unspecified','preliminary','revised','final'],'vintage')
        check(r['source'].isascii() and r['source'].isalnum(),'source ID')
        if r['release_date']:
            date.fromisoformat(r['release_date'])
        if i>=93:
            check(r['release_date'] and r['source'] in json.load(open('cbu.json'))['sources'],'release evidence')

def fetch(payload=None):
    for attempt in range(4):
        try:
            if payload is None:
                with urlopen(URL,timeout=25) as response:
                    payload=json.load(response)
            rows=[dict(date=datetime.strptime(r['Date'],'%d.%m.%Y').date().isoformat(),
                       currency=r['Ccy'],rate_uzs=float(r['Rate'])/float(r['Nominal']))
                  for r in payload if r['Ccy'] in codes]
            check(len(rows)==7 and len({r['date'] for r in rows})==1,'incomplete feed')
            return rows
        except Exception:
            if payload is not None or attempt==3: raise
            time.sleep(2**attempt)

def sync(mode,new=None):
    series=json.load(open(D/'remittances_series.json'))
    with open(D/'fx_rates_history.csv') as f:
        rows=list(csv.DictReader(f))
    validate(rows,series)
    if mode=='fx':
        if new is None:new=fetch()
        validate(new,series)
        check(new[0]['date']>=max(r['date'] for r in rows),'stale feed')
        rows=[r for r in rows if r['date']!=new[0]['date']]+new
    rows.sort(key=lambda r:(r['date'],r['currency']))
    for r in rows: r['rate_uzs']=float(r['rate_uzs'])
    last=series[-1]
    meta=dict(latest_period=last['period'],revision_status=last['status'],
              cbu_release_date=last['release_date'],fx_date=rows[-1]['date'])
    if mode=='check':
        check(rows[-7:]==json.load(open(D/'fx_rates_latest.json')),'FX mismatch')
        saved=json.load(open(D/'metadata.json'))
        check(all(saved[k]==v for k,v in meta.items()),'metadata mismatch')
        return
    check(mode in ('seed','fx','macro'),'unknown mode')
    if mode=='fx' and rows[-7:]==json.load(open(D/'fx_rates_latest.json')):
        print('No FX changes')
        return
    meta['last_synced_at']=None if mode=='seed' else datetime.now(timezone.utc).isoformat(timespec='seconds')
    with open(D/'fx_rates_history.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    dump('fx_rates_latest.json',rows[-7:])
    dump('metadata.json',meta)

if __name__=='__main__':
    sync(sys.argv[1])
