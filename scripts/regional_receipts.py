"""Publish the reviewed observations without pooling channels, periods or origins."""
import csv
import datetime
import json
import math
import re
from pathlib import Path

FIELDS = 'region region_en period measure origin usd_million status note publisher published url source_class'.split()


def publish(db, output):
    records = json.loads(Path('data/regional_receipts.json').read_text())
    index = {}
    for row in records:
        key = tuple(row[k] for k in FIELDS[:5] if k != 'region_en')
        code, period, measure, origin = key
        amount = row['usd_million']
        if not (set(row) == set(FIELDS) and key not in index
                and code in 'FA XO AN SA SU BU QA NG QR TK SI JI TO NW'.split()
                and re.fullmatch(r'20[0-9]{2}-(FY|H1)', period)
                and measure in ('bank_mto_payouts', 'migrant_remittances')
                and origin in ('ALL', 'RU') and math.isfinite(amount) and amount >= 0
                and row['note']
                and (row['status'], row['source_class']) in {
                    ('reported', 'official_statement'),
                    ('derived', 'remitwatch_calculation'),
                }
                and re.fullmatch(r'https://(?:gov\.uz|www\.uza\.uz|cbu\.uz)/[a-zA-Z0-9_/-]+', row['url'])):
            raise ValueError(key)
        datetime.date.fromisoformat(row['published'])
        index[key] = amount
    for (code, period, measure, origin), value in index.items():
        if origin != 'ALL' and value > index[code, period, measure, 'ALL']:
            raise ValueError('Origin exceeds parent amount')
    db.execute('DROP TABLE IF EXISTS regional_receipts')
    db.execute('CREATE TABLE regional_receipts (' +
               ','.join(k + (' REAL' if k == 'usd_million' else ' TEXT') for k in FIELDS) +
               ', PRIMARY KEY(region,period,measure,origin))')
    db.executemany('INSERT INTO regional_receipts VALUES (' + ','.join('?' for _ in FIELDS) + ')',
                   [[row[k] for k in FIELDS] for row in records])
    with (output / 'regional-receipts.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(records)
    return records
