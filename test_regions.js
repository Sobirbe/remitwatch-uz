const assert=require('node:assert/strict'),fs=require('node:fs')
const src=fs.readFileSync('compare.js','utf8')
const picker={selectedIndex:1},chart={},panel={querySelector:key=>key==='select'?picker:chart}
const doc={createElement:()=>panel,getElementById:key=>key==='macroContext'?{querySelector:()=>({after(){}})}:null}
for(let lang=0;lang<4;lang++){
 new Function('document','t','fmt',src.slice(src.indexOf('function mountRegionalIncome'))+';mountRegionalIncome()')(doc,s=>s.split('|')[lang],String)
 for(const i of [0,1]){
  picker.selectedIndex=i
  picker.onchange()
  const html=chart.innerHTML
  const values=[...html.matchAll(/text-align:right">([\d.]+)%/g)].map(m=>Number(m[1]))
  assert.deepEqual(values,i?[31.2,25.9,24,21.2,20.2,20.1,18.5,18.1,15.8,13,11.6,8.5,5.5,4.5]:[32.5,31.1,30,28.8,26.7,24.5,24.5,22.8,18.3,13.8,13.1,9.7,6.2,5.3])
  assert(html.includes(i?'17.5%':'21%'))
  assert(!/undefined|NaN/.test(html))
 }
}
