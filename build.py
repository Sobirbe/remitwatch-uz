import json,csv,sqlite3,datetime,os
from pathlib import Path
p=Path('site')
data=json.load(open('cbu.json'))
m=data['months']
assert len(m)==93 and all(type(v)==int and v>0 for v in m)
assert sum(m[72:78])==8215 and sum(m[-9:])==15170 and sum(m[36:48])==16930
assert sum(data['channels'])==100
rows=[]
for i,x in enumerate(m):
 rows.append((f'{2019+i//12}-{1+i%12:02}','CBU','in',x,'EEFFDCAG'[i//12]))
rows.append(('2024','CBU','out',2800,'D (rounded)'))
rows.append(('2025-H1','CBU','out',1200,'C (rounded)'))
rows.append(('2026-H1','CBU','out',1300,'H (rounded)'))
w={}
for name,code in [('received','BX'),('paid','BM')]:
 if not Path(name+'.json').exists():continue
 meta,records=json.load(open(name+'.json'))
 for r in records:
  assert r['countryiso3code']=='UZB' and r['indicator']['id']==code+'.TRF.PWKR.CD.DT'
  if r['value'] is None:continue
  v=r['value']/1e6
  assert v>=0
  w.setdefault(r['date'],{})[name]=v
  rows.append((r['date'],'WDI',name,v,code+'.TRF.PWKR.CD.DT'))
assert len(set(r[:3] for r in rows))==len(rows)
db=sqlite3.connect(p/'data.sqlite')
with db:
 db.executescript('DROP TABLE IF EXISTS flows; CREATE TABLE flows(period text, series text,direction text,usd_million real,source text,primary key(period,series,direction));')
 db.executemany('insert into flows values(?,?,?,?,?)',rows)
 db.execute('create table if not exists metadata(id text primary key, payload text)')
 db.execute('replace into metadata values(?,?)',('CBU',json.dumps(data)))
with open(p/'flows.csv','w') as f:
 c=csv.writer(f);c.writerow(['period','series','direction','usd_million','source']);c.writerows(rows)
data['w']=w
(p/'data.json').write_text(json.dumps(data))
html=Path('template.html').read_text().replace('__DATA__',json.dumps(data)).replace('__CSV__',json.dumps((p/'flows.csv').read_text()))
(p/'index.html').write_text(html)
print(len(rows),min(w),max(w),[sum(m[i:i+12]) for i in range(0,len(m),12)])
with open(p/'annual-coverage.csv','w') as f:
 c=csv.writer(f)
 c.writerow(['year','WDI_received_USD_mn','WDI_paid_USD_mn','CBU_12_month_inflows_USD_mn','CBU_Jan_Sep_inflows_USD_mn','CBU_months_available'])
 for year in range(1995,2027):
  annual=w.get(str(year),{})
  k=12*(year-2019)
  months=m[k:k+12] if k>=0 else []
  c.writerow([year,annual.get('received'),annual.get('paid'),sum(months) if len(months)==12 else None,sum(months[:9]) if len(months)>=9 else None,len(months)])
