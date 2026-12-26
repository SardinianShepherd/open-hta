const $ = id => document.getElementById(id)
const icons = {
 code:'M8 3H6a2 2 0 0 0-2 2v4l-2 3 2 3v4a2 2 0 0 0 2 2h2M16 3h2a2 2 0 0 1 2 2v4l2 3-2 3v4a2 2 0 0 1-2 2h-2',
 download:'M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 pulse:'M2 12h5l3-9 4 18 3-9h5',
 shield:'M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM9 12l2 2 4-5',
 money:'M19 5a8 9 0 1 0 0 14M3 10h12M3 14h11',
 book:'M12 6Q8 3 2 5v15q6-2 10 1 4-3 10-1V5q-6-2-10 1v15',
 scale:'M12 3v17M6 21h12M3 7l9-2 9 2M5 7l-4 8h8L5 7Zm14 0-4 8h8l-4-8ZM1 15q4 5 8 0m6 0q4 5 8 0',
 chart:'M3 3v18h18M7 7h12M7 12h8M7 17h5',
 file:'M5 2h10l5 5v15H5zM14 2v6h6M9 12h7m-7 4h6',
 chevron:'m6 9 6 6 6-6',
 search:'M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-2 6 6 6',
 x:'M5 5l14 14M19 5 5 19',
 calendar:'M3 5h18v16H3ZM7 3v4m10-4v4M3 10h18',
 users:'M15 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM3 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2M18 5q5 3 0 6m1 4q3 1 3 5'
}
const icon=(key,size=18)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[key]}"/></svg>`

Object.assign(icons,{
 left:'M15 5l-7 7 7 7', right:'M9 5l7 7-7 7', ext:'M15 3h6v6M21 3L10 14M19 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h6',
 info:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 16v-5m0-3v-.1',
 sort:'M4 6h10M4 12h7M4 18h4M18 5v14m-4-4 4 4 4-4',
 github:'M15 22v-4a4 4 0 0 0-1-3c4-.5 7-2 7-7 0-1.2-.4-2.4-1.2-3.3.3-1 .3-2.2 0-3.2 0 0-1 0-3.5 1.6a12 12 0 0 0-8.6 0C5.2 1.5 4.2 1.5 4.2 1.5c-.3 1-.3 2.2 0 3.2A5 5 0 0 0 3 8c0 5 3 6.5 7 7a4 4 0 0 0-1 3v4m0-3c-5 1.4-5-2-7-2.5'
})
document.querySelectorAll('[data-icon]').forEach(e=>e.outerHTML=icon(e.dataset.icon))
const esc = s => String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const label = s => String(s??'').replaceAll('_',' ').replace(/^./,c=>c.toUpperCase())
const fmt = v => Array.isArray(v) ? v.map(fmt).join(' · ') : v&&typeof v==='object' ?
 Object.entries(v).filter(([,x])=>x!=null).map(([k,x])=>label(k)+' '+fmt(x)).join(' · ') : String(v??'')
