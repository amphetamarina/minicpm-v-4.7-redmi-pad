"""Recompute the poker comparison with the same unordered scorer for every runtime."""

import argparse
import json
import re
from pathlib import Path
from statistics import median

from run import MODES, ROOT, corner_code, read_list, score


def archive(mode):
    filename = {
        "whole": "describe-list",
        "packed": "pack-indices",
        "split": "split-indices",
        "single": "single-indices",
    }[mode]
    rows = load(ROOT / "results" / (filename + ".jsonl"))
    for row in rows:
        if mode == "whole":
            row["answers"] = [{"text": row["answer"]}]
            row["request_seconds"] = row["seconds"]
    return rows


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def without_list_markup(text):
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*•]\s+|[0-9]+[.)]\s+)", "", line)
        if line.startswith("**") and line.endswith("**"):
            line = line[2:-2]
        lines.append(line)
    return "\n".join(lines)


def report(label, mode, rows):
    if not rows:
        return
    if {row["fixture"] for row in rows} != {
        f"photo{i:02}" for i in range(1, 11)
    } or len(rows) != 10:
        raise ValueError(f"incomplete {label} {mode} suite")
    totals, requests = [], []
    exact = matched = strict_exact = strict_matched = under_eight = 0
    for row in rows:
        cards = [
            card
            for answer in row["answers"]
            for card in read_list(answer["text"], corner_code)
        ]
        result = score(cards, row["expected"])
        if "cards" in row and (
            cards != row["cards"]
            or result["matched"] != row["matched"]
            or result["exact"] != row["exact"]
        ):
            raise ValueError("archived and recomputed scores disagree")
        strict_exact += result["exact"]
        strict_matched += result["matched"]
        readable = [
            card
            for answer in row["answers"]
            for card in read_list(without_list_markup(answer["text"]), corner_code)
        ]
        result = score(readable, row["expected"])
        exact += result["exact"]
        matched += result["matched"]
        requests.append(row["request_seconds"])
        if "total_seconds" in row:
            totals.append(row["total_seconds"])
            under_eight += result["exact"] and row["total_seconds"] < 8
    total = f"{median(totals):.3f}" if totals else "n/a"
    print(
        label,
        mode,
        exact,
        matched,
        f"{median(requests):.3f}",
        total,
        under_eight if totals else "n/a",
        strict_exact,
        strict_matched,
        sep="\t",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    print(
        "runtime\tmode\texact_hands_of_10\tmatched_cards_of_50\tmedian_request_s\tmedian_hand_s\texact_under_8s\tstrict_hands\tstrict_cards"
    )
    for mode in MODES:
        report("llama.cpp", mode, archive(mode))
    for run in args.runs:
        rows = load(run)
        for mode in MODES:
            report(run.stem, mode, [r for r in rows if r["mode"] == mode])


if __name__ == "__main__":
    main()
