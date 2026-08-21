# Run this in a Databricks notebook (Python) — pulls CMS CSVs straight into
# the Volume, no local download/upload needed.

# Run this in a Databricks notebook (Python) — pulls CMS data straight into
# the Volume, no local download/upload needed.

import json
import urllib.request

volume_path = "/Volumes/main/care_value_navigator/raw_files"

# ----------------------------------------------------------------------------
# Sources that return the full file in one request (not paginated) — safe to
# urlretrieve directly.
# ----------------------------------------------------------------------------
direct_sources = {
    # Confirmed working direct API URL:
    "hospital_general_info.csv":
        "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0/download?format=csv",

    # Same Provider Data Catalog platform as Hospital General Info, so the
    # same query API pattern applies (dataset id ynj2-r877). Not byte-verified
    # like the first one — check the header row against the DDL after this loads.
    "complications_deaths.csv":
        "https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0/download?format=csv",
}

for filename, url in direct_sources.items():
    dest = f"{volume_path}/{filename}"
    print(f"Downloading {filename} ...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> saved to {dest}")

# ----------------------------------------------------------------------------
# Inpatient cost dataset — this endpoint IS paginated (CMS data-api v1 caps
# each response at ~1,000-5,000 rows). A single urlretrieve only grabbed page
# 1, which — since CMS orders rows alphabetically by state — meant we only
# ever had Alabama. Paginate using size/offset until every row is collected.
# ----------------------------------------------------------------------------
inpatient_dataset_id = "690ddc6c-2767-4618-b277-420ffb2bf27c"
base_url = f"https://data.cms.gov/data-api/v1/dataset/{inpatient_dataset_id}/data"
page_size = 5000

all_rows = []
offset = 0
while True:
    page_url = f"{base_url}?size={page_size}&offset={offset}"
    with urllib.request.urlopen(page_url) as response:
        page = json.loads(response.read())
    if not page:
        break
    all_rows.extend(page)
    print(f"  fetched offset {offset}: {len(page)} rows (total so far: {len(all_rows)})")
    if len(page) < page_size:
        break  # last page was partial — no more data
    offset += page_size

dest = f"{volume_path}/inpatient_by_provider_drg.json"
with open(dest, "w") as f:
    json.dump(all_rows, f)
print(f"Inpatient dataset complete: {len(all_rows)} total rows -> saved to {dest}")

