// Each navigation derives a fresh view of the selected G-BA population.
const tabs = [
 ['overview','grid','Overview'],['clinical','pulse','Clinical evidence'],
 ['safety','shield','Safety & PROs'],['economics','money','Economics'],['sources','book','Sources & review']
]
const tags = {'Favourable':'good','Negative':'bad','Not usable':'grey','No difference':'neutral','No rating impact':'info'}
const sourceNames={procedure:'G-BA procedure',decision:'Decision',reasons:'Written reasons',
 assessment:'Benefit assessment',assessment_amendment:'Assessment amendment',publication:'Trial paper'}
const sourceName = k => sourceNames[k]||label(k)
const money = n => n.toLocaleString('en-IE',{style:'currency',currency:'EUR'})
const number = n => n.toLocaleString('en-GB')
const note = s => s?`<p class="note">${html(s)}</p>`:''
const prices = o => Number.isFinite(o.amount)?money(o.amount):Number.isFinite(o.low)&&Number.isFinite(o.high)?
 money(o.low)+' – '+money(o.high):''
function formatN(estimate) {
 if(!estimate)return ''
 const e=estimate.shared_estimate||estimate
 const size=Number.isFinite(e.amount)?number(e.amount):Number.isFinite(e.low)&&Number.isFinite(e.high)?
   number(e.low)+'–'+number(e.high):''
 return size?((estimate.approximate?'Approx. ':'')+size+(estimate.shared_estimate?' across groups':'')):''
}
function renderAssessment(r,p,fresh) {
 const groups=r.patient_groups, a=r.assessment, ind=r.indication, product=r.product
 const groupIndex=Math.max(0,groups.findIndex(g=>g.label===p.get('group')))
 const g=groups[groupIndex], c=g.hta_conclusion, eligible=g.estimated_eligible_population
 const gp='patient_groups['+groupIndex+']'
 const id=proc({id:r.record_id}), selectedTab=Math.max(0,tabs.findIndex(([key])=>key===p.get('tab')))
 const tabURL=(i,anchor='')=>esc(route({tab:tabs[i][0],anchor}))
 const groupField=(suffix='',title)=>inspect(gp+suffix,title)
 const warnings=[...r.source_inconsistencies,...r.publication_check.review_flags]
 const refList=(refs=[])=>refs.map(({source:k,pdf_pages:pages,locator,role})=>{
   const url=r.sources[k]?.url, name=sourceName(k)+(role==='context_only'?' (context)':'')
   if(!pages?.length)return link(url,locator||name)
   return [...new Set(pages)].sort((a,b)=>a-b).map((page,i)=>link(url+'#page='+page,(i?'':name+' ')+'p. '+page)).join(', ')
 }).join(' · ')
 const refs=list=>list?.length?`<div class="refline">${refList(list)}</div>`:''
 const block=(heading,text,list)=>`<div class="block"><h3>${html(heading)}</h3><p>${html(text)}</p>${refs(list)}</div>`
 const studies=[], all=[]
 for(const [key,allowed] of [['pivotal_trials',g.pivotal_trial_ids],['additional_evidence',g.additional_evidence_ids]]){
   r[key].forEach((ev,i)=>{
     const title=ev.trial_id||ev.evidence_id,path=key+'['+i+']'
     if(!allowed.includes(title))return
     studies.push({ev,title,path})
     ev.endpoints.forEach((ep,j)=>ep.analyses.forEach((x,k)=>{
       const paper=x.source.startsWith('publication')
       if(!paper&&!x.group_ids?.includes(g.group_id))return
       all.push({x,ep,paper,title,path:path+'.endpoints['+j+'].analyses['+k+']',key:'row-'+all.length})
     }))
   })
 }
 const byId=new Map(all.map(v=>[v.x.id,v]))
 const sourceLabel=v=>v.paper?'Trial paper':'G-BA'
 const rowLink=v=>`<a href="${tabURL(v.ep.section==='clinical'?1:2,v.key)}">See analysis ${icon('right',14)}</a>`
 const showTitle=v=>v.ep.label||label(v.ep.code)
 const rationale=g.agency_critique.decision_rationale||[]
 const findings=g.endpoint_assessments
 const groupOptions=groups.map((x,i)=>`<option value="${esc(x.label)}" ${i===groupIndex?'selected':''}>Group ${esc(x.label)} · ${esc(x.short_label||x.population)}</option>`).join('')
 const banner=`<section class="hero detailHero">
   <div class="meta"><span><b class="flag"></b>Germany</span><span>G-BA</span><span>${esc(id)}</span>
   <span>${icon('calendar',15)} ${esc(date(a.decision_date))}</span><b class="draft">${a.historical_only?'Historical only':'Research draft'}</b></div>
   <h1>${esc(product.brand)} <span>(${esc(product.active_substance)})</span></h1>
   <p>${esc(ind.population)}</p>
 </section>
 ${groups.length>1?`<div class="groupbar"><label for="population">${icon('users')} Patient group</label><label class="select">
 <select id="population">${groupOptions}</select>${icon('chevron')}</label><span>${groupIndex+1} of ${groups.length}</span></div>`:''}
 <nav aria-label="Assessment sections">${tabs.map(([key,ic,text],i)=>`<a href="${tabURL(i)}" ${i===selectedTab?'aria-current="page"':''}>${icon(ic)}${text}${i===4&&warnings.length?`<span class="count">${warnings.length}</span>`:''}</a>`).join('')}</nav>`

 function findingList(){
   if(!findings.length)return ''
   const body=findings.map((e,i)=>{
     const linked=e.analysis_ids.map(k=>byId.get(k)).filter(Boolean)
     const v=linked[0]
     return `<details class="measure" id="finding-${i}"><summary>${esc(v?showTitle(v):label(e.endpoint_code))}
       <span class="tag ${tags[e.tag]}">${esc(e.tag)}</span>${icon('chevron',16)}</summary>
       <p>${esc(e.agency_reason)}</p>${refs(e.references)}
       <div class="links">${v?rowLink(v):''}${groupField('.endpoint_assessments['+i+']','Finding JSON')}</div></details>`
   }).join('')
   return card('book','G-BA endpoint selection and findings',body,groupField('.endpoint_assessments'),true)
 }
 function population(){
   return card('users','Population and comparators',dl([
      ['Patient group',html(g.population)],['Regimen',html(ind.regimen)],
      ['Eligible patients',formatN(eligible)+note(eligible?.note)],
      ['Comparator',html(c.comparator||g.comparator_gap)],['Trial selection',html(g.lead_trial_basis)]
   ])+refs(g.references)+refs(eligible?.references)+
    (g.agency_comparators.length?fold('G-BA comparator options',g.agency_comparators.map(o=>block(o.name,o.conditions||o.condition||o.cost_gap,o.references)).join('')):''),
    groupField('','Group JSON'))
 }
 function overview(){
   const decision=card('scale','G-BA decision',`<div class="verdict">
      <div><small>Added benefit</small><strong class="${esc(c.extent)}">${esc(outcomes[c.extent]||label(c.extent))}</strong></div>
      <div><small>Certainty of evidence</small><strong>${esc(label(c.certainty_grade)||'—')}</strong></div></div>
      <p>${html(g.decision_basis)}</p>${refs(c.references)}
      ${rationale.length?fold('Full G-BA rationale',rationale.map(part=>block(part.topic,part.text,part.references)).join('')):''}`,
      groupField('.hta_conclusion'))
   const details=card('file','Assessment details',dl([
      ['Company',html(product.company)],['Procedure',html(a.procedure)],['Assessment type',html(a.scope_label)],
      ['Pathway',esc(label(a.assessment_pathway))],['Procedure start',esc(date(a.procedure_start))],
      ['Decision',link(a.decision_url,date(a.decision_date))],['Sources',link(r.sources.procedure.url,'G-BA procedure')]
   ])+fold('Official German wording',`<div lang="de">${block('Anwendungsgebiet',ind.approved_wording_de,ind.references)}${block('Zusatznutzen',c.rating_de,c.references)}</div>`),inspect('assessment'))
   const chart=survivalCard()
   const studiesCard=card('pulse','Clinical evidence',note(g.evidence_gap?.reason||g.lead_trial_basis)+
    studies.map(s=>`<div class="studyLink"><a href="${tabURL(1)}">${esc(s.title)}</a>${note(s.ev.question||s.ev.design?.population)}</div>`).join('')+
    (studies.length?'':'<p>No studies linked to this patient group.</p>')+refs(g.evidence_gap?.references))
   return decision+(chart||population())+findingList()+details+(chart?population():studiesCard)
 }
 const survival=all.filter(v=>{
   const {intervention:t,comparator:b}=v.x.data||{}
   return ['OS','PFS'].includes(v.ep.code)&&v.ep.section==='clinical'&&
     [t,b].every(arm=>Number.isFinite(arm?.median)&&arm.median>=0)&&t.unit&&t.unit===b.unit
 }).sort((a,b)=>Number(a.paper)-Number(b.paper)||Number(b.ep.code==='OS')-Number(a.ep.code==='OS'))
 function survivalCard(){
   if(!survival.length)return ''
   const selector=`<label class="select"><select id="metric" aria-label="Survival measure and source">
    ${survival.map((v,i)=>`<option value="${i}">${esc(showTitle(v))} · ${sourceLabel(v)} · ${esc(v.title)} ${esc(v.x.data_cutoff||'')}</option>`).join('')}</select>${icon('chevron')}</label>`
   return card('chart','Median survival',selector+'<div id="chart">'+chartBody(survival[0])+'</div>')
 }
 function chartBody(v){
   const {x}=v,d=x.data,t=d.intervention,b=d.comparator,f=d.effect
   const bars=[t,b].map((arm,i)=>`<div class="arm"><div><span>${html((i?x.comparator:x.intervention)||(i?'Comparator':'Intervention'))}</span>
    <strong>${arm.median} ${esc(arm.unit)}</strong></div><div class="rail"><i style="width:${90*arm.median/(Math.max(t.median,b.median)||1)}%"></i></div></div>`).join('')
   return note(x.population)+bars+(f?.estimate!=null?`<div class="stats">
    <div><small>${esc(f.measure||'Estimate')}</small><b>${html(f.estimate)}</b></div>
    <div><small>95% CI</small><b>${esc(f.ci95?.map(x=>x??'NE').join('–')||'—')}</b></div>
    <div><small>${esc(f.p_sidedness||'')} p-value</small><b>${f.p_value==null?'—':esc((f.p_operator||'')+' '+f.p_value)}</b></div></div>`:'')+
    `<div class="links">${link(x.source_url,sourceLabel(v))}${inspect(v.path,'View fields')}${rowLink(v)}</div>`
 }

 function design(){
   return card('pulse','Studies and other evidence',note(g.lead_trial_basis)+studies.map(({title,path,ev})=>{
     const d=ev.design||{}
     return fold(title,dl([
       ['Registry',html(ev.registry_id)],['Design',html(ev.type_detail||ev.role)],
       ['Phase',html(d.phase)],['Randomised',d.randomised_n!=null?html(d.randomised_n):d.randomised===true?'Yes':d.randomised===false?'No':''],
       ['Masking',html(d.masking)],['Population',html(d.population||ev.population)],
       ['Eligibility',html(d.eligibility)],['Intervention',html(d.interventions||ev.intervention)],
       ['Control',html(d.trial_control_arms||ev.comparator)],['Research question',html(ev.question)],
       ['Method',html(ev.methodology?.method)],['Trial report',ev.links?.publication?link(ev.links.publication,ev.links.publication_title||'Open trial paper'):'']
     ])+refs(d.references||ev.methodology?.references)+inspect(path,'Study JSON'))
   }).join('')+refs(g.evidence_gap?.references),inspect('pivotal_trials','Trial JSON'),true)
 }
 function arm(v){
   if(v==null)return '—'
   if(typeof v!=='object')return html(v)
   const value=v.median!=null&&v.unit?html(v.median)+' '+html(v.unit):
     (v.percent!=null?html(v.percent)+'%':'')
   if(!value)return html(v.text||v)
   const ci=v.median!=null?v.median_ci95:v.ci95
   return `<strong>${value}</strong>${Array.isArray(ci)?note('95% CI '+ci.map(n=>n??'NE').join('–')):''}
   ${v.events!=null&&v.n!=null?note(v.events+'/'+v.n+(v.median!=null&&v.percent!=null?' ('+v.percent+'%)':'')):''}`
 }
 function effect(d){
   const f=d.effect
   if(!f||f.estimate==null)return html(f?.text||f||d.effect_gap||'—')
   return `<strong>${esc(f.measure||'')} ${html(f.estimate)}</strong>`+
    (Array.isArray(f.ci95)?note('95% CI '+f.ci95.map(n=>n??'NE').join('–')):'')+
    (f.p_value!=null?note([f.p_sidedness,'p',f.p_operator,f.p_value].filter(v=>v!=null).join(' ')):'')
 }
 function evidence(i){
   const rows=all.filter(v=>(v.ep.section==='clinical')===(i===1))
   const buckets=new Map()
   for(const v of rows){
     const name=showTitle(v)
     if(!buckets.has(name))buckets.set(name,[])
     buckets.get(name).push(v)
   }
   const sections=[...buckets].map(([name,list])=>`<section class="endpoint"><h3>${esc(name)}</h3>
     ${list.sort((a,b)=>Number(a.paper)-Number(b.paper)).map(v=>{
       const {x}=v,d=x.data,idx=findings.findIndex(f=>f.analysis_ids.includes(x.id))
       const showArms=d&&(d.intervention!=null||d.comparator!=null||d.effect!=null)
       return `<article class="analysis" id="${v.key}" data-origin="${v.paper?'paper':'agency'}">
         <div class="analysisHead">${link(x.source_url,sourceLabel(v))}<b>${esc(v.title)}</b>
         ${x.data_cutoff?`<span>Cutoff ${esc(date(x.data_cutoff))}</span>`:''}${inspect(v.path,'JSON')}</div>
         ${note(x.population)}${note(x.measurement)}
         ${showArms?`<div class="arms"><div><small>${html(x.intervention||'Intervention')}</small>${arm(d.intervention)}</div>
           <div><small>${html(x.comparator||'Comparator')}</small>${arm(d.comparator)}</div>
           <div><small>Effect estimate</small>${effect(d)}</div></div>`:
           `<p class="gap">${html(x.gap_reason||d||label(x.status))}</p>`}
         ${fold('Analysis details',dl([['Analysis ID',esc(x.id)],['Measurement',html(x.measurement)],
           ['Cutoff note',html(x.cutoff_note)],['Follow-up',html(x.follow_up)],['Statistical test',html(x.statistical_test)],
           ['Notes',html(x.testing_note||d?.note)],['Source',link(x.source_url,x.locator||sourceLabel(v))],
           ['G-BA finding',idx>=0?`<a href="${tabURL(0,'finding-'+idx)}">${esc(findings[idx].tag)} ↗</a>`:'']])+
           refs(x.references)+(d?inspect(v.path+'.data','View all result fields'):''))}
       </article>`
     }).join('')}</section>`).join('')
   const filters=`<div class="evidenceTools"><input type="search" id="within" placeholder="Search outcomes, studies or populations" aria-label="Search analyses">
     <select id="origin" aria-label="Filter by source"><option value="">All sources</option><option value="agency">G-BA</option><option value="paper">Trial paper</option></select></div>
     <p id="analysisCount" class="note" role="status">${rows.length} analyses</p>`
   return (i===1&&studies.length?design():'')+card(i===1?'chart':'shield',i===1?'Clinical evidence':'Safety and patient-reported outcomes',
     rows.length?(rows.some(v=>v.paper)?note('Trial papers may cover a broader population. G-BA results refer to the selected group.'):'')+filters+sections:
     `<p>${html(g.evidence_gap?.reason||'No analyses in this section for the selected group.')}</p>${refs(g.evidence_gap?.references)}`,'',true)
 }
 function economics(){
   const costRow=(o,path)=>`<div class="cost"><div class="line"><h3>${html(o.name)}</h3><strong>${esc(prices(o))}</strong></div>
      ${[o.period,o.condition,o.note,o.cost_gap].map(note).join('')}
      ${o.components?.length?fold('Cost components',dl(o.components.map(v=>[v.name,esc(prices(v))||html(v.note||v.cost_gap)]))):''}
      <div class="links">${refList(o.references)}${inspect(path,'JSON')}</div></div>`
   return r.economic_evidence.map((row,i)=>{
      if(row.group_id!==g.group_id)return ''
      const path=`economic_evidence[${i}]`
      const units={per_patient_per_year:'Annual cost per patient',per_patient_first_year:'First-year cost per patient',
        per_patient_once:'One-time cost per patient',per_patient_one_off_treatment:'One-time cost per patient'}
      const list=side=>(row[side]?.options||[]).map((o,n)=>{
        if(o.applicable_group_ids&&!o.applicable_group_ids.includes(g.group_id))return ''
        const item=costRow(o,path+'.'+side+'.options['+n+']')
        return o.unmatched_comparator_issue_id?fold('Unmatched cost in the decision',note(r.source_inconsistencies.find(s=>s.id===o.unmatched_comparator_issue_id)?.issue)+item):item
      }).join('')
      const title=units[row.unit]||label(row.unit)||'Treatment costs'
      const gaps=g.agency_comparators.filter(o=>o.cost_gap).map(o=>block(o.name,o.cost_gap,o.references)).join('')
      return card('money',title,dl([['Price date',esc(date(row.price_date))],['Eligible patients',formatN(eligible)+note(eligible?.note)]])+note(row.note)+note(row.economic_gap)+refs(eligible?.references),inspect(path),true)+
        card('pulse','Intervention',list('intervention')||note(row.intervention?.cost_gap||'No intervention cost reported.'))+
        card('scale','Comparators',(list('comparator_cost')+gaps)||note(row.comparator_cost?.cost_gap||g.comparator_gap||'No comparator cost reported.'))
   }).join('')
 }
 function sources(){
   const sourceRows=Object.entries(r.sources).map(([k,s])=>`<div class="source"><div>${link(s.url,sourceName(k))}${note(s.trial_ids||s.title)}</div>
    <small>${s.pages?esc(s.pages)+' pp.':''}</small>${inspect('sources.'+k,'JSON')}</div>`).join('')
   const changes=a.amendments.map(o=>block('Amendment · '+date(o.date),o.change,o.references)).join('')
   const issues=warnings.map(w=>fold(w.issue||w.reason||w.id,note(w.note)+note(w.handling)+refs(w.references)+
     (w.field_paths||[]).map(v=>inspect(v.slice(1).replace(/\/(\d+)(?=\/|$)/g,'[$1]').replaceAll('/','.'),'View related fields')).join(''))).join('')
   return card('book','Source documents',sourceRows+changes,inspect('sources','JSON'))+
    card('file','Sources & review',dl([['Review status',esc(label(r.review_status))],['Independent AI review',esc(label(r.publication_check.independent_ai_review))],
      ['Checked',esc(date(r.checked_on))],['Method',html(r.method_revision)]]),inspect('publication_check','JSON'))+
    card('info','Source discrepancies and review flags',issues||'<p>No discrepancies or review flags recorded.</p>',inspect('source_inconsistencies','JSON'),true)
 }
 const view=[overview,()=>evidence(1),()=>evidence(2),economics,sources][selectedTab]()
 $('detail').innerHTML=banner+`<div class="grid">${view}</div>`
 const nav=$('detail').querySelector('nav')
 const current=nav.querySelector('[aria-current]')
 if(nav.scrollWidth>nav.clientWidth)nav.scrollLeft=current.offsetLeft-nav.offsetLeft-(nav.clientWidth-current.offsetWidth)/2
 if($('metric'))$('metric').onchange=()=>{$('chart').innerHTML=chartBody(survival[$('metric').value])}
 if($('population'))$('population').onchange=()=>{location.hash=route({group:$('population').value,anchor:null})}
 if($('within')){
   const filter=()=>{
     const terms=normalize($('within').value).split(' ')
     let total=0
     for(const section of $('detail').querySelectorAll('.endpoint')){
       const name=section.querySelector('h3').textContent
       for(const row of section.querySelectorAll('article')){
         const text=normalize(name+' '+row.textContent)
         row.hidden=($('origin').value&&row.dataset.origin!==$('origin').value)||!terms.every(t=>text.includes(t))
         if(!row.hidden)total++
       }
       section.hidden=!section.querySelector('article:not([hidden])')
     }
     $('analysisCount').textContent=total===0?'No matching analyses':total+(total===1?' analysis':' analyses')
   }
   $('within').oninput=filter
   $('origin').onchange=filter
 }
 const anchor=p.get('anchor')
 const target=anchor&&/^(row|finding)-\d+$/.test(anchor)?$(anchor):null
 if(target){
   if(target.matches('details'))target.open=true
   target.classList.add('pointed')
   target.scrollIntoView({block:'start'})
 }else if(!fresh&&document.querySelector('nav').getBoundingClientRect().top<0){
   document.querySelector('.groupbar, nav').scrollIntoView()
 }
}
