# Contributing to Open HTA

For a correction, identify the procedure and group, the JSON field, the value in the record, the value in the source, and a public URL with a physical page or article table. Explain the effect on the assessment. A later resolution may amend just one comparator or price.

For a new assessment, follow the [replication guide](docs/replication.md) and [agent instructions](AGENTS.md). Work in the row order in [scope.csv](data/scope.csv). Keep source copies and private run folders out of commits. Submit the reviewed JSON, refreshed index and year catalogue, relevant test changes and updated README counts.

When changing an existing assessment, prepare a new private run and obtain a fresh independent review. Compare both records, explain the change and replace only the intended file in a branch. Do not edit a review hash to make a changed draft pass. Preserve the human verification state.

Before submitting, run the commands below from the repository root after installing the [dependencies](workflow/requirements.txt).

```sh
python workflow/dataset.py index
python workflow/dataset.py verify --schema
python workflow/dataset.py replay
python -m unittest discover -s workflow -v
git diff --stat
```

Include the relevant source locators and any unresolved source limitations in the change description. If the worked example changes, regenerate its input and review files together so its replay remains meaningful.
