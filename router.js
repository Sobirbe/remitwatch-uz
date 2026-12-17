// Client-side router: History API, route -> section map, persistent lang/period/filters. Inert on file: (legacy single-page mode used by test.py).
const ROUTER=__ROUTES__,ROUTES=ROUTER.routes
const routed=location.protocol!=='file:'
const routeById=Object.fromEntries(ROUTES.map(r=>[r.id,r]))
const CARRY=['lang','period'],EPHEMERAL=['report','format']
const normPath=p=>(p.replace(/index\.html$/,'').replace(/\/?$/,'/'))
const BASE=(()=>{const p=normPath(location.pathname);for(const r of ROUTES)if(r.path!=='/'&&p.endsWith(r.path))return p.slice(0,p.length-r.path.length+1);return p})()
const pathOf=r=>BASE+r.path.slice(1)
const routeAt=p=>{p=normPath(p);return ROUTES.find(r=>pathOf(r)===p)}
const SITE=(document.querySelector('link[rel=canonical]')?.href||location.origin+'/').replace(/\/$/,'')
let route=routed?routeAt(location.pathname)||routeById.overview:routeById.overview
const ownerOf=id=>{
 const a=routeById[ROUTER.anchors[id]];if(a)return a
 const c=document.getElementById(id)?.closest('#app > *')
 return c&&ROUTES.find(r=>!r.standalone&&r.sections.some(s=>c.matches(s)))
}
const scrollMap={},qKey=r=>'rw.q.'+r.id
function carried(search){
 const s=new URLSearchParams(search)
 s.set('lang',lang.value)
 i===m.length-1?s.delete('period'):s.set('period',monthID(i))
 return s
}
const hrefFor=r=>pathOf(r)+'?'+carried('')
function rememberQuery(){
 if(!routed||route.standalone)return
 const s=new URLSearchParams(location.search);for(const k of [...CARRY,...EPHEMERAL])s.delete(k)
 try{s.size?sessionStorage.setItem(qKey(route),s.toString()):sessionStorage.removeItem(qKey(route))}catch{}
}
const jsonCache=new Map()
// Shared data loader: one request per URL (in-flight de-duplication) and a session-long cache; failures are not cached.
function getJSON(url){
 let p=jsonCache.get(url)
 if(!p){p=fetch(url).then(res=>{if(!res.ok)throw new Error(url+' '+res.status);return res.json()});jsonCache.set(url,p);p.catch(()=>jsonCache.delete(url))}
 return p
}
function navHtml(){return ROUTES.map(r=>'<a href="'+hrefFor(r)+'"'+(r.id===route.id?' aria-current="page"':'')+'>'+t(r.title)+'</a>').join('')}
function applyRoute(){
 if(!routed)return
 tabs.innerHTML=navHtml()
 const brand=document.querySelector('.brand');if(brand)brand.href=hrefFor(routeById.overview)
 document.title=route.id==='overview'?document.title:t(route.title)+' · RemitWatch UZ'
 document.querySelector('link[rel=canonical]')?.setAttribute('href',SITE+route.path)
 document.querySelector('meta[property="og:url"]')?.setAttribute('content',SITE+route.path)
 hint()
}
function enter(r,{y=0,hash=location.hash}={}){
 const changed=r!==route
 route=r;draw()
 const target=hash&&document.getElementById(decodeURIComponent(hash.slice(1)))
 if(target){const d=target.closest('details');if(d&&d!==target)d.open=true;target.scrollIntoView({behavior:'instant'})}
 else window.scrollTo({top:y,behavior:'instant'})
 const h=[...app.querySelectorAll('h1,h2')].find(x=>x.offsetParent)
 if(h&&changed){h.tabIndex=-1;h.focus({preventScroll:true})}
 const st=document.getElementById('routeStatus');if(st)st.textContent=t(r.title)
 track()
}
function go(u,r){
 rememberQuery();scrollMap[location.href]=scrollY
 const s=carried(u.search)
 if([...s.keys()].every(k=>CARRY.includes(k))){try{const q=sessionStorage.getItem(qKey(r));if(q)for(const [k,v] of new URLSearchParams(q))if(!s.has(k))s.set(k,v)}catch{}}
 history.pushState(null,'',pathOf(r)+'?'+s+u.hash)
 enter(r,{hash:u.hash})
}
if(routed){
 history.scrollRestoration='manual'
 addEventListener('scroll',()=>{scrollMap[location.href]=scrollY},{passive:true})
 document.addEventListener('click',e=>{
  if(e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return
  const a=e.target.closest('a[href]');if(!a||a.target||a.hasAttribute('download'))return
  // <base> points relative URLs at the site root on nested routes, so fragment-only links are resolved against the current document here.
  const raw=a.getAttribute('href'),frag=raw[0]==='#'
  const u=frag?new URL(location.pathname+location.search+raw,location.origin):new URL(a.href,location.href)
  if(u.origin!==location.origin)return
  let r=frag?route:routeAt(u.pathname);if(!r)return
  const own=u.hash?ownerOf(decodeURIComponent(u.hash.slice(1))):null
  if(own&&own!==r)r=own
  e.preventDefault()
  if(u.searchParams.has('report')){location.assign(pathOf(r)+'?'+carried(u.search)+u.hash);return}
  if(r===route&&(frag||u.pathname===location.pathname&&u.search===location.search)){
   if(u.hash===location.hash&&u.hash)return
   if(u.hash)history.pushState(null,'',location.pathname+location.search+u.hash)
   const t=u.hash&&document.getElementById(decodeURIComponent(u.hash.slice(1)))
   if(t){const d=t.closest('details');if(d&&d!==t)d.open=true;t.scrollIntoView({behavior:'instant'})}else window.scrollTo({top:0,behavior:'instant'})
   if(u.hash)dispatchEvent(new HashChangeEvent('hashchange'))
   return
  }
  go(u,r)
 })
 addEventListener('popstate',()=>{
  const r=routeAt(location.pathname)||routeById.overview
  if(r!==route)enter(r,{y:scrollMap[location.href]||0})
 })
 // Legacy single-page links (/#trend, /?lang=EN#archive, ...) land on the route that owns the anchor.
 const legacy=location.hash&&ownerOf(decodeURIComponent(location.hash.slice(1)))
 if(legacy&&legacy!==route){route=legacy;history.replaceState(null,'',pathOf(legacy)+location.search+location.hash)}
 const k=new URLSearchParams(location.search).get('period'),pk=m.findIndex((_,j)=>monthID(j)===k)
 if(pk>=0){i=pk;archiveYear=2019+Math.floor(i/12)}
}
function syncUrl(){
 if(!routed)return
 const u=new URL(location.href);u.searchParams.set('lang',lang.value)
 i===m.length-1?u.searchParams.delete('period'):u.searchParams.set('period',monthID(i))
 history.replaceState(history.state,'',u)
}
