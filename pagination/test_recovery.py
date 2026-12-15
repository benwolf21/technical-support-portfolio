"""Check the destination independently of the HTTP response and export counts."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from recovery import destination, discrepancies, recover
from replay import replay


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace, _ = replay(False)

    def setUp(self):
        self.db = destination(self.trace)
        self.addCleanup(self.db.close)

    def receipts(self):
        return self.db.execute("SELECT * FROM receipts ORDER BY ticket, team").fetchall()

    def test_restore_once_and_keep_original_for_investigation(self):
        self.assertEqual(discrepancies(self.db), [(43, "missing", 0)])
        self.assertEqual(recover(self.db, 43), "restored")
        self.assertEqual(recover(self.db, 43), "already received")
        self.assertEqual(self.receipts(), [(n, "South") for n in range(41, 46)])
        self.assertEqual(self.db.execute("SELECT ticket FROM original ORDER BY ticket").fetchall(),
                         [(41,), (42,), (44,), (45,)])

    def test_late_receipt_prevents_duplicate(self):
        self.db.executescript("INSERT INTO receipts VALUES (43,'South');")
        before = self.receipts()
        self.assertEqual(recover(self.db, 43), "already received")
        self.assertEqual(self.receipts(), before)
        self.assertEqual(recover(self.db, 99), "hold for review")

    def test_changed_destination_blocks_repair(self):
        self.db.executescript("UPDATE cutoff SET team='North' WHERE ticket=43;")
        self.assertEqual(recover(self.db, 43), "hold for cutoff")
        self.assertEqual(len(self.receipts()), 4)

    def test_wrong_team_is_visible_despite_five_receipts(self):
        self.db.executescript("INSERT INTO receipts VALUES (43,'North');")
        self.assertEqual(discrepancies(self.db), [(43, "wrong team", 1)])
        self.assertEqual(recover(self.db, 43), "hold for review")
        self.assertEqual(len(self.receipts()), 5)

    def test_do_not_reassign_a_closed_owned_or_unknown_request(self):
        for change in ["UPDATE current_state SET open=0", "UPDATE current_state SET owner='Ana'",
                       "DELETE FROM current_state"]:
            with self.subTest(change=change):
                db = destination(self.trace)
                self.addCleanup(db.close)
                db.executescript(change + " WHERE ticket=43;")
                self.assertEqual(recover(db, 43), "check current assignment")
                self.assertEqual(db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 4)

    def test_unrelated_discrepancies_block_repair(self):
        for change in ["INSERT INTO receipts VALUES (41,'South')",
                       "INSERT INTO receipts VALUES (99,'South')",
                       "DELETE FROM receipts WHERE ticket=44"]:
            with self.subTest(change=change):
                db = destination(self.trace)
                self.addCleanup(db.close)
                db.executescript(change+";")
                self.assertEqual(recover(db, 43), "hold for review")
                self.assertEqual(db.execute("SELECT COUNT(*) FROM receipts WHERE ticket=43").fetchone()[0], 0)

    def test_wrong_request_or_incomplete_cutoff(self):
        self.assertEqual(recover(self.db, 42), "hold for review")
        self.db.executescript("DELETE FROM cutoff WHERE ticket=43;")
        self.assertEqual(recover(self.db, 43), "hold for cutoff")
        self.assertEqual(len(self.receipts()), 4)

    def test_pending_assignment_survives_until_the_agent_commits(self):
        before = self.receipts()
        self.db.execute("UPDATE current_state SET owner='Ana' WHERE ticket=43")
        for _ in range(2):
            self.assertEqual(recover(self.db, 43), "finish pending work")
            self.assertTrue(self.db.in_transaction)
            self.assertEqual(self.receipts(), before)
        self.db.commit()
        self.assertEqual(self.db.execute(
            "SELECT owner FROM current_state WHERE ticket=43").fetchone(), ("Ana",))
        self.assertEqual(recover(self.db, 43), "check current assignment")
        self.assertEqual(self.receipts(), before)

    def test_caller_can_still_cancel_its_pending_receipt(self):
        self.db.execute("INSERT INTO receipts VALUES (43,'South')")
        self.assertEqual(recover(self.db, 43), "finish pending work")
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()
        self.assertEqual(discrepancies(self.db), [(43, "missing", 0)])
        self.assertEqual(recover(self.db, 43), "restored")

    def test_second_connection_rechecks_committed_state_after_writer_releases_lock(self):
        # Use two real connections and a zero timeout, without sleeps or thread races.
        for action, commit, expected, count in [
            ("UPDATE current_state SET owner='Ana' WHERE ticket=43", True, "check current assignment", 4),
            ("UPDATE current_state SET owner='Ana' WHERE ticket=43", False, "restored", 5),
            ("INSERT INTO receipts VALUES (43,'South')", True, "already received", 5),
        ]:
            with self.subTest(action=action, commit=commit), TemporaryDirectory() as temp:
                path = Path(temp) / "training.sqlite"
                with closing(sqlite3.connect(path)) as agent, closing(sqlite3.connect(path, timeout=0)) as desk:
                    self.db.backup(agent)
                    agent.execute("BEGIN IMMEDIATE")
                    agent.execute(action)
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        recover(desk, 43)
                    self.assertFalse(desk.in_transaction)
                    self.assertTrue(agent.in_transaction)
                    if commit:
                        agent.commit()
                    else:
                        agent.rollback()
                    self.assertEqual(recover(desk, 43), expected)
                    self.assertEqual(desk.execute("SELECT COUNT(*) FROM receipts").fetchone(), (count,))
                    self.assertEqual(discrepancies(desk), [] if count == 5 else [(43, "missing", 0)])

    def test_failed_destination_check_rolls_back(self):
        before = self.receipts()
        self.db.executescript("""
            CREATE TRIGGER misroute AFTER INSERT ON receipts BEGIN
                UPDATE receipts SET team='North' WHERE ticket=NEW.ticket;
            END;
        """)
        with self.assertRaisesRegex(RuntimeError, "verification failed"):
            recover(self.db, 43)
        self.assertEqual(self.receipts(), before)
