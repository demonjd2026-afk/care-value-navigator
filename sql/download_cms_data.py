# Run this in a Databricks notebook (Python) — pulls CMS CSVs straight into
# the Volume, no local download/upload needed.

import urllib.request

volume_path = "/Volumes/main/care_value_navigator/raw_files"

sources = {
    # Confirmed working direct API URL:
    "hospital_general_info.csv":
        "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0/download?format=csv",

    # Same Provider Data Catalog platform as Hospital General Info, so the
    # same query API pattern applies (dataset id ynj2-r877). Not byte-verified
    # like the first one — check the header row against the DDL after this loads.
    "complications_deaths.csv":
        "https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0/download?format=csv",

    # Confirmed working — returns JSON (not CSV), so saved as .json.
    # Column names verified: Rndrng_Prvdr_CCN, DRG_Cd, DRG_Desc, Tot_Dschrgs,
    # Avg_Submtd_Cvrd_Chrg, Avg_Tot_Pymt_Amt, Avg_Mdcr_Pymt_Amt — matches the
    # DDL's silver_hospital_cost aliases exactly, no changes needed there.
    "inpatient_by_provider_drg.json":
        "https://data.cms.gov/data-api/v1/dataset/690ddc6c-2767-4618-b277-420ffb2bf27c/data",
}

for filename, url in sources.items():
    dest = f"{volume_path}/{filename}"
    print(f"Downloading {filename} ...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> saved to {dest}")
