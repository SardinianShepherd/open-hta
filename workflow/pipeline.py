"""Run from the project folder. See README.md for end-to-end examples."""
import argparse, concurrent.futures, json, subprocess, time
from pathlib import Path
from sources import ROOT, prepare, read, write, discover, digest
from build import build
from check import validate

def independent(folder):
    report=validate(folder)
    review=read(folder/'review.json')
    if review['draft_sha256']!=report['draft_sha256']:
        raise ValueError('Draft changed since review. A new independent review is required.')
    checks = review.get('checks')
    if (review.get('verdict') != 'pass' or review.get('issues') != []
            or not isinstance(checks, list) or not checks
            or not all(isinstance(x, str) and x.strip() for x in checks)):
        raise ValueError('Review has open findings. See review.json')
    d=read(folder/'draft.json')
    if any(w['action']=='hold' for w in d['source_inconsistencies']):
        raise ValueError('Unresolved source hold')
    d['publication_check']['independent_ai_review']='completed'
    write(folder/'assessment.json',d)
    return d

def agent(folder,stage,model,timeout):
    # New read-only CLI process for each role. All outputs are parsed as data.
    dest=folder/(stage+'.json')
    if dest.exists(): return
    prompt=(ROOT/(stage+'.md')).read_text()+'\n'
    prompt+='\n'+(ROOT/'endpoints.md').read_text()+'\n'
    if stage=='author':
        prompt+='\nThe output schema describes the compiled record.\n'+(ROOT/'schema.json').read_text()
    else:
        prompt+='\nExpected SHA-256 of draft.json is '+digest((folder/'draft.json').read_bytes())+'.'
    cmd=['codex','exec','--ephemeral','--skip-git-repo-check','--sandbox','read-only','--output-last-message',str(dest.with_suffix('.response'))]
    if model: cmd+=['--model',model]
    result=subprocess.run(cmd+['-'],cwd=folder,input=prompt,text=True,capture_output=True,timeout=timeout)
    if result.returncode: raise RuntimeError(f'{stage} CLI failed: '+result.stderr[-400:])
    raw=dest.with_suffix('.response').read_text().strip()
    obj=json.loads(raw)
    if not isinstance(obj,dict):raise ValueError('Expected an object from '+stage)
    write(dest,obj)

def process(job,args):
    start=time.perf_counter()
    folder=args.root/str(job['id'])
    result=dict(id=job['id'])
    try:
        if args.mode in ('prepare','run'):prepare(folder,job)
        m=read(folder/'manifest.json')
        if m['job']!=job: raise ValueError('Job differs from frozen snapshot')
        result['procedure']=m['metadata']['procedure']
        if args.mode=='prepare':
            result['status']='ready_for_author'
        else:
            if args.mode=='run':agent(folder,'author',args.model,args.timeout)
            build(folder)
            output=folder/'assessment.json'
            # If a new draft supersedes a verified one, retain the old files under their hash.
            if output.exists():
                prior=read(output)
                prior['publication_check']['independent_ai_review']='pending'
                if prior!=read(folder/'draft.json'):
                    archive=folder/'history'/digest(output.read_bytes())
                    archive.mkdir(parents=True,exist_ok=True)
                    for name in ('assessment.json','review.json'):
                        if (folder/name).exists(): (folder/name).replace(archive/name)
            qc=validate(folder)
            result.update(draft_sha256=qc['draft_sha256'],notes=qc['notes'],status='ready_for_review')
            if args.mode=='run':agent(folder,'review',args.model,args.timeout)
            if args.mode in ('run','finish'):
                rec=independent(folder)
                result.update(status='pending_human_verification',file=str((folder/'assessment.json').relative_to(args.root)),summary=rec['summary'])
    except Exception as e:
        result.update(status='needs_attention',error=f'{type(e).__name__}: {e}')
    result['seconds']=round(time.perf_counter()-start,2)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['discover','prepare','build','finish','run'])
    parser.add_argument('file',type=Path,help='Input queue, or output file for discovery')
    parser.add_argument('--root',type=Path,default=ROOT/'runs')
    parser.add_argument('--limit',type=int,default=10)
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--model')
    parser.add_argument('--timeout',type=int,default=1800,help='Seconds allowed per separate CLI agent')
    parser.add_argument('--first',type=int,default=2020)
    parser.add_argument('--last',type=int,default=2026)
    parser.add_argument('--pages',type=int,default=60)
    args=parser.parse_args()
    if args.mode=='discover':
        return discover(args.file,args.first,args.last,args.pages)
    if min(args.workers,args.limit)<1 or args.offset<0:parser.error('Invalid batch bounds')
    args.root=args.root.resolve()
    args.root.mkdir(parents=True,exist_ok=True)
    items=read(args.file)[args.offset:args.offset+args.limit]
    if not items or not all(type(x['id']) is int and x['id']>0 for x in items) or len({x['id'] for x in items})!=len(items):
        parser.error('Batch must contain distinct positive procedure page IDs')
    supported={'id','papers','reports','eligibility','decision_url','publication_text_url'}
    for job in items:
        if set(job)-supported-{'procedure_url','brand','title','start'}:
            parser.error('Unknown job keys: '+str(set(job)-supported-{'procedure_url','brand','title','start'}))
    jobs=[{k:v for k,v in x.items() if k in supported} for x in items]
    start=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=list(pool.map(lambda x:process(x,args),jobs))
    batch={'mode':args.mode,'offset':args.offset,'elapsed_seconds':round(time.perf_counter()-start,2),'jobs':results}
    write(args.root/f'{args.file.stem}-{args.offset}-{args.mode}.json',batch)
    print(json.dumps(batch,ensure_ascii=False,indent=2))
    return int(any(r['status']=='needs_attention' for r in results))

if __name__=='__main__':raise SystemExit(main())
