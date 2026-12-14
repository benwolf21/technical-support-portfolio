-- One row per source ticket. The approved directory is an independent snapshot.
-- Keep both joins separate so two lookups cannot multiply the same ticket.
WITH approved AS (
  SELECT account, COUNT(*) AS n, MIN(contact) AS contact
  FROM directory
  WHERE TRIM(account) <> ''
  GROUP BY account
), incoming AS (
  SELECT account, COUNT(*) AS n, MIN(contact) AS contact
  FROM staged_contacts
  WHERE TRIM(account) <> ''
  GROUP BY account
)
SELECT t.ticket, COALESCE(i.n, 0) AS export_rows,
       CASE
         WHEN TRIM(t.account) = '' THEN 'missing_account'
         WHEN a.n IS NULL OR a.n <> 1 OR TRIM(a.contact) = '' THEN 'check_directory'
         WHEN i.n IS NULL THEN 'missing'
         WHEN i.n > 1 THEN 'multiple'
         WHEN TRIM(i.contact) = '' THEN 'missing_contact'
         WHEN i.contact <> a.contact THEN 'wrong_recipient'
         ELSE 'matched'
       END AS finding
FROM tickets t
LEFT JOIN approved a ON a.account = t.account
LEFT JOIN incoming i ON i.account = t.account
ORDER BY t.ticket;
