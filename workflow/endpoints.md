# Open HTA · G-BA findings and rationale

Use these instructions for new German assessments. Both the author and the independent reviewer apply them. They refine sections 9, 10 and 12 of the Open HTA 3.4 guide.

## 9 · G-BA endpoint selection and findings

For each formally rated population, start from the G-BA summary table. Follow each outcome to the detailed table, footnotes and written reasons. Cite both documents. Keep the measured effect separate from the G-BA’s judgement and its influence on the rating. A p-value alone cannot establish any of these tags.

Use one tag per finding in `patient_groups[].endpoint_assessments[].tag`. The compiler supplies the tag from the three fields below. Preserve the specific explanation in `agency_reason`, with the corresponding analysis IDs. Use these exact strings in exported records.

| Tag | When to use it | Example |
|---|---|---|
| **Not usable** | The G-BA rejected the analysis, could not assess the data or had no data for that endpoint. | Too few patients returned questionnaires to interpret the results. |
| **No difference** | The G-BA judged that there was no relevant difference between treatments. | The G-BA found no relevant difference in serious adverse events. |
| **Favourable** | The G-BA credited an advantage in its assessment of added benefit. | Longer overall survival contributed to the rating. |
| **Negative** | The G-BA identified a disadvantage, unless it explicitly said the disadvantage had no effect on the rating. | More patients stopped treatment because of adverse events. The G-BA weighed this harm against longer survival. |
| **No rating impact** | A favourable or adverse result did not change the rating, or the G-BA presented a result without judging it. | The G-BA reported total adverse events for context only. |

### How to record the judgement

1. Use `status` of `rejected`, `unusable` or `unavailable` for an excluded analysis, uninterpretable data or missing data respectively. Set `agency_direction` to `not_stated`. All three map to **Not usable**, even if the missing evidence limits certainty. Explain the specific reason. A rejected sensitivity model and an accepted main analysis can have different tags for the same endpoint.
2. For usable evidence use `assessed`. A G-BA judgement of `no_difference` takes precedence over `rating_impact = no_impact`. Describe what the agency concluded. Do not infer equivalence from a non-significant test.
3. Record `favourable` with `supports` for a credited benefit. Record `unfavourable` with `detracts` for a harm the G-BA weighed, or `not_stated` if it identified the harm without specifying its weight. A harm can count even if the overall ruling is positive.
4. Keep the direction of a benefit or harm that did not affect the rating and set `rating_impact` to `no_impact`. Cite the explanation. For a result presented without judgement, use `supplementary`, `not_stated` and `no_impact` respectively. Total adverse events qualify only when the G-BA treats them this way.
5. Check unresolved interpretations against the written reasons. Never assign a default tag to an ambiguous finding. If a whole group lacks comparative evidence, keep its cited `evidence_gap` and empty findings list. Do not invent endpoints to fill the list.

## 10 · Overview and full rationale

In `decision_basis`, summarise the ruling, the comparison, the main evidence and the reason for the certainty grade. Distinguish the comparator in the ruling from other options and trial controls. Explain how the G-BA balanced benefits and harms. If the evidence was inadequate, explain why.

### Choose the heading by the main subject of the paragraph

Write a short, neutral, descriptive `agency_critique.decision_rationale[].topic`. Put results, direction of effect, numerical estimates and the G-BA’s judgement in the text. The examples below are options, and the evidence determines which topics are needed.

| Main subject | Heading examples | What belongs in the paragraph |
|---|---|---|
| A specific efficacy result | **Overall survival (OS)**, **Progression-free survival (PFS)** | Use the full endpoint name and its standard abbreviation when available in the heading. Explain the result and how the agency interpreted it. |
| Symptoms, functioning or quality of life | **Disease-related symptoms**, **Health-related quality of life**, **Patient-reported outcomes** | Choose the narrowest useful theme. Group related measures when the G-BA gives them a common interpretation. Identify relevant instruments and limitations in the text. |
| Aggregate safety outcomes | **Overall safety** | Identify the outcomes covered by the conclusion, including the distinction between serious and severe events. |
| An important specific harm | **Immune-mediated adverse events**, **Liver toxicity**, **Specific safety concerns** | Name the concern when one type predominates. A broader heading fits several related findings. |
| Methods or certainty | **Uncertainty due to treatment after progression**, **Treatment switching**, **Applicability to adolescents** | Lead with the source of uncertainty. Identify the affected outcome and explain how the issue influenced the interpretation or certainty. |

