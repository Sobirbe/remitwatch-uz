// Compare identical calendar windows in the reviewed national monthly series.
function compareInflows(a,b,end,shock){
 const windowFor=y=>m.slice((y-2019)*12,(y-2019)*12+end)
 const x=windowFor(a),z=windowFor(b)
 if(![a,b,end,shock].every(Number.isInteger)||a<2019||b<2019||end<1||end>12||
    shock<0||shock>50||[x,z].some(v=>v.length!==end||Array.from(v).some(n=>!Number.isFinite(n)||n<0)))return null
 const first=sum(x),second=sum(z),loss=second*shock/100
 return {x,z,first,second,change:first?100*(second/first-1):null,loss,left:second-loss}
}
function historyPanel(){
 const y=2019+Math.floor((m.length-1)/12)
 const years=Array.from({length:y-2018},(_,k)=>2019+k)
 return '<details open id="rwCompare" class="interactive extra"><summary>'+
 t('Yillarni taqqoslash|Йилларни таққослаш|Сравнение по годам|Compare years')+
 '</summary><div style="display:flex;flex-wrap:wrap;gap:1rem;margin:1rem 0">'+
 ['A','B'].map((n,k)=>'<label>'+n+' <select name="year'+n+'">'+options(years,y-1+k)+'</select></label>').join('')+
 '<label>'+t('Yanvardan boshlab, oylar soni|Январдан бошлаб, ойлар сони|Число месяцев с января|Months from January')+
 ' <select name="months">'+options(Array.from({length:12},(_,k)=>k+1),(m.length-1)%12+1)+'</select></label></div>'+
 '<div data-bars></div><label>'+t('B davrida tushumning taxminiy kamayishi|B даврида тушумнинг тахминий камайиши|Условное снижение поступлений за период B|Hypothetical decline in period B')+
 ' <input type="range" min="0" max="50" value="10" name="shock"></label><p aria-live="polite" data-result></p></details>'
}
function paintComparison(){
 const el=document.getElementById('rwCompare')
 if(!el)return
 const [a,b,end,s]=Array.from(el.querySelectorAll('select,input'),n=>Number(n.value))
 const r=compareInflows(a,b,end,s),bars=el.querySelector('[data-bars]'),out=el.querySelector('[data-result]')
 if(!r){bars.textContent=t('Davr to‘liq emas. Oylar sonini kamaytiring.|Давр тўлиқ эмас. Ойлар сонини камайтиринг.|Неполный период. Выберите меньше месяцев.|Incomplete period. Select fewer months.');out.textContent='';return}
 const max=Math.max(1,...r.x,...r.z)
 const bar=(v,color)=>'<td style="padding:5px;text-align:right">'+fmt(v)+'<div style="height:5px;border-radius:3px;background:'+color+';width:'+100*v/max+'%"></div></td>'
 bars.innerHTML='<p>'+t('O‘zbekistonga tushum, mln AQSH dollari|Ўзбекистонга тушум, млн АҚШ доллари|Поступления в Узбекистан, млн долл. США|Inflows to Uzbekistan, USD million')+
 ' · B − A = '+signed(r.second-r.first)+' ('+percent(r.change)+')</p><div style="overflow:auto"><table style="width:100%;table-layout:fixed"><thead><tr><th>'+t('Oy|Ой|Месяц|Month')+'</th><th>A · '+a+'</th><th>B · '+b+'</th></tr></thead><tbody>'+
 r.x.map((v,j)=>'<tr><th scope="row">'+String(j+1).padStart(2,'0')+'</th>'+bar(v,'#50699a')+bar(r.z[j],'#098577')+'</tr>').join('')+
 '</tbody><tfoot><tr><th>Σ</th><td>'+fmt(r.first)+'</td><td>'+fmt(r.second)+'</td></tr></tfoot></table></div>'
 out.textContent=s+'% · '+t('Yo‘qotish|Йўқотиш|Потери|Loss')+' '+fmt(r.loss)+' · '+t('Qoladi|Қолади|Остаток|Remaining')+' '+fmt(r.left)+' '+t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
}
document.addEventListener('input',e=>{if(e.target.closest('#rwCompare'))paintComparison()})

// Only use consecutive, like-for-like publications. Groups can overlap countries.
function corridorChanges(current,previous,kind,year,monthly){
 const shares=kind==='q1_pct'
 const length=kind==='annual'?12:kind==='half'?6:0
 function total(y){
  const start=(y-2019)*12
  if(!length||start<0||start+length>monthly.length)return null
  const values=monthly.slice(start,start+length)
  if(!Array.from(values).every(v=>Number.isFinite(v)&&v>=0))return null
  return values.reduce((a,b)=>a+b,0)||null
 }
 const base=total(year-1),end=total(year)
 const rows=Object.keys(current).filter(code=>!['Other','EU','Europe'].includes(code)&&
  Number.isFinite(current[code])&&Number.isFinite(previous[code])).map(code=>{
   const a=previous[code],b=current[code],delta=b-a
   return {code,a,b,delta,shareChange:shares?delta:base&&end?100*(b/end-a/base):null}
 }).sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta))
 const residual=base&&end?end-base-rows.reduce((n,r)=>n+r.delta,0):null
 return {rows,residual,shares}
}

function paintCorridors(current,previous,kind,year){
 const el=document.getElementById('corridorChanges')
 if(!el)return
 const {rows,residual,shares}=corridorChanges(current,previous,kind,year,m)
 const label=t('Bir xil davrlar taqqoslanishi|Бир хил даврлар таққосланиши|Сопоставимые периоды|Matched periods')
 const unit=shares?'%':t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
 const pp=t('foiz bandi|фоиз банди|п.п.|pp')
 const title=label+' · '+geoPeriodLabel()+' · '+(year-1)+' → '+year
 if(!rows.length){
  el.textContent=title+' — '+t('Taqqoslash uchun ma’lumot yetarli emas|Таққослаш учун маълумот етарли эмас|Недостаточно сопоставимых данных|No matching country observations')
  return
 }
 const showShare=residual!==null
 const scale=Math.max(1,...rows.map(r=>Math.abs(r.delta)))
 const headers=[t('Mamlakat|Мамлакат|Страна|Country'),year-1,year,t('Farq|Фарқ|Изменение|Change')+(shares?' ('+pp+')':'')]
 if(showShare)headers.push(t('Ulush farqi|Улуш фарқи|Изменение доли|Share change')+' ('+pp+')')
 const signedValue=n=>signed(Math.round(n*1e8)/1e8)
 const body=rows.map(r=>'<tr><th scope="row">'+country(r.code)+'</th><td>'+fmt(r.a)+'</td><td>'+fmt(r.b)+'</td><td>'+signedValue(r.delta)+
 '<div aria-hidden="true" style="height:4px;border-radius:2px;background:'+(r.delta<0?'#ad4839':'#087a79')+';width:'+100*Math.abs(r.delta)/scale+'%"></div></td>'+
 (showShare?'<td>'+signedValue(r.shareChange)+'</td>':'')+'</tr>').join('')
 const note=t('Faqat ikkala davrda ham ko‘rsatilgan mamlakatlar. Guruhlar kiritilmagan.|Фақат иккала даврда ҳам кўрсатилган мамлакатлар. Гуруҳлар киритилмаган.|Только страны с данными за оба периода. Группы исключены.|Only countries reported in both periods. Groups excluded.')
 const rest=showShare?'<p>'+t('Boshqa o‘zgarishlar va yaxlitlash|Бошқа ўзгаришлар ва яхлитлаш|Остальные изменения и округление|Remaining change including rounding')+' · '+signedValue(residual)+' '+unit+'</p><p class="fine">'+t('Ulushlar oylik tushumlar yig‘indisiga nisbatan hisoblangan.|Улушлар ойлик тушумлар йиғиндисига нисбатан ҳисобланган.|Доли рассчитаны от суммы ежемесячных поступлений.|Shares use the sum of national monthly inflows.')+'</p>':''
 el.innerHTML='<h3>'+title+'</h3><p class="fine">'+note+'</p><div tabindex="0" role="region" aria-label="'+label+'" style="overflow:auto"><table style="width:100%;min-width:460px"><caption>'+unit+'</caption><thead><tr>'+headers.map(v=>'<th scope="col">'+v+'</th>').join('')+'</tr></thead><tbody>'+body+'</tbody></table></div>'+rest
}

