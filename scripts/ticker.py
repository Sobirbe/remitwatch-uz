"""Refresh independent public sources. Run from repository root with Python 3.12."""
import html, json, math, re, sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
if __package__:
    from . import update_data as fx
else:
    import update_data as fx

HOME='https://cbu.uz/en/'
POLICY_LIST=HOME+'monetary-policy/publications/press-releases/'
RES=HOME+'statistics/e-gdds/data/111574/'
GDP='https://api.worldbank.org/v2/country/UZB/indicator/NY.GDP.MKTP.CD?format=json'
FILE=Path('data/macro_ticker.json')
LANG=('en','uz_lat','uz_cyrl','ru')
LABELS={
 **{c:c+'/UZS' for c in ('USD','RUB','EUR')},
 'policy':'Policy rate|Asosiy stavka|Асосий ставка|Ключевая ставка',
 'inflation':'Inflation, YoY|Yillik inflyatsiya|Йиллик инфляция|Годовая инфляция',
 'reserves':'International reserves|Xalqaro zaxiralar|Халқаро захиралар|Международные резервы',
 'ratio':'Inflows / GDP|Kirim / YaIM|Кирим / ЯИМ|Поступления / ВВП'}
def record(k,v,unit,period,url,delta=None,**extra):
    words=LABELS[k].split('|')
    return dict(indicator_id=k,labels=dict(zip(LANG,words*4 if len(words)==1 else words)),
                value=v,unit=unit,delta=delta,period=period,source_url=url,**extra)
def valid(r):
    k=r['indicator_id']
    fx.check(r['unit']==('UZS' if k.isupper() else 'USD_bn' if k=='reserves' else 'percent'),'unit')
    if k=='ratio':
        fx.check(r['gdp_url']==GDP and all(x.startswith('https://cbu.uz/') for x in r['inflows_sources']),'ratio sources')
        fx.check(r['value']==round(r['inflows_usd_million']*1e8/r['gdp_usd'],4),'ratio calculation')
    fx.check(set(r['labels'])==set(LANG) and all(r['labels'].values()),'labels')
    fx.check(r['source_url'].startswith('https://cbu.uz/') or r['source_url']==fx.URL,'source')
    fx.check(isinstance(r['value'],(float,int)) and math.isfinite(r['value']),'value')
    fx.check((-30 if k=='inflation' else 0)<r['value']<(1e6 if k.isupper() else 1000),'range')
    fx.check(r['delta'] is None or math.isfinite(r['delta']),'delta')
    if r['period'] is not None:
        fmt='%Y' if k=='ratio' else '%Y-%m' if k in ('reserves','inflation') else '%Y-%m-%d'
        fx.check(datetime.strptime(r['period'],fmt).date()<=date.today(),'future period')
    else: fx.check(k=='inflation','missing period')
    if r.get('release_date'):
        fx.check(date.fromisoformat(r['release_date'])<=date.today(),'future release')
        fx.check(r['period'] and r['release_date']>=r['period'],'release precedes reference period')
    datetime.fromisoformat(r['updated_at'])
def validate_snapshot(data):
    fx.check(data['schema_version']==1 and [r['indicator_id'] for r in data['indicators']]==list(LABELS),'ticker structure')
    for r in data['indicators']:valid(r)
    fx.check(len({r['period'] for r in data['indicators'][:3]})==1,'mixed FX dates')
    return data
def clean(raw):
    return ' '.join(html.unescape(re.sub('<[^>]*>',' ',raw)).split())
def policy_release(listing, fetch):
    """Use the dated official decision and its explicit headline CPI reference month."""
    from urllib.parse import urljoin
    title_pattern=r'At its meeting on (\d{1,2} [A-Za-z]+ 20\d{2}).*?(?:keep|raise|reduce|lower|increase|cut).*?policy rate (?:at|to) ([0-9.,]+) percent'
    releases=[]
    for href,body in re.findall(r'<h3[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',listing,re.S|re.I):
        title=clean(body)
        m=re.search(title_pattern,title,re.I)
        if m:
            day=datetime.strptime(m[1],'%d %B %Y').date()
            url=urljoin(POLICY_LIST,href)
            if url.startswith(POLICY_LIST) and day<=date.today():
                releases.append((day,url,float(m[2].replace(',','.'))))
    fx.check(bool(releases),'no dated policy decision')
    day,url,value=max(releases)
    raw=fetch(url)
    title=clean(re.search(r'<h1[^>]*>(.*?)</h1>',raw,re.S|re.I)[1])
    m=re.search(title_pattern,title,re.I)
    fx.check(m and datetime.strptime(m[1],'%d %B %Y').date()==day and float(m[2].replace(',','.'))==value,'policy article mismatch')
    article=clean(re.search(r'<article[^>]*>(.*?)</article>',raw,re.S|re.I)[1])
    infl=re.search(r'In ([A-Za-z]+ 20\d{2}), annual (?:headline )?inflation (?:rose|fell|declined|increased|decreased|amounted|stood|reached|was|remained)(?: to| at)? ([0-9.,]+) percent',article,re.I)
    policy=record('policy',value,'percent',day.isoformat(),url,release_date=day.isoformat(),period_basis='decision date')
    inflation=None
    if infl:
        period=datetime.strptime(infl[1],'%B %Y').strftime('%Y-%m')
        inflation=record('inflation',float(infl[2].replace(',','.')),'percent',period,url,release_date=day.isoformat(),period_basis='headline CPI reference month')
    return policy,inflation

