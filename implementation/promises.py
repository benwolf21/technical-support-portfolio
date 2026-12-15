"""Fictional shift handoff. Only ticket codes, event types and UTC times are used."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from queue_review import EVENTS, load_events, utc

QUERY = (Path(__file__).resolve().parents[1] / "sql/promises.sql").read_text(encoding="utf-8")
EXAMPLE = (
    EVENTS + [
        ("T-41", 5, utc("10:00"), "public_reply"),
        ("T-41", 6, utc("10:08"), "internal"),
        ("T-41", 7, utc("10:17"), "public_reply"),
    ],
    [("T-41", 5, utc("10:15"))],
    [("T-41", 5, 7)],
)


def followups(events, promises, links, as_of):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys = ON")
        load_events(db, events)
        db.executescript("""
            CREATE TABLE promises(
                ticket TEXT NOT NULL, reply_id INTEGER NOT NULL, due_at INTEGER NOT NULL,
                PRIMARY KEY(ticket, reply_id),
                FOREIGN KEY(ticket, reply_id) REFERENCES events(ticket, event_id)
            );
            CREATE TABLE update_links(
                ticket TEXT NOT NULL, reply_id INTEGER NOT NULL, update_id INTEGER NOT NULL,
                PRIMARY KEY(ticket, reply_id, update_id),
                FOREIGN KEY(ticket, reply_id) REFERENCES promises(ticket, reply_id),
                FOREIGN KEY(ticket, update_id) REFERENCES events(ticket, event_id)
            );
        """)
        db.executemany("INSERT INTO promises VALUES (?, ?, ?)", promises)
        db.executemany("INSERT INTO update_links VALUES (?, ?, ?)", links)
        db.commit()
        db.execute("PRAGMA query_only = ON")
        invalid = db.execute("""
            SELECT 1 FROM promises p JOIN events e
              ON e.ticket = p.ticket AND e.event_id = p.reply_id
            WHERE e.kind <> 'public_reply' OR typeof(p.due_at) <> 'integer'
               OR p.due_at < e.occurred_at LIMIT 1
        """).fetchone()
        if invalid:
            raise ValueError("A promise requires a public reply and a valid deadline.")
        return db.execute(QUERY, {"as_of": as_of}).fetchall()


if __name__ == "__main__":
    def clock(value):
        return datetime.fromtimestamp(value, timezone.utc).strftime("%H:%M") if value is not None else "—"

    print("At UTC | Ticket | Due   | Update | Status")
    for when in ["10:00", "10:15", "10:16", "10:17"]:
        for ticket, _, due, update, status in followups(*EXAMPLE, utc(when)):
            print(f"{when}  | {ticket:6} | {clock(due)} | {clock(update):6} | {status}")
