"""Reconstruct a fictional support shift from event metadata, without message bodies."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

QUERY = (Path(__file__).resolve().parents[1] / "sql" / "unanswered.sql").read_text(encoding="utf-8")


def utc(clock):
    return int(datetime.fromisoformat("2026-05-04T" + clock + "+00:00").timestamp())


# The source assigns increasing event IDs within a ticket, including tied timestamps.
EVENTS = [
    ("T-41", 1, utc("08:40"), "customer"),
    ("T-41", 2, utc("08:41"), "automatic"),
    ("T-41", 3, utc("09:51"), "internal"),
    ("T-41", 4, utc("09:55"), "customer"),
    ("T-42", 1, utc("08:45"), "customer"),
    ("T-42", 2, utc("09:00"), "public_reply"),
    ("T-42", 3, utc("09:00"), "customer"),
    ("T-43", 1, utc("09:15"), "customer"),
    ("T-43", 2, utc("10:01"), "public_reply"),
    ("T-44", 1, utc("09:20"), "customer"),
    ("T-44", 2, utc("09:20"), "public_reply"),
    ("T-45", 1, utc("09:42"), "customer"),
]


def load_events(db, events):
    db.execute("""
        CREATE TABLE events(
            ticket TEXT NOT NULL,
            event_id INTEGER NOT NULL,
            occurred_at INTEGER NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('customer','public_reply','internal','automatic')),
            PRIMARY KEY(ticket, event_id)
        )
    """)
    db.executemany("INSERT INTO events VALUES (?, ?, ?, ?)", events)


def review(events, as_of):
    with closing(sqlite3.connect(":memory:")) as db:
        load_events(db, events)
        db.commit()
        db.execute("PRAGMA query_only = ON")
        return db.execute(QUERY, {"as_of": as_of, "target": 3600, "warning": 900}).fetchall()


if __name__ == "__main__":
    print("Ticket | Messages | Waiting since (UTC) | Minutes left | Status")
    for ticket, count, since, left, state in review(EVENTS, utc("10:00")):
        clock = datetime.fromtimestamp(since, timezone.utc).strftime("%H:%M")
        print(f"{ticket:6} | {count:8} | {clock:19} | {left / 60:12g} | {state}")
