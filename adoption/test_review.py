from itertools import product
import sqlite3
import unittest

from review import ROSTER, START, WEEK, example, review


class AdoptionTests(unittest.TestCase):
    def test_volume_growth_can_mask_lost_participation(self):
        members, teams = review(ROSTER, reversed(list(example())))
        self.assertEqual(len(members), 8)
        self.assertEqual(teams, [
            dict(team="North", seats=4, volume1=8, volume2=10, active1=4, active2=1,
                 retained=1, newly_active=0, lapsed=3),
            dict(team="South", seats=4, volume1=4, volume2=8, active1=2, active2=4,
                 retained=2, newly_active=2, lapsed=0)
        ])

    def test_all_two_week_patterns_for_four_seats(self):
        for pattern in product((0, 1, 2, 3), repeat=4):
            events = [(str(i), f"N{i // 2 + 1}", "completed", START + WEEK * (i % 2))
                      for i in range(8) if pattern[i // 2] & (1 << (i % 2))]
            _, (north,) = review(ROSTER[:4], events)
            self.assertEqual(north["retained"], pattern.count(3))
            self.assertEqual(north["newly_active"], pattern.count(2))
            self.assertEqual(north["lapsed"], pattern.count(1))
            self.assertEqual(north["active1"], pattern.count(1) + pattern.count(3))
            self.assertEqual(north["active2"], pattern.count(2) + pattern.count(3))
            self.assertEqual(north["seats"], 4)

    def test_week_boundaries_and_redelivery(self):
        offsets = [-1, 0, WEEK-1, WEEK, WEEK*2-1, WEEK*2]
        events = [(str(i), "N1", "completed", START + t) for i, t in enumerate(offsets)]
        members, _ = review(ROSTER, events * 2)
        self.assertEqual(members[0], dict(id="N1", team="North", week1=2, week2=2))

    def test_ambiguous_or_unknown_seats_stop_the_review(self):
        valid = ("a", "N1", "completed", START)
        for events in ([valid, ("a", "N2", "completed", START)],
                       [("b", "N5", "completed", START)],
                       [("c", "N1", "complete", START)]):
            with self.assertRaises(sqlite3.IntegrityError):
                review(ROSTER, events)
        with self.assertRaises(sqlite3.IntegrityError):
            review(ROSTER * 2, [])
