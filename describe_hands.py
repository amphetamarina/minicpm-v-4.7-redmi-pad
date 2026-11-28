"""Test open-ended descriptions and five-card validity on full scenes and controls."""

import json

from photo_hands import HANDS, photo_input

PROMPTS = {
    "describe": "Describe the image in detail. Is it a valid poker hand?",
    "cards_first": "Which playing cards can you see, from left to right? Give each rank and suit. Is this a valid five-card poker hand from one standard deck? If it is, name the poker hand.",
}


def compare_descriptions(url, fixtures, request_image):
    cases = [(f"photo{i:02}", hand, False) for i, hand in enumerate(HANDS, 1)]
    for i in (1, 7):
        cases.append((f"photo{i:02}", " ".join(HANDS[i - 1].split()[:4]), True))
    for i, (name, hand, crop) in enumerate(cases):
        filters = ("crop=trunc(iw*0.795):ih:0:0," if crop else "") + "scale=448:-2"
        image = photo_input(fixtures / (name + ".png"), filters)
        variants = list(PROMPTS.items())
        for variant, prompt in reversed(variants) if i % 2 else variants:
            response, elapsed = request_image(
                url,
                image,
                prompt,
                options={"temperature": 0, "seed": 42, "max_tokens": 256},
                details=True,
            )
            choice = response["choices"][0]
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
                        seconds=round(elapsed, 3),
                    ),
                    ensure_ascii=False,
                ),
                flush=True,
            )
