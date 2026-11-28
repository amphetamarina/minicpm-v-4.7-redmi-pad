"""Compare manually located card indices on a full canvas and in compact rows."""

import json
import struct
import time

from describe_hands import LONG_PROMPTS
from hand_score import read_list, score
from hand_prompts import PROMPTS
from photo_hands import HANDS, photo_input

# Left and top of each corner on a 600-wide preview centered on a 600x350 canvas.
# Coordinates only. Each rectangle is 22x53 except for the two wider tens.
CORNERS = [
    [(8, 89), (128, 87), (246, 88), (364, 87), (483, 86)],
    [(20, 90), (136, 90), (253, 90), (369, 90), (482, 90)],
    [(17, 92), (135, 92), (248, 92), (361, 92), (477, 91)],
    [(18, 94), (131, 86), (242, 83), (358, 80), (476, 87)],
    [(37, 73), (180, 81), (297, 88), (401, 92), (497, 99)],
    [(12, 93), (131, 92), (251, 93), (371, 93), (486, 94)],
    [(12, 93), (133, 92), (251, 92), (367, 93), (484, 94)],
    [(17, 87), (135, 87), (250, 88), (367, 88), (479, 88)],
    [(12, 89), (131, 86), (248, 84), (365, 80), (480, 75)],
    [(18, 99), (139, 98), (254, 99), (369, 98), (484, 97)],
]


def crop_geometry(path, hand_index, slot):
    with path.open("rb") as stream:
        w, h = struct.unpack(">II", stream.read(24)[16:24])

    def px(value):
        return round(value * w / 600)

    x, y = CORNERS[hand_index][slot]
    width = 28 if (hand_index, slot) in ((4, 0), (7, 4)) else 22
    return px(width), px(53), px(x), round(h / 2 + (y - 175) * w / 600)


def region_filter(path, hand_index, slots, masked):
    sources = "".join(f"[s{i}]" for i in slots)
    graph = [f"format=rgb24,split={len(slots) + 1}[base]{sources}"]
    blank = "lutrgb=r=255:g=255:b=255"
    if not masked:
        blank += ",scale=448:224"
    graph.append("[base]" + blank + "[b0]")
    for j, i in enumerate(slots):
        cw, ch, cx, cy = crop_geometry(path, hand_index, i)
        if len(slots) == 1:
            return (
                f"crop={cw}:{ch}:{cx}:{cy},scale=-2:135,pad=100:135:(ow-iw)/2:0:white"
            )
        op = f"[s{i}]crop={cw}:{ch}:{cx}:{cy}"
        if not masked:
            op += ",scale=70:144:force_original_aspect_ratio=decrease,pad=80:144:(ow-iw)/2:(oh-ih)/2:white"
        graph.append(op + f"[c{j}]")
        dx, dy = (cx, cy) if masked else ((448 - 80 * len(slots)) // 2 + 80 * j, 40)
        graph.append(f"[b{j}][c{j}]overlay={dx}:{dy}:format=rgb[b{j + 1}]")
    graph.append(f"[b{len(slots)}]scale=448:-2")
    return ";".join(graph)


def compare(url, fixtures, request_image, corner_code, mode):
    prompt = LONG_PROMPTS["short_list"]
    if mode == "any-order":
        prompt = "Name the five visible cards in any order, one per line. Give each rank and suit. Stop after the fifth card."
    if mode == "packed-codes":
        prompt = PROMPTS["copy_five"]
    if mode == "single-indices":
        prompt = (
            "Identify this playing card. Answer with just the rank and suit in words."
        )
    for i, hand in enumerate(HANDS):
        name = f"photo{i + 1:02}"
        path = fixtures / (name + ".png")
        groups = [range(3), range(3, 5)] if mode == "split-indices" else [range(5)]
        if mode == "single-indices":
            groups = [range(slot, slot + 1) for slot in range(5)]
        answers, cards = [], []
        start = time.monotonic()
        for group in groups:
            filters = (
                "scale=448:-2"
                if mode == "any-order"
                else region_filter(path, i, group, mode == "mask-indices")
            )
            image = photo_input(path, filters)
            response, elapsed = request_image(
                url,
                image,
                prompt,
                count=5 if mode == "packed-codes" else 0,
                options={"temperature": 0, "seed": 42, "max_tokens": 1536},
                details=True,
            )
            choice = response["choices"][0]
            answer = choice["message"]["content"].strip()
            cards.extend(
                answer.split()
                if mode == "packed-codes"
                else read_list(answer, corner_code)
            )
            answers.append(
                dict(
                    text=answer,
                    seconds=round(elapsed, 3),
                    finish=choice["finish_reason"],
                )
            )
        print(
            json.dumps(
                dict(
                    fixture=name,
                    expected=hand,
                    mode=mode,
                    prompt=prompt,
                    answers=answers,
                    cards=cards,
                    request_seconds=round(sum(a["seconds"] for a in answers), 3),
                    total_seconds=round(time.monotonic() - start, 3),
                    **score(cards, hand),
                ),
                ensure_ascii=False,
            ),
            flush=True,
        )
