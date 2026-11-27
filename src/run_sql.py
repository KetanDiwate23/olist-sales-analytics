"""Load the processed tables into SQLite and run every query in sql/queries.sql.

Run:  python src/run_sql.py
"""
import re
import sqlite3

import pandas as pd

P = "data/processed"
TABLES = ["fact_orders", "fact_order_items", "dim_customer", "dim_product", "dim_seller", "dim_date"]


def main() -> None:
    con = sqlite3.connect(":memory:")            # temporary in-memory database
    for t in TABLES:
        df = pd.read_csv(f"{P}/{t}.csv")
        df.to_sql(t, con, index=False)
    print("Loaded tables:", ", ".join(TABLES), "\n")

    sql = open("sql/queries.sql", encoding="utf-8").read()
    for block in re.split(r"(?m)^-- name: ", sql)[1:]:
        title, query = block.split("\n", 1)
        print("=" * 72)
        print(title)
        print("=" * 72)
        print(pd.read_sql_query(query, con).to_string(index=False), "\n")
    con.close()


if __name__ == "__main__":
    main()
