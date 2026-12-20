'use strict'
// All book text lives in HTML. Navigation and preferences stay on the device.
const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)]
const root=document.documentElement,body=document.body,baseTitle=document.title
const articles=$$('article'), byId=new Map(articles.map((a,i)=>[a.id,i]))
const toc=$('#toc'),prefs=$('#prefs'),query=$('#query'),book=$('#book'),mode=$('#mode')
const read=k=>{try{return localStorage.getItem('yoga-'+k)}catch{return null}}
const save=(k,v)=>{try{localStorage.setItem('yoga-'+k,v)}catch{}}
let current=-1, flow=false, position='', pending=0, voice=null, speaking=false, generation=0, timer
$('#year').textContent=new Date().getFullYear()
function theme(){
 const light=root.classList.contains('pearl')
 $('#theme').setAttribute('aria-pressed',String(light))
 $('meta[name="theme-color"]').content=light?'#f7f4ec':'#072026'
}
theme()
$('#theme').onclick=()=>{
 const light=root.classList.toggle('pearl')
 save('theme',light?'light':'dark')
 theme()
}
const binary=$('#binary')
binary.setAttribute('aria-pressed',String(read('motion')!=='off'&&!matchMedia('(prefers-reduced-motion: reduce)').matches))
binary.onclick=()=>{
 const on=binary.getAttribute('aria-pressed')!=='true'
 binary.setAttribute('aria-pressed',String(on))
 save('motion',on?'on':'off')
}
function clean(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’‘]/g,"'").replace(/\s+/g,' ').trim()}
const rows=$$('#toc a[data-key]').map((link,i)=>({
 link,article:articles[i],text:clean(articles[i].innerText||articles[i].textContent)
}))
function search(){
 let needle=clean(query.value)
 const num=/^([0-4]?\d)[.,: -](\d{1,2})$/.exec(needle)
 if(num)needle=num[1].padStart(2,'0')+'.'+num[2].padStart(2,'0')
 let count=0
 for(const {link,article,text} of rows){
   const ok=(!book.value||book.value===article.dataset.book)&&
     (!needle||article.id.includes(needle)||(!num&&text.includes(needle)))
   link.hidden=!ok
   if(ok)count++
 }
 for(const s of $$('#toc section'))s.hidden=!s.querySelector('a:not([hidden])')
 $('.empty').hidden=count>0
 toc.scrollTop=0
}
function openContents(filter='',focus=false){
 query.value=''
 book.value=filter
 for(const [i,row] of rows.entries()){
   if(i===current)row.link.setAttribute('aria-current','page')
   else row.link.removeAttribute('aria-current')
   row.link.href=hash(row.article.id)
 }
 search()
 toc.showModal()
 if(focus||matchMedia('(pointer: fine)').matches)query.focus({preventScroll:true})
 if(!filter&&!focus&&current>=0)rows[current].link.scrollIntoView({block:'center'})
}
query.addEventListener('input',search)
book.addEventListener('change',search)
query.addEventListener('keydown',e=>{
 if(e.key==='Enter'){e.preventDefault();toc.querySelector('section a:not([hidden])')?.click()}
})
for(const el of $$('#contents,.all,#place'))el.onclick=()=>openContents()
$('.search').onclick=()=>openContents('',true)
for(const dialog of [toc,prefs]){
 dialog.querySelector('.close').onclick=()=>dialog.close()
 dialog.addEventListener('click',e=>{
  if(e.target!==dialog)return
  const r=dialog.getBoundingClientRect()
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()
 })
}
$('#settings').onclick=()=>prefs.showModal()
const sliders=[$('#size'),$('#spacing')]
for(const input of sliders){
 input.value=read(input.id)||input.defaultValue
 function apply(){
  const size=input.id==='size'
  const value=input.value+(size?'px':'')
  root.style.setProperty(size?'--size':'--lh',value)
  $('output[for="'+input.id+'"]').textContent=value
 }
 input.oninput=()=>{apply();save(input.id,input.value);refresh()}
 apply()
}
$('#reset').onclick=()=>sliders.forEach(s=>{s.value=s.defaultValue;s.oninput()})
function quiet(on){
 if(prefs.open)prefs.close()
 body.classList.toggle('silent',on)
 if(on)$('#escape').focus({preventScroll:true})
 else $('#settings').focus({preventScroll:true})
 refresh()
}
$('#quiet').onclick=()=>quiet(true)
$('#escape').onclick=()=>quiet(false)
function route(raw){
 if(raw==='all')raw='all-01.01'
 const m=/^(all-)?(\d{2}\.\d{2})(-p\d+)?$/.exec(raw)
 if(!m||!byId.has(m[2]))return null
 const i=byId.get(m[2])
 const dest=document.getElementById(m[2]+(m[3]||''))||articles[i]
 return {i,dest,flow:!!m[1]}
}
function hash(id){return '#'+(flow?'all-':'')+id}
function resume(){
 const last=read('place'),r=route(last),link=$('#resume')
 link.hidden=!r
 if(!r)return
 link.href='#'+last
 link.querySelector('span').textContent=articles[r.i].querySelector('h2').textContent
}
function move(i){
 current=i
 const a=articles[i]
 document.title=a.querySelector('h2').textContent+' · '+baseTitle
 for(const [link,j] of [[$('#prev'),i-1],[$('#next'),i+1]]){
  const adjacent=articles[j]
  link.href=adjacent?hash(adjacent.id):'#home'
  link.querySelector('b').textContent=adjacent?link.dataset.label:link.dataset.home
  link.querySelector('em').textContent=adjacent?.id||''
 }
 $('#place span').textContent=(i+1)+' / '+articles.length
 $('#place').setAttribute('aria-label',$('#contents').textContent+' · '+(i+1)+' / '+articles.length)
}
function measure(){
 if(current===-1)return
 const top=$('header').getBoundingClientRect().height+60
 if(flow){
  let lo=0,hi=articles.length
  while(lo<hi){
   const mid=(lo+hi)>>1
   if(articles[mid].getBoundingClientRect().top<=top)lo=mid+1
   else hi=mid
  }
  let n=Math.max(0,lo-1)
  if(innerHeight+scrollY>=document.documentElement.scrollHeight-2)n=articles.length-1
  if(current!==n){
   move(n)
   history.replaceState(null,'',hash(articles[n].id))
  }
 }
 const a=articles[current]
 let point=a
 for(const p of a.querySelectorAll('[data-p]')){
  if(p.getBoundingClientRect().top>top)break
  point=p
 }
 const next=hash(point.id)
 if(position!==next){
  position=next
  save('place',position.slice(1))
  mode.href=flow?'#'+point.id:'#all-'+point.id
 }
 $('#progress').style.width=((current+1)/articles.length*100)+'%'
}
function refresh(){
 cancelAnimationFrame(pending)
 pending=requestAnimationFrame(measure)
}
window.addEventListener('scroll',refresh,{passive:true})
window.addEventListener('resize',refresh)
function display(){
 cancelAnimationFrame(pending)
 for(const d of [toc,prefs])if(d.open)d.close()
 stopSpeech()
 $('#status').hidden=true
 const r=route(location.hash.slice(1))
 current=-1;position='';flow=!!r?.flow
 body.classList.toggle('reading',!!r)
 body.classList.toggle('flow',flow)
 body.classList.remove('silent')
 $('#home').hidden=!!r
 if(!r){
  document.title=baseTitle
  resume()
  window.scrollTo(0,0)
  return
 }
 articles.forEach((a,i)=>a.hidden=!flow&&i!==r.i)
 move(r.i)
 mode.textContent=flow?mode.dataset.one:mode.dataset.all
 const a=articles[current]
 a.querySelector('h2').focus({preventScroll:true})
 if(r.dest===a&&(!flow||current===0))window.scrollTo(0,0)
 else r.dest.scrollIntoView({block:'start'})
 measure()
}
if('scrollRestoration' in history)history.scrollRestoration='manual'
window.addEventListener('hashchange',display)
document.addEventListener('click',e=>{
 if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.defaultPrevented)return
 const a=e.target.closest('a[href^="#"]')
 if(!a)return
 e.preventDefault()
 if(a.classList.contains('open-book')){openContents(a.dataset.book);return}
 if(a.hash===location.hash)display()
 else location.hash=a.hash
})
document.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||toc.open||prefs.open||e.target.matches('input,select,textarea'))return
 if(e.key==='Escape'&&body.classList.contains('silent'))quiet(false)
 if(e.key==='/'){e.preventDefault();openContents('',true)}
 if(current===-1)return
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
  e.preventDefault()
  $(e.key==='ArrowLeft'?'#prev':'#next').click()
 }
})
$('#lang').onchange=e=>{
 if(current!==-1)measure()
 location.href=e.target.value+(current===-1?'':position)
}
window.addEventListener('pageshow',()=>{
 $('#lang').selectedIndex=['en','it','nl','pt'].indexOf(root.lang)
})
function notify(message){
 const status=$('#status')
 clearTimeout(timer)
 status.hidden=false;status.textContent=message
 timer=setTimeout(()=>status.hidden=true,3200)
}
if(navigator.clipboard&&location.protocol!=='file:'){
 const copy=$('#copy')
 copy.hidden=false
 copy.onclick=async()=>{
  const url=new URL(location.href)
  url.hash=articles[current].id
  try{await navigator.clipboard.writeText(url.href);notify(copy.dataset.copied)}
  catch{window.prompt(copy.title,url.href)}
 }
}
// Only advertise read-aloud if the device offers an installed voice in this edition.
const speak=$('#speak')
function stopSpeech(){
 generation++
 if(speaking)window.speechSynthesis?.cancel()
 speaking=false
 speak.setAttribute('aria-pressed','false')
 speak.querySelector('span').textContent=speak.dataset.start
}
if('speechSynthesis' in window&&'SpeechSynthesisUtterance' in window){
 const engine=window.speechSynthesis
 function voices(){
  voice=engine.getVoices().find(v=>v.localService&&v.lang.toLowerCase().split(/[-_]/)[0]===root.lang)
  speak.hidden=!voice
 }
 voices()
 engine.addEventListener('voiceschanged',voices)
 speak.onclick=()=>{
  if(speaking){stopSpeech();return}
  const batch=++generation
  const queue=[...articles[current].querySelectorAll('.aphorism,.text p[data-p],.text li')].flatMap(p=>p.textContent.split(/(?<=[.!?])\s+/))
  speaking=true
  speak.setAttribute('aria-pressed','true')
  speak.querySelector('span').textContent=speak.dataset.stop
  function play(){
   if(generation!==batch)return
   if(!queue.length){stopSpeech();return}
   const part=new SpeechSynthesisUtterance(queue.shift())
   part.voice=voice;part.lang=voice.lang
   part.onend=play
   part.onerror=()=>{if(generation===batch){stopSpeech();notify($('#status').dataset.error)}}
   engine.speak(part)
  }
  play()
 }
 window.addEventListener('pagehide',stopSpeech)
}
display()
