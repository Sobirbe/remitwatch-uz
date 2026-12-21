const assert=require('node:assert/strict'),fs=require('node:fs')
const src=fs.readFileSync('compare.js','utf8')
const picker={selectedIndex:1},chart={},panel={querySelector:key=>key==='select'?picker:chart}
const doc={createElement:()=>panel,getElementById:key=>key==='macroContext'?{querySelector:()=>({after(){}})}:null}
for(let lang=0;lang<4;lang++){
 new Function('document','t','fmt',src.slice(src.indexOf('function mountRegionalIncome'))+';mountRegionalIncome()')(doc,s=>s.split('|')[lang],String)
 for(const i of [0,1,2]){
  picker.selectedIndex=i
  picker.onchange()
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
