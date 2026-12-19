"""Run every query from sql/queries.sql and print the results."""
import sqlite3

import pandas as pd

from config import DB_PATH, ROOT

sql = (ROOT / "sql" / "queries.sql").read_text(encoding="utf-8")
con = sqlite3.connect(DB_PATH)
for block in [q.strip() for q in sql.split(";") if "SELECT" in q.upper() or "WITH" in q.upper()]:
    title = next((l for l in block.splitlines() if l.startswith("--")), "--")
    print("\n" + title)
    print(pd.read_sql(block, con).to_string(index=False))
con.close()
