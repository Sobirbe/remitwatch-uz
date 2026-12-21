import csv
import sqlite3
import tempfile
from decimal import Decimal
from pathlib import Path
from scripts.regional_receipts import FIELDS, publish

with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(':memory:') as db:
    for _ in range(2):
        records = publish(db, Path(tmp))
    with (Path(tmp) / 'regional-receipts.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    stored = db.execute('SELECT * FROM regional_receipts ORDER BY rowid')
    assert rows == [dict(zip(FIELDS, map(str, row))) for row in stored]
    assert rows == [{k: str(v) for k, v in r.items()} for r in records]
    amounts = {(r['region'], r['period'], r['origin']): Decimal(r['usd_million']) for r in rows}
    assert amounts['SA','2022-H1','ALL'] - Decimal('214.2') == amounts['SA','2021-H1','ALL']
    assert amounts['SA','2022-H1','RU'] == Decimal('417.5')
    assert amounts['NG','2025-FY','ALL'] - amounts['NG','2024-FY','ALL'] == Decimal('104.0')
    assert sum(r['source_class']=='official_statement' for r in rows) == 4
    assert sum(r['source_class']=='remitwatch_calculation' for r in rows) == 1
    from unittest.mock import patch
    import json
    for record in records:
        changed = [dict(r) for r in records]
        changed[records.index(record)]['source_class'] = 'official_statistics'
        with patch.object(Path, 'read_text', return_value=json.dumps(changed)):
            try:
                publish(db, Path(tmp))
            except ValueError:
                pass
            else:
                raise AssertionError('Unverified statistical designation accepted')
