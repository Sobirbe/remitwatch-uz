"""Extend the 11 CBU daily archives. One official dated all-currency request per calendar day."""
import csv
import json
import math
import os
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

CURRENCIES = ('USD','RUB','EUR','GBP','JPY','KRW','KZT','CNY','TRY','AED','SAR')
FIELDS = ('date','effective_date','nominal','quoted_rate','adjusted_rate')
URL = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/all/{}/'
UA = {'User-Agent': 'RemitWatchUZ/1.0 (+https://github.com/Sobirbe/remitwatch-uz)'}

def scale(code, effective):
    """Redenomination factor. The old Turkish lira (CBU code TRL, quoted per 1000 before 2005) became
    the new lira at 1,000,000:1 on 2005-01-01; earlier rows are expressed per new lira for continuity.
    RUB before 1998 is handled separately as a quoted-per-1000 series."""
    return 1e6 if code == 'TRY' and effective < date(2005,1,1) else 1.0

def path(code, data=Path('data')):
    return data / ('rub_uzs_daily.csv' if code == 'RUB' else f'fx_history/{code}.csv')

def read(code, data=Path('data')):
    with path(code,data).open(newline='') as f:
        rows = list(csv.DictReader(f))
    last = ''
    for row in rows:
        day = date.fromisoformat(row['date'])
        effective = date.fromisoformat(row['effective_date'])
        nominal, quoted, adjusted = (float(row[k]) for k in FIELDS[2:])
        expected = quoted if code == 'RUB' and effective.year < 1998 and nominal == 1000 else quoted / nominal * scale(code,effective)
        if row['date'] <= last or effective > day or not all(math.isfinite(v) and v > 0 for v in (nominal,quoted,adjusted)) or not math.isclose(adjusted,expected,rel_tol=1e-10):
            raise ValueError(f'invalid {code} archive row {row}')
        last = row['date']
    if not rows:
        raise ValueError(f'empty archive: {code}')
    return rows

def parse(payload, day, required=CURRENCIES):
    if not isinstance(payload,list):
        raise ValueError('CBU payload is not an array')
    result = {}
    for r in payload:
        code = r.get('Ccy')
        if code not in required:
            continue
        effective = datetime.strptime(r['Date'],'%d.%m.%Y').date()
        nominal, rate = float(r['Nominal']), float(r['Rate'])
        if code in result or effective > day or not all(math.isfinite(v) and v > 0 for v in (nominal,rate)):
            raise ValueError(f'invalid CBU observation: {code} {day}')
        adjusted = rate if code == 'RUB' and effective.year < 1998 and nominal == 1000 else rate / nominal
        result[code] = dict(zip(FIELDS,(day.isoformat(),effective.isoformat(),nominal,rate,adjusted)))
    if set(result) != set(required):
        raise ValueError(f'missing CBU rates for {day}: {set(required)-set(result)}')
    return result

def fetch(day):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(day.isoformat()),headers=UA), timeout=25) as f:
                return json.load(f)
        except Exception:
            if attempt == 2: raise
            time.sleep(1+attempt)

def extend(archives, today, get=fetch, limit=60, pause=.3):
    last = {c:date.fromisoformat(rows[-1]['date']) for c,rows in archives.items()}
    day = min(last.values()) + timedelta(days=1)
    added = {c:[] for c in archives}
    while day <= today and day <= min(last.values())+timedelta(days=limit):
        try:
            result = parse(get(day),day)
            for code in archives:
                if day <= last[code]: continue
                prev = (added[code] or archives[code])[-1]
                if result[code]['effective_date'] < prev['effective_date']:
                    raise ValueError(f'out-of-order fixing {code} {day}')
                if not .5 < result[code]['adjusted_rate']/float(prev['adjusted_rate']) < 1.5:
                    raise ValueError(f'unusually large rate change {code} {day}')
        except Exception as exc:
            # Never skip an unavailable day; successful earlier days are retained and the next run retries.
            print(f'::warning::CBU history sync stopped at {day}: {exc}')
            break
        for code in archives:
            if day > last[code]: added[code].append(result[code])
        day += timedelta(days=1)
        time.sleep(pause)
    return added

def fetch_one(code,day):
    url=URL.replace("/all/",f"/{code}/").format(day.isoformat())
    with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=20) as response:
        return json.load(response)

def repair_gaps(archives, get=fetch, limit=24, pause=.5, max_seconds=120, get_one=None):
    """Fill missing interior calendar days ONLY from CBU dated responses.

    Never invent dates before a currency's known start. Never overwrite existing
    reviewed rows. A partial historical response may repair one currency without
    affecting others, and out-of-order or contradictory fixings are rejected.
    """
    missing = {}
    for code, rows in archives.items():
        for before, after in zip(rows, rows[1:]):
            day = date.fromisoformat(before['date']) + timedelta(days=1)
            end = date.fromisoformat(after['date'])
            while day < end:
                missing.setdefault(day, {})[code] = (before, after)
                day += timedelta(days=1)
    added = {code:[] for code in archives}
    start=time.monotonic()
    for i,(day, needed) in enumerate(sorted(missing.items())):
        if i>=limit or time.monotonic()-start>=max_seconds: break
        try:
            payload=get(day)
        except Exception as e:
            print(f'::warning::Historical FX repair stopped at {day}: {e}')
            payload=[]
            if get_one is None:break
        for code,(before,after) in needed.items():
            try:
                try:
                    row=parse(payload,day,(code,))[code]
                except ValueError:
                    if get_one is None:raise
                    row=parse(get_one(code,day),day,(code,))[code]
                if not before['effective_date'] <= row['effective_date'] <= after['effective_date']:
                    raise ValueError('effective fixing conflicts with surrounding dates')
                for neighbour in (before,after):
                    if row['effective_date']==neighbour['effective_date'] and not math.isclose(float(row['adjusted_rate']),float(neighbour['adjusted_rate']),rel_tol=1e-9):
                        raise ValueError('same official fixing conflicts with existing archive')
                added[code].append(row)
            except Exception as e:
                print(f'::warning::Historical {code} {day} remains incomplete: {e}')
        time.sleep(pause)
    print('Historical FX gap dates:',len(missing),'verified repairs:',sum(map(len,added.values())))
    return added


def main():
    archives = {c:read(c) for c in CURRENCIES}
    today = datetime.now(ZoneInfo('Asia/Tashkent')).date()
    added = extend(archives,today)
    repairs = repair_gaps({code:archives[code]+added[code] for code in CURRENCIES},get_one=fetch_one)
    for code, rows in added.items():
        rows = rows + repairs[code]
        if not rows: continue
        p = path(code)
        tmp = p.with_suffix('.tmp')
        with tmp.open('w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');w.writeheader();w.writerows(sorted(archives[code]+rows,key=lambda row:row['date']))
        os.replace(tmp,p)
    print('CBU histories:', ', '.join(f'{c} +{len(added[c])}, through {(added[c] or archives[c])[-1]["date"]}' for c in CURRENCIES))
    # No silent success on a stale archive (but retain successful observations locally).
    if any((added[c] or archives[c])[-1]['date'] < (today-timedelta(days=1)).isoformat() for c in CURRENCIES):
        raise SystemExit('CBU exchange-rate archive is stale; retry the refresh.')

if __name__ == '__main__':
    main()
