-- weekly is the per-seat result of weekly.sql. Always show the denominator.
WITH activity AS (
    SELECT team, week1, week2, week1 > 0 AS prior, week2 > 0 AS current
    FROM weekly
)
SELECT team, COUNT(*) AS seats, SUM(week1) AS volume1, SUM(week2) AS volume2,
       SUM(prior) AS active1, SUM(current) AS active2,
       SUM(prior AND current) AS retained,
       SUM(NOT prior AND current) AS newly_active,
       SUM(prior AND NOT current) AS lapsed
FROM activity
GROUP BY team ORDER BY team;
