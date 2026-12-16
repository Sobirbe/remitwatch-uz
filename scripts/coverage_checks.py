"""Review aggregate statistics only. Never load transaction IDs or personal records."""
import math
from decimal import Decimal, ROUND_HALF_UP

ALLOWED = set('period direction source page rounded_usd_million transactions unique_people female_people channel_value_pct'.split())

def require(test, message):
    if not test:
        raise ValueError(message)

def validate(records, series, sources):
    values = {r['period']:r['usd_million'] for r in series}
    seen = set()
    output = []
    for r in records:
        require(set(r)==ALLOWED,'Unexpected aggregate fields')
        year,span = r['period'].split('-')
        require(len(year)==4 and year.isdigit() and span in ('Q1','H1','9M','FY'),'Period')
        key = (r['period'],r['direction'])
        require(key not in seen and key[1] in ('in','out'),'Direction or duplicate')
        seen.add(key)
        require(r['source'] in sources and type(r['page']) is int and r['page']>0,'Source')
        amount = r['rounded_usd_million']
        require(type(amount) is int and amount>0 and amount%100==0,'Expected USD 100m precision')
        total = None
        if key[1]=='in':
            end = {'Q1':3,'H1':6,'9M':9,'FY':12}[span]
            months = [f'{year}-{j:02d}' for j in range(1,end+1)]
            require(all(m in values for m in months),'Missing months')
            total = sum(values[m] for m in months)
            require(Decimal(total).quantize(Decimal('1E2'),rounding=ROUND_HALF_UP)==amount,
                    f'{key}: monthly total differs from bulletin beyond rounding')
        channels = r['channel_value_pct']
        if channels is not None:
            require(len(channels)==3 and all(type(n) in (float,int) and 0<=n<=100 for n in channels)
                    and math.isclose(sum(channels),100,abs_tol=0.15),'Channel value shares')
        tx,people,female = (r[k] for k in ('transactions','unique_people','female_people'))
        require(all(v is None or type(v) is int and v>=0 for v in (tx,people,female)), 'Invalid count')
        require(tx!=0 and people!=0,'Positive amount without transfers or people')
        require(people is None or tx is None or people<=tx,'People exceed transfers')
        require(female is None or people is not None and female<=people,'Invalid subgroup')
        url = sources[r['source']].split('#')[0]+'#page='+str(r['page'])
        output.append(dict(r,source_url=url,monthly_sum_usd_million=total,
                           approx_usd_per_transaction=(total or amount)*1e6/tx if tx else None,
                           female_share_pct=100*female/people if female is not None else None))
    return output
