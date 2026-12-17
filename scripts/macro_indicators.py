"""Macroeconomic context indicators for remittances (Phase 6).

Only indicators with a clear interpretation, one consistent statistical definition and enough data are computed.
Ratios use the World Bank balance-of-payments series (BX.TRF.PWKR.CD.DT, personal transfers and compensation of
employees) over World Bank denominators of the same year. That series is NOT the CBU cross-border transfer
figure shown elsewhere on the site (e.g. 2024: about 17.2bn vs 14.9bn), so the two are never mixed in one ratio.

data/wb_macro.json is the last good snapshot; sync() replaces a series only with a complete, valid fetch.
"""
import json, math, re, subprocess, sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP, OUT = ROOT / 'data/wb_macro.json', ROOT / 'data/macro_indicators.json'
CODES = dict(gdp='NY.GDP.MKTP.CD', pop='SP.POP.TOTL', exports_goods='TX.VAL.MRCH.CD.WT', reserves='FI.RES.TOTL.CD',
             rem_in='BX.TRF.PWKR.CD.DT', rem_out='BM.TRF.PWKR.CD.DT', cpi='FP.CPI.TOTL')
URL = 'https://api.worldbank.org/v2/country/UZB/indicator/{}?format=json&per_page=100&date=2000:{}'


def fetch(url):
    try:
        from urllib.request import urlopen
        with urlopen(url, timeout=60) as r:
            return r.read().decode('utf-8-sig')
    except Exception:  # some proxies need curl's trust store
        return subprocess.run(['curl', '-s', '-m', '60', '--retry', '3', url], capture_output=True, text=True, check=True).stdout


def parse(raw, code):
    meta, rows = json.loads(raw)
    assert meta['sourceid'] == '2' and rows, 'WDI metadata'
    values = {}
    for r in rows:
        assert r['countryiso3code'] == 'UZB' and r['indicator']['id'] == code, 'indicator'
        v = r['value']
        if v is None:
            continue
        assert re.fullmatch('[0-9]{4}', r['date']) and int(r['date']) <= date.today().year and r['date'] not in values
        assert isinstance(v, (int, float)) and math.isfinite(v) and v > 0, 'value'
        values[r['date']] = v
    return dict(code=code, lastupdated=meta.get('lastupdated'), values=values)


def sync(get=fetch):
    snap = json.loads(SNAP.read_text()) if SNAP.exists() else {}
    kept, errors = 0, []
    for key, code in CODES.items():
        try:
            new = parse(get(URL.format(code, date.today().year)), code)
            old = snap.get(key, {}).get('values', {})
            assert set(old) <= set(new['values']), 'a previously published year disappeared'
            snap[key] = new
        except Exception as e:
            errors.append(f'{key}: {e}'); kept += 1
    SNAP.write_text(json.dumps(snap, indent=1, sort_keys=True) + '\n')
    for e in errors:
        print('::warning::macro series kept from last good snapshot -', e)
    return errors


def rate_by_year(root=ROOT):
    """Annual average UZS per USD from the CBU monthly archive (market-determined only from late 2017)."""
    import csv
    sums = {}
    for r in csv.DictReader((root / 'data/usd_uzs_monthly.csv').open()):
        y = r['month'][:4]
        sums.setdefault(y, []).append(float(r['uzs_per_usd']))
    return {y: sum(v) / len(v) for y, v in sums.items() if len(v) == 12}


