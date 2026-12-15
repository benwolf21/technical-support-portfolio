import itertools
import sqlite3
import unittest

from queue_review import review, utc
from promises import EXAMPLE, followups


class PromiseTests(unittest.TestCase):
    def test_answered_customer_still_needs_an_update(self):
        events, promises, links = EXAMPLE
        self.assertNotIn("T-41", [r[0] for r in review(events, utc("10:14"))])
        for when, expected in [
            ("09:59", []), ("10:00", [("T-41", 5, utc("10:15"), None, "pending")]),
            ("10:15", [("T-41", 5, utc("10:15"), None, "due_now")]),
            ("10:16", [("T-41", 5, utc("10:15"), None, "overdue")]),
            ("10:17", [("T-41", 5, utc("10:15"), utc("10:17"), "late")]),
        ]:
            self.assertEqual(followups(events, promises, links, utc(when)), expected)

    def test_only_an_explicit_later_public_update_counts(self):
        # The timestamps can tie. Source order settles the tie.
        events = [("A", i, 10, kind) for i, kind in enumerate(
            ["public_reply", "public_reply", "automatic", "customer", "internal", "public_reply"])]
        promise = [("A", 1, 20)]
        for i in range(6):
            result = followups(events, promise, [("A", 1, i)], 21)
            self.assertEqual(result[0][-1], "on_time" if i == 5 else "overdue")

    def test_equal_ticket_local_ids_do_not_cross_and_new_promises_stay_open(self):
        events = [(ticket, i, i, "public_reply") for ticket in "AB" for i in range(1, 5)]
        promises = [("A", 1, 2), ("B", 1, 2), ("A", 2, 8)]
        links = [("A", 1, 4), ("A", 1, 2)]
        self.assertEqual(followups(reversed(events), promises, links, 7), [
            ("B", 1, 2, None, "overdue"), ("A", 2, 8, None, "pending"),
            ("A", 1, 2, 2, "on_time")])

    def test_all_link_and_event_combinations_against_an_independent_clock(self):
        events, promises, links, expected = [], [], [], {}
        options = list(itertools.product(["internal","public_reply","automatic","customer"], [False,True]))
        for n, history in enumerate(itertools.product(options, repeat=3)):
            ticket = str(n)
            events.append((ticket, 1, 1, "public_reply"))
            promises.append((ticket, 1, 3))
            first = None
            for tick, (kind, linked) in enumerate(history, 2):
                events.append((ticket, tick, tick, kind))
                if linked:
                    links.append((ticket, 1, tick))
                    if first is None and kind == "public_reply":
                        first = tick
            expected[ticket] = (first, "overdue" if first is None else "late" if first > 3 else "on_time")
        rows = followups(reversed(events), promises, reversed(links), 5)
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({r[0]: r[3:] for r in rows}, expected)

    def test_orphan_links_and_invalid_promises_are_rejected(self):
        events = [("A", 1, 10, "public_reply"), ("A", 2, 12, "internal")]
        for promises, links in [
            ([("A", 1, 9)], []), ([("A", 2, 13)], []), ([("A", 3, 13)], []),
            ([("A", 1, 20)], [("A", 1, 9)]), ([], [("A", 1, 2)]),
        ]:
            with self.assertRaises((ValueError, sqlite3.IntegrityError)):
                followups(events, promises, links, 20)
