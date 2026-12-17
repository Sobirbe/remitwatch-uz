"""Rolling-origin check of the annual/country projection against persistence and trend-only variants.
Errors are log(1+x) differences per elapsed year; no future information is used at any origin."""
import json, math, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import country_forecast as C

def variants(points, gap):
    log = [(y, math.log1p(v)) for y, v in points]
    base = log[-1][1]
    slopes = [(b-a)/(by-ay) for i,(ay,a) in enumerate(log[-8:]) for by,b in log[-8:][i+1:]]
    drift = statistics.median(slopes) if slopes else 0
    damp = sum(C.DAMP**k for k in range(1, gap+1))
    return {'persistence': base, 'blend(current)': base + drift*damp/2, 'trend_only': base + drift*damp}

def main():
    r = json.load(open('research.json')); d = json.load(open('site/data.json'))
    series = {}
    for key in ('annual', 'annual_out'):
        codes = {cc for v in r[key].values() for cc in v}
        for cc in codes:
            pts = sorted((int(y), float(v[cc])) for y, v in r[key].items() if cc in v and v[cc] is not None and v[cc] >= 0)
            if len(pts) >= 6: series[(key, cc)] = pts
    nat = {int(y): v for y, v in r['historic_in'].items() if v is not None}
    for y in range(2019, 2019 + len(d['months'])//12): nat.setdefault(y, sum(d['months'][(y-2019)*12:(y-2019)*12+12]))
    series[('national', 'UZ')] = sorted(nat.items())
    err = {k: [] for k in ('persistence', 'blend(current)', 'trend_only')}; cover = []
    for (key, cc), pts in series.items():
        past_err = []
        for i in range(4, len(pts)):
            y, v = pts[i]; gap = y - pts[i-1][0]
            pred = variants(pts[:i], gap)
            for m, p in pred.items(): err[m].append((math.log1p(v) - p)/math.sqrt(gap))
            e = (math.log1p(v) - pred['blend(current)'])/math.sqrt(gap)
            if len(past_err) >= 3:
                s = max(C.MIN_LOG_ERROR, math.sqrt(statistics.mean(x*x for x in past_err)))
                cover.append(abs(e) <= 1.28155*s)
            past_err.append(e)
    print('series used:', len(series), '| one-step forecasts:', len(err['persistence']))
    for m, e in err.items():
        print(f'{m:16} RMSE(log) {math.sqrt(statistics.mean(x*x for x in e)):.3f}  MAE {statistics.mean(abs(x) for x in e):.3f}  bias {statistics.mean(e):+.3f}')
    print('causal 80% band coverage:', round(sum(cover)/len(cover), 2), 'n =', len(cover))
    nat_pts = series[('national', 'UZ')]
    print('national UZ series:', nat_pts)

main()