def build(months, start, snap=None, rates=None):
    snap = snap or json.loads(SNAP.read_text())
    rates = rates or rate_by_year()
    S = {k: {int(y): v for y, v in d['values'].items()} for k, d in snap.items()}
    years = sorted(set(S['rem_in']) & set(S['gdp']) & set(S['pop']))
    ratio = lambda num, den, f=1.0: {y: round(f * S[num][y] / S[den][y], 2) for y in years if y in S[num] and y in S[den]}
    out = []

    def add(id, label, unit, series, meaning, use, limits, source='World Bank WDI (balance of payments)', first=None):
        s = {y: v for y, v in series.items() if first is None or y >= first}
        out.append(dict(id=id, label=label, unit=unit, source=source, series={str(y): v for y, v in sorted(s.items())},
                        latest_year=max(s), latest=s[max(s)], meaning=meaning, use=use, limitations=limits))

    add('remit_gdp', 'Remittances as a share of GDP', '% of GDP', ratio('rem_in', 'gdp', 100),
        'Size of household transfer inflows relative to the whole economy.', 'External-dependence monitoring; comparison across countries.',
        'GDP in current USD moves with the exchange rate: the 2017 unification of the official and market rates breaks the series, so compare 2018 onward.', first=2018)
    add('remit_per_capita', 'Remittances per capita', 'USD per person', {y: round(S['rem_in'][y] / S['pop'][y]) for y in years if y in S['rem_in']},
        'Average inflow per resident, not per recipient household.', 'Scale of inflows relative to the population served.',
        'Residents, not households or migrants; current USD, not inflation-adjusted.', first=2018)
    if 'rem_out' in S:
        add('net_remittances', 'Net remittance balance (received minus paid)', 'USD million',
            {y: round((S['rem_in'][y] - S['rem_out'][y]) / 1e6) for y in years if y in S['rem_out'] and y in S['rem_in']},
            'Net transfer position; outflows by foreign workers and other senders are subtracted.', 'Balance-of-payments analysis.',
            'Same World Bank definitions for both directions; the paid series is small, so net is close to gross.', first=2018)
    add('remit_goods_exports', 'Remittances relative to merchandise exports', '% of goods exports', ratio('rem_in', 'exports_goods', 100),
        'How much of the external goods earnings the transfers equal.', 'External-financing structure.',
        'Merchandise exports include non-monetary gold, which varies strongly between years.', first=2018)
    add('remit_reserves', 'Remittances relative to international reserves', '% of reserves', ratio('rem_in', 'reserves', 100),
        'Annual inflow compared with the reserve buffer.', 'Assessing how much of the external buffer one year of transfers represents.',
        'Total reserves include monetary gold at market value, so the ratio falls when the gold price rises.', first=2018)

    # Real value to recipients: UZS value of the inflow deflated by the national CPI (annual average, 2018 = 100).
    real = {}
    for y in years:
        if y >= 2018 and str(y) in rates and y in S['cpi'] and y in S['rem_in']:
            real[y] = S['rem_in'][y] * rates[str(y)] / S['cpi'][y]
    if 2018 in real:
        add('real_value_uzs', 'Real value of remittances in soums (2018 = 100)', 'index', {y: round(100 * v / real[2018], 1) for y, v in real.items()},
            'Purchasing power of the inflow in soums once price growth is removed.', 'Whether recipient households gained or lost real transfer income.',
            'Uses average annual rates and the economy-wide CPI, not the basket of recipient households; before late 2017 rates are not comparable.',
            source='World Bank WDI + CBU exchange-rate archive', first=2018)

    # Rolling twelve-month inflows on the CBU definition (the monthly series used elsewhere on the site).
    r12 = {}
    for i in range(11, len(months)):
        y, m = int(start[:4]) + (int(start[5:]) - 1 + i) // 12, (int(start[5:]) - 1 + i) % 12 + 1
        r12[f'{y}-{m:02d}'] = round(sum(months[i - 11:i + 1]))
    last = list(r12)[-1]
    yoy = {k: round(100 * r12[k] / r12[prev] - 100, 1) for k, prev in zip(list(r12)[12:], list(r12)) if prev}
    out.append(dict(id='rolling_12m', label='Rolling twelve-month inflows', unit='USD million', source='CBU monthly cross-border transfers',
                    series={k: r12[k] for k in list(r12)[-24:]}, latest_year=last, latest=r12[last], yoy_pct=yoy.get(last),
                    meaning='Inflows over the last twelve months, which removes the seasonal cycle.', use='Trend reading without seasonal noise.',
                    limitations='CBU definition (cross-border transfers through payment systems), narrower than the balance-of-payments series above.'))

    omitted = [
        dict(id='hhi', reason='Published country detail ends in 2021 and the latest periods report only grouped shares; a current HHI would be invented. The early-warning panel tracks the Russia share instead.'),
        dict(id='exchange_rate_sensitivity', reason='Two shocks (2020, 2022) dominate the sample, so any estimated elasticity would be unstable and could not be defended causally.'),
        dict(id='volatility', reason='Dominated by the 2022 surge; a single number would mislead. Growth rates and rolling inflows already show the swings.'),
        dict(id='household_fx_supply', reason='No series separates household foreign-exchange sales from other flows.'),
        dict(id='resilience', reason='No agreed, data-supported definition; would be an arbitrary composite.'),
    ]
    return dict(schema_version=1, made=date.today().isoformat(), wb_last_updated=max(d.get('lastupdated') or '' for d in snap.values()),
                definition_note='Ratios use the World Bank balance-of-payments remittance series, not the CBU transfer series shown in the main charts; the two differ in coverage and are never combined.',
                indicators=out, omitted=omitted)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'sync':
        sync()
        return
    d = json.load(open(ROOT / 'site/data.json'))
    OUT.write_text(json.dumps(build(d['months'], d['start']), ensure_ascii=False, indent=1) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
