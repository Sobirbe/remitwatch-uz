function stamp(k){
 const r=d.series[k], labels={
 unspecified:'Maqomi ko‘rsatilmagan|Мақоми кўрсатилмаган|Статус не указан|Status unspecified',
 revised:'Qayta ko‘rilgan|Қайта кўрилган|Пересмотрено|Revised',
 preliminary:'Dastlabki|Дастлабки|Предварительно|Preliminary',
 final:'Yakuniy|Якуний|Итоговые|Final'}
 return ['CBU '+r.source,r.period,t(labels[r.status]),t('E’lon|Эълон|Публикация|Release')+' '+(r.release_date||'—'),
 'FX '+d.meta.fx_date,d.meta.last_synced_at?'UTC '+d.meta.last_synced_at:'',d.commit?'Git '+d.commit:''].filter(Boolean).join(' · ')
}
let clock, labYear=2025
function labView(){
 clearInterval(clock)
 const el=document.querySelector('#lab'),q=id=>el.querySelector('#'+id)
 const title=t('Yillik pul oqimlari|Йиллик пул оқимлари|Годовые потоки|Annual flows')
 const play=t('Boshlash|Бошлаш|Начать|Play'),stop=t('To‘xtatish|Тўхтатиш|Пауза|Pause')
 el.innerHTML='<div class="row labHead"><h2>'+title+'</h2><div class=labTotal><output id=yr></output><span id=labSum></span></div></div>'+
 '<div class=row><select id=flowDir aria-label="'+title+'"><option value=annual>'+t('Kirim|Кирим|Приток|Inflows')+'</option><option value=annual_out>'+t('Chiqim|Чиқим|Отток|Outflows')+'</option></select>'+
 '<select id=measure aria-label="%"><option>USD</option><option>UZS</option><option>YoY %</option></select>'+
 '<button id=back>◀</button><button id=run>'+play+'</button><button id=fwd>▶</button><select id=speed aria-label="×"><option>1</option><option>0.5</option><option>2</option></select></div>'+
 '<input type=range id=scrub min=2014 max=2025 aria-label="'+title+'">'+
 '<small id=unitNote></small><div class=paths><div><h3>'+t('Mavjud mamlakatlar|Мавжуд мамлакатлар|Доступные страны|Reported countries')+'</h3><div id=orig></div></div><div><h3>'+t('Kanallar|Каналлар|Каналы|Channels')+'</h3><div id=rails></div></div></div>'+
 '<output id=detail></output><p><small>'+t('Mamlakatlar qamrovi yilga qarab farq qiladi. Kanallar alohida ko‘rsatilgan.|Мамлакатлар қамрови йилга қараб фарқ қилади. Каналлар алоҳида кўрсатилган.|Охват стран меняется по годам. Каналы показаны отдельно.|Country coverage varies by year. Channels are shown independently.')+'</small></p>'+
 '<details><summary>CBU · FX · '+d.meta.fx_date+'</summary>'+d.rates.map(r=>r.currency+' '+fmt(r.rate_uzs)+' UZS').join(' · ')+'</details>'
 const slider=q('scrub'),run=q('run')
 function pause(){clearInterval(clock);clock=null;run.textContent=play}
 function render(y){
  const out=q('flowDir').value==='annual_out', series=R[q('flowDir').value],years=Object.keys(series)
  slider.max=years.at(-1)
  slider.value=y
  labYear=y=+slider.value
  q('yr').textContent=y
  const mode0=q('measure').value,fx0=d.rates.find(r=>r.currency==='USD').rate_uzs
  const totalOf=yy=>out?R.historic_out[yy]??null:R.historic_in[yy]??(yy>=2019&&(yy-2019)*12+12<=m.length?sum(m.slice((yy-2019)*12,(yy-2019)*12+12)):null)
  const tot=totalOf(y),prevTot=totalOf(y-1)
  const shown=Object.entries(series[y]||{}).filter(([k])=>R.names[k]).reduce((a,[,v])=>a+v,0)
  q('labSum').textContent=tot==null?'':(out?t('Jami chiqim|Жами чиқим|Всего отток|Total outflows'):t('Jami kirim|Жами кирим|Всего приток|Total inflows'))+': '+
   (mode0==='YoY %'?(prevTot?percent(Math.round(1000*(tot/prevTot-1))/10):'—'):fmt(Math.round(tot*(mode0==='USD'?1:fx0)))+' '+(mode0==='USD'?t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million'):t('mln so‘m|млн сўм|млн сумов|million UZS')))+
   (shown&&tot?' · '+t('ro‘yxatdagi mamlakatlar|рўйхатдаги мамлакатлар|страны в списке|listed countries')+' '+fmt(Math.round(100*shown/tot))+'%':'')
  q('back').disabled=y===2014
  q('fwd').disabled=y===+slider.max
  if(q('fwd').disabled)pause()
  const mode=q('measure').value,fx=d.rates.find(r=>r.currency==='USD').rate_uzs
  const units=mode==='UZS'?t('mln so‘m · doimiy kurs|млн сўм · доимий курс|млн сумов · фиксированный курс|million UZS · constant rate')+' '+d.meta.fx_date:mode==='USD'?t('mln AQSH dollari|млн АҚШ доллари|млн долл. США|USD million'):mode
  q('unitNote').textContent=units
  q('detail').textContent=''
  function graph(target,now,prior,names){
   const values=Object.entries(now||{}).filter(([key])=>(names||R.names[key])).map(([k,v])=>[names?names[k]:country(k),mode==='YoY %'?prior?.[k]?100*(v/prior[k]-1):null:v*(mode==='USD'?1:fx),v]).filter(r=>r[1]!=null).sort((a,b)=>b[1]-a[1]).slice(0,6)
   const box=q(target)
   if(!values.length){box.textContent=t('Ma’lumot yo‘q|Маълумот йўқ|Нет данных|No observations');return}
   box.innerHTML='<svg viewBox="0 0 340 '+values.length*48+'"></svg>'
   const max=Math.max(...values.map(r=>r[2])),svg=box.firstChild
   values.forEach(([name,n,v],j)=>{
    const pos=j*48+25,mid=values.length*24,from=out?282:210,to=out?210:282
    const g=document.createElementNS(svg.namespaceURI,'g')
    g.setAttribute('tabindex','0')
    g.innerHTML='<path fill="none" stroke="'+(out?'#98BFE7':'#759CDA')+'" opacity=".8" stroke-width="'+(1+20*v/max)+'" d="M'+from+' '+(out?mid:pos)+' C260 '+(out?mid:pos)+' 260 '+(out?pos:mid)+' '+to+' '+(out?pos:mid)+'"/><text fill="white" font-size="13" y="'+(pos-3)+'"></text><text fill="#96B3E1" font-size="13" y="'+(pos+14)+'"></text>'
    g.children[1].textContent=name
    g.children[2].textContent=fmt(n)+(mode==='YoY %'?'%':'')
    g.onfocus=g.onmouseenter=g.onclick=()=>q('detail').textContent=name+' · '+fmt(n)+' '+units+' · '+fmt(v)+' mln USD'
    svg.append(g)
   })
   const shapes=document.querySelector('.brand .region-shapes')
   const mid=values.length*24
   svg.insertAdjacentHTML('beforeend','<svg class=labUz x="288" y="'+(mid-17)+'" width="50" height="34" viewBox="0 0 320 216.9" aria-label="'+t('O‘zbekiston|Ўзбекистон|Узбекистан|Uzbekistan')+'" role="img">'+(shapes?shapes.innerHTML:'')+'</svg>')
  }
  graph('orig',series[y],series[y-1])
  const c=R.annual_channels_million
  graph('rails',out?null:c[y],c[y-1],['P2P','MTO','SWIFT'])
 }
 function start(){pause();if(labYear===+slider.max)render(2014);run.textContent=stop;clock=setInterval(()=>render(labYear+1),1200/+q('speed').value)}
 run.onclick=()=>clock?pause():start()
 q('speed').onchange=()=>{if(clock)start()}
 slider.oninput=()=>{pause();render(slider.value)}
 q('back').onclick=()=>{pause();render(labYear-1)}
 q('fwd').onclick=()=>{pause();render(labYear+1)}
 q('flowDir').onchange=q('measure').onchange=()=>{pause();render(labYear)}
 render(labYear)
}
