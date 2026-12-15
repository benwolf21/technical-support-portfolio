"""Read-only review of fictional service tickets. No files, accounts or notifications."""
from contextlib import closing
from pathlib import Path
import sqlite3

QUERY = (Path(__file__).resolve().parents[1] / 'sql' / 'recipient-review.sql').read_text(encoding='utf-8')
TICKETS = [('A', '001'), ('B', '002'), ('C', '003')]
DIRECTORY = [('001', 'North'), ('002', 'East'), ('003', 'West')]


def review(staged, *, tickets=TICKETS, directory=DIRECTORY):
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript('''
            CREATE TABLE tickets(ticket TEXT PRIMARY KEY NOT NULL, account TEXT NOT NULL);
            CREATE TABLE directory(account TEXT NOT NULL, contact TEXT NOT NULL);
            CREATE TABLE staged_contacts(account TEXT NOT NULL, contact TEXT NOT NULL);
        ''')
        db.executemany('INSERT INTO tickets VALUES (?, ?)', tickets)
        db.executemany('INSERT INTO directory VALUES (?, ?)', directory)
        db.executemany('INSERT INTO staged_contacts VALUES (?, ?)', staged)
        db.commit()
        db.create_function('has_id', 1, lambda value: bool(value.strip()))
        db.execute('PRAGMA query_only = ON')
        rows = db.execute(QUERY).fetchall()
        export_count = db.execute("""
            SELECT COUNT(*) FROM tickets t JOIN staged_contacts s ON t.account = s.account
            WHERE has_id(t.account)
        """).fetchone()[0]
        if len(rows) != len(tickets) or sum(row[1] for row in rows) != export_count:
            raise ValueError('Reconciliation totals disagree. Hold the batch.')
        return rows


def decision(rows):
    if not rows or any(reason != 'matched' for _, _, reason in rows):
        return 'HOLD'
    return 'TEST IMPORT ONLY'


if __name__ == '__main__':
    examples = [
        ('Duplicate', [('001', 'North'), ('002', 'East'), ('002', 'West')]),
        ('Swap', [('001', 'North'), ('003', 'East'), ('002', 'West')]),
        ('Corrected', DIRECTORY),
    ]
    for label, source in examples:
        results = review(source)
        print(f'{label} | {len(results)} tickets | {sum(n for _, n, _ in results)} export rows | {decision(results)}')
        for ticket, count, reason in results:
            if reason != 'matched':
                print(f'  {ticket} | {count} | {reason}')
