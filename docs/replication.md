# Replicate the workflow

There are three ways to use this repository. Verify and export the existing data, replay one saved case, or extract a new procedure from its sources. Only the last route needs live documents and an analyst or model.

## 1. Set up

Use Python 3.10 or newer. For fresh PDF extraction install Poppler with `pdftotext` on the executable path. The reference environment used Python 3.12, Poppler 25.03.0 and the versions in [requirements.txt](../workflow/requirements.txt). Other versions can change text wrapping, candidate row keys and hashes. From a checkout of the repository, run all commands at its root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workflow/requirements.txt
python -m unittest discover -s workflow -v
python workflow/dataset.py verify --schema
python workflow/dataset.py replay
```

The verifier checks records against the scope, index and catalogues. It rejects duplicate keys, invalid numbers, broken group and cost relationships, missing finding links and inconsistent tags. The schema option checks each file against the JSON Schema. The [replay](../examples/1334/) compiles saved analyst inputs and compares the draft hash and final bytes with the example. It does not rerun a model or recheck the original PDFs.

To get the same annual and ordered batch arrays used in this project, run `python workflow/dataset.py export`. The initial snapshot produces four annual and 52 batch files. Only one copy of each procedure belongs in an analysis.

## 2. Select one procedure or a batch

The supplied [queue](../examples/queue.json) identifies Zynyz D-1287. This command downloads the agency documents into a private workspace.

```sh
python workflow/pipeline.py prepare examples/queue.json --root work/example --workers 1
```

For a new batch, use its identifier in [scope.csv](../data/scope.csv). This example creates a ten-procedure queue and downloads its G-BA sources for screening.

```sh
python workflow/dataset.py queue 2022-B01 work/2022-B01.json
python workflow/pipeline.py prepare work/2022-B01.json --root work/screen --limit 10 --workers 3
```

The queue uses the number at the end of each **procedure page URL**. For Zynyz, page ID 1334, procedure D-1287 and decision 8046 identify different objects. The decision URL disambiguates multiple resolutions. Queue generation refuses to overwrite an existing curated file.

For a new scope beyond this snapshot, `python workflow/pipeline.py discover work/directory.json --first 2019 --last 2026` can screen the public directory once the work directory exists. Discovery filters by procedure **start year**. Extend the search earlier as needed, confirm signed decision dates, check amendments, deduplicate and build a new scope by decision year. The directory alone cannot reconstruct this fixed list.

## 3. Freeze the evidence

Inspect each `work/screen/<id>/manifest.json` and the corresponding PDFs. Match the decision and written reasons, check later resolutions and locate main publications using [the report instructions](../workflow/trial-reports.md). Queue generation supplies G-BA identifiers only. Add verified articles to the queue before preparing the definitive packet. Keep the completed queue and sources with your run.

Use one article input format per procedure.

- For openly accessible PMC articles add a `papers` array of verified PMC IDs, such as `["PMC10561652"]` for the DESTINY-Breast04 report in procedure page 922. The first report becomes `publication`, then `publication2` and so on. Inspect tables and figures against the original. The HTML extractor cannot read every figure.
- For a set of verified article texts or abstracts, use `reports` as illustrated below. Place corresponding UTF-8 texts in `work/run/<id>/sources/publication.txt`, `publication2.txt` and so on **before** preparation. Use `basis` of `full_text` or `abstract`. Keep the supplied trial ID consistent with the clinical extraction. Each URL identifies the public citation. Only the local text is hashed.
- When a verified article is unavailable, record a trial-specific `paper_gap` and a review flag. Never reconstruct a paper from the agency tables. Missing sources for the ruling itself require resolution before the case can pass.

Example of a curated queue entry using local text from a matched report.

```json
{
  "id": 1334,
  "decision_url": "https://www.g-ba.de/beschluesse/8046/",
  "reports": [
    {
      "trial_id": "POD1UM-303",
      "url": "https://doi.org/10.1016/S0140-6736(25)00631-2",
      "basis": "full_text"
    }
  ]
}
```

A queue is a JSON array of such entries. Preserve other entries and their order when curating a batch. Use a new run root for a changed queue, document refresh or invalid cache. The preparation phase reuses existing packets. The original annual work also involved case-specific source corrections, publication searches, visual table checks and separate treatment of unusual amendments. Inspect exceptions rather than guessing missing dates, links or source roles.

```sh
python workflow/pipeline.py prepare work/2022-B01.json --root work/run --limit 10 --workers 3
```

Each packet contains `manifest.json`, `rows.json` and `sources/`. Keep the 1-based page numbering from the PDF, including its cover. Verify every selected candidate against the page. For scans or tables with ambiguous columns, inspect the rendered page. Pause the affected case if the values cannot be verified.

## 4. Author, compile and review

### Separate analyst and reviewer sessions

This route works without the Codex CLI. See [AGENTS.md](../AGENTS.md) for the division of labour in the annual work.

1. Give an analyst the single procedure packet, the [author prompt](../workflow/author.md), [endpoint rules](../workflow/endpoints.md) and [schema](../workflow/schema.json). Supply independently collected [publication](../workflow/trial-reports.md) and [economic](../workflow/economics.md) results if splitting the work. The coordinator reconciles all sections into one object. Save it as `work/run/<id>/author.json`. See the [actual input](../examples/1334/author.json) for structure.
2. Compile each case. `table_row` and `cost_row` keys resolve verified row candidates. Direct transcriptions need their own citations. Read `ledger.json`, `draft.json` and `checks.json`. Investigate every warning and correct the input when the source contradicts it.

```sh
python workflow/pipeline.py build work/2022-B01.json --root work/run --limit 10 --workers 3
```

3. Give an independent reviewer the same sources, [review prompt](../workflow/review.md) and endpoint rules. Have them reconstruct populations and ratings before seeing the draft. Then provide `draft.json`, `checks.json` and the exact `draft_sha256` from the check report. Save their verdict as `review.json`. The [example review](../examples/1334/review.json) shows the format. Keep a failed review for audit, revise the analyst input and request a new review for the changed draft.
4. Finish only after the reviewer reports a pass, substantive checks and no unresolved issues. This step verifies the source packet, draft hash and holds.

```sh
python workflow/pipeline.py finish work/2022-B01.json --root work/run --limit 10 --workers 3
```

### Optional CLI orchestration

With a configured Codex CLI that supports `exec`, `--ephemeral`, a read-only sandbox and `--output-last-message`, the following command combines authoring, checks and a fresh review session for each case. It uses the same prepared queue and root. The CLI can send source material to the configured service and incur costs. Use only material you can process with that service.

```sh
python workflow/pipeline.py run work/2022-B01.json --root work/run --limit 10 --workers 3
```

Use `--model` to select a model and `--timeout` for the per-session limit in seconds. Record the CLI version, model, source access dates, queue, code revision and job reports for your experiment. Ten is a batch size. Elapsed time depends on access, source complexity, model limits and revisions.

## 5. Resolve failures and package

Every stage writes a report under the run root. A nonzero exit means at least one job needs attention. Other jobs can finish. A rerun with the same queue and root reuses existing responses. Archive a failed or superseded response before requesting a replacement. A changed draft must receive a new independent review. Keep all staging files outside `data/`.

For the manual route, collect the batch from the finish report. For the CLI route use `2022-B01-0-run.json` in the same directory. The collector checks the inputs, source validation, review hash and scope for every case before copying files. It refuses to replace a different existing record.

```sh
python workflow/collect.py work/run/2022-B01-0-finish.json
python workflow/dataset.py index
python workflow/dataset.py verify --schema
python workflow/dataset.py export --year 2022
```

Compare the output with the scope, update the coverage table and inspect the diff. Keep drafts marked as pending human verification. If only part of a year has been added, its exports contain only the available records. Record that limitation in coverage.

## What constitutes a successful replication?

A deterministic replay should recover the same draft hash. A fresh extraction should agree on the number and scope of rulings, comparator, benefit extent, certainty, key estimates, decision-relevant findings, effective treatment costs and controlling citations. Explain any differences in source versions, scope or interpretation. Similar wording alone does not establish agreement.
