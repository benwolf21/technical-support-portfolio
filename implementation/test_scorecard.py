import io
import unittest
from pathlib import Path

from scorecard import summarize

HEADER = Path(__file__).with_name("observations.csv").read_text().strip() + "\n"


class ScorecardTests(unittest.TestCase):
    def test_accent_encoding_cannot_turn_one_person_into_a_comparison_group(self):
        rows = HEADER + "".join(
            f"{code},{method},révision,{seconds},0,0,0,yes,\n"
            for code in ("É01", "E\u030101")
            for method, seconds in (("app", 12), ("paper", 30))
        )
        app, paper, timing, review = summarize(io.StringIO(rows), review=True)
        for line in (app, paper):
            self.assertIn("participants 1 | independent 2/2", line)
        self.assertIn("1/1 | too few people to compare", timing)
        self.assertIn("Both methods 1/1", review)

    def test_task_accents_can_be_entered_as_combining_marks(self):
        rows = HEADER + (
            "A,app,RÉVISION,12,0,0,0,yes,\n"
            "A,paper,re\u0301vision,30,0,0,0,yes,\n"
        )
        report = summarize(io.StringIO(rows), review=True, french=True)
        self.assertIn("Deux méthodes 1/1", report[-1])
        with self.assertRaisesRegex(ValueError, "distinct tasks"):
            summarize(io.StringIO(rows.replace("re\u0301vision", "revision")))

    def test_distinct_codes_keep_case_accents_width_and_leading_zeros(self):
        rows = HEADER + "".join(
            f"{code},app,x,12,0,0,0,yes,\n"
            for code in ("É01", "é01", "E01", "Ｅ01", "01", "1")
        )
        self.assertIn("participants 6", summarize(io.StringIO(rows))[0])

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

    def test_equal_group_sizes_can_hide_missing_participants(self):
        rows = HEADER + (
            "guest-one,app,x,20,0,0,0,yes,private\n"
            "guest-two,paper,x,24,0,0,0,yes,private\n"
        )
        report = " ".join(summarize(io.StringIO(rows), review=True))
        self.assertIn("Both methods 0/2", report)
        self.assertIn("Complete the missing trials", report)
        self.assertNotIn("guest", report)
        self.assertNotIn("private", report)

    def test_french_example_prioritizes_the_missing_item_over_speed(self):
        with Path(__file__).with_name("example.csv").open() as source:
            report = " ".join(summarize(source, review=True, french=True))
        self.assertIn("21,5 s", report)
        self.assertIn("Deux méthodes 3/3", report)
        self.assertIn("Suspendre", report)
        self.assertNotIn("P02", report)
        self.assertNotIn("Revised", report)

    def test_repeat_attempts_do_not_hide_a_failure_or_missing_method(self):
        rows = HEADER + "T1,app,x,,0,0,0,no,\nT1,app,x,22,0,0,0,yes,\n"
        report = summarize(io.StringIO(rows), review=True)[-1]
        self.assertIn("Both methods 0/1", report)
        self.assertIn("Pause", report)
        self.assertIn("Complete the missing trials", report)

    def test_coaching_and_review_remain_separate(self):
        base = HEADER + "A,paper,x,12,0,0,0,yes,\n"
        for prompts, advice in [(0, "shift lead"), (1, "Coach")]:
            rows = base + f"A,app,x,8,0,0,{prompts},yes,\n"
            result = summarize(io.StringIO(rows), review=True)[-1]
            self.assertIn(advice, result)

    def test_french_validation_never_echoes_free_text(self):
        rows = HEADER + "A,app,x,bad,0,0,0,yes,sensitive\n"
        with self.assertRaisesRegex(ValueError, "ligne 2") as caught:
            summarize(io.StringIO(rows), french=True)
        self.assertNotIn("sensitive", str(caught.exception))

    def test_repeats_can_reverse_the_apparent_speed_advantage(self):
        with Path(__file__).with_name("repeat-example.csv").open() as source:
            app, paper, paired, advice = summarize(source, review=True)
        self.assertIn("median 6 s", app)
        self.assertIn("median 15 s", paper)
        self.assertIn("3/3", paired)
        self.assertIn("+3 s", paired)
        self.assertIn("shift lead", advice)

    def test_assisted_and_failed_attempts_do_not_form_independent_pairs(self):
        with Path(__file__).with_name("example.csv").open() as source:
            report = summarize(source, review=True)
        self.assertIn("1/3", report[-2])
        self.assertIn("too few", report[-2])
        self.assertIn("Both methods 3/3", report[-1])
        self.assertIn("Pause", report[-1])

    def test_unequal_attempt_counts_use_each_person_once(self):
        rows = [
            "guest1,app,x,12,0,0,0,yes,private",
            "guest1,app,x,16,0,0,0,yes,",
            "guest1,paper,x,20,0,0,0,yes,",
            "guest2,app,x,20,0,0,0,yes,",
            "guest2,paper,x,21,0,0,0,yes,",
            "guest2,app,x,1,0,0,1,yes,",
            "guest2,app,x,2,1,0,0,no,",
            "guest3,paper,x,100,0,0,0,yes,",
        ]
        for order in [rows, rows[::-1]]:
            result = summarize(io.StringIO(HEADER + "\n".join(order)), review=True, french=True)
            self.assertIn("2/3", result[-2])
            self.assertIn("-3,5 s", result[-2])
            self.assertIn("Suspendre", result[-1])
            self.assertNotIn("guest", str(result))
            self.assertNotIn("private", str(result))

    def test_no_comparison_with_only_one_method(self):
        report = summarize(io.StringIO(HEADER + "A,app,x,15,0,0,0,yes,\n"), review=True)
        self.assertIn("0/1", report[-2])
        self.assertIn("too few", report[-2])


