# Open HTA Assessments

A free, open-source repository of health technology assessments (HTAs) and reimbursement decisions across Europe for every Tx area and country. Biosimilars and generics are not included.

[**Browse assessments**](https://github.com/SardinianShepherd/open-hta-assessments/blob/main/docs/assessments.md) · [Read an example](https://github.com/SardinianShepherd/open-hta-assessments/blob/main/docs/zynyz-example.md) · [Download the dataset](https://github.com/SardinianShepherd/open-hta-assessments/archive/refs/heads/main.zip) · [JSON index](https://raw.githubusercontent.com/SardinianShepherd/open-hta-assessments/main/data/index.json)

## About

- **Goal** — Build an open-source alternative to tools such as IQVIA HTA Accelerator, covering HTA and reimbursement decisions in all 27 EU countries and the UK. Optimize it for LLMs to allow teams to quickly gather information from previous HTA decisions.
- **Audience** — HTA professionals, researchers and students. Not built for patients.
- **Sources** — Official agency decisions and trial result publications.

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

## Format

Each HTA is summarized in a JSON file with the sections below.

| Section | What you can check |
| --- | --- |
| Medicine and indication | Active substance, authorised use, treatment setting and population assessed |
| Assessment | Agency, decision date, comparator, rating and strength of evidence |
| Clinical evidence | Trials, control arms, endpoints, results, safety and patient-reported outcomes |
| Decision rationale | Which findings influenced the committee, which evidence it excluded and why |
| Economics | Treatment costs, currency, price date, time period and assumptions |
| Sources and review | Official documents, PDF pages, amendments and discrepancies |

You can review an example of a G-BA assessment below to have a better idea of the fields and data included.

**Zynyz (retifanlimab)** in advanced anal cancer

[Read the assessment as a table](https://github.com/SardinianShepherd/open-hta-assessments/blob/main/docs/zynyz-example.md), [inspect the JSON](https://github.com/SardinianShepherd/open-hta-assessments/blob/main/data/DE/assessments/DE-GBA-2026-04-01-D-1287-zynyz.json) or [check the G-BA’s reasoning on page 7](https://www.g-ba.de/downloads/40-268-12999/2026-10-01_AM-RL-XII_Retifanlimab_D-1287_TrG.pdf#page=7).

## How to use it

**Open HTA Assessments is thought to be used primarily through LLM, and should be work at best with desktop app**

- **Get the data:** Download the Zip file or ask you LLM to connect the github repository
- **Start query:** Open HTA Assessments should be useble from the momont, once obtianited data you can start to query, and desing for flexiblity as ask any question, try the following:

  > Which product were consider the relevant comparator in the last 3 assessment in [indication]

  > **In the last 5 assessment [indication] endpoint [X] was consider patient releant**

  > In what assessment the G-BA accepted an ITC, why it was accespted?

## How it was built

1. **Freeze the sources.** For each procedure, collect the German decision, written reasons and relevant amendments. Preserve PDF page numbers, document URLs and hashes. Match main trial reports separately.
2. **Identify formal rulings.** Establish who was assessed, which comparisons applied, and the exact German ruling. A trial subgroup gets a separate record within the assessment only if the G-BA gave it a separate ruling.
3. **Extract evidence in parallel.** Clinical analysts record the submitted and evaluated evidence. Trial report analysts match studies, analysis populations and cutoffs. The economic analyst records the official cost options. A coordinator reconciles these inputs by procedure, group and trial.
4. **Explain the decision.** Link each finding to its analysis and sources. Derive one of five standard tags from the G-BA’s judgement. Use neutral headings and explain the effect on benefit and certainty in plain language.
5. **Compile and challenge the draft.** Python checks structure, citations, numerical consistency and relationships. A different reviewer works from the source documents, checks the merged draft and records its SHA-256. A correction requires a fresh review of the changed draft.

The [methodology](docs/methodology.md) explains the evidence choices. [Agent instructions](AGENTS.md) define the handoffs. The [replication guide](docs/replication.md) gives commands for a single case or a batch of ten.
