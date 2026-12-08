# Repository map

Where things live, and which scripts depend on which.

## Top level

| Path | What it is |
|---|---|
| `benchmark.py` | The tablet benchmark CLI. Starts and stops the Android server, forwards the ADB port and dispatches suites. Also defines the card parser and the HTTP request helper that the experiment scripts import. |
| `prepare.sh` | Installs the pinned runner and weights, and converts projector variants on the tablet. |
| `baseline.sh` | The original fresh-process baseline with the 4× projector. |
| `hand_score.py` | Order-independent hand scoring and English card-list parsing. |
| `hand_prompts.py` | Prompt variants and four held-out hands for the prompt suite. |
| `photo_hands.py` | The ten marked hands, the FFmpeg image helper and the whole-photo suite. |
| `describe_hands.py` | Open-ended description prompts and the description suites. |
| `unordered_hands.py` | Hand-marked corner coordinates, crop and region filters, and the index-layout suites. |
| `growing.py` | A small PNG encoder, frame rendering, and the unchanged-region reuse and grid suites. |
| `selective.py` | The color-conflict retry suite. |
| `decoding.py` | The thinking and temperature comparison. |
| `angle_hands.py` | The camera-angle suite comparing whole photos with detected corners. |
| `auto_corners.py` | The OpenCV card detector. Also a standalone CLI that writes crops and an overlay. |
| `fixtures/` | Input images: card corners, rows, ten marked hands, four camera angles, the rocket and eight scenes. |
| `results/` | Archived JSONL responses, TSV summaries, profiles and hashes. |
| `experiments/` | One Markdown note per experiment plus the runnable code for each. |
| `docs/` | Reproduction details, this map, the glossary, the progress timeline and dated session notes. |

## Root module dependencies

| Module | Imports from the root | Imported by |
|---|---|---|
| `benchmark.py` | `hand_prompts` | `experiments/mnn/redmi/study.py`, `experiments/mnn/poker/run.py`, `experiments/mnn/redmi/report.py` (for `corner_code`) |
| `hand_score.py` | — | `photo_hands`, `describe_hands`, `unordered_hands`, `angle_hands`, experiments |
| `hand_prompts.py` | — | `benchmark`, `photo_hands`, `unordered_hands` |
| `photo_hands.py` | `hand_prompts`, `hand_score` | `describe_hands`, `unordered_hands`, experiments |
| `describe_hands.py` | `photo_hands`, `hand_score` | `unordered_hands`, `angle_hands`, experiments |
| `unordered_hands.py` | `describe_hands`, `hand_score`, `hand_prompts`, `photo_hands` | experiments |
| `growing.py` | — | `selective` |
| `selective.py` | `growing` | — |
| `decoding.py` | — | — |
| `angle_hands.py` | `auto_corners`, `describe_hands`, `hand_score` | — |
| `auto_corners.py` | — | `angle_hands`, experiments |

The dependency is one-directional: root modules never import from `experiments/`. Experiment scripts reach the root with `sys.path.insert(...)`, which is why some of them carry `# noqa: E402`.

## `experiments/`

| Path | What it is |
|---|---|
| `001-…` to `019-…` | One Markdown note per experiment, indexed in [experiments/README.md](../experiments/README.md). |
| `arm-kernel/` | C preload shims (stage timers, node trace, NEON dot, tiled projection, checker) and their build scripts. |
| `mnn/configure.py` | Writes benchmark configs for the published MNN export. |
| `mnn/caption.cpp` | On-device caption reader. |
| `mnn/scenes.py`, `mnn/scene-run.sh` | Scene inputs and the shell runner. |
| `mnn/sustain.sh`, `mnn/profile.sh`, `mnn/placement.sh` | On-device sustained sampling, profiling and worker-placement scripts. |
| `mnn/scheduling/` | Little-core rate frontend build and run. |
| `mnn/poker/` | Five-card reader (`reader.cpp`), run script and reports. |
| `mnn/redmi/` | Redmi study runner (`study.py`), plans, reports, verifiers, graph tools and assembly work. |
| `mnn/vision-q4/` | Four-bit vision conversion and checks. |
| `padded-projector/` | Padded feed-forward weight preparation. |

## `results/`

Results mirror the experiment that produced them (`rocket/`, `padded/`, `mnn-cpu/`, `redmi-cache/`, `redmi-policy/`, `redmi-scheduling/`, …). Raw model replies are JSONL, summaries are TSV, and profiles keep their original `.perf`, `.csv.gz` and `.stats` files. Each experiment note links the exact files it discusses.
