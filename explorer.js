// Context is shown only for corroborated, directionally consistent changes in published USD inflows.
function documentedShocks(key,cc,rows){
 if(!['monthly','quarter','ai','annual','half'].includes(key)||(['annual','half'].includes(key)&&cc!=='RU'))return []
 const catalog=[
  {match:id=>/^2020-(04|05|Q2)$/.test(id)||key==='half'&&id==='2020',sign:-1,
   name:t('COVID-19 cheklovlari|COVID-19 чекловлари|Ограничения COVID-19|COVID-19 restrictions'),
   explanation:t('Jahon banki 2020-yil bahorida migrantlar bandligi, safar cheklovlari va rubl qadrsizlanishini pul o‘tkazmalari pasayishi bilan bog‘laydi.|Жаҳон банки 2020-йил баҳорида мигрантлар бандлиги, сафар чекловлари ва рубл қадрсизланишини пул ўтказмалари пасайиши билан боғлайди.|Всемирный банк связывает спад весной 2020 года с занятостью мигрантов, ограничениями поездок и ослаблением рубля.|The World Bank links the spring 2020 decline to migrant employment disruption, travel restrictions and ruble weakness.'),
   url:'https://documents.worldbank.org/curated/en/544151607576919401/pdf/Uzbekistan-Dynamically-Identifying-Community-Level-COVID-19-Impact-Risks.pdf#page=38'},
  {match:id=>/^2022-(0[5-9]|1[0-2]|Q[234])$/.test(id)||id==='2022',sign:1,
   name:t('Rossiya–Ukraina urushi va rubl|Россия–Украина уруши ва рубл|Война России против Украины и рубль|Russia–Ukraine war and ruble valuation'),
   explanation:t('Jahon banki kapital nazorati sharoitida rublning kuchayishi Markaziy Osiyoga o‘tkazmalarning dollardagi qiymatini oshirganini qayd etadi.|Жаҳон банки капитал назорати шароитида рублнинг кучайиши Марказий Осиёга ўтказмаларнинг доллардаги қийматини оширганини қайд этади.|Всемирный банк отмечает, что укрепление рубля при ограничениях движения капитала повысило долларовую стоимость переводов в Центральную Азию.|The World Bank identifies unexpected ruble appreciation under capital controls as a factor raising the US-dollar value of transfers to Central Asia.'),
   url:'https://documents1.worldbank.org/curated/en/099755208142498760/pdf/IDU-88f10cd7-ae72-48f1-b63b-6ef304800a43.pdf#page=26'},
  {match:id=>/^2023(?:-|$)/.test(id),sign:-1,
   name:t('2022-yilgi sakrashdan keyingi normallashuv|2022-йилги сакрашдан кейинги нормаллашув|Нормализация после скачка 2022 года|Normalization after the 2022 surge'),
   explanation:t('Jahon banki Rossiyadan o‘tkazmalar susayishini ishchilar soni, Rossiyadagi inflyatsiya va rublga nisbatan so‘mning kuchayishi bilan izohlaydi.|Жаҳон банки Россиядан ўтказмалар сусайишини ишчилар сони, Россиядаги инфляция ва рублга нисбатан сўмнинг кучайиши билан изоҳлайди.|Всемирный банк объясняет замедление переводов из России сокращением числа работников, российской инфляцией и укреплением сума к рублю.|The World Bank attributes weaker transfers from Russia to fewer Uzbek workers there, Russian inflation and appreciation of the som against the ruble.'),
   url:'https://documents1.worldbank.org/curated/en/099740408142422676/pdf/IDU-84dfd61b-e135-4242-a202-3728b2e8fa86.pdf#page=37'}
 ]
 return catalog.flatMap(e=>{
  const observed=rows.filter(r=>e.match(r.id)&&Number.isFinite(r.change)&&e.sign*r.change>=15).sort((a,b)=>Math.abs(b.change)-Math.abs(a.change))[0]
  return observed?[{...e,observed}]:[]
 })
}
function shockNotes(events){
 if(!events.length)return ''
 return '<div class="report-section shock-notes"><h2>'+t('Keskin o‘zgarishlarning ehtimoliy sabablari|Кескин ўзгаришларнинг эҳтимолий сабаблари|Вероятные причины резких изменений|Documented context for sharp changes')+'</h2>'+events.map(e=>'<p class=report-note><strong>'+e.observed.id+' · '+(e.observed.change>0?'+':'')+fmt(e.observed.change)+'% YoY · '+e.name+'</strong><br>'+e.explanation+' <a href="'+e.url+'" target="_blank" rel="noopener">World Bank ↗</a></p>').join('')+'<p class=report-note>'+t('Mos keluvchi dalillar; sababiy ta’sir alohida baholanmagan.|Мос келувчи далиллар; сабабий таъсир алоҳида баҳоланмаган.|Согласующиеся данные; причинный эффект не оценивался.|Consistent with documented evidence; not a causal estimate.')+'</p></div>'
}
function sensitivityTable(path,unit){
 if(!path?.length)return ''
 const val=n=>fmt(n)
 const selected=[...new Set([0,Math.min(2,path.length-1),path.length-1])].map(j=>path[j])
 return '<div class=report-section><h2>'+t('Ssenariy sezgirligi|Сценарий сезгирлиги|Чувствительность к сценариям|Scenario sensitivity')+' · '+unit+'</h2><table class=report-table><thead><tr><th>'+t('Davr|Давр|Период|Period')+'</th><th>−10%</th><th>'+t('Model medianasi|Модель медианаси|Медиана модели|Model median')+'</th><th>+10%</th></tr></thead><tbody>'+selected.map(p=>'<tr><td>'+p.period+'</td><td>'+val(.9*p.median)+'</td><td>'+val(p.median)+'</td><td>'+val(1.1*p.median)+'</td></tr>').join('')+'</tbody></table><p class=report-note>'+t('Medianaga shartli ±10% zarba; ehtimollik yoki urush/valyuta ta’siri bahosi emas.|Медианага шартли ±10% зарба; эҳтимоллик ёки уруш/валюта таъсири баҳоси эмас.|Условный шок ±10% к медиане, не вероятность и не оценка влияния войны или курса.|Illustrative ±10% shock to the median, not a probability or an estimated effect of conflict or exchange rates.')+'</p></div>'
}
// Model-derived conclusions, shared by the Explorer and monthly outlook reports.
// Year totals are taken from the monthly model, never summed from marginal bounds.
function forecastFacts(F,path,lastActual){
 const L=t, first=path[0],last=path.at(-1),num=fmt,pc=(v,b)=>b>0?100*(v/b-1):null,r=v=>v==null?'—':(v>0?'+':'')+fmt(v)+'%',rng=p=>num(p.lo80)+'–'+num(p.hi80)
 const periods=F.totals||[],annual=periods.map((p,j)=>{
  const prev=periods[j-1], yr=p.year-1,offset=(yr-2019)*12,observed=offset>=0&&offset+12<=m.length&&m.slice(offset,offset+12).every(Number.isFinite)?sum(m.slice(offset,offset+12)):null
  const baseline=prev?.year===yr?prev.median:observed
  return {...p,baseline,priorModel:prev?.year===yr,growth:pc(p.median,baseline),cross:baseline!=null&&p.lo80<=baseline&&p.hi80>=baseline}
 })
 const target=annual.at(-1),near=annual[0],growth=target?.growth??pc(last.median,lastActual.value)
 const headline=target?target.year+' · '+L('Yillik kirim prognozi|Йиллик кирим прогнози|Прогноз годового притока|Projected annual inflows')+' '+r(growth):last.period+' · '+L('Bazaviy davrga nisbatan|Базавий даврга нисбатан|К базовому периоду|Projected change from base')+' '+r(growth)
 const base=target?target.baseline:lastActual.value,baselinePeriod=target?String(target.year-1):lastActual.period
 const uncertain=target?target.cross:base!=null&&last.lo80<=base&&last.hi80>=base
 const conclusion=uncertain?L('80% oraliq bazaviy qiymatni ham qamrab oladi: o‘sish yoki pasayish yo‘nalishi aniq emas.|80% оралиқ базавий қийматни ҳам қамраб олади: ўсиш ёки пасайиш йўналиши аниқ эмас.|Интервал 80% включает базовый уровень: направление изменения неопределённо.|The 80% range includes the baseline: both growth and decline are consistent with the model.'):L('80% oraliq bazaviy qiymatni qamramaydi; bu modelga bog‘liq signal, kafolat emas.|80% оралиқ базавий қийматни қамрамайди; бу моделга боғлиқ сигнал, кафолат эмас.|Базовый уровень вне интервала 80%: это условный сигнал, не гарантия.|The baseline lies outside the 80% range: a conditional signal, not a guarantee.')
 const baselineLabel=baselinePeriod+' · '+(target?.priorModel?L('model medianasi|модель медианаси|медиана модели|model median'):L('haqiqiy|ҳақиқий|факт|observed'))
 const peak=path.reduce((a,b)=>a.median>=b.median?a:b), trough=path.reduce((a,b)=>a.median<=b.median?a:b)
 const width=p=>p.median>0?100*(p.hi80-p.lo80)/p.median:null
 const turning=L('Eng past median|Энг паст медиан|Минимальная медиана|Lowest median')+' '+trough.period+' · '+num(trough.median)+'; '+L('eng yuqori|энг юқори|максимум|highest')+' '+peak.period+' · '+num(peak.median)+'. '+L('80% oraliq kengligi (medianaga nisbatan)|80% оралиқ кенглиги (медианага нисбатан)|Ширина интервала 80% к медиане|80% range width relative to median')+': '+num(width(first))+'% → '+num(width(last))+'%.'
 const trigger=L('Yangilash signali|Янгилаш сигнали|Сигнал для пересмотра|Review trigger')+': '+first.period+' · '+rng(first)+'. '+L('Haqiqiy qiymat oraliqdan chiqsa, yangi ma’lumot va model taxminlarini tekshiring.|Ҳақиқий қиймат оралиқдан чиқса, янги маълумот ва модель тахминларини текширинг.|Если факт выйдет за интервал, проверьте новые данные и допущения.|An observation outside this range warrants checking new data and model assumptions.')
 const accuracy=F.accuracy?.combined,benchmark=F.accuracy?.benchmark,hs=[1,3,6,12].filter(h=>Number.isFinite(accuracy?.[h])&&Number.isFinite(benchmark?.[h]))
 const quality=hs.length?L('Kombinatsiya mavsumiy benchmarkdan aniqroq bo‘lgan ufqlar|Комбинация мавсумий бенчмаркдан аниқроқ бўлган уфқлар|Комбинация точнее сезонного ориентира на горизонтах|Combination beat the seasonal benchmark at horizons')+': '+hs.filter(h=>accuracy[h]<benchmark[h]).length+'/'+hs.length+'. '+L('Xatolar tarixiy sinovlarga tegishli; kelajak aniqligini kafolatlamaydi.|Хатолар тарихий синовларга тегишли; келажак аниқлигини кафолатламайди.|Ошибки ретротеста не гарантируют точность в будущем.|Backtest errors do not guarantee future accuracy.'):L('Yillik model: so‘nuvchi trend va oxirgi daraja. Kuzatuvlar / sinovlar|Йиллик модель: сўнувчи тренд ва охирги даража. Кузатувлар / синовлар|Годовая модель: затухающий тренд и последний уровень. Наблюдения / тесты|Annual model: damped trend and persistence. Observations / validation cases')+': '+(F.n??'—')+'/'+(F.validation_n??'—')+' · log-RMSE '+num(Number.isFinite(F.rmse_log)?100*F.rmse_log:null)+'%.'
 const label=L('Mustaqil model; rasmiy prognoz emas.|Мустақил модель; расмий прогноз эмас.|Независимая модель, не официальный прогноз.|Independent model, not an official forecast.')
 return {headline,target,near,annual,baselineLabel,base,conclusion,turning,trigger,quality,hs,accuracy,benchmark,first,last,label,growth,lastActual,rng,r}
}
function forecastTotalsTable(f,unit){
 const L=t,n=fmt
 if(!f.annual.length)return ''
 return '<table class="report-table forecast-totals"><thead><tr><th>'+L('Yil|Йил|Год|Year')+'</th><th>'+L('Haqiqiy oylar|Ҳақиқий ойлар|Факт, мес.|Actual months')+'</th><th>'+L('Median|Медиана|Медиана|Median')+'</th><th>80%</th><th>'+L('O‘sish|Ўсиш|Рост|Growth')+'</th></tr></thead><tbody>'+f.annual.map(p=>'<tr data-year="'+p.year+'"><td>'+p.year+'</td><td>'+p.actual_months+'/12</td><td>'+n(p.median)+'</td><td>'+f.rng(p)+'</td><td>'+f.r(p.growth)+(p.priorModel?'*':'')+'</td></tr>').join('')+'</tbody></table><p class=report-note>'+L('Birlik: |Бирлик: |Единица: |Unit: ')+unit+'. '+L('* Avvalgi yilning model medianasiga nisbatan. To‘liq yillik oraliqlar modeldan olinadi.|* Аввалги йилнинг модель медианасига нисбатан. Тўлиқ йиллик оралиқлар моделдан олинади.|* К медиане модели за предыдущий год. Годовые интервалы взяты из модели.|* Compared with the previous modelled year. Annual bounds come from the model, not the sum of monthly bounds.')+'</p>'
}
// Single-axis actual and projection chart: selected observations, not extra history.
function outlookChart(rows,path,unit){
 const L=t, all=[...rows,...path.map(p=>({id:p.period,display:p.median}))],W=700,H=230,l=58,r=681,top=11,b=194
 const max=Math.max(1,...rows.map(p=>p.display).filter(Number.isFinite),...path.map(p=>p.hi80)),step=Math.pow(10,Math.floor(Math.log10(max/4))),ceil=Math.ceil(max/(step*4))*step*4
 const x=i=>l+(r-l)*i/Math.max(all.length-1,1),y=v=>b-(b-top)*v/ceil,cut=rows.length-1
 const points=(key)=>path.map((p,j)=>x(rows.length+j)+','+y(p[key]))
 let svg='<svg class="report-chart selection-chart outlook-band" role="img" aria-label="'+L('Haqiqiy qiymatlar va prognoz oraliqlari|Ҳақиқий қийматлар ва прогноз оралиқлари|Факт и интервалы прогноза|Actual values and forecast intervals')+'" viewBox="0 0 '+W+' '+H+'"><rect x="'+x(cut)+'" y="'+top+'" width="'+(r-x(cut))+'" height="'+(b-top)+'" fill="#edf4fa"/>'
 for(let i=0;i<=4;i++){const v=i*ceil/4;svg+='<path d="M'+l+' '+y(v)+'H'+r+'" stroke="#dce4ea"/><text x="'+(l-7)+'" y="'+(y(v)+4)+'" text-anchor="end">'+fmt(v)+'</text>'}
 for(const [lo,hi,color] of [['lo80','hi80','#c4d9eb'],['lo50','hi50','#8ebbd2']])svg+='<polygon points="'+points(lo).concat(points(hi).reverse()).join(' ')+'" fill="'+color+'"/>'
 let line='',active=false
 rows.forEach((p,i)=>{if(!Number.isFinite(p.display)){active=false;return}line+=(active?'L':'M')+x(i)+' '+y(p.display);active=true})
 svg+='<path d="'+line+'" stroke="#176b73" stroke-width="2.5" fill="none"/><path d="M'+x(cut)+' '+y(rows.at(-1).display)+'L'+points('median').join(' L')+'" stroke="#17345b" stroke-width="2.4" stroke-dasharray="5 4" fill="none"/><path d="M'+x(cut)+' '+top+'V'+b+'" stroke="#9aafbf" stroke-dasharray="3 3"/>'
 const ix=[...new Set([0,Math.floor(cut/2),cut,cut+Math.ceil(path.length/2),all.length-1])].sort((a,b)=>a-b).filter((v,i,a)=>i===0||x(v)-x(a[i-1])>=53)
 if(!ix.includes(all.length-1)&&x(all.length-1)-x(ix.at(-1))>=53)ix.push(all.length-1)
 svg+=ix.map(i=>'<text x="'+x(i)+'" y="215" text-anchor="middle">'+all[i].id+'</text>').join('')+'</svg>'
 return '<div class=report-legend><span><i style="background:#176b73"></i>'+L('Haqiqiy|Ҳақиқий|Факт|Actual')+'</span><span><i style="background:#17345b"></i>'+L('Model medianasi|Модель медианаси|Медиана модели|Model median')+'</span><span><i style="background:#8ebbd2"></i>50%</span><span><i style="background:#c4d9eb"></i>80%</span><span>'+unit+'</span></div>'+svg
}

