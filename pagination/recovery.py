"""Fictional receiving team. Run from the repository root with Python 3.9+."""
from contextlib import closing
from pathlib import Path
import sqlite3

from replay import replay

COMPARE = Path(__file__).with_name("receipts.sql").read_text(encoding="utf-8")


def destination(trace):
    """Seed the original file, independent cutoff roster and simulated receipts."""
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE cutoff(ticket INTEGER PRIMARY KEY, team TEXT NOT NULL);
        INSERT INTO cutoff VALUES (41,'South'),(42,'South'),(43,'South'),
                                  (44,'South'),(45,'South');
        CREATE TABLE current_state(ticket INTEGER PRIMARY KEY, open INTEGER, owner TEXT);
        INSERT INTO current_state SELECT ticket, ticket != 41, NULL FROM cutoff;
        CREATE TABLE original(ticket INTEGER NOT NULL);
        CREATE TABLE receipts(ticket INTEGER NOT NULL, team TEXT NOT NULL);
    """)
    with db:
        db.executemany("INSERT INTO original VALUES (?)",
                       ((ticket,) for page in trace for ticket in page["ids"]))
        db.execute("INSERT INTO receipts SELECT ticket, 'South' FROM original")
    return db


def delivery_audit(db):
    """Compare every receipt with the cutoff, including repeated wrong routes."""
    return db.execute(COMPARE).fetchall()


def discrepancies(db):
    return [row[:3] for row in delivery_audit(db) if row[1] != "received"]


def recover(db, ticket):
    """One authorized operator checks a single ticket. Nothing leaves SQLite."""
    # Exiting a connection context after a failed nested BEGIN would roll back
    # the caller's work. Enter the context only after acquiring our own write lock.
    if db.in_transaction:
        return "finish pending work"
    db.execute("BEGIN IMMEDIATE")
    with db:
        # The exercise has a known roster. An incomplete cutoff cannot prove delivery.
        roster = db.execute("SELECT ticket, team FROM cutoff ORDER BY ticket").fetchall()
        if roster != [(i, "South") for i in range(41, 46)]:
            return "hold for cutoff"
        if (ticket, "South") not in roster:
            return "hold for review"
        issues = discrepancies(db)
        if not issues:
            return "already received"
        if issues != [(ticket, "missing", 0)]:
            return "hold for review"
        state = db.execute("SELECT open, owner FROM current_state WHERE ticket=?",
                           (ticket,)).fetchone()
        if state != (1, None):
            return "check current assignment"
        db.execute("INSERT INTO receipts SELECT ticket, team FROM cutoff WHERE ticket=?",
                   (ticket,))
        if discrepancies(db):
            raise RuntimeError("Receipt verification failed. Changes rolled back.")
    return "restored"


if __name__ == "__main__":
    trace, _ = replay(False)
    with closing(destination(trace)) as db:
        print("Original export:", [row[0] for row in db.execute("SELECT ticket FROM original")])
        print("Before:", discrepancies(db))
        print("Request 43:", recover(db, 43))
        print("After:", discrepancies(db))
        print("Repeat attempt:", recover(db, 43))
        print("Confirmed receipts:", db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0])

    with closing(destination(trace)) as db:
        print("Pending assignment example")
        db.execute("UPDATE current_state SET owner='Ana' WHERE ticket=43")
        print("Before the agent saves:", recover(db, 43))
        db.commit()
        print("After the agent saves:", recover(db, 43))
        print("Current owner:", db.execute("SELECT owner FROM current_state WHERE ticket=43").fetchone()[0])
        print("Receipts remain:", db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0])
