"""Обчислення System Usability Scale: python -m eval.sus eval/sus_answers.csv"""

import csv
import sys


def sus_score(answers: list[int]) -> float:
    """10 відповідей 1..5 -> бал SUS 0..100."""
    if len(answers) != 10 or not all(1 <= a <= 5 for a in answers):
        raise ValueError("SUS needs 10 answers from 1 to 5")
    total = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return total * 2.5


def main() -> None:
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    scores = []
    for row in rows:
        score = sus_score([int(row[f"q{i}"]) for i in range(1, 11)])
        scores.append(score)
        print(f"{row['participant']}: {score}")
    print(f"mean SUS = {sum(scores) / len(scores):.1f} (n = {len(scores)})")


if __name__ == "__main__":
    main()
