import unittest
from contextlib import closing
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler

from replay import SQL, api, database, replay


class ExportTests(unittest.TestCase):
    def test_success_can_hide_a_gap(self):
        trace, findings = replay(False)
        self.assertEqual([p["status"] for p in trace], [200]*3)
        self.assertEqual([p["ids"] for p in trace], [[41, 42], [44, 45], []])
        self.assertEqual(findings, [(43, "missing", 0)])

    def test_insert_ahead_of_offset_repeats_the_last_row(self):
        self.assertEqual(replay(False, "insert")[1], [(42, "duplicate", 2)])

    def test_snapshot_preserves_the_first_read(self):
        for change in ("close", "insert", "none"):
            for size in range(1, 8):
                with self.subTest(change=change, size=size):
                    trace, findings = replay(True, change, size)
                    self.assertEqual([i for p in trace for i in p["ids"]], list(range(41, 46)))
                    self.assertEqual(findings, [])
                    self.assertLess(len(trace[-1]["ids"]), size)

    def test_equal_counts_can_hide_multiple_errors(self):
        with closing(database()) as db:
            db.execute("INSERT INTO delivered VALUES (41),(41),(42),(43),(99)")
            self.assertEqual(db.execute(SQL, {"snapshot": 1}).fetchall(),
                             [(41, "duplicate", 2), (44, "missing", 0),
                              (45, "missing", 0), (99, "unexpected", 1)])

    def test_bad_requests_never_fall_back_to_live_data(self):
        opener = build_opener(ProxyHandler({}))
        with closing(database()) as db, api(db) as root:
            for query in ("limit=2", "offset=0", "offset=-1&limit=1", "offset=0&limit=0",
                          "offset=0&limit=101", "offset=0&limit=1&snapshot=2",
                          "offset=0&limit=2&snapshot=", "offset=0&offset=1&limit=2"):
                with self.subTest(query=query), self.assertRaises(HTTPError) as error:
                    opener.open(root + "/tickets?" + query, timeout=3)
                self.assertEqual(error.exception.code, 400)
                error.exception.close()
