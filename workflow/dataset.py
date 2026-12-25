"""Build queues and verify or export the public research draft. See docs/replication.md."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from findings import finding_tag

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
SCOPE = DATA / 'scope.csv'
INDEX = DATA / 'index.json'
SCHEMA = ROOT / 'workflow' / 'schema.json'


def require(test, message):
    if not test:
        raise ValueError(message)


def reject(key):
    raise ValueError(f'Invalid number {key}')


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'Duplicate JSON key {key}')
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=reject)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n').encode()


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_bytes(content)
    tmp.replace(path)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def scope():
    with SCOPE.open(encoding='utf-8-sig', newline='') as source:
        rows = list(csv.DictReader(source))
    seen, pages, counts = set(), set(), Counter()
    for row in rows:
        proc = row['procedure_id'].replace(' D-', '-D-')
        require(re.fullmatch(r'\d{4}-\d{2}-\d{2}-D-\d+', proc), proc)
        rid = row['record_id'] = 'DE-GBA-' + proc
        year = row['year']
        require(row['decision_date'][:4] == year, f'Decision year {rid}')
        page = row['page_id'] = int(row['procedure_url'].rstrip('/').split('/')[-1])
        require(rid not in seen and page not in pages, f'Duplicate scope entry {rid}')
        seen.add(rid)
        pages.add(page)
        require(row['batch'] == f'{year}-B{1+counts[year]//10:02d}' and
                int(row['position']) == 1 + counts[year] % 10, f'Order {rid}')
        counts[year] += 1
        row['path'] = DATA / 'DE' / year / (rid + '.json')
    return rows


def validate_record(row, doc):
    rid = row['record_id']
    def check(test, detail):
        require(test, rid + ' ' + detail)
    meta = doc['assessment']
    check(doc['record_id'] == rid == 'DE-GBA-' + meta['procedure'], 'identity')
    check(meta['decision_date'] == row['decision_date'] and
          meta['decision_url'] == row['decision_url'] and
          doc['sources']['procedure']['url'] == row['procedure_url'], 'scope')
    check(doc['product']['brand'].casefold() == row['medicine'].casefold(), 'brand')
    state = doc['publication_check']
    check(state['independent_ai_review'] == 'completed' and
          state['human_source_verification'] == 'pending' and state['released'] is False
          and doc['review_status'] == 'draft_pending_human_verification', 'review state')
    check(all(s['action'] != 'hold' for s in doc['source_inconsistencies']), 'unresolved hold')
    groups = doc['patient_groups']
    gids = [g['group_id'] for g in groups]
    check(gids == [f'{rid}-{n+1:02d}' for n in range(len(groups))], 'group identifiers')
    check(gids == doc['population_segmentation']['group_ids'] and
          len(gids) == doc['summary']['patient_groups'] == doc['population_segmentation']['number_of_groups']
          and gids == [e['group_id'] for e in doc['economic_evidence']], 'group coverage')
    analyses = {}
    for ev in doc['pivotal_trials'] + doc['additional_evidence']:
        for endpoint in ev['endpoints']:
            for a in endpoint['analyses']:
                key = a['id']
                check(key not in analyses, 'duplicate analysis ' + key)
                check(a['source'] in doc['sources'], 'unregistered source ' + key)
                if a['source'].startswith('publication'):
                    check(not a.get('group_ids'), 'trial paper assigned to ruling ' + key)
                else:
                    check(a['group_ids'] and set(a['group_ids']) <= set(gids), 'group mismatch ' + key)
                analyses[key] = (ev.get('trial_id', ev.get('evidence_id')), endpoint['code'], a)
    for i, g in enumerate(groups):
        check(g['endpoint_assessments'] or g.get('evidence_gap', {}).get('references'), 'unsourced gap')
        for finding in g['endpoint_assessments']:
            check(finding['tag'] == finding_tag(finding), 'finding tag')
            check({'decision', 'reasons'} <= {r['source'] for r in finding['references']}, 'finding sources')
            for key in finding['analysis_ids']:
                study, code, a = analyses[key]
                check(study == finding['evidence_id'] and code == finding['endpoint_code'] and
                      g['group_id'] in a.get('group_ids', []), 'finding links ' + key)
        options = doc['economic_evidence'][i]['comparator_cost']['options']
        linked = {p for c in g['agency_comparators'] for p in c['cost_paths']}
        check(linked == {f'/economic_evidence/{i}/comparator_cost/options/{n}'
                         for n in range(len(options))}, 'comparator costs')


def entry(row, doc):
    return dict(record_id=doc['record_id'], brand=doc['product']['brand'],
                active_substance_de=doc['product']['active_substance_de'],
                decision_date=row['decision_date'], batch=row['batch'], position=int(row['position']),
                patient_groups=len(doc['patient_groups']),
                endpoint_findings=sum(len(g['endpoint_assessments']) for g in doc['patient_groups']),
                historical_only=doc['assessment']['historical_only'],
                procedure_url=row['procedure_url'], decision_url=row['decision_url'],
                path=row['path'].relative_to(ROOT).as_posix(), sha256=sha(row['path'].read_bytes()))


def catalogue(year, items):
    def cell(s):
        return s.replace('|', r'\|').replace('\n', ' ').replace('<', '&lt;')
    lines = [f'# G-BA decisions in {year}', '',
             f'{len(items)} assessments in scope order. All are research drafts awaiting human verification.',
             'The first date in a procedure identifier is the start date. The year here follows the decision date.',
             '', '| Decision | Medicine | Active substance | Assessment JSON | Groups | Historical only |',
             '|---|---|---|---|---:|---|']
    for e in items:
        name = Path(e['path']).name
        lines.append(f"| [{e['decision_date']}]({e['decision_url']}) | {cell(e['brand'])} | "
                     f"{cell(e['active_substance_de'])} | [{e['record_id'][7:]}]({name}) | "
                     f"{e['patient_groups']} | {'Yes' if e['historical_only'] else '—'} |")
    return ('\n'.join(lines) + '\n').encode()


def inventory(rows, rebuild=False, schema=False):
    validator = None
    if schema:
        import jsonschema
        validator = jsonschema.Draft202012Validator(read(SCHEMA), format_checker=jsonschema.FormatChecker())
    by_year = defaultdict(list)
    entries = []
    for row in rows:
        if not row['path'].exists():
            continue
        doc = read(row['path'])
        if validator:
            validator.validate(doc)
        validate_record(row, doc)
        info = entry(row, doc)
        by_year[row['year']].append(info)
        entries.append(info)
    files = {ROOT / e['path'] for e in entries}
    require(files and files == set((DATA / 'DE').rglob('*.json')), 'Missing data or unlisted files')
    if rebuild and INDEX.exists():
        lost = {e['record_id'] for e in read(INDEX)} - {e['record_id'] for e in entries}
        require(not lost, f'Existing assessments missing from disk: {sorted(lost)}')
    outputs = {INDEX: encode(entries)}
    for year, items in by_year.items():
        outputs[DATA / 'DE' / year / 'README.md'] = catalogue(year, items)
    for path, content in outputs.items():
        if rebuild:
            put(path, content)
        else:
            require(path.read_bytes() == content, f'Index or catalogue differs at {path}')
    for year in sorted({r['year'] for r in rows}):
        batch = by_year[year]
        print(year, len(batch), 'of', sum(r['year'] == year for r in rows),
              'assessments,', sum(d['patient_groups'] for d in batch), 'groups')
    print(len(entries), 'of', len(rows), 'procedures,', sum(d['patient_groups'] for d in entries),
          'groups,', sum(d['endpoint_findings'] for d in entries), 'findings,',
          sum(d['historical_only'] for d in entries), 'historical only')
    return entries


def export(rows, dest, selected):
    inventory(rows)
    periods = defaultdict(list)
    for row in rows:
        if row['path'].exists() and (not selected or row['year'] == selected):
            periods[row['year']].append(row)
            periods[row['batch']].append(row)
    require(periods, 'No assessments for this selection')
    for period, subset in periods.items():
        path = dest / f'G-BA-{period}.json'
        put(path, encode([read(r['path']) for r in subset]))
    print(f'Wrote {len(periods)} arrays under {dest}. Annual and batch files overlap.')


def queue(rows, batch, output):
    jobs = [dict(id=r['page_id'], decision_url=r['decision_url']) for r in rows if r['batch'] == batch]
    require(jobs, 'Unknown batch ' + batch)
    require(not output.exists(), f'Refusing to replace a curated queue at {output}')
    put(output, encode(jobs))
    print(f'{len(jobs)} jobs in {output}. Match trial reports before authoring.')


def replay():
    from build import compile_draft
    folder = ROOT / 'examples' / '1334'
    draft, ledger = compile_draft(folder)
    review, checks = read(folder / 'review.json'), read(folder / 'checks.json')
    require(sha(encode(draft)) == review['draft_sha256'] == checks['draft_sha256'], 'Draft hash')
    require(not checks['errors'] and review['verdict'] == 'pass' and
            review['checks'] and not review['issues'], 'Review result')
    draft['publication_check']['independent_ai_review'] = 'completed'
    target = DATA / 'DE' / '2026' / (draft['record_id'] + '.json')
    require(target.read_bytes() == encode(draft), 'Compiled example differs from dataset')
    print(draft['record_id'], 'matched the reviewed draft hash and dataset bytes.',
          len(ledger), 'candidate rows linked. No live source check was performed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('replay')
    commands.add_parser('index', help='Validate records and regenerate the index and catalogues.')
    verify = commands.add_parser('verify')
    verify.add_argument('--schema', action='store_true')
    out = commands.add_parser('export')
    out.add_argument('--out', type=Path, default=ROOT / 'exports')
    out.add_argument('--year')
    work = commands.add_parser('queue')
    work.add_argument('batch')
    work.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.action == 'replay':
        replay()
    elif args.action == 'export':
        export(scope(), args.out, args.year)
    elif args.action == 'queue':
        queue(scope(), args.batch, args.output)
    else:
        inventory(scope(), args.action == 'index', args.action == 'index' or args.schema)


if __name__ == '__main__':
    main()
