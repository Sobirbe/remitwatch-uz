"""Offline regression check against reviewed CBU months. Run after build.py."""
import csv,json
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
s=Path('template.html').read_text()
rows=[r for r in csv.DictReader(open('site/flows.csv')) if r['series']=='CBU' and r['direction']=='in' and len(r['period'])==7]
values=[float(r['usd_million']) for r in rows if '2019-01'<=r['period']<='2026-09']
assert len(values)==93
js='const lang={selectedIndex:3},d={months:'+json.dumps(values)+'};const m=d.months,fmt='+s.split('m=d.months,fmt=')[1].split(',card=')[0]+';let i=92;\n'
js+=s[s.index('const growth=k'):s.index('const percent=x')]+s[s.index('const percent=x'):].split('\n')[0]+'\n'
js+=s[s.index('function insight(date)'):s.index('function panels(date,unit)')]+Path('compare.js').read_text()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ.get('CHROME') or None)
 page=browser.new_page(viewport={'width':360,'height':760})
 page.add_script_tag(content=js)
 page.evaluate('document.body.innerHTML=historyPanel();paintComparison()')
 assert page.evaluate('compareInflows(2025,2026,9,10).second')==15170
 assert '1,517' in page.locator('[data-result]').inner_text()
 page.locator('[name=months]').select_option('10')
 assert 'Incomplete' in page.inner_text('body')
 page.locator('[name=months]').select_option('9')
 page.locator('[name=shock]').fill('0')
 assert 'Loss 0' in page.inner_text('body')
 print(page.evaluate('insight(String)'))
 assert all(x in page.evaluate('insight(String)') for x in ['+4.8%','-4.7%','+8.9%','+9.5%'])
 assert page.evaluate('i=84;insight(String)').count('year to date')==1
 for k in range(4):
  page.evaluate('(k)=>{lang.selectedIndex=k;document.body.innerHTML=historyPanel();paintComparison()}',k)
  assert page.locator('tbody tr').count()==9
 browser.close()
