from itertools import product
import unittest

from recipient_review import DIRECTORY, TICKETS, decision, review


class RecipientReviewTests(unittest.TestCase):
    def test_every_assignment_in_the_interactive_case(self):
        approvals = 0
        for accounts in product(['001', '002', '003'], repeat=3):
            with self.subTest(accounts=accounts):
                staged = list(zip(accounts, ['North', 'East', 'West']))
                rows = review(staged)
                self.assertEqual(sum(n for _, n, _ in rows), 3)
                self.assertEqual(decision(rows) == 'TEST IMPORT ONLY', staged == DIRECTORY)
                approvals += decision(rows) == 'TEST IMPORT ONLY'
                self.assertEqual(rows, review(staged[::-1]))
        self.assertEqual(approvals, 1)

    def test_two_unique_matches_can_both_be_wrong(self):
        rows = review([('001', 'North'), ('002', 'West'), ('003', 'East')])
        self.assertEqual(rows, [('A', 1, 'matched'), ('B', 1, 'wrong_recipient'),
                                ('C', 1, 'wrong_recipient')])

    def test_multiple_tickets_can_share_an_account(self):
        rows = review(DIRECTORY, tickets=TICKETS + [('D', '001')])
        self.assertEqual(rows[-1], ('D', 1, 'matched'))
        self.assertEqual(decision(rows), 'TEST IMPORT ONLY')

    def test_duplicate_reference_does_not_inflate_export_count(self):
        for other in ['North', 'South']:
            rows = review(DIRECTORY, directory=DIRECTORY + [('001', other)])
            self.assertEqual(rows[0], ('A', 1, 'check_directory'))
            self.assertEqual(decision(rows), 'HOLD')

    def test_duplicate_incoming_rows_are_not_collapsed(self):
        self.assertEqual(review(DIRECTORY + [DIRECTORY[0]])[0], ('A', 2, 'multiple'))

    def test_no_implicit_matching_or_empty_approval(self):
        self.assertEqual(decision(review(DIRECTORY, tickets=[])), 'HOLD')
        self.assertEqual(review([('1', 'North')])[0], ('A', 0, 'missing'))
        self.assertEqual(review([('001', ' ')])[0], ('A', 1, 'missing_contact'))
        self.assertEqual(review(DIRECTORY, directory=[])[0], ('A', 1, 'check_directory'))
        self.assertEqual(review([('', 'North')], tickets=[('A', '')]), [('A', 0, 'missing_account')])

    def test_blank_identifiers_cannot_approve_each_other(self):
        for blank in ['\t', '\r\n', '\u00a0', ' \u202f\t', '\u3000']:
            with self.subTest(blank=repr(blank)):
                accounts = [(blank, 'North')]
                rows = review(accounts, tickets=[('A', blank)], directory=accounts)
                self.assertEqual(rows, [('A', 0, 'missing_account')])
                self.assertEqual(decision(rows), 'HOLD')

                contacts = [('001', blank)]
                rows = review(contacts, tickets=[('A', '001')], directory=contacts)
                self.assertEqual(rows, [('A', 1, 'check_directory')])
                self.assertEqual(decision(rows), 'HOLD')
                self.assertEqual(review(contacts)[0], ('A', 1, 'missing_contact'))

    def test_do_not_silently_rewrite_nonempty_ids(self):
        self.assertEqual(review([('001\t', 'North')])[0], ('A', 0, 'missing'))
        self.assertEqual(review([('001', '\u00a0North')])[0], ('A', 1, 'wrong_recipient'))
