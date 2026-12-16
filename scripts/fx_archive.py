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


def build_fx(directory):
    output = directory / 'exchange-rates'
    output.mkdir(parents=True, exist_ok=True)
    data = json.dumps(load_archive(), separators=(',', ':'))
    template = Path('fx-history.html').read_text()
    (output / 'index.html').write_text(template.replace('__FX_ARCHIVE__', data), encoding='utf-8')
