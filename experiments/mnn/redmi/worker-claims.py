"""Check actual MNN queue claims from the separate instrumented Android process."""

import argparse
from collections import defaultdict
import csv
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    records = defaultdict(list)
    repeat = 0
    for line in args.log.read_text().splitlines():
        fields = line.split()
        if fields[:1] == ["phase_ns"]:
            if int(fields[1]) != repeat:
                raise ValueError("out-of-order request marker")
            repeat += 1
        if fields[:1] != ["claimed"]:
            continue
        if len(fields) != 13 or fields[1] not in {"positions", "channels"}:
            raise ValueError(f"invalid claim record: {line}")
        cin, cout, plane, *workers = map(int, fields[2:])
        if min(workers) < 0 or sum(workers) == 0:
            raise ValueError(f"invalid worker counts: {line}")
        if repeat > 0:
            records[fields[1], cin, cout, plane].append(workers)
    if repeat < 2 or not records:
        raise ValueError("warmup and complete measured requests are required")
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(
        [
            "units",
            "in_channels",
            "out_channels",
            "positions",
            "calls",
            "units_per_call",
            *[f"cpu{i}" for i in (6, 7, 0, 1, 2, 3, 4, 5)],
            "big_to_little_per_worker",
        ]
    )
    for shape, layers in sorted(records.items()):
        counts = {sum(layer) for layer in layers}
        if len(counts) != 1:
            raise ValueError(f"inconsistent output coverage for {shape}: {counts}")
        totals = [sum(column) for column in zip(*layers, strict=True)]
        big = sum(totals[:2])
        little = sum(totals[2:])
        ratio = f"{(big / 2) / (little / 6):.3f}" if little else ""
        out.writerow([*shape, len(layers), counts.pop(), *totals, ratio])


if __name__ == "__main__":
    main()
