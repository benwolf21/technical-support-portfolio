-- One row per source ticket. The approved directory is an independent snapshot.
-- Keep both joins separate so two lookups cannot multiply the same ticket.
-- SQLite TRIM defaults to ASCII space. Include whitespace recognized by
-- Python str.strip() for blank checks only. The joins still compare exact IDs.
WITH blanks(chars) AS (
  SELECT char(9,10,11,12,13,28,29,30,31,32,133,160,5760,
              8192,8193,8194,8195,8196,8197,8198,8199,8200,8201,8202,
              8232,8233,8239,8287,12288)
), approved AS (
  SELECT account, COUNT(*) AS n, MIN(contact) AS contact
  FROM directory
  WHERE TRIM(account, (SELECT chars FROM blanks)) <> ''
  GROUP BY account
), incoming AS (
  SELECT account, COUNT(*) AS n, MIN(contact) AS contact
  FROM staged_contacts
  WHERE TRIM(account, (SELECT chars FROM blanks)) <> ''
  GROUP BY account
)
SELECT t.ticket, COALESCE(i.n, 0) AS export_rows,
       CASE
         WHEN TRIM(t.account, b.chars) = '' THEN 'missing_account'
         WHEN a.n IS NULL OR a.n <> 1 OR TRIM(a.contact, b.chars) = '' THEN 'check_directory'
         WHEN i.n IS NULL THEN 'missing'
         WHEN i.n > 1 THEN 'multiple'
         WHEN TRIM(i.contact, b.chars) = '' THEN 'missing_contact'
         WHEN i.contact <> a.contact THEN 'wrong_recipient'
         ELSE 'matched'
       END AS finding
FROM tickets t CROSS JOIN blanks b
LEFT JOIN approved a ON a.account = t.account
LEFT JOIN incoming i ON i.account = t.account
ORDER BY t.ticket;
