"""Model projection of monthly remittance inflows to Uzbekistan (projection only, not an official forecast).

Design (December 2026 redesign, evidence in scripts/forecast_eval.py):
  * benchmark  - same month a year earlier times the latest twelve-month growth (seasonal naive with drift);
  * statespace - damped local linear trend on seasonally adjusted log inflows (Kalman filter, variances and
                 damping by maximum likelihood), re-seasonalised with factors from complete years.
The published path is the EQUAL-WEIGHT average of the two in logs. The two make opposite errors out of sample
(the benchmark under-predicts after rapid growth, the level-persistence model over-predicts), so averaging cuts
both bias and RMSE; no weight is fitted, so the reported errors contain no look-ahead. A BVAR with the ruble
cross rate and a MIDAS nowcast were removed: in 24 rolling origins they added no accuracy (every combination
containing the BVAR was worse than the pair without it). Estimation starts in January 2023, after the 2022 surge
and its reversal. Each model is re-estimated at every rolling origin since September 2024; bands come from the
combination's realised out-of-sample log errors. With 24 overlapping origins, differences between the top
candidate pairs are within sampling noise; treat accuracy figures as indicative. Requires numpy and scipy;
build.py falls back to the cached data/forecast.json when they are missing.
"""
import json, math
from datetime import date
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

H = 15                     # months ahead (to the end of next year at the latest release)
REGIME = '2023-01'         # estimation starts after the 2022 surge and its reversal
EXCLUDE_SEASONAL = {2020, 2022}
FIRST_ORIGIN = '2024-09'
Z50, Z80 = 0.674, 1.282
HS = (1, 3, 6, 12)
MODELS = ('benchmark', 'statespace')


def mi(p):
    y, m = map(int, p.split('-'))
    return 12 * y + m - 1


def mp(i):
    return f'{i // 12}-{i % 12 + 1:02d}'


