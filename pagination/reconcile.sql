-- Compare the delivered IDs to the open queue at export start.
-- A join against the live queue would incorrectly flag the closed ticket.
WITH expected AS (
  SELECT ticket FROM frozen WHERE snapshot = :snapshot
), counts AS (
  SELECT ticket, count(*) AS copies FROM delivered GROUP BY ticket
), ids AS (
  SELECT ticket FROM expected UNION SELECT ticket FROM counts
)
SELECT ticket, CASE
  WHEN expected.ticket IS NULL THEN 'unexpected'
  WHEN counts.ticket IS NULL THEN 'missing'
  ELSE 'duplicate' END AS finding, coalesce(copies, 0) AS copies
FROM ids LEFT JOIN expected USING(ticket) LEFT JOIN counts USING(ticket)
WHERE expected.ticket IS NULL OR counts.ticket IS NULL OR copies <> 1
ORDER BY ticket;
