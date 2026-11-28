#!/usr/bin/env python3
"""Measure warm requests against an Android CPU server started for this run."""

import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
DEVICE = "/data/local/tmp/minicpm-v-poker-b12818"
CORNERS = dict(
    zip(
        [
            "corner1",
            "corner2",
            "corner3",
            "corner4",
            "extra1",
            "extra2",
            "extra3",
            "extra4",
        ],
        ["A♠", "7♦", "K♥", "9♣", "10♥", "7♣", "Q♦", "A♥"],
    )
)
ROWS = dict(
    zip(
        [f"row{i}" for i in range(1, 7)],
        [
            "A♠ K♠ Q♠ J♠ 9♠",
            "2♥ 2♣ 7♦ 9♠ K♥",
            "3♦ 5♣ 6♥ 8♠ Q♦",
            "A♠ K♠ Q♠ J♠ 9♥",
            "2♥ 2♣ 7♦ 9♠ K♦",
            "3♦ 5♣ 6♥ 8♠ Q♣",
        ],
    )
)
RANKS = dict(
    zip(
        "ace two three four five six seven eight nine ten jack queen king".split(),
        ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"],
    )
)
SUITS = dict(zip(["spade", "heart", "diamond", "club"], "♠♥♦♣"))


def corner_code(text):
    parts = re.fullmatch(
        r"([a-z]+|10|[2-9])[\s,]*(?:of\s+)?(spades?|hearts?|diamonds?|clubs?|[♠♥♦♣])\.?",
        text.lower(),
    )
    if not parts:
        return None
    rank, suit = parts.groups()
    return RANKS.get(rank, rank.upper()) + SUITS.get(suit.rstrip("s"), suit)


def measure(url, name, expected, row, ocr):
    image = (ROOT / "fixtures" / (name + ".png")).read_bytes()
    prompt = (
        "Transcribe the image exactly."
        if row
        else "Identify this playing card. Answer with just the rank and suit in words."
    )
    if ocr:
        prompt = "OCR:"
    text, elapsed, timings = request_image(url, image, prompt, 5 if row else 0)
    correct = text == expected if row else corner_code(text) == expected
    return dict(
        fixture=name,
        expected=expected,
        answer=text,
        seconds=round(elapsed, 3),
        correct=correct,
        correct_under_8s=correct and elapsed < 8,
        timings=timings,
    )