// Annual WDI ratios only. Never apply a CBU monthly total to WDI denominators.
function exposureRows(indicators,year,shock){
 if(!Number.isInteger(shock)||shock<0||shock>50)return []
 return ['remit_gdp','remit_goods_exports','remit_reserves','remit_per_capita'].flatMap(id=>{
  const series=indicators.find(x=>x.id===id)?.series
  const value=series?.[year]
  if(!Number.isFinite(value)||value<0)return []
  const loss=value*shock/100
  return [{id,value,loss,after:value-loss}]
 })
}
function mountExposure(){
 const panel=document.getElementById('macroContext')
 if(!panel||panel.querySelector('[data-exposure]'))return
 const indicators=d.macro.indicators
 const years=Array.from(new Set(indicators.flatMap(x=>Object.keys(x.series||{}))))
  .filter(y=>/^\d{4}$/.test(y)&&exposureRows(indicators,y,0).length).sort().reverse()
 if(!years.length)return
 const section=document.createElement('div')
 section.dataset.exposure=''
 section.innerHTML='<h3>'+t('Pul o‘tkazmalari kamayishi ssenariysi|Пул ўтказмалари камайиши сценарийси|Сценарий снижения переводов|Remittance decline scenario')+'</h3>'+
 '<div style="display:flex;gap:1rem;flex-wrap:wrap;align-items:center"><label>WDI · '+t('Yil|Йил|Год|Year')+
 ' <select>'+options(years,years[0])+'</select></label><label>'+t('Kamayish|Камайиш|Снижение|Decline')+
 ' <input type="range" min="0" max="50" value="10"> <output></output></label></div>'+
 '<p class="fine">'+t('Faqat tushum o‘zgaradi. YaIM, tovar eksporti, zaxiralar va aholi soni o‘zgarmaydi. Bu YaIM prognozi emas.|Фақат тушум ўзгаради. ЯИМ, товар экспорти, захиралар ва аҳоли сони ўзгармайди. Бу ЯИМ прогнози эмас.|Меняются только поступления. ВВП, товарный экспорт, резервы и население фиксированы. Это не прогноз ВВП.|Only annual inflows change. GDP, goods exports, reserve stocks and population stay fixed. The results do not predict GDP losses.')+
 '</p><div class="tablewrap" style="overflow-x:auto;max-width:100%" tabindex="0" data-values></div>'
 panel.querySelector('summary').after(section)
 const year=section.querySelector('select'),slider=section.querySelector('input')
 const labels={
  remit_gdp:t('YaIMga nisbatan|ЯИМга нисбатан|К ВВП|Relative to GDP'),
  remit_goods_exports:t('Tovar eksportiga nisbatan|Товар экспортига нисбатан|К экспорту товаров|Relative to goods exports'),
  remit_reserves:t('Zaxiralarga nisbatan|Захираларга нисбатан|К резервам|Relative to reserves'),
  remit_per_capita:t('Aholi jon boshiga|Аҳоли жон бошига|На жителя|Per resident')
 }
 const format=new Intl.NumberFormat(['uz-Latn','uz-Cyrl','ru','en'][lang.selectedIndex],{maximumFractionDigits:2})
 function update(){
  const shock=Number(slider.value)
  section.querySelector('output').textContent=shock+'%'
  const heads=[t('Tushum|Тушум|Поступления|Inflows'),year.value,t('Kamayish|Камайиш|Снижение|Reduction'),t('Ssenariy|Сценарий|Сценарий|Scenario')]
  section.querySelector('[data-values]').innerHTML='<table><thead><tr>'+heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+
   exposureRows(indicators,year.value,shock).map(r=>{
    const cash=r.id==='remit_per_capita',unit=cash?' USD':'%',diff=cash?unit:t(' foiz bandi| фоиз банди| п.п.| pp')
    return '<tr><th scope="row">'+labels[r.id]+'</th><td>'+format.format(r.value)+unit+'</td><td>'+format.format(r.loss)+diff+'</td><td><b>'+format.format(r.after)+unit+'</b></td></tr>'
   }).join('')+'</tbody></table>'
 }
 year.onchange=slider.oninput=update
 update()
}

// A run starts below the same calendar month one year earlier.
// Missing pairs interrupt the run and cannot confirm recovery.
function inflowEpisodes(values){
 const runs=[]
 let active=null
 for(let k=12;k<values.length;k++){
  const a=values[k-12],b=values[k]
  if(!Number.isFinite(a)||a<=0||!Number.isFinite(b)||b<0){
   if(active)active.gap=true
   active=null
   continue
  }
  const point={k,a,b,rate:100*(b/a-1)}
  if(b<a){
   if(!active){
    active={start:k,low:point,points:[],gap:false}
    runs.push(active)
   }
   if(point.rate<active.low.rate)active.low=point
   active.points.push(point)
  }else if(active){
   active.recovery=point
   active=null
  }
 }
 return runs.reverse()
}
function mountEpisodes(){
 const host=document.getElementById('rwCompare')
 if(!host||document.getElementById('rwEpisodes'))return
 const runs=inflowEpisodes(m)
 if(!runs.length)return
 const box=document.createElement('details')
 box.id='rwEpisodes'
 box.className='interactive extra'
 const heading=t('Tushumning pasayishi va tiklanishi|Тушумнинг пасайиши ва тикланиши|Спады и восстановление поступлений|Inflow declines and recovery')
 box.innerHTML='<summary>'+heading+'</summary><p class="fine">'+
 t('Har oy o‘tgan yilning shu oyi bilan solishtiriladi. Tiklanish — tushum shu darajaga yetgan yoki undan oshgan birinchi oy.|Ҳар ой ўтган йилнинг шу ойи билан солиштирилади. Тикланиш — тушум шу даражага етган ёки ундан ошган биринчи ой.|Сравнение с тем же месяцем прошлого года. Восстановление — первый месяц, когда поступления достигли или превысили этот уровень.|Each month is compared with the same month a year earlier. Recovery is the first month back at or above that benchmark.')+
 '</p><label>'+t('Pasayish boshi|Пасайиш боши|Начало спада|Decline started')+' <select>'+
 runs.map(r=>'<option>'+monthID(r.start)+'</option>').join('')+'</select></label><div aria-live="polite"></div>'
 host.after(box)
 const picker=box.querySelector('select')
 function render(){
  const r=runs[picker.selectedIndex],points=r.points.concat(r.recovery||[])
  const scale=Math.max(...points.map(p=>Math.abs(p.rate)))
  const status=r.recovery?monthID(r.recovery.k):r.gap?t('Ma’lumot yetishmaydi|Маълумот етишмайди|Пропуск данных|Data gap'):t('Hali kuzatilmadi|Ҳали кузатилмади|Пока не наблюдалось|Not yet observed')
  const heads=[t('Oy|Ой|Месяц|Month'),t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),t('Tushum|Тушум|Поступления|Inflows'),'YoY %']
  box.querySelector('div').innerHTML='<p>'+t('Pasayish oylari|Пасайиш ойлари|Месяцев спада|Months below benchmark')+' <b>'+r.points.length+'</b> · '+
   t('Eng katta pasayish|Энг катта пасайиш|Максимальный спад|Deepest decline')+' <b>'+monthID(r.low.k)+' ('+percent(r.low.rate)+')</b> · '+
   t('Tiklanish|Тикланиш|Восстановление|Recovery')+' <b>'+status+'</b></p><div class="tablewrap"><table style="width:100%"><caption>CBU · '+t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')+'</caption><thead><tr>'+
   heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+points.map(p=>{
    const w=50*Math.abs(p.rate)/scale
    return '<tr><th scope="row">'+monthID(p.k)+'</th><td>'+fmt(p.a)+'</td><td>'+fmt(p.b)+'</td><td>'+percent(p.rate)+'<div aria-hidden="true" style="background:linear-gradient(90deg,transparent 49.5%,#888 49.5% 50.5%,transparent 50.5%)"><div style="height:7px;margin-left:'+(p.rate<0?50-w:50)+'%;width:'+w+'%;background:'+(p.rate<0?'#af4137':'#087a79')+'"></div></div></td></tr>'
   }).join('')+'</tbody></table></div>'
 }
 picker.onchange=render
 render()
}

