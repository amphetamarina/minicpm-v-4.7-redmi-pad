# 014 — Split vision and decode workers on the Redmi CPU

**Status.** Discarded: eight-worker schedules lost to two A76 cores.
**Headline.** Two A76 workers had the lowest median latency, and every tested eight-worker setting lost in all six paired rounds.
**Raw results.** [72 paired requests](../results/redmi-scheduling/runs) · [Paired summary](../results/redmi-scheduling/paired-vs-source.tsv) · [Sustained vs SDK](../results/redmi-scheduling/sustained-vs-sdk.tsv)

The source build keeps the same model, resolution, prompt and five-card sampler as the Phase 1 control. Changing from the published SDK to a local source build can change speed or numeric behavior by itself. The matrix includes both two-A76 references and an eight-worker reference with normal OS placement.

Each rate test sets high power and binds physical workers 0 and 1 to CPUs 6 and 7. The six other workers go to CPUs 0 through 5. It changes the existing MNN little-core rate to 25, 33, 40, 50 or 100. The split candidate changes the active workers only during single-token, non-speculative decoding. Two physical workers execute all the original logical work items, including their corresponding scratch ranges. Vision and language prefill retain eight workers. The queue candidates claim complete disjoint output tiles for eligible int8 convolutions with more than two workers and more than one input position. They leave decode, mixed kernels and four-bit post-training quantization dispatch alone. This lets a fast worker take another tile without violating scratch-buffer ownership.

The reference for the 15% gate is the simultaneous two-A76 control on the same input. Both native vision and complete latency must improve by at least 15% across ten consecutive requests. Decode latency, output quality, temperature and frequency are reported alongside them. The historical 6.05 s result remains a useful independent reference.

## Reproduce the runtime

Use the same model, prepared scene directory and reader as [013](013-redmi-output-and-resolution.md). The source tarball for MNN 3.6.2 had SHA-256 `3470ee82104c3c2b570ef581030e29956bb38f972c5f6cef51805ba8f41a40e5`. The build uses NDK r27c, CMake 3.31.6 and Ninja with two host compile jobs. Model execution stays on the tablet.

```bash
python3 experiments/mnn/redmi/patch-grammar.py "$src"
ANDROID_NDK_HOME="$ndk" bash experiments/mnn/redmi/build-cpu.sh "$src" "$work/cpu-build" --schedule
adb shell mkdir -p "$device/phase2-lib"
adb push "$work/cpu-build/deploy/." "$device/phase2-lib/"
python3 experiments/mnn/redmi/schedule-plan.py "$work/scenes" > "$work/scheduling.json"
python3 experiments/mnn/redmi/study.py "$model" "$work/scenes" "$work/scheduling.json" "$work/scheduling"
python3 experiments/mnn/redmi/report.py speed "$work/scheduling"
```

Use a fresh source directory for the first command. Within the same built binary the `REDMI_PIN`, `REDMI_SPLIT` and `REDMI_TILE_GRAIN` controls enable one intervention at a time. Each timing round alternates complete processes with one discarded warmup and records six observations per setting. The separate `--finalists` argument to the plan generator runs the full caption, camera, marked-hand and ten-request sustained suites for named variants. For independent worker evidence, run `verify-workers.sh` on the tablet after setting the matching split or queue flags. It records the Linux affinity masks and CPU-cycle samples from little and big cores separately during image encoding, language prefill up to first text, and the rest of decode.

## Six alternating timing rounds

The tablet completed 72 independent warmed processes on the same 448-pixel rocket photo. Two Cortex-A76 workers had the lowest median end-to-end latency. Every eight-worker setting lost to the two-worker source control in all six matched rounds. Stock SDK and source controls differed by less than 1.1% within each pair.

