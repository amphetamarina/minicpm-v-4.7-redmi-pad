# Optimization experiments

Use one Markdown note per experiment. Start with the hypothesis and control. After the run, link the raw measurements, record the device and runtime settings, compare latency and unordered hand accuracy, and explain what to keep or discard. Keep unsuccessful trials here too.

| Experiment | Status |
|---|---|
| [001 — Profile the image request on the Redmi](001-profile-image-request.md) | Measured. One repeated vision-layer multiply took 2.81 s in the traced photo. |
| [002 — Widen and multiply in Arm registers](002-neon-dot.md) | Measured. Small whole-request gain on ten photos. |
| [003 — Tile the repeated vision projection](003-tiled-projection.md) | Measured. 7.53 s whole-photo request median on the first comparison. |

Earlier work is indexed in the [experiment timeline](../README.md) and [reproduction details](../docs/reproduction-details.md). Raw runs live in [results](../results/).
