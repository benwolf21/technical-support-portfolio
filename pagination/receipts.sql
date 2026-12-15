-- Keep every ticket, including clean deliveries and unexpected IDs.
-- Count each receipt against the approved route before classifying duplicates.
WITH ids AS (
  SELECT ticket FROM cutoff UNION SELECT ticket FROM receipts
), counts AS (
  SELECT ids.ticket, c.team AS expected_team,
         COUNT(r.ticket) AS copies,
         SUM(CASE WHEN r.team = c.team THEN 1 ELSE 0 END) AS expected_copies
  FROM ids
  LEFT JOIN cutoff c ON c.ticket = ids.ticket
  LEFT JOIN receipts r ON r.ticket = ids.ticket
  GROUP BY ids.ticket, c.team
)
SELECT ticket,
       CASE WHEN expected_team IS NULL THEN 'unexpected'
            WHEN copies = 0 THEN 'missing'
            WHEN copies > 1 AND expected_copies < copies THEN 'duplicate and wrong team'
            WHEN copies > 1 THEN 'duplicate'
            WHEN expected_copies = 0 THEN 'wrong team'
            ELSE 'received' END AS finding,
       copies, expected_team, expected_copies,
       copies - expected_copies AS unapproved_copies
FROM counts ORDER BY ticket;
