"""Compare five-card prompts on identical images, with a rotated case order."""

import json


PROMPTS = {
    "transcribe": "Transcribe the image exactly.",
    "ordered": "Read all five playing cards from left to right. Give each rank and suit.",
    "adjacent": "Look at each printed card label. Pair the rank with the suit immediately to its right. Copy five pairs from left to right.",
    "slots": "Read five positions in order: far left, left center, middle, right center, far right. For each position give that card's rank and suit.",
    "suits": "For each of the five cards, read its rank and inspect its suit shape. Distinguish hearts from diamonds and clubs from spades. Return the five cards in left-to-right order.",
    "copy_order": "Copy the five cards exactly as dealt, starting at the left edge. Preserve repeated ranks and the order shown. Do not sort the cards or name the poker hand.",
    "ocr": "OCR:",
    "cookbook": "What is the text in the picture?",
    "copy_five": "Transcribe the five cards exactly.",
}


HOLDOUT = {
    "held1": "7♣ A♠ Q♦ 9♣ 7♦",
    "held2": "7♣ A♥ Q♦ 9♣ 7♦",
    "held3": "K♥ 10♥ 7♦ A♥ 7♣",
    "held4": "K♥ 10♥ 7♣ A♥ 7♦",
}


def compare(url, fixtures, labels, request_image, variants=None):
    cases = list(labels.items())
    for index, variant in enumerate(variants or PROMPTS):
        prompt = PROMPTS[variant]
        for fixture, expected in cases[index:] + cases[:index]:
            image = (fixtures / (fixture + ".png")).read_bytes()
            answer, elapsed, timings = request_image(url, image, prompt, 5)
            cards = answer.split()
            result = dict(
                variant=variant,
                prompt=prompt,
                fixture=fixture,
                expected=expected,
                answer=answer,
                correct=answer == expected,
                correct_slots=sum(a == b for a, b in zip(cards, expected.split())),
                seconds=round(elapsed, 3),
                timings=timings,
            )
            print(json.dumps(result, ensure_ascii=False), flush=True)
