// Search only the catalogue. Load the selected assessment when it is opened.
const pageSize=15
const proc = item => item.id.slice(item.id.lastIndexOf('-D-')+1)
const normalize = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase()
  .replace(/ß/g,'ss').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const params = () => new URLSearchParams(location.hash.slice(1))
function route(changes) {
 const p=params()
 for(const [key,val] of Object.entries(changes)) val?p.set(key,val):p.delete(key)
 return '#'+p.toString()
}
const recordRoute = x => route({id:proc(x),tab:null,anchor:null,group:null})
const compare = new Intl.Collator('en',{sensitivity:'base',numeric:true})
const placeholders = {
 '':'Search by indication, brand name, molecule or ID',
 brand:'Search brand names, e.g. Keytruda',
 molecule:'Search active substances, e.g. pembrolizumab',
 indication:'Search indications, e.g. melanoma'
}
let catalogue=[], matches=[], selected, request=0, page=1
const searchKeys=['field','year','sort']
function hint(){
 const field=$('field').value
 const short={'':'Search assessments',brand:'e.g. Keytruda',indication:'e.g. melanoma',molecule:'e.g. pembrolizumab'}
 const width=$('term').clientWidth
 $('term').placeholder=width<165?'Search…':width<410?short[field]:placeholders[field]
}
function readSearch() {
 const p=params()
 for(const k of searchKeys){
   $(k).value=p.get(k)||''
   if($(k).selectedIndex<0)$(k).selectedIndex=0
 }
 $('term').value=p.get('q')||''
 hint()
 const year=$('year').value, field=$('field').value, sort=$('sort').value
 const term=normalize($('term').value)
 const words=term.split(' ').filter(Boolean)
 const exactID=!field && /^d ?\d+$/.test(term) ? 'D-'+term.replace(/\D/g,'') : ''
 matches=catalogue.filter(x=>(!year||x.date.startsWith(year)) &&
   (exactID?proc(x)===exactID:words.every(w=>x.text[field].includes(w))))
 matches.sort((a,b)=>sort==='old'?a.date.localeCompare(b.date):
    sort?compare.compare(a[sort],b[sort])||b.date.localeCompare(a.date):b.date.localeCompare(a.date))
 page=Math.max(1,Math.min(Math.ceil(matches.length/pageSize),parseInt(p.get('page'),10)||1))
 $('reset').hidden=!($('term').value||field||year)
}
function renderList() {
 document.title='Assessment library · Open HTA'
 const len=matches.length,start=(page-1)*pageSize, last=Math.ceil(len/pageSize)
 $('total').textContent=len.toLocaleString('en')+(len===1?' assessment':' assessments')
 $('results').innerHTML=len?`<div class="result-table">
 <div class="row headings"><span>Brand / Molecule</span><span>Indication</span><span>Added benefit</span><span>Decision date</span></div>
 ${matches.slice(start,start+pageSize).map(x=>`<a class="row result" href="${esc(recordRoute(x))}">
  <div class="drug"><strong>${esc(x.brand)}</strong><small>${esc(x.molecule).replaceAll('/','/<wbr>')}</small></div>
  <div class="indication"><b>${esc(x.disease)}</b><small title="${esc(x.population)}">${esc(x.population)}</small></div>
  <div class="rating">${outcome(x.outcomes)}${x.historical?'<small>Historical only</small>':x.outcomes.length>1?`<small>${x.outcomes.length} patient groups</small>`:''}</div>
  <div class="decision"><time>${esc(date(x.date))}</time><small>${esc(proc(x))}</small></div>${icon('right',18)}
 </a>`).join('')}</div>`:`<div class="empty">${icon('search',30)}<h2>No matching assessments</h2>
 <p>Try a broader search or another decision year.</p><button data-clear>Clear filters</button></div>`
 const pages=[...new Set([1,page-1,page,page+1,last].filter(n=>n>0&&n<=last))].sort((a,b)=>a-b)
 const step=(n,title,body)=>`<a aria-label="${title}" href="${esc(route({page:n===1?null:n}))}" ${n===page?'aria-current="page"':''}>${body}</a>`
 $('pagination').innerHTML=last>1?`<span>${start+1}–${Math.min(start+pageSize,len)} of ${len}</span><div>
 ${page>1?step(page-1,'Previous page',icon('left')):''}
 ${pages.map((n,i)=>(n-pages[i-1]>1?'<span>…</span>':'')+step(n,'Page '+n,n)).join('')}
 ${page<last?step(page+1,'Next page',icon('right')):''}</div>`:''
}
function search() {
 const values={q:$('term').value,page:null}
 for(const k of searchKeys)values[k]=$(k).value
 history.replaceState(null,'',route(values))
 readSearch()
 renderList()
}
function clearSearch(){
 $('term').value=''
 searchKeys.forEach(k=>$(k).value='')
 search()
 $('term').focus()
}
function bindSearch(){
 new ResizeObserver(hint).observe($('term'))
 $('term').oninput=search
 searchKeys.forEach(k=>$(k).onchange=search)
 $('search').onsubmit=e=>{e.preventDefault();search();$('results').focus({preventScroll:true})}
 $('reset').onclick=clearSearch
 $('results').onclick=e=>{if(e.target.closest('[data-clear]'))clearSearch()}
}
function fail(el,message) {
 el.innerHTML=`<div class="empty"><h2>${esc(message)}</h2><button>Try again</button></div>`
 el.querySelector('button').onclick=()=>location.reload()
}
async function navigate() {
 const ticket=++request
 const p=params(), id=p.get('id')
 const previousList=!$('library').hidden
 document.querySelectorAll('dialog[open]').forEach(d=>d.close())
 readSearch()
 $('assessment').hidden=!id
 $('library').hidden=$('libraryActions').hidden=!!id
 $('reviewActions').hidden=true
 if(!id){
   renderList()
   if(!previousList||window.scrollY>0)window.scrollTo(0,0)
   return
 }
 const x=catalogue.find(s=>proc(s)===id)
 const pos=matches.indexOf(x)
 const resultPage=pos<0?page:Math.floor(pos/pageSize)+1
 $('back').href=route({id:null,tab:null,group:null,anchor:null,page:resultPage>1?resultPage:null})
 $('ordinal').textContent=pos>=0?`${pos+1} of ${matches.length}`:''
 for(const [name,index] of [['previous',pos-1],['next',pos+1]]){
   $(name).disabled=pos<0||!matches[index]
   $(name).onclick=()=>{location.hash=recordRoute(matches[index])}
 }
 if(!x){fail($('detail'),'Assessment not found');return}
 try{
   const fresh=previousList||selected?.record_id!==x.id
   if(fresh){
     window.scrollTo(0,0)
     $('detail').textContent='Loading assessment…'
     const raw=await getText(x.path)
     if(ticket!==request)return
     const doc=JSON.parse(raw)
     if(doc.record_id!==x.id)throw Error('Record does not match the catalogue')
     selected=doc
     setupInspector(doc,raw)
   }
   $('reviewActions').hidden=false
   document.title=x.brand+' · '+id+' · Open HTA'
   renderAssessment(selected,p,fresh)
 }catch(error){
   console.error(error)
   fail($('detail'),'Unable to open this assessment')
 }
}
async function start(){
 const data=JSON.parse(await getText('visualizer/catalogue.json'))
 catalogue=data.map(x=>{
   const text={brand:normalize(x.brand),molecule:normalize(x.molecule+' '+x.de),
      indication:normalize([x.disease,x.population,x.indication].join(' '))}
   text['']=Object.values(text).join(' ')+' '+normalize(proc(x))+' '+x.date.slice(0,4)
   return {...x,text}
 })
 const years=[...new Set(data.map(x=>x.date.slice(0,4)))].sort().reverse()
 $('years').textContent=years.at(-1)+'–'+years[0]
 for(const y of years)$('year').add(new Option(y,y))
 bindSearch()
 window.addEventListener('hashchange',navigate)
 await navigate()
}
start().catch(error=>{
 console.error(error)
 $('total').textContent='Assessment library'
 fail($('results'),location.protocol==='file:'?'Use the offline edition or run a local web server':'Unable to load the catalogue')
})
