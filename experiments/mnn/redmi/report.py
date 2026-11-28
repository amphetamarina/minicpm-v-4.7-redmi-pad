"""Score complete study blocks. Every poker prediction comes from the archived model text."""

# Repository modules live outside the experiment folder.
# ruff: noqa: E402
import argparse
import collections
import csv
import hashlib
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/mnn/poker"))
from benchmark import corner_code
from hand_score import read_list, score
from photo_hands import HANDS
from report import without_list_markup

ANGLE_TRUTH = json.loads((ROOT / "fixtures/angles/hands.json").read_text())


def hand_result(row):
    text = without_list_markup(row["text"])
    cards = read_list(text, corner_code)
    name = row["fixture"]
    truth = HANDS[int(name[5:]) - 1] if name.startswith("photo") else ANGLE_TRUTH[name]
    return len(cards) == 5 and all(cards), score(cards, truth)


def digest(caption):
    return hashlib.sha256(caption.encode()).hexdigest()[:16]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["poker", "speed", "captions", "audit"])
    parser.add_argument("dirs", nargs="+", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    rows = [
        json.loads(line)
        for d in args.dirs
        for f in sorted(d.glob("*.jsonl"))
        for line in f.read_text().splitlines()
    ]
    if not rows:
        parser.error("no completed process blocks")
    output = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    if args.kind == "poker":
        groups = collections.defaultdict(list)
        for r in rows:
            if r["series"] == "quality":
                domain = "marked" if r["fixture"].startswith("photo") else "camera"
                groups[r["variant"], domain, r["layout"]].append(r)
        output.writerow(
            [
                "variant",
                "dataset",
                "input",
                "hands",
                "parsed",
                "exact",
                "cards",
                "under8",
                "exact_under8",
                "median_s",
                "max_s",
                "max_tokens",
            ]
        )
        for key, records in groups.items():
            scores = [hand_result(r) for r in records]
            output.writerow(
                [
                    *key,
                    len(records),
                    sum(int(s[0]) for s in scores),
                    sum(s[1]["exact"] for s in scores),
                    sum(s[1]["matched"] for s in scores),
                    sum(r["seconds"] < 8 for r in records),
                    sum(
                        r["seconds"] < 8 and s[1]["exact"]
                        for s, r in zip(scores, records)
                    ),
                    round(median(r["seconds"] for r in records), 3),
                    round(max(r["seconds"] for r in records), 3),
                    max(r["tokens"] for r in records),
                ]
            )
    elif args.kind == "speed":
        groups = collections.defaultdict(list)
        for r in rows:
            if r["series"] == "sustained" or r["series"].startswith("paired"):
                groups[r["variant"], r["series"], r["fixture"], r["layout"]].append(r)
        output.writerow(
            [
                "variant",
                "series",
                "fixture",
                "layout",
                "n",
                "end_to_end_s",
                "model_s",
                "vision_s",
                "prefill_s",
                "decode_s",
                "max_total_s",
                "max_rss_KiB",
                "min_big_khz",
                "max_battery_C",
                "max_thermal",
            ]
        )
        for key, rs in groups.items():
            times = [
                round(median(r[f] for r in rs), 3)
                for f in ("seconds", "model_s", "vision_s", "prefill_s", "decode_s")
            ]
            telemetry = (
                [
                    max(r["peak_rss_kib"] for r in rs),
                    min(r["big_khz"] for r in rs),
                    max(r["battery_deci_c"] for r in rs) / 10,
                    max(r["thermal_status"] for r in rs),
                ]
                if "big_khz" in rs[0]
                else [""] * 4
            )
            output.writerow(
                [
                    *key,
                    len(rs),
                    *times,
                    round(max(r["seconds"] for r in rs), 3),
                    *telemetry,
                ]
            )
    else:
        rs = [r for r in rows if r["series"].startswith("captions")]
        if args.kind == "captions":
            output.writerow(
                [
                    "fixture",
                    "variant",
                    "seconds",
                    "vision_s",
                    "prompt_tokens",
                    "caption_id",
                    "caption",
                ]
            )
            for r in sorted(rs, key=lambda r: (r["fixture"], r["variant"])):
                output.writerow(
                    [
                        r["fixture"],
                        r["variant"],
                        round(r["seconds"], 3),
                        r["vision_s"],
                        r["prompt_tokens"],
                        digest(r["text"]),
                        " ".join(r["text"].split()),
                    ]
                )
        else:
            if not args.audit:
                parser.error("supply the caption audit TSV")
            with args.audit.open() as f:
                grades = {
                    (r["fixture"], r["caption_id"]): r
                    for r in csv.DictReader(f, delimiter="\t")
                }
            groups = collections.defaultdict(list)
            for r in rs:
                groups[r["variant"]].append(
                    (r, grades[(r["fixture"], digest(r["text"]))])
                )
            output.writerow(
                [
                    "variant",
                    "scenes",
                    "subjects",
                    "material_errors",
                    "median_s",
                    "max_s",
                ]
            )
            for name, group in groups.items():
                output.writerow(
                    [
                        name,
                        len(group),
                        sum(int(g["subject"]) for _, g in group),
                        sum(int(g["material_error"]) for _, g in group),
                        round(median(r["seconds"] for r, _ in group), 3),
                        round(max(r["seconds"] for r, _ in group), 3),
                    ]
                )


if __name__ == "__main__":
    main()
