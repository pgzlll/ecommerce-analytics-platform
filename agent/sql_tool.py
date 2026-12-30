"""Agent'ın SQL çalıştırdığı araç: yalnız okur, satır ve süre sınırı vardır."""
import json
import threading
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "olist.duckdb"
MAX_ROWS = 200
TIMEOUT_SECONDS = 10.0

# Dosya/internet erişimi kapalı; ayarlar kilitli olduğu için sorguyla geri açılamaz.
CONFIG = {
    "enable_external_access": "false",
    "lock_configuration": "true",
    "memory_limit": "1GB",
}


@dataclass
class QueryResult:
    """Sorgu sonucu. error doluysa sorgu çalışmamıştır."""

    columns: list[str] = field(default_factory=list)
    rows: list[tuple] = field(default_factory=list)
    truncated: bool = False  # True: satır sınırı aşıldı, rows listenin tamamı değil
    error: str | None = None


def run_query(
    sql: str,
    max_rows: int = MAX_ROWS,
    timeout: float = TIMEOUT_SECONDS,
    db_path: Path = DB_PATH,
) -> QueryResult:
    """Tek bir SELECT çalıştırır. SQL hatasında exception atmaz, error alanını doldurur."""
    if not Path(db_path).exists():
        return QueryResult(error="Veritabanı bulunamadı. Önce scripts/build_db.py çalıştırılmalı.")

    try:
        with duckdb.connect(str(db_path), read_only=True, config=CONFIG) as con:
            problem = _check(con, sql)
            if problem:
                return QueryResult(error=problem)

            # Süre dolunca zamanlayıcı, çalışan sorguyu durdurur.
            timer = threading.Timer(timeout, con.interrupt)
            timer.start()
            try:
                cursor = con.execute(sql)
                columns = [column[0] for column in cursor.description]
                rows = cursor.fetchmany(max_rows + 1)  # 1 fazlası: devamı var mı?
            finally:
                timer.cancel()
                timer.join()  # bağlantı kapanırken zamanlayıcı çalışıyor olmasın
    except duckdb.InterruptException:
        return QueryResult(
            error=f"Sorgu {timeout:g} saniyelik süre sınırını aştı ve durduruldu. "
            "Filtre ekle veya sorguyu sadeleştir."
        )
    except duckdb.Error as exc:
        # DuckDB mesajı aynen kalır: "Did you mean ...?" ipuçları düzeltmeye yarar.
        return QueryResult(error=f"SQL hatası: {exc}")

    return QueryResult(columns, rows[:max_rows], truncated=len(rows) > max_rows)


def _check(con: duckdb.DuckDBPyConnection, sql: str) -> str | None:
    """Sorguyu çalıştırmadan inceler; izin yoksa nedenini, varsa None döndürür."""
    statements = con.extract_statements(sql)
    if not statements:
        return "Sorgu boş."
    if len(statements) > 1:
        return "Tek seferde yalnız bir sorgu çalıştırılabilir."
    if statements[0].type != duckdb.StatementType.SELECT:
        return "Yalnız SELECT sorgusu çalıştırılabilir; veri değiştirilemez."

    # DuckDB sorguyu ağaç yapısına çevirir; tablo adlarına metin aramadan bakarız.
    tree = json.loads(con.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0])
    if tree.get("error"):
        return f"Sorgu incelenemedi: {tree.get('error_message')}"

    for node in _walk(tree):
        if str(node.get("schema_name")).lower() == "raw":
            table = node.get("table_name")
            return f"raw şeması kapalı (ham veri). Temiz tabloları kullan (raw.{table} yerine main şeması)."
        # Bu ikisi tablo adını metin içinde gizleyip üstteki kontrolü atlatabilir.
        if node.get("function_name") in ("query", "query_table"):
            return "query() ve query_table() kullanılamaz; tabloyu doğrudan FROM içine yaz."
    return None


def _walk(node):
    """Ağaçtaki bütün sözlükleri (dict) sırayla verir."""
    if isinstance(node, dict):
        yield node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            yield from _walk(child)
