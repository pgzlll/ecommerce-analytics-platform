"""CSV'lerden data/olist.duckdb dosyasını kurar ve temel kontrolleri yapar."""
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "olist.duckdb"

# Her tabloda tekrar etmemesi gereken anahtar (birincil anahtar).
KEYS = {
    "customers": "customer_id",
    "sellers": "seller_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_id, order_item_id",
    "order_payments": "order_id, payment_sequential",
    "order_reviews": "order_id",
    "geolocation": "zip_code_prefix",
}


def main() -> None:
    os.chdir(ROOT)  # SQL içindeki CSV yolları proje köküne göre
    with duckdb.connect(str(DB_PATH)) as con:
        for name in ("01_load.sql", "02_clean.sql"):
            con.execute((ROOT / "sql" / name).read_text(encoding="utf-8"))

        for table, key in KEYS.items():
            total = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            unique = con.execute(
                f"SELECT COUNT(*) FROM (SELECT DISTINCT {key} FROM {table})"
            ).fetchone()[0]
            if total == 0 or total != unique:
                raise SystemExit(f"HATA {table}: {total} satır, {unique} tekil anahtar")
            print(f"OK {table}: {total} satır")


if __name__ == "__main__":
    main()
