"""5 KPI'ı agent'a sorar, bulduğu sayıları sql/03_kpis.sql sonucuyla karşılaştırır.

Gerçek API çağrısı yapar. Çalıştırma: .venv/bin/python scripts/check_agent_kpis.py
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import duckdb
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # script, proje kökündeki agent paketini bulabilsin

from agent.agent import Answer, ask, create_client  # noqa: E402
from agent.sql_tool import run_query  # noqa: E402

# Soru ve karşılaştırılacak KPI sütunu (sıra sql/03_kpis.sql ile aynı).
QUESTIONS = [
    ("Aylık ciromuz nasıl değişti?", "ciro"),
    ("Ortalama sepet tutarımız ne kadar?", "ortalama_sepet"),
    ("Siparişlerin yüzde kaçı zamanında teslim edildi?", "zamaninda_yuzde"),
    ("Zamanında ve geç teslim edilen siparişlerin ortalama yorum puanı kaç?", "ortalama_puan"),
    ("Müşterilerimizin yüzde kaçı birden fazla sipariş verdi?", "tekrar_yuzde"),
]


def two_decimals(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def numbers_in_results(answer: Answer) -> set[Decimal]:
    """Agent'ın başarılı sorgularından dönen bütün sayılar."""
    return {
        two_decimals(value)
        for query in answer.queries
        for row in query.result.rows
        for value in row
        if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
    }


def numbers_in_text(text: str) -> set[Decimal]:
    """Metindeki sayılar; hem 1.234,56 hem 1,234.56 yazımını tanır."""
    found = set()
    for token in re.findall(r"\d+(?:[.,]\d+)*", text):
        head, separator, tail = token.rpartition(max(".,", key=token.rfind))
        if separator and len(tail) != 3:  # son ayırıcı ondalık ayırıcıdır
            token = re.sub(r"[.,]", "", head) + "." + tail
        else:
            token = re.sub(r"[.,]", "", token)
        found.add(two_decimals(token))
    return found


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = create_client()
    kpis = duckdb.extract_statements((ROOT / "sql" / "03_kpis.sql").read_text(encoding="utf-8"))

    # Aynı anda 2 soru: beklemeyi kısaltır, dakikalık kullanım sınırına takılmaz.
    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(lambda item: ask(item[0], client), QUESTIONS))

    passed = 0
    checks = zip(QUESTIONS, kpis, answers, strict=True)
    for number, ((question, column), kpi, answer) in enumerate(checks, 1):
        reference = run_query(kpi.query)
        index = reference.columns.index(column)
        expected = {two_decimals(row[index]) for row in reference.rows}

        missing = expected - numbers_in_results(answer)
        # Uzun listede (KPI 1) cevap metni özet olabilir; tablo SQL sonucunda durur.
        if len(expected) <= 2:
            missing |= expected - numbers_in_text(answer.text)
        ok = not answer.error and not missing
        passed += ok

        print(f"\n{'DOĞRU' if ok else 'HATA' if answer.error else 'YANLIŞ'}  KPI {number}: {question}")
        print(answer.error or answer.text)
        if missing and not answer.error:
            print("Bulunamayan değerler:", ", ".join(map(str, sorted(missing))))
        for query in answer.queries:
            print(f"SQL: {query.sql.strip()}")
            if query.result.error:
                print(f"  hata: {query.result.error}")
        print(f"[{answer.seconds:.1f} sn, {answer.input_tokens}+{answer.output_tokens} token]")

    print(f"\nSonuç: {passed}/{len(QUESTIONS)} doğru")
    sys.exit(passed != len(QUESTIONS))


if __name__ == "__main__":
    main()
