"""Group exclusive MNN operator callback timings across the measured vision calls."""

from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path
import re
from statistics import median
import sys


def group(kind, name):
    if kind == "Convolution":
        for label, pattern in (
            ("Q/K/V projections", r"^/[qkv]_proj"),
            ("attention output projection", r"^/out_proj"),
            ("FFN up", r"^/mlp/fc1"),
            ("FFN down", r"^/mlp/fc2"),
            ("intermediate merger", r"^/linear_[12]"),
            ("final merger", r"^/mlp\.0/linear_"),
        ):
            if re.search(pattern, name):
                return label
        return "other convolution"
    if name.startswith(("/mlp/activation_fn", "/act/")):
        return "expanded GELU"
    return kind


path = Path(sys.argv[1])
with gzip.open(path, "rt") as f:
    runs = defaultdict(Counter)
    for r in csv.DictReader(f, delimiter="\t"):
        runs[int(r["repeat"])][group(r["type"], r["operator"])] += int(r["ns"])
if set(runs) != {1, 2, 3}:
    raise ValueError("expected three measured requests")
total = median(sum(c.values()) for c in runs.values())
print("operators\tmedian_ms\tpercent_of_timed_operators")
for g in sorted(runs[1], key=lambda k: -runs[1][k]):
    m = median(c[g] for c in runs.values())
    print(f"{g}\t{m / 1e6:.2f}\t{100 * m / total:.2f}")
