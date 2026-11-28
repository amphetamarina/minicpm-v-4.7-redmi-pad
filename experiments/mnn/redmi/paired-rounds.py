"""Compare each variant with its concurrent reference in each forward or reverse round."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("--control", default="source2")
    args = p.parse_args()
    plan = json.loads(args.plan.read_text())
    names = [v["name"] for v in plan["variants"]]
    batches = list(plan["blocks"])
    if len(batches) % len(names) or args.control not in names:
        raise ValueError("incomplete paired-round plan")
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(
        [
            "variant",
            "rounds",
            "faster_rounds",
            "median_total_gain_pct",
            "smallest_total_gain_pct",
            "largest_total_gain_pct",
            "median_vision_gain_pct",
        ]
    )
    gains = {name: [] for name in names}
    for start in range(0, len(batches), len(names)):
        current = {}
        for i, b in enumerate(batches[start : start + len(names)], start):
            name, tag = b["variant"], b["series"]
            if tag != "paired" or len(b["items"]) != 1 or name in current:
                raise ValueError(
                    "each round needs one matched timed request per variant"
                )
            (row,) = (
                json.loads(line)
                for line in (args.results / f"{i:03d}-{name}-{tag}.jsonl")
                .read_text()
                .splitlines()
            )
            if (
                row["variant"] != name
                or [row["fixture"], row["layout"]] != b["items"][0]
            ):
                raise ValueError("mismatched result")
            current[name] = row
        ref = current[args.control]
        for name in names:
            r = current[name]
            if (r["fixture"], r["layout"]) != (ref["fixture"], ref["layout"]):
                raise ValueError("input differs from the reference")
            gains[name].append(
                tuple(100 * (1 - r[k] / ref[k]) for k in ("seconds", "vision_s"))
            )
    for name, pairs in gains.items():
        total, vision = zip(*pairs, strict=True)
        out.writerow(
            [
                name,
                len(pairs),
                sum(x > 0 for x in total),
                round(median(total), 2),
                round(min(total), 2),
                round(max(total), 2),
                round(median(vision), 2),
            ]
        )


if __name__ == "__main__":
    main()
