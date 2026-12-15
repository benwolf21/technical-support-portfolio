"""Reproduce the fictional account review using only Python and SQLite."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

HERE = Path(__file__).parent
START = int(datetime(2026, 11, 2, tzinfo=timezone.utc).timestamp())
WEEK = 7 * 86400
ROSTER = [(team[0] + str(i), team) for team in ("North", "South") for i in range(1, 5)]


def example():
    """Generate fictional telemetry, including noise and a retried completion."""
    for seat, _ in ROSTER:
        yield (seat + "-login", seat, "login", START + WEEK)
    for week, counts in enumerate(((2, 2, 2, 2, 2, 2, 0, 0),
                                   (10, 0, 0, 0, 2, 2, 2, 2))):
        for (seat, _), count in zip(ROSTER, counts):
            for i in range(count):
                yield (f"{seat}-{week}-{i}", seat, "completed", START + WEEK * week + i * 3600)
    yield ("N1-1-0", "N1", "completed", START + WEEK)
    yield ("draft", "N2", "draft", START + WEEK + 1)
    yield ("next", "N3", "completed", START + 2 * WEEK)


def review(roster, events):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE roster(id TEXT NOT NULL PRIMARY KEY, team TEXT NOT NULL);
            CREATE TABLE events(
                event TEXT NOT NULL PRIMARY KEY, seat TEXT NOT NULL REFERENCES roster(id),
                action TEXT NOT NULL CHECK(action IN ('completed','draft','login')),
                occurred INTEGER NOT NULL CHECK(typeof(occurred)='integer')
            );
        """)
        db.executemany("INSERT INTO roster VALUES (?,?)", roster)
        # An exact replay is safe. Reusing an ID with a changed payload must fail.
        db.executemany("INSERT INTO events VALUES (?,?,?,?)", dict.fromkeys(map(tuple, events)))
        db.execute("CREATE TEMP TABLE weekly AS " + (HERE / "weekly.sql").read_text(),
                   {"start": START})
        members = db.execute("SELECT * FROM weekly ORDER BY team,id")
        teams = db.execute((HERE / "summary.sql").read_text())
        return list(map(dict, members)), list(map(dict, teams))


if __name__ == "__main__":
    members, teams = review(ROSTER, example())
    print(json.dumps(dict(members=members, teams=teams), indent=2))
