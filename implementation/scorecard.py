"""Summarize a supervised handoff exercise without printing participant details."""
import csv
import math
import statistics
import sys
from pathlib import Path

FIELDS = ("participant_code,method,task,seconds_to_correct_routing,missing_items,"
          "duplicates,help_requests,pass,anonymous_notes").split(",")


def summarize(stream):
    table = csv.DictReader(stream, strict=True)
    if table.fieldnames != FIELDS:
        raise ValueError("Use the column headings from observations.csv")
    groups = {}
    tasks = set()
    for row in table:
        try:
            if None in row or None in row.values():
                raise ValueError
            person = row["participant_code"].strip()
            method = row["method"].strip().lower()
            passed = row["pass"].strip().lower()
            if not person or not row["task"].strip() or method not in ("app", "paper"):
                raise ValueError
            if passed not in ("yes", "no"):
                raise ValueError
            missed, duplicates, help_count = (int(row[k]) for k in
                                              ("missing_items", "duplicates", "help_requests"))
            if min(missed, duplicates, help_count) < 0:
                raise ValueError
            ok = passed == "yes"
            if ok and (missed or duplicates):
                raise ValueError
            raw = row["seconds_to_correct_routing"].strip()
            seconds = float(raw) if raw else None
            if (seconds is None and ok) or (seconds is not None and
                                            (seconds < 0 or not math.isfinite(seconds))):
                raise ValueError
        except ValueError:
            raise ValueError(f"Check line {table.line_num} against the recording rules") from None
        tasks.add(row["task"].strip().casefold())
        if len(tasks) > 1:
            raise ValueError(f"Use separate sheets for distinct tasks (line {table.line_num})")
        groups.setdefault(method, []).append((person, ok, help_count, missed, duplicates, seconds))

    if not groups:
        raise ValueError("No attempts recorded")
    results = []
    for method, attempts in sorted(groups.items()):
        people, passed, help_counts, missed, duplicates, _ = zip(*attempts)
        successful = [a[5] for a in attempts if a[1]]
        independent = sum(ok and help_n == 0 for ok, help_n in zip(passed, help_counts))
        median = f"{statistics.median(successful):g} s" if successful else "unavailable"
        n = len(attempts)
        results.append(
            f"{method} | participants {len(set(people))} | independent {independent}/{n} "
            f"({independent / n:.0%}) | {n - sum(passed)} failed | prompts {sum(help_counts)} | "
            f"{sum(missed)} missing | duplicates {sum(duplicates)} | "
            f"median {median} (n={len(successful)})"
        )
    return results


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 implementation/scorecard.py sheet.csv")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8-sig", newline="") as stream:
            print(*summarize(stream), sep="\n")
    except (csv.Error, ValueError, OSError) as error:
        sys.exit(str(error))
