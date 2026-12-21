function headline(a,b,yr,months,date){
 const mm=i%12, rate=i>=12&&b?100*(a/b-1):null
 const out=outYTD(i)
 const range=(mm?months[0]+'–'+(lang.value==='EN'?months[mm]:months[mm].toLowerCase()):months[0])+' '+yr
 const bn=t('mlrd AQSH dollari|млрд АҚШ доллари|млрд долл. США|USD billion')
 const value=n=>(n/1000).toLocaleString(lang.value==='EN'?'en-US':'ru-RU',{maximumFractionDigits:2,minimumFractionDigits:1})
 const note=t('Bu davr uchun ma’lumot yo‘q|Бу давр учун маълумот йўқ|Нет данных за период|Unavailable for this period')
 const same=t('O‘tgan yilning shu davriga nisbatan|Ўтган йилнинг шу даврига нисбатан|К тому же периоду прошлого года|Same period last year')
 const balance=t('Sof kirim|Соф кирим|Сальдо|Net inflows')
 const monthUnit=t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
 const monthlyComparison=i>=12
  ? '<span><b class="'+(growth(i)<0?'down':'up')+'">'+(growth(i)<0?'↓ ':'↑ ')+percent(growth(i)).replace(/^[+−-]/,'')+'</b> '+t('yillik o‘zgarish|йиллик ўзгариш|год к году|year on year')+'</span>'
  : '<span>'+t('Yillik taqqoslash uchun ma’lumot yo‘q|Йиллик таққослаш учун маълумот йўқ|Нет данных для сравнения год к году|Year-on-year comparison unavailable')+'</span>'
 const latestBrief='?report='+monthID(m.length-1)+'&amp;lang='+lang.value+'#archive'
 const released=d.series[i].release_date
 const releaseDate=released?'<span>'+t('Nashr sanasi|Нашр санаси|Дата публикации|Release date')+' · '+released+'</span>':''
 // Last 12 months as the lead story's picture: the selected month in lapis, the rest in cobalt.
 const short=months.map((x,j)=>months.some((y,q)=>q!==j&&y.slice(0,3)===x.slice(0,3))?x.slice(0,4):x.slice(0,3))
 const k0=Math.max(0,i-11),vals=m.slice(k0,i+1),top=Math.max(...vals)*1.08,W=480,H=150,bw=W/12
 const bars=vals.map((v,j)=>{const h=Math.round(v/top*(H-22)),x=Math.round(j*bw+3),k=k0+j
  return '<rect x="'+x+'" y="'+(H-18-h)+'" width="'+Math.round(bw-6)+'" height="'+h+'" fill="'+(k===i?'#192E53':'#2F5DA8')+'" opacity="'+(k===i?1:.8)+'"><title>'+date(k)+' · '+fmt(v)+'</title></rect>'+
   '<text x="'+Math.round(j*bw+bw/2)+'" y="'+(H-3)+'" text-anchor="middle">'+short[k%12]+'</text>'}).join('')
 const leadChart='<figure class=leadChart><svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+t('So‘nggi 12 oy tushumi|Сўнгги 12 ой тушуми|Поступления за 12 месяцев|Inflows over the last 12 months')+'">'+bars+'</svg><figcaption>'+date(k0)+' – '+date(i)+' · '+monthUnit+'</figcaption></figure>'
 return leadChart+'<section class="monthlyLead" aria-labelledby="monthlyTitle"><h2 id="monthlyTitle">'+
 t('Oylik tushum|Ойлик тушум|Поступления за месяц|Monthly inflows')+' · '+date(i)+'</h2>'+
 '<div class="monthlyAmount"><strong>'+fmt(m[i])+'</strong> <span>'+monthUnit+'</span></div>'+
 '<div class="monthlyChanges">'+monthlyComparison+'</div>'+
 (releaseDate?'<div class=fine>'+releaseDate+'</div>':'')+'</section></div><div class=frontMid>'+
 '<div class=range>'+t('Yil boshidan|Йил бошидан|С начала года|Year to date')+' · '+range+'</div><div class="grid stats">'+
 card(t('Kirim|Кирим|Поступления|Inflows'),value(a),bn)+
 card(t('Chiqim|Чиқим|Отправлено|Outflows'),out==null?'—':'≈'+value(out),out==null?note:bn+' · '+t('Markaziy bank yaxlitlagan|Марказий банк яхлитлаган|округлено ЦБ|rounded by the CBU'))+
 card('<abbr tabindex="0" title="'+t('Kirim va chiqim farqi|Кирим ва чиқим фарқи|Поступления минус выплаты|Inflows minus outflows')+'">'+balance+'</abbr>',out==null?'—':'≈'+value(Math.round((a-out)/100)*100),out==null?note:bn+' · '+t('kirim − chiqim|кирим − чиқим|приток − отток|inflows − outflows'))+
 (routed?'':card(t('Kirim o‘sishi|Кирим ўсиши|Динамика притока|Inflow growth'),percent(rate),same))+'</div>'+
 (routed?'':insight(date))+
 '</div><div class="overviewActions"><a href="#analysis">'+t('Mustaqil tahlil|Мустақил таҳлил|Независимый анализ|Independent analysis')+'</a><a href="#trend">'+t('Oylik dinamikani ko‘rish|Ойлик динамикани кўриш|Динамика по месяцам|View monthly trends')+'</a>'+
 '<a href="#countries">'+t('Mamlakatlarni ko‘rish|Мамлакатларни кўриш|Переводы по странам|Explore countries')+'</a>'+
 '<a href="'+latestBrief+'">'+t('So‘nggi oylik hisobot|Сўнгги ойлик ҳисобот|Последний месячный отчёт|Read the latest brief')+'</a><a href="#history">'+t('Interaktiv statistika va prognoz|Интерактив статистика ва прогноз|Интерактивная статистика и прогноз|Interactive statistics and projection')+'</a></div></div>'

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
  p.onfocus=p.onmouseenter=()=>{mapTip.textContent=msg;setCountryDownload(cc)}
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
 if(tables)tables.innerHTML=disclosure('monthlyTable','Oylik jadval|Ойлик жадвал|Таблица по месяцам|Monthly table',date(0)+' – '+date(i),monthly)+
  disclosure('quarterlyTable','Choraklik tushumlar|Чораклик тушумлар|Поступления по кварталам|Quarterly inflows',unit,quarterly)
}

