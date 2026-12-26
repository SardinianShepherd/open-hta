# Open HTA assessment library

[**Download the assessment library (ZIP)**](https://github.com/SardinianShepherd/open-hta/raw/refs/heads/main/visualizer/Open-HTA.zip)

Extract the ZIP and open `Open-HTA.html` in a recent browser. The file includes all 857 assessments from 2020–2026. You can search, read and download individual records offline. The external source documents require an internet connection.

Search German G-BA assessments by **indication**, **brand name**, **molecule** or **decision year**. All fields also accepts a procedure ID such as `D-1287`. Try `Zynyz anal canal` to combine a brand and an indication. The year filter uses the date of the G-BA decision, which can differ from the procedure start year.

Choose an assessment and, when applicable, a patient group. The five tabs show the decision and rationale, clinical evidence, safety and patient-reported outcomes, economics, and source documents. The arrows move between matching assessments. On a hosted copy, share a search or a specific group and tab by copying the URL. **Download JSON** saves the original assessment.

The assessments are research drafts. Check the linked G-BA documents before relying on a finding.

## Download the database

Choose **Download full database** above the results in the [live visualizer](https://sardinianshepherd.github.io/open-hta/) or the offline viewer. The ZIP includes every published assessment regardless of the current filters. It preserves the paths in `data/index.json` and includes the licence and `data/scope.csv`. The scope file also lists procedures without a published assessment. Use the index for the records available in the download.

## Run locally

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1` and open [the library](http://127.0.0.1:8000/). The site uses relative paths and runs in the browser. The initial search uses [catalogue.json](catalogue.json). Opening a result fetches its individual JSON file.

## Update the catalogue

After the dataset and [data index](../data/index.json) have been updated, run the following from the repository root.

```sh
python visualizer/build.py --offline visualizer/Open-HTA.zip
python visualizer/build.py --check
```

Commit the refreshed `visualizer/catalogue.json`, `visualizer/Open-HTA-database.zip` and `visualizer/Open-HTA.zip` with the dataset change. The builder checks record IDs, file hashes and unique procedure IDs. The check also compares each archived file with the repository. It uses only the Python standard library and leaves the source assessments untouched.

## GitHub Pages

To host the interactive library, a repository administrator can open **Settings → Pages**, choose **Deploy from a branch**, select **main** and **/ (root)**, and save. The root `index.html` loads the viewer and catalogue directly. No build service or API keys are needed.

## Use offline

Run `python visualizer/build.py --check --offline Open-HTA.html`. Open the resulting file in a recent browser with support for `deflate-raw` decompression streams. It contains a snapshot of the catalogue and the same downloadable database ZIP. Links to external source documents still require an internet connection.

## Test the viewer

With the local server running, use a separate terminal with Python Playwright and Chromium installed.

```sh
python visualizer/test_viewer.py --all
```

The browser checks cover searches, paging, navigation, the JSON inspector, a byte-for-byte download and an eight-group assessment on a small screen. The `--all` option also renders every tab for every patient group and checks the links from G-BA findings to analyses. These tests cover the viewer. Source verification follows the [assessment methodology](../docs/methodology.md).
