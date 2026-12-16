const viewParams=new URLSearchParams(location.search)
const viewSorts=['period','value','prior','change']
const requestedMetric=viewParams.get('metric')
const researchView={
 relative:!['amount','yoy'].includes(requestedMetric),
 groups:{},
 moreIndicators:false,
 compare:viewParams.get('compare')==='1',
 places:[...new Set((viewParams.get('countries')||'KZ,KR,TR,US').split(',').filter(c=>/^[A-Z]{2}$/.test(c)))].slice(0,5),
 key:viewParams.get('series')||'monthly',
 country:viewParams.get('country')||'RU',
 start:null,end:null,
 sort:Math.max(0,viewSorts.indexOf(viewParams.get('sort'))),
 asc:viewParams.get('order')==='asc',
 metric:['yoy','pp'].includes(requestedMetric)?3:1
}
let initialViewRange={from:viewParams.get('from'),to:viewParams.get('to')}
function explorer(date,unit){
 const root=document.querySelector('#explorer'),get=id=>root.querySelector('#'+id),s=researchView
 const incoming=t('Kirim|Кирим|Поступления|Inflows'),outgoing=t('Chiqim|Чиқим|Выплаты|Outflows'),net=t('Sof kirim|Соф кирим|Сальдо|Balance')
 const year=t('Yillik|Йиллик|Годовые|Annual'),periodLabel=t('Davr|Давр|Период|Period')
 const growthLabel=t('Yillik o‘zgarish|Йиллик ўзгариш|За год|YoY change')
 const firstHalf=t('Yanvar–iyun|Январь–июнь|Январь–июнь|Jan–Jun')
 const firstQuarter=t('Yanvar–mart|Январь–март|Январь–март|Jan–Mar')
 const names={
  monthly:incoming+' · '+t('Oylik|Ойлик|По месяцам|Monthly'),
  quarter:incoming+' · '+t('Choraklik|Чораклик|По кварталам|Quarterly'),
  ai:incoming+' · '+year,ao:outgoing+' · '+year,net:net+' · '+year,
  annual:incoming+' · '+year,annual_out:outgoing+' · '+year,
  half:incoming+' · '+firstHalf,half_out:outgoing+' · '+firstHalf,
  q1_pct:t('Kirim ulushi|Кирим улуши|Доля поступлений|Share of inflows')+' · '+firstQuarter,
  received:incoming+' · '+year,paid:outgoing+' · '+year,
  earlyIn:incoming,earlyOut:outgoing,earlyNet:net
 }
 const groups=[
  [t('O‘zbekiston · Markaziy bank|Ўзбекистон · Марказий банк|Узбекистан · ЦБ|Uzbekistan · Central Bank'),['monthly','quarter','ai','ao','net']],
  [t('Mamlakatlar bo‘yicha|Мамлакатлар бўйича|По странам|By country'),['annual','annual_out','half','half_out','q1_pct']],
  [t('Jahon banki|Жаҳон банки|Всемирный банк|World Bank'),['received','paid']],
  [t('Tarixiy ma’lumotlar · 2018 I–IV|Тарихий маълумотлар · 2018 I–IV|Архив · январь–апрель 2018|Historical · Jan–Apr 2018'),['earlyIn','earlyOut','earlyNet']]
 ]
 const modes=groups[1][1]
 const option=(k,v,selected)=>'<option value="'+k+'" '+(String(k)===String(selected)?'selected':'')+'>'+v+'</option>'
 const select=(id,label)=>'<label>'+label+'<select id="'+id+'"></select></label>'
 root.innerHTML='<h2>'+t('Interaktiv statistika|Интерактив статистика|Интерактивная статистика|Interactive statistics')+'</h2>'+
 '<div class=filters><div class=indicator-filter>'+select('seriesPick',t('Ko‘rsatkich|Кўрсаткич|Показатель|Indicator'))+
 '<button id=seriesMore type=button aria-controls=seriesPick></button></div>'+select('placePick',t('Mamlakat|Мамлакат|Страна|Country'))+
 select('rangeFrom',t('Boshlanishi|Бошланиши|С|From'))+select('rangeTo',t('Tugashi|Тугаши|По|Through'))+'</div>'+
 '<div class=row><select id=graphMode aria-label="'+growthLabel+'"></select><button id=clearRange>'+t('Barcha davrlar|Барча даврлар|Все периоды|All periods')+'</button></div>'+
 '<p id=seriesNote class=fine></p><output id=probe></output><div id=curve></div>'+
 '<div class=row><small id=matches></small><div class=explorerActions><button id=copyView type=button aria-describedby=viewStatus>'+t('Ko‘rinish havolasini nusxalash|Кўриниш ҳаволасини нусхалаш|Скопировать ссылку на выборку|Copy view link')+'</button><a id=saveRows>↓ CSV</a><a id=saveJson>↓ JSON</a></div></div>'+
 '<small id=viewStatus role=status></small><input id=viewUrl readonly hidden aria-label="'+t('Ko‘rinish havolasi|Кўриниш ҳаволаси|Ссылка на выборку|View link')+'">'+
 '<details id=viewSources><summary>'+t('Tanlangan ma’lumotlar manbalari|Танланган маълумотлар манбалари|Источники выбранных данных|Sources for this view')+'</summary><ul></ul></details>'+
 '<details id=viewTable><summary>'+t('Jadvalni ko‘rish|Жадвални кўриш|Показать таблицу|View data table')+'</summary>'+
 '<div class=scrollData tabindex=0><table><thead></thead><tbody></tbody></table></div></details>'
 const pick=get('seriesPick'),place=get('placePick'),from=get('rangeFrom'),to=get('rangeTo'),metric=get('graphMode')
 if(!Object.hasOwn(names,s.key))s.key='monthly'
 const countries=d.countries_csv.trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
 let rows=[],share=false,description='',measure='',delta=''
 const palette=['#087668','#2655ad','#b04716','#912256','#6742ab']
 const compareLabel=t('Mamlakatlarni taqqoslash|Мамлакатларни таққослаш|Сравнить страны|Compare countries')
 root.querySelector('h2').insertAdjacentHTML('afterend','<button id="compareBtn"></button>')
 get('seriesNote').insertAdjacentHTML('beforebegin','<div id="compareTools"></div>')
 get('compareBtn').onclick=()=>{
  s.compare=!s.compare;s.relative=true;s.metric=1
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
  return v==null?'—':(share||s.key.startsWith('early'))?v.toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}):fmt(v)
 }
 function setupRange(label,defaultStart){
  const last=rows.length-1
  if(initialViewRange){
   const validPeriod=id=>/^\d{4}(?:-(?:0[1-9]|1[0-2]|Q[1-4]))?$/.test(id||'')
   const {from:low,to:high}=initialViewRange
   initialViewRange=null
   let start=validPeriod(low)?rows.findIndex(r=>r.id>=low):defaultStart
   let end=validPeriod(high)?rows.findLastIndex(r=>r.id<=high):last
   if(start<0)start=last
   if(end<0)end=0
   if(start<=end){s.start=start;s.end=end}
  }
  s.start=s.start??defaultStart
  s.end=s.end??last
  from.innerHTML=rows.map((r,j)=>option(j,label(r),s.start)).join('')
  to.innerHTML=rows.map((r,j)=>option(j,label(r),s.end)).join('')
 }
 const moreButton=get('seriesMore')
 function indicators(){
  const available=s.compare?[groups[1]]:groups
  pick.innerHTML=available.map(([label,keys],index)=>{
   const shown=index===0||s.moreIndicators?keys:keys.filter(key=>key===s.key)
   return shown.length?'<optgroup label="'+label+'">'+shown.map(key=>option(key,names[key],s.key)).join('')+'</optgroup>':''
  }).join('')
  moreButton.hidden=s.compare
  moreButton.setAttribute('aria-expanded',s.moreIndicators)
  moreButton.textContent=s.moreIndicators?t('Kamroq ko‘rsatkich|Камроқ кўрсаткич|Меньше показателей|Fewer indicators'):
   t('Ko‘proq ko‘rsatkich|Кўпроқ кўрсаткич|Больше показателей|More indicators')
 }
 moreButton.onclick=()=>{s.moreIndicators=!s.moreIndicators;indicators()}
 function prepare(){
  if(s.compare&&!modes.includes(s.key))s.key='annual'
  indicators()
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
  const seriesTitle=pick.selectedOptions[0].parentElement.label+' · '+names[key]
  description=seriesTitle+(geo.length?' · '+country(s.country):'')
  if(s.compare){
   description=seriesTitle
   s.places=(s.groups[key]||s.places).filter(c=>codes.includes(c))
   if(!s.places.length)s.places=codes.slice(0,4)
   s.groups[key]=s.places
   const tools=get('compareTools'),limit=s.places.length===5
   tools.innerHTML='<div class="chips">'+s.places.map((c,j)=>'<button data-remove="'+c+'" style="border-color:'+palette[j]+'" '+(s.places.length===1?'disabled':'')+'>'+country(c)+(s.places.length===1?'':' ×')+'</button>').join('')+'</div>'+
    '<select id="addCountry" aria-label="'+compareLabel+'" '+(limit||codes.length===s.places.length?'disabled':'')+'><option value="">＋ '+t('Mamlakat qo‘shish|Мамлакат қўшиш|Добавить страну|Add country')+' · '+s.places.length+'/5</option>'+codes.filter(c=>!s.places.includes(c)).map(c=>option(c,country(c))).join('')+'</select>'
   get('addCountry').onchange=e=>{if(e.target.value&&s.places.length<5){s.places.push(e.target.value);prepare()}}
   tools.querySelectorAll('button').forEach(el=>el.onclick=()=>{s.groups[key]=s.places.filter(c=>c!==el.dataset.remove);prepare()})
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
   setupRange(r=>r.id,0)
   get('seriesNote').textContent=t('Chiziqdagi uzilish yoki chiziqcha ma’lumot yo‘qligini bildiradi.|Чизиқдаги узилиш ёки чизиқча маълумот йўқлигини билдиради.|Разрыв линии или прочерк означает отсутствие данных.|Gaps and dashes indicate missing observations.')+' H1 = '+t('yanvar–iyun|январь–июнь|январь–июнь|January–June')+' · Q1 = '+t('yanvar–mart|январь–март|январь–март|January–March')
   if(calculated)get('seriesNote').textContent=t('Har bir mamlakat summasi shu davrdagi jami kirim yoki chiqimga bo‘linadi. Tanlov ulushlarni o‘zgartirmaydi. Chiziqcha — ma’lumot yo‘q.|Ҳар бир мамлакат суммаси шу даврдаги жами кирим ёки чиқимга бўлинади. Танлов улушларни ўзгартирмайди. Чизиқча — маълумот йўқ.|Сумма по стране делится на весь приток или отток за тот же период. Выбор стран не меняет доли. Прочерк означает отсутствие данных.|Each country’s amount is divided by national inflows or outflows for the same period. Changing the selection leaves shares unchanged. Dashes indicate missing data.')
   render()
   return
  }
  const all=[],add=(id,label,value,prev,source)=>all.push({id,label,value,prev,source})
  if(key.startsWith('early')){
   s.metric=1
   metric.innerHTML=option(1,unit,1)
   d.early.months.forEach(({period,inflow,outflow},j)=>{
    const v=key==='earlyIn'?inflow:key==='earlyOut'?outflow:Math.round((inflow-outflow)*100)/100
    add(period,date(j).replace('2019','2018'),v,null,'CBU 2018 · 2')
   })
  }else if(geo.length){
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
  setupRange(r=>key==='monthly'?r.label.slice(0,3)+' '+r.id.slice(0,4):r.label,key==='monthly'?Math.max(0,rows.length-24):0)
  get('seriesNote').textContent=geo.length?t('Faqat e’lon qilingan davrlar. H1 — yanvar–iyun, Q1 — yanvar–mart.|Фақат эълон қилинган даврлар. H1 — январь–июнь, Q1 — январь–март.|Только опубликованные периоды. H1 — январь–июнь, Q1 — январь–март.|Published periods only. H1 is January–June and Q1 is January–March.'):
   ['received','paid'].includes(key)?t('Jahon banki · shaxsiy pul o‘tkazmalari|Жаҳон банки · шахсий пул ўтказмалари|Всемирный банк · личные переводы|World Bank · personal remittances'):
   t('Markaziy bank · transchegaraviy o‘tkazmalar|Марказий банк · трансчегаравий ўтказмалар|Центральный банк · трансграничные переводы|Central Bank · cross-border transfers')+(['ao','net'].includes(key)?t(' · 2022-yildan yaxlitlangan| · 2022 йилдан яхлитланган| · с 2022 г. округлено| · rounded from 2022'):'')
  if(key.startsWith('early')||key==='monthly'){
   const note=get('seriesNote')
   note.textContent=t('2018-yil yanvar–aprel alohida qatorda. May–dekabr uchun oylik ma’lumot tasdiqlanmagan. 2019-yil yanvardan uzluksiz kirim qatori mavjud.|2018 йил январь–апрель алоҳида қаторда. Май–декабрь учун ойлик маълумот тасдиқланмаган. 2019 йил январдан узлуксиз кирим қатори мавжуд.|Январь–апрель 2018 года показаны отдельно. Данные за май–декабрь не подтверждены. Непрерывный ряд поступлений начинается в январе 2019 года.|January–April 2018 is available separately. Monthly figures for May–December are unverified. Continuous inflows start in January 2019.')+' '

  }
  render()
 }
 function render(sortOnly=false){
  get('viewStatus').textContent=''
  get('viewUrl').hidden=true
  s.start=+from.value;s.end=+to.value
  const data=rows.slice(s.start,s.end+1),ordered=data.flatMap(r=>r.items||[r]).sort((a,b)=>{
   let x=a.values[s.sort],y=b.values[s.sort]
   return x==null&&y==null?0:x==null?1:y==null?-1:(s.asc?1:-1)*(x<y?-1:x>y?1:0)
  })
  const columns=[periodLabel,measure,t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),delta]
  root.querySelector('thead').innerHTML='<tr>'+columns.map((c,j)=>'<th><button>'+c+(s.sort===j?s.asc?' ↑':' ↓':' ↕')+'</button></th>').join('')+'</tr>'
  root.querySelectorAll('th button').forEach((el,j)=>el.onclick=()=>{s.asc=s.sort===j?!s.asc:true;s.sort=j;render(true);root.querySelectorAll('th button')[j].focus({preventScroll:true})})
  const grid=root.querySelector('table'),lastPositions=motion.positions(grid)
  function dataReference(code){
   if(code==='WDI'){
    const id=s.key==='paid'?'BM.TRF.PWKR.CD.DT':'BX.TRF.PWKR.CD.DT'
    return '<a href="https://data.worldbank.org/indicator/'+id+'?locations=UZ" target="_blank" rel="noopener">'+t('Jahon banki|Жаҳон банки|Всемирный банк|World Bank')+' ↗</a>'
   }
   if(code==='CBU 2018 · 2')return '<a href="'+d.early.source_url+'" target="_blank" rel="noopener">CBU · 2018 · '+t('2-jadval|2-жадвал|Таблица 2|Table 2')+' ↗</a>'
   return source(code)
  }
  const refs=[...new Set(ordered.flatMap(r=>r.source.split('+')).filter(Boolean))].map(dataReference).filter(Boolean)
  refs.push('<a href="#references">'+t('Barcha asl hisobotlar|Барча асл ҳисоботлар|Все первоисточники|All original reports')+' ↓</a>')
  get('viewSources').querySelector('ul').innerHTML=refs.map(link=>'<li>'+link+'</li>').join('')
  root.querySelector('tbody').innerHTML=ordered.map(r=>'<tr data-id="'+r.id+'"><td><button>'+r.label+'</button></td><td>'+number(r.value)+'</td><td>'+number(r.values[2])+'</td><td>'+(r.values[3]>0?'+':'')+number(r.values[3])+'</td></tr>').join('')
  if(lastPositions)motion.rows(grid,lastPositions)
  const records=ordered.map(r=>({series:s.key,period:r.id,country:r.cc||(place.parentElement.hidden?null:s.country),unit:share?'percent':'USD_million',value:r.value,prior_year:r.values[2],change:r.values[3],change_unit:share?'pp':'percent',source:r.source,...(s.compare&&s.key!=='q1_pct'?{amount_usd_million:r.amount,national_total_usd_million:r.total,share_pct:r.amount!=null&&r.total?100*r.amount/r.total:null}:{})}))
  const csv=[Object.keys(records[0]),...records.map(Object.values)].map(r=>r.join(',')).join('\r\n')
  for(const [id,ext,content] of [['saveRows','csv',csv],['saveJson','json',JSON.stringify(records,null,2)]]){
   get(id).download=['RemitWatch',s.key,share?'share':'usd',s.compare?s.places.join("-"):records[0].country,data[0].id,data.at(-1).id].filter(Boolean).join('-')+'.'+ext
   get(id).href='data:'+(ext==='csv'?'text/csv':'application/json')+';charset=utf-8,'+encodeURIComponent(content)
  }
  get('matches').textContent=description+' · '+data.length+' / '+rows.length
  const lines=s.compare?s.places.map((cc,j)=>data.map(r=>r.items[j].values[s.metric])):[data.map(r=>r.values[s.metric])]
  const vals=lines[0],valid=lines.flat().filter(x=>x!=null)
  const axisPct=share&&s.metric===1&&valid.length
  const min=Math.min(0,...valid),peak=Math.max(0,...valid)
  const tick=[0.01,0.02,0.05,0.1,0.2,0.5,1,2,5,10,20].find(n=>n*5>=peak)||20
  const max=axisPct?tick*5:peak,span=max-min||1
  const graph=get('curve'),W=Math.max(310,graph.clientWidth),left=68,right=W-30
  const time=data.map((r,j)=>r.id.length===4?Number(r.id):j)
  const x=j=>data.length===1?(left+right)/2:left+(right-left)*(time[j]-time[0])/(time.at(-1)-time[0]),y=v=>18+(max-v)*162/span
  let svg='<svg viewBox="0 0 '+W+' 220" width="100%" role="img" aria-label="'+description+'">'
  for(const v of axisPct?Array.from({length:6},(_,i)=>i*tick):new Set([max,...(min===0||max===0?[(max+min)/2]:[]),0,min]))svg+='<path stroke="'+(v===0?'#728592':'#dee6eb')+'" d="M'+left+' '+y(v)+'H'+right+'"/><text x="60" y="'+(y(v)+4)+'" text-anchor="end">'+number(v)+(share&&s.metric===1?'%':'')+'</text>'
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
  for(const j of new Set([0,...(data.length>2&&Math.min(x(Math.floor(data.length/2))-left,right-x(Math.floor(data.length/2)))>65?[Math.floor(data.length/2)]:[]),data.length-1]))svg+='<text x="'+x(j)+'" y="208" text-anchor="middle">'+data[j].id+'</text>'
  if(!valid.length)svg+='<text x="50%" y="90" text-anchor="middle">'+t('Taqqoslash uchun ma’lumot yo‘q|Таққослаш учун маълумот йўқ|Нет данных для сравнения|No comparable values')+'</text>'
  if(!sortOnly)graph.innerHTML=svg+'<line stroke="#992443" stroke-dasharray="4 4" y1="10" y2="185"/><circle id="marker" r="6" fill="#992443" stroke="white" stroke-width="2"/></svg>'
  const line=graph.querySelector('line'),dot=get('marker')
  function show(j){
   const r=data[j],v=vals[j]
   if(s.compare){
    get('probe').innerHTML='<strong>'+r.id+' · '+(share?(s.metric===1?shareTitle:pp):(s.metric===1?measure:delta))+(share&&r.items[0].total?' · '+(s.key.endsWith('_out')?outgoing:incoming)+' UZ '+fmt(r.items[0].total)+' '+unit:'')+'</strong><div class="readings">'+r.items.map((item,h)=>'<span style="color:'+palette[h]+'">'+country(item.cc)+' <b>'+number(item.values[s.metric])+(share&&s.metric===1&&item.value!=null?'%':'')+'</b></span>').join('')+'</div>'
   }else get('probe').textContent=r.label+' · '+fmt(r.value)+' '+measure+' · '+(share?delta:growthLabel)+' '+signed(r.values[3])+(!share&&r.values[3]!=null?'%':'')
   graph.setAttribute('aria-valuenow',j);graph.setAttribute('aria-valuetext',get('probe').textContent)
   line.style.transform='translateX('+x(j)+'px)'
   dot.style.display=s.compare||v==null?'none':''
   dot.style.transform='translate('+x(j)+'px,'+y(v)+'px)'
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
  show(sortOnly?+graph.getAttribute('aria-valuenow'):data.length-1)
 }
 pick.onchange=place.onchange=()=>{s.key=pick.value;if(place.value)s.country=place.value;s.start=s.end=null;prepare()}
 from.onchange=()=>{if(+from.value>+to.value)to.value=from.value;render()}
 to.onchange=()=>{if(+to.value<+from.value)from.value=to.value;render()}
 metric.onchange=()=>{
  if(s.compare&&s.key!=='q1_pct')s.relative=['share','pp'].includes(metric.value)
  s.metric=['pp','3'].includes(metric.value)?3:1
  prepare()
 }
 get('clearRange').onclick=()=>{from.value=0;to.value=rows.length-1;render()}
 get('copyView').onclick=async()=>{
  const url=new URL(location.pathname,location.href)
  url.hash='history'
  url.searchParams.set('series',s.key)
  if(s.compare){
   url.searchParams.set('compare','1')
   url.searchParams.set('countries',s.places.join(','))
  }else if(!place.parentElement.hidden){
   url.searchParams.set('country',s.country)
  }
  url.searchParams.set('from',rows[s.start].id)
  url.searchParams.set('to',rows[s.end].id)
  url.searchParams.set('metric',share?(s.metric===1?'share':'pp'):(s.metric===1?'amount':'yoy'))
  url.searchParams.set('sort',viewSorts[s.sort])
  url.searchParams.set('order',s.asc?'asc':'desc')
  url.searchParams.set('lang',lang.value)
  const status=get('viewStatus'),field=get('viewUrl')
  try{
   await navigator.clipboard.writeText(url.href)
   field.hidden=true
   status.textContent=t('Havola nusxalandi. U eng so‘nggi e’lon qilingan ma’lumotlarni ochadi.|Ҳавола нусхаланди. У энг сўнгги эълон қилинган маълумотларни очади.|Ссылка скопирована. По ней откроются последние опубликованные данные.|Link copied. It opens the latest published data.')
  }catch{
   status.textContent=t('Quyidagi havolani nusxalang. U eng so‘nggi ma’lumotlarni ochadi.|Қуйидаги ҳаволани нусхаланг. У энг сўнгги маълумотларни очади.|Скопируйте ссылку ниже. По ней откроются последние данные.|Copy the link below. It opens the latest published data.')
   field.value=url.href
   field.hidden=false
   field.focus()
   field.select()
  }
 }
 prepare()
}
