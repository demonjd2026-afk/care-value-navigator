# Care Value Navigator

A Genie-powered Databricks App that lets users ask natural-language questions about hospital **cost vs. quality tradeoffs** using public CMS data — built for the [Databricks Community Genie-Powered App Challenge](https://community.databricks.com/t5/learning-events/databricks-community-contest-genie-powered-app-challenge/ev-p/165825).

**Track:** A — Real-World Problem Solver
**Status:** In progress (build started Aug 21 2026, submission due Aug 31 2026)

---

## The problem

Choosing a hospital for a given procedure means cross-referencing several separate CMS files by hand: one for hospital identity/rating, one for cost by procedure, one for quality/complication measures. There's no single place to ask "which hospital gives me the best quality for the cost, for this procedure, in my state?" — the answer exists, but only after manual joins across datasets that don't talk to each other.

## Who it's for

Payer network teams, benefits consultants, and patients/caregivers comparing hospitals for a planned procedure — anyone who needs a cost-vs-quality answer without cross-referencing multiple government data exports themselves.

## Data sources (all public, bulk CSV, no auth or rate limits)

- [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) — hospital identity, address, ownership type, overall star rating
- [Medicare Inpatient Hospitals by Provider and Service](https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals) — per-hospital, per-DRG discharge volume and average charges/payments
- [Complications and Deaths - Hospital](https://data.cms.gov/provider-data/topics/hospitals) — per-hospital quality measures (readmission rate, mortality rate, etc.)

## Architecture & data flow

```
CMS CSV exports (manual download)
        │
        ▼
Unity Catalog Volume (raw_files)
        │
        ▼
Bronze  — raw load, source columns as-is
        │
        ▼
Silver  — typed, cleaned, standardized hospital_id (CCN) join key
        │
        ▼
Gold    — star schema: dim_hospital, dim_drg,
           fact_hospital_cost, fact_hospital_quality
        │
        ▼
Genie Agent (curated instructions + example questions,
             see genie/genie_agent_instructions.md)
        │
        ▼
Databricks App (Streamlit/Dash) — chat panel + comparison view,
        rendered from Genie's structured result
```

See [`sql/care_value_navigator_ddl.sql`](sql/care_value_navigator_ddl.sql) for the full bronze→silver→gold build script.

## What users can ask Genie

- "Which hospitals in Texas have the highest overall rating?"
- "What's the average total payment for knee replacement across hospitals in California?"
- "Which hospitals have a readmission rate better than the national average?"
- "Show hospitals in Florida with both a high overall rating and below-average cost for hip replacement."
- "Compare cost and readmission rate for the top 5 hospitals by discharge volume for [DRG] in [state]."

Full curation spec (agent instructions, glossary rules, example questions) is in [`genie/genie_agent_instructions.md`](genie/genie_agent_instructions.md).

## How Genie powers the main experience

The app has no separate BI dashboard — the comparison view (table/cards, state-level view) is rendered directly from Genie's structured query result, not from a parallel query path. Removing Genie removes the ability to answer a cost-vs-quality question at all; the user would be back to manually cross-referencing CMS files.

## What we learned

_To be filled in after the build — CMS column-name drift between refreshes, Genie's handling of the DRG join, and anything else worth documenting for the community write-up._

## Repo layout

```
care-value-navigator/
├── README.md
├── sql/care_value_navigator_ddl.sql     # bronze/silver/gold build script
├── genie/genie_agent_instructions.md    # Genie Agent curation spec
├── app/                                  # Databricks App code
├── data/raw_files/                       # CMS CSV exports (gitignored)
└── demo/                                 # demo video script/notes
```

## Setup

1. Download the three CMS CSVs linked above into `data/raw_files/`.
2. Upload them to a Unity Catalog Volume in your Databricks Free Edition workspace.
3. Run `sql/care_value_navigator_ddl.sql` to build bronze → silver → gold.
4. Create a Genie Agent against the gold tables using `genie/genie_agent_instructions.md`.
5. Deploy the Databricks App in `app/` and attach the Genie Agent as a resource.