def reserves(s):
    fx.check('million USD, end of period' in s,'reserve unit')
    tables=re.findall(r'<table\b.*?</table>',s,re.S)
    dates=re.findall(r'>(20\d\d-\d\d)</th>',s)
    blocks=[re.findall(r'<tr\b.*?</tr>',a,re.S) for a in tables]
    idx=next(i for i,b in enumerate(blocks) if len(b)>1 and clean(b[1])=='A. Official reserve assets')
    fx.check(len(blocks[idx])==len(blocks[idx+1]),'reserve alignment')
    vals=[clean(a) for a in re.findall(r'<td\b.*?>(.*?)</td>',blocks[idx+1][1],re.S)]
    fx.check(len(dates)==len(set(dates)) and dates==sorted(dates) and len(vals)>=len(dates) and not any(vals[len(dates):]),'reserve dates')
    value=float(vals[len(dates)-1].replace(',',''))
    stamp=datetime.strptime(clean(s.split('id="pc-pdus">')[1].split('</span>')[0]),'%d %b %Y, %H:%M')
    return record('reserves',value/1000,'USD_bn',dates[-1],RES,source_updated=stamp.isoformat()+'+05:00')
def ratio(raw):
    meta,rows=json.loads(raw)
    series=json.load(open('data/remittances_series.json'))
    sources=json.load(open('cbu.json'))['sources']
    for row in sorted(rows,key=lambda x:x['date'],reverse=True):
        yr=row['date']
        months=[r for r in series if r['period'].startswith(yr+'-')]
        if not row['value'] or len(months)!=12: continue
        fx.check(row['countryiso3code']=='UZB' and row['indicator']['id']=='NY.GDP.MKTP.CD','GDP series')
        total=sum(r['usd_million'] for r in months)
        urls=list(dict.fromkeys(sources[r['source']] for r in months))
        r=record('ratio',round(total*1e8/row['value'],4),'percent',yr,urls[0],
                 gdp_url=GDP,gdp_usd=row['value'],inflows_usd_million=total,inflows_sources=urls,derived=True)
        return r
    raise ValueError('no matched annual GDP')
def rates(raw):
    payload=json.loads(raw)
    rows=fx.fetch(payload)
    fx.validate(rows,json.load(open('data/remittances_series.json')))
    fx.check(rows[0]['date']>=json.load(open('data/fx_rates_latest.json'))[0]['date'],'older FX')
    result=[]
    for r in rows:
        c=r['currency']
        if c not in ('USD','RUB','EUR'):continue
        item=next(x for x in payload if x['Ccy']==c)
        current=float(item['Rate'])
        diff=float(item['Diff'])
        fx.check(current>diff and abs(diff)<current*.5,'FX delta')
        result.append(record(c,r['rate_uzs'],'UZS',r['date'],fx.URL,round(100*diff/(current-diff),5)))
    return result,rows
def read(url):
    with urlopen(url,timeout=35) as response:
        return response.read().decode('utf-8-sig')
def refresh(fetch=read):
    old={r['indicator_id']:r for r in json.loads(FILE.read_text())['indicators']} if FILE.exists() else {}
    def save(r):
        k=r['indicator_id']
        prev=old.get(k,{})
        if prev.get('period') and r['period']:fx.check(r['period']>=prev['period'],'stale period')
        r['updated_at']=prev.get('updated_at') or datetime.now(timezone.utc).isoformat(timespec='seconds')
        valid(r)
        if prev!=r:
            r['updated_at']=datetime.now(timezone.utc).isoformat(timespec='seconds')
            old[k]=r
    statuses={}
    with ThreadPoolExecutor(4) as pool:
        jobs={u:pool.submit(fetch,u) for u in (fx.URL,POLICY_LIST,RES,GDP)}
        for name,u in [('FX',fx.URL),('policy',POLICY_LIST),('reserves',RES),('ratio',GDP)]:
            try:
                raw=jobs[u].result()
                if name=='FX':
                    items,rows=rates(raw)
                    for r in items:save(r)
                    fx.sync('fx',rows)
                elif name=='policy':
                    policy,inflation=policy_release(raw,fetch)
                    save(policy)
                    if inflation is not None:
                        save(inflation)
                        statuses['inflation']='checked'
                    else:
                        statuses['inflation']='unavailable'
                        print('::warning::No explicit headline inflation reference month in latest policy release')
                else:
                    save(reserves(raw) if u==RES else ratio(raw))
                statuses[name]='checked'
                print(name,'checked')
            except Exception as exc:
                statuses[name]='unavailable'
                if name=='policy': statuses['inflation']='unavailable'
                print('::warning::',name,'retaining last available snapshot:',type(exc).__name__,exc)
    out=[old[k] for k in LABELS]
    fx.dump(FILE.name,validate_snapshot(dict(schema_version=1,indicators=out)))
    return statuses
if __name__=='__main__':
    statuses=refresh()
    Path('review').mkdir(exist_ok=True)
    Path('review/ticker_status.json').write_text(json.dumps(statuses,indent=2)+'\n')

