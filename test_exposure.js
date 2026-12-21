const assert=require('node:assert/strict')
const src=require('node:fs').readFileSync('compare.js','utf8')
const d=require('./data/macro_indicators.json')
const lang={selectedIndex:3},t=s=>s.split('|')[lang.selectedIndex]
const nodes={select:{value:'2025'},input:{value:'10'},output:{},'[data-values]':{}}
const section={dataset:{},querySelector:k=>nodes[k]}
const panel={querySelector:k=>k==='summary'?{after(){}}:null}
const document={getElementById:()=>panel,createElement:()=>section}
const [rows,mount]=new Function('document','lang','t','d','options',src.slice(src.indexOf('function exposureRows'))+';return [exposureRows,mountExposure]')(document,lang,t,{macro:d},ys=>ys.join(','))
const data=d.indicators
for(const year of Object.keys(data.find(x=>x.id==='remit_gdp').series)){
 for(const shock of [0,10,50]){
  const list=rows(data,year,shock)
  assert(list.some(r=>r.id==='remit_gdp'))
  for(const r of list){
   assert(Math.abs(r.after-r.value*(1-shock/100))<1e-8)
   assert(Math.abs(r.loss+r.after-r.value)<1e-8)
  }
 }
}
assert.deepEqual(rows(data,'2026-09',10),[])
assert.deepEqual(rows(data,2025,51),[])
assert.deepEqual(rows([{id:'remit_gdp',series:{2025:null}}],2025,10),[])
for(lang.selectedIndex=0;lang.selectedIndex<4;lang.selectedIndex++){
 mount()
 nodes.input.value='50'
 nodes.input.oninput()
 assert.equal(nodes.output.textContent,'50%')
 assert(!/NaN|undefined/.test(nodes['[data-values]'].innerHTML))
 assert(nodes['[data-values]'].innerHTML.includes('USD'))
}
console.log(rows(data,2025,10))
