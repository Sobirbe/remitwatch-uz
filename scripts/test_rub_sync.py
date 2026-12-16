"""Offline checks for the RUB/UZS archive extension and monthly recomputation."""
import csv, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rub_sync
from fx_archive import rub_daily, rub_monthly, check_rub_reference

rows = list(csv.DictReader(open('data/rub_uzs_daily.csv')))
last = date.fromisoformat(rows[-1]['date'])
nxt = date.fromordinal(last.toordinal() + 1)
ok = [{'Ccy': 'RUB', 'Rate': rows[-1]['adjusted_rate'], 'Nominal': '1', 'Date': nxt.strftime('%d.%m.%Y')}]
assert len(rub_sync.extend(rows, nxt, get=lambda d: ok, pause=0)) == 1
jump = [{'Ccy': 'RUB', 'Rate': str(float(rows[-1]['adjusted_rate']) * 1.5), 'Nominal': '1', 'Date': nxt.strftime('%d.%m.%Y')}]
try:
    rub_sync.extend(rows, nxt, get=lambda d: jump, pause=0)
    raise SystemExit('a 50% jump must be rejected')
except ValueError:
    pass
try:
    rub_sync.parse([{'Ccy': 'USD', 'Rate': '1', 'Nominal': '1', 'Date': '01.01.2027'}], date(2027, 1, 1))
    raise SystemExit('a missing RUB row must be rejected')
except ValueError:
    pass
days = rub_daily()
monthly = rub_monthly(days)
check_rub_reference(monthly)
assert monthly[0]['month'] == '1994-07' and all(r['complete'] for r in monthly[:-1])
print('rub_sync tests passed')
