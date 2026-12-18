"""Early-warning indicators for remittance inflows (monitoring rules, not forecasts).

Every threshold is derived from, or checked against, the repository's own history and the derivation is
written to data/early_warning.json next to the rule. Statuses: normal / watch / alert / no_data.

  abrupt_decline      single-month year-on-year change: watch <= -5%, alert <= -10%. In the 81 months with a
                      comparison, all breaches fall in three episodes (2020, March 2022, 2023); none occur outside them.
  persistent_decline  consecutive months with a negative year-on-year change of the trailing 3-month sum:
                      watch >= 2, alert >= 3. History: two episodes (2020, 2023-24), both lasting 6+ months.
  forecast_surprise   one-step-ahead surprise of the monthly projection model, standardised by the error scale
                      known before the month: watch z <= -1.28 (about 10% one-sided under calibration),
                      alert z <= -2. Realised frequency over the backtest origins is reported.
  rub_depreciation / uzs_appreciation
                      30-day log change of RUB/UZS and USD/UZS: watch at the 5th and alert at the 1st
                      percentile of the adverse (negative) tail since 2018-02 (after the 2017 liberalisation).
  corridor_concentration
                      change in the top corridor's share between equivalent periods (Q1 vs Q1): watch when the
                      share rises by more than the 75th percentile of historic consecutive-year absolute changes.

Not computed: external-disruption and labour-market indicators (no reliable series in the repository) and HHI for
the latest period (published shares are grouped). Omitted rather than approximated.
"""
import csv, json, math, statistics, sys
from bisect import bisect_right
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

WATCH_YOY, ALERT_YOY = -5.0, -10.0
WATCH_RUN, ALERT_RUN = 2, 3
WATCH_Z, ALERT_Z = -1.28, -2.0
FX_START = '2018-02-01'
FX_WINDOW_DAYS = 30


def mid(i, start='2019-01'):
    y, m = int(start[:4]), int(start[5:]) - 1 + i
    return f'{y + m // 12}-{m % 12 + 1:02d}'


def classify(value, watch, alert, below=True):
    if value is None:
        return 'no_data'
    if below:
        return 'alert' if value <= alert else 'watch' if value <= watch else 'normal'
    return 'alert' if value >= alert else 'watch' if value >= watch else 'normal'


def episodes(periods):
    """Group sorted YYYY-MM strings into runs of consecutive months."""
    out = []
    for p in periods:
        y, m = int(p[:4]), int(p[5:])
        if out and (out[-1][1][0] * 12 + out[-1][1][1]) + 1 == y * 12 + m:
            out[-1][1] = (y, m)
        else:
            out.append([(y, m), (y, m)])
    f = lambda t: f'{t[0]}-{t[1]:02d}'
    return [f(a) if a == b else f'{f(a)}..{f(b)}' for a, b in out]


def decline_indicators(months, start='2019-01'):
    ids = [mid(i, start) for i in range(len(months))]
    yoy = [None] * 12 + [100 * (months[i] / months[i - 12] - 1) for i in range(12, len(months))]
    yoy3 = [None] * 14 + [100 * (sum(months[i - 2:i + 1]) / sum(months[i - 14:i - 11]) - 1) for i in range(14, len(months))]
    n = sum(v is not None for v in yoy)
    watch_hits = [ids[i] for i, v in enumerate(yoy) if v is not None and v <= WATCH_YOY]
    alert_hits = [ids[i] for i, v in enumerate(yoy) if v is not None and v <= ALERT_YOY]
    run = 0
    runs = []
    for i, v in enumerate(yoy3):
        run = run + 1 if v is not None and v < 0 else 0
        runs.append(run)
    neg_months = [ids[i] for i, v in enumerate(yoy3) if v is not None and v < 0]
    last = len(months) - 1
    mon_abrupt = {ids[i]: [round(v, 1), classify(v, WATCH_YOY, ALERT_YOY)] for i, v in enumerate(yoy) if v is not None}
    mon_run = {ids[i]: [runs[i], classify(runs[i], WATCH_RUN, ALERT_RUN, below=False)] for i, v in enumerate(yoy3) if v is not None}
    return [
        dict(id='abrupt_decline', monthly=mon_abrupt, label='Abrupt decline (single-month year-on-year)', unit='%',
             value=round(yoy[last], 1) if yoy[last] is not None else None, as_of=ids[last],
             status=classify(yoy[last], WATCH_YOY, ALERT_YOY),
             thresholds=dict(watch=WATCH_YOY, alert=ALERT_YOY),
             basis=f'{len(watch_hits)} of {n} months breached watch and {len(alert_hits)} breached alert; all fall inside the 2020, March 2022 and 2023 episodes; none occur outside them.',
             history=dict(watch=episodes(watch_hits), alert=episodes(alert_hits))),
        dict(id='persistent_decline', monthly=mon_run, label='Persistent decline (months of negative 3-month year-on-year)', unit='months',
             value=runs[last], as_of=ids[last],
             status=classify(runs[last], WATCH_RUN, ALERT_RUN, below=False),
             thresholds=dict(watch=WATCH_RUN, alert=ALERT_RUN),
             basis='Two historical episodes (2020, 2023-24), both lasting at least six months; three consecutive months separates them from one-off dips.',
             history=dict(negative_3m_yoy=episodes(neg_months)),
             latest_3m_yoy=round(yoy3[last], 1) if yoy3[last] is not None else None),
    ]