// National Statistics Committee, population income releases, regional tables.
// Columns: FY 2024, FY 2025, Q1 2026. Each denominator is that region's total income.
function mountRegionalIncome(){
 const parent=document.getElementById('regions')
 if(!parent||document.getElementById('regionalIncome'))return
 const {rows,periods,nationalShares,sources,codes,palette,limits}=regionalInputs()
 const csv=['region_en,period,remittances_share_of_total_income_pct,national_share_pct,source_url',
  ...rows.flatMap(row=>periods.map((period,i)=>[row[0].split('|')[3],period,row[i+1],nationalShares[i],sources[i]].join(',')))].join('\r\n')
 const section=document.createElement('section')
 section.id='regionalIncome'
 section.innerHTML='<h3>'+t('Hududlar aholisining jami daromadida xorijdan pul o‘tkazmalari ulushi|Ҳудудлар аҳолисининг жами даромадида хориждан пул ўтказмалари улуши|Доля переводов из-за рубежа в совокупном доходе населения регионов|Remittances from abroad as a share of regional household income')+'</h3>'+
 '<label>'+t('Davr|Давр|Период|Period')+' <select><option>2024 · 01–12</option><option>2025 · 01–12</option><option>2026 · 01–03</option><option selected>2026 · 01–09</option></select></label> · <a download="regional-income-shares.csv" href="data:text/csv;charset=utf-8,'+encodeURIComponent(csv)+'">CSV ↓</a>'+
 '<p class="fine">'+t('Dastlabki ma’lumotlar. Yillik va choraklik ulushlarni bevosita solishtirmang.|Дастлабки маълумотлар. Йиллик ва чораклик улушларни бевосита солиштирманг.|Предварительные данные. Годовые и квартальные доли напрямую не сопоставимы.|Preliminary figures. Annual and quarterly shares are not directly comparable.')+'</p><div aria-live="polite"></div>'
 parent.append(section)
 const region=document.getElementById('receiptRegion')||{value:'SA',onchange(){}}
 const picker=section.querySelector('select')
 const scenario=document.createElement('details')
 scenario.innerHTML='<summary>'+t('Pul o‘tkazmalari kamaysa, aholi daromadi qanday o‘zgaradi?|Пул ўтказмалари камайса, аҳоли даромади қандай ўзгаради?|Как снижение переводов повлияет на доходы населения?|How would lower remittances affect regional income?')+'</summary>'+
 receiptBadge('remitwatch_calculation')+'<p class="fine">'+t('Bu shartli hisob-kitob: agar pul o‘tkazmalari tanlangan foizga kamaysa va boshqa daromadlar o‘zgarmasa, hududning jami daromadi qancha kamayadi? Hisob: daromad yo‘qotishi (%) = pul o‘tkazmalarining daromaddagi ulushi (%) × kamayish (%). Masalan, ulush 20% va kamayish 10% bo‘lsa, jami daromad 2% ga kamayadi.|Бу шартли ҳисоб-китоб: агар пул ўтказмалари танланган фоизга камайса ва бошқа даромадлар ўзгармаса, ҳудуднинг жами даромади қанча камаяди? Ҳисоб: даромад йўқотиши (%) = пул ўтказмаларининг даромаддаги улуши (%) × камайиш (%). Масалан, улуш 20% ва камайиш 10% бўлса, жами даромад 2% га камаяди.|Это условный расчёт: если переводы сократятся на выбранный процент, а прочие доходы не изменятся, насколько упадёт совокупный доход региона? Формула: потеря дохода (%) = доля переводов в доходе (%) × сокращение (%). Например, при доле 20% и сокращении 10% совокупный доход снизится на 2%.|A conditional calculation: if remittances fall by the chosen percentage and other income is unchanged, how much does the region total income fall? Formula: income loss (%) = remittance share of income (%) × decline (%). For example, a 20% share and a 10% decline mean total income falls by 2%.')+'</p>'+
 '<label>'+t('Pul o‘tkazmalarining kamayishi|Пул ўтказмаларининг камайиши|Снижение переводов|Remittance decline')+' <input type="range" min="0" max="50" step="1" value="10"> <output></output></label><details data-peers style="margin:16px 0"></details><div data-comparison></div><div data-impact></div>'
 section.append(scenario)
 const slider=scenario.querySelector('input')
 // Keep the map independent of the animated header and its CSS selectors.
 const shapes=Array.from(document.querySelectorAll('.brand .region-shapes path'))
 const heat=document.createElement('figure')
 let paintMap=()=>{}
 if(shapes.length===14&&codes.every(code=>shapes.some(p=>p.dataset.region==='UZ-'+code))){
  const title=t('Jami daromadning kamayishi|Жами даромаднинг камайиши|Снижение совокупного дохода|Loss of total income')
  heat.style.cssText='margin:16px auto;max-width:680px'
  heat.innerHTML='<figcaption><b>'+title+'</b></figcaption><svg viewBox="0 0 320 216.9" role="group" aria-label="'+title+'" style="display:block;width:100%;background:#f7fafc;border-radius:12px">'+
   shapes.map(p=>'<path data-area="'+p.dataset.region.slice(3)+'" d="'+p.getAttribute('d')+'" fill-rule="evenodd" stroke-linejoin="round" role="button" tabindex="0" style="cursor:pointer"/>').join('')+
   '</svg><div style="display:flex;gap:10px;flex-wrap:wrap;margin:8px 0">'+limits.map((v,j)=>'<span><i style="display:inline-block;background:'+palette[j]+';width:14px;height:12px"></i> '+(j===5?'≥10':v+'–<'+limits[j+1])+'%</span>').join('')+'</div>'+
   '<label>'+t('Hudud|Ҳудуд|Регион|Region')+' <select>'+rows.map((r,j)=>'<option value="'+codes[j]+'">'+t(r[0])+'</option>').join('')+'</select></label><p aria-live="polite"></p>'+
''
  scenario.querySelector('[data-impact]').before(heat)
  const menu=heat.querySelector('select'),paths=heat.querySelectorAll('path')
  let redraw=()=>{}
  for(const path of paths){
   const choose=()=>{menu.value=path.dataset.area;redraw()}
   path.onclick=choose
   path.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose()}}
  }
  menu.onchange=()=>redraw()
  paintMap=(i,loss,show)=>{
   redraw=()=>{
    for(const path of paths){
     const code=path.dataset.area,r=rows[codes.indexOf(code)],v=loss(r[i+1]),active=menu.value===code
     path.setAttribute('fill',palette[limits.filter(n=>v>=n).length-1])
     path.setAttribute('stroke',active?'#c34622':'#8195a4')
     path.setAttribute('stroke-width',active?'1.7':'0.45')
     path.setAttribute('aria-pressed',String(active))
     path.setAttribute('aria-label',t(r[0])+' '+show(v))
    }
    const row=rows[codes.indexOf(menu.value)]
    heat.querySelector('p').textContent=periods[i]+' · '+t(row[0])+' '+show(loss(row[i+1]))+' · '+t('O‘zbekiston|Ўзбекистон|Узбекистан|Uzbekistan')+' '+show(loss(nationalShares[i]))+
     ' — '+t('Yillik taqqoslash|Йиллик таққослаш|Сравнение за год|Full years')+' · 2024 '+show(loss(row[1]))+' → 2025 '+show(loss(row[2]))
   }
   redraw()
  }
 }
 const chosen=new Set(['FA','TK'])
 const peerBox=scenario.querySelector('[data-peers]')
 peerBox.innerHTML='<summary>'+t('Hududlarni taqqoslash|Ҳудудларни таққослаш|Сравнение регионов|Compare regions')+'</summary><fieldset style="min-width:0;border:1px solid #ccd7df"><legend>'+t('Hududlarni taqqoslash|Ҳудудларни таққослаш|Сравнение регионов|Compare regions')+'</legend>'+
 '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,185px),1fr));gap:6px">'+
 rows.map((r,j)=>'<label style="display:flex;align-items:center;gap:6px;min-height:32px"><input type="checkbox" style="width:auto" value="'+codes[j]+'" '+(chosen.has(codes[j])?'checked':'')+'>'+t(r[0])+'</label>').join('')+'</div></fieldset>'
 peerBox.onchange=({target})=>{
  if(!codes.includes(target.value))return
  if(target.checked)chosen.add(target.value)
  else chosen.delete(target.value)
  updateScenario()
 }
 function comparePeers(shock,loss,show){
  const peers=rows.filter((_,j)=>chosen.has(codes[j]))
  const result=scenario.querySelector('[data-comparison]')
  if(!peers.length){
   result.textContent=t('Hududlarni tanlang.|Ҳудудларни танланг.|Выберите регионы.|Select regions to compare.')
   return
  }
  const group=[['O‘zbekiston|Ўзбекистон|Узбекистан|Uzbekistan',...nationalShares],...peers]
  const share=t('Pul o‘tkazmalarining jami daromaddagi ulushi|Пул ўтказмаларининг жами даромаддаги улуши|Доля переводов в совокупном доходе|Remittance share of total income')
  const impact=t('Jami daromadning kamayishi|Жами даромаднинг камайиши|Снижение совокупного дохода|Total income loss')
  const heading=t('Hudud|Ҳудуд|Регион|Region')
  const table=(indices,label)=>'<div class="tablewrap" style="overflow-x:auto;max-width:100%" tabindex="0" role="region" aria-label="'+label+'"><table style="table-layout:fixed;min-width:'+(indices.length===2?680:440)+'px;white-space:normal;overflow-wrap:anywhere"><caption>'+label+'</caption><thead><tr><th scope="col">'+heading+'</th>'+
   indices.map(i=>'<th scope="col">'+periods[i]+'<br>'+share+'</th><th scope="col">'+periods[i]+'<br>'+impact+'</th>').join('')+'</tr></thead><tbody>'+
   group.map(r=>'<tr><th scope="row">'+t(r[0])+'</th>'+indices.map(i=>{
    const v=r[i+1]
    return [v,loss(v)].map((x,j)=>'<td>'+show(x)+'<div aria-hidden="true" style="height:5px;background:'+(j?'#ac4a38':'#14778a')+';width:'+x*(j?5:2.5)+'%"></div></td>').join('')
   }).join('')+'</tr>').join('')+'</tbody></table></div>'
  const csv=['region_en,period,share_pct,remittance_decline_pct,income_loss_pct,source_url,share_source,loss_source_class',...group.flatMap(r=>periods.map((p,i)=>[r[0].split('|')[3],p,r[i+1],shock,loss(r[i+1]),sources[i],'stat.uz','remitwatch_calculation'].join(',')))].join('\r\n')
  const i=picker.selectedIndex
  result.innerHTML='<p>'+share+' · 0–40% &nbsp; '+impact+' · 0–20%</p>'+
   table([i],periods[i])+
   '<p><a download="regional-comparison-'+shock+'.csv" href="data:text/csv;charset=utf-8,'+encodeURIComponent(csv)+'">'+t('Taqqoslash|Таққослаш|Сравнение|Comparison')+' · CSV ↓</a></p>'
 }
 function updateScenario(){
  const shock=Number(slider.value),i=picker.selectedIndex,k=i+1
  const loss=share=>Math.round(share*10*shock)/1000
  const show=v=>v.toFixed(3).replace(/0+$/,'').replace(/\.$/,'').replace('.',t(',|,|,|.'))+'%'
  comparePeers(shock,loss,show)
  paintMap(i,loss,show)
  const benchmark=loss(nationalShares[i])
  const selected=[...rows].sort((a,b)=>b[k]-a[k])
  const csv=['period,region_en,baseline_remittance_share_pct,assumed_remittance_decline_pct,total_income_loss_pct,national_income_loss_pct,source_url,share_source,loss_source_class',
   ...selected.map(r=>[periods[i],r[0].split('|')[3],r[k],shock,loss(r[k]),benchmark,sources[i],'stat.uz','remitwatch_calculation'].join(','))].join('\r\n')
  scenario.querySelector('output').textContent=shock+'%'
  scenario.querySelector('[data-impact]').innerHTML='<p>'+periods[i]+' · '+t('Respublika bo‘yicha jami daromadning kamayishi|Республика бўйича жами даромаднинг камайиши|Снижение доходов по стране|National income loss')+' <b>'+show(benchmark)+'</b> · <a download="regional-scenario-'+periods[i]+'-'+shock+'.csv" href="data:text/csv;charset=utf-8,'+encodeURIComponent(csv)+'">CSV ↓</a></p>'
 }
 slider.oninput=updateScenario
 function render(){
  updateScenario()
  const i=picker.selectedIndex,k=i+1,national=nationalShares[i]
  const delta=(x,y)=>{const v=Math.round((x-y)*10)/10;return (v>0?'+':'')+fmt(v)}
  const changes=i===1?'<p>'+t('2024-yilga nisbatan, foiz bandi|2024 йилга нисбатан, фоиз банди|Изменение к 2024 году, п.п.|Change from 2024, percentage points')+' · '+t('Respublika|Республика|По стране|National')+' '+delta(national,nationalShares[0])+'</p>':''
  const pct=v=>fmt(v)+'%'
  const box=section.querySelector('div')
  const amountFor=code=>{const rec=(d.regional_receipts||[]).filter(x=>x.region===code&&x.origin==='ALL'&&x.period===periods[i]).sort((a,b)=>b.published.localeCompare(a.published))[0];return rec?rec.usd_million:null}
  const periodCsv=['region_en,period,remittances_share_of_total_income_pct,amount_usd_million,source_url',
   ...rows.map((r,j)=>[r[0].split('|')[3],periods[i],r[k],amountFor(codes[j])??'',sources[i]].join(','))].join('\r\n')
  const head='<p><strong>'+t('O‘zbekiston|Ўзбекистон|Узбекистан|Uzbekistan')+' · '+pct(national)+'</strong> · <a target="_blank" rel="noopener" href="'+sources[i]+'">'+t('Manba|Манба|Источник|Source')+' ↗</a> · <a download="regions-'+periods[i]+'.csv" href="data:text/csv;charset=utf-8,'+encodeURIComponent(periodCsv)+'">'+periods[i]+' CSV ↓</a></p>'+changes
  // Clickable choropleth instead of a ranked table: colour = share of household
  // income, click (or keyboard) selects the region everywhere on the page.
  if(shapes.length===14&&codes.every(code=>shapes.some(p=>p.dataset.region==='UZ-'+code))){
   const bins=[0,5,10,15,20,25,30],colors=['#eef4f4','#d7e8e6','#b3d4d1','#7fb5b2','#4b918f','#24706f','#0d4f52']
   const title=t('Hududlar xaritasi — ulush bo‘yicha|Ҳудудлар харитаси — улуш бўйича|Карта регионов по доле|Regional map by share')
   box.innerHTML=head+'<figure style="margin:12px auto;max-width:680px"><figcaption><b>'+title+'</b> · '+periods[i]+'</figcaption>'+
    '<svg viewBox="0 0 320 216.9" role="group" aria-label="'+title+'" style="display:block;width:100%;background:#f7fafc;border-radius:12px">'+
    shapes.map(p=>'<path data-area="'+p.dataset.region.slice(3)+'" d="'+p.getAttribute('d')+'" fill-rule="evenodd" stroke-linejoin="round" role="button" tabindex="0" style="cursor:pointer"/>').join('')+'</svg>'+
    '<div style="display:flex;gap:10px;flex-wrap:wrap;margin:8px 0">'+bins.map((v,j)=>'<span><i style="display:inline-block;background:'+colors[j]+';width:14px;height:12px"></i> '+(j===bins.length-1?'≥'+v:v+'–<'+bins[j+1])+'%</span>').join('')+'</div>'+
    '<p aria-live="polite"></p><small>'+
    t('Hududni tanlash uchun xaritani bosing|Ҳудудни танлаш учун харитани босинг|Нажмите на регион на карте|Click a region on the map')+'</small></figure>'
   const detail=box.querySelector('p[aria-live]'),paths=box.querySelectorAll('path')
   const paint=()=>{
    const active=region.value
    for(const path of paths){
     const code=path.dataset.area,row=rows[codes.indexOf(code)],v=row[k]
     path.setAttribute('fill',colors[bins.filter(n=>v>=n).length-1])
     path.setAttribute('stroke',code===active?'#c34622':'#8195a4')
     path.setAttribute('stroke-width',code===active?'1.7':'0.45')
     path.setAttribute('aria-pressed',String(code===active))
     path.setAttribute('aria-label',t(row[0])+' · '+pct(v))
    }
    const row=rows[codes.indexOf(active)]
    const amt=amountFor(active)
    if(row)detail.innerHTML='<strong>'+t(row[0])+' · '+pct(row[k])+'</strong>'+(amt!=null?' · <strong>'+fmt(amt)+' '+t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|million USD')+'</strong>':' · '+t('summa e’lon qilinmagan|сумма эълон қилинмаган|сумма не опубликована|amount not published'))+' · '+t('Respublika|Республика|По стране|National')+' '+pct(national)+
     (i===1?' · '+t('2024-yilga nisbatan|2024 йилга нисбатан|к 2024 году|vs 2024')+' '+delta(row[2],row[1])+' '+t('f.b.|ф.б.|п.п.|pp'):'')
   }
   for(const path of paths){
    const choose=()=>{region.value=path.dataset.area;region.onchange();paint()}
    path.onclick=choose
    path.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose()}}
   }
   region._mapPaint=paint
   if(!region._mapWired){region._mapWired=true;const prev=region.onchange;region.onchange=()=>{prev();region._mapPaint&&region._mapPaint()}}
   paint()
   return
  }
  box.innerHTML=head+
   [...rows].sort((a,b)=>b[k]-a[k]).map(row=>'<div style="display:grid;grid-template-columns:minmax(0,1fr) 1fr 4em;align-items:center;gap:8px;padding:5px 0"><span style="overflow-wrap:anywhere">'+t(row[0])+'</span><div aria-hidden="true" style="background:#e2e8ef;position:relative;height:9px"><div style="height:100%;width:'+row[k]*2.5+'%;background:#087a79"></div><i style="position:absolute;left:'+national*2.5+'%;top:-3px;height:15px;border-left:2px solid #172c54"></i></div><strong style="text-align:right">'+pct(row[k])+'</strong>'+(i===1?'<span style="grid-column:3;text-align:right;font-size:0.85em">'+delta(row[2],row[1])+'</span>':'')+'</div>').join('')+
   '<p class="fine">0–40% · '+t('Chiziq — respublika ko‘rsatkichi|Чизиқ — республика кўрсаткичи|Черта — показатель по стране|Vertical line shows the national share')+'</p>'
 }
 picker.onchange=render
 render()
}

