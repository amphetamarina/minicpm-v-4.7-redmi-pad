# 001 — Where does the Redmi spend time reading an image?

**Status.** Diagnostic: established the vision-stage profile used by the later kernel work.
**Headline.** The 27 feed-forward down projections took 2.806 of 6.401 traced graph seconds (43.8%) on photo01.
**Raw results.** [Node trace](../results/arm-profile/photo01-nodes.tsv) · [Stock CPU samples](../results/arm-profile/simpleperf-stock.txt) · [Ten-photo control](../results/arm-profile/control.jsonl)

**Hypothesis.** The largest opportunity is before the first output token. Measure the image encoder, projector and language prefill separately before choosing an operation to specialize for Arm.

## Evidence so far

Medians for the same ten whole-hand photos, temperature zero and a warm MiniCPM-V 4.7 1B server. The reference uses llama.cpp b12818, the Q4 language model and the 336-pixel, 16× vision configuration on the Redmi Pad 2. Each row uses the ten records with temperature zero. Take the median of each timing field independently.

| Configuration | Server prompt processing | Server output generation | Client request |
|---|---:|---:|---:|
| [Six threads](../results/photos.jsonl) | 6.78 s | 1.38 s | 8.24 s |
| [Two threads pinned to A76](../results/photos-affinity.jsonl) | 8.09 s | 1.31 s | 9.48 s |

The aggregate prompt timer does not identify the expensive operation. The whole-photo reference also missed all ten complete hands. Use it to reproduce timing, and use the [isolated-corner control](../results/single-indices.jsonl) to catch recognition regressions.

## Measurement design

1. Replay the fixed ten photos with six threads, the existing greedy prompt and unchanged weights. Keep cold model load separate. Record end-to-end time and output for each fixture.
2. Add stage timers to the same build for image preprocessing, vision encoding, projection, language prefill and output generation. Compare against the untimed build to estimate instrumentation overhead. Where operations share a graph, record the combined time and inspect a sampled native profile before attributing it to either stage.
3. Take the largest repeatable cost and identify its operator, tensor shape and data type. If it is a quantized matrix multiply, benchmark the shipped kernel against one Arm NEON candidate on identical inputs. If conversion or copying dominates, test eliminating that pass first.
4. Alternate reference and candidate runs after warm-up. Compare per-photo latency, raw outputs and exact unordered hands on both controls. A faster kernel earns a separate experiment entry only as a whole-request improvement with preserved recognition, or as a documented unsuccessful trial.

## Measured on November 28

A fresh ten-photo control took 8.23 s median (6.78 s prompt). A 15-second simpleperf sample across six worker threads attributed 37.81% of sampled user CPU time to the F16 × F32 dot product and 24.42% to one Q8 matrix kernel. These percentages measure CPU activity across requests and workers. They cannot be converted directly into seconds of latency. [Control requests](../results/arm-profile/control.jsonl) · [Top sampled symbols](../results/arm-profile/simpleperf-stock.txt)

A separate run traced 915 ggml nodes on photo01. The down projection in each vision feed-forward layer uses F16 weights, 4,304 input features and 1,152 output features. The first seven calls process 512 image positions and took 1.607 s combined. The next twenty process 128 positions and took 1.199 s combined. Together they account for 2.806 of 6.401 traced graph seconds. This diagnostic run took 8.99 s end to end, versus 8.29 s on the untraced photo01. Per-node synchronization perturbs normal execution. The isolated cost is approximate. [Full node trace](../results/arm-profile/photo01-nodes.tsv)

To repeat on the prepared tablet, install Zig 0.16.0 on the host and put Zig, ADB and FFmpeg on PATH. Build and run one variant at a time from the repository root.

```sh
experiments/arm-kernel/build.sh trace
python3 benchmark.py photos --photo-temperature 0 --experiment-backend trace > photos.jsonl 2> nodes.tsv
```

Each NODE line records operation, node name, first input type, its first two dimensions, the second dimension of input two, and nanoseconds since the previous observation. For the independent sampled profile, start an ordinary photos run, then use a second terminal during inference:

```sh
adb shell 'simpleperf record -e cpu-clock:u -f 200 -p "$(pidof llama-server)" --duration 15 -o /data/local/tmp/poker-profile.perf'
adb shell simpleperf report -i /data/local/tmp/poker-profile.perf --sort dso,symbol
```