class ReportPrecisionTests(unittest.TestCase):
    def test_opposite_tenths_cancel_in_both_languages(self):
        rows = ['A,paper,x,10.1,0,0,0,yes,', 'A,app,x,10.2,0,0,0,yes,',
                'B,paper,x,10.3,0,0,0,yes,', 'B,app,x,10.2,0,0,0,yes,']
        source = HEADER + '\n'.join(rows)
        for comma in (False, True):
            text = source.replace(',', ';').replace('.', ',') if comma else source
            for french in (False, True):
                with self.subTest(comma=comma, french=french):
                    report = summarize(io.StringIO(text), review=True, french=french, decimal_comma=comma)
                    self.assertTrue(report[-2].endswith(') 0 s'), report[-2])
                    self.assertIn('10,2 s' if french else '10.2 s', report[1])

    def test_no_perfect_score_with_one_failure_or_zero_with_one_success(self):
        good = 'A,app,x,12,0,0,0,yes,\n'
        bad = 'B,app,x,,1,0,0,no,\n'
        for french in (False, True):
            for n in (200, 2001):
                for count in (1, n - 1):
                    text = HEADER + good * count + bad * (n - count)
                    report = summarize(io.StringIO(text), review=True, french=french)
                    self.assertIn(f'{count}/{n}', report[0])
                    self.assertIn('(<1%)' if count == 1 else '(>99%)', report[0])
                    self.assertIn('Suspendre' if french else 'Pause', report[-1])

    def test_unambiguous_seconds_and_counts_only(self):
        for fields in ['1_000,0', '1e3,0', '22,1_0', '01.0,+1', '-1e-500,0']:
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, 'line 2'):
                summarize(io.StringIO(HEADER + f'A,app,x,{fields},0,0,no,private'))

    def test_even_median_preserves_small_time_difference(self):
        rows = 'A,app,x,12.000001,0,0,0,yes,\nB,app,x,12.000002,0,0,0,yes,'
        self.assertIn('median 12.0000015 s', summarize(io.StringIO(HEADER + rows))[0])
