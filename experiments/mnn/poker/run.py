"""Run the ten historical poker hands over a single resident on-tablet MNN process."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from benchmark import corner_code  # noqa: E402
from describe_hands import LONG_PROMPTS  # noqa: E402
from hand_score import read_list, score  # noqa: E402
from photo_hands import HANDS, photo_input  # noqa: E402
from unordered_hands import region_filter  # noqa: E402

SINGLE = "Identify this playing card. Answer with just the rank and suit in words."
MODES = ("whole", "packed", "split", "single")


def marker(stream, prefix):
    while line := stream.readline():
        if line.startswith(prefix):
            return line.decode().strip().split()
    raise RuntimeError("tablet reader exited before sending " + prefix.decode())


def request(reader, image, prompt, size=None):
    question = prompt.encode()
    start = time.monotonic()
    select = "" if size is None else f" {size}"
    reader.stdin.write(f"{len(image)} {len(question)}{select}\n".encode())
    reader.stdin.write(image)
    reader.stdin.write(question)
    reader.stdin.flush()
    _, length, seconds, vision, tokens, status = marker(reader.stdout, b"RESULT ")
    payload = reader.stdout.read(int(length))
    if len(payload) != int(length):
        raise RuntimeError("truncated answer")
    return dict(
        text=payload.decode().strip(),
        seconds=time.monotonic() - start,
        model_seconds=float(seconds),
        vision_seconds=int(vision) / 1e6,
        tokens=int(tokens),
        finish="stop" if status == "1" else "length",
    )


def hand(reader, index, mode, overview, workers, retry_native):
    name = f"photo{index + 1:02}"
    path = ROOT / "fixtures/photos" / (name + ".png")
    prompt = SINGLE if mode == "single" else LONG_PROMPTS["short_list"]
    start = time.monotonic()
    groups = [[i] for i in range(5)] if mode == "single" else [range(5)]
    if mode == "split":
        groups = [range(3), range(3, 5)]
    cards, answers, retries = [], [], []
    for group in groups:
        filters = (
            "scale=448:-2"
            if mode == "whole"
            else region_filter(path, index, group, False)
        )
        image = photo_input(path, filters)
        answer = request(reader, image, prompt, 336 if retry_native else None)
        found = read_list(answer["text"], corner_code)
        if retry_native and (len(found) != 1 or found[0] is None):
            retries.append(dict(slot=group[0], first=answer))
            answer = request(reader, image, prompt, 448)
            found = read_list(answer["text"], corner_code)
        answers.append(answer)
        cards.extend(found)
    expected = HANDS[index]
    return dict(
        fixture=name,
        mode=mode,
        overview=overview,
        workers=workers,
        expected=expected,
        prompt=prompt,
        answers=answers,
        retries=retries,
        cards=cards,
        total_seconds=time.monotonic() - start,
        request_seconds=sum(a["seconds"] for a in answers)
        + sum(r["first"]["seconds"] for r in retries),
        **score(cards, expected),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("overview", choices=("native", "336", "280", "224"))
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument(
        "--eight-equal",
        action="store_true",
        help="Use the tested native eight-worker equal partition",
    )
    parser.add_argument(
        "--retry-native",
        action="store_true",
        help="Retry an unparseable 336 corner once at native resolution",
    )
    args = parser.parse_args()
    if args.retry_native and (args.overview != "336" or args.modes != ["single"]):
        parser.error("--retry-native requires 336 --modes single")
    if args.eight_equal and args.overview != "native":
        parser.error("--eight-equal is the native 448 scheduling control")
    workers = 8 if args.eight_equal else 2
    command = (
        "cd /data/local/tmp/poker-mnn && LD_LIBRARY_PATH=./lib exec taskset c0 "
        f"./poker-reader model/bench-cpu-2-{args.overview}-high-power.json"
    )
    if args.eight_equal:
        command = (
            "cd /data/local/tmp/poker-mnn && LD_LIBRARY_PATH=./rate-lib:./lib exec "
            "./poker-reader model/bench-cpu-8-native-rate100.json"
        )
    if args.retry_native:
        command = command.replace("./poker-reader ", "./poker-reader-rescan ")
    with subprocess.Popen(
        ["adb", "shell", "-T", command], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as reader:
        try:
            marker(reader.stdout, b"READY")
            request(
                reader,
                photo_input(ROOT / "fixtures/rocket.jpg", "scale=448:-2"),
                "Describe the main subject briefly.",
            )
            for i in range(len(HANDS)):
                modes = (
                    args.modes[i % len(args.modes) :]
                    + args.modes[: i % len(args.modes)]
                )
                for mode in modes:
                    print(
                        json.dumps(
                            hand(
                                reader,
                                i,
                                mode,
                                args.overview,
                                workers,
                                args.retry_native,
                            ),
                            ensure_ascii=False,
                        ),
                        flush=True,
                    )
        finally:
            reader.stdin.close()
        if reader.wait() != 0:
            raise RuntimeError("tablet reader returned a failure status")


if __name__ == "__main__":
    main()
