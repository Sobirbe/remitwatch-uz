import json,csv,sqlite3,datetime,os
from decimal import Decimal
from pathlib import Path
p=Path('site')
data=json.load(open('cbu.json'))
research=json.load(open('research.json'))
data['research']=research
from scripts.audit import country_source, publish as publish_audit
country_rows=[]
for key in ['annual','half','q1_pct','annual_out','half_out']:
 for year,amounts in research[key].items():
  for cc,v in amounts.items():
   source=country_source(research,key,year,cc)
   assert v>=0 and (key!='q1_pct' or v<=100)
   country_rows.append((year,key,cc,v,'percent' if key=='q1_pct' else 'USD million',source))
assert len(country_rows)==len({r[:3] for r in country_rows})
source_urls=data['sources']|research['sources']
AGGREGATES={'EU','Europe','Other'}
with open(p/'countries.csv','w') as f:
 writer=csv.writer(f,lineterminator="\n")
 writer.writerow(['year','period','origin','value','unit','source','is_aggregate','source_url'])
 writer.writerows([r+(int(r[2] in AGGREGATES),source_urls.get(r[5],'')) for r in country_rows])
# Direction-specific downloads contain the available monetary amounts only.
# The combined archive remains available for the full dataset, including percentage shares.
for direction,keys,filename in [('in',('annual','half'),'country-inflows.csv'),('out',('annual_out','half_out'),'country-outflows.csv')]:
 with open(p/filename,'w',encoding='utf-8',newline='') as f:
  writer=csv.writer(f,lineterminator="\n")
  writer.writerow(['year','period','country','direction','value','unit','source','is_aggregate','source_url'])
  writer.writerows([(year,key,cc,direction,v,unit,source,int(cc in AGGREGATES),source_urls.get(source,'')) for year,key,cc,v,unit,source in country_rows if key in keys])
# Export country history independently in each direction; net = inflows − outflows
# only when the same country and reporting period have both published values.
country_dir=p/'country'
country_dir.mkdir(exist_ok=True)
monetary_rows=[r for r in country_rows if r[1] in ('annual','half','annual_out','half_out')]
lookup={(year,key,cc):(v,source) for year,key,cc,v,_,source in monetary_rows}
data['country_exports']={}
for cc in sorted({r[2] for r in monetary_rows}):
 counts={}
 for direction,keys,label in [('in',('annual','half'),'inflows'),('out',('annual_out','half_out'),'outflows')]:
  observations=[(year,key.removesuffix('_out'),country,direction,v,unit,source,int(country in AGGREGATES),source_urls.get(source,'')) for year,key,country,v,unit,source in monetary_rows if country==cc and key in keys]
  counts[direction]=len(observations)
  if observations:
   with open(country_dir/f'{cc}-{label}.csv','w',encoding='utf-8',newline='') as f:
    writer=csv.writer(f,lineterminator="\n")
    writer.writerow(['year','period','country','direction','value','unit','source','is_aggregate','source_url'])
    writer.writerows(sorted(observations,key=lambda row:(row[0],row[1])))
 net_rows=[]
 for year,key,country,v,_,source in monetary_rows:
  if country!=cc or key not in ('annual','half'):continue
  other=lookup.get((year,key+'_out',cc))
  if other is None:continue
  out_value,out_source=other
  net=Decimal(str(v))-Decimal(str(out_value))
  net_rows.append((year,key,cc,net,v,out_value,'USD million',source,source_urls.get(source,''),out_source,source_urls.get(out_source,''),int(cc in AGGREGATES)))
 counts['net']=len(net_rows)
 if net_rows:
  with open(country_dir/f'{cc}-net-flows.csv','w',encoding='utf-8',newline='') as f:
   writer=csv.writer(f,lineterminator="\n")
   writer.writerow(['year','period','country','net_usd_million','inflow_usd_million','outflow_usd_million','unit','inflow_source','inflow_source_url','outflow_source','outflow_source_url','is_aggregate'])
   writer.writerows(sorted(net_rows,key=lambda row:(row[0],row[1])))
 data['country_exports'][cc]=counts
