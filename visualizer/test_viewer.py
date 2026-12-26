"""Browser checks for a locally served, hosted or offline copy of the viewer."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def check(page, url, data):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator('#total')).to_have_text(f'{len(data):,} assessments', timeout=20000)
    page.click('#help')
    page.click('#about [data-close]')
    page.click('[aria-label="Next page"]')
    expect(page.locator('#pagination [aria-current]')).to_have_text('2')
    page.select_option('#sort', 'old')
    expect(page.locator('.decision time').first).to_contain_text('2020')

    for year in sorted({x['date'][:4] for x in data}):
        page.select_option('#year', year)
        count = sum(x['date'].startswith(year) for x in data)
        expect(page.locator('#total')).to_have_text(f'{count} assessments')

    page.select_option('#year', '2024')
    for field, query in [('brand', 'Keytruda'), ('molecule', 'pembrolizumab')]:
        page.select_option('#field', field)
        page.fill('#term', query.upper())
        expect(page.locator('#total')).to_have_text('5 assessments')
        assert all('Keytruda' in item for item in page.locator('.drug').all_text_contents())
    page.select_option('#field', 'indication')
    page.fill('#term', 'melanoma')
    expect(page.locator('.result[href*="D-995"]')).to_be_visible()
    # Filters only affect the results on screen. The archive always covers the full index.
    with page.expect_download(timeout=60000) as download:
        page.click('#database')
    assert download.value.suggested_filename == 'Open-HTA-database.zip'
    with zipfile.ZipFile(download.value.path()) as archive:
        paths = ['LICENSE', 'data/index.json', 'data/scope.csv'] + [item['path'] for item in data]
        assert sorted(archive.namelist()) == sorted(paths)
        for path in paths:
            assert archive.read(path) == (ROOT / path).read_bytes(), path
    expect(page.locator('#term')).to_have_value('melanoma')
    page.fill('#term', 'no-such-indication-01234')
    page.click('[data-clear]')

    for field, query in [('indication', 'Analkanals'), ('', 'Zynyz anal canal'), ('', 'D-1287')]:
        page.select_option('#field', field)
        page.fill('#term', query)
        expect(page.locator('.result[href*="D-1287"]')).to_be_visible()
    page.click('#search button')
    page.click('.result')
    expect(page.locator('#detail h1')).to_contain_text('Zynyz')
    expect(page.locator('#chart')).to_contain_text('32.8 months')
    page.select_option('#metric', index=1)
    page.click('#chart a[href*="anchor=row-"]')
    expect(page.locator('.analysis.pointed')).to_be_visible()
    page.select_option('#origin', 'paper')
    expect(page.locator('[data-origin=agency]:visible')).to_have_count(0)
    page.click('#inspect')
    page.click('#rawMode')
    raw = (ROOT / next(x['path'] for x in data if x['id'].endswith('-D-1287'))).read_bytes()
    assert page.locator('#records pre').text_content().encode() == raw
    page.click('#fields [data-close]')
    with page.expect_download() as download:
        page.click('#download')
    assert download.value.path().read_bytes() == raw
    page.click('#back')
    expect(page.locator('#term')).to_have_value('D-1287')

    page.set_viewport_size({'width': 360, 'height': 844})
    expect(page.locator('#database')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.fill('#term', 'D-987')
    page.click('.result')
    expect(page.locator('#population option')).to_have_count(8)
    page.select_option('#population', index=7)
    expect(page.locator('.groupbar > span')).to_have_text('8 of 8')
    for tab in ('economics', 'sources', 'safety', 'clinical', 'overview'):
        page.click(f'nav a[href*="tab={tab}"]')
        expect(page.locator('nav [aria-current]')).to_have_attribute('href', page.locator(f'nav a[href*="tab={tab}"]').get_attribute('href'))
        expect(page.locator('.groupbar > span')).to_have_text('8 of 8')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), tab
    page.click('#back')
    page.click('#reset')
    page.click('.result')
    name = page.locator('#detail h1').inner_text()
    page.click('#next')
    expect(page.locator('#ordinal')).to_contain_text('2 of')
    expect(page.locator('#detail h1')).not_to_have_text(name)
    page.click('#previous')
    expect(page.locator('#detail h1')).to_have_text(name)
    assert not errors, errors


def check_groups(page, data):
    count = 0
    for start in range(0, len(data), 10):
        records = [json.loads((ROOT / item['path']).read_bytes()) for item in data[start:start + 10]]
        page.evaluate(r"""records => {
          for (const r of records) for (const group of r.patient_groups) {
            for (const [tab] of tabs) {
              const location = [r.record_id, group.label, tab].join(' ')
              renderAssessment(r, new URLSearchParams({group: group.label, tab}), true)
              const detail = document.getElementById('detail')
              if (!detail.querySelector('.card') || /\bNaN\b|\[object Object\]/.test(detail.textContent))
                throw Error(location + ' failed to render')
              if (tab === 'overview' &&
                  detail.querySelectorAll('.measure a[href*="anchor=row"]').length !== group.endpoint_assessments.length)
                throw Error(location + ' incomplete links to evidence')
            }
          }
        }""", records)
        count += sum(len(r['patient_groups']) for r in records)
    print(f'All tabs passed for {count} groups in {len(data)} assessments')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', nargs='?', default='http://127.0.0.1:8000/')
    parser.add_argument('--all', action='store_true', help='Render all groups using local assessment data')
    args = parser.parse_args()
    data = json.loads((HERE / 'catalogue.json').read_bytes())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page(ignore_https_errors=False)
        page.set_default_timeout(12000)
        check(page, args.url, data)
        print('Search, navigation and download checks passed')
        if args.all:
            check_groups(page, data)
        browser.close()
