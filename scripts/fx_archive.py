"""Build RemitWatch's public USD/UZS archive from reviewed CBU observations."""
import calendar
import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path


def read_csv(path):
    with path.open(newline='') as file:
        return list(csv.DictReader(file))


def checked_rate(effective_date, value):
    effective = date.fromisoformat(effective_date)
    rate = Decimal(value)
    if not rate.is_finite() or rate <= 0:
        raise ValueError(f'Invalid USD/UZS rate for {effective}')
    return effective.isoformat(), str(rate)


def load_archive(data_dir=Path('data')):
    monthly = {}
    for row in read_csv(data_dir / 'usd_uzs_monthly.csv'):
        month = row['month']
        year, number = map(int, month.split('-'))
        end = date(year, number, calendar.monthrange(year, number)[1]).isoformat()
        effective, rate = checked_rate(row['effective_date'], row['uzs_per_usd'])
        if effective > end or month in monthly or f'{year:04d}-{number:02d}' != month:
            raise ValueError(f'Invalid month-end USD/UZS observation for {month}')
        monthly[month] = [month, effective, rate]
    if not monthly or min(monthly) != '1994-07':
        raise ValueError('The monthly USD/UZS archive must start in July 1994')
    first_reference = date(1994, 7, 1)
    for month in sorted(monthly):
        if month != first_reference.isoformat()[:7]:
            raise ValueError(f'Gap in the audited USD/UZS backfill before {month}')
        first_reference += calendar.monthrange(first_reference.year, first_reference.month)[1] * date.resolution

    recent = {}
    for row in read_csv(data_dir / 'usd_uzs_daily.csv'):
        effective, rate = checked_rate(row['effective_date'], row['uzs_per_usd'])
        if effective in recent:
            raise ValueError(f'Duplicate USD/UZS observation for {effective}')
        recent[effective] = rate
    if not recent:
        raise ValueError('The daily USD/UZS backfill is empty')
    recent_start = min(recent)
    for row in read_csv(data_dir / 'fx_rates_history.csv'):
        if row['currency'] == 'USD' and row['date'] >= recent_start:
            effective, rate = checked_rate(row['date'], row['rate_uzs'])
            recent[effective] = rate

    last_seed_month = max(monthly)
    for effective, rate in sorted(recent.items()):
        month = effective[:7]
        if month > last_seed_month:
            monthly[month] = [month, effective, rate]

    latest = max(recent)
    return {
        'monthly': [monthly[key] for key in sorted(monthly)],
        'daily': [[day, day, recent[day]] for day in sorted(recent)],
        'latest': [latest, recent[latest]],
    }


def rub_daily(data_dir=Path('data')):
    """Calendar-day RUB/UZS rates: the collected archive, extended by later daily snapshots."""
    rows = read_csv(data_dir / 'rub_uzs_daily.csv')
    days, prev = [], None
    for r in rows:
        day = date.fromisoformat(r['date'])
        rate = float(r['adjusted_rate'])
        if prev and day != prev + date.resolution:
            raise ValueError(f'Gap in RUB/UZS daily archive before {day}')
        if not rate > 0 or r['effective_date'] > r['date']:
            raise ValueError(f'Invalid RUB/UZS row {r}')
        days.append([r['date'], r['effective_date'], rate])
        prev = day
    # Snapshots saved by the daily FX job after the archive's last day (normally rub_sync fills these first).
    extra = {r['date']: float(r['rate_uzs']) for r in read_csv(data_dir / 'fx_rates_history.csv') if r['currency'] == 'RUB' and r['date'] > days[-1][0]}
    day, effective, rate = date.fromisoformat(days[-1][0]), days[-1][1], days[-1][2]
    for snap in sorted(extra):
        while (day := day + date.resolution).isoformat() < snap:
            days.append([day.isoformat(), effective, rate])
        effective, rate = snap, extra[snap]
        days.append([snap, effective, rate])
    return days


def rub_monthly(days):
    """Calendar-day weighted monthly averages and month-end rates (same method as the collected archive)."""
    months = {}
    for d, eff, rate in days:
        months.setdefault(d[:7], []).append((d, eff, rate))
    out, prior = [], {}
    for m in sorted(months):
        rows = months[m]
        y, n = map(int, m.split('-'))
        expected = calendar.monthrange(y, n)[1]
        avg = sum(r[2] for r in rows) / len(rows)
        prev_m = f'{y - 1 if n == 1 else y}-{12 if n == 1 else n - 1:02d}'
        last_y = f'{y - 1}-{n:02d}'
        mom = 100 * (avg / prior[prev_m] - 1) if prev_m in prior else None
        yoy = 100 * (avg / prior[last_y] - 1) if last_y in prior else None
        out.append(dict(month=m, average=avg, month_end=rows[-1][2], month_end_effective=rows[-1][1],
                        observations=len(rows), expected_days=expected, complete=len(rows) == expected, last_observed=rows[-1][0], MoM_pct=mom, YoY_pct=yoy))
        prior[m] = avg
    return out


