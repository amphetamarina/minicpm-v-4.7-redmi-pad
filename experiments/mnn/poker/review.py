"""Verify the manual reading against the archived answer text, then score it."""

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path
from statistics import median

from report import ROOT, archive, load, score


def answer_hash(row):
    # Preserve line breaks and keep distinct requests apart.
    text = "\x00".join(a["text"] for a in row["answers"])
    return hashlib.sha256(text.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotations", type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    with args.annotations.open() as data:
        for row in csv.DictReader(data, delimiter="\t"):
            groups[row["run"], row["mode"]].append(row)
    print("run\tmode\texact_of_10\tcards_of_50\tmedian_s\texact_under_8s")
    for (run, mode), annotations in groups.items():
        raw = (
            archive(mode)
            if run == "llama.cpp"
            else load(ROOT / "results/mnn-poker" / (run + ".jsonl"))
        )
        fixtures = {
            r["fixture"]: r
            for r in raw
            if r.get("mode", "whole")
            in (mode, "pack-indices" if mode == "packed" else mode)
        }
        if sorted(a["fixture"] for a in annotations) != [
            f"photo{i:02}" for i in range(1, 11)
        ]:
            raise ValueError("expected exactly ten distinct reviewed answers")
        exact = matches = under_eight = 0
        times = []
        for annotation in annotations:
            record = fixtures[annotation["fixture"]]
            if answer_hash(record) != annotation["sha256"]:
                raise ValueError("review does not match archived text")
            result = score(annotation["reported_cards"].split(), record["expected"])
            elapsed = record.get("total_seconds", record["request_seconds"])
            times.append(elapsed)
            exact += result["exact"]
            matches += result["matched"]
            under_eight += result["exact"] and elapsed < 8
        print(run, mode, exact, matches, f"{median(times):.3f}", under_eight, sep="\t")


if __name__ == "__main__":
    main()
