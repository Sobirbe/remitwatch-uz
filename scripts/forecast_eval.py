"""Strictly causal rolling-origin comparison of candidate inflow models (no look-ahead).

At each origin only information published up to that month is used: seasonal factors, model fits,
combination weights and interval widths all use errors whose target month is already realised.
Output: review/forecast_eval.json and a printed table. Run: python scripts/forecast_eval.py
"""
import json, math, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forecast as F

HS = (1, 3, 6, 12)
Z80 = 1.282


def sa_naive(levels, T, first, h):
    logr = np.log(levels); f = F.seasonal_factors(levels, first, T)
    base = logr[T] - f[T % 12]
    return np.array([base + f[(T + k) % 12] for k in range(1, h + 1)])


def seasonal_naive(levels, T, h):
    logr = np.log(levels)
    return np.array([logr[T + k - 12 * math.ceil(k / 12)] for k in range(1, h + 1)])


def collect(months, start, usd_end, rub_end, days):
    first = F.mi(start); n = len(months)
    lv = np.full(first + n, np.nan); lv[first:] = months
    cross = np.full(first + n + F.H, np.nan)
    for i in range(first - 12, first + n + F.H):
        p = F.mp(i)
        if p in usd_end and p in rub_end:
            cross[i] = math.log(usd_end[p] / rub_end[p])
    daily = {}  # MIDAS needs same-origin daily information; excluded here (nowcast-only component)
    T = first + n - 1
    paths = {}
    for o in range(F.mi(F.FIRST_ORIGIN), T):
        fc = F.forecast_at(lv, o, first, cross, daily, 0)  # upto=0 -> no MIDAS months known
        fc['seasonal_naive'] = seasonal_naive(lv, o, F.H)
        fc['sa_naive'] = sa_naive(lv, o, first, F.H)
        paths[o] = fc
    return lv, T, paths


def evaluate(lv, T, paths, members):
    """Causal combos: inverse-MSE weights from errors realised by each origin; equal weights if <4 errors."""
    names = list(next(iter(paths.values())).keys())
    err = {m: {k: {} for k in range(1, F.H + 1)} for m in names + ['inv_mse', 'equal']}  # origin -> error (log)
    pred = {m: {k: {} for k in range(1, F.H + 1)} for m in names + ['inv_mse', 'equal']}
    for o, fc in paths.items():
        for k in range(1, F.H + 1):
            if o + k > T:
                continue
            actual = math.log(lv[o + k])
            for m in names:
                pred[m][k][o] = fc[m][k - 1]
            pred['equal'][k][o] = np.mean([fc[m][k - 1] for m in members])
            past = {m: [e for oo, e in err[m][k].items() if oo + k <= o] for m in members}
            if all(len(v) >= 4 for v in past.values()):
                w = {m: 1 / np.mean(np.square(past[m])) for m in members}; s = sum(w.values())
                pred['inv_mse'][k][o] = sum(w[m] / s * fc[m][k - 1] for m in members)
            else:
                pred['inv_mse'][k][o] = pred['equal'][k][o]
            for m in names + ['equal', 'inv_mse']:
                err[m][k][o] = actual - pred[m][k][o]
    return err, pred


def metrics(lv, T, first, err, pred, models, common):
    # MASE denominator: in-sample seasonal-naive MAE of the full realised series, post-2023 regime
    r0 = F.mi(F.REGIME)
    d = [abs(lv[i] - lv[i - 12]) for i in range(max(r0, first + 12), T + 1)]
    scale = float(np.mean(d))
    out = {}
    for m in models:
        out[m] = {}
        for k in HS:
            os_ = [o for o in common[k] if o in err[m][k]]
            if len(os_) < 4:
                out[m][k] = None; continue
            e = np.array([err[m][k][o] for o in os_])
            act = np.array([lv[o + k] for o in os_]); fit = act * np.exp(-e)   # level forecasts
            # empirical 80% interval from errors realised before each origin (causal)
            hit = n = 0
            for o in os_:
                past = [x for oo, x in err[m][k].items() if oo + k <= o]
                if len(past) >= 4:
                    s = math.sqrt(np.mean(np.square(past))); n += 1
                    hit += abs(err[m][k][o]) <= Z80 * s
            out[m][k] = dict(n=len(os_), mae=round(float(np.mean(np.abs(act - fit))), 1),
                             rmse_pct=round(100 * float(np.sqrt(np.mean(e ** 2))), 1),
                             mase=round(float(np.mean(np.abs(act - fit))) / scale, 2),
                             bias_pct=round(100 * float(np.mean(e)), 1),
                             cover80=round(hit / n, 2) if n else None)
    return out


def main():
    d = json.load(open('site/data.json'))
    usd_end, rub_end, days = F.inputs()
    lv, T, paths = collect(d['months'], d['start'], usd_end, rub_end, days)
    first = F.mi(d['start'])
    members = ['benchmark', 'bvar', 'statespace']
    err, pred = evaluate(lv, T, paths, members)
    models = ['seasonal_naive', 'benchmark', 'sa_naive', 'statespace', 'bvar', 'equal', 'inv_mse']
    # common evaluation origins per horizon: where every model has a realised error AND the causal combo is past warm-up
    common = {k: sorted(set.intersection(*[set(err[m][k]) for m in models])) for k in HS}
    res = metrics(lv, T, first, err, pred, models, common)
    Path('review').mkdir(exist_ok=True)
    Path('review/forecast_eval.json').write_text(json.dumps(res, indent=1))
    print('origins per horizon:', {k: len(common[k]) for k in HS})
    for k in HS:
        print(f'\nh={k}')
        print(f"{'model':16}{'n':>3}{'MAE':>8}{'RMSE%':>8}{'MASE':>7}{'bias%':>7}{'cov80':>7}")
        for m in models:
            r = res[m][k]
            if r: print(f"{m:16}{r['n']:>3}{r['mae']:>8}{r['rmse_pct']:>8}{r['mase']:>7}{r['bias_pct']:>7}{str(r['cover80']):>7}")


if __name__ == '__main__':
    main()
