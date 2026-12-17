"""Stage revisions separately. The website keeps the last reviewed snapshot."""
import concurrent.futures, hashlib,json,re,time,urllib.request
from pathlib import Path
stage=Path('review')
stage.mkdir(exist_ok=True)
src=json.load(open('cbu.json'))['sources']
src.update({k:u for k,u in json.load(open('research.json'))['sources'].items() if u.startswith('https://cbu.uz/')})
expected=json.load(open('fingerprints.json'))
src.update(fx='https://cbu.uz/uz/arkhiv-kursov-valyut/json/',bop='https://cbu.uz/uz/publications/balance-of-payments/',cbuss='https://cbuss.cbu.uz/')
for name,code in [('received','BX'),('paid','BM')]:
 src[name]=f'https://api.worldbank.org/v2/country/UZB/indicator/{code}.TRF.PWKR.CD.DT?format=json&page=1'
def fetch(url,attempts=4,timeout=90):
 # Exponential backoff (2s, 4s, 8s): the CBU and World Bank hosts are intermittently slow from CI runners.
 for i in range(attempts):
  try:
   with urllib.request.urlopen(url,timeout=timeout) as r:return r.read()
  except Exception:
   if i==attempts-1:raise
   time.sleep(2**(i+1))
def check(k):
 try:
  if k=='cbuss':
   attempts=[]
   for url in (src[k],'https://cbuss.uz/'):
    try:
     with urllib.request.urlopen(url,timeout=30) as response:
      page=response.read()
     if len(page)<500 or b'<html' not in page.lower():
      raise ValueError('unexpected portal response')
     (stage/'cbuss.html').write_bytes(page)
     attempts.append(dict(url=url,sha256=hashlib.sha256(page).hexdigest()))
     break
    except Exception as err:
     attempts.append(dict(url=url,error=str(err)))
   (stage/'cbuss-access.json').write_text(json.dumps(attempts,indent=2))
   return k,'retrieved' if 'sha256' in attempts[-1] else 'error CBUSS unavailable'
  raw=fetch(src[k].split('#')[0])
  if k in expected:
   assert raw.startswith(b'%PDF')
   if hashlib.sha256(raw).hexdigest()!=expected[k]:
    (stage/(k+'.pdf')).write_bytes(raw)
    return k,'review PDF revision'
  elif k in ['paid','received']:
   a=json.loads(raw)[1]
   assert a and all(x['countryiso3code']=='UZB' for x in a)
   values=lambda rows:{x['date']:x['value'] for x in rows if x['value']!=None}
   if values(a)!=values(json.load(open(k+'.json'))[1]):
    (stage/(k+'.json')).write_bytes(raw)
    return k,'retrieved'
  elif k=='fx':
   rates={x['Ccy']:[x['Date'],x['Rate'],x['Nominal']] for x in json.loads(raw)}
   assert {'USD','RUB'}<=rates.keys()
   (stage/'fx.json').write_text(json.dumps(rates))
  else:
   assert len(raw)>500
   (stage/(k+('.pdf' if raw.startswith(b'%PDF') else '.html'))).write_bytes(raw)
  return k,'retrieved'
 except Exception as ex:return k,'error '+str(ex)
with concurrent.futures.ThreadPoolExecutor(7) as pool: result=dict(pool.map(check,src))
(stage/'status.json').write_text(json.dumps(result,indent=2))
print(result)
# CBUSS is supplementary discovery; its outage must not mark the independently
# retrieved official documents or FX pipeline as failed. Keep the warning visible.
summary=['### Publication source monitor','| Source | Result |','|---|---|']
for key,status in result.items():
 summary.append('| '+key+' | '+status.replace('|','/').replace('\n',' ')+' |')
 if status.startswith('error'):
  print('::warning::'+key+' '+status)
import os
if os.environ.get('GITHUB_STEP_SUMMARY'):
 with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f: f.write('\n'.join(summary)+'\n')
# A changed reviewed document is a review signal (staged in review/), not a retrieval failure.
for key,status in result.items():
 if status.startswith('review'):print('::warning::'+key+' '+status+' - staged in review/ for editorial check')
if any(v!='retrieved' and not v.startswith('review') for k,v in result.items() if k!='cbuss'):raise SystemExit(1)