function selectionReport(ctx,format){
 const {key,description,periods,groups,metricUnit,amount,proj,refs,url,unit,model}=ctx
 const L=t, num=v=>Number.isFinite(v)?fmt(v):'—',signed=v=>Number.isFinite(v)?(v>0?'+':'')+fmt(v):'—'
 const range=periods[0]+' – '+periods.at(-1), colors=['#176b73','#ad3653','#517bb8','#8c6027','#6f4c9c']
 const title=(heading,sub='')=>'<h2 class=report-second-title>'+heading+'</h2>'+(sub?'<p class=report-deck>'+sub+'</p>':'')
 const section=(h,body)=>'<div class=report-section><h2>'+h+'</h2>'+body+'</div>'
 const table=(heads,rows)=>'<table class=report-table><thead><tr>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
 const card=(a,b,c)=>'<div class=report-kpi><small>'+a+'</small><strong>'+b+'</strong><span>'+c+'</span></div>'
 const period=L('Davr|Давр|Период|Period'), scope=L('Qamrov|Қамров|Охват|Coverage')
 const observations=L('Kuzatuvlar|Кузатувлар|Наблюдения|Observations'), change=L('Yillik o‘zgarish|Йиллик ўзгариш|За год|YoY change')
 const methodology=format==='forecast'?L('Haqiqiy va model qiymatlari ajratilgan. Oraliqlar kafolat emas.|Ҳақиқий ва модель қийматлари ажратилган. Оралиқлар кафолат эмас.|Факт и модельные значения разделены. Интервалы не гарантии.|Observed values and model projections are distinguished. Ranges are not guarantees.'):L('Faqat e’lon qilingan kuzatuvlar. Uzilishlar — ma’lumot yo‘q. Ulush va o‘sish sur’atlari qo‘shilmaydi.|Фақат эълон қилинган кузатувлар. Узилишлар — маълумот йўқ. Улуш ва ўсиш суръатлари қўшилмайди.|Только опубликованные наблюдения. Пропуски означают отсутствие данных. Доли и темпы не суммируются.|Published observations only. Gaps mean missing data. Shares and growth rates are not added.')
 const page=(n,body,extra='')=>'<div class=brief-sheet><div class=report-top><strong>RemitWatch UZ</strong><span>'+reportFormatLabel(format)+'</span></div>'+body+'<div class=report-method>'+methodology+' '+extra+'<div class=report-refs>'+refs.slice(0,5).join('')+' <a href="'+url.href.replaceAll('&','&amp;')+'">'+L('Tanlangan ma’lumotlar|Танланган маълумотлар|Выбранные данные|Reopen selected data')+' ↗</a></div></div><div class=report-foot><span>RemitWatch UZ · '+auditReportStamp()+'</span><span>'+n+'</span></div></div>'
 const nGroups=groups.length, single=nGroups===1,g=groups[0],complete=groups.map(g=>g.rows.filter(r=>Number.isFinite(r.display))),valid=complete[0],end=valid.at(-1),first=valid[0],common=periods.filter((_,j)=>groups.every(g=>Number.isFinite(g.rows[j]?.display))),commonEnd=common.at(-1)
 
 function chart(series=groups,labels=periods){
  const vals=series.flatMap(g=>g.rows.map(r=>r.display)).filter(Number.isFinite),lo=Math.min(0,...vals),hi=Math.max(0,...vals),span=hi-lo||1,W=700,H=280,left=76,right=680,top=18,bottom=230
  const x=j=>left+(right-left)*(labels.length===1?.5:j/Math.max(1,labels.length-1)), y=v=>bottom-(bottom-top)*(v-lo)/span
  let svg='<svg class="report-chart selection-chart" role="img" aria-label="'+ctx.metricLabel+'" viewBox="0 0 '+W+' '+H+'">'
  for(let i=0;i<=4;i++){const v=lo+span*i/4;svg+='<path d="M'+left+' '+y(v)+'H'+right+'" stroke="#dce4ea"/><text x="67" y="'+(y(v)+4)+'" text-anchor="end">'+num(v)+'</text>'}
  series.forEach((g,j)=>{let path='',active=false;g.rows.forEach((r,i)=>{if(!Number.isFinite(r.display)){active=false;return}path+=(active?'L':'M')+x(i)+' '+y(r.display);active=true});svg+='<path d="'+path+'" stroke="'+colors[j]+'" stroke-width="2.8" fill="none"/>';g.rows.forEach((r,i)=>{if(Number.isFinite(r.display)&&(g.rows.length<=20||i===0||i===g.rows.length-1))svg+='<circle cx="'+x(i)+'" cy="'+y(r.display)+'" r="2.7" fill="'+colors[j]+'"/>'})})
  const indexes=[...new Set(Array.from({length:Math.min(6,labels.length)},(_,i)=>Math.round(i*(labels.length-1)/Math.max(1,Math.min(6,labels.length)-1))))]
  return '<div class=report-legend>'+series.map((g,j)=>'<span><i style="background:'+colors[j]+'"></i>'+g.name+'</span>').join('')+'<span>'+metricUnit+'</span></div>'+svg+indexes.map(i=>'<text x="'+x(i)+'" y="252" text-anchor="middle">'+labels[i]+'</text>').join('')+'</svg>'
 }
 const periodRows=groups.map((g,j)=>{const r=commonEnd?g.rows.find(r=>r.id===commonEnd):complete[j].at(-1);return [g.name,r?.id||'—',num(r?.display),r? signed(r.change)+(r.change!=null?(ctx.share?' pp':'%'):''):'—',complete[j].length+'/'+periods.length]})
 const priorMatched=single&&amount&&valid.length===periods.length&&valid.every(r=>Number.isFinite(r.prior)&&r.prior>0&&r.display>=0)
 const aggregate=priorMatched?100*(valid.reduce((a,r)=>a+r.display,0)/valid.reduce((a,r)=>a+r.prior,0)-1):null
 const leaders=commonEnd?groups.map(g=>({name:g.name,value:g.rows.find(r=>r.id===commonEnd)?.display})).sort((a,b)=>b.value-a.value):[]
 const headline=single&&end?(aggregate!=null?L('Tanlangan davr: '+signed(aggregate)+'% (yillik)|Танланган давр: '+signed(aggregate)+'% (йиллик)|Выбранный период: '+signed(aggregate)+'% год к году|Selected period: '+signed(aggregate)+'% vs matching prior-year periods'):g.name+' · '+num(end.display)+' '+metricUnit):leaders.length?leaders[0].name+' · '+num(leaders[0].value)+' '+metricUnit+' · '+commonEnd:description

 const kpis=single?card(L('So‘nggi qiymat|Сўнгги қиймат|Последнее значение|Latest reported'),num(end?.display),end?end.id+' · '+metricUnit:'—')+card(amount?L('Tanlangan kuzatuvlar yig‘indisi|Танланган кузатувлар йиғиндиси|Сумма выбранных наблюдений|Sum of selected observations'):L('Birinchi qiymat|Биринчи қиймат|Первое значение|First reported'),amount&&valid.length?num(valid.reduce((a,r)=>a+r.display,0)):num(first?.display),metricUnit)+card(observations,valid.length+'/'+periods.length,scope):card(L('Mamlakatlar|Мамлакатлар|Страны|Countries'),String(nGroups),scope)+card(L('Umumiy davrlar|Умумий даврлар|Общие периоды|Common periods'),String(common.length),period)+card(L('So‘nggi umumiy davr|Сўнгги умумий давр|Последний общий период|Latest common period'),commonEnd||'—',period)
 const events=amount?groups.flatMap(g=>documentedShocks(key,g.cc,g.rows)):[]
 const p1=page(1,'<div class=report-date>'+range+'</div><h1 class=report-headline>'+headline+'</h1><p class=report-deck>'+description+' · '+ctx.metricLabel+'</p><div class=report-kpis>'+kpis+'</div>'+section(L('Tanlangan davr dinamikasi|Танланган давр динамикаси|Динамика выбранного периода|Trend over the selected period'),chart())+section(L('Oxirgi mavjud qiymatlar|Охирги мавжуд қийматлар|Последние доступные значения|Latest available values'),table([scope,period,metricUnit,change,observations],periodRows))+(format==='executive'?shockNotes(events.slice(0,1)):''))
 const p2=()=>{const stats=groups.map((g,j)=>{const rows=complete[j],sorted=rows.slice().sort((a,b)=>a.display-b.display);return [g.name,num(sorted[0]?.display),sorted[0]?.id||'—',num(sorted.at(-1)?.display),sorted.at(-1)?.id||'—']})
  const fx=key==='monthly'&&single&&amount?valid.filter(r=>d.uzs[r.id]>0&&d.rub[r.id]>0):[]
  const firstFx=fx[0],lastFx=fx.at(-1)
  const fxRows=fx.length>=2?[
   ['USD',firstFx.display,lastFx.display],
   ['UZS',firstFx.display*d.uzs[firstFx.id],lastFx.display*d.uzs[lastFx.id]],
   ['RUB',firstFx.display*d.uzs[firstFx.id]/d.rub[firstFx.id],lastFx.display*d.uzs[lastFx.id]/d.rub[lastFx.id]]
  ].map(([currency,a,b])=>[currency,num(a),num(b),a>0?signed(100*(b/a-1))+'%':'—']):[]

  return page(2,title(L('Qaysi davrlarda o‘zgarish eng kuchli bo‘lgan? |Қайси даврларда ўзгариш энг кучли бўлган? |Когда изменения были наиболее сильными? |Where were the largest movements? '))+
   section(L('Minimum va maksimum|Минимум ва максимум|Минимум и максимум|Minimum and maximum'),table([scope,L('Minimum|Минимум|Минимум|Minimum'),period,L('Maksimum|Максимум|Максимум|Maximum'),period],stats))+shockNotes(events)+
   (fxRows.length?section(L('Valyuta qiymati: davr boshidan oxirigacha|Валюта қиймати: давр бошидан охиригача|Валютная оценка: от начала до конца периода|Currency valuation: first to last observation'),table([L('Valyuta (mln)|Валюта (млн)|Валюта (млн)|Currency (million)'),firstFx.id,lastFx.id,L('Farq %|Фарқ %|Изменение %|Change %')],fxRows)+'<p class=report-note>'+L('Oy oxiridagi rasmiy kurslarda qayta hisoblangan. Bu mavsumiy tuzatilgan o‘sish yoki sababiy ta’sir emas.|Ой охиридаги расмий курсларда қайта ҳисобланган. Бу мавсумий тузатилган ўсиш ёки сабабий таъсир эмас.|Пересчёт по официальным курсам на конец месяца, без сезонной корректировки и оценки причинного эффекта.|Translated using official month-end rates. Not seasonally adjusted growth or a causal estimate.')+'</p>'):''))

 }
 if(format==='executive')return '<div class="brief executive-brief selection-report">'+p1+'</div>'
 if(format==='analytical')return '<div class="brief executive-brief selection-report">'+p1+p2()+'</div>'
 const path=proj.map(p=>p.raw)
 if(!path.length||!model||!end)return '<div class="brief executive-brief selection-report">'+p1+p2()+'</div>'
 const f=forecastFacts(model,path,{period:end.id,value:end.display}),target=f.target||f.last
 const forecastP1=page(1,'<div class=report-date>'+range+' · '+L('Prognoz|Прогноз|Прогноз|Outlook')+'</div><h1 class=report-headline>'+f.headline+'</h1><p class=report-deck>'+description+' · '+f.label+'</p><div class=report-kpis>'+card(L('Bazaviy qiymat|Базавий қиймат|Базовый уровень|Baseline'),num(f.base),f.baselineLabel)+card(L('Model medianasi|Модель медианаси|Медиана модели|Model median'),num(target.median),String(target.year||target.period)+' · '+unit)+card(L('80% oraliq|80% оралиқ|Интервал 80%|80% range'),f.rng(target),unit)+'</div><div class=report-takeaway>'+f.conclusion+'</div>'+section(L('Tanlangan haqiqiy davr va prognoz|Танланган ҳақиқий давр ва прогноз|Выбранный фактический период и прогноз|Selected observations and outlook'),outlookChart(g.rows,path,unit))+(f.annual.length?section(L('To‘liq kalendar yillari|Тўлиқ календар йиллари|Полные календарные годы|Full calendar-year outlook'),forecastTotalsTable(f,unit)):section(L('Tanlangan prognoz ufqlari|Танланган прогноз уфқлари|Выбранные горизонты|Selected forecast horizons'),table([period,L('Median|Медиана|Медиана|Median'),'80% ↓','80% ↑'],[...new Set([0,Math.min(2,path.length-1),path.length-1])].map(j=>path[j]).map(p=>[p.period,num(p.median),num(p.lo80),num(p.hi80)])))),model.made||'')
 const accuracyTable=f.hs.length?table([L('Ufq|Уфқ|Горизонт|Horizon'),L('Kombinatsiya|Комбинация|Комбинация|Combined'),L('Mavsumiy benchmark|Мавсумий бенчмарк|Сезонный ориентир|Seasonal benchmark'),L('Sinovlar|Синовлар|Тесты|Backtests')],f.hs.map(h=>[h+'m',num(f.accuracy[h])+'%',num(f.benchmark[h])+'%',model.evaluated?.[h]??'—'])):''
 const risks=L('Kurs, migratsiya siyosati va mehnat bozoridagi o‘zgarishlarni kuzatish zarur; model bu omillarning sababiy ta’sirini o‘lchamaydi.|Курс, миграция сиёсати ва меҳнат бозоридаги ўзгаришларни кузатиш зарур; модель бу омилларнинг сабабий таъсирини ўлчамайди.|Следите за курсом, миграционной политикой и рынком труда; модель не оценивает их причинный эффект.|Monitor exchange rates, migration policy and labour-market conditions; the model does not estimate their causal effects.')
 const forecastP2=page(2,title(L('Prognozning ishonchliligi va kuzatuv signallari|Прогнознинг ишончлилиги ва кузатув сигналлари|Надёжность прогноза и сигналы наблюдения|Forecast reliability and monitoring signals'))+section(L('Model sifati|Модель сифати|Качество модели|Model performance'),accuracyTable+'<p class=report-note>'+f.quality+'</p>')+section(L('Prognoz profili|Прогноз профили|Профиль прогноза|Projected profile'),'<p class=report-note>'+f.turning+'</p><div class=report-takeaway>'+f.trigger+'</div>')+sensitivityTable(path,unit)+'<p class=report-note>'+risks+'</p>',f.hs.length?L('Tarixiy sinov xatosi: log-RMSE, taxminiy foiz.|Тарихий синов хатоси: log-RMSE, тахминий фоиз.|Ошибка ретротеста: log-RMSE, приблизительный процент.|Rolling-origin backtest error: log-RMSE, approximately percent.'):'')
 return '<div class="brief executive-brief selection-report forecast-selection">'+forecastP1+forecastP2+'</div>' 
}

