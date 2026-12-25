"""Compile analyst decisions and exact table values into a single Open HTA draft."""
from sources import read, write, digest
from findings import finding_tag
from copy import deepcopy

def compile_draft(folder):
    d=read(folder/'author.json')
    m=read(folder/'manifest.json')
    meta=m['metadata']
    rows=read(folder/'rows.json')
    if digest((folder/'rows.json').read_bytes())!=m['rows_sha256']:
        raise ValueError('Candidate file changed, re-prepare from frozen sources')
    groups=d['patient_groups']
    # Preserve pre-policy snapshots and their independent review hashes.
    if m.get('endpoint_rules'):
        for group in groups:
            for item in group['endpoint_assessments']:
                tag=finding_tag(item)
                if item.get('tag',tag)!=tag:
                    raise ValueError('Conflicting endpoint tag for '+item['endpoint_code'])
                item['tag']=tag
    ids=[g['group_id'] for g in groups]
    product=dict(d['product'],metadata_source='procedure',**{k:meta[k] for k in ('brand','active_substance_de','company')})
    assessment=dict(d['assessment'],jurisdiction='DE',agency='Gemeinsamer Bundesausschuss (G-BA)',
                    **{k:meta[k] for k in ('procedure','procedure_start','decision_date','decision_url')})
    segmentation=dict(d['population_segmentation'],target_population=d['indication']['population'],group_ids=ids,
                      number_of_groups=len(ids),split_by_agency=len(groups)>1)
    issues=d['source_inconsistencies']
    flags=d['publication_check']['review_flags']
    pub=dict(released=False,human_source_verification='pending',independent_ai_review='pending',
             warning_ids=[w['id'] for w in issues if w['action']=='warning'],review_flags=flags)
    con=groups[0]['hta_conclusion']
    summary=dict(product=product['brand'],indication=d['indication']['population'],patient_groups=len(ids),
                 added_benefit=con['extent'] if len(ids)==1 else 'see_patient_groups',
                 certainty=con['certainty_grade'] if len(ids)==1 else None,source_inconsistencies=len(issues),review_flags=len(flags))
    out=dict(record_id='DE-GBA-'+meta['procedure'],schema_version='gba-3.4-example',method_revision='3.4-proposed',
            review_status='draft_pending_human_verification',checked_on=None,source_policy='gba_and_main_trial_paper',
            summary=summary,product=product,indication=d['indication'],assessment=assessment,eligibility=meta['eligibility'],
            population_segmentation=segmentation,patient_groups=groups,pivotal_trials=d['pivotal_trials'],
            additional_evidence=d['additional_evidence'],economic_evidence=d['economic_evidence'],inconsistency_policy='1.0',
            source_inconsistencies=issues,extraction_errors=d['extraction_errors'],publication_check=pub,sources=m['sources'])
    ledger={}
    for ev in out['pivotal_trials']+out['additional_evidence']:
        for e in ev['endpoints']:
            for a in e['analyses']:
                if 'table_row' in a:
                    key=a.pop('table_row')
                    row=rows[key]
                    if a['source']!=row['source'] or a.get('data') is not None:
                        raise ValueError('Row source mismatch or duplicated data '+key)
                    if not any(r['source']==row['source'] and row['page'] in r['pdf_pages'] for r in a['references']):
                        raise ValueError('Row page not referenced '+key)
                    a['data']=deepcopy(row['data'])
                    ledger[a['id']]=key
                if 'source_url' not in a:
                    k=a['source']
                    p=next(r['pdf_pages'][0] for r in a['references'] if r['source']==k)
                    a['source_url']=m['sources'][k]['url']+'#page='+str(p)
    for i,eco in enumerate(out['economic_evidence']):
        for side in ('intervention','comparator_cost'):
            for j,opt in enumerate(eco.get(side,{}).get('options',[])):
                if 'cost_row' in opt:
                    key=opt.pop('cost_row')
                    row=rows[key]
                    if set(opt)&{'low','high','amount'} or not any(r['source']==row['source'] and row['page'] in r['pdf_pages'] for r in opt['references']):
                        raise ValueError('Cost row conflict '+key)
                    opt.update(row['cost'])
                    ledger[f'/economic_evidence/{i}/{side}/options/{j}']=key
    return out,ledger

def build(folder):
    out,ledger=compile_draft(folder)
    write(folder/'ledger.json',ledger)
    write(folder/'draft.json',out)
    return out
