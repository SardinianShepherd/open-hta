# Worked example · Zynyz D-1287

This is the annual dataset’s retifanlimab record for adults receiving first-line therapy for metastatic or inoperable locally recurrent squamous cell carcinoma of the anal canal. The [procedure](https://www.g-ba.de/bewertungsverfahren/nutzenbewertung/1334/) and [resolution](https://www.g-ba.de/beschluesse/8046/) identify one formal population. The G-BA found a hint of minor added benefit.

Run `python workflow/dataset.py replay` at the repository root after [installing the dependencies](../../docs/replication.md). The command reads these inputs and does not change the case.

| File | Purpose |
|---|---|
| [manifest.json](manifest.json) | Procedure identifiers, sources, page counts and hashes |
| [rows.json](rows.json) | Supported table candidates with source page and cell positions |
| [author.json](author.json) | Reconciled analyst input, including narrative, evidence and costs |
| [checks.json](checks.json) | Mechanical checks, warnings and draft SHA-256 |
| [review.json](review.json) | Independent review of that exact draft |
| [Compiled assessment](../../data/DE/2026/DE-GBA-2026-04-01-D-1287.json) | Expected final bytes after setting the independent review state |

## Three checks to repeat

- **Who was assessed?** One ruling covers the target indication. Trial strata do not create additional G-BA groups.
- **Which survival estimate?** In POD1UM-303, `PUB_OS` comes from the [trial report](https://doi.org/10.1016/S0140-6736(25)00631-2) with cutoff 15 April 2024. `GBA_OS` uses 26 September 2025. The agency credited the main survival analysis and rejected two treatment-switching adjustments. All three findings link to OS.
- **Why is there a warning?** The resolution on page 5 prints 5/154 (3.3%) for discontinuation in the control arm. The clinical assessment amendment gives 5/152 (3.3%). The decision value stays in the structured decision analysis and the discrepancy is explicit.

The intervention costs €176,355.52 per patient per year in the decision. Its three drug components are included in that total. The G-BA did not price a separate comparator regimen.

The frozen input includes extracted values and references. Original PDFs and the full article transcript are excluded. Live source verification needs a fresh packet. Never reuse this verdict for a new extraction.