// A retrospective test on the current data vintage. Never score an unseen target.
function validationStats(values,forecast,signals,period){
 const horizons=[],warnings=[]
 const end=period(values.length-1)
 if(forecast?.last_actual===end){
  const start=values.findIndex((_,i)=>period(i)===forecast.first_origin)
  for(const h of [1,3,6,12]){
   const e=forecast.evaluation?.combined?.[h]
   if(start<0||!e||values.length-start-h!==e.origins||!Number.isFinite(e.mae_usd_million))continue
   const errors=values.slice(start+h).map((v,i)=>Math.abs(v-values[start+h+i-12]))
   if(!errors.length||!errors.every(Number.isFinite))continue
   horizons.push({h,n:e.origins,model:e.mae_usd_million,naive:Math.round(errors.reduce((a,b)=>a+b,0)/errors.length),coverage:e.coverage80,tests:e.coverage_tests})
  }
 }
 for(const id of ['abrupt_decline','persistent_decline']){
  const series=signals?.indicators?.find(x=>x.id===id)?.monthly
  if(!series?.[end])continue
  let n=0,hits=0,falseAlarms=0,misses=0
  for(let i=14;i+1<values.length;i++){
   const status=series[period(i)]?.[1],target=values[i+1],prior=values[i-11]
   if(!['normal','watch','alert'].includes(status)||!Number.isFinite(target)||!Number.isFinite(prior)||prior<=0)continue
   n++
   if(status!=='normal'){if(target<prior)hits++;else falseAlarms++}
   else if(target<prior)misses++
  }
  if(n)warnings.push({id,n,hits,falseAlarms,misses})
 }
 return {horizons,warnings}
}
function mountValidation(){
 const host=document.getElementById('rwCompare')
 if(!host||document.getElementById('rwValidation'))return
 const {horizons,warnings}=validationStats(m,d.forecast,d.early_warning,monthID)
 if(!horizons.length&&!warnings.length)return
 const box=document.createElement('details')
 box.id='rwValidation'
 box.className='interactive extra'
 const table=(heads,rows)=>'<div class="tablewrap"><table><thead><tr>'+heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([name,...r])=>'<tr><th scope="row">'+name+'</th>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 box.innerHTML='<summary>'+t('Prognoz va signallarni tekshirish|Прогноз ва сигналларни текшириш|Проверка прогнозов и сигналов|Forecast and warning performance')+' · '+monthID(m.length-1)+'</summary>'
 if(horizons.length)box.innerHTML+='<p>'+t('O‘rtacha mutlaq xato, mln AQSH dollari. Pastroq qiymat yaxshiroq.|Ўртача мутлақ хато, млн АҚШ доллари. Пастроқ қиймат яхшироқ.|Средняя абсолютная ошибка, млн долл. США. Чем меньше, тем лучше.|Mean absolute error, USD million. Lower is better.')+' · '+d.forecast.first_origin+' → '+monthID(m.length-1)+'</p>'+
 table([t('Oy oldin|Ой олдин|Месяцев вперёд|Months ahead'),'N',t('Model|Модель|Модель|Model'),t('O‘tgan yilgi oy|Ўтган йилги ой|Тот же месяц год назад|Same month last year'),t('80% qamrov (N)|80% қамров (N)|Покрытие 80% (N)|80% interval coverage (N)')],horizons.map(r=>[r.h,r.n,fmt(r.model),fmt(r.naive),Number.isFinite(r.coverage)?fmt(100*r.coverage)+'% ('+r.tests+')':'—']))
 if(warnings.length)box.innerHTML+='<p>'+t('Kuzatuv yoki ogohlantirishdan keyingi oyda tushum bir yil avvalgidan past bo‘ldimi?|Кузатув ёки огоҳлантиришдан кейинги ойда тушум бир йил аввалгидан паст бўлдими?|Были ли поступления в месяце после сигнала наблюдения или тревоги ниже, чем годом ранее?|After a Watch or Alert, were next month’s inflows lower than a year earlier?')+'</p>'+
 table([t('Signal|Сигнал|Сигнал|Signal'),'N',t('To‘g‘ri|Тўғри|Попадания|Hits'),t('Yolg‘on signal|Ёлғон сигнал|Ложные сигналы|False alarms'),t('Aniqlanmagan|Аниқланмаган|Пропуски|Misses')],warnings.map(r=>[r.id==='abrupt_decline'?t('Keskin pasayish|Кескин пасайиш|Резкий спад|Abrupt decline'):t('Davomli pasayish|Давомли пасайиш|Затяжной спад|Persistent decline'),r.n,r.hits,r.falseAlarms,r.misses]))
 box.innerHTML+='<p class="fine">'+t('Joriy ma’lumotlar asosidagi retrospektiv sinov. Har bir oy alohida hisoblanadi.|Жорий маълумотлар асосидаги ретроспектив синов. Ҳар бир ой алоҳида ҳисобланади.|Ретроспективная оценка по текущим данным. Каждый месяц учитывается отдельно.|Retrospective test using current data. Each month counts separately, including ongoing declines.')+'</p>'
 host.after(box)
}

