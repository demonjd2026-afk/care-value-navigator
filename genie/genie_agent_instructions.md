# Genie Agent Curation — Care Value Navigator

Paste/adapt directly into the Genie Agent setup screen (Instructions field, table selection, example questions). This is the piece that drives the 20-pt "Genie at the Core" score.

## Tables to expose (keep the surface small and curated)

- `dim_hospital`
- `dim_drg`
- `fact_hospital_cost`
- `fact_hospital_quality`

Do not expose the bronze/silver tables to Genie — only the gold layer. A wider schema makes Genie's SQL generation less reliable, not more capable.

## Agent instructions (plain-English rules)

```
This agent answers questions about U.S. hospital cost and quality using CMS public data.

- "DRG" means Medicare Severity Diagnosis Related Group — the standard grouping
  for a procedure or condition. Always resolve a plain-language procedure name
  (e.g. "knee replacement") to the matching drg_description before filtering.

- For joint replacement questions specifically: "hip replacement" or "knee
  replacement" (without the word "revision") means the PRIMARY/initial
  procedure — DRG 469 (Major Joint Replacement or Reattachment of Lower
  Extremity with MCC) or 470 (same, without MCC). DRG codes 466-468 are
  REVISION procedures only and must not be included unless the user says
  "revision." Do not match on the substring "knee replacement" or "hip
  replacement" alone, since the DRG 466-468 descriptions also contain that
  phrase — check for "Revision" in the description and exclude those unless
  revisions were specifically requested.

- Cost figures (avg_covered_charges, avg_total_payments, avg_medicare_payments)
  are per-discharge averages, not totals. Never sum them across hospitals —
  average or weight by total_discharges instead.

- Quality figures in fact_hospital_quality are measure-specific: a lower score
  is better for some measures (e.g. readmission rate) and higher is better for
  others (e.g. survival rate). Use national_comparison ("Better than the
  National Rate" / "Worse than the National Rate" / "No Different than the
  National Rate") to judge direction rather than assuming from the raw score.

- overall_rating in dim_hospital is CMS's 1-5 star summary rating, separate
  from the individual measures in fact_hospital_quality — use overall_rating
  for a quick summary answer, and fact_hospital_quality when the user asks
  about a specific measure (e.g. "readmissions" or "infections").

- When comparing hospitals on "value," combine fact_hospital_cost and
  fact_hospital_quality by joining on hospital_id (and drg_code where the
  question is procedure-specific) — never answer a value question from cost
  or quality alone.

- Quality measure scores are on different scales depending on measure_name
  (e.g. rates per 1,000, percentages, raw indices) — never compare raw
  scores across different measures directly. Only compare the same
  measure_name across hospitals, or use national_comparison for
  cross-measure judgments of "better" or "worse."

- Always state which state/region and time period the answer covers, since
  CMS data is refreshed periodically and figures are not real-time.
```

## Example questions (5–8, spanning simple → multi-hop)

Add these verbatim as Genie's example questions — they train the retrieval and also double as your demo script:

1. "Which hospitals in Texas have the highest overall rating?"
2. "What's the average total payment for knee replacement (DRG) across hospitals in California?"
3. "Which hospitals have a readmission rate better than the national average?"
4. "Show hospitals in Florida with both a high overall rating and below-average cost for hip replacement."
5. "Compare cost and readmission rate for the top 5 hospitals by discharge volume for [DRG] in [state]."
6. "Which ownership type (nonprofit, for-profit, government) has the best average quality scores?"

Question 4–5 are your showcase multi-hop chains for the demo — they're the ones that make the "if Genie were removed, would the answer change" gut check obvious.

## App-side note

Render Genie's structured result into the comparison view (table/cards, optionally a state-level map by `state`) — the visual should be downstream of Genie's answer, not a parallel dashboard query. That's what keeps the "Genie at the core" story honest for the write-up and the judges.
