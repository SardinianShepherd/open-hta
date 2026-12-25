"""G-BA directory and frozen document snapshots. Fail closed on ambiguous decision links."""
import datetime as dt
import hashlib, json, re, subprocess, time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from lxml import html
from tables import candidates
from reports import register_reports

BASE='https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/'
ROOT=Path(__file__).resolve().parent

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def write(p,x):
    tmp=p.with_suffix(p.suffix+'.part')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    tmp.replace(p)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fetch(url,path,hosts=('www.g-ba.de',)):
    u=urlparse(url)
    if u.scheme!='https' or u.hostname not in hosts:
        raise ValueError('Unexpected URL '+url)
    if not path.exists():
        for i in range(3):
            try:
                with urlopen(Request(url,headers={'User-Agent':'OpenHTA-research/1.0'}),timeout=60) as r:
                    if urlparse(r.url).scheme!='https' or urlparse(r.url).hostname not in hosts: raise ValueError('Unexpected redirect')
                    data=r.read(70_000_001)
                    if not data or len(data)>70_000_000: raise ValueError('Empty or oversized file')
                    if path.suffix=='.pdf' and not data.startswith(b'%PDF'): raise ValueError('Expected PDF')
                tmp=path.with_suffix('.part')
                tmp.write_bytes(data)
                tmp.replace(path)
                break
            except OSError as e:
                if i==2: raise
                time.sleep(int(getattr(e,'headers',{}).get('Retry-After',2**i)) if getattr(e,'headers',None) else 2**i)
    return {'url':url,'sha256':digest(path.read_bytes())}

def tree(path):
    return html.fromstring(path.read_bytes(),parser=html.HTMLParser(encoding='utf-8'))

def norm(s):
    return ' '.join(s.split())

def text(node,xpath):
    return norm(' '.join(node.xpath(xpath)))

def iso(s):
    return dt.datetime.strptime(s,'%d.%m.%Y').date().isoformat()

def discover(output,first,last,limit):
    """Directory uses procedure start year. Keep title and status for manual scoping."""
    cache=output.parent/(output.stem+'-pages')
    cache.mkdir(exist_ok=True,parents=True)
    by_id={}
    for i in range(1,limit+1):
        page=cache/f'{i}.html'
        fetch(BASE+(f'?sort=beginn&direction=desc&seite={i}' if i>1 else ''),page)
        d=tree(page)
        dates=[]
        for tr in d.xpath('//tr[td[@data-label="Wirkstoff"]]'):
            def cell(s):
                return text(tr,f'td[@data-label="{s}"]//text()')
            url=urljoin(BASE,tr.xpath('.//a/@href')[0])
            start=iso(cell('Beginn des Verfahrens'))
            dates.append(int(start[:4]))
            if first<=dates[-1]<=last and 'abgeschlossen' in cell('Status').lower():
                pid=int(url.rstrip('/').split('/')[-1])
                by_id[pid]=dict(id=pid,procedure_url=url,start=start,brand=cell('Handelsname'),title=cell('Wirkstoff'))
        if not dates: raise ValueError(f'Directory page {i} has no procedures')
        if min(dates)<first or not d.xpath(f'//a[contains(@class,"gba-pagination") and contains(@href,"seite={i+1}") ]'):
            break
        time.sleep(0.5)
    write(output,list(by_id.values()))
    print(f'{len(by_id)} completed procedures in directory sample ({i} pages read)')

