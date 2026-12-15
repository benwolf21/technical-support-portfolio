import itertools
import sqlite3
import unittest

from queue_review import EVENTS, review, utc


class QueueReviewTests(unittest.TestCase):
    def test_shift_handoff_ignores_import_order_and_future_activity(self):
        expected = [
            ("T-41", 2, utc("08:40"), -1200, "overdue"),
            ("T-42", 1, utc("09:00"), 0, "due_now"),
            ("T-43", 1, utc("09:15"), 900, "due_soon"),
            ("T-45", 1, utc("09:42"), 2520, "waiting"),
        ]
        self.assertEqual(review(reversed(EVENTS), utc("10:00")), expected)
        later = review(EVENTS, utc("10:01"))
        self.assertEqual([row[0] for row in later], ["T-41", "T-42", "T-45"])

    def test_each_second_at_the_warning_and_deadline_boundaries(self):
        now = utc("10:00")
        for left, state in [(-1, "overdue"), (0, "due_now"), (1, "due_soon"),
                            (900, "due_soon"), (901, "waiting"), (3600, "waiting")]:
            since = now - 3600 + left
            rows = review([("A", 1, since, "customer")], now)
            self.assertEqual(rows, [("A", 1, since, left, state)])
        self.assertEqual(review([("A", 1, now + 1, "customer")], now), [])

    def test_all_four_event_histories_against_an_independent_replay(self):
        kinds = ("customer", "automatic", "internal", "public_reply")
        events, expected = [], []
        for number, history in enumerate(itertools.product(kinds, repeat=4)):
            ticket = f"T-{number:03}"
            pending = []
            for index, kind in enumerate(history):
                # Two events per timestamp. The event ID decides which happened first.
                timestamp = utc("08:00") + index // 2
                events.append((ticket, index, timestamp, kind))
                if kind == "public_reply":
                    pending.clear()
                elif kind == "customer":
                    pending.append(timestamp)
            if pending:
                expected.append((ticket, len(pending), pending[0]))
        rows = review(reversed(events), utc("10:00"))
        self.assertEqual([row[:3] for row in rows], sorted(expected, key=lambda row: (row[2], row[0])))

    def test_inconsistent_event_keys_or_types_stop_the_review(self):
        for rows in [[EVENTS[0], EVENTS[0]], [("A", 1, utc("10:00"), "unknown")]]:
            with self.assertRaises(sqlite3.IntegrityError):
                review(rows, utc("10:00"))
