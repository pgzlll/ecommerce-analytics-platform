"""sql/03_kpis.sql içindeki sorguları çalıştırıp sonuçları yazdırır."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    sql = (ROOT / "sql" / "03_kpis.sql").read_text(encoding="utf-8")
    with duckdb.connect(str(ROOT / "data" / "olist.duckdb"), read_only=True) as con:
        for number, statement in enumerate(con.extract_statements(sql), start=1):
            print(f"\nKPI {number}")
            con.sql(statement.query).show(max_rows=50)


if __name__ == "__main__":
    main()
