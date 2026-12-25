"""Copy freshly verified assessments into the repository without overwriting prior work."""
import argparse
from pathlib import Path
from build import compile_draft
from dataset import read, require, scope, validate_record
from pipeline import independent


def checked_file(folder, row):
    draft, ledger = compile_draft(folder)
    require(draft == read(folder / 'draft.json') and ledger == read(folder / 'ledger.json'),
            f'Build inputs changed at {folder}. Run build and review the new draft.')
    record = independent(folder)
    validate_record(row, record)
    return (folder / 'assessment.json').read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('finish_report', type=Path, help='The *-finish.json or *-run.json under the run root')
    args = parser.parse_args()
    report = read(args.finish_report)
    require(report['mode'] in ('finish', 'run') and report['jobs'], 'Provide a completed run')
    rows = {r['page_id']: r for r in scope()}
    outputs = {}
    for job in report['jobs']:
        require(job['status'] == 'pending_human_verification', f"Unresolved job {job['id']}")
        row = rows[job['id']]
        folder = args.finish_report.parent / str(row['page_id'])
        path = row['path']
        require(path not in outputs, f'Duplicate job {path}')
        data = checked_file(folder, row)
        require(not path.exists() or path.read_bytes() == data, f'Review replacement separately for {path}')
        outputs[path] = data
    for path, data in outputs.items():
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as target:
                target.write(data)
    print(f'{len(outputs)} reviewed drafts accounted for. Run python workflow/dataset.py index next.')


if __name__ == '__main__':
    main()
