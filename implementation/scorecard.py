"""Summarize a supervised handoff exercise without printing participant details."""
import argparse
from collections import namedtuple
import csv
import math
import re
import statistics
import sys
from pathlib import Path

Attempt = namedtuple("Attempt", "person passed prompts missed duplicates seconds")

FIELDS = ("participant_code,method,task,seconds_to_correct_routing,missing_items,"
          "duplicates,help_requests,pass,anonymous_notes").split(",")


def paired_timing(groups, french):
    """Weight participants equally, even if one person repeats a task."""
    times = {"app": {}, "paper": {}}
    people = set()
    for method, attempts in groups.items():
        for attempt in attempts:
            people.add(attempt.person)
            if attempt.passed and not attempt.prompts:
                times[method].setdefault(attempt.person, []).append(attempt.seconds)

    app, paper = times["app"], times["paper"]
    paired = app.keys() & paper.keys()
    count = f"{len(paired)}/{len(people)}"
    label = "Réussite sans aide avec les deux méthodes" if french else "Independent success on both methods"
    if len(paired) < 2:
        reason = "trop peu de personnes pour comparer" if french else "too few people to compare"
        return f"{label} {count} | {reason}"

    differences = [statistics.median(app[p]) - statistics.median(paper[p]) for p in paired]
    delta = f"{statistics.median(differences):+g}"
    if french:
        return f"{label} {count} | écart médian (application − papier) {delta.replace('.', ',')} s"
    return f"{label} {count} | median difference (app − paper) {delta} s"


def review_note(groups, french):
    codes = {method: {attempt.person for attempt in attempts}
             for method, attempts in groups.items()}
    app, paper = codes.get("app", set()), codes.get("paper", set())
    paired = len(app & paper)
    total = len(app | paper)
    label = "Deux méthodes" if french else "Both methods"
    notes = [f"{label} {paired}/{total}."]
    attempts = [a for group in groups.values() for a in group]
    failed = any(not a.passed for a in attempts)
    assisted = any(a.prompts for a in attempts)
    if failed:
        notes.append("Suspendre le déploiement et vérifier chaque échec avant de refaire le test."
                     if french else "Pause rollout and investigate every failure before retesting.")
    if paired < total:
        notes.append("Compléter les essais manquants avant de comparer les résultats."
                     if french else "Complete the missing trials before comparing results.")
    if assisted:
        notes.append("Reprendre les étapes difficiles, puis refaire le test sans aide."
                     if french else "Coach the steps that needed prompts, then repeat without help.")
    if len(notes) == 1:
        notes.append("Faire vérifier les commandes par le responsable avant tout élargissement."
                     if french else "Ask the shift lead to reconcile orders before expanding the trial.")
    return " ".join(notes)


def summarize(stream, *, review=False, french=False, decimal_comma=False):
    table = csv.DictReader(stream, strict=True, delimiter=";" if decimal_comma else ",")
    if not decimal_comma and table.fieldnames == [";".join(FIELDS)]:
        raise ValueError("Pour ce fichier à points-virgules, ajouter --decimal-comma." if french else
                         "Use --decimal-comma for this semicolon-separated sheet.")
    if table.fieldnames != FIELDS:
        raise ValueError("Utiliser les colonnes du fichier observations.csv" if french else
                         "Use the column headings from observations.csv")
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
            if decimal_comma and raw:
                if not re.fullmatch(r"[0-9]+(?:,[0-9]+)?", raw):
                    raise ValueError
                raw = raw.replace(",", ".")
            seconds = float(raw) if raw else None
            if (seconds is None and ok) or (seconds is not None and
                                            (seconds < 0 or not math.isfinite(seconds))):
                raise ValueError
        except ValueError:
            raise ValueError(f"Vérifier la ligne {table.line_num} selon les consignes de saisie" if french else
                             f"Check line {table.line_num} against the recording rules") from None
        tasks.add(row["task"].strip().casefold())
        if len(tasks) > 1:
            raise ValueError(f"Utiliser une feuille par tâche (ligne {table.line_num})" if french else
                             f"Use separate sheets for distinct tasks (line {table.line_num})")
        groups.setdefault(method, []).append(Attempt(person, ok, help_count, missed, duplicates, seconds))

    if not groups:
        raise ValueError("Aucun essai enregistré" if french else "No attempts recorded")
    results = []
    for method, attempts in sorted(groups.items()):
        people, passed, help_counts, missed, duplicates, _ = zip(*attempts)
        successful = [a.seconds for a in attempts if a.passed]
        independent = sum(ok and help_n == 0 for ok, help_n in zip(passed, help_counts))
        median = f"{statistics.median(successful):g} s" if successful else "unavailable"
        n = len(attempts)
        if french:
            name = "Application" if method == "app" else "Papier"
            time = median.replace(".", ",") if successful else "indisponible"
            results.append(
                f"{name} | participants {len(set(people))} | sans aide {independent}/{n} "
                f"({independent / n:.0%}) | échecs {n - sum(passed)} | aides {sum(help_counts)} | "
                f"articles manquants {sum(missed)} | doublons {sum(duplicates)} | "
                f"médiane {time} (n={len(successful)})"
            )
            continue
        results.append(
            f"{method} | participants {len(set(people))} | independent {independent}/{n} "
            f"({independent / n:.0%}) | {n - sum(passed)} failed | prompts {sum(help_counts)} | "
            f"{sum(missed)} missing | duplicates {sum(duplicates)} | "
            f"median {median} (n={len(successful)})"
        )
    if review:
        results.append(paired_timing(groups, french))
        results.append(review_note(groups, french))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--fr", action="store_true", help="Afficher le bilan en français")
    parser.add_argument("--decimal-comma", action="store_true",
                        help="Read semicolon-separated columns and decimal commas in elapsed seconds")
    args = parser.parse_args()
    try:
        with args.sheet.open(encoding="utf-8-sig", newline="") as stream:
            print(*summarize(stream, review=True, french=args.fr, decimal_comma=args.decimal_comma), sep="\n")
    except (csv.Error, UnicodeError, OSError):
        sys.exit("Lecture impossible. Vérifier le fichier CSV et son encodage UTF-8." if args.fr
                 else "Cannot read sheet. Check the CSV file and UTF-8 encoding.")
    except ValueError as error:
        sys.exit(str(error))
