import io
import unittest
from pathlib import Path

from scorecard import summarize

HEADER = Path(__file__).with_name("observations.csv").read_text().strip() + "\n"


class ScorecardTests(unittest.TestCase):
    def test_repeat_attempts_and_failed_handoffs(self):
        rows = HEADER + (
            'A,app,change,12,0,0,0,yes,"private, note"\n'
            'A,app,change,18,0,0,1,yes,\n'
            'B,app,change,1,1,0,0,no,\n'
            'A,paper,change,,0,1,0,no,\n'
        )
        app, paper = summarize(io.StringIO(rows))
        self.assertIn("participants 2 | independent 1/3 (33%) | 1 failed | prompts 1", app)
        self.assertIn("median 15 s (n=2)", app)
        self.assertNotIn("private", app)
        self.assertIn("independent 0/1", paper)
        self.assertIn("duplicates 1", paper)
        self.assertIn("unavailable", paper)

    def test_invalid_rows_do_not_produce_partial_reports(self):
        for row in ["A,app,y,10,0,0,0,yes,", "A,app,x,NaN,0,0,0,yes,", "A,paper,x,,0,0,0,yes,",
                    "A,app,x,31,0,1,0,yes,", "A,app,x,20,0,0,-1,no,",
                    "A,app,x,10,0,0,0,yes,extra,column", ",app,x,15,0,0,0,yes,"]:
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "line 3"):
                summarize(io.StringIO(HEADER + "A,app,x,10,0,0,0,yes,\n" + row))

    def test_no_results_for_empty_or_incompatible_sheets(self):
        for sheet in ["", HEADER, "name,time\n"]:
            with self.assertRaises(ValueError):
                summarize(io.StringIO(sheet))
