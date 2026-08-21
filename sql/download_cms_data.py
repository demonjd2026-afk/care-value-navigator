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

    # This one is on a different platform that renders its download link
    # client-side, so I couldn't resolve it directly. Open the dataset page,
    # click "Export"/the download icon next to the table, copy the CSV link
    # it opens, and paste it in below — the download itself still runs
    # inside this notebook, so you only do this once.
    # "inpatient_by_provider_drg.csv":
    #     "PASTE_URL_HERE",
}

for filename, url in sources.items():
    dest = f"{volume_path}/{filename}"
    print(f"Downloading {filename} ...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> saved to {dest}")
