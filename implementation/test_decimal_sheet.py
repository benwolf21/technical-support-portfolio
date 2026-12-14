"""Exercise the public command against fictional spreadsheet exports."""
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).parent
SHEET = (HERE / 'decimal-example.csv').read_text(encoding='utf-8')


class DecimalSheetTests(unittest.TestCase):
    def run_sheet(self, text, *flags):
        with tempfile.TemporaryDirectory() as directory:
            sheet = Path(directory) / 'input.csv'
            sheet.write_bytes(text.replace('\n', '\r\n').encode('utf-8-sig'))
            result = subprocess.run(
                [sys.executable, '-B', str(HERE / 'scorecard.py'), *flags, str(sheet)],
                capture_output=True, encoding='utf-8', timeout=10)
            self.assertNotIn('Traceback', result.stderr)
            return result

    def test_same_report_in_both_formats_and_both_languages(self):
        standard = io.StringIO()
        writer = csv.writer(standard, lineterminator='\n')
        for row in csv.reader(io.StringIO(SHEET), delimiter=';'):
            row[3] = row[3].replace(',', '.')
            writer.writerow(row)
        for flags in [[], ['--fr']]:
            with self.subTest(flags=flags):
                expected = self.run_sheet(standard.getvalue(), *flags)
                actual = self.run_sheet(SHEET, '--decimal-comma', *flags)
                self.assertEqual(actual.returncode, 0, actual.stderr)
                self.assertEqual(actual.stdout, expected.stdout)
                self.assertIn('-5,5 s' if flags else '-5.5 s', actual.stdout)
                self.assertIn('Suspendre' if flags else 'Pause', actual.stdout)
                self.assertNotIn('Relu', actual.stdout)
                self.assertNotIn('P01', actual.stdout)

    def test_mixed_numbers_are_rejected_without_echoing_notes(self):
        for value in ['1.234,5', '12.5', '1,2,3', '1_000', 'NaN', '24,']:
            with self.subTest(value=value):
                text = SHEET.replace('24,5', value).replace('Relu', 'PRIVATE')
                result = self.run_sheet(text, '--fr', '--decimal-comma')
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, '')
                self.assertIn('ligne 3', result.stderr)
                self.assertNotIn('PRIVATE', result.stderr)

    def test_report_language_does_not_select_input_format(self):
        result = self.run_sheet(SHEET, '--fr')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('--decimal-comma', result.stderr)
