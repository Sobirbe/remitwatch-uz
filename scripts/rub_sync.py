"""Extend data/rub_uzs_daily.csv with official CBU RUB/UZS rates up to today.

The archive (July 1994 – November 2026) was collected by Sobir Shukurov from
https://cbu.uz/uz/arkhiv-kursov-valyut/json/RUB/ . Each run asks the same endpoint for every
missing calendar day, keeps the CBU's effective date, and stops at the first failure so the
file never gets a hole. Run from the repository root.
"""
import csv, json, sys, time, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

PATH = Path('data/rub_uzs_daily.csv')
FIELDS = ['date', 'effective_date', 'nominal', 'quoted_rate', 'adjusted_rate']
URL = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/RUB/{}/'
UA = {'User-Agent': 'RemitWatchUZ/1.0 (+https://github.com/Sobirbe/remitwatch-uz)'}


def parse(payload, day):
    rows = [r for r in payload if r.get('Ccy') == 'RUB']
    if len(rows) != 1:
        raise ValueError(f'no RUB row for {day}')
    r = rows[0]
    effective = datetime.strptime(r['Date'], '%d.%m.%Y').date()
    nominal, quoted = float(r['Nominal']), float(r['Rate'])
    if effective > day or nominal <= 0 or not 0 < quoted < 1e6:
        raise ValueError(f'implausible RUB row for {day}: {r}')
    return dict(date=day.isoformat(), effective_date=effective.isoformat(), nominal=nominal,
                quoted_rate=quoted, adjusted_rate=quoted / nominal)


def fetch(day):
    with urllib.request.urlopen(urllib.request.Request(URL.format(day.isoformat()), headers=UA), timeout=40) as r:
        return json.load(r)


def extend(rows, today, get=fetch, limit=120, pause=0.6):
    last = date.fromisoformat(rows[-1]['date'])
    prev = float(rows[-1]['adjusted_rate'])
    added = []
    day = last + timedelta(days=1)
    while day <= today and len(added) < limit:
        row = parse(get(day), day)
        if abs(row['adjusted_rate'] / prev - 1) > 0.3:
            raise ValueError(f'RUB/UZS moved more than 30% on {day}: {prev} -> {row["adjusted_rate"]}')
        added.append(row)
        prev = row['adjusted_rate']
        day += timedelta(days=1)
        time.sleep(pause)
    return added


def main():
    with PATH.open(newline='') as f:
        rows = list(csv.DictReader(f))
    try:
        added = extend(rows, date.today())
    except Exception as e:
        print('::warning::RUB/UZS sync stopped:', e)
        added = []
    if added:
        with PATH.open('a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
            for r in added:
                w.writerow({k: (f'{v:.1f}' if k == 'nominal' else v) for k, v in r.items()})
    print(f'RUB/UZS: {len(added)} new day(s); archive ends {added[-1]["date"] if added else rows[-1]["date"]}')


if __name__ == '__main__':
    sys.exit(main())