def surprise_indicator(months, start, fc):
    """Standardised one-step surprise of the monthly projection model; scale uses only past errors."""
    import numpy as np
    first = fc.mi(start)
    lv = np.full(first + len(months), np.nan); lv[first:] = months
    T = first + len(months) - 1
    errs = []                                   # (target index, log error)
    for o in range(fc.mi(fc.FIRST_ORIGIN), T):
        errs.append((o + 1, float(math.log(lv[o + 1]) - fc.forecast_at(lv, o, first, 1)['combined'][0])))
    zs = []
    for j, (t, e) in enumerate(errs):
        past = [x for _, x in errs[:j]]
        if len(past) >= 4:
            zs.append((mid(t - first, start), e / math.sqrt(statistics.mean(x * x for x in past)), e))
    last = zs[-1]
    watch = [p for p, z, _ in zs if z <= WATCH_Z]; alert = [p for p, z, _ in zs if z <= ALERT_Z]
    monthly = {p: [round(z, 2), classify(z, WATCH_Z, ALERT_Z)] for p, z, _ in zs}
    return dict(id='forecast_surprise', monthly=monthly, label='Surprise versus one-month-ahead projection', unit='z-score',
                value=round(last[1], 2), as_of=last[0], status=classify(last[1], WATCH_Z, ALERT_Z),
                thresholds=dict(watch=WATCH_Z, alert=ALERT_Z),
                basis=f'{len(watch)} of {len(zs)} backtest months at or below watch ({100 * len(watch) / len(zs):.0f}%; about 10% expected if calibrated), {len(alert)} at or below alert. Short sample: indicative only.',
                history=dict(watch=episodes(watch), alert=episodes(alert)), log_error_pct=round(100 * last[2], 1))


def fx_indicators(root=ROOT):
    out = []
    spec = [('rub_depreciation', 'RUB/UZS 30-day change (ruble weakening)', root / 'data/rub_uzs_daily.csv'),
            ('uzs_appreciation', 'USD/UZS 30-day change (soum strengthening)', root / 'data/fx_history/USD.csv')]
    for id_, label, path in spec:
        with path.open(newline='') as f:
            ser = {r['date']: float(r['adjusted_rate']) for r in csv.DictReader(f)}
        days = sorted(ser)
        chg = []
        for k in days:
            if k < FX_START:
                continue
            back = (date.fromisoformat(k) - timedelta(days=FX_WINDOW_DAYS)).isoformat()
            j = bisect_right(days, back) - 1
            if j >= 0:
                chg.append((k, 100 * math.log(ser[k] / ser[days[j]])))
        vals = sorted(v for _, v in chg)
        q = lambda p: vals[max(0, int(p * len(vals)) - 1)]
        watch, alert = round(q(0.05), 1), round(q(0.01), 1)
        hits = [k[:7] for k, v in chg if v <= watch]
        last_date, last_val = chg[-1]
        monthly = {}
        for k, v in chg:
            monthly[k[:7]] = [round(v, 1), classify(v, watch, alert), k]   # last daily reading of the month wins
        out.append(dict(id=id_, monthly=monthly, label=label, unit='% over 30 days', value=round(last_val, 1), as_of=last_date,
                        status=classify(last_val, watch, alert), thresholds=dict(watch=watch, alert=alert),
                        basis=f'5th and 1st percentile of {len(chg)} daily 30-day changes since {FX_START[:7]} (in-sample).',
                        history=dict(months_at_or_below_watch=episodes(sorted(set(hits))))))
    return out