# ---------- seasonal adjustment ----------
def seasonal_factors(levels, first, last):
    """Log seasonal factors from complete calendar years up to `last` (index), excluding 2020 and 2022."""
    years = {}
    for i in range(first, last + 1):
        years.setdefault(i // 12, {})[i % 12] = levels[i]
    rows = [np.log([v[m] for m in range(12)]) for y, v in years.items() if len(v) == 12 and y not in EXCLUDE_SEASONAL]
    if len(rows) < 2:
        raise ValueError('not enough complete years for seasonal factors')
    f = np.mean([r - r.mean() for r in rows], axis=0)
    return f - f.mean()


# ---------- benchmark ----------
def benchmark(logr, T, h):
    g = (logr[T] - logr[T - 12] + sum(logr[T - j] - logr[T - j - 12] for j in range(1, 12))) / 12
    out = []
    for k in range(1, h + 1):
        base = logr[T + k - 12] if T + k - 12 <= T else out[k - 13]
        out.append(base + g)
    return np.array(out)


def kalman(y, q):
    s_eps, s_lvl, s_slp = np.exp(q[:3])
    phi = 1 / (1 + math.exp(-q[3]))          # damping of the slope, estimated in (0, 1)
    a = np.array([y[0], 0.0]); P = np.eye(2) * 1e4
    Tm = np.array([[1, 1], [0, phi]]); Q = np.diag([s_lvl, s_slp]); Z = np.array([1.0, 0.0])
    ll = 0.0
    for t, obs in enumerate(y):
        v = obs - Z @ a; F = Z @ P @ Z + s_eps
        K = P @ Z / F
        a = a + K * v; P = P - np.outer(K, Z @ P)
        if t > 1:
            ll += -0.5 * (math.log(2 * math.pi * F) + v * v / F)
        a = Tm @ a; P = Tm @ P @ Tm.T + Q
    return ll, a


def statespace(y, h):
    q0 = np.r_[np.log([np.var(np.diff(y)) / 3] * 3), 1.0]
    res = minimize(lambda q: -kalman(y, q)[0], q0, method='Nelder-Mead', options={'maxiter': 1200, 'xatol': 1e-3, 'fatol': 1e-4})
    _, a = kalman(y, res.x)
    phi = 1 / (1 + math.exp(-res.x[3]))
    out, lvl, slp = [], a[0], a[1]           # a is the one-step-ahead state
    for k in range(h):
        out.append(lvl); slp *= phi; lvl += slp
    return np.array(out)


def forecast_at(levels, T, first, h=H):
    """Log-level forecasts for months T+1..T+h made with information up to month T (index)."""
    logr = np.log(levels)
    f = seasonal_factors(levels, first, T)
    sa = np.array([logr[i] - f[i % 12] for i in range(len(levels))])
    r0 = mi(REGIME)
    seas = np.array([f[(T + k) % 12] for k in range(1, h + 1)])
    out = {'benchmark': benchmark(logr, T, h), 'statespace': statespace(sa[r0:T + 1], h) + seas}
    out['combined'] = np.mean([out[m] for m in MODELS], axis=0)
    return out


def run(months, start, today=None):
    """months: monthly inflows (USD m) from `start`."""
    first = mi(start)
    n = len(months)
    lv = np.full(first + n, np.nan); lv[first:] = months
    T = first + n - 1
    names = list(MODELS) + ['combined']
    err = {m: {k: {} for k in range(1, H + 1)} for m in names}
    origins = range(mi(FIRST_ORIGIN), T)
    for o in origins:
        fc = forecast_at(lv, o, first)
        for m in names:
            for k in range(1, H + 1):
                if o + k <= T:
                    err[m][k][o] = float(math.log(lv[o + k]) - fc[m][k - 1])
    live = forecast_at(lv, T, first)

    def sigma(k):                       # horizons beyond the evaluated range borrow the last evaluated one, widened
        kk = k
        while kk > 1 and len(err['combined'][kk]) < 4:
            kk -= 1
        e = np.array(list(err['combined'][kk].values()))
        return float(np.sqrt(np.mean(e ** 2))) * math.sqrt(k / kk)

    path = []
    for k in range(1, H + 1):
        c, s = live['combined'][k - 1], sigma(k)
        q = lambda z: round(math.exp(c + z * s))
        path.append(dict(period=mp(T + k), median=q(0), lo50=q(-Z50), hi50=q(Z50), lo80=q(-Z80), hi80=q(Z80),
                         weights={m: round(1 / len(MODELS), 3) for m in MODELS},
                         models={m: round(math.exp(live[m][k - 1])) for m in MODELS}))

    r0 = mi(REGIME)
    scale = float(np.mean([abs(lv[i] - lv[i - 12]) for i in range(max(r0, first + 12), T + 1)]))
    evaluation = {}
    for m in names:
        evaluation[m] = {}
        for k in HS:
            items = sorted(err[m][k].items())
            if len(items) < 4:
                evaluation[m][str(k)] = None; continue
            e = np.array([x for _, x in items]); act = np.array([lv[o + k] for o, _ in items])
            mae = float(np.mean(np.abs(act - act * np.exp(-e))))
            hit = tested = 0                  # causal 80% coverage: width from errors realised before each origin
            for o, x in items:
                past = [y for oo, y in err[m][k].items() if oo + k <= o]
                if len(past) >= 4:
                    tested += 1; hit += abs(x) <= Z80 * math.sqrt(np.mean(np.square(past)))
            evaluation[m][str(k)] = dict(origins=len(items), rmse_pct=round(100 * float(np.sqrt(np.mean(e ** 2))), 1),
                                         mae_usd_million=round(mae), mase=round(mae / scale, 2),
                                         bias_pct=round(100 * float(np.mean(e)), 1),
                                         coverage80=round(hit / tested, 2) if tested >= 8 else None, coverage_tests=tested)
    accuracy = {m: {str(k): (evaluation[m][str(k)] or {}).get('rmse_pct') for k in HS} for m in names}
    n_eval = {str(k): len(err['combined'][k]) for k in HS}

    # Calendar-year totals: published months plus the combined path (errors treated as fully correlated: conservative).
    totals = []
    for y in sorted({int(p['period'][:4]) for p in path}):
        known = sum(months[i - first] for i in range(first, T + 1) if i // 12 == y)
        rows = [p for p in path if int(p['period'][:4]) == y]
        if mi(f'{y}-12') > T + H or len(rows) + sum(1 for i in range(first, T + 1) if i // 12 == y) < 12:
            continue
        totals.append(dict(year=y, actual_months=12 - len(rows), median=known + sum(r['median'] for r in rows),
                           lo50=known + sum(r['lo50'] for r in rows), hi50=known + sum(r['hi50'] for r in rows),
                           lo80=known + sum(r['lo80'] for r in rows), hi80=known + sum(r['hi80'] for r in rows)))
    return dict(made=(today or date.today()).isoformat(), last_actual=mp(T), regime_start=REGIME,
                first_origin=FIRST_ORIGIN, origins=len(origins), design=dict(models=list(MODELS), weights='equal'),
                path=path, accuracy=accuracy, evaluation=evaluation, evaluated=n_eval, totals=totals)


def main():
    d = json.load(open('site/data.json'))
    out = run(d['months'], d['start'])
    Path('data/forecast.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('last_actual', 'accuracy', 'evaluated', 'totals')}, indent=1))
    for p in out['path']:
        print(p['period'], p['median'], p['lo80'], p['hi80'], p['models'])


if __name__ == '__main__':
    main()
