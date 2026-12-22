const assert=require('node:assert/strict'),fs=require('node:fs')
const data={regional_receipts:require('./data/regional_receipts.json')}
const src=fs.readFileSync('compare.js','utf8')
const slider={value:'10'},output={},impact={}
const peers={},comparison={}
const scenario={querySelector:key=>key==="[data-peers]"?peers:key==="[data-comparison]"?comparison:key==='input'?slider:key==='output'?output:impact}
const picker={selectedIndex:1},chart={querySelector:()=>({}),querySelectorAll:()=>[]},panel={append(){},querySelector:key=>key==='select'?picker:chart}
const receipt={value:'SA'},result={}
const doc={querySelectorAll:()=>[],createElement:key=>key==='details'?scenario:panel,getElementById:key=>key==='regions'?{append(){}}:key==='receiptRegion'?receipt:key==='receiptResult'?result:null}
for(let lang=0;lang<4;lang++){
 new Function('d','document','t','fmt',src.slice(src.indexOf('function mountRegionalIncome'))+';mountRegionalIncome()')(data,doc,s=>s.split('|')[lang],String)
 for(const i of [0,1,2]){
  picker.selectedIndex=i
  picker.onchange()
  for(const shock of [0,1,10,25,50]){
   slider.value=String(shock)
   slider.oninput()
   assert.equal(output.textContent,shock+'%')
   const csv=decodeURIComponent(impact.innerHTML.match(/charset=utf-8,([^"]+)/)[1]).split('\r\n')
   assert.equal(csv.length,15)
   for(const line of csv.slice(1)){
    const [period,name,share,decline,loss,national,url]=line.split(',')
    assert.equal(period,['2024-FY','2025-FY','2026-Q1'][i])
    assert.equal(+decline,shock)
    assert(Math.abs(+loss-share*shock/100)<1e-9)
    assert(Math.abs(+national-[16.5,21,17.5][i]*shock/100)<1e-9)
    assert(line.endsWith(',stat.uz,remitwatch_calculation'))
    assert(url.startsWith('https://stat.uz/'))
   }
   if(i===1&&shock===10)assert(csv[1].startsWith('2025-FY,Fergana,32.5,10,3.25,2.1,'))
  }
  const html=chart.innerHTML
  assert.equal(html.includes("+4.5"),i===1)
  assert.equal(html.includes("+8.3"),i===1)
  const csv=decodeURIComponent(panel.innerHTML.match(/charset=utf-8,([^"]+)/)[1]).split("\r\n")
  assert.equal(csv.length,43)
  assert(csv.includes("Tashkent city,2024-FY,12.8,16.5,https://stat.uz/img/yanvar-dekabr-rus_p51499.pdf"))
  const values=[...html.matchAll(/text-align:right">([\d.]+)%/g)].map(m=>Number(m[1]))
  assert.deepEqual(values,i===0?[27.6,25.6,22.8,22.1,20.5,17.8,17.4,17,13.7,12.8,9.2,7.5,4.1,3.2]:i===2?[31.2,25.9,24,21.2,20.2,20.1,18.5,18.1,15.8,13,11.6,8.5,5.5,4.5]:[32.5,31.1,30,28.8,26.7,24.5,24.5,22.8,18.3,13.8,13.1,9.7,6.2,5.3])
  assert(html.includes(i===0?'16.5%':i===2?'17.5%':'21%'))
  assert(!/undefined|NaN/.test(html))
 }
}

// Exercise the site's own geometry, keyboard selection and period/slider updates.
const svg=fs.readFileSync('uzbekistan-regions.svg','utf8')
const paths=Array.from(svg.matchAll(/<path data-region="UZ-(\w+)" d="([^"]+)"/g),([,area,d])=>({
 dataset:{area,region:'UZ-'+area},getAttribute:()=>d,setAttribute(k,v){this[k]=v}
}))
assert.equal(paths.length,14)
const menu={value:'FA'},detail={}
const heat={style:{},querySelector:key=>key==='select'?menu:detail,querySelectorAll:()=>paths}
impact.before=el=>assert.equal(el,heat)
doc.querySelectorAll=()=>paths
doc.createElement=key=>key==='figure'?heat:key==='details'?scenario:panel
picker.selectedIndex=1
slider.value='20'
new Function('d','document','t','fmt',src.slice(src.indexOf('function mountRegionalIncome'))+';mountRegionalIncome()')(data,doc,s=>s.split('|')[3],String)
assert(detail.textContent.includes('Fergana 6.5%'))
const selectRegion=code=>paths.find(p=>p.dataset.area===code)
selectRegion('TK').onkeydown({key:'Enter',preventDefault(){}})
assert(detail.textContent.includes('Tashkent city 2.76%'))
selectRegion('TO').onclick()
assert(detail.textContent.includes('Tashkent region 1.24%'))
picker.selectedIndex=2
picker.onchange()
assert(detail.textContent.includes('Tashkent region 1.1%'))
for(const v of [0,10,50]){
 slider.value=String(v)
 slider.oninput()
 assert.equal(paths.filter(p=>p['aria-pressed']==='true').length,1)
 assert(paths.every(p=>p.fill&&p['aria-label'].includes('%')))
}
const choosePeer=(value,checked)=>peers.onchange({target:{value,checked}})
const exported=()=>decodeURIComponent(comparison.innerHTML.match(/charset=utf-8,([^"]+)/)[1]).split('\r\n')
assert.equal((peers.innerHTML.match(/type="checkbox"/g)||[]).length,14)
assert.equal(exported().length,10)
choosePeer('TK',false)
choosePeer('TO',true)
slider.value='10'
slider.oninput()
assert(exported().some(s=>s.startsWith('Fergana,2025-FY,32.5,10,3.25,')))
assert(exported().some(s=>s.startsWith('Tashkent region,2026-Q1,5.5,10,0.55,')))
assert(!comparison.innerHTML.includes('Tashkent city'))
assert.equal((comparison.innerHTML.match(/<table\b/g)||[]).length,1)
choosePeer('TO',false)
choosePeer('FA',false)
assert.equal(comparison.textContent,'Select regions to compare.')
for(const path of paths)choosePeer(path.dataset.area,true)
assert.equal(exported().length,46)
for(let lang=0;lang<4;lang++){
 const [page,render,codes]=new Function('d','t',src.slice(src.indexOf('function regionalInputs'))+';return [regionalPage(""),regionalReceipt,regionalInputs().codes]')(data,s=>s.split('|')[lang])
 assert.equal(page.match(/<option /g).length,14)
 for(const code of codes){
  const html=render(code)
  assert(!html.includes('data-source-class="official_statistics"'))
  assert.equal((html.match(/data-source-class="official_statement"/g)||[]).length,['NG','SA'].includes(code)?2:0)
  assert.equal((html.match(/data-source-class="remitwatch_calculation"/g)||[]).length,code==='SA'?1:0)
  assert(page.includes('× 0')&&page.includes('× 4')&&page.includes('× 1'))
  assert.equal(html.includes('uza.uz'),code==='SA')
  assert.equal(/745[.,]6/.test(html),code==='SA')
  assert.equal(/755[.,]6/.test(html),code==='NG')
  assert.equal(/651[.,]6/.test(html),code==='NG')
  assert.equal(/531[.,]4/.test(html),code==='SA')
  assert.equal(/417[.,]5/.test(html),code==='SA')
  assert(html.includes('stat.uz')&&html.includes('2025')&&!html.includes('undefined'))
 }
}
