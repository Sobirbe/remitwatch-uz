const fs=require('node:fs'),assert=require('node:assert/strict')
const src=fs.readFileSync('compare.js','utf8')
const svg=fs.readFileSync('uzbekistan-regions.svg','utf8')
const paths=Array.from(svg.matchAll(/<path data-region="(UZ-\w+)" d="([^"]+)"/g),([,region,d])=>({dataset:{region},getAttribute:()=>d}))
const m=require('./cbu.json').months
const d={forecast:require('./data/forecast.json'),early_warning:require('./data/early_warning.json')}
const monthID=i=>new Date(Date.UTC(2019,i,1)).toISOString().slice(0,7)
for(let lang=0;lang<4;lang++){
 const t=s=>s.split('|')[lang]
 const render=new Function('document','t','fmt','m','d','monthID','percent',src.slice(src.indexOf('function validationStats'))+';return regionalBrief')({querySelectorAll:()=>paths},t,String,m,d,monthID,String)
 const join=(...a)=>a.join(' ')
 const opts={sheet:join,title:join,wrap:a=>a,tab:(h,r)=>join(h,r),period:'YTD',ytd:1000,prior:800}
 const pages=render(opts)
 assert.equal(pages.length,2)
 assert.equal(pages[0].match(/<path /g).length,14)
 assert(pages[0].includes(lang===3?'Fergana 3.25%':'3,25%'))
 assert(pages[1].includes('900'))
 assert(!/NaN|undefined|Infinity/.test(pages.join('')))
 if(lang===3){
  assert(pages[1].includes('False alarms'))
  assert(pages[1].includes('Months ahead'))
  delete d.forecast
  delete d.early_warning
  assert(!render(opts)[1].includes('False alarms'))
 }
}
