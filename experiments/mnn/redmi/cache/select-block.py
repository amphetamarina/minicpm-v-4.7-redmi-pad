"""Select the fastest measured channel block for the follow-up hardware profile."""

import argparse
import csv
import hashlib
import io
import subprocess
import sys
from collections import defaultdict
import json
from pathlib import Path
from statistics import median

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("measurements", type=Path)
p.add_argument("variants", type=Path)
p.add_argument(
    "--audit",
    action="append",
    type=Path,
    default=[],
    help="additional reviewed fixture and caption hash judgments",
)
args = p.parse_args()
redmi = Path(__file__).resolve().parent.parent
reviews = {}
for path in [redmi.parents[2] / "results/redmi-policy/caption-audit.tsv", *args.audit]:
    with path.open() as f:
        for r in csv.DictReader(f, delimiter="\t"):
            reviews[r["fixture"], r["caption_id"]] = (
                int(r["subject"]),
                int(r["material_error"]),
            )
hand_report = subprocess.check_output(
    [sys.executable, str(redmi / "check-hands.py"), str(args.measurements / "gates")],
    text=True,
)
hand_scores = defaultdict(dict)
for row in csv.DictReader(io.StringIO(hand_report), delimiter="\t"):
    hand_scores[row["variant"]][row["dataset"], row["input"]] = (
        int(row["parsed"]),
        int(row["exact"]),
        int(row["cards"]),
    )

variants = {v["name"]: v for v in json.loads(args.variants.read_text())}
sets = defaultdict(dict)
for folder, tag in (
    ("paired", "paired"),
    ("gates", "sustained"),
    ("gates", "quality"),
    ("gates", "captions"),
):
    for f in sorted((args.measurements / folder).glob(f"*-{tag}.jsonl")):
        rows = [json.loads(line) for line in f.read_text().splitlines()]
        sets[rows[0]["variant"]].setdefault(tag, []).extend(rows)


def med(n, t, k):
    return median(r[k] for r in sets[n][t])


def caption_scores(name):
    subjects, errors = 0, 0
    for r in sets[name]["captions"]:
        key = r["fixture"], hashlib.sha256(r["text"].encode()).hexdigest()[:16]
        if key not in reviews:
            raise ValueError(f"review the caption for {key} and pass --audit")
        subject, error = reviews[key]
        subjects += subject
        errors += error
    return subjects, errors


for n in variants:
    if [len(sets[n][t]) for t in ("paired", "sustained", "quality", "captions")] != [
        6,
        10,
        14,
        18,
    ]:
        raise ValueError(f"incomplete measured cohort for {n}")
eligible = [n for n, v in variants.items() if "REDMI_OC_BLOCK" in v.get("env", {})]
# Profile the best actual blocked run even when every block regresses.
profile = min(eligible, key=lambda n: med(n, "sustained", "vision_s"))
control = "source2"
winners = [
    n
    for n in eligible
    if all(
        med(n, t, k) < med(control, t, k)
        for t in ("paired", "sustained")
        for k in ("vision_s", "seconds")
    )
    and hand_scores[n] == hand_scores[control]
    and caption_scores(n)[0] >= caption_scores(control)[0]
    and caption_scores(n)[1] <= caption_scores(control)[1]
    and all(r["thermal_status"] == 0 for r in sets[n]["sustained"])
]
keep = (
    min(winners, key=lambda n: med(n, "sustained", "seconds")) if winners else control
)
print(json.dumps({"profile": variants[profile], "base": variants[keep]}, indent=2))
