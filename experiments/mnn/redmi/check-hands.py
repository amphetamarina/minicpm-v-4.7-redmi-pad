"""Independently verify strict five-line replies against the fixture manifests."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from photo_hands import HANDS  # noqa: E402

SUITS = {"clubs": "♣", "diamonds": "♦", "hearts": "♥", "spades": "♠"}
RANKS = {"Jack": "J", "Queen": "Q", "King": "K", "Ace": "A"}
CARD = re.compile(
    r"(10|[2-9JQKA]|Jack|Queen|King|Ace) of (clubs|diamonds|hearts|spades)", re.I
)


def parse(text):
    lines = text.splitlines()
    if len(lines) != 5:
        return None
    hand = []
    for i, line in enumerate(lines, 1):
        line = line.removeprefix(f"{i}. ").removeprefix("- ")
        match = CARD.fullmatch(line)
        if not match:
            return None
        rank, suit = match.groups()
        hand.append(RANKS.get(rank.capitalize(), rank.upper()) + SUITS[suit.lower()])
    return Counter(hand)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    truth = {f"photo{i:02}": value for i, value in enumerate(HANDS, 1)}
    truth.update(json.loads((ROOT / "fixtures/angles/hands.json").read_text()))
    groups = defaultdict(list)
    for directory in args.directories:
        for path in sorted(directory.glob("*-quality.jsonl")):
            for line in path.read_text().splitlines():
                r = json.loads(line)
                if r["variant"] == "free":
                    continue
                hand = parse(r["text"])
                labels = Counter(truth[r["fixture"]].split())
                domain = "marked" if r["fixture"].startswith("photo") else "camera"
                groups[r["variant"], domain, r["layout"]].append(
                    (hand, labels, r["seconds"])
                )
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(
        [
            "variant",
            "dataset",
            "input",
            "hands",
            "parsed",
            "exact",
            "cards",
            "exact_under8",
            "median_s",
            "max_s",
        ]
    )
    for key, rows in groups.items():
        out.writerow(
            [
                *key,
                len(rows),
                sum(h is not None for h, _, _ in rows),
                sum(h == t for h, t, _ in rows),
                sum(sum((h & t).values()) for h, t, _ in rows if h is not None),
                sum(h == t and sec < 8 for h, t, sec in rows),
                round(median(sec for _, _, sec in rows), 3),
                round(max(sec for _, _, sec in rows), 3),
            ]
        )


if __name__ == "__main__":
    main()
