"""Verify the fictional handoff against independent receipt counts."""
import csv
from io import StringIO
from itertools import product
from pathlib import Path
import unittest

from handoff import write_handoff
from recovery import destination, discrepancies, recover


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.db = destination([{"ids": [41, 42, 44, 45]}])
        self.addCleanup(self.db.close)

    def report(self):
        stream = StringIO()
        write_handoff(self.db, stream)
        return list(csv.DictReader(StringIO(stream.getvalue())))

    def test_same_count_can_hide_two_problems(self):
        self.db.executescript("INSERT INTO receipts VALUES (44,'North');")
        rows = self.report()
        with Path(__file__).with_name("example-handoff.csv").open(encoding="utf-8", newline="") as sample:
            self.assertEqual(rows, list(csv.DictReader(sample)))
        self.assertEqual(sum(int(r["copies"]) for r in rows), 5)
        self.assertEqual(rows[2]["finding"], "missing")
        self.assertEqual(rows[3]["finding"], "duplicate and wrong team")
        self.assertEqual(rows[3]["destinations"], "North (1) | South (1)")
        self.assertEqual(recover(self.db, 43), "hold for review")
        self.assertEqual(self.report(), rows)

    def test_every_route_sequence_up_to_four_receipts(self):
        for size in range(5):
            for route in product(("South", "North", "West"), repeat=size):
                with self.subTest(route=route):
                    with self.db:
                        self.db.execute("DELETE FROM receipts WHERE ticket=43")
                        self.db.executemany("INSERT INTO receipts VALUES (43,?)", [(t,) for t in route])
                    row = self.report()[2]
                    self.assertEqual(row["expected_copies"], str(route.count("South")))
                    self.assertEqual(row["unapproved_copies"], str(size-route.count("South")))
                    self.assertEqual("duplicate" in row["finding"], size > 1)
                    self.assertEqual("wrong team" in row["finding"], any(t != "South" for t in route))
                    self.assertEqual(not discrepancies(self.db), route == ("South",))
                    self.assertEqual(row["destinations"], " | ".join(
                        f"{team} ({route.count(team)})" for team in sorted(set(route))))

    def test_unknown_ticket_and_pending_edit(self):
        self.db.execute("INSERT INTO receipts VALUES (99,'North, desk')")
        with self.assertRaisesRegex(ValueError, "pending"):
            self.report()
        self.assertTrue(self.db.in_transaction)
        self.db.commit()
        row = self.report()[-1]
        self.assertEqual(row["finding"], "unexpected")
        self.assertEqual(row["expected_team"], "")
        self.assertEqual(row["unapproved_copies"], "1")
        self.assertEqual(row["destinations"], "North, desk (1)")
