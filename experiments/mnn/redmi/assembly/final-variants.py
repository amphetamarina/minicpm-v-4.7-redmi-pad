"""Select the final one-view 448 candidates from the matched assembly screen."""

import csv
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1])
rows = list(csv.DictReader((folder / "paired.tsv").open(), delimiter="\t"))
specs = {r["name"]: r for r in json.loads((folder / "variants.json").read_text())}
# The stock queue has already been checked with the original Phase 2 binaries.
# Adopt a new assembly path only if both latency boundaries improve consistently.
better = [
    r
    for r in rows
    if r["variant"] != "asmStock"
    and int(r["rounds"]) == 6
    and int(r["faster_rounds"]) == 6
    and float(r["median_vision_gain_pct"]) > 0
    and float(r["median_total_gain_pct"]) > 0
]
queue = dict(specs["asmStock"], name="queue448", libs="phase2-lib", slices=1)
queue["env"] = {k: v for k, v in queue["env"].items() if k != "REDMI_ASM_MODE"}
fast = dict(queue)
if better:
    selected = max(better, key=lambda r: float(r["median_total_gain_pct"]))["variant"]
    fast = dict(specs[selected], slices=1)
fast.update(
    name="final448", config={**fast["config"], "visual_model": "visual-gelu.mnn"}
)
print(
    json.dumps(
        [dict(name="reference448", libs="phase2-lib", slices=1), queue, fast], indent=2
    )
)
