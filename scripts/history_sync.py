"""Update structured historical series, retaining last good snapshots on feed errors."""
from datetime import date
from decimal import Decimal
from pathlib import Path
import json, math, re
from ticker import clean, read
from update_data import check

ARCHIVE='https://cbu.uz/ru/press_center/reviews/38771/'
def archive(raw):
    tables=re.findall(r'<table\b.*?</table>',raw,re.S)
    table,=[t for t in tables if 'Выдано всего' in clean(t) and 'Отправлено всего' in clean(t)]
    cells=[[clean(c) for c in re.findall(r'<td\b.*?</td>',tr,re.S)] for tr in re.findall(r'<tr\b.*?</tr>',table,re.S)]
    check(len(cells)==6 and 'Выдано всего' in cells[0][1] and 'Отправлено всего' in cells[0][4],'archive layout')
    def number(v):
        return Decimal(v.replace(' ','').replace(',','.'))
    result=[]
    for j,name in enumerate(['Январь','Февраль','Март','Апрель'],1):
        row=cells[j]
        check(row[0].startswith(name+' 2018') and len(row)==7,'archive month')
        inc,out=number(row[1]),number(row[4])
        check(0<inc<10000 and 0<out<10000,'archive value')
        result.append(dict(period=f'2018-{j:02}',inflow=float(inc),outflow=float(out),uzs_in=float(number(row[2])),uzs_out=float(number(row[5]))))
    for col in (1,2,4,5):
        check(sum(number(r[col]) for r in cells[1:5])==number(cells[-1][col]),'archive total')
    return dict(source_url=ARCHIVE,table=2,unit='USD_million',months=result)

def annual(payload,code):
    meta,rows=payload
    check(meta['sourceid']=='2' and meta['page']==1,'WDI metadata')
    values={}
    for row in rows:
        y,v=row['date'],row['value']
        check(row['countryiso3code']=='UZB' and row['indicator']['id']==code+'.TRF.PWKR.CD.DT','indicator')
        if v is None:continue
        check(re.fullmatch('[0-9]{4}',y) and int(y)<=date.today().year and y not in values,'WDI year')
        check(type(v) in (float,int) and math.isfinite(v) and 0<=v<1e12,'WDI USD')
        values[y]=v
    return values

def sync(fetch=read):
    statuses={}
    for name,code in [('received','BX'),('paid','BM'),('data/archive_2018',None)]:
        path=Path(name+'.json')
        try:
            old=json.loads(path.read_text())
            if code:
                url=f'https://api.worldbank.org/v2/country/UZB/indicator/{code}.TRF.PWKR.CD.DT?format=json&page=1'
                new=json.loads(fetch(url))
                prior,next_values=annual(old,code),annual(new,code)
                check(prior.keys()<=next_values.keys() and new[0]['lastupdated']>=old[0]['lastupdated'],'stale or incomplete WDI')
                statuses[name]='checked'
                if prior==next_values:continue
            else:
                new=archive(fetch(ARCHIVE))
                statuses[name]='checked'
                if old==new:continue
            path.write_text(json.dumps(new,ensure_ascii=False,allow_nan=False)+'\n')
            print('Updated',name)
        except Exception as exc:
            statuses[name]='unavailable'
            print('::warning::',name,'retained previous data',exc)
    return statuses
if __name__=='__main__':
    statuses=sync()
    Path('review').mkdir(exist_ok=True)
    Path('review/history_status.json').write_text(json.dumps(statuses,indent=2)+'\n')

