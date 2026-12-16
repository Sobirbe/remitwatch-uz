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
 metric:['yoy','pp'].includes(requestedMetric)?3:1,
 projection:viewParams.get('projection')!=='0'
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
  earlyIn:incoming,earlyOut:outgoing,earlyNet:net
 }
 const groups=[
  [t('O‘zbekiston · Markaziy bank|Ўзбекистон · Марказий банк|Узбекистан · ЦБ|Uzbekistan · Central Bank'),['monthly','quarter','ai','ao','net']],
  [t('Mamlakatlar bo‘yicha|Мамлакатлар бўйича|По странам|By country'),['annual','annual_out','half','half_out','q1_pct']],
  [t('Tarixiy ma’lumotlar · 2018 I–IV|Тарихий маълумотлар · 2018 I–IV|Архив · январь–апрель 2018|Historical · Jan–Apr 2018'),['earlyIn','earlyOut','earlyNet']]
 ]
 const modes=groups[1][1]
 const option=(k,v,selected)=>'<option value="'+k+'" '+(String(k)===String(selected)?'selected':'')+'>'+v+'</option>'
 const select=(id,label)=>'<label>'+label+'<select id="'+id+'"></select></label>'
 root.innerHTML='<h2>'+t('Interaktiv statistika|Интерактив статистика|Интерактивная статистика|Interactive statistics')+'</h2>'+
 '<div class=filters><div class=indicator-filter>'+select('seriesPick',t('Ko‘rsatkich|Кўрсаткич|Показатель|Indicator'))+
 '<button id=seriesMore type=button aria-controls=seriesPick></button></div>'+select('placePick',t('Mamlakat|Мамлакат|Страна|Country'))+
 select('rangeFrom',t('Boshlanishi|Бошланиши|С|From'))+select('rangeTo',t('Tugashi|Тугаши|По|Through'))+'</div>'+
 '<div class=row><select id=graphMode aria-label="'+growthLabel+'"></select><label id=projToggle class=projToggle hidden><input type=checkbox id=showProj> '+t('Model prognozini ko‘rsatish|Модель прогнозини кўрсатиш|Показать модельный прогноз|Show model projection')+'</label><button id=clearRange>'+t('Barcha davrlar|Барча даврлар|Все периоды|All periods')+'</button></div>'+
 '<p id=seriesNote class=fine></p><output id=probe></output><div id=curve></div><div id=projInfo hidden></div>'+
 '<div class=row><small id=matches></small><div class=explorerActions><button id=copyView type=button aria-describedby=viewStatus>'+t('Ko‘rinish havolasini nusxalash|Кўриниш ҳаволасини нусхалаш|Скопировать ссылку на выборку|Copy view link')+'</button><a id=saveRows>↓ CSV</a><a id=saveJson>↓ JSON</a></div></div>'+
 '<small id=viewStatus role=status></small><input id=viewUrl readonly hidden aria-label="'+t('Ko‘rinish havolasi|Кўриниш ҳаволаси|Ссылка на выборку|View link')+'">'+
 '<details id=viewSources><summary>'+t('Tanlangan ma’lumotlar manbalari|Танланган маълумотлар манбалари|Источники выбранных данных|Sources for this view')+'</summary><ul></ul></details>'+
 '<details id=viewTable><summary>'+t('Jadvalni ko‘rish|Жадвални кўриш|Показать таблицу|View data table')+'</summary>'+
 '<div class=scrollData tabindex=0><table><thead></thead><tbody></tbody></table></div></details>'
 const pick=get('seriesPick'),place=get('placePick'),from=get('rangeFrom'),to=get('rangeTo'),metric=get('graphMode')
 if(!Object.hasOwn(names,s.key))s.key='monthly'
 const countries=d.countries_csv.trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
 let rows=[],share=false,description='',measure='',delta=''
 const palette=['#2F5DA8','#A32D48','#5B9BD5','#3E4B5E','#6742ab']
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
  setupRange(r=>r.label,key==='monthly'?Math.max(0,rows.length-24):0)
  get('seriesNote').textContent=geo.length?t('Faqat e’lon qilingan davrlar. H1 — yanvar–iyun, Q1 — yanvar–mart.|Фақат эълон қилинган даврлар. H1 — январь–июнь, Q1 — январь–март.|Только опубликованные периоды. H1 — январь–июнь, Q1 — январь–март.|Published periods only. H1 is January–June and Q1 is January–March.'):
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
  // Model projection: monthly inflows only, shown when the view runs to the latest published month.
  const F=d.forecast,projOK=!s.compare&&s.key==='monthly'&&F&&F.last_actual===rows.at(-1)?.id
  get('projToggle').hidden=!projOK
  get('showProj').checked=s.projection
  const proj=projOK&&s.projection&&s.end===rows.length-1?F.path.map((p,i)=>{
   const k=m.length+i,prior=i<12?m[k-12]:F.path[i-12].median
   const conv=v=>s.metric===1?v:100*(v/prior-1)
   return {id:p.period,label:date(k),k,median:conv(p.median),lo50:conv(p.lo50),hi50:conv(p.hi50),lo80:conv(p.lo80),hi80:conv(p.hi80),raw:p,prior}
  }):[]
  const columns=[periodLabel,measure,t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),delta]
  get('viewTable').querySelector('thead').innerHTML='<tr>'+columns.map((c,j)=>'<th><button>'+c+(s.sort===j?s.asc?' ↑':' ↓':' ↕')+'</button></th>').join('')+'</tr>'
  get('viewTable').querySelectorAll('th button').forEach((el,j)=>el.onclick=()=>{s.asc=s.sort===j?!s.asc:true;s.sort=j;render(true);get('viewTable').querySelectorAll('th button')[j].focus({preventScroll:true})})
  const grid=get('viewTable').querySelector('table'),lastPositions=motion.positions(grid)
  function dataReference(code){
   if(code==='CBU 2018 · 2')return '<a href="'+d.early.source_url+'" target="_blank" rel="noopener">CBU · 2018 · '+t('2-jadval|2-жадвал|Таблица 2|Table 2')+' ↗</a>'
   return source(code)
  }
  const refs=[...new Set(ordered.flatMap(r=>r.source.split('+')).filter(Boolean))].map(dataReference).filter(Boolean)
  refs.push('<a href="#references">'+t('Barcha asl hisobotlar|Барча асл ҳисоботлар|Все первоисточники|All original reports')+' ↓</a>')
  get('viewSources').querySelector('ul').innerHTML=refs.map(link=>'<li>'+link+'</li>').join('')
  get('viewTable').querySelector('tbody').innerHTML=ordered.map(r=>'<tr data-id="'+r.id+'"><td><button>'+r.label+'</button></td><td>'+number(r.value)+'</td><td>'+number(r.values[2])+'</td><td>'+(r.values[3]>0?'+':'')+number(r.values[3])+'</td></tr>').join('')+
   proj.map(p=>'<tr class=proj data-id="'+p.id+'"><td><button>'+p.label+' · '+t('prognoz|прогноз|прогноз|projection')+'</button></td><td>'+fmt(p.raw.median)+'</td><td>'+fmt(p.prior)+'</td><td>'+(p.raw.median>p.prior?'+':'')+(100*(p.raw.median/p.prior-1)).toFixed(1)+'</td></tr>').join('')
  if(lastPositions)motion.rows(grid,lastPositions)
  const records=ordered.map(r=>({...(proj.length?{status:'published'}:{}),series:s.key,period:r.id,country:r.cc||(place.parentElement.hidden?null:s.country),unit:share?'percent':'USD_million',value:r.value,prior_year:r.values[2],change:r.values[3],change_unit:share?'pp':'percent',source:r.source,...(s.compare&&s.key!=='q1_pct'?{amount_usd_million:r.amount,national_total_usd_million:r.total,share_pct:r.amount!=null&&r.total?100*r.amount/r.total:null}:{})}))
  for(const p of proj)records.push({status:'model_projection',series:s.key,period:p.id,country:null,unit:'USD_million',value:p.raw.median,prior_year:p.prior,change:Math.round(1000*(p.raw.median/p.prior-1))/10,change_unit:'percent',source:'RemitWatch model combination',lo80:p.raw.lo80,hi80:p.raw.hi80,lo50:p.raw.lo50,hi50:p.raw.hi50})
  const cols=[...new Set(records.flatMap(Object.keys))]
  const csv=[cols,...records.map(r=>cols.map(c=>r[c]??''))].map(r=>r.join(',')).join('\r\n')
  for(const [id,ext,content] of [['saveRows','csv',csv],['saveJson','json',JSON.stringify(records,null,2)]]){
   get(id).download=['RemitWatch',s.key,share?'share':'usd',s.compare?s.places.join("-"):records[0].country,data[0].id,data.at(-1).id].filter(Boolean).join('-')+'.'+ext
   get(id).href='data:'+(ext==='csv'?'text/csv':'application/json')+';charset=utf-8,'+encodeURIComponent(content)
  }
  get('matches').textContent=description+' · '+data.length+' / '+rows.length
  const lines=s.compare?s.places.map((cc,j)=>data.map(r=>r.items[j].values[s.metric])):[data.map(r=>r.values[s.metric])]
  const vals=lines[0],valid=lines.flat().concat(proj.flatMap(p=>[p.lo80,p.hi80])).filter(x=>x!=null)
  const axisPct=share&&s.metric===1&&valid.length
  const min=Math.min(0,...valid),peak=Math.max(0,...valid)
  const tick=[0.01,0.02,0.05,0.1,0.2,0.5,1,2,5,10,20].find(n=>n*5>=peak)||20
  const nice=raw=>{const e=10**Math.floor(Math.log10(raw||1)),f=raw/e;return e*(f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10)}
  const step=axisPct?tick:nice(((peak-min)||1)/5)
  const lo=axisPct?0:Math.floor(min/step)*step,max=axisPct?tick*5:Math.ceil(peak/step)*step||step,span=max-lo||1
  const graph=get('curve'),W=Math.max(310,graph.clientWidth),left=68,right=W-30
  const time=data.map((r,j)=>r.id.length===4?Number(r.id):j).concat(proj.map((_,i)=>data.length+i))
  const x=j=>data.length===1?(left+right)/2:left+(right-left)*(time[j]-time[0])/(time.at(-1)-time[0]),y=v=>18+(max-v)*162/span
  let svg='<svg viewBox="0 0 '+W+' 220" width="100%" role="img" aria-label="'+description+'">'
  for(const v of Array.from({length:Math.round(span/step)+1},(_,i)=>Math.round((lo+i*step)*1e6)/1e6))svg+='<path stroke="'+(v===0?'#728592':'#dee6eb')+'" d="M'+left+' '+y(v)+'H'+right+'"/><text x="60" y="'+(y(v)+4)+'" text-anchor="end">'+number(v)+(share&&s.metric===1?'%':'')+'</text>'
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
  if(proj.length){
   const n=data.length,last=vals[n-1],X=i=>x(n+i)
   const band=(lo,hi)=>'M'+x(n-1)+' '+y(last)+proj.map((p,i)=>'L'+X(i)+' '+y(p[hi])).join('')+proj.map((p,i)=>'L'+X(proj.length-1-i)+' '+y(proj[proj.length-1-i][lo])).join('')+'Z'
   const head=svg.indexOf('>')+1
   svg=svg.slice(0,head)+'<rect class=projShade x="'+x(n-1)+'" y="14" width="'+(right-x(n-1))+'" height="168" fill="#E8F1FA"/>'+svg.slice(head)
   svg+='<g class=projection><path d="'+band('lo80','hi80')+'" fill="#5B9BD5" opacity=".22"/><path d="'+band('lo50','hi50')+'" fill="#5B9BD5" opacity=".38"/>'
   svg+='<path fill="none" stroke="#2663A1" stroke-width="2.4" stroke-dasharray="6 4" d="M'+x(n-1)+' '+y(last)+proj.map((p,i)=>'L'+X(i)+' '+y(p.median)).join('')+'"/>'
   proj.forEach((p,i)=>svg+='<circle cx="'+X(i)+'" cy="'+y(p.median)+'" r="2.4" fill="#2663A1"/>')
   svg+='<text class=projLabel x="'+(x(n-1)+6)+'" y="28" fill="#1B4773">'+t('Prognoz →|Прогноз →|Прогноз →|Projection →')+'</text></g>'
  }
  const axisRows=data.concat(proj),N=axisRows.length
  for(const j of new Set([0,...(N>2&&Math.min(x(Math.floor(N/2))-left,right-x(Math.floor(N/2)))>65?[Math.floor(N/2)]:[]),N-1]))svg+='<text x="'+x(j)+'" y="208" text-anchor="middle">'+axisRows[j].id+'</text>'
  if(!valid.length)svg+='<text x="50%" y="90" text-anchor="middle">'+t('Taqqoslash uchun ma’lumot yo‘q|Таққослаш учун маълумот йўқ|Нет данных для сравнения|No comparable values')+'</text>'
  if(!sortOnly)graph.innerHTML=svg+'<line stroke="#192E53" stroke-dasharray="4 4" y1="10" y2="185"/><circle id="marker" r="6" fill="#192E53" stroke="white" stroke-width="2"/></svg>'
  const line=graph.querySelector('line'),dot=get('marker')
  function show(j){
   if(j>=data.length){
    const p=proj[j-data.length],pct=s.metric!==1
    const f=v=>(pct&&v>0?'+':'')+(pct?v.toFixed(1)+'%':fmt(Math.round(v)))
    get('probe').innerHTML='<span class=projProbe>'+p.label+' · '+t('model prognozi|модель прогнози|модельный прогноз|model projection')+' '+f(p.median)+(pct?'':' '+measure)+' · 80%: '+f(p.lo80)+'–'+f(p.hi80)+'</span>'
    graph.setAttribute('aria-valuenow',j);graph.setAttribute('aria-valuetext',get('probe').textContent)
    line.style.transform='translateX('+x(j)+'px)'
    dot.style.display=''
    dot.style.transform='translate('+x(j)+'px,'+y(p.median)+'px)'
    root.querySelectorAll('tr.current').forEach(el=>el.classList.remove('current'))
    root.querySelectorAll('tr[data-id="'+p.id+'"]').forEach(el=>el.classList.add('current'))
    return
   }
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
  graph.tabIndex=0;graph.setAttribute('role','slider');graph.setAttribute('aria-label',description);graph.setAttribute('aria-valuemin',0);graph.setAttribute('aria-valuemax',data.length+proj.length-1)
  const clamp=j=>Math.max(0,Math.min(data.length+proj.length-1,j))
  graph.onpointermove=graph.onclick=e=>{
   const px=(e.clientX-graph.getBoundingClientRect().left)*W/graph.clientWidth
   show(time.reduce((best,_,j)=>Math.abs(x(j)-px)<Math.abs(x(best)-px)?j:best,0))
  }
  graph.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(clamp(+graph.getAttribute('aria-valuenow')+(e.key==='ArrowLeft'?-1:1)))}}
  get('viewTable').querySelectorAll('tbody button').forEach((b,j)=>b.onfocus=b.onclick=b.onmouseenter=()=>{const id=b.closest('tr').dataset.id,k=data.findIndex(r=>r.id===id);show(k>=0?k:data.length+proj.findIndex(p=>p.id===id))})
  get('projInfo').hidden=!proj.length
  get('projInfo').innerHTML=proj.length?projNote(F):''
  show(sortOnly?+graph.getAttribute('aria-valuenow'):data.length-1)
 }
 get('showProj').onchange=e=>{s.projection=e.target.checked;render()}
 function projNote(F){
  const a=F.accuracy,pc=v=>v==null?'—':v.toFixed(1)+'%',bn=v=>fmt(Math.round(v/100)/10)
  const names={benchmark:t('Mavsumiy benchmark|Мавсумий бенчмарк|Сезонный бенчмарк|Seasonal benchmark'),bvar:'BVAR',statespace:t('Dinamik holat-fazo modeli|Динамик ҳолат-фазо модели|Динамическая модель состояний|Dynamic state-space model'),midas:'MIDAS',combined:t('Kombinatsiya (saytda)|Комбинация (сайтда)|Комбинация (на сайте)|Combination (shown)')}
  const w=F.path[0].weights
  return '<p class=projLead><b>'+t('Faqat prognoz maqsadida.|Фақат прогноз мақсадида.|Только для оценки перспектив.|For projection purposes only.')+'</b> '+
   t('Bu Markaziy bank yoki IMRS prognozi emas: to‘rt model natijasining vaznli o‘rtachasi. Qorong‘i soha — 50%, och soha — 80% ehtimollik oralig‘i.|Бу Марказий банк ёки IMRS прогнози эмас: тўрт модель натижасининг вазнли ўртачаси. Қоронғи соҳа — 50%, оч соҳа — 80% эҳтимоллик оралиғи.|Это не прогноз ЦБ или IMRS, а взвешенное среднее четырёх моделей. Тёмная полоса — 50%-й интервал, светлая — 80%-й.|Not a Central Bank or IMRS forecast: a weighted average of four models. The darker band is the 50% interval, the lighter one 80%.')+'</p>'+
   (F.totals.length?'<p class=projTotals>'+F.totals.map(r=>'<span><b>'+r.year+'</b> '+(r.actual_months?t(`(${r.actual_months} oy haqiqiy)|(${r.actual_months} ой ҳақиқий)|(${r.actual_months} мес. факт)|(${r.actual_months} months actual)`):'')+' ≈ '+bn(r.median)+' '+t('mlrd dollar|млрд доллар|млрд долл.|bn USD')+' <small>(80%: '+bn(r.lo80)+'–'+bn(r.hi80)+')</small></span>').join('')+'</p>':'')+
   '<details><summary>'+t('Modellar va ularning aniqligi|Моделлар ва уларнинг аниқлиги|Модели и их точность|Models and their accuracy')+'</summary>'+
   '<div class=scrollData><table class=projTable><thead><tr><th>'+t('Model|Модель|Модель|Model')+'</th><th>'+t('Vazn (1 oy)|Вазн (1 ой)|Вес (1 мес.)|Weight (1 month)')+'</th>'+[1,3,6,12].map(h=>'<th>'+t(`Xato, ${h} oy|Хато, ${h} ой|Ошибка, ${h} мес.|Error, ${h} mo`)+'</th>').join('')+'</tr></thead><tbody>'+
   ['benchmark','bvar','statespace','midas','combined'].map(k=>'<tr'+(k==='combined'?' class=best':'')+'><td>'+names[k]+'</td><td>'+(k==='combined'?'1.00':w[k]!=null?w[k].toFixed(2):'—')+'</td>'+[1,3,6,12].map(h=>'<td>'+pc(a[k][h])+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+
   '<p class=fine>'+t(`Xato — ${F.first_origin} dan beri har oy qayta baholangan modellarning haqiqiy natijadan o‘rtacha kvadratik log-chetlanishi (taxminan foizda). Modellar 2023-yil yanvardan (2022-yilgi keskin o‘sish va pasayishdan keyin) mavsumiy tozalangan qatorda baholanadi. BVAR — kirim va rubl/dollar kross-kursi bo‘yicha Minnesota prior bilan Bayes VAR(2). MIDAS — Markaziy bankning kunlik rubl kurslari orqali hali e’lon qilinmagan oylarni baholaydi. Holat-fazo modeli — so‘nuvchi trendli Kalman filtri. Benchmark — o‘tgan yilning shu oyi × so‘nggi 12 oylik o‘sish. Vaznlar har bir ufq uchun xatoga teskari proporsional. Har oy yangi ma’lumot bilan avtomatik qayta hisoblanadi.|Хато — ${F.first_origin} дан бери ҳар ой қайта баҳоланган моделларнинг ҳақиқий натижадан ўртача квадратик лог-четланиши (тахминан фоизда). Моделлар 2023 йил январдан (2022 йилги кескин ўсиш ва пасайишдан кейин) мавсумий тозаланган қаторда баҳоланади. BVAR — кирим ва рубль/доллар кросс-курси бўйича Minnesota prior билан Байес VAR(2). MIDAS — Марказий банкнинг кунлик рубль курслари орқали ҳали эълон қилинмаган ойларни баҳолайди. Ҳолат-фазо модели — сўнувчи трендли Калман фильтри. Бенчмарк — ўтган йилнинг шу ойи × сўнгги 12 ойлик ўсиш. Вазнлар ҳар бир уфқ учун хатога тескари пропорционал. Ҳар ой янги маълумот билан автоматик қайта ҳисобланади.|Ошибка — среднеквадратичное лог-отклонение (≈ в процентах) от факта для моделей, переоцениваемых каждый месяц с ${F.first_origin}. Модели оцениваются с января 2023 г. (после всплеска и спада 2022 г.) по сезонно сглаженному ряду. BVAR — байесовская VAR(2) по поступлениям и кросс-курсу рубля к доллару с априорным распределением Миннесоты. MIDAS оценивает ещё не опубликованные месяцы по дневным курсам рубля ЦБ. Модель состояний — фильтр Калмана с затухающим трендом. Бенчмарк — тот же месяц прошлого года × рост за последние 12 месяцев. Веса обратно пропорциональны ошибке на каждом горизонте. Пересчитывается автоматически с каждым новым месяцем.|Error is the root-mean-square log deviation from the outcome (≈ percent) for models re-estimated every month since ${F.first_origin}. Models are estimated from January 2023 (after the 2022 surge and reversal) on seasonally adjusted inflows. BVAR is a Bayesian VAR(2) of inflows and the ruble/dollar cross rate with a Minnesota prior. MIDAS nowcasts unpublished months from the CBU’s daily ruble rates. The state-space model is a Kalman filter with a damped trend. The benchmark is the same month last year × the latest 12-month growth. Weights are inverse to each model’s error at each horizon. Recomputed automatically with every new month.`)+' '+t('Ma’lumotlar|Маълумотлар|Данные|Data')+': '+F.last_actual+' · '+t('kurslar|курслар|курсы|rates')+': '+F.rates_through+'</p></details>'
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
  if(!s.projection)url.searchParams.set('projection','0')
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