const viewParams=new URLSearchParams(location.search)
const viewSorts=['period','value','prior','change']
const requestedMetric=viewParams.get('metric')
const researchView={
 relative:!['amount','yoy'].includes(requestedMetric),
 groups:{},
 horizon:viewParams.get('horizon')==='2'?2:3,
 savedSeries:{},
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
let customDeep=viewParams.get('report')==='custom'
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
  q1_pct:t('Kirim ulushi|Кирим улуши|Доля поступлений|Share of inflows')+' · '+firstQuarter
 }
 const groups=[
  [t('O‘zbekiston · Markaziy bank|Ўзбекистон · Марказий банк|Узбекистан · ЦБ|Uzbekistan · Central Bank'),['monthly','quarter','ai','ao','net']],
  [t('Mamlakatlar bo‘yicha|Мамлакатлар бўйича|По странам|By country'),['annual','annual_out','half','half_out','q1_pct']]
 ]
 const modes=groups[1][1]
 const directionKeys={
  national:{in:['monthly','quarter','ai'],out:['ao'],net:['net']},
  country:{in:['annual','half','q1_pct'],out:['annual_out','half_out'],net:[]},
 }
 const scopeOf=k=>modes.includes(k)?'country':'national'
 const directionOf=k=>['ao','annual_out','half_out'].includes(k)?'out':k==='net'?'net':'in'
 const scopeLabels={national:t('O‘zbekiston jami|Ўзбекистон жами|Узбекистан · всего|Uzbekistan total'),country:t('Mamlakatlar bo‘yicha|Мамлакатлар бўйича|По странам|By country')}
 const directionLabels={in:incoming,out:outgoing,net:net}
 const periodLabels={monthly:t('Oylik|Ойлик|Помесячно|Monthly'),quarter:t('Choraklik|Чораклик|По кварталам|Quarterly'),ai:year,ao:year,net:year,annual:year,annual_out:year,half:firstHalf,half_out:firstHalf,q1_pct:t('I chorak ulushi (%)|I чорак улуши (%)|Доля за I квартал (%)|Q1 share (%)')}
 function switchSeries(scope,dir){
  if(!directionKeys[scope][dir].length)dir='in'
  const oldScope=scopeOf(s.key),oldDir=directionOf(s.key)
  if(scope===oldScope&&dir===oldDir)return
  s.savedSeries[oldScope+oldDir]=s.key
  s.key=s.savedSeries[scope+dir]||directionKeys[scope][dir][0]
  if(scope!=='country')s.compare=false
  s.start=s.end=null
  prepare()
 }
 const option=(k,v,selected)=>'<option value="'+k+'" '+(String(k)===String(selected)?'selected':'')+'>'+v+'</option>'
 const select=(id,label)=>'<label>'+label+'<select id="'+id+'"></select></label>'
 root.innerHTML='<h2>'+t('Interaktiv statistika|Интерактив статистика|Интерактивная статистика|Interactive statistics')+'</h2>'+
 '<div class=explorer-nav><div><span class=control-label>'+t('Yo‘nalish|Йўналиш|Направление|Direction')+'</span><div class=explorer-tabs role=group aria-label="'+t('Yo‘nalish|Йўналиш|Направление|Direction')+'">'+Object.entries(directionLabels).map(([k,v])=>'<button type=button data-exp-dir="'+k+'" aria-pressed="false">'+v+'</button>').join('')+'</div></div>'+
 '<div><span class=control-label>'+t('Qamrov|Қамров|Охват|Coverage')+'</span><div class=explorer-tabs role=group aria-label="'+t('Qamrov|Қамров|Охват|Coverage')+'">'+Object.entries(scopeLabels).map(([k,v])=>'<button type=button data-exp-scope="'+k+'" aria-pressed="false">'+v+'</button>').join('')+'</div></div></div>'+
 '<div class=filters>'+select('seriesPick',t('Davriylik|Даврийлик|Периодичность|Frequency'))+select('placePick',t('Mamlakat|Мамлакат|Страна|Country'))+
 select('rangeFrom',t('Boshlanishi|Бошланиши|С|From'))+select('rangeTo',t('Tugashi|Тугаши|По|Through'))+'</div>'+
 '<div class=explorer-chart-tools><label class=metric-choice>'+t('Ko‘rsatish|Кўрсатиш|Показать|Display')+'<select id=graphMode aria-label="'+growthLabel+'"></select></label><button id=clearRange>'+t('Barcha davrlar|Барча даврлар|Все периоды|All periods')+'</button><button id=compareBtn type=button></button></div><div id=compareTools></div>'+
 '<div id=projectionTools class=projection-tools hidden><label id=projToggle class=projToggle hidden><input type=checkbox id=showProj> '+t('Model prognozini ko‘rsatish|Модель прогнозини кўрсатиш|Показать модельный прогноз|Show projection')+'</label><label id=horizonLabel hidden>'+t('Prognoz davri|Прогноз даври|Горизонт прогноза|Forecast horizon')+'<select id=horizonPick><option value=2>'+t('2 yil|2 йил|2 года|2 years')+'</option><option value=3>'+t('3 yil|3 йил|3 года|3 years')+'</option></select></label></div>'+
 '<p id=forecastStatus class=fine hidden></p><p id=seriesNote class=fine></p><output id=probe></output><div id=curve></div><details id=projInfo hidden></details>'+
 '<div class=row><small id=matches></small><div class=explorerActions><button id=copyView type=button aria-describedby=viewStatus>'+t('Ko‘rinish havolasini nusxalash|Кўриниш ҳаволасини нусхалаш|Скопировать ссылку на выборку|Copy view link')+'</button><button id=selectionReportBtn type=button>'+t('Hisobot|Ҳисобот|Отчёт|Download report')+'</button><a id=saveRows>↓ CSV</a><a id=saveJson>↓ JSON</a></div></div>'+
 '<small id=viewStatus role=status></small><input id=viewUrl readonly hidden aria-label="'+t('Ko‘rinish havolasi|Кўриниш ҳаволаси|Ссылка на выборку|View link')+'">'+
 '<details id=viewSources><summary>'+t('Tanlangan ma’lumotlar manbalari|Танланган маълумотлар манбалари|Источники выбранных данных|Sources for this view')+'</summary><ul></ul></details>'+
 '<details id=viewTable><summary>'+t('Jadvalni ko‘rish|Жадвални кўриш|Показать таблицу|View data table')+'</summary>'+
 '<div class=scrollData tabindex=0><table><thead></thead><tbody></tbody></table></div></details>'
 const pick=get('seriesPick'),place=get('placePick'),from=get('rangeFrom'),to=get('rangeTo'),metric=get('graphMode')
 if(!Object.hasOwn(names,s.key)){s.key='monthly';if(initialViewRange?.to<'2019-01')initialViewRange=null}
 const countries=d.countries_csv.trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
 let rows=[],share=false,description='',measure='',delta=''
 const palette=['#2F5DA8','#A32D48','#5B9BD5','#3E4B5E','#6742ab']
 const compareLabel=t('Mamlakatlarni taqqoslash|Мамлакатларни таққослаш|Сравнить страны|Compare countries')
 root.querySelectorAll('[data-exp-dir]').forEach(btn=>btn.onclick=()=>switchSeries(scopeOf(s.key),btn.dataset.expDir))
 root.querySelectorAll('[data-exp-scope]').forEach(btn=>btn.onclick=()=>switchSeries(btn.dataset.expScope,directionOf(s.key)))
 get('compareBtn').onclick=()=>{
  s.compare=!s.compare;s.relative=true;s.metric=1
  s.start=s.end=null
  if(s.compare&&!modes.includes(s.key))s.key=directionOf(s.key)==='out'?'annual_out':'annual'
  prepare()
 }
 const shareTitle=t('Jamiga nisbatan ulush|Жамига нисбатан улуш|Доля в общем объёме|Share of total')+' (%)'
 const pp=t('Ulush o‘zgarishi (foiz bandi)|Улуш ўзгариши (фоиз банди)|Изменение доли (п. п.)|Share change (pp)')
 function national(key,y){
  if(key==='annual_out')return R.historic_out[y]??d.coverage?.find(r=>r.direction==='out'&&r.period===y+'-FY')?.rounded_usd_million??null
  if(key==='annual'&&R.historic_in[y]!=null)return R.historic_in[y]
  if(key==='half_out')return R.h1Totals?.out[y]??d.coverage?.find(r=>r.direction==='out'&&r.period===y+'-H1')?.rounded_usd_million??null
  if(key==='half'&&R.h1Totals?.in[y]!=null)return R.h1Totals.in[y]
  if(!['annual','half'].includes(key))return null
  const start=(y-2019)*12,n=key==='annual'?12:6
  return start>=0&&start+n<=m.length?sum(m.slice(start,start+n)):null
 }
 function number(v){
  return v==null?'—':share?v.toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}):fmt(v)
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
 function indicators(){
  const scope=scopeOf(s.key),dir=directionOf(s.key)
  pick.innerHTML=directionKeys[scope][dir].map(key=>option(key,periodLabels[key],s.key)).join('')
  root.querySelectorAll('[data-exp-dir]').forEach(btn=>{
   btn.setAttribute('aria-pressed',String(btn.dataset.expDir===dir))
   btn.disabled=!directionKeys[scope][btn.dataset.expDir].length
  })
  root.querySelectorAll('[data-exp-scope]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.expScope===scope)))
 }
 function prepare(){
  if(s.compare&&!modes.includes(s.key))s.key=directionOf(s.key)==='out'?'annual_out':'annual'
  indicators()
  get('compareBtn').textContent=s.compare?t('Bitta mamlakat|Битта мамлакат|Одна страна|Single country'):compareLabel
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
  const seriesTitle=scopeLabels[scopeOf(key)]+' · '+names[key]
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
  if(geo.length){
   for(const [y,,cc,n,,src] of geo)if(cc===s.country)add(y,y,+n,String(+y-1),src)
  }else if(key==='monthly'||key==='quarter'){
   const step=key==='monthly'?1:3
   for(let k=0;k+step<=m.length;k+=step){
    const id=j=>step===1?monthID(j):String(2019+Math.floor(j/12))+'-Q'+(j%12/3+1)
    add(id(k),step===1?date(k):id(k),sum(m.slice(k,k+step)),k>=12?id(k-12):null,[...new Set(d.series.slice(k,k+step).map(x=>x.source))].join('+'))
   }
  }else{
   for(let y=2014;y<=2019+Math.floor(m.length/12);y++){
    const k=(y-2019)*12,inc=R.historic_in[y]??(k>=0&&k+12<=m.length?sum(m.slice(k,k+12)):null),out=national('annual_out',y)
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
  // Monthly model is unchanged. Annual and same-H1 models use each corridor's own published observations.
  const annualModel=d.country_forecasts?.[s.key]?.[modes.includes(s.key)?s.country:'UZ']
  const monthlyModel=s.key==='monthly'?d.forecast:null
  const F=monthlyModel||annualModel, annualProj=Boolean(annualModel)
  const eligible=Boolean(!s.compare&&F&&F.path?.length&&F.last_actual===rows.at(-1)?.id)
  const projOK=eligible&&(!annualProj||s.metric===1)
  const latest=s.end===rows.length-1
  get('projectionTools').hidden=!eligible
  get('projToggle').hidden=!eligible
  get('horizonLabel').hidden=!annualProj||!eligible
  get('horizonPick').value=String(s.horizon)
  get('horizonPick').disabled=!s.projection||!projOK
  get('showProj').checked=s.projection
  get('showProj').disabled=!projOK
  const unavailable=!s.compare&&annualModel?.reason
  const status=get('forecastStatus')
  status.hidden=!(unavailable||(eligible&&(!latest||!projOK)))
  status.textContent=unavailable?
   (annualModel.reason==='stale'?t('Prognoz mavjud emas: so‘nggi ma’lumot juda eski.|Прогноз мавжуд эмас: сўнгги маълумот жуда эски.|Прогноз недоступен: последние данные устарели.|Projection unavailable: latest observations are too old.')+' ('+annualModel.last_actual+')':
    t('Prognoz uchun kamida 5 ta yillik kuzatuv kerak.|Прогноз учун камида 5 та йиллик кузатув керак.|Для прогноза нужно не менее 5 годовых наблюдений.|A projection requires at least five annual observations.')+' ('+annualModel.n+')'):
   !latest?t('Prognoz uchun oxirgi e’lon qilingan davrgacha bo‘lgan oraliqni tanlang.|Прогноз учун охирги эълон қилинган давргача бўлган оралиқни танланг.|Для прогноза выберите диапазон до последнего опубликованного периода.|Extend Through to the latest published period to see the forecast.'):
   !projOK?t('Prognozni ko‘rish uchun AQSH dollaridagi summani tanlang.|Прогнозни кўриш учун АҚШ долларидаги суммани танланг.|Для прогноза выберите сумму в долларах США.|Choose the USD amount display to see annual projections.'):''
  const proj=projOK&&s.projection&&latest?F.path.slice(0,annualProj?s.horizon:F.path.length).map((p,i)=>{
   const k=m.length+i,prior=annualProj?(i?F.path[i-1].median:rows.at(-1).value):(i<12?m[k-12]:F.path[i-12].median)
   const conv=v=>s.metric===1?v:100*(v/prior-1)
   return {id:p.period,label:annualProj?p.period:date(k),k,median:conv(p.median),lo50:conv(p.lo50),hi50:conv(p.hi50),lo80:conv(p.lo80),hi80:conv(p.hi80),raw:p,prior}
  }):[]
  const columns=[periodLabel,measure,t('Bir yil avval|Бир йил аввал|Год назад|Year earlier'),delta]
  get('viewTable').querySelector('thead').innerHTML='<tr>'+columns.map((c,j)=>'<th><button>'+c+(s.sort===j?s.asc?' ↑':' ↓':' ↕')+'</button></th>').join('')+'</tr>'
  get('viewTable').querySelectorAll('th button').forEach((el,j)=>el.onclick=()=>{s.asc=s.sort===j?!s.asc:true;s.sort=j;render(true);get('viewTable').querySelectorAll('th button')[j].focus({preventScroll:true})})
  const grid=get('viewTable').querySelector('table'),lastPositions=motion.positions(grid)
  function dataReference(code){
   return source(code)
  }
  const refs=[...new Set(ordered.flatMap(r=>r.source.split('+')).filter(Boolean))].map(dataReference).filter(Boolean)
  refs.push('<a href="#references">'+t('Barcha asl hisobotlar|Барча асл ҳисоботлар|Все первоисточники|All original reports')+' ↓</a>')
  get('viewSources').querySelector('ul').innerHTML=refs.map(link=>'<li>'+link+'</li>').join('')
  get('viewTable').querySelector('tbody').innerHTML=ordered.map(r=>'<tr data-id="'+r.id+'"><td><button>'+r.label+'</button></td><td>'+number(r.value)+'</td><td>'+number(r.values[2])+'</td><td>'+(r.values[3]>0?'+':'')+number(r.values[3])+'</td></tr>').join('')+
   proj.map(p=>'<tr class=proj data-id="'+p.id+'"><td><button>'+p.label+' · '+t('prognoz|прогноз|прогноз|projection')+'</button></td><td>'+fmt(p.raw.median)+'</td><td>'+fmt(p.prior)+'</td><td>'+(p.prior?(p.raw.median>p.prior?'+':'')+(100*(p.raw.median/p.prior-1)).toFixed(1):'—')+'</td></tr>').join('')
  if(lastPositions)motion.rows(grid,lastPositions)
  const records=ordered.map(r=>({...(proj.length?{status:'published'}:{}),series:s.key,period:r.id,country:r.cc||(place.parentElement.hidden?null:s.country),unit:share?'percent':'USD_million',value:r.value,prior_year:r.values[2],change:r.values[3],change_unit:share?'pp':'percent',source:r.source,...(s.compare&&s.key!=='q1_pct'?{amount_usd_million:r.amount,national_total_usd_million:r.total,share_pct:r.amount!=null&&r.total?100*r.amount/r.total:null}:{})}))
  for(const p of proj)records.push({status:'model_projection',series:s.key,period:p.id,country:annualProj&&modes.includes(s.key)?s.country:null,unit:'USD_million',value:p.raw.median,prior_year:p.prior,change:p.prior?Math.round(1000*(p.raw.median/p.prior-1))/10:null,change_unit:'percent',source:annualProj?'RemitWatch damped corridor model':'RemitWatch model combination',lo80:p.raw.lo80,hi80:p.raw.hi80,lo50:p.raw.lo50,hi50:p.raw.hi50})
  const stamp={dataset_version:d.audit.version.slice(0,12),generated_utc:new Date().toISOString().slice(0,19)+'Z'}
  records.forEach(r=>Object.assign(r,stamp))
  const cols=[...new Set(records.flatMap(Object.keys))]
  const csv=[cols,...records.map(r=>cols.map(c=>r[c]??''))].map(r=>r.join(',')).join('\r\n')
  for(const [id,ext,content] of [['saveRows','csv',csv],['saveJson','json',JSON.stringify(records,null,2)]]){
   get(id).download=['RemitWatch',s.key,share?'share':'usd',s.compare?s.places.join("-"):records[0].country,data[0].id,data.at(-1).id,proj.length?'with-projection':null].filter(Boolean).join('-')+'.'+ext
   get(id).href='data:'+(ext==='csv'?'text/csv':'application/json')+';charset=utf-8,'+encodeURIComponent(content)
  }
  const codes=s.compare?s.places.slice():[place.parentElement.hidden?null:s.country]
  const groupData=codes.map((cc,j)=>({cc,name:cc?country(cc):scopeLabels[scopeOf(s.key)],rows:data.map(r=>{const a=s.compare?r.items[j]:r;return {id:r.id,display:a.values[s.metric],value:a.value,prior:a.values[2],change:a.values[3]}})}))
  const ctx={key:s.key,description,periods:data.map(r=>r.id),groups:groupData,metricUnit:s.metric===3?(share?'pp':'%'):measure,metricLabel:metric.selectedOptions[0]?.textContent||measure,share,amount:s.metric===1&&!share,proj:s.metric===1&&!share?proj:[],refs,url:viewLink(),unit,model:F}
  get('selectionReportBtn').onclick=()=>openSelection(ctx)
  if(customDeep){customDeep=false;openSelection(ctx,viewParams.get('format')||'executive')}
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
  const time=data.map((r,j)=>r.id.length===4?Number(r.id):j).concat(proj.map((p,i)=>annualProj?Number(p.id):data.length+i))
  const x=j=>time.length===1?(left+right)/2:left+(right-left)*(time[j]-time[0])/(time.at(-1)-time[0]),y=v=>18+(max-v)*162/span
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
  const info=get('projInfo')
  info.hidden=!proj.length
  if(!proj.length)info.open=false
  info.innerHTML=proj.length?'<summary>'+t('Prognoz tafsilotlari (rasmiy prognoz emas)|Прогноз тафсилотлари (расмий прогноз эмас)|Подробности прогноза (неофициальный прогноз)|Forecast details (not an official forecast)')+'</summary><div class=proj-body>'+(annualProj?annualNote(F,proj):projNote(F))+'</div>':''
  show(sortOnly?+graph.getAttribute('aria-valuenow'):data.length-1)
 }
 get('showProj').onchange=e=>{s.projection=e.target.checked;render()}
 get('horizonPick').onchange=e=>{s.horizon=+e.target.value;render()}
 function annualNote(F,path){
  const p=path.at(-1),period=s.key.startsWith('half')?firstHalf+' '+p.id:p.id
  return '<div class=forecast-summary><div><small>'+t('Model prognozi|Модель прогнози|Модельный прогноз|Model projection')+' · '+period+'</small><strong>'+fmt(p.raw.median)+' '+unit+'</strong><small>'+t('80% taxminiy oraliq|80% тахминий оралиқ|Ориентир 80%|Illustrative 80% range')+': '+fmt(p.raw.lo80)+' – '+fmt(p.raw.hi80)+'</small></div><div><small>'+t('So‘nggi haqiqiy kuzatuv|Сўнгги ҳақиқий кузатув|Последнее наблюдение|Last reported observation')+'</small><strong>'+F.last_actual+' · '+fmt(F.last_value)+' '+unit+'</strong><small>'+F.n+' '+t('kuzatuv|кузатув|наблюдений|observations')+' · '+F.validation_n+' '+t('sinov|синов|проверок|backtests')+'</small></div></div>'+
   '<p class=projLead><b>'+t('Rasmiy prognoz emas.|Расмий прогноз эмас.|Не официальный прогноз.|Not an official forecast.')+'</b> '+t('Uzilgan chiziq — model, rangli sohalar — taxminiy 50% va 80% diapazonlar. Ko‘rsatilgan qiymatlar joriy AQSH dollarida.|Узилган чизиқ — модель, рангли соҳалар — тахминий 50% ва 80% диапазонлар. Қийматлар жорий АҚШ долларида.|Пунктир — модель, цветные области — ориентировочные диапазоны 50% и 80%. Значения в текущих долларах США.|Dashed line is the model; shaded bands are illustrative 50% and 80% ranges. Amounts are in current USD.')+'</p>'+
   (F.limited?'<p class=fine>'+t('Qator qisqa: uzoq muddatli prognoz ayniqsa noaniq.|Қатор қисқа: узоқ муддатли прогноз айниқса ноаниқ.|Ряд короткий: долгосрочный прогноз особенно неопределён.|Short series: long-horizon projections are especially uncertain.')+'</p>':'')+
   '<details class=forecast-method><summary>'+t('Metodika va cheklovlar|Методика ва чекловлар|Методика и ограничения|Method and limitations')+'</summary><p>'+t('Model oxirgi kuzatuv darajasi va so‘nuvchi log-trendni teng vaznda birlashtiradi. Trend Theil–Sen medianasi asosida baholanadi; yo‘q yillar to‘ldirilmaydi. Davrlar orasidagi haqiqiy vaqt hisobga olinadi. Model xatolari ketma-ket tarixiy sinovlar orqali o‘lchanadi. Diapazonlar ufq oshishi bilan kengayadi; ular kafolatlangan ehtimollik chegaralari emas. Mamlakat prognozlari mustaqil hisoblanadi va milliy prognozga yig‘ilmaydi.|Модель охирги кузатув даражаси ва сўнувчи лог-трендни тенг вазнда бирлаштиради. Тренд Theil–Sen медианаси асосида баҳоланади; йўқ йиллар тўлдирилмайди. Даврлар орасидаги ҳақиқий вақт ҳисобга олинади. Модель хатолари кетма-кет тарихий синовлар орқали ўлчанади. Диапазонлар уфқ ошиши билан кенгаяди; улар кафолатланган эҳтимоллик чегаралари эмас. Мамлакат прогнозлари мустақил ҳисобланади ва миллий прогнозга йиғилмайди.|Модель с равными весами сочетает последнее наблюдение и затухающий лог-тренд по медиане Тейла–Сена. Пропущенные годы не заполняются; учитывается фактический интервал. Ошибки оцениваются последовательной ретроспективной проверкой; диапазоны расширяются с горизонтом и не являются гарантированными вероятностными границами. Прогнозы стран независимы и не суммируются в национальный прогноз.|The model equally blends persistence and a damped log trend estimated using Theil–Sen median slopes. Missing years are not filled; elapsed time is used. Errors are measured by rolling historical backtests. Ranges widen with the horizon and are not guaranteed probability bounds. Country projections are independent and do not add up to the national projection.')+'</p><p>'+t('Diapazonlar o‘tgan sinovlarning taxminan 80% i ichiga tushishi uchun 1,5 baravar kengaytirilgan. Kombinatsiya oddiy takrorlashdan aniqroq emas; faqat 3 yilgacha bo‘lgan ufqni sinash mumkin. Joriy yil uchun milliy ko‘rsatkich oylik modeldan olinadi.|Диапазонлар ўтган синовларнинг тахминан 80% ичига тушиши учун 1,5 баравар кенгайтирилган. Комбинация оддий такрорлашдан аниқроқ эмас; фақат 3 йилгача бўлган уфқни синаш мумкин. Жорий йил учун миллий кўрсаткич ойлик моделдан олинади.|Интервалы расширены в 1,5 раза, чтобы около 80% прошлых результатов попадало внутрь. Комбинация не точнее простого повторения; проверить можно лишь горизонт до 3 лет. Национальный показатель для текущего года берётся из месячной модели.|Ranges are scaled by 1.5 so that about 80% of past outcomes fell inside. The blend is not more accurate than simple persistence, and only horizons up to three years can be tested. The national figure for the current year comes from the monthly model.')+'</p><p>'+t('Log xatosi|Лог хатоси|Логарифмическая ошибка|Backtest log RMSE')+' ≈ '+fmt(F.rmse_log*100)+'% · '+t('Har bir yangi nashrda qayta hisoblanadi.|Ҳар бир янги нашрда қайта ҳисобланади.|Пересчитывается при обновлении данных.|Recomputed with every data update.')+'</p></details>'
 }
 function projNote(F){
  const a=F.accuracy,pc=v=>v==null?'—':v.toFixed(1)+'%',bn=v=>fmt(Math.round(v/100)/10)
  const names={benchmark:t('Mavsumiy benchmark|Мавсумий бенчмарк|Сезонный бенчмарк|Seasonal benchmark'),statespace:t('Dinamik holat-fazo modeli|Динамик ҳолат-фазо модели|Динамическая модель состояний|Dynamic state-space model'),combined:t('Kombinatsiya (saytda)|Комбинация (сайтда)|Комбинация (на сайте)|Combination (shown)')}
  const w=F.path[0].weights
  return '<p class=projLead><b>'+t('Faqat prognoz maqsadida.|Фақат прогноз мақсадида.|Только для оценки перспектив.|For projection purposes only.')+'</b> '+
   t('Bu Markaziy bank yoki IMRS prognozi emas: ikki model natijasining teng vaznli o‘rtachasi. Qorong‘i soha — 50%, och soha — 80% ehtimollik oralig‘i.|Бу Марказий банк ёки IMRS прогнози эмас: икки модель натижасининг тенг вазнли ўртачаси. Қоронғи соҳа — 50%, оч соҳа — 80% эҳтимоллик оралиғи.|Это не прогноз ЦБ или IMRS, а равновзвешенное среднее двух моделей. Тёмная полоса — 50%-й интервал, светлая — 80%-й.|Not a Central Bank or IMRS forecast: an equal-weight average of two models. The darker band is the 50% interval, the lighter one 80%.')+'</p>'+
   (F.totals.length?'<p class=projTotals>'+F.totals.map(r=>'<span><b>'+r.year+'</b> '+(r.actual_months?t(`(${r.actual_months} oy haqiqiy)|(${r.actual_months} ой ҳақиқий)|(${r.actual_months} мес. факт)|(${r.actual_months} months actual)`):'')+' ≈ '+bn(r.median)+' '+t('mlrd dollar|млрд доллар|млрд долл.|bn USD')+' <small>(80%: '+bn(r.lo80)+'–'+bn(r.hi80)+')</small></span>').join('')+'</p>':'')+
   '<details><summary>'+t('Modellar va ularning aniqligi|Моделлар ва уларнинг аниқлиги|Модели и их точность|Models and their accuracy')+'</summary>'+
   '<div class=scrollData><table class=projTable><thead><tr><th>'+t('Model|Модель|Модель|Model')+'</th><th>'+t('Vazn (1 oy)|Вазн (1 ой)|Вес (1 мес.)|Weight (1 month)')+'</th>'+[1,3,6,12].map(h=>'<th>'+t(`Xato, ${h} oy|Хато, ${h} ой|Ошибка, ${h} мес.|Error, ${h} mo`)+'</th>').join('')+'</tr></thead><tbody>'+
   ['benchmark','statespace','combined'].map(k=>'<tr'+(k==='combined'?' class=best':'')+'><td>'+names[k]+'</td><td>'+(k==='combined'?'1.00':w[k]!=null?w[k].toFixed(2):'—')+'</td>'+[1,3,6,12].map(h=>'<td>'+pc(a[k][h])+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'+
   '<p class=fine>'+t(`Xato — ${F.first_origin} dan beri har oy qayta baholangan modellarning haqiqiy natijadan o‘rtacha kvadratik log-chetlanishi (taxminan foizda); vaznlar tanlab olinmagani uchun baho oldindan ko‘rish ma’lumotisiz. Modellar 2023-yil yanvardan (2022-yilgi keskin o‘sish va pasayishdan keyin) mavsumiy tozalangan qatorda baholanadi. Benchmark — o‘tgan yilning shu oyi × so‘nggi 12 oylik o‘sish. Holat-fazo modeli — so‘nuvchi trendli Kalman filtri. Ikkalasi qarama-qarshi yo‘nalishda xato qiladi (benchmark pastroq, holat-fazo yuqoriroq baholaydi), shuning uchun teng vaznli o‘rtacha aniqroq. BVAR va MIDAS sinovda aniqlikni oshirmagani uchun olib tashlangan. Sinovlar soni kam (${F.origins} boshlang‘ich nuqta), shu sababli aniqlik ko‘rsatkichlari taxminiy.|Хато — ${F.first_origin} дан бери ҳар ой қайта баҳоланган моделларнинг ҳақиқий натижадан ўртача квадратик лог-четланиши (тахминан фоизда); вазнлар танлаб олинмагани учун баҳо олдиндан кўриш маълумотисиз. Моделлар 2023 йил январдан (2022 йилги кескин ўсиш ва пасайишдан кейин) мавсумий тозаланган қаторда баҳоланади. Бенчмарк — ўтган йилнинг шу ойи × сўнгги 12 ойлик ўсиш. Ҳолат-фазо модели — сўнувчи трендли Калман фильтри. Иккаласи қарама-қарши йўналишда хато қилади (бенчмарк пастроқ, ҳолат-фазо юқорироқ баҳолайди), шунинг учун тенг вазнли ўртача аниқроқ. BVAR ва MIDAS синовда аниқликни оширмагани учун олиб ташланган. Синовлар сони оз (${F.origins} бошланғич нуқта), шу сабабли аниқлик кўрсаткичлари тахминий.|Ошибка — среднеквадратичное лог-отклонение (≈ в процентах) от факта для моделей, переоцениваемых каждый месяц с ${F.first_origin}; веса не подбирались, поэтому оценка не использует будущую информацию. Модели оцениваются с января 2023 г. (после всплеска и спада 2022 г.) по сезонно сглаженному ряду. Бенчмарк — тот же месяц прошлого года × рост за последние 12 месяцев. Модель состояний — фильтр Калмана с затухающим трендом. Они ошибаются в противоположные стороны (бенчмарк занижает, модель состояний завышает), поэтому равновзвешенное среднее точнее. BVAR и MIDAS исключены: в ретротесте они не повысили точность. Тестов мало (${F.origins} исходных точек), поэтому показатели точности ориентировочные.|Error is the root-mean-square log deviation from the outcome (≈ percent) for models re-estimated every month since ${F.first_origin}; no weights were fitted, so the figures contain no look-ahead. Models are estimated from January 2023 (after the 2022 surge and reversal) on seasonally adjusted inflows. The benchmark is the same month last year × the latest 12-month growth. The state-space model is a Kalman filter with a damped trend. They err in opposite directions (the benchmark under-predicts, the state-space model over-predicts), so the equal-weight average is more accurate. A BVAR and a MIDAS nowcast were removed because they added no out-of-sample accuracy. Only ${F.origins} rolling origins are available, so accuracy figures are indicative.`)+' '+t('Ma’lumotlar|Маълумотлар|Данные|Data')+': '+F.last_actual+'</p></details>'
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
 function viewLink(){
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
  if(s.horizon!==3)url.searchParams.set('horizon',String(s.horizon))
  url.searchParams.set('lang',lang.value)
  return url
 }
 function openSelection(ctx,format='executive'){
  if(!['executive','analytical','forecast'].includes(format)||format==='forecast'&&!ctx.proj.length)format='executive'
  const url=new URL(ctx.url);url.searchParams.set('report','custom');if(format!=='executive')url.searchParams.set('format',format)
  const box=document.getElementById('reportbox')
  history.replaceState(null,'',url)
  const options=['executive','analytical','forecast'].map(f=>'<option value="'+f+'"'+(f===format?' selected':'')+(f==='forecast'&&!ctx.proj.length?' disabled':'')+'>'+reportFormatLabel(f)+'</option>').join('')
  box.innerHTML='<div class=dialogtools><label class=report-format>'+t('Hisobot turi|Ҳисобот тури|Тип отчёта|Report format')+'<select id=reportFormat>'+options+'</select></label><button id=briefPrint>'+t('PDF saqlash|PDF сақлаш|Сохранить PDF|Save PDF')+'</button><button id=shareLink>'+t('Havola|Ҳавола|Ссылка|Link')+'</button><button id=dismiss>'+t('Yopish|Ёпиш|Закрыть|Close')+' ×</button></div>'+selectionReport(ctx,format)
  if(!box.open)box.showModal()
  box.scrollTop=0
  document.title='RemitWatch UZ · '+ctx.periods[0]+' – '+ctx.periods.at(-1)+' · '+reportFormatLabel(format)
  box.querySelector('#reportFormat').onchange=e=>openSelection(ctx,e.target.value)
  box.querySelector('#briefPrint').onclick=()=>print()
  box.querySelector('#shareLink').onclick=async()=>{try{await navigator.clipboard.writeText(url.href);box.querySelector('#shareLink').textContent=t('Nusxalandi|Нусхаланди|Скопировано|Copied')}catch{prompt('URL',url.href)}}
  box.querySelector('#dismiss').onclick=()=>box.close()
  box.onclose=()=>{if(box.open)return;document.title='RemitWatch UZ';history.replaceState(null,'',ctx.url)}
 }
 get('copyView').onclick=async()=>{
  const url=viewLink()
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
