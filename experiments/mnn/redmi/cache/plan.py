"""Write a counterbalanced screen or an acceptance suite for named Redmi CPU builds."""

import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("scenes", type=Path)
p.add_argument(
    "variants",
    type=Path,
    help="JSON list of library and optional graph/block overrides",
)
p.add_argument("--gates", action="store_true")
p.add_argument(
    "--whole-photos",
    action="store_true",
    help="also verify all ten uncropped hand photos",
)
p.add_argument("--rounds", type=int, default=6, help="number of alternating timing rounds")
args = p.parse_args()
if args.rounds < 1:
    p.error("--rounds must be positive")
variants = []
for spec in json.loads(args.variants.read_text()):
    v = dict(
        size=448,
        slices=9,
        grammar=True,
        natural_grammar=True,
        workers=2,
        affinity="c0",
        power="high",
        libs="phase2-lib",
    )
    v.update(spec)
    variants.append(v)
names = [v["name"] for v in variants]
if len(set(names)) != len(names):
    p.error("duplicate variant")


def block(name, tag, items):
    return dict(variant=name, series=tag, items=items)


if args.gates:
    scenes = [(f.stem, "scene") for f in sorted(args.scenes.glob("*.png"))]
    if len(scenes) != 18:
        p.error("expected all 18 scene inputs")
    hands = [(f"photo{i:02}", "packed") for i in range(1, 11)]
    if args.whole_photos:
        hands += [(f"photo{i:02}", "whole") for i in range(1, 11)]
    angles = [(i, "auto") for i in ("fan", "oblique", "overhead", "portrait")]
    blocks = [
        block(n, t, items)
        for n in names
        for t, items in (
            ("captions", scenes),
            ("quality", hands + angles),
            ("sustained", [("rocket", "scene")] * 10),
        )
    ]
else:
    blocks = [
        block(n, "paired", [("rocket", "scene")])
        for i in range(args.rounds)
        for n in (names if i % 2 == 0 else reversed(names))
    ]
print(json.dumps(dict(variants=variants, blocks=blocks), indent=2))
