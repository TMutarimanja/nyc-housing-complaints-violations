"""Load the raw HPD extracts into SQLite and build the cleaned model.

Creates data/housing.db (gitignored), then runs sql/01_model.sql.
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "housing.db"

RAW_TABLES = {
    "raw_complaints": "complaints.csv",
    "raw_violations": "violations.csv",
    "raw_buildings": "buildings.csv",
}


def main():
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    for table, file in RAW_TABLES.items():
        n = 0
        for chunk in pd.read_csv(RAW / file, dtype=str, chunksize=250_000):
            chunk.to_sql(table, con, if_exists="append", index=False)
            n += len(chunk)
        print(f"{table}: {n:,} rows")

    con.executescript((ROOT / "sql" / "01_model.sql").read_text())
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'raw_%' ORDER BY 1"):
        print(f"{name}: {con.execute(f'SELECT count(*) FROM {name}').fetchone()[0]:,} rows")
    con.close()


if __name__ == "__main__":
    main()
