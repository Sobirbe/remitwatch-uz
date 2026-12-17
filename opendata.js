// Open data page: dataset manifest (open-data.json, built with sizes and SHA-256) fetched lazily through the shared cache.
function openDataPage(){
 const h=routed?'h1':'h2'
 return '<section id=opendata class=interactive><'+h+'>'+t('Ochiq ma’lumotlar|Очиқ маълумотлар|Открытые данные|Open data')+'</'+h+'>'+
  '<p class=lede>'+t('Barcha ochiq fayllar o‘lchami va SHA-256 nazorat yig‘indisi bilan. Ro‘yxat har yangilanishda fayllardan qayta hisoblanadi.|Барча очиқ файллар ўлчами ва SHA-256 назорат йиғиндиси билан. Рўйхат ҳар янгиланишда файллардан қайта ҳисобланади.|Все открытые файлы с размером и контрольной суммой SHA-256. Список пересчитывается по файлам при каждом обновлении.|Every public file with its size and SHA-256 checksum. The list is recomputed from the files on each update.')+'</p>'+
  '<p><a id="auditLink" href="audit/index.html?lang='+lang.value+'">'+t('Ma’lumotlar auditi va yangilanish holati|Маълумотлар аудити ва янгиланиш ҳолати|Аудит данных и статус обновления|Data audit and update status')+'</a></p>'+
  '<div id=releaseInfo></div>'+
  '<div id=datasets aria-live=polite>'+(routed?'<p class=fine>'+t('Yuklanmoqda…|Юкланмоқда…|Загрузка…|Loading…')+'</p>':'')+'</div></section>'
}
function loadDatasets(){
 const box=document.getElementById('datasets');if(!box||!routed)return
 const size=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(n<10240?1:0)+' KB':(n/1048576).toFixed(1)+' MB'
 const row=f=>'<tr><td><a href="'+f.path+'" download>'+f.path+'</a></td><td>'+f.format+'</td><td class=num>'+size(f.bytes)+'</td><td><code title="'+f.sha256+'">'+f.sha256.slice(0,12)+'</code></td></tr>'
 const head='<thead><tr><th>'+t('Fayl|Файл|Файл|File')+'</th><th>'+t('Format|Формат|Формат|Format')+'</th><th>'+t('Hajm|Ҳажм|Размер|Size')+'</th><th>SHA-256</th></tr></thead>'
 getJSON('open-data.json').then(man=>{
  if(document.getElementById('datasets')!==box)return
  box.innerHTML='<p class=fine>'+t('Ma’lumotlar versiyasi|Маълумотлар версияси|Версия данных|Data version')+': <code>'+String(man.version).slice(0,12)+'</code></p>'+man.groups.map(g=>{
   const table='<div class=scrollData tabindex=0><table>'+head+'<tbody>'+g.files.map(row).join('')+'</tbody></table></div>'
   const body=g.files.length>8?'<details><summary>'+g.files.length+' '+t('fayl|файл|файлов|files')+'</summary>'+table+'</details>':table
   return '<section class=dataset id="ds-'+g.id+'"><h2>'+t(g.title)+'</h2><p>'+t(g.desc)+'</p>'+body+'</section>'
  }).join('')
 }).catch(()=>{if(box.isConnected)box.innerHTML='<p class=fine>'+t('Ro‘yxatni yuklab bo‘lmadi.|Рўйхатни юклаб бўлмади.|Не удалось загрузить список.|Could not load the list.')+'</p>'})
}

// Licence, citation and DOI status come straight from the release catalogue (open-data/catalog.json), never restated here.
function loadRelease(){
 const box=document.getElementById('releaseInfo');if(!box||!routed)return
 getJSON('open-data/catalog.json').then(c=>{
  if(document.getElementById('releaseInfo')!==box)return
  const esc=s=>String(s).replace(/[&<>"]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]))
  const lk=(h,l)=>'<a href="'+h+'">'+l+'</a>'
  box.innerHTML='<section class=dataset id=release><h2>'+t('Litsenziya, iqtibos va katalog|Лицензия, иқтибос ва каталог|Лицензия, цитирование и каталог|Licence, citation and catalogue')+'</h2>'+
   '<p>'+t('Litsenziya|Лицензия|Лицензия|Licence')+': <b>'+esc(c.licence.id)+'</b> — '+esc(c.licence.applies_to)+'</p>'+
   '<p>'+esc(c.suggested_citation)+'</p><p class=fine>DOI: '+esc(c.doi_status)+'. '+esc(c.endorsement)+'</p>'+
   '<p>'+'<a href="open-data/index.html" target=_blank rel=noopener>'+t('To‘liq huquqlar jadvali|Тўлиқ ҳуқуқлар жадвали|Полная таблица прав|Full rights table')+'</a>'+' · '+lk('open-data/catalog.json','catalog.json')+' · '+lk('open-data/data-dictionary.json',t('Lug‘at|Луғат|Словарь|Dictionary'))+' · '+lk('open-data/remitwatch-uz-data.xlsx','Excel')+' · '+lk('audit/revisions.json',t('Tuzatishlar tarixi|Тузатишлар тарихи|История ревизий|Revision history'))+'</p>'+
   '<details><summary>'+t('Foydalanish shartlari|Фойдаланиш шартлари|Условия использования|Terms of use')+'</summary>'+c.terms.map(x=>'<p><b>'+esc(x.title)+'.</b> '+esc(x.text)+'</p>').join('')+'</details></section>'
 }).catch(()=>{})
}
