"""Terminalden soru sormak için: .venv/bin/python -m agent "Toplam ciro ne kadar?" """
import sys

from dotenv import load_dotenv

from agent.agent import ask, create_client


def main() -> None:
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('Kullanım: .venv/bin/python -m agent "sorun"')

    load_dotenv()
    try:
        answer = ask(question, create_client())
    except RuntimeError as exc:  # anahtar veya veritabanı eksik
        sys.exit(str(exc))

    print(answer.error or answer.text)
    print("\n--- Çalışan SQL ---")
    worked = [query for query in answer.queries if not query.result.error]
    if not worked:
        print("(yok: bu cevap veritabanından bir sonuca dayanmıyor)")
    for query in worked:
        print(query.sql.strip(), end="\n\n")
    failed = len(answer.queries) - len(worked)
    print(
        f"[{answer.seconds:.1f} sn, {answer.input_tokens} girdi + {answer.output_tokens} çıktı "
        f"token, düzeltilen hatalı sorgu: {failed}]"
    )
    if answer.error:
        sys.exit(1)


if __name__ == "__main__":
    main()
