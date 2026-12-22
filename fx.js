// Exchange rates page: markup plus a lazily fetched archive (exchange-rates/archive.json), rendered inside the portal shell.
const fxModule=(()=>{
 let archive=null,ro=null
 const locales={UZ:'uz-Latn',CY:'uz-Cyrl',RU:'ru',EN:'en'}
 const $=id=>document.getElementById(id)
 const text=(id,words)=>{$(id).textContent=t(words)}
 const names={
  USD:'AQSH dollari|АҚШ доллари|Доллар США|US dollar',
  EUR:'Yevro|Евро|Евро|Euro',
  RUB:'Rossiya rubli|Россия рубли|Российский рубль|Russian ruble',
  GBP:'Funt sterling|Фунт стерлинг|Фунт стерлингов|Pound sterling',
  JPY:'Yaponiya iyenasi|Япония иенаси|Японская иена|Japanese yen',
  KRW:'Koreya voni|Корея вони|Южнокорейская вона|South Korean won',
  KZT:'Qozog‘iston tengesi|Қозоғистон тенгеси|Казахстанский тенге|Kazakh tenge',
  CNY:'Xitoy yuani|Хитой юани|Китайский юань|Chinese yuan',
  TRY:'Turkiya lirasi|Туркия лираси|Турецкая лира|Turkish lira',
  AED:'BAA dirhami|БАА дирҳами|Дирхам ОАЭ|UAE dirham',
  SAR:'Saudiya riyoli|Саудия риёли|Саудовский риял|Saudi riyal'
 }
 const symbols={"USD":"$","EUR":"€","RUB":"₽","GBP":"£","JPY":"¥","KRW":"₩","KZT":"₸","CNY":"CN¥","TRY":"₺","AED":"د.إ","SAR":"ر.س"}
 const page=()=>`<section id=fxpage>
<h1 id="fx-title"></h1><p id="fx-purpose"></p>
<div class="cur fx-currency-strip" role="tablist" aria-label="Currency"></div>
<h2 id="fx-subtitle"></h2>
<p class="downloads" id="fx-rubFiles" hidden><span id="fx-rubCredit"></span><a id="fx-rubDaily" href="rub_uzs_daily.csv" download></a><a id="fx-rubMonthly" href="rub_uzs_monthly.csv" download></a></p>
<div class="latest"><strong id="fx-latest"></strong><span id="fx-units"></span><time id="fx-published"></time></div>
<div class="filters">
<label><span id="fx-periodLabel"></span><select id="fx-interval"><option value="monthly"></option><option value="average"></option><option value="daily"></option></select></label>
<label><span id="fx-fromLabel"></span><select id="fx-fromDate"></select></label>
<label><span id="fx-toLabel"></span><select id="fx-toDate"></select></label>
<button id="fx-reset" type="button"></button>
<button id="fx-download" type="button"></button>
</div>
<div class="chart">
<output id="fx-reading" for="fx-probe"></output>
<svg id="fx-plot" role="img" aria-labelledby="fx-title"></svg>
<input id="fx-probe" type="range" min="0" step="1" aria-labelledby="fx-reading">
</div>
<div id="fx-power" class="chart" hidden></div>
<div class="notes"><p id="fx-method"></p><a id="fx-source" href="https://cbu.uz/en/arkhiv-kursov-valyut/"></a></div>
<p id=fx-loading class=fine role=status>${t('Yuklanmoqda…|Юкланмоқда…|Загрузка…|Loading…')}</p></section>`
 function dispose(){if(ro){ro.disconnect();ro=null}}
 function init(){
 const interval=$('fx-interval'),from=$('fx-fromDate'),to=$('fx-toDate'),chart=$('fx-plot'),probe=$('fx-probe')
 const requested=new URLSearchParams(location.search).get('cur')
 dispose()
 getJSON('exchange-rates/archive.json').then(a=>{
  archive=a
  if(!$('fx-plot'))return   // route changed while loading
  $('fx-loading')?.remove()
  start()
 }).catch(()=>{const l=$('fx-loading');if(l)l.textContent=t('Ma’lumotlarni yuklab bo‘lmadi.|Маълумотларни юклаб бўлмади.|Не удалось загрузить данные.|Could not load the data.')})
 function start(){
 let selection=[],plotWidth=0,cur=Object.hasOwn(names,requested)?requested:'USD'
 const data=()=>archive[cur]
 function powerValues(amount,a,b,cpi){
  if(![amount,a,b].every(v=>Number.isFinite(v)&&v>0)||!Number.isFinite(amount*Math.max(a,b)))return null
  const real=Number.isFinite(cpi)&&cpi> -100?amount*b/(1+cpi/100):null
  return {first:amount*a,last:amount*b,change:100*(b/a-1),real,realPct:real===null?null:100*(real/(amount*a)-1)}
 }
 function powerPanel(){
  const box=$('fx-power'),cpi=d.powerCPI
  const rates=new Map(data().monthly.filter(([month,,v])=>month<new Date().toISOString().slice(0,7)&&v>0).map(([month,,v])=>[month,v]))
  const dates=[...rates.keys()]
  box.hidden=dates.length<2
  if(box.hidden)return
  const prior=s=>String(+s.slice(0,4)-1)+s.slice(4)
  const last=rates.has(cpi?.period)&&rates.has(prior(cpi.period))?cpi.period:dates.at(-1)
  const first=rates.has(prior(last))?prior(last):dates[0]
  const field=(name,html)=>'<label>'+t(name)+html+'</label>'
  const menu=(id,v)=>'<select id="'+id+'">'+dates.map(x=>'<option '+(x===v?'selected':'')+'>'+x+'</option>').join('')+'</select>'
  box.innerHTML='<h2>'+t('Pul o‘tkazmasining xarid qobiliyati|Пул ўтказмасининг харид қобилияти|Покупательная способность перевода|Remittance purchasing power')+'</h2><details><summary>'+t('Ta’rif va hisoblash usuli|Таъриф ва ҳисоблаш усули|Определение и методика расчёта|Definition and method')+'</summary><p class="fine">'+t('Ushbu ko‘rsatkich xorijiy valyutadagi belgilangan summaning so‘mdagi ekvivalenti tanlangan ikki oy orasida qanday o‘zgarganini ifodalaydi. Hisoblash Markaziy bankning oy oxiridagi rasmiy kurslari asosida amalga oshiriladi: summa har bir oyning kursi bilan ko‘paytiriladi, o‘zgarish foizda ko‘rsatiladi. Inflyatsiya kiritilganda, yakuniy summa boshlang‘ich oy narxlariga keltiriladi, ya’ni (1 + inflyatsiya/100) ga bo‘linadi. Yillik inflyatsiya qiymati Markaziy bank e’lon qilgan iste’mol narxlari indeksi asosida olinadi va manbasi havola orqali ko‘rsatiladi; boshqa davrlar uchun inflyatsiya foydalanuvchi tomonidan kiritiladigan taxminiy qiymatdir. Komissiyalar va valyuta ayirboshlash marjasi hisobga olinmaydi.|Ушбу кўрсаткич хорижий валютадаги белгиланган сумманинг сўмдаги эквиваленти танланган икки ой орасида қандай ўзгарганини ифодалайди. Ҳисоблаш Марказий банкнинг ой охиридаги расмий курслари асосида амалга оширилади: сумма ҳар бир ойнинг курси билан кўпайтирилади, ўзгариш фоизда кўрсатилади. Инфляция киритилганда, якуний сумма бошланғич ой нархларига келтирилади, яъни (1 + инфляция/100) га бўлинади. Йиллик инфляция қиймати Марказий банк эълон қилган истеъмол нархлари индекси асосида олинади ва манбаси ҳавола орқали кўрсатилади; бошқа даврлар учун инфляция фойдаланувчи томонидан киритиладиган тахминий қийматдир. Комиссиялар ва валюта айирбошлаш маржаси ҳисобга олинмайди.|Данный показатель отражает изменение сомового эквивалента фиксированной суммы в иностранной валюте между двумя выбранными месяцами. Расчёт выполняется по официальным курсам Центрального банка на конец месяца: сумма умножается на курс каждого месяца, изменение приводится в процентах. При вводе инфляции итоговая сумма приводится к ценам начального месяца, то есть делится на (1 + инфляция/100). Значение годовой инфляции основано на индексе потребительских цен, публикуемом Центральным банком, с указанием источника по ссылке; для иных периодов инфляция является оценкой, вводимой пользователем. Комиссии и курсовая маржа не учитываются.|This indicator shows how the soum equivalent of a fixed amount in foreign currency changed between the two selected months. It is calculated from the Central Bank official month-end rates: the amount is multiplied by each month rate and the change is shown in percent. When inflation is entered, the final amount is expressed at starting-month prices, that is, divided by (1 + inflation/100). The annual inflation value is based on the consumer price index published by the Central Bank, with the source linked; for other periods, inflation is an estimate entered by the user. Fees and exchange margins are excluded.')+'</p></details><div class="filters">'+
   field('Summa|Сумма|Сумма|Amount','<span>'+cur+' <input id="pwAmt" type="number" min="0" step="any" style="width:9em" value="1000"></span>')+
   field('Boshlanish|Бошланиш|Начало|From',menu('pwA',first))+field('Oxiri|Охири|Конец|To',menu('pwB',last))+
   field('Davrdagi inflyatsiya, %|Даврдаги инфляция, %|Инфляция за период, %|Cumulative inflation, %','<input id="pwCpi" type="number" step="any" style="width:9em">')+
   '</div><p id="pwBasis" class="fine"></p><div id="pwOut" aria-live="polite"></div><p class="fine">'+
   t('Oy oxiridagi kurslar. Komissiya va kurs marjasi hisobga olinmagan.|Ой охиридаги курслар. Комиссия ва курс маржаси ҳисобга олинмаган.|Курсы на конец месяца без комиссий и курсовой маржи.|Month-end rates, excluding fees and exchange margins.')+'</p>'
  const a=$('pwA'),b=$('pwB'),infl=$('pwCpi'),out=$('pwOut'),basis=$('pwBasis')
  function calculate(){
   const v=powerValues($('pwAmt').valueAsNumber,rates.get(a.value),rates.get(b.value),infl.valueAsNumber)
   if(!v||a.value>=b.value||infl.validity.badInput||(infl.value!==''&&v.real===null)){
    out.textContent=t('Summa, sanalar va inflyatsiyani tekshiring.|Сумма, саналар ва инфляцияни текширинг.|Проверьте сумму, даты и инфляцию.|Check amount, date order and inflation.')
    return
   }
   out.innerHTML='<p><b>'+fmt(v.first)+' → '+fmt(v.last)+' UZS</b> ('+fmt(v.change)+'%)</p>'+
    (v.real===null?'':'<p>'+t('Boshlang‘ich oy narxlarida|Бошланғич ой нархларида|В ценах начального месяца|At starting-month prices')+' · <b>'+fmt(v.real)+' UZS</b> ('+fmt(v.realPct)+'%)</p>')
  }
  function reset(){
   const official=cpi?.period===b.value&&prior(b.value)===a.value&&Number.isFinite(cpi.value)
   infl.readOnly=official
   infl.value=official?cpi.value:''
   basis.textContent=official?t('Yillik inflyatsiya|Йиллик инфляция|Годовая инфляция|Annual inflation')+' · ':t('Ixtiyoriy taxmin. Bo‘sh bo‘lsa, faqat nominal qiymat.|Ихтиёрий тахмин. Бўш бўлса, фақат номинал қиймат.|Ваш сценарий. Без ввода показаны только номинальные суммы.|Optional user estimate. Leave blank for nominal values only.')
   if(official){
    const link=document.createElement('a')
    link.href=cpi.source_url
    link.textContent='CBU · '+cpi.period
    basis.append(link)
   }
   calculate()
  }
  a.onchange=b.onchange=reset
  $('pwAmt').oninput=infl.oninput=calculate
  reset()
 }
 const isMonthly=()=>interval.value!=='daily'
 for(const code of Object.keys(names)){
  const b=document.createElement('button')
  b.type='button';b.className='fx-tile';b.id='tab'+code;b.dataset.cur=code;b.setAttribute('role','tab')
  document.querySelector('#fxpage .cur').append(b)
 }
 const dateLabel=date=>date.length===7
  ? new Intl.DateTimeFormat(locales[lang.value],{year:'numeric',month:'long',timeZone:'UTC'}).format(new Date(date+'-01T00:00:00Z'))
  : new Intl.DateTimeFormat(locales[lang.value],{year:'numeric',month:'long',day:'numeric',timeZone:'UTC'}).format(new Date(date+'T00:00:00Z'))
 const fmt=(value,maximumFractionDigits=2)=>new Intl.NumberFormat(locales[lang.value],{maximumFractionDigits}).format(Number(value))
 const monthNumber=value=>Number(value.slice(0,4))*12+Number(value.slice(5,7))
 const time=value=>Date.parse((value.length===7?value+'-01':value)+'T00:00:00Z')
 function labels(){
  document.documentElement.lang=locales[lang.value]
  text('fx-title','Tarixiy valyuta kurslari|Тарихий валюта курслари|Исторические курсы валют|Historical exchange rates')
  for(const b of document.querySelectorAll('#fxpage .cur button')){
   b.setAttribute('aria-selected',b.dataset.cur===cur)
   const name=t(names[b.dataset.cur])
   b.title=name
   b.setAttribute('aria-label',name+' ('+b.dataset.cur+')')
   const symbol=document.createElement('span');symbol.className='fx-symbol';symbol.textContent=symbols[b.dataset.cur];symbol.dir='auto';symbol.setAttribute('aria-hidden','true')
   if(symbol.textContent.length>1)symbol.dataset.wide=''
   const code=document.createElement('span');code.className='fx-code';code.textContent=b.dataset.cur
   b.replaceChildren(symbol,code)
  }
  $('fx-subtitle').textContent=t(names[cur])+' · '+cur+'/UZS'
  document.title=$('fx-subtitle').textContent+' · '+$('fx-title').textContent+' · RemitWatch UZ'
  $('fx-rubFiles').hidden=false
  $('fx-rubCredit').textContent=t('Arxiv davri:|Архив даври:|Период архива:|Archive coverage:')+' '+data().coverage[0]+' — '+data().coverage[1]
  $('fx-rubDaily').href='exchange-rates/'+cur.toLowerCase()+'_uzs_daily.csv'
  $('fx-rubMonthly').href='exchange-rates/'+cur.toLowerCase()+'_uzs_monthly.csv'
  text('fx-rubDaily','↓ Kunlik CSV|↓ Кунлик CSV|↓ Дневные, CSV|↓ Daily CSV')
  text('fx-rubMonthly','↓ Oylik CSV (o‘rtacha va oy oxiri)|↓ Ойлик CSV (ўртача ва ой охири)|↓ Месячные, CSV (среднее и на конец месяца)|↓ Monthly CSV (average and month-end)')
  text('fx-purpose','Markaziy bankning rasmiy kurslari. Ma’lumot uchun.|Марказий банкнинг расмий курслари. Маълумот учун.|Официальный курс ЦБ Узбекистана. Для справки.|Official Central Bank of Uzbekistan reference rates. For information.')
  $('fx-units').textContent=t('1 '+cur+' uchun so‘m|1 '+cur+' учун сўм|сумов за 1 '+cur+'|UZS per 1 '+cur)
  text('fx-periodLabel','Davriylik|Даврийлик|Периодичность|Frequency')
  text('fx-fromLabel','Boshlanishi|Бошланиши|С|From')
  text('fx-toLabel','Oxiri|Охири|По|To')
  text('fx-reset','Barcha sanalar|Барча саналар|Все даты|All dates')
  text('fx-download','CSV yuklab olish|CSV юклаб олиш|Скачать CSV|Download CSV')
  text('fx-source','Markaziy bankning kurslar arxivi ↗|Марказий банкнинг курслар архиви ↗|Архив курсов ЦБ ↗|Central Bank exchange rate archive ↗')
  interval.options[0].textContent=t('Oy oxiri / oxirgi mavjud|Ой охири / охирги мавжуд|Конец месяца / последний курс|Month-end / latest available')
  interval.options[1].textContent=t('Oylik o‘rtacha|Ойлик ўртача|Среднее за месяц|Monthly average')
  interval.options[2].textContent=t('Kunlik kurslar|Кунлик курслар|Дневные курсы|Daily fixings')
  $('fx-latest').textContent=fmt(data().latest[1],4)
  $('fx-published').dateTime=data().latest[0]
  $('fx-published').textContent=dateLabel(data().latest[0])
 }
 function setRange(full=true){
  const rows=data()[interval.value]
  const months=[...new Set(rows.map(r=>r[0].slice(0,7)))]
  const options=months.map(mn=>'<option value="'+mn+'">'+dateLabel(mn)+'</option>').join('')
  from.innerHTML=to.innerHTML=options
  from.value=full?months[0]:rows.at(-Math.min(25,rows.length))[0].slice(0,7)
  to.value=months.at(-1)
 }
 function svg(tag,attrs,value){
  const element=document.createElementNS('http://www.w3.org/2000/svg',tag)
  Object.entries(attrs).forEach(([key,val])=>element.setAttribute(key,val))
  if(value!==undefined)element.textContent=value
  chart.append(element)
  return element
 }
 function draw(){
  const monthly=isMonthly()
  const message=interval.value==='average'?
  'Faqat to‘liq oylar uchun kalendar kunlari bo‘yicha o‘rtacha kurs.|Фақат тўлиқ ойлар учун календарь кунлари бўйича ўртача курс.|Среднее по календарным дням только за полные месяцы.|Calendar-day average for complete months only.'
  :monthly?
  'Oy oxirida amal qilgan rasmiy kurs ko‘rsatiladi; joriy oy uchun oxirgi mavjud kurs olinadi. Oyning ayrim kunlari yetishmasa ham, oy oxiridagi tasdiqlangan kurs saqlanadi.|Ой охирида амал қилган расмий курс кўрсатилади; жорий ой учун охирги мавжуд курс олинади. Ойнинг айрим кунлари етишмаса ҳам, ой охиридаги тасдиқланган курс сақланади.|Официальный курс на конец месяца; за текущий месяц — последний доступный курс. Подтверждённый курс на конец месяца сохраняется даже при пропусках отдельных дней.|Official month-end rate; the current month is provisional. Verified month-end observations are retained even when individual days are missing.'
  :'Rasmiy kurs belgilangan kunlar; yuklanadigan CSV barcha mavjud kalendar kunlarini o‘z ichiga oladi.|Расмий курс белгиланган кунлар; юкланадиган CSV барча мавжуд календарь кунларини ўз ичига олади.|Дни установления курса; CSV содержит все доступные календарные дни.|Published fixing dates; the full daily CSV includes all available calendar days.'
  $('fx-method').textContent=t(message)+' '+t('Manba: O‘zbekiston Respublikasi Markaziy banki. Kurslar 1 valyuta birligiga keltirilgan; arxivdagi bo‘shliqlar to‘ldirilmagan.|Манба: Ўзбекистон Республикаси Марказий банки. Курслар 1 валюта бирлигига келтирилган; архивдаги бўшлиқлар тўлдирилмаган.|Источник: ЦБ Республики Узбекистан. Курсы за 1 единицу валюты; пропуски не заполняются.|Source: Central Bank of the Republic of Uzbekistan. Rates are normalized to one currency unit; missing records are not imputed.')+(cur==='RUB'?' '+t('1998-yilgacha 1000 eski rubl = 1 yangi rubl.|1998 йилгача 1000 эски рубль = 1 янги рубль.|До 1998 г. 1000 старых рублей = 1 новый рубль.|Before 1998, 1,000 old rubles = 1 new ruble.'):'')
  selection=data()[interval.value].filter(([period])=>(!from.value||period.slice(0,7)>=from.value)&&(!to.value||period.slice(0,7)<=to.value))
  chart.replaceChildren()
  $('fx-download').disabled=probe.disabled=!selection.length
  if(!selection.length){
   chart.onpointermove=chart.onclick=null
   text('fx-reading','Bu davr uchun ma’lumot yo‘q.|Бу давр учун маълумот йўқ.|За этот период данных нет.|No data for this range.')
   return
  }
  const values=selection.map(row=>Number(row[2]))
  const lo=Math.min(...values),hi=Math.max(...values)
  const span=hi-lo||Math.max(lo*.05,1)
  const axisMin=hi===lo?lo-span/2:lo
  plotWidth=Math.max(260,chart.clientWidth)
  const plotHeight=plotWidth<500?220:300
  chart.setAttribute('viewBox',`0 0 ${plotWidth} ${plotHeight}`)
  const left=55,right=plotWidth-12,top=15,bottom=plotHeight-26
  const start=time(selection[0][0]),elapsed=time(selection.at(-1)[0])-start
  const y=v=>bottom-(bottom-top)*(v-(axisMin-span*.06))/(span*1.12)
  const axisDigits=span<.1?4:span<5?2:span<50?1:0
  for(let j=0;j<5;j++){
   const value=axisMin+span*j/4, yy=y(value)
   svg('line',{x1:left,x2:right,y1:yy,y2:yy,stroke:'#e0e9e6'})
   svg('text',{x:left-7,y:yy+4,'text-anchor':'end'},fmt(value,axisDigits))
  }
  const points=selection.map(([period],j)=>[elapsed?left+(right-left)*(time(period)-start)/elapsed:(left+right)/2,y(values[j])])
  const line=points.map(([x,y],j)=>{
   const gap=j===0|| (monthly?monthNumber(selection[j][0])-monthNumber(selection[j-1][0])>1:time(selection[j][0])-time(selection[j-1][0])>7*86400000)
   return (gap?'M':'L')+x+' '+y
  }).join(' ')
  svg('path',{d:line,fill:'none',stroke:'#2F5DA8','stroke-width':2.4,'stroke-linejoin':'round'})
  const ticks=new Set([0, ...(plotWidth>=580 ? [Math.round((selection.length-1)/2)] : []),selection.length-1])
  for(const j of ticks){
   svg('text',{x:points[j][0],y:plotHeight-5,'text-anchor':j===0?'start':j===selection.length-1?'end':'middle'},selection[j][0])
  }
  let marker=svg('circle',{r:4,fill:'#192E53',stroke:'#fff','stroke-width':1.3})
  probe.max=selection.length-1
  function show(j){
   const [period,effective,rate]=selection[j]
   const info=dateLabel(period)+' · '+fmt(rate,4)+' UZS'+(monthly?' · '+dateLabel(effective):'')+(monthly&&selection[j][3]!=null?' · '+(interval.value==='average'?t('oy oxiri|ой охири|конец месяца|month-end'):t('o‘rtacha|ўртача|среднее|average'))+' '+fmt(selection[j][3],4):'')
   probe.value=j
   probe.setAttribute('aria-valuetext',info)
   $('fx-reading').textContent=info
   marker.setAttribute('cx',points[j][0])
   marker.setAttribute('cy',points[j][1])
  }
  probe.oninput=()=>show(Number(probe.value))
  chart.onpointermove=chart.onclick=event=>{
   const rect=chart.getBoundingClientRect()
   const x=(event.clientX-rect.left)*plotWidth/rect.width
   show(points.reduce((best,point,j)=>Math.abs(point[0]-x)<Math.abs(points[best][0]-x)?j:best,0))
  }
  show(selection.length-1)
 }
 function changeRange(){
  if(!from.value)from.value=from.options[0].value
  if(!to.value)to.value=to.options[to.options.length-1].value
  if(from.value>to.value){if(this===from)to.value=from.value;else from.value=to.value}
  draw()
 }
 const persist=()=>{
  const url=new URL(location.href),q=url.searchParams
  cur!=='USD'?q.set('cur',cur):q.delete('cur')
  interval.value!=='monthly'?q.set('fxint',interval.value):q.delete('fxint')
  from.value&&from.value!==from.options[0].value?q.set('fxfrom',from.value):q.delete('fxfrom')
  to.value&&to.value!==to.options[to.options.length-1].value?q.set('fxto',to.value):q.delete('fxto')
  try{history.replaceState(history.state,'',url)}catch{}
 }
 from.onchange=to.onchange=function(){changeRange.call(this);persist()}
 interval.onchange=()=>{setRange(isMonthly());draw();persist()}
 $('fx-reset').onclick=()=>{setRange();draw();persist()}
 $('fx-download').onclick=()=>{
  const unit='uzs_per_'+cur.toLowerCase()
  const head=interval.value==='average'?'period,effective_date,'+unit+'_average,'+unit+'_month_end':isMonthly()?'period,effective_date,'+unit+'_month_end,'+unit+'_average':'period,effective_date,'+unit
  const csv=[head,...selection.map(row=>row.join(','))].join('\r\n')+'\r\n'
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}))
  const link=document.createElement('a')
  link.href=url
  link.download='remitwatch-'+cur.toLowerCase()+'-uzs-'+interval.value+'-'+selection[0][0]+'-'+selection.at(-1)[0]+'.csv'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 for(const b of document.querySelectorAll('#fxpage .cur button'))b.onclick=()=>{
  cur=b.dataset.cur
  powerPanel()
  labels();setRange();draw();persist()
 }
 labels()
 document.querySelector('#fxpage .cur button[aria-selected=true]')?.scrollIntoView({block:'nearest',inline:'nearest'})
 powerPanel()
 setRange()
 const saved=new URLSearchParams(location.search)
 if(['monthly','average','daily'].includes(saved.get('fxint'))){interval.value=saved.get('fxint');setRange(isMonthly())}
 const clamp=(v,lo,hi)=>v&&v>=lo&&v<=hi?v:null
 from.value=clamp((saved.get('fxfrom')||'').slice(0,7),from.options[0].value,to.options[to.options.length-1].value)||from.value
 to.value=clamp((saved.get('fxto')||'').slice(0,7),from.options[0].value,to.options[to.options.length-1].value)||to.value
 if(from.value>to.value)from.value=to.value
 draw()
 ro=new ResizeObserver(()=>{
  if(selection.length&&Math.max(260,chart.clientWidth)!==plotWidth)draw()
 })
 ro.observe(chart)
 }
 }
 return {page,init,dispose}
})()
const fxPage=fxModule.page,fxInit=fxModule.init

