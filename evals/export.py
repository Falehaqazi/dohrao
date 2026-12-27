"""Write the hand-written tests as two CSV files, for sharing and for the reviewers."""
import csv

from evals.load import SOURCE, questions, sayback


def main():
    for name, rows in (("sayback", sayback("dev") + sayback("test")), ("questions", questions("dev") + questions("test"))):
        with open(SOURCE.parent / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) + ["reviewer_agrees", "reviewer_note"])
            w.writeheader()
            w.writerows(rows)
        print(name, len(rows))


if __name__ == "__main__":
    main()
