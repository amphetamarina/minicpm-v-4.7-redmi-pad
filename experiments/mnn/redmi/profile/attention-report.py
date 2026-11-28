"""Group explicit attention math and surrounding layout work in real MNN vision callbacks."""
from collections import Counter, defaultdict
import csv
import gzip
from pathlib import Path
import re
from statistics import median
import sys

out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
out.writerow(("profile", "operation_group", "calls_per_pass", "median_ms"))
for path in map(Path, sys.argv[1:]):
    times = defaultdict(Counter)
    counts = defaultdict(Counter)
    with gzip.open(path, "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            kind, op = row["type"], row["operator"]
            groups = []
            if kind in {"While","Softmax","Raster"}:
                groups.append("all While + Softmax + Raster")
            if kind == "While" and re.fullmatch(r"/MatMul(?:_\d+)?_output_0",op):
                groups.append("attention score and value matmuls")
            if kind == "Softmax" and op.startswith("/Softmax"):
                groups.append("attention softmax")
            if kind == "Raster":
                groups.append("all Raster")
                if op.startswith("/MatMul"):
                    groups.append("matmul input Raster")
            if kind == "Convolution" and (re.match(r"^/[qkv]_proj",op) or op.startswith("redmi/qkv/")):
                groups.append("QKV convolution")
            for key in groups:
                times[key][row["repeat"]] += int(row["ns"])
                counts[key][row["repeat"]] += 1
    for key in times:
        if len(times[key]) != 3 or len(set(counts[key].values())) != 1:
            raise ValueError(f"unstable operator counts: {path} {key}")
        out.writerow((path.name,key,next(iter(counts[key].values())),f"{median(times[key].values())/1e6:.2f}"))
