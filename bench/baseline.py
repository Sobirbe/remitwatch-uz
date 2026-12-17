"""Lab benchmark: LCP, CLS, FCP, TTFB, TBT-ish, bytes, DOM size, tab-navigation latency.
usage: python bench/baseline.py URL [runs] [mobile|desktop] > result.json"""
import sys, json, statistics as st
from playwright.sync_api import sync_playwright
url=sys.argv[1]; runs=int(sys.argv[2]) if len(sys.argv)>2 else 5; prof=sys.argv[3] if len(sys.argv)>3 else 'desktop'
INIT="""
window.__m={lcp:0,cls:0,lt:0,tbt:0};
new PerformanceObserver(l=>{for(const e of l.getEntries())__m.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)__m.cls+=e.value}).observe({type:'layout-shift',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries()){__m.lt++;if(e.duration>50)__m.tbt+=e.duration-50}}).observe({type:'longtask',buffered:true});
"""
def run(p):
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844} if prof=='mobile' else {'width':1366,'height':768},
        device_scale_factor=2 if prof=='mobile' else 1, is_mobile=prof=='mobile')
    pg=ctx.new_page(); pg.add_init_script(INIT)
    cdp=ctx.new_cdp_session(pg)
    if prof=='mobile':
        cdp.send('Emulation.setCPUThrottlingRate',{'rate':4})
        cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':150,'downloadThroughput':1.6e6/8,'uploadThroughput':750e3/8})
    bytes_=[0]; reqs=[0]
    pg.on('response',lambda r:(reqs.__setitem__(0,reqs[0]+1)))
    pg.goto(url,wait_until='load'); pg.wait_for_timeout(2500)
    m=pg.evaluate("""()=>{const n=performance.getEntriesByType('navigation')[0];
      const fcp=performance.getEntriesByName('first-contentful-paint')[0];
      const res=performance.getEntriesByType('resource');
      return {...__m,ttfb:n.responseStart,fcp:fcp&&fcp.startTime,load:n.loadEventEnd,
        doc_transfer:n.transferSize,doc_decoded:n.decodedBodySize,res_transfer:res.reduce((a,r)=>a+r.transferSize,0),
        res_count:res.length,dom:document.getElementsByTagName('*').length,
        scroll_h:document.documentElement.scrollHeight,
        heap:performance.memory&&performance.memory.usedJSHeapSize}}""")
    m['requests']=reqs[0]
    # in-page tab navigation: click each tab, time until its target section is in view / aria-current set
    nav=[]
    tabs=pg.eval_on_selector_all('#tabs a','els=>els.map(e=>e.getAttribute("href"))')
    for h in tabs:
        if h.startswith('/exchange-rates'): continue   # standalone page: full document navigation until Phase 3
        if h.startswith('/'):   # routed portal: click -> URL changed, link marked current, a section visible, painted
            t=pg.evaluate("""async h=>{const sel='#tabs a[href="'+h+'"]';const a=document.querySelector(sel);const t0=performance.now();a.click();
              return await new Promise(r=>{const chk=()=>{const ok=location.pathname===h.split('?')[0]&&[...document.querySelectorAll('#app>*')].some(e=>!e.hidden&&e.offsetHeight>0);
              if(ok)requestAnimationFrame(()=>requestAnimationFrame(()=>r(Math.round(performance.now()-t0))));else if(performance.now()-t0>3000)r(3000);else requestAnimationFrame(chk)};chk()})}""",h)
        else:
            t=pg.evaluate("""async h=>{const a=document.querySelector('#tabs a[href="'+h+'"]');const t0=performance.now();a.click();
              return await new Promise(r=>{const end=()=>r(Math.round(performance.now()-t0));
              const chk=()=>{const el=document.querySelector(h);const y=el?el.getBoundingClientRect().top:1e9;
                if(Math.abs(y)<140||document.querySelector('#tabs a[aria-current][href="'+h+'"]'))end();else if(performance.now()-t0>3000)end();else requestAnimationFrame(chk)};chk()})}""",h)
        nav.append((h,t))
    m['tabs']=nav
    # reload with warm HTTP cache (revalidation) – closest current analogue of a "cached" page load
    t0=pg.evaluate("performance.now()"); 
    pg.reload(wait_until='load'); pg.wait_for_timeout(800)
    m['warm_reload_load']=pg.evaluate("performance.getEntriesByType('navigation')[0].loadEventEnd")
    b.close(); return m
with sync_playwright() as p:
    rs=[run(p) for _ in range(runs)]
def med(k):
    v=[r[k] for r in rs if r.get(k) is not None]; return round(st.median(v),3) if v else None
keys=['ttfb','fcp','lcp','cls','tbt','lt','load','warm_reload_load','doc_transfer','doc_decoded','res_transfer','res_count','requests','dom','scroll_h','heap']
out={'url':url,'profile':prof,'runs':runs,'median':{k:med(k) for k in keys},'all_lcp':[round(r['lcp']) for r in rs],'all_cls':[round(r['cls'],4) for r in rs]}
tabs={}
for r in rs:
    for h,t in r['tabs']: tabs.setdefault(h,[]).append(t)
out['tab_nav_ms_median']={h:st.median(v) for h,v in tabs.items()}
print(json.dumps(out,indent=1))
