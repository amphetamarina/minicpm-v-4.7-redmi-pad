"""Summarize active-clock samples within measured requests and exclude model startup and warmup."""
import csv
from pathlib import Path
import sys

root = Path(sys.argv[1])
write = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
write.writerow(("block", "repeat", "caption_s", "vision_s", "after_first_ms_per_token", "vision_big_peak_samples", "vision_samples", "decode_big_peak_samples", "decode_samples", "all_little_peak_samples", "all_samples"))
texts = set()
expected = {"1-Awake", "2-Asleep", "3-Asleep", "4-Awake"}
if not all((root / (name + ".tsv")).is_file() for name in expected):
    raise ValueError("missing one or more display blocks")
for prefix in sorted(root.glob("*.tsv")):
    if prefix.stem not in ("1-Awake", "2-Asleep", "3-Asleep", "4-Awake"):
        continue
    rows = list(csv.DictReader(prefix.open(), delimiter="\t"))
    if len(rows) != 4: raise ValueError(f"incomplete block {prefix}")
    clocks = [tuple(map(int, line.split())) for line in prefix.with_suffix(".clocks").read_text().splitlines()[1:]]
    phases = {int(t[1]):tuple(map(int, t[2:])) for t in (line.split() for line in prefix.with_suffix(".stats").read_text().splitlines()) if t[:1] == ["phase_ns"]}
    for row in rows[1:]:
        rep = int(row["repeat"])
        start, encoded, stop = phases[rep]
        first = start + int(float(row["first_text_s"]) * 1e9)
        total = [c for c in clocks if start <= c[0] < stop]
        vision = [c for c in total if c[0] < encoded]
        decode = [c for c in total if c[0] >= first]
        if not vision or not decode: raise ValueError("missing active-stage clocks")
        text = row["caption"]
        texts.add(text)
        ms = 1000 * (float(row["seconds"])-float(row["first_text_s"])) / (int(row["generated_tokens"])-1)
        write.writerow((prefix.stem, rep, row["seconds"], row["vision_s"], f"{ms:.2f}", sum(c[2]==2200000 for c in vision), len(vision), sum(c[2]==2200000 for c in decode), len(decode), sum(c[1]==2000000 for c in total), len(total)))
if len(texts) != 1: raise ValueError("caption mismatch between power conditions")
