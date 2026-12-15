-- Fixed roster. Timestamps are UTC seconds. Keep inactive seats in the denominator.
WITH completed AS (
    SELECT seat, occurred
    FROM events
    WHERE action = 'completed'
      AND occurred >= :start AND occurred < :start + 1209600
)
SELECT roster.id, roster.team,
       COUNT(CASE WHEN completed.occurred < :start + 604800 THEN 1 END) AS week1,
       COUNT(CASE WHEN completed.occurred >= :start + 604800 THEN 1 END) AS week2
FROM roster LEFT JOIN completed ON completed.seat = roster.id
GROUP BY roster.id, roster.team
ORDER BY roster.team, roster.id;
