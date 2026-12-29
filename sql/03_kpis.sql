-- Tüm KPI'lar yalnızca teslim edilmiş siparişleri sayar. Ciro = ürün fiyatı, kargo hariç.

-- KPI 1: Aylık ciro (BRL). 2016 ve 2018-09 sonrası eksik veri olduğu için dışarıda.
SELECT
    strftime(o.order_purchase_timestamp, '%Y-%m') AS ay,
    COUNT(DISTINCT o.order_id)                    AS siparis,
    SUM(i.price)                                  AS ciro
FROM orders o
JOIN order_items i USING (order_id)
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp <  '2018-09-01'
GROUP BY ay
ORDER BY ay;

-- KPI 2: Ortalama sepet tutarı (AOV) = toplam ciro / sipariş sayısı.
SELECT
    SUM(i.price)                                          AS toplam_ciro,
    COUNT(DISTINCT o.order_id)                            AS siparis,
    ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2)   AS ortalama_sepet
FROM orders o
JOIN order_items i USING (order_id)
WHERE o.order_status = 'delivered';

-- KPI 3: Zamanında teslimat oranı. Teslim tarihi eksik siparişler (is_late NULL) sayılmaz.
SELECT
    COUNT(*)                                             AS olculen_siparis,
    COUNT(*) FILTER (WHERE NOT is_late)                  AS zamaninda,
    ROUND(100.0 * COUNT(*) FILTER (WHERE NOT is_late) / COUNT(*), 2) AS zamaninda_yuzde
FROM orders
WHERE is_late IS NOT NULL;

-- KPI 4: Ortalama yorum puanı (1-5), teslimat durumuna göre.
SELECT
    CASE WHEN o.is_late THEN 'geç' ELSE 'zamanında' END  AS teslimat,
    COUNT(*)                                             AS yorum,
    ROUND(AVG(r.review_score), 2)                        AS ortalama_puan
FROM orders o
JOIN order_reviews r USING (order_id)
WHERE o.is_late IS NOT NULL
GROUP BY teslimat
ORDER BY ortalama_puan DESC;

-- KPI 5: Tekrar satın alan müşteri oranı. Kişi = customer_unique_id.
WITH musteri AS (
    SELECT c.customer_unique_id, COUNT(*) AS siparis
    FROM orders o
    JOIN customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT
    COUNT(*)                                             AS musteri,
    COUNT(*) FILTER (WHERE siparis >= 2)                 AS tekrar_alan,
    ROUND(100.0 * COUNT(*) FILTER (WHERE siparis >= 2) / COUNT(*), 2) AS tekrar_yuzde
FROM musteri;
