# 015 — Where the Redmi vision encoder spends time

**Status.** Profile kept; output-channel blocking discarded.
**Headline.** The eight-bit dot kernel took 57.78% of sampled vision cycles, and every output-channel block width regressed, so spatial partitioning was kept.
**Raw results.** [Reference counters](../results/redmi-cache/profile/reference-counters.txt) · [Blocking pairs](../results/redmi-cache/blocking/paired-vs-source.tsv) · [Sustained blocking](../results/redmi-cache/blocking/sustained-vs-source.tsv)

Phase 2 selected two Cortex-A76 cores. This study profiles the matching MNN 3.6.2 source build on the same native 448 rocket image. It uses the published 8-bit vision weights and 4-bit language weights. The three measured image windows follow an excluded warmup.

## CPU samples and operator timings

The complete eight-bit dot-product kernel accounted for **57.78% of sampled vision cycles** and **71.48% of last-level read-miss events**. Vision retired 1.563 instructions per cycle. Each image averaged 289.4 million last-level read-miss events. Multiplying by an assumed 64-byte line gives 18.52 GB of line equivalents. These counters alone cannot establish physical DRAM traffic, cache capacity or which kind of stall dominates. In the earlier SDK recording the same complete kernel accounted for 61.34% of cycles. The earlier 46.4% estimate covered six instruction addresses. The analyzer matches the complete assembly object byte-for-byte inside each measured library, then sums its sampled PCs. [New profile](../results/redmi-cache/profile/reference-counters.txt) · [Earlier SDK profile](../results/redmi-cache/profile/earlier-sdk-counters.txt)

The secondary SDK addresses have several distinct jobs. The loop around 0x22d7c4 adds FP16 vectors, the loops around 0x22db24 and 0x22db5c multiply them, and the loop around 0x22fc78 copies vectors with a stride. A sampled program counter can land beside the instruction responsible for an event. [Instruction excerpts](../results/redmi-cache/profile/sdk-secondary-loops.txt)

A separate diagnostic timed 975 operations per image in three real encoder calls. The feed-forward up/down projections took 808/722 ms. Query, key and value projections together took 792 ms. The expanded GELU expression took 380 ms, the intermediate merger took 326 ms and LayerNorm took 28 ms. Each figure is the median of the per-image totals for that group. The native CPU graph already represents LayerNorm as one operator. Removing all of its measured time would save about 0.6% of operator time. The cache experiment changes output-channel block width; the graph experiments target repeated Q/K/V packing and GELU's intermediate passes. [Operator breakdown](../results/redmi-cache/profile/ops-summary.tsv) · [Raw timings](../results/redmi-cache/profile/ops.tsv.gz)

## Reproduce the profile

Use the source and device setup from experiment 014. Build the operator diagnostic with NDK r27c. It requests the debug executor only for this separate profiling process. The timing comparisons use the regular reader.

```sh
"$ndkbin/clang++" --target=aarch64-linux-android28 -O2 -std=c++17 \
  -I"$src/include" -I"$src/transformers/llm/engine/include" \
  experiments/mnn/redmi/profile/vision-ops.cpp -L"$sdk" \
  -Wl,--allow-shlib-undefined -lllm -lMNN_Express -lMNN -o vision-ops
adb push vision-ops experiments/mnn/redmi/profile/counters.sh "$device/"
adb shell 'cd /data/local/tmp/poker-mnn && sh counters.sh model/study-source2-scene.json redmi-reference'
adb shell 'cd /data/local/tmp/poker-mnn && LD_LIBRARY_PATH=./phase2-lib:./lib taskset c0 ./vision-ops model/study-source2-scene.json "$PWD/rocket.png" >ops.tsv 2>ops.stats'
```

Pull the report and the operator timings, then run the following host checks. The kernel analyzer needs pyelftools and the exact matching Android library and assembly object.

```sh
python3 experiments/mnn/redmi/profile/kernel-counters.py reference.pc.csv "$lib" "$obj" /data/local/tmp/poker-mnn/phase2-lib/libMNN.so 3
gzip -nc ops.tsv >ops.tsv.gz
python3 experiments/mnn/redmi/profile/ops-report.py ops.tsv.gz
```

## Output-channel blocking, six paired rounds

The first source change switches eligible eight-bit 1×1 convolutions from spatial partitioning to output-channel partitioning. Each worker processes its full channel range, or a narrower panel of 32, 64 or 128 output channels, across the spatial tiles. The existing weight codes, per-group K dimension, scales and dot kernel stay the same. This tests output-panel reuse with the existing packed layout.

The source control completed rocket captions in 7.47–7.61 s across these six warmed runs. All four alternatives took longer than their paired controls in every round. Median paired end-to-end regressions were 3.66% for the full worker range, 12.00% for 32 channels, 8.64% for 64, and 5.73% for 128. A smaller panel increased latency on this workload. The sustained suite and hardware-counter repeat are separate measurements. [Six-round comparisons](../results/redmi-cache/blocking/paired-vs-source.tsv) · [Requests](../results/redmi-cache/blocking/paired)

To reproduce, use an independent copy of the experiment 014 source/build and build each library with the script below. On the device give each candidate directory its own libMNN.so and link the four companion runtime libraries from phase2-lib. The regular reader uses one excluded warmup per process. The suite includes six balanced timing rounds, ten consecutive rocket captions, 18 caption inputs, ten marked hands and four camera angles.

```sh
bash experiments/mnn/redmi/cache/build.sh "$src" "$build" "$work/candidates"
bash experiments/mnn/redmi/cache/run.sh "$model" "$scenes" experiments/mnn/redmi/cache/blocking.json "$work/blocking"
```

## Sustained blocking and acceptance

The 210-request acceptance suite reproduced the timing result. Across ten consecutive rocket captions, the source control took 4.644 s in vision and 7.566 s end to end. The fastest blocked range took 4.968 s and 7.907 s. All five configurations read the 14 packed/camera hand fixtures exactly. They returned the same 18 scene captions, identifying 16 subjects and making five material errors. The source control finished all 14 hands within eight seconds. All 50 post-request thermal-status readings were zero. Keep the unmodified partition and profile the fastest measured blocked range to decide whether to attempt dedicated kernels. [Sustained measurements](../results/redmi-cache/blocking/sustained-vs-source.tsv) · [Caption audit](../results/redmi-cache/blocking/caption-audit.tsv) · [Raw quality and timing](../results/redmi-cache/blocking/gates)

With the fastest blocked range, the complete dot kernel still accounted for 57.12% of sampled vision cycles. IPC was 1.535 and backend stalls were 49.11 per 100 cycles. Compared with the unblocked build, last-level read-miss events increased from 289 million to 338 million per image. Smaller output panels repeat the spatial loop for each worker's output range. For 1,152 output channels divided evenly over two workers, panels of 128, 64 and 32 channels require about 5, 9 and 18 sweeps per worker. Other layers have different dimensions. These measurements support retaining spatial partitioning. They do not identify how many activation bytes reached DRAM or isolate the cost of repeats from packing and thread overhead. [Blocked counters](../results/redmi-cache/profile/blocked-counters.txt)
