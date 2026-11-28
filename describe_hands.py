"""Test open-ended descriptions and five-card validity on full scenes and controls."""

import json

from photo_hands import HANDS, photo_input
from hand_score import normalize_line, score

PROMPTS = {
    "describe": "Describe the image in detail. Is it a valid poker hand?",
    "cards_first": "Which playing cards can you see, from left to right? Give each rank and suit. Is this a valid five-card poker hand from one standard deck? If it is, name the poker hand.",
}


LONG_PROMPTS = {
    "what": "What is in this image?",
    "rank_suit": "Describe exactly each number and suit for each card visible in this image.",
    "describe": PROMPTS["describe"],
    "short_list": "List the visible cards from left to right, one per line. Give the rank and suit of each. Stop after the last card.",
}


def compare_descriptions(url, fixtures, request_image, corner_code, mode="describe"):
    long_answers = mode != "describe"
    cases = [(f"photo{i:02}", hand, False) for i, hand in enumerate(HANDS, 1)]
    for i in (1, 7):
        cases.append((f"photo{i:02}", " ".join(HANDS[i - 1].split()[:4]), True))
    variants_to_test = LONG_PROMPTS if long_answers else PROMPTS
    if mode == "describe-short":
        variants_to_test = {
            "one_line": "Valid five-card poker hand? Answer yes or no, then list the cards left to right. One line.",
            "five_codes": "Read the five cards left to right. Reply with exactly five rank–suit codes. Use S, H, D, C. No explanation.",
        }
    max_tokens = 1536 if long_answers else 256
    if mode == "describe-list":
        variants_to_test = {"short_list": LONG_PROMPTS["short_list"]}
        cases = [case for case in cases if not case[2]]
    elif long_answers:
        cases = [
            case
            for case in cases
            if case[0] in ("photo02", "photo06", "photo07") and not case[2]
        ]
    if mode == "describe-short":
        cases.append(("photo01", " ".join(HANDS[0].split()[:4]), True))
    for i, (name, hand, crop) in enumerate(cases):
        filters = ("crop=trunc(iw*0.795):ih:0:0," if crop else "") + "scale=448:-2"
        image = photo_input(fixtures / (name + ".png"), filters)
        variants = list(variants_to_test.items())
        if mode == "describe-short" and crop:
            variants = [("one_line", variants_to_test["one_line"])]
        for variant, prompt in reversed(variants) if i % 2 else variants:
            response, elapsed = request_image(
                url,
                image,
                prompt,
                options={"temperature": 0, "seed": 42, "max_tokens": max_tokens},
                details=True,
            )
            choice = response["choices"][0]
            scores = {}
            if variant == "short_list":
                lines = choice["message"]["content"].strip().splitlines()
                scores["correct"] = [
                    corner_code(line.strip()) for line in lines
                ] == hand.split()
                scores["lines"] = len(lines)
                scores.update(
                    score(
                        [
                            normalize_line(line, corner_code)
                            for line in lines
                            if line.strip()
                        ],
                        hand,
                    )
                )
            print(
                json.dumps(
                    dict(
                        fixture=name + ("-four" if crop else ""),
                        expected=hand,
                        valid=not crop,
                        variant=variant,
                        prompt=prompt,
                        answer=choice["message"].get("content"),
                        finish=choice["finish_reason"],
                        max_tokens=max_tokens,
                        completion_tokens=response["usage"]["completion_tokens"],
                        seconds=round(elapsed, 3),
                        **scores,
                    ),
                    ensure_ascii=False,
                ),
                flush=True,
            )