**Safety paragraphs.** Use one paragraph when it adequately covers the safety assessment. Give important specific safety concerns a separate paragraph when the G-BA highlights them, weighs them in the decision or identifies a clinically important difference that an overall statement could obscure. Keep related concerns together. A separate paragraph for every adverse event is unnecessary.

**Scope of the conclusion.** State exactly which endpoints showed no difference. Keep any specific disadvantages visible even when the G-BA judged safety neutral overall. Describe risk of bias separately as a judgement about the reliability of the evidence. Preserve the individual endpoint tags in section 9.

**Evidence and wording.** Use concise, plain language. Include enough detail to explain the G-BA’s reasoning. For example, if the relevance of scan-based progression is disputed, explain why changes on a scan might precede worsening symptoms and what the agency concluded. Preserve uncertainty and disagreement where documented. Distinguish the extent of benefit from certainty in the evidence.

**Links.** Keep all applicable `endpoint_codes` and source pages on each paragraph, including thematic headings. A paragraph about the reliability of overall survival can link to OS without naming OS in the heading. Keep the overall ruling in `decision_basis`. Select supporting paragraphs using one-based `overview_paragraphs`. Use only the paragraphs the case warrants.

### Worked example from Opdualag D-1347

**Overall safety**

The G-BA found no statistically significant difference between nivolumab/relatlimab and nivolumab alone in the overall rates of serious adverse events, grade 3 or higher adverse events, or treatment discontinuation due to adverse events. It judged the risk of bias for the safety evidence to be low.

**Specific safety concerns**

Serious immune-mediated adverse events were more frequent with nivolumab/relatlimab than with nivolumab alone (15.5% vs 6.5%). The G-BA also identified more severe immune-mediated events (18.2% vs 10.9%) and severe liver and biliary disorders (5.3% vs 1.0%). Severe general disorders and administration site conditions were less frequent, although the G-BA could not clearly distinguish symptoms from side effects in this category. Taking the findings together, it found no overall safety advantage or disadvantage.

See the [decision, pp. 5–6](https://www.g-ba.de/downloads/39-261-8123/2026-11-19_AM-RL-XII_Nivolumab-Relatlimab_D-1347.pdf#page=5) and [corrected written reasons, pp. 10–12](https://www.g-ba.de/downloads/40-268-13121/2026-11-19_AM-RL-XII_Nivolumab-Relatlimab_D-1347_TrG.pdf#page=10). Apply the reasoning in the sources for each new case.

## 12 · Scope of trial evidence

Keep the overall trial results, prespecified primary and key secondary analysis populations, relevant cutoffs and appropriate safety populations. Skip detailed trial subgroup tables and forest plots, including exploratory breakdowns by age, sex, region and biomarker. Omit their individual estimates, denominators and subgroup-only discrepancy checks. Do not relabel exploratory subgroups as primary or secondary results.

Retain every population with a separate formal G-BA ruling. Where the G-BA relied on a subgroup for the decision, retain only the necessary agency evidence and explain its role with a citation. A trial subgroup alone never creates a rated population.

## Independent review

Reconstruct each finding from the sources before checking its tag. Read each paragraph to identify its main subject, then check that the heading describes it neutrally. Require full endpoint names for efficacy results. Accept concise themes for safety, symptoms and quality of life, and headings about the source of uncertainty for methodological paragraphs. Keep the relevant endpoint links even when a heading is thematic.

Check that each important specific safety concern appears separately from the overall assessment. Verify the scope of any claim of no difference against the individual findings. Check the explanation of patient relevance, rating impact and certainty. Exclude routine trial subgroups and retain every formal population and decision-critical analysis. Require revision for a mismatch and identify the field and source page.
