# Open HTA Germany

**498 G-BA assessments · 718 formally assessed patient groups · 8,778 endpoint findings**

Open HTA is a research dataset of German early benefit assessments under §35a SGB V. Use it to compare the evidence companies submitted, the results the Federal Joint Committee (G-BA) used, the reasons for each ruling and the treatment costs the committee reported.

**Review status** — Each record passed automated checks and an independent AI review. Human source verification is pending. Check the linked decisions before relying on a finding. The 24 repealed decisions are included for historical analysis and marked with `assessment.historical_only`.

[Browse 2026](data/DE/2026/) · [2025](data/DE/2025/) · [2024](data/DE/2024/) · [2023](data/DE/2023/) · [JSON index](data/index.json) · [Replicate the workflow](docs/replication.md)

## Read an assessment

Each file represents a procedure and its indication. Begin with `patient_groups`. Each group has its own population, comparator, benefit extent, certainty, findings and rationale. Use `group_id` to find its cost options. A trial can inform several decisions, and the same medicine can appear in several procedures.

| Question | Example | What to inspect |
|---|---|---|
| Why did longer progression-free survival have no rating impact? | [Zynyz · D-1287](data/DE/2026/DE-GBA-2026-04-01-D-1287.json) | Follow the PFS finding to the agency analysis and its explanation of scan-based progression. |
| Can specific harms increase when overall safety shows no difference? | [Opdualag · D-1347](data/DE/2026/DE-GBA-2026-06-01-D-1347.json) | Compare aggregate serious adverse events with serious immune-mediated events. |
| How does one procedure produce different conclusions? | [Alyftrek · D-1352](data/DE/2026/DE-GBA-2026-07-01-D-1352.json) | Read the four formal rulings separately. Two share an extent but have different certainty grades. |

See the [field guide](docs/fields.md) for the relationships between results, findings, citations and costs. The [JSON Schema](workflow/schema.json) defines the project’s 3.4 draft format.

## Coverage and roadmap

The [scope file](data/scope.csv) lists 861 procedures by **decision year**. This snapshot covers 498 of them (57.8%). A year is complete when every procedure listed for that year has a reviewed draft. The public directory may change after the snapshot.

| Decision year | In scope | JSON files | Patient groups | Endpoint findings | Historical only | Status |
|---|---:|---:|---:|---:|---:|---|
| [2026](data/DE/2026/) | 130 | 130 | 176 | 1,762 | 1 | Complete |
| [2025](data/DE/2025/) | 132 | 132 | 207 | 2,288 | 5 | Complete |
| [2024](data/DE/2024/) | 115 | 115 | 160 | 2,322 | 9 | Complete |
| [2023](data/DE/2023/) | 121 | 121 | 175 | 2,406 | 9 | Complete |
| 2022 | 130 | 0 | — | — | — | Next |
| 2021 | 145 | 0 | — | — | — | Planned |
| 2020 | 88 | 0 | — | — | — | Planned |
| **Total** | **861** | **498** | **718** | **8,778** | **24** | **363 remaining** |

The next extraction starts with `2022-B01`. Priorities for verification include source discrepancies, later amendments and studies for which only an abstract was available. Generic and biosimilar eligibility remains unknown when a dated administrative source was unavailable.

## How it was built

1. **Freeze the sources.** For each procedure, collect the German decision, written reasons and relevant amendments. Preserve PDF page numbers, document URLs and hashes. Match main trial reports separately.
2. **Identify formal rulings.** Establish who was assessed, which comparisons applied, and the exact German ruling. A trial subgroup gets a separate record within the assessment only if the G-BA gave it a separate ruling.
3. **Extract evidence in parallel.** Clinical analysts record the submitted and evaluated evidence. Trial report analysts match studies, analysis populations and cutoffs. The economic analyst records the official cost options. A coordinator reconciles these inputs by procedure, group and trial.
4. **Explain the decision.** Link each finding to its analysis and sources. Derive one of five standard tags from the G-BA’s judgement. Use neutral headings and explain the effect on benefit and certainty in plain language.
5. **Compile and challenge the draft.** Python checks structure, citations, numerical consistency and relationships. A different reviewer works from the source documents, checks the merged draft and records its SHA-256. A correction requires a fresh review of the changed draft.

The [methodology](docs/methodology.md) explains the evidence choices. [Agent instructions](AGENTS.md) define the handoffs. The [replication guide](docs/replication.md) gives commands for a single case or a batch of ten.

## Use the data locally

From the repository root with Python 3.10 or newer, these commands use only the standard library.

```sh
python workflow/dataset.py verify
python workflow/dataset.py export --year 2023
```

The export writes one annual JSON array and its batch arrays to `exports/`. Omit `--year 2023` to export all available years. Choose one representation when importing to avoid counting procedures twice.

To rebuild the [worked example](examples/1334/) from saved inputs, install the workflow dependencies in a virtual environment and run the offline replay.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workflow/requirements.txt
python workflow/dataset.py replay
python workflow/dataset.py verify --schema
python -m unittest discover -s workflow -v
```

## Sources and reuse

The [G-BA directory](https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/) and the primary studies linked in each record are the evidence sources. The project is independent of the G-BA. Cite the procedure, source pages and repository revision when using a record. The [MIT license](LICENSE) covers the project software. Original publications and agency materials retain their respective terms. Source PDFs and article transcripts are kept outside this repository.

[Contribute a correction or new assessment](CONTRIBUTING.md)
