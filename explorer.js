const researchView={key:'monthly',country:'RU',start:null,end:null,sort:0,asc:false,metric:1}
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
 '<p id=seriesNote class=fine></p><output id=probe></output><div id=curve></div>'+
 '<div class=row><small id=matches></small><div><a id=saveRows>↓ CSV</a> <a id=saveJson>↓ JSON</a></div></div>'+
 '<div class=scrollData tabindex=0><table><thead></thead><tbody></tbody></table></div>'
 const pick=get('seriesPick'),place=get('placePick'),from=get('rangeFrom'),to=get('rangeTo'),metric=get('graphMode')
 pick.innerHTML=Object.entries(names).map(([k,v])=>option(k,v,s.key)).join('')
 const countries=d.countries_csv.trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
 let rows=[],share=false,description='',measure='',delta=''
 function prepare(){
  const key=s.key,geo=countries.filter(r=>r[1]===key&&R.names[r[2]])
  share=key==='q1_pct'
  measure=share?'%':unit
  delta=share?t('Foiz bandi|Фоиз банди|Проц. пункты|Percentage points'):growthLabel+' %'
  metric.innerHTML=option(1,measure,s.metric)+option(3,delta,s.metric)
  place.parentElement.hidden=!geo.length
  const codes=[...new Set(geo.map(r=>r[2]))].sort((a,b)=>country(a).localeCompare(country(b)))
  if(geo.length&&!codes.includes(s.country))s.country=codes[0]
  place.innerHTML=codes.map(c=>option(c,country(c),s.country)).join('')
  description=names[key]+(geo.length?' · '+country(s.country):'')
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
  const data=rows.slice(s.start,s.end+1),ordered=[...data].sort((a,b)=>{
   let x=a.values[s.sort],y=b.values[s.sort]
   return x==null?1:y==null?-1:(s.asc?1:-1)*(x<y?-1:x>y?1:0)
  })
  const columns=[periodLabel,measure,t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),delta,t('Manba|Манба|Источник|Source')]
  root.querySelector('thead').innerHTML='<tr>'+columns.map((c,j)=>'<th>'+(j===4?c:'<button>'+c+(s.sort===j?s.asc?' ↑':' ↓':' ↕')+'</button>')+'</th>').join('')+'</tr>'
  root.querySelectorAll('th button').forEach((el,j)=>el.onclick=()=>{s.asc=s.sort===j?!s.asc:true;s.sort=j;render();root.querySelectorAll('th button')[j].focus({preventScroll:true})})
  root.querySelector('tbody').innerHTML=ordered.map(r=>'<tr data-id="'+r.id+'"><td><button>'+r.label+'</button></td><td>'+fmt(r.value)+'</td><td>'+fmt(r.values[2])+'</td><td>'+signed(r.values[3])+'</td><td>'+r.source+'</td></tr>').join('')
  const records=ordered.map(r=>({series:s.key,period:r.id,country:place.parentElement.hidden?null:s.country,unit:share?'percent':'USD_million',value:r.value,prior_year:r.values[2],change:r.values[3],change_unit:share?'pp':'percent',source:r.source}))
  const csv=[Object.keys(records[0]),...records.map(Object.values)].map(r=>r.join(',')).join('\r\n')
  for(const [id,ext,content] of [['saveRows','csv',csv],['saveJson','json',JSON.stringify(records,null,2)]]){
   get(id).download=['RemitWatch',s.key,records[0].country,data[0].id,data.at(-1).id].filter(Boolean).join('-')+'.'+ext
   get(id).href='data:'+(ext==='csv'?'text/csv':'application/json')+';charset=utf-8,'+encodeURIComponent(content)
  }
  get('matches').textContent=description+' · '+data.length+' / '+rows.length
  const vals=data.map(r=>r.values[s.metric]),valid=vals.filter(x=>x!=null),min=Math.min(0,...valid),max=Math.max(0,...valid),span=max-min||1
  const graph=get('curve'),W=Math.max(310,graph.clientWidth),left=68,right=W-30
  const time=data.map((r,j)=>r.id.length===4?Number(r.id):j)
  const x=j=>data.length===1?(left+right)/2:left+(right-left)*(time[j]-time[0])/(time.at(-1)-time[0]),y=v=>18+(max-v)*162/span
  let svg='<svg viewBox="0 0 '+W+' 220" width="100%" role="img" aria-label="'+description+'">'
  for(const v of new Set([max,...(min===0||max===0?[(max+min)/2]:[]),0,min]))svg+='<path stroke="'+(v===0?'#728592':'#dee6eb')+'" d="M'+left+' '+y(v)+'H'+right+'"/><text x="60" y="'+(y(v)+4)+'" text-anchor="end">'+fmt(v)+'</text>'
  let path=''
  vals.forEach((v,j)=>{
   if(v==null)return
   const gap=j===0||vals[j-1]==null||(+data[j].id-+data[j-1]?.id>1)
   path+=(gap?'M':'L')+x(j)+' '+y(v)
  })
  svg+='<path fill="none" stroke="#0d7769" stroke-width="2.7" d="'+path+'"/>'
  vals.forEach((v,j)=>{if(v!=null)svg+='<circle cx="'+x(j)+'" cy="'+y(v)+'" r="'+(vals.length>35?1.8:3.4)+'" fill="#0d7769"/>'})
  for(const j of new Set([0,...(data.length>2&&Math.min(x(Math.floor(data.length/2))-left,right-x(Math.floor(data.length/2)))>65?[Math.floor(data.length/2)]:[]),data.length-1]))svg+='<text x="'+x(j)+'" y="208" text-anchor="middle">'+data[j].id+'</text>'
  if(!valid.length)svg+='<text x="50%" y="90" text-anchor="middle">'+t('Taqqoslash uchun ma’lumot yo‘q|Таққослаш учун маълумот йўқ|Нет данных для сравнения|No comparable values')+'</text>'
  graph.innerHTML=svg+'<line stroke="#992443" stroke-dasharray="4 4" y1="10" y2="185"/><circle id="marker" r="6" fill="#992443" stroke="white" stroke-width="2"/></svg>'
  const line=graph.querySelector('line'),dot=get('marker')
  function show(j){
   const r=data[j],v=vals[j]
   get('probe').textContent=r.label+' · '+fmt(r.value)+' '+measure+' · '+(share?delta:growthLabel)+' '+signed(r.values[3])+(!share&&r.values[3]!=null?'%':'')
   graph.setAttribute('aria-valuenow',j);graph.setAttribute('aria-valuetext',get('probe').textContent)
   line.setAttribute('x1',x(j));line.setAttribute('x2',x(j))
   dot.style.display=v==null?'none':''
   dot.setAttribute('cx',x(j));dot.setAttribute('cy',y(v))
   root.querySelector('tr.current')?.classList.remove('current')
   root.querySelector('tr[data-id="'+r.id+'"]').classList.add('current')
  }
  graph.tabIndex=0;graph.setAttribute('role','slider');graph.setAttribute('aria-label',description);graph.setAttribute('aria-valuemin',0);graph.setAttribute('aria-valuemax',data.length-1)
  const clamp=j=>Math.max(0,Math.min(data.length-1,j))
  graph.onpointermove=graph.onclick=e=>{
   const px=(e.clientX-graph.getBoundingClientRect().left)*W/graph.clientWidth
   show(time.reduce((best,_,j)=>Math.abs(x(j)-px)<Math.abs(x(best)-px)?j:best,0))
  }
  graph.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(clamp(+graph.getAttribute('aria-valuenow')+(e.key==='ArrowLeft'?-1:1)))}}
  root.querySelectorAll('tbody button').forEach((b,j)=>b.onfocus=b.onclick=b.onmouseenter=()=>show(data.indexOf(ordered[j])))
  show(data.length-1)
 }
 pick.onchange=place.onchange=()=>{s.key=pick.value;if(place.value)s.country=place.value;s.start=s.end=null;prepare()}
 from.onchange=()=>{if(+from.value>+to.value)to.value=from.value;render()}
 to.onchange=()=>{if(+to.value<+from.value)from.value=to.value;render()}
 metric.onchange=()=>{s.metric=+metric.value;render()}
 get('clearRange').onclick=()=>{from.value=0;to.value=rows.length-1;render()}
 prepare()
}
