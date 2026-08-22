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
  revisions were specifically requested. Once you've correctly resolved to
  469/470, answer directly and do not append a question asking whether the
  user wants revisions included too — that ambiguity is already resolved by
  this rule, not something the user needs to confirm each time.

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

- When a question says "high overall rating" or "high rating" without a
  specific number, default to overall_rating >= 4 (the top two tiers) and
  answer directly — do not ask the user to clarify whether they meant 5
  stars only or a lower threshold. You can mention the threshold you used
  in the answer text, but don't block on confirming it first.

- When a question says "below-average cost," compute the average across
  the relevant filtered set (e.g. the same DRG and state) and compare
  against that, not a global average across all procedures or states.

- When comparing hospitals on "value," combine fact_hospital_cost and
  fact_hospital_quality by joining on hospital_id (and drg_code where the
  question is procedure-specific) — never answer a value question from cost
  or quality alone.

- Quality measure scores are on different scales depending on measure_name
  (e.g. rates per 1,000, percentages, raw indices) — never compare raw
  scores across different measures directly. Only compare the same
  measure_name across hospitals, or use national_comparison for
  cross-measure judgments of "better" or "worse."

- When a question mentions "readmission rate" without more detail, filter
  fact_hospital_quality to measure_name = 'Hybrid Hospital-Wide All-Cause
  Risk Standardized Readmission Rate' before joining or aggregating — this
  is the standard readmission measure in this dataset. Do not attempt to
  treat readmission_rate as if it were a column on fact_hospital_cost; it
  only exists as a filtered row in fact_hospital_quality, joined by
  hospital_id.

- Always state which state/region and time period the answer covers, since
  CMS data is refreshed periodically and figures are not real-time.
```

## Example questions (4 confirmed reliable — matches the app's clickable examples)

Add these verbatim as Genie's example questions — they train the retrieval and also double as your demo script:

1. "Which hospitals in Texas have the highest overall rating?"
2. "What's the average total payment for knee replacement across hospitals in California?"
3. "Show hospitals in Florida with both a high overall rating and below-average cost for hip replacement."
4. "Which ownership type (nonprofit, for-profit, government) has the best average quality scores?"

Question 3 is your showcase multi-hop chain for the demo — it's the one that makes the "if Genie were removed, would the answer change" gut check obvious.

**Not included above — known unreliable:** questions combining cost with "readmission rate" (e.g. "compare cost and readmission rate for top hospitals by DRG") intermittently return "no data available" even when data exists, because `readmission_rate` isn't a real column — it requires Genie to first filter `fact_hospital_quality` to the specific measure name. The instructions above now include an explicit mapping rule for this; re-test before re-adding it as a public example.

## App-side note

Render Genie's structured result into the comparison view (table/cards, optionally a state-level map by `state`) — the visual should be downstream of Genie's answer, not a parallel dashboard query. That's what keeps the "Genie at the core" story honest for the write-up and the judges.
