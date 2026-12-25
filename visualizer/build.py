"""Refresh the browser search index or bundle the current dataset for offline use."""
import argparse
import base64
import gzip
import hashlib
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def catalogue():
    procedures = set()
    for entry in json.loads((ROOT / 'data/index.json').read_bytes()):
        path = entry['path']
        raw = (ROOT / path).read_bytes()
        record = json.loads(raw)
        if (entry['record_id'] != record['record_id'] or
                hashlib.sha256(raw).hexdigest() != entry['sha256']):
            raise ValueError(f'Stale index entry for {path}')
        procedure = record['record_id'].rpartition('-D-')[2]
        if not procedure.isdigit() or procedure in procedures:
            raise ValueError(f'Invalid or ambiguous procedure ID in {path}')
        procedures.add(procedure)
        ind, product = record['indication'], record['product']
        scope = [ind.get(k) for k in ('biomarker', 'stage', 'prior_therapy_condition',
                                       'approved_wording_de', 'decision_scope_de')]
        yield dict(id=entry['record_id'], path=path, brand=product['brand'],
                   molecule=product['active_substance'], de=product['active_substance_de'],
                   disease=ind['disease'], population=ind['population'],
                   indication=' '.join(dict.fromkeys(str(s) for s in scope if s)),
                   date=record['assessment']['decision_date'], historical=entry['historical_only'],
                   outcomes=[g['hta_conclusion']['extent'] for g in record['patient_groups']])


def offline(file, data):
    """The optional single-file edition only decompresses the selected record."""
    def pack(raw):
        return base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode()
    files = {entry['path']: pack((ROOT / entry['path']).read_bytes()) for entry in data}
    files['visualizer/catalogue.json'] = pack(json.dumps(data, ensure_ascii=False).encode())
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    svg = base64.b64encode((HERE / 'structure.svg').read_bytes()).decode()
    css = (HERE / 'style.css').read_text(encoding='utf-8').replace('structure.svg', 'data:image/svg+xml;base64,' + svg)
    html = html.replace('<link rel="stylesheet" href="visualizer/style.css">', f'<style>{css}</style>')
    scripts = ['window.archive=' + json.dumps(files)]
    for name in ['ui', 'assessment', 'library']:
        html = html.replace(f'<script src="visualizer/{name}.js" defer></script>', '')
        scripts.append((HERE / f'{name}.js').read_text(encoding='utf-8'))
    bundled = html.replace('</body>', '<script>' + ';\n'.join(scripts) + '</script></body>')
    if file.suffix.lower() == '.zip':
        with zipfile.ZipFile(file, 'w') as archive:
            entry = zipfile.ZipInfo('Open-HTA.html')
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, bundled, compress_type=zipfile.ZIP_DEFLATED)
    else:
        file.write_bytes(bundled.encode('utf-8'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', type=Path, help='Also build standalone HTML or a .zip containing it')
    parser.add_argument('--check', action='store_true', help='Check the search index without writing')
    args = parser.parse_args()
    data = list(catalogue())
    content = '[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in data) + '\n]\n'
    output = HERE / 'catalogue.json'
    if args.check:
        if output.read_text(encoding='utf-8') != content:
            raise SystemExit('Run python visualizer/build.py to refresh the search index')
    else:
        output.write_text(content, encoding='utf-8')
    if args.offline:
        offline(args.offline, data)
    print(len(data), 'assessments')
