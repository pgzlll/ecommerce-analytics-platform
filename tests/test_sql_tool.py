"""SQL aracının testleri. Önce scripts/build_db.py çalıştırılmış olmalı."""
import time
from pathlib import Path

import duckdb
import pytest

from agent.sql_tool import DB_PATH, run_query

ROOT = Path(__file__).resolve().parent.parent
KPI_SQL = (ROOT / "sql" / "03_kpis.sql").read_text(encoding="utf-8")
KPIS = [statement.query for statement in duckdb.extract_statements(KPI_SQL)]


def test_select_works():
    result = run_query("SELECT COUNT(*) AS adet FROM orders")
    assert result.error is None
    assert result.columns == ["adet"]
    assert result.rows == [(99441,)]
    assert result.truncated is False


def test_there_are_five_kpis():
    assert len(KPIS) == 5


@pytest.mark.parametrize("sql", KPIS, ids=[f"kpi{n}" for n in range(1, len(KPIS) + 1)])
def test_kpis_match_direct_query(sql):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        expected = con.execute(sql).fetchall()
    result = run_query(sql)
    assert result.error is None
    assert result.rows == expected


@pytest.mark.parametrize("sql", [
    "INSERT INTO orders SELECT * FROM orders",
    "UPDATE orders SET order_status = 'x'",
    "DELETE FROM orders",
    "DROP TABLE orders",
    "ALTER TABLE orders DROP COLUMN is_late",
    "CREATE TABLE t AS SELECT 1",
    "CREATE TEMP TABLE t AS SELECT 1",
    "ATTACH ':memory:' AS m",
    "SET memory_limit = '8GB'",
])
def test_non_select_is_rejected(sql):
    assert "Yalnız SELECT" in run_query(sql).error


def test_delete_hidden_in_with_is_rejected():
    # Türü SELECT görünür; bunu salt okunur bağlantı durdurur.
    result = run_query("WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d")
    assert "read-only" in result.error
    assert run_query("SELECT COUNT(*) FROM orders").rows == [(99441,)]


def test_multiple_statements_are_rejected():
    assert "yalnız bir sorgu" in run_query("SELECT 1; DELETE FROM orders").error


@pytest.mark.parametrize("sql", ["", "   ", "-- yorum"])
def test_empty_query(sql):
    assert run_query(sql).error == "Sorgu boş."


def test_files_cannot_be_read():
    path = ROOT / "requirements.txt"
    assert "Permission Error" in run_query(f"SELECT * FROM read_text('{path}')").error


def test_files_cannot_be_written(tmp_path):
    target = tmp_path / "x.csv"
    assert run_query(f"COPY orders TO '{target}'").error
    assert not target.exists()


@pytest.mark.parametrize("sql", [
    "SELECT * FROM raw.orders",
    'SELECT * FROM "RAW"."orders"',
    "SELECT * FROM olist.raw.orders",
    "WITH a AS (SELECT * FROM raw.orders) SELECT * FROM a",
    "SELECT (SELECT COUNT(*) FROM raw.orders)",
])
def test_raw_schema_is_rejected(sql):
    assert "raw şeması kapalı" in run_query(sql).error


@pytest.mark.parametrize("sql", [
    "SELECT * FROM query('SELECT * FROM raw.orders')",
    "SELECT * FROM query_table('raw.orders')",
])
def test_raw_schema_cannot_be_hidden_in_text(sql):
    assert "kullanılamaz" in run_query(sql).error


def test_raw_as_a_plain_name_is_allowed():
    assert run_query("WITH raw AS (SELECT 1 AS x) SELECT raw.x FROM raw").rows == [(1,)]


def test_row_limit():
    result = run_query("SELECT * FROM range(6)", max_rows=5)
    assert len(result.rows) == 5
    assert result.truncated is True

    exact = run_query("SELECT * FROM range(5)", max_rows=5)
    assert len(exact.rows) == 5
    assert exact.truncated is False


def test_timeout():
    start = time.monotonic()
    result = run_query(
        "SELECT SUM(a.range * b.range) FROM range(10000000) a, range(1000000) b", timeout=0.5
    )
    assert "süre sınırını aştı" in result.error
    assert time.monotonic() - start < 5


def test_error_keeps_duckdb_hint():
    assert "order_status" in run_query("SELECT order_statu FROM orders").error
    assert "syntax error" in run_query("SELEC 1").error


def test_missing_database(tmp_path):
    assert "build_db.py" in run_query("SELECT 1", db_path=tmp_path / "yok.duckdb").error
