"""Annual and same-half-year corridor projections, separate from official data.

Small samples do not justify fitting high-dimensional macroeconometric models.
Use a fixed 50:50 blend on log(1+USD million) of last-observation persistence
and a robust Theil-Sen growth trend damped by 0.85 per forecast year. Estimate
rolling-origin errors without filling missing years; scale errors by actual
elapsed time. The 50/80% bands are illustrative normal-error ranges, widening
with sqrt(h), not guaranteed calibrated predictive probabilities.
"""
import math
import statistics

HORIZON = 10
DAMP = .85
MIN_N = 5
MAX_AGE = 2
MIN_LOG_ERROR = .10


def predict(history, horizon):
    recent = history[-8:]
    log = [(y, math.log1p(v)) for y, v in recent]
    slopes = [(b-a)/(by-ay) for i, (ay,a) in enumerate(log) for by,b in log[i+1:]]
    drift = statistics.median(slopes) if slopes else 0
    baseline = log[-1][1]
    # 0.85**1 + ... + 0.85**h, which tends to a finite level.
    damped = sum(DAMP**k for k in range(1,horizon+1))
    return max(0., baseline + drift*damped/2)


def fit(values, reference_year):
    points = sorted((int(y), float(v)) for y,v in values.items()
                    if v is not None and math.isfinite(float(v)) and float(v)>=0)
    n = len(points)
    result = dict(n=n, first_actual=str(points[0][0]) if n else None,
                  last_actual=str(points[-1][0]) if n else None,
                  reference_year=reference_year, path=[])
    if n < MIN_N or points[-1][0]-points[0][0] < MIN_N-1:
        return dict(result, reason='insufficient')
    if reference_year-points[-1][0] > MAX_AGE:
        return dict(result, reason='stale')
    errors=[]
    for i in range(3,n):
        y,v=points[i]
        gap=y-points[i-1][0]
        errors.append((math.log1p(v)-predict(points[:i],gap))/math.sqrt(gap))
    rmse=math.sqrt(statistics.mean(e*e for e in errors))
    scale=max(MIN_LOG_ERROR,rmse)
    result.update(validation_n=len(errors), rmse_log=round(rmse,4),
                  scale_log=round(scale,4), limited=n<8 or len(errors)<4,
                  last_value=points[-1][1], reason=None,
                  method='persistence + damped robust log trend')
    inv=lambda x: round(max(0.,math.expm1(x)),2)
    for h in range(1,HORIZON+1):
        mu=predict(points,h)
        sd=scale*math.sqrt(h)
        result['path'].append(dict(period=str(points[-1][0]+h),
            median=inv(mu),lo50=inv(mu-.67449*sd),hi50=inv(mu+.67449*sd),
            lo80=inv(mu-1.28155*sd),hi80=inv(mu+1.28155*sd)))
    return result


def generate(research, months, coverage):
    annual_reference=2018+len(months)//12
    half_reference=2019+(len(months)-6)//12
    inflow=dict(research['historic_in'])
    for y in range(2019,annual_reference+1):
        offset=(y-2019)*12
        inflow.setdefault(str(y),sum(months[offset:offset+12]))
    outflow=dict(research['historic_out'])
    for row in coverage:
        if row['direction']=='out' and row['period'].endswith('-FY'):
            outflow.setdefault(row['period'][:4],row['rounded_usd_million'])
    annual_reference=max(annual_reference,max(map(int,outflow),default=annual_reference))
    forecasts={'ai': {'UZ':fit(inflow,annual_reference)},'ao': {'UZ':fit(outflow,annual_reference)}}
    for key in ('annual','annual_out','half','half_out'):
        series=research[key]
        codes=sorted({cc for v in series.values() for cc in v if cc in research['names']})
        ref=half_reference if key.startswith('half') else annual_reference
        forecasts[key]={cc:fit({y:v[cc] for y,v in series.items() if cc in v},ref) for cc in codes}
    return forecasts
