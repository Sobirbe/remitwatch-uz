"""Stage an editor-supplied observation on a review branch."""
import os, re
from update_data import D, dump, check, json, Path, date

row=json.loads(os.environ['OBSERVATION'])
url=row.pop('url')
check(re.fullmatch(r'https://cbu[.]uz/[a-zA-Z0-9_./%#=?+-]+',url),'CBU URL required')
rows=json.load(open(D/'remittances_series.json'))
check(set(row)==set(rows[0]),'invalid observation keys')
day=date.fromisoformat(row['release_date'])
check(day<=date.today(),'future publication')
check(day>=date.fromisoformat(row['period']+'-01'),'release precedes period')
base=Path('cbu.json')
source=json.loads(base.read_text())
key=row['source']
check(re.fullmatch('[A-Z0-9]{1,16}',key),'invalid source')
check(source['sources'].get(key,url)==url,'use a unique source ID')
source['sources'][key]=url
for n,old in enumerate(rows):
    if old['period']==row['period']:
        check(old!=row and row['status']=='revised','expected revision')
        rows[n]=row
        break
else:
    rows.append(row)
dump('remittances_series.json',rows)
source['months']=[r['usd_million'] for r in rows]
base.write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
