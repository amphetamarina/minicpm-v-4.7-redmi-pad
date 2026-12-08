# 003 — Reuse weights across four image positions

**Status.** Superseded: card validation stopped when the benchmark moved to image description; the kernel continued in 004.
**Headline.** The tiled projection cut the ten-photo median from 8.23 to 7.53 s; a later audit showed the isolated-corner control had used the stock fallback.
**Raw results.** [Stock](../results/arm-profile/control.jsonl) · [Tiled](../results/arm-profile/tile.jsonl) · [Corner control](../results/arm-profile/tile-single.jsonl) · [Shape audit](007-review.md)

The [vision trace](001-profile-image-request.md) identified 27 expensive down projections. A single dot product reads a row of weights and one image position. The candidate computes four output features for four positions together. For every four input features it widens four weight vectors into F32 registers and reuses them across the positions. Each activation vector is reused across the four outputs. The result is sixteen F32 accumulators. Every worker writes to its own output columns. Other tensor shapes use the original b12818 backend. [Kernel source](arm-kernel/tile.c)

The experimental loader targets the Redmi CPU library named `libggml-cpu-android_armv8.2_2.so`. It dispatches only for F16 weights, F32 activations, F32 output, 4,304 inputs, 1,152 outputs and either 128 or 512 positions. Model weights and quantization stay fixed.

## Numerical check

On the first photo a diagnostic build sampled eight 4×4 tiles from each of the two live matrix shapes. It compared 256 output values with the stock dot routine using the same live inputs. The maximum absolute difference was 0.00000083 and the median was 0.000000059. The accumulation order changes rounding and can change greedy text output. This small numerical check needs to be read alongside the full hand scores. [Per-value comparison](../results/arm-profile/tile-values.tsv)

## Reproduce

Use Zig 0.16.0 to build the small shared library on the host. The unmodified server loads it only for a run with the experiment flag. The checks require the existing b12818 CPU model setup in the main README.

```sh
experiments/arm-kernel/build.sh tile
python3 benchmark.py photos --photo-temperature 0
python3 benchmark.py photos --photo-temperature 0 --experiment-backend tile
python3 benchmark.py pack-indices --experiment-backend tile
python3 benchmark.py single-indices --experiment-backend tile
```

To compare live tensor values, build `check` and run the photo suite with `--experiment-backend check`. Diagnostic lines on stderr give position count, tile number, output index, stock value, candidate value, and the two tile durations in nanoseconds. The stock loop runs first and warms the inputs for the candidate. Use the complete, uninstrumented requests for latency conclusions.

## First full-request measurements

The first six-thread ten-photo comparison reduced median prompt processing from 6.78 to 5.99 s and median request time from 8.23 to 7.53 s. The number of matching identities changed from 17 to 19 of 50. Neither run produced a fully correct whole-photo hand. The isolated-corner run retained all 50 identities at 38.05 s per hand against a 38.19 s reference. A later shape audit showed these portrait crops used the stock fallback. This run gives no accuracy evidence for the tiled kernel. [Shape audit](007-review.md) We stopped further card-specific validation when the benchmark goal changed to ordinary image description. [Stock run](../results/arm-profile/control.jsonl) · [Tiled run](../results/arm-profile/tile.jsonl) · [Isolated-corner control](../results/arm-profile/tile-single.jsonl)
