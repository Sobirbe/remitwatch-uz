import json,csv
from decimal import Decimal
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
from pathlib import Path
import subprocess,sys,json as _json
# Latest month in the built data: tests that look at "the newest release" follow it, so a new CBU month does not break them.
_D=_json.loads(Path('site/data.json').read_text())
# Ensure each download contains only its own direction and all published monetary observations.
for direction,periods,filename in [('in',('annual','half'),'country-inflows.csv'),('out',('annual_out','half_out'),'country-outflows.csv')]:
 with open(Path('site')/filename,encoding='utf-8',newline='') as f:
  observations=list(csv.DictReader(f))
 expected={(year,period,cc):float(value) for period in periods for year,countries in _D['research'][period].items() for cc,value in countries.items()}
 assert len(observations)==len(expected)
 assert {(r['year'],r['period'],r['country']):float(r['value']) for r in observations}==expected
 assert all(r['direction']==direction and r['unit']=='USD million' and r['source_url'] for r in observations)
# Per-country export files contain no observations from other countries.
for cc,counts in _D['country_exports'].items():
 for direction,keys,label in [('in',('annual','half'),'inflows'),('out',('annual_out','half_out'),'outflows')]:
  expected={(year,key.removesuffix('_out')):float(values[cc]) for key in keys for year,values in _D['research'][key].items() if cc in values}
  assert counts[direction]==len(expected)
  if expected:
   with open(Path('site/country')/f'{cc}-{label}.csv',encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
   assert len(rows)==len(expected)
   assert all(row['country']==cc and row['direction']==direction and row['source_url'] for row in rows)
   assert {(row['year'],row['period']):float(row['value']) for row in rows}==expected
 matched={}
 for period in ('annual','half'):
  for year,countries in _D['research'][period].items():
   other=_D['research'][period+'_out'].get(year,{})
   if cc in countries and cc in other: matched[(year,period)]=Decimal(str(countries[cc]))-Decimal(str(other[cc]))
 assert counts['net']==len(matched)
 if matched:
  with open(Path('site/country')/f'{cc}-net-flows.csv',encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
  assert len(rows)==len(matched)
  assert all(row['country']==cc and row['inflow_source_url'] and row['outflow_source_url'] for row in rows)
  assert {(row['year'],row['period']):Decimal(row['net_usd_million']) for row in rows}==matched
with open(Path('site/country')/'RU-MTO-2008-2009.csv',encoding='utf-8',newline='') as f:
 mto=list(csv.DictReader(f))
assert {r['year']:[float(r['inflow_usd_million']),float(r['outflow_usd_million'])] for r in mto}==_D['research']['russia_mto']
assert all(r['country']=='RU' and r['coverage']=='money_transfer_operators_only' and r['source']=='Bank of Russia' and r['source_url'] for r in mto)
_LAST=_D['series'][-1]
LATEST_EN=['January','February','March','April','May','June','July','August','September','October','November','December'][int(_LAST['period'][5:])-1]+' '+_LAST['period'][:4]
LATEST_URL=(_D['sources']|_D['research']['sources']).get(_LAST['source'],'')
subprocess.run([sys.executable,'scripts/test_coverage.py'],check=True)
subprocess.run([sys.executable,'scripts/test_fx_history_sync.py'],check=True)
# The six historical backfills must be continuous within each currency's actual coverage.
backfill_codes=('EUR','GBP','JPY','KRW','CNY','AED')
archives={}
for code in backfill_codes:
 with open(Path('data/fx_history')/f'{code}.csv',encoding='utf-8',newline='') as f:
  rows=list(csv.DictReader(f))
 days=[date.fromisoformat(row['date']) for row in rows]
 assert all(b-a==timedelta(days=1) for a,b in zip(days,days[1:])),code
 archives[code]={row['date']:row for row in rows}
 with open(Path('site/exchange-rates')/f'{code.lower()}_uzs_monthly.csv',encoding='utf-8',newline='') as f:
  months=list(csv.DictReader(f))
 assert all(row['month_end'] for row in months),code
 assert all(bool(row['average'])==(row['complete']=='True') for row in months),code
 assert len(months)==(days[-1].year-days[0].year)*12+days[-1].month-days[0].month+1,code
with open('data/fx_history_backfill.csv',encoding='utf-8',newline='') as f:
 recovered=list(csv.DictReader(f))
assert len(recovered)>=201 and len({(r['currency'],r['date']) for r in recovered})==len(recovered)
for row in recovered:
 original=archives[row['currency']][row['date']]
 assert original['effective_date']==row['effective_date']
 assert all(Decimal(original[k])==Decimal(row[k]) for k in ('nominal','quoted_rate','adjusted_rate'))
 assert row['source_url'].startswith('https://cbu.uz/uz/arkhiv-kursov-valyut/json/') and row['source_url'].endswith('/'+row['date']+'/')
def choose_series(tab,key):
 scope='country' if key in ('annual','annual_out','half','half_out','q1_pct') else 'national'
 direction='out' if key in ('ao','annual_out','half_out') else 'net' if key in ('net',) else 'in'
 tab.locator(f'[data-exp-scope="{scope}"]').click()
 tab.locator(f'[data-exp-dir="{direction}"]').click()
 tab.select_option('#seriesPick',key)
def verify_waterfall(page,period):
 r=_D['research']; months=_D['months']
 y,m=map(int,period.split('-')); selected=(y-2019)*12+m-1
 candidates=[((int(y)-2019)*12+(11 if key=='annual' else 5),key,y) for key in ('annual','half') for y in r[key] if (int(y)-2019)*12+(11 if key=='annual' else 5)<=selected]
 _,key,yr=max(candidates); prior=str(int(yr)-1)
 def national(y):
  if key=='annual' and y in r['historic_in']: return r['historic_in'][y]
  if key=='half' and y in r.get('h1Totals',{}).get('in',{}):return r['h1Totals']['in'][y]
  n=12 if key=='annual' else 6; start=(int(y)-2019)*12
  return sum(months[start:start+n]) if start>=0 and start+n<=selected+1 else None
 old=r[key].get(prior,{}); now=r[key][yr]
 matched=set(old)&set(now)&set(r['names'])
 matched-={'EU','Europe','Other'}
 total_old,total_now=national(prior),national(yr)
 chart=page.locator('#reportbox .contribution-waterfall')
 if not matched or total_old is None or total_now is None or total_old<=0 or total_old-sum(old[c] for c in matched)<-.1 or total_now-sum(now[c] for c in matched)<-.1:
  assert chart.count()==0
  return
 assert chart.count()==1
 assert chart.get_attribute('data-period-key')==key and chart.get_attribute('data-period-year')==yr
 a=chart.evaluate('''e=>({prior:+e.dataset.prior,current:+e.dataset.current,total:+e.dataset.total,rows:[...e.querySelectorAll('.waterfall-row')].map(r=>({kind:r.dataset.kind,country:r.dataset.country,start:+r.dataset.start,end:+r.dataset.end,delta:+r.dataset.delta}))})''')
 same=lambda x,y: abs(x-y)<1e-6
 assert same(a['prior'],total_old) and same(a['current'],total_now) and same(a['total'],total_now-total_old),a
 running=0; shown=set()
 for row in a['rows'][:-1]:
  assert same(row['start'],running) and same(row['end'],running+row['delta']),row
  if row['kind']=='country':
   c=row['country']; assert c in matched and c not in shown and same(row['delta'],now[c]-old[c]);shown.add(c)
  elif row['kind']=='matched':
   assert same(row['delta'],sum(now[c]-old[c] for c in matched-shown))
  elif row['kind']=='residual':
   assert same(row['delta'],total_now-total_old-sum(now[c]-old[c] for c in matched))
  else: assert False,row
  running=row['end']
 assert a['rows'][-2]['kind']=='residual' and a['rows'][-1]['kind']=='total'
 assert same(running,a['total']) and same(a['rows'][-1]['start'],0) and same(a['rows'][-1]['end'],a['total']),a
 assert chart.locator('.waterfall-row').count()<=8
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').getenv('CHROME',None),args=['--no-sandbox'])
 for width in (360,1280):
  tab=b.new_page(viewport={'width':width,'height':850})
  errors=[]
  tab.on('pageerror',lambda e:errors.append(str(e)))
  tab.goto((Path('site/index.html').resolve()).as_uri())
  assert tab.locator('#auditLink').get_attribute('href').startswith('audit/index.html?lang=')
  if width==1280:
   audit_tab=b.new_page(viewport={'width':width,'height':850})
   audit_errors=[]
   audit_tab.on('pageerror',lambda e:audit_errors.append(str(e)))
   audit_tab.goto(Path('site/audit/index.html').resolve().as_uri()+'?lang=EN')
   assert audit_tab.locator('#heading').inner_text()=='Data audit'
   assert _D['audit']['version'][:12] in audit_tab.locator('#metrics').inner_text()
   assert audit_tab.locator('#coverage tbody tr').count()>=20
   assert audit_tab.locator('#health tbody tr').count()==4
   assert audit_tab.locator('#downloads a[href="snapshot.zip"]').count()==1
   audit_tab.select_option('#language','UZ')
   assert audit_tab.locator('#heading').inner_text()=='Ma’lumotlar auditi'
   assert not audit_errors,audit_errors
   audit_tab.close()
  assert tab.locator('#macroBar').bounding_box()['height']==37
  assert tab.inner_text('#vintage').strip()=='i' and tab.get_attribute('#vintage','aria-label')
  assert tab.locator('.macroSet:first-child>span').count()==7
  assert not tab.locator('#viewTable table').is_visible()
  assert tab.locator('#saveRows').is_visible()
  assert tab.locator('#seriesPick option').count()==3
  assert tab.locator('[data-exp-dir=in]').get_attribute('aria-pressed')=='true'
  assert tab.locator('[data-exp-dir=out]').is_visible()
  assert tab.locator('[data-exp-scope=country]').is_visible()
  assert tab.locator('[data-exp-scope]').count()==2
  assert tab.input_value('#seriesPick')=='monthly'
  assert tab.locator('#totals > button,.scope,#app .region-map').count()==0
  # The selector, headline, amount and change share the lead panel's horizontal centre.
  def hero_centered(page):
   return page.locator('#totals').evaluate("""el=>{
    const lead=document.querySelector('.hero .monthlyLead'),center=r=>(r.left+r.right)/2
    const mid=center(lead.getBoundingClientRect()),step=el.firstElementChild.getBoundingClientRect()
    const rangeFor=node=>{const range=document.createRange();range.selectNodeContents(node);return range.getBoundingClientRect()}
    const text=[lead.querySelector('h2'),lead.querySelector('.monthlyAmount'),lead.querySelector('.monthlyChanges span')]
    return el.closest('.hero')!==null && Math.abs(center(step)-mid)<1 &&
     text.every(node=>Math.abs(center(rangeFor(node))-mid)<3)
   }""")
  assert hero_centered(tab)
  assert tab.locator('#channels .channel-row').count()==4
  assert [x.replace(',','.') for x in tab.locator('#channels .channel-row').last.locator('.channel-values span').all_inner_texts()]==['51.7%','46.7%','1.6%']
  assert tab.locator('#channels .channel-row').evaluate_all("""rows=>rows.every(row=>{
   const labels=[...row.querySelectorAll('.channel-values span')]
   const segments=[...row.querySelectorAll('.channels span')].map(el=>el.getBoundingClientRect())
   const positions=labels.map(el=>el.getBoundingClientRect())
   return labels.length===3 && positions.every((label,index)=>{
    const segment=segments[index]
    const aligned=index===2?Math.abs(label.right-segment.right)<1:
     Math.abs((label.left+label.right)-(segment.left+segment.right))<2
    return aligned && label.bottom<=segment.top && (!index||label.left>=positions[index-1].right)
   })
  })""")
  assert tab.locator('header .brand svg.mark').count()==0
  assert tab.locator('.region-shapes path').count()==14
  assert tab.locator('.region-dot').count()==14
  assert tab.locator('.region-dot[data-region="UZ-TO"],.region-dot[data-region="UZ-TK"]').count()==2
  assert tab.locator('.region-dot').first.evaluate('e=>getComputedStyle(e).animationName')=='region-beat'
  tab.locator('#motionToggle').click()
  assert tab.locator('.region-dot').first.evaluate('e=>getComputedStyle(e).animationName')=='none'
  tab.select_option('#period','91')
  assert tab.locator('.region-dot').first.evaluate('e=>getComputedStyle(e).animationName')=='none'
  tab.select_option('#period','92')
  tab.locator('#motionToggle').click()

  tab.click('#motionToggle')
  assert tab.locator('#macroBar[data-still]').count()
  tab.click('#motionToggle')
  if width<=900:
   tab.locator('#vintage').hover()
   assert not tab.is_visible('#syncBox')
  tab.click('#vintage')
  assert tab.locator('#syncBox article').count()==7 and tab.is_visible('#syncBox')
  tab.keyboard.press('Escape')
  assert not tab.is_visible('#syncBox')
  for lang in ('EN','RU','CY','UZ'):
   tab.select_option('#lang',lang)
   assert hero_centered(tab), (width,lang,'hero alignment')
   assert tab.locator('#trend > .row:first-child > h2').inner_text()=={'EN':'Monthly Trend, USD million','RU':'Динамика по месяцам, млн долл. США','CY':'Ойлик динамика, млн АҚШ доллари','UZ':'Oylik dinamika, mln AQSH dollari'}[lang]
   assert tab.locator('#tip').count()==0 and tab.locator('#trendHover').is_hidden()
   assert tab.locator('.trend-controls').evaluate('''el=>{
    const a=el.querySelector('#trendYear').getBoundingClientRect(), b=el.querySelector('#trendAdd').getBoundingClientRect(), r=el.getBoundingClientRect()
    return Math.abs((a.top+a.bottom)-(b.top+b.bottom))<2&&a.right<b.left&&b.right<=r.right+1&&r.right<=document.documentElement.clientWidth+1
   }'''), (width,lang,'trend controls not adjacent')
   assert {'EN':'Policy rate','RU':'Ключевая ставка','CY':'Асосий ставка','UZ':'Asosiy stavka'}[lang] in tab.inner_text('#macroTape')
   assert tab.title().endswith({'EN':'International money transfers in Uzbekistan','RU':'Международные денежные переводы в Узбекистане','CY':'Ўзбекистонда халқаро пул ўтказмалари','UZ':'O‘zbekistonda xalqaro pul o‘tkazmalari'}[lang])
   assert tab.locator('.welcome').count()==1
   assert tab.locator('.hero .overviewActions a').count()==5 and tab.locator('.hero .leadChart rect').count()==12
   if width>=1280: assert tab.evaluate("document.querySelector('.hero').getBoundingClientRect().bottom")<=820  # front grid fits one screen
   assert tab.locator('.monthlyLead a[href*="cbu.uz"]').count()==0
   assert '↑ 4.8%' in tab.inner_text('.monthlyLead').replace(',','.') and tab.locator('.monthlyLead b.up').count()==1
   assert '+8.9%' in tab.inner_text('.stats').replace(',','.')
   assert tab.locator('#explorer tbody td a').count()==0
   assert not tab.locator('#viewSources a[href$="#page=8"]').is_visible()
   source_link=tab.locator('#viewSources a[href$="#page=8"]')
   tab.locator('#viewSources summary').click()
   source_link.wait_for(state='visible')
   tab.locator('#viewSources summary').click()
   source_link.wait_for(state='hidden')
   assert tab.locator('#countries .sectionhead #geoLinks a[download="country-inflows.csv"]').count()==1
   assert tab.locator('#geoLinks a').count()==1
   assert tab.locator('#countries > #geoLinks').count()==0
   assert tab.locator('#growthLegend').is_visible()
   if lang=='EN':
    assert tab.locator('#profile .spark .solid-line').get_attribute('d').count('M')==2
    assert tab.locator('#profile .spark .gap-link').count()==1
    assert tab.locator('#profile .gap-note').is_visible()
    assert tab.evaluate("Math.abs(document.querySelector('.profile-head h3').getBoundingClientRect().y+document.querySelector('.profile-head h3').getBoundingClientRect().height/2-(document.querySelector('.profile-value').getBoundingClientRect().y+document.querySelector('.profile-value').getBoundingClientRect().height/2))<2")
    assert tab.locator('#geoMode option').count()==2
    assert tab.locator('#geoMode option[value=q1_pct]').count()==0
    tab.select_option('#geoMode','annual')
    assert not tab.locator('#growthLegend').is_visible()
    tab.select_option('#geoYear','2025')
    tab.locator('#rankings [data-cc=KZ]').click()
    assert tab.locator('#profile .profile-meta').count()==1
    assert tab.locator('#profile .profile-meta a').count()==0
    history_window=tab.locator('#profileHistory').evaluate("""e=>{
     const rows=[...e.querySelectorAll('tr')],edge=e.getBoundingClientRect().top+e.clientHeight
     const visible=rows.filter(r=>r.getBoundingClientRect().bottom<=edge+1).length
     e.scrollTop=e.scrollHeight;const scrolled=e.scrollTop>0
     const lastVisible=rows.at(-1).getBoundingClientRect().bottom<=e.getBoundingClientRect().bottom+1
     e.scrollTop=0
     return {visible,total:rows.length,scrolled,lastVisible,overflow:getComputedStyle(e).overflowY}
    }""")
    assert history_window['total']==12 and history_window['visible']==8, history_window
    assert history_window['scrolled'] and history_window['lastVisible'] and history_window['overflow']=='auto', history_window
    assert tab.locator('#profileHistory').get_attribute('tabindex')=='0'
    assert tab.locator('#profile .spark').is_visible()
    tab.select_option('#geoMode','half')
    tab.select_option('#geoYear',str(max(map(int,_D['research']['half']))))
   tab.locator('.welcome details summary').click()
   assert tab.locator('.welcome .features li').count()==6
   assert tab.evaluate('''[...document.querySelectorAll(".welcome .features a")].every(a=>a.innerText.length>3 && document.querySelector(a.hash))''')
   assert tab.evaluate('document.documentElement.scrollWidth')<=width
   tab.locator('.welcome details summary').click()
   assert 'Sobir Shukurov' in tab.text_content('.welcome') and 'IMRS' in tab.text_content('.welcome')
   assert tab.locator('#rankings .aggregate').count()==1
   ranking_window=tab.locator('#rankings').evaluate("""e=>{
    const old=e.scrollTop;e.scrollTop=0;
    const rows=[...e.querySelectorAll('.rank')],edge=e.getBoundingClientRect().top+e.clientHeight;
    const visible=rows.filter(r=>r.getBoundingClientRect().bottom<=edge+1).length;
    const limit=5;
    e.scrollTop=e.scrollHeight;const scrolled=e.scrollTop>0;e.scrollTop=old;
    return {visible,total:rows.length,limit,scrolled,overflow:getComputedStyle(e).overflowY};
   }""")
   assert ranking_window['visible']<=ranking_window['limit']
   if ranking_window['total']>ranking_window['limit']:
    assert ranking_window['scrolled'] and ranking_window['overflow']=='auto'
   assert tab.locator('#world .traveller').count()==1
   guide=tab.locator('#dataGuide')
   assert guide.locator('summary').is_visible()
   assert not guide.locator('.guide-body').is_visible()
   guide.locator('summary').click()
   assert guide.locator('.guide-body h3').count()==3 and guide.locator('.keyline').is_visible()
   assert guide.locator('#uncdf a[href*="UNCDF-RRAS_reference-guide.pdf"]').is_visible()
   assert tab.locator('#dataChecks').count()==0
   guide.locator('summary').click()
   assert not guide.locator('.keyline').is_visible()
   assert not tab.locator('#references .reports').is_visible()
   tab.locator('#references > summary').click()
   assert tab.locator('#references .reports a').count()>=24
   assert tab.locator('#russiaMto').count()==0
   assert tab.evaluate('document.documentElement.scrollWidth')<=width
   tab.locator('#references > summary').click()
   assert tab.locator('#sources a[href="undefined"]').count()==0
   assert round(sum(row['uzs_in'] for row in _D['early']['months']),2)==28.47
   assert round(sum(row['uzs_out'] for row in _D['early']['months']),2)==28.84
   assert tab.locator('#costTest').count()==0
   assert tab.locator('#evidence,#channels .story').count()==0
   assert tab.evaluate('document.documentElement.scrollWidth')<=width
   assert tab.locator('#wdiPanel').count()==0
   fx_cards=tab.locator('#history .fx-currency-strip a')
   assert fx_cards.count()==11
   fx_codes=['USD','EUR','RUB','GBP','JPY','KRW','KZT','CNY','TRY','AED','SAR']
   assert fx_cards.locator('.fx-code').all_text_contents()==fx_codes
   assert fx_cards.locator('.fx-symbol').all_text_contents()==['$','€','₽','£','¥','₩','₸','CN¥','₺','د.إ','ر.س']
   assert [fx_cards.nth(j).get_attribute('href') for j in range(11)]==[f'exchange-rates/index.html?lang={lang}&cur={code}' for code in fx_codes]
   assert fx_cards.evaluate_all('(els)=>new Set(els.map(el=>el.offsetTop)).size')==1
   assert tab.evaluate('document.documentElement.scrollWidth')<=width
   assert tab.locator('#trendTables > details').count()==2
   assert tab.locator('#trend > p').count()==0
   assert tab.locator('#historicalTotals').count()==0
   assert tab.locator('#sources a[download],#csv,#jsonlink,#annualCoverage').count()==0
   assert tab.locator('#references #russiaMto').count()==0
   assert tab.locator('#earlyTransfers').count()==0
   for section in ('monthlyTable','quarterlyTable'):
    details=tab.locator('#'+section)
    assert not details.locator('table').is_visible()
    details.locator('summary').click()
    assert details.locator('table').is_visible()
    details.locator('summary').click()
   assert tab.locator('.welcome > p.lede').is_visible() and tab.locator('.welcome > strong').count()==0
   assert width<700 or tab.evaluate("document.querySelector('.hero').getBoundingClientRect().height")<=660
   assert not tab.locator('.welcome details[open]').count()
   tab.locator('.welcome summary').click()
   assert 'Sobir Shukurov' in tab.inner_text('.welcome')
   assert dict(EN='About the platform',UZ='Platforma haqida',CY='Платформа ҳақида',RU='О платформе')[lang] in tab.inner_text('.welcome summary')
   tab.locator('.welcome summary').click()
   print(width,lang,errors,tab.evaluate('document.documentElement.scrollWidth'))
   assert not errors and tab.evaluate('document.documentElement.scrollWidth')<=width
   assert tab.locator('[data-k]').count()>=1
   assert tab.locator('[data-exp-scope=archive]').count()==0
   assert tab.locator('[data-exp-scope]').count()==2
   assert '2018' not in tab.locator('#seriesNote').inner_text()
   assert _D['early']['months'][-1]['inflow']==353.18
   choose_series(tab,'q1_pct')
   tab.select_option('#placePick','RU')
   tab.select_option('#graphMode','3')
   assert tab.locator('#curve svg circle').count()==2
   choose_series(tab,'monthly')
   tab.select_option('#graphMode','1')
   tab.locator('#showProj').uncheck()  # export checks below cover published months only (projection has its own test)
   tab.select_option('#rangeFrom','90')
   tab.select_option('#rangeTo','92')
   assert tab.locator('#explorer tbody tr').count()==3
   tab.locator('#curve').press('ArrowLeft')
   assert tab.locator('#curve').get_attribute('aria-valuenow')=='1'
   from urllib.parse import unquote
   import json
   exported=lambda key:unquote(tab.get_attribute(key,'href').split(',',1)[1])
   assert len(exported('#saveRows').splitlines())==4
   assert [x['value'] for x in json.loads(exported('#saveJson'))]==[1924,1817,2144]
   tab.click('#compareBtn')
   assert tab.locator('#curve path[stroke-dasharray]').count()==4
   assert len(json.loads(exported('#saveJson')))==48
   assert tab.input_value('#graphMode')=='share'
   def kazakhstan():
    return next(r for r in json.loads(exported('#saveJson')) if r['country']=='KZ' and r['period']=='2025')
   assert abs(kazakhstan()['value']-90300/18947)<1e-9
   tab.select_option('#graphMode','pp')
   assert abs(kazakhstan()['change']-(90300/18947-79500/14851))<1e-9
   tab.select_option('#graphMode','share')
   tab.select_option('#addCountry','RU')
   assert tab.locator('#addCountry').is_disabled()
   assert abs(kazakhstan()['value']-90300/18947)<1e-9
   choose_series(tab,'half_out')
   assert json.loads(exported('#saveJson'))[0]['national_total_usd_million']==875
   choose_series(tab,'annual')
   assert tab.locator('.readings span').count()==5
   assert any(r['country']=='RU' and r['value'] is None for r in json.loads(exported('#saveJson')))
   tab.select_option('#graphMode','3')
   choose_series(tab,'q1_pct')
   assert all(r['change_unit']=='pp' for r in json.loads(exported('#saveJson')))
   choose_series(tab,'annual')
   tab.click('[data-remove=RU]')
   assert tab.locator('.readings span').count()==4
   assert tab.evaluate('document.documentElement.scrollWidth')<=width
   tab.select_option('#graphMode','1')
   tab.click('#compareBtn')
   choose_series(tab,'quarter')
   choose_series(tab,'monthly')
   assert tab.locator('#annualAnalysis,#lab').count()==0
   assert tab.locator('#archive > summary').is_visible()
   assert tab.locator('#tabs a').count()==6
   # Every historical analysis must stop at the selected reference month.
   if width==1280 and lang=="EN":
    tab.select_option('#period','77') # June 2025
    structural=tab.locator('#analysis .analysisBlock').nth(4).inner_text()
    assert '2026' not in structural
    assert '45.6%' not in structural, structural # full year 2025 had not ended
    tab.select_option('#period','84') # January 2026
    structural=tab.locator('#analysis .analysisBlock').nth(4).inner_text()
    assert '51.7%' not in structural and '72.4%' not in structural, structural
    tab.select_option('#period','89') # June 2026
    structural=tab.locator('#analysis .analysisBlock').nth(4).inner_text()
    assert '51.7%' in structural.replace(',','.'), structural
   tab.select_option('#period','91')
   assert tab.locator('.stats b').all_inner_texts()[1:3]==['—','—']
   assert '↓ 4.7%' in tab.inner_text('.monthlyLead').replace(',','.') and tab.locator('.monthlyLead b.down').count()==1
   assert tab.locator('#inflowAlerts,#fxContext,#shock').count()==0
   assert tab.locator('#warnings').count()==1
   tab.select_option('#period','14')
   assert tab.locator('#inflowAlerts .signal').count()>=1
   assert '-23.1%' in tab.locator('#inflowAlerts .signal').first.inner_text().replace(',','.')
   assert tab.locator('#world .missing[data-iso=RU]').count()==1
   tab.locator('#world [data-iso=US]').evaluate('e=>e.onclick()')
   assert tab.locator('#rankings [data-cc=US]').get_attribute('aria-pressed')=='true'
   tab.select_option('#period','12')
   assert tab.input_value('#trendYear')=='2020'
   assert tab.locator('#plot [data-k]').count()==12
   assert tab.locator('#plot [data-k]').first.get_attribute('data-k')=='12'
   assert tab.locator('#plot [data-k][aria-pressed=true]').get_attribute('data-k')=='12'
   tab.select_option('#trendYear','2025')
   assert tab.input_value('#period')=='83'
   assert tab.locator('#plot [data-k]').count()==12
   tab.select_option('#trendYear','2026')
   latest_2026=min(95,tab.locator('#period option').count()-1)
   assert tab.input_value('#period')==str(latest_2026)
   assert tab.locator('#plot [data-k]').count()==latest_2026-83
   tab.select_option('#trendAdd','2025')
   assert tab.locator('#trend .trend-legend [data-drop="2025"]').count()==1
   assert tab.locator('#plot [data-ck]').count()==12
   assert tab.locator('.trend-controls #trendAdd').is_visible()
   tab.locator('#trend .trend-legend [data-drop="2025"]').click()
   assert tab.locator('#plot [data-ck]').count()==0
   tab.select_option('#period','92')
   if width==1280:
    report_tab=b.new_page(viewport={'width':1200,'height':900})
    from pypdf import PdfReader
    period=_LAST["period"]
    report_tab.goto(Path('site/index.html').resolve().as_uri()+f'?lang={lang}&report={period}#archive')
    assert report_tab.locator('#reportFormat').input_value()=='executive'
    for report_format,count in [('executive',2),('analytical',5),('forecast',4)]:
     option=report_tab.locator(f'#reportFormat option[value="{report_format}"]')
     if option.is_disabled():
      assert report_format=='forecast'
      continue
     if report_format!='executive':
      report_tab.select_option('#reportFormat',report_format)
     assert report_tab.locator('#reportbox[open] .brief-sheet').count()==count
     assert report_tab.locator('#reportbox .report-chart').count()>0
     assert report_tab.locator('#reportbox .report-headline').inner_text()
     assert report_tab.locator('#reportbox .report-method').count()==count
     if report_format=='analytical':verify_waterfall(report_tab,period)
     if report_format!='forecast':
      first_sheet=report_tab.locator('#reportbox .brief-sheet').first
      assert first_sheet.locator('.report-callout,.report-takeaway').count()==0
      removed={'EN':'Rank for this calendar month','RU':'Место среди значений этого месяца','CY':'Шу календарь ойи бўйича ўрин','UZ':'Shu kalendar oyi bo‘yicha o‘rin'}
      assert removed[lang] not in first_sheet.inner_text()
      assert first_sheet.locator('.report-method').count()==1
     assert not any(x in report_tab.locator('#reportbox').inner_text() for x in ['NaN','undefined','Infinity'])
     suffix='' if report_format=='executive' else '-'+report_format
     Path('site/reports').mkdir(exist_ok=True)
     pdf_path=Path('site/reports')/f'remitwatch-{period}-{lang}{suffix}.pdf'
     assert report_tab.locator('#briefDownload').get_attribute('href')=='reports/'+pdf_path.name
     report_tab.pdf(path=str(pdf_path),format='A4',print_background=True,prefer_css_page_size=True)
     pdf=PdfReader(pdf_path)
     assert len(pdf.pages)==count, (lang,report_format,len(pdf.pages))
     assert _D['audit']['version'][:12] in ''.join(p.extract_text() or '' for p in pdf.pages)
     assert all((p.extract_text() or '').strip() for p in pdf.pages), (lang,report_format,'empty page')
    # Historical releases may be printed in either factual format, not as hindsight forecasts.
    report_tab.goto(Path('site/index.html').resolve().as_uri()+f'?lang={lang}&report=2019-01&format=analytical#archive')
    assert report_tab.locator('#reportFormat').input_value()=='analytical'
    assert report_tab.locator('#reportbox[open] .brief-sheet').count()==5
    assert report_tab.locator('#reportFormat option[value="forecast"]').is_disabled()
    assert report_tab.locator('#briefDownload').count()==0
    # Custom report deep links preserve selected range, scope and metric.
    if lang=='EN':
     base=Path('site/index.html').resolve().as_uri()
     for historical in ('2019-01','2023-12','2024-06'):
      report_tab.goto(base+'?lang=EN&report='+historical+'&format=analytical#archive')
      verify_waterfall(report_tab,historical)
     report_tab.goto(base+'?lang=EN&series=monthly&from=2020-04&to=2020-04&report=custom#history')
     assert report_tab.locator('#reportFormat').input_value()=='executive'
     assert report_tab.locator('.selection-report .report-headline').is_visible()
     assert '-41.7%' in report_tab.locator('.selection-report').inner_text()
     assert 'COVID-19 restrictions' in report_tab.locator('.selection-report').inner_text()
     assert report_tab.locator('#reportFormat option[value="forecast"]').is_disabled()
     report_tab.locator('#dismiss').click()
     assert report_tab.input_value('#seriesPick')=='monthly'
     report_tab.locator('#selectionReportBtn').click()
     assert report_tab.locator('.selection-report .report-date').inner_text()=='2020-04 – 2020-04'
     report_tab.goto(base+'?lang=EN&series=monthly&from=2020-01&to=2023-12&format=analytical&report=custom#history')
     assert report_tab.locator('.selection-report .brief-sheet').count()==2
     for reason in ['COVID-19 restrictions','Russia–Ukraine war','Normalization after the 2022 surge']:
      assert reason in report_tab.locator('.selection-report').inner_text()
     assert 'Currency valuation' in report_tab.locator('.selection-report').inner_text()
     Path('review').mkdir(exist_ok=True)
     report_tab.pdf(path='review/remitwatch-custom-analytical.pdf',format='A4',print_background=True,prefer_css_page_size=True)
     assert len(PdfReader('review/remitwatch-custom-analytical.pdf').pages)==2
     report_tab.goto(base+'?lang=EN&series=annual&compare=1&countries=KZ,KR,US&metric=share&from=2020&to=2025&report=custom#history')
     assert report_tab.locator('.selection-report .brief-sheet').count()==1
     assert 'Countries' in report_tab.locator('.selection-report').inner_text()
     assert report_tab.locator('.selection-report .shock-notes').count()==0
     assert report_tab.locator('#reportFormat option[value="forecast"]').is_disabled()
     report_tab.pdf(path='review/remitwatch-custom-compare.pdf',format='A4',print_background=True,prefer_css_page_size=True)
     assert len(PdfReader('review/remitwatch-custom-compare.pdf').pages)==1
     report_tab.goto(base+'?lang=EN&series=monthly&from=2025-01&report=custom&format=forecast#history')
     assert report_tab.locator('.selection-report .brief-sheet').count()==2
     assert 'Scenario sensitivity' in report_tab.locator('.selection-report').inner_text()
     assert report_tab.locator('.forecast-selection .outlook-band').count()==1
     assert report_tab.locator('.forecast-totals tbody tr').count()==len(_D['forecast']['totals'])
     assert 'Review trigger' in report_tab.locator('.selection-report').inner_text()
     assert 'Combined' in report_tab.locator('.selection-report').inner_text()
     assert _D['audit']['version'][:12] in report_tab.locator('.selection-report').inner_text()
     assert not any(x in report_tab.locator('.selection-report').inner_text() for x in ['NaN','Infinity','undefined'])
     report_tab.pdf(path='review/remitwatch-custom-forecast.pdf',format='A4',print_background=True,prefer_css_page_size=True)
     assert len(PdfReader('review/remitwatch-custom-forecast.pdf').pages)==2, len(PdfReader('review/remitwatch-custom-forecast.pdf').pages)
     report_tab.goto(base+'?lang=EN&report=2022-06#archive')
     assert 'Russia–Ukraine war' in report_tab.locator('#reportbox').inner_text()
     report_tab.goto(base+'?lang=EN&report=2026-09#archive')
     assert report_tab.locator('#reportbox .shock-notes').count()==0
    report_tab.close()
  tab.locator('#world').evaluate("e=>e.scrollIntoView({behavior:'instant',block:'center'})")
  assert tab.locator('#geoDirIn').get_attribute('aria-pressed')=='true'
  assert tab.locator('#geoMode option').count()==2
  tab.locator('#geoDirOut').click()
  assert tab.locator('#geoDirOut').get_attribute('aria-pressed')=='true'
  assert tab.locator('#geoMode option').count()==2
  tab.select_option('#geoMode','annual_out')
  assert tab.input_value('#geoYear')==max(_D['research']['annual_out'])
  tab.select_option('#geoYear','2024')
  assert tab.locator('#rankings .rank').count()==5
  assert tab.locator('#geoNote').inner_text()
  assert tab.locator('#geoLinks a').count()==1
  assert tab.locator('#geoLinks a').get_attribute('href')=='country-outflows.csv'
  with tab.expect_download() as country_download:
   tab.locator('#geoLinks a').click()
  assert country_download.value.suggested_filename=='country-outflows.csv'
  assert Path(country_download.value.path()).read_bytes()==Path('site/country-outflows.csv').read_bytes()
  assert tab.locator('#world .journey').get_attribute('d').startswith('M610 110')
  available_out_year=tab.locator('#geoYear option').last.inner_text()
  tab.select_option('#geoYear',available_out_year)
  tab.locator('#geoDirIn').click()
  assert tab.locator('#geoDirIn').get_attribute('aria-pressed')=='true'
  assert tab.locator('#geoMode option').count()==2
  tab.select_option('#geoMode','annual')
  tab.locator('#geoDirOut').click()
  assert tab.input_value('#geoYear')==available_out_year
  assert tab.input_value('#geoMode')=='annual_out'
  tab.locator('#geoDirIn').click()
  assert tab.input_value('#geoMode')=='annual'
  assert tab.locator('#geoLinks a').get_attribute('href')=='country-inflows.csv'
  with tab.expect_download() as country_download:
   tab.locator('#geoLinks a').click()
  assert country_download.value.suggested_filename=='country-inflows.csv'
  assert Path(country_download.value.path()).read_bytes()==Path('site/country-inflows.csv').read_bytes()
  # Use a published year containing every tested corridor.
  map_year=max(y for y,values in _D['research']['annual'].items() if all(cc in values and values[cc] is not None for cc in ('RU','US','KZ','KR')))
  tab.select_option('#geoYear',map_year)
  # The supplementary MTO download is available only for Russia.
  tab.locator('#world [data-iso=RU]').evaluate("e=>e.onmouseenter()")
  assert tab.locator('#countryLinks a[download="RU-MTO-2008-2009.csv"]').count()==1
  # Hovering the US maps the individual links to that country and leaves them reachable after mouseout.
  tab.locator('#world [data-iso=US]').evaluate("e=>e.onmouseenter()")
  assert tab.locator('#countryLinks').get_attribute('data-country')=='US'
  assert tab.locator('#countryLinks a[download="RU-MTO-2008-2009.csv"]').count()==0
  tab.locator('#world').evaluate("e=>e.onmouseleave()")
  assert tab.locator('#countryLinks').get_attribute('data-country')=='US'
  for kind in ('inflows','outflows','net-flows'):
   link=tab.locator(f'#countryLinks a[download="US-{kind}.csv"]')
   assert link.count()==1
   with tab.expect_download() as country_download:
    link.click()
   assert country_download.value.suggested_filename==f'US-{kind}.csv'
   assert Path(country_download.value.path()).read_bytes()==Path(f'site/country/US-{kind}.csv').read_bytes()
  for code in ('KZ','KR','US'):
   tab.locator(f'#world [data-iso={code}]').evaluate('e=>e.onclick()')
   assert tab.locator('#world .journey').count()==1
  assert tab.locator('#world .journey').get_attribute('d').endswith('610 110')
  assert tab.locator('#arrowEnd').get_attribute('markerUnits')=='userSpaceOnUse'
  assert tab.locator('#arrowEnd').get_attribute('markerWidth')=='16'
  assert tab.evaluate("getComputedStyle(document.querySelector('#macroTape b')).fontSize")=="17px"
  if width>=1020:
   assert tab.evaluate("world.getBoundingClientRect().bottom<=rankings.getBoundingClientRect().top && rankings.getBoundingClientRect().right<=profile.getBoundingClientRect().left && Math.abs(rankings.getBoundingClientRect().top-profile.getBoundingClientRect().top)<2")
  assert tab.locator("#replayRoute").count()==0
  tab.emulate_media(reduced_motion='reduce')
  still = """() => matchMedia('(prefers-reduced-motion: reduce)').matches &&
    !document.getAnimations().some(a=>a.playState==='running' && a.effect?.target?.matches?.('#world *,#curve *,tr,.bar,.rank,.rail i,.signal,.channels,.spark,.brief,.stats article,.issue')) &&
    getComputedStyle(document.querySelector('#world .chosen')).transitionDuration==='0s'"""
  tab.wait_for_function(still,timeout=5000)
  assert tab.locator('.region-dot').first.evaluate('e=>getComputedStyle(e).animationName')=='none'
  tab.locator('#viewTable summary').click()
  tab.locator('#explorer th button').first.click()
  assert tab.evaluate(still)
  for link in ['analysis','trend','countries','archive','history','overview']:
   tab.locator(f'.tabs a[href="#{link}"]').click(timeout=3000)
   tab.locator(f'.tabs a[aria-current][href="#{link}"]').wait_for(timeout=2000)
  tab.locator('#prev').click()
  assert tab.input_value('#period')=='91'
  tab.locator('#nextMonth').click()
  assert tab.input_value('#period')=='92'
  assert tab.locator('#tip').count()==0
  assert tab.locator('#trend > .row:first-child > h2').inner_text()=='Oylik dinamika, mln AQSH dollari'
  assert tab.locator('#trendHover').is_hidden()
  tab.evaluate('document.activeElement&&document.activeElement.blur()')
  tab.locator('#plot [data-k="92"]').focus()
  assert 'Sentabr' in tab.inner_text('#trendHover') and tab.locator('#trendHover').is_visible()
  tab.keyboard.press('Escape')
  assert tab.locator('#trendHover').is_hidden()
  tab.locator('.tabs a[href="#countries"]').click()
  tab.select_option('#lang','EN')
  assert tab.evaluate('scrollY')>300
  tab.locator('#up').click(timeout=3000)
  tab.wait_for_function('scrollY<50',timeout=2000)
  assert not errors
  tab.locator('.overviewActions a[href*="?report="]').click()
  assert tab.locator('#reportbox .report-date').first.inner_text()==LATEST_EN
  assert tab.locator('#reportbox .report-headline').inner_text()
  assert tab.locator('#reportbox .brief-sheet').count()==2
  assert tab.locator('#reportbox .report-kpi').count()==3
  assert tab.evaluate('u=>[...document.querySelectorAll("#reportbox a")].filter(a=>a.getAttribute("href")===u).length',LATEST_URL)==1
  assert 'Git' not in tab.inner_text('#reportbox')
  # Copy a filtered comparison and reproduce the ordered export in a fresh page.
  tab.locator('#dismiss').click()
  tab.locator('#compareBtn').click()
  choose_series(tab,'half')
  for code in ('TR','US'):
   tab.locator('[data-remove='+code+']').click()
  tab.select_option('#graphMode','pp')
  tab.locator('#rangeFrom').select_option(label='2020')
  tab.locator('#rangeTo').select_option(label='2026')
  tab.locator('#viewTable summary').click()
  tab.locator('#explorer th button').nth(3).click()
  tab.evaluate("""Object.defineProperty(navigator, 'clipboard', {configurable:true,
   value:{writeText: async value=>{window.copiedView=value}}})""")
  tab.locator('#copyView').click()
  link=tab.evaluate('copiedView')
  assert 'Link copied' in tab.inner_text('#viewStatus')
  assert '#history' in link and 'from=2020' in link and 'to=2026' in link
  fresh=b.new_page(viewport={'width':width,'height':850})
  fresh.goto(link)
  assert fresh.input_value('#seriesPick')=='half'
  assert fresh.locator('#seriesPick option').count()==3
  assert fresh.locator('[data-exp-scope=country]').get_attribute('aria-pressed')=='true'
  assert fresh.input_value('#graphMode')=='pp'
  assert fresh.locator('#rangeFrom option:checked').inner_text()=='2020'
  assert fresh.locator('#rangeTo option:checked').inner_text()=='2026'
  assert fresh.locator('#compareTools [data-remove]').evaluate_all('els=>els.map(el=>el.dataset.remove)')==['KZ','KR']
  for selector in ('#saveRows','#saveJson'):
   assert fresh.get_attribute(selector,'href')==tab.get_attribute(selector,'href')
  assert fresh.evaluate('document.documentElement.scrollWidth')<=width

  # Check the manual-copy fallback with a single-country view and a sparse range.
  fresh.goto(link.split('?')[0]+'?series=half&country=KR&from=2023&to=2026&metric=yoy&sort=value&order=asc&lang=EN#history')
  assert fresh.input_value('#placePick')=='KR'
  assert fresh.locator('#seriesPick option').count()==3
  assert fresh.locator('[data-exp-dir=in]').get_attribute('aria-pressed')=='true'
  assert fresh.input_value('#seriesPick')=='half'
  assert fresh.input_value('#graphMode')=='3'
  assert fresh.locator('#rangeFrom option:checked').inner_text()=='2024'
  fresh.evaluate("""Object.defineProperty(navigator, 'clipboard', {configurable:true,
   value:{writeText: async()=>{throw new Error('Clipboard unavailable')}}})""")
  fresh.locator('#copyView').click()
  assert 'country=KR' in fresh.input_value('#viewUrl') and fresh.locator('#viewUrl').is_visible()
  fresh.goto(link.split('?')[0]+'?series=__proto__&compare=1&countries=ZZ&from=bad&to=1900&metric=bad#history')
  assert fresh.input_value('#seriesPick')=='annual'
  assert fresh.locator('#explorer tbody tr').count()>0
  fresh.close()
  proj_tab=b.new_page(viewport={'width':width,'height':850},accept_downloads=True)
  proj_tab.goto(Path('site/index.html').resolve().as_uri()+'?lang=EN#history')
  assert proj_tab.locator('#curve .projection').count()==1 and proj_tab.locator('#projInfo').is_visible()
  assert proj_tab.locator('#projInfo > summary').inner_text()=='Forecast details (not an official forecast)'
  assert proj_tab.locator('#projInfo').get_attribute('open') is None
  assert proj_tab.locator('#projInfo .proj-body').is_hidden()
  proj_tab.locator('#projInfo > summary').click()
  assert proj_tab.locator('#projInfo .proj-body').is_visible() and 'For projection purposes only' in proj_tab.locator('#projInfo').inner_text()
  proj_tab.locator('#projInfo > summary').click()
  assert proj_tab.locator('#projInfo .proj-body').is_hidden()

  with proj_tab.expect_download() as download:
   proj_tab.locator('#saveRows').click()
  rows=Path(download.value.path()).read_text().splitlines()
  assert rows[0].startswith('status,') and sum('model_projection' in r for r in rows)==len(json.loads(Path('site/data.json').read_text())['forecast']['path'])
  proj_tab.locator('#showProj').uncheck()
  assert proj_tab.locator('#curve .projection').count()==0 and proj_tab.locator('#projInfo').is_hidden()
  choose_series(proj_tab,'ai')
  assert proj_tab.locator('#projToggle').is_visible()
  choose_series(proj_tab,'annual')
  proj_tab.select_option('#placePick','US')
  proj_tab.locator('#showProj').check()
  assert proj_tab.locator('#curve .projection').count()==1
  assert proj_tab.locator('#horizonPick').input_value()=='5'
  assert proj_tab.locator('#projInfo > summary').is_visible() and proj_tab.locator('#projInfo .proj-body').is_hidden()
  proj_tab.locator('#projInfo > summary').click()
  assert proj_tab.locator('#projInfo .forecast-summary').is_visible()
  proj_tab.locator('#projInfo > summary').click()
  from urllib.parse import unquote
  export=lambda: json.loads(unquote(proj_tab.get_attribute('#saveJson','href').split(',',1)[1]))
  assert len([r for r in export() if r.get('status')=='model_projection'])==5
  proj_tab.select_option('#horizonPick','10')
  future=[r for r in export() if r.get('status')=='model_projection']
  assert len(future)==10 and all(r['country']=='US' and r['lo80']<=r['value']<=r['hi80'] for r in future)
  assert int(future[-1]['period'])==int(_D['country_forecasts']['annual']['US']['last_actual'])+10
  proj_tab.select_option('#rangeTo','0')
  assert proj_tab.locator('#curve .projection').count()==0
  assert 'latest published period' in proj_tab.locator('#forecastStatus').inner_text()
  proj_tab.locator('#clearRange').click()
  assert proj_tab.locator('#curve .projection').count()==1
  choose_series(proj_tab,'annual_out')
  proj_tab.select_option('#placePick','US')
  assert proj_tab.locator('#curve .projection').count()==1
  choose_series(proj_tab,'half_out')
  assert proj_tab.locator('#projToggle').is_hidden() and proj_tab.locator('#forecastStatus').is_visible()
  proj_tab.close()
  fx_tab=b.new_page(viewport={'width':width,'height':850},accept_downloads=True)
  fx_tab.goto(Path('site/exchange-rates/index.html').resolve().as_uri()+'?lang=EN')
  assert fx_tab.locator('h1').inner_text()=='Historical exchange rates'
  assert fx_tab.locator('.cur .fx-symbol').all_text_contents()==['$','€','₽','£','¥','₩','₸','CN¥','₺','د.إ','ر.س']
  assert fx_tab.locator('.cur .fx-tile').evaluate_all('(els)=>new Set(els.map(el=>el.offsetTop)).size')==1
  assert fx_tab.locator('#subtitle').inner_text()=='US dollar · USD/UZS' and fx_tab.locator('#rubFiles').is_visible()
  assert fx_tab.input_value('#fromDate')=='1994-07'
  assert fx_tab.input_value('#interval')=='monthly'
  assert fx_tab.locator('#published').get_attribute('datetime')>= '2026-12-15'
  assert fx_tab.locator('#plot path').count()==1
  assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.locator('#fromDate').fill('1994-08')
  fx_tab.locator('#toDate').fill('1994-09')
  with fx_tab.expect_download() as download:
   fx_tab.locator('#download').click()
  rows=Path(download.value.path()).read_text().splitlines()
  assert rows[0]=='period,effective_date,uzs_per_usd_month_end,uzs_per_usd_average'
  assert [row.split(',')[0] for row in rows[1:]]==['1994-08','1994-09']
  fx_tab.select_option('#interval','daily')
  assert fx_tab.locator('#fromDate').get_attribute('type')=='date'
  assert fx_tab.locator('#probe').get_attribute('max')=='24'
  fx_tab.locator('#tabRUB').click()
  assert 'cur=RUB' in fx_tab.url and fx_tab.locator('#subtitle').inner_text()=='Russian ruble · RUB/UZS'
  assert fx_tab.locator('#rubFiles').is_visible() and fx_tab.locator('#plot path').count()==1
  fx_tab.select_option('#interval','monthly')
  assert fx_tab.input_value('#fromDate')=='1994-07'
  fx_tab.locator('#fromDate').fill('1997-12')
  fx_tab.locator('#toDate').fill('1998-01')
  with fx_tab.expect_download() as download:
   fx_tab.locator('#download').click()
  rows=Path(download.value.path()).read_text().splitlines()
  assert rows[0]=='period,effective_date,uzs_per_rub_month_end,uzs_per_rub_average' and download.value.suggested_filename.startswith('remitwatch-rub-uzs-monthly')
  dec,jan=[float(r.split(',')[2]) for r in rows[1:]]
  assert 10<dec<20 and abs(jan/dec-1)<0.05  # the 1998 redenomination leaves no jump
  assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.select_option('#language','UZ')
  assert fx_tab.locator('h1').inner_text()=='Tarixiy valyuta kurslari'
  assert fx_tab.locator('#subtitle').inner_text()=='Rossiya rubli · RUB/UZS'
  assert fx_tab.get_attribute('#home','href')=='../index.html?lang=UZ'
  for code in ['EUR','GBP','JPY','KRW','KZT','CNY','TRY','AED','SAR']:
   fx_tab.locator('#tab'+code).click()
   assert 'cur='+code in fx_tab.url
   assert code+'/UZS' in fx_tab.locator('#subtitle').inner_text()
   assert fx_tab.locator('#plot path').count()==1
   assert fx_tab.get_attribute('#rubDaily','href')==code.lower()+'_uzs_daily.csv'
   fx_tab.select_option('#interval','average')
   assert fx_tab.locator('#plot path').count()==1
   fx_tab.select_option('#interval','daily')
   assert fx_tab.locator('#plot path').count()==1
   fx_tab.select_option('#interval','monthly')
   assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.close()
 b.close()

