function evidence(){
 const box=document.querySelector('#evidence')
 const amount=t('O‘tkazilgan summa|Ўтказилган сумма|Сумма переводов|Transfer value')
 const count=t('O‘tkazmalar soni|Ўтказмалар сони|Число переводов|Transaction count')
 const persons=t('Pul olganlar soni|Пул олганлар сони|Число получателей|Distinct recipients')
 const senders=t('Pul yuborganlar soni|Пул юборганлар сони|Число отправителей|Distinct senders')
 const women=t('Ayollar ulushi|Аёллар улуши|Доля женщин|Women’s share')
 const avg=t('Bitta o‘tkazmaning o‘rtacha summasi|Битта ўтказманинг ўртача суммаси|Средняя сумма перевода|Average per transfer')
 const title=t('Summa, o‘tkazmalar va odamlar soni|Сумма, ўтказмалар ва одамлар сони|Сумма, число переводов и число людей|Transfer values, transactions and people')
 const direction=r=>r.direction==='in'?t('Kirim|Кирим|Приток|Inflows'):t('Chiqim|Чиқим|Отток|Outflows')
 const options=[...d.coverage].sort((a,b)=>b.period.slice(0,4)-a.period.slice(0,4)||b.period.endsWith('9M')-a.period.endsWith('9M')||a.direction.localeCompare(b.direction))
 box.innerHTML='<summary>'+title+'</summary><p>'+t('Bir kishi bir necha marta pul olishi mumkin. Masalan, bir kishiga uch marta 100 dollardan yuborilsa, jami 300 dollar, uchta o‘tkazma va bitta oluvchi hisoblanadi.|Бир киши бир неча марта пул олиши мумкин. Масалан, бир кишига уч марта 100 доллардан юборилса, жами 300 доллар, учта ўтказма ва битта олувчи ҳисобланади.|Если одному человеку трижды отправили по 100 долларов, это 300 долларов, три перевода и один получатель.|Three $100 transfers to the same person represent $300 in value, three transactions and one recipient.')+'</p>'+
 '<select id="auditPeriod" aria-label="'+title+'">'+options.map((r,j)=>'<option value="'+j+'">'+r.period.slice(0,4)+' · '+(r.period.endsWith('9M')?t('Yanvar–sentabr|Январь–сентябрь|Январь–сентябрь|January–September'):t('Yanvar–iyun|Январь–июнь|Январь–июнь|January–June'))+' · '+direction(r)+'</option>').join('')+'</select><div id="auditResults" aria-live="polite"></div>'+
 '<p>'+t('Chiziqcha — tekshirilgan manbada mos ma’lumot yo‘q. Bir kishini davr davomida bir marta hisoblash kerak. Oylik oluvchilar sonini qo‘shib bo‘lmaydi.|Чизиқча — текширилган манбада мос маълумот йўқ. Бир кишини давр давомида бир марта ҳисоблаш керак. Ойлик олувчилар сонини қўшиб бўлмайди.|Прочерк означает отсутствие сопоставимых данных в проверенном источнике. Человека учитывают один раз за период. Складывать месячные числа получателей нельзя.|A dash means the reviewed source lacks comparable data. Count each person once per period. Adding monthly recipient counts can double-count people.')+'</p>'+
 '<a download="coverage.json" href="data:application/json,'+encodeURIComponent(JSON.stringify(d.coverage,null,2))+'">↓ JSON</a> <a href="https://migrantmoney.uncdf.org/wp-content/uploads/2023/01/UNCDF-RRAS_reference-guide.pdf#page=15">UNCDF · RRAS 15–17, 23 ↗</a>'
 const select=box.querySelector('select')
 select.onchange=()=>{
  const r=options[+select.value],v=r.monthly_sum_usd_million,unit=t('mln dollar|млн доллар|млн долл.|million USD')
  const people=r.direction==='in'?persons:senders
  const metrics=[[amount+' · CBU','≈ '+fmt(r.rounded_usd_million)+' '+unit]]
  if(v!=null)metrics.push([t('Oylik summalar yig‘indisi|Ойлик суммалар йиғиндиси|Сумма за отдельные месяцы|Sum of monthly values'),fmt(v)+' '+unit])
  metrics.push([count,fmt(r.transactions)],[people,fmt(r.unique_people)],[women+' · '+people,fmt(r.female_share_pct)+(r.female_share_pct==null?'':'%')],[avg,fmt(r.approx_usd_per_transaction)+(r.approx_usd_per_transaction==null?'':' USD')])
  box.querySelector('#auditResults').innerHTML=table(metrics)+(v==null?'':'<p>'+t('Oylik summalar yig‘indisi 100 mln dollargacha yaxlitlanganda Markaziy bank ko‘rsatkichiga mos keladi.|Ойлик суммалар йиғиндиси 100 млн долларгача яхлитланганда Марказий банк кўрсаткичига мос келади.|Сумма месячных данных совпадает с итогом ЦБ при округлении до 100 млн долларов.|The monthly sum matches the CBU total when rounded to the nearest $100 million.')+'</p>')+'<a href="'+r.source_url+'">CBU · PDF ↗</a>'
 }
 select.onchange()
}
function costScenario(){
 const box=document.querySelector('#costTest')
 const title=t('Pul yuborish qancha turadi?|Пул юбориш қанча туради?|Сколько стоит перевод?|How much does a transfer cost?')
 const field=(name,id,value,max)=>'<label>'+name+'<input required type="number" step="any" min="0" max="'+max+'" id="'+id+'" value="'+value+'"></label>'
 box.innerHTML='<summary>'+title+'</summary><p>'+t('Shartli misol. Komissiya alohida to‘lanadi. Kursdagi yo‘qotish yuborilgan summaga nisbatan hisoblanadi.|Шартли мисол. Комиссия алоҳида тўланади. Курсдаги йўқотиш юборилган суммага нисбатан ҳисобланади.|Условный пример. Комиссия уплачивается отдельно. Потери на курсе рассчитываются от суммы перевода.|Illustrative scenario. The fee is paid separately and the exchange rate loss applies to the principal.')+'</p><div class="costFields"><label>'+t('Summa|Сумма|Сумма|Principal')+'<select id="principal"><option value="200">$200</option><option value="500">$500</option></select></label>'+
 field(t('Komissiya|Комиссия|Комиссия|Fee')+' (USD)','feeUsd',2,10000)+field(t('Kursdagi yo‘qotish|Курсдаги йўқотиш|Потери на курсе|FX loss')+' (%)','fxLoss',1,100)+'</div><output id="costResult"></output>'
 const [principal,fee,loss]=box.querySelectorAll('select,input')
 box.oninput=()=>{
  const fx=+principal.value*loss.valueAsNumber/100,total=fee.valueAsNumber+fx
  box.querySelector('output').textContent=fee.validity.valid&&loss.validity.valid?
   t('Jami xarajat|Жами харажат|Итого расходов|Total cost')+' · $'+fmt(fee.valueAsNumber)+' + $'+fmt(fx)+' = $'+fmt(total)+' ('+fmt(100*total/+principal.value)+'%)':'—'
 }
 box.oninput()
}