const html = v => esc(fmt(v))
const dateFormat = new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const date = s => /^\d{4}-\d\d-\d\d$/.test(s)&&!isNaN(Date.parse(s)) ? dateFormat.format(new Date(s)) : (s||'—')
const link = (url,text) => /^https?:\/\//i.test(url)?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(text)}</a>`:esc(text)
const inspect = (path='',title='View JSON fields') => `<button class="quiet" data-path="${esc(path)}">${icon('code',16)}${esc(title)}</button>`
const dl = pairs => '<dl>'+pairs.filter(([,b])=>b!=null&&b!=='').map(([a,b])=>`<div><dt>${esc(a)}</dt><dd>${b}</dd></div>`).join('')+'</dl>'
const fold = (title,html,open=false) => `<details ${open?'open':''}><summary>${esc(title)}${icon('chevron',16)}</summary>${html}</details>`
const card = (ic,title,body,extra='',wide=false) => `<section class="card ${wide?'wide':''}"><div class="line"><h2>${icon(ic,21)}${esc(title)}</h2>${extra}</div>${body}</section>`
const outcomes = {
 major:'Major',considerable:'Considerable',minor:'Minor',non_quantifiable:'Non-quantifiable',
 added_benefit_not_proven:'Not proven',statutory_added_benefit:'Statutory benefit',
 less_benefit:'Less benefit',lesser_benefit:'Less benefit'
}
function outcome(values) {
 const names = [...new Set(values.map(k=>outcomes[k]||label(k)))]
 const mixed = names.length>1, type=mixed?'mixed':values[0]
 return `<span class="outcome ${esc(type)}">${mixed?'Varies by group':esc(names[0])}</span>`
}
// In the standalone viewer the download and individual records share one local ZIP.
if (window.archive) {
 const raw=atob(window.archive.encoded)
 const bytes=new Uint8Array(raw.length)
 for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i)
 window.archive.zip=new Blob([bytes],{type:'application/zip'})
 delete window.archive.encoded
 $('database').href=URL.createObjectURL(window.archive.zip)
}
async function getText(path) {
 if (window.archive) {
   if(path==='visualizer/catalogue.json')return JSON.stringify(window.archive.catalogue)
   const entry=window.archive.zip.slice(...window.archive.ranges[path])
   return new Response(entry.stream().pipeThrough(new DecompressionStream('deflate-raw'))).text()
 }
 const response=await fetch(path)
 if(!response.ok) throw Error('Could not fetch '+path)
 return response.text()
}
$('help').onclick=()=>$('about').showModal()
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close())

// Share one inspector across procedures, including the exact original download.
let recordUrl
function setupInspector(r,raw) {
 const rows=[]
 function walk(v,path,section){
   if(v!==null && typeof v==='object' && Object.keys(v).length){
     for(const [k,val] of Object.entries(v)) walk(val,Array.isArray(v)?path+'['+k+']':path+'.'+k,section)
   } else rows.push({path,section,v,text:typeof v==='string'?v:JSON.stringify(v)})
 }
 if(recordUrl)URL.revokeObjectURL(recordUrl)
 recordUrl=URL.createObjectURL(new Blob([raw],{type:'application/json'}))
 for(const el of [$('download'),$('downloadFields')]){el.href=recordUrl;el.download=r.record_id+'.json'}
 $('title').textContent=r.product.brand+' · JSON record'
 $('group').replaceChildren(new Option('All sections',''))
 for(const [key,v] of Object.entries(r)){walk(v,key,key);$('group').add(new Option(key,key))}
 let rawMode=false
 function update(){
   $('tableMode').setAttribute('aria-pressed',!rawMode)
   $('rawMode').setAttribute('aria-pressed',rawMode)
   $('filter').hidden=rawMode
   const q=$('query').value.trim().toLowerCase()
   const filtered=rows.filter(x=>(!$('group').value||x.section===$('group').value)&&
    (!q||[x.path,x.text].some(y=>y.toLowerCase().includes(q))))
   $('count').textContent=(rawMode?'':filtered.length+' of ')+rows.length+' fields'
   const value=x=>typeof x.v!=='string'?'<code>'+esc(x.text)+'</code>':/^https:\/\//.test(x.text)?link(x.text,x.text):esc(x.text)
   $('records').innerHTML=rawMode?'<pre>'+esc(raw)+'</pre>':filtered.length?
    '<table><thead><tr><th>JSON field</th><th>Stored value</th></tr></thead><tbody>'+filtered.map(x=>'<tr><td>'+esc(x.path)+'</td><td>'+value(x)+'</td></tr>').join('')+'</tbody></table>':
    '<p class="empty">No fields match. Clear your search or choose another section.</p>'
   $('records').scrollTop=0
 }
 function open(path=''){
   rawMode=false
   $('group').value=path.split(/[.[]/)[0]
   $('query').value=path
   update()
   $('fields').showModal()
 }
 $('inspect').onclick=()=>open()
 $('query').oninput=update
 $('group').onchange=update
 $('tableMode').onclick=()=>{rawMode=false;update()}
 $('rawMode').onclick=()=>{rawMode=true;update()}
 $('assessment').onclick=ev=>{
   const b=ev.target.closest('[data-path]')
   if(b)open(b.dataset.path)
 }
}
