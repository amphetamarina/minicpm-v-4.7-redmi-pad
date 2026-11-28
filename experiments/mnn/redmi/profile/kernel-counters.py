"""Count sampled events in one complete, byte-verified MNN assembly kernel."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
from pathlib import Path

from elftools.elf.elffile import ELFFile


def code(path):
    with path.open("rb") as f:
        section = ELFFile(f).get_section_by_name(".text")
        return section["sh_addr"], section.data()


def kernel_range(library, obj):
    base, text = code(library)
    _, kernel = code(obj)
    # This .S translation unit defines one complete kernel and its local labels.
    offset = text.find(kernel)
    if offset < 0 or text.find(kernel, offset + 1) >= 0:
        raise ValueError(
            "kernel object must occur exactly once in the measured library"
        )
    return base + offset, base + offset + len(kernel)


def events(path, dso, start, stop):
    total = Counter()
    kernel = Counter()
    expected = {}
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as f:
        for fields in csv.reader(f):
            if not fields:
                continue
            if fields[0].startswith("Event: "):
                name = fields[0].split()[1]
            elif fields[0].startswith("Event count: "):
                expected[name] = int(fields[0].split()[-1])
            elif len(fields) == 5 and fields[0].isdigit():
                _, library, address, period, name = fields
                total[name] += int(period)
                if library == dso and start <= int(address, 0) < stop:
                    kernel[name] += int(period)
    if not expected or dict(total) != expected or not kernel["cpu-cycles:u"]:
        raise ValueError("incomplete raw-period report or wrong DSO")
    return total, kernel


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "report",
        type=Path,
        help="simpleperf --csv --raw-period report, optionally gzipped",
    )
    p.add_argument(
        "library", type=Path, help="exact libMNN.so used to record the profile"
    )
    p.add_argument("object", type=Path, help="the corresponding Unit_FP16.S.o")
    p.add_argument("dso", help="full Android path in simpleperf")
    p.add_argument(
        "windows", type=int, help="number of measured vision calls in the report"
    )
    args = p.parse_args()
    if args.windows < 1:
        p.error("windows must be positive")
    lo, hi = kernel_range(args.library, args.object)
    values, inside = events(args.report, args.dso, lo, hi)
    cycles = values["cpu-cycles:u"]
    print("library_sha256", hashlib.sha256(args.library.read_bytes()).hexdigest())
    print("kernel_address_range", hex(lo), hex(hi))
    print("event\tperiod\tkernel_period\tkernel_percent")
    for name in values:
        print(
            f"{name}\t{values[name]}\t{inside[name]}\t{100 * inside[name] / values[name]:.2f}"
        )
    print("vision_ipc", round(values["instructions:u"] / cycles, 3))
    print(
        "backend_stalls_per_100_cycles",
        round(100 * values["raw-stall-backend:u"] / cycles, 2),
    )
    print(
        "ll_read_miss_events_per_pass",
        round(values["raw-ll-cache-miss-rd:u"] / args.windows),
    )
    print(
        "64B_line_equivalent_GB_per_pass",
        round(64 * values["raw-ll-cache-miss-rd:u"] / (1e9 * args.windows), 3),
    )


if __name__ == "__main__":
    main()
