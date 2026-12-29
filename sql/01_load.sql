-- Ham tablolar: CSV'ler olduğu gibi yüklenir, temizlik 02_clean.sql'de yapılır.
-- Posta kodları VARCHAR (metin): sayı olursa baştaki sıfır kaybolur (01037 -> 1037).
CREATE SCHEMA IF NOT EXISTS raw;

CREATE OR REPLACE TABLE raw.customers AS
SELECT * FROM read_csv('data/archive/olist_customers_dataset.csv', header = true,
    types = {'customer_zip_code_prefix': 'VARCHAR'});

CREATE OR REPLACE TABLE raw.geolocation AS
SELECT * FROM read_csv('data/archive/olist_geolocation_dataset.csv', header = true,
    types = {'geolocation_zip_code_prefix': 'VARCHAR'});

CREATE OR REPLACE TABLE raw.orders AS
SELECT * FROM read_csv('data/archive/olist_orders_dataset.csv', header = true);

-- Para sütunları DECIMAL: DOUBLE'daki küçük yuvarlama hataları oluşmaz.
CREATE OR REPLACE TABLE raw.order_items AS
SELECT * FROM read_csv('data/archive/olist_order_items_dataset.csv', header = true,
    types = {'price': 'DECIMAL(10,2)', 'freight_value': 'DECIMAL(10,2)'});

CREATE OR REPLACE TABLE raw.order_payments AS
SELECT * FROM read_csv('data/archive/olist_order_payments_dataset.csv', header = true,
    types = {'payment_value': 'DECIMAL(10,2)'});

-- Yorum metinlerinin içinde satır sonu ve tırnak var; bu yüzden kurallar açıkça yazıldı.
CREATE OR REPLACE TABLE raw.order_reviews AS
SELECT * FROM read_csv('data/archive/olist_order_reviews_dataset.csv', header = true,
    delim = ',', quote = '"', escape = '"');

CREATE OR REPLACE TABLE raw.products AS
SELECT * FROM read_csv('data/archive/olist_products_dataset.csv', header = true);

CREATE OR REPLACE TABLE raw.sellers AS
SELECT * FROM read_csv('data/archive/olist_sellers_dataset.csv', header = true,
    types = {'seller_zip_code_prefix': 'VARCHAR'});

CREATE OR REPLACE TABLE raw.category_translation AS
SELECT * FROM read_csv('data/archive/product_category_name_translation.csv', header = true);