function regionalInputs(){
 const rows=[
 ['Farg‘ona|Фарғона|Ферганская|Fergana',25.6,32.5,24,24.6],
 ['Xorazm|Хоразм|Хорезмская|Khorezm',22.8,31.1,20.2,26.9],
 ['Andijon|Андижон|Андижанская|Andijan',27.6,30,31.2,27.2],
 ['Samarqand|Самарқанд|Самаркандская|Samarkand',22.1,28.8,25.9,24.8],
 ['Surxondaryo|Сурхондарё|Сурхандарьинская|Surkhandarya',20.5,26.7,21.2,20.8],
 ['Buxoro|Бухоро|Бухарская|Bukhara',17,24.5,18.5,22.0],
 ['Qashqadaryo|Қашқадарё|Кашкадарьинская|Kashkadarya',17.8,24.5,20.1,20.2],
 ['Namangan|Наманган|Наманганская|Namangan',17.4,22.8,18.1,19.7],
 ['Qoraqalpog‘iston|Қорақалпоғистон|Каракалпакстан|Karakalpakstan',13.7,18.3,15.8,15.6],
 ['Toshkent shahri|Тошкент шаҳри|г. Ташкент|Tashkent city',12.8,13.8,13,13.1],
 ['Sirdaryo|Сирдарё|Сырдарьинская|Syrdarya',9.2,13.1,11.6,11.9],
 ['Jizzax|Жиззах|Джизакская|Jizzakh',7.5,9.7,8.5,7.5],
 ['Toshkent viloyati|Тошкент вилояти|Ташкентская область|Tashkent region',4.1,6.2,5.5,4.7],
 ['Navoiy|Навоий|Навоийская|Navoi',3.2,5.3,4.5,4.6]]
 const sources=[...['yanvar-dekabr-rus_p51499','news/sovokupnye-dokhody-naseleniya_rus--24_01_2025_p73483','news/sovokupnye-dokhody-naseleniya_rus_p35495'].map(x=>'https://stat.uz/img/'+x+'.pdf'),'https://www.uzdaily.uz/en/uzbekistans-real-household-incomes-rise-81-in-2026/']
 const nationalShares=[16.5,21,17.5,17.8]
 const periods=['2024-FY','2025-FY','2026-Q1','2026-Q3']
 const codes='FA XO AN SA SU BU QA NG QR TK SI JI TO NW'.split(' ')
  const palette=['#e5edf3','#bddfea','#77bbce','#36899f','#14566e','#092e4a']
  const limits=[0,1,2,4,6,10]
 return {rows,periods,nationalShares,sources,codes,palette,limits}
}

