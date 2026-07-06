#!/usr/bin/env python3
"""Canonical seed data for the FSQL example repo.

One source of truth for every store, so the federation and migration examples
join cleanly no matter where a table physically lives. A deliberately
"scattered" multi-site clinical trial:

  subjects        -> PostgreSQL   (the EDC / demographics system)
  labs            -> MySQL        (the central-lab system)
  sites           -> SQLite       (a small local reference database)
  adverse_events  -> parquet file (a data-lake / cloud extract)
  visits          -> csv file     (a site-provided flat file)
  exposure        -> avro file    (Jenner's native store)

setup.sh / setup.py import this module to populate every store from these
exact rows. Standard library only.
"""

# usubjid, siteid, arm, sex, age, country
SUBJECTS = [
    ("S01", "SITE1", "Active",  "F", 58, "US"),
    ("S02", "SITE1", "Placebo", "M", 63, "US"),
    ("S03", "SITE2", "Active",  "F", 45, "DE"),
    ("S04", "SITE2", "Placebo", "M", 71, "DE"),
    ("S05", "SITE3", "Active",  "F", 52, "JP"),
    ("S06", "SITE3", "Placebo", "M", 66, "JP"),
    ("S07", "SITE1", "Active",  "M", 49, "US"),
    ("S08", "SITE2", "Placebo", "F", 60, "DE"),
]

# siteid, region, country, investigator
SITES = [
    ("SITE1", "North America", "US", "Dr. Reed"),
    ("SITE2", "Europe",        "DE", "Dr. Bauer"),
    ("SITE3", "Asia Pacific",  "JP", "Dr. Sato"),
]

# usubjid, visit, lbtest, lbstresn (numeric result)
LABS = [
    ("S01", "WEEK1", "ALT", 30.5), ("S01", "WEEK1", "AST", 25.0),
    ("S02", "WEEK1", "ALT", 55.0), ("S02", "WEEK1", "AST", 60.0),
    ("S03", "WEEK1", "ALT", 18.0), ("S03", "WEEK1", "AST", 22.0),
    ("S04", "WEEK1", "ALT", 42.0), ("S04", "WEEK1", "AST", 38.0),
    ("S05", "WEEK1", "ALT", 27.0), ("S05", "WEEK1", "AST", 31.0),
    ("S06", "WEEK1", "ALT", 61.0), ("S06", "WEEK1", "AST", 58.0),
    ("S07", "WEEK1", "ALT", 33.0), ("S07", "WEEK1", "AST", 29.0),
    ("S08", "WEEK1", "ALT", 47.0), ("S08", "WEEK1", "AST", 44.0),
]

# usubjid, aeterm, aesev (1=mild, 2=moderate, 3=severe)
ADVERSE_EVENTS = [
    ("S01", "Headache",  1),
    ("S02", "Nausea",    2),
    ("S04", "Rash",      1),
    ("S06", "Dizziness", 2),
    ("S08", "Fatigue",   1),
]

# usubjid, visit, visit_date
VISITS = [
    ("S01", "WEEK1", "2026-01-05"), ("S02", "WEEK1", "2026-01-06"),
    ("S03", "WEEK1", "2026-01-07"), ("S04", "WEEK1", "2026-01-08"),
    ("S05", "WEEK1", "2026-01-09"), ("S06", "WEEK1", "2026-01-12"),
    ("S07", "WEEK1", "2026-01-13"), ("S08", "WEEK1", "2026-01-14"),
]

# usubjid, drug, dose_mg
EXPOSURE = [
    ("S01", "StudyDrug", 50), ("S02", "Placebo", 0),
    ("S03", "StudyDrug", 50), ("S04", "Placebo", 0),
    ("S05", "StudyDrug", 75), ("S06", "Placebo", 0),
    ("S07", "StudyDrug", 75), ("S08", "Placebo", 0),
]

TABLES = {
    "subjects":       (["usubjid", "siteid", "arm", "sex", "age", "country"], SUBJECTS),
    "sites":          (["siteid", "region", "country", "investigator"], SITES),
    "labs":           (["usubjid", "visit", "lbtest", "lbstresn"], LABS),
    "adverse_events": (["usubjid", "aeterm", "aesev"], ADVERSE_EVENTS),
    "visits":         (["usubjid", "visit", "visit_date"], VISITS),
    "exposure":       (["usubjid", "drug", "dose_mg"], EXPOSURE),
}


def write_csv(path, header, rows):
    import csv
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def write_sqlite(path, table, header, rows):
    """Create (or replace) a SQLite database with one table. SQLite is opened
    read-only by the LIBNAME engine, so the file must exist first — Python's
    sqlite3 (stdlib) creates it here."""
    import os
    import sqlite3
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    cols = ", ".join('"%s"' % c for c in header)
    con.execute('create table "%s" (%s)' % (table, cols))
    con.executemany(
        'insert into "%s" values (%s)' % (table, ",".join(["?"] * len(header))),
        rows,
    )
    con.commit()
    con.close()


if __name__ == "__main__":
    import os
    out = os.environ.get("FSQL_DATA_DIR", ".")
    os.makedirs(out, exist_ok=True)
    for name, (header, rows) in TABLES.items():
        write_csv(os.path.join(out, name + ".csv"), header, rows)
    # Reference databases that the LIBNAME examples read (must pre-exist).
    write_sqlite(os.path.join(out, "sites.db"), "sites", *TABLES["sites"])
    write_sqlite(os.path.join(out, "labs.db"), "labs", *TABLES["labs"])
    print("Wrote %d CSV extracts + sites.db + labs.db to %s"
          % (len(TABLES), out))
