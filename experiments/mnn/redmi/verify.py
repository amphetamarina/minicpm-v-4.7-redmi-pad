"""Check archived Android outputs against the planned process blocks and acceptance criteria."""

import argparse
import collections
import json
import math
from pathlib import Path
from statistics import median


def verify_matrix(plan_path, directory):
    """Verify membership, order and finite timing without accepting interrupted blocks."""
    plan = json.loads(plan_path.read_text())
    seen = set()
    count = 0
    for index, block in enumerate(plan["blocks"]):
        name, series = block["variant"], block["series"]
        path = directory / f"{index:03d}-{name}-{series}.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        items = [[row["fixture"], row["layout"]] for row in rows]
        if items != block["items"]:
            raise ValueError(f"{path}: wrong fixture sequence or number of records")
        for row in rows:
            if (
                row["variant"] != name
                or row["series"] != series
                or not row["text"].strip()
            ):
                raise ValueError(f"{path}: missing reply or wrong run identity")
            for metric in ("seconds", "model_s", "vision_s", "prefill_s", "decode_s"):
                if not math.isfinite(row[metric]) or row[metric] <= 0:
                    raise ValueError(f"{path}: invalid {metric}")
            if row["vision_s"] > row["seconds"] or row["tokens"] < 1:
                raise ValueError(f"{path}: invalid request boundaries")
            if series == "sustained":
                if len(rows) < 10 or not all(
                    k in row
                    for k in (
                        "little_khz",
                        "big_khz",
                        "peak_rss_kib",
                        "thermal_status",
                        "battery_deci_c",
                    )
                ):
                    raise ValueError(f"{path}: incomplete sustained telemetry")
        count += len(rows)
        seen.add(path.name)
    extras = sorted(p.name for p in directory.glob("*.jsonl") if p.name not in seen)
    if extras or list(directory.glob("*.partial")):
        raise ValueError(f"{directory}: unexpected or partial outputs: {extras}")
    print(
        f"{directory}: verified {len(seen)} completed process blocks, {count} measured requests"
    )


def gate(directory, control):
    rows = collections.defaultdict(list)
    for path in directory.glob("*-sustained.jsonl"):
        values = [json.loads(line) for line in path.read_text().splitlines()]
        for row in values:
            if row["fixture"] == "rocket" and row["layout"] == "scene":
                rows[row["variant"]].append(row)
    if control not in rows:
        raise ValueError("missing simultaneous two-worker reference")
    print(
        "variant\tn\tvision_s\tend_to_end_s\tdecode_ms_per_token\tvision_gain_pct\ttotal_gain_pct\tthermal_status_max\tspeed_gate"
    )

    def metrics(values):
        if len(values) < 10:
            raise ValueError("incomplete sustained gate")
        # The first emitted token belongs to prefill. Compare decode using generated length too.
        return [median(r[key] for r in values) for key in ("vision_s", "seconds")] + [
            median(r["decode_s"] * 1000 / max(1, r["tokens"] - 1) for r in values)
        ]

    v0, t0, d0 = metrics(rows[control])
    for name, values in rows.items():
        v, t, d = metrics(values)
        status = max(r["thermal_status"] for r in values)
        vg, tg = 100 * (1 - v / v0), 100 * (1 - t / t0)
        speed_gate = vg >= 15 and tg >= 15 and d <= d0 and status == 0
        print(
            f"{name}\t{len(values)}\t{v:.3f}\t{t:.3f}\t{d:.2f}\t{vg:.1f}\t{tg:.1f}\t{status}\t{speed_gate}"
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    check = sub.add_parser("matrix")
    check.add_argument("plan", type=Path)
    check.add_argument("directory", type=Path)
    speed = sub.add_parser("schedule")
    speed.add_argument("directory", type=Path)
    speed.add_argument("--control", default="source2")
    args = p.parse_args()
    if args.command == "matrix":
        verify_matrix(args.plan, args.directory)
    else:
        gate(args.directory, args.control)


if __name__ == "__main__":
    main()
