# 014 — Split vision and decode workers on the Redmi CPU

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
