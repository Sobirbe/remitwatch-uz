// Independent, rule-based analysis of the selected month.
// Every statement is computed from the published series; no causes are inferred and nothing is forecast.
function analysis(date,months){
 const T=(...a)=>a[lang.selectedIndex]
 const k=i,mm=k%12,y=2019+Math.floor(k/12)
 const unit=t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
 const mn=t('mln dollar|млн доллар|млн долл.|million dollars')
 const money=n=>fmt(Math.round(n))+' '+unit
 const pp=x=>signed(Math.round(x*10)/10)+t(' f.b.| ф.б.| п.п.| pp')
 const p1=x=>x==null?'—':percent(Math.round(x*10)/10)
 const s12=j=>j>=11?sum(m.slice(j-11,j+1)):null
 const yoy=growth(k),dAbs=k>=12?m[k]-m[k-12]:null
 const ytdNow=sum(m.slice(k-mm,k+1)),ytdPrev=k>=12?sum(m.slice(k-mm-12,k-11)):null
 const ytdG=ytdPrev?100*(ytdNow/ytdPrev-1):null
 const r3=rolling(k),r12=k>=23?100*(s12(k)/s12(k-12)-1):null
 const block=(title,body)=>'<article class=analysisBlock><h3>'+title+'</h3>'+body+'</article>'
 const list=items=>'<ul>'+items.filter(Boolean).map(x=>'<li>'+x+'</li>').join('')+'</ul>'

 // overall state
 let badge='',tone=''
 if(yoy!=null){
  if(yoy<0){badge=t('Pasayish|Пасайиш|Снижение|Decline');tone='down'}
  else if(ytdG!=null&&mm>0&&yoy<ytdG-1){badge=t('O‘sish sekinlashmoqda|Ўсиш секинлашмоқда|Рост замедляется|Growth slowing');tone='slow'}
  else if(ytdG!=null&&mm>0&&yoy>ytdG+1){badge=t('O‘sish tezlashmoqda|Ўсиш тезлашмоқда|Рост ускоряется|Growth accelerating');tone='up'}
  else{badge=t('Barqaror o‘sish|Барқарор ўсиш|Устойчивый рост|Steady growth');tone='up'}
 }

 // 1. key findings
 const same=[];for(let j=mm;j<=k;j+=12)same.push(m[j])
 const rank=same.filter(v=>v>m[k]).length+1
 const peak=Math.max(...m.slice(0,k+1)),peakAt=m.indexOf(peak)
 let streak=0
 const dir=Math.sign(yoy||0)
 for(let j=k;dir&&j>=12&&Math.sign(growth(j))===dir;j--)streak++
 const key=[]
 key.push(yoy==null
  ?T(`Oy davomida ${money(m[k])} kelib tushdi.`,`Ой давомида ${money(m[k])} келиб тушди.`,`За месяц поступило ${money(m[k])}.`,`Inflows for the month were ${money(m[k])}.`)
  :T(`Oy davomida ${money(m[k])} kelib tushdi — o‘tgan yilning shu oyiga nisbatan ${p1(yoy)} (${signed(dAbs)} ${mn}).`,
     `Ой давомида ${money(m[k])} келиб тушди — ўтган йилнинг шу ойига нисбатан ${p1(yoy)} (${signed(dAbs)} ${mn}).`,
     `За месяц поступило ${money(m[k])} — ${p1(yoy)} к тому же месяцу прошлого года (${signed(dAbs)} ${mn}).`,
     `Inflows for the month were ${money(m[k])}, ${p1(yoy)} on the same month last year (${signed(dAbs)} ${mn}).`))
 if(mm>0&&ytdG!=null)key.push(T(
  `Yil boshidan buyon jami ${money(ytdNow)}, o‘tgan yilning shu davriga nisbatan ${p1(ytdG)} (${signed(ytdNow-ytdPrev)} ${mn}).`,
  `Йил бошидан буён жами ${money(ytdNow)}, ўтган йилнинг шу даврига нисбатан ${p1(ytdG)} (${signed(ytdNow-ytdPrev)} ${mn}).`,
  `С начала года — ${money(ytdNow)}, ${p1(ytdG)} к тому же периоду прошлого года (${signed(ytdNow-ytdPrev)} ${mn}).`,
  `Year to date: ${money(ytdNow)}, ${p1(ytdG)} on the same period last year (${signed(ytdNow-ytdPrev)} ${mn}).`))
 if(same.length>=3)key.push(rank===1
  ?T('Bu 2019-yildan beri shu kalendar oyi uchun eng yuqori ko‘rsatkich.','Бу 2019 йилдан бери шу календарь ойи учун энг юқори кўрсаткич.','Это самый высокий показатель для этого календарного месяца с 2019 года.','This is the highest value for this calendar month since 2019.')
  :T(`2019-yildan beri shu kalendar oyi bo‘yicha ${same.length} yil ichida ${rank}-o‘rinda.`,`2019 йилдан бери шу календарь ойи бўйича ${same.length} йил ичида ${rank}-ўринда.`,`Среди ${same.length} лет с 2019 года — ${rank}-е место для этого календарного месяца.`,`It ranks #${rank} of ${same.length} years for this calendar month since 2019.`))
 key.push(m[k]===peak&&k>0
  ?T('Bu 2019-yildan beri eng yuqori oylik tushum.','Бу 2019 йилдан бери энг юқори ойлик тушум.','Это рекордный месячный приток с 2019 года.','This is the highest monthly inflow since 2019.')
  :k>0?T(`Bu tarixiy oylik maksimumning (${date(peakAt)}, ${money(peak)}) ${fmt(Math.round(100*m[k]/peak))} foiziga teng.`,
     `Бу тарихий ойлик максимумнинг (${date(peakAt)}, ${money(peak)}) ${fmt(Math.round(100*m[k]/peak))} фоизига тенг.`,
     `Это ${fmt(Math.round(100*m[k]/peak))}% от исторического месячного максимума (${date(peakAt)}, ${money(peak)}).`,
     `That is ${fmt(Math.round(100*m[k]/peak))}% of the monthly record (${date(peakAt)}, ${money(peak)}).`):'')
 if(streak>=2)key.push(dir>0
  ?T(`Yillik o‘sish ketma-ket ${streak} oydan beri ijobiy.`,`Йиллик ўсиш кетма-кет ${streak} ойдан бери ижобий.`,`Рост год к году держится ${streak} мес. подряд.`,`Year-on-year growth has been positive for ${streak} consecutive months.`)
  :T(`Tushum ketma-ket ${streak} oydan beri o‘tgan yil darajasidan past.`,`Тушум кетма-кет ${streak} ойдан бери ўтган йил даражасидан паст.`,`Поступления ниже прошлогоднего уровня ${streak} мес. подряд.`,`Inflows have been below year-earlier levels for ${streak} consecutive months.`))

 // 2. trend and momentum
 let trend=''
 if(r12!=null){
  trend+='<p>'+T(`So‘nggi 12 oy jami: ${money(s12(k))}; bir yil oldingiga nisbatan ${p1(r12)}.`,`Сўнгги 12 ой жами: ${money(s12(k))}; бир йил олдингига нисбатан ${p1(r12)}.`,`Сумма за последние 12 месяцев: ${money(s12(k))}; ${p1(r12)} к тем же 12 месяцам годом ранее.`,`Trailing 12-month total: ${money(s12(k))}, ${p1(r12)} on a year earlier.`)+'</p>'
  if(r3!=null){
   const gap=r3-r12
   trend+='<p>'+T(`So‘nggi 3 oyda yillik o‘sish ${p1(r3)}.`,`Сўнгги 3 ойда йиллик ўсиш ${p1(r3)}.`,`За последние 3 месяца рост год к году ${p1(r3)}.`,`Over the last three months, growth was ${p1(r3)} year on year.`)+
    (gap<-2?T(' Bu 12 oylik sur’atdan past — impuls susaymoqda.',' Бу 12 ойлик суръатдан паст — импульс сусаймоқда.',' Это ниже 12-месячного темпа — импульс ослабевает.',' That is below the 12-month pace, so momentum is fading.')
    :gap>2?T(' Bu 12 oylik sur’atdan yuqori — impuls kuchaymoqda.',' Бу 12 ойлик суръатдан юқори — импульс кучаймоқда.',' Это выше 12-месячного темпа — импульс усиливается.',' That is above the 12-month pace, so momentum is building.')
    :T(' Bu 12 oylik sur’atga yaqin.',' Бу 12 ойлик суръатга яқин.',' Это близко к 12-месячному темпу.',' That is close to the 12-month pace.'))+'</p>'
  }
  const from=Math.max(11,k-35),line=[];for(let j=from;j<=k;j++)line.push(s12(j))
  trend+=spark(line,'#1B3867')+'<div class=row><small>'+date(from)+'</small><small>'+t('12 oylik jami|12 ойлик жами|Сумма за 12 мес.|12-month total')+'</small><small>'+date(k)+'</small></div>'
 }else trend='<p>'+t('12 oylik taqqoslash uchun ma’lumot yetarli emas.|12 ойлик таққослаш учун маълумот етарли эмас.|Недостаточно данных для 12-месячного сравнения.|Not enough data for a 12-month comparison.')+'</p>'

 // 3. seasonality (ratio to calendar-year mean; 2020 and 2022 excluded as shock years)
 const excluded=[2020,2022].filter(v=>v<y)
 let years=[];for(let v=2019;v<y;v++)if(!excluded.includes(v))years.push(v)
 let season=''
 if(years.length>=2&&k>=12){
  const sf=Array.from({length:12},(_,c)=>years.reduce((a,v)=>{const row=m.slice((v-2019)*12,(v-2019)*12+12);return a+row[c]/(sum(row)/12)},0)/years.length)
  const typical=100*(sf[mm]-1),actual=100*(m[k]/(s12(k)/12)-1)
  const prevC=(mm+11)%12,raw=100*(m[k]/m[k-1]-1),sa=100*((m[k]/sf[mm])/(m[k-1]/sf[prevC])-1)
  season='<p>'+T(`Odatda bu oydagi tushum yillik oylik o‘rtachadan ${p1(typical)} farq qiladi; bu yil — ${p1(actual)} (so‘nggi 12 oy o‘rtachasiga nisbatan).`,
   `Одатда бу ойдаги тушум йиллик ойлик ўртачадан ${p1(typical)} фарқ қилади; бу йил — ${p1(actual)} (сўнгги 12 ой ўртачасига нисбатан).`,
   `Обычно поступления в этом месяце отклоняются от среднемесячного уровня года на ${p1(typical)}; в этом году — ${p1(actual)} (к среднему за последние 12 месяцев).`,
   `This month typically runs ${p1(typical)} against the year’s monthly average; this year it ran ${p1(actual)} against the trailing 12-month average.`)+'</p><p>'+
   T(`Mavsumiylikdan tozalangan holda oldingi oyga nisbatan o‘zgarish: ${p1(sa)} (xom ko‘rsatkich: ${p1(raw)}).`,
   `Мавсумийликдан тозаланган ҳолда олдинги ойга нисбатан ўзгариш: ${p1(sa)} (хом кўрсаткич: ${p1(raw)}).`,
   `С поправкой на сезонность изменение к предыдущему месяцу: ${p1(sa)} (без поправки: ${p1(raw)}).`,
   `Adjusted for seasonality, the change on the previous month was ${p1(sa)} (unadjusted: ${p1(raw)}).`)+'</p><p class=fine>'+
   T(`Mavsumiy omillar ${years.join(', ')}-yillar bo‘yicha hisoblangan`,`Мавсумий омиллар ${years.join(', ')} йиллар бўйича ҳисобланган`,`Сезонные коэффициенты рассчитаны по ${years.join(', ')} гг.`,`Seasonal factors use ${years.join(', ')}`)+
   (excluded.length?'; '+excluded.map(v=>v+' ('+(v===2020?t('pandemiya|пандемия|пандемия|pandemic'):t('keskin o‘sish|кескин ўсиш|резкий всплеск|surge'))+')').join(', ')+' '+t('chiqarib tashlangan.|чиқариб ташланган.|исключены.|excluded.'):'.')+'</p>'
 }else season='<p>'+t('Mavsumiylikni baholash uchun yetarli to‘liq yil yo‘q.|Мавсумийликни баҳолаш учун етарли тўлиқ йил йўқ.|Недостаточно полных лет для оценки сезонности.|Not enough complete years to estimate seasonality.')+'</p>'

 // 4. value in soʻm
 let som=''
 const fx=d.uzs||{},now=fx[monthID(k)],before=k>=12?fx[monthID(k-12)]:null
 if(now&&before){
  const trn=m[k]*now/1e6,uzsG=100*((m[k]*now)/(m[k-12]*before)-1),dep=100*(now/before-1)
  som='<p>'+T(`Oy oxiridagi rasmiy kurs bo‘yicha tushum ${fmt(Math.round(trn*10)/10)} trln so‘mga teng (yillik ${p1(uzsG)}). Dollar kursi bir yilda ${p1(dep)} o‘zgargan.`,
   `Ой охиридаги расмий курс бўйича тушум ${fmt(Math.round(trn*10)/10)} трлн сўмга тенг (йиллик ${p1(uzsG)}). Доллар курси бир йилда ${p1(dep)} ўзгарган.`,
   `По официальному курсу на конец месяца это ${fmt(Math.round(trn*10)/10)} трлн сумов (${p1(uzsG)} год к году). Курс доллара за год изменился на ${p1(dep)}.`,
   `At the official month-end rate that is UZS ${fmt(Math.round(trn*10)/10)} trillion (${p1(uzsG)} year on year). The dollar rate moved ${p1(dep)} over the year.`)+'</p>'
 }
 // In rubles: most transfers start in Russia, so the dollar series also reflects ruble/dollar swings.
 const rb=d.rub||{},rNow=rb[monthID(k)],rBefore=k>=12?rb[monthID(k-12)]:null
 if(now&&before&&rNow&&rBefore){
  const bn=m[k]*now/rNow/1e3,rubG=100*((m[k]*now/rNow)/(m[k-12]*before/rBefore)-1),usdG=100*(m[k]/m[k-12]-1)
  const gap=rubG-usdG,why=Math.abs(gap)<1?T('Rubl va dollar bo‘yicha o‘sish deyarli bir xil.','Рубль ва доллар бўйича ўсиш деярли бир хил.','Рост в рублях и долларах почти одинаков.','Growth in rubles and dollars is almost the same.')
   :gap<0?T('Demak, dollardagi o‘sishning bir qismi rublning dollarga nisbatan mustahkamlanishi hisobiga.','Демак, доллардаги ўсишнинг бир қисми рублнинг долларга нисбатан мустаҳкамланиши ҳисобига.','Значит, часть роста в долларах объясняется укреплением рубля к доллару.','So part of the growth in dollars reflects a stronger ruble against the dollar.')
   :T('Demak, rubl dollarga nisbatan zaiflashgani dollardagi o‘sishni kamaytirib ko‘rsatmoqda.','Демак, рубль долларга нисбатан заифлашгани доллардаги ўсишни камайтириб кўрсатмоқда.','Значит, ослабление рубля к доллару занижает рост в долларах.','So a weaker ruble against the dollar makes the dollar growth look smaller.')
  som+='<p>'+T(`Rublda hisoblaganda tushum ≈${fmt(Math.round(bn*10)/10)} mlrd rubl, yillik o‘zgarish ${p1(rubG)} (dollarda ${p1(usdG)}). `,
   `Рублда ҳисоблаганда тушум ≈${fmt(Math.round(bn*10)/10)} млрд рубль, йиллик ўзгариш ${p1(rubG)} (долларда ${p1(usdG)}). `,
   `В рублях поступления составляют ≈${fmt(Math.round(bn*10)/10)} млрд руб., ${p1(rubG)} год к году (в долларах ${p1(usdG)}). `,
   `In rubles, inflows come to ≈RUB ${fmt(Math.round(bn*10)/10)} billion, ${p1(rubG)} year on year (${p1(usdG)} in dollars). `)+why+'</p><p class=fine>'+
   T('Kross-kurs: Markaziy bankning oy oxiridagi dollar va rubl kurslari.','Кросс-курс: Марказий банкнинг ой охиридаги доллар ва рубль курслари.','Кросс-курс по официальным курсам ЦБ доллара и рубля на конец месяца.','Cross rate from the CBU’s official month-end dollar and ruble rates.')+'</p>'
 }

 // 5. outflows and balance
 const out=outYTD(k)
 const balance='<p>'+(out!=null
  ?T(`Yil boshidan chiqim ≈${fmt(Math.round(out/100)/10)} mlrd dollar (Markaziy bank, yaxlitlangan): har 100 dollar kirimga ≈${fmt(Math.round(100*out/ytdNow))} dollar chiqim to‘g‘ri keladi.`,
     `Йил бошидан чиқим ≈${fmt(Math.round(out/100)/10)} млрд доллар (Марказий банк, яхлитланган): ҳар 100 доллар киримга ≈${fmt(Math.round(100*out/ytdNow))} доллар чиқим тўғри келади.`,
     `Отток с начала года ≈${fmt(Math.round(out/100)/10)} млрд долл. (ЦБ, округлено): на каждые 100 долл. притока ≈${fmt(Math.round(100*out/ytdNow))} долл. оттока.`,
     `Outflows year to date were about USD ${fmt(Math.round(out/100)/10)} billion (CBU, rounded): roughly ${fmt(Math.round(100*out/ytdNow))} dollars out for every 100 dollars in.`)
  :t('Bu davr uchun chiqim ma’lumoti e’lon qilinmagan.|Бу давр учун чиқим маълумоти эълон қилинмаган.|Данные об оттоке за этот период не опубликованы.|No outflow figure has been published for this period.'))+'</p>'

 // 6. structure (latest published period up to the selected year, labelled explicitly)
 const structure=[]
 const qYears=Object.keys(R.q1_pct).map(Number).filter(v=>v<=y&&v>=y-1&&R.q1_pct[v-1]?.RU!=null&&R.q1_pct[v]?.RU!=null).sort()
 if(qYears.length){
  const qy=qYears.at(-1),a=R.q1_pct[qy-1].RU,b=R.q1_pct[qy].RU
  structure.push(T(`Rossiya ulushi (I chorak): ${qy-1}-yil ${fmt(a)}%, ${qy}-yil ${fmt(b)}% (${pp(b-a)}).`,`Россия улуши (I чорак): ${qy-1} йил ${fmt(a)}%, ${qy} йил ${fmt(b)}% (${pp(b-a)}).`,`Доля России (I квартал): ${qy-1} г. — ${fmt(a)}%, ${qy} г. — ${fmt(b)}% (${pp(b-a)}).`,`Russia’s share (Q1): ${fmt(a)}% in ${qy-1}, ${fmt(b)}% in ${qy} (${pp(b-a)}).`)+
   (b<a?T(' Boshqa yo‘nalishlar ulushi oshgan.',' Бошқа йўналишлар улуши ошган.',' Доля других направлений выросла.',' Other corridors gained share.'):''))
 }
 const agg=['EU','Europe','Other']
 const hYears=Object.keys(R.half).map(Number).filter(v=>v<=y&&v>=y-1&&R.half[v-1]).sort()
 if(hYears.length){
  const hy=hYears.at(-1),g=Object.entries(R.half[hy]).filter(([cc,v])=>!agg.includes(cc)&&R.half[hy-1][cc]>=20).map(([cc,v])=>[cc,100*(v/R.half[hy-1][cc]-1)]).sort((a,b)=>b[1]-a[1])
  if(g.length){
   const names=g.slice(0,3).map(([cc,v])=>country(cc)+' '+p1(v)).join(', ')
   structure.push(T(`Yanvar–iyun ${hy}: eng tez o‘sgan yo‘nalishlar — ${names}.`,`Январь–июнь ${hy}: энг тез ўсган йўналишлар — ${names}.`,`Январь–июнь ${hy}: быстрее всего росли ${names}.`,`January–June ${hy}: the fastest-growing corridors were ${names}.`))
  }
 }
 const ch=[]
 for(const [yy,v] of Object.entries(R.annual_channels_million))ch.push([yy,+yy,v.map(n=>100*n/sum(v))])
 for(const r of d.coverage||[])if(r.direction==='in'&&/^\d{4}-H1$/.test(r.period)&&r.channel_value_pct)ch.push(['01–06/'+r.period.slice(0,4),+r.period.slice(0,4)+0.5,r.channel_value_pct])
 const pair=(()=>{
  const h=ch.filter(r=>r[1]%1&&Math.floor(r[1])<=y&&Math.floor(r[1])>=y-1).sort((a,b)=>a[1]-b[1]),an=ch.filter(r=>!(r[1]%1)&&r[1]<=y&&r[1]>=y-2).sort((a,b)=>a[1]-b[1])
  const cands=[h.length>1&&[h.at(-2),h.at(-1)],an.length>1&&[an.at(-2),an.at(-1)]].filter(Boolean)
  return cands.sort((a,b)=>b[1][1]-a[1][1])[0]
 })()
 if(pair){
  const [[la,,sa],[lb,,sb]]=pair
  structure.push(T(`P2P (kartadan kartaga) o‘tkazmalar ulushi: ${la} — ${fmt(Math.round(sa[0]*10)/10)}%, ${lb} — ${fmt(Math.round(sb[0]*10)/10)}% (${pp(sb[0]-sa[0])}).`,
   `P2P (картадан картага) ўтказмалар улуши: ${la} — ${fmt(Math.round(sa[0]*10)/10)}%, ${lb} — ${fmt(Math.round(sb[0]*10)/10)}% (${pp(sb[0]-sa[0])}).`,
   `Доля P2P-переводов (с карты на карту): ${la} — ${fmt(Math.round(sa[0]*10)/10)}%, ${lb} — ${fmt(Math.round(sb[0]*10)/10)}% (${pp(sb[0]-sa[0])}).`,
   `Card-to-card (P2P) share: ${fmt(Math.round(sa[0]*10)/10)}% in ${la}, ${fmt(Math.round(sb[0]*10)/10)}% in ${lb} (${pp(sb[0]-sa[0])}).`))
 }
 const structureBody=structure.length?list(structure):'<p>'+t('Bu davr uchun tuzilmaviy ma’lumotlar e’lon qilinmagan.|Бу давр учун тузилмавий маълумотлар эълон қилинмаган.|Структурные данные за этот период не опубликованы.|No structural breakdown has been published for this period.')+'</p>'

 const caveats=list([
  t('Ko‘rsatkich Markaziy bankning transchegaraviy o‘tkazmalar statistikasi; u to‘lov balansidagi shaxsiy pul o‘tkazmalaridan farq qiladi.|Кўрсаткич Марказий банкнинг трансчегаравий ўтказмалар статистикаси; у тўлов балансидаги шахсий пул ўтказмаларидан фарқ қилади.|Показатель — статистика ЦБ по трансграничным переводам; она отличается от личных переводов в платёжном балансе.|The series is CBU cross-border transfers, which differ from balance-of-payments personal remittances.'),
  t('Dollardagi o‘zgarish rubl kursi kabi valyuta omillarini ham aks ettiradi; bu tahlil ularni ajratmaydi.|Доллардаги ўзгариш рубль курси каби валюта омилларини ҳам акс эттиради; бу таҳлил уларни ажратмайди.|Изменения в долларах отражают и валютные факторы, например курс рубля; анализ их не разделяет.|Dollar changes also reflect currency effects such as the ruble rate; this analysis does not separate them.'),
  t('Oylik ma’lumotlar keyinchalik qayta ko‘rib chiqilishi mumkin.|Ойлик маълумотлар кейинчалик қайта кўриб чиқилиши мумкин.|Месячные данные могут пересматриваться.|Monthly figures may be revised.')
 ])

 return '<section id=analysis class=interactive aria-labelledby=analysisTitle><div class=row><h2 id=analysisTitle>'+t('Mustaqil tahlil|Мустақил таҳлил|Независимый анализ|Independent analysis')+' · '+date(k)+'</h2>'+
  (badge?'<span class="analysisBadge '+tone+'">'+badge+'</span>':'')+'<button id=analysisReport type=button>'+t('Hisobotni yuklab olish|Ҳисоботни юклаб олиш|Скачать отчёт|Download report')+' ↓</button></div>'+
  '<div class=analysisGrid>'+
  block(t('Asosiy xulosalar|Асосий хулосалар|Ключевые выводы|Key findings'),list(key))+
  block(t('Dinamika va impuls|Динамика ва импульс|Динамика и импульс|Trend and momentum'),trend)+
  block(t('Mavsumiylik|Мавсумийлик|Сезонность|Seasonality'),season)+
  block(t('Chiqim, saldo va so‘mdagi qiymat|Чиқим, сальдо ва сўмдаги қиймат|Отток, сальдо и стоимость в сумах|Outflows, balance and value in soʻm'),balance+som)+
  block(t('Tuzilma|Тузилма|Структура|Structure'),structureBody)+
  block(t('Cheklovlar|Чекловлар|Ограничения|Caveats'),caveats)+
  '</div></section>'
}