def check_rub_reference(monthly, data_dir=Path('data')):
    """The recomputed months must match the collected monthly file wherever both exist."""
    ref = {r['month'][:7]: r for r in read_csv(data_dir / 'rub_uzs_monthly_reference.csv')}
    for r in monthly:
        if r['month'] in ref and ref[r['month']]['complete'] == 'True':
            a, b = r['average'], float(ref[r['month']]['average'])
            if abs(a - b) > 1e-6 * max(1, b) or abs(r['month_end'] - float(ref[r['month']]['month_end'])) > 1e-9:
                raise ValueError(f"RUB/UZS {r['month']}: recomputed {a} differs from reference {b}")


def write_rub_csv(output, days, monthly):
    with (output / 'rub_uzs_daily.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['date', 'effective_date', 'uzs_per_rub'])
        w.writerows(days)
    with (output / 'rub_uzs_monthly.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        cols = ['month', 'average', 'month_end', 'month_end_effective', 'observations', 'expected_days', 'complete', 'MoM_pct', 'YoY_pct']
        w.writerow(cols)
        for r in monthly:
            w.writerow(['' if r[c] is None else (round(r[c], 6) if isinstance(r[c], float) else r[c]) for c in cols])


def rub_archive(output):
    days = rub_daily()
    monthly = rub_monthly(days)
    check_rub_reference(monthly)
    write_rub_csv(output, days, monthly)
    fixings = [[d, e, round(r, 4)] for d, e, r in days if d == e]
    return {
        'monthly': [[r['month'], r['month_end_effective'], round(r['month_end'], 4), round(r['average'], 4)] for r in monthly],
        'daily': fixings,
        'latest': [days[-1][1], round(days[-1][2], 4)],
    }


FX_MONTH_FIELDS = ['month','average','month_end','month_end_effective','observations','expected_days','complete']


def publish_month(record, code, usd_reviewed, latest_day):
    """An official calendar month-end observation is valid even if earlier daily coverage is incomplete."""
    row = {k:record[k] for k in FX_MONTH_FIELDS}
    if row['complete']:
        return row
    month = row['month']
    row['average'] = None  # never estimate a complete-month average
    month_end_day = f"{month}-{row['expected_days']:02d}"
    provisional = month == latest_day[:7]
    if code == 'USD' and month in usd_reviewed:
        ref = usd_reviewed[month]
        row['month_end'] = float(ref['uzs_per_usd'])
        row['month_end_effective'] = ref['effective_date']
    elif record['last_observed'] != month_end_day and not provisional:
        row['month_end'] = row['month_end_effective'] = None
    return row


# Multi-currency archive: supplied calendar-day series, with the previously reviewed
# USD month-end observations and the existing complete RUB calendar-day archive.
def build_fx(directory):
    from scripts.fx_history_sync import CURRENCIES, read
    output = directory / 'exchange-rates'
    output.mkdir(parents=True, exist_ok=True)
    archive = {}
    usd_reviewed = {r['month']:r for r in read_csv(Path('data/usd_uzs_monthly.csv'))}
    for code in CURRENCIES:
        raw = read(code)
        days = [[r['date'], r['effective_date'], float(r['adjusted_rate'])] for r in raw]
        months = rub_monthly(days)
        if code == 'RUB':
            check_rub_reference(months)
        daily_file = output / f'{code.lower()}_uzs_daily.csv'
        monthly_file = output / f'{code.lower()}_uzs_monthly.csv'
        with daily_file.open('w', newline='') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(['date','effective_date',f'uzs_per_{code.lower()}'])
            w.writerows(days)
        monthly, averages = [], []
        with monthly_file.open('w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=FX_MONTH_FIELDS,lineterminator='\n');w.writeheader()
            for record in months:
                r = publish_month(record, code, usd_reviewed, days[-1][0])
                month = r['month']
                if r['average'] is not None:
                    averages.append([month,r['month_end_effective'],round(r['average'],8),round(r['month_end'],8)])
                if r['month_end'] is not None:
                    monthly.append([month,r['month_end_effective'],round(r['month_end'],8),None if r['average'] is None else round(r['average'],8)])
                w.writerow(r)
        # Each published fixing is plotted once; the downloadable daily CSV retains every
        # available calendar-day observation, including weekends and source gaps.
        fixings = {}
        for d,e,r in days:
            if d == e: fixings[e] = [e,e,round(r,8)]
        latest = [days[-1][1],days[-1][2]]
        # Preserve already-reviewed recent USD observations until dated sync catches up.
        if code == 'USD':
            for r in read_csv(Path('data/usd_uzs_daily.csv')):
                e, v = checked_rate(r['effective_date'],r['uzs_per_usd'])
                if e > days[-1][0]: fixings[e] = [e,e,float(v)]
                if e > latest[0]: latest = [e,float(v)]
            if latest[0][:7] > monthly[-1][0]:
                monthly.append([latest[0][:7],latest[0],latest[1],None])
        archive[code] = {'monthly':monthly,'average':averages,'daily':[fixings[k] for k in sorted(fixings)],
                         'latest':latest,'coverage':[days[0][0],days[-1][0]]}
    # Served lazily by the Exchange rates page (exchange-rates/archive.json); the old standalone page is retired.
    (output/'archive.json').write_text(json.dumps(archive,separators=(',',':')),encoding='utf-8')