# Keep the Bank of Russia's older MTO-only observations separate from full bilateral transfers.
with open(country_dir/'RU-MTO-2008-2009.csv','w',encoding='utf-8',newline='') as f:
 writer=csv.writer(f,lineterminator="\n")
 writer.writerow(['year','country','coverage','inflow_usd_million','outflow_usd_million','source','source_url'])
 for year,(inflow,outflow) in sorted(research['russia_mto'].items()):
  source={'2008':'O','2009':'P'}[year]
  writer.writerow([year,'RU','money_transfer_operators_only',inflow,outflow,'Bank of Russia',source_urls[source]])
data['countries_csv']=(p/'countries.csv').read_text()
series=json.load(open('data/remittances_series.json'))
data['series']=series
from scripts.coverage_checks import validate
data['coverage']=validate(json.load(open('data/coverage.json')),series,data['sources']|research['sources'])
data['meta']=json.load(open('data/metadata.json'))
data['rates']=json.load(open('data/fx_rates_latest.json'))
data['commit']=os.getenv('BUILD_SHA','')[:10]
data['uzs']={r['month']:float(r['uzs_per_usd']) for r in csv.DictReader(open('data/usd_uzs_monthly.csv')) if r['month']>='2018-01'}
from scripts.fx_archive import rub_daily, rub_monthly
data['rub']={r['month']:round(r['month_end'],4) for r in rub_monthly(rub_daily()) if r['month']>='2018-01'}
m=data['months']=[r['usd_million'] for r in series]
assert len(m)>=93 and all(type(v)==int and v>0 for v in m)
assert sum(data['channels'])==100
rows=[]
for i,x in enumerate(m):
 rows.append((f'{2019+i//12}-{1+i%12:02}','CBU','in',x,series[i]['source']))
archive=data['early']=json.load(open('data/archive_2018.json'))
assert [r['period'] for r in archive['months']]==[f'2018-0{i}' for i in range(1,5)]
for key,total in [('uzs_in',28.47),('uzs_out',28.84)]:
 assert round(sum(r[key] for r in archive['months']),2)==total
for r in archive['months']:
 for key in ('in','out'):
  rows.append((r['period'],'CBU_UZS_subset',key,r['uzs_'+key],archive['source_url']))
 for key in ('in','out'):
  rows.append((r['period'],'CBU',key,r[key+'flow'],archive['source_url']))
rows.append(('2024','CBU','out',2800,'D (rounded)'))
coverage_records=json.load(open('data/coverage.json'))
for r in coverage_records:
 if r['direction']=='out' and r['period'][5:]!='FY':
  rows.append((r['period'],'CBU','out',r['rounded_usd_million'],r['source']+' (rounded)'))
w={}
for name,code in [('received','BX'),('paid','BM')]:
 if not Path(name+'.json').exists():continue
 meta,records=json.load(open(name+'.json'))
 for r in records:
  assert r['countryiso3code']=='UZB' and r['indicator']['id']==code+'.TRF.PWKR.CD.DT'
  if r['value'] is None:continue
  v=round(r['value']/1e6,1)
  assert v>=0
  w.setdefault(r['date'],{})[name]=v
  rows.append((r['date'],'WDI',name,v,code+'.TRF.PWKR.CD.DT'))
assert len(set(r[:3] for r in rows))==len(rows)
db=sqlite3.connect(p/'data.sqlite')
with db:
 db.executescript('DROP TABLE IF EXISTS flows; CREATE TABLE flows(period text, series text,direction text,usd_million real,source text,primary key(period,series,direction));')
 db.executemany('insert into flows values(?,?,?,?,?)',rows)
 db.execute('DROP TABLE IF EXISTS countries')
 db.execute('CREATE TABLE countries(year INTEGER,period TEXT,origin TEXT,value REAL,unit TEXT,source TEXT,PRIMARY KEY(year,period,origin))')
 db.executemany('INSERT INTO countries VALUES(?,?,?,?,?,?)',country_rows)
 db.execute('create table if not exists metadata(id text primary key, payload text)')
 db.execute('replace into metadata values(?,?)',('CBU',json.dumps(data)))
