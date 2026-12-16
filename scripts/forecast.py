"""Model projections of monthly remittance inflows to Uzbekistan (projection only, not an official forecast).

Four models are estimated on the post-2022 regime (from January 2023) on seasonally adjusted log inflows:
  * benchmark  – same month a year earlier times the latest twelve-month growth (seasonal naive with drift);
  * bvar       – Bayesian VAR(2) of inflows and the ruble/dollar cross rate with Minnesota,
                 sum-of-coefficients and single-unit-root dummy priors; tightness chosen by marginal likelihood;
  * statespace – damped local linear trend model, variances and damping by maximum likelihood (Kalman filter);
  * midas      – ADL-MIDAS nowcast of months whose daily CBU ruble rates are already known (beta lag weights).
Each model is re-estimated at every rolling origin since September 2024. The published path combines the models
with weights inversely proportional to their out-of-sample mean squared error at each horizon, and the bands come
from the combination's own out-of-sample errors. Requires numpy and scipy; build.py falls back to the cached
data/forecast.json when they are missing.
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


# ---------- BVAR ----------
def bvar_dummies(Y, p, lam, mu=1.0, delta=1.0):
    n = Y.shape[1]
    sig = []
    for j in range(n):          # AR(1) residual scale for each variable
        y = Y[1:, j]; x = np.c_[np.ones(len(y)), Y[:-1, j]]
        b = np.linalg.lstsq(x, y, rcond=None)[0]
        sig.append(np.std(y - x @ b, ddof=2))
    sig = np.array(sig); ybar = Y[:p].mean(0)
    k = n * p + 1
    yd, xd = [], []
    for j in range(n):          # Minnesota (random walk) prior
        yrow = np.zeros(n); yrow[j] = delta * sig[j] / lam
        xrow = np.zeros(k); xrow[j] = sig[j] / lam
        yd.append(yrow); xd.append(xrow)
    for l in range(2, p + 1):
        for j in range(n):
            xrow = np.zeros(k); xrow[(l - 1) * n + j] = sig[j] * l / lam
            yd.append(np.zeros(n)); xd.append(xrow)
    for j in range(n):          # residual covariance
        yrow = np.zeros(n); yrow[j] = sig[j]
        yd.append(yrow); xd.append(np.zeros(k))
    for j in range(n):          # sum of coefficients
        yrow = np.zeros(n); yrow[j] = ybar[j] * mu
        xrow = np.zeros(k)
        for l in range(p):
            xrow[l * n + j] = ybar[j] * mu
        yd.append(yrow); xd.append(xrow)
    xrow = np.zeros(k); xrow[-1] = 1 / mu   # single unit root (dummy initial observation)
    for l in range(p):
        xrow[l * n:(l + 1) * n] = ybar / mu
    yd.append(ybar / mu); xd.append(xrow)
    xrow = np.zeros(k); xrow[-1] = 1e-4     # loose prior on the constant
    yd.append(np.zeros(n)); xd.append(xrow)
    return np.array(yd), np.array(xd)


def lagmat(Y, p):
    T, n = Y.shape
    X = np.c_[np.hstack([Y[p - l:T - l] for l in range(1, p + 1)]), np.ones(T - p)]
    return Y[p:], X


def log_ml(Yd, Xd, Ya, Xa):
    """Log marginal likelihood (up to a constant) of the conjugate dummy-observation prior."""
    def part(Y, X):
        B = np.linalg.lstsq(X, Y, rcond=None)[0]
        S = (Y - X @ B).T @ (Y - X @ B)
        T, n = Y.shape
        from scipy.special import multigammaln
        return (-n / 2 * np.linalg.slogdet(X.T @ X)[1] - (T - X.shape[1]) / 2 * np.linalg.slogdet(S)[1]
                + multigammaln((T - X.shape[1]) / 2, n))
    Y, X = np.r_[Yd, Ya], np.r_[Xd, Xa]
    return part(Y, X) - part(Yd, Xd)


def bvar(Y, h, p=2, draws=0, rng=None):
    Ya, Xa = lagmat(Y, p)
    best = None
    for lam in (0.05, 0.1, 0.2, 0.3, 0.5, 1.0):
        Yd, Xd = bvar_dummies(Y, p, lam)
        ml = log_ml(Yd, Xd, Ya, Xa)
        if best is None or ml > best[0]:
            best = (ml, lam, Yd, Xd)
    _, lam, Yd, Xd = best
    Ys, Xs = np.r_[Yd, Ya], np.r_[Xd, Xa]
    XtX = Xs.T @ Xs
    B = np.linalg.solve(XtX, Xs.T @ Ys)
    S = (Ys - Xs @ B).T @ (Ys - Xs @ B)

    def path(Bc, shocks=None):
        hist = list(Y[-p:])
        out = []
        for k in range(h):
            x = np.r_[np.concatenate([hist[-l] for l in range(1, p + 1)]), 1.0]
            y = x @ Bc + (shocks[k] if shocks is not None else 0)
            hist.append(y); out.append(y)
        return np.array(out)
    mean = path(B)
    return mean, lam


# ---------- local linear trend (state space) ----------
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


# ---------- MIDAS ----------
def beta_w(K, t2):
    x = (np.arange(K) + 0.5) / K
    w = (1 - x) ** (t2 - 1)     # beta(1, t2): weight declines with distance from the end of the month
    return w / w.sum()


def midas_x(daily, month_i, K, upto):
    """Daily log changes of RUB/UZS, counted back from the last day of month_i (days after `upto` unknown = 0)."""
    end = date(month_i // 12 + (month_i % 12 == 11), (month_i % 12 + 1) % 12 + 1, 1).toordinal() - 1
    out = np.zeros(K)
    for k in range(K):
        d = end - k
        if d <= upto and d in daily and d - 1 in daily:
            out[k] = daily[d] - daily[d - 1]
    return out


def midas(dsa, months_i, daily, targets, upto, K=60):
    """ADL-MIDAS: dsa_t = a + rho dsa_{t-1} + b sum_k w_k x_{t,k}. Returns growth nowcasts for `targets`."""
    y = dsa[1:]; ylag = dsa[:-1]
    X = np.array([midas_x(daily, m, K, upto) for m in months_i[1:]])
    best = None
    for t2 in (1.0, 1.5, 2, 3, 5, 8, 12):
        z = X @ beta_w(K, t2)
        A = np.c_[np.ones(len(y)), ylag, z]
        b, *_ = np.linalg.lstsq(A, y, rcond=None)
        ssr = float(((y - A @ b) ** 2).sum())
        if best is None or ssr < best[0]:
            best = (ssr, t2, b)
    _, t2, b = best
    out, prev = [], dsa[-1]
    for m in targets:
        g = b[0] + b[1] * prev + b[2] * (midas_x(daily, m, K, upto) @ beta_w(K, t2))
        out.append(g); prev = g
    return np.array(out)


# ---------- one origin ----------
def forecast_at(levels, T, first, cross, daily, upto, h=H):
    """Log-level forecasts for months T+1..T+h made with information up to month T (index)."""
    logr = np.log(levels)
    f = seasonal_factors(levels, first, T)
    sa = np.array([logr[i] - f[i % 12] for i in range(len(levels))])
    r0 = mi(REGIME)
    seas = np.array([f[(T + k) % 12] for k in range(1, h + 1)])
    out = {'benchmark': benchmark(logr, T, h)}
    Y = np.c_[sa[r0 - 2:T + 1], cross[r0 - 2:T + 1]]
    out['bvar'] = bvar(Y, h)[0][:, 0] + seas
    out['statespace'] = statespace(sa[r0:T + 1], h) + seas
    known = [m for m in range(T + 1, T + h + 1) if date(m // 12, m % 12 + 1, 1).toordinal() <= upto]
    if known:
        dsa = np.diff(sa[r0 - 1:T + 1])
        g = midas(dsa, list(range(r0, T + 1)), daily, known, upto)
        out['midas'] = sa[T] + np.cumsum(g) + seas[:len(known)]
    return out


def month_end_ordinal(i):
    return date(i // 12 + (i % 12 == 11), (i % 12 + 1) % 12 + 1, 1).toordinal() - 1


def run(months, start, usd_end, rub_end, rub_days, today=None):
    """months: monthly inflows (USD m) from `start`; usd_end/rub_end: month -> UZS per unit at month end;
    rub_days: [(iso date, UZS per RUB)] calendar days; today: last day with known rates."""
    first = mi(start)
    n = len(months)
    lv = np.full(first + n, np.nan); lv[first:] = months
    cross = np.full(first + n + H, np.nan)
    for i in range(first - 12, first + n + H):
        p = mp(i)
        if p in usd_end and p in rub_end:
            cross[i] = math.log(usd_end[p] / rub_end[p])     # rubles per dollar
    daily = {date.fromisoformat(d).toordinal(): math.log(r) for d, r in rub_days}
    today = today or max(daily)
    T = first + n - 1
    models = ['benchmark', 'bvar', 'statespace', 'midas']
    errors = {m: {k: [] for k in range(1, H + 1)} for m in models}
    lag_days = today - month_end_ordinal(T)        # how far daily data run beyond the last inflow month today
    origins = range(mi(FIRST_ORIGIN), T)
    paths_by_origin = {}
    for o in origins:
        fc = forecast_at(lv, o, first, cross, daily, month_end_ordinal(o) + lag_days)
        paths_by_origin[o] = fc
        for m, path in fc.items():
            for k, v in enumerate(path, 1):
                if o + k <= T:
                    errors[m][k].append(float(math.log(lv[o + k]) - v))
    live = forecast_at(lv, T, first, cross, daily, today)

    def mse(m, k):
        e = errors[m][k]
        return float(np.mean(np.square(e))) if len(e) >= 4 else None

    def kmse(m, k):        # horizons beyond the evaluated range borrow the last evaluated one
        while k > 1 and mse(m, k) is None:
            k -= 1
        return mse(m, k)

    def weights(k, avail):
        w = {m: 1 / kmse(m, k) for m in avail if kmse(m, k)}
        s = sum(w.values())
        return {m: v / s for m, v in w.items()}

    def combine(fc, k):
        avail = [m for m in fc if len(fc[m]) >= k]
        w = weights(k, avail)
        return sum(w[m] * fc[m][k - 1] for m in w), w

    comb_err = {k: [] for k in range(1, H + 1)}
    for o, fc in paths_by_origin.items():
        for k in range(1, H + 1):
            if o + k <= T:
                comb_err[k].append(float(math.log(lv[o + k]) - combine(fc, k)[0]))

    def rmse_c(k):
        while k > 1 and len(comb_err[k]) < 4:
            k -= 1
        return float(np.sqrt(np.mean(np.square(comb_err[k])))) * (1 if len(comb_err[k]) >= 4 else 1)

    path = []
    for k in range(1, H + 1):
        c, w = combine(live, k)
        s = rmse_c(k)
        kk = k
        while kk > 1 and len(comb_err[kk]) < 4:
            kk -= 1
        s *= math.sqrt(k / kk)          # widen horizons that could not be evaluated
        q = lambda z: round(math.exp(c + z * s))
        path.append(dict(period=mp(T + k), median=q(0), lo50=q(-Z50), hi50=q(Z50), lo80=q(-Z80), hi80=q(Z80),
                         weights={m: round(v, 3) for m, v in w.items()},
                         models={m: round(math.exp(live[m][k - 1])) for m in live if len(live[m]) >= k}))

    def rmse_pct(m, k):
        e = errors[m][k]
        return round(100 * float(np.sqrt(np.mean(np.square(e)))), 1) if len(e) >= 4 else None
    accuracy = {m: {str(k): rmse_pct(m, k) for k in (1, 3, 6, 12)} for m in models}
    accuracy['combined'] = {str(k): (round(100 * float(np.sqrt(np.mean(np.square(comb_err[k])))), 1) if len(comb_err[k]) >= 4 else None) for k in (1, 3, 6, 12)}
    n_eval = {str(k): len(comb_err[k]) for k in (1, 3, 6, 12)}

    # Calendar-year totals: published months plus the combined path (errors treated as fully correlated: conservative).
    totals = []
    for y in sorted({int(p['period'][:4]) for p in path}):
        known = sum(months[i - first] for i in range(first, T + 1) if i // 12 == y)
        rows = [p for p in path if int(p['period'][:4]) == y]
        if mi(f'{y}-12') > T + H or len(rows) + sum(1 for i in range(first, T + 1) if i // 12 == y) < 12:
            continue
        totals.append(dict(year=y, actual_months=12 - len(rows), median=known + sum(r['median'] for r in rows),
                           lo80=known + sum(r['lo80'] for r in rows), hi80=known + sum(r['hi80'] for r in rows)))
    return dict(made=date.fromordinal(today).isoformat(), last_actual=mp(T), regime_start=REGIME,
                first_origin=FIRST_ORIGIN, origins=len(origins), rates_through=date.fromordinal(today).isoformat(),
                path=path, accuracy=accuracy, evaluated=n_eval, totals=totals)


def inputs(data_dir=Path('data'), site_data=None):
    import csv, sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from fx_archive import rub_daily, rub_monthly, load_archive
    days = rub_daily(data_dir)
    rub_end = {r['month']: r['month_end'] for r in rub_monthly(days)}
    usd_end = {m: float(r) for m, _, r in load_archive()['monthly']}
    return usd_end, rub_end, [(d, r) for d, _, r in days]


def main():
    d = json.load(open('site/data.json'))
    usd_end, rub_end, days = inputs()
    out = run(d['months'], d['start'], usd_end, rub_end, days)
    Path('data/forecast.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('last_actual', 'accuracy', 'evaluated', 'totals')}, indent=1))
    for p in out['path']:
        print(p['period'], p['median'], p['lo80'], p['hi80'], p['models'], p['weights'])


if __name__ == '__main__':
    main()
