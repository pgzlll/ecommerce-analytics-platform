-- Temiz tablolar (main şeması). raw şemasındaki ham veri değişmeden kalır.

CREATE OR REPLACE TABLE customers AS SELECT * FROM raw.customers;
CREATE OR REPLACE TABLE sellers AS SELECT * FROM raw.sellers;
CREATE OR REPLACE TABLE order_items AS SELECT * FROM raw.order_items;

-- is_late: müşteriye teslim günü, tahmini günden sonra mı?
-- Tahmini tarih hep 00:00 olduğu için saat değil gün karşılaştırılır.
-- Teslim edilmemiş veya teslim tarihi eksik siparişte NULL (bilinmiyor) kalır.
CREATE OR REPLACE TABLE orders AS
SELECT *,
    CASE WHEN order_status = 'delivered'
         THEN order_delivered_customer_date::DATE > order_estimated_delivery_date::DATE
    END AS is_late
FROM raw.orders;

-- 'not_defined' tipli 3 ödeme 0 tutarlı, çıkarılır. 0 taksit geçersiz, NULL yapılır.
CREATE OR REPLACE TABLE order_payments AS
SELECT * REPLACE (NULLIF(payment_installments, 0) AS payment_installments)
FROM raw.order_payments
WHERE payment_type <> 'not_defined';

-- Bazı siparişlerin birden çok yorumu var: sipariş başına en son yanıtlanan kalır.
CREATE OR REPLACE TABLE order_reviews AS
SELECT * FROM raw.order_reviews
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY review_answer_timestamp DESC, review_creation_date DESC, review_id
) = 1;

-- İngilizce kategori eklenir, sütun adlarındaki 'lenght' yazım hatası düzeltilir,
-- 0 gram ağırlık NULL yapılır. Çevirisi olmayan kategori orijinal adıyla kalır.
CREATE OR REPLACE TABLE products AS
SELECT
    p.product_id,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    p.product_category_name      AS category_pt,
    p.product_name_lenght        AS product_name_length,
    p.product_description_lenght AS product_description_length,
    p.product_photos_qty,
    NULLIF(p.product_weight_g, 0) AS product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm
FROM raw.products p
LEFT JOIN raw.category_translation t USING (product_category_name);

-- 1 milyon satır yerine posta kodu başına tek konum. Brezilya dışı noktalar atılır.
-- Medyan (ortadaki değer) hatalı uç noktalardan az etkilenir.
CREATE OR REPLACE TABLE geolocation AS
SELECT
    geolocation_zip_code_prefix     AS zip_code_prefix,
    MEDIAN(geolocation_lat)         AS lat,
    MEDIAN(geolocation_lng)         AS lng,
    MODE(strip_accents(geolocation_city) ORDER BY geolocation_city) AS city,
    MODE(geolocation_state ORDER BY geolocation_state)              AS state
FROM raw.geolocation
WHERE geolocation_lat BETWEEN -34 AND 5.5
  AND geolocation_lng BETWEEN -74 AND -34
GROUP BY geolocation_zip_code_prefix;
