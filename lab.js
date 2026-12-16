function stamp(k){
 const r=d.series[k], labels={
 unspecified:'Maqomi ko‘rsatilmagan|Мақоми кўрсатилмаган|Статус не указан|Status unspecified',
 revised:'Qayta ko‘rilgan|Қайта кўрилган|Пересмотрено|Revised',
 preliminary:'Dastlabki|Дастлабки|Предварительно|Preliminary',
 final:'Yakuniy|Якуний|Итоговые|Final'}
 return ['CBU '+r.source,r.period,t(labels[r.status]),t('E’lon|Эълон|Публикация|Release')+' '+(r.release_date||'—'),
 'FX '+d.meta.fx_date,d.meta.last_synced_at?'UTC '+d.meta.last_synced_at:'',d.commit?'Git '+d.commit:''].filter(Boolean).join(' · ')
}
