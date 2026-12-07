                  dim_product
                  (product_id, name, category, cost, price)
                       |
dim_date ---- fact_sales ---- dim_city
(date_key,    (order_id, date_key, city_id, product_id,   (city_id, city)
 date, month,  source, status, qty, unit_price,
 weekday...)   discount, line_total)
                       |
                 fact_payments
                 (payment_ref, order_id, date_key, method, amount)

Also kept for the audit trail:  rejects,  unmatched_payments