def request_image(url, image, prompt, count=0, *, options=None, details=False):
    parts = [
        {
            "type": "image_url",
            "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(image).decode()
            },
        },
        {"type": "text", "text": prompt},
    ]
    body = {
        "messages": [{"role": "user", "content": parts}],
        "temperature": 0,
        "max_tokens": 48,
        "cache_prompt": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if count:
        body["grammar"] = (
            f'root ::= card (" " card){{{count - 1}}}\ncard ::= ("10" | [2-9AJQK]) [♠♥♦♣]\n'
        )
    if options:
        body.update(options)
    request = Request(
        url + "/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    start = time.monotonic()
    with urlopen(request, timeout=180) as reply:
        response = json.load(reply)
    elapsed = time.monotonic() - start
    if details:
        return response, elapsed
    text = response["choices"][0]["message"]["content"].strip()
    return text, elapsed, response.get("timings")


def adb(*args):
    return subprocess.check_output(["adb", *args], text=True).strip()


INDEX_SUITES = (
    "any-order",
    "mask-indices",
    "pack-indices",
    "split-indices",
    "single-indices",
    "packed-codes",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite",
        choices=[
            "corners",
            "rows",
            "all",
            "growing",
            "grid",
            "selective",
            "hand-prompts",
            "hand-holdout",
            "decoding",
            "photos",
            "describe",
            "describe-long",
            "angle-hands",
            "image-description",
            "describe-short",
            "describe-list",
            *INDEX_SUITES,
        ],
        default="all",
        nargs="?",
    )
    parser.add_argument(
        "--ocr", action="store_true", help="Compare OCR on the same card corners"
    )
    parser.add_argument(
        "--q8",
        action="store_true",
        help="Use the Q8 language model with the same vision projector",
    )
    parser.add_argument(
        "--fourfold", action="store_true", help="Use the 224-pixel 4x projector"
    )
    from hand_prompts import PROMPTS

    parser.add_argument(
        "--prompts",
        nargs="+",
        choices=list(PROMPTS),
        help="Prompt variants for hand-prompts or hand-holdout",
    )
    parser.add_argument(
        "--photo-temperature",
        type=float,
        choices=(0.0, 0.7),
        default=None,
        help="Temperature for the five-card photo comparison",
    )
    parser.add_argument(
        "--redmi-big-cores",
        action="store_true",
        help="Run the Redmi Pad 2 photo suite on CPU cores 6 and 7",
    )
    parser.add_argument(
        "--photo-width",
        type=int,
        help="Upload width for photos or image-description (default 448)",
    )
    parser.add_argument(
        "--experiment-backend",
        choices=("stages", "trace", "neon", "tile", "check"),
        help="Load a b12818 Redmi profiling library from experiments/arm-kernel",
    )
    parser.add_argument(
        "--overview-size",
        type=int,
        choices=(112, 168, 224, 252, 280, 336),
        help="Use one aspect-preserving vision overview for captioning",
    )
    parser.add_argument(
        "--padded-projector",
        choices=("f16", "q8", "q4"),
        help="Use the zero-padded feed-forward projector in the caption experiment",
    )
    parser.add_argument(
        "--caption-threads",
        type=int,
        choices=(2, 6, 8),
        help="Set CPU threads for the single-image description",
    )
    parser.add_argument(
        "--native-448",
        action="store_true",
        help="Use the original image-size metadata for the native caption planner",
    )
    parser.add_argument(
        "--caption-warmup",
        action="store_true",
        help="Send one unmeasured image description before the three timed requests",
    )
    args = parser.parse_args()
    if args.caption_warmup and args.suite != "image-description":
        parser.error("--caption-warmup requires image-description")
    if args.native_448 and (
        args.suite != "image-description"
        or args.padded_projector not in (None, "q8")
        or args.fourfold
        or args.ocr
        or args.overview_size
    ):
        parser.error("--native-448 requires the unmodified 16x caption planner")
    if args.caption_threads and args.suite != "image-description":
        parser.error("--caption-threads requires image-description")
    if args.padded_projector and (
        args.suite != "image-description" or args.fourfold or args.ocr
    ):
        parser.error("--padded-projector requires the 16x image-description suite")
    if args.overview_size and (args.suite != "image-description" or args.ocr):
        parser.error("--overview-size requires image-description with MiniCPM-V")
    if args.experiment_backend and (
        args.suite
        not in ("photos", "single-indices", "pack-indices", "image-description")
        or args.ocr
        or args.q8
        or args.fourfold
    ):
        parser.error(
            "experiment backends require the reference model and an image suite"
        )
    libraries = []
    settings = []
    if args.overview_size:
        libraries.append("/data/local/tmp/poker-overview.so")
        settings.append(f"MINICPM_OVERVIEW_SIZE={args.overview_size}")
    if args.experiment_backend:
        libraries.append(f"/data/local/tmp/poker-001-{args.experiment_backend}.so")
    if libraries:
        settings.append("LD_PRELOAD=" + ":".join(libraries))
    preload = "env " + " ".join(settings) + " " if settings else ""

    if args.photo_width is not None and (
        args.suite not in ("photos", "image-description") or args.photo_width <= 0
    ):
        parser.error(
            "--photo-width requires photos or image-description and a positive pixel width"
        )
    affinity = ""
    threads = args.caption_threads or 6
    if args.redmi_big_cores:
        if args.suite not in (
            "photos",
            "image-description",
        ) or args.caption_threads not in (None, 2):
            parser.error(
                "--redmi-big-cores requires photos or a two-thread image description"
            )
        frequencies = adb(
            "shell", "cat /sys/devices/system/cpu/cpu[0-7]/cpufreq/cpuinfo_max_freq"
        )
        if frequencies.split() != ["2000000"] * 6 + ["2200000"] * 2:
            parser.error("unexpected CPU layout for Redmi Pad 2 affinity")
        affinity = "taskset c0 "
        threads = 2
    if args.photo_temperature is not None and args.suite != "photos":
        parser.error("--photo-temperature requires the photos suite")
    if args.prompts and args.suite not in ("hand-prompts", "hand-holdout"):
        parser.error("--prompts requires a five-card prompt suite")
    if args.fourfold and args.ocr:
        parser.error("--fourfold requires MiniCPM-V")
    projector = "vision-4x-224.gguf" if args.fourfold else "vision-336.gguf"
    if args.native_448:
        projector = "vision-native448.gguf"
    if args.padded_projector:
        suffix = "-native448" if args.native_448 else ""
        projector = f"vision-padded-{args.padded_projector}{suffix}.gguf"
    if args.q8 and args.ocr:
        parser.error("--q8 applies to MiniCPM-V")
    decoder = "decoder-q8.gguf" if args.q8 else "model.gguf"

    if args.suite == "decoding":
        if args.ocr or args.q8 or args.fourfold:
            parser.error(
                "decoding compares the thinking-capable Q4 model with the 336-pixel projector"
            )
        decoder = "thinking.gguf"

    if args.ocr and args.suite != "corners":
        parser.error("--ocr requires the corners suite")
    directory = DEVICE + ("-ocr" if args.ocr else "")
    alias = "poker-" + uuid4().hex
    pidfile = directory + "/" + alias + ".pid"
    context_size = (
        4096
        if args.suite
        in (
            "describe-long",
            "angle-hands",
            "describe-short",
            "describe-list",
            *INDEX_SUITES,
        )
        else 1024
    )
    port = adb("forward", "tcp:0", "tcp:19284")
    url = "http://127.0.0.1:" + port
    try:
        with tempfile.TemporaryFile() as log:
            command = (
                f"cd {directory}/llama-b12818 && export LD_LIBRARY_PATH=. && "
                f"echo $$ > {pidfile} && exec {preload}{affinity}./llama-server --alias {alias} -m ../{decoder} "
                f"--mmproj ../{projector} --host 127.0.0.1 --port 19284 "
                f"-ngl 0 --no-mmproj-offload -t {threads} -tb {threads} -np 1 -c {context_size} --no-warmup"
            )
            if args.suite == "decoding":
                command += " --reasoning auto --reasoning-budget 64 --reasoning-format deepseek"
            proc = subprocess.Popen(
                ["adb", "shell", command], stdout=log, stderr=subprocess.STDOUT
            )
            try:
                for _ in range(90):
                    if proc.poll() is not None:
                        log.seek(0)
                        raise RuntimeError(log.read().decode(errors="replace")[-2000:])
                    try:
                        with urlopen(url + "/v1/models", timeout=1) as reply:
                            if any(m["id"] == alias for m in json.load(reply)["data"]):
                                break
                    except (URLError, OSError):
                        pass
                    time.sleep(1)
                else:
                    raise RuntimeError("Timed out waiting for this run’s model")
                if args.suite == "image-description":
                    from photo_hands import photo_input

                    width = args.photo_width or 448
                    image = photo_input(
                        ROOT / "fixtures" / "rocket.jpg", f"scale={width}:-2"
                    )
                    prompt = "Describe the main subject and its surroundings in one short sentence."
                    for repeat in range(0 if args.caption_warmup else 1, 4):
                        answer, seconds, timings = request_image(
                            url,
                            image,
                            prompt,
                            options={"temperature": 0, "seed": 42, "max_tokens": 64},
                        )
                        if repeat == 0:
                            continue
                        print(
                            json.dumps(
                                dict(
                                    fixture="rocket.jpg",
                                    overview_size=args.overview_size,
                                    compression=4 if args.fourfold else 16,
                                    native_448=args.native_448,
                                    threads=threads,
                                    pinned_big_cores=args.redmi_big_cores,
                                    warmup_requests=int(args.caption_warmup),
                                    padded_projector=args.padded_projector,
                                    backend=args.experiment_backend,
                                    width=width,
                                    repeat=repeat,
                                    prompt=prompt,
                                    answer=answer,
                                    seconds=seconds,
                                    timings=timings,
                                )
                            ),
                            flush=True,
                        )
                    return
                if args.suite == "angle-hands":
                    from angle_hands import compare

                    compare(
                        url, ROOT / "fixtures" / "angles", request_image, corner_code
                    )
                    return
                if args.suite in INDEX_SUITES:
                    from unordered_hands import compare

                    compare(
                        url,
                        ROOT / "fixtures" / "photos",
                        request_image,
                        corner_code,
                        args.suite,
                    )
                    return
                if args.suite in (
                    "describe",
                    "describe-long",
                    "describe-short",
                    "describe-list",
                ):
                    from describe_hands import compare_descriptions

                    compare_descriptions(
                        url,
                        ROOT / "fixtures" / "photos",
                        request_image,
                        corner_code,
                        mode=args.suite,
                    )
                    return
                if args.suite == "photos":
                    from photo_hands import compare_photos

                    compare_photos(
                        url,
                        ROOT / "fixtures" / "photos",
                        request_image,
                        args.photo_temperature or 0.0,
                        args.photo_width or 448,
                    )
                    return
                if args.suite == "decoding":
                    from decoding import compare_decoding

                    compare_decoding(url, ROOT / "fixtures", ROWS, request_image)
                    return
                if args.suite in ("hand-prompts", "hand-holdout"):
                    from hand_prompts import compare, HOLDOUT

                    compare(
                        url,
                        ROOT / "fixtures",
                        ROWS if args.suite == "hand-prompts" else HOLDOUT,
                        request_image,
                        args.prompts,
                    )
                    return
                if args.suite == "selective":
                    from selective import compare_rescan

                    compare_rescan(
                        url, ROOT / "fixtures", CORNERS, request_image, corner_code
                    )
                    return
                if args.suite == "grid":
                    from growing import compare_grid

                    compare_grid(url, ROOT / "fixtures", CORNERS, request_image)
                    return
                if args.suite == "growing":
                    from growing import compare_frames

                    compare_frames(
                        url, ROOT / "fixtures", CORNERS, request_image, corner_code
                    )
                    return
                for suite, cases in [("corners", CORNERS), ("rows", ROWS)]:
                    if args.suite not in (suite, "all"):
                        continue
                    results = []
                    for name, expected in cases.items():
                        result = measure(url, name, expected, suite == "rows", args.ocr)
                        print(json.dumps(result, ensure_ascii=False), flush=True)
                        results.append(result)
                    print(
                        f"{suite}: {sum(r['correct'] for r in results)}/{len(results)} correct; "
                        f"{sum(r['correct_under_8s'] for r in results)} correct under 8 s",
                        file=sys.stderr,
                    )
            finally:
                if proc.poll() is None:
                    adb(
                        "shell",
                        f'p=$(cat {pidfile}); if [ "$(cat /proc/$p/comm 2>/dev/null)" = llama-server ]; then kill $p; fi',
                    )
                proc.wait(timeout=15)
                if args.experiment_backend in ("trace", "stages", "check"):
                    log.seek(0)
                    for line in log:
                        if line.startswith((b"NODE\t", b"STAGE\t", b"CHECK\t")):
                            sys.stderr.buffer.write(line)
                adb("shell", "rm -f " + pidfile)
    finally:
        adb("forward", "--remove", "tcp:" + port)


if __name__ == "__main__":
    main()
