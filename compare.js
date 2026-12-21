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
