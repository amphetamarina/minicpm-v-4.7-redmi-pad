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
    present = {
        fixture
        for block in base["blocks"]
        if block["variant"] == v["name"] and block["series"] == "captions"
        for fixture, _ in block["items"]
    }
    missing = [
        (name, "scene") for name in ("street", "street-dark") if name not in present
    ]
    if v["name"] not in ("free", "natural") and missing:
        add(v["name"], "captions-extra", missing)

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
# The canonical grammar lost recognition even when every prediction parsed.
# Repeat the resolution/layout comparison using the more permissive five-line grammar.
sizes = (448, 392, 364, 336)
for size in sizes:
    name = f"natural{size}"
    variants.append(dict(natural, name=name, size=size, slices=1))
    layouts = ["packed", "whole"] + (["grid"] if size in (392, 336) else [])
    add(
        name,
        "quality",
        [
            (f"photo{i:02}", layout)
            for i in range(1, 11)
            for layout in (layouts if i % 2 else layouts[::-1])
        ]
        + [(a, "auto") for a in angles],
    )
for repeat in range(2):
    for size in sizes if repeat == 0 else sizes[::-1]:
        name = f"natural{size}"
        layouts = ["packed", "grid"] if size in (392, 336) else ["packed"]
        for layout in layouts if repeat == 0 else layouts[::-1]:
            add(name, "paired-layout", [("photo01", layout)] * 3)
for size in sizes:
    for layout in ["packed", "grid"] if size in (392, 336) else ["packed"]:
        add(f"natural{size}", "sustained", [("photo01", layout)] * 10)
print(json.dumps(dict(variants=variants, blocks=blocks), indent=2))
