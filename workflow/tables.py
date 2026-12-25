"""Conservative candidates, never decisions. Only parse a complete supported row."""
import re
from pathlib import Path
import pdfplumber

NUM = r'\d+(?:,\d+)?'
MISSING = r'n\. [eb]\.'
VAL = rf'(?:{NUM}|{MISSING})'
CI = rf'\[({VAL});\s*({VAL})\]'
ARM = re.compile(rf'({VAL}) (?:{CI} )?(\d+) \(({NUM})\)')
HR = re.compile(rf'({VAL}) (?:{CI} )?([<>≤≥=]?)\s*({NUM})(?: ([+−-]) ({NUM}) Monate?)?')
EUR = re.compile(r'(?<![\d.,])(\d{1,3}(?:[.\s]\d{3})+|\d+),(\d{2})\s*€')

def num(s):
    if s and s[0].isdigit():
        return float(s.replace(',', '.'))

def money(text):
    return [float(re.sub(r'[.\s]', '', a)+'.'+b) for a,b in EUR.findall(text)]

def arm(n, raw):
    m = ARM.fullmatch(raw)
    if not m:
        raise ValueError('unrecognised arm')
    med,lo,hi,events,pct = m.groups()
    a = dict(text=raw, n=int(n), events=int(events), percent=num(pct), median=num(med), unit='months')
    if not med[0].isdigit():
        a['median_status'] = 'not_reached' if 'e' in med else 'not_estimable'
    if lo:
        a['median_ci95'] = [num(lo),num(hi)]
        for side,v in [('lower',lo),('upper',hi)]:
            if not v[0].isdigit():
                a['median_ci95_'+side+'_status'] = 'not_estimable'
    return a

def risk_arm(n,raw):
    match=re.fullmatch(rf'(\d+) \(({NUM})\)', raw)
    if not match: raise ValueError('unrecognised risk row')
    count,pct=match.groups()
    return dict(text=raw,n=int(n),events=int(count),percent=num(pct))

def effect(raw,measure='HR'):
    if raw in ('-', '–'):
        return {'text':'No comparative estimate reported.', 'measure':measure, 'estimate':None,
                'estimate_status':'not_reported'}
    parsed=raw.replace(' AD = ',' + ').replace(' %',' Monate') if ' AD = ' in raw else raw
    m = HR.fullmatch(parsed)
    if not m:
        raise ValueError('unrecognised effect')
    est,lo,hi,op,p,sign,ad = m.groups()
    e = dict(text=raw, measure=measure, estimate=num(est), p_operator=op or '=', p_value=num(p))
    if lo:
        e['ci95']=[num(lo),num(hi)]
    if num(est) is None:
        e['estimate_status']='not_estimable'
    if ad:
        e.update(absolute_difference=num(ad)*(1 if sign=='+' else -1), absolute_difference_unit='percentage_points' if raw.endswith('%') else 'months')
    return e

def candidates(folder):
    results={}
    for name in ['decision'] + sorted(p.stem for p in folder.glob('amendment*.pdf') if 'reasons' not in p.stem):
        with pdfplumber.open(folder/(name+'.pdf')) as f:
            for pg in f.pages:
                for ti,t in enumerate(pg.extract_tables(),1):
                    rows=[[' '.join(v.split()) for v in r if v] for r in t]
                    header=' '.join(' '.join(r) for r in rows[:11])
                    survival=('HR' in header or 'Hazard Ratio' in header) and all(w in header for w in ['Mediane','Monaten','Ereignis','p-Wert'])
                    risk=all(w in header for w in ['Relatives Risiko','Ereignis','p-Wert'])
                    costs='Jahrestherapiekosten' in header or name.startswith('amendment')
                    last=''
                    for ri,r in enumerate(rows,1):
                        if not r: continue
                        k=f'{name}.{pg.page_number}.{ti}.{ri}'
                        item=dict(source=name,page=pg.page_number,cells=r)
                        if costs and len(r)==2 and '€' in r[1]:
                            amounts=money(r[1])
                            if len(amounts) in (1,2):
                                item['cost']=dict(amount=amounts[0]) if len(amounts)==1 else dict(low=amounts[0],high=amounts[1])
                                results[k]=item
                        if (survival or risk) and len(r) in (5,6) and r[-5].isdigit() and r[-3].isdigit():
                            item['term']=r[0] if len(r)==6 else last
                            try:
                                parse=risk_arm if risk else arm
                                item['data']=dict(intervention=parse(*r[-5:-3]),comparator=parse(*r[-3:-1]),effect=effect(r[-1],'RR' if risk else 'HR'))
                            except ValueError:
                                item['needs_transcription']=True
                            results[k]=item
                        last=r[0]
                pg.close() if hasattr(pg,'close') else None
    return results
