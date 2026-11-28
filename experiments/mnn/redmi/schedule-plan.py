"""Write independent process blocks for the MT6789 phase-split scheduling comparisons."""

import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("fixtures", type=Path)
p.add_argument(
    "--finalists", nargs="+", help="run separate complete scene/card/thermal gates"
)
args = p.parse_args()
variants = []


def add(
    name, workers, rate=50, pin=False, split=False, grain=None, installed="phase2-lib"
):
    env = {}
    if pin:
        env["REDMI_PIN"] = 1
    if split:
        env["REDMI_SPLIT"] = 1
    if grain is not None:
        env["REDMI_TILE_GRAIN"] = grain
    variants.append(
        dict(
            name=name,
            size=448,
            slices=9,
            grammar=True,
            natural_grammar=True,
            workers=workers,
            power="high",
            affinity="c0" if workers == 2 else "",
            libs=installed,
            env=env,
            config={"little_core_rate": rate},
        )
    )


add("sdk2", 2, installed="natural-lib")
add("source2", 2)
add("os8", 8, 100)
for rate in (25, 33, 40, 50, 100):
    add("pin" + str(rate), 8, rate, pin=True)
add("split100", 8, 100, pin=True, split=True)
for grain in (1, 2, 4):
    add("queue" + str(grain), 8, 100, pin=True, split=True, grain=grain)
blocks = []


def block(name, tag, items):
    blocks.append(dict(variant=name, series=tag, items=items))


if args.finalists:
    chosen = set(args.finalists)
    variants = [v for v in variants if v["name"] in chosen]
    if {v["name"] for v in variants} != chosen:
        raise ValueError("unknown variant")
    scenes = [(f.stem, "scene") for f in sorted(args.fixtures.glob("*.png"))]
    cards = [(f"photo{i:02}", "packed") for i in range(1, 11)]
    angles = [(a, "auto") for a in ("fan", "oblique", "overhead", "portrait")]
    for v in variants:
        name = v["name"]
        block(name, "captions", scenes)
        block(name, "quality", cards + angles)
        block(name, "sustained", [("rocket", "scene")] * 10)
else:
    # Replicates use a new process with one excluded warmup. Reverse the order each round.
    for round_no in range(6):
        for v in variants if round_no % 2 == 0 else variants[::-1]:
            block(v["name"], "paired", [("rocket", "scene")])
print(json.dumps(dict(variants=variants, blocks=blocks), indent=2))
