// Animation is a presentation layer. The DOM always holds final, exportable data.
const motion=(()=>{
 const quiet=matchMedia('(prefers-reduced-motion: reduce)')
 const print=matchMedia('print')
 const enabled=()=>!quiet.matches&&!print.matches&&!document.hidden
 const running=new Set()
 function finish(){for(const a of running)a.cancel();running.clear()}
 quiet.addEventListener('change',finish)
 addEventListener('beforeprint',finish)
 document.addEventListener('visibilitychange',()=>{if(document.hidden)finish()})
 function play(el,frames,duration=340,delay=0){
  if(!enabled()||!el?.animate)return
  const a=el.animate(frames,{duration,delay,fill:'backwards',easing:'cubic-bezier(.22,.75,.28,1)'})
  running.add(a)
  a.onfinish=a.oncancel=()=>running.delete(a)
 }
 const lift=[{opacity:.45,transform:'translateY(6px)'},{opacity:1,transform:'none'}]
 const reveal=[{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0% 0 0)'}]
 const selector='.stats,.signal,.channels,#plot,[data-year],.spark,#curve svg,table,#archiveMonths,#world svg,#rankings,#lab svg,.brief'
 const seen=new WeakSet()
 function ink(el,routeOnly=false){
  if(!el.isConnected||!enabled())return
  const each=(sel,fn)=>el.querySelectorAll(sel).forEach(fn)
  if(el.matches('#plot,[data-year]')){
   const bars=el.matches('#plot')?[...el.querySelectorAll('.bar')]:[el]
   bars.forEach((bar,k)=>play(bar,[{transform:'scaleY(.1)'},{transform:'scaleY(1)'}],390,el===bar?12*[...bar.parentNode.children].indexOf(bar):k*11))
  }else if(el.matches('#world svg')){
   if(!routeOnly)each('.mapped,.chosen',(p,k)=>play(p,[{fill:'#d5dfe5'},{fill:getComputedStyle(p).fill}],330,Math.min(k,12)*18))
   const line=el.querySelector('.journey')
   if(line){
    const n=line.getTotalLength()
    play(line,[{strokeDasharray:n+' '+n,strokeDashoffset:n},{strokeDasharray:n+' '+n,strokeDashoffset:0}],1250)
    const bead=el.querySelector('.traveller')
    if(bead)play(bead,Array.from({length:61},(_,j)=>{
     const {x,y}=line.getPointAtLength(n*j/60)
     return {transform:'translate('+x+'px,'+y+'px)',opacity:j===60?0:1}
    }),1800)
    const dot=el.querySelector('.arrival')
    play(dot,[{r:'3px',opacity:1},{r:'12px',opacity:0}],900,1550)
   }
  }else if(el.matches('#curve svg')){
   each('path[stroke-dasharray]',(p,j)=>play(p,reveal,520,28*j))
   each('circle:not(#marker)',c=>play(c,[{opacity:0},{opacity:1}],170,Math.min(490,+c.getAttribute('cx')/el.viewBox.baseVal.width*490)))
  }else if(el.matches('#lab svg')){
   each('g path',(path,j)=>{const n=path.getTotalLength();play(path,[{strokeDasharray:n+' '+n,strokeDashoffset:n},{strokeDasharray:n+' '+n,strokeDashoffset:0}],340,j*18)})
  }else if(el.matches('.spark,.channels'))play(el,reveal,440)
  else if(el.matches('table'))rows(el)
  else if(el.matches('#rankings'))each('.rail i',(b,j)=>play(b,[{transform:'scaleX(.04)'},{transform:'scaleX(1)'}],390,Math.min(10,j)*18))
  else if(el.matches('.stats,#archiveMonths'))[...el.children].forEach((c,j)=>play(c,lift,320,Math.min(j,8)*32))
  else play(el,lift)
 }
 const io=new IntersectionObserver(entries=>{
  for(const {target,isIntersecting} of entries){
   if(!target.isConnected){io.unobserve(target);continue}
   if(!isIntersecting)continue
   io.unobserve(target)
   if(!seen.has(target)){seen.add(target);ink(target)}
  }
 })
 function watch(node,added){
  if(node.nodeType!==1)return
  const handle=el=>{if(!added)io.unobserve(el);else if(!seen.has(el))io.observe(el)}
  if(node.matches(selector))handle(node)
  node.querySelectorAll(selector).forEach(handle)
 }
 const observer=new MutationObserver(changes=>{
  for(const c of changes){
   c.removedNodes.forEach(n=>watch(n,false))
   c.addedNodes.forEach(n=>watch(n,true))
  }
 })
 observer.observe(document.body,{childList:true,subtree:true})
 function positions(el){
  if(!enabled()||!seen.has(el))return null
  const result=new Map([...el.querySelectorAll('tbody tr,.rank')].map(r=>[r.dataset.cc||r.cells[0].textContent,r.getBoundingClientRect().top]))
  result.widths=new Map([...el.querySelectorAll('.rank')].map(r=>[r.dataset.cc,r.querySelector('.rail i')?.offsetWidth]))
  return result
 }
 function rows(el,prev){
  const box=el.closest('.scrollData')||el
  const rect=box.getBoundingClientRect()
  if(rect.top>=innerHeight||rect.bottom<=0||!rect.height)return
  let j=0
  for(const row of el.querySelectorAll('tbody tr,.rank')){
   const pos=row.getBoundingClientRect()
   if(pos.bottom<Math.max(0,rect.top)||pos.top>Math.min(innerHeight,rect.bottom))continue
   const dy=prev?.get(row.dataset.cc||row.cells[0].textContent)-pos.top
   if(row.classList.contains('rank')&&prev){const bar=row.querySelector('.rail i');const start=prev.widths.get(row.dataset.cc);if(bar&&start&&bar.offsetWidth&&start!==bar.offsetWidth)play(bar,[{transform:'scaleX('+start/bar.offsetWidth+')'},{transform:'scaleX(1)'}],330)}
   if(Number.isFinite(dy)&&Math.abs(dy)>1&&Math.abs(dy)<Math.min(rect.height,350))
    play(row,[{transform:'translateY('+dy+'px)'},{transform:'none'}],320)
   else if(!prev||dy!==0)play(row,lift,220,Math.min(j++,9)*16)
  }
 }
 function route(map,out){
  const svg=map.querySelector('svg'),p=svg.querySelector('.chosen')
  svg.querySelector('.journeyGroup')?.remove()
  if(!p)return
  const anchors={UZ:[610,110],RU:[672,66],US:[207,115],KZ:[617,93],TR:[537,116],KR:[767,122],GB:[445,77],CA:[183,73],AU:[780,273]}
  function inside(){
   const b=p.getBBox()
   for(let steps of [1,4,10,24])for(let i=0;i<steps;i++)for(let j=0;j<steps;j++){
    const x=b.x+b.width*(i+.5)/steps,y=b.y+b.height*(j+.5)/steps
    if(p.isPointInFill(new DOMPoint(x,y)))return [x,y]
   }
  }
  const point=anchors[p.dataset.iso]||inside()
  if(!point)return
  const [[x,y],[u,v]]=out?[anchors.UZ,point]:[point,anchors.UZ]
  const h=Math.max(6,Math.min(y,v)-Math.min(90,Math.hypot(x-u,y-v)*.27))
  const path='M'+x+' '+y+' Q'+(x+u)/2+' '+h+' '+u+' '+v
  svg.insertAdjacentHTML('beforeend','<g class="journeyGroup" pointer-events="none" aria-hidden="true"><defs><marker id="arrowEnd" orient="auto" markerUnits="userSpaceOnUse" viewBox="0 0 16 12" markerWidth="16" markerHeight="12" refX="15" refY="6" overflow="visible"><path d="M0 0L16 6L0 12L4 6Z" fill="#234A8A" stroke="white" stroke-width="1.3" stroke-linejoin="round"/></marker></defs><path class="journey" d="'+path+'" marker-end="url(#arrowEnd)"/><circle cx="'+x+'" cy="'+y+'" r="6" fill="#234A8A" stroke="white"/><circle class="traveller" r="6" fill="#71A7DE" stroke="#52233a" stroke-width="2" opacity="0"/><circle class="arrival" cx="'+u+'" cy="'+v+'" r="3" fill="#234A8A" opacity="0"/></g>')
  if(seen.has(svg))ink(svg,true)
 }
 return {positions,rows,route,seen,ink}
})()