// Use the most recent published country breakdown within the selected window.
function simplifyHome(){
 const hero=app.querySelector('.hero')
 hero.classList.add('rwSimple')
 hero.querySelectorAll('a[href="#analysis"],a[href="#history"]').forEach(a=>a.remove())
 const chart=hero.querySelector('.leadChart svg'),bars=chart.querySelectorAll('rect')
 chart.setAttribute('role','group')
 bars.forEach((bar,j)=>{
  const k=i-bars.length+1+j
  bar.setAttribute('role','button')
  bar.setAttribute('tabindex','0')
  bar.setAttribute('aria-label',bar.querySelector('title').textContent)
  bar.style.cursor='pointer'
  bar.onclick=()=>{
   i=k;archiveYear=2019+Math.floor(i/12)
   draw();syncUrl()
   app.querySelector('.leadChart rect:last-of-type')?.focus({preventScroll:true})
  }
  bar.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();bar.onclick()}}
 })
 const periods=['annual','half'].flatMap(key=>Object.keys(R[key]).map(year=>({
  year,key,end:(Number(year)-2019)*12+(key==='annual'?11:5)
 }))).filter(x=>x.end<=i).sort((a,b)=>b.end-a.end)
 const geo=periods[0]
 if(!geo)return
 const values=R[geo.key][geo.year]
 const names=Object.entries(values).filter(([cc,v])=>R.names[cc]&&!['EU','Europe','Other'].includes(cc)&&Number.isFinite(v)).sort((a,b)=>b[1]-a[1]).slice(0,3)
 if(!names.length)return
 const period=geo.year+(geo.key==='half'?' · 01–06':' · 01–12')
 const heading=t('Tushumlar mamlakatlar bo‘yicha|Тушумлар мамлакатлар бўйича|Поступления по странам|Inflows by country')
 const unit=t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million')
 hero.querySelector('.frontMid').insertAdjacentHTML('beforeend','<div class="rwOrigins"><strong>'+heading+'</strong><br>'+period+' · '+unit+
 names.map(([cc,n])=>'<span>'+country(cc)+' <b>'+fmt(n)+'</b></span>').join('')+
 (values.RU==null?'<small>'+t('Rossiya bo‘yicha summa yo‘q.|Россия бўйича сумма йўқ.|Нет суммы по России.|Russia amount unavailable.')+'</small>':'')+'</div>')
}
