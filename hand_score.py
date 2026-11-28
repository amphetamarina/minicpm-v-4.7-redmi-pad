"""Count exact rank-and-suit identities without depending on enumeration order."""

from collections import Counter
import re


def normalize_line(line, corner_code):
    # Allow unambiguous English answers such as "Heart, 2 of Hearts" or "Spade, 5".
    suits = {"heart": "♥", "diamond": "♦", "club": "♣", "spade": "♠"}
    parts = [part.strip() for part in line.strip().lower().split(",")]
    code = corner_code(line.strip())
    if len(parts) == 2 and parts[0].rstrip("s") in suits:
        suit = suits[parts[0].rstrip("s")]
        candidate = corner_code(parts[1]) or corner_code(parts[1] + suit)
        code = candidate if candidate and candidate.endswith(suit) else None
    return code if code and re.fullmatch(r"(10|[2-9AJQK])[♥♦♣♠]", code) else None


def score(cards, expected):
    truth = Counter(expected.split())
    predicted = Counter(cards)
    matched = sum((predicted & truth).values())
    return dict(
        exact=predicted == truth,
        matched=matched,
        missing=sum(truth.values()) - matched,
        extra=len(cards) - matched,
    )
