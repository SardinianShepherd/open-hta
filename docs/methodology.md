# Methodology for German benefit assessments

## Unit of analysis

A procedure is the unit of storage. A formal benefit ruling is the unit of comparison. Group a and group b remain separate even when both receive the same rating. One decision can also contain several comparators, analyses or cost rows for a single group.

The [scope](../data/scope.csv) is a fixed list of procedures. Keep reassessments as distinct decisions. Assign the year using the date of the original in-scope decision. Later corrections retain that date. A procedure number starts with the opening date, so its year can differ. Preserve a printed ID variant when normalising a space before `D-` to a hyphen.

## What counts as evidence

| Question | Controlling evidence | Extraction rule |
|---|---|---|
| Which population and comparator received which rating? | German resolution (*Beschluss*), including valid replacements | Transcribe the German wording and retain separate English descriptions. Verify each formal group against the written reasons. |
| What did the company submit and what did the G-BA use? | Resolution, written reasons (*Tragende Gründe*) and assessment amendments | Distinguish submitted trials, rejected analyses, accepted evidence, additional comparisons and result gaps. Cite the committee’s reason. |
| What did the trial investigators report? | Matched main report or a clearly identified abstract | Use its own population, analysis date, denominators, definitions and estimates. Link it to the trial. |
| How did an outcome affect the rating? | Detailed results, footnotes, written reasons and overall assessment | Record the observed result, the agency’s interpretation and the impact on the ruling separately. |
| What did treatment cost? | Treatment cost section of the resolution and applicable replacements | Keep EUR, date, period, regimen, alternatives, components, ranges and qualifications as reported. |

“Submitted” is limited to evidence described in these assessment sources. The dataset does not reproduce the complete manufacturer dossier or independently audit all Module 4 annexes. It does not estimate incremental cost-effectiveness, budget impact or negotiated net prices.

## From documents to a draft

**Source preparation.** Download the procedure page and match the original decision by date and decision URL. Retain each other candidate resolution for scope review. An amendment to the clinical assessment can clarify an analysis. A later resolution can change a specified ruling, population or cost. Record which fields it changes, the effective date and the controlling page. Document unrelated resolutions as audited. If the overview and signed resolution disagree, check both and record the conflict before proceeding.

Store a SHA-256 for each source and the extracted text. Physical PDF page 1 is the cover. Poppler preserves page breaks. The table reader proposes complete two-arm rows and simple prices when it recognises their format. Analysts check each candidate against the original table including headings, footnotes and continuations. Unsupported layouts require direct transcription and citations.

**Population mapping.** Start at the summary of relevant clinical endpoints and read the detailed tables and written reasons. Record all formal groups in decision order, including groups without usable comparative evidence. Keep indication, G-BA population, trial population and result-specific analysis set distinct. Record eligible comparator options, the comparator actually rated and the study control independently. The statutory insurance population estimate is separate from the trial denominator.

**Clinical extraction.** Preserve mortality, morbidity, health-related quality of life and harms. Capture arm order, units, timing, exclusions, denominators, event counts, estimates and precision. Record the comparison method and input analysis IDs for indirect evidence. A missing result needs an explicit reason. Retain reported zeroes, “not reached” and “not estimable” as distinct states. Preserve the p-value operator and sidedness when supplied. Distinguish serious events, events graded severe and treatment withdrawal.

**Trial publications.** Verify the study ID, population, intervention and comparison before using a paper. Record the publication and agency cutoffs separately. Select up to five clinical concepts, five safety concepts and five patient-reported instruments per assessment from main reports. This limit applies to the paper extraction only. Keep prespecified primary and key secondary analysis populations. Exclude routine subgroup forest plots. Retain any decision-critical subgroup analysis used by the G-BA. Flag an abstract-only extraction and document missing or unverified reports.

**Economics.** Read the eligible population section and the cost table separately. Match cost rows to each group and comparator. Shared rows may apply to more than one group. A price per year, first-year total and later maintenance cost describe different periods. Keep a stated combination total separate from its components, including required services where applicable. Record a cited gap when a comparator has no separate price. Preserve an official total that differs from the visible sum and document the discrepancy.

## Findings and narrative

The [endpoint rules](../workflow/endpoints.md) and [tag function](../workflow/findings.py) encode the same five decisions. Use the G-BA’s interpretation of each analysis. A favourable trial result or small p-value alone cannot support a tag.

| Tag | Meaning |
|---|---|
| **Not usable** | The agency rejected the analysis, could not assess it or lacked data. |
| **No difference** | The agency found no relevant difference. |
| **Favourable** | An advantage counted towards added benefit. |
| **Negative** | A disadvantage counted against the intervention or the agency identified it without explicitly discounting it. |
| **No rating impact** | A result did not affect the rating, or the agency showed it without a judgement. |

For [Zynyz](../data/DE/2026/DE-GBA-2026-04-01-D-1287.json), the G-BA credited the main overall survival analysis and rejected two adjustments for treatment switching. Those are three separate findings on the same endpoint. The PFS analysis showed longer progression-free survival. Scans could detect tumour growth before symptoms worsened, so the scan component alone could not establish a delay in worsening symptoms. Deaths also contributed to overall survival. Members differed on the patient relevance of PFS and the result did not change the rating.

Use neutral headings. Name efficacy results, group related symptom and quality-of-life measures, and give important specific harms their own paragraph. A paragraph about uncertainty should identify its source. Keep the distinction between a reported advantage, the extent of benefit and the certainty of the evidence.

## Quality controls and limits

1. **Compiler checks.** Reconcile the manifest, source hashes, page bounds, German wording, numbers, treatment options and links. Inspect warnings for manually transcribed rows, rounding, denominator conflicts and apparent interval inconsistencies. Clinical judgement and source fidelity still require review.
2. **Independent review.** A reviewer who did not write that case reconstructs the groups and rulings before reading the draft. They check the numbers, dates, tags, costs, rationale and each warning against the source pages. A pass records the draft hash, substantive checks and no open issues.
3. **Corrections.** Log a transcription mistake under `extraction_errors`. Record disagreement between sources under `source_inconsistencies`, including references, affected paths and handling. Use a warning for a faithfully reported discrepancy, an audit for a reviewed issue, an applied amendment for a controlling replacement and a hold when the evidence is unresolved. A hold blocks completion. Never invent a corrected value.
4. **Packaging.** Recompile and check the exact reviewed draft. Only the independent review status changes at completion. Compare the dataset with the scope list, validate record IDs, group links and costs, and check that the annual exports equal their ordered batches.

The annual work used parallel agents, case-specific extraction scripts and editorial reconciliation, including manual handling of unusual German source layouts. The public runner consolidates the reusable steps. Its optional CLI executes one author session and a separate reviewer session per case. A fresh extraction can differ in phrasing, accessible paper versions and candidate rows. The worked example tests deterministic compilation. Clinical replication depends on matching the sources, populations, measurements and judgements.