| CPU configuration | Vision | Language prefill | Decode | End to end |
|---|---:|---:|---:|---:|
| Published runtime, two big cores | 4.66 s | 1.50 s | 1.37 s | 7.57 s |
| Local source, two big cores | 4.68 s | 1.51 s | 1.37 s | 7.60 s |
| Eight workers, OS placement, rate 100 | 5.92 s | 1.57 s | 2.06 s | 9.61 s |
| Eight pinned workers, rate 25 | 5.10 s | 1.07 s | 1.80 s | 8.10 s |
| Eight pinned workers, rate 100 | 6.09 s | 1.53 s | 1.79 s | 9.55 s |
| Eight pinned, rate 100, two-worker decode | 6.13 s | 1.54 s | 1.40 s | 9.14 s |
| Same split with one-tile work claims | 5.35 s | 1.03 s | 1.40 s | 7.84 s |

Splitting decode recovered about 0.39 s compared with keeping all eight workers in decode. Letting workers claim one tile at a time improved vision and prefill over the static split, but its median paired end-to-end latency was still 4.05% slower than the two-core reference. The sustained, accuracy and worker measurements form a separate acceptance test. [All 72 requests](../results/redmi-scheduling/runs) · [All six paired comparisons per setting, summarized](../results/redmi-scheduling/paired-vs-source.tsv)

```bash
python3 experiments/mnn/redmi/verify.py matrix "$work/scheduling.json" "$work/scheduling"
python3 experiments/mnn/redmi/paired-rounds.py "$work/scheduling.json" "$work/scheduling"
```

## Sustained requests and output quality

Keep the published MNN CPU runtime on the two Cortex-A76 cores. Across ten consecutive rocket requests it took 7.55 s median end to end, including 4.64 s in vision. The matching source build took 7.59 s and 4.67 s. The fastest eight-worker candidate claimed one tile at a time and took 7.86 s and 5.33 s. It missed the 15% improvement threshold against both controls. The post-request OS thermal status stayed at zero in all 120 sustained samples. Battery temperature readings spanned 29.6–30.8 °C, peak RSS spanned 1,197,524–1,199,288 KiB and sampled big-cluster clocks spanned 1.4–2.2 GHz. [Sustained comparison against published runtime](../results/redmi-scheduling/sustained-vs-sdk.tsv) · [Source comparison](../results/redmi-scheduling/sustained-vs-source.tsv)

All 12 configurations returned identical captions on the 18 scene inputs. Sixteen identified the main subject and five contained a material error. Every configuration parsed and correctly identified all ten marked hands and all four camera-angle hands. Both two-core controls finished all 14 in under eight seconds. The closest eight-worker candidate finished nine of the ten marked hands under eight seconds. Two independent scorers agreed on all 24 quality groups. The scheduling comparison holds the native slicing policy fixed, including its extra work on the portrait. [Caption audit](../results/redmi-scheduling/caption-audit.tsv) · [Latency, answers and telemetry](../results/redmi-scheduling/gates)

## What the workers actually did

Android process maps confirmed the libraries and CPU masks in all 12 configurations. In three measured requests the split runtime used both clusters during vision. After the first text emission, all 2,548 CPU-cycle samples came from CPUs 6–7, and none came from CPUs 0–5. The two big workers contributed similar sample-weighted cycle counts. The separate tile counter showed that each big core claimed about 2.8 times the small-core average for the early 1152-to-1152 vision projections. The ratio varied with layer shape. The eight-worker queue did redistribute useful work, yet vision took longer on this tablet. [Linux runtime maps](../results/redmi-scheduling/runtime-maps) · [Filtered CPU profiles](../results/redmi-scheduling/affinity) · [Claims by layer shape](../results/redmi-scheduling/claims/by-shape.tsv)

All 72 timed process blocks and 504 further measured requests passed verification. The original report export failed after recording because the Android awk implementation rejected a ternary expression after printf. The fixed exporter supports a reports-only restart and writes an individually checked time filter for each stage. All nine windows matched the original monotonic timestamps. To regenerate the reports on the tablet from the existing capture, use the following command.

```sh
sh verify-workers.sh model/study-split100-scene.json redmi-split reports
```
