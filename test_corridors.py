"""Run after build.py with Python and Node."""
import csv,json,subprocess
from pathlib import Path

def read(name):
    with open('site/'+name+'.csv',encoding='utf8') as f:
        return list(csv.DictReader(f))

pairs={}
for row in read('countries'):
    pairs.setdefault(row['period'],{}).setdefault(row['year'],{})[row['origin']]=float(row['value'])
months=[float(r['usd_million']) for r in read('flows') if r['series']=='CBU' and r['direction']=='in' and len(r['period'])==7 and r['period']>='2019-01']
js=Path('compare.js').read_text()
script="""
const assert=require('node:assert/strict'),el={}
const document={addEventListener(){},getElementById:()=>el}
const [pairs,m]=JSON.parse(require('fs').readFileSync(0,'utf8'))
let lang=0
const t=s=>s.split('|')[lang],country=x=>x,geoPeriodLabel=()=>'test',fmt=String,signed=String
"""+js+"""
let checks=0
for(const [kind,years] of Object.entries(pairs))for(const [y,now] of Object.entries(years)){
 const prev=years[y-1]||{}, result=corridorChanges(now,prev,kind,+y,m)
 for(const row of result.rows){
  assert(!['EU','Europe','Other'].includes(row.code))
  assert.equal(row.delta,now[row.code]-prev[row.code])
 }
 if(kind.endsWith('_out')||kind==='q1_pct')assert.equal(result.residual,null)
 for(lang=0;lang<4;lang++){
  el.innerHTML=el.textContent=''
  paintCorridors(now,prev,kind,+y)
  assert(!/undefined|NaN|Infinity/.test(el.innerHTML+el.textContent))
  assert(el.innerHTML||el.textContent)
  checks++
 }
}
const sample=corridorChanges(pairs.half[2026],pairs.half[2025],'half',2026,m)
assert.equal(sample.rows.find(r=>r.code==='KZ').delta,103)
assert.equal(sample.rows.length,5)
assert.equal(sample.rows.reduce((s,r)=>s+r.delta,0)+sample.residual,9285-8215)
assert.equal(corridorChanges({US:0},{US:1},'half',2026,[]).rows[0].delta,-1)
assert.equal(corridorChanges({US:1},{US:0},'half',2026,[]).residual,null)
console.log(checks,'render checks passed',sample.residual)
"""
subprocess.run(['node','-e',script],input=json.dumps([pairs,months]),text=True,check=True)
