"""Register independently matched article text. Never infer a trial match from its drug."""
from pathlib import Path
from urllib.parse import urlparse
from hashlib import sha256


def register_reports(source_dir: Path, job: dict, register: dict):
    """Read curator-supplied text as publication.txt, publication2.txt and so on."""
    reports = job.get('reports', [])
    if reports and (job.get('papers') or job.get('publication_text_url')):
        raise ValueError('Use one publication input format per case')
    for i, report in enumerate(reports, 1):
        key = 'publication' if i == 1 else f'publication{i}'
        url = urlparse(report['url'])
        if (url.scheme != 'https' or not url.hostname or url.username or url.password
                or not report.get('trial_id', '').strip()):
            raise ValueError(f'Expected a public HTTPS article URL and trial ID for {key}')
        if report['basis'] not in ('full_text', 'abstract'):
            raise ValueError(f'Identify full_text or abstract for {key}')
        path = source_dir / (key + '.txt')
        text = path.read_bytes()
        if not text.decode('utf-8').strip():
            raise ValueError(f'Empty article text for {key}')
        register[key] = dict(url=report['url'], sha256=sha256(text).hexdigest(),
                             sha256_scope='Local UTF-8 article text only',
                             trial_id=report['trial_id'], extraction_basis=report['basis'])