def concentration_indicator(m, root=ROOT):
    r = json.load(open(root / 'research.json'))
    nat = {int(y): v for y, v in r['historic_in'].items()}
    for y in range(2019, 2019 + len(m) // 12):
        nat.setdefault(y, sum(m[(y - 2019) * 12:(y - 2019) * 12 + 12]))
    share = {int(y): 100 * row['RU'] / nat[int(y)] for y, row in r['annual'].items() if row.get('RU') and int(y) in nat}
    consecutive = [abs(share[y + 1] - share[y]) for y in sorted(share) if y + 1 in share]
    threshold = round(statistics.quantiles(consecutive, n=4)[2], 1) if len(consecutive) >= 4 else None
    q1 = r['q1_pct']; years = sorted(q1)
    a, b = years[-2], years[-1]
    delta = round(q1[b]['RU'] - q1[a]['RU'], 1)
    hhi = {}
    for y, row in r['annual'].items():
        if len(row) >= 30 and int(y) in nat:
            hhi[y] = round(sum((100 * v / nat[int(y)]) ** 2 for k, v in row.items() if v and k in r['names'] and k != 'EU'))
    return dict(id='corridor_concentration', available_from=f'{b}-03', label=f'Russia corridor share, Q1 {b} vs Q1 {a}', unit='pp', value=delta,
                as_of=f'{b}-Q1', status=classify(delta, threshold, threshold * 1.5, below=False) if threshold else 'no_data',
                thresholds=dict(watch=threshold, alert=round(threshold * 1.5, 1) if threshold else None),
                basis=f'Watch when the share rises by more than the 75th percentile of {len(consecutive)} consecutive-year absolute changes in the annual Russia share (2014-2021); alert at 1.5 times that.',
                level=dict(period=f'Q1 {a}', share=q1[a]['RU']), level_latest=dict(period=f'Q1 {b}', share=q1[b]['RU']),
                history=dict(annual_share_pct={str(y): round(v, 1) for y, v in sorted(share.items())},
                             annual_hhi_reported_countries={y: v for y, v in sorted(hhi.items())}),
                caveat='Annual shares exist for 2014-2021 and 2024 only; 2022, 2023 and 2025 lack a published Russia amount, so no like-for-like consecutive-year comparison is possible beyond Q1. HHI is a lower bound over reported countries and cannot be computed for the latest period.')


def build(months, start, root=ROOT):
    import forecast as fc
    d = dict(months=months, start=start)
    items = decline_indicators(months, start)
    items.append(surprise_indicator(months, start, fc))
    items += fx_indicators(root)
    items.append(concentration_indicator(months, root))
    order = {'alert': 3, 'watch': 2, 'normal': 1, 'no_data': 0}
    worst = max(items, key=lambda x: order[x['status']])['status']
    return dict(schema_version=1, made=date.today().isoformat(), latest_inflow_month=mid(len(d['months']) - 1, d['start']),
                overall=worst, indicators=items,
                not_computed=['External disruption and labour-market conditions: no reliable series in the repository.',
                              'HHI for the latest period: published shares are grouped.'],
                note='Monitoring rules, not forecasts or causal claims. Thresholds are descriptive of 2019-2026 history, which contains few downturn episodes.')


def main():
    d = json.load(open(ROOT / 'site/data.json'))
    out = build(d['months'], d['start'])
    (ROOT / 'data/early_warning.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print('overall:', out['overall'], '| as of inflow month', out['latest_inflow_month'])
    for i in out['indicators']:
        print(f"{i['id']:24} {i['status']:8} {i['value']} {i['unit']} (as of {i['as_of']}) thresholds {i['thresholds']}")


if __name__ == '__main__':
    main()
