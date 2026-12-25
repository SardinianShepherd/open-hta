# Open HTA assessment library

Search German G-BA assessments by **indication**, **brand name**, **molecule** or **decision year**. All fields also accepts a procedure ID such as `D-1287`. Try `Zynyz anal canal` to combine a brand and an indication. The year filter uses the date of the G-BA decision, which can differ from the procedure start year.

Choose an assessment and, when applicable, a patient group. The five tabs show the decision and rationale, clinical evidence, safety and patient-reported outcomes, economics, and source documents. The arrows move between matching assessments. Copy the URL to share a search or a specific group and tab. **Download JSON** saves the original assessment.

The assessments are research drafts. Check the linked G-BA documents before relying on a finding.

## Run locally

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1` and open [the library](http://127.0.0.1:8000/). The site uses relative paths and runs in the browser. The initial search uses [catalogue.json](catalogue.json). Opening a result fetches its individual JSON file.

## Update the catalogue

After the dataset and [data index](../data/index.json) have been updated, run the following from the repository root.

```sh
python visualizer/build.py
python visualizer/build.py --check
```

Commit the refreshed `visualizer/catalogue.json` with the dataset change. The builder checks record IDs, file hashes and unique procedure IDs. It uses only the Python standard library and leaves the source assessments untouched.

## Use offline

Run `python visualizer/build.py --check --offline Open-HTA.html`. Open the resulting file in a recent browser with support for gzip decompression streams. It contains a snapshot of the catalogue and all assessment JSONs. Links to external source documents still require an internet connection.

## Test the viewer

With the local server running, use a separate terminal with Python Playwright and Chromium installed.

```sh
python visualizer/test_viewer.py --all
```

The browser checks cover searches, paging, navigation, the JSON inspector, a byte-for-byte download and an eight-group assessment on a small screen. The `--all` option also renders every tab for every patient group and checks the links from G-BA findings to analyses. These tests cover the viewer. Source verification follows the [assessment methodology](../docs/methodology.md).
