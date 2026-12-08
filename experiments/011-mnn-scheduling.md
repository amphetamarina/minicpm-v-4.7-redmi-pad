# 011 — Give little cores a smaller share of the work

**Status.** Discarded: the rate hint and eight workers did not beat two threads overall.
**Headline.** Equal partitioning sped up eight workers, but two workers still won at overview 280 (2.73 s).
**Raw results.** [Scheduling logs](../results/mnn-cpu/scheduling)

The MNN source already supports capacity-weighted partitions. We rebuilt only its Android language and vision frontend to expose the existing `CPU_LITTLECORE_DECREASE_RATE` hint before module loading. The CPU library and its assembly kernels came from the published 3.6.2 SDK. Rate 50 is the source default. Rate 33 assigns a lower nominal capacity to the second cluster for eligible operations. Rate 100 disables that weighting. Operators can still select equal division.

The input was the same 448-pixel rocket PNG, overview 280, low memory and precision, greedy decoding, and the published eight-bit vision and four-bit language models. Every reported run used 53 prompt tokens. We excluded the first request per process and repeated the four-thread control at the end.

| Threads | Little-core rate | Median vision | Median whole request |
|---:|---:|---:|---:|
| 2 | 50 | 1.09 s | 2.73 s |
| 4 | 50 | 1.70 s | 3.83 s |
| 4 | 33 | 1.72 s | 3.87 s |
| 4 | 100 | 1.54 s | 3.68 s |
| 8 | 100 | 1.22 s | 2.90 s |
| 8 | 33 | 1.63 s | 3.58 s |
| 8 | 50 | 1.47 s | 3.32 s |
| 4 | 50 (repeat) | 1.70 s | 3.88 s |

At overview 280, eight workers improved from 3.32 s to 2.90 s when equal partitioning replaced the default. Weighting little cores at one-third slowed the same workload to 3.58 s. Two workers still won at 2.73 s.

We repeated the test at native 448. The eight-thread default took 3.99 s for vision and 6.40 s end to end. Equal partitioning took **3.52 s for vision and 6.01 s end to end**. The two-thread control took 3.85 and 6.04 s. All used 99 prompt tokens and recognized the rocket. Eight workers helped the larger visual graph, but the whole-request difference from two threads is small relative to run variation. Prefer the stock two-thread frontend for general use.

The two-thread reference retained the published caption. Compare rate 33 and equal work with the same number of workers. The scope is this runtime hint on operators that consume it. The experiment does not replace the entire pool, measure per-tile arrival times, or establish a universal A76:A55 speed ratio. [Complete timings and captions](../results/mnn-cpu/scheduling) · [Relevant upstream scheduling code](https://github.com/alibaba/MNN/blob/3.6.2/source/backend/cpu/CPUBackend.cpp)

## Reproduce

Start from [experiment 008](008-mnn.md), extract the complete MNN 3.6.2 source tarball, and build the frontend one translation unit at a time. The handset uses the rebuilt library only when the command includes `rate-lib` in its library path.

```bash
tar -xzf source.tar.gz
CXX="$ndkbin/clang++" bash "$repo/experiments/mnn/scheduling/build.sh" "$PWD/MNN-3.6.2" "$PWD/$sdk/arm64-v8a" "$PWD/rate-build"
adb shell "mkdir -p $device/rate-lib"
adb push rate-build/libllm.so "$device/rate-lib/"
for workers in 2 4 8; do
    for rate in 33 50 100; do
        python3 "$repo/experiments/mnn/configure.py" model cpu --threads "$workers" --overview 280 --little-core-rate "$rate"
    done
done
for spec in "8 50" "8 100" "2 50"; do
    read -r workers rate <<< "$spec"
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads "$workers" --little-core-rate "$rate"
done
adb push model/*-rate*.json "$device/model/"
adb push "$repo/experiments/mnn/scheduling/run.sh" "$device/rate-run.sh"
adb shell "sh $device/rate-run.sh"
```
