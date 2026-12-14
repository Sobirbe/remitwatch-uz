import json,csv,sqlite3,datetime,os
from pathlib import Path
p=Path('site')
data=json.load(open('cbu.json'))
m=data['months']
assert len(m)==39 and all(type(v)==int and v>0 for v in m)
assert sum(m[24:30])==8215 and sum(m[-3:])==3789
assert sum(data['channels'])==100
rows=[]
for i,x in enumerate(m):
 rows.append((f'{2023+i//12}-{1+i%12:02}','CBU','in',x,'D' if i<12 else 'C' if i<24 else 'A'))
rows.append(('2024','CBU','out',2800,'D (rounded)'))
rows.append(('2025-H1','CBU','out',1200,'C (rounded)'))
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
print(len(rows),min(w),max(w),sum(m[12:24]),sum(m[:12]))
