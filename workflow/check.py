"""Mechanical checks are separate from source interpretation and sign-off."""
from collections import Counter, defaultdict
import re
import jsonschema
from sources import ROOT, read, write, digest, norm
from tables import money
from findings import finding_tag

def resolve(obj,path):
    for part in path.lstrip('/').split('/'):
        obj=obj[int(part)] if isinstance(obj,list) else obj[part.replace('~1','/').replace('~0','~')]
    return obj

def walk(x):
    yield x
    if isinstance(x,(list,dict)):
        for v in (x.values() if isinstance(x,dict) else x):
            yield from walk(v)

def compact(s):
    return re.sub(r'\s+','',s).lower().replace('\u00ad','')

def qc(folder,d,ledger):
    m=read(folder/'manifest.json')
    raw=read(folder/'rows.json')
    errors=[]; notes=[]; stats=Counter()
    schema=jsonschema.Draft202012Validator(read(ROOT/'schema.json'),format_checker=jsonschema.FormatChecker())
    for e in schema.iter_errors(d):
        errors.append(e.json_path+' '+e.message[:175])
    if errors: return dict(errors=errors,notes=notes,counts={})
    def verify(ok,msg):
        if not ok: errors.append(msg)
    def warn(ok,msg):
        if not ok: notes.append(msg)
    def pointer(p):
        try: return resolve(d,p)
        except (KeyError,TypeError,IndexError,ValueError):
            errors.append('Broken pointer '+str(p))
    pages={}
    verify(d['sources']==m['sources'],'Source register changed')
    verify(digest((folder/'rows.json').read_bytes())==m['rows_sha256'],'Table candidates changed')
    for name,h in m['text_hashes'].items():
        verify(digest((folder/'sources'/name).read_bytes())==h,'Extracted text changed '+name)
    for k,r in m['sources'].items():
        transcript=(k.startswith('publication') and r.get('sha256_scope')
                    and m['text_hashes'].get(k+'.txt')==r['sha256'])
        source=folder/'sources'/(k+('.pdf' if 'pages' in r else '.txt' if transcript else '.json' if r.get('media_type')=='application/json' else '.html'))
        verify(digest(source.read_bytes())==r['sha256'],'Source hash mismatch '+k)
        stats['verified_source_files']+=1
        if 'pages' in r:
            pages[k]=source.with_suffix('.txt').read_text().split('\f')
            verify(len(pages[k])-(not pages[k][-1].strip())==r['pages'],'Page count '+k)
    for v in walk(d):
        if not isinstance(v,dict):continue
        if 'pdf_pages' in v:
            src=v.get('source')
            for p in v['pdf_pages']:
                verify(src in pages and isinstance(p,int) and 1<=p<=m['sources'][src]['pages'],f'Bad reference {src} p. {p}')
                stats['page_citations']+=1
        for p in v.get('field_paths',[]):pointer(p)
        for p,val in v.get('applied_values',{}).items(): verify(pointer(p)==val,'Amendment not applied at '+p)
    if errors: return dict(errors=errors,notes=notes,counts=dict(stats))
    def cited(refs,source=None):
        return ' '.join(pages[r['source']][p-1] for r in refs if not source or r['source']==source for p in r.get('pdf_pages',[]))
    meta=m['metadata']
    for k in ('procedure','decision_date','procedure_start','decision_url'):
        verify(d['assessment'][k]==meta[k],'Administrative mismatch '+k)
    verify(d['eligibility']==meta['eligibility'],'Eligibility mismatch')
    for k in ('brand','active_substance_de','company'): verify(d['product'][k]==meta[k],'Incorrect '+k)
    verify(d['record_id']=='DE-GBA-'+meta['procedure'],'Record ID')
    def ruling_source(entry,field):
        source=entry.get(field,'decision')
        if source!='decision':
            verify(('prior_decision' in pages or
                    (d['assessment']['assessment_pathway']=='reference_price_group' and 'Festbetragsgruppe' in pages['decision'][0])) and source=='reasons' and
                   {'decision','reasons'} <= {r['source'] for r in entry['references']},
                   'Unverified origin of an amending ruling')
        return source
    wording_source=ruling_source(d['indication'],'wording_source')
    for k in ('decision_scope_de','approved_wording_de'):
        cited_wording=cited(d['indication']['references'],wording_source)
        if wording_source=='reasons' and meta['brand'].upper()=='ALTUVOCT' and k=='approved_wording_de':
            # The cited SmPC is laid out in three columns. Section 4.1 occupies the middle one.
            cited_wording=' '.join(l[70:120].strip() for l in cited_wording.splitlines())
        verify(compact(d['indication'][k]) in compact(cited_wording),'Check German text '+k)
    for doc in meta['resolutions']:
        if doc['source']=='decision': continue
        addressed=any(doc['date']==a['date'] for a in d['assessment']['amendments'])
        rejected=any(doc['source']==r['source'] for s in d['source_inconsistencies'] for r in s['references'] if s['action']=='audit')
        verify(addressed or rejected,'Unexamined additional resolution '+doc['url'])
    seg=d['population_segmentation'];groups=d['patient_groups'];n=len(groups);stats['formal_groups']=n
    ids=[g['group_id'] for g in groups]
    verify(ids==seg['group_ids']==[d['record_id']+f'-{i:02d}' for i in range(1,n+1)],'Group IDs/order')
    verify(n==seg['number_of_groups']==d['summary']['patient_groups'] and seg['split_by_agency']==(n>1),'Population count')
    verify(len(set(g['label'] for g in groups))==n,'Duplicate group label')
    expected=groups[0]['hta_conclusion']
    verify(d['summary']['added_benefit']==(expected['extent'] if n==1 else 'see_patient_groups') and d['summary']['certainty']==(expected['certainty_grade'] if n==1 else None),'Overall rating')
    verify(d['summary']['review_flags']==len(d['publication_check']['review_flags']) and d['summary']['source_inconsistencies']==len(d['source_inconsistencies']),'Summary issue counts')
    verify(set(d['publication_check']['warning_ids'])=={w['id'] for w in d['source_inconsistencies'] if w['action']=='warning'},'Warning IDs')
    by_id={};known=set();paper_codes=defaultdict(set)
    current_rules=m.get('endpoint_rules')
    verify(current_rules == 2, 'Prepare a new case under endpoint rules 2')
    for ev in d['pivotal_trials']+d['additional_evidence']:
        eid=ev.get('trial_id',ev.get('evidence_id'))
        verify(eid not in known,'Duplicate evidence '+eid)
        known.add(eid)
        verify(set(ev.get('group_ids',[]))<=set(ids),'Unknown evidence population '+eid)
        design=ev.get('design',{})
        if design.get('randomised_by_arm') and design.get('randomised_n') and all(a.get('n') is not None for a in design['randomised_by_arm']):
            verify(sum(a['n'] for a in design['randomised_by_arm'])==design['randomised_n'],'Randomisation counts '+eid)
        if 'trial_id' in ev and not any(a['source'].startswith('publication') for ep in ev['endpoints'] for a in ep['analyses']):
            verify(bool(ev.get('paper_gap')),'Missing paper or documented paper gap '+eid)
        for ep in ev['endpoints']:
            seen_agency=False
            for a in ep['analyses']:
                aid=a['id']
                verify(aid not in by_id,'Duplicate analysis '+aid)
                by_id[aid]=(eid,ep['code'],a)
                verify(a['data_cutoff'] or a.get('cutoff_note'),'Missing cutoff note '+aid)
                if a['source'].startswith('publication'):
                    stats['paper_analyses']+=1
                    article=m['sources'].get(a['source'],{})
                    verify(not a.get('group_ids'),'Paper linked to a ruling '+aid)
                    verify(not article.get('trial_id') or article['trial_id']==eid,'Article trial mismatch '+aid)
                    verify(a['source_url'].split('#')[0]==article.get('url'),'Wrong paper URL '+aid)
                    if current_rules:
                        for key in ('role','analysis_type'):
                            verify(not re.search(r'sub[ _-]?group',str(a.get(key,'')),re.I),
                                   'Out-of-scope trial subgroup '+aid)
                    verify(not seen_agency and a.get('role'),'Paper order/role '+aid)
                    paper_codes[ep['section']].add(ep.get('instrument',ep['code']))
                else:
                    stats['agency_analyses']+=1
                    seen_agency=True
                    verify(a.get('group_ids') and set(a['group_ids'])<=set(ids),'Invalid group linkage '+aid)
                    verify(a.get('references') and a['source'] in pages and a['source_url'].split('#')[0]==m['sources'][a['source']]['url'],'Source URL or references '+aid)
                    if aid in ledger:
                        row=raw[ledger[aid]]
                        verify(row.get('data')==a['data'] and any(r['source']==row['source'] and row['page'] in r['pdf_pages'] for r in a['references']),'Row values or page mismatch '+aid)
                        stats['agency_rows_reconciled']+=1
                    elif a['data'] is not None:
                        notes.append('Verify manually transcribed row '+aid)
                if a['data'] is None:
                    stats['explicit_result_gaps']+=1
                    verify(bool(a.get('gap_reason')) and a['status']!='reported','Unsourced gap '+aid)
                    continue
                for v in walk(a['data']):
                    if not isinstance(v,dict):continue
                    events,N,pct=v.get('events'),v.get('n'),v.get('percent')
                    if events is not None and N is not None:
                        verify(0<=events<=N,'Event count '+aid)
                        if pct is not None and N:
                            tolerance=0.501 if type(pct) is int else 0.051
                            warn(abs(100*events/N-pct)<=tolerance,'Check printed percentage '+aid)
                            stats['event_percent_pairs']+=1
                    if pct is not None:verify(0<=pct<=100,'Percent range '+aid)
                    for key in ('ci95','median_ci95'):
                        ci=v.get(key)
                        if ci and None not in ci:
                            verify(len(ci)==2 and ci[0]<=ci[1],'Interval '+aid)
                            est=v.get('median' if key.startswith('median') else 'estimate')
                            if est is not None: verify(ci[0]<=est<=ci[1],'Estimate outside CI '+aid)
                    p=v.get('p_value')
                    if p is not None:
                        verify(0<=p<=1 and v.get('p_operator') in ['=','<','>','≤','≥','<=','>='],'P value '+aid)
                        ci=v.get('ci95')
                        if v.get('measure')=='HR' and ci and None not in ci and p<(0.025 if v.get('p_sidedness')=='one-sided' else 0.05) and v.get('p_operator') in ['=','<','≤']:
                            warn(not (ci[0]<=1<=ci[1]),'Check HR interval and reported p-value '+aid)
    for k,vals in paper_codes.items():verify(len(vals)<=5,'Publication concept limit '+k)
    for aid,(_,_,a) in by_id.items():
        verify(set(a.get('input_analysis_ids',[]))<=by_id.keys(),'Missing input analysis '+aid)
    summary_pages=set()
    for grp in groups:
        gid=grp['group_id'];c=grp['hta_conclusion']
        ruling=c['rating_de'].lower()
        rating_source=ruling_source(c,'rating_source')
        page=pages[rating_source][c['source_page']-1] if 1<=c['source_page']<=m['sources'][rating_source]['pages'] else ''
        verify(compact(ruling) in compact(page),'German ruling '+gid)
        verify(compact(grp['population_de']) in compact(cited(grp['references'],ruling_source(grp,'population_source'))),'German population '+gid)
        if c.get('comparator_de'):verify(compact(c['comparator_de']) in compact(cited(c['references'],'decision')),'Ruling comparator '+gid)
        if 'geringeren nutzen' in ruling:verify(c['extent']=='less_benefit','Less benefit '+gid)
        if 'nicht belegt' in ruling:verify(c['extent']=='added_benefit_not_proven' and c['certainty_grade'] is None,'Unproven benefit '+gid)
        for term,level in [('anhaltspunkt','hint'),('hinweis','indication'),('beleg für','proof')]:
            if term in ruling:verify(c['certainty_grade']==level,'Certainty '+gid)
        for term,level in [('beträchtlich','considerable'),('erheblich','major'),('geringen','minor')]:
            if term in ruling and 'nicht '+term not in ruling:verify(c['extent']==level,'Extent '+gid)
        for r in grp['results_summary_references']:
            if r['source']=='decision':summary_pages.update(r['pdf_pages'])
        elig=grp.get('estimated_eligible_population') or {}
        for bound in ('low','high','amount'):
            if isinstance(elig.get(bound),int):
                evidence=cited(elig.get('references',[]))
                millions={int(n)*1000000 for n in re.findall(r'(?<![\d.,])(\d+)\s+Millionen\s+Patient',evidence)}
                verify(str(elig[bound]) in re.sub(r'[.\s]','',evidence) or elig[bound] in millions,'Eligible population '+bound)
        links=set(grp['pivotal_trial_ids']+grp['additional_evidence_ids'])
        verify(links<=known,'Unknown group evidence '+gid)
        verify(grp['agency_comparators'] or grp.get('comparator_gap'),'Missing comparator gap '+gid)
        for comp in grp['agency_comparators']:
            verify(comp.get('cost_paths') or comp.get('cost_gap'),'Missing cost link '+comp['name'])
            for p in comp.get('cost_paths',[]):
                verify(re.fullmatch(r'/economic_evidence/\d+/comparator_cost/options/\d+',p) and pointer(p) and pointer('/'.join(p.split('/')[:3]))['group_id']==gid,'Cost link '+p)
        findings=grp['endpoint_assessments']
        verify(findings or grp.get('evidence_gap'),'Missing evidence gap '+gid)
        stats['agency_findings']+=len(findings)
        for e in findings:
            if current_rules or 'tag' in e:
                try:
                    tag=finding_tag(e)
                except ValueError as err:
                    errors.append(gid+' '+str(err))
                else:
                    verify(e.get('tag')==tag,f"Expected tag {tag} for {gid} {e['endpoint_code']}")
            verify(e['evidence_id'] in links,'Unlinked evidence '+e['evidence_id'])
            verify({'decision','reasons'}<={r['source'] for r in e['references']},'Missing interpretation reference '+e['endpoint_code'])
            for aid in e['analysis_ids']:
                eid,code,a=by_id.get(aid,(None,None,{}))
                verify(eid==e['evidence_id'] and code==e['endpoint_code'] and gid in a.get('group_ids',[]),'Wrong group/endpoint/analysis '+aid)
        critique=grp['agency_critique']
        for para in critique['decision_rationale']:
            verify(set(para['endpoint_codes'])<={e['endpoint_code'] for e in findings},'Unlinked rationale '+gid)
            if current_rules:
                # Only the reviewer can distinguish a result from a discussion
                # of its uncertainty. Either paragraph may link to OS alone.
                topic=para['topic'].strip()
                verify(bool(topic),'Empty rationale heading for '+gid)
                verify(topic not in para['endpoint_codes'],
                       f"Use a descriptive heading instead of the endpoint code {topic} for {gid}")
        verify(all(1<=j<=len(critique['decision_rationale']) for j in critique['overview_paragraphs']),'Overview indices '+gid)
    historical=d['assessment'].get('superseded_results')
    if historical:
        old=cited(historical['references'],'decision')
        verify('durch die folgenden Angaben ersetzt' in norm(old) and 'prior_decision' in pages,'Unverified quoted earlier table')
        for r in historical['references']:
            if r['source']=='decision':summary_pages.update(r['pdf_pages'])
    verify(set(m['summary_page_candidates'])<=summary_pages,'Unaccounted summary table page')
    warn(len(m['summary_page_candidates'])==n,'Check summary table count against populations manually')
    verify(set(e['group_id'] for e in d['economic_evidence'])==set(ids),'Economic records or gaps per group')
    for i,eco in enumerate(d['economic_evidence']):
        for side in ('intervention','comparator_cost'):
            for j,opt in enumerate(eco.get(side,{}).get('options',[])):
                path=f'/economic_evidence/{i}/{side}/options/{j}'
                stats['treatment_options']+=1
                vals={k:opt[k] for k in ('amount','low','high') if k in opt}
                verify(set(vals) in (set(),{'amount'},{'low','high'}) and opt.get('low',0)<=opt.get('high',0),'Cost shape '+path)
                verify(all(r['source']=='decision' or re.fullmatch('amendment[0-9]*',r['source']) for r in opt['references']),'Invalid price source '+path)
                price_text=cited(opt['references'])
                price_text=re.sub(r'(?<=\d)[ \t]*,[ \t]*(?=\d\d\b)',',',price_text)
                # A superscript note marker can separate the cents and euro sign.
                printed=money(re.sub(r'(,\d{2})[ \t]+\d{1,2}[ \t]*€',r'\1 €',price_text))
                # In a range the currency can appear only after the upper limit.
                for lo in re.findall(r'(?<![\d.,])(\d{1,3}(?:[. ]\d{3})*,\d{2})\s*(?:bis|[–—-])\s*\d[\d. ]*,\d{2}\s*€',price_text):
                    printed.append(float(re.sub(r'[. ]','',lo).replace(',','.')))
                # Whole euros, and replacement clauses or totals with the currency left implicit.
                printed.extend(float(re.sub(r'[.\s]','',v)) for v in re.findall(r'(?<![\d.,])(\d{1,3}(?:[. ]\d{3})+|\d+)\s*€',price_text))
                for literal in re.findall(r'(?i)(?:Gesamt:?|Angabe „|Cisplatin|Idarubicin) *([0-9]+(?:[. ]\d{3})*,\d\d)(?!\d)',price_text):
                    printed.append(float(re.sub(r'[. ]','',literal).replace(',','.')))
                # Some cost-table cells omit the euro sign. Require the named regimen and
                # a complete price cell or range at the end of the same printed line.
                pattern=r'([0-9]+(?:[. ]\d{3})*,\d{2})'
                linepat=r'(?im)^[ \t]*'+re.escape(opt['name'])+r'[ \t]+'+pattern+r'[ \t]*€?(?:[ \t]*(?:bis|[-–—])[ \t]*'+pattern+r'[ \t]*€?)?[ \t]*$'
                for limits in re.findall(linepat,price_text):
                    printed.extend(float(re.sub(r'[. ]','',v).replace(',','.')) for v in limits if v)
                verify(all(v>=0 and v in printed for v in vals.values()),'Price absent from cited pages '+path)
                if path in ledger:
                    verify(vals==raw[ledger[path]]['cost'],'Amount mismatch '+path)
                    stats['cost_rows_reconciled']+=1
    return dict(errors=errors,notes=notes,counts=dict(stats))

def validate(folder):
    d=read(folder/'draft.json')
    report=qc(folder,d,read(folder/'ledger.json'))
    report['draft_sha256']=digest((folder/'draft.json').read_bytes())
    write(folder/'checks.json',report)
    if report['errors']:raise ValueError(str(report['errors'][:8]))
    return report
