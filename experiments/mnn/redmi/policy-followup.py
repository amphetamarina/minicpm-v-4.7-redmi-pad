"""Compare natural list formatting with the fixed grammar and camera routing."""

import json
from pathlib import Path
import sys

base = json.loads(Path(sys.argv[1]).read_text())
variants = base["variants"].copy()
natural = dict(
    next(v for v in variants if v["name"] == "native"),
    name="natural",
    libs="natural-lib",
    config={"natural_card_grammar": True},
)
variants.append(natural)
angles = ["fan", "oblique", "overhead", "portrait"]
blocks = []


def add(name, series, items):
    blocks.append(dict(variant=name, series=series, items=items))


for v in variants:
    if v["name"] not in ("free", "natural"):
        add(
            v["name"],
            "captions-extra",
            [(name, "scene") for name in ("street", "street-dark")],
        )
add(
    "natural",
    "quality",
    [(f"photo{i:02}", layout) for i in range(1, 11) for layout in ("packed", "whole")]
    + [(name, layout) for name in angles for layout in ("auto", "whole")],
)
for i in range(6):
    order = ("native", "natural") if i % 2 == 0 else ("natural", "native")
    for name in order:
        add(name, "paired-grammar", [("photo07", "packed")])
    for layout in ("whole", "auto") if i % 2 == 0 else ("auto", "whole"):
        add("natural", "paired-angle", [("oblique", layout), ("fan", layout)])
add("natural", "sustained", [("photo01", "packed")] * 10)
for layout in ("auto", "whole"):
    add("natural", "sustained", [("oblique", layout)] * 10)
print(json.dumps(dict(variants=variants, blocks=blocks), indent=2))
