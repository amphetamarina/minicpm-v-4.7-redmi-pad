"""Run reproducible CPU latency, scene, and automatically scored card gates on Android."""

# Repository modules live outside the experiment folder.
# ruff: noqa: E402
import argparse
from contextlib import contextmanager
import json
import shlex
from pathlib import Path
import re
import subprocess
import sys
import time

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from auto_corners import detect
from benchmark import corner_code
from describe_hands import LONG_PROMPTS
from hand_score import read_list, score
from photo_hands import HANDS, photo_input
from unordered_hands import crop_geometry, region_filter

DEVICE = "/data/local/tmp/poker-mnn"
SCENE = "Describe the main subject and its surroundings in one short sentence."
CARDS = LONG_PROMPTS["short_list"]
LEGAL = re.compile(
    r"(?:[2-9]|10|Jack|Queen|King|Ace) of (?:clubs|diamonds|hearts|spades)"
)
cv2.setNumThreads(1)


def assemble(crops, square):
    cols, w, h, cell_w, cell_h = (
        (3, 336, 336, 112, 168) if square else (5, 448, 224, 80, 144)
    )
    canvas = np.full((h, w, 3), 255, dtype=np.uint8)
    for i, src in enumerate(crops):
        sh, sw = src.shape[:2]
        factor = min((cell_w - 10) / sw, cell_h / sh)
        width, height = max(1, round(sw * factor)), max(1, round(sh * factor))
        x = (w - cols * cell_w) // 2 + (i % cols) * cell_w + (cell_w - width) // 2
        y = (0 if square else 40) + (i // cols) * cell_h + (cell_h - height) // 2
        canvas[y : y + height, x : x + width] = cv2.resize(
            src, (width, height), interpolation=cv2.INTER_LINEAR
        )
    return cv2.imencode(".png", canvas)[1].tobytes()


def image_for(fixtures, name, layout):
    if layout == "scene":
        return (fixtures / (name + ".png")).read_bytes(), {}
    if name.startswith("photo"):
        idx = int(name[5:]) - 1
        path = ROOT / "fixtures/photos" / (name + ".png")
        if layout == "grid":
            src = cv2.imread(str(path))
            crops = []
            for slot in range(5):
                width, height, x, y = crop_geometry(path, idx, slot)
                crops.append(src[y : y + height, x : x + width])
            return assemble(crops, True), {}
        filters = (
            "scale=448:-2"
            if layout == "whole"
            else region_filter(path, idx, range(5), False)
        )
        return photo_input(path, filters), {}
    path = ROOT / "fixtures/angles" / (name + ".png")
    if layout == "whole":
        return photo_input(path, "scale=448:-2"), {"route": "whole"}
    found = detect(cv2.imread(str(path)))
    info = {"detected": len(found), "route": "packed" if len(found) == 5 else "whole"}
    if len(found) != 5:
        return photo_input(path, "scale=448:-2"), info
    return assemble([crop for _, crop in found], False), info


def config(model, variant, cards):
    # variant definitions can also supply the private runtime directory and affinity mask.
    spec = dict(variant)
    metadata = json.loads((model / "llm_config.json").read_text())
    metadata["jinja"].setdefault("context", {})["enable_thinking"] = False
    metadata.update(image_size=spec["size"], vision_max_slice_nums=spec["slices"])
    suffix = spec["name"] + ("-cards" if cards else "-scene")
    name = "study-" + suffix
    config = json.loads((model / "bench-cpu-2-native-high-power.json").read_text())
    config.update(
        llm_config=name + "-metadata.json",
        five_card_grammar=cards and spec.get("grammar", True),
    )
    workers = spec.get("workers", 2)
    config["mllm"]["thread_num"] = config["thread_num"] = workers
    config.update(spec.get("config", {}))
    config["natural_card_grammar"] = cards and spec.get(
        "natural_grammar", config.get("natural_card_grammar", False)
    )
    if spec.get("power"):
        config["power"] = config["mllm"]["power"] = spec["power"]
    f, m = model / (name + ".json"), model / (name + "-metadata.json")
    f.write_text(json.dumps(config))
    m.write_text(json.dumps(metadata))
    subprocess.run(
        ["adb", "push", str(f), str(m), DEVICE + "/model/"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return "model/" + f.name


@contextmanager
def resident(model, variant, cards):
    file = config(model, variant, cards)
    libs = variant.get("libs", "grammar-lib")
    affinity = variant.get("affinity", "c0")
    prefix = ("taskset " + affinity + " ") if affinity else ""
    # Fixed grammars stop themselves; preserve the old ceiling in the free-form control.
    cap = 1536 if cards else 64
    env = variant.get("env", {})
    permitted = {
        "REDMI_PIN",
        "REDMI_SPLIT",
        "REDMI_TILE_GRAIN",
        "REDMI_AFFINITY_LOG",
        "REDMI_OC_BLOCK",
        "REDMI_ASM_MODE",
    }
    if not set(env).issubset(permitted):
        raise ValueError("unsupported study option")
    settings = " ".join(
        f"{key}={shlex.quote(str(value))}" for key, value in env.items()
    )
    command = f"cd {DEVICE} && {settings} LD_LIBRARY_PATH=./{libs}:./lib exec {prefix}./study-reader {file} {cap}"
    with subprocess.Popen(
        ["adb", "shell", "-T", command], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        try:
            line = process.stdout.readline()
            while line and line.strip() != b"READY":
                line = process.stdout.readline()
            if not line:
                raise RuntimeError("model did not load: " + variant["name"])
            yield process
        finally:
            process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError("model process failed: " + variant["name"])


def measure(proc, fixtures, variant, name, layout, tag):
    start = time.monotonic()
    image, geometry = image_for(fixtures, name, layout)
    prompt = (SCENE if layout == "scene" else CARDS).encode()
    proc.stdin.write(f"{len(image)} {len(prompt)}\n".encode() + image + prompt)
    proc.stdin.flush()
    line = proc.stdout.readline()
    while line and not line.startswith(b"RESULT "):
        line = proc.stdout.readline()
    if not line:
        raise RuntimeError("missing model response")
    _, n, seconds, vision, tokens, status, prefill, decode, prompt_tokens = line.split()
    text = proc.stdout.read(int(n)).decode().strip()
    row = dict(
        variant=variant["name"],
        fixture=name,
        layout=layout,
        series=tag,
        seconds=time.monotonic() - start,
        model_s=float(seconds),
        vision_s=int(vision) / 1e6,
        prefill_s=int(prefill) / 1e6,
        decode_s=int(decode) / 1e6,
        tokens=int(tokens),
        prompt_tokens=int(prompt_tokens),
        status=int(status),
        text=text,
        **geometry,
    )
    if layout != "scene":
        expected = (
            HANDS[int(name[5:]) - 1]
            if name.startswith("photo")
            else json.loads((ROOT / "fixtures/angles/hands.json").read_text())[name]
        )
        lines = text.splitlines()
        row.update(
            parsed=len(lines) == 5 and all(LEGAL.fullmatch(line) for line in lines),
            **score(read_list(text, corner_code), expected),
        )
    return row


def snapshot():
    cmd = "pid=$(pidof study-reader); cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq /sys/devices/system/cpu/cpu6/cpufreq/scaling_cur_freq; awk '/VmHWM:/{print $2}' /proc/$pid/status; dumpsys battery | sed -n 's/^  level: //p;s/^  temperature: //p'; dumpsys thermalservice | sed -n 's/^Thermal Status: //p'"
    raw = subprocess.check_output(["adb", "shell", cmd], text=True).split()
    return dict(
        zip(
            (
                "little_khz",
                "big_khz",
                "peak_rss_kib",
                "battery_pct",
                "battery_deci_c",
                "thermal_status",
            ),
            map(int, raw),
            strict=True,
        )
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("fixtures", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--only-block", type=int, help="run one numbered process block")
    args = p.parse_args()
    plan = json.loads(args.plan.read_text())
    variants = {v["name"]: v for v in plan["variants"]}
    # A completed process block is an atomic unit. An interrupted block can be rerun.
    args.output.mkdir(exist_ok=True, parents=True)
    for i, block in enumerate(plan["blocks"]):
        if args.only_block is not None and i != args.only_block:
            continue
        dest = args.output / (
            f"{i:03d}-" + block["variant"] + "-" + block["series"] + ".jsonl"
        )
        if dest.exists():
            continue
        variant = variants[block["variant"]]
        items = block["items"]
        with resident(args.model, variant, items[0][1] != "scene") as proc:
            measure(proc, args.fixtures, variant, *items[0], "warmup")
            with dest.with_suffix(".partial").open("w") as log:
                for name, layout in items:
                    row = measure(
                        proc, args.fixtures, variant, name, layout, block["series"]
                    )
                    if block["series"] == "sustained":
                        row.update(snapshot())
                    print(json.dumps(row, ensure_ascii=False), file=log, flush=True)
        dest.with_suffix(".partial").replace(dest)


if __name__ == "__main__":
    main()
