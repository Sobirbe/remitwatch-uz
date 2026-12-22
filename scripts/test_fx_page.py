"""Exchange rates page (shell route) functional tests: ported from the retired standalone page. Run after build.py."""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
with sync_playwright() as p:
 exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
 b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
 for width in (360, 1280):
  fx_tab=b.new_page(viewport={'width':width,'height':850},accept_downloads=True)
  fx_tab.goto(base+'/exchange-rates/?lang=EN');fx_tab.wait_for_selector('#fx-plot path')
  assert fx_tab.locator('#fx-title').inner_text()=='Historical exchange rates'
  assert fx_tab.locator('#fxpage .cur .fx-symbol').all_text_contents()==['$','€','₽','£','¥','₩','₸','CN¥','₺','د.إ','ر.س']
  assert fx_tab.locator('#fxpage .cur .fx-tile').evaluate_all('(els)=>new Set(els.map(el=>el.offsetTop)).size')==1
  assert fx_tab.locator('#fx-subtitle').inner_text()=='US dollar · USD/UZS' and fx_tab.locator('#fx-rubFiles').is_visible()
  assert fx_tab.input_value('#fx-fromDate')=='1994-07'
  assert fx_tab.input_value('#fx-interval')=='monthly'
  assert fx_tab.locator('#fx-published').get_attribute('datetime')>= '2026-12-15'
  assert fx_tab.locator('#fx-plot path').count()==1
  assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.select_option('#fx-fromDate','1994-08')
  fx_tab.select_option('#fx-toDate','1994-09')
  with fx_tab.expect_download() as download:
   fx_tab.locator('#fx-download').click()
  rows=Path(download.value.path()).read_text().splitlines()
  assert rows[0]=='period,effective_date,uzs_per_usd_month_end,uzs_per_usd_average'
  assert [row.split(',')[0] for row in rows[1:]]==['1994-08','1994-09']
  fx_tab.select_option('#fx-interval','daily')
  assert 'July 1994' in fx_tab.locator('#fx-fromDate option').first.inner_text()
  assert int(fx_tab.locator('#fx-probe').get_attribute('max'))>=24
  fx_tab.locator('#tabRUB').click()
  assert 'cur=RUB' in fx_tab.url and fx_tab.locator('#fx-subtitle').inner_text()=='Russian ruble · RUB/UZS'
  assert fx_tab.locator('#fx-rubFiles').is_visible() and fx_tab.locator('#fx-plot path').count()==1
  fx_tab.select_option('#fx-interval','monthly')
  assert fx_tab.input_value('#fx-fromDate')=='1994-07'
  fx_tab.select_option('#fx-fromDate','1997-12')
  fx_tab.select_option('#fx-toDate','1998-01')
  with fx_tab.expect_download() as download:
   fx_tab.locator('#fx-download').click()
  rows=Path(download.value.path()).read_text().splitlines()
  assert rows[0]=='period,effective_date,uzs_per_rub_month_end,uzs_per_rub_average' and download.value.suggested_filename.startswith('remitwatch-rub-uzs-monthly')
  dec,jan=[float(r.split(',')[2]) for r in rows[1:]]
  assert 10<dec<20 and abs(jan/dec-1)<0.05  # the 1998 redenomination leaves no jump
  assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.evaluate("lang.value='UZ';lang.dispatchEvent(new Event('change'))");fx_tab.wait_for_function("document.documentElement.lang==='uz-Latn'");fx_tab.wait_for_selector('#fx-plot path')
  assert fx_tab.locator('#fx-title').inner_text()=='Tarixiy valyuta kurslari'
  assert fx_tab.locator('#fx-subtitle').inner_text()=='Rossiya rubli · RUB/UZS'
  for code in ['EUR','GBP','JPY','KRW','KZT','CNY','TRY','AED','SAR']:
   fx_tab.locator('#tab'+code).click()
   assert 'cur='+code in fx_tab.url
   assert code+'/UZS' in fx_tab.locator('#fx-subtitle').inner_text()
   assert fx_tab.locator('#fx-plot path').count()==1
   assert fx_tab.get_attribute('#fx-rubDaily','href')=='exchange-rates/'+code.lower()+'_uzs_daily.csv'
   fx_tab.select_option('#fx-interval','average')
   assert fx_tab.locator('#fx-plot path').count()==1
   fx_tab.select_option('#fx-interval','daily')
   assert fx_tab.locator('#fx-plot path').count()==1
   fx_tab.select_option('#fx-interval','monthly')
   assert fx_tab.evaluate('document.documentElement.scrollWidth')<=width
  fx_tab.close()
 b.close()
srv.shutdown()
print('Exchange rates page tests passed')