def administrative(page,job):
    d=tree(page)
    def value(s):
        return text(d,f'//*[@data-qa="nutzenbewertung:{s}"]//text()').partition(':')[2].strip()
    proc=re.sub(r'^(\d{4}-\d\d-\d\d) (?=D-\d+$)',r'\1-',value('vorgangsnummer'))
    if not re.fullmatch(r'\d{4}-\d\d-\d\d-D-\d+',proc): raise ValueError('Check procedure ID '+proc)
    start=iso(value('beginn-des-verfahrens'))
    date=iso(value('beschlussfassung'))
    docs=[]
    for li in d.xpath('//*[@data-qa="nutzenbewertung:beschluss"]'):
        vals=li.xpath('.//*[@data-qa="beschluss:details"]//span[@class="wert"]')
        links=li.xpath('.//a[@data-qa="beschluss:dokument"]/@href')
        reasons=li.xpath('.//a[contains(.,"Tragende Gründe")]/@href')
        if not vals or len(links)!=1: raise ValueError('Inspect procedure decision links')
        docs.append(dict(date=iso(norm(vals[0].text_content())),effective_date=norm(vals[1].text_content()) if len(vals)>1 else None,
            title=text(li,'.//h3//text()'),url=urljoin(BASE,(li.xpath('.//*[@data-qa="beschluss:kompakt:detail"]/a/@href') or li.xpath('.//a[contains(@href,"/beschluesse/")]/@href'))[0]),
            pdf=urljoin(BASE,links[0]), reasons=urljoin(BASE,reasons[0]) if len(reasons)==1 else None))
    main=[v for v in docs if v['date']==date and (not job.get('decision_url') or job['decision_url']==v['url'])]
    if len(main)!=1: raise ValueError('Main resolution ambiguous or missing. Check decision_url and dates.')
    orig=main[0]
    files={}
    for i,v in enumerate([orig]+sorted([v for v in docs if v!=orig],key=lambda v:v['date'])):
        key='decision' if not i else 'amendment'+(str(i) if i>1 else '')
        v['source']=key
        files[key]=v['pdf']
        if v['reasons']: files['reasons' if not i else key+'_reasons']=v['reasons']
        elif not i: raise ValueError('Missing written reasons, route to manual review')
    meta=dict(procedure=proc,procedure_start=start,decision_date=date,decision_url=orig['url'],
        brand=value('handelsname'),active_substance_de=value('wirkstoff'),company=value('pharmazeutischer-unternehmer'),
        resolutions=docs,eligibility=job.get('eligibility',dict(generic=None,biosimilar=None,snapshot=None)))
    if not all([meta['brand'],meta['active_substance_de'],meta['company']]): raise ValueError('Incomplete product metadata')
    return meta,files

def pdf_text(path):
    content=subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode('utf-8')
    pages=content.split('\f')
    if not pages[-1].strip(): pages.pop()
    if not pages or any(len(p.strip())<8 for p in pages): raise ValueError(f'Check OCR / blank page in {path}')
    path.with_suffix('.txt').write_text(content,encoding='utf-8')
    return pages

def prepare(folder,job):
    src=folder/'sources'
    src.mkdir(parents=True,exist_ok=True)
    if (folder/'manifest.json').exists():
        if read(folder/'manifest.json')['job']!=job: raise ValueError('Use a fresh run directory for changed inputs')
        return
    reg={'procedure':fetch(BASE+str(job['id'])+'/',src/'procedure.html')}
    meta,urls=administrative(src/'procedure.html',job)
    # An amendment to the clinical assessment is distinct from a later change to the ruling.
    links=tree(src/'procedure.html').xpath('//main//a[contains(.,"Amendment zur Nutzenbewertung")]/@href')
    for i,url in enumerate(dict.fromkeys(links)):
        urls['assessment_amendment'+(str(i+1) if i else '')]=urljoin(BASE,url)
    summaries=[]
    for k,u in urls.items():
        pdf=src/(k+'.pdf')
        reg[k]=fetch(u,pdf)
        pages=pdf_text(pdf)
        reg[k]['pages']=len(pages)
        if k=='decision':
            summaries=[n for n,t in enumerate(pages,1) if 'zusammenfassung der ergebnisse relevanter klinischer endpunkte' in norm(t).lower()]
    for i,pmc in enumerate(job.get('papers',[])):
        if not re.fullmatch('PMC[0-9]+',pmc): raise ValueError('Provide the verified main article PMCID')
        key='publication'+(str(i+1) if i else '')
        path=src/(key+'.html')
        reg[key]=fetch(f'https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/',path,('pmc.ncbi.nlm.nih.gov',))
        doc=tree(path)
        if not doc.xpath('//article//h1'): raise ValueError('Check main publication access')
        blocks=doc.xpath('//article//*[self::h1 or self::h2 or self::h3 or self::p or self::tr][not(ancestor::table and not(self::tr)) and not(ancestor::section[@id="ref-list1"])]')
        path.with_suffix('.txt').write_text('\n'.join(norm(b.text_content()) if b.tag!='tr' else ' | '.join(norm(c.text_content()) for c in b) for b in blocks), encoding='utf-8')
    # Allow an independently retrieved full-text transcript when there is no PMCID.
    if job.get('publication_text_url'):
        if 'publication' in reg: raise ValueError('Choose one publication input format')
        path=src/'publication.txt'
        if not path.is_file(): raise ValueError('Place the verified full-text transcript in sources/publication.txt')
        reg['publication']=dict(url=job['publication_text_url'],sha256=digest(path.read_bytes()),
            sha256_scope='Extracted article text, including machine-transcribed figure and table data. The digest covers the local text only.')
    register_reports(src,job,reg)
    rows=candidates(src)
    write(folder/'rows.json',rows)
    write(folder/'manifest.json',dict(job=job,metadata=meta,sources=reg,summary_page_candidates=summaries,
                                      endpoint_rules=2,
                                      rows_sha256=digest((folder/'rows.json').read_bytes()),
                                      text_hashes={p.name:digest(p.read_bytes()) for p in sorted(src.glob('*.txt'))}))
