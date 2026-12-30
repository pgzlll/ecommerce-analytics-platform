# E-ticaret Analiz Agent'ı

Amaç: yöneticilerin satış verisine doğal dille soru sorup, SQL çalıştırılarak bulunmuş ve
kontrol edilebilir cevaplar alması (AI Engineer portföy projesi, Olist verisi).

## Yol haritası
Sırayla ilerle; kullanıcı istemeden sonraki aşamaya geçme. Aşama bitince kutuyu işaretle.
- [x] **1. Veri temeli:** DuckDB, temizlik, 5 KPI.
- [x] **2. SQL aracı:** agent'ın sorgu çalıştıracağı fonksiyon. Salt okunur bağlantı, yalnız `SELECT`, satır ve süre sınırı, anlaşılır hata mesajı.
  Bitti: yazma/silme denemeleri reddediliyor, testler geçiyor.
- [x] **3. Agent:** soru → tablo şemasına bak → SQL yaz → çalıştır → hata varsa düzelt → cevapla. Cevapta kullanılan SQL de gösterilir; veri yetmiyorsa tahmin etmez, söyler.
  Bitti: 5 KPI sorusunu `sql/03_kpis.sql` ile aynı sonuçla cevaplıyor.
- [ ] **4. Değerlendirme (eval):** doğru cevabı bilinen 20-30 soru (kolay, zor, cevaplanamaz). Doğruluk, süre ve maliyet ölçülür.
  Bitti: tek komutla rapor üretiyor; agent değişiklikleri bu skorla karşılaştırılıyor.
- [ ] **5. Arayüz:** soru kutusu, cevap, tablo/grafik, çalışan SQL ve KPI özeti.
  Bitti: teknik olmayan biri tarayıcıdan soru sorup cevap alabiliyor.
- [ ] **6. Yayın ve sunum:** README (mimari, eval sonuçları, ekran görüntüsü), kurulum adımları, isteğe bağlı canlı demo.
  Bitti: başka biri README ile projeyi kurup çalıştırabiliyor.

Seçildi: LLM = Google Gemini 3.5 Flash-Lite, ücretsiz katman (`agent/agent.py` içindeki `MODEL`). 3.8 Flash ücretsizde günde 20 istekle sınırlı olduğu için bırakıldı. Dakikalık sınır da var: aynı anda en fazla 2-3 soru sor.
Henüz seçilmedi, ilgili aşamada kullanıcıya sor: arayüz aracı (5), yayın yeri (6).
API anahtarları yalnız `.env` dosyasında durur (`GEMINI_API_KEY=...`), commit edilmez.

## Kullanıcıyla çalışma
- Türkçe ve kısa yaz; kullanıcı junior seviyede, teknik terimleri açıkla.
- Sormadan hiçbir şey silme (`.venv_old` dahil). `notebooks/` içindeki kullanıcı değişikliklerini koru.
- CSV'lerin tamamını ekrana basma; sütunlar ve birkaç satır yeterli.

## Komutlar (proje kökünden)
- Kurulum: `.venv/bin/python -m pip install -r requirements.txt`
- Veritabanını kur: `.venv/bin/python scripts/build_db.py`
- KPI'ları çalıştır: `.venv/bin/python scripts/run_kpis.py`
- Agent'a soru sor: `.venv/bin/python -m agent "Toplam ciro ne kadar?"` (`.env` gerekir)
- Agent'ı 5 KPI ile karşılaştır: `.venv/bin/python scripts/check_agent_kpis.py` (gerçek API çağrısı yapar)
- Testler: `.venv/bin/python -m pytest` (önce veritabanı kurulmuş olmalı; API anahtarı gerekmez)

## Yapı
- `data/archive/`: ham CSV'ler, değiştirme (git'te yok)
- `data/olist.duckdb`: üretilen veritabanı (git'te yok)
- `sql/01_load.sql` → `raw` şeması; `sql/02_clean.sql` → temiz tablolar (`main`); `sql/03_kpis.sql`
- `agent/sql_tool.py`: `run_query(sql)`, agent'ın veritabanına tek erişim yolu (yalnız `SELECT`, 200 satır, 10 sn, `raw` kapalı)
- `agent/agent.py`: `ask(question, client)`, agent döngüsü ve modele verilen talimatlar; `agent/__main__.py`: terminal komutu
- `tests/`: pytest testleri

## Veri kuralları
- Analizde temiz tabloları kullan, `raw.*` değil.
- Ciro = `SUM(price)`, yalnız `order_status = 'delivered'`, kargo hariç.
- Kişi = `customer_unique_id`; `customer_id` her siparişte değişir.
- `order_items` ile `order_payments`'ı doğrudan birleştirme: satırlar çoğalır, toplam şişer. Önce sipariş bazında topla.
- `orders.is_late` gün bazındadır; NULL = teslim edilmemiş veya tarihi eksik.
- Aylık trendde 2017-01 ile 2018-08 arasını kullan; öncesi ve sonrası eksik.
- Posta kodları metindir (baştaki sıfır korunur).
- `olist_order_reviews_dbeaver.csv`, orijinal yorum dosyasının aynısıdır (kaçış karakteri `\`); yüklenmez.