function regionalBrief({sheet,title,tab,wrap,period,ytd,prior}){
 const {rows,periods,nationalShares,sources,codes,palette,limits}=regionalInputs()
 const shock=10,loss=v=>v*shock/100
 const pct=v=>v.toFixed(2).replace('.',t(',|,|,|.'))+'%'
 const region=t('Hudud|Ҳудуд|Регион|Region')
 const decline=t('Daromad kamayishi|Даромад камайиши|Потеря дохода|Income loss')
 const shapes=Array.from(document.querySelectorAll('.brand .region-shapes path'))
 const paths=shapes.map(p=>{
  const row=rows[codes.indexOf(p.dataset.region.slice(3))]
  if(!row)return ''
  const v=loss(row[2])
  return '<path fill="'+palette[limits.filter(n=>v>=n).length-1]+'" stroke="#71879b" stroke-width=".55" fill-rule="evenodd" d="'+p.getAttribute('d')+'"><title>'+t(row[0])+' '+pct(v)+'</title></path>'
 })
 const map=paths.length===14&&paths.every(Boolean)?'<svg role="img" aria-label="'+decline+' 2025" viewBox="0 0 320 216.9" style="width:100%;height:180px;display:block">'+paths.join('')+'</svg><div style="text-align:center;font-size:11px">'+limits.slice(0,4).map((v,j)=>'<span style="padding:0 6px"><i style="display:inline-block;width:12px;height:10px;background:'+palette[j]+'"></i> '+v+'–&lt;'+limits[j+1]+'%</span>').join('')+' · © OpenStreetMap / geoBoundaries · ODbL</div>':''
 const links=sources.map((s,j)=>'<a href="'+s+'">'+periods[j]+'</a>').join(' · ')
 const first=sheet(1,title(t('Hududlar daromadi va pul o‘tkazmalari|Ҳудудлар даромади ва пул ўтказмалари|Доходы регионов и переводы|Regional income and remittances'),
 t('2025-yilda pul o‘tkazmalari 10% kam bo‘lganida, boshqa daromadlar o‘zgarmasa, jami daromad qancha kamaygan bo‘lardi?|2025 йилда пул ўтказмалари 10% кам бўлганида, бошқа даромадлар ўзгармаса, жами даромад қанча камайган бўларди?|На сколько сократились бы доходы в 2025 году при снижении переводов на 10% и неизменных прочих доходах?|How much lower would total income have been in 2025 if remittances fell 10% and other income stayed fixed?'))+map+
 '<p>'+t('Jami daromaddagi ulush|Жами даромаддаги улуш|Доля в совокупном доходе|Share of total income')+' · '+t('O‘zbekiston|Ўзбекистон|Узбекистан|Uzbekistan')+' 2025 · '+pct(nationalShares[1])+' · '+decline+' '+pct(loss(nationalShares[1]))+'</p>'+
 tab([region,'2024','2025','2026 Q1',decline+' 2025'],[...rows].sort((a,b)=>b[2]-a[2]).map(r=>[t(r[0]),...r.slice(1).map(pct),pct(loss(r[2]))])),
 '<div class="report-method">Stat.uz · '+links+' · '+t('I chorak alohida berilgan.|I чорак алоҳида берилган.|Первый квартал показан отдельно.|Q1 is a separate partial period.')+'</div>')
 const {horizons,warnings}=validationStats(m,d.forecast,d.early_warning,monthID)
 const second=sheet(2,title(t('Milliy ko‘rsatkichlar|Миллий кўрсаткичлар|Национальные показатели|National inflows'),period+' · '+t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million'))+
 tab([t('O‘tgan yilning shu davri|Ўтган йилнинг шу даври|Годом ранее|Same period last year'),period,'YoY','−10%'],[[fmt(prior),fmt(ytd),prior?percent(100*(ytd/prior-1)):'—',fmt(ytd*.9)]])+
 '<p>'+t('Oxirgi ustunda tushum 10% kamaygan holat ko‘rsatilgan.|Охирги устунда тушум 10% камайган ҳолат кўрсатилган.|В последнем столбце показан сценарий снижения поступлений на 10%.|The last column shows hypothetical inflows after a 10% decline.')+'</p>'+
 title(t('Prognoz xatosi|Прогноз хатоси|Ошибка прогноза|Forecast accuracy'),t('O‘rtacha mutlaq xato, mln dollar|Ўртача мутлақ хато, млн доллар|Средняя абсолютная ошибка, млн долл.|Mean absolute error in USD million. Lower is better.'))+
 (horizons.length?tab([t('Oy oldin|Ой олдин|Горизонт, мес.|Months ahead'),'N',t('Model|Модель|Модель|Model'),t('O‘tgan yilgi oy|Ўтган йилги ой|Тот же месяц год назад|Same month last year')],horizons.map(x=>[x.h,x.n,x.model,x.naive])):'—')+
 (warnings.length?title(t('Keyingi oyda yillik pasayish|Кейинги ойда йиллик пасайиш|Годовой спад в следующем месяце|Next-month year-on-year declines'))+
 tab([t('Signal|Сигнал|Сигнал|Signal'),'N',t('To‘g‘ri|Тўғри|Попадания|Hits'),t('Yolg‘on|Ёлғон|Ложные|False alarms'),t('O‘tkazib yuborilgan|Ўтказиб юборилган|Пропуски|Misses')],warnings.map(x=>[x.id==='abrupt_decline'?t('Keskin|Кескин|Резкий|Abrupt'):t('Davomli|Давомли|Затяжной|Persistent'),x.n,x.hits,x.falseAlarms,x.misses])):''),
 '<div class="report-method">CBU · '+t('Joriy ma’lumotlar asosidagi sinov. Har bir oy alohida hisoblandi.|Жорий маълумотлар асосидаги синов. Ҳар бир ой алоҳида ҳисобланди.|Проверка по текущим данным. Каждый месяц учитывается отдельно.|Retrospective test on current data. Each month counts separately, including ongoing declines.')+'</div>')
 return wrap([first,second])
}

// A bank payout is a channel-specific observation, never a regional total.
function receiptBadge(kind){
 const [label,bg,ink]={
  official_statistics:['Rasmiy statistika|Расмий статистика|Официальная статистика|Official statistics','#def4e8','#125132'],
  official_statement:['Rasmiy bayonot yoki ma’muriy hisobot|Расмий баёнот ёки маъмурий ҳисобот|Официальное заявление или административный отчёт|Official statement or administrative report','#fff1ce','#714300'],
  remitwatch_calculation:['RemitWatch hisob-kitobi|RemitWatch ҳисоб-китоби|Расчёт RemitWatch|RemitWatch calculation','#e3efff','#133f76']
 }[kind]
 return '<span data-source-class="'+kind+'" style="display:inline-block;padding:3px 8px;border-radius:5px;background:'+bg+';color:'+ink+';font-size:14px;font-weight:600">'+t(label)+'</span>'
}
function receiptGuide(){
 const descriptions={
  official_statistics:'Statistika nashrida manbasi, usuli va qamrovi tasdiqlangan.|Статистика нашрида манбаси, усули ва қамрови тасдиқланган.|Источник, методика и охват подтверждены статистической публикацией.|Source, method and coverage verified in a statistical release.',
  official_statement:'Idora yoki mansabdor shaxs e’lon qilgan. Rasmiy statistika maqomi tasdiqlanmagan.|Идора ёки мансабдор шахс эълон қилган. Расмий статистика мақоми тасдиқланмаган.|Данные ведомства или должностного лица. Статус официальной статистики не подтверждён.|Reported by an agency or official. Formal statistical status is unconfirmed.',
  remitwatch_calculation:'E’lon qilingan raqamlar asosida hisoblangan.|Эълон қилинган рақамлар асосида ҳисобланган.|Рассчитано по опубликованным данным.|Derived from published figures.'
 }
 return '<details><summary>'+t('Summalar manbasi va yozuvlar soni|Суммалар манбаси ва ёзувлар сони|Источники сумм и число записей|Sources and record counts for all regional amounts')+'</summary>'+
 Object.entries(descriptions).map(([kind,description])=>'<p>'+receiptBadge(kind)+' × '+d.regional_receipts.filter(x=>x.source_class===kind).length+' · '+t(description)+'</p>').join('')+'</details>'
}
function regionalReceipt(code){
 const {rows,codes,sources}=regionalInputs()
 const row=rows[codes.indexOf(code)]
 if(!row)return ''
 const decimal=v=>String(v).replace('.',t(',|,|,|.'))
 const total=t('Barcha kanallar bo‘yicha jami tushum tasdiqlanmagan.|Барча каналлар бўйича жами тушум тасдиқланмаган.|Общая сумма по всем каналам не подтверждена.|We have no verified total across all channels.')
 const records=d.regional_receipts.filter(x=>x.region===code)
 const unit=t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|million USD')
 const payout=records.filter(x=>x.origin==='ALL').sort((a,b)=>b.period.localeCompare(a.period)).map((x,i)=>{
  const bank=x.measure==='bank_mto_payouts'
  const period=x.period.slice(0,4)+(x.period.endsWith('H1')?t(' · yanvar–iyun| · январь–июнь| · январь–июнь| · January–June'):t(' · yanvar–dekabr| · январь–декабрь| · январь–декабрь| · January–December'))
  const scope=bank?t('Tijorat banklari xalqaro pul o‘tkazmalari tizimlari orqali aholiga to‘lagan mablag‘|Тижорат банклари халқаро пул ўтказмалари тизимлари орқали аҳолига тўлаган маблағ|Выплаты населению через системы международных переводов в коммерческих банках|Commercial bank payouts through international transfer systems'):
   t('Mehnat migrantlari yuborgan pul. O‘tkazma usullari ko‘rsatilmagan.|Меҳнат мигрантлари юборган пул. Ўтказма усуллари кўрсатилмаган.|Переводы трудовых мигрантов. Каналы не указаны.|Migrant remittances. Transfer channels unspecified.')
  const part=records.find(y=>y.period===x.period&&y.measure===x.measure&&y.origin==='RU')
  const included=part?'<p>'+receiptBadge(part.source_class)+' '+t('Shundan Rossiyadan|Шундан Россиядан|В том числе из России|Of which from Russia')+' · '+decimal(part.usd_million)+' '+unit+'</p>':''
  const note=x.status==='derived'?decimal(745.6)+' − '+decimal(214.2):
   x.region==='NG'&&x.period==='2025-FY'?t('Manbada o‘sish 104,1 mln dollar. Yillik summalar farqi 104,0 mln dollar.|Манбада ўсиш 104,1 млн доллар. Йиллик суммалар фарқи 104,0 млн доллар.|В источнике рост составил 104,1 млн долларов. Разница годовых сумм составляет 104,0 млн.|The agency reports a USD 104.1 million increase. The published amounts differ by USD 104.0 million.'):''
  const source=bank?t('O‘zA · Markaziy bank bilan suhbat|ЎзА · Марказий банк билан суҳбат|УзА · Интервью с ЦБ|UzA · Central Bank interview'):t('Migratsiya agentligi|Миграция агентлиги|Агентство по миграции|Migration Agency')
  return '<article>'+receiptBadge(x.source_class)+'<p>'+period+' · <strong style="font-size:'+(i?'1.1':'1.5')+'em">'+decimal(x.usd_million)+' '+unit+'</strong></p><p>'+scope+'</p>'+included+
   (note?'<p class="fine">'+note+'</p>':'')+'<a href="'+x.url+'">'+source+' · '+x.published+' ↗</a></article>'
 }).join('<hr>')
 return '<h3>'+t(row[0])+'</h3>'+payout+'<p>'+total+(payout?'':' '+t('Bu tushum nol degani emas.|Бу тушум нол дегани эмас.|Это не означает нулевых поступлений.|Missing data does not mean zero receipts.'))+'</p>'+
 '<hr><p>'+t('2025-yilda xorijdan pul o‘tkazmalarining aholi jami daromadidagi ulushi|2025 йилда хориждан пул ўтказмаларининг аҳоли жами даромадидаги улуши|Доля переводов из-за рубежа в совокупном доходе населения за 2025 год|Share of total household income from international remittances in 2025')+
 ' · <strong>'+decimal(row[2])+'%</strong> · <a href="'+sources[1]+'">Stat.uz ↗</a></p>'
}
function regionalPage(title){
 return '<section id="regions">'+title+
 '<p class="fine" style="line-height:1.6">'+t('Ma’lumotlar mavjudligi to‘g‘risida. Hududlar kesimida pul o‘tkazmalari summalari rasmiy statistikada to‘liq e’lon qilinmaydi: Markaziy bank summalarni yuboruvchi mamlakatlar kesimida, Statistika agentligi esa hududlar kesimida ularning aholi jami daromadidagi ulushini e’lon qiladi. Qabul qiluvchi hududlar kesimida summalar barcha 14 hudud bo‘yicha hech bir idora tomonidan e’lon qilinmagan; alohida hududlar bo‘yicha ayrim summalar rasmiy bayonotlarda uchraydi. Shu sababli quyida hududlar bo‘yicha ulushlar keltiriladi, summalar esa mavjud bo‘lgan hollardagina ko‘rsatiladi.|Маълумотлар мавжудлиги тўғрисида. Ҳудудлар кесимида пул ўтказмалари суммалари расмий статистикада тўлиқ эълон қилинмайди: Марказий банк суммаларни юборувчи мамлакатлар кесимида, Статистика агентлиги эса ҳудудлар кесимида уларнинг аҳоли жами даромадидаги улушини эълон қилади. Қабул қилувчи ҳудудлар кесимида суммалар барча 14 ҳудуд бўйича ҳеч бир идора томонидан эълон қилинмаган; алоҳида ҳудудлар бўйича айрим суммалар расмий баёнотларда учрайди. Шу сабабли қуйида ҳудудлар бўйича улушлар келтирилади, суммалар эса мавжуд бўлган ҳоллардагина кўрсатилади.|О доступности данных. Суммы переводов в разрезе регионов в официальной статистике полностью не публикуются: Центральный банк публикует суммы по странам отправления, а Агентство статистики — долю переводов в совокупном доходе населения по регионам. Суммы по принимающим регионам для всех 14 регионов ни одним ведомством не опубликованы; отдельные суммы по некоторым регионам встречаются в официальных заявлениях. Поэтому ниже приводятся региональные доли, а суммы показываются только там, где они доступны.|On data availability. Remittance amounts by receiving region are not published in full in official statistics: the Central Bank publishes amounts by sending country, while the Statistics Agency publishes the share of remittances in total household income by region. No agency publishes amounts by receiving region for all 14 regions; individual amounts for some regions appear in official statements. The analysis below therefore presents regional shares, with amounts shown only where available.')+'</p>'+
 '<h2>'+t('Hududlar bo‘yicha tahlil|Ҳудудлар бўйича таҳлил|Региональные исследования|Regional studies')+'</h2></section>'
}
