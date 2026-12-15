function headline(a,b,yr,months,date){
 const mm=i%12, rate=i>=12&&b?100*(a/b-1):null, mom=i?100*(m[i]/m[i-1]-1):null
 const out=({ '2025-06':1200,'2026-06':1300,'2026-09':2000 })[monthID(i)]??(mm===11?R.historic_out[yr]:null)
 const range=(mm?months[0]+'–'+(lang.value==='EN'?months[mm]:months[mm].toLowerCase()):months[0])+' '+yr
 const bn=t('mlrd AQSH dollari|млрд АҚШ доллари|млрд долл. США|USD billion')
 const value=n=>(n/1000).toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{maximumFractionDigits:2,minimumFractionDigits:1})
 const note=t('Bu davr uchun ma’lumot yo‘q|Бу давр учун маълумот йўқ|Нет данных за период|Unavailable for this period')
 const same=t('O‘tgan yilning shu davriga nisbatan|Ўтган йилнинг шу даврига нисбатан|К тому же периоду прошлого года|Same period last year')
 const balance=t('Sof kirim|Соф кирим|Сальдо|Net inflows')
 const monthUnit=t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
 const monthlyComparison=i>=12
  ? '<span><b>'+percent(growth(i))+'</b> '+t('o‘tgan yilning shu oyiga nisbatan|ўтган йилнинг шу ойига нисбатан|к тому же месяцу прошлого года|vs the same month last year')+'</span>'
  : '<span>'+t('Yillik taqqoslash uchun ma’lumot yo‘q|Йиллик таққослаш учун маълумот йўқ|Нет данных для сравнения год к году|Year-on-year comparison unavailable')+'</span>'
 const previousMonth=mom==null?'':'<span><b>'+percent(mom)+'</b> '+t('oldingi oyga nisbatan|олдинги ойга нисбатан|к предыдущему месяцу|vs the previous month')+'</span>'
 const latestBrief='?report='+monthID(m.length-1)+'&amp;lang='+lang.value+'#archive'
 const {source:sourceCode,release_date:released}=d.series[i]
 const selectedSource=source(sourceCode)
 const releaseDate=released?'<span>'+t('Nashr sanasi|Нашр санаси|Дата публикации|Release date')+' · '+released+'</span>':''
 const outflowSource=d.coverage.find(r=>r.direction==='out'&&r.period===yr+(mm===5?'-H1':mm===8?'-9M':''))
 return '<section class="monthlyLead" aria-labelledby="monthlyTitle"><h2 id="monthlyTitle">'+
 t('Oylik tushum|Ойлик тушум|Поступления за месяц|Monthly inflows')+' · '+date(i)+'</h2>'+
 '<div class="monthlyAmount"><strong>'+fmt(m[i])+'</strong> <span>'+monthUnit+'</span></div>'+
 '<div class="monthlyChanges">'+monthlyComparison+previousMonth+'</div>'+
 '<div class="figureSource fine">'+selectedSource+releaseDate+'</div></section>'+
 '<div class=range>'+t('Yil boshidan|Йил бошидан|С начала года|Year to date')+' · '+range+'</div><div class="grid stats">'+
 card(t('Kirim|Кирим|Поступления|Inflows'),value(a),bn)+
 card(t('Chiqim|Чиқим|Отправлено|Outflows'),out==null?'—':'≈'+value(out),out==null?note:bn)+
 card('<abbr tabindex="0" title="'+t('Kirim va chiqim farqi|Кирим ва чиқим фарқи|Поступления минус выплаты|Inflows minus outflows')+'">'+balance+'</abbr>',out==null?'—':'≈'+value(Math.round((a-out)/100)*100),out==null?note:bn)+
 card(t('Kirim o‘sishi|Кирим ўсиши|Динамика притока|Inflow growth'),percent(rate),same)+'</div>'+
 '<div class="figureSource fine"><span>'+t('Kirim: oylik summalar yig‘indisi|Кирим: ойлик суммалар йиғиндиси|Поступления: сумма за месяцы|Inflows: sum of monthly figures')+'</span>'+
 [...new Set(d.series.slice(i-mm,i+1).map(r=>r.source))].map(code=>source(code)).join(' ')+
 (outflowSource?'<span>'+t('Chiqim|Чиқим|Исходящие переводы|Outflows')+'</span>'+source(outflowSource.source,outflowSource.source_url):'')+'</div>'+
 insight(date)+
 '<div class="overviewActions"><a href="#trend">'+t('Oylik dinamikani ko‘rish|Ойлик динамикани кўриш|Динамика по месяцам|View monthly trends')+'</a>'+
 '<a href="#countries">'+t('Mamlakatlarni ko‘rish|Мамлакатларни кўриш|Переводы по странам|Explore countries')+'</a>'+
 '<a href="'+latestBrief+'">'+t('So‘nggi oylik hisobot|Сўнгги ойлик ҳисобот|Последний месячный отчёт|Read the latest brief')+'</a></div>'

}
function worldView(now,share,unit,geo){
 const map=document.querySelector('#world'), out=mode.endsWith('_out')
 map.querySelectorAll('path[data-iso]').forEach(p=>{
  const cc=p.dataset.iso
  p.removeAttribute('tabindex')
  p.removeAttribute('role');p.removeAttribute('aria-label')
  p.onmouseenter=p.onfocus=p.onclick=p.onkeydown=null
  p.setAttribute('class',cc==='UZ'?'home':cc==='RU'&&mode==='half'&&countryYear===2026&&now.RU==null?'missing':'')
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
function arrange(date,unit){
 const by=id=>document.getElementById(id)
 function fold(node,label){
  const box=document.createElement('details')
  box.className='interactive extra'
  node.before(box);box.innerHTML='<summary>'+label+'</summary>';box.append(node)
 }
 const period=t('Davr|Давр|Период|Period')
 const growthLabel=t('Yillik o‘zgarish|Йиллик ўзгариш|Изменение за год|Year-on-year change')
 const columns=[period,unit,growthLabel]
 const monthly=m.slice(0,i+1).map((v,k)=>[date(k),fmt(v),pct(v,m[k-12])]).reverse()
 const quarterly=[]
 for(let k=0;k+2<=i;k+=3){
  const v=sum(m.slice(k,k+3))
  quarterly.unshift([date(k)+' – '+date(k+2),fmt(v),k>=12?pct(v,sum(m.slice(k-12,k-9))):'—'])
 }
 const disclosure=(id,title,range,rows)=>'<details id="'+id+'"><summary>'+t(title)+' <small>'+range+'</small></summary>'+
  (rows.length?'<div class="scrollData" tabindex="0">'+table([columns,...rows])+'</div>':
  '<p>'+t('To‘liq chorak uchun ma’lumot yo‘q.|Тўлиқ чорак учун маълумот йўқ.|Нет данных за полный квартал.|No complete quarter is available.')+'</p>')+'</details>'
 const tables=by('trendTables')
 tables.innerHTML=disclosure('monthlyTable','Oylik jadval|Ойлик жадвал|Таблица по месяцам|Monthly table',date(0)+' – '+date(i),monthly)+
  disclosure('quarterlyTable','Choraklik tushumlar|Чораклик тушумлар|Поступления по кварталам|Quarterly inflows',unit,quarterly)+archiveTable()
 tables.append(by('historicalTotals'))
 fold(by('historicalTotals'),t('Yillik kirim, chiqim va sof kirim|Йиллик кирим, чиқим ва соф кирим|Годовые поступления, выплаты и сальдо|Annual inflows, outflows and balance')+' · 2014–2025')
 by('channels').after(by('warnings'))
 by('warnings').after(by('lab'))
 fold(by('lab'),t('Kengaytirilgan tahlil · yillik oqimlar|Кенгайтирилган таҳлил · йиллик оқимлар|Расширенный анализ · годовые потоки|Advanced analysis · annual flows'))
 const advanced=by('lab').closest('details')
 advanced.after(by('fxContext'),by('shock').closest('details'))
}
