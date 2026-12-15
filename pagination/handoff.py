"""Print a read-only CSV for the fictional handoff. No customer input."""
import csv
import sys
from contextlib import closing

from recovery import delivery_audit, destination
from replay import replay


def write_handoff(db, stream):
    # Read the summary and the route counts from the same SQLite snapshot.
    if db.in_transaction:
        raise ValueError("Finish pending work before exporting receipts")
    db.execute("BEGIN")
    with db:
        routes = {}
        for ticket, team, count in db.execute(
            "SELECT ticket, team, COUNT(*) FROM receipts GROUP BY ticket, team ORDER BY ticket, team"
        ):
            routes.setdefault(ticket, []).append(f"{team} ({count})")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["ticket", "finding", "copies", "expected_team", "expected_copies",
                         "unapproved_copies", "destinations"])
        for row in delivery_audit(db):
            writer.writerow([*row, " | ".join(routes.get(row[0], []))])


if __name__ == "__main__":
    trace, _ = replay(False)
    with closing(destination(trace)) as db:
        # Five receipts can hide two problems. Keep 43 missing and misroute a copy of 44.
        with db:
            db.execute("INSERT INTO receipts VALUES (44,'North')")
        write_handoff(db, sys.stdout)
