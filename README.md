# Care Value Navigator

A Genie-powered Databricks App that lets users ask natural-language questions about hospital **cost vs. quality tradeoffs** using public CMS data — built for the [Databricks Community Genie-Powered App Challenge](https://community.databricks.com/t5/learning-events/databricks-community-contest-genie-powered-app-challenge/ev-p/165825).

**Track:** A — Real-World Problem Solver
**Status:** Built and working (data pipeline, Genie Agent, and Databricks App all verified end-to-end as of Aug 21 2026). Remaining: Community Article and demo video, due Aug 31 2026.

---

## The problem

Choosing a hospital for a given procedure means cross-referencing several separate CMS files by hand: one for hospital identity/rating, one for cost by procedure, one for quality/complication measures. There's no single place to ask "which hospital gives me the best quality for the cost, for this procedure, in my state?" — the answer exists, but only after manual joins across datasets that don't talk to each other.

## Who it's for

Payer network teams, benefits consultants, and patients/caregivers comparing hospitals for a planned procedure — anyone who needs a cost-vs-quality answer without cross-referencing multiple government data exports themselves.

## Data sources (all public, no auth required)

- [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) — hospital identity, address, ownership type, overall star rating. Bulk CSV export, single request.
- [Complications and Deaths - Hospital](https://data.cms.gov/provider-data/topics/hospitals) — per-hospital quality measures (readmission rate, mortality rate, etc.). Bulk CSV export, single request.
- [Medicare Inpatient Hospitals by Provider and Service](https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals) — per-hospital, per-DRG discharge volume and average charges/payments. This one is served as **paginated JSON** (5,000 rows/page); `sql/download_cms_data.py` loops through all pages (145,879 rows total across 51 states/territories).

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

**Confirmed working, shown as clickable examples in the app:**

- "Which hospitals in Texas have the highest overall rating?"
- "What's the average total payment for knee replacement across hospitals in California?"
- "Show hospitals in Florida with both a high overall rating and below-average cost for hip replacement."
- "Which ownership type (nonprofit, for-profit, government) has the best average quality scores?"

**Known-flaky, not used in the app:**

- "Compare cost and readmission rate for the top 5 hospitals by discharge volume for DRG 470 in Texas." — `readmission_rate` isn't a real column in `fact_hospital_quality` (it's stored as `measure_name`/`score` rows), so Genie has to first filter to the right measure before joining, and it doesn't always do that step. Sometimes returns real data, sometimes "no data available" for the same question. Left out of the app's examples until the Genie instructions are tightened further to make this reliable.

**More to try** (reasonable questions the schema supports — not all individually verified, so results may vary):

- "Which state has the most 5-star hospitals?"
- "What's the average cost of a knee replacement at [a specific hospital name]?"
- "Compare average hip replacement cost across ownership types."
- "Which hospitals have the lowest cost for pneumonia treatment in New York?"
- "Show hospitals with both a high discharge volume and a high overall rating for hip replacement."
- "What's the cheapest hospital for DRG 470 in a given state?"

Full curation spec (agent instructions, glossary rules, example questions) is in [`genie/genie_agent_instructions.md`](genie/genie_agent_instructions.md).

## How Genie powers the main experience

The app has no separate BI dashboard — the comparison view (table/cards, state-level view) is rendered directly from Genie's structured query result, not from a parallel query path. Removing Genie removes the ability to answer a cost-vs-quality question at all; the user would be back to manually cross-referencing CMS files.

## What we learned

Building this surfaced several real, non-obvious issues — the kind that only show up once you actually run the pipeline end-to-end rather than assume it works:

- **CMS's inpatient-cost API is silently paginated.** A single request to the JSON endpoint returns only ~1,000 rows by default (max 5,000/page). Since CMS orders rows alphabetically by state, our first download looked complete but was actually just Alabama — 1,000 rows instead of the real 145,879 across 51 states/territories. Caught it by spot-checking a Florida query that came back empty when it shouldn't have.
- **Leading zeros in hospital IDs get silently stripped.** Letting Spark's `inferSchema` guess column types on the CMS CSVs turned `010001` into the integer `10001`, breaking joins against tables where the same ID stayed a string. Fixed by disabling `inferSchema` on ingest and doing explicit `TRY_CAST` only where a column is genuinely numeric.
- **CMS uses `"Not Available"` as a placeholder in numeric-looking fields.** A plain `CAST` on those either errors or silently nulls depending on ANSI mode; `TRY_CAST` handles it predictably everywhere.
- **Delta doesn't allow spaces in column names by default.** CMS headers are things like `Facility ID` and `Hospital overall rating`. Fixed with `delta.columnMapping.mode = 'name'` on the bronze tables rather than renaming ~30 columns by hand.
- **Databricks Apps never auto-injects a resource as a named environment variable.** Attaching a Genie Agent as an app resource only grants permission — the app still needs an explicit `env: / valueFrom:` mapping in `app.yaml` to actually expose the space ID under the name your code reads. Easy to assume it "just works" from the docs' code samples alone.
- **The app's service principal is a separate identity from the person testing it.** Genie could generate SQL and start a conversation fine, but the underlying query execution failed silently until the app's own service principal was explicitly granted `USE CATALOG` / `USE SCHEMA` / `SELECT` on the gold schema — permissions that testing as the workspace owner never surfaces.
- **Ambiguous procedure names can silently pull in the wrong DRG codes.** "Knee replacement" matches DRG 466–468 (revision procedures) by substring as well as 469/470 (the actual primary procedure) — Genie initially blended both, quietly overstating cost. Fixed with an explicit disambiguation rule in the Genie Agent's instructions rather than trying to fix it in SQL.

## Repo layout

```
care-value-navigator/
├── README.md
├── sql/
│   ├── download_cms_data.py             # pulls all 3 CMS sources into the UC Volume
│   └── care_value_navigator_ddl.sql     # bronze/silver/gold build script
├── genie/genie_agent_instructions.md    # Genie Agent curation spec
├── app/                                  # Databricks App code (Streamlit + Genie SDK)
├── data/raw_files/                       # CMS exports (gitignored, populated by download script)
└── demo/                                 # demo video script/notes
```

## Setup

1. Run `sql/download_cms_data.py` in a Databricks notebook — pulls all three CMS sources directly into a Unity Catalog Volume (no local download needed).
2. Run `sql/care_value_navigator_ddl.sql` to build bronze → silver → gold.
3. Create a Genie Agent against the four gold tables using `genie/genie_agent_instructions.md`.
4. Create the Databricks App, attach the Genie Agent as a resource with `Can Run` permission and resource key `genie_space_id`, and grant the app's service principal `USE CATALOG` / `USE SCHEMA` / `SELECT` on the gold schema.
5. Deploy `app/` (Git-based deployment works well — point the source code path at `app/`).
