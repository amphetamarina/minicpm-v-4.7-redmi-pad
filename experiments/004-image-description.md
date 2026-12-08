# 004 — Time a single ordinary image description

**Status.** Kept: the primary inference benchmark.
**Headline.** At 448 px the tiled kernel saved 2.88 s per complete request (22.32 → 19.45 s, 12.9%).
**Raw results.** [448 reference](../results/rocket/448-ref.jsonl) · [448 tiled](../results/rocket/448-tile.jsonl) · [336 reference](../results/rocket/336-ref.jsonl) · [336 tiled](../results/rocket/336-tile.jsonl)

The primary input is one public-domain SpaceX photograph of a rocket standing upright on a lit launch pad at dusk. It measures work before and after the first output token with a semantic check a person can make at a glance. Keep the main comparison at **448 pixels wide**. Use 336 only as a separate workload comparison. [Fixture](../fixtures/rocket.jpg) · [Original SpaceX photo](https://www.flickr.com/photos/spacexphotos/16511594820/) · [Source and attribution in scikit-image](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/_fetchers.py)

The prompt is **“Describe the main subject and its surroundings in one short sentence.”** A useful caption should identify the upright rocket, the launch-site structures and lights, and avoid inventing a liftoff. Load the same CPU model once per configuration, then send the same image three times with temperature zero, thinking off, prompt caching disabled and a 64-token output cap. Median client request time includes transport and the complete answer. Model startup and host resizing happen before the timed requests. The two implementations can generate different token counts. Prompt time is the better measure of the vision change.

```sh
experiments/arm-kernel/build.sh tile
python3 benchmark.py image-description
python3 benchmark.py image-description --experiment-backend tile
```

The CPU trace showed 560 image positions before the early merge and 140 afterwards at 448 pixels. The opt-in [4×4 kernel](arm-kernel/tile.c) handles those two sizes. Host code, scene, prompt, model weights, thread count and server settings are identical between the timed stock and candidate runs at each width. The stage probe runs separately. Its graph times are nested inside batch encoding, so do not add those timings together.

## Measured on the Redmi Pad 2

| Upload width | Backend | Prompt processing | Answer generation | Complete request |
|---|---|---:|---:|---:|
| 448 px | [ref](../results/rocket/448-ref.jsonl) | 20.94 s | 1.30 s | 22.32 s |
| 448 px | [tile](../results/rocket/448-tile.jsonl) | 18.07 s | 1.30 s | 19.45 s |
| 336 px | [ref](../results/rocket/336-ref.jsonl) | 7.26 s | 1.22 s | 8.56 s |
| 336 px | [tile](../results/rocket/336-tile.jsonl) | 6.30 s | 1.40 s | 7.76 s |

At 448 px the optimized caption identifies the upright rocket between illuminated lattice towers under a dark sky. Both 448 px captions agree on the main visible facts. At 336 px the stock caption calls the towers cranes. None of the captions claims the rocket is lifting off. These are three repeated requests per configuration on one photo. General image quality requires other scenes.

At fixed input size the new kernel saved 2.88 s per complete request (12.9%). The [448 px trace](../results/rocket/448-stages.tsv) recorded three synchronous vision graphs per request. The [336 px trace](../results/rocket/336-stages.tsv) recorded one. Lower input resolution changed the workload independently of the kernel.
