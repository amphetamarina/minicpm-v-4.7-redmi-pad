"""Generate the Phase 1 experiment matrix; reverse process order for the second block."""

import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("fixtures", type=Path)
parser.add_argument(
    "--street-in-followup",
    action="store_true",
    help="reconstruct the original 16+2 scene split",
)
args = parser.parse_args()
scenes = sorted(f.stem for f in args.fixtures.glob("*.png"))
if args.street_in_followup:
    scenes = [name for name in scenes if name not in {"street", "street-dark"}]
if not 16 <= len(scenes) <= 20:
    raise ValueError("expected 16 to 20 scene images")
photos = [f"photo{i:02}" for i in range(1, 11)]
angles = ["fan", "oblique", "overhead", "portrait"]
variants = [
    dict(name=name, size=size, slices=cap, grammar=grammar)
    for name, size, cap, grammar in [
        ("free", 448, 9, False),
        ("native", 448, 9, True),
        ("cap448", 448, 1, True),
        ("one392", 392, 1, True),
        ("one364", 364, 1, True),
        ("one336", 336, 1, True),
    ]
]
blocks = []


def add(v, series, items):
    blocks.append(dict(variant=v, series=series, items=items))


for v in variants:
    name = v["name"]
    layouts = ["packed", "whole"] + (["grid"] if v["size"] in (336, 392) else [])
    add(
        name,
        "quality",
        [
            (p, layout)
            for i, p in enumerate(photos)
            for layout in (layouts if i % 2 == 0 else layouts[::-1])
        ]
        + [(p, layout) for p in angles for layout in ("auto", "whole")],
    )
    if name != "free":
        add(name, "captions", [(s, "scene") for s in scenes])
for order in (variants, variants[::-1]):
    for v in order:
        name = v["name"]
        if name in ("free", "native"):
            add(name, "paired-cards", [("photo07", "packed")] * 3)
        if name != "free":
            add(name, "paired-scenes", [("rocket", "scene")] * 3)
        if v["size"] in (336, 392):
            for layout in (
                ["packed", "grid"] if order is variants else ["grid", "packed"]
            ):
                add(name, "paired-" + layout, [("photo01", layout)] * 3)
for v in variants:
    name = v["name"]
    if name in ("free", "native"):
        add(name, "sustained", [("photo01", "packed")] * 10)
    if name != "free":
        add(name, "sustained", [("rocket", "scene")] * 10)
    if v["size"] in (336, 392):
        for layout in ("packed", "grid"):
            add(name, "sustained", [("photo01", layout)] * 10)
print(json.dumps(dict(variants=variants, blocks=blocks), indent=2))
