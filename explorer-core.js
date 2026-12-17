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

