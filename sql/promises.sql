-- One row per visible promise. Only a specifically linked, later public update
-- can fulfill it. The first qualifying reply determines timeliness.
WITH visible AS (
    SELECT p.ticket, p.reply_id, p.due_at, start.occurred_at AS promised_at
    FROM promises p JOIN events start
      ON start.ticket = p.ticket AND start.event_id = p.reply_id
    WHERE start.occurred_at <= :as_of
), outcomes AS (
    SELECT p.ticket, p.reply_id, p.due_at, MIN(e.occurred_at) AS updated_at
    FROM visible p
    LEFT JOIN update_links l ON l.ticket = p.ticket AND l.reply_id = p.reply_id
    LEFT JOIN events e ON e.ticket = l.ticket AND e.event_id = l.update_id
      AND e.kind = 'public_reply' AND e.occurred_at <= :as_of
      AND (e.occurred_at, e.event_id) > (p.promised_at, p.reply_id)
    GROUP BY p.ticket, p.reply_id, p.due_at
)
SELECT ticket, reply_id, due_at, updated_at,
       CASE WHEN updated_at <= due_at THEN 'on_time'
            WHEN updated_at IS NOT NULL THEN 'late'
            WHEN due_at < :as_of THEN 'overdue'
            WHEN due_at = :as_of THEN 'due_now'
            ELSE 'pending' END AS status
FROM outcomes
ORDER BY updated_at IS NOT NULL, due_at, ticket, reply_id;
