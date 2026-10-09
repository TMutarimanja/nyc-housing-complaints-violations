"""Download HPD complaints, violations (2022-2024) and buildings from NYC Open Data.

Pages through the Socrata API in parallel, keeping only the columns the
analysis needs. Output: data/raw/{complaints,violations,buildings}.csv (~700 MB, gitignored).
"""
import csv
import io
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://data.cityofnewyork.us/resource"
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
PAGE = 50_000
START, END = "2022-01-01", "2025-01-01"

DATASETS = {
    # Housing Maintenance Code Complaints and Problems: one row per problem.
    "complaints": {
        "id": "ygpa-z7cr",
        "date": "received_date",
        "order": "problem_id",
        "select": "problem_id,complaint_id,building_id,borough,post_code,nta,"
                  "received_date,type,major_category,minor_category,problem_code,"
                  "complaint_status,complaint_status_date",
    },
    # Housing Maintenance Code Violations: one row per violation.
    "violations": {
        "id": "wvxf-dwi5",
        "date": "inspectiondate",
        "order": "violationid",
        "select": "violationid,buildingid,boro,zip,nta,inspectiondate,class,"
                  "violationstatus,currentstatus,currentstatusdate",
    },
    # Buildings Subject to HPD Jurisdiction: unit counts for normalizing.
    "buildings": {
        "id": "kj4p-ruqc",
        "date": None,
        "order": "buildingid",
        "select": "buildingid,boro,zip,communityboard,managementprogram,"
                  "legalstories,legalclassa,legalclassb,recordstatus",
    },
}


def fetch(url: str, retries: int = 5) -> str:
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # network hiccups and 5xx from Socrata
            wait = 2 ** attempt * 5
            print(f"  retry in {wait}s after {e}", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"failed: {url}")


def query_url(cfg: dict, fmt: str, **params) -> str:
    q = dict(params)
    if cfg["date"]:
        q["$where"] = f"{cfg['date']} >= '{START}' AND {cfg['date']} < '{END}'"
    return f"{BASE}/{cfg['id']}.{fmt}?" + urllib.parse.urlencode(q)


def download(name: str, cfg: dict) -> None:
    count = int(fetch(query_url(cfg, "csv", **{"$select": "count(*) AS n"})).splitlines()[1].strip('"'))
    offsets = range(0, count, PAGE)
    print(f"{name}: {count:,} rows in {len(offsets)} pages")

    def page(offset: int) -> list[list[str]]:
        text = fetch(query_url(cfg, "csv", **{"$select": cfg["select"], "$order": cfg["order"],
                                              "$limit": PAGE, "$offset": offset}))
        rows = list(csv.reader(io.StringIO(text)))
        print(f"  {name} offset {offset:,}: {len(rows) - 1:,} rows")
        return rows

    with ThreadPoolExecutor(max_workers=6) as pool:
        pages = list(pool.map(page, offsets))

    out = RAW / f"{name}.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(pages[0][0])
        total = 0
        for rows in pages:
            w.writerows(rows[1:])
            total += len(rows) - 1
    print(f"{name}: wrote {total:,} rows to {out}")
    if total != count:
        raise RuntimeError(f"{name}: expected {count:,} rows, got {total:,}")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for name, cfg in DATASETS.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        download(name, cfg)
