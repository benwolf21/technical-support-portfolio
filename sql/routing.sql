-- Bind ? to an internal order ID. Do not include customer details.
SELECT o.id, d.slug AS section, t.status AS ticket,
       COUNT(ti.item_id) AS lines, SUM(i.qty) AS pieces,
       o.status AS order_state, o.total_cents - o.paid_cents AS balance_cents
FROM orders AS o
LEFT JOIN tasks AS t ON t.order_id = o.id
LEFT JOIN departments AS d ON d.id = t.department_id
LEFT JOIN task_items AS ti ON ti.task_id = t.id
LEFT JOIN order_items AS i ON i.id = ti.item_id AND i.order_id = o.id
WHERE o.id = ?
GROUP BY o.id, t.id, d.slug
ORDER BY d.slug;
