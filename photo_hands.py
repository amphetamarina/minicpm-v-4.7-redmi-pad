"""Test complete generated scenes, resizing once without cropping or slot reuse."""

import json
import struct
import subprocess

from hand_prompts import PROMPTS


def compare_photos(url, fixtures, request_image, temperature, width):
    cases = [
        "2♥ 6♣ J♦ 9♠ A♥",
        "A♠ K♠ Q♠ J♠ 9♥",
        "7♣ 7♠ Q♥ 4♦ 2♣",
        "3♦ 4♣ 5♥ 6♠ 7♦",
        "10♠ 3♥ K♦ 8♣ 6♥",
        "Q♥ Q♦ Q♣ 5♠ 5♦",
        "A♦ 9♦ 7♦ 4♦ 2♦",
        "K♣ 2♠ 8♥ J♦ 10♣",
        "4♠ 4♥ 9♣ 9♦ A♣",
        "J♥ 8♠ 3♣ A♥ 6♦",
    ]
    for i, expected in enumerate(cases, 1):
        name = f"photo{i:02}"
        image = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "1",
                "-i",
                str(fixtures / (name + ".png")),
                "-filter_threads",
                "1",
                "-vf",
                f"scale={width}:-2",
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-c:v",
                "png",
                "-f",
                "image2pipe",
                "-",
            ]
        )
        answer, elapsed, timings = request_image(
            url,
            image,
            PROMPTS["copy_five"],
            5,
            options={"temperature": temperature, "seed": 42},
        )
        print(
            json.dumps(
                dict(
                    fixture=name,
                    upload_width=width,
                    upload_height=struct.unpack_from(">I", image, 20)[0],
                    expected=expected,
                    answer=answer,
                    correct=answer == expected,
                    correct_slots=sum(
                        a == b for a, b in zip(answer.split(), expected.split())
                    ),
                    prompt=PROMPTS["copy_five"],
                    temperature=temperature,
                    seed=42,
                    seconds=round(elapsed, 3),
                    timings=timings,
                ),
                ensure_ascii=False,
            ),
            flush=True,
        )
