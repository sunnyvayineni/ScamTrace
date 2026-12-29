"""Measures the complete engine on a file of labelled messages.

python -m app.engine.evaluate tests/messages_dev.tsv
"""
import sys

from .analyzer import analyze


def evaluate(path: str, show: bool = True) -> dict:
    counts = {"caught": 0, "missed": 0, "missed_but_cautioned": 0, "cleared": 0, "cleared_with_caution": 0, "false_alarm": 0}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            label, message = line.rstrip("\n").split("\t", 1)
            result = analyze(message)
            warned = result.verdict != "low"
            key = ("caught" if warned else "missed") if label == "scam" else ("false_alarm" if warned else "cleared")
            counts[key] += 1
            if result.caution:
                counts["missed_but_cautioned" if label == "scam" else "cleared_with_caution"] += 1
            if show and key in ("missed", "false_alarm"):
                print(f"{key:12} {result.score:3} {[r.id for r in result.reasons]} p={result.model_probability} | {message[:110]}")
    return counts


if __name__ == "__main__":
    print(evaluate(sys.argv[1]))
