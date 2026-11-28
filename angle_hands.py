"""Compare automatic corner reads with a whole-photo control on the same hands."""

import json
import time

import cv2

from auto_corners import detect
from describe_hands import LONG_PROMPTS
from hand_score import read_list, score


def compare(url, fixtures, request_image, corner_code):
    labels = json.loads((fixtures / "hands.json").read_text())
    for name, expected in labels.items():
        for mode in ("whole", "auto"):
            start = time.monotonic()
            image = cv2.imread(str(fixtures / f"{name}.png"))
            if mode == "whole":
                h, w = image.shape[:2]
                inputs = [
                    cv2.resize(
                        image, (448, round(h * 448 / w)), interpolation=cv2.INTER_AREA
                    )
                ]
                prompt = LONG_PROMPTS["short_list"]
            else:
                inputs = [crop for _, crop in detect(image)]
                prompt = "Identify this playing card. Answer with just the rank and suit in words."
            answers, cards = [], []
            for crop in inputs:
                ok, encoded = cv2.imencode(".png", crop)
                if not ok:
                    raise ValueError("Could not encode image")
                response, elapsed = request_image(
                    url,
                    encoded.tobytes(),
                    prompt,
                    details=True,
                    options={"max_tokens": 1536, "seed": 42},
                )
                answer = response["choices"][0]["message"]["content"]
                answers.append(dict(text=answer, seconds=round(elapsed, 3)))
                cards.extend(read_list(answer, corner_code))
            print(
                json.dumps(
                    dict(
                        fixture=name,
                        mode=mode,
                        expected=expected,
                        inputs=len(inputs),
                        cards=cards,
                        answers=answers,
                        total_seconds=round(time.monotonic() - start, 3),
                        **score(cards, expected),
                    ),
                    ensure_ascii=False,
                ),
                flush=True,
            )
