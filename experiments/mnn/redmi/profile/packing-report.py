"""Sum observed CPU input packing and quantization calls for the vision Q/K/V layers."""

import csv
import gzip
from pathlib import Path
import re
from statistics import median
import sys


def measured(path):
    passes = {}
    pending = None
    repeat = None
    with gzip.open(path, "rt") as log:
        for line in log:
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "begin_repeat":
                repeat = int(fields[1])
                passes[repeat] = []
                pending = None
            if not repeat:
                continue
            if fields[0] == "input_prep":
                if pending is not None:
                    raise ValueError("unmatched quantized convolution")
                pending = list(map(int, fields[1:]))
            if fields[0] == "conv_result":
                name = fields[1]
                if re.match(r"^/[qkv]_proj(?:_|/)", name) or re.match(
                    r"^redmi/qkv/\d+$", name
                ):
                    if pending is None:
                        raise ValueError(f"missing CPU preparation counters for {name}")
                    passes[repeat].append(pending)
                pending = None
    counts = {len(passes[i]) for i in (1, 2, 3)}
    if counts not in ({84}, {28}):
        raise ValueError(f"unexpected Q/K/V projection counts: {counts}")
    sums = [list(map(sum, zip(*passes[i], strict=True))) for i in (1, 2, 3)]
    return [counts.pop(), *[median(s[c] for s in sums) for c in (5, 6, 7, 8)]]


out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
out.writerow(
    [
        "diagnostic",
        "QKV_convolutions",
        "packing_calls",
        "packing_worker_ms",
        "quant_calls",
        "quant_invocation_ms",
    ]
)
for arg in sys.argv[1:]:
    p = Path(arg)
    n, pc, pns, qc, qns = measured(p)
    out.writerow([p.name, n, pc, round(pns / 1e6, 3), qc, round(qns / 1e6, 3)])
