-- Bind ? to a known open order. Compare against the CURRENT active catalog.
-- Each line may legitimately belong to several stations.
WITH target AS (
  SELECT id FROM orders WHERE id = ? AND status = 'open'
), items AS (
  SELECT i.id, i.product_id FROM order_items i JOIN target o ON o.id = i.order_id
), expected AS (
  SELECT i.id AS item_id, d.slug AS section
  FROM items i
  JOIN product_departments pd ON pd.product_id = i.product_id
  JOIN departments d ON d.id = pd.department_id AND d.active = 1
), actual AS (
  SELECT ti.item_id, d.slug AS section
  FROM target o
  JOIN tasks t ON t.order_id = o.id AND t.status <> 'canceled'
  JOIN departments d ON d.id = t.department_id
  JOIN task_items ti ON ti.task_id = t.id
), missing AS (
  SELECT * FROM expected EXCEPT SELECT * FROM actual
), unexpected AS (
  SELECT * FROM actual EXCEPT SELECT * FROM expected
)
SELECT 'missing' AS finding, item_id, section FROM missing
UNION ALL
SELECT 'unexpected', item_id, section FROM unexpected
UNION ALL
SELECT 'unmapped', i.id, NULL FROM items i
WHERE NOT EXISTS (SELECT 1 FROM expected e WHERE e.item_id = i.id)
ORDER BY item_id, finding, section;
