const researchView={includeRest:true,area:true,relative:false,groups:{},compare:new URLSearchParams(location.search).get('compare')==='1',places:['KZ','KR','TR','US'],key:'monthly',country:'RU',start:null,end:null,sort:0,asc:false,metric:1}
function explorer(date,unit){
 const root=document.querySelector('#explorer'),get=id=>root.querySelector('#'+id),s=researchView
 const incoming=t('Kirim|Кирим|Поступления|Inflows'),outgoing=t('Chiqim|Чиқим|Выплаты|Outflows'),net=t('Sof kirim|Соф кирим|Сальдо|Balance')
 const year=t('Yillik|Йиллик|Годовые|Annual'),periodLabel=t('Davr|Давр|Период|Period')
 const growthLabel=t('Yillik o‘zgarish|Йиллик ўзгариш|За год|YoY change')
 const names={
  monthly:'CBU · '+incoming+' · '+t('Oylik|Ойлик|По месяцам|Monthly'),
  quarter:'CBU · '+incoming+' · '+t('Choraklik|Чораклик|По кварталам|Quarterly'),
  ai:'CBU · '+year+' · '+incoming,ao:'CBU · '+year+' · '+outgoing,net:'CBU · '+year+' · '+net,
  received:'WDI · '+year+' · '+incoming,paid:'WDI · '+year+' · '+outgoing,
  annual:year+' · '+incoming+' → UZ',annual_out:year+' · '+outgoing+' UZ →',
  half:'H1 · '+incoming+' → UZ',half_out:'H1 · '+outgoing+' UZ →',q1_pct:'Q1 · '+incoming+' → UZ (%)'
 }
 const option=(k,v,selected)=>'<option value="'+k+'" '+(String(k)===String(selected)?'selected':'')+'>'+v+'</option>'
 const select=(id,label)=>'<label>'+label+'<select id="'+id+'"></select></label>'
 root.innerHTML='<h2>'+t('Interaktiv statistika|Интерактив статистика|Интерактивная статистика|Interactive statistics')+'</h2>'+
 '<div class=filters>'+select('seriesPick',t('Ko‘rsatkich|Кўрсаткич|Показатель|Indicator'))+select('placePick',t('Mamlakat|Мамлакат|Страна|Country'))+
 select('rangeFrom',t('Boshlanishi|Бошланиши|С|From'))+select('rangeTo',t('Tugashi|Тугаши|По|Through'))+'</div>'+
 '<div class=row><select id=graphMode aria-label="'+growthLabel+'"></select><button id=clearRange>'+t('Barcha davrlar|Барча даврлар|Все периоды|All periods')+'</button></div>'+
 '<p id=seriesNote class=fine></p><output id=probe></output><div id=areaCard><div id=areaTitle></div><div id=curve></div><div id=areaLegend></div></div><div class=fine id=areaFoot></div>'+
 '<div class=row><small id=matches></small><div><a id=saveRows>↓ CSV</a> <a id=saveJson>↓ JSON</a></div></div>'+
 '<div class=scrollData tabindex=0><table><thead></thead><tbody></tbody></table></div>'
 const pick=get('seriesPick'),place=get('placePick'),from=get('rangeFrom'),to=get('rangeTo'),metric=get('graphMode')
 pick.innerHTML=Object.entries(names).map(([k,v])=>option(k,v,s.key)).join('')
 const countries=d.countries_csv.trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
 let rows=[],share=false,description='',measure='',delta=''
 const palette=['#087668','#2655ad','#b04716','#912256','#6742ab']
 const compareLabel=t('Mamlakatlarni taqqoslash|Мамлакатларни таққослаш|Сравнить страны|Compare countries')
 root.querySelector('h2').insertAdjacentHTML('afterend','<button id="compareBtn"></button>')
 get('seriesNote').insertAdjacentHTML('beforebegin','<div id="compareTools"></div>')
 const modes=['annual','annual_out','half','half_out','q1_pct']
 get('compareBtn').onclick=()=>{
  s.compare=!s.compare;s.area=true;s.relative=false;s.metric=1
  s.start=s.end=null
  if(!s.compare)s.key='monthly'
  prepare()
 }
 const shareTitle=t('Jamiga nisbatan ulush|Жамига нисбатан улуш|Доля в общем объёме|Share of total')+' (%)'
 const pp=t('Ulush o‘zgarishi (foiz bandi)|Улуш ўзгариши (фоиз банди)|Изменение доли (п. п.)|Share change (pp)')
 function national(key,y){
  if(key==='annual_out')return R.historic_out[y]??null
  if(key==='annual'&&R.historic_in[y]!=null)return R.historic_in[y]
  if(key==='half_out')return R.h1Totals?.out[y]??null
  if(key==='half'&&R.h1Totals?.in[y]!=null)return R.h1Totals.in[y]
  if(!['annual','half'].includes(key))return null
  const start=(y-2019)*12,n=key==='annual'?12:6
  return start>=0&&start+n<=m.length?sum(m.slice(start,start+n)):null
 }
 function number(v){
  return v==null?'—':share?v.toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}):fmt(v)
 }
 function prepare(){
  if(s.compare&&!modes.includes(s.key))s.key='annual'
  pick.innerHTML=Object.entries(names).filter(([k])=>!s.compare||modes.includes(k)).map(([k,v])=>option(k,v,s.key)).join('')
  get('compareBtn').textContent=s.compare?t('← Barcha ko‘rsatkichlar|← Барча кўрсаткичлар|← Все показатели|← All indicators'):compareLabel
  get('compareBtn').setAttribute('aria-pressed',s.compare)
  get('compareTools').replaceChildren()
  const key=s.key,geo=countries.filter(r=>r[1]===key&&R.names[r[2]])
  const calculated=s.compare&&key!=='q1_pct'&&s.relative
  share=key==='q1_pct'||calculated
  measure=share?'%':unit
  delta=share?t('Foiz bandi|Фоиз банди|Проц. пункты|Percentage points'):growthLabel+' %'
  const choice=calculated?(s.metric===1?'share':'pp'):s.metric
  metric.innerHTML=(s.compare&&key!=='q1_pct'?option('share',shareTitle,choice)+option('pp',pp,choice):'')+
   option(1,key==='q1_pct'?shareTitle:unit,choice)+option(3,key==='q1_pct'?pp:growthLabel+' %',choice)
  place.parentElement.hidden=s.compare||!geo.length
  const codes=[...new Set(geo.map(r=>r[2]))].sort((a,b)=>country(a).localeCompare(country(b)))
  if(geo.length&&!codes.includes(s.country))s.country=codes[0]
  place.innerHTML=codes.map(c=>option(c,country(c),s.country)).join('')
  description=names[key]+(geo.length?' · '+country(s.country):'')
  if(s.compare){
   description=names[key]
   s.places=s.groups[key]||s.places.filter(c=>codes.includes(c))
   if(!s.places.length)s.places=codes.slice(0,4)
   s.groups[key]=s.places
   const tools=get('compareTools'),limit=s.places.length===5
   tools.innerHTML='<div class="chips">'+s.places.map((c,j)=>'<button data-remove="'+c+'" style="border-color:'+palette[j]+'" '+(s.places.length===1?'disabled':'')+'>'+country(c)+(s.places.length===1?'':' ×')+'</button>').join('')+'</div>'+
    '<select id="addCountry" aria-label="'+compareLabel+'" '+(limit||codes.length===s.places.length?'disabled':'')+'><option value="">＋ '+t('Mamlakat qo‘shish|Мамлакат қўшиш|Добавить страну|Add country')+' · '+s.places.length+'/5</option>'+codes.filter(c=>!s.places.includes(c)).map(c=>option(c,country(c))).join('')+'</select>'
   if(s.metric===1){
    tools.insertAdjacentHTML('afterbegin','<div id="areaModes">'+[t('Jami, mln USD|Жами, млн USD|Итого, млн USD|Total, USD million'),t('Ulush, 100%|Улуш, 100%|Доли, 100%|Shares, 100%'),t('Chiziqlar|Чизиқлар|Линии|Lines')].map((name,j)=>'<button aria-pressed="'+(s.area?(share?j===1:j===0):j===2)+'" '+(j===0&&key==='q1_pct'?'disabled':'')+'>'+name+'</button>').join('')+'</div>')
    if(s.area){
     tools.insertAdjacentHTML('beforeend','<label id="restControl"><input type="checkbox" '+(s.includeRest?'checked':'')+'> '+t('Boshqa mamlakatlarni ko‘rsatish|Бошқа мамлакатларни кўрсатиш|Показать остальные страны|Show other countries')+'</label>')
     get('restControl').querySelector('input').onchange=e=>{s.includeRest=e.target.checked;render()}
    }
    tools.querySelectorAll('#areaModes button').forEach((b,j)=>b.onclick=()=>{s.area=j!==2;if(s.area)s.relative=j===1;prepare()})
   }
   get('addCountry').onchange=e=>{if(e.target.value&&s.places.length<5){s.places.push(e.target.value);prepare()}}
   tools.querySelectorAll('[data-remove]').forEach(el=>el.onclick=()=>{s.groups[key]=s.places.filter(c=>c!==el.dataset.remove);prepare()})
   const years=geo.map(r=>Number(r[0]))
   rows=Array.from({length:Math.max(...years)-Math.min(...years)+1},(_,j)=>{
    const yr=Math.min(...years)+j,id=String(yr)
    const items=s.places.map(cc=>{
     const row=geo.find(r=>r[0]===id&&r[2]===cc)
     const amount=row?+row[3]:null,previous=R[key][yr-1]?.[cc]??null
     const total=national(key,yr),last=national(key,yr-1)
     const ratio=(a,b)=>a!=null&&b>0?100*a/b:null
     const v=calculated?ratio(amount,total):amount,prior=calculated?ratio(previous,last):previous
     const change=v==null||prior==null?null:share?v-prior:prior?100*(v/prior-1):null
     return {amount,total,id,label:id+' · '+country(cc),cc,value:v,values:[id,v,prior,change],source:row?.[5]||''}
    })
    return {id,items}
   })
   for(const el of [from,to])el.innerHTML=rows.map((r,j)=>option(j,r.id,el===from?s.start??0:s.end??rows.length-1)).join('')
   get('seriesNote').textContent=t('Chiziqdagi uzilish yoki chiziqcha ma’lumot yo‘qligini bildiradi.|Чизиқдаги узилиш ёки чизиқча маълумот йўқлигини билдиради.|Разрыв линии или прочерк означает отсутствие данных.|Gaps and dashes indicate missing observations.')+' H1 = '+t('yanvar–iyun|январь–июнь|январь–июнь|January–June')+' · Q1 = '+t('yanvar–mart|январь–март|январь–март|January–March')
   if(calculated)get('seriesNote').textContent=t('Har bir mamlakat summasi shu davrdagi jami kirim yoki chiqimga bo‘linadi. Tanlov ulushlarni o‘zgartirmaydi. Chiziqcha — ma’lumot yo‘q.|Ҳар бир мамлакат суммаси шу даврдаги жами кирим ёки чиқимга бўлинади. Танлов улушларни ўзгартирмайди. Чизиқча — маълумот йўқ.|Сумма по стране делится на весь приток или отток за тот же период. Выбор стран не меняет доли. Прочерк означает отсутствие данных.|Each country’s amount is divided by national inflows or outflows for the same period. Changing the selection leaves shares unchanged. Dashes indicate missing data.')
   render()
   return
  }
  const all=[],add=(id,label,value,prev,source)=>all.push({id,label,value,prev,source})
  if(geo.length){
   for(const [y,,cc,n,,src] of geo)if(cc===s.country)add(y,y,+n,String(+y-1),src)
  }else if(key==='monthly'||key==='quarter'){
   const step=key==='monthly'?1:3
   for(let k=0;k+step<=m.length;k+=step){
    const id=j=>step===1?monthID(j):String(2019+Math.floor(j/12))+'-Q'+(j%12/3+1)
    add(id(k),step===1?date(k):id(k),sum(m.slice(k,k+step)),k>=12?id(k-12):null,[...new Set(d.series.slice(k,k+step).map(x=>x.source))].join('+'))
   }
  }else if(['received','paid'].includes(key)){
   for(const [y,v] of Object.entries(d.w))if(v[key]!=null)add(y,y,v[key],String(+y-1),'WDI')
  }else{
   for(let y=2014;y<=2019+Math.floor(m.length/12);y++){
    const k=(y-2019)*12,inc=R.historic_in[y]??(k>=0&&k+12<=m.length?sum(m.slice(k,k+12)):null),out=R.historic_out[y]
    const n=key==='ai'?inc:key==='ao'?out:inc==null||out==null?null:inc-out
    if(n!=null)add(String(y),String(y),n,String(y-1),'CBU')
   }
  }
  all.sort((a,b)=>a.id.localeCompare(b.id))
  const values=new Map(all.map(r=>[r.id,r.value]))
  rows=all.map(r=>{
   const prev=values.get(r.prev)??null
   return {...r,values:[r.id,r.value,prev,prev==null?null:share?r.value-prev:prev?100*(r.value/prev-1):null]}
  })
  const last=rows.length-1
  s.start=s.start??Math.max(0,last-(key==='monthly'?23:rows.length))
  s.end=s.end??last
  for(const el of [from,to])el.innerHTML=rows.map((r,j)=>option(j,key==='monthly'?r.label.slice(0,3)+' '+r.id.slice(0,4):r.label,el===from?s.start:s.end)).join('')
  get('seriesNote').textContent=geo.length?t('Faqat e’lon qilingan davrlar. H1 — yanvar–iyun, Q1 — yanvar–mart.|Фақат эълон қилинган даврлар. H1 — январь–июнь, Q1 — январь–март.|Только опубликованные периоды. H1 — январь–июнь, Q1 — январь–март.|Published periods only. H1 is January–June and Q1 is January–March.'):
   ['received','paid'].includes(key)?t('Jahon banki · shaxsiy pul o‘tkazmalari|Жаҳон банки · шахсий пул ўтказмалари|Всемирный банк · личные переводы|World Bank · personal remittances'):
   t('Markaziy bank · transchegaraviy o‘tkazmalar|Марказий банк · трансчегаравий ўтказмалар|Центральный банк · трансграничные переводы|Central Bank · cross-border transfers')+(['ao','net'].includes(key)?t(' · 2022-yildan yaxlitlangan| · 2022 йилдан яхлитланган| · с 2022 г. округлено| · rounded from 2022'):'')
  render()
 }
 function render(){
  s.start=+from.value;s.end=+to.value
  const data=rows.slice(s.start,s.end+1),ordered=data.flatMap(r=>r.items||[r]).sort((a,b)=>{
   let x=a.values[s.sort],y=b.values[s.sort]
   return x==null&&y==null?0:x==null?1:y==null?-1:(s.asc?1:-1)*(x<y?-1:x>y?1:0)
  })
  const columns=[periodLabel,measure,t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),delta,t('Manba|Манба|Источник|Source')]
  root.querySelector('thead').innerHTML='<tr>'+columns.map((c,j)=>'<th>'+(j===4?c:'<button>'+c+(s.sort===j?s.asc?' ↑':' ↓':' ↕')+'</button>')+'</th>').join('')+'</tr>'
  root.querySelectorAll('th button').forEach((el,j)=>el.onclick=()=>{s.asc=s.sort===j?!s.asc:true;s.sort=j;render();root.querySelectorAll('th button')[j].focus({preventScroll:true})})
  root.querySelector('tbody').innerHTML=ordered.map(r=>'<tr data-id="'+r.id+'"><td><button>'+r.label+'</button></td><td>'+number(r.value)+'</td><td>'+number(r.values[2])+'</td><td>'+(r.values[3]>0?'+':'')+number(r.values[3])+'</td><td>'+r.source+'</td></tr>').join('')
  const records=ordered.map(r=>({series:s.key,period:r.id,country:r.cc||(place.parentElement.hidden?null:s.country),unit:share?'percent':'USD_million',value:r.value,prior_year:r.values[2],change:r.values[3],change_unit:share?'pp':'percent',source:r.source,...(s.compare&&s.key!=='q1_pct'?{amount_usd_million:r.amount,national_total_usd_million:r.total,share_pct:r.amount!=null&&r.total?100*r.amount/r.total:null}:{})}))
  const csv=[Object.keys(records[0]),...records.map(Object.values)].map(r=>r.join(',')).join('\r\n')
  for(const [id,ext,content] of [['saveRows','csv',csv],['saveJson','json',JSON.stringify(records,null,2)]]){
   get(id).download=['RemitWatch',s.key,share?'share':'usd',s.compare?s.places.join("-"):records[0].country,data[0].id,data.at(-1).id].filter(Boolean).join('-')+'.'+ext
   get(id).href='data:'+(ext==='csv'?'text/csv':'application/json')+';charset=utf-8,'+encodeURIComponent(content)
  }
  get('matches').textContent=description+' · '+data.length+' / '+rows.length
  const lines=s.compare?s.places.map((cc,j)=>data.map(r=>r.items[j].values[s.metric])):[data.map(r=>r.values[s.metric])]
  const stack=s.compare&&s.metric===1&&s.area
  const colors=['#5149a2','#bd7ae1','#a6d94e','#4bd6ce','#f7cb55','#fb7821']
  const other=t('Boshqa mamlakatlar|Бошқа мамлакатлар|Другие страны|Other countries')
  const otherToggle=s.includeRest
  const totals=data.map(r=>s.compare?(share?100:r.items[0].total):null)
  const missing=data.map((r,j)=>stack&&(!totals[j]||r.items.some(a=>a.value==null)))
  const rest=data.map((r,j)=>!stack||missing[j]?null:Math.max(0,totals[j]-sum(r.items.map(a=>a.value))))
  const card=get('areaCard')
  card.classList.toggle('filled',stack)
  get('areaTitle').textContent=stack?description+' · '+measure:''
  get('areaLegend').innerHTML=stack?[...s.places.map(country),...(otherToggle?[other]:[])].map((c,k)=>'<span><i style="background:'+colors[k===s.places.length?5:k]+'"></i>'+c+'</span>').join(''):''
  get('areaFoot').textContent=stack?(otherToggle?t('Boshqa mamlakatlar — jami summadan tanlangan mamlakatlar hissasi ayirilganda qolgan qism.|Бошқа мамлакатлар — жами суммадан танланган мамлакатлар ҳиссаси айирилганда қолган қисм.|Другие страны — разница между общим объёмом и суммой по выбранным странам.|Other countries is the national total less the selected countries.'):t('Faqat tanlangan mamlakatlar. Ulushlar milliy jami summaga nisbatan hisoblanadi.|Фақат танланган мамлакатлар. Улушлар миллий жами суммага нисбатан ҳисобланади.|Только выбранные страны. Доли рассчитаны от общего объёма по стране.|Selected countries only. Shares still use the national total.'))+(missing.some(Boolean)?' '+t('Bo‘sh davrlarda ayrim summalar noma’lum.|Бўш даврларда айрим суммалар номаълум.|Пробелы означают неполные данные.|Gaps indicate incomplete data.'):''):''
  const vals=lines[0],valid=lines.flat().filter(x=>x!=null)
  const axisPct=share&&s.metric===1&&valid.length
  const min=Math.min(0,...valid),peak=Math.max(0,...(stack?otherToggle?totals:data.map((r,j)=>missing[j]?0:sum(r.items.map(a=>a.value))):valid))
  const tick=[0.01,0.02,0.05,0.1,0.2,0.5,1,2,5,10,20].find(n=>n*5>=peak)||20
  const rawStep=peak/5||1,baseStep=10**Math.floor(Math.log10(rawStep))
  const areaStep=share&&otherToggle?20:baseStep*[1,1.5,2,2.5,3,4,5,6,8,10].find(n=>n*baseStep>=rawStep)
  const max=stack?areaStep*5:axisPct?tick*5:peak,span=max-min||1
  const graph=get('curve'),W=Math.max(310,graph.clientWidth),left=68,right=W-30
  const time=data.map((r,j)=>r.id.length===4?Number(r.id):j)
  const x=j=>data.length===1?(left+right)/2:left+(right-left)*(time[j]-time[0])/(time.at(-1)-time[0]),bottom=stack?(W<500?253:335):180,y=v=>18+(max-v)*(bottom-18)/span
  let svg='<svg viewBox="0 0 '+W+' '+(bottom+40)+'" width="100%" role="img" aria-label="'+description+'">'
  for(const v of stack?Array.from({length:6},(_,i)=>i*areaStep):axisPct?Array.from({length:6},(_,i)=>i*tick):new Set([max,...(min===0||max===0?[(max+min)/2]:[]),0,min]))svg+='<path stroke="'+(v===0?'#728592':'#dee6eb')+'" d="M'+left+' '+y(v)+'H'+right+'"/><text x="60" y="'+(y(v)+4)+'" text-anchor="end">'+number(v)+(share&&s.metric===1?'%':'')+'</text>'
  if(stack){
   const runs=[]
   data.forEach((_,j)=>{
    if(missing[j])return
    if(j===0||missing[j-1])runs.push([])
    runs.at(-1).push(j)
   })
   const base=data.map(()=>0)
   ;[...lines,...(otherToggle?[rest]:[])].forEach((layer,k)=>{
    const upper=base.map((v,j)=>v+(layer[j]??0))
    for(const run of runs){
     const indices=run.length===1?[run[0],run[0]]:run
     const points=indices.map((j,n)=>[x(j)+(run.length===1?(n?1:-1)*Math.min(18,(right-left)/data.length*.34):0),j])
     const shape=points.map(([xx,j])=>xx+','+y(upper[j])).concat([...points].reverse().map(([xx,j])=>xx+','+y(base[j])))
     svg+='<path data-band="'+(s.places[k]||'rest')+'" fill="'+colors[k===lines.length?5:k]+'" d="M'+shape.join(' L')+'Z"/>'
    }
    upper.forEach((v,j)=>base[j]=v)
   })
   if(!runs.length)svg+='<text x="52%" y="150" text-anchor="middle">'+t('Ma’lumot yetarli emas|Маълумот етарли эмас|Недостаточно данных|Incomplete data')+'</text>'
  }else
  lines.forEach((vals,index)=>{
  let path=''
  vals.forEach((v,j)=>{
   if(v==null)return
   const gap=j===0||vals[j-1]==null||(+data[j].id-+data[j-1]?.id>1)
   path+=(gap?'M':'L')+x(j)+' '+y(v)
  })
  svg+='<path fill="none" stroke="'+palette[index]+'" stroke-dasharray="'+['none','8 3','3 3','10 3 2 3','5 2'][index]+'" stroke-width="2.7"  d="'+path+'"/>'
  vals.forEach((v,j)=>{if(v!=null)svg+='<circle cx="'+x(j)+'" cy="'+y(v)+'" r="'+(vals.length>35?1.8:3.4)+'" fill="'+palette[index]+'"/>'})
  })
  const stride=Math.max(1,Math.ceil((data.length-1)*62/(right-left)))
  data.forEach((r,j)=>{
   if(j!==data.length-1&&(j%stride||x(data.length-1)-x(j)<56))return
   svg+='<text x="'+x(j)+'" y="'+(bottom+26)+'" text-anchor="middle">'+r.id+'</text>'
  })
  if(!stack&&!valid.length)svg+='<text x="50%" y="90" text-anchor="middle">'+t('Taqqoslash uchun ma’lumot yo‘q|Таққослаш учун маълумот йўқ|Нет данных для сравнения|No comparable values')+'</text>'
  graph.innerHTML=svg+'<line stroke="#992443" stroke-dasharray="4 4" y1="10" y2="185"/><circle id="marker" r="6" fill="#992443" stroke="white" stroke-width="2"/></svg>'
  const line=graph.querySelector('line'),dot=get('marker')
  function show(j){
   const r=data[j],v=vals[j]
   if(s.compare){
    get('probe').innerHTML='<strong>'+r.id+' · '+(share?(s.metric===1?shareTitle:pp):(s.metric===1?measure:delta))+(r.items[0].total?' · '+(s.key.endsWith('_out')?outgoing:incoming)+' UZ '+fmt(r.items[0].total)+' '+unit:'')+'</strong><div class="readings">'+r.items.map((item,h)=>'<span style="color:'+(stack?'#1d3449;border-left:5px solid '+colors[h]:palette[h])+'">'+country(item.cc)+' <b>'+number(item.values[s.metric])+(share&&s.metric===1&&item.value!=null?'%':'')+'</b></span>').join('')+'</div>'
    if(stack&&otherToggle)get('probe').querySelector('.readings').insertAdjacentHTML('beforeend','<span>'+other+' <b>'+number(rest[j])+(share&&rest[j]!=null?'%':'')+'</b></span>')
   }else get('probe').textContent=r.label+' · '+fmt(r.value)+' '+measure+' · '+(share?delta:growthLabel)+' '+signed(r.values[3])+(!share&&r.values[3]!=null?'%':'')
   graph.setAttribute('aria-valuenow',j);graph.setAttribute('aria-valuetext',get('probe').textContent)
   line.setAttribute('y2',bottom)
   line.setAttribute('stroke',stack?'#ffffff':'#992443')
   line.setAttribute('x1',x(j));line.setAttribute('x2',x(j))
   dot.style.display=s.compare||v==null?'none':''
   dot.setAttribute('cx',x(j));dot.setAttribute('cy',y(v))
   root.querySelectorAll('tr.current').forEach(el=>el.classList.remove('current'))
   root.querySelectorAll('tr[data-id="'+r.id+'"]').forEach(el=>el.classList.add('current'))
  }
  graph.tabIndex=0;graph.setAttribute('role','slider');graph.setAttribute('aria-label',description);graph.setAttribute('aria-valuemin',0);graph.setAttribute('aria-valuemax',data.length-1)
  const clamp=j=>Math.max(0,Math.min(data.length-1,j))
  graph.onpointermove=graph.onclick=e=>{
   const px=(e.clientX-graph.getBoundingClientRect().left)*W/graph.clientWidth
   show(time.reduce((best,_,j)=>Math.abs(x(j)-px)<Math.abs(x(best)-px)?j:best,0))
  }
  graph.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(clamp(+graph.getAttribute('aria-valuenow')+(e.key==='ArrowLeft'?-1:1)))}}
  root.querySelectorAll('tbody button').forEach((b,j)=>b.onfocus=b.onclick=b.onmouseenter=()=>show(data.findIndex(r=>r.id===ordered[j].id)))
  show(data.length-1)
 }
 pick.onchange=place.onchange=()=>{s.key=pick.value;if(place.value)s.country=place.value;s.start=s.end=null;prepare()}
 from.onchange=()=>{if(+from.value>+to.value)to.value=from.value;render()}
 to.onchange=()=>{if(+to.value<+from.value)from.value=to.value;render()}
 metric.onchange=()=>{
  if(s.compare&&s.metric===3)s.area=true
  if(s.compare&&s.key!=='q1_pct')s.relative=['share','pp'].includes(metric.value)
  s.metric=['pp','3'].includes(metric.value)?3:1
  prepare()
 }
 get('clearRange').onclick=()=>{from.value=0;to.value=rows.length-1;render()}
 prepare()
}