from scripts.regional_receipts import publish as publish_receipts
with db:
 data['regional_receipts']=publish_receipts(db,p)
def flow_url(src):
 if src.startswith('http'):return src
 if '.TRF.PWKR.' in src:return 'https://api.worldbank.org/v2/country/UZB/indicator/'+src+'?format=json'
 return source_urls.get(src.split()[0],'')
with open(p/'flows.csv','w') as f:
 c=csv.writer(f,lineterminator="\n");c.writerow(['period','series','direction','usd_million','source','source_url']);c.writerows([r+(flow_url(r[4]),) for r in rows])
data['w']=w
print(len(rows),min(w),max(w),[sum(m[i:i+12]) for i in range(0,len(m),12)])
with open(p/'annual-coverage.csv','w') as f:
 c=csv.writer(f,lineterminator='\n')
 c.writerow(['year','WDI_received_USD_mn','WDI_paid_USD_mn','CBU_12_month_inflows_USD_mn','CBU_Jan_Sep_inflows_USD_mn','CBU_months_available','CBU_reported_in_USD_mn','CBU_reported_out_USD_mn','CBU_9M_reported_in_USD_mn','CBU_9M_reported_out_USD_mn'])
 for year in range(1995,2020+(len(m)-1)//12):
  annual=w.get(str(year),{})
  k=12*(year-2019)
  months=m[k:k+12] if k>=0 else archive['months'] if year==2018 else []
  c.writerow([year,annual.get('received'),annual.get('paid'),sum(months) if len(months)==12 else None,sum(months[:9]) if len(months)>=9 else None,len(months),research['historic_in'].get(str(year)),research['historic_out'].get(str(year)),next((r['rounded_usd_million'] for r in coverage_records if r['period']==f'{year}-9M' and r['direction']=='in'),None),next((r['rounded_usd_million'] for r in coverage_records if r['period']==f'{year}-9M' and r['direction']=='out'),None)])

data['history_csv']=(p/'annual-coverage.csv').read_text()
# Model projection of monthly inflows (projection only). Recomputed when numpy/scipy are present, else the cached run is used.
try:
 from scripts import forecast as _fc
 data['forecast']=_fc.run(data['months'],data['start'])
 Path('data/forecast.json').write_text(json.dumps(data['forecast'],ensure_ascii=False,indent=1)+'\n')
except ImportError as e:
 print('forecast: using cached data/forecast.json (',e,')')
 data['forecast']=json.loads(Path('data/forecast.json').read_text())
if data['forecast']['last_actual']!=f"{int(data['start'][:4])+(int(data['start'][5:])-1+len(data['months'])-1)//12}-{(int(data['start'][5:])-1+len(data['months'])-1)%12+1:02d}":
 print('forecast: cached projection is older than the latest month; hidden')
 data['forecast']=None
try:
 from scripts import early_warning as _ew
 data['early_warning']=_ew.build(data['months'],data['start'])
 Path('data/early_warning.json').write_text(json.dumps(data['early_warning'],ensure_ascii=False,indent=1)+'\n')
except Exception as e:
 print('early warning: using cached data/early_warning.json (',e,')')
 data['early_warning']=json.loads(Path('data/early_warning.json').read_text())
try:
 from scripts import macro_indicators as _mi
 data['macro']=_mi.build(data['months'],data['start'])
 Path('data/macro_indicators.json').write_text(json.dumps(data['macro'],ensure_ascii=False,indent=1)+'\n')
except Exception as e:
 print('macro indicators: using cached data/macro_indicators.json (',e,')')
 data['macro']=json.loads(Path('data/macro_indicators.json').read_text())
from scripts.country_forecast import generate as country_projections
data['country_forecasts']=country_projections(research,m,data['coverage'],(data['forecast'] or {}).get('totals'))
data['audit']=publish_audit(p)
from scripts.ticker import validate_snapshot
macro=validate_snapshot(json.load(open('data/macro_ticker.json')))
data['powerCPI']=next((x for x in macro['indicators'] if x['indicator_id']=='inflation' and x['unit']=='percent' and x['labels']['en']=='Inflation, YoY'),None)
(p/'data.json').write_text(json.dumps(data))
ticker=Path('ticker.html').read_text().replace('__MACRO__',json.dumps(macro).replace('<',r'\u003c'))
SITE_URL=(os.getenv('SITE_URL') or 'https://remitwatch-uz.fly.dev').rstrip('/')
import hashlib,shutil as _sh
# Route modules: content-hashed files under js/ (immutable cache), loaded by the router when a route needs them.
_js=p/'js'
_sh.rmtree(_js,ignore_errors=True);_js.mkdir()
MODS={}
for _n,_src in {'explorer':Path('explorer.js').read_text(),'fx':Path('fx.js').read_text(),'world':'const WORLD_SVG='+json.dumps(Path('world.svg').read_text())+';'}.items():
    _h=hashlib.sha256(_src.encode()).hexdigest()[:10]
    (_js/f'{_n}.{_h}.js').write_text(_src)
    MODS[_n]=f'js/{_n}.{_h}.js'
(p/'index.html').write_text(Path('template.html').read_text().replace('__MODULES__',json.dumps(MODS)).replace('__ROUTE_SLUGS__','|'.join(r['path'].strip('/') for r in json.load(open('routes.json'))['routes'] if r['path']!='/' and not r.get('standalone'))).replace('__SITE_URL__',SITE_URL).replace('__TICKER__',ticker).replace('__MOTION__',Path('motion.js').read_text()).replace('__EXPLORER_CORE__',Path('explorer-core.js').read_text()).replace('__REGIONAL_MAP__',Path('uzbekistan-regions.svg').read_text()).replace('__OVERVIEW__',Path('overview.js').read_text()+'\n'+Path('compare.js').read_text()).replace('__ROUTER__',Path('router.js').read_text().replace('__ROUTES__',json.dumps(json.load(open('routes.json'))).replace('<',r'\u003c'))).replace('__ANALYSIS__',Path('analysis.js').read_text()).replace('__LAB__',Path('lab.js').read_text()).replace('__DATA__',json.dumps(data)).replace('__CSV__',json.dumps((p/'flows.csv').read_text())))

from scripts.fx_archive import build_fx

build_fx(p)

# Per-route heads: same shell, but title and canonical already name the page for crawlers and link previews.
import html as _html,re as _re
_shell=(p/'index.html').read_text()
(p/'_r').mkdir(exist_ok=True)
for _r in json.load(open('routes.json'))['routes']:
    if _r['path']=='/' or _r.get('standalone'): continue
    _h=_re.sub(r'<title>[^<]*</title>','<title>'+_html.escape(_r['title'].split('|')[0])+' · RemitWatch UZ</title>',_shell,count=1)
    _h=_h.replace('<link rel=canonical href="'+SITE_URL+'/">','<link rel=canonical href="'+SITE_URL+_r['path']+'">',1)
    assert _h!=_shell and SITE_URL+_r['path'] in _h
    (p/'_r'/(_r['id']+'.html')).write_text(_h)
import shutil
shutil.copytree('static',p,dirs_exist_ok=True)
(p/'robots.txt').write_text('User-agent: *\nAllow: /\n\nSitemap: '+SITE_URL+'/sitemap.xml\n')
routes=json.load(open('routes.json'))['routes']
urls=[SITE_URL+'/',SITE_URL+'/?lang=RU',SITE_URL+'/?lang=EN',SITE_URL+'/?lang=CY']+[SITE_URL+r['path'] for r in routes if r['path']!='/' and not r.get('standalone')]+[SITE_URL+'/audit/index.html']
(p/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+u.replace('&','&amp;')+'</loc></url>\n' for u in urls)+'</urlset>\n')
