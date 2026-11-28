"""Count exact rank-and-suit identities without depending on enumeration order."""

from collections import Counter
import re


def normalize_line(line, corner_code):
    # Allow unambiguous English answers such as "Heart, 2 of Hearts" or "Spade, 5".
    suits = {"heart": "♥", "diamond": "♦", "club": "♣", "spade": "♠"}
    line = re.sub(r"^\s*\d+[.)]\s+", "", line)
    label = re.fullmatch(r"([A-Za-z]|10|[2-9])\s*[:—–]\s*(.+)", line.strip())
    if label:
        code = corner_code(label[2].strip())
        if (
            code
            and label[1].upper() in {"A", "J", "Q", "K", "10", *"23456789"}
            and code[:-1] != label[1].upper()
        ):
            return None
        line = label[2]
    line = re.sub(
        r"^(clubs?|diamonds?|hearts?|spades?) of (?=10$|[2-9AJQK]$)",
        r"\1, ",
        line,
        flags=re.I,
    )
    parts = [part.strip() for part in line.strip().lower().split(",")]
    code = corner_code(line.strip())
    if len(parts) == 2 and parts[0].rstrip("s") in suits:
        suit = suits[parts[0].rstrip("s")]
        candidate = corner_code(parts[1]) or corner_code(parts[1] + suit)
        code = candidate if candidate and candidate.endswith(suit) else None
    return code if code and re.fullmatch(r"(10|[2-9AJQK])[♥♦♣♠]", code) else None


def read_list(answer, corner_code):
    """Read English card lists even when a rank and its suit span two lines."""
    rank = r"(?:[2-9AJQK]|10|ace|two|three|four|five|six|seven|eight|nine|ten|jack|queen|king)"
    suit = r"(?:clubs?|diamonds?|hearts?|spades?)"
    # Accept redundant rank spellings such as "J (Jack)" on a rank-only line.
    answer = re.sub(
        rf"(?im)^({rank})(?: \(({rank})\))?\n({suit})$",
        lambda m: (
            m[1] + " of " + m[3]
            if not m[2] or corner_code(m[1] + m[3]) == corner_code(m[2] + m[3])
            else m[0]
        ),
        answer,
    )
    cards = []
    for line in answer.splitlines():
        if not line.strip():
            continue
        fields = [f.strip() for f in line.split(",")]
        if len(fields) > 2 and all(
            re.fullmatch(rank if i % 2 == 0 else suit, f, re.I)
            for i, f in enumerate(fields)
        ):
            cards.extend(
                normalize_line(" ".join(fields[i : i + 2]), corner_code)
                for i in range(0, len(fields), 2)
            )
        else:
            cards.append(normalize_line(line, corner_code))
    return cards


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
