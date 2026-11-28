"""Attribute recorded vision cycles to the two byte-matched kernels on each CPU cluster."""
from collections import Counter
import csv
import gzip
import importlib.util
from pathlib import Path
import sys

folder, library, objects = map(Path, sys.argv[1:])
module_file = Path(__file__).resolve().parents[1] / "profile/kernel-counters.py"
spec = importlib.util.spec_from_file_location("kernel_counters", module_file)
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)
ranges = {core: profile.kernel_range(library, objects / ("Redmi_" + core + ".S.o")) for core in ("a55", "a76")}
with (folder / "by-cluster.tsv").open("w") as target:
    out = csv.writer(target, delimiter="\t", lineterminator="\n")
    out.writerow(("cpu_ids", "vision_cycles", "a55_kernel_cycles", "a76_kernel_cycles"))
    for cluster, expected in (("0-5", "a55"), ("6-7", "a76")):
        counts = Counter()
        with gzip.open(folder / (cluster + ".csv.gz"), "rt") as f:
            for row in csv.reader(f):
                if len(row) != 5 or not row[0].isdigit() or row[-1] != "cpu-cycles:u":
                    continue
                _, dso, address, period, _ = row
                counts["total"] += int(period)
                if dso != "/data/local/tmp/poker-mnn/asm-lib/libMNN.so":
                    continue
                for core, (start, end) in ranges.items():
                    if start <= int(address, 0) < end:
                        counts[core] += int(period)
        if not counts[expected]:
            raise ValueError(f"no samples for the {expected} kernel on {cluster}")
        out.writerow((cluster, counts["total"], counts["a55"], counts["a76"]))
