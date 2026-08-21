# Run this in a Databricks notebook (Python) — pulls CMS CSVs straight into
# the Volume, no local download/upload needed.

import urllib.request

volume_path = "/Volumes/main/care_value_navigator/raw_files"

sources = {
    # Confirmed working direct API URL:
    "hospital_general_info.csv":
        "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0/download?format=csv",

    # These two don't expose the same datastore API pattern on the newer
    # platform. Go to the dataset page, click "Export"/"Download the entire
    # dataset" (top right, next to the table), copy the CSV link it opens,
    # and paste it in below — the download itself still runs inside this
    # notebook, so you only do this once per URL.
    # "inpatient_by_provider_drg.csv":
    #     "https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals/medicare-inpatient-hospitals-by-provider-and-service/data",  # noqa: replace with actual export link
    # "complications_deaths.csv":
    #     "https://data.cms.gov/provider-data/dataset/<id-you-copy>/data",  # noqa: replace with actual export link
}

for filename, url in sources.items():
    dest = f"{volume_path}/{filename}"
    print(f"Downloading {filename} ...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> saved to {dest}")
