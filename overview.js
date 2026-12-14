function headline(a,b,yr,months,date){
 const mm=i%12, rate=i>=12&&b?100*(a/b-1):null, mom=i?100*(m[i]/m[i-1]-1):null
 const out=({ '2025-06':1200,'2026-06':1300,'2026-09':2000 })[monthID(i)]??(mm===11?R.historic_out[yr]:null)
 const range=(mm?months[0]+'–'+(lang.value==='EN'?months[mm]:months[mm].toLowerCase()):months[0])+' '+yr
 const bn=t('mlrd AQSH dollari|млрд АҚШ доллари|млрд долл. США|USD billion')
 const value=n=>(n/1000).toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{maximumFractionDigits:2,minimumFractionDigits:1})
 const digits=n=>fmt(Math.abs(n))
 function change(v){
  if(Math.abs(v)<.05)return t('o‘zgarmadi|ўзгармади|без изменений|was unchanged')
  const p=digits(v)
  return v>0?t(p+' foizga oshdi|'+p+' фоизга ошди|рост на '+p+'%|rose by '+p+'%'):t(p+' foizga kamaydi|'+p+' фоизга камайди|снижение на '+p+'%|fell by '+p+'%')
 }
 const note=t('Bu davr uchun ma’lumot yo‘q|Бу давр учун маълумот йўқ|Нет данных за период|Unavailable for this period')
 const same=t('O‘tgan yilning shu davriga nisbatan|Ўтган йилнинг шу даврига нисбатан|К тому же периоду прошлого года|Same period last year')
 const balance=t('Sof kirim|Соф кирим|Сальдо|Net inflows')
 const story=t('O‘zbekistonga '+value(a)+' mlrd AQSH dollari kelib tushdi.|Ўзбекистонга '+value(a)+' млрд АҚШ доллари келиб тушди.|В Узбекистан поступило '+value(a)+' млрд долларов США.|Uzbekistan received $'+value(a)+' billion.')
 const title=rate==null?t('Pul o‘tkazmalari|Пул ўтказмалари|Переводы|Transfers'):t('Yil boshidan tushumlar |Йил бошидан тушумлар |С начала года к прошлому году — |Year-to-date inflows ')+change(rate)
 const monthly=mom==null?'':t('O‘tgan oyga nisbatan tushum |Ўтган ойга нисбатан тушум |К предыдущему месяцу — |Compared with the previous month, inflows ')+change(mom)+'.'
 const sentence=lang.value==='UZ'?months[mm]+' oyida '+fmt(m[i])+' mln dollar kelib tushdi. '+monthly:lang.value==='CY'?months[mm]+' ойида '+fmt(m[i])+' млн доллар келиб тушди. '+monthly:date(i)+' · '+fmt(m[i])+(lang.value==='RU'?' млн долл. США. ':' million USD. ')+monthly
 return '<div class=range>'+range+'</div><div class="grid stats">'+
 card(t('Kirim|Кирим|Поступления|Inflows'),value(a),bn)+
 card(t('Chiqim|Чиқим|Отправлено|Outflows'),out==null?'—':'≈'+value(out),out==null?note:bn)+
 card('<abbr tabindex="0" title="'+t('Kirim va chiqim farqi|Кирим ва чиқим фарқи|Поступления минус выплаты|Inflows minus outflows')+'">'+balance+'</abbr>',out==null?'—':'≈'+value(Math.round((a-out)/100)*100),out==null?note:bn)+
 card(t('Kirim o‘sishi|Кирим ўсиши|Динамика притока|Inflow growth'),percent(rate),same)+'</div>'+
 '<div class=story><h2>'+title+'</h2><p>'+story+' '+sentence+'</p>'+insight(date)+'</div>'+
 '<p class=fine>'+t('Manba — O‘zbekiston Respublikasi Markaziy banki|Манба — Ўзбекистон Республикаси Марказий банки|Источник — Центральный банк Узбекистана|Source — Central Bank of Uzbekistan')+' · '+t('Oxirgi ma’lumot|Охирги маълумот|Последние данные|Latest available')+' · '+date(m.length-1)+' · <a href="#sources">'+t('Manbalarni ko‘rish|Манбаларни кўриш|Смотреть источники|View sources')+' ↗</a></p>'+
 (i===92?'<div class=fine>'+t('Oylik tushumlar yig‘indisi 15,17 mlrd dollar. Bir xona aniqligida bu 15,2 mlrd dollar. Chiqim va sof kirim yaxlitlangan.|Ойлик тушумлар йиғиндиси 15,17 млрд доллар. Бир хона аниқлигида бу 15,2 млрд доллар. Чиқим ва соф кирим яхлитланган.|Сумма за девять месяцев округляется с 15,17 до 15,2 млрд долларов. Отток и сальдо округлены.|The monthly sum of $15.17 billion rounds to $15.2 billion. Outflows and net inflows are rounded.')+'</div>':'')
}
function worldView(now,share,unit,geo){
 const map=document.querySelector('#world'), out=mode.endsWith('_out')
 map.querySelectorAll('path[data-iso]').forEach(p=>{
  const cc=p.dataset.iso
  p.removeAttribute('tabindex')
  p.removeAttribute('role');p.removeAttribute('aria-label')
  p.onmouseenter=p.onfocus=p.onclick=p.onkeydown=null
  p.setAttribute('class',cc==='UZ'?'home':cc==='RU'&&now.RU==null?'missing':'')
  if(!R.names[cc]||now[cc]==null)return
  p.setAttribute('class',cc===selected?'chosen':'mapped')
  p.setAttribute('tabindex','0')
  const msg=(out?'UZ → '+country(cc):country(cc)+' → UZ')+' · '+fmt(now[cc])+(share?'%':' '+unit)
  p.setAttribute('aria-label',msg)
  p.setAttribute('role','button')
  p.onfocus=p.onmouseenter=()=>mapTip.textContent=msg
  p.onclick=()=>{selected=cc;geo()}
  p.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();p.onclick()}}
  if(cc===selected)mapTip.textContent=msg
 })
 motion.route(map,out)
 const current=map.querySelector('.chosen')?.getAttribute('aria-label')||origin(selected)+' · '+fmt(now[selected])+(share?'%':' '+unit)
 map.onmouseleave=map.onfocusout=()=>{mapTip.textContent=current}
}
function arrange(date,unit,yr){
 const by=id=>document.getElementById(id)
 function fold(node,label){
  const box=document.createElement('details')
  box.className='interactive extra'
  node.before(box);box.innerHTML='<summary>'+label+'</summary>';box.append(node)
 }
 by('trend').after(by('historicalTotals'))
 fold(by('historicalTotals'),t('Yillik kirim, chiqim va sof kirim|Йиллик кирим, чиқим ва соф кирим|Годовые поступления, выплаты и сальдо|Annual inflows, outflows and balance')+' · 2014–2025')
 const rows=[]
 for(let k=0;k+2<=i;k+=3){
  const v=sum(m.slice(k,k+3))
  rows.unshift([date(k)+' – '+date(k+2),fmt(v),k>=12?pct(v,sum(m.slice(k-12,k-9))):'—'])
 }
 by('trend').insertAdjacentHTML('beforeend','<details class=interactive><summary>'+t('Choraklik kirim|Чораклик кирим|Приток по кварталам|Quarterly inflows')+' · '+unit+'</summary>'+table(rows)+'</details>')
 by('trend').insertAdjacentHTML('beforeend',archiveTable())
 by('channels').after(by('warnings'))
 by('warnings').after(by('lab'))
 fold(by('lab'),t('Kengaytirilgan tahlil · yillik oqimlar|Кенгайтирилган таҳлил · йиллик оқимлар|Расширенный анализ · годовые потоки|Advanced analysis · annual flows'))
 by('warnings').append(by('shock').closest('details'))
 fold(by('warnings').querySelector('.fxbox'),t('Valyuta kurslari|Валюта курслари|Валютные курсы|Exchange rates')+' · 13.11–13.12.2026')
 by('sources').insertAdjacentHTML('afterbegin','<details><summary>'+t('Ma’lumotlar tarixi|Маълумотлар тарихи|Версия данных|Data vintage')+'</summary>'+stamp(i)+'</details>')
}
