-- Wiersze bez CustomerID zostają: generate_surrogate_key zamienia NULL na stałą, więc powstaje jeden
-- klient "unknown" na kraj. Bez niego INNER JOIN w fct_invoices gubiłby sprzedaż bez identyfikatora.
WITH customer_cte AS (
	SELECT DISTINCT
	    {{ dbt_utils.generate_surrogate_key(['CustomerID', 'Country']) }} as customer_id,
	    Country AS country
	FROM {{ source('retail', 'raw_invoices') }}
)
SELECT
    t.*,
	cm.iso
FROM customer_cte t
LEFT JOIN {{ ref('country') }} cm ON t.country = cm.nicename