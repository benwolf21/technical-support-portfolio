-- Bind a UTC snapshot time, reply target and warning window, all in seconds.
-- A public reply closes the preceding group of customer messages.
WITH visible AS (
    SELECT ticket, event_id, occurred_at, kind,
           ROW_NUMBER() OVER (
               PARTITION BY ticket ORDER BY occurred_at, event_id
           ) AS position
    FROM events
    WHERE occurred_at <= :as_of
), history AS (
    SELECT *, MAX(CASE WHEN kind = 'public_reply' THEN position ELSE 0 END)
                  OVER (PARTITION BY ticket) AS last_reply
    FROM visible
), waiting AS (
    SELECT ticket, MIN(occurred_at) AS waiting_since, COUNT(*) AS messages
    FROM history
    WHERE kind = 'customer' AND position > last_reply
    GROUP BY ticket
), deadlines AS (
    SELECT *, waiting_since + :target - :as_of AS remaining
    FROM waiting
)
SELECT ticket, messages, waiting_since, remaining,
       CASE WHEN remaining < 0 THEN 'overdue'
            WHEN remaining = 0 THEN 'due_now'
            WHEN remaining <= :warning THEN 'due_soon'
            ELSE 'waiting' END AS state
FROM deadlines
ORDER BY remaining, ticket;
