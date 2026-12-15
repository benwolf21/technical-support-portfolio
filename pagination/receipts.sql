-- Compare who received each ticket with the approved team at the cutoff.
-- Include unexpected IDs and count duplicate receipts even for the same team.
WITH received AS (
  SELECT ticket, COUNT(*) AS copies, MIN(team) AS team
  FROM receipts GROUP BY ticket
), ids AS (
  SELECT ticket FROM cutoff UNION SELECT ticket FROM received
)
SELECT ticket,
       CASE WHEN cutoff.ticket IS NULL THEN 'unexpected'
            WHEN received.ticket IS NULL THEN 'missing'
            WHEN received.copies > 1 THEN 'duplicate'
            ELSE 'wrong team' END AS finding,
       COALESCE(received.copies, 0) AS copies
FROM ids LEFT JOIN cutoff USING(ticket) LEFT JOIN received USING(ticket)
WHERE cutoff.ticket IS NULL OR received.ticket IS NULL
   OR received.copies <> 1 OR received.team <> cutoff.team
ORDER BY ticket;
