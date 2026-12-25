# Reading the JSON

The [index](../data/index.json) lists one entry per procedure with its relative file path, decision date, batch, group count, endpoint finding count, historical flag and SHA-256 of the assessment file. Read the file as UTF-8. The [schema](../workflow/schema.json) and [source checker](../workflow/check.py) cover complementary constraints.

## Keys and relationships

| Field | Interpretation |
|---|---|
| `record_id` | Stable project key built from the German procedure number. The numeric page ID in `sources.procedure.url` is a separate identifier. |
| `product`, `indication`, `assessment` | Medicine, manufacturer, approved wording, decision scope, dates, pathway, amendments and historical status. |
| `eligibility` | Generic and biosimilar indicators at a dated administrative snapshot. Null means unknown. |
| `population_segmentation`, `patient_groups[]` | Formal G-BA rulings. Use the exact group ID to join evidence and costs. Labels preserve the decision’s order. |
| `patient_groups[].hta_conclusion` | German ruling, English extent, certainty, rated comparator and supporting pages. |
| `patient_groups[].decision_basis` | Concise explanation of the decision for this population. |
| `patient_groups[].agency_critique.decision_rationale[]` | Neutral topic, plain-language reasoning, linked endpoints and sources. |
| `patient_groups[].endpoint_assessments[]` | Agency finding for a specific analysis or set of analyses. Includes tag, rationale, citations and IDs. Several findings can share an endpoint code. |
| `pivotal_trials[]` | Trial design, publication links and results. Each trial can contain both publication and agency analyses. |
| `additional_evidence[]` | Other comparisons, their methods and acceptability. Follow `input_analysis_ids` where supplied. |
| `economic_evidence[]` | Cost options per group. Check unit, price date, amendments and service notes before comparing amounts. |
| `sources` | Named source register with URLs, hashes and PDF page counts when applicable. Some hashes cover extracted text only, as described in `sha256_scope`. |
| `source_inconsistencies`, `extraction_errors` | Source disagreements and the handling of amendments are separate from corrections to an extraction. |
| `publication_check` | Independent AI review, human review, release state, warning IDs and flags. The files are research drafts. |

## Follow a finding

1. Select a formal group. The record summary uses `see_patient_groups` when several groups exist.
2. For each finding take `evidence_id`, `endpoint_code` and `analysis_ids`. Find the trial or additional evidence object, then the endpoint and corresponding analysis IDs. IDs are local to the record. The analysis must reference the selected group.
3. Read `population`, `measurement`, cutoff, comparator, status, `data` and citations together. A null value is not zero. A missing result may carry a specific `gap_reason`. An empty findings list with an `evidence_gap` explains why there is no endpoint-level comparison.
4. Use `source` to resolve the document. Agency rows have group IDs. Article rows use publication source keys and article locators. Never use the first analysis in an array as an automatic substitute for the agency result.
5. Use the [five finding tags](../workflow/endpoints.md) for the individual results. The final extent and certainty belong to the formal group.

The G-BA certainty terms *Anhaltspunkt*, *Hinweis* and *Beleg* correspond to `hint`, `indication` and `proof`. Extent can be `minor`, `considerable`, `major`, `non_quantifiable`, `added_benefit_not_proven`, `less_benefit` or `statutory_added_benefit`. Check the original wording and pathway for special cases. A finding of no proven added benefit is not a demonstration of equivalence.

## Minimal query

Run from the repository root to inspect the individual overall survival findings for Zynyz.

```python
import json
from pathlib import Path

index = json.loads(Path("data/index.json").read_text(encoding="utf-8"))
case = next(e for e in index if e["record_id"] == "DE-GBA-2026-04-01-D-1287")
record = json.loads(Path(case["path"]).read_text(encoding="utf-8"))
for group in record["patient_groups"]:
    for finding in group["endpoint_assessments"]:
        if finding["endpoint_code"] == "OS":
            print(group["label"], finding["analysis_ids"], finding["tag"])
```

Expect one favourable overall survival finding and two unusable treatment-switching adjustments, all in group a.
