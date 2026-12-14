-- Bind the first and last payment IDs in the period under review (inclusive).
-- One row per candidate. A later correction does not erase the original row.
SELECT p.id AS payment_id, p.order_id, p.amount_cents, p.method
FROM payments AS p
WHERE p.id BETWEEN ? AND ?
  AND p.amount_cents > 0
  AND p.note = 'Paid at the counter'
  AND p.method IN ('Cancel', 'Annuler', 'Cancelar', 'انصراف')
ORDER BY p.id;
