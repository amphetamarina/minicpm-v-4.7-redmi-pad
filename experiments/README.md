# Optimization experiments

Use one Markdown note per experiment. Start with the hypothesis and control. After the run, link the raw measurements, record the device and runtime settings, compare input processing, end-to-end latency and the visible facts in the description, and explain what to keep or discard. Keep unsuccessful trials here too.

| Experiment | Status |
|---|---|
| [001 — Profile the image request on the Redmi](001-profile-image-request.md) | Measured. One repeated vision-layer multiply took 2.81 s in the traced photo. |
| [002 — Widen and multiply in Arm registers](002-neon-dot.md) | Measured. Small whole-request gain on ten photos. |
| [003 — Tile the repeated vision projection](003-tiled-projection.md) | Measured. 7.53 s whole-photo request median on the first comparison. |
| [004 — Describe a rocket photo](004-image-description.md) | Primary inference benchmark. At fixed 448 px, 22.32 s stock and 19.45 s with the tiled kernel. |
| [005 — Use one overview for a scene caption](005-overview.md) | 7.62 s with a useful caption at the 336 overview setting. |
| [006 — Change weight representation and image sizing](006-projector.md) | Padded Q8 takes 16.25 s on three views and 4.89 s with one smaller overview. Native 448 takes 16.16 s on the original weights. |
| [007 — Audit the proposed optimizations](007-review.md) | Recounts the vision graph and checks each proposed change against measurements and runtime source. |
| [008 — Compare MNN on CPU, OpenCL and Vulkan](008-mnn.md) | CPU produced a correct scene description in 2.71 s with one 280 overview. Native-size OpenCL finished in 10.00 s warm. |
| [009 — Profile MNN on the Redmi CPU](009-mnn-cpu.md) | Native 448 took 6.05 s across ten warm requests. Tested eight scenes and measured worker placement. |
| [010 — Quantize MNN vision to four bits](010-mnn-four-bit-vision.md) | A smaller encoder ran slower and lost the rocket. Keep eight-bit vision. |
| [011 — Tune the CPU capacity split](011-mnn-scheduling.md) | Equal partitioning sped up eight workers on native vision. Two workers remained faster on overview 280. |
| [012 — Read five playing cards with optimized MNN](012-mnn-poker.md) | A single row of the five marked corners yielded 10/10 correctly named hands in 6.09 s median on the test photos. |

Earlier work is indexed in the [experiment timeline](../README.md) and [reproduction details](../docs/reproduction-details.md). Raw runs live in [results](../results/).

[013 — Redmi camera geometry, output constraints and one-view resolutions](013-redmi-output-and-resolution.md)

[014 — Test eight-worker scheduling and verify which cores performed inference](014-redmi-phase-scheduling.md). Across ten sustained requests the published two-core control took 7.55 s median. The fastest eight-worker candidate took 7.86 s.
